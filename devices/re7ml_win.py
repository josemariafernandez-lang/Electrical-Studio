"""Ventana con el frontal del temporizador Schneider RE7ML11BU (se abre con doble clic al simular).

Se pueden girar el ajuste fino «X…%» (arriba), el selector de rango (en medio) y el selector «Function»
(abajo); los indicadores U/T y R1 siguen a la simulación. Mandos: arrastrar el ajuste fino o rueda del ratón
(de 1 en 1 %, con Mayús de 5 en 5); clic o rueda sobre el rango y la función (clic derecho para ir hacia atrás).
El frontal está dibujado con primitivas del lienzo a partir del SVG de 8000 x 12000 que dio el usuario (escala `K`).
"""
import math
import tkinter as tk

from . import re7ml
from dispositivos_win import VentanaDispositivo
from dispositivos import REGISTRO as DISP
from symbols.symcore import SPIN
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.03                                      # píxeles por unidad del dibujo (SVG de 8000 x 12000): 240 x 360, como el ABB
W, H = round(8000 * K), round(12000 * K)
SIZE = (W, H)
KNOBS = {"pct": (4624, 3246), "range": (3733, 5868), "func": (3733, 10381)}   # centros de los mandos
KNOB_R = 701
# zona sensible de cada mando (x0, y0, x1, y1): la ventanita y el mando
HITS = {"pct": (2625, 2488, 5324, 3971), "range": (3032, 5111, 5733, 6593), "func": (3032, 9624, 5733, 11106)}
BODY, WHITE, INK = Raw("#dddddd"), Raw("#ffffff"), Raw("#000000")
SCHNEIDER = Raw("#00a933")
OFF, GREEN_ON, YELLOW_ON = Raw("#b2b2b2"), Raw("#3ddc4a"), Raw("#ffd600")
NOTCH = Raw("#ff3030")

# Ventanitas (polígonos del SVG, con el hueco redondo del mando): la de «%» a la izquierda del mando
# y las de rango y función a su derecha (la de función es la de rango bajada 4514).
_V_PCT = [(2625, 2488), (4410, 2488), (4282, 2515), (4120, 2577), (3978, 2684), (3867, 2829), (3792, 3001),
          (3758, 3188), (3757, 3236), (3758, 3285), (3770, 3380), (3824, 3560), (3918, 3721), (4046, 3848),
          (4199, 3933), (4361, 3971), (2625, 3971)]
_V_RIGHT = [(3965, 5111), (5733, 5111), (5733, 6593), (3996, 6593), (4237, 6518), (4379, 6411), (4490, 6266),
            (4565, 6094), (4599, 5907), (4600, 5858), (4599, 5810), (4565, 5623), (4490, 5451), (4379, 5306),
            (4237, 5199), (4075, 5137), (3991, 5124)]
_V_FUNC = [(x, y + 4514) for x, y in _V_RIGHT]
# Cruz del mando: media longitud 616, media anchura de brazo 152
_CRUZ = [(152, -616), (152, -152), (616, -152), (616, 152), (152, 152), (152, 616), (-152, 616), (-152, 152),
         (-616, 152), (-616, -152), (-152, -152), (-152, -616)]


def _p(x, y):
    """Punto del dibujo -> píxel de la ventana."""
    return x * K, y * K


def _flat(pts):
    return [v for x, y in pts for v in _p(x, y)]


def _font(size, bold=True):
    return ("Arial", -max(6, round(size * K)), "bold" if bold else "normal")


def _text(cv, x, base, text, size, fill=INK, tags="face", anchor="w", bold=True):
    """Texto cuya línea base está en `base` (unidades del SVG)."""
    px, py = _p(x, base - 0.3465 * size)
    cv.create_text(px, py, text=text, anchor=anchor, fill=fill, font=_font(size, bold), tags=tags)


def knob_angle(key, c):
    """Ángulo (grados, 0 = arriba, positivo en sentido horario) del mando."""
    if key == "pct":
        return -135 + (re7ml.settings(c)[1] - re7ml.PCT_MIN) * 270 / (re7ml.PCT_MAX - re7ml.PCT_MIN)
    if key == "range":
        return -135 + re7ml.settings(c)[0] * 30
    return -90 + re7ml.func_of(c) * 180 / max(1, len(re7ml.FUNCS) - 1)


def draw_static(cv):
    """Parte fija del frontal: caja, cabecera, rótulos, flecha y ventanitas."""
    lw = max(1, round(53 * K))
    thick = max(2, round(53 * K))
    cv.create_rectangle(*_p(250, 250), *_p(7750, 11750), fill=BODY, outline=INK, width=lw, tags="face")
    cv.create_rectangle(*_p(250, 250), *_p(7750, 1464), fill=WHITE, outline=INK, width=lw, tags="face")
    _text(cv, 474, 1077, "Schneider", 635, SCHNEIDER)
    _text(cv, 1741, 2308, "U/T", 494)
    _text(cv, 1740, 3216, "R1", 494)
    _text(cv, 5809, 6063, "X….%", 635)
    _text(cv, 3207, 9462, "FUNCTION", 494)
    cv.create_line(*_p(5432, 3214), *_p(6655, 3214), *_p(6655, 5064), fill=INK, width=thick, tags="face")
    cv.create_polygon(*_flat([(6916, 5029), (6655, 5550), (6395, 5029)]), fill=INK, outline="", tags="face")
    for poly in (_V_PCT, _V_RIGHT, _V_FUNC):
        cv.create_polygon(*_flat(poly), fill=WHITE, outline=INK, width=lw, tags="face")
    for cx, cy in KNOBS.values():
        x, y = _p(cx, cy)
        r = KNOB_R * K
        cv.create_oval(x - r, y - r, x + r, y + r, fill=WHITE, outline=INK, width=lw, tags="face")


class _Dib:
    """Lápiz de los pictogramas de las funciones: reciben las coordenadas del dibujo del ABB (x absoluta
    con la ventanita centrada en 3700; dy hacia abajo desde su centro) y aquí se reducen a la ventanita de
    «Function» del RE7ML11BU."""
    CX, S = 5205, 0.55                                  # centro de la ventanita (a la derecha del hueco) y escala

    def __init__(self, cv, wy):
        self.cv, self.wy = cv, wy
        self.grueso = max(2, round(70 * K))

    def _x(self, x):
        return self.CX + (x - 3700) * self.S

    def _y(self, dy):
        return self.wy + dy * self.S

    def rect(self, xa, xb, hh, solid=False, aspa=False):
        """Caja de media altura `hh`: vacía, negra (`solid`) o con aspa."""
        x0, y0 = _p(self._x(xa), self._y(-hh))
        x1, y1 = _p(self._x(xb), self._y(hh))
        if aspa:
            for a, b, c2, d in ((x0, y0, x1, y1), (x0, y1, x1, y0)):
                self.cv.create_line(a, b, c2, d, fill=INK, width=max(1, round(self.grueso * 0.6)), tags="dyn")
        self.cv.create_rectangle(x0, y0, x1, y1, fill=INK if solid else "", outline=INK, width=self.grueso,
                                 tags="dyn")

    def texto(self, x, txt, size):
        px, py = _p(self._x(x), self.wy)
        self.cv.create_text(px, py, text=txt, anchor="center", fill=INK, font=_font(size * self.S), tags="dyn")

    def pulso(self, x0, x1, x2, x3, alto):
        """Pulso cuadrado: llano hasta x1, arriba hasta x2 y llano hasta x3."""
        lo, hi = self._y(alto), self._y(-alto)
        pts = [(x0, lo), (x1, lo), (x1, hi), (x2, hi), (x2, lo), (x3, lo)]
        self.cv.create_line(*[v for x, y in pts for v in _p(self._x(x), y)], fill=INK,
                            width=self.grueso, tags="dyn")

    def triangulo(self, puntos):
        pts = [(self._x(x), self._y(dy)) for x, dy in puntos]
        self.cv.create_polygon(*_flat(pts), fill="", outline=INK, width=self.grueso, tags="dyn")


def draw_face(cv, c, live):
    """Dibuja lo que cambia: números de las ventanitas, pictograma, cruces de los mandos e indicadores."""
    cv.delete("dyn")
    r, pct = re7ml.settings(c)
    lw = max(1, round(53 * K))
    # ventanita del ajuste fino (porcentaje)
    txt = str(pct)
    _text(cv, 3191, 3246 + 0.3465 * 635, txt, 635 if len(txt) < 3 else 470, tags="dyn", anchor="center")
    # ventanita del rango
    rng = re7ml.RANGES[r][0].replace(" ", "")
    if rng.endswith("min"):                                      # número arriba y «min» debajo
        _text(cv, 5170, 5858 - 100 + 0.3465 * 430, rng[:-3], 430, tags="dyn", anchor="center")
        _text(cv, 5170, 5858 + 280 + 0.3465 * 330, "min", 330, tags="dyn", anchor="center")
    else:
        size = 494 if len(rng) < 4 else 380
        _text(cv, 5170, 5858 + 0.3465 * size, rng, size, tags="dyn", anchor="center")
    # pictograma de la función elegida
    re7ml.FUNCIONES[re7ml.func_of(c)].pictograma(_Dib(cv, 10372))
    # cruces de los mandos (giran) con una marca roja en el brazo que apunta hacia arriba
    for key, (cx, cy) in KNOBS.items():
        a = math.radians(knob_angle(key, c))
        ca, sa = math.cos(a), math.sin(a)
        rot = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in _CRUZ]
        cv.create_polygon(*_flat(rot), fill=WHITE, outline=INK, width=lw, tags="dyn")
        p0 = _p(cx + 0.55 * 616 * sa, cy - 0.55 * 616 * ca)
        p1 = _p(cx + 0.9 * 616 * sa, cy - 0.9 * 616 * ca)
        cv.create_line(*p0, *p1, fill=NOTCH, width=max(2, round(110 * K)), capstyle="round", tags="dyn")
    if live:
        en, counting, r1 = re7ml.leds(c, live)
        ut = en and (not counting or int(SPIN["t"] * 4) % 2 == 0)
    else:
        ut = r1 = False
    cv.create_rectangle(*_p(447, 1778), *_p(1596, 2382), fill=GREEN_ON if ut else OFF, outline=INK, width=lw,
                        tags="dyn")
    cv.create_rectangle(*_p(448, 2742), *_p(1597, 3346), fill=YELLOW_ON if r1 else OFF, outline=INK, width=lw,
                        tags="dyn")


class RE7MLWindow(VentanaDispositivo):
    """Frontal del RE7ML11BU de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"Schneider RE7ML11BU  {comp.get('label', '')}")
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
        titulo = re7ml.FUNCS[re7ml.func_of(c)][1]
        self.info.config(text=f"{titulo}\nRetardo ajustado: {re7ml.ct_mfs.fmt_time(re7ml.delay_of(c))}")

    # --- mando de los selectores ------------------------------------------------
    def _which(self, x, y):
        """Mando bajo el cursor ('pct', 'range', 'func') o None."""
        for key, (x0, y0, x1, y1) in HITS.items():
            if x0 * K <= x <= x1 * K and y0 * K <= y <= y1 * K:
                return key
        return None

    def _changed(self):
        self.app.dirty = True
        sim = self.app.sim
        if sim:
            sim._settle()
        self.app.redraw()
        self.refrescar()

    def _set_range(self, step):
        c = self.comp
        i = max(0, min(len(re7ml.RANGES) - 1, re7ml.settings(c)[0] + step))
        if i != re7ml.settings(c)[0]:
            c["range"] = i
            self._changed()

    def _set_func(self, step):
        """Selector «Function»: va a la función siguiente o anterior (da la vuelta)."""
        c = self.comp
        c["func"] = (re7ml.func_of(c) + step) % len(re7ml.FUNCS)
        sim = self.app.sim
        if sim:                                           # al cambiar de función se reinicia la cuenta
            DISP[re7ml.TYPE].reiniciar(sim, c)
        self._changed()

    def _set_pct(self, pct):
        pct = max(re7ml.PCT_MIN, min(re7ml.PCT_MAX, int(round(pct))))
        if pct != re7ml.settings(self.comp)[1]:
            self.comp["pot"] = re7ml.pot_for(pct)
            self._changed()

    def _press(self, e):
        key = self._grab = self._which(e.x, e.y)
        if key == "range":
            self._set_range(-1 if e.num == 3 else 1)
        elif key == "func":
            self._set_func(-1 if e.num == 3 else 1)
        elif key == "pct":
            self._drag(e)

    def _drag(self, e):
        if self._grab != "pct":
            return
        kx, ky = _p(*KNOBS["pct"])
        deg = math.degrees(math.atan2(e.x - kx, -(e.y - ky)))      # 0 = arriba, horario +
        f = (max(-135.0, min(135.0, deg)) + 135.0) / 270.0
        self._set_pct(re7ml.PCT_MIN + f * (re7ml.PCT_MAX - re7ml.PCT_MIN))

    def _wheel(self, e, d):
        key = self._which(e.x, e.y)
        if key == "range":
            self._set_range(d)
        elif key == "func":
            self._set_func(d)
        elif key == "pct":
            self._set_pct(re7ml.settings(self.comp)[1] + d * (5 if e.state & 1 else 1))
