# Historietas de capacitación en ciberseguridad con IA generativa (versión 3)

Pipeline que convierte un pedido en lenguaje libre ("haz una historieta sobre el phishing para los cajeros") en una historieta de seis viñetas de Banco Nova para capacitar al personal. Un modelo de lenguaje afinado escribe el guion y un modelo de difusión afinado dibuja las viñetas con los personajes del kit visual del equipo.

Proyecto final del curso Ingeniería de Aplicaciones Generativas, Diploma AI Engineer.

## Arquitectura

```
Pedido en lenguaje libre
        │
        ▼
Qwen3.5-4B + LoRA (Unsloth, QLoRA) ──► guion JSON: 6 viñetas, diálogos, regla del manual, pregunta
        │
        ▼
SDXL + LoRAs de Sofía y El Pescador (Diffusers, DreamBooth) + IP-Adapter de estilo ──► 6 imágenes con el estilo del kit
        │
        ▼
Pillow ──► página 2×3 con globos de diálogo, narrador, logo, lección y pregunta (PNG)
```

## Ejecución en Modal (recomendada)

`modal_app.py` ejecuta el notebook completo en una GPU **L4** de [Modal](https://modal.com), sin Colab ni Google Drive. Cada integrante puede correrlo en su propia cuenta: la app (`historietas-ciberseguridad-v3`) y el volumen (`historietas-salidas-v3`) son por cuenta y no chocan con otras apps que ya tengas.

| Corrida | Tiempo aproximado en L4 | Costo aproximado |
|---|---|---|
| Prueba (`--prueba`) | 30–45 min, más ~5 min la primera vez para construir la imagen | menos de US$1 |
| Completa | ~3,5 h | ~US$5 |

El plan gratuito *Starter* de Modal incluye **US$30 de créditos al mes** (puede pedir registrar una tarjeta). La L4 cuesta unos US$0,80 por hora, más CPU y RAM; ver [modal.com/pricing](https://modal.com/pricing).

```bash
pip install modal
modal setup                                   # una sola vez: inicia sesión en el navegador
cd ejecucion_modal_v3
modal run --detach modal_app.py --prueba      # recorrido rápido para detectar errores
modal run --detach modal_app.py               # corrida completa
modal app logs historietas-ciberseguridad-v3  # ver el avance
modal volume get historietas-salidas-v3 proyecto ./resultados_modal   # bajar los resultados
modal app stop historietas-ciberseguridad-v3  # detener (solo esta app)
```

> **Windows:** si la terminal muestra errores de codificación con las tildes, ejecutar antes `$env:PYTHONUTF8 = "1"` (PowerShell) o `set PYTHONUTF8=1` (cmd).

Con `--detach` la corrida sigue en Modal aunque se cierre la terminal. El comando lanza la corrida y termina en segundos; desde ese momento se puede cerrar la terminal. Si una corrida se interrumpe, basta con volver a lanzarla: cada etapa terminada quedó guardada en el volumen y se reutiliza. Solo se suben los archivos que el notebook lee: el notebook, `datos/` (train, val, test, prompt de sistema y reglas), `imagenes_sofia/`, `imagenes_pescador/` y `logo.png`. El notebook ejecutado, con todas sus tablas, gráficos e historietas, queda en el volumen como `proyecto/ejecutado_<modo>_<fecha>.ipynb`, y las salidas en `proyecto/salidas/` (o `proyecto/salidas_prueba/`). `resultados_modal/` está en el `.gitignore`: los adaptadores LoRA pesan cientos de MB.

Una segunda corrida en la misma cuenta reutiliza lo ya entrenado gracias a las huellas de cada etapa, y va directo a los casos de uso.

### Resultados esperados

- **Texto:** en la tabla de la parte 3.4, el modelo afinado supera al base en *formato completo* y sobre todo en *regla correcta*, porque los códigos R01 a R46 solo existen en el dataset.
- **Imagen:** viñetas con el estilo del kit de Angela (ilustración vectorial plana, contornos limpios, colores planos), Sofía con traje azul marino y blusa turquesa, y El Pescador con polerón morado y capucha. Con las LoRAs suben la consistencia de cada personaje y su similitud con el kit.
- **Historietas:** tres casos de uso en `salidas/historietas/`, de 6 viñetas con globos de diálogo, la lección y una pregunta de repaso.
- **Prueba:** sus historietas confirman que el pipeline corre de punta a punta, pero no sirven para juzgar la calidad del texto, porque el modelo se entrena solo 5 pasos.

Después de la corrida completa hay que completar en el notebook las celdas marcadas con *"Análisis (completar tras la ejecución)"* y las *Conclusiones*.

### Demo en vivo

Tras la corrida completa, `demo_app.py` genera historietas nuevas a pedido con los modelos ya entrenados, sin reentrenar nada. Los pasos están en [README_DEMO.md](README_DEMO.md).

## Estilo del kit visual

La primera ejecución mostró que el prompt "comic book illustration" hacía que SDXL dibujara cómic americano, con sombreado y rostros semirrealistas, y que ese estilo pesaba más que las LoRAs. Para asegurar el estilo del kit de Angela se hicieron tres cambios:

1. El prompt de cada viñeta describe el estilo del kit ("flat vector cartoon, bold clean outlines, flat colors, no shading"), y las LoRAs se entrenan con la misma frase.
2. El prompt negativo excluye el realismo y el sombreado ("realistic, semi-realistic, 3d render, detailed shading, hatching, heavy shadows…").
3. Un **IP-Adapter** de SDXL (técnica InstantStyle) recibe una imagen del kit como referencia de estilo en **todas** las viñetas, incluidas las que no tienen personajes. La referencia entra solo en la capa de estilo de la UNet, con escala 0,8, y es la del personaje que aparece en la viñeta (la de Sofía si aparecen los dos).

En una prueba previa con las mismas escenas, la escala 0,8 con una referencia por personaje dio el mejor equilibrio: con 1,0 los colores de la referencia teñían la ropa y el fondo, y una referencia con dos personajes hacía aparecer personas de más y mezclaba sus rasgos. Las viñetas con los dos personajes siguen siendo las más difíciles para SDXL; si una sale mal, `redibujar_vineta(caso_1, 3)` la vuelve a dibujar con otra semilla. La escala se cambia con `ESCALA_ESTILO`, y `USAR_ESTILO_KIT = False` vuelve al comportamiento anterior.

## Cambios respecto de la versión 2

| Tema | Versión 2 | Versión 3 |
|---|---|---|
| Protagonista | Ana, generada con SDXL | Sofía, la asesora del kit visual del equipo |
| Banco | Banco Faro, logo dibujado por código | Banco Nova, con el símbolo y la paleta del kit |
| Imágenes de entrenamiento | 30 candidatas generadas por SDXL | 7 imágenes de Sofía y 6 de El Pescador del kit, rellenadas a cuadrado sobre fondo blanco |
| LoRAs de imagen | Una, de la protagonista | Una por personaje; en cada viñeta se activa solo la del personaje que aparece, nunca dos |
| El Pescador | Descripción con rostro oculto | Su diseño del kit (polerón morado con capucha) y su propia LoRA |
| Manos de más | Sin control | Prompt negativo contra manos y brazos extra, una sola acción de manos por escena en los guiones nuevos y `redibujar_vineta` para corregir una viñeta suelta |
| Reglas | 30 propias | 46: se suman 16 adaptadas del catálogo de 200 reglas del equipo (R31 a R46) |
| Dataset | 200 guiones (160/20/20) | 296 guiones (240/28/28) |
| Reutilización | Variables `ENTRENAR_*` manuales | Cada etapa guarda una huella de sus entradas y se reutiliza sola si no cambiaron |
| Casos de uso | Un bucle sobre una lista | Tres celdas, cada una con su pedido y su historieta |
| Estilo | "comic book illustration": sombreado semirrealista | Estilo del kit de Angela: prompt de ilustración vectorial plana, negativo contra el realismo e IP-Adapter de estilo con las imágenes del kit |
| Ejecución | Google Colab | Google Colab o Modal (`modal_app.py`) |

## Estructura del repositorio

```
ejecucion_modal_v3/
├── modal_app.py                          Ejecución del notebook en Modal (GPU L4)
├── historietas_ciberseguridad_v3.ipynb   Notebook único: datos, fine-tuning de texto e imagen, casos de uso, evaluación y ROI
├── README.md
├── logo.png                              Símbolo de Banco Nova (cabecera de cada historieta)
├── imagenes_sofia/                       7 imágenes de Sofía: entrada de su LoRA de imagen
├── imagenes_pescador/                    6 imágenes de El Pescador: entrada de su LoRA de imagen
├── datos/
│   ├── LEEME.md                          Descripción de cada archivo de datos
│   ├── prompt_sistema.txt                Instrucción de sistema del modelo de texto
│   ├── reglas.json                       Catálogo de 46 reglas (R01 a R46) con sus referencias
│   ├── casos.json                        Especificación de los 296 casos y su partición
│   ├── train.jsonl, val.jsonl, test.jsonl  Dataset de fine-tuning: 240, 28 y 28 ejemplos
│   ├── dataset_historietas.jsonl         Los 296 ejemplos juntos, con su partición
│   ├── dataset_historietas_legible.json  Los mismos guiones con sangría, para leerlos
│   ├── ejemplo_guion.json                Guion de referencia del formato
│   ├── partes/parte_01.json … parte_12.json  Guiones fuente, antes de construir el dataset
│   └── fuentes/catalogo_equipo_200_reglas.json  Catálogo del equipo, origen de R31 a R46
└── scripts/
    ├── generar_casos.py                  Creó los 200 casos de las reglas R01 a R30
    ├── ampliar_casos.py                  Agrega casos para reglas nuevas del catálogo
    ├── validar.py                        Valida formato, ortografía y sesgos de las preguntas
    └── construir_dataset.py              Une las partes y genera los .jsonl
```

Lo que el notebook genera al ejecutarse queda en `salidas/` (o `salidas_prueba/` en modo de prueba), que no se sube al repositorio:

| Ruta en `salidas/` | Contenido |
|---|---|
| `lora_texto_r16_lr2e-4/`, `lora_texto_r8_lr2e-4/`, `lora_texto_r32_lr1e-4/` | Adaptadores del modelo de texto, uno por configuración, con su `resultado.json` |
| `lora_imagen_sofia/`, `lora_imagen_pescador/` | LoRAs de imagen de cada personaje |
| `evaluacion_texto/` | Guiones generados por el modelo base y el afinado, y sus métricas |
| `evaluacion_imagen/` | Métricas de imagen y experimento de `guidance_scale` |
| `historietas/` | Historietas en PNG: los tres casos de uso y las de evaluación |
| `casos_de_uso.csv`, `entrenamiento_texto.json`, `perdida_texto.png`, `personajes_antes_despues.png`, `resultados.json` | Tablas, figuras y resumen de resultados |

Cada carpeta de una etapa costosa guarda un `huella.json` con la huella de sus entradas (datos, hiperparámetros, imágenes y código). Si al volver a ejecutar la huella coincide, la etapa se reutiliza; si algo cambió, solo se rehace lo que depende de ese cambio. Con `FORZAR_ENTRENAMIENTO = True` se rehace todo. `MODO_PRUEBA = True` recorre el notebook con pocos datos y pocos pasos para detectar errores, y guarda en `salidas_prueba/` sin tocar los modelos reales.

## Requisitos

- Google Colab con GPU L4 (Colab Pro) o A100. En una T4 estándar la RAM del sistema (12,7 GB) no alcanza para SDXL y su entrenamiento.
- Unos 20 GB libres en Google Drive para modelos y salidas.
- Opcional: un secreto `HF_TOKEN` en Colab con acceso desde el cuaderno, para descargas más rápidas desde Hugging Face.

## Ejecución en Google Colab

El notebook necesita la carpeta completa del proyecto en Google Drive, porque ahí lee los datos y las imágenes y guarda lo entrenado. Hay dos formas de tenerla:

- Desde Drive: subir la carpeta del repositorio a Google Drive (también sirve el `.zip` de GitHub descomprimido) y abrir el notebook desde ahí. El notebook la busca hasta cuatro niveles dentro de Mi unidad, primero por el nombre `historietas-ciberseguridad-v3` y después por su contenido, así que el nombre de la carpeta puede ser otro.
- Desde GitHub: abrir el notebook en Colab con Archivo → Abrir cuaderno → GitHub y escribir la URL del repositorio en la variable `REPO_URL` de la celda de la carpeta del proyecto. El notebook clona el repositorio en `Mi unidad/historietas-ciberseguridad-v3`.

Después:

1. Elegir GPU L4 en Entorno de ejecución → Cambiar tipo de entorno de ejecución.
2. Ejecutar todo. La primera celda instala lo mínimo (Unsloth, que trae Diffusers) y se detiene; después se usa Entorno de ejecución → Reiniciar sesión y ejecutar todo.
3. La primera corrida entrena los tres modelos de texto y las dos LoRAs de imagen, y evalúa todo: entre 3 y 3,5 horas en una L4. Las siguientes reutilizan lo guardado en `salidas/` y van directo a los casos de uso, en unos 20 minutos.
4. La parte 5.1 tiene tres casos de uso, uno por celda: un correo de phishing para cajeros, una llamada al call center que pide el código del SMS y un practicante que quiere pegar reclamos de clientes en una app de IA. Para otro pedido basta con cambiar el texto de una celda; si una viñeta sale con un defecto, `redibujar_vineta(caso_1, 3)` vuelve a dibujar solo esa viñeta.

## Datos

El dataset de texto tiene 296 guiones propios en formato de conversación (system, user, assistant), cada uno asociado a una regla del catálogo `datos/reglas.json`. Las reglas R01 a R30 citan controles de la ISO/IEC 27002:2022, PCI DSS v4.0.1 (requisito 12.6.3.1) y el kit de concienciación de INCIBE. Las reglas R31 a R46 se adaptaron del catálogo de 200 reglas del equipo, eligiendo las dirigidas al personal en las que interviene un estafador y que no repetían una regla anterior; cada una indica su ítem de origen en el campo `fuente`. El catálogo del equipo no se usa directamente como dataset porque sus respuestas siguen una misma plantilla de cuatro viñetas con un solo globo.

Los personajes y el logo provienen del kit visual de Banco Nova elaborado por el equipo en Canva, que incluye contenido generado con IA. Banco Nova es un banco ficticio.

Para validar o regenerar el dataset (Python 3, sin dependencias externas):

```
python scripts/validar.py
python scripts/construir_dataset.py
```

## Evaluación

| Componente | Métrica |
|---|---|
| Texto | Formato completo, ortografía, lección final, regla correcta (códigos propios del manual), ROUGE-L de diálogos y lección, tiempo por guion; modelo base frente a afinado. |
| Imagen | CLIPScore entre escena e imagen, parecido entre viñetas, consistencia de Sofía y de El Pescador y similitud de cada uno con sus imágenes del kit; con y sin LoRAs. |
| Hiperparámetros | Pérdida de validación por configuración de LoRA de texto (r, alpha, learning rate) y efecto de `guidance_scale`. |
| Negocio | Costo por historieta frente al proceso manual, ROI a 12 meses y meses de recuperación. |
