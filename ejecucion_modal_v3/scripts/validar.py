"""Valida los guiones de historieta contra el formato y contra su especificación en casos.json.

Uso:
    python scripts/validar.py                      # valida todas las partes de datos/partes/
    python scripts/validar.py datos/partes/parte_01.json
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOMBRE_PRUEBA = "Banco Nova"  # se usa solo para medir el largo de los textos con {BANCO}
N_VINETAS = 6
MAX_TEXTO = 90
MAX_PALABRAS_ESCENA = 22
MIN_VINETAS_SOFIA = 3
PERSONAJES = {"Sofía", "El Pescador", "Narrador"}
CLAVES = {"titulo", "tema", "regla_id", "leccion", "personajes", "vinetas", "pregunta"}
ENTIDADES_REALES = [
    "BCP", "Interbank", "BBVA", "Scotiabank", "BanBif", "Pichincha", "Mibanco",
    "Banco de la Naci[oó]n", "Falabella", "Ripley", "Yape", "Plin", "Alfin", "Santander",
    "Citibank", "Caja Arequipa", "Caja Huancayo", "Caja Piura", "Caja Sullana", "Caja Cusco",
]
PATRON_REALES = re.compile(r"\b(" + "|".join(ENTIDADES_REALES) + r")\b", re.IGNORECASE)
PATRON_MARCADOR = re.compile(r"\[[^\]]*\]")


def cargar_referencias():
    casos = json.loads((RAIZ / "datos" / "casos.json").read_text(encoding="utf-8"))
    reglas = json.loads((RAIZ / "datos" / "reglas.json").read_text(encoding="utf-8"))["reglas"]
    return {c["id"]: c for c in casos}, {r["id"]: r for r in reglas}


def largo_real(texto):
    return len(texto.replace("{BANCO}", NOMBRE_PRUEBA))


def problemas_ortografia(texto):
    """Reglas mecánicas del español escrito que un lector nota de inmediato."""
    problemas = []
    if texto.count("¿") != texto.count("?"):
        problemas.append("signos ¿? desbalanceados")
    if texto.count("¡") != texto.count("!"):
        problemas.append("signos ¡! desbalanceados")
    if '"' in texto:
        problemas.append("comillas dobles (usar ' o «»)")
    if "  " in texto or texto != texto.strip():
        problemas.append("espacios sobrantes")
    return problemas


def _normalizar(texto):
    return re.sub(r"\W+", " ", str(texto).lower()).strip()


def repetidos(textos):
    vistos = [_normalizar(t) for t in textos]
    return sorted({t for t in vistos if vistos.count(t) > 1})


def nombres_propios(textos):
    """Palabras con mayúscula que no inician oración: los nombres propios que usa la historia."""
    nombres = set()
    for texto in textos:
        for segmento in re.split(r"[.!?¡¿:]\s*", str(texto)):
            for palabra in segmento.split()[1:]:
                limpia = palabra.strip("¿?¡!.,:;'«»()")
                if limpia[:1].isupper() and not limpia.isupper():
                    nombres.add(limpia)
    return nombres


def titulo_en_tipo_oracion(titulo, textos_historia=()):
    """En español solo lleva mayúscula la primera palabra, salvo siglas y nombres propios."""
    propios = {"Sofía", "Pescador", "Narrador", "WhatsApp", "Wi-Fi", "Windows", "{BANCO}"} | nombres_propios(textos_historia)
    for palabra in str(titulo).split()[1:]:
        limpia = palabra.strip("¿?¡!.,:;'«»()")
        if limpia[:1].isupper() and not limpia.isupper() and limpia not in propios:
            return False
    return True


def validar_guion(item, casos, reglas):
    """Devuelve la lista de errores de un elemento {id, pedido, guion}."""
    errores = []
    cid = item.get("id")
    caso = casos.get(cid)
    if caso is None:
        return [f"id desconocido: {cid}"]
    pedido = item.get("pedido")
    if not isinstance(pedido, str) or not pedido.strip():
        errores.append("pedido vacío")
    elif len(pedido) > 300:
        errores.append(f"pedido de {len(pedido)} caracteres (máx. 300)")
    else:
        errores += [f"pedido: {p}" for p in problemas_ortografia(pedido)]
    g = item.get("guion")
    if not isinstance(g, dict):
        return errores + ["guion no es un objeto"]
    if set(g) != CLAVES:
        return errores + [f"claves distintas: {sorted(set(g) ^ CLAVES)}"]

    regla = reglas.get(g["regla_id"])
    if g["regla_id"] != caso["regla_id"]:
        errores.append(f"regla_id {g['regla_id']} != especificada {caso['regla_id']}")
    if regla and g["tema"] != regla["tema"]:
        errores.append(f"tema {g['tema']} != {regla['tema']}")
    if largo_real(g["leccion"]) > 160:
        errores.append("leccion demasiado larga (máx. 160)")
    for nombre in ("titulo", "leccion"):
        errores += [f"{nombre}: {p}" for p in problemas_ortografia(g[nombre])]
    if len(g["titulo"].split()) > 6:
        errores.append("titulo de más de 6 palabras")
    textos_historia = [d.get("texto", "") for v in g["vinetas"] if isinstance(v, dict) for d in v.get("dialogos", [])]
    if not titulo_en_tipo_oracion(g["titulo"], textos_historia):
        errores.append("titulo con mayúsculas que no son inicial, sigla ni nombre propio")

    vinetas = g["vinetas"]
    if not isinstance(vinetas, list) or len(vinetas) != N_VINETAS:
        return errores + [f"no tiene exactamente {N_VINETAS} viñetas"]
    hablantes, con_sofia, con_pescador = set(), 0, 0
    for i, v in enumerate(vinetas, start=1):
        if v.get("n") != i:
            errores.append(f"viñeta {i}: n={v.get('n')}")
        escena = v.get("escena", "")
        palabras = len(escena.split())
        if palabras > MAX_PALABRAS_ESCENA:
            errores.append(f"viñeta {i}: escena de {palabras} palabras")
        if re.search(r"[ñ¿¡áéíóú]", escena):
            errores.append(f"viñeta {i}: escena no parece estar en inglés")
        if re.search(r'["«»]', escena):
            errores.append(f"viñeta {i}: escena con comillas (pide texto legible en la imagen)")
        for marcador in PATRON_MARCADOR.findall(escena):
            if marcador not in ("[SOFIA]", "[PESCADOR]"):
                errores.append(f"viñeta {i}: marcador desconocido {marcador}")
        con_sofia += "[SOFIA]" in escena
        con_pescador += "[PESCADOR]" in escena
        dialogos = v.get("dialogos", [])
        if not 1 <= len(dialogos) <= 2:
            errores.append(f"viñeta {i}: {len(dialogos)} diálogos")
        for d in dialogos:
            quien, texto = d.get("personaje"), d.get("texto", "")
            if quien not in PERSONAJES:
                errores.append(f"viñeta {i}: personaje {quien}")
            hablantes.add(quien)
            if not texto.strip():
                errores.append(f"viñeta {i}: diálogo vacío")
            elif largo_real(texto) > MAX_TEXTO:
                errores.append(f"viñeta {i}: diálogo de {largo_real(texto)} caracteres")
            errores += [f"viñeta {i}: {p}" for p in problemas_ortografia(texto)]
    for nombre, textos in (("diálogos", [d.get("texto", "") for v in vinetas for d in v.get("dialogos", [])]),
                           ("escenas", [v.get("escena", "") for v in vinetas])):
        if repetidos(textos):
            errores.append(f"{nombre} repetidos: {repetidos(textos)[:2]}")
    if con_sofia < MIN_VINETAS_SOFIA:
        errores.append(f"[SOFIA] aparece en menos de {MIN_VINETAS_SOFIA} viñetas")
    if not any(d.get("personaje") == "Narrador" for d in vinetas[-1].get("dialogos", [])):
        errores.append("la última viñeta no tiene la lección del Narrador")
    aparece_villano = con_pescador > 0 or "El Pescador" in hablantes
    if caso["villano_visible"] and not aparece_villano:
        errores.append("debía aparecer El Pescador")
    if not caso["villano_visible"] and aparece_villano:
        errores.append("no debía aparecer El Pescador")
    esperados = ["Sofía"] + (["El Pescador"] if aparece_villano else [])
    if g["personajes"] != esperados:
        errores.append(f"personajes {g['personajes']} != {esperados}")

    p = g["pregunta"]
    opciones = p.get("opciones", [])
    if len(opciones) != 3 or [o[:3] for o in opciones] != ["A) ", "B) ", "C) "]:
        errores.append("la pregunta no tiene opciones 'A) ', 'B) ', 'C) '")
    if p.get("respuesta") not in ("A", "B", "C"):
        errores.append("respuesta no es A, B o C")
    if repetidos([o[3:] for o in opciones]):
        errores.append("opciones de la pregunta repetidas")
    if not p.get("texto", "").strip():
        errores.append("pregunta sin texto")
    for texto in [p.get("texto", "")] + list(opciones):
        errores += [f"pregunta: {x}" for x in problemas_ortografia(texto)]

    todo = json.dumps(item, ensure_ascii=False)
    if PATRON_REALES.search(todo):
        errores.append(f"menciona una entidad real: {PATRON_REALES.search(todo).group(0)}")
    return errores


def validar_archivos(rutas):
    casos, reglas = cargar_referencias()
    total, malos, items = 0, 0, []
    for ruta in rutas:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        for item in datos:
            total += 1
            errores = validar_guion(item, casos, reglas)
            if errores:
                malos += 1
                print(f"{Path(ruta).name} {item.get('id')}: " + "; ".join(errores))
            items.append(item)
    pedidos = [i.get("pedido", "").strip().lower() for i in items]
    repetidos = {p for p in pedidos if pedidos.count(p) > 1}
    for p in repetidos:
        print(f"pedido repetido: {p[:70]}")
    titulos = [i.get("guion", {}).get("titulo", "").strip().lower() for i in items]
    titulos_rep = {t for t in titulos if titulos.count(t) > 1}
    for t in titulos_rep:
        print(f"titulo repetido: {t}")
    posiciones, limite = posicion_por_largo(items)
    print(f"{total} guiones revisados, {malos} con errores, {len(repetidos)} pedidos repetidos, "
          f"{len(titulos_rep)} títulos repetidos; la correcta es la opción más larga en {posiciones['más larga']}, "
          f"la intermedia en {posiciones['intermedia']} y la más corta en {posiciones['más corta']} (máximo {limite})")
    sin_pista = all(n <= limite for n in posiciones.values())
    return malos == 0 and not repetidos and not titulos_rep and sin_pista, items


def posicion_por_largo(items):
    """Cuántas veces la respuesta correcta es la opción más larga, la intermedia o la más corta.

    Si una de esas posiciones gana con frecuencia, se acierta la pregunta sin leer la historieta (y el
    modelo aprende esa pista). Por azar, con tres opciones, cada posición toca un tercio de las veces;
    se admite hasta la media más dos desviaciones estándar de una binomial(n, 1/3). Las preguntas con
    opciones de igual largo no cuentan para ninguna posición.
    """
    posiciones = {"más larga": 0, "intermedia": 0, "más corta": 0}
    for item in items:
        p = item.get("guion", {}).get("pregunta", {})
        opciones, respuesta = p.get("opciones", []), p.get("respuesta")
        if len(opciones) != 3 or respuesta not in ("A", "B", "C"):
            continue
        largos = [len(o[3:]) for o in opciones]
        if len(set(largos)) < 3:
            continue
        orden = sorted(largos)
        posicion = ("más corta", "intermedia", "más larga")[orden.index(largos["ABC".index(respuesta)])]
        posiciones[posicion] += 1
    n = len(items)
    return posiciones, int(n / 3 + 2 * (n * (1 / 3) * (2 / 3)) ** 0.5)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rutas = sys.argv[1:] or sorted((RAIZ / "datos" / "partes").glob("parte_*.json"))
    ok, _ = validar_archivos(rutas)
    sys.exit(0 if ok else 1)
