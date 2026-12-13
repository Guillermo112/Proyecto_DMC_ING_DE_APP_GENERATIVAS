# Datos del proyecto

Dataset para el fine-tuning del modelo de texto que convierte un pedido en el guion de una historieta de capacitación en ciberseguridad de 6 viñetas.

## Archivos

| Archivo | Contenido |
|---|---|
| `reglas.json` | Catálogo de 46 reglas de ciberseguridad (R01 a R46) con señales, acción correcta y referencias (ISO/IEC 27002:2022, PCI DSS v4.0.1 12.6.3.1, INCIBE). Las reglas R31 a R46 indican en `fuente` el ítem del catálogo del equipo del que se adaptaron. |
| `fuentes/catalogo_equipo_200_reglas.json` | Catálogo de 200 reglas preparado por el equipo, en 20 categorías. Es la fuente de las reglas R31 a R46. |
| `prompt_sistema.txt` | Instrucción de sistema que recibe el modelo en cada pedido. |
| `casos.json` | Especificación de los 296 casos: regla, canal, público, persuasión, estructura, presencia del estafador, estilo del pedido y partición. |
| `partes/parte_01.json` … `parte_12.json` | Guiones redactados: 25 por archivo en las partes 1 a 8 (reglas R01 a R30) y 24 en las partes 9 a 12 (reglas R31 a R46). |
| `dataset_historietas.jsonl` | Los 296 ejemplos en formato de conversación (system, user, assistant), con su partición. |
| `train.jsonl`, `val.jsonl`, `test.jsonl` | Los mismos ejemplos separados en 240, 28 y 28. |
| `dataset_historietas_legible.json` | Los guiones con sangría, para revisión manual. |
| `ejemplo_guion.json` | Guion de referencia usado para fijar el formato. |

## Convenciones

- El nombre del banco figura como `{BANCO}`; el notebook lo reemplaza antes de entrenar.
- En las escenas, `[SOFIA]` y `[PESCADOR]` son marcadores que el pipeline reemplaza por la palabra clave de la LoRA y por la descripción fija de cada personaje.
- Las escenas están en inglés (máximo 22 palabras, sin textos legibles) porque las lee el modelo de difusión; los diálogos están en español (máximo 90 caracteres, de 1 a 2 por viñeta).
- En los guiones de las reglas R31 a R46 cada escena describe una sola acción de manos por personaje, porque varias acciones simultáneas hacen que el modelo de difusión dibuje manos de más.
- La historia sigue seis momentos: el engaño se prepara, el ataque llega, Sofía duda o casi cae, detecta las señales, actúa bien y la viñeta 6 cierra con la lección del Narrador.
- Sofía aparece en al menos 3 viñetas.
- El validador exige ortografía mecánica correcta: signos ¿? y ¡! balanceados, sin comillas dobles ni espacios sobrantes.
- Validación y prueba tienen 28 casos cada una: uno por regla en 20 de las reglas R01 a R30 y uno por regla en 8 de las reglas R31 a R46.

## Regenerar y validar

```
python scripts/ampliar_casos.py       # agrega casos para las reglas del catálogo que aún no tienen
python scripts/validar.py             # valida todas las partes
python scripts/construir_dataset.py   # une, valida y genera los .jsonl
```

`casos.json` es la fuente de los guiones ya escritos: `generar_casos.py`, que creó los 200 casos de las reglas R01 a R30, se niega a sobrescribirlo salvo con `--forzar`.
