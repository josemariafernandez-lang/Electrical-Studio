"""Temporizador multifunción Schneider (Zelio Time) RE7ML11BU: ajustes, funciones y simulación.

Reutiliza el marco de ct_mfs.py (las funciones son las mismas clases `Funcion`); aquí solo está lo propio
del RE7ML11BU, según su hoja de características (W9 1549891 01 11 A02):
  * terminales A1, B1, B2 (alimentación, cada una contra A2: está alimentado si hay tensión por cualquiera de
    ellas), A2, X1 (parada parcial), Y1 (mando), Z1/Z2 (potenciómetro externo,
    que aquí no se simula; Z2 es el común de X1 e Y1) y un único contacto conmutado 15-16-18 (R1);
  * diez rangos de temporización (selector) y ajuste fino en % del máximo del rango (5 % a 100 %):
    retardo = porcentaje x máximo del rango (ejemplo del fabricante: 30 % x 10 s = 3 s);
  * seis funciones (selector «Function», en el orden de la hoja):
      A  retardo a la conexión: al alimentar empieza a contar y al acabar conmutan los contactos. Si al
         alimentar ya está unido Y1 con Z2 no empieza hasta que se suelte.
      H  pulso a la conexión: al alimentar conmutan al instante y vuelven a reposo al acabar el tiempo
         (o antes, si se quita la alimentación). Y1 no interviene.
      D  intermitencia con inicio en reposo (pausa t, conmutado t, y así sucesivamente).
      Di intermitencia con inicio en conmutado (conmutado t, reposo t, ...).
      C  retardo a la desconexión con mando: con A1-A2 alimentado, al unir Y1 con Z2 conmutan; al soltarlo
         siguen conmutados el tiempo ajustado.
      W  pulso a la desconexión con mando: al soltarse Y1-Z2 (antes unido) conmutan durante el tiempo
         ajustado y vuelven a reposo.
  * parada parcial: mientras X1 esté unido con Z2 la cuenta queda en pausa (el tiempo transcurrido se
    conserva) y continúa al soltarlo; vale para las seis funciones.
Todo contacto de la biblioteca con la misma etiqueta sigue a R1. Al colocarlo se añade a su derecha un
contacto conmutado 15-16-18 con su etiqueta.
Ajustes guardados en el componente: `range` (selector de rango), `pot` (ajuste fino, 0..1 = 5..100 %) y
`func` (función).
"""
from . import ct_mfs
from .ct_mfs import Funcion, FuncA, FuncB, FuncCA, FuncCB
from dispositivos import Dispositivo, registrar

TYPE = "RE7ML11BU"

# Selector de rango: (texto, máximo del rango en segundos). El mínimo es el 5 % del máximo.
RANGES = [("1 s", 1.0), ("3 s", 3.0), ("10 s", 10.0), ("30 s", 30.0), ("100 s", 100.0),
          ("300 s", 300.0), ("30 min", 1800.0), ("300 min", 18000.0), ("30 h", 108000.0),
          ("300 h", 1080000.0)]
PCT_MIN, PCT_MAX = 5, 100            # ajuste fino, en % del máximo del rango
DEFAULT_RANGE = 7                    # 300 min
DEFAULT_PCT = 20                     # 20 % x 300 min = 1 h
DEFAULT_POT = (DEFAULT_PCT - PCT_MIN) / (PCT_MAX - PCT_MIN)
DEFAULT_FUNC = 2                     # D: intermitencia (1 h en reposo, 1 h conmutado...)


# ------------------------------------------------------------------ 1. ajustes
def func_of(c):
    """Posición del selector «Function» (índice en FUNCIONES)."""
    try:
        return max(0, min(len(FUNCIONES) - 1, int(c.get("func", DEFAULT_FUNC))))
    except (TypeError, ValueError):
        return DEFAULT_FUNC


def settings(c):
    """(posición del selector de rango, porcentaje del ajuste fino: entero de 5 a 100)."""
    try:
        r = max(0, min(len(RANGES) - 1, int(c.get("range", DEFAULT_RANGE))))
        pot = max(0.0, min(1.0, float(c.get("pot", DEFAULT_POT))))
    except (TypeError, ValueError):
        r, pot = DEFAULT_RANGE, DEFAULT_POT
    return r, int(round(PCT_MIN + pot * (PCT_MAX - PCT_MIN)))


def pot_for(pct):
    """Posición del ajuste fino (0..1) que corresponde al porcentaje `pct` (se limita a 5..100)."""
    pct = max(PCT_MIN, min(PCT_MAX, pct))
    return (pct - PCT_MIN) / (PCT_MAX - PCT_MIN)


def delay_of(c):
    """Retardo ajustado, en segundos."""
    r, pct = settings(c)
    return RANGES[r][1] * pct / 100.0


# ------------------------------------------------------------------ 2. funciones
class _SinY1:
    """Funciones en las que Y1-Z2 no interviene (la hoja no lo usa): el dispositivo lo da por no unido."""
    usa_y1 = False


class FuncH(_SinY1, FuncCA):
    nombre, descr = "H", "Pulso a la conexión"


class _Intermitente(_SinY1, Funcion):
    """Conmuta los contactos y los suelta, cada uno el tiempo ajustado, mientras haya alimentación.
    X1-Z2 unido pausa la cuenta."""
    inicio_on = True

    def _fase(self, d, el):
        """(¿conmutados?, tiempo de la fase en curso, duración de la fase)."""
        cyc = el % (2 * d) if d > 0 else 0.0
        primera = cyc < d
        return (primera if self.inicio_on else not primera), (cyc if primera else cyc - d), d

    def salida(self, k):
        return k.en and self._fase(k.d, k.el)[0]

    def paso(self, k, dt):
        if not k.en:
            k.el = 0.0
        elif not k.x1:
            k.el = k.el + dt

    def leds(self, k):
        out = self.salida(k)
        return k.en and not k.x1, out, out

    def tiempo(self, k, el):
        _, fase, total = self._fase(k.d, el)
        return fase, total


class FuncD(_Intermitente):
    nombre, descr = "D", "Intermitencia, inicio en reposo"
    inicio_on = False

    def pictograma(self, d):
        ct_mfs._pict_pulso(d, uno=False, solid=True)


class FuncDi(_Intermitente):
    nombre, descr = "Di", "Intermitencia, inicio en conmutado"

    def pictograma(self, d):
        ct_mfs._pict_pulso(d, uno=False, solid=False)


class FuncC(FuncB):
    nombre, descr = "C", "Retardo a la desconexión"


class FuncW(FuncCB):
    nombre, descr = "W", "Pulso a la desconexión"


# Orden del selector «Function» (el de los dibujos de la hoja); `func` guarda la posición
FUNCIONES = [FuncA(), FuncH(), FuncD(), FuncDi(), FuncC(), FuncW()]
FUNCS = [(f.nombre, f.descr) for f in FUNCIONES]


# ------------------------------------------------------------------ 3. el dispositivo
@registrar(TYPE)
class RE7ML(Dispositivo):
    """El RE7ML11BU ante el simulador: lo de cada función lo hace la función elegida."""
    ventana = "devices.re7ml_win:RE7MLWindow"                    # frontal que se abre con doble clic al simular

    @staticmethod
    def _k(sim, c, en, entradas):
        f = FUNCIONES[func_of(c)]
        k = ct_mfs._K(sim, c, en, entradas, d=delay_of(c), inst=False)
        if not getattr(f, "usa_y1", True):
            k.y1 = False
        return k, f

    def alimentacion(self, c, nets, fase):
        """Alimentado si hay tensión entre A2 y cualquiera de A1, B1 o B2."""
        f2 = fase(nets[1])
        return f2 is not None and any(f is not None and f != f2 for f in (fase(nets[0]), fase(nets[2]), fase(nets[3])))

    def entradas(self, c, nets, uf, fase=None):
        z2 = uf.find(nets[7])                            # terminales: A1 A2 B1 B2 X1 Y1 Z1 Z2
        return uf.find(nets[5]) == z2, uf.find(nets[4]) == z2     # (Y1-Z2, X1-Z2)

    def salida(self, sim, c, en):
        k, f = self._k(sim, c, en, sim._dev_in.get(c["id"]))
        return bool(f.salida(k))

    def etapa(self, sim, c, en):
        k, f = self._k(sim, c, en, sim._dev_in.get(c["id"]))
        return f.etapa(k)

    def contacto(self, sim, c, contacto):
        """Un solo relé (R1): lo siguen todos los contactos con su etiqueta, lleven el número que lleven."""
        s = sim.dev_etapa.get(c["id"]) or (False, False)
        return bool(s[0])

    def acompanantes(self, c):
        return [("CONT_CO", 320, 0, ["15", "16", "18"])]

    def paso(self, sim, c, en, dt):
        k, f = self._k(sim, c, en, sim.last.dev_in.get(c["id"]))
        f.paso(k, dt)

    def texto(self, c, live=None):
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
        en, counting, r1 = leds(c, live)
        return [("U/T", en, counting), ("R1", r1, False)]


def leds(c, live):
    """Estado de los indicadores: (alimentado, contando, R1)."""
    en = bool(live.last.energized.get(c["id"]))
    k, f = RE7ML._k(live, c, en, live.last.dev_in.get(c["id"]))
    counting, r1, _ = f.leds(k)
    return en, bool(counting), bool(r1)
