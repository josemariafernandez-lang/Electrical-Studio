"""Ventana con el frontal del temporizador digital GEYA GRT8-X1 (se abre con doble clic al simular).

Display de dos cifras de siete segmentos, indicador R del relé y los botones MD (pulsación corta = siguiente ajuste,
larga de 3 s = menú de función) y ▲ (cambia el valor; mantenido, repite). El menú está en `grt8x1.Menu`.
Dibujado con primitivas del lienzo a partir del SVG de 8000 x 12000 del usuario (escala `K`: 240 x 360 píxeles).
"""
import time
import tkinter as tk

from . import grt8x1
from dispositivos_win import VentanaDispositivo
from dispositivos import REGISTRO as DISP
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.03                                      # píxeles por unidad del dibujo (SVG de 8000 x 12000): 240 x 360
W, H = round(8000 * K), round(12000 * K)
SIZE = (W, H)
BODY, WHITE, INK = Raw("#dddddd"), Raw("#ffffff"), Raw("#000000")
RED, GREY = Raw("#ff0000"), Raw("#808080")
SEG_OFF, LED_OFF, LED_ON = Raw("#ececec"), Raw("#b2b2b2"), Raw("#ff4000")
PULSADO = Raw("#555555")
MD_C, UP_C, BTN_R = (2551, 9876), (5451, 9876), 650             # centros y radio de los dos botones
BTN_HIT = {"md": (1523, 7973, 3551, 10751), "up": (4423, 7973, 6451, 10751)}    # zona sensible (rectángulo)
LARGA_MS = 3000                                                  # pulsación larga de MD
REPITE_PRIMERA_MS, REPITE_MS = 500, 120                          # repetición de ▲ mantenida
SALIR_S = 60.0                                                   # sin tocar nada se sale del ajuste
# Segmentos de la cifra de la izquierda (x0, y0, x1, y1); la de la derecha está 2427 más allá
SEGS = {"a": (2249, 2472, 3340, 2836), "g": (2249, 3816, 3340, 4180), "d": (2249, 5165, 3340, 5529),
        "f": (1795, 2750, 2159, 3842), "e": (1795, 4126, 2159, 5218), "b": (3412, 2750, 3776, 3842),
        "c": (3412, 4126, 3776, 5218)}
DIGITO_DX = 2427
PUNTO = (3999, 5350, 135)                                        # punto decimal de la cifra izquierda (x, y, radio)


def _p(x, y):
    return x * K, y * K


def _font(size):
    return ("Arial", -max(6, round(size * K)), "bold")


def _text(cv, x, base, text, size, tags="face"):
    """Texto que empieza en `x`, con la línea base en `base` (unidades del SVG)."""
    px, py = _p(x, base - 0.3465 * size)
    cv.create_text(px, py, text=text, anchor="w", fill=INK, font=_font(size), tags=tags)


def draw_static(cv):
    lw = max(1, round(53 * K))
    cv.create_rectangle(*_p(250, 250), *_p(7750, 11750), fill=BODY, outline=INK, width=lw, tags="face")
    _text(cv, 398, 1093, "GEYA", 988)
    _text(cv, 4711, 11489, "GRT8-X1", 635)
    cv.create_rectangle(*_p(500, 1650), *_p(7500, 3999), fill=RED, outline=INK, width=lw, tags="face")
    cv.create_rectangle(*_p(500, 3966), *_p(7500, 7749), fill=GREY, outline=INK, width=lw, tags="face")
    cv.create_rectangle(*_p(1500, 2249), *_p(6500, 5820), fill=WHITE, outline=INK, width=lw, tags="face")
    _text(cv, 6373, 7641, "R", 635)
    _text(cv, 2075, 8846, "MD", 635)
    for x0, x1 in ((1550, 3551), (4450, 6451)):                   # marcos de los botones
        cv.create_rectangle(*_p(x0, 8000), *_p(x1, 10751), outline=INK, width=lw, tags="face")
    cv.create_polygon(*_p(5446, 8174), *_p(5947, 8925), *_p(4946, 8925), fill=INK, outline=INK,
                      width=max(1, round(106 * K)), tags="face")


def draw_face(cv, c, live, menu, pulsado=(), parpadeo=True):
    """Dibuja lo que cambia: display, indicador R y botones."""
    cv.delete("dyn")
    lw = max(1, round(53 * K))
    cifras, parpadea = menu.pantalla(c, live)
    if len(cifras) == 1:
        cifras = [(" ", False)] + cifras                          # un solo carácter: va en la cifra de la derecha
    for i, (ch, punto) in enumerate(cifras[:2]):
        on = set(grt8x1.CARACTERES.get(ch, "")) if (parpadeo or not parpadea) else set()
        for seg, (x0, y0, x1, y1) in SEGS.items():
            dx = DIGITO_DX * i
            cv.create_rectangle(*_p(x0 + dx, y0), *_p(x1 + dx, y1), fill=RED if seg in on else SEG_OFF,
                                outline="", tags="dyn")
        if punto and i == 0 and (parpadeo or not parpadea):
            x, y, r = PUNTO
            cv.create_oval(*_p(x - r, y - r), *_p(x + r, y + r), fill=RED, outline="", tags="dyn")
    rel = bool(live and grt8x1.leds(c, live)[2])
    x, y = _p(6586, 6515)
    r = 514 * K
    cv.create_oval(x - r, y - r, x + r, y + r, fill=LED_ON if rel else LED_OFF, outline=INK, width=lw, tags="dyn")
    for nombre, (cx, cy) in (("md", MD_C), ("up", UP_C)):
        x, y = _p(cx, cy)
        r = BTN_R * K
        cv.create_oval(x - r, y - r, x + r, y + r, fill=PULSADO if nombre in pulsado else INK, outline=INK,
                       width=lw, tags="dyn")


class GRT8X1Window(VentanaDispositivo):
    """Frontal del GRT8-X1 de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"GEYA GRT8-X1  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=WHITE)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=2, wraplength=W - 12,
                             justify="center", anchor="n")   # alto fijo: la ventana no cambia de tamaño
        self.info.pack(fill=tk.X)
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self.menu = grt8x1.Menu()
        self._pulsado, self._larga, self._rep = set(), None, None
        self._tocado = time.monotonic()
        self.iniciar()

    # --- dibujo ---------------------------------------------------------------
    def refrescar(self):
        if self.menu.estado != "run" and not grt8x1.alimentado(self.comp, self.app.sim):
            self.menu.estado = "run"                              # sin alimentación el menú se cierra
        if self.menu.estado != "run" and time.monotonic() - self._tocado > SALIR_S:
            self.menu.estado = "run"                              # 60 s sin tocar nada: sale del ajuste
        draw_face(self.cv, self.comp, self.app.sim, self.menu, self._pulsado, int(time.monotonic() * 2) % 2 == 0)
        c = self.comp
        n = grt8x1.func_of(c)
        tiempos = "" if grt8x1.sin_tiempos(c) else f"T1 {grt8x1.t_of(c, 1):g} s" + (
            f"   T2 {grt8x1.t_of(c, 2):g} s" if grt8x1.dos_tiempos(c) else "")
        self.info.config(text=f"{grt8x1.FUNCS[n][0]}: {grt8x1.FUNCS[n][1]}\n{tiempos}")

    # --- botones ----------------------------------------------------------------
    def _boton(self, x, y):
        """'md', 'up' o None según el punto (píxeles de la ventana)."""
        for nombre, (x0, y0, x1, y1) in BTN_HIT.items():
            if x0 * K <= x <= x1 * K and y0 * K <= y <= y1 * K:
                return nombre
        return None

    def _changed(self, func=False):
        self.app.dirty = True
        sim = self.app.sim
        if sim:
            if func:
                DISP[grt8x1.TYPE].reiniciar(sim, self.comp)      # al cambiar de función se reinicia
            sim._settle()
        self.app.redraw()
        self.refrescar()

    def _press(self, e):
        b = self._boton(e.x, e.y)
        if b is None or not grt8x1.alimentado(self.comp, self.app.sim):
            return                                                # electrónico: sin alimentación no se configura
        self._tocado = time.monotonic()
        self._pulsado = {b}
        if b == "md":
            self._larga = self.after(LARGA_MS, self._md_larga)
        else:
            self._sube()
            self._rep = self.after(REPITE_PRIMERA_MS, self._repite)
        self.refrescar()

    def _release(self, e):
        if "md" in self._pulsado and self._larga is not None:    # soltó antes de los 3 s: pulsación corta
            self.after_cancel(self._larga)
            self._larga = None
            if grt8x1.alimentado(self.comp, self.app.sim):
                self.menu.md_corta(self.comp)
        if self._rep is not None:
            self.after_cancel(self._rep)
            self._rep = None
        self._pulsado = set()
        self._tocado = time.monotonic()
        self.refrescar()

    def _md_larga(self):
        self._larga = None
        if grt8x1.alimentado(self.comp, self.app.sim):
            self.menu.md_larga(self.comp)
        self.refrescar()

    def _sube(self):
        self._changed(func=self.menu.sube(self.comp))

    def _repite(self):
        self._sube()
        self._rep = self.after(REPITE_MS, self._repite)
