"""Ventana con el frontal del temporizador ABB CT-MFS.21S (se abre con doble clic al simular).

Se pueden girar los selectores «T Range» (1) y «Time» (2); los tres indicadores (U/T, R1, R2)
siguen a la simulación. «Function» (3) cambia entre la función A (a la conexión) y la B (a la
desconexión); «Inst. Del.» (4) elige si R2 es instantáneo (I) o temporizado (D).
El frontal está dibujado con primitivas del lienzo a partir del SVG de 10000 x 15000 (escala `K`).
"""
import math
import tkinter as tk

from . import ct_mfs
from dispositivos_win import VentanaDispositivo
from dispositivos import REGISTRO as DISP
from symbols.symcore import SPIN
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.024                                     # píxeles por unidad del dibujo (SVG de 10000 x 15000)
W, H = round(10000 * K), round(15000 * K)
SIZE = (W, H)
KNOB_X, KNOB_R = 5385, 751                    # centro y radio de los selectores
ROWS = {"inst": 4218, "range": 7251, "time": 10184, "func": 13217}   # y de cada selector
WIN_Y = {"inst": 4202, "range": 7250, "time": 10250, "func": 13302}  # y de cada ventanita
WIN_X0, WIN_X1 = 2750, 4560                     # ventanitas (más anchas para «300 min»)
LEDS = (("ut", 7000), ("r1", 9150), ("r2", 11250))                    # arriba de cada indicador
LABELS = {"inst": (("Inst. Del.", 2946), ("2.c/o", 3814)), "range": (("T Range", 6025),),
          "time": (("Time", 9092),), "func": (("Function", 12060),)}
OFF, GREEN_ON, YELLOW_ON = Raw("#b2b2b2"), Raw("#3ddc4a"), Raw("#ffd600")
INK, GREY, WHITE = Raw("#000000"), Raw("#666666"), Raw("#ffffff")
RED, PALE, NOTCH = Raw("#ff0000"), Raw("#fff3b0"), Raw("#ff3030")


def _p(x, y):
    """Punto del dibujo -> píxel de la ventana."""
    return x * K, y * K


def _flat(pts):
    return [v for x, y in pts for v in _p(x, y)]


def _font(size, bold=False):
    return ("Arial", -max(6, round(size * K)), "bold" if bold else "normal")


def _text(cv, x, base, text, size, bold=False, fill=WHITE, tags="face", anchor="w"):
    px, py = _p(x, base - 0.3465 * size)
    cv.create_text(px, py, text=text, anchor=anchor, fill=fill, font=_font(size, bold), tags=tags)


def knob_angle(key, c):
    """Ángulo (grados, 0 = arriba, positivo en sentido horario) del selector."""
    if key == "range":
        return -150 + ct_mfs.settings(c)[0] * 30
    if key == "time":
        return -135 + ct_mfs.settings(c)[1] * 270
    if key == "func":
        return -90 + ct_mfs.func_of(c) * 180 / max(1, len(ct_mfs.FUNCS) - 1)
    if key == "inst":
        return 0 if ct_mfs.inst_of(c) else 90                     # «I» arriba, «D» a la derecha
    return 0


def draw_static(cv):
    """Parte fija del frontal (cabecera, rótulos, flechas, huecos de los indicadores)."""
    lw = max(1, round(53 * K))
    cv.create_rectangle(*_p(250, 250), *_p(9750, 2000), fill=RED, outline=INK, width=lw, tags="face")
    cv.create_rectangle(*_p(250, 2000), *_p(9750, 14750), fill=GREY, outline=INK, width=lw, tags="face")
    _text(cv, 537, 1649, "ABB", 1411, True)
    _text(cv, 5827, 3166, "CT-MFS", 988, True)
    thick = max(2, round(106 * K))
    cv.create_line(*_p(6450, 3500), *_p(9700, 3500), fill=WHITE, width=thick, tags="face")
    cv.create_line(*_p(6450, 3500), *_p(6450, 14658), fill=WHITE, width=thick, tags="face")
    for key, y in ROWS.items():                           # selectores (la cruz es dinámica)
        cx, cy = _p(KNOB_X, y)
        r = KNOB_R * K
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=OFF, outline=INK, width=lw, tags="face")
    for (key, top), name, lx in zip(LEDS, ("U/T", "R1", "R2"), (6925, 7225, 7225)):
        _text(cv, lx, top + 1010, name, 776)
    for key, y in ROWS.items():                           # rótulos con corchete y flecha
        wy = WIN_Y[key]
        for txt, base in LABELS[key]:
            _text(cv, 972 if key == "inst" else 984, base, txt, 776)
        top = LABELS[key][0][1] - 226
        ya = wy + 50
        cv.create_line(*_p(904, top), *_p(579, top), fill=WHITE, width=thick, tags="face")
        cv.create_line(*_p(572, top - 55), *_p(572, ya + 50), fill=WHITE, width=thick, tags="face")
        cv.create_line(*_p(564, ya), *_p(2232, ya), fill=WHITE, width=thick, tags="face")
        cv.create_polygon(*_flat([(2199, ya - 250), (2699, ya), (2199, ya + 250)]), fill=WHITE,
                          outline="", tags="face")


class _Dib:
    """Lápiz de los pictogramas: dibuja en la ventanita «Function» con las coordenadas del SVG
    (x absoluta; dy, hacia abajo desde el centro `wy` de la ventanita)."""

    def __init__(self, cv, wy):
        self.cv, self.wy = cv, wy
        self.grueso = max(2, round(90 * K))              # trazo de las cajas

    def rect(self, xa, xb, hh, solid=False, aspa=False):
        """Caja de media altura `hh`: vacía, negra (`solid`) o con aspa."""
        x0, y0 = _p(xa, self.wy - hh)
        x1, y1 = _p(xb, self.wy + hh)
        if aspa:
            for a, b, c2, d in ((x0, y0, x1, y1), (x0, y1, x1, y0)):
                self.cv.create_line(a, b, c2, d, fill=INK, width=max(1, round(60 * K)), tags="dyn")
        self.cv.create_rectangle(x0, y0, x1, y1, fill=INK if solid else "", outline=INK,
                                 width=self.grueso, tags="dyn")

    def texto(self, x, txt, size):
        _text(self.cv, x, self.wy, txt, size, True, INK, "dyn", "center")

    def pulso(self, x0, x1, x2, x3, alto):
        """Pulso cuadrado: llano hasta x1, arriba hasta x2 y llano hasta x3."""
        lo, hi = self.wy + alto, self.wy - alto
        self.cv.create_line(*_p(x0, lo), *_p(x1, lo), *_p(x1, hi), *_p(x2, hi), *_p(x2, lo), *_p(x3, lo),
                            fill=INK, width=max(2, round(80 * K)), tags="dyn")

    def triangulo(self, puntos):
        """Triángulo vacío con vértices (x, dy)."""
        self.cv.create_polygon(*_flat([(x, self.wy + dy) for x, dy in puntos]), fill="", outline=INK,
                               width=self.grueso, tags="dyn")


def draw_face(cv, c, live):
    """Dibuja los elementos que cambian: ventanitas, cruces de los selectores e indicadores."""
    cv.delete("dyn")
    r, pot = ct_mfs.settings(c)
    label, color, _ = ct_mfs.RANGES[r]
    tint = WHITE if color == "w" else PALE
    wins = {"inst": ("I" if ct_mfs.inst_of(c) else "D", WHITE), "range": (label, tint),
            "time": (f"{ct_mfs.scale_value(c):.1f}".rstrip("0").rstrip("."), tint),
            "func": (None, WHITE)}
    lw = max(1, round(53 * K))
    for key, y in ROWS.items():
        wy = WIN_Y[key]
        text, fill = wins[key]
        cv.create_polygon(*_flat([(WIN_X0, wy + 1000), (WIN_X0, wy - 1000), (WIN_X1, wy - 500),
                                  (WIN_X1, wy + 500)]), fill=fill, outline=INK, width=lw, tags="dyn")
        if text is None:                                  # pictograma de la función elegida
            ct_mfs.FUNCIONES[ct_mfs.func_of(c)].pictograma(_Dib(cv, wy))
        else:
            cx = (WIN_X0 + WIN_X1) / 2 - 80
            if text.endswith(" min"):                     # «300» arriba y «min» debajo, más grande
                _text(cv, cx, wy - 200, text[:-4], 520, True, INK, "dyn", "center")
                _text(cv, cx, wy + 260, "min", 440, True, INK, "dyn", "center")
            else:
                _text(cv, cx, wy, text, 560, True, INK, "dyn", "center")
        kx, ky = _p(KNOB_X, y)
        rr = 630 * K
        a = math.radians(knob_angle(key, c))
        for da in (0, 90):                                # cruz girada
            dx, dy = math.sin(a + math.radians(da)) * rr, -math.cos(a + math.radians(da)) * rr
            cv.create_line(kx - dx, ky - dy, kx + dx, ky + dy, fill=WHITE, width=max(2, round(123 * K)),
                           tags="dyn")
        dx, dy = math.sin(a), -math.cos(a)                # marca roja en el borde, hacia donde apunta
        cv.create_line(kx + dx * 560 * K, ky + dy * 560 * K, kx + dx * 730 * K, ky + dy * 730 * K,
                       fill=NOTCH, width=max(2, round(160 * K)), capstyle="round", tags="dyn")
    if live:
        en, counting, r1, r2 = ct_mfs.leds(c, live)
        ut = en and (not counting or int(SPIN["t"] * 4) % 2 == 0)
    else:
        ut = r1 = r2 = False
    for (key, top), (on, col) in zip(LEDS, ((ut, GREEN_ON), (r1, YELLOW_ON), (r2, YELLOW_ON))):
        cv.create_rectangle(*_p(8500, top), *_p(9250, top + 1500), fill=col if on else OFF,
                            outline=INK, width=lw, tags="dyn")


class CTMFSWindow(VentanaDispositivo):
    """Frontal del CT-MFS.21S de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"ABB CT-MFS.21S  {comp.get('label', '')}")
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
        titulo = ct_mfs.FUNCS[ct_mfs.func_of(c)][1]
        self.info.config(text=f"{titulo}\nRetardo ajustado: {ct_mfs.fmt_time(ct_mfs.delay_of(c))}")

    # --- mando de los selectores ------------------------------------------------
    def _which(self, x, y):
        """Selector bajo el cursor ('inst', 'range', 'time', 'func') o None."""
        for key in ("inst", "range", "time", "func"):
            _, ky = _p(KNOB_X, ROWS[key])
            if 2700 * K <= x <= 6200 * K and abs(y - ky) <= 1100 * K:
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
        i = max(0, min(len(ct_mfs.RANGES) - 1, ct_mfs.settings(c)[0] + step))
        if i != ct_mfs.settings(c)[0]:
            c["range"] = i
            self._changed()

    def _set_inst(self, instantaneo):
        """Selector «Inst. Del.»: True = «I» (R2 instantáneo), False = «D» (R2 temporizado)."""
        c = self.comp
        if ct_mfs.inst_of(c) != instantaneo:
            c["inst"] = int(instantaneo)
            self._changed()

    def _set_func(self, step):
        """Selector «Function»: cambia entre las funciones disponibles."""
        c = self.comp
        n = len(ct_mfs.FUNCS)
        c["func"] = (ct_mfs.func_of(c) + step) % n
        sim = self.app.sim
        if sim:                                           # al cambiar de función se reinicia la cuenta
            DISP[ct_mfs.TYPE].reiniciar(sim, c)
        self._changed()

    def _set_pot(self, p):
        p = ct_mfs.settings(dict(self.comp, pot=p))[1]            # ajustada a saltos de 0,1
        if abs(p - ct_mfs.settings(self.comp)[1]) > 1e-6:
            self.comp["pot"] = p
            self._changed()

    def _press(self, e):
        key = self._grab = self._which(e.x, e.y)
        if key == "inst":
            self._set_inst(not ct_mfs.inst_of(self.comp))
        elif key == "range":
            self._set_range(-1 if e.num == 3 else 1)
        elif key == "func":
            self._set_func(-1 if e.num == 3 else 1)
        elif key == "time":
            self._drag(e)

    def _drag(self, e):
        if self._grab != "time":
            return
        kx, ky = _p(KNOB_X, ROWS["time"])
        deg = math.degrees(math.atan2(e.x - kx, -(e.y - ky)))      # 0 = arriba, horario +
        self._set_pot((max(-135.0, min(135.0, deg)) + 135.0) / 270.0)

    def _wheel(self, e, d):
        key = self._which(e.x, e.y)
        if key == "inst":
            self._set_inst(d < 0)                       # hacia arriba (horario): «D»; hacia abajo: «I»
        elif key == "range":
            self._set_range(d)
        elif key == "func":
            self._set_func(d)
        elif key == "time":
            paso = 1.0 if e.state & 1 else 0.1                    # Mayús: de 1 en 1
            self._set_pot(ct_mfs.pot_for(self.comp, round(ct_mfs.scale_value(self.comp) + d * paso, 1)))
