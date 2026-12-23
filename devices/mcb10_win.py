"""Ventana con el frontal del temporizador digital SAMWHA MCB-10 (se abre con doble clic al simular).

Pantalla LCD de siete segmentos (arriba el tiempo en curso; abajo la letra de la función y el tiempo ajustado, con
las unidades H M S y las flechas ▲ ▼), indicador del relé y los botones SET y ADJ. Los menús están en `mcb10.Menu`.
Mandos con el ratón: SET: pulsación corta = siguiente ajuste; larga (2 s) = entrar o salir del menú. ADJ: dentro del
menú cambia el valor (mantenido repite y acelera); en marcha, mantenerlo 2 s entra en el menú (la hoja pide pulsar
SET y ADJ a la vez, que con el ratón no se puede).
Dibujado con primitivas del lienzo a partir del SVG de 8000 x 12000 del usuario (escala `K`: 240 x 360 píxeles).
"""
import time
import tkinter as tk

from . import mcb10
from dispositivos_win import VentanaDispositivo
from dispositivos import REGISTRO as DISP
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.03
W, H = round(8000 * K), round(12000 * K)
SIZE = (W, H)
BODY, WHITE, INK = Raw("#dddddd"), Raw("#ffffff"), Raw("#000000")
LCD, SEG_ON, SEG_OFF = Raw("#dee6ef"), Raw("#0b2545"), Raw("#b4c7dc")
LED_ON, LED_OFF = Raw("#ff4000"), Raw("#b2b2b2")
PULSADO = Raw("#555555")
BTN = {"set": (2551, 9477), "adj": (5451, 9477)}               # centros de los botones
BTN_R, BTN_HIT_R = 653, 1000
LARGA_MS = 2000
REPITE_PRIMERA_MS, REPITE_MS = 600, 250
SALIR_S = 60.0

# Cifras grandes de arriba y de abajo, y la pequeña de la letra: origen de cada cifra y segmentos respecto de él
_TOP = {"a": (0, 1749, 899, 300), "g": (0, 2856, 899, 299), "d": (0, 3964, 899, 300),
        "f": (-374, 1978, 301, 900), "e": (-374, 3111, 301, 897), "b": (954, 1978, 301, 900), "c": (954, 3111, 301, 897)}
_BOT = {"a": (0, 4585, 707, 236), "g": (0, 5456, 707, 235), "d": (0, 6327, 707, 236),
        "f": (-294, 4765, 237, 708), "e": (-294, 5656, 237, 706), "b": (750, 4765, 237, 708), "c": (750, 5656, 237, 706)}
_LET = {"a": (0, 4999, 561, 186), "g": (0, 5687, 561, 186), "d": (0, 6378, 561, 187),
        "f": (-233, 5141, 188, 561), "e": (-233, 5846, 188, 560), "b": (595, 5141, 187, 561), "c": (595, 5846, 187, 560)}
DIGITOS_TOP, DIGITOS_BOT, DIGITO_LET = (1529, 3785, 5828), (2794, 4490, 6096), 1132
COLON_TOP = ((2954, 2562, 300, 317), (2955, 3126, 300, 317))
COLON_BOT = ((3861, 5250, 236, 224), (3862, 5651, 236, 224))
PUNTO_TOP, PUNTO_BOT = (5110, 3964, 240, 300), (5530, 6327, 220, 236)    # entre la segunda y la tercera cifra
LETRAS_UNIDAD = {"H": 1058, "M": 2134, "S": 3258}
FLECHAS = {"u": [(4840, 6950), (5341, 7701), (4340, 7701)], "d": [(6440, 7700), (6941, 6949), (5940, 6949)]}


def _p(x, y):
    return x * K, y * K


def _font(size):
    return ("Arial", -max(6, round(size * K)), "bold")


def _text(cv, x, base, text, size, fill=INK, tags="face"):
    px, py = _p(x, base - 0.3465 * size)
    cv.create_text(px, py, text=text, anchor="w", fill=fill, font=_font(size), tags=tags)


def _rect(cv, x, y, w, h, fill, tags="dyn"):
    cv.create_rectangle(*_p(x, y), *_p(x + w, y + h), fill=fill, outline="", tags=tags)


def draw_static(cv):
    lw = max(1, round(53 * K))
    cv.create_rectangle(*_p(250, 252), *_p(7750, 11752), fill=BODY, outline=INK, width=lw, tags="face")
    _text(cv, 398, 1095, "SAMWHA", 940)
    _text(cv, 4900, 953, "MCB-10", 635)
    cv.create_rectangle(*_p(750, 1450), *_p(7250, 7950), fill=LCD, outline=INK, width=lw, tags="face")
    _text(cv, 1925, 8647, "SET", 635)
    _text(cv, 4896, 8647, "ADJ", 635)
    ancho = max(1, round(106 * K))
    for (x0, y0), (x1, y1) in (((1553, 11200), (2120, 11200)), ((2954, 11200), (3501, 11200)),
                                ((2867, 10911), (2101, 11200))):          # símbolo de contacto abierto
        cv.create_line(*_p(x0, y0), *_p(x1, y1), fill=INK, width=ancho, tags="face")


def _cifra(cv, x0, segs, car, activo=True):
    on = set(mcb10.CARACTERES.get(car, "")) if activo else set()
    for s, (dx, y, w, h) in segs.items():
        _rect(cv, x0 + dx, y, w, h, SEG_ON if s in on else SEG_OFF)


def draw_face(cv, c, live, menu, pulsado=(), parpadeo=True):
    """Dibuja lo que cambia: la pantalla, el indicador del relé y los botones."""
    cv.delete("dyn")
    lw = max(1, round(53 * K))
    p = menu.pantalla(c, live)
    vis = lambda parte: parpadeo or p.parpadea != parte             # ¿se ve ahora este elemento?
    for gx, car in zip(DIGITOS_TOP, p.arriba):
        _cifra(cv, gx, _TOP, car, vis("arriba") and vis("letra"))
    for gx, car in zip(DIGITOS_BOT, p.abajo):
        _cifra(cv, gx, _BOT, car, vis("abajo"))
    _cifra(cv, DIGITO_LET, _LET, p.letra, vis("letra"))
    for x, y, w, h in COLON_TOP:
        _rect(cv, x, y, w, h, SEG_ON if p.dos_puntos_arriba and vis("arriba") else SEG_OFF)
    for x, y, w, h in COLON_BOT:
        _rect(cv, x, y, w, h, SEG_ON if p.dos_puntos_abajo and vis("abajo") else SEG_OFF)
    _rect(cv, *PUNTO_TOP, SEG_ON if p.punto_arriba == 1 and vis("arriba") else SEG_OFF)
    _rect(cv, *PUNTO_BOT, SEG_ON if p.punto_abajo == 1 and vis("abajo") else SEG_OFF)
    for letra, x in LETRAS_UNIDAD.items():
        on = letra in p.unidades and vis("unidad")
        _text(cv, x, 7690, letra, 988, fill=SEG_ON if on else SEG_OFF, tags="dyn")
    for lado, pts in FLECHAS.items():
        on = p.flecha == lado and vis("flecha") and (parpadeo or not p.flecha_parpadea)
        cv.create_polygon(*[v for q in pts for v in _p(*q)], fill=SEG_ON if on else SEG_OFF, outline="", tags="dyn")
    rel = bool(live and mcb10.leds(c, live)[2])
    x, y = _p(5466, 10935)
    r = 542 * K
    cv.create_oval(x - r, y - r, x + r, y + r, fill=LED_ON if rel else LED_OFF, outline=INK, width=lw, tags="dyn")
    for nombre, (cx, cy) in BTN.items():
        x, y = _p(cx, cy)
        r = BTN_R * K
        cv.create_oval(x - r, y - r, x + r, y + r, fill=PULSADO if nombre in pulsado else INK, outline=INK,
                       width=lw, tags="dyn")


class MCB10Window(VentanaDispositivo):
    """Frontal del MCB-10 de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"SAMWHA MCB-10  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=WHITE)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=2, wraplength=W - 12,
                             justify="center", anchor="n")   # alto fijo: la ventana no cambia de tamaño
        self.info.pack(fill=tk.X)
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self.menu = mcb10.Menu()
        self._pulsado, self._larga, self._rep, self._n_rep = set(), None, None, 0
        self._tocado = time.monotonic()
        self.iniciar()

    # --- dibujo ---------------------------------------------------------------
    def refrescar(self):
        if self.menu.abierto and not mcb10.alimentado(self.comp, self.app.sim):
            self.menu.estado = "run"                              # sin alimentación el menú se cierra
        if self.menu.abierto and time.monotonic() - self._tocado > SALIR_S:
            self.menu.estado = "run"                              # 60 s sin tocar nada: sale del ajuste
        draw_face(self.cv, self.comp, self.app.sim, self.menu, self._pulsado, int(time.monotonic() * 2) % 2 == 0)
        c = self.comp
        letra, titulo = mcb10.FUNCS[mcb10.func_of(c)]
        fmt = mcb10.ct_mfs.fmt_time
        tiempos = (f"ton {fmt(mcb10.t_of(c, 1))}   toff {fmt(mcb10.t_of(c, 2))}" if mcb10.dos_tiempos(c)
                   else f"Tiempo ajustado: {fmt(mcb10.t_of(c, 1))}")
        self.info.config(text=f"{letra}: {titulo}\n{tiempos}")

    # --- botones ----------------------------------------------------------------
    def _boton(self, x, y):
        """'set', 'adj' o None según el punto (píxeles de la ventana)."""
        for nombre, (cx, cy) in BTN.items():
            if ((x - cx * K) ** 2 + (y - cy * K) ** 2) ** 0.5 <= BTN_HIT_R * K:
                return nombre
        return None

    def _changed(self, func=False):
        self.app.dirty = True
        sim = self.app.sim
        if sim:
            if func:
                DISP[mcb10.TYPE].reiniciar(sim, self.comp)       # al cambiar de función se reinicia
            sim._settle()
        self.app.redraw()
        self.refrescar()

    def _press(self, e):
        b = self._boton(e.x, e.y)
        if b is None or not mcb10.alimentado(self.comp, self.app.sim):
            return                                                # electrónico: sin alimentación no se configura
        self._tocado = time.monotonic()
        self._pulsado = {b}
        if b == "set" or not self.menu.abierto:                  # larga: entrar (SET o ADJ) o salir (SET)
            self._larga = self.after(LARGA_MS, self._boton_larga)
        else:
            self._n_rep = 0
            self._ajusta()
            if self.menu.edita_valor():
                self._rep = self.after(REPITE_PRIMERA_MS, self._repite)
        self.refrescar()

    def _release(self, e):
        if self._larga is not None:                               # soltó antes de los 2 s
            self.after_cancel(self._larga)
            self._larga = None
            if "set" in self._pulsado and mcb10.alimentado(self.comp, self.app.sim):
                self.menu.set(self.comp)
                self._changed()
        if self._rep is not None:
            self.after_cancel(self._rep)
            self._rep = None
        self._pulsado = set()
        self._tocado = time.monotonic()
        self.refrescar()

    def _boton_larga(self):
        self._larga = None
        if mcb10.alimentado(self.comp, self.app.sim):
            self.menu.larga(self.comp)
        self.refrescar()

    def _ajusta(self):
        n = self._n_rep
        self._changed(func=self.menu.adj(self.comp, 1 if n < 12 else 5 if n < 32 else 10))

    def _repite(self):
        self._n_rep += 1
        self._ajusta()
        self._rep = self.after(REPITE_MS, self._repite)
