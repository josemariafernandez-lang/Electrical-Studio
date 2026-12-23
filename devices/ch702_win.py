"""Ventana con el frontal del controlador de temperatura CH702 (se abre con doble clic al simular).

Dibujado con primitivas del lienzo a partir de la imagen del frontal (650 x 745; escala `K`). Arriba la temperatura medida (PV, rojo)
y debajo la consigna (SV, verde), ambos con cuatro cifras de siete segmentos; después los indicadores AT, OUT1, OUT2, ALM1 y ALM2 y las
cuatro teclas: SET, `<` (R/S), ▼ y ▲. En la esquina superior izquierda, dos botones: «R» (valores de fábrica) y «?» (información).
Teclas (ver `ch702.py`): SET corta edita el SV; SET 1,5 s abre el nivel 2; con LCK = 1000, SET y `<` a la vez dan `Cod` (desde la pantalla normal o desde la pantalla LCK) (con
el ratón: dejar una tecla retenida y pulsar la otra).
Una tecla se queda retenida si se suelta el botón con el ratón fuera de ella; otro clic sobre la tecla la suelta, y al pulsar otra tecla se suelta sola. Las pulsaciones largas duran 1,5 s
(3 s en el aparato real).
Sin alimentación en los terminales 1 y 2 todo está apagado.
"""
import time
import tkinter as tk

from . import ch702
from dispositivos_win import VentanaDispositivo
from tema import Raw                                   # colores del aparato: no cambian en modo oscuro

K = 320 / 650                                          # píxeles por unidad del dibujo
W, H = 320, round(745 * K)
SIZE = (W, H)
REPITE_PRIMERA_MS, REPITE_MS = 600, 120
PARPADEO_RAPIDO_S, PARPADEO_LENTO_S = 0.2, 0.5          # semiperiodo del parpadeo de las cifras en edición y del PV por encima de SLH
LARGA_S = ch702.LARGA_S
WHITE, INK, BODY, PANEL = Raw("#ffffff"), Raw("#000000"), Raw("#1c1c1c"), Raw("#2b2b2b")
SEG_ON, SEG_OFF = Raw("#ff4000"), Raw("#4a2218")        # PV
GRN_ON, GRN_OFF = Raw("#7ad41c"), Raw("#2c3f16")        # SV
LED_ON, LED_OFF = Raw("#ff0000"), Raw("#5c1414")           # ALM1 y ALM2
LED_VERDE, LED_VERDE_OFF = Raw("#18a030"), Raw("#0e3a18")     # AT, OUT1 y OUT2
KEY_LIGHT, KEY_DARK, KEY_DOWN = Raw("#cccccc"), Raw("#999999"), Raw("#eeeeee")
TEAL = Raw("#4b9084")
KEYS = {"set": (37, 553), "izq": (180, 553), "abajo": (323, 553), "arriba": (466, 553)}
KEY_W, KEY_H = 136, 119
LEDS = [("AT", 72), ("OUT1", 186), ("OUT2", 300), ("ALM1", 422), ("ALM2", 544)]
PV_BOX, SV_BOX = (178, 32, 618, 245), (285, 272, 618, 425)
PV_DIGITOS = [(196 + 105 * i, 52, 86, 170) for i in range(4)]       # (x, y, ancho, alto) de cada cifra
SV_DIGITOS = [(303 + 78 * i, 290, 62, 118) for i in range(4)]
AYUDA = (12, 7, 32)                                    # botones en píxeles de ventana: x, y y lado («?» arriba y «R» debajo)
RESET = (12, 46, 32)
TEXTO_AYUDA = (
    "Controlador de temperatura CH702 (TAISUO).\n\n"
    "Se simulan el control ON/OFF (banda fija de 5 °C), las alarmas 1 y 2 con su valor AL 1 y AL 2 y los modos de SL 4 y SL 5 (con o sin "
    "retención), la lógica de los relés de alarma (SL 7), el tipo de entrada SL 1 (termopares K, J, E, N, R, S, B y T, y Pt100; si no cuadra con "
    "el sensor del esquema, error) y el protector de datos LCK y la marcha/paro con la tecla < (SL 8, última cifra a 1: < mantenida 1,5 s).\n\n"
    "Teclas: SET corto edita el SV (< elige la cifra, ▼ y ▲ la cambian, SET guarda). SET 1,5 s abre el nivel 2 (SET avanza por AL 1, AL 2, ATU, P, I, "
    "d, Ar, T, Pc, t, Pb y LCK; SET 1,5 s guarda y sale). Con LCK = 1000, SET y < a la vez (desde la pantalla normal o desde la pantalla LCK) dan Cod (la misma combinación sale de Cod y de los niveles 3 y 4): 0000 abre el nivel 3 (SL 1 a SL b), 0001 el "
    "nivel 4 (SLH, SLL, dP, oH, AH 1, AH 2, ATP, dF). Con el ratón, SET y < a la vez se hacen "
    "dejando una tecla retenida (se suelta el botón del ratón fuera de ella; otro clic la libera) y pulsando la otra; al pulsar cualquier otra tecla, la retenida se suelta sola. "
    "Las pulsaciones largas son de 1,5 s (3 s en el aparato real).\n\n"
    "El resto de parámetros (el nivel 4 entero, SL 2…) se pueden recorrer y editar, pero no afectan a la simulación.")

# Segmentos de una cifra de siete segmentos: a arriba, b/c derecha arriba/abajo, d abajo, e/f izquierda abajo/arriba, g medio
CIFRAS = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc",
          "8": "abcdefg", "9": "abcdfg", "-": "g", " ": "", "^": "abfg",
          "a": "abcefg", "b": "cdefg", "c": "adef", "d": "bcdeg", "e": "adefg", "f": "aefg", "h": "bcefg", "i": "ef", "j": "bcd",
          "k": "cefg", "l": "def", "T": "aef", "g": "abcdfg", "n": "ceg", "o": "cdeg", "p": "abefg", "r": "eg", "s": "acdfg", "t": "defg", "u": "bcdef", "y": "bcdfg"}


def _p(x, y):
    return x * K, y * K


def _font(size):
    return ("Arial", -max(6, round(size * K)), "bold")


def _rect(cv, x, y, w, h, fill, tags="face", outline=""):
    cv.create_rectangle(*_p(x, y), *_p(x + w, y + h), fill=fill, outline=outline, width=1 if outline else 0, tags=tags)


def _segmentos():
    """Polígonos (en una caja de 0 a 1) de los siete segmentos, con la inclinación de las cifras del aparato."""
    def sesgo(pts):
        return [(x + (0.5 - y) * 0.12, y) for x, y in pts]

    def horiz(yc):
        e, a = 0.16, 0.045
        return sesgo([(0.08, yc), (0.08 + e * 0.6, yc - a), (0.92 - e * 0.6, yc - a), (0.92, yc), (0.92 - e * 0.6, yc + a),
                      (0.08 + e * 0.6, yc + a)])

    def vert(xc, y0, y1):
        e, a = 0.08, 0.05
        return sesgo([(xc, y0), (xc + e, y0 + a), (xc + e, y1 - a), (xc, y1), (xc - e, y1 - a), (xc - e, y0 + a)])
    return {"a": horiz(0.06), "g": horiz(0.5), "d": horiz(0.94), "f": vert(0.1, 0.09, 0.47), "b": vert(0.9, 0.09, 0.47),
            "e": vert(0.1, 0.53, 0.91), "c": vert(0.9, 0.53, 0.91)}


SEG = _segmentos()


def _cifra(cv, caja, ch, on, off, tags="dyn"):
    x0, y0, w, h = caja
    lit = CIFRAS.get(ch, "")
    for s, pts in SEG.items():
        cv.create_polygon(*[v for x, y in pts for v in _p(x0 + x * w, y0 + y * h)], fill=on if s in lit else off,
                          outline=on if s in lit else off, tags=tags)


def draw_static(cv):
    """Parte fija: caja, pantallas, rótulos, teclas y sus dibujos, y los botones R y ?."""
    cv.create_rectangle(0, 0, W, H, fill=WHITE, outline=WHITE, tags="face")
    cv.create_rectangle(*_p(8, 8), *_p(642, 722), fill=BODY, outline=INK, width=3, tags="face")
    for (x0, y0, x1, y1) in (PV_BOX, SV_BOX):
        cv.create_rectangle(*_p(x0, y0), *_p(x1, y1), fill=PANEL, outline=INK, width=2, tags="face")
    for y in (255, 435):
        _rect(cv, 8, y, 634, 8, WHITE)
    cv.create_text(*_p(100, 58), text="PV", anchor="w", fill=WHITE, font=_font(44), tags="face")
    cv.create_text(*_p(205, 292), text="SV", anchor="w", fill=WHITE, font=_font(44), tags="face")
    for nombre, x in LEDS:
        cv.create_text(*_p(x, 517), text=nombre, anchor="center", fill=WHITE, font=_font(34), tags="face")
    for nombre, (x, y) in KEYS.items():
        _rect(cv, x, y, KEY_W, KEY_H, KEY_LIGHT if nombre == "set" else KEY_DARK, "face", INK)
    dibujo_teclas(cv, "face")
    _rect(cv, 18, 685, 612, 37, TEAL)
    cv.create_text(*_p(608, 704), text="CH702", anchor="e", fill=WHITE, font=_font(34), tags="face")
    for (bx, by, bl), letra in ((AYUDA, "?"), (RESET, "R")):        # botones de información y de restablecer, arriba a la izquierda (uno sobre otro)
        cv.create_rectangle(bx - 2, by - 2, bx + bl + 2, by + bl + 2, fill=Raw("#8a8a8a"), outline=Raw("#c8c8c8"), width=2, tags="face")   # marco biselado
        cv.create_rectangle(bx + 2, by + 2, bx + bl - 2, by + bl - 2, fill=INK, outline=Raw("#555555"), width=1, tags="face")
        cv.create_text(bx + bl / 2, by + bl / 2, text=letra, anchor="center", fill=WHITE, font=("Arial", -int(bl * 0.7), "bold"), tags="face")


def dibujo_teclas(cv, tags):
    """Dibujos de las cuatro teclas: óvalo con SET, flecha `<` con R/S, ▼ y ▲."""
    x, y = KEYS["set"]
    cv.create_oval(*_p(x + 12, y + 22), *_p(x + KEY_W - 12, y + KEY_H - 22), outline=INK, width=2, tags=tags)
    cv.create_text(*_p(x + KEY_W / 2, y + KEY_H / 2), text="SET", anchor="center", fill=INK, font=_font(48), tags=tags)
    x, y = KEYS["izq"]
    cv.create_line(*_p(x + 78, y + 14), *_p(x + 22, y + 60), *_p(x + 78, y + 106), fill=INK, width=3, capstyle="round", tags=tags)
    cv.create_text(*_p(x + 96, y + 80), text="R/S", anchor="center", fill=INK, font=_font(34), tags=tags)
    x, y = KEYS["abajo"]
    cv.create_line(*_p(x + 14, y + 20), *_p(x + KEY_W / 2, y + 100), *_p(x + KEY_W - 14, y + 20), fill=INK, width=3, tags=tags)
    x, y = KEYS["arriba"]
    cv.create_line(*_p(x + 14, y + 100), *_p(x + KEY_W / 2, y + 20), *_p(x + KEY_W - 14, y + 100), fill=INK, width=3, tags=tags)


def formato_decimal(v):
    """Texto de cuatro caracteres de una temperatura en grados con un decimal (se enciende el punto tras la tercera cifra) y si lleva punto.
    Por debajo de -99,9 el aparato no tiene sitio para el decimal: se muestra entera, sin punto."""
    t = round(v * 10)
    if t <= -1000:
        return str(round(v)).rjust(4)[-4:], False
    s = str(abs(t)).rjust(2, "0")
    return (("-" if t < 0 else "") + s).rjust(4)[-4:], True


def formato(v, rellena=False):
    """Texto de cuatro caracteres de un valor entero: ajustado a la derecha o, al editar, con ceros a la izquierda."""
    v = int(v)
    if rellena:
        return ("-" + str(-v).rjust(3, "0")[-3:]) if v < 0 else str(v).rjust(4, "0")[-4:]
    return str(v).rjust(4)[-4:]


def textos(live, c):
    """(texto de PV, texto de SV, cifra que queda fija al editar (0 a 3 desde la izquierda) o None, ¿parpadea el PV?, cifra con punto decimal o None)."""
    st = ch702.nav(live, c)
    arr = ch702.arrancando(live, c)
    if arr > 0:
        if arr > ch702.ARRANQUE_S / 2:                                  # primero el tipo de entrada: «InP» y «oC» + símbolo
            return " inp", "oc" + ch702._entrada(c)[2].lower(), None, False, (None, None)
        return formato(ch702.num(c, "slh")), formato(ch702.num(c, "sll")), None, False, (None, None)      # después, el rango de medida
    k = ch702.parametro(live, c)
    dec = ch702.decimal(c)
    err = ch702.error_sensor(live, c)
    ppv = None
    if err:
        pv = "^^^^"
    elif dec:
        pv, con_punto = formato_decimal(ch702.pv_of(live, c))
        ppv = 2 if con_punto else None
    else:
        pv = formato(round(ch702.pv_of(live, c)))
    parp = False
    sel = 3 - st["dig"] if st["edit"] else None
    if st["modo"] == "op":
        if st["stop"]:
            return pv, "stop", None, parp, (ppv, None)
        sv, con_punto = formato_decimal(ch702.sv_of(c)) if dec else (formato(ch702.sv_of(c)), False)
        return pv, sv, None, parp, (ppv, 2 if con_punto else None)
    if st["modo"] == "sv":
        return pv, formato(ch702.valor_mostrado(live, c), True), sel, parp, (ppv, 2 if dec else None)
    nombre = ("cod" if k == "cod" else ch702.PARAMS[k][0]).rjust(4)
    if k == "t":
        nombre = "   T"                                                  # el ciclo de proporción se escribe con una «Γ»
    return nombre, formato(ch702.valor_mostrado(live, c), True), sel, False, (None, 2 if k in ch702.CON_DECIMAL and dec else None)


def draw_face(cv, c, live, pulsada=(), rapido=True, lento=True):
    """Lo que cambia: cifras, indicadores y tecla pulsada (`rapido` y `lento`: fase de encendido de los parpadeos)."""
    cv.delete("dyn")
    on = bool(live is not None and ch702.alimentado(c, live))
    for nombre, (x, y) in KEYS.items():
        if nombre in pulsada:
            _rect(cv, x, y, KEY_W, KEY_H, KEY_DOWN, "dyn", INK)
    if pulsada:
        dibujo_teclas(cv, "dyn")
    pv, sv, sel, parp, punto = textos(live, c) if on else ("    ", "    ", None, False, (None, None))
    if parp and not lento:
        pv = "    "
    for texto, cajas, col in ((pv, PV_DIGITOS, (SEG_ON, SEG_OFF)), (sv, SV_DIGITOS, (GRN_ON, GRN_OFF))):
        for i, (ch, caja) in enumerate(zip(texto, cajas)):
            visible = not (sel is not None and cajas is SV_DIGITOS and i != sel and not rapido)
            _cifra(cv, caja, ch if visible else " ", *col)
        for i, (x, y, w, h) in enumerate(cajas):                         # puntos decimales (encendido solo el de los parámetros con decimal)
            cx, cy = _p(x + w * 1.06, y + h * 1.02)
            r = max(2, w * 0.07 * K)
            lit = punto[1 if cajas is SV_DIGITOS else 0] == i
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=col[0] if lit else col[1], outline=col[0] if lit else col[1], tags="dyn")
    estado = {"OUT1": on and ch702.salida_1(live, c), "ALM1": on and ch702.alarma(live, c, 1), "ALM2": on and ch702.alarma(live, c, 2)}
    for nombre, x in LEDS:
        lit = bool(estado.get(nombre))
        cx, cy = _p(x, 475)
        r = 19 * K
        on_c, off_c = (LED_ON, LED_OFF) if nombre.startswith("ALM") else (LED_VERDE, LED_VERDE_OFF)
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=on_c if lit else off_c, outline=on_c if lit else off_c, tags="dyn")


class CH702Window(VentanaDispositivo):
    """Frontal del CH702 de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"CH702  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=WHITE)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=4, wraplength=W - 12, justify="center", anchor="n")
        self.info.pack(fill=tk.X)
        from tkinter import ttk
        marco = self.pv_marco = tk.Frame(self)
        marco.pack(pady=(0, 8))
        tk.Label(marco, text="Temperatura medida (PV):", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 6))
        self.pv_txt = tk.StringVar(value=self._texto_pv())
        self.pv_sp = ttk.Spinbox(marco, from_=-999, to=9999, increment=1, format="%.0f", width=8, justify="right", textvariable=self.pv_txt,
                                 command=lambda: self._aplica_pv(self.pv_txt.get()))
        self.pv_sp.pack(side=tk.LEFT)
        tk.Label(marco, text="°C", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(4, 0))
        for ev in ("<Return>", "<KP_Enter>", "<FocusOut>", "<KeyRelease>"):
            self.pv_sp.bind(ev, lambda e: self._aplica_pv(self.pv_txt.get()))
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self._pulsada, self._rep, self._n, self._vig = None, None, 0, None
        self._down, self._cons, self._combo, self._lat = {}, set(), False, set()
        self.iniciar()

    def _texto_pv(self):
        v = self.app.sim.analogicas.get(self.comp.get("label"), self.comp.get("pvm", ch702.PV)) if self.app.sim else ch702.PV
        return f"{round(float(v))}"

    def _aplica_pv(self, texto):
        """Fija el PV a mano (sin servidor Modbus). Devuelve False si el texto aún no es un número válido."""
        try:
            v = float(str(texto).replace(",", "."))
        except ValueError:
            return False
        v = float(round(max(-999.0, min(9999.0, v))))            # el campo fija grados enteros (aunque la Pt100 muestre décimas)
        if self.comp.get("pvm") != v:
            self.comp["pvm"] = v
            self.app.dirty = True
            self.app.sim._settle()
        return True

    def _ahora(self):
        return time.monotonic()

    def refrescar(self):
        sim, enl = self.app.sim, self.app.enlace
        if sim is not None and (self.comp.get("label") in sim.analogicas or (enl is not None and enl.conectado)):   # con servidor Modbus el cuadro se oculta
            if self.pv_marco.winfo_ismapped():
                self.pv_marco.pack_forget()
        else:
            if not self.pv_marco.winfo_ismapped():
                self.pv_marco.pack(pady=(0, 8))
            if self.focus_get() is not self.pv_sp:
                self.pv_txt.set(self._texto_pv())
        t = self._ahora()
        draw_face(self.cv, self.comp, sim, set(self._down) | ({self._pulsada} if self._pulsada else set()), int(t / PARPADEO_RAPIDO_S) % 2 == 0, int(t / PARPADEO_LENTO_S) % 2 == 0)
        c = self.comp
        if ch702.alimentado(c, sim):
            onoff = lambda v: "ON" if v else "OFF"
            modo = {"op": "operación", "sv": "edición del SV", "n2": "nivel 2", "cod": "código (Cod)", "n3": "nivel 3", "n4": "nivel 4"}[ch702.nav(sim, c)["modo"]]
            pv = "oooo" if ch702.error_sensor(sim, c) else f"{ch702.pv_of(sim, c):g} °C"
            self.info.config(text=f"{modo[0].upper() + modo[1:]}\n{ch702.DESCRIPCION[ch702.parametro(sim, c)]}\n"
                                  f"PV {pv}   SV {ch702.sv_of(c)} °C\nOUT1 {onoff(ch702.salida_1(sim, c))}   "
                                  f"ALM1 {onoff(ch702.alarma(sim, c, 1))}   ALM2 {onoff(ch702.alarma(sim, c, 2))}")
        else:
            self.info.config(text="Sin alimentación en 1-2")

    # --- teclas -----------------------------------------------------------------
    def _tecla(self, x, y):
        for nombre, (kx, ky) in KEYS.items():
            if kx * K <= x <= (kx + KEY_W) * K and ky * K <= y <= (ky + KEY_H) * K:
                return nombre
        return None

    @staticmethod
    def _en(caja, x, y):
        bx, by, bl = caja
        return bx <= x <= bx + bl and by <= y <= by + bl

    def _ayuda(self):
        from tkinter import messagebox
        messagebox.showinfo("CH702", TEXTO_AYUDA, parent=self)

    def _restablecer(self):
        """Pide confirmación y, si se acepta, deja el dispositivo con los valores de fábrica."""
        from tkinter import messagebox
        if messagebox.askokcancel("Restablecer CH702", "¿Restablecer el dispositivo a los valores de fábrica?\n"
                                  "Se perderá toda la configuración realizada.", parent=self):
            ch702.restaurar(self.app.sim, self.comp)
            self.app.dirty = True
            self.app.redraw()
            self.refrescar()

    def _activa(self):
        sim = self.app.sim
        return ch702.alimentado(self.comp, sim) and ch702.arrancando(sim, self.comp) == 0

    def _cambio(self):
        self.app.dirty = True
        self.app.redraw()

    def _mueve(self):
        if ch702.ajusta(self.app.sim, self.comp, 1 if self._pulsada == "arriba" else -1):
            self.refrescar()

    def _repite(self):
        self._n += 1
        self._mueve()
        self._rep = self.after(REPITE_MS, self._repite)

    def _press(self, e):
        if self._en(RESET, e.x, e.y):
            self._restablecer()
            return
        if self._en(AYUDA, e.x, e.y):
            self._ayuda()
            return
        k = self._tecla(e.x, e.y)
        if k and k in self._lat:                                    # tecla retenida: otra pulsación la suelta
            self._lat.discard(k)
            self._suelta(k, self._down.pop(k, self._ahora()), self._ahora())
            self._cons.discard(k)
            self._pulsada = None
            self.refrescar()
            return
        if k in ("set", "izq") and self._lat & {"set", "izq"} and self._activa():      # una retenida y la otra pulsada: las dos a la vez
            self._pulsada = k
            self._down[k] = self._ahora()
            self._cons |= {"set", "izq"}
            if ch702.entra_codigo(self.app.sim, self.comp):
                self._cambio()
            self._libera_retenidas()
            self.refrescar()
            return
        if k and self._lat:                                         # cualquier otra tecla suelta las retenidas (sin que hagan nada más)
            self._libera_retenidas()
        self._pulsada = k
        if k and self._activa():
            now = self._ahora()
            self._down[k], self._combo = now, False
            self._cons &= self._lat
            if k in ("arriba", "abajo"):
                self._n = 0
                self._mueve()
                if ch702.parametro(self.app.sim, self.comp) not in ch702.BITS:          # los de cifras 0/1: un cambio por pulsación
                    self._rep = self.after(REPITE_PRIMERA_MS, self._repite)
            if self._vig is None:
                self._vig = self.after(100, self._vigila)
        self.refrescar()

    def _vigila(self):
        """Pulsaciones largas: SET sola 1,5 s abre el nivel 2 (o guarda y sale); `<` sola 1,5 s es marcha/paro (con SL 8)."""
        self._vig = None
        if not self._down or self._combo:
            return
        sim, c, now = self.app.sim, self.comp, self._ahora()
        dset, dizq = self._down.get("set"), self._down.get("izq")
        if dset is not None and "set" not in self._cons and now - dset >= LARGA_S:
            self._cons.add("set")
            ch702.set_larga(sim, c)
            self._cambio()
        elif dizq is not None and "izq" not in self._cons and now - dizq >= LARGA_S:
            self._cons.add("izq")
            ch702.alterna_marcha(sim, c)
            self._cambio()
        self.refrescar()
        self._vig = self.after(100, self._vigila)

    def _libera_retenidas(self):
        """Suelta, sin efecto, las teclas que estaban retenidas (se pulsó otra tecla)."""
        for kk in list(self._lat):
            self._down.pop(kk, None)
            self._cons.discard(kk)
        self._lat.clear()

    def _suelta(self, k, t0, now):
        """Efecto de soltar la tecla `k` pulsada desde `t0` (pulsación corta o larga), salvo que ya lo haya tenido."""
        sim, c = self.app.sim, self.comp
        if not self._activa() or k in self._cons:
            return
        tarde = now - t0 >= LARGA_S                                  # una pulsación larga cuyo temporizador no llegó a saltar también cuenta
        if k == "set":
            (ch702.set_larga if tarde else ch702.pulsa_set)(sim, c)
            self._cambio()
        elif k == "izq":
            if tarde:
                ch702.alterna_marcha(sim, c)
                self._cambio()
            else:
                ch702.izquierda(sim, c)

    def _release(self, e):
        if self._rep is not None:
            self.after_cancel(self._rep)
        self._rep = None
        k, now = self._pulsada, self._ahora()
        if (e is not None and k and k in self._down and k not in self._lat and not self._combo
                and self._tecla(e.x, e.y) != k):                     # se suelta el botón fuera de la tecla: queda retenida hasta volver a pulsarla
            self._lat.add(k)
            self._pulsada = None
            self.refrescar()
            return
        if not self._combo:
            for kk, t0 in list(self._down.items()):
                if kk not in self._lat:
                    self._suelta(kk, t0, now)
        self._down = {kk: t0 for kk, t0 in self._down.items() if kk in self._lat}
        self._cons &= self._lat
        self._combo = False
        if not self._lat and self._vig is not None:
            self.after_cancel(self._vig)
            self._vig = None
        self._pulsada = None
        self.refrescar()

    def close(self):
        for t in (self._rep, self._vig):
            if t is not None:
                self.after_cancel(t)
        super().close()
