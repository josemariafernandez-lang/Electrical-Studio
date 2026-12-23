"""Temporizador multifunción VENGIM VG531T: ajustes, funciones y simulación.

Es el mismo aparato que el GEYA GRT8-M1 (terminales A1-A2 con 12-240 V CA/CC, entrada de control S y un contacto
conmutado 15-16-18; diez rangos «Time» de 0,1 s a 10 días más ON y OFF; ajuste fino de 10 a 100 %; led verde Un y
led rojo de relé), de modo que reutiliza sus ajustes, su lectura de S y su contacto (`grt8.GRT8`). Cambia el orden
de las diez funciones del selector «FUNC» (según el manual del VG531T) y una de ellas:
      A  retardo a la conexión (ON DELAY)            F  intermitencia empezando activo (REPEAT CYCLE, ON 1ST)
      B  intermitencia empezando inactivo            G  generador de impulsos de 0,5 s (PULSE GENERATOR)
         (REPEAT CYCLE, OFF 1ST)                     H  un disparo (ONE SHOT)
      C  intervalo a la conexión (INTERVAL)          I  retardo a la conexión y a la desconexión (ON/OFF DELAY)
      D  retardo a la desconexión con S (OFF DELAY)  J  relé de enclavamiento (MEMORY LATCH)
      E  un disparo redisparable (WATCHDOG): cada cierre de S conmuta los contactos y vuelve a empezar la cuenta;
         pasado t sin nuevo cierre de S vuelven a reposo (la única función que no tiene el GRT8-M1).
Ajustes guardados en el componente: `range`, `pot` y `func` (posición del selector «FUNC», 0 = A), como en el
GRT8-M1. Al colocarlo se añade a su derecha un contacto conmutado 15-16-18 con su etiqueta.
"""
from . import ct_mfs
from . import grt8
from .ct_mfs import Funcion
from .grt8 import (RANGES, RANGE_ON, RANGE_OFF, N_PCT, DEFAULT_RANGE, DEFAULT_PCT_POS, DEFAULT_POT,  # noqa: F401
                   settings, pot_for, pct_of, forced, delay_of)
from dispositivos import registrar

TYPE = "VG531T"
DEFAULT_FUNC = 9                     # J: relé de enclavamiento


def func_of(c):
    """Posición del selector «FUNC» (índice en FUNCIONES; 0 = A)."""
    try:
        return max(0, min(len(FUNCIONES) - 1, int(c.get("func", DEFAULT_FUNC))))
    except (TypeError, ValueError):
        return DEFAULT_FUNC


# ------------------------------------------------------------------ funciones
class FuncVA(grt8.FuncGA):
    nombre, descr = "A", "Retardo a la conexión"


class FuncVB(grt8.FuncGC):
    nombre, descr = "B", "Intermitencia, inicio inactivo"


class FuncVC(grt8.FuncGB):
    nombre, descr = "C", "Intervalo a la conexión"


class FuncVD(grt8.FuncGE):
    nombre, descr = "D", "Retardo a la desconexión (con S)"


class FuncVE(Funcion):
    """Un disparo redisparable (watchdog): el flanco de subida de S conmuta los contactos y reinicia la cuenta; pasado
    t sin otro flanco vuelven a reposo."""
    nombre, descr = "E", "Un disparo redisparable"

    def salida(self, k):
        if not k.en:
            k.st["armed"] = False
        elif k.y1 and not k.st.get("prev"):
            k.st["armed"], k.el = True, 0.0
        return k.en and k.st.get("armed", False)

    def paso(self, k, dt):
        if not k.en:
            k.st["armed"], k.el = False, 0.0
        elif k.st.get("armed"):
            k.cuenta(dt, k.d, lambda: k.st.update(armed=False))
        else:
            k.el = 0.0
        k.st["prev"] = k.y1

    def leds(self, k):
        out = k.en and bool(k.st.get("armed"))
        return out, out, out


class FuncVF(grt8.FuncGD):
    nombre, descr = "F", "Intermitencia, inicio activo"


class FuncVG(grt8.FuncGJ):
    nombre, descr = "G", "Generador de impulsos (0,5 s)"


class FuncVH(grt8.FuncGF):
    nombre, descr = "H", "Un disparo"


class FuncVI(grt8.FuncGH):
    nombre, descr = "I", "Retardo a la conexión/desconexión"


class FuncVJ(grt8.FuncGI):
    nombre, descr = "J", "Relé de enclavamiento"


FUNCIONES = [FuncVA(), FuncVB(), FuncVC(), FuncVD(), FuncVE(), FuncVF(), FuncVG(), FuncVH(), FuncVI(), FuncVJ()]
FUNCS = [(f.nombre, f.descr) for f in FUNCIONES]


# ------------------------------------------------------------------ el dispositivo
@registrar(TYPE)
class VG531T(grt8.GRT8):
    """El VG531T ante el simulador: igual que el GRT8-M1 con su propia lista de funciones."""
    ventana = "devices.vg531t_win:VG531TWindow"

    @staticmethod
    def _k(sim, c, en, entradas):
        f = FUNCIONES[func_of(c)]
        k = ct_mfs._K(sim, c, en, entradas, d=delay_of(c), inst=False)
        if not getattr(f, "usa_y1", True):
            k.y1 = False
        return k, f

    def contando(self, live, c):
        return leds(c, live)[1]

    def indicadores(self, live, c):
        en, counting, r = leds(c, live)
        counting = counting and not forced(c)
        return [("Un", en, counting), ("R", r, False)]


def leds(c, live):
    """Estado de los indicadores: (alimentado, contando, relé)."""
    en = bool(live.last.energized.get(c["id"]))
    r = forced(c)
    if r:
        return en, False, en and r == "ON"
    k, f = VG531T._k(live, c, en, live.last.dev_in.get(c["id"]))
    counting, rel, _ = f.leds(k)
    return en, bool(counting), bool(rel)
