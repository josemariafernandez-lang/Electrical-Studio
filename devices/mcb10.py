"""Relé temporizador digital multifunción SAMWHA MCB-10: diez funciones (A b C d E F G H L n), pantalla LCD y botones.

Según su hoja de características (SAMWHA MCB-10). Terminales A1-A2 (alimentación 150-260 V CA o 110 V CA), T
(entrada de control) y un contacto conmutado 1-2-3 (2 común, 1 en reposo, 3 al activarse). La entrada A3 (24 V CA/CC
entre A2 y A3) no está simulada. T se lee como la S del GRT8-M1: está cerrada cuando tiene un potencial distinto del
de A1 o del de A2.
Funciones (t = tiempo ajustado; en G, L y n hay dos, ton y toff):
  A  retardo a la conexión: al alimentar cuenta t y conmuta.
  b  retardo a la desconexión: conmuta al alimentar y vuelve a reposo pasado t.
  C  retardo a la conexión con control: al cerrar T cuenta t y conmuta; sigue mientras T esté cerrada. Si T se
     abre antes de acabar, la cuenta se borra.
  d  retardo a la desconexión con control: al cerrar T conmuta, hasta t como máximo; si T se abre antes, suelta y
     se borra la cuenta.
  E  un disparo, flanco de subida de T: conmuta t; durante la cuenta T se ignora.
  F  un disparo, flanco de bajada de T: conmuta t; durante la cuenta T se ignora.
  G  retardo a la conexión y a la desconexión con control: al cerrar T cuenta ton y conmuta; al abrirla sigue
     conmutado toff. Si T se abre durante la cuenta de conexión, se borra.
  H  pulso con control: cada cierre de T da un impulso de t (T al abrir no lo interrumpe). Un nuevo cierre durante el
     impulso lo vuelve a empezar (la hoja no lo aclara: es la diferencia que se ha supuesto con E).
  L  intermitencia: empieza conmutado ton y descansa toff, sin parar.
  n  intermitencia con control: igual, pero solo mientras T esté cerrada; al abrirla se borra y suelta, y al cerrarla
     vuelve a empezar conmutado.
Ajustes con los botones SET y ADJ (la hoja solo da el esquema de los menús):
  * Pulsación larga (2 s) de SET o de ADJ en marcha: entra en el menú. En el menú una pulsación larga de SET sale.
    Sin tocar nada durante 60 s sale solo.
  * Menú: función (solo la letra, en la cifra pequeña; ADJ recorre A..n) -> SET -> «on» con la unidad (ADJ: S, M, H,
    S M, H M) -> SET -> valor, en la fila de abajo (ADJ suma 1; mantenido repite y acelera) -> SET -> [en G, L y n, «oFF» y
    el valor de toff, en la misma unidad] -> SET -> sentido de la cuenta (solo la flecha; ADJ alterna ▼ y ▲) -> SET -> de nuevo la
    función. Se sale con una pulsación larga de SET.
  * Unidades: h:m y m:s hasta 9:59; h hasta 23, m y s hasta 59 (al llegar al límite vuelven a 0). Las decimales de la hoja (99.9) no se alcanzan desde el menú.
Pantalla: arriba el tiempo en curso (transcurrido con ▲, restante con ▼), abajo la letra de la función y el tiempo
ajustado, con las unidades H, M, S. La flecha parpadea mientras cuenta. Sin alimentación la pantalla está apagada.
Ajustes guardados en el componente: `fn` (0..9), `u1` (unidad), `v1` (tiempo o ton), `v2` (toff) y `cnt` (0 ▲, 1 ▼).
"""
from . import ct_mfs
from . import grt8
from .erx20 import _E, _Disparo, F1, F2, F3, F5, F6, F7
from dispositivos import registrar

TYPE = "MCB10"

LETRAS = "AbCdEFGHLn"
# Unidades: (texto, segundos por paso, valor máximo, letras que se iluminan, ¿con decimal?)
UNIDADES = [("h:m", 60.0, 599, "HM", False), ("m:s", 1.0, 599, "MS", False), ("h", 3600.0, 23, "H", False),
            ("m", 60.0, 59, "M", False), ("s", 1.0, 59, "S", False), ("h.", 360.0, 999, "H", True),
            ("m.", 6.0, 999, "M", True), ("s.", 0.1, 999, "S", True)]
ORDEN_UNIDADES = [4, 3, 2, 1, 0]                              # ADJ en el menú: S, M, H, S M (m:s), H M (h:m)
DEFAULTS = dict(fn=9, u1=2, v1=1, v2=1, cnt=0)         # función n, 1 h (ton y toff), cuenta ▲


def _num(c, key, hi):
    try:
        return max(0, min(hi, int(c.get(key, DEFAULTS[key]))))
    except (TypeError, ValueError):
        return DEFAULTS[key]


def func_of(c):
    """Función elegida: 0..9 (A b C d E F G H L n)."""
    return _num(c, "fn", 9)


def dos_tiempos(c):
    """¿Tiene ton y toff? (funciones G, L y n)"""
    return func_of(c) in (6, 8, 9)


def unit_of(c, i=1):
    """Unidad del tiempo: toff usa la misma que ton (el menú no deja elegir otra)."""
    return _num(c, "u1", 7)


def valor_of(c, i=1):
    """Valor ajustado (en pasos de su unidad), acotado al máximo de la unidad."""
    return min(_num(c, f"v{i}", 999), UNIDADES[unit_of(c, i)][2])


def t_of(c, i=1):
    """Tiempo ajustado (i = 1: t o ton; i = 2: toff), en segundos."""
    return round(valor_of(c, i) * UNIDADES[unit_of(c, i)][1], 6)


def delay_of(c):
    return t_of(c, 1)


def cuenta_atras(c):
    return _num(c, "cnt", 1) == 1


# ------------------------------------------------------------------ funciones
class A(F1):
    nombre, descr = "A", "Retardo a la conexión"


class B(F2):
    nombre, descr = "b", "Retardo a la desconexión"


class C(F3):
    nombre, descr = "C", "Retardo a la conexión con control"


class D(_E):
    nombre, descr = "d", "Retardo a la desconexión con control"

    def evento(self, k, subida, bajada):
        if subida or bajada:
            k.el = 0.0

    def salida_act(self, k):
        return k.y1 and k.el < k.d

    def avanza(self, k, dt):
        if k.y1:
            k.el = min(k.el + dt, k.d)

    def contando(self, k):
        return k.y1 and k.el < k.d


class E(F5):
    nombre, descr = "E", "Pulso por flanco de bajada"


class F(F6):
    nombre, descr = "F", "Pulso por flanco de subida"


class G(F7):
    """Retardo a la conexión (ton) y a la desconexión (toff) con control."""
    nombre, descr = "G", "Retardo conexión-desconexión"

    def avanza(self, k, dt):
        ph = k.st.get("ph", 0)
        if ph == 1:
            k.el += dt
            if k.el >= k.d:
                k.st["ph"], k.el = 2, 0.0
        elif ph == 2 and not k.y1:
            k.el += dt
            if k.el >= t_of(k.c, 2):
                k.st["ph"], k.el = 0, 0.0

    def fase(self, k):
        """(fase 1 = conexión o 2 = desconexión, transcurrido, duración)."""
        if k.st.get("ph", 0) == 2:
            return 2, min(k.el, t_of(k.c, 2)), t_of(k.c, 2)
        return 1, min(k.el, k.d), k.d

    def tiempo(self, k, el):
        _, e, tot = self.fase(k)
        return e, tot


class H(_Disparo):
    nombre, descr = "H", "Pulso con control"

    def dispara(self, subida, bajada):
        return subida

    def evento(self, k, subida, bajada):
        if subida:                                    # un cierre de T durante el impulso lo empieza de nuevo
            k.st["imp"], k.el = True, 0.0


class _Flash(_E):
    """Conmutado ton y en reposo toff, empezando conmutado. Si `control`, solo mientras T esté cerrada."""
    control = False

    def _activo(self, k):
        return k.y1 if self.control else True

    def _tt(self, k):
        return k.d, t_of(k.c, 2)

    def evento(self, k, subida, bajada):
        if self.control and (subida or bajada):
            k.el = 0.0

    def salida_act(self, k):
        ton, toff = self._tt(k)
        if not self._activo(k) or ton <= 0:
            return False
        return toff <= 0 or (k.el % (ton + toff)) < ton

    def avanza(self, k, dt):
        ton, toff = self._tt(k)
        if self._activo(k) and ton + toff > 0:
            k.el = (k.el + dt) % (ton + toff)
        else:
            k.el = 0.0

    def contando(self, k):
        return self._activo(k)

    def fase(self, k):
        """(fase 1 = conmutado o 2 = reposo, transcurrido en la fase, duración de la fase)."""
        ton, toff = self._tt(k)
        if k.el < ton or toff <= 0:
            return 1, min(k.el, ton), ton
        return 2, k.el - ton, toff

    def tiempo(self, k, el):
        _, e, tot = self.fase(k)
        return e, tot


class L(_Flash):
    nombre, descr = "L", "Intermitencia"


class N(_Flash):
    nombre, descr = "n", "Intermitencia con control"
    control = True


FUNCIONES = [A(), B(), C(), D(), E(), F(), G(), H(), L(), N()]
FUNCS = [(f.nombre, f.descr) for f in FUNCIONES]


def fase_de(f, k):
    """Qué tiempo ajustado (1 o 2) usa la pantalla ahora: el de la fase en curso en L y n, siempre el 1 en las demás."""
    return f.fase(k)[0] if hasattr(f, "fase") else 1


# ------------------------------------------------------------------ el dispositivo
@registrar(TYPE)
class MCB10(grt8.GRT8):
    """El MCB-10 ante el simulador. Comparte con el GRT8-M1 la lectura de T (tercer terminal) y el contacto."""
    ventana = "devices.mcb10_win:MCB10Window"

    @staticmethod
    def _k(sim, c, en, entradas):
        f = FUNCIONES[func_of(c)]
        k = ct_mfs._K(sim, c, en, entradas, d=delay_of(c), inst=False)
        if not getattr(f, "usa_y1", True):
            k.y1 = False
        return k, f

    def acompanantes(self, c):
        return [("CONT_CO", 220, 0, ["2", "1", "3"])]          # común 2, reposo 1, activado 3

    def salida(self, sim, c, en):
        k, f = self._k(sim, c, en, sim._dev_in.get(c["id"]))
        return bool(f.salida(k))

    def paso(self, sim, c, en, dt):
        k, f = self._k(sim, c, en, sim.last.dev_in.get(c["id"]))
        f.paso(k, dt)

    def texto(self, c, live=None):
        if not live:
            tt = ct_mfs.fmt_time(t_of(c, 1))
            return f"{tt} / {ct_mfs.fmt_time(t_of(c, 2))}" if dos_tiempos(c) else tt
        en = bool(live.last.energized.get(c["id"]))
        k, f = self._k(live, c, en, live.last.dev_in.get(c["id"]))
        el, total = f.tiempo(k, k.el)
        return f"{min(el, total):.1f}/{total:g} s"

    def contando(self, live, c):
        return leds(c, live)[1]

    def indicadores(self, live, c):
        en, counting, r = leds(c, live)
        return [("Un", en, counting), ("R", r, False)]


def alimentado(c, live):
    """¿Hay tensión entre A1 y A2? Sin ella la pantalla está apagada y los botones no actúan."""
    return bool(live is not None and live.last.energized.get(c["id"]))


def leds(c, live):
    """Estado de los indicadores: (alimentado, contando, relé)."""
    en = bool(live.last.energized.get(c["id"]))
    k, f = MCB10._k(live, c, en, live.last.dev_in.get(c["id"]))
    counting, rel, _ = f.leds(k)
    return en, bool(counting), bool(rel)


def vista(c, live):
    """Lo que enseña la pantalla en marcha: (transcurrido, total, fase) en segundos; la fase es 1 o 2 (ton o toff)."""
    en = bool(live is not None and live.last.energized.get(c["id"]))
    if not en:
        return 0.0, t_of(c, 1), 1
    k, f = MCB10._k(live, c, en, live.last.dev_in.get(c["id"]))
    el, total = f.tiempo(k, k.el)
    return min(el, total), total, fase_de(f, k)


# ------------------------------------------------------------------ pantalla y menú de botones
CARACTERES = {                       # segmentos encendidos (a arriba, b/c derecha, d abajo, e/f izquierda, g medio)
    "0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc",
    "8": "abcdefg", "9": "abcdfg", " ": "", "-": "g", "A": "abcefg", "b": "cdefg", "C": "adef", "d": "bcdeg",
    "E": "adefg", "F": "aefg", "G": "acdef", "H": "bcefg", "L": "def", "n": "ceg", "o": "cdeg", "t": "defg",
}


def cifras(valor, unidad):
    """Valor (en pasos de la unidad) -> (tres caracteres, ¿dos puntos?, posición del punto decimal o None)."""
    _, _, vmax, _, decimal = UNIDADES[unidad]
    v = max(0, min(vmax, int(valor)))
    if unidad < 2:                                    # h:m y m:s: «H:MM»
        return [str(v // 60), str(v % 60 // 10), str(v % 10)], True, None
    if decimal:                                       # 99.9
        ent = v // 10
        return [str(ent // 10) if ent >= 10 else " ", str(ent % 10), str(v % 10)], False, 1
    txt = f"{v:3d}"
    return list(txt), False, None


class Pantalla:
    """Lo que se dibuja: tres cifras arriba y abajo (con dos puntos y punto decimal), la letra de la función, las
    unidades encendidas, la flecha y qué elemento parpadea."""

    def __init__(self):
        self.arriba, self.abajo = [" "] * 3, [" "] * 3
        self.dos_puntos_arriba = self.dos_puntos_abajo = False
        self.punto_arriba = self.punto_abajo = None
        self.letra = " "
        self.unidades = ""
        self.flecha = None                            # None, "u" (▲) o "d" (▼)
        self.parpadea = ""                            # "arriba", "unidad", "flecha" o "letra" (en edición)
        self.flecha_parpadea = False                  # parpadea mientras cuenta


MAX_PASO = 100


class Menu:
    """Máquina de estados de SET y ADJ (la usa la ventana; no depende de tkinter).
    Estados: run, fu, onu, onv, off, offv, cnt."""

    def __init__(self):
        self.estado = "run"

    @property
    def abierto(self):
        return self.estado != "run"

    def larga(self, c):
        """Pulsación larga: entra en el menú o, dentro de él, sale."""
        self.estado = "fu" if self.estado == "run" else "run"

    def set(self, c):
        e = self.estado
        sig = {"fu": "onu", "onu": "onv", "off": "offv", "offv": "cnt", "cnt": "fu"}
        if e == "onv":
            self.estado = "off" if dos_tiempos(c) else "cnt"
        elif e in sig:
            self.estado = sig[e]

    def adj(self, c, paso=1):
        """ADJ: cambia lo que se está editando. Devuelve True si cambia la función (para reiniciar la cuenta)."""
        e = self.estado
        if e == "fu":
            c["fn"] = (func_of(c) + 1) % 10
            return True
        if e == "onu":
            orden = ORDEN_UNIDADES
            u = unit_of(c)
            c["u1"] = orden[(orden.index(u) + 1) % len(orden)] if u in orden else orden[0]
            c["v1"] = valor_of(c, 1)                  # se acotan al máximo de la nueva unidad
            c["v2"] = valor_of(c, 2)
        elif e in ("onv", "offv"):
            i = 1 if e == "onv" else 2
            c[f"v{i}"] = (valor_of(c, i) + paso) % (UNIDADES[unit_of(c, i)][2] + 1)
        elif e == "cnt":
            c["cnt"] = 1 - _num(c, "cnt", 1)
        return False

    def edita_valor(self):
        return self.estado in ("onv", "offv")

    def pantalla(self, c, live=None):
        p = Pantalla()
        if live is not None and not alimentado(c, live):
            return p                                  # sin alimentación, la pantalla está apagada
        e = self.estado
        if e == "run":
            return self._marcha(c, live, p)
        if e == "fu":                                 # la letra solo aparece en la cifra pequeña de la izquierda
            p.letra = LETRAS[func_of(c)]
            p.parpadea = "letra"
            return p
        i = 2 if e.startswith("off") else 1
        u = unit_of(c, i)
        if e in ("onu", "off"):                       # «on» con la unidad; «oFF» comparte la unidad y no la enseña
            p.arriba = list(("oFF" if i == 2 else "on").ljust(3))
            if e == "onu":
                p.unidades = UNIDADES[u][3]
                p.parpadea = "unidad"
        elif e in ("onv", "offv"):
            p.abajo, p.dos_puntos_abajo, p.punto_abajo = cifras(valor_of(c, i), u)    # el valor, en la fila de abajo
            p.parpadea = "abajo"
        else:                                         # cnt
            p.flecha = "d" if cuenta_atras(c) else "u"
            p.parpadea = "flecha"
        return p

    def _marcha(self, c, live, p):
        p.letra = LETRAS[func_of(c)]
        el, total, fase = vista(c, live) if live is not None else (0.0, t_of(c, 1), 1)
        u = unit_of(c, fase)
        paso = UNIDADES[u][1]
        vmax = UNIDADES[u][2]
        p.unidades = UNIDADES[u][3]
        p.flecha = "d" if cuenta_atras(c) else "u"
        p.abajo, p.dos_puntos_abajo, p.punto_abajo = cifras(valor_of(c, fase), u)
        if cuenta_atras(c):
            v = int(-(-(total - el) // paso)) if total > el + 1e-9 else 0       # techo
        else:
            v = int(el / paso + 1e-9)
        p.arriba, p.dos_puntos_arriba, p.punto_arriba = cifras(min(vmax, max(0, v)), u)
        if live is not None and leds(c, live)[1]:
            p.flecha_parpadea = True
        return p
