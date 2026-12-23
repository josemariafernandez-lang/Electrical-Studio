"""Ventana con el frontal del contador OMRON H7CC-AD (se abre con doble clic al simular).

Dibujado con primitivas del lienzo a partir del dibujo vectorial del frontal (`h7cc_geom.py`, generado del SVG; mismas unidades y escala que el E5CN: 320 x 340 píxeles): «OMRON H7CC»
y «COUNTER» arriba; la pantalla con la cuenta (PV, seis cifras blancas con punto decimal), los indicadores naranjas OUT1, 1, 2, HLD y RST, el candado (interruptor de protección de
teclas: un clic lo activa o lo desactiva) y la pantalla verde con el valor de ajuste (SET) o el total (TOTAL); las guías blancas bajan hasta las seis teclas (cápsulas con «+» arriba,
«−» abajo y la ranura blanca del indicador de estado). El corchete RST une las dos mitades de la tecla de la cifra 6 y el corchete MODE las cifras 3 y 1. Dos botones, «?» (información) y
«R» (valores de fábrica), arriba a la izquierda. Las cifras son de 14 segmentos (las diagonales y las verticales centrales de los dibujos del frontal sirven para las letras).
Ratón: un clic en la mitad de arriba (+) o de abajo (−) de una tecla suma o resta uno a esa cifra; RST mantenido 1 s hace el reset; un clic en MODE cambia de pantalla (o de parámetro)
al parámetro anterior (botón izquierdo, UP1+UP3) o al siguiente (derecho, DW1+DW3) y mantenido 2 s entra y sale del modo de ajuste de funciones (UP1+UP3 / DW1+DW3 del manual). Para las demás combinaciones
(UP1+UP6: selección de configuración) hay que dejar una tecla retenida (se suelta el botón con el ratón fuera de ella; otro clic la libera) y mantener la otra 2 s.
Sin alimentación en las bornas 1 y 2 todo está apagado (las cifras se ven como siluetas).
"""
import time
import tkinter as tk

from . import h7cc
from . import h7cc_geom as G
from dispositivos_win import VentanaDispositivo
from tema import Raw                                   # colores del aparato: no cambian en modo oscuro

K = 0.04                                               # píxeles por unidad del dibujo (el frontal completo, como el del E5CN)
W, H = round(8000 * K), round(8500 * K)                # 320 x 340
SIZE = (W, H)
RESET_S, LARGA_S = h7cc.RESET_S, h7cc.LARGA_S
WHITE, INK, PANEL = Raw("#ffffff"), Raw("#000000"), Raw("#333333")
MAIN_ON, MAIN_CONTORNO = Raw("#ffffff"), Raw("#3b3b3b")                  # apagado: casi del color del fondo
SUB_ON, SUB_CONTORNO, SUB_OFF = Raw("#00a933"), Raw("#3b3b3b"), Raw("#333333")
VERDE_TXT_OFF = Raw("#3d4a40")
AMBAR, AMBAR_OFF, TXT_AMBAR_OFF = Raw("#ffbf00"), Raw("#443d2c"), Raw("#5a5444")
KEY_PULSADA = Raw("#ffffff")
LED_ON, LED_OFF = Raw("#ffffff"), Raw("#808080")
# Cifras de 14 segmentos (las pantallas del aparato dibujan también letras): a arriba, b y c derecha (arriba y abajo), d abajo, e y f izquierda (abajo y arriba), g y G medio
# (izquierda y derecha), I y L vertical central (arriba y abajo), H y J diagonales de arriba (izquierda «\» y derecha «/»), K y M diagonales de abajo (izquierda «/» y derecha «\»)
BASICOS = "abcdefgG"
CIFRAS = {"0": "abcdef", "1": "bc", "2": "abdegG", "3": "abcdG", "4": "bcfgG", "5": "acdfgG", "6": "acdefgG", "7": "abc", "8": "abcdefgG", "9": "abcdfgG",
          "-": "gG", "_": "d", " ": "", "^": "abfg",
          "a": "abcefgG", "b": "cdefgG", "c": "adef", "d": "bcdegG", "e": "adefgG", "f": "aefgG", "g": "abcdfgG", "h": "bcefgG", "i": "ade", "j": "bcd", "k": "efJM", "K": "befgG",
          "l": "def", "m": "gGceL", "n": "cegG", "o": "acdegG", "p": "abefgG", "q": "abcfgG", "r": "eg", "s": "acdfgG", "t": "defgG", "u": "bcdef", "v": "cde",
          "w": "bfgGd", "x": "HJKM", "y": "bcdfgG", "z": "gGdK"}
# Segmentos de más de siete que se ven apagados, según la cifra (como en el dibujo del frontal)
FANTASMA_MAIN = {2: "JM", 3: "L", 4: "L", 5: "L"}
FANTASMA_SUB = {2: "JM", 4: "L", 5: "K"}
PUNTOS_MAIN, PUNTOS_SUB = (1, 2, 3, 4), (2, 3, 4)            # cifras tras las que hay punto decimal (el de la 1 no se usa)
CENTROS = [round((a + c) / 2) for a, _b, c, _d in G.DINAMICO["slots"]]       # centro de cada tecla (de la cifra 6 a la 1)
TECLA_MEDIO, TECLA_Y0, TECLA_Y1 = 6862, 6007, 7729
KEYS = {(("U" if arriba else "D"), 6 - i): (cx - 403, TECLA_Y0 if arriba else TECLA_MEDIO, 806, (TECLA_MEDIO - TECLA_Y0) if arriba else (TECLA_Y1 - TECLA_MEDIO))
        for i, cx in enumerate(CENTROS) for arriba in (True, False)}      # (x, y, ancho, alto) de la mitad de arriba (+) y de abajo (−)
TITULO_DX = 1250                                             # el título se desplaza a la derecha para dejar sitio a los botones
ZONA_RST = (0, 6300, 1250, 1100)
ZONA_MODE = (4500, 7650, 2700, 450)
LOCK = (2100, 3600, 450, 520)
AYUDA = (14, 26, 22)                                        # botones en píxeles de ventana: x, y y lado («?» y «R», arriba a la izquierda; el título se desplaza para hacerles hueco)
RESET = (40, 26, 22)
TEXTO_AYUDA = (
    "Contador digital OMRON H7CC-AD (24 V CA / 12 a 48 V CC, 6 cifras, 1 etapa, salida de relé SPDT).\n\n"
    "Bornas: 1 y 2 alimentación; 7 reset; 8 CP2; 9 CP1; 10 reset total (TR); 6 es el 0 V de las entradas y 11 los +12 V para sensores. El contacto de salida es el "
    "3 (común), 5 (en reposo) y 4 (al contar), que se coloca junto al aparato. Para simplificar, una entrada está activa al unirla a un positivo: a la 11, o a la alimentación (con su negativo en la 6) mediante un contacto o un sensor PNP. "
    "Unirla a la 6 no la activa, y `imod` no afecta a la simulación. Se cuenta por flancos de subida; tras alimentarlo no se acepta nada durante 0,3 s.\n\n"
    "Se simulan: preset de 1 etapa o contador total y preset (selección UP1+UP6 2 s), modos de entrada UP, DOWN y UP/DOWN A a F, modos de salida N, F, C, R, K-1, P, Q, A, K-2, D y L "
    "con su tiempo de impulso, prescale y decimales, límite del valor de ajuste, inversión de salida, copia de seguridad, compatibilidad H7AN, indicador de estado y protector de "
    "teclas (candado, niveles KP-1 a KP-7). De fábrica el valor de ajuste es 0 y la cuenta 0, así que al alimentarlo la salida conecta hasta el primer reset (como indica el manual).\n\n"
    "Teclas: + y − de cada cifra (la 1 es la de la derecha); RST (UP6+DW6) 1 s hace el reset; MODE (UP1+UP3 o DW1+DW3) cambia de pantalla o de parámetro y 2 s entra y sale del modo de ajuste "
    "de funciones; UP1+UP6 (o DW1+DW6) 2 s, selección de configuración. Con el ratón, las combinaciones sin corchete se hacen dejando una tecla retenida (se suelta el botón fuera de ella; "
    "otro clic la libera) y manteniendo la otra. Las pulsaciones largas son las del manual (1 y 2 s).\n\n"
    "La velocidad de conteo, el ancho del reset, los avisos de sustitución y la versión se pueden recorrer, pero no afectan a la simulación.")



def _p(x, y):
    return x * K, y * K


def _dentro(caja, x, y):
    bx, by, bw, bh = caja
    return bx * K <= x <= (bx + bw) * K and by * K <= y <= (by + bh) * K


def _xy(pts, dx=0):
    return [v for x, y in pts for v in _p(x + dx, y)]


def _fuente(tam):
    return ("Arial", -max(6, round(tam * K)), "bold")


def _texto(cv, t, x, y, tam, color, tags="face"):
    """Texto con el dibujo: `x` es el borde izquierdo y `y` la línea base (como en el SVG)."""
    cv.create_text(*_p(x, y - 0.35 * tam), text=t, anchor="w", fill=color, font=_fuente(tam), tags=tags)


def _cifra(cv, base, extra, ox, ch, on, contorno, fondo, fantasma="", tags="dyn"):
    """Una cifra de 14 segmentos: los encendidos, macizos; los apagados, solo el contorno (como en la pantalla de cristal líquido); de los de más de siete
    solo se ven apagados los de `fantasma`."""
    lit = set(CIFRAS.get(ch, "").replace("G", "g"))
    for s, pts in list(base.items()) + list(extra.items()):
        if s in lit:
            cv.create_polygon(*_xy(pts, ox), fill=on, outline=on, tags=tags)
        elif s in base or s in fantasma:
            cv.create_polygon(*_xy(pts, ox), fill=fondo, outline=contorno, tags=tags)


def _unidas(items, tol=60):
    """Une los trozos de línea que se tocan por un extremo (a menos de `tol` unidades) en una sola línea quebrada, para que se dibujen continuas, sin huecos en los codos."""
    lineas = [list(it[1]) for it in items if it[0] == "line"]
    anchos = {it[3] for it in items if it[0] == "line"}

    def cerca(a, b):
        return abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol

    def medio(a, b, ra=None, rb=None):
        """Punto de unión: el corte de las dos rectas (así los trozos verticales y horizontales siguen rectos) o, si son paralelas, el punto medio."""
        if ra and rb:
            (x1, y1), (x2, y2), (x3, y3), (x4, y4) = ra[0], ra[1], rb[0], rb[1]
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if den:
                t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
                q = (round(x1 + t * (x2 - x1)), round(y1 + t * (y2 - y1)))
                if cerca(q, a) or cerca(q, b):
                    return q
        return ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
    unidas = []
    while lineas:
        cur = lineas.pop(0)
        cambio = True
        while cambio:
            cambio = False
            for o in lineas:
                for y in (o, o[::-1]):
                    if cerca(cur[-1], y[0]):
                        cur = cur[:-1] + [medio(cur[-1], y[0], (cur[-2], cur[-1]), (y[0], y[1]))] + y[1:]
                    elif cerca(cur[0], y[-1]):
                        cur = y[:-1] + [medio(cur[0], y[-1], (y[-2], y[-1]), (cur[0], cur[1]))] + cur[1:]
                    else:
                        continue
                    lineas.remove(o)
                    cambio = True
                    break
                if cambio:
                    break
        unidas.append(cur)
    res = [it for it in items if it[0] != "line"]
    return res + [("line", pts, "#ffffff", max(anchos)) for pts in unidas]


def draw_static(cv):
    """Parte fija: fondo, caja, ventana, rótulos, teclas con su «+» y «−», guías y corchetes, y los botones ? y R."""
    cv.create_rectangle(0, 0, W, H, fill=WHITE, outline=WHITE, tags="face")
    for item in _unidas(G.ESTATICO):
        if item[0] == "poly":
            _k, pts, fill, borde, ancho = item
            cv.create_polygon(*_xy(pts), fill=Raw(fill), outline=Raw(borde) if borde else "", width=max(1, round(ancho * K)) if borde else 0, tags="face")
        elif item[0] == "line":
            _k, pts, color, ancho = item
            cv.create_line(*_xy(pts), fill=Raw(color), width=max(2, round(ancho * K)), capstyle="round", joinstyle="round", tags="face")
        else:
            _k, t, x, y, tam, _tl, color = item
            titulo = t == "OMRON H7CC"                                          # el título se desplaza y se estrecha un poco para dejar sitio a los botones
            _texto(cv, t, x + (TITULO_DX if titulo else 0), y, round(tam * 0.96) if titulo else tam, Raw(color))
    for (bx, by, bl), letra in ((AYUDA, "?"), (RESET, "R")):               # botones de información y de restablecer, arriba a la izquierda
        cv.create_rectangle(bx - 2, by - 2, bx + bl + 2, by + bl + 2, fill=Raw("#8a8a8a"), outline=Raw("#c8c8c8"), width=2, tags="face")
        cv.create_rectangle(bx + 2, by + 2, bx + bl - 2, by + bl - 2, fill=INK, outline=Raw("#555555"), width=1, tags="face")
        cv.create_text(bx + bl / 2, by + bl / 2, text=letra, anchor="center", fill=WHITE, font=("Arial", -int(bl * 0.7), "bold"), tags="face")


def _letras(texto):
    """Caracteres a dibujar: la «k» es de brazos (kypt, kp-1...) cuando va la primera y no le sigue un guion; en k-1, k-2, 5khz y bkup es una «K» mayúscula."""
    res = []
    for i, ch in enumerate(texto.lower()):
        if ch == "k":
            primera = i == 0 or texto[i - 1] == " "
            ch = "k" if primera and texto[i + 1:i + 2] != "-" else "K"
        res.append(ch)
    return res


def _pinta_cifras(cv, texto, punto, base, extra, xs, dots, puntos, on, contorno, fondo, fantasma):
    for i, ch in enumerate(_letras(texto)):
        _cifra(cv, base, extra, xs[i], ch, on, contorno, fondo, fantasma.get(i, ""))
    for k, i in enumerate(puntos):
        cx, cy, r = dots[k]
        col = on if punto == i else contorno                              # el punto apagado, casi del color del fondo
        cv.create_oval(*_p(cx - r, cy - r), *_p(cx + r, cy + r), fill=col, outline=col, tags="dyn")


def _indicador(cv, clave, lit):
    pts, (t, x, y, tam, _tl, _c) = G.DINAMICO["ind"][clave]
    cv.create_polygon(*_xy(pts), fill=AMBAR if lit else AMBAR_OFF, outline="", tags="dyn")
    _texto(cv, t, x, y, tam, WHITE if lit else TXT_AMBAR_OFF, "dyn")


def draw_face(cv, c, live, pulsada=(), parpadeo=True):
    """Lo que cambia: cifras, rótulos, indicadores, candado, ranuras de las teclas y teclas pulsadas (`parpadeo`: fase de encendido del parpadeo)."""
    cv.delete("dyn")
    D = G.DINAMICO
    p = h7cc.pantalla(live, c) if live is not None else h7cc.pantalla(_Nada(), c)
    main = p["main"] if not (p["parp"] and not parpadeo) else " " * 6
    _pinta_cifras(cv, main, p["pmain"], G.MAIN_BASE, G.MAIN_EX, G.MAIN_X, D["dots_main"], PUNTOS_MAIN, MAIN_ON, MAIN_CONTORNO, PANEL, FANTASMA_MAIN)
    _pinta_cifras(cv, p["sub"], p["psub"], G.SUB_BASE, G.SUB_EX, G.SUB_X, D["dots_sub"], PUNTOS_SUB, SUB_ON, SUB_CONTORNO, SUB_OFF, FANTASMA_SUB)
    for (t, x, y, tam, _tl, _c), lit in zip(D["labels"], (p["set"], p["total"], False)):
        _texto(cv, t, x, y, tam, SUB_ON if lit else VERDE_TXT_OFF, "dyn")
    for clave, lit in (("OUT1", p["out"]), ("uno", p["uno"]), ("dos", False), ("HLD", False), ("RST", p["rst"])):
        _indicador(cv, clave, lit)
    col = AMBAR if p["lock"] else AMBAR_OFF                                  # candado: anilla, hueco y cuerpo
    anilla, hueco = D["lock_ring"]
    cv.create_polygon(*_xy(anilla), fill=col, outline=col, tags="dyn")
    cv.create_polygon(*_xy(hueco), fill=PANEL, outline=PANEL, tags="dyn")
    cv.create_polygon(*_xy(D["lock_body"]), fill=col, outline=col, tags="dyn")
    for k in pulsada:                                                        # la mitad pulsada de la tecla se marca con un marco blanco
        if k in KEYS:
            x, y, w, h = KEYS[k]
            cv.create_rectangle(*_p(x + 90, y + (90 if k[0] == "U" else 20)), *_p(x + w - 90, y + h - (20 if k[0] == "U" else 90)), outline=KEY_PULSADA, width=2, tags="dyn")
    for (x0, y0, x1, y1), lit in zip(D["slots"], p["luces"]):                # ranura blanca de cada tecla: indicador de estado
        cv.create_rectangle(*_p(x0, y0), *_p(x1, y1), fill=LED_ON if lit else LED_OFF, outline=LED_ON if lit else LED_OFF, tags="dyn")


class _Nada:
    """Simulación vacía (con la ventana abierta y la simulación ya parada): el aparato aparece apagado."""
    class last:
        energized = {}
    dev_state = {}


class H7CCWindow(VentanaDispositivo):
    """Frontal del H7CC de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"H7CC-AD  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=WHITE)
        self.cv.pack()
        draw_static(self.cv)
        self.info = tk.Label(self, font=("Segoe UI", 9), pady=4, height=3, wraplength=W - 12, justify="center", anchor="n")
        self.info.pack(fill=tk.X)
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self.cv.bind("<ButtonPress-3>", self._press_dcho)
        self.cv.bind("<ButtonRelease-3>", self._release)
        self._down, self._lat, self._acorde, self._vig = {}, set(), None, None   # teclas pulsadas, retenidas, combinación en curso y temporizador
        self.iniciar()

    def _ahora(self):
        return time.monotonic()

    def refrescar(self):
        sim, c = self.app.sim, self.comp
        t = self._ahora()
        draw_face(self.cv, c, sim, set(self._down) | self._lat, int(t / 0.5) % 2 == 0)
        if h7cc.alimentado(c, sim):
            st = h7cc.nav(sim, c)
            k = h7cc.parametro(sim, c)
            if st["modo"] == "run":
                texto = "Pantalla de TOTAL" if st["pant"] == "tot" else "Pantalla de valor de ajuste (SET)"
                if st["kp"]:
                    texto += f"\nProtector de teclas activo ({h7cc.ajuste(c, 'kypt').upper()})"
            else:
                texto = ("Selección de configuración" if st["modo"] == "cfg" else "Modo de ajuste de funciones") + "\n" + h7cc.DESCRIPCION[k]
            self.info.config(text=texto)
        else:
            self.info.config(text="Sin alimentación en 1-2")

    # --- ratón y teclas -----------------------------------------------------------
    def _tecla(self, x, y):
        for k, caja in KEYS.items():
            if _dentro(caja, x, y):
                return k
        return None

    @staticmethod
    def _en(caja, x, y):
        bx, by, bl = caja
        return bx <= x <= bx + bl and by <= y <= by + bl

    def _ayuda(self):
        from tkinter import messagebox
        messagebox.showinfo("H7CC-AD", TEXTO_AYUDA, parent=self)

    def _restablecer(self):
        from tkinter import messagebox
        if messagebox.askokcancel("Restablecer H7CC-AD", "¿Restablecer el dispositivo a los valores de fábrica?\n"
                                  "Se perderá toda la configuración realizada.", parent=self):
            h7cc.restaurar(self.app.sim, self.comp)
            self.app.dirty = True
            self.app.redraw()
            self.refrescar()

    def _cambio(self):
        self.app.dirty = True
        self.app.redraw()
        self.refrescar()

    def _libera_retenidas(self):
        self._lat.clear()

    def _inicia_acorde(self, teclas):
        self._acorde = {"t": self._ahora(), "k": frozenset(teclas), "hecho": False}
        if self._vig is None:
            self._vig = self.after(100, self._vigila)

    def _umbral(self, teclas):
        return RESET_S if teclas == {("U", 6), ("D", 6)} else LARGA_S

    def _vigila(self):
        self._vig = None
        a = self._acorde
        if a is None:
            return
        dt = self._ahora() - a["t"]
        if not a["hecho"] and dt >= self._umbral(a["k"]):
            a["hecho"] = True
            if h7cc.acorde(self.app.sim, self.comp, a["k"], dt):
                self._cambio()
        if not a["hecho"]:
            self._vig = self.after(100, self._vigila)

    def _press_dcho(self, e):
        if _dentro(ZONA_MODE, e.x, e.y):
            self._inicia_acorde({("D", 1), ("D", 3)})

    def _press(self, e):
        if self._en(RESET, e.x, e.y):
            self._restablecer()
            return
        if self._en(AYUDA, e.x, e.y):
            self._ayuda()
            return
        if _dentro(LOCK, e.x, e.y):
            if h7cc.alimentado(self.comp, self.app.sim):
                h7cc.alterna_proteccion(self.app.sim, self.comp)
                self.refrescar()
            return
        if _dentro(ZONA_RST, e.x, e.y):
            self._inicia_acorde({("U", 6), ("D", 6)})
            return
        if _dentro(ZONA_MODE, e.x, e.y):
            self._inicia_acorde({("U", 1), ("U", 3)})
            return
        k = self._tecla(e.x, e.y)
        if k is None:
            return
        if k in self._lat:                                                   # un clic sobre una tecla retenida la suelta
            self._lat.discard(k)
            self._acorde = None
            self.refrescar()
            return
        if self._down or self._lat:                                          # segunda tecla: combinación (no hace lo de una sola)
            self._down[k] = self._ahora()
            self._inicia_acorde(set(self._down) | self._lat)
        else:
            self._down[k] = self._ahora()
        self.refrescar()

    def _release(self, e):
        a, self._acorde = self._acorde, None
        if a is not None:
            dt = self._ahora() - a["t"]
            if not a["hecho"] and a["k"] in ({("U", 1), ("U", 3)}, {("D", 1), ("D", 3)}) and dt < LARGA_S:
                if h7cc.acorde(self.app.sim, self.comp, a["k"], 0):
                    self._cambio()
            self._down.clear()
            self._lat.clear()
            self.refrescar()
            return
        if not self._down:
            return
        (k, _t0), = list(self._down.items())[:1]
        fuera = e is not None and self._tecla(e.x, e.y) != k
        if fuera:                                                            # soltada fuera: la tecla queda retenida
            self._lat.add(k)
            self._down.pop(k)
        else:
            self._down.clear()
            if h7cc.ajusta(self.app.sim, self.comp, k[1], 1 if k[0] == "U" else -1):
                self._cambio()
        self.refrescar()

    def close(self):
        if self._vig is not None:
            self.after_cancel(self._vig)
            self._vig = None
        super().close()
