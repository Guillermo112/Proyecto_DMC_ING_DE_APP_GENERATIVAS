"""Pide una historieta a la demo desplegada en Modal y la descarga a resultados_demo/.

Uso (antes: modal deploy demo_app.py):
    python pedir.py --calentar
    python pedir.py "Haz una historieta sobre el phishing para los cajeros de ventanilla."
    python pedir.py "..." --semilla 7      # mismo guion, otros dibujos
"""

import argparse
import os
import time
from pathlib import Path

import modal

parser = argparse.ArgumentParser(description="Genera una historieta en Modal y la descarga.")
parser.add_argument("pedido", nargs="?", help="pedido en lenguaje libre, entre comillas")
parser.add_argument("--semilla", type=int, default=42, help="cambia los dibujos (por defecto 42)")
parser.add_argument("--calentar", action="store_true", help="solo enciende la GPU y carga los modelos")
args = parser.parse_args()
if not args.calentar and not args.pedido:
    parser.error("escribe un pedido entre comillas, o usa --calentar")

generador = modal.Cls.from_name("historietas-demo-v3", "Generador")()
inicio = time.time()

if args.calentar:
    print("Encendiendo la GPU y cargando los modelos...")
    print(generador.listo.remote(), f"({time.time() - inicio:.0f} s)")
else:
    print("Generando la historieta...")
    r = generador.generar.remote(args.pedido, args.semilla)
    carpeta = Path(__file__).parent / "resultados_demo"
    carpeta.mkdir(exist_ok=True)
    ruta = carpeta / r["nombre"]
    ruta.write_bytes(r["png"])
    print(f"Título: {r['titulo']}  |  Regla: {r['regla']}")
    if r["fallas"]:
        print(f"Aviso: el guion no aprueba {r['fallas']}")
    print(f"Generada en {r['segundos']} s (espera total {time.time() - inicio:.0f} s)")
    print(f"Guardada en {ruta}")
    if hasattr(os, "startfile"):  # Windows: abre la imagen
        os.startfile(ruta)
