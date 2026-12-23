"""Ventana con el frontal del controlador de temperatura OMRON E5CN (se abre con doble clic al simular).

Dibujado con primitivas del lienzo a partir del SVG de 8000 x 12000 que dio el usuario (escala `K`; solo se usa la
parte de arriba). Arriba la temperatura medida (PV) con cuatro cifras y, debajo, el valor de consigna (SV); a la
izquierda los indicadores SUB1-3, HA, OUT1, OUT2, STOP, CMW y MANU, y debajo las cuatro teclas: nivel (círculo),
modo (flecha circular), ▼ y ▲. ▼ y ▲ cambian el valor mostrado de décima en décima (más deprisa si se mantienen);
la tecla de modo pasa al siguiente parámetro del nivel y la de nivel, mantenida 1 s o 3 s, cambia de nivel
(operación, ajuste, selección inicial; ver `e5cn.py`). Sin alimentación en los terminales 9 y 10 todo está apagado.
"""
import time
import tkinter as tk

from . import e5cn
from dispositivos_win import VentanaDispositivo
from dispositivos import REGISTRO as DISP
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.04                                      # píxeles por unidad del dibujo (el frontal completo al 80 % de 0,05)
W, H = round(8000 * K), round(8500 * K)       # 320 x 340
SIZE = (W, H)
REPITE_PRIMERA_MS, REPITE_MS = 600, 120
PARPADEO_S = 0.25                             # semiperiodo del parpadeo (s)
WHITE, INK, BODY, PANEL = Raw("#ffffff"), Raw("#000000"), Raw("#1c1c1c"), Raw("#333333")
SEG_ON, SEG_OFF = Raw("#ff4000"), Raw("#4a2218")
DIAG_OFF = Raw("#5a1a1a")
RED_ON, RED_OFF = Raw("#ff0000"), Raw("#5c1414")                  # punto decimal de PV
GRN_ON, GRN_OFF, GRN_DIAG_OFF = Raw("#18a303"), Raw("#10300c"), Raw("#12400c")   # cifras y puntos de SV (verdes)
ALM_ON, ALM_OFF = Raw("#ff4000"), Raw("#3f2623")                  # SUB1-3 y HA (rojo anaranjado)
AMB_ON, AMB_OFF = Raw("#ffc000"), Raw("#40382a")                  # OUT1, OUT2, STOP, CMW, MANU y candado (ámbar)
TEXTO_APAGADO = Raw("#8f8f8f")                # rótulo de un indicador apagado
KEY_LIGHT, KEY_DARK, KEY_DOWN = Raw("#cccccc"), Raw("#999999"), Raw("#eeeeee")
FLECHA = ("M 2906,6951 C 2873,6944 2842,6935 2812,6925 2716,6892 2638,6845 2583,6788 2528,6730 2499,6666 2499,6600 "
          "2499,6534 2528,6470 2583,6413 2638,6355 2716,6308 2811,6275 2907,6242 3014,6225 3124,6225 3234,6225 "
          "3341,6242 3436,6275 3532,6308 3610,6355 3665,6413 3720,6470 3749,6534 3749,6600 3749,6666 3720,6730 "
          "3665,6788 3610,6845 3628,6823 3605,6839")      # arco de la tecla de modo (del SVG)
PUNTA = [(3685, 6963), (3350, 6950), (3562, 6690)]       # cabeza de la flecha

# Segmentos de una cifra de 11 segmentos (a arriba, b/c derecha arriba/abajo, d abajo, e/f izquierda abajo/arriba,
# g medio, p/q/r/t las cuatro diagonales), como polígonos de la primera cifra (x0 = 2784 en PV y 3956 en SV).
PV_SEG = dict(
    a=[(2822, 2063), (3498, 2063), (3364, 2216), (2956, 2216)], d=[(2823, 3783), (3499, 3783), (3365, 3630), (2957, 3630)],
    e=[(2784, 2957), (2784, 3758), (2937, 3579), (2937, 3135)], f=[(2784, 2083), (2784, 2866), (2937, 2691), (2937, 2257)],
    c=[(3536, 2957), (3536, 3758), (3383, 3579), (3383, 3135)], b=[(3536, 2083), (3536, 2866), (3383, 2691), (3383, 2257)],
    g=[(2826, 2912), (2899, 2831), (3425, 2831), (3499, 2912), (3426, 2992), (2900, 2992)],
    p=[(3269, 2236), (3363, 2236), (3266, 2800), (3172, 2800)], q=[(3047, 2237), (2953, 2237), (3050, 2801), (3144, 2801)],
    r=[(3269, 3613), (3363, 3613), (3266, 3049), (3172, 3049)], t=[(3047, 3612), (2953, 3612), (3050, 3048), (3144, 3048)])
SV_SEG = dict(
    a=[(3978, 4161), (4374, 4161), (4295, 4251), (4056, 4251)], d=[(3980, 5164), (4374, 5164), (4296, 5075), (4058, 5075)],
    e=[(3956, 4683), (3956, 5149), (4046, 5044), (4046, 4787)], f=[(3956, 4174), (3956, 4630), (4046, 4528), (4046, 4276)],
    c=[(4396, 4683), (4396, 5149), (4306, 5044), (4306, 4787)], b=[(4396, 4174), (4396, 4630), (4306, 4528), (4306, 4276)],
    g=[(3981, 4656), (4024, 4610), (4331, 4610), (4374, 4657), (4331, 4703), (4025, 4703)],
    p=[(4238, 4263), (4294, 4263), (4237, 4591), (4182, 4591)], q=[(4111, 4265), (4055, 4265), (4112, 4594), (4167, 4594)],
    r=[(4238, 5065), (4294, 5065), (4237, 4736), (4182, 4736)], t=[(4111, 5065), (4055, 5065), (4112, 4736), (4167, 4736)])
PV_X0, SV_X0 = 2784, 3956
PV_PUNTO, SV_PUNTO = (5700, 3743, 88), (5990, 5140, 51)      # punto decimal tras la tercera cifra (centro y radio)
PV_X = [2784, 3802, 4829, 5835]
SV_X = [3956, 4686, 5407, 6124]
DIAGONALES = "pqrt"
CIFRAS = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc",
          "8": "abcdefg", "9": "abcdfg", "-": "g", " ": "",
          # letras (nombres de los parámetros), con las diagonales cuando hacen falta
          "a": "abcefg", "c": "adef", "d": "bcdeg", "e": "adefg", "f": "aefg", "F": "aefg", "h": "bcefg", "l": "def",
          "m": "efbcqp", "n": "efbcqr", "i": "ade", "o": "acdeg", "p": "abefg", "r": "abefgr", "s": "acdfg", "t": "defg", "v": "efpt",
          "y": "bcdfg", "u": "bcdef", "b": "cdefg", "j": "bcde", "q": "abcfg", "w": "efbcrt", "#": "abcdefgpqrt",
          "~": "bcg"}                                   # primera cifra de -100,0 a -199,9: el «-» (g) y el «1» (b, c)
# Indicadores: (nombre, x y de la caja, x y base del texto, tamaño del texto, color)
# (color: "a" alarma, rojo anaranjado; "o" ámbar)
LEDS = [("SUB1", 1127, 2055, 1144, 2326, "a"), ("SUB2", 1127, 2519, 1144, 2790, "a"),
        ("SUB3", 1127, 2995, 1144, 3266, "a"), ("HA", 1127, 3471, 1276, 3742, "a"),
        ("OUT1", 1127, 4247, 1147, 4518, "o"), ("OUT2", 1127, 4747, 1147, 5018, "o"),
        ("STOP", 1891, 4247, 1906, 4518, "o"), ("CMW", 1891, 4747, 1926, 5018, "o"),
        ("MANU", 2655, 4747, 2687, 4999, "o")]
KEYS = {"nivel": (834, 5926), "modo": (2400, 5927), "abajo": (3978, 5928), "arriba": (5556, 5929)}
KEY_W, KEY_H = 1500, 1323
RESET = (6750, 560, 800)                       # botón de restablecer: x, y y lado
AYUDA = (5750, 560, 800)                       # botón «?» a su izquierda
TEXTO_AYUDA = ("En simulación solo están implementados el nivel de operación, el nivel de ajuste y el nivel de selección "
               "inicial.\n\nSolo funciona el control ON/OFF en modo estándar.\n\nTodos los tipos de alarma están implementados.")


def _p(x, y):
    return x * K, y * K


def _font(size):
    return ("Arial", -max(6, round(size * K)), "bold")


def _text(cv, x, base, text, size, fill=WHITE, tags="face"):
    px, py = _p(x, base - 0.3465 * size)
    cv.create_text(px, py, text=text, anchor="w", fill=fill, font=_font(size), tags=tags)


def _rect(cv, x, y, w, h, fill, tags="dyn", outline=""):
    cv.create_rectangle(*_p(x, y), *_p(x + w, y + h), fill=fill, outline=outline, width=1 if outline else 0,
                        tags=tags)


def _poly(cv, pts, fill, tags="dyn", dx=0):
    cv.create_polygon(*[v for x, y in pts for v in _p(x + dx, y)], fill=fill, outline=fill, tags=tags)


def _line(cv, pts, width=53, fill=INK, tags="face"):
    cv.create_line(*[v for x, y in pts for v in _p(x, y)], fill=fill, width=max(1, round(width * K)), tags=tags,
                   capstyle="round", joinstyle="round")


def _punto(cv, cx, cy, r, fill, tags="dyn"):
    x, y = _p(cx, cy)
    cv.create_oval(x - r * K, y - r * K, x + r * K, y + r * K, fill=fill, outline=fill, tags=tags)


def trazo(d, pasos=12):
    """Puntos de un trazo SVG de una sola línea con M, L y C (curvas de Bézier cúbicas) y números sueltos."""
    toks = d.replace(",", " ").split()
    pts, cmd, i = [], None, 0
    while i < len(toks):
        if toks[i] in ("M", "L", "C", "Z"):
            cmd = toks[i]
            i += 1
            continue
        if cmd in ("M", "L"):
            pts.append((float(toks[i]), float(toks[i + 1])))
            i += 2
        elif cmd == "C":
            x0, y0 = pts[-1]
            (x1, y1), (x2, y2), (x3, y3) = [(float(toks[i + k]), float(toks[i + k + 1])) for k in (0, 2, 4)]
            for n in range(1, pasos + 1):
                t = n / pasos
                u = 1 - t
                pts.append((u ** 3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3,
                            u ** 3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3))
            i += 6
        else:
            i += 1
    return pts


def draw_static(cv):
    """Parte fija: caja, pantalla, rótulos, teclas y sus dibujos."""
    _rect(cv, 175, 507, 7555, 7771, BODY, "face", INK)
    _rect(cv, 973, 1723, 6055, 3805, PANEL, "face")
    _text(cv, 7061, 3078, "PV", 459)
    _text(cv, 7062, 4802, "SV", 459)
    _text(cv, 556, 1389, "OMRON", 635)
    _text(cv, 6145, 7890, "E5CN", 459)
    for nombre, (x, y) in KEYS.items():
        _rect(cv, x, y, KEY_W, KEY_H, KEY_LIGHT if nombre == "nivel" else KEY_DARK, "face", INK)
    dibujo_teclas(cv, "face")
    # botón de restablecer valores de fábrica (esquina superior derecha): chip con una «R»
    for (bx, by, bl), letra in ((RESET, "R"), (AYUDA, "?")):
        _rect(cv, bx, by, bl, bl, PANEL, "face", WHITE)
        _rect(cv, bx + 120, by + 120, bl - 240, bl - 240, INK, "face", WHITE)
        px, py = _p(bx + bl / 2, by + bl / 2)
        cv.create_text(px, py, text=letra, anchor="center", fill=WHITE, font=_font(700), tags="face")      # centrada en el botón


def dibujo_teclas(cv, tags):
    """Dibujos de las cuatro teclas, tomados del SVG: círculo (nivel), flecha circular (modo), ▼ y ▲."""
    x, y = _p(1617, 6600)
    r = 586 * K
    cv.create_oval(x - r, y - r, x + r, y + r, outline=INK, width=max(1, round(53 * K)), tags=tags)
    _line(cv, trazo(FLECHA), tags=tags)
    _poly(cv, PUNTA, INK, tags)
    for a, b, c in (((4467, 6457), (4741, 6658), (4981, 6457)), ((4467, 6594), (4741, 6795), (4981, 6594))):
        _line(cv, [a, b, c], tags=tags)                                # ▼: dos uves
    for a, b, c in (((6027, 6771), (6301, 6570), (6541, 6771)), ((6027, 6634), (6301, 6433), (6541, 6634))):
        _line(cv, [a, b, c], tags=tags)                                # ▲: dos uves hacia arriba


def digitos(texto, n=4):
    """Texto de n caracteres (ajustado a la derecha) para las cifras."""
    t = str(texto)
    return t[-n:].rjust(n)


def formato(valor, dec=True):
    """(texto de cuatro cifras, ¿con punto decimal?). Con un decimal: 25.0 -> («250», punto), -99.9 -> «-999»; a partir
    de 1000 y por debajo de -99,9 se ve el entero sin decimal (1300 -> «1300», -200 -> «-200»). Se satura en los límites."""
    v = max(e5cn.SP_MIN, min(e5cn.SP_MAX, round(float(valor), 1)))
    if not dec:                                                   # sensor de grados enteros: sin punto decimal
        return digitos(str(int(v) if v < 0 else round(v))), False
    if dec and -199.9 <= v <= -100:                               # «-1» en la primera cifra: -199.9 -> «~999» con punto
        return "~" + str(round(-v * 10) - 1000).rjust(3, "0"), True
    if v >= 1000 or v <= -100:
        return digitos(str(int(v) if v < 0 else round(v))), False
    n = round(abs(v) * 10)
    t = str(n).rjust(2, "0")                                     # al menos «0.x»
    return digitos(("-" if v < 0 else "") + t), True


def _cifra(cv, segs, x0, base, lit, on=SEG_ON, off=SEG_OFF, diag_off=DIAG_OFF):
    for s, pts in segs.items():
        apagado = diag_off if s in DIAGONALES else off             # las diagonales apagadas se ven más oscuras
        _poly(cv, pts, on if s in lit else apagado, dx=x0 - base)


NOMBRES = {"int": "cn-t", "du": "d-u", "cntl": "cntl", "shc": "s-hc", "st": "st", "ptrn": "ptrn", "cp": "cp",
           "ccp": "c-cp", "orev": "orev", "rs": "r-s", "alt1": "alt1", "alt2": "alt2", "at": "at", "cmwt": "cmwt"}
VALORES = {"du": ("   c", "   f"), "cntl": ("onof", " pid"), "shc": ("stnd", " h-c"), "st": (" off", "  on"),
           "ptrn": (" off", "stop", "cont"), "orev": ("or-r", "or-d"), "rs": (" run", "stop"), "at": (" off", "at-2", "at-1"), "cmwt": (" off", "  on")}


def textos(live, c):
    """(texto superior, texto inferior, ¿punto en el superior?, ¿punto en el inferior?) del nivel y parámetro mostrados."""
    k = e5cn.parametro(live, c)
    if k == "pv":
        dec = e5cn.decimales(c)
        (a, da), (b, db) = formato(e5cn.pv_of(live, c), dec), formato(e5cn.sp_of(c), dec)
        if e5cn.error_sensor(live, c):                          # sensor que no corresponde a IN-t: «S.Err», el punto tras la S
            return "serr", b, 0, db
        return a, b, da, db
    if k == "spm":
        v = formato(e5cn.sp_efectivo(live, c), e5cn.decimales(c))
        return "sp-m", v[0], False, v[1]
    if k == "ladj":                                             # «L.AdJ»: el punto va tras la L; sin valor abajo
        return "ladj", "    ", 0, False
    if k in e5cn.ENTEROS:
        return NOMBRES[k].rjust(4), digitos(e5cn.entero(c, k)), False, False
    if k in e5cn.CONMUTAN:
        return NOMBRES[k].rjust(4), VALORES[k][e5cn.conmutado(c, k)], False, False
    if k in e5cn.OPCIONES:
        return NOMBRES[k].rjust(4), VALORES[k][e5cn.opcion(c, k)], False, False
    nombre = e5cn.PARAMS[k][0].rjust(4)
    if k == "sprt" and not e5cn.rampa(c):
        return nombre, " oFF", False, False
    if k in e5cn.DOS_DECIMALES:                                 # 0,01 a 99,99: «1.00» = « 100» con el punto tras la 2.ª cifra
        n = round(e5cn.num(c, k) * 100)
        return nombre, str(n).rjust(3, "0").rjust(4), False, 1
    v = formato(e5cn.num(c, k), (e5cn.decimales(c) or k not in e5cn.TEMPS) and k not in e5cn.SIN_DECIMALES)
    return nombre, v[0], False, v[1]


def unidad_segs(f):
    """Segmentos de la letra de la unidad: C (arriba, abajo y dos verticales) o F (sin la de abajo y con una en medio)."""
    arriba = [(2384, 2123), (2649, 2123), (2596, 2168), (2436, 2168)]
    izq_baja = [(2373, 2380), (2373, 2611), (2418, 2559), (2418, 2431)]
    izq_alta = [(2373, 2129), (2373, 2354), (2418, 2303), (2418, 2179)]
    if f:
        return [arriba, izq_baja, izq_alta, [(2395, 2345), (2590, 2345), (2550, 2390), (2440, 2390)]]
    return [arriba, [(2384, 2617), (2627, 2617), (2578, 2572), (2432, 2572)], izq_baja, izq_alta]


def draw_face(cv, c, live, pulsada=None, oculto=False, todo=False):
    """Lo que cambia: cifras, indicadores y teclas pulsadas (`oculto`: pantallas apagadas un instante al parpadear)."""
    cv.delete("dyn")
    on = bool(live is not None and e5cn.alimentado(c, live))
    for nombre, (x, y) in KEYS.items():
        if nombre == pulsada:
            _rect(cv, x, y, KEY_W, KEY_H, KEY_DOWN, "dyn", INK)
    if pulsada:                                   # el dibujo de la tecla vuelve a trazarse encima
        dibujo_teclas(cv, "dyn")
    pv, sv, dot_pv, dot_sv = ("####", "####", True, True) if on and todo else textos(live, c) if on and not oculto else ("    ", "    ", False, False)
    # PV: rojo anaranjado con el punto rojo; SV: verde
    for texto, xs, segs, base, punto, dot, col in (
            (pv, PV_X, PV_SEG, PV_X0, PV_PUNTO, dot_pv, (SEG_ON, SEG_OFF, DIAG_OFF, RED_ON, RED_OFF)),
            (sv, SV_X, SV_SEG, SV_X0, SV_PUNTO, dot_sv, (GRN_ON, GRN_OFF, GRN_DIAG_OFF, GRN_ON, GRN_OFF))):
        for ch, x0 in zip(texto, xs):
            _cifra(cv, segs, x0, base, CIFRAS.get(ch, ""), *col[:3])
        idx = 2 if dot is True else dot                           # punto en la cifra 2 (tercera) o en la indicada
        hay = idx is not False and idx is not None
        _punto(cv, punto[0] + (xs[idx] - xs[2] if hay else 0), punto[1], punto[2], col[3] if on and hay else col[4])
    # unidad «°C»: grado y una C (cuatro segmentos)
    col = SEG_ON if on and (todo or e5cn.parametro(live, c) in e5cn.UNIDAD) else SEG_OFF
    _punto(cv, 2249, 2113, 88, col)
    _punto(cv, 2249, 2113, 44, PANEL)
    for pts in unidad_segs(e5cn.fahrenheit(c)):
        _poly(cv, pts, col)
    # candado de las teclas (ámbar apagado)
    x, y = _p(2861, 4446)
    r = 87 * K
    cv.create_oval(x - r, y - r, x + r, y + r, outline=AMB_OFF, width=max(1, round(53 * K)), tags="dyn")
    for pts in (((2955, 4445), (3239, 4445)), ((3188, 4567), (3188, 4423)), ((3088, 4567), (3088, 4423))):
        _line(cv, pts, 53, AMB_OFF, "dyn")
    salida = bool(on and e5cn.salida_1(live, c))
    for nombre, bx, by, _, _, color in LEDS:
        lit = bool(on and todo) or (salida if nombre == "OUT1" else bool(nombre == "STOP" and on and e5cn.parado(live, c))
                                    or nombre in ("SUB1", "SUB2") and e5cn.alarma(live, c, int(nombre[-1])))
        enc, apa = (ALM_ON, ALM_OFF) if color == "a" else (AMB_ON, AMB_OFF)
        _rect(cv, bx, by, 704, 359, enc if lit else apa)
        _text(cv, bx + 20, by + (272 if nombre != "MANU" else 240), nombre, 247 if nombre != "MANU" else 212,
              WHITE if lit else TEXTO_APAGADO, "dyn")


class E5CNWindow(VentanaDispositivo):
    """Frontal del E5CN de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"OMRON E5CN  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=BODY)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=5, wraplength=W - 12, justify="center",
                             anchor="n")
        self.info.pack(fill=tk.X)
        # PV manual (si no hay servidor Modbus): cuadro estándar con flechas (1 °C por pulsación) o valor escrito
        from tkinter import ttk
        marco = self.pv_marco = tk.Frame(self)
        marco.pack(pady=(0, 8))
        tk.Label(marco, text="Temperatura medida (PV):", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 6))
        self.pv_txt = tk.StringVar(value=self._texto_pv())
        self.pv_sp = ttk.Spinbox(marco, from_=e5cn.SP_MIN, to=e5cn.SP_MAX, increment=1, width=8, justify="right",
                                 textvariable=self.pv_txt, command=lambda: self._aplica_pv(self.pv_txt.get()))
        self.pv_sp.pack(side=tk.LEFT)
        tk.Label(marco, text="°C", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(4, 0))
        for ev in ("<Return>", "<KP_Enter>", "<FocusOut>", "<KeyRelease>"):
            self.pv_sp.bind(ev, lambda e: self._aplica_pv(self.pv_txt.get()))
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self._pulsada, self._rep, self._n = None, None, 0
        self._oculto, self._todo, self._tn, self._cons, self._rn = False, False, None, False, None
        self._tm, self._nm, self._rm = None, 0, None            # tecla de modo: instante de pulsación, pasos atrás dados, temporizador
        self.iniciar()

    def _texto_pv(self):
        v = self.app.sim.analogicas.get(self.comp.get("label"), self.comp.get("pvm", e5cn.PV)) if self.app.sim else e5cn.PV
        return f"{float(v):g}"

    def _aplica_pv(self, texto):
        """Fija el PV a mano (sin servidor Modbus). Devuelve False si el texto aún no es un número válido."""
        try:
            v = float(str(texto).replace(",", "."))
        except ValueError:
            return False
        v = max(e5cn.SP_MIN, min(e5cn.SP_MAX, v))
        if self.comp.get("pvm") != v:
            self.comp["pvm"] = v
            self.app.dirty = True
            self.app.sim._settle()
        return True

    def refrescar(self):
        sim = self.app.sim
        enl = self.app.enlace
        if sim is not None and (self.comp.get("label") in sim.analogicas or (enl is not None and enl.conectado)):   # conectado a un servidor Modbus: el cuadro se oculta
            if self.pv_marco.winfo_ismapped():
                self.pv_marco.pack_forget()
        else:
            if not self.pv_marco.winfo_ismapped():
                self.pv_marco.pack(pady=(0, 8))
            if self.focus_get() is not self.pv_sp:
                self.pv_txt.set(self._texto_pv())
        draw_face(self.cv, self.comp, self.app.sim, self._pulsada, self._oculto, self._todo)
        c = self.comp
        sim = self.app.sim
        if e5cn.alimentado(c, sim):
            onoff = lambda v: "ON" if v else "OFF"
            nivel = {"op": "operación", "aj": "ajuste", "ini": "selección inicial (control parado)"}[e5cn.nav(sim, c)["nivel"]]
            self.info.config(text=f"Nivel de {nivel}\n{e5cn.DESCRIPCION[e5cn.parametro(sim, c)]}\n"
                                  f"PV {'S.Err' if e5cn.error_sensor(sim, c) else format(e5cn.pv_of(sim, c), '.1f') + ' °C'}   SV {e5cn.sp_efectivo(sim, c):.1f} °C\n"
                                  f"OUT1 {onoff(e5cn.salida_1(sim, c))}   SUB1 {onoff(e5cn.alarma(sim, c, 1))}   "
                                  f"SUB2 {onoff(e5cn.alarma(sim, c, 2))}")
        else:
            self.info.config(text="Sin alimentación en 9-10")

    # --- teclas -----------------------------------------------------------------
    def _tecla(self, x, y):
        for nombre, (kx, ky) in KEYS.items():
            if kx * K <= x <= (kx + KEY_W) * K and ky * K <= y <= (ky + KEY_H) * K:
                return nombre
        return None

    def _paso(self):
        """Cuánto cambia el valor de consigna en cada repetición según el tiempo que lleva pulsada la tecla."""
        return 0.1 if self._n < 10 else 0.5 if self._n < 30 else 1.0

    def _ahora(self):
        return time.monotonic()

    def _mueve(self):
        c, sim = self.comp, self.app.sim
        if e5cn.ajusta(sim, c, 1 if self._pulsada == "arriba" else -1, self._paso()):
            self.app.dirty = True
            self.app.redraw()

    def _en_reset(self, x, y):
        rx, ry, rl = RESET
        return rx * K <= x <= (rx + rl) * K and ry * K <= y <= (ry + rl) * K

    def _en_ayuda(self, x, y):
        rx, ry, rl = AYUDA
        return rx * K <= x <= (rx + rl) * K and ry * K <= y <= (ry + rl) * K

    def _ayuda(self):
        from tkinter import messagebox
        messagebox.showinfo("OMRON E5CN", TEXTO_AYUDA, parent=self)

    def _restablecer(self):
        """Pide confirmación y, si se acepta, deja el dispositivo con los valores de fábrica."""
        from tkinter import messagebox
        if messagebox.askokcancel("Restablecer E5CN", "¿Restablecer el dispositivo a los valores de fábrica?\n"
                                  "Se perderá toda la configuración realizada.", parent=self):
            e5cn.restaurar(self.app.sim, self.comp)
            if e5cn.alimentado(self.comp, self.app.sim):        # como al salir del nivel inicial: toda la pantalla 1 s
                self._todo = True
                self.after(1000, self._fin_todo_reset)
            self.app.dirty = True
            self.app.redraw()
            self.refrescar()

    def _press(self, e):
        if self._en_reset(e.x, e.y):
            self._restablecer()
            return
        if self._en_ayuda(e.x, e.y):
            self._ayuda()
            return
        self._pulsada = self._tecla(e.x, e.y)
        sim = self.app.sim
        if e5cn.alimentado(self.comp, sim):
            if self._pulsada in ("arriba", "abajo"):
                self._n = 0
                self._mueve()
                if e5cn.parametro(sim, self.comp) not in e5cn.CONMUTAN and e5cn.parametro(sim, self.comp) not in e5cn.OPCIONES:   # los que alternan: un cambio por pulsación
                    self._rep = self.after(REPITE_PRIMERA_MS, self._repite)
            elif self._pulsada == "modo":
                self._tm, self._nm = self._ahora(), 0           # pulsación corta: avanza al soltar; mantenida: retrocede 1 por segundo
                self._rm = self.after(100, self._vigila_modo)
            elif self._pulsada == "nivel":
                self._tn, self._cons = self._ahora(), False
                self._rn = self.after(100, self._vigila_nivel)
        self.refrescar()

    def _vigila_modo(self):
        """Tecla de modo mantenida: al segundo y luego cada segundo, un parámetro hacia atrás."""
        if self._tm is None:
            return
        debidos = int(self._ahora() - self._tm)
        while self._nm < debidos:
            e5cn.retrocede_modo(self.app.sim, self.comp)
            self._nm += 1
            self.refrescar()
        self._rm = self.after(100, self._vigila_modo)

    def _vigila_nivel(self):
        """Mientras se mantiene la tecla de nivel: en operación o ajuste, de 1 a 3 s parpadea toda la pantalla y a los 3 s
        entra en el nivel inicial; en el inicial, a 1 s se enciende toda la pantalla (todos los indicadores) 1 s."""
        if self._tn is None:
            return
        sim, c = self.app.sim, self.comp
        el = self._ahora() - self._tn
        nivel = e5cn.nav(sim, c)["nivel"]
        self._cons = e5cn.nivel_mantenida(sim, c, el, self._cons)
        despues = e5cn.nav(sim, c)["nivel"]
        if despues != nivel:
            self.app.dirty = True
            self._oculto = False
            self.app.redraw()
        elif nivel in ("op", "aj"):
            self._oculto = 1.0 <= el < 3.0 and int((el - 1.0) / PARPADEO_S) % 2 == 0
        elif nivel == "ini" and el >= 1.0 and not self._cons:
            self._cons, self._todo = True, True
            self.after(1000, self._fin_todo)
        self.refrescar()
        self._rn = self.after(100, self._vigila_nivel)

    def _fin_todo(self):
        """Pasado 1 s con toda la pantalla encendida, vuelve al nivel de operación y se reanuda el control."""
        self._todo = False
        if e5cn.alimentado(self.comp, self.app.sim) and e5cn.nav(self.app.sim, self.comp)["nivel"] == "ini":
            e5cn.cambia_nivel(self.app.sim, self.comp, "op")
            self.app.dirty = True
            self.app.redraw()
        self.refrescar()

    def _fin_todo_reset(self):
        self._todo = False
        self.refrescar()

    def _repite(self):
        self._n += 1
        self._mueve()
        self.refrescar()
        self._rep = self.after(REPITE_MS, self._repite)

    def _release(self, e):
        if self._rep is not None:
            self.after_cancel(self._rep)
            self._rep = None
        if self._rn is not None:
            self.after_cancel(self._rn)
            self._rn = None
        if self._rm is not None:
            self.after_cancel(self._rm)
            self._rm = None
        if self._tm is not None:
            if self._nm == 0 and int(self._ahora() - self._tm) < 1 and e5cn.alimentado(self.comp, self.app.sim):
                e5cn.pulsa_modo(self.app.sim, self.comp)
            self._tm = None
        if self._tn is not None:
            if e5cn.alimentado(self.comp, self.app.sim):
                antes = e5cn.nav(self.app.sim, self.comp)["nivel"]
                e5cn.nivel_soltada(self.app.sim, self.comp, self._ahora() - self._tn, self._cons)
                if e5cn.nav(self.app.sim, self.comp)["nivel"] != antes:
                    self.app.redraw()
            self._tn = None
        self._pulsada, self._oculto = None, False
        self.refrescar()
