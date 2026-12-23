"""Temporizador ABB CT-MFS.21S: ajustes, funciones y comportamiento en la simulación.

Todo lo que hace el aparato está en este fichero (sim.py solo lo llama a través de dispositivos.py):
  1. ajustes: rango de tiempo y potenciómetro -> retardo (`settings`, `delay_of`...);
  2. una clase por función del selector «Function» (A, B, AB...), con su salida, su avance en el
     tiempo y sus indicadores; para añadir o cambiar una función se toca solo su clase y la lista
     FUNCIONES;
  3. el dispositivo (`CTMFS`), que reparte el trabajo entre el simulador y la función elegida.
Entradas de control (contactos sin tensión): Y1-Z2 e X1-Z2, que cada función usa a su manera.

Funciones implementadas (selector «Function»):
  A  retardo a la conexión: al alimentar A1-A2 empieza a contar y al acabar conmutan los contactos.
     Si al alimentar ya está unido Y1 con Z2, no empieza a contar hasta que se suelte (volver a unirlo
     después no tiene efecto). Mientras X1 esté unido con Z2 la cuenta queda en pausa.
  B  retardo a la desconexión con tensión auxiliar: con A1-A2 alimentado, al unirse Y1 con Z2 conmutan
     los contactos; al soltarse siguen conmutados durante el tiempo ajustado. Si durante la cuenta se
     une X1 con Z2, la cuenta se pausa (y continúa al soltarse); si vuelve a unirse Y1-Z2, se reinicia.
  AB retardo a la conexión y a la desconexión (simétrico): con A1-A2 alimentado, al unirse Y1 con Z2
     cuenta el tiempo ajustado y conmutan los contactos; al soltarse vuelve a contar el mismo tiempo y
     los contactos regresan a reposo. Unir X1 con Z2 pausa la cuenta en cualquiera de los dos sentidos.
  ON/OFF  no temporiza: los contactos cambian en cuanto se alimenta A1-A2 y vuelven al quitarla.
  CA pulso a la conexión: al alimentar A1-A2 los contactos conmutan al instante y vuelven a reposo
     al acabar el tiempo ajustado; si se quita la alimentación antes, vuelven a reposo y la cuenta
     se reinicia. Como en A: si al alimentar ya está unido Y1 con Z2 no arranca hasta que se suelte,
     y mientras X1 esté unido con Z2 la cuenta queda en pausa.
  CB pulso a la desconexión: con A1-A2 alimentado los contactos están en reposo; al soltarse Y1-Z2
     (estando antes unido) conmutan durante el tiempo ajustado y luego vuelven a reposo. Unir X1 con Z2
     pausa la cuenta. Si se quita la alimentación se reinicia.
  DA intermitencia con inicio en ON: al alimentar A1-A2 los contactos conmutan y permanecen así el tiempo
     ajustado, luego vuelven a reposo el mismo tiempo, y así sucesivamente hasta quitar la alimentación.
     X1-Z2 no hace nada. Y1-Z2 unido pausa la intermitencia, y al soltarlo la cuenta se reinicia
     (empezando otra vez en ON).
  DB intermitencia con inicio en OFF: igual que DA, pero al alimentar los contactos siguen en reposo
     el tiempo ajustado y solo entonces conmutan (otro tanto), y así sucesivamente.
  H  pulso inicial: con A1-A2 alimentado, al unirse Y1 con Z2 (flanco) los contactos conmutan y vuelven
     a reposo pasado el tiempo ajustado. Durante la cuenta, Y1-Z2 no tiene efecto (ni detiene ni
     reinicia); solo quitar la alimentación la reinicia. X1-Z2 no influye.
  FC arranque estrella-triángulo por impulso: X1-Z2 e Y1-Z2 no intervienen. Al alimentar A1-A2 los
     contactos «1» (15-16-18) conmutan y empieza la cuenta; al acabar, los «1» vuelven a reposo y 1 s
     después conmutan los contactos «2» (25-26-28), que siguen así hasta quitar la alimentación.
     Un contacto es «2» si el primer número de sus terminales empieza por 2; cualquier otro (1x, o los
     que traen por omisión 11/12/14, 55/56/58...) se trata como «1».
Salidas: el aparato tiene dos relés, R1 y R2. Todo contacto de la biblioteca con su misma etiqueta
(del tipo que sea: normal, temporizado, de potencia) sigue a R1, salvo los que empiezan por 2 (25-26-28),
que siguen a R2. El dial «Inst. Del.» elige cómo actúa R2: «D» (temporizado) lo hace igual que R1 e «I»
(instantáneo) sigue a la alimentación A1-A2. No afecta a ON/OFF ni a FC. En ON/OFF con el rango «300 h»
no se mueve ningún relé. Al colocar el dispositivo en el esquema se añaden a su derecha dos contactos conmutados
(15-16-18 y 25-26-28) con su etiqueta (`acompanantes`).
Los ajustes se guardan en el componente: `range` (posición del selector «T Range»), `pot` (posición del
potenciómetro «Time», de 0 a 1), `func` (función) e `inst` (1 = «I», 0 = «D»).
"""

from dispositivos import Dispositivo, registrar

TYPE = "CT_MFS21S"

# Selector «T Range»: (texto, escala, segundos que vale cada unidad de la escala «Time»)
RANGES = [("1 s", "w", 0.1), ("3 s", "y", 0.1), ("10 s", "w", 1.0), ("30 s", "y", 1.0),
          ("100 s", "w", 10.0), ("300 s", "y", 10.0), ("10 min", "w", 60.0), ("30 min", "y", 60.0),
          ("300 min", "y", 600.0), ("30 h", "y", 3600.0), ("300 h", "y", 36000.0)]
# Escala «Time»: blanca para los rangos blancos y amarilla para los amarillos
SCALES = {"w": (0.5, 10.0), "y": (1.5, 30.0)}
DEFAULT_RANGE = 8                   # 300 min (escala amarilla)
DEFAULT_POT = 4.5 / 28.5            # 6 en la escala amarilla: 6 x 10 min = 1 h
DEFAULT_FUNC = 3                    # ON/OFF
RANGE_300H = 10                     # en ON/OFF, con este rango el aparato no mueve ningún relé
STAR_DELTA_PAUSE = 1.0              # pausa entre el contacto 1 y el contacto 2 en la función FC (s)


# ------------------------------------------------------------------ 1. ajustes
def func_of(c):
    """Posición del selector «Function» (índice en FUNCIONES; 0 = A, a la conexión)."""
    try:
        return max(0, min(len(FUNCIONES) - 1, int(c.get("func", DEFAULT_FUNC))))
    except (TypeError, ValueError):
        return 0


def inst_of(c):
    """Posición del dial «Inst. Del.»: True = «I» (R2 instantáneo), False = «D» (R2 temporizado)."""
    return bool(c.get("inst", True))


def settings(c):
    """(posición de «T Range», posición del potenciómetro 0..1)."""
    r = max(0, min(len(RANGES) - 1, int(c.get("range", DEFAULT_RANGE))))
    pot = max(0.0, min(1.0, float(c.get("pot", DEFAULT_POT))))
    lo, hi = SCALES[RANGES[r][1]]
    pot = (round((lo + pot * (hi - lo)) * 10) / 10 - lo) / (hi - lo)     # el dial avanza de 0,1 en 0,1
    return r, min(1.0, max(0.0, pot))


def pot_for(c, valor):
    """Posición del potenciómetro (0..1) que da la lectura `valor` en la escala de «Time» del rango actual."""
    lo, hi = SCALES[RANGES[settings(c)[0]][1]]
    return max(0.0, min(1.0, (valor - lo) / (hi - lo)))


def scale_value(c):
    """Lectura de la escala «Time» (blanca o amarilla según el rango)."""
    r, pot = settings(c)
    lo, hi = SCALES[RANGES[r][1]]
    return lo + pot * (hi - lo)


def delay_of(c):
    """Retardo ajustado, en segundos."""
    r = settings(c)[0]
    return scale_value(c) * RANGES[r][2]


def fmt_time(seconds):
    """Texto de un tiempo con la unidad más cómoda."""
    if seconds < 60:
        return f"{seconds:.2f}".rstrip("0").rstrip(".") + " s"
    if seconds < 3600:
        return f"{seconds / 60:.2f}".rstrip("0").rstrip(".") + " min"
    return f"{seconds / 3600:.2f}".rstrip("0").rstrip(".") + " h"


def contact_group(contact):
    """Relé que sigue un contacto: 2 (R2) si su primer terminal empieza por 2, si no 1 (R1)."""
    from model import term_names
    names = term_names(contact)
    return 2 if names and str(names[0]).strip().startswith("2") else 1


def stages(c, el, en):
    """Función FC: (contactos 1 conmutados, contactos 2 conmutados)."""
    d = delay_of(c)
    return en and el < d, en and el >= d + STAR_DELTA_PAUSE


def flash_phase(c, el):
    """Funciones DA/DB: (¿contactos conmutados?, tiempo transcurrido en la fase actual, duración de la fase)."""
    d = delay_of(c)
    cyc = el % (2 * d) if d > 0 else 0.0
    first = cyc < d                                      # primera mitad del ciclo
    on = first if func_of(c) == 6 else not first         # DA empieza en ON, DB en OFF
    return on, (cyc if first else cyc - d), d


# ------------------------------------------------------------------ 2. funciones
class _K:
    """Lo que ve una función en un instante: alimentación, entradas de control, estado y tiempo."""

    def __init__(self, sim, c, en, entradas, d=None, inst=None):
        """`d` e `inst` solo los pasan otros aparatos que reutilizan estas funciones (re7ml.py)."""
        self.sim, self.c, self.cid = sim, c, c["id"]
        self.en = bool(en)                               # A1-A2 alimentado
        self.y1, self.x1 = entradas if entradas else (False, False)   # Y1-Z2 y X1-Z2 unidos
        self.st = sim.dev_state.setdefault(self.cid, {})   # estado propio (se pierde al reiniciar)
        self.d = delay_of(c) if d is None else d         # retardo ajustado
        self.inst = inst_of(c) if inst is None else inst   # dial «Inst. Del.» en «I»

    @property
    def el(self):
        """Tiempo contado (es el que se ve en el esquema y en el panel)."""
        return self.sim.timer_el.get(self.cid, 0.0)

    @el.setter
    def el(self, v):
        self.sim.timer_el[self.cid] = v

    def cuenta(self, dt, hasta, al_acabar):
        """Suma dt al tiempo y, al llegar a `hasta`, lo pone a cero y llama a `al_acabar()`."""
        self.el = self.el + dt
        if self.el >= hasta:
            self.el = 0.0
            al_acabar()


class Funcion:
    """Una función del selector «Function». Las subclases redefinen lo que necesiten."""
    nombre, descr = "", ""

    def salida(self, k):
        return k.en

    def paso(self, k, dt):
        k.el = 0.0

    afecta_inst = True                                   # ¿el dial «Inst. Del.» actúa sobre R2?

    def instantaneo(self, k):
        """R2 con el dial en «I»: por omisión, la alimentación."""
        return k.en

    def leds(self, k):
        """(contando, R1, R2): U/T parpadea mientras `contando`; R1 y R2 siguen a la salida."""
        return False, k.en, k.en

    def etapa(self, k):
        """(R1, R2): estado de los dos relés. Es la instantánea que leen los contactos."""
        r1 = bool(self.salida(k))
        return r1, bool(self.instantaneo(k)) if k.inst and self.afecta_inst else r1

    def contacto(self, k, contacto):
        """¿Está accionado este contacto? Los que empiezan por 2 siguen a R2 y los demás a R1."""
        s = k.sim.dev_etapa.get(k.cid) or (False, False)
        return bool(s[contact_group(contacto) - 1])

    def tiempo(self, k, el):
        """(transcurrido, total) que se muestra en el esquema."""
        return el, k.d

    def pictograma(self, d):
        """Dibuja su pictograma en la ventanita «Function» del frontal. `d` es un lápiz (ver `_Dib` en
        ct_mfs_win.py) con las coordenadas del dibujo del aparato: x en unidades del SVG y dy hacia
        abajo desde el centro de la ventanita."""


def _arranque(k, dt):
    """Cuenta que arranca al alimentar (funciones A y CA): con Y1-Z2 unido al alimentar espera a que se
    suelte (unirlo después no tiene efecto) y X1-Z2 unido la pausa."""
    if not k.en:
        k.st["wait"], k.el = None, 0.0
        return
    wait = k.st.get("wait")
    if wait is None:
        wait = k.y1
    elif wait and not k.y1:
        wait = False
    k.st["wait"] = wait
    if not wait and not k.x1:
        k.el = k.el + dt


class FuncA(Funcion):
    nombre, descr = "A", "Retardo a la conexión"

    def salida(self, k):
        return k.en and k.el >= k.d

    def paso(self, k, dt):
        _arranque(k, dt)

    def leds(self, k):
        done = k.en and k.el >= k.d
        held = bool(k.st.get("wait")) or k.x1            # esperando a Y1-Z2 o en pausa por X1-Z2
        return k.en and not done and not held, done, done

    def pictograma(self, d):
        d.rect(3150, 4150, 420, aspa=True)               # caja con aspa


class FuncB(Funcion):
    nombre, descr = "B", "Retardo a la desconexión"

    def salida(self, k):
        if not k.en:
            k.st["armed"] = False
        elif k.y1:
            k.st["armed"] = True
        return k.en and (k.y1 or k.st.get("armed", False))

    def paso(self, k, dt):
        if not k.en:
            k.st["armed"], k.el = False, 0.0
        elif k.y1:                                       # Y1-Z2 unido: salida activa y cuenta a cero
            k.st["armed"], k.el = True, 0.0
        elif k.st.get("armed"):
            if not k.x1:                                 # X1-Z2 unido: la cuenta se pausa
                k.cuenta(dt, k.d, lambda: k.st.update(armed=False))
        else:
            k.el = 0.0

    def leds(self, k):
        armed = k.en and bool(k.st.get("armed"))
        out = k.en and (k.y1 or armed)
        return armed and not k.y1 and not k.x1, out, out

    def pictograma(self, d):
        d.rect(3150, 4150, 420, solid=True)              # caja negra


class FuncAB(Funcion):
    nombre, descr = "AB", "Retardo a la conexión y desconexión"

    def salida(self, k):
        return k.en and bool(k.st.get("out"))

    def paso(self, k, dt):
        out = bool(k.st.get("out"))
        if not k.en:
            k.st["out"], k.el = False, 0.0
        elif k.y1 != out:                                # Y1-Z2 no coincide con la salida: cuenta (salvo pausa)
            if not k.x1:
                k.cuenta(dt, k.d, lambda: k.st.update(out=k.y1))
        else:
            k.el = 0.0

    def leds(self, k):
        out = k.en and bool(k.st.get("out"))
        return k.en and k.y1 != out and not k.x1, out, out

    def pictograma(self, d):
        d.rect(3000, 3700, 380, aspa=True)               # aspa y negra juntas
        d.rect(3700, 4400, 380, solid=True)


class FuncOnOff(Funcion):
    nombre, descr = "ON/OFF", "Función ON/OFF"
    afecta_inst = False

    @staticmethod
    def _activo(k):
        """Con el rango «300 h» el aparato no mueve ningún relé."""
        return k.en and settings(k.c)[0] != RANGE_300H

    def salida(self, k):
        return self._activo(k)

    def leds(self, k):
        act = self._activo(k)
        return False, act, act

    def pictograma(self, d):
        d.rect(3150, 4150, 420)                          # caja vacía


def _pict_pulso(d, uno, solid):
    """Pictograma de los pulsos e intermitencias: «1» (si `uno`), un pulso y una caja con aspa o negra."""
    if uno:
        d.texto(3000, "1", 440)
    d.pulso(3120, 3240, 3480, 3600, 300)
    d.rect(3640, 4420, 380, solid=solid, aspa=not solid)


class FuncCA(Funcion):
    nombre, descr = "CA", "Pulso a la conexión"

    def _activo(self, k):
        wait = k.st.get("wait")                          # (con Y1-Z2 unido al alimentar, no arranca)
        return k.en and not (k.y1 if wait is None else wait) and k.el < k.d

    def salida(self, k):
        return self._activo(k)

    def paso(self, k, dt):
        _arranque(k, dt)

    def leds(self, k):
        out = self._activo(k)
        return out and not k.x1, out, out

    def pictograma(self, d):
        _pict_pulso(d, uno=True, solid=False)


class _Pulso(Funcion):
    """Pulso que dispara un flanco de Y1-Z2 (CB al soltarse, H al unirse)."""
    pausa_x1 = True                                      # ¿X1-Z2 pausa la cuenta?

    def flanco(self, k):
        raise NotImplementedError

    def salida(self, k):
        if not k.en:
            k.st["armed"] = False
        elif self.flanco(k) and not k.st.get("armed"):
            k.st["armed"], k.el = True, 0.0
        return k.en and k.st.get("armed", False)

    def paso(self, k, dt):
        if not k.en:
            k.st["armed"], k.el = False, 0.0
        elif k.st.get("armed"):
            if not (self.pausa_x1 and k.x1):
                k.cuenta(dt, k.d, lambda: k.st.update(armed=False))
        else:
            k.el = 0.0
        k.st["prev"] = k.y1

    def leds(self, k):
        out = k.en and bool(k.st.get("armed"))
        return out and not (self.pausa_x1 and k.x1), out, out


class FuncCB(_Pulso):
    nombre, descr = "CB", "Pulso a la desconexión"

    def pictograma(self, d):
        _pict_pulso(d, uno=True, solid=True)

    def flanco(self, k):                                 # Y1-Z2 se suelta
        return k.st.get("prev", False) and not k.y1


class FuncH(_Pulso):
    nombre, descr = "H", "Pulso inicial"
    pausa_x1 = False                                     # X1-Z2 no influye

    def pictograma(self, d):
        d.rect(2950, 4450, 440)                          # caja con «1» y un pulso dentro
        d.texto(3200, "1", 440)
        d.pulso(3420, 3560, 3800, 4000, 280)

    def flanco(self, k):                                 # Y1-Z2 se une
        return not k.st.get("prev", False) and k.y1


class _Intermitencia(Funcion):
    """Conmuta los contactos y los suelta, cada uno el tiempo ajustado. Y1-Z2 unido pausa y, al soltarlo,
    reinicia el ciclo."""

    def salida(self, k):
        if k.en and k.st.get("prev") and not k.y1:
            k.el = 0.0                                   # al soltar Y1-Z2 se reinicia la cuenta
        return k.en and flash_phase(k.c, k.el)[0]

    def paso(self, k, dt):
        if not k.en:
            k.el = 0.0
        else:
            el = 0.0 if k.st.get("prev") and not k.y1 else k.el
            k.el = el if k.y1 else el + dt               # Y1-Z2 unido: pausa
        k.st["prev"] = k.y1

    def leds(self, k):
        out = k.en and flash_phase(k.c, k.el)[0]
        return k.en and not k.y1, out, out

    def tiempo(self, k, el):
        _, fase, total = flash_phase(k.c, el)            # tiempo de la fase en curso
        return fase, total


class FuncDA(_Intermitencia):
    nombre, descr = "DA", "Intermitencia inicio en ON"

    def pictograma(self, d):
        _pict_pulso(d, uno=False, solid=False)


class FuncDB(_Intermitencia):
    nombre, descr = "DB", "Intermitencia inicio en OFF"

    def pictograma(self, d):
        _pict_pulso(d, uno=False, solid=True)


class FuncFC(Funcion):
    nombre, descr = "FC", "Arranque Estrella-Triángulo"

    def salida(self, k):
        return any(stages(k.c, k.el, k.en))              # activo en cualquiera de las dos etapas

    def paso(self, k, dt):
        k.el = k.el + dt if k.en else 0.0

    afecta_inst = False

    def etapa(self, k):
        return stages(k.c, k.el, k.en)                   # (contactos «1», contactos «2»)

    def leds(self, k):
        s1, s2 = k.sim.dev_etapa.get(k.cid) or (False, False)
        return bool(s1), bool(s1), bool(s2)

    def pictograma(self, d):
        d.triangulo([(2900, 380), (3140, -380), (3380, 380)])
        d.texto(3560, "1", 440)
        d.pulso(3730, 3860, 4160, 4300, 280)


# Orden del selector «Function» (la posición se guarda en el componente como `func`)
FUNCIONES = [FuncA(), FuncB(), FuncAB(), FuncOnOff(), FuncCA(), FuncCB(), FuncDA(), FuncDB(),
             FuncH(), FuncFC()]
FUNCS = [(f.nombre, f.descr) for f in FUNCIONES]        # (letra, título que se muestra en la ventana)


# ------------------------------------------------------------------ 3. el dispositivo
@registrar(TYPE)
class CTMFS(Dispositivo):
    """El CT-MFS.21S ante el simulador: lo de cada función lo hace la función elegida."""
    ventana = "devices.ct_mfs_win:CTMFSWindow"                   # frontal que se abre con doble clic al simular

    @staticmethod
    def _k(sim, c, en, entradas):
        return _K(sim, c, en, entradas), FUNCIONES[func_of(c)]

    def entradas(self, c, nets, uf, fase=None):
        z2 = uf.find(nets[5])                            # terminales: A1 A2 X1 Y1 Z1 Z2
        return uf.find(nets[3]) == z2, uf.find(nets[2]) == z2     # (Y1-Z2, X1-Z2)

    def salida(self, sim, c, en):
        k, f = self._k(sim, c, en, sim._dev_in.get(c["id"]))
        return bool(f.salida(k))

    def etapa(self, sim, c, en):
        k, f = self._k(sim, c, en, sim._dev_in.get(c["id"]))
        return f.etapa(k)

    def contacto(self, sim, c, contacto):
        k, f = self._k(sim, c, False, sim.last.dev_in.get(c["id"]))
        return f.contacto(k, contacto)

    def acompanantes(self, c):
        """Contactos que se colocan a su derecha: (tipo, dx, dy, nombres de terminales)."""
        return [("CONT_CO", 240, 0, ["15", "16", "18"]), ("CONT_CO", 440, 0, ["25", "26", "28"])]

    def paso(self, sim, c, en, dt):
        k, f = self._k(sim, c, en, sim.last.dev_in.get(c["id"]))
        f.paso(k, dt)

    def texto(self, c, live=None):
        d = delay_of(c)
        if not live:
            return fmt_time(d)
        en = bool(live.last.energized.get(c["id"]))
        k, f = self._k(live, c, en, live.last.dev_in.get(c["id"]))
        el, total = f.tiempo(k, k.el if en or func_of(c) not in (6, 7) else 0.0)
        return f"{min(el, total):.1f}/{total:g} s"

    def contando(self, live, c):
        return leds(c, live)[1]

    def indicadores(self, live, c):
        en, counting, r1, r2 = leds(c, live)
        return [("U/T", en, counting), ("R1", r1, False), ("R2", r2, False)]


def leds(c, live):
    """Estado de los indicadores: (alimentado, contando, R1, R2)."""
    en = bool(live.last.energized.get(c["id"]))
    k, f = CTMFS._k(live, c, en, live.last.dev_in.get(c["id"]))
    counting, r1, r2 = f.leds(k)
    if k.inst and f.afecta_inst:                         # R2 instantáneo
        r2 = f.instantaneo(k)
    return en, bool(counting), bool(r1), bool(r2)
