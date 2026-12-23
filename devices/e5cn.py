"""Controlador de temperatura OMRON E5CN (48 x 48 mm), modelo de bornas con salida de relé.

Bornas:
  9-10   alimentación (100-240 V CA o 24 V CA/CC)
  3-4-5  entrada del sensor: Pt100 (A en 3, B en 4 y 5) o termopar («-» en 4, «+» en 5); `error_sensor` comprueba
         que el sensor cableado (PT100 / TERMOPAR) corresponda a `IN-t`. La temperatura medida (PV) llega por una
         entrada analógica Modbus (1000 = 100,0 °C) o, sin servidor, del valor manual `pvm` (25 °C por defecto).
  1-2    salida de control 1 (relé): contacto normalmente abierto
  6-7-8  salidas auxiliares SUB1 (borna 7) y SUB2 (borna 6), con 8 común: siguen a las alarmas 1 y 2 (`CONT_SUB`)
Simulado: control ON/OFF en modo estándar (acción inversa o directa, con histéresis `hys`), rampa del SV (`sprt`),
alarmas de tipo 0 a 11 con histéresis (salvo 1, 4 y 5) y secuencia de standby, y los niveles de operación, de ajuste y
de selección inicial. Los tipos de alarma 12 y 13 se pueden elegir pero no hacen nada.
Niveles (protección siempre al mínimo: todo visible y editable): las listas de parámetros de cada nivel están en
`lista(nivel, c)`, `LISTA_INICIAL` y `LISTA_AJUSTE_NORMAL`; la navegación (nivel, índice, parada) vive en
`dev_state[id]`. Los ajustes del usuario se guardan en el propio componente (`sp`, `pvm` y las claves de `PARAMS`,
`CONMUTAN`, `OPCIONES` y `ENTEROS`) y `restaurar` los borra para volver a los valores de fábrica.
Al colocarlo se añaden a su derecha el contacto NA «1-2» y el símbolo `CONT_SUB`.
"""
import math
from dispositivos import Dispositivo, registrar

TYPE = "E5CN"
PV = 25.0                    # temperatura medida si no hay entrada analógica asignada (°C)
HISTERESIS = 1.0             # °C (valor de fábrica)
SP_MIN, SP_MAX = -200.0, 2300.0   # margen de todos los sensores (de -99,9 a 999,9 se ve con un decimal; fuera, sin decimal)
# Rango de medida de cada tipo de entrada (`in-t`, 0 a 25): (mínimo, máximo). 23 es la entrada analógica (10-50 mV).
RANGO_ENTRADA = {0: (-200, 850), 1: (-199.9, 500.0), 2: (0.0, 100.0), 3: (-199.9, 500.0), 4: (0.0, 100.0),
                 5: (-200, 1300), 6: (-20.0, 500.0), 7: (-100, 850), 8: (-20.0, 400.0), 9: (-200, 400),
                 10: (-199.9, 400.0), 11: (-200, 600), 12: (-100, 850), 13: (-200, 400), 14: (-199.9, 400.0),
                 15: (-200, 1300), 16: (0, 1700), 17: (0, 1700), 18: (100, 1800), 19: (0, 90), 20: (0, 120),
                 21: (0, 165), 22: (0, 260), 23: (0, 100), 24: (0, 2300), 25: (0, 1300)}
SP_DEFECTO = 0.0


def siguiente(estado, pv, sp, hys=HISTERESIS, directa=False):
    """Salida de control tras comparar PV con SP (ON/OFF con histéresis).
    Acción inversa (calefacción): conecta con PV <= SP - hys y desconecta con PV >= SP.
    Acción directa (refrigeración): conecta con PV >= SP y desconecta con PV <= SP - hys."""
    pv, sp, hys = round(pv * 10), round(sp * 10), round(hys * 10)       # en décimas, sin errores de redondeo
    if pv >= sp:
        return bool(directa)
    if pv <= sp - hys:
        return not directa
    return estado


# --- parámetros de los niveles -------------------------------------------------------------------------------------
# clave: (nombre en la pantalla, mínimo, máximo, valor de fábrica)
PARAMS = {"hys": ("hys", 0.1, 999.9, HISTERESIS), "sprt": ("sprt", 0.0, 999.9, 0.0),
          "slh": ("sl-h", 0.0, SP_MAX, SP_MAX), "sll": ("sl-l", SP_MIN, 0.0, SP_MIN),
          "al1": ("al-1", -99.9, 999.9, 0.0), "al2": ("al-2", -99.9, 999.9, 0.0),
          "al1h": ("al1h", -99.9, 999.9, 0.0), "al1l": ("al1l", -99.9, 999.9, 0.0),
          "al2h": ("al2h", -99.9, 999.9, 0.0), "al2l": ("al2l", -99.9, 999.9, 0.0),
          "alh1": ("alh1", 0.1, 999.9, 0.2), "alh2": ("alh2", 0.1, 999.9, 0.2),         # histéresis de alarma
          # nivel de ajuste (los que el esquema del fabricante muestra siempre): clave: (nombre, mín., máx., fábrica)
          "hb1": ("hb1", 0.0, 50.0, 0.0), "oc1": ("oc1", 0.1, 50.0, 50.0), "hs1": ("hs1", 0.1, 50.0, 50.0),
          "hb2": ("hb2", 0.0, 50.0, 0.0), "oc2": ("oc2", 0.1, 50.0, 50.0), "hs2": ("hs2", 0.1, 50.0, 50.0),
          "ins": ("ins", -199.9, 999.9, 0.0), "ofr": ("of-r", 0.0, 100.0, 50.0),
          "mvs": ("mv-s", -5.0, 105.0, 0.0), "mve": ("mv-e", -5.0, 105.0, 0.0),
          "orl": ("orl", 0.0, 100.0, 0.0), "sqrp": ("sqrp", 0.0, 100.0, 0.0),
          # nivel de ajuste según el tipo de control
          "cdb": ("c-db", -19.9, 99.9, 0.0), "chys": ("chys", 0.1, 999.9, 1.0),                   # calor/frío: banda muerta y histéresis de frío
          "p": ("p", 0.1, 999.9, 8.0), "i": ("i", 0.0, 3999.0, 233.0), "d": ("d", 0.0, 3999.0, 40.0),   # PID
          "csc": ("c-sc", 0.01, 99.99, 1.0),                                                       # coeficiente de frío
          "olh": ("ol-h", -4.9, 105.0, 105.0), "oll": ("ol-l", -105.0, 104.9, -5.0)}               # límites de la salida (%)
SIN_DECIMALES = frozenset({"i", "d"})                     # se muestran como enteros
DOS_DECIMALES = frozenset({"csc"})                        # 0,01 a 99,99
ALARMAS_DOBLES = (1, 4, 5)       # tipos de alarma con dos valores (límite superior e inferior): AL1H/AL1L en vez de AL-1
ENTERAS = frozenset({"slh", "sll", "i", "d"})                         # van de 1 en 1 (y más deprisa al mantener)
# Parámetros que alternan entre dos valores con ▲/▼ (0 o 1 guardado en el componente; clave: valor de fábrica).
CONMUTAN = {"du": 0, "cntl": 0, "shc": 0, "st": 1, "orev": 0, "rs": 0, "cmwt": 0}
# Parámetros con una lista de opciones (▲ siguiente, ▼ anterior, sin dar la vuelta): clave: opciones. `PtRN`: oFF, StoP, CoNt.
OPCIONES = {"ptrn": 3, "at": 3}
# Parámetros enteros: clave: (mínimo, máximo, valor de fábrica). No afectan a la simulación.
ENTEROS = {"int": (0, 25, 5), "cp": (1, 20, 20), "ccp": (1, 20, 20), "alt1": (0, 13, 2), "alt2": (0, 13, 2)}
TIPO_ENTRADA = (0, 25)
NIVELES = ("op", "aj", "ini")
# Nivel de ajuste: los parámetros sin sombrear del esquema del fabricante (los sombreados dependen del tipo de control o de
# funciones que no simulamos) más `hys`, que sí se usa en ON/OFF. `l.Adj` solo se ve al entrar: el bucle lo salta.
# Nivel de ajuste según el control (CNTL) y el modo (S-HC):
LISTA_AJUSTE_NORMAL = {(False, False): ["ladj", "ins", "hys", "sprt"],                                         # ON/OFF estándar
                       (False, True): ["ladj", "ins", "cdb", "hys", "chys", "sprt"],                           # ON/OFF calor/frío
                       (True, False): ["ladj", "at", "ins", "p", "i", "d", "sprt"],                                  # PID estándar
                       (True, True): ["ladj", "at", "ins", "p", "i", "d", "csc", "cdb", "sprt", "olh", "oll", "orl"]}  # PID calor/frío
LISTA_AJUSTE = LISTA_AJUSTE_NORMAL[(False, False)]
# Orden del nivel inicial en el aparato real.
LISTA_INICIAL = ["int", "du", "slh", "sll", "cntl", "shc", "st", "ptrn", "cp", "ccp", "orev", "alt1", "alh1", "alt2", "alh2"]
UNIDAD = frozenset({"pv", "spm", "hys", "slh", "sll", "al1", "al2", "al1h", "al1l", "al2h", "al2l", "ins", "ofr", "sprt", "alh1", "alh2", "cdb", "chys"})      # parámetros con el indicador °C encendido
DESCRIPCION = {
    "pv": "PV: Temperatura medida / SV: Consigna de temperatura",
    "ladj": "L.Adj: Nivel de ajuste (solo se muestra al entrar)",
    "at": "AT: Ejecutar/cancelar el auto-tuning (oFF, At-2 o At-1)",
    "cmwt": "CMWt: Escritura por comunicaciones (oFF u oN)",
    "hb1": "Hb1: Detección de rotura del calefactor 1 (A)",
    "oc1": "oC1: Detección de sobrecorriente del calefactor 1 (A)",
    "hb2": "Hb2: Detección de rotura del calefactor 2 (A)",
    "oc2": "oC2: Detección de sobrecorriente del calefactor 2 (A)",
    "hs1": "HS1: Alarma HS 1 (corriente de fuga, A)",
    "hs2": "HS2: Alarma HS 2 (corriente de fuga, A)",
    "cdb": "C-db: Banda muerta calor/frío",
    "chys": "CHYS: Histéresis de la salida de frío",
    "p": "P: Banda proporcional", "i": "I: Tiempo de integral (s)", "d": "d: Tiempo de derivada (s)",
    "csc": "C-SC: Coeficiente de frío",
    "olh": "oL-H: Límite superior de la salida de control (%)",
    "oll": "oL-L: Límite inferior de la salida de control (%)",
    "ins": "InS: Desplazamiento de la temperatura de entrada (se suma al PV)",
    "ofr": "oF-r: Valor de reset manual",
    "mvs": "MV-S: Salida (MV) con el control parado",
    "mve": "MV-E: Salida (MV) con error de PV",
    "sprt": "SPRT: Rampa de SV en °C por minuto (oFF = sin rampa)",
    "orl": "oRL: Límite de velocidad de cambio de la salida (MV)",
    "sqrp": "SqrP: Punto de corte bajo de la raíz cuadrada",
    "alh1": "ALH1: Histéresis de la alarma 1",
    "alh2": "ALH2: Histéresis de la alarma 2",
    "al1": "AL-1: Valor de alarma 1",
    "al2": "AL-2: Valor de alarma 2",
    "al1h": "AL1H: Valor de alarma 1, límite superior",
    "al1l": "AL1L: Valor de alarma 1, límite inferior",
    "al2h": "AL2H: Valor de alarma 2, límite superior",
    "al2l": "AL2L: Valor de alarma 2, límite inferior",
    "rs": "r-S: Marcha o paro del control (RUN / StoP)",
    "spm": "SV-M: consigna durante la rampa de SV",
    "hys": "HYS: histéresis del control ON/OFF",
    "int": "IN-t: Tipo de entrada (0 a 25; 2 Pt100, 6 termopar K)",
    "du": "d-U: Unidad de temperatura (ºC o ºF)",
    "slh": "SL-H: Límite superior de la consigna de temperatura (SV)",
    "sll": "SL-L: Límite inferior de la consigna de temperatura (SV)",
    "cntl": "CNTL: Tipo de control (todo/nada, ON/OFF o PID)",
    "shc": "S-HC: Tipo control (estándar o calor/frío)",
    "st": "St: Autocalibración",
    "ptrn": "PtRN: Patrón de programa",
    "cp": "CP: Periodo de control (calor), en segundos",
    "ccp": "C-CP: Periodo de control (frío), en segundos",
    "orev": "oREV: Operación: Inversa (calor) / Directa (frío)",
    "alt1": "ALt1: Tipo de alarma 1",
    "alt2": "ALt2: Tipo de alarma 2"}


# Tipos de entrada que miden en grados enteros (sin decimales en ninguna temperatura); el resto miden con 0,1 °C.
ENTEROS_SENSOR = frozenset({0, 5, 7, 9, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25})
TEMPS = UNIDAD - {"pv", "spm", "ofr"}               # parámetros en grados (excepto los de la consigna, que se tratan aparte)


def decimales(c):
    """¿El sensor elegido mide con un decimal (0,1 °C)? Si no, todas las temperaturas van de grado en grado."""
    return tipo_entrada(c) not in ENTEROS_SENSOR


def paso_minimo(c):
    return 0.1 if decimales(c) else 1.0


def rango_sensor(c):
    """(mínimo, máximo) de medida del tipo de entrada elegido."""
    return tuple(float(v) for v in RANGO_ENTRADA[tipo_entrada(c)])


def rango(c, clave):
    """(mínimo, máximo, valor de fábrica) de un parámetro numérico. `SL-H` y `SL-L` dependen del sensor: por defecto valen
    los extremos de su rango de medida; `SL-H` se mueve de 0 (o el mínimo del sensor) al máximo y `SL-L` del mínimo a 0."""
    smin, smax = rango_sensor(c)
    if clave == "slh":
        return max(0.0, smin), smax, smax
    if clave == "sll":
        return smin, (min(0.0, smax) if smin <= 0 else smax), smin
    _, lo, hi, de = PARAMS[clave]
    if clave == "oll" and conmutado(c, "shc"):
        de = -105.0                                       # calor/frío: de -105,0 a 104,9
    if clave in TEMPS and not decimales(c):           # grados enteros: -99,9 -> -99 y el mínimo de 0,1 pasa a 1
        lo, hi = math.ceil(lo), math.floor(hi)
        if clave in ("hys", "alh1", "alh2"):
            lo = 1
        de = float(round(de)) if de >= 1 or de == 0 else 1.0
    return float(lo), float(hi), de


def num(c, clave):
    """Valor numérico de un parámetro (con un decimal), dentro de su rango."""
    lo, hi, de = rango(c, clave)
    d = 2 if clave in DOS_DECIMALES else 1 if (decimales(c) or clave not in TEMPS and clave not in ("slh", "sll")) else 0
    try:
        return round(max(lo, min(hi, float(c.get(clave, de)))), d)
    except (TypeError, ValueError):
        return de


def entero(c, k):
    """Valor de un parámetro entero (`in-t`, `CP`, `C-CP`, `ALt1`) dentro de su rango."""
    lo, hi, de = ENTEROS[k]
    try:
        return max(lo, min(hi, int(c.get(k, de))))
    except (TypeError, ValueError):
        return de


def tipo_entrada(c):
    return entero(c, "int")


def opcion(c, k):
    """Índice de la opción elegida (0 = la primera, la de fábrica)."""
    try:
        return max(0, min(OPCIONES[k] - 1, int(c.get(k, 0))))
    except (TypeError, ValueError):
        return 0


def conmutado(c, k):
    """0 o 1 de un parámetro que alterna entre dos valores."""
    return 1 if c.get(k, CONMUTAN[k]) else 0


def fahrenheit(c):
    return bool(conmutado(c, "du"))


def pid(c):
    return bool(conmutado(c, "cntl"))


def parado(live, c):
    """¿Control parado? Con `r-S` en StoP o mientras se está en el nivel de selección inicial."""
    return bool(conmutado(c, "rs") or live.dev_state.get(c["id"], {}).get("stop"))


def directa(c):
    """¿Acción directa (refrigeración)? De fábrica es inversa (calefacción)."""
    return bool(conmutado(c, "orev"))


def sp_min(c):
    return min(num(c, "sll"), num(c, "slh") - paso_minimo(c))


def sp_max(c):
    return max(num(c, "slh"), num(c, "sll") + paso_minimo(c))


def sp_of(c):
    """Valor de consigna (°C, con un decimal) dentro de los límites de SP."""
    try:
        v = round(max(SP_MIN, min(SP_MAX, float(c.get("sp", SP_DEFECTO)))), 1)
    except (TypeError, ValueError):
        v = SP_DEFECTO
    return round(max(sp_min(c), min(sp_max(c), v)), 1 if decimales(c) else 0)


def rampa(c):
    return num(c, "sprt") > 0


def nav(live, c):
    """Estado de navegación del frontal: nivel, índice de parámetro y control parado."""
    st = live.dev_state.setdefault(c["id"], {})
    st.setdefault("nivel", "op")
    st.setdefault("idx", 0)
    return st


def visible(k, c):
    """`ALt2` desaparece con calor/frío. `CP` solo con control PID; `St` con PID y `S-HC` estándar; `C-CP` con PID y calor/frío (`S-HC` = H-C)."""
    if k == "cp":
        return pid(c)
    if k == "st":
        return pid(c) and not conmutado(c, "shc")
    if k in ("alt2", "alh2", "al2", "al2h", "al2l") and conmutado(c, "shc"):   # con calor/frío no hay alarma 2
        return False
    if k in ("al1", "al2"):               # con los tipos 1, 4 y 5 hay dos valores (superior e inferior) en lugar de uno
        return entero(c, "alt" + k[-1]) not in ALARMAS_DOBLES
    if k in ("al1h", "al1l", "al2h", "al2l"):
        return entero(c, "alt" + k[2]) in ALARMAS_DOBLES
    if k == "ccp":
        return pid(c) and bool(conmutado(c, "shc"))
    return True


def lista_ajuste(c):
    return LISTA_AJUSTE_NORMAL[(pid(c), bool(conmutado(c, "shc")))]


def lista(nivel, c):
    if nivel == "op":
        return [k for k in ["pv"] + (["spm"] if rampa(c) else []) + ["rs", "al1", "al1h", "al1l", "al2", "al2h", "al2l"] if visible(k, c)]
    return lista_ajuste(c) if nivel == "aj" else [k for k in LISTA_INICIAL if visible(k, c)]


def parametro(live, c):
    """Clave del parámetro que se muestra ahora."""
    st = nav(live, c)
    ls = lista(st["nivel"], c)
    return ls[st["idx"] % len(ls)]


def sp_efectivo(live, c):
    """SP con que controla: durante una rampa, el `sp-m`."""
    if not rampa(c):
        return sp_of(c)
    st = live.dev_state.get(c["id"], {})
    return round(max(sp_min(c), min(sp_max(c), st.get("spm", sp_of(c)))), 1 if decimales(c) else 0)


def pulsa_modo(live, c):
    """Tecla de modo: siguiente parámetro del nivel; el último vuelve al primero."""
    st = nav(live, c)
    n = len(lista(st["nivel"], c))
    st["idx"] = st["idx"] + 1
    if st["idx"] >= n:
        st["idx"] = 1 if st["nivel"] == "aj" else 0        # en ajuste, `l.Adj` solo sale al entrar: el bucle vuelve a `at`


def retrocede_modo(live, c):
    """Tecla de modo mantenida: parámetro anterior; desde el primero vuelve al último (en ajuste, `L.Adj` solo sale al entrar)."""
    st = nav(live, c)
    n = len(lista(st["nivel"], c))
    st["idx"] -= 1
    if st["idx"] < (1 if st["nivel"] == "aj" else 0):       # en ajuste no se vuelve a `l.Adj`
        st["idx"] = n - 1


def cambia_nivel(live, c, nivel):
    st = nav(live, c)
    st["nivel"], st["idx"] = nivel, 0
    st["stop"] = nivel == "ini"          # en el nivel inicial el control está parado
    if nivel == "ini":
        st["out1"] = False
    live._settle()


def nivel_mantenida(live, c, segundos, consumido):
    """La tecla de nivel lleva `segundos` pulsada. Devuelve True si ya ha hecho su cambio (hasta soltar).
    Desde operación o ajuste, pasados 3 s entra en el nivel inicial (entre 1 y 3 s la pantalla parpadea y, si se suelta,
    no pasa nada). (De inicial a operación lo hace la ventana: enciende todos los indicadores 1 s antes.)"""
    st = nav(live, c)
    if consumido:
        return True
    if segundos >= 3.0 and st["nivel"] in ("op", "aj"):
        cambia_nivel(live, c, "ini")
        return True
    return False


def nivel_soltada(live, c, segundos, consumido):
    """Al soltar la tecla de nivel: una pulsación corta (menos de 1 s) alterna entre operación y ajuste."""
    st = nav(live, c)
    if not consumido and segundos < 1.0 and st["nivel"] in ("op", "aj"):
        cambia_nivel(live, c, "aj" if st["nivel"] == "op" else "op")


def ajusta(live, c, signo, paso):
    """▲ (signo 1) o ▼ (-1) en el parámetro mostrado. Devuelve True si algo cambió."""
    k = parametro(live, c)
    antes = dict(c)
    if k == "pv":
        if not decimales(c):                  # grados enteros: paso 1, 5 o 10 según el tiempo pulsado
            paso = 1 if paso <= 0.1 else 5 if paso < 1.0 else 10
        c["sp"] = round(max(sp_min(c), min(sp_max(c), sp_of(c) + signo * paso)), 1 if decimales(c) else 0)
    elif k in CONMUTAN:
        c[k] = 1 - conmutado(c, k)
    elif k in OPCIONES:
        c[k] = max(0, min(OPCIONES[k] - 1, opcion(c, k) + signo))
    elif k in ENTEROS:
        lo, hi, _d = ENTEROS[k]
        c[k] = max(lo, min(hi, entero(c, k) + signo))
        if k == "int" and c[k] != antes.get(k, ENTEROS[k][2]):      # otro sensor: SL-H y SL-L vuelven a los extremos de su rango
            c.pop("slh", None); c.pop("sll", None)
            c["sp"] = sp_of(c)
    elif k in PARAMS:
        lo, hi, _d = rango(c, k)
        if k in ENTERAS or (k in TEMPS and not decimales(c)):                      # límites en grados enteros: paso 1, 5 o 10 según el tiempo pulsado
            paso = 1 if paso <= 0.1 else 5 if paso < 1.0 else 10
            c[k] = float(round(max(lo, min(hi, num(c, k) + signo * paso))))
        elif k in DOS_DECIMALES:              # 0,01 / 0,05 / 0,1 según el tiempo pulsado
            c[k] = round(max(lo, min(hi, num(c, k) + signo * paso / 10)), 2)
        else:
            c[k] = round(max(lo, min(hi, num(c, k) + signo * paso)), 1)
        if k == "olh":
            c[k] = max(c[k], num(c, "oll") + 0.1)
        elif k == "oll":
            c[k] = min(c[k], num(c, "olh") - 0.1)
        if k == "slh":
            c[k] = max(c[k], num(c, "sll") + paso_minimo(c)) if c[k] <= num(c, "sll") else c[k]
        elif k == "sll":
            c[k] = min(c[k], num(c, "slh") - paso_minimo(c))
        if k in ("slh", "sll"):
            c["sp"] = sp_of(c)
    else:
        return False
    live._settle()
    return c != antes


def pv_of(live, c):
    """Temperatura medida (PV): la que llega por la entrada analógica Modbus asignada a este controlador o, si no hay
    servidor, la fijada a mano en la ventana (25 °C por defecto)."""
    v = getattr(live, "analogicas", {}).get(c.get("label"))
    base = c.get("pvm", PV) if v is None else v                      # sin entrada analógica: la fijada a mano en la ventana (`pvm`)
    try:
        base = float(base)
    except (TypeError, ValueError):
        base = PV
    return round(base + num(c, "ins"), 1 if decimales(c) else 0)      # + desplazamiento de la entrada (`InS`)


# Alarmas (tipos 0 a 11; el 12 y el 13 se pueden elegir pero no hacen nada).
SIN_ALARMA = frozenset({0, 12, 13})
CON_STANDBY = frozenset({5, 6, 7, 10, 11})          # secuencia de standby: no alarma hasta salir una vez de la zona de alarma


def umbrales(c, n, sp):
    """(superior, inferior) de la alarma n (1 o 2) en °C; None si el tipo no usa ese límite."""
    t = entero(c, f"alt{n}")
    if t in (1, 4, 5):
        return sp + num(c, f"al{n}h"), sp - num(c, f"al{n}l")
    v = num(c, f"al{n}")
    if t in (2, 6):
        return sp + v, None
    if t in (3, 7):
        return None, sp - v
    if t in (8, 10):
        return v, None
    if t in (9, 11):
        return None, v
    return None, None


def alarma_cond(t, pv, hi, lo, hys=0.0, previa=False):
    """¿Cumple PV la condición de la alarma de tipo t? Con histéresis: una vez activa sigue hasta salir de la zona `hys`."""
    if t in SIN_ALARMA:
        return False
    h = hys if previa else 0.0
    if t == 4:                                          # dentro del rango
        return lo - h < pv < hi + h if hi is not None and lo is not None else False
    sup = hi is not None and (pv >= hi if not previa else pv > hi - hys)
    inf = lo is not None and (pv <= lo if not previa else pv < lo + hys)
    return bool(sup or inf)


def alarma(live, c, n):
    """¿Está activa la alarma n (1 o 2)? (la 2 no existe con S-HC = H-C)."""
    return bool(alimentado(c, live) and live.dev_state.get(c["id"], {}).get(f"al{n}", False))


def _alarmas(sim, c, st):
    """Actualiza las alarmas 1 y 2 (y su secuencia de standby) con el PV y el SP actuales."""
    sp, pv = sp_efectivo(sim, c), pv_of(sim, c)
    fuente = c.get("label") in getattr(sim, "analogicas", {})
    if st.get("fuente") != fuente:                      # llega (o se pierde) la lectura del sensor: se rearma el standby,
        st["fuente"] = fuente                           # como si el aparato arrancase midiendo ese valor y no los 25 °C por defecto
        st.pop("firma1", None); st.pop("firma2", None)
    for n in (1, 2):
        t = entero(c, f"alt{n}")
        if n == 2 and not visible("alt2", c):
            t = 0
        hi, lo = umbrales(c, n, sp)
        hys = 0.0 if t in ALARMAS_DOBLES else num(c, f"alh{n}")       # los tipos de dos niveles (1, 4, 5) no llevan histéresis
        firma = (t, num(c, f"al{n}"), num(c, f"al{n}h"), num(c, f"al{n}l"))                   # al cambiar el tipo o los valores de la alarma se reinicia el standby (el SV no)
        if st.get(f"firma{n}") != firma:
            st[f"firma{n}"], st[f"std{n}"] = firma, True
        crudo = alarma_cond(t, pv, hi, lo)              # condición sin histéresis
        if st.get(f"std{n}", True) and t in CON_STANDBY:
            if crudo:
                st[f"al{n}"] = False
                continue
            st[f"std{n}"] = False
        st[f"std{n}"] = False
        st[f"al{n}"] = alarma_cond(t, pv, hi, lo, hys, st.get(f"al{n}", False)) or crudo


def alimentado(c, live):
    """¿Hay tensión entre 9 y 10? Sin ella la pantalla está apagada y las teclas no actúan."""
    return bool(live is not None and live.last.energized.get(c["id"]))


PT100_TIPOS = frozenset({0, 1, 2, 3, 4})                       # in-t: Pt100 y JPt100
TERMOPAR_TIPOS = frozenset(set(range(5, 19)) | {24, 25})        # in-t: termopares K, J, T, E, L, U, N, R, S, B, W y PL II


def sensor_conectado(live, c):
    """Sensor cableado a la entrada (bornas 3, 4 y 5): None si no hay ninguna sonda o termopar tocando esas bornas; `"pt"` (PT100 entre la 3 y la 4, con la 4 y la 5 unidas),
    `"tc"` (termopar con «-» en la 4 y «+» en la 5) o `"mal"` (cableado incorrecto: polaridad, bornas equivocadas...)."""
    nets = getattr(live, "dev_nets", {}).get(c["id"])
    if not nets or len(nets) < 5:
        return None
    n3, n4, n5 = nets[2], nets[3], nets[4]
    toca = [(sc, sn) for sc, sn in getattr(live, "sensors", []) if set(sn) & {n3, n4, n5}]
    if not toca:
        return None
    for sc, sn in toca:
        if sc["type"] == "PT100" and n4 == n5 and n3 != n4 and set(sn) == {n3, n4}:       # A en la 3 y B en la 4 con la 4 y la 5 unidas
            return "pt"
        if sc["type"] == "TERMOPAR" and n4 != n5 and tuple(sn) == (n4, n5):
            return "tc"
    return "mal"


def error_sensor(live, c):
    """¿Falla la entrada? El aparato muestra `S.Err` y no controla si no hay ningún sensor cableado a las bornas 3-4-5, si
    está mal cableado o si no corresponde al tipo de entrada `in-t`. (La temperatura en sí la dan Modbus o la ventana.)"""
    k = sensor_conectado(live, c)
    if k is None:
        return True
    t = tipo_entrada(c)
    return not ((k == "pt" and t in PT100_TIPOS) or (k == "tc" and t in TERMOPAR_TIPOS))


def salida_1(live, c):
    """Estado de la salida de control 1 (relé) en la simulación `live`."""
    return bool(alimentado(c, live) and live.dev_state.get(c["id"], {}).get("out1", False))


@registrar(TYPE)
class E5CN(Dispositivo):
    ventana = "devices.e5cn_win:E5CNWindow"

    def acompanantes(self, c):
        return [("CONT_NO", 260, 0, ["1", "2"]), ("CONT_SUB", 460, 0, ["8", "7", "6"])]

    def salida(self, sim, c, en):
        st = sim.dev_state.setdefault(c["id"], {})
        if not en:                                   # sin alimentación: todo vuelve al estado de encendido
            st["out1"], st["nivel"], st["idx"], st["stop"] = False, "op", 0, False
            st.pop("spm", None)
            st["al1"] = st["al2"] = False
            st.pop("firma1", None); st.pop("firma2", None)          # al alimentar se rearma el standby
        elif error_sensor(sim, c):
            st["out1"] = False                                      # entrada con error (S.Err): sin control ni alarmas
            st["al1"] = st["al2"] = False
            st.pop("firma1", None); st.pop("firma2", None)
        elif parado(sim, c):
            st["out1"] = False
            if st.get("stop"):                                      # nivel inicial: control y alarmas paradas
                st["al1"] = st["al2"] = False
                st.pop("firma1", None); st.pop("firma2", None)
            else:
                _alarmas(sim, c, st)
        else:
            _alarmas(sim, c, st)
            st["out1"] = siguiente(st.get("out1", False), pv_of(sim, c), sp_efectivo(sim, c), num(c, "hys"),
                                   directa(c))
        return st["out1"]

    def paso(self, sim, c, en, dt):
        """Rampa de SP: `sp-m` se acerca al SP a `sprt` °C por minuto (empieza en PV al alimentar)."""
        st = sim.dev_state.setdefault(c["id"], {})
        if not en or not rampa(c):
            st.pop("spm", None)
            return
        sp, v = sp_of(c), st.get("spm")
        if v is None:
            v = pv_of(sim, c) if not st.get("stop") else sp
        d = num(c, "sprt") * dt / 60.0
        v = min(sp, v + d) if v < sp else max(sp, v - d)
        st["spm"] = v

    def etapa(self, sim, c, en):
        r = self.salida(sim, c, en)
        st = sim.dev_state.get(c["id"], {})
        return r, r, bool(en and st.get("al1")), bool(en and st.get("al2"))

    def subs(self, sim, c, cont=None):
        """(contacto izquierdo = borna 7, derecho = borna 6) del símbolo de salidas auxiliares: SUB1 y SUB2 (alarmas 1 y 2)."""
        s = sim.dev_etapa.get(c["id"]) or (False, False, False, False)
        return bool(s[2]), bool(s[3])

    def contacto(self, sim, c, contacto):
        """Un solo relé de control: lo siguen los contactos NA con su etiqueta (los SUB1/SUB2 son el símbolo `CONT_SUB`)."""
        s = sim.dev_etapa.get(c["id"]) or (False, False)
        return bool(s[0])

    def texto(self, c, live=None):
        d = 1 if decimales(c) else 0
        sv = f"SV {sp_of(c) if not live else sp_efectivo(live, c):.{d}f} °C"
        if live and error_sensor(live, c):
            return f"{sv}\nPV S.Err"
        return sv if not live else f"{sv}\nPV {pv_of(live, c):.{d}f} °C"          # el SV siempre debajo de la designación; al simular aparece el PV

    def indicadores(self, live, c):
        return [("OUT1", salida_1(live, c), False), ("SUB1", alarma(live, c, 1), False), ("SUB2", alarma(live, c, 2), False)]


def restaurar(live, c):
    """Restablece los valores de fábrica: borra toda la configuración del usuario (consigna y parámetros) y vuelve al
    nivel de operación. El resto del componente (posición, etiqueta…) no cambia."""
    for k in list(PARAMS) + list(CONMUTAN) + list(OPCIONES) + list(ENTEROS) + ["sp"]:
        c.pop(k, None)
    live.dev_state.pop(c["id"], None)
    nav(live, c)
    live._settle()
