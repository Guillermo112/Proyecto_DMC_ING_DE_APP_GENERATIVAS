# Datos del proyecto

Dataset para el fine-tuning del modelo de texto que convierte un pedido en el guion de una historieta de capacitación en ciberseguridad de 6 viñetas.

## Archivos

| Archivo | Contenido |
|---|---|
| `reglas.json` | Catálogo de 30 reglas de ciberseguridad (R01 a R30) con señales, acción correcta y referencias (ISO/IEC 27002:2022, PCI DSS v4.0.1 12.6.3.1, INCIBE). |
| `prompt_sistema.txt` | Instrucción de sistema que recibe el modelo en cada pedido. |
| `casos.json` | Especificación de los 200 casos: regla, canal, público, persuasión, estructura, presencia del estafador, estilo del pedido y partición. |
| `partes/parte_01.json` … `parte_08.json` | Guiones redactados, 25 por archivo. |
| `dataset_historietas.jsonl` | Los 200 ejemplos en formato de conversación (system, user, assistant), con su partición. |
| `train.jsonl`, `val.jsonl`, `test.jsonl` | Los mismos ejemplos separados en 160, 20 y 20. |
| `dataset_historietas_legible.json` | Los guiones con sangría, para revisión manual. |
| `ejemplo_guion.json` | Guion de referencia usado para fijar el formato. |

## Convenciones

- El nombre del banco figura como `{BANCO}`; el notebook lo reemplaza antes de entrenar.
- En las escenas, `[ANA]` y `[PESCADOR]` son marcadores que el pipeline reemplaza por la palabra clave de la LoRA y por la descripción fija de cada personaje.
- Las escenas están en inglés (máximo 22 palabras, sin textos legibles) porque las lee el modelo de difusión; los diálogos están en español (máximo 90 caracteres, de 1 a 2 por viñeta).
- La historia sigue seis momentos: el engaño se prepara, el ataque llega, Ana duda o casi cae, detecta las señales, actúa bien y la viñeta 6 cierra con la lección del Narrador.
- Ana aparece en al menos 3 viñetas. Ana y El Pescador comparten escena solo en los engaños presenciales.
- El validador exige ortografía mecánica correcta: signos ¿? y ¡! balanceados, sin comillas dobles ni espacios sobrantes.
- Las particiones de validación y prueba cubren 20 reglas distintas cada una.

## Regenerar y validar

```
python scripts/generar_casos.py       # vuelve a crear casos.json (semilla 42)
python scripts/validar.py             # valida todas las partes
python scripts/construir_dataset.py   # une, valida y genera los .jsonl
```
