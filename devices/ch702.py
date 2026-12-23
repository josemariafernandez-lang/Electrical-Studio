"""Controlador de temperatura CH702 (TAISUO, distribuido por Adajusa; 72 x 72 mm): relé de control, relé de alarma y entrada de sensor.

Bornas (de arriba a abajo y de izquierda a derecha en el símbolo):
  1-2         alimentación (100-240 V CA). Sin tensión la pantalla está apagada y las teclas no actúan.
  16-17-18    entrada del sensor: Pt100 de tres hilos (A en la 16, B en la 17 y la 18 unidas) o de dos hilos (A en la 16, B en la 18)
              o termopar («+» en la 17, «-» en la 18). `error_sensor` comprueba que el sensor cableado (PT100 / TERMOPAR) corresponda
              al código `SL 1`; si no, el PV muestra `oooo`. La temperatura (PV) llega por una entrada analógica Modbus (1000 = 100,0 °C)
              o, sin servidor, del valor manual `pvm` de la ventana (25 °C de fábrica). 3 y 4 no tienen función.
  5-6         salida de control OUT1: contacto NA que se coloca junto al aparato (`CONT_NO`).
  12-11-10    salida de alarma: contactos NA con común en la 12; el 11 sigue a ALM1 y el 10 a ALM2 (`CONT_SUB`).
Simulado (manual de TAISUO): control ON/OFF con una banda fija de 5 °C centrada en el SV (acción de calor o de frío según la última cifra de
`SL 6`), alarmas 1 y 2 con su valor `AL 1`/`AL 2` y los modos de `SL 4` y `SL 5` (sin alarma, desviación superior, superior/inferior, proceso
superior, desviación inferior, banda y proceso inferior; con o sin retención), la lógica del relé de alarma (`SL 7`), el tipo de entrada
(`SL 1`) y el aviso `oooo` por error de sensor, el protector de datos `LCK` y la marcha/paro con la tecla `<` (`SL 8`). La navegación por los cuatro niveles del manual es completa,
pero los demás parámetros (el nivel 4 entero, `SL 2`, `SL 8`, etc.) se pueden recorrer y editar sin que afecten a la simulación.
La navegación (modo, índice, cifra elegida y valor en edición) vive en `dev_state[id]`; los ajustes del usuario se guardan en el propio
componente (`sp`, `pvm` y las claves de `PARAMS`) y `restaurar` los borra para volver a los valores de fábrica.
Al colocarlo se añaden a su derecha el contacto NA «5-6» y el símbolo `CONT_SUB` (12-11-10).
"""
from dispositivos import Dispositivo, registrar

TYPE = "CH702"
PV = 25.0                      # temperatura medida si no hay entrada analógica asignada (°C)
SP_DEFECTO = 0
ARRANQUE_S = 3.0               # información de arranque: 1,5 s el tipo de entrada y 1,5 s su rango
OH_FIJA = 5                    # banda del ON/OFF (°C): el nivel 4 solo se recorre, no se simula; vale el valor de fábrica de oH
LARGA_S = 1.5                  # pulsación larga (s; en el aparato real son 3 s, aquí la mitad)

# Código de `SL 1` (cuatro cifras 0/1 guardadas como entero): (mínimo, máximo, símbolo del tipo de entrada, SLH de fábrica, SLL de fábrica)
ENTRADAS = {0: (0, 1372, " K", 400, 0), 1: (0, 1200, " J", 400, 0), 10: (0, 1000, " E", 800, 0), 11: (0, 1300, " N", 1300, 0),
            100: (0, 1769, " r", 1600, 0), 101: (0, 1769, " S", 1600, 0), 110: (0, 1820, " b", 1800, 400), 111: (-200, 400, " t", 400, 0),
            1000: (-200, 650, "Pt", 649, -199), 1001: (-50, 150, "Cu", 150, -50),
            1010: (-999, 9999, " H", 100, 0), 1011: (-999, 9999, " H", 100, 0), 1100: (-999, 9999, " H", 100, 0), 1101: (-999, 9999, " H", 100, 0)}
TERMOPARES = frozenset({0, 1, 10, 11, 100, 101, 110, 111})
PT100 = 1000
# Parámetros: clave: (nombre en la pantalla, mínimo, máximo, valor de fábrica)
NIVEL2 = {"al1": ("al 1", -999, 9999, 10), "al2": ("al 2", -999, 9999, 10), "atu": ("atu", 0, 1, 0), "p": ("p", 0, 9999, 30),
          "i": ("i", 0, 3600, 240), "d": ("d", 0, 3600, 60), "ar": ("ar", 0, 100, 100), "t": ("t", 1, 100, 20), "pc": ("pc", 1, 1000, 100),
          "tc": ("tc", 1, 100, 2), "pb": ("pb", -999, 999, 0), "lck": ("lck", 0, 1111, 0)}
NIVEL3 = {"sl1": ("sl 1", 0, 1111, 0), "sl2": ("sl 2", 0, 1111, 0), "sl3": ("sl 3", 0, 1111, 0), "sl4": ("sl 4", 0, 1111, 1),
          "sl5": ("sl 5", 0, 1111, 101), "sl6": ("sl 6", 0, 1111, 1), "sl7": ("sl 7", 0, 1111, 0), "sl8": ("sl 8", 0, 1111, 0),
          "sl9": ("sl 9", 0, 1111, 1111), "sla": ("sl a", 0, 1111, 0), "slb": ("sl b", 0, 1111, 0)}
NIVEL4 = {"slh": ("slh", None, None, None), "sll": ("sll", None, None, None), "dp": ("dp", 0, 1, 0), "oh": ("oh", 0, 100, 5),
          "ah1": ("ah 1", 0, 100, 5), "ah2": ("ah 2", 0, 100, 5), "atp": ("atp", 0, 100, 80), "df": ("df", 0, 1, 1)}
PARAMS = {**NIVEL2, **NIVEL3, **NIVEL4}
BITS = frozenset(NIVEL3) | {"lck"}                      # sus cuatro cifras son 0 o 1
NO_EDITABLES = frozenset({"sl3"})                       # «Not available»
NIVELES = {"n2": list(NIVEL2), "n3": list(NIVEL3), "n4": list(NIVEL4)}     # parámetros de cada nivel, en orden
CODIGO_NIVEL = {0: "n3", 1: "n4"}                        # Cod 0000 y 0001 (este aparato no tiene nivel 5)
CODIGO_DE = {v: k for k, v in CODIGO_NIVEL.items()}
DESCRIPCION = {
    "al1": "AL 1: Valor de la alarma 1", "al2": "AL 2: Valor de la alarma 2",
    "atu": "ATU: Autoajuste del PID (0 fin o suspendido, 1 arranca)", "p": "P: Banda proporcional",
    "i": "I: Tiempo de integral (s)", "d": "d: Tiempo de derivada (s)", "ar": "Ar: Integral excluida (%)",
    "t": "T: Ciclo de proporción (s)", "pc": "Pc: Banda proporcional del lado de frío (%)", "tc": "t: Ciclo de proporción del lado de frío (%)",
    "pb": "Pb: Compensación del lado de frío", "lck": "LCK: Bloqueo de funciones (1000 permite entrar en el nivel 3)",
    "sl1": "SL 1: Selección de la señal de entrada (0000 K, 0001 J, 0010 E, 0011 N, 0100 R, 0101 S, 0110 B, 0111 T, 1000 Pt100, 1001 Cu)",
    "sl2": "SL 2: Unidad (0 °C, 1 °F) y modo de enfriamiento", "sl3": "SL 3: No disponible",
    "sl4": "SL 4: Alarma 1 (modo 000 a 111 en las tres últimas cifras; la primera, retención)",
    "sl5": "SL 5: Alarma 2 (modo 000 a 111 en las tres últimas cifras; la primera, retención)",
    "sl6": "SL 6: Salida de control (última cifra: 0 acción directa, 1 acción inversa)",
    "sl7": "SL 7: Relés de alarma (última cifra: alarma 1, anterior: alarma 2; 1 invierte el contacto)",
    "sl8": "SL 8: Funciones (última cifra: RUN/STOP con la tecla R/S)", "sl9": "SL 9: Alarmas de SV",
    "sla": "SL A", "slb": "SL b",
    "slh": "SLH: Límite superior del rango de medida", "sll": "SLL: Límite inferior del rango de medida", "dp": "dP: Cifras decimales",
    "oh": "oH: Banda muerta de la salida de control", "ah1": "AH 1: Banda muerta de la alarma 1", "ah2": "AH 2: Banda muerta de la alarma 2",
    "atp": "ATP: Porcentaje del SV en el autoajuste", "df": "dF: Filtro (0 apagado, 1 encendido)",
"sv": "SV: Temperatura objetivo", "cod": "Cod: Código del nivel (0000 nivel 3, 0001 nivel 4)"}


def siguiente(estado, pv, sv, banda, calor=True):
    """Salida de control tras comparar PV con SV (ON/OFF con la banda muerta `banda` centrada en el SV).
    Calor (acción inversa): conecta con PV <= SV - banda/2 y desconecta con PV >= SV + banda/2; frío (acción directa), al revés."""
    x, s, h = round(pv * 10), round(sv * 10), round(banda * 10)         # en décimas, sin errores de redondeo
    if 2 * x >= 2 * s + h:
        return not calor
    if 2 * x <= 2 * s - h:
        return calor
    return estado


def _int(c, k, de):
    try:
        return int(round(float(c.get(k, de))))
    except (TypeError, ValueError):
        return de


def codigo(c):
    """Código de entrada (`SL 1`) guardado."""
    return _int(c, "sl1", 0)


def entrada_valida(c):
    return codigo(c) in ENTRADAS


def _entrada(c):
    return ENTRADAS.get(codigo(c), ENTRADAS[0])


def rango_sensor(c):
    """(mínimo, máximo) de medida del tipo de entrada elegido (el del K si el código no existe)."""
    return _entrada(c)[:2]


def _limites(c):
    """(SLL, SLH) guardados, dentro del rango del sensor y con SLL < SLH."""
    rmin, rmax, _s, h0, l0 = _entrada(c)
    h = max(rmin, min(rmax, _int(c, "slh", h0)))
    l = max(rmin, min(rmax, _int(c, "sll", l0)))
    if l >= h:
        l = max(rmin, h - 1)
        h = max(h, l + 1)
    return l, h


def rango(c, k):
    """(mínimo, máximo, valor de fábrica) de un parámetro. `SLH` y `SLL` dependen del sensor y entre sí; el SV, de ellos."""
    rmin, rmax, _s, h0, l0 = _entrada(c)
    l, h = _limites(c)
    if k == "slh":
        return l + 1, rmax, h0
    if k == "sll":
        return rmin, h - 1, l0
    if k == "sv":
        return rmin, rmax, SP_DEFECTO
    _, lo, hi, de = PARAMS[k]
    return lo, hi, de


DECIMALES = frozenset({1000, 1001})                    # Pt100 y Cu50: las temperaturas se miden y se ajustan con un decimal
CON_DECIMAL = ("sv", "al1", "al2")                     # valores que llevan el decimal (el resto de parámetros son enteros)


def decimal(c):
    """¿Trabaja con un decimal el tipo de entrada elegido (`SL 1`)?"""
    return codigo(c) in DECIMALES


def escala(c, k):
    """Unidades de pantalla por grado de un parámetro: 10 (décimas) en SV, AL 1 y AL 2 con sensor de Pt100, y 1 en los demás casos."""
    return 10 if k in CON_DECIMAL and decimal(c) else 1


def _val(c, clave, de, k):
    """Valor guardado en `clave` (`k`: parámetro al que pertenece): con décima si lleva decimal y entero en los demás casos."""
    try:
        v = float(c.get(clave, de))
    except (TypeError, ValueError):
        v = de
    return round(v, 1) if escala(c, k) == 10 else int(round(v))


def num(c, k):
    """Valor de un parámetro (entero; con un decimal en SV, AL 1 y AL 2 si la entrada es Pt100), dentro de su rango."""
    if k == "sv":
        rmin, rmax = rango_sensor(c)
        return max(rmin, min(rmax, _val(c, "sp", SP_DEFECTO, k)))
    if k in ("slh", "sll"):
        return _limites(c)[1 if k == "slh" else 0]
    _, lo, hi, de = PARAMS[k]
    v = _val(c, k, de, k)
    return v if k in BITS else max(lo, min(hi, v))


def sv_of(c):
    return num(c, "sv")


def digito(c, k, pos):
    """Cifra `pos` (0 = la última) de un parámetro de cifras 0/1."""
    return (num(c, k) // 10 ** pos) % 10


def nivel_proteccion(c):
    """Protección de las tres últimas cifras de `LCK`: 0 nada, 1 todo salvo SV y AL 1, 2 todo salvo SV, 3 todo (también el SV)."""
    v = num(c, "lck") % 1000
    return 3 if v >= 111 else 2 if v >= 11 else 1 if v >= 1 else 0


def nivel3_permitido(c):
    """Con `LCK` = 1000 (primera cifra) se puede entrar en el nivel 3 con SET + <R/S."""
    return num(c, "lck") >= 1000


def protegido(c, k):
    """¿Está protegido el parámetro `k` contra cambios? (`LCK` nunca)."""
    n = nivel_proteccion(c)
    if k == "lck" or n == 0:
        return False
    if k == "sv":
        return n >= 3
    if k == "al1":
        return n >= 2
    return True


def nav(live, c):
    """Estado de navegación del frontal: modo (op, sv, n2, cod, n3, n4), índice, cifra elegida y valor en edición."""
    st = live.dev_state.setdefault(c["id"], {})
    for k, v in (("modo", "op"), ("idx", 0), ("dig", 0), ("edit", False), ("buf", 0), ("stop", False)):
        st.setdefault(k, v)
    return st


def alimentado(c, live):
    """¿Hay tensión entre 1 y 2? Sin ella la pantalla está apagada y las teclas no actúan."""
    return bool(live is not None and live.last.energized.get(c["id"]))


def arrancando(live, c):
    """Segundos que faltan de la información de arranque (tipo de entrada y rango), 0 si ya terminó."""
    return max(0.0, live.dev_state.get(c["id"], {}).get("arr", 0.0)) if alimentado(c, live) else 0.0


def parametro(live, c):
    """Clave del parámetro que se muestra: `sv` en operación y en su edición, `cod` al pedir el código o el del nivel."""
    st = nav(live, c)
    if st["modo"] in NIVELES:
        ls = NIVELES[st["modo"]]
        return ls[st["idx"] % len(ls)]
    return "cod" if st["modo"] == "cod" else "sv"


def valor_mostrado(live, c):
    """Valor del parámetro mostrado: el que se está editando o el guardado."""
    st = nav(live, c)
    k = parametro(live, c)
    if k == "cod" or st["edit"]:
        return st["buf"]
    return round(num(c, k) * escala(c, k))                  # en unidades de pantalla (décimas si lleva decimal)


def _rango_edicion(c, k):
    if k == "cod":
        return 0, 9999
    if k in BITS:
        return 0, 1111
    lo, hi, _de = rango(c, k)
    e = escala(c, k)
    return lo * e, hi * e


def empieza_edicion(live, c, k=None):
    st = nav(live, c)
    k = k or parametro(live, c)
    st["edit"], st["dig"] = True, 0
    st["buf"] = st.get("buf", 0) if k == "cod" else round(num(c, k) * escala(c, k))


def _se_puede_editar(live, c, k):
    st = nav(live, c)
    if st["modo"] == "op" or k in NO_EDITABLES:
        return False
    return not (st["modo"] in NIVELES and protegido(c, k))


def ajusta(live, c, signo):
    """▲ (signo 1) o ▼ (-1) sobre la cifra elegida del valor mostrado. Si aún no se editaba, empieza a editar. Devuelve True si cambió algo."""
    st = nav(live, c)
    k = parametro(live, c)
    if not _se_puede_editar(live, c, k):
        return False
    if not st["edit"]:
        empieza_edicion(live, c, k)
    antes = st["buf"]
    p = 10 ** st["dig"]
    if k in BITS:                                           # cifra 0/1: alterna
        cifra = (st["buf"] // p) % 10
        st["buf"] += ((1 - 2 * cifra) if cifra in (0, 1) else -cifra) * p
    else:
        lo, hi = _rango_edicion(c, k)
        st["buf"] = max(lo, min(hi, st["buf"] + signo * p))
    return st["buf"] != antes


def izquierda(live, c):
    """Tecla `<`: elige la cifra de la izquierda (empieza a editar si no se editaba). Devuelve True si hace algo."""
    st = nav(live, c)
    k = parametro(live, c)
    if not _se_puede_editar(live, c, k):
        return False
    if not st["edit"]:
        empieza_edicion(live, c, k)
        return True
    st["dig"] = (st["dig"] + 1) % 4
    return True


def guarda(live, c):
    """Guarda en el componente el valor en edición del parámetro mostrado (si se estaba editando)."""
    st = nav(live, c)
    if not st["edit"]:
        return
    k = parametro(live, c)
    v = st["buf"]
    st["edit"], st["dig"] = False, 0
    if k == "cod":
        return
    e = escala(c, k)
    if e != 1:
        v = v / e                                           # de unidades de pantalla (décimas) a grados
    if k == "sv":
        c["sp"] = v
    elif k == "sl1":
        if v != codigo(c):                                  # otro sensor: SLH y SLL vuelven a los valores de fábrica de su rango
            c.pop("slh", None); c.pop("sll", None)
        c["sl1"] = v
        c["sp"] = sv_of(c)
    elif k in ("slh", "sll"):
        c[k] = v
        c["sp"] = sv_of(c)
    elif k in PARAMS:
        c[k] = v
    live._settle()


def auto_edicion(live, c):
    """Al entrar en un parámetro (de un nivel o `Cod`) empieza ya su edición: cifra de las unidades elegida y el resto parpadeando.
    Los parámetros protegidos (`LCK`) y `SL 3` se quedan sin editar."""
    st = nav(live, c)
    if st["modo"] in NIVELES or st["modo"] == "cod":
        k = parametro(live, c)
        if _se_puede_editar(live, c, k):
            empieza_edicion(live, c, k)


def pulsa_set(live, c):
    """SET (pulsación corta): en operación pasa a editar el SV; al editar el SV lo guarda y vuelve; en un nivel guarda el valor y avanza
    al siguiente parámetro (el nivel 2 da la vuelta; los niveles 3 y 4 vuelven a `Cod`); en `Cod`, entra en el nivel del código."""
    st = nav(live, c)
    m = st["modo"]
    if m == "op":
        if not protegido(c, "sv"):
            st["modo"] = "sv"
            empieza_edicion(live, c, "sv")
    elif m == "sv":
        guarda(live, c)
        st["modo"] = "op"
    elif m == "cod":
        destino = CODIGO_NIVEL.get(st["buf"])
        st.update(edit=False, idx=0, dig=0)
        st["modo"] = destino or "op"
        auto_edicion(live, c)
    else:
        guarda(live, c)
        st["idx"] += 1
        st["dig"] = 0
        if st["idx"] >= len(NIVELES[m]):
            st["idx"] = 0
            if m != "n2":                                   # los niveles 3 y 4 vuelven a la pantalla de código
                st.update(modo="cod", buf=CODIGO_DE[m])
    auto_edicion(live, c)
    live._settle()


def set_larga(live, c):
    """SET mantenido 1,5 s (3 s en el aparato real): desde operación abre el nivel 2; dentro de un nivel guarda el valor mostrado y sale a operación."""
    st = nav(live, c)
    if st["modo"] == "op":
        st.update(modo="n2", idx=0, dig=0, edit=False)
        auto_edicion(live, c)
    else:
        guarda(live, c)
        st.update(modo="op", edit=False, idx=0, dig=0)
    live._settle()


def entra_codigo(live, c):
    """SET + <R/S (a la vez) con `LCK` = 1000: pasa a `Cod`, desde la pantalla normal (PV y SV) o desde la pantalla `LCK` del nivel 2
    (el valor que se estuviera editando allí vale). Desde `Cod` o los niveles 3 y 4 (guardando lo que se esté editando) vuelve a la pantalla
    normal. Devuelve True si hizo algo."""
    st = nav(live, c)
    if st["modo"] in ("cod", "n3", "n4"):                   # estando ya en Cod o en sus niveles, la misma combinación sale a la pantalla normal
        guarda(live, c)
        st.update(modo="op", idx=0, dig=0, edit=False)
        live._settle()
        return True
    if st["modo"] == "n2" and parametro(live, c) == "lck":
        guarda(live, c)
    elif st["modo"] != "op":
        return False
    if not nivel3_permitido(c):
        return False
    st.update(modo="cod", idx=0, dig=0, edit=False, buf=0)
    auto_edicion(live, c)
    live._settle()
    return True


def alterna_marcha(live, c):
    """`<` mantenida 1,5 s (3 s en el aparato real) en la pantalla normal: marcha / paro del control (R/S), solo si la última cifra de `SL 8`
    activa la función RUN/STOP. En paro la salida de control se desconecta (las alarmas siguen) y el SV muestra `stop`."""
    st = nav(live, c)
    if st["modo"] == "op" and digito(c, "sl8", 0) == 1:
        st["stop"] = not st["stop"]
        if st["stop"]:
            st["out1"] = False
    live._settle()


def parado(live, c):
    return bool(live.dev_state.get(c["id"], {}).get("stop"))


def pv_of(live, c):
    """Temperatura medida (PV): la que llega por la entrada analógica Modbus asignada a este controlador o, si no hay servidor, la
    fijada a mano en la ventana (25 °C de fábrica)."""
    v = getattr(live, "analogicas", {}).get(c.get("label"))
    base = c.get("pvm", PV) if v is None else v
    try:
        return round(float(base), 1)
    except (TypeError, ValueError):
        return PV


def sensor_conectado(live, c):
    """Sensor cableado a la entrada (bornas 16, 17 y 18): None si ninguna sonda o termopar toca esas bornas; `"pt3"` (PT100 de tres
    hilos: A en la 16, B en la 17 y la 18 unidas), `"pt2"` (de dos hilos: A en la 16 y B en la 18, con la 17 al aire), `"tc"` (termopar
    con «+» en la 17 y «-» en la 18) o `"mal"` (cableado incorrecto)."""
    nets = getattr(live, "dev_nets", {}).get(c["id"])
    if not nets or len(nets) < 5:
        return None
    n16, n17, n18 = nets[2], nets[3], nets[4]
    toca = [(sc, sn) for sc, sn in getattr(live, "sensors", []) if set(sn) & {n16, n17, n18}]
    if not toca:
        return None
    for sc, sn in toca:
        if sc["type"] == "PT100" and n16 != n18 and set(sn) == {n16, n18}:
            if n17 == n18:
                return "pt3"
            if n17 != n16:
                return "pt2"
        if sc["type"] == "TERMOPAR" and n17 != n18 and tuple(sn) == (n18, n17):       # (-, +) = (18, 17)
            return "tc"
    return "mal"


def error_sensor(live, c):
    """¿Falla la entrada? El aparato muestra `oooo` y no controla si no hay sensor cableado, si está mal cableado o si no corresponde al
    código `SL 1` (los códigos sin sensor en el catálogo, Cu50, tensión y corriente, siempre dan error)."""
    k = sensor_conectado(live, c)
    if k is None or not entrada_valida(c):
        return True
    t = codigo(c)
    return not ((k in ("pt3", "pt2") and t == PT100) or (k == "tc" and t in TERMOPARES))


def calor(c):
    """¿Acción inversa (calor)? Es la de fábrica: última cifra de `SL 6` = 1."""
    return digito(c, "sl6", 0) == 1


def modo_alarma(c, n):
    """Modo de la alarma n (1 o 2) según `SL 4` / `SL 5`: tres últimas cifras (0 a 7) y retención (primera cifra)."""
    v = num(c, f"sl{3 + n}")
    return (v // 100) % 10 * 4 + (v // 10) % 10 * 2 + v % 10, (v // 1000) % 10 == 1


def alarma_cond(modo, pv, sv, al, banda=0.0, previa=False):
    """¿Cumple PV la condición del modo de alarma? Modos (tres cifras 0/1): 0 sin alarma, 1 desviación superior, 2 desviación superior e
    inferior, 3 proceso superior, 5 desviación inferior, 6 banda (dentro de SV ± AL) y 7 proceso inferior (el 4 no existe). Con la banda
    muerta `banda`, una alarma ya activa sigue hasta salir de la zona esa cantidad."""
    h = banda if previa else 0.0
    if modo == 1:
        return pv >= sv + al - h
    if modo == 2:
        return pv >= sv + al - h or pv <= sv - al + h
    if modo == 3:
        return pv >= al - h
    if modo == 5:
        return pv <= sv - al + h
    if modo == 6:
        return sv - al - h <= pv <= sv + al + h
    if modo == 7:
        return pv <= al + h
    return False


def salida_1(live, c):
    """Estado de la salida de control 1 (relé) en la simulación `live`."""
    return bool(alimentado(c, live) and live.dev_state.get(c["id"], {}).get("out1", False))


def alarma(live, c, n):
    """¿Está activa la alarma n (1 o 2)? (la que enciende ALMn)"""
    return bool(alimentado(c, live) and live.dev_state.get(c["id"], {}).get(f"al{n}", False))


def rele_alarma(live, c, n):
    """Estado del contacto del relé de la alarma n: sigue a la alarma o, con `SL 7`, está cerrado mientras no hay alarma."""
    if not alimentado(c, live):
        return False
    inv = digito(c, "sl7", n - 1) == 1                      # última cifra: alarma 1; la anterior: alarma 2
    return alarma(live, c, n) != inv


def _alarmas(sim, c, st):
    """Actualiza las alarmas 1 y 2 (y su retención) con el PV y el SV actuales."""
    sv, pv = sv_of(c), pv_of(sim, c)
    fuente = c.get("label") in getattr(sim, "analogicas", {})
    if st.get("fuente") != fuente:                      # llega (o se pierde) la lectura del sensor: se rearma la retención
        st["fuente"] = fuente
        st.pop("firma1", None); st.pop("firma2", None)
    for n in (1, 2):
        modo, retiene = modo_alarma(c, n)
        al, ban = num(c, f"al{n}"), 0
        firma = (modo, retiene, al)                                              # al cambiar el modo o el valor se rearma la retención
        if st.get(f"firma{n}") != firma:
            st[f"firma{n}"], st[f"std{n}"] = firma, True
        crudo = alarma_cond(modo, pv, sv, al)
        if st.get(f"std{n}", True) and retiene:
            if crudo:
                st[f"al{n}"] = False
                continue
        st[f"std{n}"] = False
        st[f"al{n}"] = alarma_cond(modo, pv, sv, al, ban, st.get(f"al{n}", False)) or crudo


@registrar(TYPE)
class CH702(Dispositivo):
    ventana = "devices.ch702_win:CH702Window"

    def acompanantes(self, c):
        return [("CONT_NO", 260, 0, ["5", "6"]), ("CONT_SUB", 460, 0, ["12", "11", "10"])]

    def salida(self, sim, c, en):
        st = nav(sim, c)
        if not en:                                   # sin alimentación: todo vuelve al estado de encendido
            st.update(out1=False, al1=False, al2=False, modo="op", idx=0, dig=0, edit=False, stop=False)
            st.pop("arr", None)
            st.pop("firma1", None); st.pop("firma2", None)
            return False
        if "arr" not in st:
            st["arr"] = ARRANQUE_S
        if st["arr"] > 0 or error_sensor(sim, c):    # información de arranque o entrada con error: sin control ni alarmas
            st.update(out1=False, al1=False, al2=False)
            st.pop("firma1", None); st.pop("firma2", None)
            return False
        _alarmas(sim, c, st)
        st["out1"] = False if st["stop"] else siguiente(st.get("out1", False), pv_of(sim, c), sv_of(c), OH_FIJA, calor(c))
        return st["out1"]

    def paso(self, sim, c, en, dt):
        """Cuenta la información de arranque (después, el simulador reasienta y empieza el control)."""
        st = sim.dev_state.setdefault(c["id"], {})
        if en and st.get("arr", 0.0) > 0:
            st["arr"] = max(0.0, st["arr"] - dt)

    def etapa(self, sim, c, en):
        r = self.salida(sim, c, en)
        return r, r, bool(en and rele_alarma(sim, c, 1)), bool(en and rele_alarma(sim, c, 2))

    def subs(self, sim, c, cont=None):
        """(contacto izquierdo = borna 11, derecho = borna 10) del símbolo de la alarma: relés de ALM1 y ALM2."""
        s = sim.dev_etapa.get(c["id"]) or (False, False, False, False)
        return bool(s[2]), bool(s[3])

    def contacto(self, sim, c, contacto):
        """Un solo relé de control (OUT1): lo siguen los contactos NA 5-6 con su etiqueta."""
        s = sim.dev_etapa.get(c["id"]) or (False, False)
        return bool(s[0])

    def texto(self, c, live=None):
        sv = f"SV {sv_of(c)} °C"
        if live is None:
            return sv
        return f"{sv}\nPV {'oooo' if error_sensor(live, c) else format(pv_of(live, c), 'g') + ' °C'}"

    def indicadores(self, live, c):
        return [("OUT1", salida_1(live, c), False), ("ALM1", alarma(live, c, 1), False), ("ALM2", alarma(live, c, 2), False)]


def restaurar(live, c):
    """Restablece los valores de fábrica: borra toda la configuración del usuario (consigna y parámetros) y vuelve a operación."""
    for k in list(PARAMS) + ["sp"]:
        c.pop(k, None)
    live.dev_state.pop(c["id"], None)
    nav(live, c)
    live._settle()
