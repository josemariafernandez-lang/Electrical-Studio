"""Contador digital OMRON H7CC-AD (preset de 1 etapa, salida de relé SPDT, alimentación 24 V CA / 12 a 48 V CC; 48 x 48 mm).

Alimentado, la borna 11 da tensión (+12 V) a lo que se conecte a ella. Bornas (el orden de los terminales del símbolo; 2, 11, 7, 8, 9 y 10 arriba y 1 y 6 abajo): 1 y 2 alimentación; 7 reset (RST); 8 CP2; 9 CP1; 10 reset total (TR); 6 (0 V de las entradas) y 11
(+12 V para sensores). La salida (3 común, 5 en reposo, 4 al contar) es un contacto conmutado que se coloca junto al aparato (`CONT_CO`).
Entradas (simplificadas): una entrada está activa si se une a un positivo, es decir, a la borna 11 o a un positivo de una alimentación cuyo negativo va a la 6 (un contacto
que la lleva a la alimentación o un sensor de salida PNP, que la une internamente al positivo). Unirla a la 6 (salida NPN) no la activa. `imod` no afecta a la simulación. Solo cuentan los flancos de subida (una entrada que llega a la vez que se alimenta no cuenta nada: 0,3 s de espera).

Se simula (manual M094-E1-13): preset de 1 etapa y contador total y preset (`func`: 1cnt / tcnt); los modos de entrada UP, DOWN y UP/DOWN A a F (en D, E y F la
cuenta arranca en el valor de ajuste, como DOWN); los once modos de salida N, F, C, R, K-1, P, Q, A, K-2, D y L con su tiempo de un solo impulso `otim`; el
prescale y los decimales; el límite del valor de ajuste `sl-h`; la inversión de salida `ot-i`; la memoria `bkup`; la compatibilidad H7AN; el modo del indicador de
estado `indc` y el protector de teclas (interruptor del aparato y niveles KP-1 a KP-7). La velocidad de conteo, el ancho del reset, el aviso de sustitución y
los monitores de uso se pueden recorrer y editar sin que afecten a la simulación.

Teclas (el frontal tiene seis cifras con una tecla ▲ y otra ▼ cada una; la cifra 1 es la de la derecha): ▲ y ▼ cambian la cifra del valor de ajuste (o del parámetro);
UP6+DW6 un segundo hacen el reset; UP1+UP3 (o DW1+DW3) cambian de pantalla (o de parámetro, hacia delante o atrás) y, dos segundos, entran y salen del modo de ajuste
de funciones; UP1+UP6 (o DW1+DW6) dos segundos, entran y salen de la selección de configuración.
El estado de la cuenta vive en `dev_state[id]` y los ajustes del usuario en el propio componente; `restaurar` los borra.
"""
import time  # noqa: F401  (la ventana mide las pulsaciones largas)

from dispositivos import Dispositivo, registrar

TYPE = "H7CC"
ESPERA_S = 0.3                      # tiempo en que no se aceptan entradas tras alimentarlo (en el aparato real, 290 ms como máximo)
RESET_S = 1.0                       # UP6+DW6 mantenidas
LARGA_S = 2.0                       # UP1+UP3 y UP1+UP6 mantenidas
MILES = 1000                        # la cuenta se guarda en milésimas (por el prescale 0,001 a 99,999)
MAXIMO, MINIMO = 999999 * MILES, -99999 * MILES

CONFIGURACIONES = ("1cnt", "tcnt")
ENTRADAS = ("up", "down", "ud-a", "ud-b", "ud-c", "ud-d", "ud-e", "ud-f")
SALIDAS = ("n", "f", "c", "r", "k-1", "p", "q", "a", "k-2", "d", "l")
CON_TIEMPO = frozenset({"c", "r", "k-1", "p", "q", "a", "k-2"})           # modos de salida en que se muestra `otim`
COMPARAN = frozenset({"k-2", "d", "l"})                                    # cuentan de -99999 a 999999 (en los demás, de 0 a 999999)
# Parámetro: (nombre en la pantalla, tipo, opciones o (mínimo, máximo, cifras, cifra del punto), valor de fábrica, descripción)
PARAMS = {
    "cntm": ("cntm", "op", ENTRADAS, "up", "Modo de entrada (UP, DOWN y UP/DOWN A a F)"),
    "outm": ("outm", "op", SALIDAS, "n", "Modo de salida (N, F, C, R, K-1, P, Q, A, K-2, D y L)"),
    "otim": ("otim", "num", (1, 9999, 4, 2), 50, "Tiempo del impulso de salida, 0,01 a 99,99 s"),
    "cnts": ("cnts", "op", ("30hz", "5khz"), "30hz", "Velocidad máxima de conteo (no afecta a la simulación)"),
    "iflt": ("iflt", "op", ("20ms", "1ms"), "20ms", "Ancho mínimo del reset (no afecta a la simulación)"),
    "dp": ("dp", "pnt", (0, 1, 2, 3), 0, "Posición del punto decimal"),
    "pscl": ("pscl", "num", (1, 99999, 5, 3), 1000, "Valor de prescale, 0,001 a 99,999"),
    "imod": ("imod", "op", ("npn", "pnp"), "npn", "Tipo de entradas, NPN o PNP (no afecta a la simulación: se activan al unirlas a un positivo)"),
    "slh": ("sl-h", "num", (1, 999999, 6, 0), 999999, "Límite superior del valor de ajuste"),
    "kypt": ("kypt", "op", ("kp-1", "kp-2", "kp-3", "kp-4", "kp-5", "kp-6", "kp-7"), "kp-1", "Nivel de protección de teclas (con el interruptor de protección activo)"),
    "oti": ("ot-i", "op", ("n-o", "n-c"), "n-o", "Inversión de la salida: n-o conecta al llegar, n-c desconecta"),
    "bkup": ("bkup", "op", ("on", "off"), "on", "Copia de seguridad de la cuenta y la salida al faltar la alimentación"),
    "h7an": ("h7an", "op", ("off", "on"), "off", "Compatibilidad H7AN: tras el 0 contando hacia atrás sigue desde 999999"),
    "indc": ("indc", "op", ("on", "alof", "allt"), "on", "Indicador de estado: avance de la cuenta, todo apagado o todo encendido"),
    "ona": ("on-a", "num", (0, 9999, 4, 0), 100, "Aviso de sustitución por número de conexiones de la salida (x 1000; no afecta a la simulación)"),
    "onc": ("on-c", "mon", None, 0, "Conexiones de la salida (x 1000), solo se muestra"),
    "ota": ("ot-a", "num", (0, 999, 3, 1), 100, "Aviso de sustitución por años de funcionamiento (no afecta a la simulación)"),
    "otc": ("ot-c", "mon", None, 0, "Años de funcionamiento, solo se muestra"),
    "ver": ("ver", "mon", None, 0, "Versión del programa, solo se muestra"),
}
TEXTO_OPCION = {"1cnt": "1cnt", "tcnt": "tcnt"}
# Efecto de cada nivel de protección con el interruptor activo: (cambiar de pantalla, reset, teclas ▲▼)
PROTECCION = {"kp-1": (True, True, True), "kp-2": (True, False, True), "kp-3": (True, True, False), "kp-4": (True, False, False),
              "kp-5": (False, False, False), "kp-6": (False, True, True), "kp-7": (False, False, True)}
DESCRIPCION = {"func": "Configuración: preset de 1 etapa (1cnt) o contador total y preset (tcnt)",
               **{k: v[4] for k, v in PARAMS.items()}}


def ajuste(c, k):
    """Valor guardado de un ajuste, o el de fábrica."""
    if k == "cfg":
        return c.get("cfg") if c.get("cfg") in CONFIGURACIONES else "1cnt"
    if k == "sv":
        try:
            return max(0, min(999999, int(c.get("sv", 0))))
        except (TypeError, ValueError):
            return 0
    _n, tipo, rango, de, _d = PARAMS[k]
    v = c.get(k, de)
    if tipo in ("op",):
        return v if v in rango else de
    if tipo == "pnt":
        return v if v in rango else de
    if tipo == "num":
        try:
            return max(rango[0], min(rango[1], int(v)))
        except (TypeError, ValueError):
            return de
    return de


def lista(c):
    """Parámetros del modo de ajuste de funciones en su orden, según lo que esté elegido."""
    ks = ["cntm", "outm"]
    if ajuste(c, "outm") in CON_TIEMPO:
        ks.append("otim")
    ks += ["cnts", "iflt"]
    if ajuste(c, "h7an") == "off":
        ks += ["dp", "pscl"]
    ks += ["imod", "slh", "kypt", "oti", "bkup", "h7an", "indc", "ona", "onc", "ota", "otc", "ver"]
    return ks


def decimales(c):
    """Cifras decimales de la cuenta (0 con la compatibilidad H7AN, que no muestra ni dp ni pscl)."""
    return 0 if ajuste(c, "h7an") == "on" else ajuste(c, "dp")


def prescale(c):
    """Milésimas que suma cada pulso."""
    return 1000 if ajuste(c, "h7an") == "on" else ajuste(c, "pscl")


def valor_de(c):
    """Valor de ajuste en milésimas (el guardado está en las unidades de la pantalla: `dp` cifras decimales)."""
    return min(ajuste(c, "sv"), ajuste(c, "slh")) * 10 ** (3 - decimales(c))


def arranca_en_ajuste(c):
    """UP/DOWN D, E y F, y DOWN, empiezan (y vuelven tras el reset) en el valor de ajuste; el resto, en 0."""
    return ajuste(c, "cntm") in ("down", "ud-d", "ud-e", "ud-f")


def inicio(c):
    return valor_de(c) if arranca_en_ajuste(c) else 0


def meta(c):
    """Valor en que se completa la cuenta."""
    return 0 if arranca_en_ajuste(c) else valor_de(c)


def nav(live, c):
    """Navegación del frontal: modo (run, func, cfg), parámetro, pantalla (sv o tot) e interruptor de protección de teclas."""
    st = live.dev_state.setdefault(c["id"], {})
    for k, v in (("modo", "run"), ("idx", 0), ("pant", "sv"), ("kp", False), ("pv", None)):
        st.setdefault(k, v)
    if st["pv"] is None:
        st["pv"], st["tot"], st["out"], st["uno"], st["hecho"], st["cong"], st["fase"], st["err"] = inicio(c), 0, False, 0.0, False, None, None, None
        st.update(prev1=False, prev2=False, rear=False, nconex=0, rstkey=False)
    return st


def alimentado(c, live):
    return bool(live is not None and live.last.energized.get(c["id"]))


def esperando(live, c):
    return alimentado(c, live) and nav(live, c).get("arr", ESPERA_S) > 0


# ---------------------------------------------------------------- cuenta --
def reinicia(c, st):
    """Pone la cuenta (y la salida) como tras un reset; el total no cambia."""
    st.update(pv=inicio(c), out=False, uno=0.0, hecho=False, cong=None, fase=None, err=None)


def _limita(c, st, nuevo, delta):
    """Aplica los límites de cuenta a `nuevo`. Devuelve el valor o None si se ha producido un desbordamiento (error hasta el reset)."""
    comp = ajuste(c, "outm") in COMPARAN
    if nuevo > MAXIMO:
        if comp:
            st["err"] = "over"
            return None
        return nuevo - (MAXIMO + MILES)                                  # 999999 -> 0
    if nuevo < 0 and not comp and ajuste(c, "h7an") == "on":
        return MAXIMO + MILES + nuevo                                    # 0 -> 999999 (H7AN)
    if nuevo < MINIMO:
        st["err"] = "under"
        return None
    return nuevo


def _completa(c, st, nuevo):
    """La cuenta ha llegado al valor de ajuste: actúa la salida según el modo."""
    modo, t = ajuste(c, "outm"), ajuste(c, "otim") / 100.0
    if modo in ("n", "a"):
        st["out"] = st["hecho"] = True
    elif modo == "f":
        st["out"] = True
    elif modo == "c":
        st["uno"], st["pv"] = t, inicio(c)
    elif modo == "r":
        st["uno"], st["fase"] = t, "r"
    elif modo in ("k-1", "k-2"):
        st["uno"] = t
    elif modo == "p":
        st["uno"], st["cong"], st["pv"] = t, nuevo, inicio(c)
    elif modo == "q":
        st["uno"], st["fase"] = t, "q"


def cuenta(c, st, delta):
    """Suma `delta` (milésimas, con signo) a la cuenta, si el modo de salida lo permite, y mira si se completa."""
    modo = ajuste(c, "outm")
    if st["err"] or (st["hecho"] and modo in ("n", "a")) or st["fase"] == "r":
        return
    viejo = st["pv"]
    nuevo = _limita(c, st, viejo + delta, delta)
    if nuevo is None:
        return
    st["pv"] = nuevo
    m = meta(c)
    if modo in ("n", "f", "a"):
        if viejo != m and (nuevo == m or (viejo < m < nuevo) or (nuevo < m < viejo)):
            _completa(c, st, nuevo)
    elif modo in ("c", "r", "k-1", "p", "q", "k-2"):
        if (nuevo == m and viejo != m) or (viejo < m < nuevo) or (nuevo < m < viejo):
            if modo == "k-2" and nuevo != valor_de(c):                   # K-2 compara con el valor de ajuste en cualquier sentido
                return
            _completa(c, st, nuevo)


def total_suma(st, delta):
    t = st["tot"] + delta
    if t > MAXIMO:
        t -= MAXIMO + MILES
    st["tot"] = max(MINIMO, t)


def pulsos(c, st, cp1, cp2):
    """Cuentas (milésimas, con signo) que dan los flancos de subida de CP1 y CP2 según el modo de entrada."""
    e1, e2 = cp1 and not st["prev1"], cp2 and not st["prev2"]
    st["prev1"], st["prev2"] = cp1, cp2
    p, modo = prescale(c), ajuste(c, "cntm")
    res = []
    if modo == "up":
        if e1 and not cp2:
            res.append(p)
    elif modo == "down":
        if e1 and not cp2:
            res.append(-p)
    elif modo in ("ud-a", "ud-c", "ud-d", "ud-f"):                      # CP1 cuenta; CP2 marca el sentido (apagada sube, encendida baja)
        if e1:
            res.append(-p if cp2 else p)
    else:                                                                 # UD-B y UD-E: CP1 sube y CP2 baja
        if e1:
            res.append(p)
        if e2:
            res.append(-p)
    return res


def nivel(c, st):
    """Salida que piden los modos D y L (siguen al valor, sin impulsos ni retención)."""
    modo, pv, v = ajuste(c, "outm"), st["pv"], valor_de(c)
    if modo == "d":
        return pv == v and not st["err"]
    if modo == "l":
        return pv <= v and not st["err"]
    return False


def salida_logica(c, st):
    """¿Pide la cuenta la salida? (antes de la inversión)"""
    return bool(st["out"] or st["uno"] > 0 or nivel(c, st))


def avanza(c, st, en, dt, rst, cp1, cp2, trst):
    """Un paso de `dt` segundos con las entradas (ya interpretadas según NPN/PNP) y alimentación `en`."""
    if not en:
        if st.get("alim", False):                                          # se acaba de perder la alimentación
            st["alim"], st["arr"] = False, ESPERA_S
            st["rear"] = st["uno"] > 0
            if ajuste(c, "bkup") == "off":                                  # sin copia de seguridad todo vuelve a empezar
                reinicia(c, st)
                st["tot"] = 0
        st["prev1"] = st["prev2"] = False
        return
    if not st.get("alim", False):
        st["alim"] = True
        st.setdefault("arr", ESPERA_S)
        if st["rear"]:                                                      # con copia de seguridad, el impulso vuelve a empezar entero
            st["uno"], st["rear"] = ajuste(c, "otim") / 100.0, False
    if st["arr"] > 0:
        st["arr"] = max(0.0, st["arr"] - dt)
        st["prev1"], st["prev2"] = cp1, cp2
        return
    if trst and ajuste(c, "cfg") == "tcnt":
        st["tot"] = 0
    st["rst"] = rst
    if rst:                                                                # reset: la cuenta y la salida vuelven a empezar y no se cuenta
        reinicia(c, st)
        st["prev1"], st["prev2"] = cp1, cp2
        return
    if st["uno"] > 0:
        st["uno"] = max(0.0, st["uno"] - dt)
        if st["uno"] == 0:
            if st["fase"] in ("r", "q"):
                st["pv"], st["fase"] = inicio(c), None
            st["cong"] = None
    for delta in pulsos(c, st, cp1, cp2):
        if ajuste(c, "cfg") == "tcnt":
            total_suma(st, delta)
        cuenta(c, st, delta)
    if ajuste(c, "outm") in ("n", "f", "a") and not st["hecho"] and not st["out"] and not st["err"] and st["pv"] == meta(c):
        _completa(c, st, st["pv"])                                          # lectura constante: el valor de ajuste igual al actual conecta (de fábrica 0 y 0)
    rele = salida_logica(c, st)
    if rele and not st.get("rele_ant"):
        st["nconex"] += 1
    st["rele_ant"] = rele


def rele(live, c):
    """¿Está activada la salida (contacto 3-4 cerrado)? Con la inversión `n-c` está activada mientras no llegue al valor."""
    if not alimentado(c, live):
        return False
    st = nav(live, c)
    if st.get("arr", ESPERA_S) > 0:
        return False
    return salida_logica(c, st) != (ajuste(c, "oti") == "n-c")


# --------------------------------------------------------------- teclas --
def permitido(live, c, que):
    """¿Admite el aparato esa acción con el interruptor de protección de teclas? `que`: «pantalla», «reset» o «teclas» (cambiar de modo nunca)."""
    st = nav(live, c)
    if not st["kp"]:
        return True
    if que == "modos":
        return False
    return PROTECCION[ajuste(c, "kypt")][("pantalla", "reset", "teclas").index(que)]


def alterna_proteccion(live, c):
    st = nav(live, c)
    st["kp"] = not st["kp"]
    return True


def parametro(live, c):
    st = nav(live, c)
    if st["modo"] == "cfg":
        return "func"
    if st["modo"] == "func":
        ks = lista(c)
        return ks[st["idx"] % len(ks)]
    return None


def _cifra(v, n):
    return (v // 10 ** (n - 1)) % 10


def _con_cifra(v, n, d):
    return v - _cifra(v, n) * 10 ** (n - 1) + d * 10 ** (n - 1)


def ajusta(live, c, n, signo):
    """Tecla ▲ (signo 1) o ▼ (-1) de la cifra n (1 es la de la derecha). Devuelve True si cambia algo."""
    if not alimentado(c, live) or esperando(live, c):
        return False
    st = nav(live, c)
    if st["modo"] == "run":
        if st["pant"] != "sv" or not permitido(live, c, "teclas") or not 1 <= n <= 6:
            return False
        v = ajuste(c, "sv")
        nuevo = min(_con_cifra(v, n, (_cifra(v, n) + signo) % 10), ajuste(c, "slh"))
        if nuevo == v:
            return False
        c["sv"] = nuevo
        return True
    if st["modo"] == "cfg":
        if n != 1:
            return False
        i = CONFIGURACIONES.index(ajuste(c, "cfg")) + signo
        nuevo = CONFIGURACIONES[i % len(CONFIGURACIONES)]
        if nuevo != ajuste(c, "cfg"):
            c["cfg"] = nuevo
            c["sv"] = 0                                                    # al cambiar de configuración el valor de ajuste vuelve al de fábrica
            st["cambio"] = True
            return True
        return False
    k = parametro(live, c)
    _nom, tipo, rango, _de, _d = PARAMS[k]
    if tipo in ("mon",):
        return False
    if tipo in ("op", "pnt"):
        if n != 1:
            return False
        i = rango.index(ajuste(c, k)) + signo
        c[k] = rango[i % len(rango)]
    else:
        lo, hi, cifras, _p = rango
        if not 1 <= n <= cifras:
            return False
        v = ajuste(c, k)
        c[k] = max(lo, min(hi, _con_cifra(v, n, (_cifra(v, n) + signo) % 10)))
        if c[k] == v:
            return False
    st["cambio"] = True
    return True


def cambia_pantalla(live, c, signo=1):
    """UP1+UP3 o DW1+DW3: en operación alterna entre el valor de ajuste y el total; en el modo de ajuste, pasa al parámetro siguiente (`signo` 1, con las teclas de abajo) o anterior (-1, con las de arriba)."""
    if not alimentado(c, live) or esperando(live, c):
        return False
    st = nav(live, c)
    if st["modo"] == "run":
        if ajuste(c, "cfg") != "tcnt" or not permitido(live, c, "pantalla"):
            return False
        st["pant"] = "tot" if st["pant"] == "sv" else "sv"
        return True
    if st["modo"] == "func":
        st["idx"] = (st["idx"] + signo) % len(lista(c))
        return True
    return False


def _vuelve(live, c, st):
    """Vuelve a operación tras cambiar ajustes: la cuenta se inicia de nuevo."""
    st["modo"], st["idx"], st["pant"] = "run", 0, "sv"
    if st.pop("cambio", False):
        reinicia(c, st)
        if ajuste(c, "cfg") != "tcnt":
            st["tot"] = 0
    live._settle()


def modo_largo(live, c):
    """UP1+UP3 (o DW1+DW3) dos segundos: entra o sale del modo de ajuste de funciones."""
    if not alimentado(c, live) or esperando(live, c) or not permitido(live, c, "modos"):
        return False
    st = nav(live, c)
    if st["modo"] == "run":
        st["modo"], st["idx"] = "func", 0
    elif st["modo"] == "func":
        _vuelve(live, c, st)
    else:
        return False
    return True


def configuracion_larga(live, c):
    """UP1+UP6 (o DW1+DW6) dos segundos: entra o sale de la selección de configuración."""
    if not alimentado(c, live) or esperando(live, c) or not permitido(live, c, "modos"):
        return False
    st = nav(live, c)
    if st["modo"] == "run":
        st["modo"] = "cfg"
    elif st["modo"] == "cfg":
        _vuelve(live, c, st)
    else:
        return False
    return True


def reset_manual(live, c):
    """UP6+DW6 un segundo: pone a cero la cuenta y las salidas (y el total, si es lo que se muestra)."""
    if not alimentado(c, live) or esperando(live, c) or not permitido(live, c, "reset"):
        return False
    st = nav(live, c)
    if st["modo"] != "run":
        return False
    reinicia(c, st)
    if st["pant"] == "tot":
        st["tot"] = 0
    live._settle()
    return True


def acorde(live, c, teclas, largo):
    """Pulsación de varias teclas a la vez. `teclas`: conjunto de ("U" o "D", cifra). Devuelve True si hace algo."""
    t = frozenset(teclas)
    if t == {("U", 6), ("D", 6)}:
        return largo >= RESET_S and reset_manual(live, c)
    if t in ({("U", 1), ("U", 3)}, {("D", 1), ("D", 3)}):
        signo = -1 if ("U", 1) in t else 1                              # las teclas de arriba suben por la lista de parámetros y las de abajo bajan
        if largo >= LARGO_MODO:
            return modo_largo(live, c)
        return cambia_pantalla(live, c, signo)
    if t in ({("U", 1), ("U", 6)}, {("D", 1), ("D", 6)}):
        return largo >= LARGO_MODO and configuracion_larga(live, c)
    return False


LARGO_MODO = LARGA_S


def restaurar(live, c):
    """Valores de fábrica: borra los ajustes y el valor de ajuste y vuelve a empezar."""
    for k in list(PARAMS) + ["cfg", "sv"]:
        c.pop(k, None)
    live.dev_state.pop(c["id"], None)
    nav(live, c)
    live._settle()


# ------------------------------------------------------------- pantalla --
def _numero(v, dp):
    """(texto de seis caracteres, cifra con punto o None) de un valor en las unidades de la pantalla (`dp` decimales)."""
    s = str(abs(v)).rjust(dp + 1, "0")
    s = ("-" if v < 0 else "") + s
    return s.rjust(6)[-6:], (5 - dp if dp else None)


def _truncado(milesimas, dp):
    """De milésimas a las unidades de la pantalla, sin redondear."""
    f = 10 ** (3 - dp)
    return -(-milesimas // f) if milesimas < 0 else milesimas // f


def texto_opcion(k, v):
    return str(v).rjust(6)


def luces(live, c):
    """Los seis indicadores de las teclas, de izquierda (cifra 6) a derecha (cifra 1)."""
    st = nav(live, c)
    if st["modo"] == "run":
        modo = ajuste(c, "indc")
        if modo == "allt":
            return [True] * 6
        if modo == "alof":
            return [False] * 6
        v = valor_de(c)
        n = 6 if v <= 0 else max(0, min(6, int(6 * max(0, st["pv"]) / v)))
        return [i < n for i in range(6)]
    if st["modo"] == "cfg":
        return [False] * 5 + [True]
    _nom, tipo, rango, _de, _d = PARAMS[parametro(live, c)]
    if tipo in ("op", "pnt"):
        return [False] * 5 + [True]
    if tipo == "mon":
        return [False] * 6
    cifras = rango[2]
    return [(6 - i) <= cifras for i in range(6)]


def pantalla(live, c):
    """Lo que muestra el frontal: dict con `on`, `main` y `sub` (seis caracteres), `pmain` y `psub` (cifra con punto decimal), `parp` (parpadea la principal),
    `set`/`total` (rótulo encendido de la pantalla secundaria), `rst`, `out`, `lock`, `luces` (6) y `uno` (el indicador «1»)."""
    p = dict(on=False, main=" " * 6, sub=" " * 6, pmain=None, psub=None, parp=False, set=False, total=False, rst=False, out=False, lock=False,
             luces=[False] * 6, uno=False)
    if not alimentado(c, live):
        return p
    st = nav(live, c)
    p["lock"] = st["kp"]
    if esperando(live, c):
        p.update(on=True, main="888888", sub="888888", **{"uno": True})
        return p
    p["on"] = True
    dp = decimales(c)
    p["luces"] = luces(live, c)
    if st["modo"] in ("func", "cfg"):
        k = parametro(live, c)
        nom = "func" if k == "func" else PARAMS[k][0]
        p["main"] = nom.rjust(6)
        if k == "func":
            p["sub"] = ajuste(c, "cfg").rjust(6)
            return p
        _n, tipo, rango, _de, _d = PARAMS[k]
        if tipo == "op":
            p["sub"] = str(ajuste(c, k)).rjust(6)
        elif tipo == "pnt":
            v = ajuste(c, k)
            p["sub"], p["psub"] = "------", (5 - v if v else None)
        elif tipo == "num":
            p["sub"], p["psub"] = _numero(ajuste(c, k), rango[3])
        else:
            v = {"onc": st.get("nconex", 0) // 1000, "otc": 0, "ver": 100}[k]
            p["sub"], p["psub"] = _numero(v, 2 if k == "ver" else (1 if k == "otc" else 0))
        return p
    if st["err"]:
        p["main"], p["parp"] = ("ffffff" if st["err"] == "over" else "------"), True
    else:
        v = st["cong"] if st["cong"] is not None else st["pv"]
        p["main"], p["pmain"] = _numero(_truncado(v, dp), dp)
    if st["pant"] == "tot":
        p["sub"], p["psub"] = _numero(_truncado(st["tot"], dp), dp)
        p["total"] = True
    else:
        p["sub"], p["psub"] = _numero(min(ajuste(c, "sv"), ajuste(c, "slh")), dp)
        p["set"] = True
    p["uno"] = True
    p["rst"] = bool(st.get("rst"))
    p["out"] = rele(live, c)
    return p


@registrar(TYPE)
class H7CC(Dispositivo):
    ventana = "devices.h7cc_win:H7CCWindow"

    def acompanantes(self, c):
        return [("CONT_CO", 420, 40, ["3", "5", "4"])]

    def entradas(self, c, nets, uf, fase=None):
        """(reset, CP2, CP1, reset total) leídas de las bornas 7, 8, 9 y 10 según `imod` (el índice de las bornas es el del símbolo: 2 a 5)."""
        mas = uf.find(nets[7])
        res = []
        for k in (2, 3, 4, 5):
            n = uf.find(nets[k])
            ext = bool(fase and fase(nets[k]) is not None and fase(nets[6]) is not None and fase(nets[k]) != fase(nets[6]))
            res.append(n == mas or ext)                                         # se activa al unirla a un positivo (la 11, o un contacto o sensor PNP a la alimentación)
        return tuple(res)

    def salida(self, sim, c, en):
        return bool(en and rele(sim, c))

    def etapa(self, sim, c, en):
        return (bool(en and rele(sim, c)), bool(en))                       # (relé, alimentado): lo segundo hace que la borna 11 dé tensión al alimentarlo

    def fuentes(self, sim, c, nets):
        """Alimentado, la borna 11 da los +12 V para sensores: el cable que sale de ella se ve con tensión."""
        et = sim.dev_etapa.get(c["id"])
        return [("+", nets[7])] if et and et[1] else []

    def contacto(self, sim, c, contacto):
        s = sim.dev_etapa.get(c["id"]) or (False,)
        return bool(s[0])

    def paso(self, sim, c, en, dt):
        st = nav(sim, c)
        rst, cp2, cp1, trst = (sim.last.dev_in.get(c["id"]) or (False,) * 4) if en else (False,) * 4
        avanza(c, st, en, dt, rst, cp1, cp2, trst)

    def texto(self, c, live=None):
        sv = f"SV {min(ajuste(c, 'sv'), ajuste(c, 'slh'))}"
        if live is None or not alimentado(c, live):
            return sv
        p = pantalla(live, c)
        return f"{sv}\nPV {p['main'].strip()}"

    def indicadores(self, live, c):
        on = bool(live is not None and alimentado(c, live) and rele(live, c))
        return [("OUT1", on, False)]

    def reiniciar(self, sim, c):
        sim.dev_state.pop(c["id"], None)
        sim.timer_el[c["id"]] = 0.0
