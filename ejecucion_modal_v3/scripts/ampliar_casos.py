"""Agrega a datos/casos.json las especificaciones de las reglas del catálogo que aún no tienen casos.

Los casos existentes no se tocan (mantienen su id y su split). Cada regla nueva recibe
CASOS_POR_REGLA casos con las mismas distribuciones de generar_casos.py; uno de ellos va a
validación o a prueba, alternando entre reglas, para que ambos conjuntos midan también las
reglas nuevas.
"""
import json
import random
from pathlib import Path

from generar_casos import ESTILOS, PERSUASION, PUBLICOS

RAIZ = Path(__file__).resolve().parent.parent
SEMILLA = 2026
CASOS_POR_REGLA = 6


def main():
    rng = random.Random(SEMILLA)
    reglas = json.loads((RAIZ / "datos" / "reglas.json").read_text(encoding="utf-8"))["reglas"]
    ruta = RAIZ / "datos" / "casos.json"
    casos = json.loads(ruta.read_text(encoding="utf-8"))
    con_casos = {c["regla_id"] for c in casos}
    nuevas = [r for r in reglas if r["id"] not in con_casos]

    siguiente = max(int(c["id"][1:]) for c in casos) + 1
    agregados = []
    for k, regla in enumerate(nuevas):
        separado = "test" if k % 2 == 0 else "val"
        for j in range(CASOS_POR_REGLA):
            agregados.append({
                "regla_id": regla["id"],
                "canal": rng.choice(regla["canales"]),
                "publico": rng.choice(PUBLICOS),
                "persuasion": rng.choice(PERSUASION),
                "estructura": "casi_error" if rng.random() < 0.3 else "deteccion",
                "villano_visible": rng.random() < 0.75,
                "estilo_pedido": rng.choice(ESTILOS),
                "split": separado if j == 0 else "train",
            })
    rng.shuffle(agregados)
    for i, caso in enumerate(agregados, start=siguiente):
        casos.append({"id": f"H{i:03d}", **caso})

    ruta.write_text(json.dumps(casos, ensure_ascii=False, indent=1), encoding="utf-8")
    conteo = {s: sum(c["split"] == s for c in casos) for s in ("train", "val", "test")}
    print(f"{len(nuevas)} reglas nuevas, {len(agregados)} casos agregados; total {len(casos)} {conteo}")


if __name__ == "__main__":
    main()
