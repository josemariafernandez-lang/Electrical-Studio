"""Ventana con el frontal del temporizador digital GEYA GRT8-K1 (se abre con doble clic al simular).

Cinco microinterruptores (tres «T» de escala y dos «Fun» de función: un clic en el interruptor lo pasa de lado), dos
cifras de siete segmentos con sus teclas − (arriba) y + (abajo), y los indicadores Un (verde, parpadea contando) y R.
Dibujado con primitivas del lienzo a partir del SVG de 8000 x 12000 del usuario (escala `K`: 240 x 360 píxeles).
"""
import time
import tkinter as tk

from . import grt8k1
from dispositivos_win import VentanaDispositivo
from dispositivos import REGISTRO as DISP
from symbols.symcore import SPIN
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.03                                      # píxeles por unidad del dibujo (SVG de 8000 x 12000): 240 x 360
W, H = round(8000 * K), round(12000 * K)
SIZE = (W, H)
BODY, WHITE, INK, REDF = Raw("#dddddd"), Raw("#ffffff"), Raw("#000000"), Raw("#ff0000")
DIP_BG, TECLA, SEG_OFF = Raw("#808080"), Raw("#b2b2b2"), Raw("#2c2c2c")
GREEN_ON, GREEN_OFF, ORANGE_ON, ORANGE_OFF = Raw("#00a933"), Raw("#b2b2b2"), Raw("#ff4000"), Raw("#b2b2b2")
PULSADO = Raw("#8a8a8a")
FILAS_Y = [2784, 3384, 3984, 4584, 5184]                         # parte alta de cada microinterruptor (alto 500)
DIP_X0, DIP_X1 = 1443, 3000                                      # el interruptor ocupa x 1443..3000; su botón mide 557
REPITE_PRIMERA_MS, REPITE_MS = 500, 120
# Segmentos de la cifra de las decenas (x0, y0, x1, y1); la de las unidades está 2500 más allá
SEGS = {"a": (2292, 7290, 3083, 7553), "g": (2292, 8265, 3083, 8528), "d": (2292, 9241, 3083, 9504),
        "f": (1964, 7492, 2229, 8284), "e": (1964, 8489, 2229, 9280), "b": (3134, 7492, 3398, 8284),
        "c": (3134, 8489, 3398, 9280)}
DIGITO_DX = 2500
CIFRAS = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg",
          "7": "abc", "8": "abcdefg", "9": "abcdfg"}
# Teclas: nombre -> (x0, y0, x1, y1, cifra, delta): arriba «−» y abajo «+» de cada cifra
TECLAS = {"dec-": (2224, 6099, 3086, 6962, "dec", -1), "dec+": (2224, 9891, 3086, 10754, "dec", 1),
          "uni-": (4743, 6100, 5605, 6963, "uni", -1), "uni+": (4743, 9892, 5605, 10755, "uni", 1)}


def _p(x, y):
    return x * K, y * K


def _flat(pts):
    return [v for p in pts for v in p]


def _font(size):
    return ("Arial", -max(6, round(size * K)), "bold")


def _text(cv, x, base, text, size):
    px, py = _p(x, base - 0.3465 * size)
    cv.create_text(px, py, text=text, anchor="w", fill=INK, font=_font(size), tags="face")


def draw_static(cv):
    lw = max(1, round(53 * K))
    cv.create_rectangle(*_p(250, 250), *_p(7750, 11750), fill=BODY, outline=INK, width=lw, tags="face")
    _text(cv, 398, 1093, "GEYA", 988)
    _text(cv, 450, 2142, "Un", 635)
    _text(cv, 6940, 2142, "R", 635)
    _text(cv, 4711, 11489, "GRT8-K1", 635)
    cv.create_rectangle(*_p(1250, 2666), *_p(3250, 5818), fill=REDF, outline=INK, width=lw, tags="face")
    _text(cv, 3797, 3867, "T", 635)
    _text(cv, 3797, 5361, "Fun", 635)
    for ya, yb in ((3041, 3041), (3641, 3641), (4255, 4255), (4841, 4841), (5444, 5444)):    # llaves T y Fun
        cv.create_line(*_p(3335, ya), *_p(3656, yb), fill=INK, width=lw, tags="face")
    cv.create_line(*_p(3646, 4281), *_p(3646, 3016), fill=INK, width=lw, tags="face")
    cv.create_line(*_p(3646, 5468), *_p(3646, 4815), fill=INK, width=lw, tags="face")
    for x0, x1 in ((1750, 3560), (4250, 6060)):                    # fondo negro de las cifras
        cv.create_rectangle(*_p(x0, 7130), *_p(x1, 9716), fill=INK, outline=INK, width=lw, tags="face")
    for x0, x1 in ((2224, 3086), (4743, 5605)):                    # teclas: − arriba y + abajo
        for y0 in (6099, 9891):
            cv.create_rectangle(*_p(x0, y0), *_p(x1, y0 + 863), fill=TECLA, outline=INK, width=lw, tags="face")
        cx = (x0 + x1) // 2
        cv.create_rectangle(*_p(cx - 280, 6420), *_p(cx + 280, 6664), fill=BODY, outline=INK, width=lw, tags="face")
        cv.create_polygon(*_flat([_p(cx + dx, 10320 + dy) for dx, dy in (
            (-90, -295), (90, -295), (90, -90), (295, -90), (295, 90), (90, 90), (90, 295), (-90, 295),
            (-90, 90), (-295, 90), (-295, -90), (-90, -90))]), fill=BODY, outline=INK, width=lw, tags="face")


def draw_face(cv, c, live, pulsado=(), parpadeo=True):
    """Dibuja lo que cambia: microinterruptores, cifras, teclas pulsadas e indicadores."""
    cv.delete("dyn")
    lw = max(1, round(53 * K))
    for fila, y0 in enumerate(FILAS_Y):
        cv.create_rectangle(*_p(DIP_X0, y0), *_p(DIP_X1, y0 + 500), fill=DIP_BG, outline=INK, width=lw, tags="dyn")
        x0 = DIP_X1 - 557 if grt8k1.fila_derecha(c, fila) else DIP_X0
        cv.create_rectangle(*_p(x0, y0), *_p(x0 + 557, y0 + 500), fill=WHITE, outline=INK, width=lw, tags="dyn")
    for i, ch in enumerate(str(grt8k1.cifras(c)[0]) + str(grt8k1.cifras(c)[1])):
        on = set(CIFRAS[ch])
        for seg, (x0, y0, x1, y1) in SEGS.items():
            dx = DIGITO_DX * i
            cv.create_rectangle(*_p(x0 + dx, y0), *_p(x1 + dx, y1), fill=WHITE if seg in on else SEG_OFF,
                                outline="", tags="dyn")
    for nombre, (x0, y0, x1, y1, _c, _d) in TECLAS.items():
        if nombre in pulsado:
            cv.create_rectangle(*_p(x0 + 90, y0 + 90), *_p(x1 - 90, y1 - 90), fill="", outline=PULSADO,
                                width=max(2, round(160 * K)), tags="dyn")                  # tecla pulsada: marco oscuro
    if live:
        en, counting, rel = grt8k1.leds(c, live)
        un = en and (not counting or parpadeo)
    else:
        un = rel = False
    for cx, on, color_on, color_off in ((2037, un, GREEN_ON, GREEN_OFF), (6237, rel, ORANGE_ON, ORANGE_OFF)):
        x, y = _p(cx, 1924)
        r = 514 * K
        cv.create_oval(x - r, y - r, x + r, y + r, fill=color_on if on else color_off, outline=INK, width=lw,
                       tags="dyn")


class GRT8K1Window(VentanaDispositivo):
    """Frontal del GRT8-K1 de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"GEYA GRT8-K1  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=WHITE)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=2, wraplength=W - 12,
                             justify="center", anchor="n")   # alto fijo: la ventana no cambia de tamaño
        self.info.pack(fill=tk.X)
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self._pulsado, self._rep = set(), None
        self.iniciar()

    # --- dibujo ---------------------------------------------------------------
    def refrescar(self):
        c = self.comp
        draw_face(self.cv, c, self.app.sim, self._pulsado, int(SPIN["t"] * 4) % 2 == 0)
        n = grt8k1.func_of(c)
        esc = grt8k1.ESCALAS[grt8k1.rango_of(c)]
        tiempo = "" if grt8k1.forced(c) else f"   {grt8k1.valor(c):02d} = {grt8k1.delay_of(c):g} s"
        self.info.config(text=f"{grt8k1.FUNCS[n][0]}: {grt8k1.FUNCS[n][1]}\n{esc}{tiempo}")

    # --- mandos ------------------------------------------------------------------
    def _donde(self, x, y):
        """('fila', n) para un microinterruptor, ('tecla', nombre) para una tecla o None (píxeles de la ventana)."""
        for nombre, (x0, y0, x1, y1, _c, _d) in TECLAS.items():
            if x0 * K <= x <= x1 * K and y0 * K <= y <= y1 * K:
                return "tecla", nombre
        for fila, y0 in enumerate(FILAS_Y):
            if DIP_X0 * K <= x <= DIP_X1 * K and y0 * K <= y <= (y0 + 500) * K:
                return "fila", fila
        return None

    def _changed(self, reinicia=False):
        self.app.dirty = True
        sim = self.app.sim
        if sim:
            if reinicia:
                DISP[grt8k1.TYPE].reiniciar(sim, self.comp)      # al cambiar de función o de escala se reinicia
            sim._settle()
        self.app.redraw()
        self.refrescar()

    def _press(self, e):
        d = self._donde(e.x, e.y)
        if d is None:
            return
        tipo, que = d
        if tipo == "fila":
            pon = not grt8k1.fila_derecha(self.comp, que)
            grt8k1.pon_fila(self.comp, que, pon)
            self._changed(reinicia=True)
            return
        self._pulsado = {que}
        self._tecla(que)
        self._rep = self.after(REPITE_PRIMERA_MS, lambda: self._repite(que))

    def _tecla(self, nombre):
        _x0, _y0, _x1, _y1, cual, delta = TECLAS[nombre]
        grt8k1.cambia_cifra(self.comp, cual, delta)
        self._changed()

    def _repite(self, nombre):
        self._tecla(nombre)
        self._rep = self.after(REPITE_MS, lambda: self._repite(nombre))

    def _release(self, e):
        if self._rep is not None:
            self.after_cancel(self._rep)
            self._rep = None
        self._pulsado = set()
        self.refrescar()
