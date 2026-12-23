"""Temporizador digital GEYA GRT8-K1: 4 funciones (A, B, E, F), ajuste con microinterruptores y dos cifras.

Según su hoja de características (GEYA GRT8-K). Terminales A1-A2 (alimentación 12-240 V CA/CC), S (disparo) y un
contacto conmutado 15-16-18. S se lee como en el GRT8-M1 (potencial distinto del de A1 o del de A2).
Ajustes, en el frontal:
  * «Fun» (2 microinterruptores): A retardo a la conexión, B intervalo a la conexión, E retardo a la desconexión
    (con S), F un disparo (con S). Se comportan como las funciones A, B, E y F del GRT8-M1.
  * «T» (3 microinterruptores): escala de tiempo. El primero elige 0,1-9,9 (izquierda) o 1-99 (derecha); los otros
    dos, la unidad: segundos, minutos (2.º), horas (3.º), y con los dos a la derecha ON (relé siempre conectado,
    1.º a la izquierda) u OFF (siempre desconectado, 1.º a la derecha).
  * Dos cifras (00 a 99) con sus teclas − (arriba) y + (abajo), que dan la vuelta de 9 a 0 y de 0 a 9. El retardo es
    el número x 0,1 o x 1 (según la escala) en la unidad elegida.
Ajustes guardados en el componente: `fun` (0..3 = A, B, E, F), `rng` (0..7: bit 0 = 1.º, bit 1 = 2.º, bit 2 = 3.º
microinterruptor de «T», cada uno a la derecha = 1) y `dec`, `uni` (cifras, 0..9).
"""
from . import ct_mfs
from . import grt8
from dispositivos import registrar

TYPE = "GRT8K1"

FUNCIONES = [grt8.FuncGA(), grt8.FuncGB(), grt8.FuncGE(), grt8.FuncGF()]
FUNCS = [(f.nombre, f.descr) for f in FUNCIONES]
# nombre de la escala según `rng` (bit 0: x1 / x0,1; bits 1 y 2: unidad)
ESCALAS = ["0.1s-9.9s", "1s-99s", "0.1m-9.9m", "1m-99m", "0.1h-9.9h", "1h-99h", "ON", "OFF"]
RANGE_ON, RANGE_OFF = 6, 7
DEFAULTS = dict(fun=3, rng=5, dec=0, uni=1)                       # F, 1 h-99 h, 01 = 1 h
N_FILAS = 5                                                       # microinterruptores: T (3) y Fun (2)


def _num(c, key, hi):
    try:
        return max(0, min(hi, int(c.get(key, DEFAULTS[key]))))
    except (TypeError, ValueError):
        return DEFAULTS[key]


def func_of(c):
    """Función elegida: 0..3 (A, B, E, F)."""
    return _num(c, "fun", 3)


def rango_of(c):
    return _num(c, "rng", 7)


def cifras(c):
    """(decenas, unidades) de la pantalla."""
    return _num(c, "dec", 9), _num(c, "uni", 9)


def valor(c):
    """Número de dos cifras (0..99)."""
    d, u = cifras(c)
    return d * 10 + u


def forced(c):
    """«ON» u «OFF» si la escala está en esas posiciones; si no, None."""
    r = rango_of(c)
    return "ON" if r == RANGE_ON else "OFF" if r == RANGE_OFF else None


def delay_of(c):
    """Retardo ajustado en segundos (0 en ON y OFF)."""
    r = rango_of(c)
    if r >= RANGE_ON:
        return 0.0
    unidad = (1.0, 60.0, 3600.0)[(r >> 1) & 3]
    return valor(c) * unidad * (1.0 if r & 1 else 0.1)


def fila_derecha(c, fila):
    """Posición del microinterruptor `fila` (0..2 = T, 3..4 = Fun): True si está a la derecha."""
    if fila < 3:
        return bool((rango_of(c) >> fila) & 1)
    return bool((func_of(c) >> (fila - 3)) & 1)


def pon_fila(c, fila, derecha):
    if fila < 3:
        r = rango_of(c)
        c["rng"] = (r | (1 << fila)) if derecha else (r & ~(1 << fila))
    else:
        f = func_of(c)
        b = 1 << (fila - 3)
        c["fun"] = (f | b) if derecha else (f & ~b)


def cambia_cifra(c, cual, delta):
    """Tecla + (delta = 1) o − (delta = -1) de la cifra `cual` ('dec' o 'uni'); da la vuelta en 0 y 9."""
    c[cual] = (_num(c, cual, 9) + delta) % 10


@registrar(TYPE)
class GRT8K1(grt8.GRT8):
    """El GRT8-K1 ante el simulador. Comparte con el GRT8-M1 la lectura de S, el contacto y el contacto
    acompañante; las funciones A, B, E y F son las mismas."""
    ventana = "devices.grt8k1_win:GRT8K1Window"

    @staticmethod
    def _k(sim, c, en, entradas):
        f = FUNCIONES[func_of(c)]
        k = ct_mfs._K(sim, c, en, entradas, d=delay_of(c), inst=False)
        if not getattr(f, "usa_y1", True):
            k.y1 = False
        return k, f

    def salida(self, sim, c, en):
        r = forced(c)
        if r:
            return en and r == "ON"
        k, f = self._k(sim, c, en, sim._dev_in.get(c["id"]))
        return bool(f.salida(k))

    def paso(self, sim, c, en, dt):
        if forced(c):
            sim.timer_el[c["id"]] = 0.0
            return
        k, f = self._k(sim, c, en, sim.last.dev_in.get(c["id"]))
        f.paso(k, dt)

    def texto(self, c, live=None):
        r = forced(c)
        if r:
            return r
        if not live:
            return ct_mfs.fmt_time(delay_of(c))
        en = bool(live.last.energized.get(c["id"]))
        k, f = self._k(live, c, en, live.last.dev_in.get(c["id"]))
        el, total = f.tiempo(k, k.el)
        return f"{min(el, total):.1f}/{total:g} s"

    def contando(self, live, c):
        return leds(c, live)[1]

    def indicadores(self, live, c):
        en, counting, r = leds(c, live)
        return [("Un", en, counting), ("R", r, False)]


def leds(c, live):
    """Estado de los indicadores: (alimentado, contando, relé)."""
    en = bool(live.last.energized.get(c["id"]))
    r = forced(c)
    if r:
        return en, False, en and r == "ON"
    k, f = GRT8K1._k(live, c, en, live.last.dev_in.get(c["id"]))
    counting, rel, _ = f.leds(k)
    return en, bool(counting), bool(rel)
