"""Ventana con el frontal del temporizador VENGIM VG531T (se abre con doble clic al simular).

Tres selectores de diez posiciones: «TIME» (arriba: 1 y 10 en S, m, h y d, ON y OFF), el ajuste fino en % (en
medio: 10 a 100 %) y «FUNC» (abajo: A a J). Los indicadores Un (alimentación) y R (relé) siguen a la
simulación. Mandos: clic o arrastre sobre un selector lo lleva hacia donde se apunta; clic derecho o rueda del
ratón lo mueven una posición.
El frontal está dibujado con primitivas del lienzo a partir del SVG de 8000 x 12000 que dio el usuario (escala `K`).
"""
import math
import tkinter as tk

from . import vg531t
from symbols.symcore import SPIN
from dispositivos_win import VentanaDispositivo
from dispositivos import REGISTRO as DISP
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.03                                      # píxeles por unidad del dibujo (SVG de 8000 x 12000): 240 x 360
W, H = round(8000 * K), round(12000 * K)
SIZE = (W, H)
KNOBS = {"range": (2911, 4438), "pct": (5320, 7333), "func": (2912, 10038)}   # centros de los selectores
KNOB_R = 839
HIT_R = 2000                                  # zona sensible alrededor de cada selector (incluye sus rótulos)
ANG0, ANG_STEP = -116.0, 232.0 / 9            # ángulo de la primera posición y paso (grados desde arriba)
BODY, WHITE, INK = Raw("#dddddd"), Raw("#ffffff"), Raw("#000000")
KNOB = Raw("#ff4000")
OFF, GREEN_ON, RED_ON = Raw("#b2b2b2"), Raw("#00c040"), Raw("#ff4000")
LABELS = {"range": [("1", 1481, 5323), ("10", 958, 4589), ("1", 1331, 3989), ("10", 1496, 3489),
                    ("1", 2344, 3167), ("10", 2944, 3167), ("1", 3896, 3489), ("10", 4131, 3989),
                    ("ON", 4258, 4589), ("OFF", 3981, 5323)],
          "pct": [("10", 3689, 8218), ("20", 3466, 7484), ("30", 3539, 6884), ("40", 3904, 6384),
                  ("50", 4623, 5984), ("60", 5523, 5984), ("70", 6104, 6384), ("80", 6539, 6884),
                  ("90", 6666, 7484), ("100%", 6389, 8218)],
          "func": [("A", 1482, 10923), ("B", 1259, 10189), ("C", 1332, 9589), ("D", 1697, 9089),
                   ("E", 2345, 8767), ("F", 3145, 8767), ("G", 3797, 9089), ("H", 4132, 9589),
                   ("I", 4259, 10189), ("J", 4002, 10923)]}
UNIDADES = [("S", 415, 4750, 562, 5300), ("m", 500, 3000, 576, 3550), ("h", 2955, 1936, 3120, 2486),
            ("d", 4558, 2758, 4723, 3308)]               # (letra, x y de la caja negra, x y base del texto)
LED_R_X = 6037                                           # centro del led rojo (el verde está en 2037)
# Puntero (cruz con flecha) respecto del centro del selector, apuntando hacia arriba
_PUNTERO = [(-21, -747), (-15, -749), (-8, -750), (-1, -749), (5, -747), (7, -746), (8, -745), (384, -470),
            (388, -466), (391, -462), (393, -456), (394, -449), (393, -442), (391, -436), (387, -430),
            (381, -426), (375, -423), (368, -422), (135, -422), (135, -155), (549, -155), (556, -154),
            (562, -152), (568, -148), (572, -142), (574, -136), (575, -129), (575, 121), (574, 128),
            (572, 134), (568, 140), (562, 144), (556, 147), (549, 148), (135, 148), (135, 629), (134, 636),
            (132, 642), (128, 648), (122, 652), (116, 655), (109, 656), (-141, 656), (-148, 655),
            (-154, 652), (-160, 648), (-164, 642), (-166, 636), (-167, 629), (-167, 148), (-589, 148),
            (-596, 147), (-602, 144), (-608, 140), (-612, 134), (-614, 128), (-615, 121), (-615, -129),
            (-614, -136), (-612, -142), (-608, -148), (-602, -152), (-596, -154), (-589, -155),
            (-167, -155), (-167, -422), (-383, -422), (-390, -423), (-396, -426), (-402, -430),
            (-406, -436), (-409, -442), (-410, -449), (-409, -456), (-406, -462), (-403, -466),
            (-399, -470), (-24, -745), (-23, -746)]


def _p(x, y):
    """Punto del dibujo -> píxel de la ventana."""
    return x * K, y * K


def _flat(pts):
    return [v for x, y in pts for v in _p(x, y)]


def _font(size):
    return ("Arial", -max(6, round(size * K)), "bold")


def _text(cv, x, base, text, size, tags="face"):
    """Texto que empieza en `x`, con la línea base en `base` (unidades del SVG)."""
    px, py = _p(x, base - 0.3465 * size)
    cv.create_text(px, py, text=text, anchor="w", fill=INK, font=_font(size), tags=tags)


def angle_of(pos):
    """Ángulo (grados, 0 = arriba, positivo en sentido horario) de la posición `pos` (0..9) de un selector."""
    return ANG0 + pos * ANG_STEP


def position_of(deg):
    """Posición (0..9) más cercana al ángulo `deg`."""
    return max(0, min(9, int(round((max(ANG0, min(-ANG0, deg)) - ANG0) / ANG_STEP))))


def positions(c):
    """Posición actual de cada selector."""
    r, pos = vg531t.settings(c)
    return {"range": r, "pct": pos, "func": vg531t.func_of(c)}


def draw_static(cv):
    """Parte fija del frontal: caja, rótulos, marcas y círculos de los selectores."""
    lw = max(1, round(53 * K))
    cv.create_rectangle(*_p(250, 250), *_p(7750, 11750), fill=BODY, outline=INK, width=lw, tags="face")
    _text(cv, 398, 1093, "VENGIM", 988)
    _text(cv, 450, 2142, "Un", 635)
    _text(cv, 5211, 11489, "VG531T", 635)
    _text(cv, 5170, 4117, "TIME", 635)
    _text(cv, 4750, 9701, "FUNC", 635)
    for letra, bx, by, tx, ty in UNIDADES:                      # cajas negras con la unidad del rango
        cv.create_rectangle(*_p(bx, by), *_p(bx + 716, by + 658), fill=INK, outline=INK, width=lw, tags="face")
        cv.create_text(*_p(tx, ty - 0.3465 * 635), text=letra, anchor="w", fill=WHITE, font=_font(635), tags="face")
    x0, y0, x1, y1 = 6855, 1615, 7571, 2273                     # símbolo de la bobina del relé
    cv.create_rectangle(*_p(x0, y0), *_p(x1, y1), outline=INK, width=lw, tags="face")
    cv.create_line(*_p(x0, y1), *_p(x1, y0), fill=INK, width=lw, tags="face")
    for ya, yb in ((1337, 1615), (2273, 2536)):
        cv.create_line(*_p(7216, ya), *_p(7216, yb), fill=INK, width=max(1, round(106 * K)), tags="face")
    for key, (cx, cy) in KNOBS.items():
        for i in range(10):                                   # marcas radiales
            a = math.radians(angle_of(i))
            sa, ca = math.sin(a), -math.cos(a)
            cv.create_line(*_p(cx + sa * 980, cy + ca * 980), *_p(cx + sa * 1258, cy + ca * 1258), fill=INK,
                           width=max(1, round(106 * K)), tags="face")
        if key == "range":                                    # separaciones entre los grupos S, m, h, d y ON/OFF
            for i in (1.5, 3.5, 5.5, 7.5):
                a = math.radians(angle_of(i))
                sa, ca = math.sin(a), -math.cos(a)
                cv.create_line(*_p(cx + sa * 980, cy + ca * 980), *_p(cx + sa * 1650, cy + ca * 1650), fill=INK,
                               width=max(1, round(106 * K)), tags="face")
        for text, x, base in LABELS[key]:
            _text(cv, x, base, text, 494)
        x, y = _p(cx, cy)
        r = KNOB_R * K
        cv.create_oval(x - r, y - r, x + r, y + r, fill=KNOB, outline=INK, width=lw, tags="face")


def draw_face(cv, c, live):
    """Dibuja lo que cambia: los punteros de los selectores y los indicadores."""
    cv.delete("dyn")
    lw = max(1, round(53 * K))
    for key, pos in positions(c).items():
        cx, cy = KNOBS[key]
        a = math.radians(angle_of(pos))
        ca, sa = math.cos(a), math.sin(a)
        pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in _PUNTERO]
        cv.create_polygon(*_flat(pts), fill=KNOB, outline=INK, width=lw, tags="dyn")
    if live:
        en, contando, rel = vg531t.leds(c, live)
        en = en and (not contando or int(SPIN["t"] * 4) % 2 == 0)    # Un parpadea mientras temporiza
    else:
        en = rel = False
    for (cx, on, col) in ((2037, en, GREEN_ON), (LED_R_X, rel, RED_ON)):
        x, y = _p(cx, 1923)
        r = 514 * K
        cv.create_oval(x - r, y - r, x + r, y + r, fill=col if on else OFF, outline=INK, width=lw, tags="dyn")


class VG531TWindow(VentanaDispositivo):
    """Frontal del VG531T de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"VENGIM VG531T  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=WHITE)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=2, wraplength=W - 12,
                             justify="center", anchor="n")   # alto fijo: la ventana no cambia de tamaño
        self.info.pack(fill=tk.X)
        self.cv.bind("<Button-1>", self._press)
        self.cv.bind("<B1-Motion>", self._drag)
        self.cv.bind("<Button-3>", self._press)
        self.cv.bind("<MouseWheel>", lambda e: self._wheel(e, 1 if e.delta > 0 else -1))
        self.cv.bind("<Button-4>", lambda e: self._wheel(e, 1))      # Linux
        self.cv.bind("<Button-5>", lambda e: self._wheel(e, -1))
        self._grab = None
        self.iniciar()

    # --- dibujo ---------------------------------------------------------------
    def refrescar(self):
        draw_face(self.cv, self.comp, self.app.sim)
        c = self.comp
        letra, titulo = vg531t.FUNCS[vg531t.func_of(c)]
        r = vg531t.forced(c)
        tiempo = f"Rango {r}" if r else f"Retardo ajustado: {vg531t.ct_mfs.fmt_time(vg531t.delay_of(c))}"
        self.info.config(text=f"{letra}: {titulo}\n{tiempo}")

    # --- mando de los selectores ------------------------------------------------
    def _which(self, x, y):
        """Selector más cercano al cursor ('range', 'pct', 'func') si está a su alcance, o None."""
        best, dist = None, HIT_R * K
        for key, (cx, cy) in KNOBS.items():
            kx, ky = _p(cx, cy)
            d = math.hypot(x - kx, y - ky)
            if d <= dist:
                best, dist = key, d
        return best

    def _changed(self):
        self.app.dirty = True
        sim = self.app.sim
        if sim:
            sim._settle()
        self.app.redraw()
        self.refrescar()

    def _set(self, key, pos):
        """Lleva el selector `key` a la posición `pos` (0..9)."""
        pos = max(0, min(9, pos))
        c = self.comp
        if pos == positions(c)[key]:
            return
        if key == "range":
            c["range"] = pos
        elif key == "pct":
            c["pot"] = vg531t.pot_for(pos)
        else:
            c["func"] = pos
            sim = self.app.sim
            if sim:                                       # al cambiar de función se reinicia la cuenta
                DISP[vg531t.TYPE].reiniciar(sim, c)
        self._changed()

    def _aim(self, key, x, y):
        kx, ky = _p(*KNOBS[key])
        self._set(key, position_of(math.degrees(math.atan2(x - kx, -(y - ky)))))

    def _press(self, e):
        key = self._grab = self._which(e.x, e.y)
        if key is None:
            return
        if e.num == 3:                                    # clic derecho: una posición hacia atrás
            self._set(key, positions(self.comp)[key] - 1)
        else:
            self._aim(key, e.x, e.y)

    def _drag(self, e):
        if self._grab is not None:
            self._aim(self._grab, e.x, e.y)

    def _wheel(self, e, d):
        key = self._which(e.x, e.y)
        if key is not None:
            self._set(key, positions(self.comp)[key] + d)
