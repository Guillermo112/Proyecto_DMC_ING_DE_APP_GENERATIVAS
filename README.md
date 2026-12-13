# Historietas de capacitación en ciberseguridad con IA generativa

Proyecto final del módulo **Ingeniería de Aplicaciones Generativas**, Diploma AI Engineer (DMC).

Un pipeline que recibe un pedido en lenguaje libre, por ejemplo *"haz una historieta sobre el phishing para los cajeros"*, y entrega una historieta de seis viñetas para capacitar al personal de un banco:

1. **Texto:** Qwen3.5-4B, afinado con **QLoRA en Unsloth**, escribe el guion en JSON: escenas, diálogos, la regla del manual del banco y una pregunta de repaso.
2. **Imagen:** Stable Diffusion XL, con una **LoRA DreamBooth en Diffusers**, dibuja las viñetas manteniendo a la misma protagonista (Ana).
3. **Maquetación:** Pillow arma la página final con globos de diálogo, la lección y la pregunta.

![Diagrama de arquitectura](docs/arquitectura.svg)

## Versiones

| Versión | Carpeta | Qué cambia |
|---|---|---|
| **v3 (más reciente)** | [`ejecucion_modal_v3/`](ejecucion_modal_v3/README.md) | Personajes del kit visual de Banco Nova (Sofía y El Pescador) con una LoRA cada uno, estilo del kit asegurado con un IP-Adapter, 296 guiones y 46 reglas. |
| v2 | [`ejecucion_modal/`](ejecucion_modal/README.md) | Protagonista Ana generada con SDXL, 200 guiones y 30 reglas. Lo que sigue en este README describe la v2. |

Las dos carpetas se ejecutan igual en Modal: `cd` a la carpeta y `modal run --detach modal_app.py --prueba`. Cada una tiene su propio README con instrucciones y resultados esperados.

## Contenido del repositorio (v2)

| Ruta | Contenido |
|---|---|
| [`ejecucion_modal/README.md`](ejecucion_modal/README.md) | **Instrucciones paso a paso** para ejecutar el proyecto en Modal y resultados esperados. |
| [`ejecucion_modal/historietas_ciberseguridad_v2.ipynb`](ejecucion_modal/historietas_ciberseguridad_v2.ipynb) | Notebook principal: datos, fine-tuning de texto y de imagen, pipeline, evaluación y ROI. |
| [`ejecucion_modal/modal_app.py`](ejecucion_modal/modal_app.py) | Script que ejecuta el notebook en una GPU L4 de Modal. |
| `ejecucion_modal/datos/` | Dataset de 200 guiones (160 de entrenamiento, 20 de validación y 20 de prueba), catálogo de 30 reglas y su documentación en `LEEME.md`. |
| `ejecucion_modal/scripts/` | Generación, validación y construcción del dataset. |
| `docs/` | Diagrama de arquitectura en SVG y PNG. |

## Ejecución

### Opción A: Modal (recomendada)

Las instrucciones completas están en [`ejecucion_modal/README.md`](ejecucion_modal/README.md). En resumen:

```
pip install modal
modal setup
cd ejecucion_modal
modal run --detach modal_app.py --prueba   # recorrido rápido para detectar errores
modal run --detach modal_app.py            # corrida completa (~3 h, ~US$4 dentro de los créditos gratis)
```

### Opción B: Google Colab

1. Subir la carpeta `ejecucion_modal/` a Google Drive con el nombre `historietas-ciberseguridad-v2`. También se puede indicar la URL de este repositorio en la variable `REPO_URL` del notebook, que lo clona y encuentra los datos solo.
2. Abrir el notebook en Google Colab y elegir una GPU **L4** o **A100**. En una T4 no alcanza la RAM del sistema (12,7 GB) para SDXL.
3. Ejecutar todo. La primera celda instala Unsloth y Diffusers y se detiene; luego usar *Entorno de ejecución → Reiniciar sesión y ejecutar todo*.

Con `MODO_PRUEBA = True` el notebook hace un recorrido rápido (25–40 minutos) para detectar errores; con `False` hace la corrida completa (unas 3 horas en una L4). Las salidas quedan en `salidas/` (o `salidas_prueba/`): adaptadores LoRA, historietas en PNG, métricas en CSV y `resultados.json`. Con `ENTRENAR_TEXTO = False` y `ENTRENAR_IMAGEN = False` se reutilizan los adaptadores ya entrenados.

Para generar una historieta nueva después de la corrida: `crear_historieta("historieta sobre códigos QR falsos en las agencias")`.

## Datos

El dataset de texto tiene 200 guiones propios en formato de conversación (`system`, `user`, `assistant`), cada uno asociado a una regla del catálogo `datos/reglas.json` (R01 a R30), con referencias a ISO/IEC 27002:2022, PCI DSS v4.0.1 (requisito 12.6.3.1) y el kit de concienciación de INCIBE. El nombre del banco es ficticio y figura como `{BANCO}`; el notebook lo reemplaza antes de entrenar.

Para validar o regenerar el dataset:

```
cd ejecucion_modal
python scripts/validar.py            # 200 guiones revisados, 0 con errores
python scripts/construir_dataset.py
```

## Decisiones de diseño

| Tema | Decisión |
|---|---|
| Estructura de la historia | 6 viñetas: el engaño se prepara, el ataque llega, Ana duda o casi cae, detecta las señales, actúa bien y cierre con la lección. |
| Fine-tuning de texto | QLoRA en 4 bits sobre atención completa, atención lineal y MLP; `train_on_responses_only` para calcular la pérdida solo sobre el guion. Se comparan tres configuraciones de r, alpha y learning rate, y se elige la de menor pérdida de validación. |
| Validación del guion | Cada guion pasa 14 comprobaciones (formato, ortografía, presencia de Ana, lección final, sin repeticiones). Si falla, se genera otro con muestreo, hasta 4 intentos. |
| Consistencia de Ana | LoRA DreamBooth entrenada con retratos generados por SDXL y seleccionados con CLIP; se aplica solo en las viñetas donde ella aparece, con rasgos fijos (lentes redondos, moño, blazer). |
| Consistencia de El Pescador | Rostro oculto por diseño (capucha, lentes oscuros, mascarilla) y prompt negativo propio, para que no herede rasgos de Ana. |
| Composición | Prompt de escena única, negativo contra viñetas múltiples y texto, un encuadre distinto por viñeta y espacio libre arriba para los globos. |
| Texto en la página | Lo dibuja Pillow y no SDXL, que deforma las letras. La fuente se verifica para que tildes, ñ, ¿ y ¡ se vean siempre. |

## Evaluación

| Componente | Métrica |
|---|---|
| Texto | Formato completo, ortografía, lección final, regla correcta (códigos propios del manual), ROUGE-L de diálogos y lección, tiempo por guion; modelo base frente a afinado. |
| Imagen | CLIPScore entre escena e imagen, consistencia de Ana y de El Pescador entre viñetas y similitud de Ana con sus imágenes de referencia; con y sin LoRA. |
| Hiperparámetros | Pérdida de validación por configuración de LoRA de texto (r, alpha, learning rate) y efecto de `guidance_scale`. |
| Negocio | Costo por historieta frente al proceso manual, ROI a 12 meses y meses de recuperación. |

## Tecnologías

Python · Hugging Face Transformers · Unsloth · PEFT (LoRA/QLoRA) · TRL · Diffusers · CLIP · Pillow · Modal / Google Colab

## Equipo

Angela, Carlos, Guillermo, Ignacio, Wilder y William. Docente: Angelo Castillo Meca.

## Licencia

Ver [LICENSE](LICENSE).
