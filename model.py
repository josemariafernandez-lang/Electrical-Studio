"""Modelo de datos del editor de esquemas eléctricos.

Un proyecto contiene componentes (símbolos con terminales) y cables
(segmentos ortogonales). Todo se guarda en JSON.
"""
import re
import json
import copy
import datetime
import math

APP_NAME = "Electrical Studio"
APP_VERSION = "0.1.0"          # mayor.menor.parche: 0.x mientras el programa esté en desarrollo
APP_AUTHOR = "José María Fernández Olmo"
APP_EMAIL = "josemaria.fernandez@fpelarenal.es"
APP_YEAR = "2026"
APP_LICENSE = "PolyForm Noncommercial License 1.0.0"
APP_LICENSE_URL = "https://polyformproject.org/licenses/noncommercial/1.0.0"
FORMAT_VERSION = 9
GRID = 20

# Tamaños de hoja (horizontales). «cells» son las cuadrículas (columnas, filas) que caben
# dentro de los márgenes y «cell_mm» lo que mide cada una en el papel. El ancho útil se
# reparte en un número entero de cuadrículas casi cuadradas, de unos 3 mm.
MARGIN_MM = dict(left=20, top=10, right=10, bottom=10)
PAPERS = {
    "A4": dict(name="A4 horizontal", mm=(297, 210), cells=(89, 63),
               cell_mm=(297 - 20 - 10) / 89, refs=(8, 5)),
    "A3": dict(name="A3 horizontal", mm=(420, 297), cells=(130, 92),
               cell_mm=(420 - 20 - 10) / 130, refs=(12, 8)),
}
DEFAULT_PAPER = "A4"

# Datos del proyecto que rellenan el cajetín.
INFO_KEYS = ("title", "company", "author", "verifier", "date_drawn", "date_checked",
             "version")


MODBUS_SENTIDOS = ("entrada", "salida")     # de la instalación al esquema / del esquema a la instalación
MODBUS_HUECOS = {"entradas": 16, "salidas": 16, "ana_entradas": 4, "ana_salidas": 4}   # huecos de cada bloque


def default_modbus():
    """Qué elemento (por su etiqueta) va en cada hueco de entradas y salidas de la instalación simulada por
    Modbus TCP. El hueco n de un bloque es la dirección n-1 de su tabla."""
    return {k: [""] * n for k, n in MODBUS_HUECOS.items()}


def clean_modbus(d):
    """Configuración Modbus válida a partir de lo que se haya leído de un proyecto."""
    out = default_modbus()
    if not isinstance(d, dict):
        return out
    for k, n in MODBUS_HUECOS.items():
        raw = d.get(k)
        if isinstance(raw, list):
            out[k] = [str(x).strip() if isinstance(x, str) else "" for x in raw[:n]] + [""] * max(0, n - len(raw))
    return out


def default_info(today=True):
    info = {k: "" for k in INFO_KEYS}
    if today:
        info["date_drawn"] = datetime.date.today().strftime("%d/%m/%Y")
    return info


from catalogo import *  # noqa: F401,F403  (catálogo de tipos, reexportado)
from catalogo import _borne, _t  # noqa: F401
import estilos
import migraciones
from programa import PROGRAMA_KINDS, DocumentoPrograma, HojaPrograma  # noqa: F401


def rot_pt(x, y, rot):
    """Gira el punto (x, y) en pasos de 90° (sentido horario en pantalla)."""
    for _ in range(rot % 4):
        x, y = -y, x
    return x, y


def xform(x, y, rot, flip=0):
    """Voltea el punto (espejo horizontal del símbolo) y después lo gira."""
    if flip:
        x = -x
    return rot_pt(x, y, rot)


def box_de(comp):
    """Medio ancho y medio alto de la caja del componente (sin girar). Casi siempre la de su tipo; la doble línea de las etapas en paralelo
    tiene el ancho que se le da (`ancho`, 200 por omisión)."""
    info = TYPES[comp["type"]]
    if info.get("paralelo"):
        return grafcet_ancho(comp) // 2, 6               # solo las dos líneas (el centro de la caja está entre ellas: `box_off`)
    return info["box"]


def grafcet_ancho(comp):
    """Ancho de la doble línea de una etapa en paralelo (múltiplo de 20, de 40 a 1200; 200 por omisión)."""
    try:
        return max(40, min(1200, int(round(float(comp.get("ancho", 200)) / 20) * 20)))
    except (TypeError, ValueError):
        return 200


def puntos_paralelo(comp):
    """Puntos de la cuadrícula sobre la línea de la doble línea que cae en el origen (la de abajo en el comienzo y la de arriba en el fin), donde
    se pueden conectar cables."""
    mitad = grafcet_ancho(comp) // 2
    rot, flip = comp.get("rot", 0), comp.get("flip", 0)
    res = []
    n = mitad // GRID                                   # solo los puntos que caen en la cuadrícula
    for dx in range(-n * GRID, n * GRID + 1, GRID):
        rx, ry = xform(dx, 0, rot, flip)
        res.append((comp["x"] + rx, comp["y"] + ry))
    return res


def banda_paralelo(comp):
    """Rectángulo (x0, y0, x1, y1) de la doble línea de una etapa en paralelo, con su holgura de 20 a cada lado (los cables y terminales dentro
    de él quedan unidos a ella). Gira con el componente."""
    mitad = grafcet_ancho(comp) // 2
    ancho, alto = (20, mitad) if comp.get("rot", 0) % 2 else (mitad, 20)
    return comp["x"] - ancho, comp["y"] - alto, comp["x"] + ancho, comp["y"] + alto


def box_center(comp):
    """Centro (x, y) de la caja del componente en el esquema. Casi siempre es su origen; los símbolos
    asimétricos declaran en su tipo `box_off` (desplazamiento del centro de la caja, sin girar)."""
    off = TYPES[comp["type"]].get("box_off")
    if not off:
        return comp["x"], comp["y"]
    rx, ry = xform(off[0], off[1], comp.get("rot", 0), comp.get("flip", 0))
    return comp["x"] + rx, comp["y"] + ry


def term_points(comp, x=None, y=None, rot=None, flip=None):
    """Coordenadas absolutas de los terminales (opcionalmente en otra pose)."""
    x = comp["x"] if x is None else x
    y = comp["y"] if y is None else y
    rot = comp.get("rot", 0) if rot is None else rot
    flip = comp.get("flip", 0) if flip is None else flip
    out = []
    for tx, ty in TYPES[comp["type"]]["terms"]:
        rx, ry = xform(tx, ty, rot, flip)
        out.append((x + rx, y + ry))
    return out


def point_on_segment(p, a, b):
    """True si p está en el interior (no en los extremos) del segmento a-b."""
    (px, py), (ax, ay), (bx, by) = p, a, b
    if p == a or p == b:
        return False
    if ax == bx == px:
        return min(ay, by) < py < max(ay, by)
    if ay == by == py:
        return min(ax, bx) < px < max(ax, bx)
    return False


def _known(comps):
    """Descarta los componentes de tipos que ya no existen (proyectos muy antiguos)."""
    return [c for c in comps if c.get("type") in TYPES]


def _migrate_labels(comps):
    """Proyectos antiguos: añade el «-» a las designaciones que no lo tienen."""
    for c in comps:
        t = TYPES.get(c.get("type"))
        if t and uses_dash(c["type"]) and c.get("label"):
            c["label"] = ensure_dash(c["label"])
    return comps


class SegmentIndex:
    """Índice de segmentos horizontales y verticales: qué segmentos pasan por un punto.

    Evita recorrer todos los cables para cada punto (nudos al dibujar, redes al simular).
    """

    def __init__(self, segments):
        self.h, self.v = {}, {}          # y -> [(x_min, x_max, segmento)], x -> [(y_min, ...)]
        for seg in segments:
            (ax, ay), (bx, by) = seg
            if ay == by:
                self.h.setdefault(ay, []).append((min(ax, bx), max(ax, bx), seg))
            if ax == bx:
                self.v.setdefault(ax, []).append((min(ay, by), max(ay, by), seg))

    def through(self, p):
        """Segmentos que tienen a p en su interior (no en los extremos)."""
        x, y = p
        out = [s for lo, hi, s in self.h.get(y, ()) if lo < x < hi]
        out.extend(s for lo, hi, s in self.v.get(x, ()) if lo < y < hi)
        return out


def snap_grid(v):
    return int(round(v / GRID)) * GRID


# --- anotaciones: texto, línea, rectángulo y círculo (no afectan a la simulación) ---
SHAPE_STYLE_KEYS = ("color", "width", "fill", "dashed", "bold", "italic", "underline", "family",
                    "align", "w", "img", "iw", "ih", "iname")      # «w» es el ancho de la caja de un texto; las cuatro últimas, solo de las imágenes


def shape_bbox(s):
    """Caja (x0, y0, x1, y1) de una anotación. El texto se coloca con su primera línea
    centrada en (x1, y1), hacia la derecha y hacia abajo."""
    if s["kind"] == "text":
        lay = estilos.layout_text(s)
        top = s["y1"] - lay["lh"] / 2
        return (s["x1"], top, s["x1"] + lay["w"], top + lay["h"])
    return (min(s["x1"], s["x2"]), min(s["y1"], s["y2"]),
            max(s["x1"], s["x2"]), max(s["y1"], s["y2"]))


def _dist_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy
    if length == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def shape_hit(s, x, y, tol=6):
    """True si (x, y) está sobre la anotación. Rectángulos y círculos solo por el borde."""
    kind = s["kind"]
    x0, y0, x1, y1 = shape_bbox(s)
    if kind == "text":
        return x0 - tol <= x <= x1 + tol and y0 - tol <= y <= y1 + tol
    if kind == "line":
        return _dist_segment(x, y, s["x1"], s["y1"], s["x2"], s["y2"]) <= tol
    if kind == "image":                            # una imagen se coge por cualquier punto
        return x0 - tol <= x <= x1 + tol and y0 - tol <= y <= y1 + tol
    if kind == "rect":
        if not (x0 - tol <= x <= x1 + tol and y0 - tol <= y <= y1 + tol):
            return False
        if s.get("fill"):                          # con relleno, también por dentro
            return True
        return min(abs(x - x0), abs(x - x1), abs(y - y0), abs(y - y1)) <= tol
    a, b = (x1 - x0) / 2, (y1 - y0) / 2          # círculo / elipse inscrita
    if a <= 0 or b <= 0:
        return False
    r = math.hypot((x - (x0 + a)) / a, (y - (y0 + b)) / b)
    if s.get("fill") and r <= 1:
        return True
    return abs(r - 1) * min(a, b) <= tol


# Tipos de hoja: clave -> (texto en la ventana de nueva hoja, nombre por defecto)
SHEET_KINDS = {"esquema": ("Hoja de esquema", None), "portada": ("Hoja de portada", "Portada"),
               "indice": ("Hoja con el índice del proyecto", "Índice"),
               "lista": ("Hoja de lista de elementos", "Lista de elementos"),
               "contactos": ("Hoja de diagrama de contactos", "Diagrama de contactos"),
               "funciones": ("Hoja de diagrama de funciones", "Diagrama de funciones"),
               "grafcet": ("Hoja GRAFCET", "GRAFCET")}
TEMPLATE_KINDS = ("portada", "indice", "lista")      # las que se pueden «Actualizar»


class Project(HojaPrograma):
    """Una hoja de esquema: componentes y cables."""

    def __init__(self, name="Hoja 1"):
        self.name = name
        self.comps = []   # dicts: id,type,x,y,rot,flip,label,delay
        self.wires = []   # dicts: x1,y1,x2,y2
        self.shapes = []  # dicts: id,kind,x1,y1,x2,y2,text,size
        self.next_id = 1
        self.grid = None       # cuadrícula de la hoja: None = la del programa; False/True = la de esta hoja (la plantilla de contactos, sin ella)
        self.hermanas = None   # un Document da aquí sus hojas (para numerar T001, T002... sin repetir entre hojas)
        self.id_alloc = None   # un Document lo sustituye por un contador común
        self.view = None       # (escala, ox, oy); solo en memoria, no se guarda
        self.paper = DEFAULT_PAPER
        self.titleblock = False      # marco con referencias y cajetín
        self.kind = "esquema"        # tipo de hoja: esquema, portada, indice, lista (de elementos), contactos o funciones (diagrama de un PLC)
        self.referencias = False     # «Referencias cruzadas»: bajo las bobinas de la hoja, dónde están sus contactos (se actualizan con «Actualizar»)
        self.simular = True          # «Simular hoja»: en las hojas de contactos y de funciones, si su programa se ejecuta al simular
        self._indice = None          # «Incluir en índice del proyecto»: None = el de por omisión de su tipo (todas menos contactos y funciones)

    @property
    def en_indice(self):
        """¿Cuenta la hoja en el índice del proyecto? Si sí, tiene número («Hoja x de X» del cajetín) y entra en el índice y en la cuenta de hojas."""
        if self._indice is None:
            return self.kind not in PROGRAMA_KINDS
        return self._indice

    @en_indice.setter
    def en_indice(self, valor):
        self._indice = bool(valor)

    def new_id(self):
        if self.id_alloc:
            return self.id_alloc()
        cid = self.next_id
        self.next_id += 1
        return cid

    # --- edición -----------------------------------------------------------
    def add_comp(self, ctype, x, y, rot=0, label=None, delay=5.0, flip=0):
        if label is None:
            label = FD_FIJAS.get(ctype) or self.auto_label(ctype)
        if uses_dash(ctype):
            label = ensure_dash(label)
        comp = dict(id=self.new_id(), type=ctype, x=x, y=y, rot=rot, flip=flip,
                    label=label, delay=delay)
        if ctype in ("CONN_OUT", "CONN_IN"):      # por defecto apuntan a la hoja actual
            comp["hoja"] = self.name
        if ctype == "GR_COND":                    # acción condicionada de GRAFCET: por omisión, con la condición I1
            comp["cond"] = "I1"
        self.comps.append(comp)
        if ctype in ("CYL_SE", "CYL_DE", "ACT_GIR", "VENTOSA"):
            import neumatica
            neumatica.completa_etiquetas(self, comp)            # detectores -B1, -B2... y bobinas -Y1... que no se repiten con otros cilindros
        return comp

    def add_shape(self, kind, x1, y1, x2, y2, text="", size=14, **style):
        s = dict(id=self.new_id(), kind=kind, x1=x1, y1=y1, x2=x2, y2=y2,
                 text=text, size=size)
        for k, v in style.items():                 # solo los estilos que tienen valor
            if k in SHAPE_STYLE_KEYS and v is not None:
                s[k] = v
        self.shapes.append(s)
        return s

    def shape_by_id(self, sid):
        for s in self.shapes:
            if s["id"] == sid:
                return s
        return None

    # --- copiar / pegar / borrar un elemento seleccionado --------------------------
    # La selección es ("comp", id), ("wire", índice) o ("shape", id).
    def copy_item(self, sel):
        if not sel:
            return None
        kind, ref = sel
        if kind == "comp":
            src = self.comp_by_id(ref)
        elif kind == "shape":
            src = self.shape_by_id(ref)
        elif kind == "wire" and 0 <= ref < len(self.wires):
            src = self.wires[ref]
        else:
            src = None
        return dict(kind=kind, data=copy.deepcopy(src)) if src else None

    def copy_items(self, items):
        """Copia varios elementos a la vez (lista de ("comp"|"shape"|"wire", ref))."""
        out = [self.copy_item(it) for it in items]
        return [i for i in out if i]

    @staticmethod
    def items_anchor(copied):
        """Esquina superior izquierda de un conjunto copiado: el punto que sigue al ratón."""
        xs, ys = [], []
        for it in copied:
            d = it["data"]
            if it["kind"] == "comp":
                xs.append(d["x"]); ys.append(d["y"])
            else:
                xs += [d["x1"], d["x2"]]; ys += [d["y1"], d["y2"]]
        return (min(xs), min(ys)) if xs else (0, 0)

    def paste_items(self, copied, dx, dy):
        """Pega un conjunto copiado desplazado (dx, dy). Devuelve la lista de elementos nuevos."""
        return [self.paste(it, dx, dy) for it in copied]

    def paste(self, item, dx, dy):
        """Añade una copia del elemento desplazada (dx, dy). Devuelve la nueva selección."""
        kind, d = item["kind"], item["data"]
        if kind == "comp":
            # los elementos con numeración automática (S1, K1...) reciben una etiqueta
            # nueva; los demás conservan la suya, porque el enlace es por etiqueta
            label = (d["label"] if TYPES[d["type"]]["prefix"] is None and d["type"] not in ("GR_INIT", "GR_STEP")
                     and not (d["type"] == "GR_TIMER" and d["label"].startswith("T")) else None)
            c = self.add_comp(d["type"], d["x"] + dx, d["y"] + dy, d.get("rot", 0),
                              label=label, delay=d.get("delay", 5.0), flip=d.get("flip", 0))
            if d.get("tn"):
                c["tn"] = list(d["tn"])
            if d.get("color"):
                c["color"] = d["color"]
            if "delay_off" in d:
                c["delay_off"] = d["delay_off"]
            for k in CLAVES_AJUSTES:       # ajustes de los temporizadores reales y de las funciones del programa
                if k in d:
                    c[k] = list(d[k]) if isinstance(d[k], list) else d[k]
            c.update({k: v for k, v in d.items() if k.startswith("cil_")})        # cilindro neumático: detectores, velocidades y válvula
            if c["type"] in ("CYL_SE", "CYL_DE", "ACT_GIR", "VENTOSA"):
                import neumatica
                for k in neumatica.CLAVES_ETIQUETA:                              # la copia recibe etiquetas propias, distintas de las del original
                    c.pop(k, None)
                neumatica.completa_etiquetas(self, c)
            if d.get("hoja"):
                c["hoja"] = d["hoja"]
            if "borne0" in d:
                c["borne0"] = d["borne0"]
            if d.get("nivel"):
                c["nivel"] = d["nivel"]
            if d.get("ancho"):
                c["ancho"] = d["ancho"]                  # ancho de la doble línea de las etapas en paralelo
            for k in ("op", "valor"):
                if k in d and c["type"] == "GR_COUNT":
                    c[k] = d[k]                          # operación y valor de una acción de conteo GRAFCET
            if d.get("pulso"):
                c["pulso"] = d["pulso"]                      # duración (s) de una acción de pulso GRAFCET
            if d.get("cond"):
                c["cond"] = d["cond"]                        # condición de una transición GRAFCET
            if d.get("npn"):
                c["npn"] = True
            if d.get("io"):
                c["io"] = dict(d["io"])
            if d.get("ai"):
                c["ai"] = d["ai"]
            if c["type"] in TIPOS_BOBINA and c["label"] and self._bobina_repetida(c):
                c["label"] = ""                              # esa salida o bit de memoria ya tiene su bobina
            for k in BOM_KEYS + EXTRA_KEYS:
                if d.get(k):
                    c[k] = d[k]
            if "bom" in d:
                c["bom"] = d["bom"]
            return ("comp", c["id"])
        if kind == "shape":
            s = self.add_shape(d["kind"], d["x1"] + dx, d["y1"] + dy, d["x2"] + dx,
                               d["y2"] + dy, d.get("text", ""), d.get("size", 14),
                               **{k: d[k] for k in SHAPE_STYLE_KEYS if k in d})
            return ("shape", s["id"])
        self.add_wire(d["x1"] + dx, d["y1"] + dy, d["x2"] + dx, d["y2"] + dy,
                      d.get("color"), d.get("width"))
        return ("wire", len(self.wires) - 1)

    def delete_items(self, items):
        """Borra varios elementos a la vez: lista de ("comp"|"shape"|"wire", ref)."""
        comps = {r for k, r in items if k == "comp"}
        shapes = {r for k, r in items if k == "shape"}
        wires = {r for k, r in items if k == "wire"}
        self.comps = [c for c in self.comps if c["id"] not in comps]
        self.shapes = [s for s in self.shapes if s["id"] not in shapes]
        self.wires = [w for i, w in enumerate(self.wires) if i not in wires]

    def begin_group_move(self, items):
        """Instantánea para mover varios elementos a la vez (ver apply_group_move)."""
        comp_ids = {r for k, r in items if k == "comp"}
        shape_ids = {r for k, r in items if k == "shape"}
        wsel = {r for k, r in items if k == "wire"}
        pts = set()
        for c in self.comps:
            if c["id"] in comp_ids:
                pts.update(term_points(c))
        for i in wsel:
            if 0 <= i < len(self.wires):
                w = self.wires[i]
                pts.add((w["x1"], w["y1"]))
                pts.add((w["x2"], w["y2"]))
        return dict(
            comps={c["id"]: (c["x"], c["y"]) for c in self.comps if c["id"] in comp_ids},
            shapes={s["id"]: copy.deepcopy(s) for s in self.shapes if s["id"] in shape_ids},
            wires=copy.deepcopy(self.wires), wsel=wsel, pts=pts)

    def apply_group_move(self, snap, dx, dy):
        """Coloca los elementos de la instantánea desplazados (dx, dy) desde el origen.

        Los cables elegidos se desplazan enteros. Los demás que estén unidos a lo que
        se mueve estiran el extremo unido; si queda en diagonal se parte en L."""
        for c in self.comps:
            if c["id"] in snap["comps"]:
                ox, oy = snap["comps"][c["id"]]
                c["x"], c["y"] = ox + dx, oy + dy
        for s in self.shapes:
            o = snap["shapes"].get(s["id"])
            if o:
                for k in ("x1", "x2"):
                    s[k] = o[k] + dx
                for k in ("y1", "y2"):
                    s[k] = o[k] + dy
        wires = copy.deepcopy(snap["wires"])
        extra = []
        pts = snap["pts"]
        for i, w in enumerate(wires):
            a = (w["x1"], w["y1"]) in pts
            b = (w["x2"], w["y2"]) in pts
            if i in snap["wsel"] or (a and b):
                w["x1"] += dx; w["y1"] += dy; w["x2"] += dx; w["y2"] += dy
            elif a or b:
                horizontal = w["y1"] == w["y2"]
                if a:
                    fixed, moved = (w["x2"], w["y2"]), (w["x1"] + dx, w["y1"] + dy)
                else:
                    fixed, moved = (w["x1"], w["y1"]), (w["x2"] + dx, w["y2"] + dy)
                if fixed[0] != moved[0] and fixed[1] != moved[1]:
                    mid = (moved[0], fixed[1]) if horizontal else (fixed[0], moved[1])
                    extra.append(dict(x1=mid[0], y1=mid[1], x2=moved[0], y2=moved[1],
                                      **self.wire_style(w)))
                    moved = mid
                w["x1"], w["y1"], w["x2"], w["y2"] = fixed[0], fixed[1], moved[0], moved[1]
        self.wires = wires + extra

    def delete_item(self, sel):
        kind, ref = sel
        if kind == "comp":
            self.comps = [c for c in self.comps if c["id"] != ref]
        elif kind == "shape":
            self.shapes = [s for s in self.shapes if s["id"] != ref]
        elif 0 <= ref < len(self.wires):
            del self.wires[ref]

    def auto_label(self, ctype):
        info = TYPES[ctype]
        if info.get("grafcet"):                        # etapas y temporizadores de GRAFCET: el primer número libre en todo el proyecto
            import grafcet
            return grafcet.etiqueta_libre(ctype, self.hermanas() if self.hermanas else [self])
        prefix = info["prefix"]
        if info.get("ladder_timer"):                   # T001, T002...: el primer número libre en todo el proyecto
            hojas = self.hermanas() if self.hermanas else [self]
            usadas = {c["label"] for h in hojas for c in h.comps}
            n = 1
            while f"{prefix}{n:03d}" in usadas:
                n += 1
            return f"{prefix}{n:03d}"
        used = {c["label"] for c in self.comps}
        n = 1
        if prefix is None and ctype in AUTONUMBER:     # térmicos y contactos de potencia: -F2, -F3... / -KM1, -KM2...
            mt = re.match(r"([A-Za-z]+)(\d+)$", info["default_label"])
            prefix, n = mt.group(1), int(mt.group(2))
        if prefix is None:
            return info["default_label"]
        while f"-{prefix}{n}" in used:
            n += 1
        return f"-{prefix}{n}"

    @staticmethod
    def wire_style(w):
        """Color y grosor propios de un cable (solo los que se han cambiado)."""
        return {k: w[k] for k in ("color", "width") if k in w}

    def add_wire(self, x1, y1, x2, y2, color=None, width=None):
        if (x1, y1) == (x2, y2):
            return None
        w = dict(x1=x1, y1=y1, x2=x2, y2=y2)
        if color:
            w["color"] = color
        if width:
            w["width"] = width
        self.wires.append(w)
        return w

    def _raiz_de_redes(self, puntos):
        """Función que da, de un punto, el representante de su red: las redes se forman con los cables, los extremos que coinciden y los
        `puntos` (bornas) apoyados en mitad de un cable."""
        padre = {}

        def raiz(p):
            padre.setdefault(p, p)
            while padre[p] != p:
                padre[p] = padre[padre[p]]
                p = padre[p]
            return p

        segs = [((w["x1"], w["y1"]), (w["x2"], w["y2"])) for w in self.wires]
        for a, b in segs:
            padre[raiz(a)] = raiz(b)
        indice = SegmentIndex(segs)
        for p in puntos:
            raiz(p)
        for p in list(padre):                          # puntos (extremos o bornas) apoyados en mitad de un cable
            for a, _ in indice.through(p):
                padre[raiz(p)] = raiz(a)
        por_nombre = {}
        for c in self.comps:                           # conexiones de entrada y salida de la misma hoja con el mismo nombre: una sola red
            if c["type"] in ("CONN_OUT", "CONN_IN") and (c.get("label") or "").strip() and (c.get("hoja") or "").strip() in ("", self.name):
                por_nombre.setdefault(c["label"].strip(), []).append(term_points(c)[0])
        for puntos_nombre in por_nombre.values():
            for p in puntos_nombre:
                raiz(p)
            for p in puntos_nombre[1:]:
                padre[raiz(p)] = raiz(puntos_nombre[0])
        for c in self.comps:                           # la doble línea de las etapas en paralelo une todo lo que llega a ella
            if TYPES[c["type"]].get("paralelo"):
                x0, y0, x1, y1 = banda_paralelo(c)
                dentro = [p for p in list(padre) if x0 <= p[0] <= x1 and y0 <= p[1] <= y1]
                for p in dentro[1:]:
                    padre[raiz(p)] = raiz(dentro[0])
        return raiz, padre

    def punto_de_paralelo(self, p):
        """¿Es p uno de los puntos de la doble línea de unas etapas en paralelo donde se puede terminar un cable? (los de la cuadrícula sobre ella)"""
        return any(p in puntos_paralelo(c) for c in self.comps if TYPES[c["type"]].get("paralelo"))

    def sobre_paralelo(self, p):
        """¿Está el punto p en la banda de la doble línea de unas etapas en paralelo? (un cable que llega ahí queda unido a ella)"""
        for c in self.comps:
            if TYPES[c["type"]].get("paralelo"):
                x0, y0, x1, y1 = banda_paralelo(c)
                if x0 <= p[0] <= x1 and y0 <= p[1] <= y1:
                    return True
        return False

    def wire_through(self, p, limit=None):
        """Índice del cable cuyo interior contiene p (None si no hay)."""
        n = len(self.wires) if limit is None else min(limit, len(self.wires))
        for i in range(n):
            w = self.wires[i]
            if point_on_segment(p, (w["x1"], w["y1"]), (w["x2"], w["y2"])):
                return i
        return None

    def split_wire_at(self, p, limit=None):
        """Parte en dos el cable que pasa por p, para crear un nudo. True si lo partió."""
        i = self.wire_through(p, limit)
        if i is None:
            return False
        w = self.wires[i]
        style = self.wire_style(w)
        x2, y2 = w["x2"], w["y2"]
        w["x2"], w["y2"] = p
        self.wires.append(dict(x1=p[0], y1=p[1], x2=x2, y2=y2, **style))
        return True

    def merge_collinear_wires(self):
        """Une los cables partidos en un punto donde no hay conexión real.

        Si en un punto solo se tocan dos cables alineados, del mismo color y grosor, y no hay
        ningún borne ni otro cable que acabe ahí, el punto es un simple paso: se funden en uno
        solo. Así un cable que cruce por encima no forma un nudo. Devuelve cuántos unió."""
        n_union = 0
        while True:
            ends = {}
            for i, w in enumerate(self.wires):
                ends.setdefault((w["x1"], w["y1"]), []).append(i)
                ends.setdefault((w["x2"], w["y2"]), []).append(i)
            terms = set()
            for c in self.comps:
                terms.update(term_points(c))
            done = False
            for pt, ids in ends.items():
                if len(ids) != 2 or ids[0] == ids[1] or pt in terms:
                    continue
                a, b = self.wires[ids[0]], self.wires[ids[1]]
                if self.wire_style(a) != self.wire_style(b):
                    continue
                pa = (a["x2"], a["y2"]) if (a["x1"], a["y1"]) == pt else (a["x1"], a["y1"])
                pb = (b["x2"], b["y2"]) if (b["x1"], b["y1"]) == pt else (b["x1"], b["y1"])
                horiz = pa[1] == pt[1] == pb[1] and (pa[0] < pt[0]) != (pb[0] < pt[0])
                vert = pa[0] == pt[0] == pb[0] and (pa[1] < pt[1]) != (pb[1] < pt[1])
                if not (horiz or vert):
                    continue
                a["x1"], a["y1"], a["x2"], a["y2"] = pa[0], pa[1], pb[0], pb[1]
                del self.wires[ids[1]]
                n_union += 1
                done = True
                break
            if not done:
                return n_union

    def add_wire_path(self, x1, y1, x2, y2, color=None, width=None):
        """Cable en L: primero horizontal y después vertical."""
        if x1 != x2 and y1 != y2:
            self.add_wire(x1, y1, x2, y1, color, width)
            self.add_wire(x2, y1, x2, y2, color, width)
        else:
            self.add_wire(x1, y1, x2, y2, color, width)

    def comp_by_id(self, cid):
        for c in self.comps:
            if c["id"] == cid:
                return c
        return None

    # --- mover componentes arrastrando sus cables -------------------------------
    def begin_move(self, comp):
        """Fotografía de lo necesario para recolocar un componente con sus cables.

        Guarda qué extremos de cable están justo sobre un terminal del
        componente. Los extremos apoyados en mitad de un cable no se arrastran.
        """
        old_pts = term_points(comp)
        attached = []
        for wi, w in enumerate(self.wires):
            for end, key in ((1, ("x1", "y1")), (2, ("x2", "y2"))):
                p = (w[key[0]], w[key[1]])
                if p in old_pts:
                    attached.append((old_pts.index(p), wi, end))
        return dict(id=comp["id"], x=comp["x"], y=comp["y"],
                    rot=comp.get("rot", 0), flip=comp.get("flip", 0),
                    old_pts=old_pts, attached=attached,
                    wires=copy.deepcopy(self.wires))

    def apply_move(self, snap, x, y, rot, flip=None):
        """Coloca el componente en (x, y, rot, flip) y rehace los cables unidos a él.

        Siempre parte de la fotografía, así que se puede llamar muchas veces
        durante un arrastre sin acumular errores. Si no se indica flip se
        mantiene el que tenía el componente al tomar la fotografía.
        """
        comp = self.comp_by_id(snap["id"])
        comp["x"], comp["y"], comp["rot"] = x, y, rot
        comp["flip"] = snap.get("flip", 0) if flip is None else flip
        new_pts = term_points(comp)
        wires = copy.deepcopy(snap["wires"])
        touched = set()
        # Al voltear sin mover ni girar, un símbolo simétrico (contactor, motor...)
        # deja sus bornes en las mismas posiciones: los cables se quedan donde están
        # en lugar de reenrutarse cruzándose entre sí.
        pure_flip = (x, y, rot) == (snap["x"], snap["y"], snap["rot"])
        new_set = set(new_pts)
        for ti, wi, end in snap["attached"]:
            if pure_flip and snap["old_pts"][ti] in new_set:
                continue
            nx, ny = new_pts[ti]
            if end == 1:
                wires[wi]["x1"], wires[wi]["y1"] = nx, ny
            else:
                wires[wi]["x2"], wires[wi]["y2"] = nx, ny
            touched.add(wi)

        # Cables que quedaron en diagonal: se enrutan en Z (fijo -> móvil).
        # Los de un mismo grupo (p. ej. las 3 fases de un motor) usan niveles
        # distintos para la parte intermedia: si compartieran línea se tocarían
        # entre sí y se unirían eléctricamente.
        moving_end = {}
        for ti, wi, end in snap["attached"]:
            moving_end.setdefault(wi, end)
        diag = {True: [], False: []}      # True = cables originalmente verticales
        for wi in sorted(touched):
            w = wires[wi]
            if w["x1"] == w["x2"] or w["y1"] == w["y2"]:
                continue
            o = snap["wires"][wi]
            end = moving_end[wi]
            fixed = (w["x2"], w["y2"]) if end == 1 else (w["x1"], w["y1"])
            moved = (w["x1"], w["y1"]) if end == 1 else (w["x2"], w["y2"])
            diag[o["x1"] == o["x2"]].append((wi, fixed, moved))

        extra = []
        for vertical, group in diag.items():
            if not group:
                continue
            a = 0 if vertical else 1          # eje a lo largo del cual se desplaza
            b = 1 - a                         # eje del tramo intermedio
            # orden de "más lejos" a "más cerca": evita cruces entre cables
            lean = sum(m[a] - f[a] for _, f, m in group)
            group.sort(key=lambda g: g[1][a], reverse=(lean < 0))
            k_total = len(group)
            for k, (wi, fixed, moved) in enumerate(group):
                s = 1 if moved[b] > fixed[b] else -1
                mid = snap_grid((fixed[b] + moved[b]) / 2)
                lvl = mid + s * ((k_total - 1 - k) - (k_total - 1) // 2) * GRID
                if vertical:
                    pts = [fixed, (fixed[0], lvl), (moved[0], lvl), moved]
                else:
                    pts = [fixed, (lvl, fixed[1]), (lvl, moved[1]), moved]
                segs = [(pts[i], pts[i + 1]) for i in range(3) if pts[i] != pts[i + 1]]
                first = segs[0]
                wires[wi].update(x1=first[0][0], y1=first[0][1],
                                 x2=first[1][0], y2=first[1][1])
                for p, q in segs[1:]:
                    extra.append(dict(x1=p[0], y1=p[1], x2=q[0], y2=q[1],
                                      **self.wire_style(wires[wi])))
        self.wires = [w for w in wires if (w["x1"], w["y1"]) != (w["x2"], w["y2"])]
        self.wires += extra

    # --- serialización -----------------------------------------------------
    def opciones(self):
        """Las opciones de la hoja que se guardan con ella (papel, marco y cajetín, tipo, cuadrícula, simular, referencias cruzadas e índice). Lo que va
        por omisión no se escribe."""
        return dict(paper=self.paper, titleblock=self.titleblock, kind=self.kind, **({} if self.grid is None else dict(grid=self.grid)),
                    **({} if self.simular else dict(simular=False)), **({"referencias": True} if self.referencias else {}),
                    **({} if self._indice is None else dict(indice=self._indice)))

    def lee_opciones(self, d):
        """Lee de un archivo (`d`: el dict de la hoja) las opciones que escribe `opciones`; lo que falta o no vale toma su valor por omisión."""
        self.paper = d.get("paper") if d.get("paper") in PAPERS else DEFAULT_PAPER
        self.titleblock = bool(d.get("titleblock", False))
        self.kind = d.get("kind") if d.get("kind") in SHEET_KINDS else "esquema"
        self.grid = d["grid"] if isinstance(d.get("grid"), bool) else None
        self.simular = d.get("simular") is not False
        self.referencias = d.get("referencias") is True
        self._indice = d["indice"] if isinstance(d.get("indice"), bool) else None

    def copia_opciones_de(self, otra):
        """Toma las opciones de otra hoja, salvo el tipo (la copia de una lista de elementos es estática)."""
        self.paper, self.titleblock, self.grid = otra.paper, otra.titleblock, otra.grid
        self.simular, self.referencias, self._indice = otra.simular, otra.referencias, otra._indice
        self.kind = "esquema" if otra.kind == "lista" else otra.kind

    def to_dict(self):
        return dict(version=FORMAT_VERSION, name=self.name, next_id=self.next_id,
                    comps=[{k: copy.deepcopy(v) for k, v in c.items() if k not in ("xref", "xref_off") or self.referencias} for c in self.comps],
                    wires=copy.deepcopy(self.wires),
                    shapes=copy.deepcopy(self.shapes), **self.opciones())

    def from_dict(self, d):
        self.name = d.get("name", self.name)
        self.lee_opciones(d)
        self.comps = _migrate_labels(_known(d.get("comps", [])))
        self.wires = d.get("wires", [])
        migraciones.migra(d.get("version") if isinstance(d.get("version"), int) else 0, self.comps, self.wires)
        self.shapes = d.get("shapes", [])
        self.next_id = d.get("next_id",
                             max([c["id"] for c in self.comps + self.shapes] + [0]) + 1)

    def dumps(self):
        return json.dumps(self.to_dict())

    def loads(self, s):
        self.from_dict(json.loads(s))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=1, ensure_ascii=False)

    def load(self, path):
        with open(path, "r", encoding="utf-8") as f:
            self.from_dict(json.load(f))


class Document(DocumentoPrograma):
    """Un proyecto con varias hojas.

    Los ids de componente son únicos en todo el proyecto, y las etiquetas
    (K1, F2...) enlazan elementos aunque estén en hojas distintas: una bobina K1
    en una hoja acciona los contactos K1 de las demás.
    """

    def __init__(self, sheets=None):
        self.next_id = 1
        self.info = default_info()
        self.modbus = default_modbus()
        self.avisos = []              # lo que se arregló o no se pudo leer al abrir el archivo (se enseña al abrirlo)
        self.sheets = []
        if sheets:
            for s in sheets:
                self.adopt(s)
        else:
            self.add_sheet("Hoja 1")

    # --- ids y nombres -----------------------------------------------------
    def alloc_id(self):
        cid = self.next_id
        self.next_id += 1
        return cid

    def adopt(self, sheet):
        """Incorpora una hoja ya creada, usando el contador común de ids."""
        sheet.id_alloc = self.alloc_id
        sheet.hermanas = lambda: self.sheets
        self.sheets.append(sheet)
        self.next_id = max(self.next_id,
                           max([c["id"] for c in sheet.comps + sheet.shapes] + [0]) + 1)
        return sheet

    def free_name(self, name, ignore=None):
        used = {s.name for s in self.sheets if s is not ignore}
        if name not in used:
            return name
        n = 2
        while f"{name} {n}" in used:
            n += 1
        return f"{name} {n}"

    # --- gestión de hojas ----------------------------------------------------
    def add_sheet(self, name=None, index=None):
        sheet = Project(self.free_name(name or f"Hoja {len(self.sheets) + 1}"))
        sheet.id_alloc = self.alloc_id
        sheet.hermanas = lambda: self.sheets
        sheet.titleblock = True                      # las hojas nuevas llevan marco y cajetín
        sheet.referencias = True                     # y las de esquema, las referencias cruzadas habilitadas (el resto de tipos lo quita al crearse la hoja)
        if index is None:
            self.sheets.append(sheet)
        else:
            self.sheets.insert(index, sheet)
        return sheet

    def hojas_del_indice(self):
        """Las hojas que cuentan en el índice del proyecto, en orden."""
        return [s for s in self.sheets if s.en_indice]

    def numero_hoja(self, hoja):
        """Número de la hoja entre las del índice (desde 1), o None si no cuenta en él."""
        return next((n for n, s in enumerate(self.hojas_del_indice(), 1) if s is hoja), None)

    def duplicate_sheet(self, i):
        src = self.sheets[i]
        new = self.add_sheet(f"{src.name} (copia)", i + 1)
        new.comps = [dict(copy.deepcopy(c), id=self.alloc_id()) for c in src.comps]
        for c in new.comps:
            c.pop("xref", None)                          # las referencias cruzadas se recalculan con «Actualizar»
            c.pop("xref_off", None)
            if c["type"] in TIPOS_BOBINA:
                c["label"] = ""                          # las bobinas de la copia quedan sin asignar: la original ya las tiene
        new.wires = copy.deepcopy(src.wires)
        new.shapes = [dict(copy.deepcopy(s), id=self.alloc_id()) for s in src.shapes]
        new.copia_opciones_de(src)
        return new

    def remove_sheet(self, i):
        if len(self.sheets) <= 1:
            return False
        del self.sheets[i]
        return True

    def move_sheet(self, i, delta):
        """Mueve la hoja i, delta posiciones. Devuelve su nueva posición."""
        j = i + delta
        if not 0 <= j < len(self.sheets):
            return i
        self.sheets[i], self.sheets[j] = self.sheets[j], self.sheets[i]
        return j

    def rename_sheet(self, i, name):
        name = name.strip()
        if name:
            self.sheets[i].name = self.free_name(name, ignore=self.sheets[i])
        return self.sheets[i].name

    def cross_refs(self, comp):
        """Otros elementos (de cualquier hoja) enlazados con comp por su etiqueta."""
        if comp["type"] not in LINKED:
            return []
        return [(si, c) for si, s in enumerate(self.sheets) for c in s.comps
                if c["id"] != comp["id"] and c["type"] in LINKED
                and c["label"] == comp["label"]]

    # --- serialización -----------------------------------------------------
    def to_dict(self):
        return dict(version=FORMAT_VERSION, next_id=self.next_id, info=dict(self.info),
                    modbus=clean_modbus(self.modbus), sheets=[s.to_dict() for s in self.sheets])

    def from_dict(self, d):
        raw = d.get("sheets")
        if raw is None:       # formato antiguo: una sola hoja
            raw = [dict(name="Hoja 1", comps=d.get("comps", []),
                        wires=d.get("wires", []))]
        self.sheets = []
        version = d.get("version") if isinstance(d.get("version"), int) else 0
        self.avisos = [f"El proyecto es de una versión más nueva del programa (formato {version}): puede que algo no se vea bien."] if version > FORMAT_VERSION else []
        self.next_id = d.get("next_id", 1)
        self.modbus = clean_modbus(d.get("modbus"))
        self.info = default_info(today=False)
        self.info.update({k: str(v) for k, v in (d.get("info") or {}).items()
                          if k in INFO_KEYS})
        for sd in raw:
            s = Project(sd.get("name") or f"Hoja {len(self.sheets) + 1}")
            s.comps = _migrate_labels(_known(sd.get("comps", [])))
            descartados = len(sd.get("comps", [])) - len(s.comps)
            if descartados:
                self.avisos.append(f"{s.name}: {descartados} componente{'s' if descartados > 1 else ''} de un tipo desconocido no se ha podido leer.")
            s.wires = sd.get("wires", [])
            self.avisos += [f"{s.name}: {a}" for a in migraciones.migra(version, s.comps, s.wires)]
            s.shapes = sd.get("shapes", [])
            s.lee_opciones(sd)
            self.adopt(s)
        if not self.sheets:
            self.add_sheet("Hoja 1")

    def dumps(self):
        return json.dumps(self.to_dict())

    def loads(self, s):
        self.from_dict(json.loads(s))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=1, ensure_ascii=False)

    def load(self, path):
        with open(path, "r", encoding="utf-8") as f:
            self.from_dict(json.load(f))
