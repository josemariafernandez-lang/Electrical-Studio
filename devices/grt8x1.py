"""Temporizador digital GEYA GRT8-X1: ajustes, 20 funciones, menú de los botones y simulación.

Según su hoja de características (GEYA GRT8-X). Terminales A1-A2 (alimentación 12-240 V CA/CC), S (entrada de
control) y un contacto conmutado 15-16-18. S se considera «cerrada» como en el GRT8-M1 (potencial distinto del de
A1 o del de A2). Con el mando MD y la tecla ▲ se ajusta, como en el aparato:
  * pulsación corta de MD: «t.1» -> valor de T1 (▲ lo cambia, de 0 a 99) -> «t.2» -> valor de T2 (solo en las
    funciones con dos tiempos) -> estado de marcha. Las funciones 11, 19 y 20 no usan tiempos;
  * pulsación larga (3 s) de MD: «Fu» -> función (01 a 20) -> «b.1» base de T1 -> «b.2» base de T2 (si la
    función tiene dos tiempos) -> «tn» modo de la cuenta (U: progresiva, d: regresiva) -> «Fu». Otra pulsación
    larga sale y guarda. Sin tocar nada durante 60 s sale solo.
Bases de tiempo (▲ las recorre en este orden): S (1 s), n (1 min), H (1 h), d (1 día), 0.5 (0,1 s), 0.n (0,1 min),
0.H (0,1 h), 0.d (0,1 día). El retardo es valor x base (hasta 99 días).
Funciones (t1 y t2 en segundos; «S» = entrada S cerrada):
  01 retardo a la conexión (t1)            11 relé de enclavamiento (cada cierre de S cambia la salida)
  02 intervalo a la conexión (t1)          12 intermitencia con S, empezando en reposo (t1 reposo, t2 conmutado)
  03 intermitencia, empezando en reposo    13 intermitencia con S, empezando conmutado (t2 conmutado, t1 reposo)
     (t1 reposo, t2 conmutado)             14 generador de un impulso al cerrar S (t1 espera, t2 impulso)
  04 intermitencia, empezando conmutado    15 marcha-paro: un cierre de S conecta tras t1 y el siguiente
     (t2 conmutado, t1 reposo)                desconecta tras t2
  05 un impulso desde la conexión (t1      16 doble retardo a la desconexión: al cerrar S conmuta t1 y al abrir
     espera, t2 impulso)                      S conmuta t2
  06 retardo a la conexión con S (S cerrada 17 retardo a la conexión disparado por S (queda conectado)
     t1 conecta; al abrir S suelta)        18 retardo a la conexión con S, rearmable: cada cierre de S suelta y
  07 retardo a la desconexión con S (t1)      vuelve a contar t1
  08 impulso con S (flanco de subida, t1,  19 siempre conectado        20 siempre desconectado
     no redisparable)
  09 impulso al abrir S (t1, no redisparable)
  10 retardo a la conexión (t1) y a la desconexión (t2) siguiendo a S
Sin alimentación el display está apagado y los botones no actúan (el menú se cierra).
Al quitar la alimentación todo vuelve a reposo. Todo contacto de la biblioteca con la misma etiqueta sigue al relé.
Ajustes guardados en el componente: `func` (0..19), `t1` y `t2` (0..99), `b1` y `b2` (0..7: posición de la base) y
`modo` (0 progresiva, 1 regresiva; no se llama «tn» porque esa clave guarda los nombres de terminales).
"""
from . import ct_mfs
from . import grt8
from dispositivos import registrar

TYPE = "GRT8X1"

BASES = [1.0, 60.0, 3600.0, 86400.0, 0.1, 6.0, 360.0, 8640.0]               # segundos de cada base
BASE_TXT = ["S", "n", "H", "d", "0.5", "0.n", "0.H", "0.d"]                  # cómo las escribe el display
BASE_NOM = ["s", "min", "h", "días", "0,1 s", "0,1 min", "0,1 h", "0,1 días"]
N_FUNC = 20
DEFAULTS = dict(func=19, t1=5, t2=3, b1=0, b2=0, modo=0)       # función 20, T1 = 5 s, T2 = 3 s
DOS_TIEMPOS = {3, 4, 5, 10, 12, 13, 14, 15, 16}                              # funciones (1..20) con t1 y t2
SIN_TIEMPOS = {11, 19, 20}

FUNCS = [
    ("01", "Retardo a la conexión"), ("02", "Intervalo a la conexión"),
    ("03", "Intermitencia, inicio inactivo"), ("04", "Intermitencia, inicio activo"),
    ("05", "Generador de impulsos"), ("06", "Retardo a la conexión con S"),
    ("07", "Retardo a la desconexión con S"), ("08", "Impulso con S"), ("09", "Impulso al abrir S"),
    ("10", "Retardo conexión/desconexión con S"), ("11", "Relé de enclavamiento"),
    ("12", "Intermitencia con S, inicio inactivo"), ("13", "Intermitencia con S, inicio activo"),
    ("14", "Generador de impulsos con S"), ("15", "Marcha-paro"), ("16", "Doble retardo a la desconexión con S"),
    ("17", "Retardo a la conexión disparado por S"), ("18", "Retardo a la conexión con S rearmable"),
    ("19", "Siempre conectado"), ("20", "Siempre desconectado"),
]


# ------------------------------------------------------------------ 1. ajustes
def _num(c, key, lo, hi):
    try:
        return max(lo, min(hi, int(c.get(key, DEFAULTS[key]))))
    except (TypeError, ValueError):
        return DEFAULTS[key]


def func_of(c):
    """Función elegida: 0..19 (01 a 20)."""
    if "tn" in c and not isinstance(c["tn"], list):           # versión anterior: «tn» pisaba los terminales
        c["modo"] = 1 if c.pop("tn") == 1 else 0
    return _num(c, "func", 0, N_FUNC - 1)


def dos_tiempos(c):
    return func_of(c) + 1 in DOS_TIEMPOS


def sin_tiempos(c):
    return func_of(c) + 1 in SIN_TIEMPOS


def t_of(c, i):
    """Retardo T1 (i=1) o T2 (i=2) en segundos."""
    return _num(c, f"t{i}", 0, 99) * BASES[_num(c, f"b{i}", 0, 7)]


def cuenta_atras(c):
    return _num(c, "modo", 0, 1) == 1


# ------------------------------------------------------------------ 2. funciones
def _arranca(st, ph, tot, out=None):
    """Entra en la fase temporizada `ph` de duración `tot` (el tiempo vuelve a cero)."""
    st["ph"], st["el"], st["tot"] = ph, 0.0, tot
    if out is not None:
        st["out"] = out


def _quieto(st, ph, out=None):
    st["ph"], st["el"], st["tot"] = ph, 0.0, None
    if out is not None:
        st["out"] = out


def _inicio(n, st, d1, d2):
    """Estado al alimentar (la primera vez tras quitar y poner la alimentación)."""
    if n == 1:
        _arranca(st, 1, d1, False)
    elif n == 2:
        _arranca(st, 1, d1, True)
    elif n == 3 or n == 5:
        _arranca(st, 1, d1, False)
    elif n == 4:
        _arranca(st, 1, d2, True)
    elif n == 19:
        _quieto(st, 0, True)
    else:
        _quieto(st, 0, False)


def _fin(n, st, d1, d2):
    """Acaba el tiempo de la fase en curso."""
    ph = st["ph"]
    if n == 1 or n == 6 or n == 17 or n == 18:
        _quieto(st, 2, True)
    elif n == 2:
        _quieto(st, 2, False)
    elif n == 3:
        _arranca(st, 2, d2, True) if ph == 1 else _arranca(st, 1, d1, False)
    elif n == 4:
        _arranca(st, 2, d1, False) if ph == 1 else _arranca(st, 1, d2, True)
    elif n == 5 or n == 14:
        _arranca(st, 2, d2, True) if ph == 1 else _quieto(st, 3 if n == 5 else 0, False)
    elif n == 7 or n == 8 or n == 9 or n == 16:
        _quieto(st, 0, False)
    elif n == 10:
        _quieto(st, 0, st.get("dest", False))
    elif n == 12:
        _arranca(st, 2, d2, True) if ph == 1 else _arranca(st, 1, d1, False)
    elif n == 13:
        _arranca(st, 2, d1, False) if ph == 1 else _arranca(st, 1, d2, True)
    elif n == 15:
        _quieto(st, 2, True) if ph == 1 else _quieto(st, 0, False)


def _eventos(n, st, s, rise, fall, d1, d2):
    """Lo que hace la entrada S (niveles y flancos) en la función `n`."""
    ph = st["ph"]
    if n == 6:
        if not s:
            _quieto(st, 0, False)
        elif ph == 0:
            _arranca(st, 1, d1, False)
    elif n == 7:
        if s:
            _quieto(st, 0, True)
        elif fall:
            _arranca(st, 1, d1)
    elif n == 8:
        if rise and ph == 0:
            _arranca(st, 1, d1, True)
    elif n == 9:
        if fall and ph == 0:
            _arranca(st, 1, d1, True)
    elif n == 10:
        if ph == 1 and s != st.get("dest"):
            _quieto(st, 0)                                    # S vuelve antes de acabar: se anula
        if st["ph"] == 0 and s != st.get("out", False):
            st["dest"] = s
            _arranca(st, 1, d1 if s else d2)
    elif n == 11:
        if rise:
            st["out"] = not st.get("out", False)
    elif n == 12:
        if not s:
            _quieto(st, 0, False)
        elif ph == 0:
            _arranca(st, 1, d1, False)
    elif n == 13:
        if not s:
            _quieto(st, 0, False)
        elif ph == 0:
            _arranca(st, 1, d2, True)
    elif n == 14:
        if rise and ph == 0:
            _arranca(st, 1, d1, False)
    elif n == 15:
        if rise and ph == 0:
            _arranca(st, 1, d1)
        elif rise and ph == 2:
            _arranca(st, 3, d2)
    elif n == 16:
        if rise:
            _arranca(st, 1, d1, True)
            st["via"] = 1
        elif fall:
            if ph == 1 and st.get("via") == 1:
                st["tot"] = d1 + d2                           # S se abre durante t1: sigue cerrado t1 + t2
            else:
                _arranca(st, 1, d2, True)
            st["via"] = 2
    elif n == 17:
        if rise and ph == 0:
            _arranca(st, 1, d1, False)
    elif n == 18:
        if rise:
            _arranca(st, 1, d1, False)


def proceso(st, c, en, s, dt):
    """Avanza el estado `st` del componente `c` dt segundos con la entrada S en `s` (dt = 0: solo reacciona a S)."""
    if not en:
        st.clear()
        return
    n = func_of(c) + 1
    d1, d2 = t_of(c, 1), t_of(c, 2)
    if "ph" not in st:
        _inicio(n, st, d1, d2)
        st["prev"] = False
    prev, st["prev"] = st["prev"], bool(s)
    _eventos(n, st, bool(s), bool(s) and not prev, prev and not s, d1, d2)
    if st.get("tot") is not None:
        st["el"] += dt
        for _ in range(8):                                    # fases de duración cero seguidas
            if st.get("tot") is None or st["el"] < st["tot"]:
                break
            _fin(n, st, d1, d2)
    # una función no vuelve a tocar S hasta el siguiente paso: S no cambia dentro del mismo instante


def forzada(c):
    n = func_of(c) + 1
    return "ON" if n == 19 else "OFF" if n == 20 else None


# ------------------------------------------------------------------ 3. el dispositivo
def _entrada_s(sim, c):
    return bool((sim.last.dev_in.get(c["id"]) or (False, False))[0])


@registrar(TYPE)
class GRT8X1(grt8.GRT8):
    """El GRT8-X1 ante el simulador. Comparte con el GRT8-M1 la lectura de S, el contacto y el contacto
    acompañante; lo demás es propio."""
    ventana = "devices.grt8x1_win:GRT8X1Window"

    def salida(self, sim, c, en):
        st = sim.dev_state.setdefault(c["id"], {})
        proceso(st, c, en, (sim._dev_in.get(c["id"]) or (False, False))[0], 0.0)
        return bool(en and st.get("out", False))

    def etapa(self, sim, c, en):
        r = self.salida(sim, c, en)
        return r, r

    def paso(self, sim, c, en, dt):
        st = sim.dev_state.setdefault(c["id"], {})
        proceso(st, c, en, _entrada_s(sim, c), dt)
        sim.timer_el[c["id"]] = st.get("el", 0.0) if en else 0.0

    def texto(self, c, live=None):
        """En el símbolo: el tiempo programado (T1 o T1 / T2); contando, «transcurrido/total»; ON / OFF en las
        funciones 19 y 20 y el número de función en la 11, que no tiene tiempos."""
        f = forzada(c)
        if f:
            return f
        if sin_tiempos(c):
            return FUNCS[func_of(c)][0]
        st = (live.dev_state.get(c["id"]) if live else None) or {}
        if st.get("tot") is not None:
            return f"{min(st['el'], st['tot']):.1f}/{st['tot']:g} s"
        tt = ct_mfs.fmt_time(t_of(c, 1))
        return f"{tt} / {ct_mfs.fmt_time(t_of(c, 2))}" if dos_tiempos(c) else tt

    def contando(self, live, c):
        return leds(c, live)[1]

    def indicadores(self, live, c):
        en, counting, r = leds(c, live)
        return [("Un", en, counting), ("R", r, False)]


def alimentado(c, live):
    """¿Hay tensión entre A1 y A2? Sin ella el aparato no se puede configurar."""
    return bool(live is not None and live.last.energized.get(c["id"]))


def leds(c, live):
    """Estado de los indicadores: (alimentado, contando, relé)."""
    en = bool(live.last.energized.get(c["id"]))
    st = live.dev_state.get(c["id"]) or {}
    return en, bool(en and st.get("tot") is not None), bool(en and st.get("out", False))


# ------------------------------------------------------------------ 4. display y menú de botones
CARACTERES = {                       # segmentos encendidos (a arriba, b/c derecha, d abajo, e/f izquierda, g medio)
    "0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg", "5": "acdfg", "6": "acdefg", "7": "abc",
    "8": "abcdefg", "9": "abcdfg", "-": "g", " ": "", "t": "defg", "F": "aefg", "u": "cde", "b": "cdefg",
    "S": "acdfg", "n": "ceg", "H": "bcefg", "d": "bcdeg", "U": "bcdef",
}


def _cifras(texto):
    """'t.1' -> [('t', True), ('1', False)]: cada carácter con su punto decimal."""
    res = []
    for ch in texto:
        if ch == "." and res:
            res[-1] = (res[-1][0], True)
        else:
            res.append((ch, False))
    return res


def valor_txt(v):
    return f"{int(v):02d}"


class Menu:
    """Máquina de estados de los botones MD y ▲ (la usa la ventana; no depende de tkinter).
    Estados: run, t1, t1v, t2, t2v, fu, fuv, b1, b1v, b2, b2v, tn, tnv."""

    def __init__(self):
        self.estado = "run"

    @property
    def editando(self):
        return self.estado.endswith("v")

    def _siguiente_t(self, c, desde):
        if desde == "run":
            return "t1" if not sin_tiempos(c) else "run"
        if desde == "t1v":
            return "t2" if dos_tiempos(c) else "run"
        return "run"

    def md_corta(self, c):
        e = self.estado
        if e in ("run", "t1v", "t2v"):
            self.estado = self._siguiente_t(c, e)
        elif e in ("t1", "t2", "fu", "b1", "b2", "tn"):
            self.estado = e + "v" if e != "fu" else "fuv"
        elif e == "fuv":
            self.estado = "b1" if not sin_tiempos(c) else "tn"
        elif e == "b1v":
            self.estado = "b2" if dos_tiempos(c) else "tn"
        elif e == "b2v":
            self.estado = "tn"
        elif e == "tnv":
            self.estado = "fu"

    def md_larga(self, c):
        self.estado = "fu" if self.estado == "run" else "run"

    def sube(self, c):
        """Tecla ▲: cambia el valor que se está editando. Devuelve True si cambia la función."""
        e = self.estado
        if e in ("t1v", "t2v"):
            k = "t1" if e == "t1v" else "t2"
            c[k] = (_num(c, k, 0, 99) + 1) % 100
        elif e == "fuv":
            c["func"] = (func_of(c) + 1) % N_FUNC
            return True
        elif e in ("b1v", "b2v"):
            k = "b1" if e == "b1v" else "b2"
            c[k] = (_num(c, k, 0, 7) + 1) % 8
        elif e == "tnv":
            c["modo"] = 1 - _num(c, "modo", 0, 1)
        return False

    def pantalla(self, c, live=None):
        """(cifras, parpadea): dos caracteres [(carácter, punto)] y si el valor está en edición (parpadea)."""
        e = self.estado
        if live is not None and not alimentado(c, live):
            return _cifras("  "), False                      # sin alimentación el display está apagado
        if e == "t1" or e == "t2":
            return _cifras("t." + e[1]), False
        if e == "t1v":
            return _cifras(valor_txt(_num(c, "t1", 0, 99))), True
        if e == "t2v":
            return _cifras(valor_txt(_num(c, "t2", 0, 99))), True
        if e == "fu":
            return _cifras("Fu"), False
        if e == "fuv":
            return _cifras(valor_txt(func_of(c) + 1)), True
        if e in ("b1", "b2"):
            return _cifras("b." + e[1]), False
        if e in ("b1v", "b2v"):
            return _cifras(BASE_TXT[_num(c, "b" + e[1], 0, 7)]), True
        if e == "tn":
            return _cifras("tn"), False
        if e == "tnv":
            return _cifras("d" if cuenta_atras(c) else "U"), True
        return self._marcha(c, live), False

    def _marcha(self, c, live):
        """Estado de marcha: «--» en reposo y, contando, el tiempo en la unidad de la base (progresivo o regresivo)."""
        if live is None or not live.last.energized.get(c["id"]):
            return _cifras("--")
        st = live.dev_state.get(c["id"]) or {}
        if st.get("tot") is None:
            return _cifras("--")
        usa2 = dos_tiempos(c) and abs(st["tot"] - t_of(c, 2)) < 1e-9 and abs(st["tot"] - t_of(c, 1)) > 1e-9
        base = BASES[_num(c, "b2" if usa2 else "b1", 0, 7)]
        el = min(st["el"], st["tot"])
        v = int((st["tot"] - el) / base + 0.999999) if cuenta_atras(c) else int(el / base)
        return _cifras(valor_txt(min(99, max(0, v))))

