"""Ventana con el frontal del temporizador SAMWHA ERX-20 (se abre con doble clic al simular).

Tres selectores de diez posiciones: «Xn» (arriba: multiplicador 0,1 a 1,0), «tm» (en medio: a..k, tiempo máximo de
1 s a 30 h) y «Fn» (abajo: función 1 a 10). A la derecha, los indicadores ON (alimentado), relé, S (T cerrada) y M
(estado: encendido, y parpadea mientras cuenta). Mandos: clic o arrastre sobre un selector lo lleva hacia donde se
apunta; clic derecho o rueda del ratón lo mueven una posición.
Dibujado con primitivas del lienzo a partir del SVG de 8000 x 12000 del usuario (escala `K`: 240 x 360 píxeles).
"""
import math
import tkinter as tk

from . import erx20
from .grt8_win import _PUNTERO
from symbols.symcore import SPIN
from dispositivos_win import VentanaDispositivo
from dispositivos import REGISTRO as DISP
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.03
W, H = round(8000 * K), round(12000 * K)
SIZE = (W, H)
KNOBS = {"xn": (2878, 1867), "tm": (2893, 6357), "fn": (2892, 9957)}      # centros de los selectores
KNOB_R = 866
HIT_R = 2000
ANG_STEP = 180.0 / 7                         # grados entre posiciones; la 9.ª (índice 8) apunta hacia arriba
ANG0 = -8 * ANG_STEP
BODY, WHITE, INK = Raw("#dddddd"), Raw("#ffffff"), Raw("#000000")
KNOB = Raw("#81aca6")
OFF, RED_ON, GREEN_ON = Raw("#b2b2b2"), Raw("#ff0000"), Raw("#00a933")
LABELS = {"fn": [("1", 3373, 11518), ("2", 2738, 11630), ("3", 2155, 11518), ("4", 1647, 11118),
                 ("5", 1328, 10418), ("6", 1329, 9818), ("7", 1647, 9118), ("8", 2155, 8790),
                 ("9", 2739, 8630), ("10", 3356, 8790)],
          "tm": [("a", 3374, 7918), ("b", 2739, 8030), ("c", 2156, 7918), ("d", 1648, 7518),
                 ("e", 1329, 6818), ("f", 1330, 6218), ("g", 1588, 5482), ("h", 2156, 5142),
                 ("i", 2812, 5006), ("k", 3369, 5166)],
          "xn": [("0.2", 2997, 3519), ("0.4", 1098, 3141), ("0.6", 800, 1441), ("0.8", 1550, 691),
                 ("1.0", 3551, 691)]}
NOMBRES = {"xn": "Xn", "tm": "tm", "fn": "Fn"}
CAJAS = {"xn": 1399, "tm": 5897, "fn": 9534}  # y superior del rótulo negro de cada selector (x 3840..5153, alto 962)
LEDS = {"on": (1128, "ON", 2028), "rele": (3446, None, 0), "s": (5626, "S", 6526), "m": (9263, "M", 10163)}


def _p(x, y):
    return x * K, y * K


def _flat(pts):
    return [v for x, y in pts for v in _p(x, y)]


def _font(size):
    return ("Arial", -max(6, round(size * K)), "bold")


def _text(cv, x, base, text, size, fill=INK, tags="face"):
    px, py = _p(x, base - 0.3465 * size)
    cv.create_text(px, py, text=text, anchor="w", fill=fill, font=_font(size), tags=tags)


def angle_of(idx):
    """Ángulo (grados, 0 = arriba, positivo en sentido horario) de la posición `idx` (0..9) de un selector."""
    return ANG0 + idx * ANG_STEP


def position_of(deg):
    """Posición (0..9) más cercana al ángulo `deg` (se compara el ángulo en círculo, sin saltos)."""
    def dist(i):
        d = (deg - angle_of(i)) % 360.0
        return min(d, 360.0 - d)
    return min(range(10), key=dist)


def positions(c):
    return {"xn": erx20.xn_of(c), "tm": erx20.tm_of(c), "fn": erx20.func_of(c)}


def draw_static(cv):
    lw = max(1, round(53 * K))
    cv.create_rectangle(*_p(250, 250), *_p(7750, 11750), fill=BODY, outline=INK, width=lw, tags="face")
    _text(cv, 440, 4297, "SAMWHA", 706)
    _text(cv, 5411, 11490, "ERX-20", 635)
    for key, (cx, cy) in KNOBS.items():
        for i in range(10):                                   # marcas radiales (en Xn, más largas las pares)
            a = math.radians(angle_of(i))
            sa, ca = math.sin(a), -math.cos(a)
            largo = 1450 if key == "xn" and i % 2 == 1 else 1169 if key == "xn" else 1312
            ini = 927 if key != "xn" or i % 2 == 1 else 913
            cv.create_line(*_p(cx + sa * ini, cy + ca * ini), *_p(cx + sa * largo, cy + ca * largo), fill=INK,
                           width=max(1, round(107 * K)), tags="face")
        for text, x, base in LABELS[key]:
            _text(cv, x, base, text, 494)
        x, y = _p(cx, cy)
        r = KNOB_R * K
        cv.create_oval(x - r, y - r, x + r, y + r, fill=KNOB, outline=INK, width=lw, tags="face")
        cv.create_rectangle(*_p(3840, CAJAS[key]), *_p(5153, CAJAS[key] + 962), fill=INK, outline=INK, tags="face")
        _text(cv, 4090, CAJAS[key] + 701, NOMBRES[key], 635, fill=WHITE)
    for clave, (y0, texto, base) in LEDS.items():
        if texto:
            _text(cv, 6809, base, texto, 494)
    # símbolo del relé junto a su indicador
    cv.create_rectangle(*_p(6828, 3887), *_p(7599, 4600), outline=INK, width=lw, tags="face")
    cv.create_line(*_p(6828, 4600), *_p(7599, 3887), fill=INK, width=lw, tags="face")
    cv.create_line(*_p(7216, 3583), *_p(7216, 3968), fill=INK, width=lw, tags="face")
    cv.create_line(*_p(7216, 4504), *_p(7216, 4889), fill=INK, width=lw, tags="face")


def estado(c, live):
    """Indicadores encendidos: dict con on, rele, s, m y si m parpadea."""
    if not live:
        return dict(on=False, rele=False, s=False, m=False, parpadea=False)
    en, contando, rel = erx20.leds(c, live)
    return dict(on=en, rele=rel, s=erx20.senal_t(c, live), m=en, parpadea=contando)


def draw_face(cv, c, live):
    cv.delete("dyn")
    lw = max(1, round(53 * K))
    for key, idx in positions(c).items():
        cx, cy = KNOBS[key]
        a = math.radians(angle_of(idx))
        ca, sa = math.cos(a), math.sin(a)
        pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in _PUNTERO]
        cv.create_polygon(*_flat(pts), fill=KNOB, outline=INK, width=lw, tags="dyn")
    st = estado(c, live)
    parpadeo_on = int(SPIN["t"] * 4) % 2 == 0
    enc = dict(on=st["on"], rele=st["rele"], s=st["s"], m=st["m"] and (not st["parpadea"] or parpadeo_on))
    for clave, (y0, _t, _b) in LEDS.items():
        col = GREEN_ON if clave == "rele" else RED_ON
        cv.create_rectangle(*_p(5807, y0), *_p(6578, y0 + 1488), fill=col if enc[clave] else OFF, outline=INK,
                            width=lw, tags="dyn")


class ERX20Window(VentanaDispositivo):
    """Frontal del ERX-20 de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"SAMWHA ERX-20  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=WHITE)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=3, wraplength=W - 12,
                             justify="center", anchor="n")
        self.info.pack(fill=tk.X)
        self.cv.bind("<Button-1>", self._press)
        self.cv.bind("<B1-Motion>", self._drag)
        self.cv.bind("<Button-3>", self._press)
        self.cv.bind("<MouseWheel>", lambda e: self._wheel(e, 1 if e.delta > 0 else -1))
        self.cv.bind("<Button-4>", lambda e: self._wheel(e, 1))      # Linux
        self.cv.bind("<Button-5>", lambda e: self._wheel(e, -1))
        self._grab = None
        self.iniciar()

    def refrescar(self):
        draw_face(self.cv, self.comp, self.app.sim)
        c = self.comp
        titulo = erx20.FUNCS[erx20.func_of(c)][1]
        letra, tm, _ = erx20.TM[erx20.tm_of(c)]
        self.info.config(text=f"{titulo}\ntm = {letra} -> {tm}\n"
                              f"Retardo ajustado: {erx20.ct_mfs.fmt_time(erx20.delay_of(c))}")

    def _which(self, x, y):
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
        pos = max(0, min(9, pos))
        c = self.comp
        if pos == positions(c)[key]:
            return
        c[key] = pos
        if key == "fn":
            sim = self.app.sim
            if sim:                                       # al cambiar de función se reinicia la cuenta
                DISP[erx20.TYPE].reiniciar(sim, c)
        self._changed()

    def _aim(self, key, x, y):
        kx, ky = _p(*KNOBS[key])
        self._set(key, position_of(math.degrees(math.atan2(x - kx, -(y - ky)))))

    def _press(self, e):
        key = self._grab = self._which(e.x, e.y)
        if key is None:
            return
        if e.num == 3:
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
