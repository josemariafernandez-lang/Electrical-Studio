"""Referencias cruzadas: bajo cada bobina o temporizador, qué contactos tiene asociados y dónde están (hoja.columna+fila, por ejemplo
«1.C2»: hoja 1, columna C, fila 2). Se calculan al pulsar «Actualizar» y se guardan en la bobina (`xref`: [[símbolo, texto, bornes], ...]);
al dibujar solo se leen, así mover un contacto no obliga a recalcular nada."""
from model import GRID, PAPERS
from cajetin import BAND
from model import LINKED, TIMED, TYPES, term_names

BOBINAS = frozenset(k for k in LINKED if TYPES[k]["kind"] in ("load", "bistable"))                    # bobinas, temporizadores y demás cargas
CONTACTOS = frozenset(k for k in LINKED if k.startswith("CONT_") or k in TIMED)                       # los que la bobina acciona


def simbolos(tipo):
    """Símbolo con el que un contacto sale en la tabla (uno solo): «NA», «NC», «CO» (el conmutado, con su barra gruesa sobre la cuchilla) o «NAP»
    (los contactos de potencia, `CONT_P2`, `CONT_P3` y `CONT_P4`: un NA con un arco sobre la patilla derecha)."""
    if tipo.startswith("CONT_P"):
        return ["NAP"]
    if tipo.endswith("CO"):
        return ["CO"]
    return ["NC" if tipo.endswith("NC") else "NA"]


def bornes(c):
    """Números de los terminales del contacto («13-14», «11-12-14»); los de potencia no los llevan."""
    return "" if c["type"].startswith("CONT_P") else "-".join(term_names(c))


def zona(hoja, x, y):
    """Columna y fila del marco de la hoja en las que cae el punto (x, y): «C2». Vacío si la hoja no tiene marco."""
    if not hoja.titleblock:
        return ""
    columnas, filas = PAPERS[hoja.paper]["refs"]
    ancho, alto = (n * GRID for n in PAPERS[hoja.paper]["cells"])
    ci = min(columnas - 1, max(0, int((x - BAND) // ((ancho - 2 * BAND) / columnas))))
    fi = min(filas - 1, max(0, int((y - BAND) // ((alto - 2 * BAND) / filas))))
    return f"{chr(ord('A') + ci)}{fi + 1}"


def calcula(doc):
    """Recalcula las referencias de las bobinas de las hojas con «Habilitar referencias cruzadas» (las demás quedan sin ellas). Los contactos
    se buscan en todo el proyecto. Devuelve cuántas bobinas tienen contactos."""
    contactos = {}
    for hoja in doc.sheets:
        n = doc.numero_hoja(hoja) or hoja.name                # una hoja fuera del índice se cita por su nombre
        for c in sorted((c for c in hoja.comps if c["type"] in CONTACTOS and c["label"]), key=lambda c: (c["y"], c["x"])):
            texto = f"{n}.{zona(hoja, c['x'], c['y'])}" if hoja.titleblock else str(n)
            contactos.setdefault(c["label"], []).extend([s, texto, bornes(c)] for s in simbolos(c["type"]))
    con = 0
    for hoja in doc.sheets:
        for c in hoja.comps:
            if c["type"] not in BOBINAS:
                continue
            lista = contactos.get(c["label"]) if hoja.referencias else None
            c.pop("xref_off", None)                       # al actualizar, las tablas vuelven a su sitio
            if lista:
                c["xref"] = [list(f) for f in lista]
                con += 1
            else:
                c.pop("xref", None)
    return con
