"""Ventana con el frontal del controlador de pesaje (se abre con doble clic al simular).

Dibujado con primitivas del lienzo a partir de la imagen del frontal (888 x 455 píxeles, escala `S`): arriba la pantalla
principal (peso neto, cinco cifras de siete segmentos con punto decimal), debajo la secundaria (bruto, unidad o ajuste de
un relé), los indicadores OUT1, OUT2, OUT3 y PEAK y las cuatro teclas: Fn (verde), 0V ">" , ▲ T y ENT. Las pulsaciones
largas (2 s): punto decimal (Fn), cero guardado (>), tipos de tara (▲) y borrado del pico (ENT); ver `pesaje.py`. Bajo el frontal, un cuadro
numérico estándar da el peso en gramos mientras no llegue por Modbus.
"""
import time
import tkinter as tk

from . import pesaje as P
from dispositivos_win import VentanaDispositivo
from tema import Raw                                    # colores del aparato: no cambian en modo oscuro

S = 0.48                                                # píxeles por píxel de la imagen
W, H = round(888 * S), round(455 * S)
SIZE = (W, H)
LARGA_S = 2.0                                           # duración de una pulsación larga
BLUE, INK, PANEL, WHITE = Raw("#3465a4"), Raw("#000000"), Raw("#333333"), Raw("#ffffff")
SEG_ON, SEG_OFF, PTO_ON, PTO_OFF = Raw("#ff4000"), Raw("#4a2218"), Raw("#ff0000"), Raw("#5c1414")
AMB_ON, AMB_OFF = Raw("#ff2a1a"), Raw("#5a1410")
VERDE, NARANJA, PULSADA = Raw("#18a000"), Raw("#ff8000"), Raw("#ffd080")

# Segmentos encendidos por carácter (a arriba, b/c derecha arriba/abajo, d abajo, e/f izquierda abajo/arriba, g medio)
CIFRAS = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc",
          "8": "abcdefg", "9": "abcdfg", "-": "g", " ": "", "_": "d",
          "A": "abcefg", "b": "cdefg", "C": "adef", "c": "deg", "d": "bcdeg", "E": "adefg", "F": "aefg", "G": "acdef",
          "g": "abcdfg", "H": "bcefg", "h": "cefg", "i": "c", "J": "bcde", "L": "def", "n": "ceg", "N": "abcef", "K": "acefg", "m": "ace", "M": "ace", "x": "bcefg", "X": "bcefg", "Y": "bcdfg", "v": "cde", "k": "acefg", "o": "cdeg",
          "P": "abefg", "p": "abefg", "r": "eg", "S": "acdfg", "s": "acdfg", "t": "defg", "U": "bcdef", "u": "cde",
          "V": "bcdef", "y": "bcdfg", "Z": "abdeg", "W": "bcdef", "e": "adefg", "a": "abcefg", ".": ""}

PRINCIPAL = dict(x0=33, paso=120.5, y=33, w=88, h=207, t=22, dy=231, dx=104, r=11)
SECUNDARIA = dict(x0=33, paso=70, y=290, w=50, h=118, t=13, dy=407, dx=60, r=6)
LAMPARAS = (("OUT1", 447), ("OUT2", 571), ("OUT3", 695), ("PEAK", 820))
TECLAS = (("fn", 447), ("der", 571), ("arr", 694), ("ent", 816))
TECLA_Y, TECLA_R = 387, 42


def _p(x, y):
    return x * S, y * S


def _poly(cv, pts, fill, tags="dyn"):
    cv.create_polygon(*[v for x, y in pts for v in _p(x, y)], fill=fill, outline=fill, tags=tags)


def segmentos(x, y, w, h, t, hueco=3):
    """Polígonos de los siete segmentos de una cifra de caja (x, y, w, h) y grosor t."""
    xl, xr, yt, ym, yb = x + t / 2, x + w - t / 2, y + t / 2, y + h / 2, y + h - t / 2

    def hor(yc, x0, x1):
        return [(x0, yc), (x0 + t / 2, yc - t / 2), (x1 - t / 2, yc - t / 2), (x1, yc), (x1 - t / 2, yc + t / 2), (x0 + t / 2, yc + t / 2)]

    def ver(xc, y0, y1):
        return [(xc, y0), (xc + t / 2, y0 + t / 2), (xc + t / 2, y1 - t / 2), (xc, y1), (xc - t / 2, y1 - t / 2), (xc - t / 2, y0 + t / 2)]
    g = hueco + t / 2
    return dict(a=hor(yt, xl + hueco, xr - hueco), g=hor(ym, xl + hueco, xr - hueco), d=hor(yb, xl + hueco, xr - hueco),
                f=ver(xl, yt + hueco, ym - hueco), e=ver(xl, ym + hueco, yb - hueco),
                b=ver(xr, yt + hueco, ym - hueco), c=ver(xr, ym + hueco, yb - hueco))


def _pantalla(cv, g, texto, punto, apagada=None):
    """Cinco cifras con sus puntos. `apagada`: índice de una cifra en blanco (cursor parpadeando)."""
    for i in range(P.CONTADORES):
        x = g["x0"] + i * g["paso"]
        ch = texto[i] if i < len(texto) else " "
        lit = "" if i == apagada else CIFRAS.get(ch, "")
        for s, pts in segmentos(x, g["y"], g["w"], g["h"], g["t"]).items():
            _poly(cv, pts, SEG_ON if s in lit else SEG_OFF)
        cx, cy = _p(x + g["dx"], g["dy"])
        r = g["r"] * S
        col = PTO_ON if punto == i or punto == "*" else PTO_OFF
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=col, outline=col, tags="dyn")


def draw_static(cv):
    cv.create_rectangle(*_p(8, 8), *_p(880, 447), fill=BLUE, outline=INK, width=max(2, round(6 * S)), tags="face")
    cv.create_rectangle(*_p(18, 18), *_p(650, 255), fill=PANEL, outline=WHITE, width=max(2, round(4 * S)), tags="face")
    draw_botones(cv)
    cv.create_rectangle(*_p(18, 278), *_p(389, 425), fill=PANEL, outline=WHITE, width=max(2, round(4 * S)), tags="face")
    for nombre, x in LAMPARAS:
        px, py = _p(x, 284)
        cv.create_text(px, py, text=nombre, fill=INK, font=("Arial", -round(26 * S), "bold"), tags="face")


def _trazo(cv, pts, ancho=7):
    cv.create_line(*[v for x, y in pts for v in _p(x, y)], fill=INK, width=max(2, round(ancho * S)), capstyle="round",
                   joinstyle="round", tags="dyn")


def _punta(cv, a, b, c):
    _poly(cv, [a, b, c], INK)


def _tecla(cv, nombre, x, pulsada):
    """Una tecla redonda con su dibujo: Fn con la flecha de retorno, 0V con el cheurón >, ▲ T con el cheurón ^ y ENT con el óvalo de dos flechas."""
    cx, cy = _p(x, TECLA_Y)
    r = TECLA_R * S
    col = {"fn": VERDE}.get(nombre, NARANJA)
    cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=PULSADA if pulsada else col, outline=INK, width=max(1, round(5 * S)), tags="dyn")
    f = ("Arial", -round(27 * S), "bold")
    y = TECLA_Y
    if nombre == "fn":
        cv.create_text(cx, cy - 15 * S, text="Fn", font=f, fill=INK, tags="dyn")
        _trazo(cv, [(x + 15, y + 4), (x + 15, y + 20), (x - 12, y + 20)])
        _punta(cv, (x - 22, y + 20), (x - 8, y + 11), (x - 8, y + 29))
    elif nombre == "der":
        cv.create_text(cx - 24 * S, cy - 16 * S, text="0", font=f, fill=INK, tags="dyn")
        cv.create_text(cx - 24 * S, cy + 16 * S, text="V", font=f, fill=INK, tags="dyn")
        _trazo(cv, [(x - 4, y - 24), (x + 18, y), (x - 4, y + 24)], 9)
    elif nombre == "arr":
        _trazo(cv, [(x - 20, y - 2), (x, y - 24), (x + 20, y - 2)], 9)
        cv.create_text(cx, cy + 16 * S, text="T", font=f, fill=INK, tags="dyn")
    else:
        cv.create_text(cx, cy - 14 * S, text="ENT", font=f, fill=INK, tags="dyn")
        cv.create_oval(*_p(x - 20, y + 5), *_p(x + 20, y + 27), outline=INK, width=max(2, round(5 * S)), tags="dyn")
        _punta(cv, (x - 24, y + 12), (x - 12, y + 12), (x - 18, y + 22))
        _punta(cv, (x + 24, y + 20), (x + 12, y + 20), (x + 18, y + 10))


AYUDA = (690, 28, 70)                         # botones de la esquina superior derecha (x, y y lado, en la imagen original)
RESET = (780, 28, 70)
TEXTO_AYUDA = ("Controlador de células de carga WSS 313WC.\n\n"
               "Están implementadas la mayor parte de funciones del dispositivo:\n\n"
               "- Parámetros grupo 1: unidad de medida, posición del punto decimal, peso máximo y función de la entrada digital.\n"
               "- Parámetros grupo 2 (calibración): solo se puede realizar la calibración mediante una masa patrón.\n"
               "- Parámetros grupo 3: están implementadas todas las funciones de las tres salidas.\n"
               "- Parámetros grupo 4: no se ha implementado ninguna funcionalidad.\n"
               "- Parámetros grupo 6: solo se ha implementado la salida analógica en tensión.\n\n"
               "Los demás parámetros se pueden recorrer y editar, pero no afectan a la simulación.\n\n"
               "El botón R devuelve el dispositivo a los valores de fábrica.")


def draw_botones(cv):
    for (bx, by, bl), letra in ((RESET, "R"), (AYUDA, "?")):
        x0, y0 = _p(bx, by); x1, y1 = _p(bx + bl, by + bl)
        cv.create_rectangle(x0, y0, x1, y1, fill=PANEL, outline=WHITE, width=max(1, round(3 * S)), tags="face")
        m = 9
        a0, b0 = _p(bx + m, by + m); a1, b1 = _p(bx + bl - m, by + bl - m)
        cv.create_rectangle(a0, b0, a1, b1, fill=INK, outline=WHITE, tags="face")
        cx, cy = _p(bx + bl / 2, by + bl / 2)
        cv.create_text(cx, cy, text=letra, fill=WHITE, font=("Segoe UI", max(8, round(40 * S)), "bold"), tags="face")


def draw_face(cv, c, live, pulsada=None, parpadeo=True, todo=False):
    """Lo que cambia: cifras, puntos, indicadores y teclas."""
    cv.delete("dyn")
    on = bool(live is not None and P.alimentado(c, live))
    if on:
        up, lo, dup, dlo, apagada = P.pantalla(live, c, parpadeo)
    else:
        up = lo = " " * P.CONTADORES
        dup = dlo = apagada = None
    if on and todo:                                       # tras restablecer: toda la pantalla encendida
        up = lo = "88888"; dup = dlo = "*"; apagada = None
    _pantalla(cv, PRINCIPAL, up, dup, apagada)
    _pantalla(cv, SECUNDARIA, lo, dlo)
    for nombre, x in LAMPARAS:
        enc = on and (P.rele(live, c, int(nombre[-1])) if nombre != "PEAK" else P.pico_en_pantalla(live, c))
        if on and nombre != "PEAK" and P.en_espera(live, c, int(nombre[-1])):
            enc = parpadeo                                    # contando el retardo antes de cambiar: parpadea
        if on and nombre == "PEAK" and P.pico_esperando(live, c):
            enc = parpadeo                                    # viendo el pico sin pico válido: parpadea esperando uno
        cx, cy = _p(x - 38, 299)
        cv.create_rectangle(cx, cy, *_p(x + 38, 339), fill=AMB_ON if enc else AMB_OFF, outline=INK, width=max(1, round(4 * S)), tags="dyn")
    for nombre, x in TECLAS:
        _tecla(cv, nombre, x, nombre == pulsada)


class PesajeWindow(VentanaDispositivo):
    """Frontal del controlador de pesaje de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"Controlador de pesaje  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=BLUE)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=4, wraplength=W - 12, justify="center", anchor="n")
        self.info.pack(fill=tk.X)
        from tkinter import ttk
        marco = self.peso_marco = tk.Frame(self)
        marco.pack(pady=(0, 8))
        tk.Label(marco, text="Peso (célula de carga):", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 6))
        self.peso_txt = tk.StringVar(value=self._texto_peso())
        self.peso_sp = ttk.Spinbox(marco, from_=-99999, to=999999, increment=1, width=9, justify="right",
                                   textvariable=self.peso_txt, command=lambda: self._aplica_peso(self.peso_txt.get()))
        self.peso_sp.pack(side=tk.LEFT)
        tk.Label(marco, text="g", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(4, 0))
        for ev in ("<Return>", "<KP_Enter>", "<FocusOut>", "<KeyRelease>"):
            self.peso_sp.bind(ev, lambda e: self._aplica_peso(self.peso_txt.get()))
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self._pulsada, self._t, self._larga, self._job_larga, self._con_larga = None, None, False, None, False
        self._todo = False
        self.iniciar()

    def _texto_peso(self):
        v = self.app.sim.analogicas.get(self.comp.get("label"), self.comp.get("pesom", 0.0)) if self.app.sim else 0.0
        return f"{float(v):g}"

    def _aplica_peso(self, texto):
        """Fija el peso a mano (sin servidor Modbus). Devuelve False si el texto aún no es un número válido."""
        try:
            v = float(str(texto).replace(",", "."))
        except ValueError:
            return False
        v = max(-99999.0, min(999999.0, v))
        if self.comp.get("pesom") != v:
            self.comp["pesom"] = v
            self.app.dirty = True
            self.app.sim._settle()
        return True

    def refrescar(self):
        sim, c = self.app.sim, self.comp
        enl = self.app.enlace
        if sim is not None and (c.get("label") in sim.analogicas or (enl is not None and enl.conectado)):   # conectado a un servidor Modbus: el cuadro se oculta
            if self.peso_marco.winfo_ismapped():
                self.peso_marco.pack_forget()
        else:
            if not self.peso_marco.winfo_ismapped():
                self.peso_marco.pack(pady=(0, 8))
            if self.focus_get() is not self.peso_sp:
                self.peso_txt.set(self._texto_peso())
        draw_face(self.cv, c, sim, self._pulsada, int(self._ahora() * 3) % 2 == 0, self._todo)
        if P.alimentado(c, sim):
            onoff = lambda v: "ON" if v else "OFF"
            u = P.unidad(c)
            self.info.config(text=f"Neto {P.texto_neto(sim, c)} {u}   Bruto {P.texto_bruto(sim, c)} {u}\n"
                                  f"OUT1 {onoff(P.rele(sim, c, 1))}   OUT2 {onoff(P.rele(sim, c, 2))}   OUT3 {onoff(P.rele(sim, c, 3))}\n"
                                  f"{P.descripcion(sim, c)}")
        else:
            self.info.config(text="Sin alimentación en 20-19")

    def _ahora(self):
        return time.monotonic()

    def _tecla(self, x, y):
        for nombre, kx in TECLAS:
            cx, cy = _p(kx, TECLA_Y)
            if (x - cx) ** 2 + (y - cy) ** 2 <= (TECLA_R * S) ** 2:
                return nombre
        return None

    @staticmethod
    def _en(boton, x, y):
        bx, by, bl = boton
        x0, y0 = _p(bx, by); x1, y1 = _p(bx + bl, by + bl)
        return x0 <= x <= x1 and y0 <= y <= y1

    def _ayuda(self):
        from tkinter import messagebox
        messagebox.showinfo("WSS 313WC", TEXTO_AYUDA, parent=self)

    def _restablecer(self):
        """Pide confirmación y, si se acepta, deja el dispositivo con los valores de fábrica (pantalla entera 1 s)."""
        from tkinter import messagebox
        if messagebox.askokcancel("Restablecer 313WC", "¿Restablecer el dispositivo a los valores de fábrica?\n"
                                  "Se perderá toda la configuración, el cero y la tara.", parent=self):
            P.restaurar(self.app.sim, self.comp)
            if P.alimentado(self.comp, self.app.sim):
                self._todo = True
                self.after(1000, self._fin_todo)
            self.app.dirty = True
            self.app.redraw()
            self.refrescar()

    def _fin_todo(self):
        self._todo = False
        self.refrescar()

    def _press(self, e):
        if self._en(RESET, e.x, e.y):
            self._restablecer()
            return
        if self._en(AYUDA, e.x, e.y):
            self._ayuda()
            return
        self._pulsada = self._tecla(e.x, e.y)
        self._t, self._larga = self._ahora(), False
        self._con_larga = bool(self._pulsada and P.larga_posible(self.app.sim, self.comp, self._pulsada))
        if self._con_larga:
            self._job_larga = self.after(int(LARGA_S * 1000), self._vigila)
        self.refrescar()

    def _vigila(self):
        """Pulsación larga: se ejecuta al cumplir el tiempo, sin esperar a soltar."""
        self._job_larga = None
        if self._pulsada and not self._larga:
            self._larga = True
            self._pulsa(self._pulsada, True)

    def _pulsa(self, k, larga):
        if P.tecla(self.app.sim, self.comp, k, larga):
            self.app.dirty = True
        self.app.sim._settle()
        self.app.redraw()
        self.refrescar()

    def _release(self, e):
        if self._job_larga is not None:
            self.after_cancel(self._job_larga)
            self._job_larga = None
        k, larga = self._pulsada, self._larga
        tarde = bool(k and not larga and getattr(self, "_con_larga", False) and self._t is not None
                     and self._ahora() - self._t >= LARGA_S)       # se mantuvo 2 s pero el temporizador no llegó a tiempo
        self._pulsada, self._larga = None, False
        if tarde:
            self._pulsa(k, True)
        elif k and not larga:
            self._pulsa(k, False)
        else:
            self.refrescar()
