"""Demo en vivo: genera historietas en Modal con los modelos YA entrenados. No entrena nada.

Carga desde el volumen `historietas-salidas-v3` el mejor adaptador de texto y las dos LoRAs de
imagen, y reutiliza las funciones de generación del notebook (sin ejecutar el notebook).
Comandos en README_DEMO.md.
"""

from pathlib import Path

import modal

AQUI = Path(__file__).parent
NOTEBOOK = "historietas_ciberseguridad_v3.ipynb"
NOTEBOOK_REMOTO = f"/demo/{NOTEBOOK}"
VOLUMEN = "/vol"
CACHE = "/cache"
PROYECTO = f"{VOLUMEN}/proyecto"

# Las primeras capas son las mismas de modal_app.py, para que Modal reutilice la imagen ya construida.
imagen = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("build-essential", "git")
    .pip_install(
        "unsloth", "unsloth_zoo", "diffusers", "accelerate",
        "papermill", "ipykernel", "nbformat",
        "psutil", "pandas", "matplotlib",
        "ftfy", "tensorboard", "Jinja2",
    )
    .env({"PYTHONUNBUFFERED": "1", "TOKENIZERS_PARALLELISM": "false", "HF_HOME": CACHE})
    .add_local_file(AQUI / NOTEBOOK, NOTEBOOK_REMOTO)
)

app = modal.App("historietas-demo-v3", image=imagen)
salidas = modal.Volume.from_name("historietas-salidas-v3")  # modelos entrenados: debe existir
cache = modal.Volume.from_name("historietas-cache-hf", create_if_missing=True)  # modelos base

# Lo único que se toma del notebook. No hay ninguna función de entrenamiento en esta lista.
CONSTANTES = {
    "BANCO", "SEMILLA", "N_VINETAS", "MODELO_TEXTO", "MAX_SEQ_LENGTH", "CARGAR_EN_4BIT",
    "MAX_TOKENS_GUION", "MODELO_IMAGEN", "VAE_FP16", "CLAVE_SOFIA", "CLAVE_PESCADOR", "ESCALA_LORA",
    "USAR_ESTILO_KIT", "ESCALA_ESTILO", "MODELO_IP_ADAPTER", "ANCHO_VINETA", "ALTO_VINETA",
    "PASOS_INFERENCIA", "GUIDANCE",
    "CLAVES_GUION", "PERSONAJES_VALIDOS", "MAX_PALABRAS_ESCENA", "MIN_VINETAS_SOFIA",
    "DESC_SOFIA", "DESC_PESCADOR", "ESTILO", "COMPOSICION", "NEGATIVO", "NEGATIVO_SOLO_SOFIA",
    "NEGATIVO_SOLO_PESCADOR", "ENCUADRES", "PATRON_ENCUADRE",
    "EXTENSIONES", "ARCHIVO_LORA",
    "CARACTERES_ES", "AZUL", "TURQUESA", "AMBAR", "GRIS", "NEGRO", "MORADO", "COLORES_PERSONAJE",
    "FONDO_NARRADOR", "RUTAS_FUENTE",
}
FUNCIONES = {
    "liberar_gpu",
    "extraer_json", "problemas_ortografia", "_normalizar", "sin_repetidos", "nombres_propios",
    "titulo_en_tipo_oracion", "escena_valida", "_lista_de_textos", "guion_dibujable",
    "revisar_guion", "_revisar_guion",
    "cargar_modelo_texto", "plantilla_chat", "generar_guion_texto",
    "personajes_en", "loras_de_vineta", "encuadre_de", "describir_personajes", "candidatos_prompt",
    "prompt_vineta", "negativo_vineta",
    "cargar_sdxl", "generar_imagen", "a_cuadrado", "listar_imagenes", "preparar_imagen",
    "cargar_pipe_personajes", "referencias_estilo", "referencia_estilo", "contar_tokens",
    "activar_loras", "dibujar_escena",
    "ruta_fuente", "fuente", "envolver", "crear_logo", "_plan_dialogos", "dibujar_dialogos",
    "componer_pagina", "preparar_logo",
    "dibujar_vinetas", "nombre_archivo", "historieta_desde_guion", "crear_historieta",
}


def definiciones_del_notebook(ruta):
    """Árbol de sintaxis con solo las constantes y funciones de las listas, en el orden del notebook."""
    import ast
    import json

    nodos, encontrados = [], set()
    for celda in json.loads(Path(ruta).read_text(encoding="utf-8"))["cells"]:
        if celda["cell_type"] != "code":
            continue
        for nodo in ast.parse("".join(celda["source"])).body:
            if isinstance(nodo, ast.FunctionDef) and nodo.name in FUNCIONES:
                nombres = {nodo.name}
            elif isinstance(nodo, ast.Assign):
                nombres = {n.id for t in nodo.targets for n in ast.walk(t) if isinstance(n, ast.Name)}
                if not nombres <= CONSTANTES:
                    continue
            else:
                continue
            nodos.append(nodo)
            encontrados |= nombres
    faltan = (CONSTANTES | FUNCIONES) - encontrados
    if faltan:
        raise RuntimeError(f"No se encontraron en el notebook: {sorted(faltan)}")
    return ast.Module(body=nodos, type_ignores=[])


@app.cls(
    gpu="L4", cpu=4, memory=32 * 1024, timeout=30 * 60,
    volumes={VOLUMEN: salidas, CACHE: cache},
    scaledown_window=20 * 60,  # la GPU queda encendida 20 min después del último pedido
    max_containers=1,
)
class Generador:
    @modal.enter()
    def cargar(self):
        import unsloth  # noqa: F401  (va antes que transformers)
        from unsloth import FastLanguageModel

        import gc
        import json
        import math
        import re
        import time
        from collections import Counter
        from contextlib import nullcontext

        import matplotlib
        import psutil
        import torch
        from diffusers import AutoencoderKL, DPMSolverMultistepScheduler, StableDiffusionXLPipeline
        from fontTools.ttLib import TTFont
        from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

        inicio = time.time()
        raiz = Path(PROYECTO)
        modelos = raiz / "salidas"

        # Espacio de nombres donde viven las funciones del notebook y sus variables globales.
        g = {k: v for k, v in locals().items() if k not in ("self", "raiz", "modelos", "inicio")}
        g["Path"] = Path
        g["GPU_GRANDE"] = True  # L4
        exec(compile(definiciones_del_notebook(NOTEBOOK_REMOTO), NOTEBOOK, "exec"), g)

        # --- Modelos ya entrenados: si falta alguno se detiene, nunca se entrena ---
        resultados = json.loads((modelos / "entrenamiento_texto.json").read_text(encoding="utf-8"))
        ruta_texto = modelos / min(resultados, key=lambda r: r["eval_loss"])["ruta"]
        loras = {n: modelos / f"lora_imagen_{n}" / g["ARCHIVO_LORA"] for n in ("sofia", "pescador")}
        for ruta in (ruta_texto / "adapter_model.safetensors", *loras.values()):
            if not ruta.exists():
                raise FileNotFoundError(f"Falta el modelo guardado {ruta}")

        g["PROMPT_SISTEMA"] = ((raiz / "datos" / "prompt_sistema.txt").read_text(encoding="utf-8")
                               .strip().replace("{BANCO}", g["BANCO"]))
        g["LORAS"] = loras
        g["IMAGENES_PERSONAJE"] = {"sofia": raiz / "imagenes_sofia", "pescador": raiz / "imagenes_pescador"}
        g["DIR_HISTORIETAS"] = Path("/tmp/historietas")
        g["DIR_HISTORIETAS"].mkdir(parents=True, exist_ok=True)
        g["LOGO"] = g["preparar_logo"](Image.open(raiz / "logo.png"))

        g["pipe"] = g["cargar_pipe_personajes"]()
        g["REFERENCIAS_ESTILO"] = g["referencias_estilo"]() if g["USAR_ESTILO_KIT"] else {}
        g["modelo_texto"], g["tok_texto"] = g["cargar_modelo_texto"](ruta_texto)
        FastLanguageModel.for_inference(g["modelo_texto"])

        cache.commit()  # los modelos base quedan descargados para el próximo arranque
        self.g = g
        print(f"Modelos cargados en {time.time() - inicio:.0f} s (texto: {ruta_texto.name})")

    @modal.method()
    def listo(self) -> str:
        return "Modelos cargados: la demo está lista."

    @modal.method()
    def generar(self, pedido: str, semilla: int = 42) -> dict:
        import shutil
        import time

        resultado = self.g["crear_historieta"](pedido, semilla=semilla)
        nombre = f"{time.strftime('%Y%m%d_%H%M%S')}_{resultado['ruta'].name}"
        # Copia en una carpeta aparte del volumen: salidas/ (lo entrenado) no se toca.
        destino = Path(PROYECTO) / "salidas_demo"
        destino.mkdir(parents=True, exist_ok=True)
        shutil.copy2(resultado["ruta"], destino / nombre)
        salidas.commit()
        return {
            "nombre": nombre,
            "png": resultado["ruta"].read_bytes(),
            "titulo": resultado["guion"].get("titulo"),
            "regla": resultado["guion"].get("regla_id"),
            "fallas": [k for k, v in resultado["revision"].items() if not v],
            "segundos": round(resultado["segundos_texto"] + resultado["segundos_imagen"], 1),
        }
