"""Temporizador multifunción GEYA GRT8-M1: ajustes, funciones y simulación.

Reutiliza el marco de ct_mfs.py y las funciones de re7ml.py; aquí solo está lo propio del GRT8-M1, según su hoja
de características (GEYA GRT8-M):
  * terminales A1-A2 (alimentación, 12-240 V CA/CC), S (entrada de disparo) y un único contacto conmutado
    15-16-18. Disparo: S se considera «cerrada» cuando S tiene un potencial distinto del de A1 o del de A2
    (un pulsador o contacto que lleve a S el neutro o la fase); el led Un parpadea mientras temporiza;
  * diez rangos (selector «Time Range»): 1 s (0,1-1 s), 10 s (1-10 s), 1 min (6-60 s), 10 min (1-10 min),
    1 h (6-60 min), 10 h (1-10 h), 1 d (0,1-1 día), 10 d (1-10 días), ON (siempre conectado al alimentar) y OFF
    (nunca conectado). El ajuste fino (rueda de 10 % a 100 %, de diez en diez) da el retardo: porcentaje x
    máximo del rango;
  * diez funciones (selector «Function»), de la A a la J:
      A  retardo a la conexión: al alimentar cuenta t y conmutan los contactos (S no interviene).
      B  intervalo a la conexión: conmutan al alimentar y vuelven a reposo pasado t (S no interviene).
      C  intermitencia empezando en reposo: reposo t, conmutado t, y así hasta quitar la alimentación.
      D  intermitencia empezando conmutado.
      E  retardo a la desconexión con S: al cerrar S conmutan; al abrir S siguen conmutados t (si S se
         vuelve a cerrar antes, la cuenta se reinicia).
      F  un disparo (flanco de subida de S): conmutan t; durante la cuenta S se ignora.
      G  un disparo con flanco de bajada de S (no redisparable): al abrir S conmutan t.
      H  retardo a la conexión y a la desconexión: al cerrar S cuenta t y conmutan; permanecen mientras S
         esté cerrada y, al abrirla, siguen t más (si al terminar la primera cuenta S ya está abierta, la
         desconexión cuenta desde ese momento).
      I  relé de enclavamiento: cada cierre de S cambia el estado de la salida.
      J  generador de impulsos: pasado t desde la alimentación, los contactos conmutan un único impulso de
         0,5 s (hay que quitar la alimentación y volver a ponerla para repetirlo).
    Al quitar la alimentación todo vuelve a reposo.
Todo contacto de la biblioteca con la misma etiqueta sigue al relé. Al colocarlo se añade a su derecha un
contacto conmutado 15-16-18 con su etiqueta.
Ajustes guardados en el componente: `range` (selector de rango), `pot` (ajuste fino: 0..1 = posiciones
10 %..100 %) y `func` (función).
"""
from . import ct_mfs
from . import re7ml
from .ct_mfs import Funcion, FuncA, FuncB, FuncCB
from .ct_mfs import FuncH as _FuncPulso
from dispositivos import Dispositivo, registrar

TYPE = "GRT8M1"

# Selector de rango: (texto del dial, máximo en segundos); ON y OFF no temporizan (máximo None)
RANGES = [("1s", 1.0), ("10s", 10.0), ("1m", 60.0), ("10m", 600.0), ("1h", 3600.0), ("10h", 36000.0),
          ("1d", 86400.0), ("10d", 864000.0), ("ON", None), ("OFF", None)]
RANGE_ON, RANGE_OFF = 8, 9
N_PCT = 10                           # posiciones del ajuste fino: 10 %, 20 %... 100 %
DEFAULT_RANGE = 4                    # 1 h (6-60 min)
DEFAULT_PCT_POS = 9                  # 100 %: 100 % x 1 h = 1 h
DEFAULT_POT = DEFAULT_PCT_POS / (N_PCT - 1)
DEFAULT_FUNC = 9                     # J: generador de impulsos
PULSO_J = 0.5                        # duración del impulso de la función J (s)


# ------------------------------------------------------------------ 1. ajustes
def func_of(c):
    """Posición del selector «Function» (índice en FUNCIONES; 0 = A)."""
    try:
        return max(0, min(len(FUNCIONES) - 1, int(c.get("func", DEFAULT_FUNC))))
    except (TypeError, ValueError):
        return DEFAULT_FUNC


def settings(c):
    """(posición del selector de rango, posición del ajuste fino: 0 = 10 % ... 9 = 100 %)."""
    try:
        r = max(0, min(len(RANGES) - 1, int(c.get("range", DEFAULT_RANGE))))
        pot = max(0.0, min(1.0, float(c.get("pot", DEFAULT_POT))))
    except (TypeError, ValueError):
        r, pot = DEFAULT_RANGE, DEFAULT_POT
    return r, int(round(pot * (N_PCT - 1)))


def pot_for(pos):
    """Valor de `pot` (0..1) de la posición `pos` del ajuste fino (se limita a 0..9)."""
    return max(0, min(N_PCT - 1, int(pos))) / (N_PCT - 1)


def pct_of(c):
    """Porcentaje del ajuste fino (10, 20 ... 100)."""
    return (settings(c)[1] + 1) * 10


def forced(c):
    """«ON» u «OFF» si el selector de rango está en esas posiciones; si no, None."""
    r = settings(c)[0]
    return "ON" if r == RANGE_ON else "OFF" if r == RANGE_OFF else None


def delay_of(c):
    """Retardo ajustado, en segundos (0 en las posiciones ON y OFF)."""
    r = settings(c)[0]
    return (RANGES[r][1] or 0.0) * pct_of(c) / 100.0


# ------------------------------------------------------------------ 2. funciones
class _SinS:
    """Funciones en las que S no interviene: el dispositivo la da por no cerrada."""
    usa_y1 = False


class FuncGA(_SinS, FuncA):
    nombre, descr = "A", "Retardo a la conexión"


class FuncGB(re7ml.FuncH):
    nombre, descr = "B", "Intervalo a la conexión"


class FuncGC(re7ml.FuncD):
    nombre, descr = "C", "Intermitencia, inicio inactivo"


class FuncGD(re7ml.FuncDi):
    nombre, descr = "D", "Intermitencia, inicio activo"


class FuncGE(FuncB):
    nombre, descr = "E", "Retardo a la desconexión (con S)"


class FuncGF(_FuncPulso):
    nombre, descr = "F", "Un disparo"


class FuncGG(FuncCB):
    nombre, descr = "G", "Un disparo, flanco de bajada"


class FuncGH(Funcion):
    """Retardo a la conexión y a la desconexión. Fases: 0 reposo, 1 contando para conmutar (disparada al cerrar
    S; la cuenta sigue aunque se suelte S), 2 conmutado (si S está cerrada se mantiene; al abrirla cuenta t)."""
    nombre, descr = "H", "Retardo a la conexión/desconexión"

    def salida(self, k):
        return k.en and k.st.get("ph", 0) == 2

    def paso(self, k, dt):
        if not k.en:
            k.st["ph"], k.el = 0, 0.0
            return
        if k.st.get("ph", 0) == 0 and k.y1:
            k.st["ph"], k.el = 1, 0.0
        ph = k.st.get("ph", 0)
        if ph == 1:
            k.cuenta(dt, k.d, lambda: k.st.update(ph=2))
        elif ph == 2:
            if k.y1:
                k.el = 0.0
            else:
                k.cuenta(dt, k.d, lambda: k.st.update(ph=0))

    def leds(self, k):
        ph = k.st.get("ph", 0) if k.en else 0
        out = self.salida(k)
        return ph == 1 or (ph == 2 and not k.y1), out, out


class FuncGI(Funcion):
    """Relé de enclavamiento: cada cierre de S (flanco de subida) cambia la salida."""
    nombre, descr = "I", "Relé de enclavamiento"

    def salida(self, k):
        st = k.st
        if not k.en:
            st["on"], st["borde"] = False, False
            return False
        if k.y1 and not st.get("prev") and not st.get("borde"):      # flanco de subida (una sola vez)
            st["on"], st["borde"] = not st.get("on", False), True
        return bool(st.get("on", False))

    def paso(self, k, dt):
        k.el = 0.0
        if not k.y1:
            k.st["borde"] = False
        k.st["prev"] = k.y1

    def leds(self, k):
        out = self.salida(k)
        return False, out, out


class FuncGJ(_SinS, Funcion):
    """Generador de impulsos: un solo impulso de 0,5 s pasado el tiempo ajustado desde la alimentación."""
    nombre, descr = "J", "Generador de impulsos (0,5 s)"

    def salida(self, k):
        return k.en and k.d <= k.el < k.d + PULSO_J

    def paso(self, k, dt):
        if not k.en:
            k.el = 0.0
            return
        nuevo = k.el + dt
        if k.el < k.d <= nuevo:              # con pasos grandes (simulación rápida) el impulso se vería siempre
            nuevo = k.d
        elif k.el < k.d + PULSO_J <= nuevo and k.el >= k.d:
            nuevo = k.d + PULSO_J
        k.el = nuevo

    def leds(self, k):
        out = self.salida(k)
        return k.en and k.el < k.d, out, out

    def tiempo(self, k, el):
        return min(el, k.d), k.d


# Orden del selector «Function» (A a J); `func` guarda la posición
FUNCIONES = [FuncGA(), FuncGB(), FuncGC(), FuncGD(), FuncGE(), FuncGF(), FuncGG(), FuncGH(), FuncGI(), FuncGJ()]
FUNCS = [(f.nombre, f.descr) for f in FUNCIONES]


# ------------------------------------------------------------------ 3. el dispositivo
@registrar(TYPE)
class GRT8(Dispositivo):
    """El GRT8-M1 ante el simulador: lo de cada función lo hace la función elegida (salvo ON/OFF)."""
    ventana = "devices.grt8_win:GRT8Window"                      # frontal que se abre con doble clic al simular

    @staticmethod
    def _k(sim, c, en, entradas):
        f = FUNCIONES[func_of(c)]
        k = ct_mfs._K(sim, c, en, entradas, d=delay_of(c), inst=False)
        if not getattr(f, "usa_y1", True):
            k.y1 = False
        return k, f

    def entradas(self, c, nets, uf, fase=None):
        """(S cerrada, False): S tiene potencial y es distinto del de A1 o del de A2 (terminales: A1 A2 S). Así
        vale tanto un contacto que lleve a S el neutro (tensión S-A1) como uno que la una a la fase de A1 (tensión
        S-A2)."""
        if fase is None:
            return False, False
        fs, f1, f2 = fase(nets[2]), fase(nets[0]), fase(nets[1])
        if fs is None:
            return False, False
        return (f1 is not None and fs != f1) or (f2 is not None and fs != f2), False

    def salida(self, sim, c, en):
        r = forced(c)
        if r:
            return en and r == "ON"
        k, f = self._k(sim, c, en, sim._dev_in.get(c["id"]))
        return bool(f.salida(k))

    def etapa(self, sim, c, en):
        r = self.salida(sim, c, en)
        return r, r

    def contacto(self, sim, c, contacto):
        """Un solo relé: lo siguen todos los contactos con su etiqueta."""
        s = sim.dev_etapa.get(c["id"]) or (False, False)
        return bool(s[0])

    def acompanantes(self, c):
        return [("CONT_CO", 220, 0, ["15", "16", "18"])]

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
        d = delay_of(c)
        if not live:
            return ct_mfs.fmt_time(d)
        en = bool(live.last.energized.get(c["id"]))
        k, f = self._k(live, c, en, live.last.dev_in.get(c["id"]))
        el, total = f.tiempo(k, k.el)
        return f"{min(el, total):.1f}/{total:g} s"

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
    k, f = GRT8._k(live, c, en, live.last.dev_in.get(c["id"]))
    counting, rel, _ = f.leds(k)
    return en, bool(counting), bool(rel)
