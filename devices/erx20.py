"""Relé temporizador multifunción SAMWHA ERX-20: diez funciones, tiempo máximo (tm) y multiplicador (Xn).

Según su hoja de características (SAMWHA ERX-20). Terminales A1-A2 (alimentación 12-260 V CA/CC), T (entrada de
control, que la hoja llama también S/T) y un contacto conmutado 1-2-3 (2 común, 1 en reposo, 3 al activarse). T se
lee como la S del GRT8-M1: está cerrada cuando tiene un potencial distinto del de A1 o del de A2.
Ajustes, en el frontal (tres selectores de diez posiciones):
  * «tm» (a..k): tiempo máximo 1 s, 5 s, 10 s, 30 s, 60 s, 10 min, 30 min, 60 min, 10 h, 30 h.
  * «Xn»: multiplicador 0,1 a 1,0 (de 0,1 en 0,1). Retardo t = tm x Xn (p. ej. 30 min x 0,5 = 15 min).
  * «Fn»: función 1 a 10:
      1 retardo a la conexión: al alimentar cuenta t y conmuta el contacto.
      2 retardo a la desconexión: conmuta al alimentar y vuelve a reposo pasado t.
      3 retardo a la conexión con control: al cerrar T cuenta t y conmuta; sigue mientras T esté cerrada. Si T
        se abre antes de acabar, la cuenta se borra.
      4 retardo a la desconexión con control: al cerrar T conmuta; al abrirla sigue t más. Si T se cierra otra
        vez durante la cuenta, se borra y sigue conmutado.
      5 un disparo, flanco de subida de T: conmuta t; durante la cuenta T se ignora.
      6 un disparo, flanco de bajada de T: conmuta t; durante la cuenta T se ignora.
      7 retardo a la conexión y a la desconexión con control: al cerrar T cuenta t y conmuta; al abrirla sigue
        conmutado t. Si T se abre durante la cuenta de conexión, se borra.
      8 salida por impulso con control: cada cambio de T (al cerrarse o al abrirse) da un impulso de t;
        durante el impulso T se ignora.
      9 intermitente equilibrado (t = ton = toff): empieza conmutado al alimentar.
      10 intermitente equilibrado con control: igual, pero solo mientras T esté cerrada.
    Todas las funciones empiezan de nuevo al quitar la alimentación (o, en las que usan T, al abrir T).
Indicadores del frontal: ON (alimentado), relé, S (T cerrada) y M (estado: encendido, parpadea mientras cuenta).
Ajustes guardados en el componente: `fn` (0..9), `tm` (0..9) y `xn` (0..9 = x0,1 .. x1,0).
"""
from . import ct_mfs
from . import grt8
from .ct_mfs import Funcion
from dispositivos import registrar

TYPE = "ERX20"

# Selector «tm»: (letra del dial, texto, segundos)
TM = [("a", "1s", 1.0), ("b", "5s", 5.0), ("c", "10s", 10.0), ("d", "30s", 30.0), ("e", "60s", 60.0),
      ("f", "10min", 600.0), ("g", "30min", 1800.0), ("h", "60min", 3600.0), ("i", "10h", 36000.0),
      ("k", "30h", 108000.0)]
DEFAULTS = dict(fn=7, tm=7, xn=9)                    # función 8, tm 60 min, Xn 1,0: retardo de 1 hora


def _num(c, key, hi=9):
    try:
        return max(0, min(hi, int(c.get(key, DEFAULTS[key]))))
    except (TypeError, ValueError):
        return DEFAULTS[key]


def func_of(c):
    """Función elegida: 0..9 (funciones 1 a 10)."""
    return _num(c, "fn")


def tm_of(c):
    """Posición del selector «tm» (0..9)."""
    return _num(c, "tm")


def xn_of(c):
    """Posición del selector «Xn» (0..9: 0,1 a 1,0)."""
    return _num(c, "xn")


def mult_of(c):
    return (xn_of(c) + 1) / 10.0


def delay_of(c):
    """Retardo ajustado, en segundos: tm x Xn."""
    return TM[tm_of(c)][2] * mult_of(c)


def forced(c):
    """El ERX-20 no tiene posiciones fijas ON/OFF."""
    return None


# ------------------------------------------------------------------ funciones
class _E(Funcion):
    """Base de las funciones: detecta los flancos de T una sola vez y deja el resto a las subclases."""
    usa_y1 = True

    def evento(self, k, subida, bajada):
        pass

    def avanza(self, k, dt):
        pass

    def salida_act(self, k):
        return False

    def contando(self, k):
        return False

    def _react(self, k):
        if not k.en:
            k.st.clear()
            k.el = 0.0
            return
        previo = k.st.get("prev", False)
        k.st["prev"] = k.y1
        self.evento(k, k.y1 and not previo, previo and not k.y1)

    def salida(self, k):
        self._react(k)
        return k.en and bool(self.salida_act(k))

    def paso(self, k, dt):
        self._react(k)
        if k.en:
            self.avanza(k, dt)
        else:
            k.el = 0.0

    def leds(self, k):
        out = bool(k.en and self.salida_act(k))
        return bool(k.en and self.contando(k)), out, out

    def tiempo(self, k, el):
        return min(el, k.d), k.d


class _SinT:
    usa_y1 = False


class F1(_SinT, _E):
    nombre, descr = "1", "Retardo a la conexión"

    def salida_act(self, k):
        return k.el >= k.d

    def avanza(self, k, dt):
        k.el = min(k.el + dt, k.d)

    def contando(self, k):
        return k.el < k.d


class F2(_SinT, _E):
    nombre, descr = "2", "Retardo a la desconexión"

    def salida_act(self, k):
        return k.el < k.d

    def avanza(self, k, dt):
        k.el = min(k.el + dt, k.d)

    def contando(self, k):
        return k.el < k.d


class F3(_E):
    nombre, descr = "3", "Retardo a la conexión con control"

    def evento(self, k, subida, bajada):
        if subida or bajada:
            k.el = 0.0

    def salida_act(self, k):
        return k.y1 and k.el >= k.d

    def avanza(self, k, dt):
        if k.y1:
            k.el = min(k.el + dt, k.d)

    def contando(self, k):
        return k.y1 and k.el < k.d


class F4(_E):
    nombre, descr = "4", "Retardo a la desconexión con control"

    def evento(self, k, subida, bajada):
        if subida:
            k.st["on"], k.el = True, 0.0
        elif bajada and k.st.get("on"):
            k.el = 0.0

    def salida_act(self, k):
        return k.st.get("on", False)

    def avanza(self, k, dt):
        if k.st.get("on") and not k.y1:
            k.el += dt
            if k.el >= k.d:
                k.st["on"], k.el = False, 0.0

    def contando(self, k):
        return k.st.get("on", False) and not k.y1


class _Disparo(_E):
    """Impulso de t que arrancan los flancos de T indicados por `dispara`; durante el impulso T se ignora."""

    def dispara(self, subida, bajada):
        raise NotImplementedError

    def evento(self, k, subida, bajada):
        if self.dispara(subida, bajada) and not k.st.get("imp"):
            k.st["imp"], k.el = True, 0.0

    def salida_act(self, k):
        return k.st.get("imp", False)

    def avanza(self, k, dt):
        if k.st.get("imp"):
            k.el += dt
            if k.el >= k.d:
                k.st["imp"], k.el = False, 0.0

    def contando(self, k):
        return k.st.get("imp", False)


class F5(_Disparo):
    nombre, descr = "5", "Un disparo, flanco de subida"

    def dispara(self, subida, bajada):
        return subida


class F6(_Disparo):
    nombre, descr = "6", "Un disparo, flanco de bajada"

    def dispara(self, subida, bajada):
        return bajada


class F8(_Disparo):
    nombre, descr = "8", "Pulso"

    def dispara(self, subida, bajada):
        return subida or bajada


class F7(_E):
    """Fases: 0 reposo, 1 contando para conmutar (T cerrada), 2 conmutado (con T abierta cuenta t para soltar)."""
    nombre, descr = "7", "Retardo a la conexión-desconexión"

    def evento(self, k, subida, bajada):
        ph = k.st.get("ph", 0)
        if subida:
            if ph == 0:
                k.st["ph"] = 1
            k.el = 0.0
        elif bajada:
            if ph == 1:
                k.st["ph"] = 0
            k.el = 0.0

    def salida_act(self, k):
        return k.st.get("ph", 0) == 2

    def avanza(self, k, dt):
        ph = k.st.get("ph", 0)
        if ph == 1:
            k.el += dt
            if k.el >= k.d:
                k.st["ph"], k.el = 2, 0.0
        elif ph == 2 and not k.y1:
            k.el += dt
            if k.el >= k.d:
                k.st["ph"], k.el = 0, 0.0

    def contando(self, k):
        ph = k.st.get("ph", 0)
        return ph == 1 or (ph == 2 and not k.y1)


class _Intermitente(_E):
    """Conmutado t y en reposo t, empezando conmutado. Si `control`, solo mientras T esté cerrada."""
    control = False

    def _activo(self, k):
        return k.y1 if self.control else True

    def evento(self, k, subida, bajada):
        if self.control and (subida or bajada):
            k.el = 0.0

    def salida_act(self, k):
        return self._activo(k) and (k.d <= 0 or (k.el % (2 * k.d)) < k.d)

    def avanza(self, k, dt):
        if self._activo(k) and k.d > 0:
            k.el = (k.el + dt) % (2 * k.d)
        else:
            k.el = 0.0

    def contando(self, k):
        return self._activo(k)

    def tiempo(self, k, el):
        return (el % k.d if k.d > 0 else 0.0), k.d


class F9(_SinT, _Intermitente):
    nombre, descr = "9", "Intermitencia"


class F10(_Intermitente):
    nombre, descr = "10", "Intermitencia con control"
    control = True


FUNCIONES = [F1(), F2(), F3(), F4(), F5(), F6(), F7(), F8(), F9(), F10()]
FUNCS = [(f.nombre, f.descr) for f in FUNCIONES]


# ------------------------------------------------------------------ el dispositivo
@registrar(TYPE)
class ERX20(grt8.GRT8):
    """El ERX-20 ante el simulador. Comparte con el GRT8-M1 la lectura de T (tercer terminal) y el contacto."""
    ventana = "devices.erx20_win:ERX20Window"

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
    k, f = ERX20._k(live, c, en, live.last.dev_in.get(c["id"]))
    counting, rel, _ = f.leds(k)
    return en, bool(counting), bool(rel)


def senal_t(c, live):
    """¿Está cerrada la entrada T? (indicador S del frontal; solo con el aparato alimentado)."""
    en = bool(live.last.energized.get(c["id"]))
    entradas = live.last.dev_in.get(c["id"])
    return bool(en and entradas and entradas[0])
