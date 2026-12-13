"""Une las partes validadas y genera el dataset en el formato de conversaciones del taller.

Salidas en datos/:
- dataset_historietas.jsonl: todos los ejemplos, cada uno con su split.
- train.jsonl, val.jsonl y test.jsonl: los mismos ejemplos separados.
- dataset_historietas_legible.json: los guiones con sangría, para revisarlos a mano.

El nombre del banco queda como {BANCO}; el notebook lo reemplaza antes de entrenar.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validar import RAIZ, validar_archivos  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    partes = sorted((RAIZ / "datos" / "partes").glob("parte_*.json"))
    ok, items = validar_archivos(partes)
    if not ok:
        sys.exit("Hay errores: corrígelos antes de construir el dataset.")

    casos = {c["id"]: c for c in json.loads((RAIZ / "datos" / "casos.json").read_text(encoding="utf-8"))}
    ids = [i["id"] for i in items]
    faltan = sorted(set(casos) - set(ids))
    repetidos = sorted({i for i in ids if ids.count(i) > 1})
    if faltan or repetidos:
        sys.exit(f"Faltan {faltan} / repetidos {repetidos}")

    sistema = (RAIZ / "datos" / "prompt_sistema.txt").read_text(encoding="utf-8").strip()
    registros = []
    for item in sorted(items, key=lambda i: i["id"]):
        caso = casos[item["id"]]
        registros.append({
            "id": item["id"],
            "split": caso["split"],
            "categoria": item["guion"]["tema"],
            "regla_id": item["guion"]["regla_id"],
            "conversations": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": item["pedido"].strip()},
                {"role": "assistant", "content": json.dumps(item["guion"], ensure_ascii=False)},
            ],
        })

    datos = RAIZ / "datos"
    escribir_jsonl(datos / "dataset_historietas.jsonl", registros)
    for split in ("train", "val", "test"):
        escribir_jsonl(datos / f"{split}.jsonl", [r for r in registros if r["split"] == split])
    legible = [{"id": i["id"], "pedido": i["pedido"], "guion": i["guion"]} for i in sorted(items, key=lambda i: i["id"])]
    (datos / "dataset_historietas_legible.json").write_text(
        json.dumps(legible, ensure_ascii=False, indent=2), encoding="utf-8")

    largos = [len(r["conversations"][2]["content"]) for r in registros]
    print(f"{len(registros)} ejemplos: {dict(Counter(r['split'] for r in registros))}")
    print(f"temas: {len(set(r['categoria'] for r in registros))}, reglas: {len(set(r['regla_id'] for r in registros))}")
    print(f"respuesta del guion: promedio {sum(largos) // len(largos)} caracteres, máximo {max(largos)}")
    print(f"respuestas correctas: {dict(Counter(i['guion']['pregunta']['respuesta'] for i in items))}")


def escribir_jsonl(ruta, registros):
    with ruta.open("w", encoding="utf-8") as f:
        for r in registros:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
