"""Núcleo del dibujo de símbolos: registro, `Painter` y ayudas comunes a todas las familias."""
import math
from model import DEFAULT_CLOSED, DETECTORS, PROTECTION, SELECTORS, THERMALS, TIMED, TRIP_TYPES, TYPES, term_points, xform
from consts import AMBER_PALE, RED, RED_PALE, WHITE


COIL_ON_LINE = RED         # contorno de una bobina alimentada

COL_ACTIVE = AMBER_PALE          # relleno de una bobina o carga activa

POT_TEXT = {"-": "–"}           # cómo se escribe cada potencial encima del bornero

TEXT_PX = 18                    # tamaño del texto de designaciones y nombres de terminal

FONT = "Segoe UI"

SYMBOLS = {}                    # tipo -> función de dibujo

KIND_SYMBOLS = {}               # clase (source, switch...) -> función de dibujo por omisión

# Pulsadores y contactos auxiliares: mismo dibujo de cuatro cuadrículas de alto.
AUX_CONTACTS = ("PB_NO", "PB_NC", "CONT_NO", "CONT_NC", "LS_NO", "LS_NC",
                "ESTOP_NO", "ESTOP_NC", "PEDAL_NO", "PEDAL_NC", "KEY_NO", "KEY_NC", "THERMO", "PRESS", "SW_NO") + tuple(sorted(TRIP_TYPES)) \
    + tuple(k for k, (_, pole) in TIMED.items() if pole != "CO")

NC_TYPES = ("PB_NC", "CONT_NC", "LS_NC", "ESTOP_NC", "PEDAL_NC", "KEY_NC",
            "TRIP_OL_NC", "TRIP_SC_NC", "TRIP_OLSC_NC") + tuple(
    k for k, (_, pole) in TIMED.items() if pole == "NC")

# Distancia (por la izquierda) a la que se escribe la designación, si no es la de la caja.
DESIGNATION_SHIFT = {"LOADCELL": (0, -40), "CYL_SE": (0, 31), "CYL_DE": (0, 31), "ACT_GIR": (0, 28), "VENTOSA": (0, 227), "EMISOR_FOTO": (0, -56), "FOTO3_NO": (0, -56), "FOTO3_NC": (0, -56), "STEP_U": (-78, 92), "STEP_B": (-78, 92), "BRAKE": (-25, -100), "MOT_DCPM": (40, -40), "MOT_DCEX": (40, -40),   # motores de continua: 2 cuadrículas arriba y a la derecha
                     "RT3": (-20, 0),                                  # relé térmico: una cuadrícula a la izquierda
                     **{k: (20, 0) for k in ("MT1P", "MT1N", "MT2P", "MT3P", "MT3N", "MT4P", "GM3")},   # magnetotérmicos y guardamotor: una a la derecha
                     "DMAG3": (20, 20)}                                # disyuntor magnético: una a la derecha y una abajo

# Controladores y temporizadores multifunción: borde derecho de su cuerpo, al que se ajusta la tabla de referencias cruzadas (las bobinas la llevan centrada)
XREF_DERECHA = {"WCTRL": 200, "CH702": 250, "H7CC": 320, **{k: 100 for k in ("RTD", "E5CN", "GRT8M1", "GRT8X1", "GRT8K1", "ERX20", "MCB10", "VG531T")}}
# El temporizador ABB y el RE7ML11BU: la línea de la tabla, justo a la mitad del cuerpo
XREF_CENTRO = {"CT_MFS21S": 20, "RE7ML11BU": 40}               # el ABB, una cuadrícula más a la derecha

# símbolos cuya designación va sobre la caja: distancia del borde izquierdo de la caja al centro
LABEL_SOBRE_CAJA = {"RTD": (-60, 60)}      # temporizadores y aparatos con texto: designación sobre la caja (x de su borde izquierdo, mitad de su alto) y el texto bajo ella
LABEL_ARRIBA = {"LOGO8": 380, "LOGO24": 380, "LOGO24T": 380, "LOGO_EXP": 260, "LOGO_EXP24": 260, "LOGO_AM2": 260, "LOGO_AM2_EA": 260}
LABEL_LEFT = {"LS_NO": 38, "LS_NC": 38, "VALVE": 40, "CYL_SE": 169, "CYL_DE": 169, "ACT_GIR": 140, "VENTOSA": -52, "CT_MFS21S": 130, "RE7ML11BU": 130, "GRT8M1": 90, "GRT8X1": 90, "GRT8K1": 90, "ERX20": 90, "MCB10": 90, "VG531T": 90, "E5CN": 100, "CH702": 100, "H7CC": 40, "WCTRL": 100, "RTD": 100, "LOGO8": 348, "LOGO24": 348, "BARR_REFLEX": 140, "EMISOR_FOTO": 100, **{k: 100 for k in DETECTORS},  "STEP_U": 0, "STEP_B": 0, "BRAKE": 0, "PB_NO": 44, "PB_NC": 44, "LS_NO": 44, "LS_NC": 44, "BUZZER": 26, "TON": 36, "TOFF": 36, "TONOFF": 36, "FLASH": 36,
               **{k: (68 if k.endswith("_CO") else 48) for k in TIMED}, "ESTOP_NO": 52, "ESTOP_NC": 52, "PEDAL_NO": 60, "PEDAL_NC": 60, "KEY_NO": 60, "KEY_NC": 60, "THERMO": 60, "PRESS": 60,
               "SW_NO": 52, "MT1P": 100, "MT1N": 120, "MT2P": 120, "MT3P": 140, "MT3N": 160, "MT4P": 160, "RCD2": 100, "RCD4": 140, "SPD1": 50, "SPD3": 90, "OVP1": 100, "OVP3": 140, "SPDC1": 100, "SPDC3": 140, "RT3": 60, "GM3": 140, "R1": 34, "CAP": 34, **{k: 70 for k in ("MOT_JA", "MOT_JT", "MOT_YD", "MOT_RB", "MOT_DAH", "MOT_DI", "MOT_SRB", "MOT_SPM", "MOT_M1", "MOT_AM1")}, "MOT_DCPM": 114, "MOT_DCEX": 114, "DIODE": 28, "BR1": 88, "PSU1": 88, "BR3": 128, "PSU3": 128, "R3": 74, "POT": 34, "TR1": 60, "TR3": 60, "AT1": 30, "AT3": 100, "DMAG3": 120, "DISC2": 94, "DISC3": 114, "DISC4": 134, "FUSE1P": 34, "FUSE1N": 54, "FUSE3P": 74,
               "FUSE3N": 94, "FSW1": 34, "FSW1N": 54, "FSW3": 74, "FSW3N": 94, "CONT_P2": 52, "CONT_P3": 72, "CONT_P4": 92}


def symbol(*types):
    def register(fn):
        for t in types:
            SYMBOLS[t] = fn
        return fn
    return register


def kind_symbol(kind):
    def register(fn):
        KIND_SYMBOLS[kind] = fn
        return fn
    return register


SPIN = {"t": 0.0}      # reloj del giro de los motores: solo avanza con la simulación en marcha (no en pausa)


class Painter:
    """Contexto de dibujo de un componente."""

    def __init__(self, cv, comp, w2s, scale, base, sim=None, cur=0, pot_color=None,
                 ghost=False, selected=False):
        self.cv, self.c, self.scale, self.base = cv, comp, scale, base
        self._w2s = w2s
        self.rot = comp.get("rot", 0)
        self.flip = comp.get("flip", 0)
        self.t = comp["type"]
        self.info = TYPES[self.t]
        self.kind = self.info["kind"]
        self.lw = max(1, int(round(2 * scale)))
        self.live = sim if (sim and not ghost) else None   # simulación visible
        self.ghost = ghost
        nt = len(self.info["terms"])
        # colores de los terminales según potencial (en simulación)
        self.tcols = [base] * nt
        if self.live:
            for i, tp in enumerate(term_points(comp)):
                self.tcols[i] = pot_color(self.live.potential(tp, cur))
            if selected:
                self.tcols = [base] * nt
        self.pos = (self.live.position(comp) if self.live and self.kind == "selector"
                    else SELECTORS.get(self.t, {}).get("default", 0))
        self.closed = self.active = self.tripped = False
        self.dual = self.live.sub_cerrados(comp) if self.live and self.kind == "dualno" else (False, False)
        self.spin_dir = 1               # sentido de giro del punto del motor (+1 directo, -1 inverso)
        self.trip_fill = ""             # relleno rojo de los dispositivos de protección disparados
        if self.kind in ("switch", "changeover", "detector"):
            self.closed = self.live.is_closed(comp) if self.live else self.t in DEFAULT_CLOSED
            self.tripped = bool(self.live and (self.t in THERMALS or self.t in PROTECTION
                                          or self.t in TRIP_TYPES or self.t == "TRIP_OL_CO")
                                and comp["label"] in self.live.tripped)
            if self.tripped and self.t in PROTECTION:
                self.trip_fill = RED_PALE
        elif self.kind in ("load", "motor", "bistable", "counter"):
            self.active = bool(self.live and self.live.is_active(comp))
            self.spin_dir = self.live.direction(comp) if self.active and self.kind == "motor" else 1

    # --- geometría -------------------------------------------------------------
    def P(self, x, y):
        """Punto local -> coordenadas de lienzo."""
        rx, ry = xform(x, y, self.rot, self.flip)
        return self._w2s(self.c["x"] + rx, self.c["y"] + ry)

    def direction(self, dx, dy):
        """Vector local -> vector de pantalla y el ancla de un texto que sale en esa dirección."""
        rx, ry = xform(dx, dy, self.rot, self.flip)
        if abs(rx) >= abs(ry):
            anchor = "w" if rx > 0 else "e"
        else:
            anchor = "n" if ry > 0 else "s"
        return rx, ry, anchor

    # --- primitivas --------------------------------------------------------------
    def line(self, *pts, color=None, dash=None, width=None):
        flat = [v for p in pts for v in self.P(*p)]
        self.cv.create_line(*flat, fill=color or self.base, width=width or self.lw, dash=dash)

    def poly(self, pts, fill="", outline=None):
        flat = [v for p in pts for v in self.P(*p)]
        etiquetas = ("blanco",) if fill == WHITE else ()        # en las miniaturas de la paleta el relleno blanco toma el color de la casilla
        self.cv.create_polygon(*flat, fill=fill, outline=outline or self.base, width=self.lw, tags=etiquetas)

    def circle(self, x, y, r, fill=""):
        """Círculo de radio r (unidades) centrado en el punto local (x, y)."""
        cx, cy = self.P(x, y)
        rr = r * self.scale
        self.cv.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=self.base,
                            width=self.lw, fill=fill, tags=("blanco",) if fill == WHITE else ())

    def oval(self, p1, p2):
        """Óvalo entre dos puntos locales (sin relleno)."""
        self.cv.create_oval(*self.P(*p1), *self.P(*p2), outline=self.base, width=self.lw)

    def text(self, x, y, text, size, bold=False, color=None):
        """Texto centrado en el punto local (x, y)."""
        cx, cy = self.P(x, y)
        font = (FONT, max(6, int(size * self.scale)), "bold") if bold \
            else (FONT, max(6, int(size * self.scale)))
        self.cv.create_text(cx, cy, text=text, fill=color or self.base, font=font)


# ------------------------------------------------------------------ alimentaciones --
def borne_inicial(c, info):
    """Número de la borna de un bornero de una sola borna, o None si está en blanco (los de la hoja de diagrama de contactos
    empiezan sin número)."""
    if "borne0" not in c and info.get("borne_vacia"):
        return None
    return first_borne(c)


def first_borne(c):
    """Número de la primera borna de un bornero."""
    try:
        return int(c.get("borne0", 1))
    except (TypeError, ValueError):
        return 1


def _dashed(p, x0, x1, y=0, dash=12, gap=9, color=None):
    """Trazo discontinuo (el enlace mecánico) desde x0 hasta x1, en unidades del esquema."""
    d = 1 if x1 >= x0 else -1
    length, s = abs(x1 - x0), 0
    while s < length:
        e = min(s + dash, length)
        if e - s >= 4:
            p.line((x0 + d * s, y), (x0 + d * e, y), color=color)
        s += dash + gap


def _dash_line(p, a, b, dash=5, gap=4):
    """Línea discontinua de a a b con trazos en unidades del esquema (se escalan con el zoom)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    s = 0.0
    while s < length:
        e = min(s + dash, length)
        if e - s >= 2:
            p.line((a[0] + ux * s, a[1] + uy * s), (a[0] + ux * e, a[1] + uy * e))
        s += dash + gap


def _poles(p):
    """Columnas (x) de los polos de un elemento de varios polos."""
    return sorted({tx for tx, _ in p.info["terms"]})


def _pole_leads(p, i, xo):
    top, bot = p.tcols[2 * i], p.tcols[2 * i + 1]
    p.line((xo, -20), (xo, -10), color=top)
    p.line((xo, 10), (xo, 20), color=bot)
    return top, bot


def _lead4(p, i, xo):
    """Terminales de los polos de cuatro cuadrículas de alto: conductores de ±40 a ±20."""
    top, bot = p.tcols[2 * i], p.tcols[2 * i + 1]
    p.line((xo, -40), (xo, -20), color=top)
    p.line((xo, 20), (xo, 40), color=bot)
    return top, bot
