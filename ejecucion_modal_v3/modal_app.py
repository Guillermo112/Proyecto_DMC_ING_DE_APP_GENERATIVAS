"""Ejecuta historietas_ciberseguridad_v3.ipynb en Modal con una GPU L4.

Uso (desde la carpeta ejecucion_modal_v3/; ver README.md):
    modal run --detach modal_app.py --prueba      # recorrido rápido (~30-45 min) para detectar errores
    modal run --detach modal_app.py               # corrida completa (~3,5 h)

--detach es obligatorio: el comando lanza la corrida y termina en segundos; la corrida
sigue en Modal aunque se cierre la terminal o la laptop.
Ver el avance:      modal app logs historietas-ciberseguridad-v3
Bajar resultados:   modal volume get historietas-salidas-v3 proyecto ./resultados_modal

Se suben a Modal solo los archivos que el notebook lee: el notebook, cinco archivos de datos,
las imágenes del kit de Sofía y El Pescador, y el logo. Las salidas (adaptadores LoRA,
historietas PNG, métricas y el notebook ejecutado) quedan en el volumen `historietas-salidas-v3`,
que no se borra al terminar. Como cada etapa guarda una huella de sus entradas, una segunda
corrida reutiliza lo ya entrenado si nada cambió.
"""

from pathlib import Path

import modal

AQUI = Path(__file__).parent
NOTEBOOK = "historietas_ciberseguridad_v3.ipynb"
ARCHIVOS_DATOS = ["train.jsonl", "val.jsonl", "test.jsonl", "prompt_sistema.txt", "reglas.json"]
CARPETAS_IMAGENES = ["imagenes_sofia", "imagenes_pescador"]
ORIGEN = "/proyecto_origen"   # copia de solo lectura dentro del contenedor
VOLUMEN = "/vol"              # volumen persistente
PROYECTO = f"{VOLUMEN}/proyecto"

# Las librerías van preinstaladas en la imagen: así la celda de instalación del notebook
# ve que ya están y no detiene la ejecución pidiendo reiniciar.
imagen = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("build-essential", "git")  # Triton (Unsloth) compila kernels con gcc
    .pip_install(
        "unsloth", "unsloth_zoo", "diffusers", "accelerate",
        "papermill", "ipykernel", "nbformat",
        "psutil", "pandas", "matplotlib",
        "ftfy", "tensorboard", "Jinja2",  # requisitos del script DreamBooth de Diffusers
    )
    .env({"PYTHONUNBUFFERED": "1", "TOKENIZERS_PARALLELISM": "false"})
    .add_local_file(AQUI / NOTEBOOK, f"{ORIGEN}/{NOTEBOOK}")
    .add_local_file(AQUI / "logo.png", f"{ORIGEN}/logo.png")
)
for nombre in ARCHIVOS_DATOS:
    imagen = imagen.add_local_file(AQUI / "datos" / nombre, f"{ORIGEN}/datos/{nombre}")
for carpeta in CARPETAS_IMAGENES:
    imagen = imagen.add_local_dir(AQUI / carpeta, f"{ORIGEN}/{carpeta}")

app = modal.App("historietas-ciberseguridad-v3", image=imagen)
volumen = modal.Volume.from_name("historietas-salidas-v3", create_if_missing=True)


@app.function(gpu="L4", cpu=4, memory=32 * 1024, timeout=7 * 60 * 60, volumes={VOLUMEN: volumen})
def ejecutar_notebook(prueba: bool) -> str:
    import shutil
    import time

    import nbformat
    import papermill

    origen, destino = Path(ORIGEN), Path(PROYECTO)
    destino.mkdir(parents=True, exist_ok=True)
    # Datos, imágenes y logo se reemplazan por los de esta versión; salidas/ se conserva.
    shutil.copytree(origen / "datos", destino / "datos", dirs_exist_ok=True)
    for carpeta in CARPETAS_IMAGENES:
        shutil.rmtree(destino / carpeta, ignore_errors=True)
        shutil.copytree(origen / carpeta, destino / carpeta)
    shutil.copy2(origen / "logo.png", destino / "logo.png")

    # MODO_PRUEBA se fija editando la celda de configuración (no tiene etiqueta de parámetros).
    nb = nbformat.read(origen / NOTEBOOK, as_version=4)
    celdas = [c for c in nb.cells if c.cell_type == "code" and "MODO_PRUEBA = False" in c.source]
    if len(celdas) != 1:
        raise RuntimeError("No se encontró la línea 'MODO_PRUEBA = False' en el notebook.")
    celdas[0].source = celdas[0].source.replace("MODO_PRUEBA = False", f"MODO_PRUEBA = {prueba}", 1)
    entrada = Path("/tmp") / NOTEBOOK
    nbformat.write(nb, entrada)

    modo = "prueba" if prueba else "completo"
    salida = destino / f"ejecutado_{modo}_{time.strftime('%Y%m%d_%H%M')}.ipynb"
    print(f"Ejecutando el notebook en modo {modo}; resultado en {salida}")
    try:
        papermill.execute_notebook(
            str(entrada), str(salida), cwd=str(destino), kernel_name="python3",
            log_output=True, progress_bar=False,
        )
    finally:
        volumen.commit()  # guarda lo avanzado aunque una celda falle
    return str(salida)


@app.local_entrypoint()
def main(prueba: bool = False):
    # spawn lanza la corrida y vuelve enseguida: con --detach sigue en Modal aunque se cierre
    # la terminal. Antes se esperaba el resultado, y al cerrar la terminal la corrida se interrumpía.
    llamada = ejecutar_notebook.spawn(prueba)
    print(f"\nCorrida lanzada en Modal (llamada {llamada.object_id}). Ya se puede cerrar la terminal.")
    print("Ver el avance:    modal app logs historietas-ciberseguridad-v3")
    print("Bajar resultados: modal volume get historietas-salidas-v3 proyecto ./resultados_modal")
