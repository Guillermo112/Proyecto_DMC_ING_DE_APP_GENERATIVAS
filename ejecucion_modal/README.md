# Ejecución en Modal

Esta carpeta tiene todo lo necesario para ejecutar el notebook del proyecto en [Modal](https://modal.com) con una GPU **L4**, sin Google Colab ni Google Drive. Cada integrante del equipo puede correrlo en su propia cuenta de Modal: los nombres de la app y del volumen son por cuenta, así que no chocan entre personas.

## Contenido

| Archivo | Para qué sirve |
|---|---|
| `historietas_ciberseguridad_v2.ipynb` | Notebook completo: fine-tuning de texto (Unsloth + QLoRA), fine-tuning de imagen (DreamBooth LoRA), pipeline, evaluación y ROI. |
| `datos/train.jsonl`, `val.jsonl`, `test.jsonl` | Dataset de 200 guiones: 160 de entrenamiento, 20 de validación y 20 de prueba. |
| `datos/prompt_sistema.txt` | Instrucción fija del guionista. |
| `datos/reglas.json` | Catálogo de 30 reglas de ciberseguridad (R01 a R30). |
| `modal_app.py` | Script de Modal: arma el contenedor, sube estos archivos y ejecuta el notebook. |
| `datos/LEEME.md`, `casos.json`, `partes/`, `dataset_historietas*.json*`, `ejemplo_guion.json` | Documentación y fuentes del dataset; no se suben a Modal. |
| `scripts/` | Generación, validación (`python scripts/validar.py`) y construcción del dataset; no se suben a Modal. |

Solo se sube a Modal lo que el notebook lee: el notebook y los cinco archivos de datos de la tabla, menos de 1 MB. Las imágenes de la protagonista no se suben, porque el notebook las genera.

## Costo y tiempo

| Corrida | Tiempo aproximado en L4 | Costo aproximado |
|---|---|---|
| Prueba (`--prueba`) | 25–40 min, más ~5 min la primera vez para construir la imagen | menos de US$1 |
| Completa | ~3 h | ~US$4 |

El plan gratuito *Starter* de Modal incluye **US$30 de créditos al mes** (puede pedir registrar una tarjeta), así que alcanza para la prueba, la corrida completa y repetir. La L4 cuesta unos US$0,80 por hora, más CPU y RAM (el script pide 4 CPU y 32 GB). Los precios pueden cambiar: ver [modal.com/pricing](https://modal.com/pricing).

## Paso a paso

### 1. Preparar Modal (una sola vez)

```bash
pip install modal
modal setup        # abre el navegador para iniciar sesión
```

### 2. Corrida de prueba

Recorre todo el notebook con pocos datos y pocos pasos para confirmar que nada falla.

```bash
cd ejecucion_modal
modal run --detach modal_app.py --prueba
```

> **Windows:** si la terminal muestra errores de codificación con las tildes, ejecutar antes
> `$env:PYTHONUTF8 = "1"` (PowerShell) o `set PYTHONUTF8=1` (cmd).

### 3. Corrida completa

```bash
modal run --detach modal_app.py
```

Con `--detach` la corrida sigue en Modal aunque se cierre la terminal o se apague la computadora. El comando lanza la corrida y termina en segundos; desde ese momento se puede cerrar la terminal.

### 4. Ver el avance

```bash
modal app logs historietas-ciberseguridad
```

También se ve en el panel web de Modal, en *Apps*. El comando de `modal run` imprime el enlace directo.

### 5. Descargar los resultados

Los resultados quedan en el volumen `historietas-salidas`, que no se borra al terminar.

```bash
modal volume ls historietas-salidas proyecto                              # ver qué hay
modal volume get historietas-salidas proyecto ./resultados_modal          # bajar todo
modal volume get historietas-salidas proyecto/salidas/historietas ./historietas   # solo las historietas
```

La carpeta `resultados_modal/` está en el `.gitignore` de esta carpeta: los adaptadores LoRA pesan cientos de MB y no conviene subirlos al repositorio.

### Detener una corrida

```bash
modal app stop historietas-ciberseguridad
```

Este comando detiene solo esta app; no afecta a otras apps que tengas desplegadas en tu cuenta.

## Resultados esperados

Dentro del volumen, en `proyecto/`:

- `ejecutado_<modo>_<fecha>.ipynb`: **el notebook ejecutado**, con todas las tablas, gráficos e historietas. Es el archivo principal para revisar y entregar.
- `salidas/` (corrida completa) o `salidas_prueba/` (prueba), con:

| Ruta | Contenido |
|---|---|
| `lora_texto_r16_lr2e-4/`, `lora_texto_r8_lr2e-4/`, `lora_texto_r32_lr1e-4/` | Adaptadores LoRA del modelo de texto, uno por configuración de hiperparámetros. |
| `entrenamiento_texto.json`, `perdida_texto.png` | Pérdida de entrenamiento y de validación de cada configuración; se elige la de menor pérdida de validación. |
| `evaluacion_texto.csv`, `predicciones_texto.json` | Comparación del modelo base con el afinado sobre los 20 guiones de prueba. |
| `candidatas_ana/`, `imagenes_ana_auto/` | 80 retratos generados de la protagonista y los 30 elegidos con CLIP. |
| `lora_imagen_ana/pytorch_lora_weights.safetensors` | Adaptador LoRA de la protagonista para SDXL. |
| `ana_antes_despues.png` | Las mismas escenas con y sin la LoRA de imagen. |
| `historietas/*.png` | Las 3 historietas de demostración y las de evaluación (`eval_XX_con_lora` y `eval_XX_sin_lora`). |
| `demostraciones.csv` | Regla, tema y personajes de cada historieta de demostración. |
| `evaluacion_imagen.csv` | CLIPScore y consistencia de los personajes, con y sin LoRA. |
| `experimento_guidance.csv`, `experimento_guidance.png` | Efecto de `guidance_scale` (5; 7,5 y 10). |
| `resultados.json` | Resumen de todas las métricas y del ROI. |

### Qué revisar

- **Texto:** en la tabla de la parte 3.4, el modelo afinado debería superar al base en *formato completo* y sobre todo en *regla correcta*. Los códigos R01 a R30 solo existen en el dataset, así que el modelo base no puede acertarlos.
- **Imagen:** con la LoRA, la *similitud con las referencias* y la *consistencia de Ana* deberían subir sin que el CLIPScore baje mucho.
- **Historietas:** páginas de 6 viñetas con globos de diálogo, la lección y una pregunta de repaso, con tildes y signos ¿ ¡ bien dibujados.
- **Prueba:** las historietas del modo de prueba **no sirven para juzgar la calidad**, porque el modelo de texto se entrena solo 5 pasos y puede usar guiones de referencia. La prueba solo confirma que el pipeline corre de punta a punta.

Después de la corrida completa hay que completar en el notebook las celdas marcadas con *"Análisis (completar tras la ejecución)"* y las *Conclusiones*, con las cifras obtenidas.

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `modal: command not found` | Instalar con `pip install modal` y abrir una terminal nueva. |
| Error de autenticación | Ejecutar `modal setup` otra vez. |
| La corrida se detiene por falta de créditos | Revisar el saldo en el panel de Modal (*Usage*). |
| Una celda falla | El notebook ejecutado guarda el error en la celda correspondiente; bajarlo con `modal volume get` y revisarlo. Lo avanzado hasta ese punto queda guardado. |
| Ya existe un volumen `historietas-salidas` con otro uso | Cambiar el nombre en `modal_app.py` (`modal.Volume.from_name(...)`) y en los comandos de este README. |
