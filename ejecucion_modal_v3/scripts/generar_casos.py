"""Genera las 200 especificaciones de casos (datos/casos.json) a partir del catálogo de reglas.

Cada caso fija la regla, el canal, el público, el truco de persuasión, la estructura de la
historieta, si aparece el estafador y el estilo del pedido. La partición train/val/test se
asigna aquí para que sea reproducible: val y test cubren 20 reglas distintas cada uno.
"""
import json
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SEMILLA = 42
TOTAL = 200

PUBLICOS = [
    "cajeros de ventanilla", "asesores de banca personal", "operadores de call center",
    "personal de TI", "gerentes de agencia", "practicantes", "equipo de back office",
    "ejecutivos de banca empresa", "personal nuevo", "todo el personal",
]
PERSUASION = ["urgencia", "autoridad", "premio", "miedo", "curiosidad", "confianza", "pedido de ayuda"]
ESTILOS = ["breve", "con_publico", "detallado", "informal", "solo_tema", "con_canal"]


def main():
    destino = RAIZ / "datos" / "casos.json"
    if destino.exists() and "--forzar" not in sys.argv:
        sys.exit("casos.json ya existe y es la fuente de los guiones escritos: no se sobrescribe. "
                 "Para agregar casos de reglas nuevas usar ampliar_casos.py; para rehacerlo, --forzar.")
    rng = random.Random(SEMILLA)
    reglas = json.loads((RAIZ / "datos" / "reglas.json").read_text(encoding="utf-8"))["reglas"]
    reglas = [r for r in reglas if "fuente" not in r]  # R01 a R30; las adaptadas se agregan con ampliar_casos.py

    # 200 casos entre 30 reglas: 20 reglas con 7 casos y 10 con 6.
    ids = [r["id"] for r in reglas]
    extra = set(rng.sample(ids, TOTAL - 6 * len(ids)))
    casos = []
    for regla in reglas:
        n = 7 if regla["id"] in extra else 6
        for _ in range(n):
            casos.append({
                "regla_id": regla["id"],
                "canal": rng.choice(regla["canales"]),
                "publico": rng.choice(PUBLICOS),
                "persuasion": rng.choice(PERSUASION),
                "estructura": "casi_error" if rng.random() < 0.3 else "deteccion",
                "villano_visible": rng.random() < 0.75,
                "estilo_pedido": rng.choice(ESTILOS),
                "split": "train",
            })

    # val y test: un caso de 20 reglas distintas para cada uno.
    por_regla = {}
    for caso in casos:
        por_regla.setdefault(caso["regla_id"], []).append(caso)
    reglas_test = rng.sample(ids, 20)
    reglas_val = rng.sample(ids, 20)
    for rid in reglas_test:
        por_regla[rid][0]["split"] = "test"
    for rid in reglas_val:
        por_regla[rid][1]["split"] = "val"

    rng.shuffle(casos)
    for i, caso in enumerate(casos, start=1):
        caso["id"] = f"H{i:03d}"
    casos = [{"id": c.pop("id"), **c} for c in casos]

    destino.write_text(json.dumps(casos, ensure_ascii=False, indent=1), encoding="utf-8")
    conteo = {s: sum(c["split"] == s for c in casos) for s in ("train", "val", "test")}
    print(f"{len(casos)} casos -> {destino}  {conteo}")


if __name__ == "__main__":
    main()
