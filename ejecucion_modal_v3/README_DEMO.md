# Demo en vivo: generar una historieta y descargarla

Usa solo los modelos **ya entrenados** del volumen `historietas-salidas-v3`. No entrena nada.

| Archivo | Dónde corre | Qué hace |
|---|---|---|
| `demo_app.py` | Modal (GPU L4) | Carga los modelos una vez y genera historietas |
| `pedir.py` | Tu PC | Envía el pedido y descarga el PNG |

Modelos que carga: Qwen3.5-4B + el adaptador de texto con menor pérdida de validación (`r16_lr2e-4`), y SDXL + las LoRAs de Sofía y El Pescador. Los modelos base se descargan de Hugging Face la primera vez y quedan en el volumen `historietas-cache-hf`.

## Requisitos (una sola vez)

- Python en tu PC. No necesitas GPU.
- La cuenta de Modal donde se entrenaron los modelos, con créditos.

```powershell
pip install modal
modal setup          # inicia sesión en el navegador
modal volume ls historietas-salidas-v3 proyecto/salidas   # deben aparecer las carpetas lora_*
```

## Preparar (una vez, idealmente el día anterior)

En PowerShell, desde la carpeta `ejecucion_modal_v3`:

```powershell
$env:PYTHONUTF8 = "1"
modal deploy demo_app.py
python pedir.py --calentar     # la primera vez descarga los modelos base: tarda varios minutos
```

Repite `modal deploy` solo si cambias `demo_app.py` o el notebook.

## El día de la demostración

Unos 10 minutos antes:

```powershell
$env:PYTHONUTF8 = "1"
python pedir.py --calentar
```

En vivo:

```powershell
python pedir.py "Haz una historieta sobre el phishing para los cajeros de ventanilla."
```

El PNG queda en `resultados_demo\` y se abre solo. En la corrida completa, cada historieta tardó entre 91 y 134 segundos con los modelos ya cargados.

- Los mejores pedidos nombran el **riesgo** y el **público**: "... sobre *llamadas falsas que piden el código SMS* para *el call center*".
- El mismo pedido repite el mismo guion. `--semilla 7` cambia los dibujos (útil si una viñeta sale con un defecto); el guion no cambia si el primer intento fue válido.
- La GPU se apaga tras **20 minutos** sin pedidos. Si pasa, el siguiente pedido espera a que vuelvan a cargar los modelos.

## Volver a descargar historietas

Cada historieta también se guarda en el volumen, aparte de lo entrenado:

```powershell
modal volume ls  historietas-salidas-v3 proyecto/salidas_demo
modal volume get historietas-salidas-v3 proyecto/salidas_demo .\resultados_demo_modal
# las tres de la corrida completa (respaldo por si falla la red):
modal volume get historietas-salidas-v3 proyecto/salidas/historietas .\resultados_modal
```

## Ver el avance y apagar

```powershell
modal app logs historietas-demo-v3     # qué está haciendo (Ctrl+C para salir)
modal app stop historietas-demo-v3     # al terminar: apaga la GPU y retira la demo
```

Después de `stop` hay que volver a ejecutar `modal deploy demo_app.py`.

## Costo

La L4 cuesta cerca de US$0,80 por hora, más CPU y RAM ([modal.com/pricing](https://modal.com/pricing)). Se cobra mientras está encendida, incluidos los 20 minutos de espera.

## Si algo falla

| Mensaje | Qué hacer |
|---|---|
| `Falta el modelo guardado ...` | Estás en otra cuenta o workspace de Modal (`modal profile list`). |
| `App ... not found` | Ejecuta `modal deploy demo_app.py`. |
| Errores de codificación con tildes | `$env:PYTHONUTF8 = "1"` antes del comando. |
| `El modelo no produjo un guion utilizable` | Reformula el pedido con un riesgo y un público concretos. |
