"""Controlador de pesaje para células de carga (doble pantalla de 5 cifras, 3 relés y una entrada de conmutación).

Bornas (según su manual):
  20, 19  alimentación (10-28 V CC o 85-265 V CA)
  3, 4    entrada de conmutación DI (borna 3 = DI-, borna 4 = DI+): al unirlas se ejecuta la acción elegida en `109.di`
  8, 7, 6, 5  células de carga (S+, S-, E-, E+): el peso no se mide aquí, llega por una entrada analógica Modbus en gramos
          (un registro de 16 bits con signo) o, sin servidor, del valor manual `pesom` de la ventana
  17-18-16, 14-15-13  salidas OUT1 y OUT2 (17 y 14 comunes): contactos conmutados (18 y 15 en reposo, 16 y 13 accionados)
  11-12   salida OUT3: contacto NA
  10, 9   salida analógica (C6): con `601.AS` = 1 (tensión) y un dato en `600.At`, la borna 10 da de `607.VL` a `608.Vh`
          (de fábrica 0 a 10 V) cuando el dato va de `603.Ai` a `602.Ax`; la 9 es su común
Simulado: peso bruto y neto (cero y tara, desde las teclas y desde DI), unidad y punto decimal, valor de índice, los
tres relés (modos alto, bajo, dentro y fuera de rango, con diferencia de retorno y retardo de desactivación) y la salida de
tensión. Los menús C1 a C9 se recorren con todos sus parámetros, pero los de los grupos 4, 5, 6 (salvo la tensión) y 9 no hacen
nada. La unidad
elegida (`105.uN`, de fábrica KG) es solo el rótulo de la pantalla: no convierte el valor. Los ajustes del usuario se guardan en el
componente con el prefijo `w_`; `zero_g` y `tare_g` son el cero y la tara guardados (CZEro y SPEEL).
"""
from dispositivos import Dispositivo, registrar

TYPE = "WCTRL"
CONTADORES = 5                                   # cifras de cada pantalla
MIN_VISIBLE, MAX_VISIBLE = -9999, 99999

# --- parámetros -----------------------------------------------------------------------------------------------
# opción: lista de (valor, texto de 5 cifras); número: (mínimo, máximo, decimales o "bi", valor de fábrica)
SI_NO = [(0, "   No"), (1, "  YES")]
AVISO_S = 3.0                                          # segundos que se ve el aviso AL.PEL
ALARMAS = {"oL": (" ALoL", 2), "PEL": ("ALPEL", 1)}   # AL.oL y AL.PEL: el punto va tras la L
CERO_CELULA, SENS_CELULA = 145.0, 13.35               # lectura con 0 g y cuentas por gramo (100 g -> 1480)
UNIDADES = [(0, " NoNE"), (1, "    G"), (2, "   KG"), (3, "    t"), (4, "    N"), (5, "   pa"), (6, "  Kpa"), (7, "  Mpa"),
            (8, "   NM"), (9, "   KN")]
TEXTO_UNIDAD = {0: "", 1: "g", 2: "kg", 3: "t", 4: "N", 5: "Pa", 6: "kPa", 7: "MPa", 8: "N·m", 9: "kN"}
SEGUNDA = [(0, "GroSS"), (1, " pEAK"), (2, " uNit"), (3, " out1"), (4, " out2"), (5, " out3")]
MODOS_RELE = [(0, " NoNE"), (1, " hiGh"), (2, "  LoW"), (3, "iNraN"), (4, "outrN")]
DATOS_RELE = [(0, "GroSS"), (1, "  NEt"), (2, " pEAK")]
ACCIONES_TARA = [("tPEEL", "tp"), ("SPEEL", "sp"), ("CPEEL", "cp")]
ACCION_DI = [(0, " NoNE"), (1, "tPEEL"), (2, "SPEEL"), (3, "CPEEL"), (4, "SZEro"), (5, "CZEro"), (6, "rEMAX")]
CLOSE_OPEN = [(0, "CLoSE"), (1, " oPEN")]                    # 0 desactivado (Close), 1 activado (Open)
INTERRUPTOR = [(0, "    0"), (1, "    1")]                  # 0 desactivado, 1 activado


def _num_opts(*vals, sufijo=""):
    return [(v, (str(v) + sufijo).rjust(5)) for v in vals]


PARAMS = {
    # C1.SyS
    "sp": ("opt", _num_opts(10, 40, 640, 1280, sufijo="h"), 40), "ga": ("opt", _num_opts(1, 2, 64, 128, sufijo="b"), 128),
    "me": ("opt", _num_opts(1, 3, 5, 9), 3), "av": ("num", 1, 50, 0, 3),
    "ds": ("opt", SEGUNDA, 2), "un": ("opt", UNIDADES, 2), "bi": ("opt", [(i, f"    {i}") for i in range(5)], 1),
    "dv": ("opt", _num_opts(1, 2, 5, 10, 20, 50, 100), 1), "dm": ("num", 0, 9999, 0, 0), "ro": ("num", 0, 99999, "bi", 99999), "di": ("opt", ACCION_DI, 4),
    "mz": ("num", 0, 50000, "bi", 50), "mn": ("num", 0.0, 5.0, 3, 0.5), "br": ("opt", [(i, f"   L{i}") for i in range(1, 9)], 5),
    "up": ("num", 0.02, 1.0, 3, 0.02), "bp": ("opt", SI_NO, 0), "fa": ("opt", SI_NO, 0),
    # C2.CAL
    "ze": ("ze",), "mo": ("opt", [(0, " Load"), (1, " data")], 0), "we": ("num", 0, 99999, "bi", 0),
    "ra": ("num", 10, 99999, "bi", 10000), "se": ("num", 0.010, 10.0, 3, 2.0), "re": ("num", 0.010, 10.0, 3, 5.0),
    "rv": ("num", 0.010, 2.000, 3, 1.000), "mq": ("opt", CLOSE_OPEN, 0), "mc": ("num", 0, 99999, "bi", 0),
    "mr": ("num", 0, 99, 0, 0),
    # C4.AdV
    "cv": ("num", 0, 10, 0, 0), "dz": ("num", 0, 50000, "bi", 0), "tv": ("num", 0, 50000, "bi", 0),
    "tc": ("num", 0.0, 2.0, 3, 0.2), "sv": ("opt", CLOSE_OPEN, 0), "zr": ("num", 0, 50000, "bi", 50000),
    "pz": ("opt", CLOSE_OPEN, 0), "pt": ("num", 0, 1800, 0, 10), "pr": ("num", 0, 50000, "bi", 50000),
    "az": ("opt", CLOSE_OPEN, 0), "at": ("num", 0.100, 9.999, 3, 0.100), "ar": ("num", 0.1, 50.0, 1, 1.0),
    "wr": ("num", 0, 5, 0, 0), "wt": ("num", 0.01, 9.999, 3, 1.0),
    # C5.CoN
    "ad": ("num", 1, 253, 0, 1), "bd": ("num", 0, 15, 0, 2), "vb": ("opt", [(0, " NoNE"), (1, " EvEN"), (2, "  odd")], 0),
    "so": ("opt", _num_opts(1, 2), 1), "as": ("opt", CLOSE_OPEN, 0), "af": ("num", 0, 9, 0, 2),
    # C6.aNa
    "aot": ("opt", [(0, " NoNE"), (1, "GroSS"), (2, "  NEt"), (3, " pEAK")], 2), "aos": ("opt", [(0, " Curr"), (1, " VoLt")], 0),
    "aax": ("num", 0, 99999, "bi", 5000), "aai": ("num", 0, 99999, "bi", 0), "aap": ("opt", [(0, " PLuS"), (1, "MiNuS")], 0),
    "acl": ("num", 0.0, 10.0, 2, 4.0), "ach": ("num", 10.0, 21.0, 2, 20.0), "avl": ("num", 0.0, 5.0, 2, 0.0),
    "avh": ("num", 5.0, 10.0, 2, 10.0),
    # C7.LoG
    "op": ("opt", INTERRUPTOR, 0), "pw": ("num", 0, 9999, 0, 0),
    # C9.iNF
    "ve": ("txt", " 3001", 1), "id": ("id",),
}
for _n in (1, 2, 3):
    PARAMS.update({f"m{_n}": ("opt", MODOS_RELE, 0), f"v{_n}": ("opt", DATOS_RELE, 1),
                   f"r{_n}": ("num", 0.0, 1.0, 3, 0.0), f"t{_n}": ("num", 0, 9999, 0, 0),
                   f"h{_n}": ("num", 0, 99999, "bi", 9000), f"l{_n}": ("num", 0, 99999, "bi", 1000)})

# Menús: (prompt, [(clave, código del parámetro)]). El prompt del parámetro son tres cifras y dos letras («104.ds»).
MENUS = [
    ("C1SyS", [("sp", "100SP"), ("ga", "101GA"), ("me", "102ME"), ("av", "103AU"), ("ds", "104ds"), ("un", "105uN"),
               ("bi", "106bi"), ("dv", "107dV"), ("dm", "108dM"), ("ro", "109ro"), ("di", "110di"), ("mz", "111M2"),
               ("mn", "112MN"), ("br", "113br"), ("up", "114uP"), ("bp", "115bp"), ("fa", "117FA")]),
    ("C2CAL", [("ze", "200ZE"), ("mo", "201Mo"), ("we", "202WE"), ("ra", "203rA"), ("se", "204SE"), ("re", "205rE"),
               ("rv", "206rV"), ("mq", "207mE"), ("mc", "208mC"), ("mr", "209Mr")]),
    ("C3rEL", [(f"{k}{n}", f"{300 + 6 * (n - 1) + i}{k}{n}".replace("l", "L").replace("v", "V"))
               for n in (1, 2, 3) for i, k in enumerate(("m", "v", "r", "t", "h", "l"))]),
    ("C4AdV", [("cv", "400CV"), ("dz", "401dZ"), ("tv", "402tV"), ("tc", "403tC"), ("sv", "404SV"), ("zr", "405Zr"),
               ("pz", "406PZ"), ("pt", "407Pt"), ("pr", "408Pr"), ("az", "409AZ"), ("at", "410At"), ("ar", "411Ar"),
               ("wr", "412Wr"), ("wt", "413Wt")]),
    ("C5CoN", [("ad", "500Ar"), ("bd", "501br"), ("vb", "502Vb"), ("so", "503so"), ("as", "504AS"), ("af", "505AF")]),
    ("C6aNa", [("aot", "600At"), ("aos", "601As"), ("aax", "602ax"), ("aai", "603ai"), ("aap", "604aP"), ("acl", "605CL"),
               ("ach", "606Ch"), ("avl", "607VL"), ("avh", "608Vh")]),
    ("C7LoG", [("op", "700oP"), ("pw", "701PW")]),
    ("C8FAC", []),
    ("C9iNF", [("ve", "900VE"), ("id", "901id")]),
]
SOLO_LOAD, SOLO_DATA = ("we",), ("ra", "se", "re", "rv")     # 202 solo se ve con 201.Mo = Load; 203 a 206, con 201.Mo = Data
SOLO_CORRIENTE, SOLO_TENSION = ("acl", "ach"), ("avl", "avh")   # 605 y 606 solo con 601.As = Curr; 607 y 608, con 601.As = Volt


def ocultos(c):
    """Parámetros que no se ven con los ajustes actuales: dependen de 201.Mo, de 504.AS (505 solo con Open) y de 601.As."""
    o = SOLO_LOAD if int(valor(c, "mo")) else SOLO_DATA
    o += ("af",) if not int(valor(c, "as")) else ()
    return o + (SOLO_TENSION if not int(valor(c, "aos")) else SOLO_CORRIENTE)


def lista_menu(c, mi):
    """Parámetros que se ven en un menú, sin los que los ajustes actuales ocultan."""
    lista = MENUS[mi][1]
    if MENUS[mi][0] not in ("C2CAL", "C5CoN", "C6aNa"):
        return lista
    oc = ocultos(c)
    return [x for x in lista if x[0] not in oc]


def hace_visible(k):
    """Ajustes (con prefijo w_) con los que se ve el parámetro `k`, para quien lo recorra desde fuera (pruebas)."""
    return {"w_mo": int(k in SOLO_DATA), "w_as": int(k == "af"), "w_aos": int(k in SOLO_TENSION)}




# --- valores configurados ---------------------------------------------------------------------------------------
def valor(c, k):
    """Valor de un parámetro: el del usuario o el de fábrica."""
    d = PARAMS[k][-1]
    return c.get("w_" + k, d)


def decimales(c, k=None):
    """Decimales con que se muestran los valores en pantalla (posición del punto decimal `106.bi`) o los del parámetro `k`."""
    if k is None or PARAMS[k][3] == "bi":
        return int(valor(c, "bi"))
    return PARAMS[k][3]


def unidad(c):
    return TEXTO_UNIDAD[int(valor(c, "un"))]


def texto_opcion(k, v):
    return next(t for x, t in PARAMS[k][1] if x == v)


def formato(v, dec):
    """(texto de 5 cifras, posición del punto o None). Con decimales rellena de ceros hasta el punto."""
    n = int(round(abs(v) * 10 ** dec))
    t = str(n).rjust(dec + 1, "0")
    if v < 0 and round(v * 10 ** dec) != 0:
        t = "-" + t
    return t[-CONTADORES:].rjust(CONTADORES), (CONTADORES - 1 - dec if dec else None)


# --- estado y peso ------------------------------------------------------------------------------------------------
def alimentado(c, live):
    return bool(live is not None and live.last.energized.get(c["id"]))


def est(live, c):
    """Estado de la simulación de este aparato (se crea al alimentarlo; el cero y la tara guardados vuelven)."""
    st = live.dev_state.get(c["id"])
    if st is None:
        st = live.dev_state[c["id"]] = dict(zero=c.get("zero_g", 0.0), tare=c.get("tare_g", 0.0), rel=[False] * 3, peak=None,
                                            espera=[0.0] * 3, di=False, t=0.0, aviso=None, pk_t=0.0, pk_max=None, pk_ref=None, m="med")
    return st


def celda_conectada(live, c):
    """¿Hay una célula de carga bien cableada a las bornas 5, 6, 7 y 8? RD (rojo) a la 5 (E+), BK (negro) a la 6 (E-), WH (blanco) a la 7
    (S-) y GN (verde) a la 8 (S+), cada una en su propia red."""
    nets = getattr(live, "dev_nets", {}).get(c["id"])
    if not nets or len(nets) < 8:
        return False
    cableado = (nets[7], nets[5], nets[6], nets[4])        # redes de las bornas 5, 7, 6 y 8: en el orden de la célula (RD, WH, BK, GN)
    return len(set(cableado)) == 4 and any(
        sc["type"] == "LOADCELL" and tuple(sn) == cableado for sc, sn in getattr(live, "sensors", []))


def peso_celula(live, c):
    """Lo que entrega la célula, en gramos: lo que da la entrada analógica o, sin servidor, el valor manual de la ventana."""
    v = live.analogicas.get(c.get("label"))
    return float(c.get("pesom", 0.0) if v is None else v)


def cuentas_celula(live, c):
    """Lectura interna del conversor para el peso aplicado, antes de calibrar: de fábrica 0 g da 145 y 100 g da 1480
    (la célula tiene un offset y una sensibilidad que el aparato desconoce hasta calibrarlo)."""
    return float(c.get("cel0", CERO_CELULA)) + float(c.get("celk", SENS_CELULA)) * peso_celula(live, c)


def peso_bruto_g(live, c):
    """Valor que muestra el aparato sin cero ni tara: la lectura del conversor por el factor de calibración. De fábrica (rV = 1)
    no coincide con los gramos aplicados; el cero resta el offset y la calibración con pesa ajusta rV para que cuadre."""
    return cuentas_celula(live, c) * float(c.get("cal", 1.0))


def gramos(live, c, tipo):
    """Peso en gramos: 'raw' (sin cero), 'gross' (con cero), 'net' (con cero y tara) o 'peak' (el máximo neto alcanzado)."""
    st = est(live, c)
    if not celda_conectada(live, c):                      # sin célula de carga (o mal cableada): el peso es 0
        return 0.0
    if tipo == "peak":
        return 0.0 if st["peak"] is None else st["peak"]
    g = peso_bruto_g(live, c)
    if tipo == "raw":
        return g
    g -= st["zero"]
    return g - st["tare"] if tipo == "net" else g


def cuentas(c, g):
    """Valor -> cuentas de la pantalla: con el punto decimal y redondeadas al valor de índice."""
    x = g * 10 ** decimales(c)
    dv = int(valor(c, "dv"))
    return int(round(x / dv)) * dv


def visible(live, c, tipo):
    """Cuentas que se muestran, saturadas a lo que cabe en pantalla."""
    n = cuentas(c, gramos(live, c, tipo))
    return max(MIN_VISIBLE, min(MAX_VISIBLE, n))


# --- puesta a cero y tara -----------------------------------------------------------------------------------------
def accion(live, c, nombre):
    """Cero (`sz`, `cz`) y tara (`tp`, `sp`, `cp`). Devuelve True si se ha hecho (False si no se cumplen las condiciones)."""
    st = est(live, c)
    if nombre in ("sz", "cz"):
        st["zero"] = peso_bruto_g(live, c)
        if nombre == "cz":
            c["zero_g"] = st["zero"]
    elif nombre in ("tp", "sp"):
        if gramos(live, c, "gross") < 0 or any(st["rel"]):  # no se pela con peso negativo ni con una salida activa
            st["aviso"] = ["PEL", AVISO_S]                  # AL.PEL
            return False
        st["tare"] = gramos(live, c, "gross")
        if nombre == "sp":
            c["tare_g"] = st["tare"]
    elif nombre == "cp":
        st["tare"] = 0.0
        c["tare_g"] = 0.0
    elif nombre == "rp":                                    # borra el pico
        st["peak"] = None                                   # sin pico válido: la pantalla muestra «-----» hasta captar uno nuevo
        st["pk_t"], st["pk_max"], st["pk_ref"] = 0.0, None, visible(live, c, "net")
    return True


def calibra(live, c, cuentas_pesa):
    """Calibración con pesa (202.WE): con la pesa puesta, ajusta el factor de calibración (que 206.rV muestra) para que el peso bruto sea el escrito.
    Devuelve False si no hay peso sobre el cero."""
    st = est(live, c)
    actual = gramos(live, c, "gross")
    deseado = cuentas_pesa / 10 ** decimales(c)
    if actual <= 0 or deseado <= 0:
        return False
    antes = float(c.get("cal", 1.0))
    c["cal"] = max(0.010, min(2.000, round(antes * deseado / actual, 6)))
    c["w_rv"] = round(c["cal"], 3)                          # 206.rV muestra el factor resultante
    k = c["cal"] / antes                                   # el cero y la tara, que están en gramos, se reescalan igual
    st["zero"] *= k
    st["tare"] *= k
    if "zero_g" in c:
        c["zero_g"] *= k
    if "tare_g" in c:
        c["tare_g"] *= k
    return True


# --- relés --------------------------------------------------------------------------------------------------------
def condicion(modo, v, alto, bajo, r, previa):
    """¿Debe estar activado el relé? `r` es la diferencia de retorno (fracción del valor límite)."""
    ma, mb = r * abs(alto), r * abs(bajo)
    if modo == 1:
        return v >= alto or (previa and v > alto - ma)
    if modo == 2:                                     # límite inferior: usa el valor de «límite inferior»
        return v <= bajo or (previa and v < bajo + mb)
    if modo == 3:
        return bajo <= v <= alto or (previa and bajo - mb < v < alto + ma)
    if modo == 4:
        return v > alto or v < bajo or (previa and (v > alto - ma or v < bajo + mb))
    return False


def pico_esperando(live, c):
    """¿No hay pico guardado? (PEAK parpadea mientras no haya uno, se vea o no la pantalla del pico)"""
    return bool(alimentado(c, live) and est(live, c)["peak"] is None)


def alarma(live, c):
    """Alarma que sale en la pantalla secundaria (`oL` o `PEL`) o None. AL.oL dura mientras el peso bruto supere 109.ro."""
    st = est(live, c)
    if st["aviso"]:
        return st["aviso"][0]
    if visible(live, c, "gross") > valor(c, "ro"):
        return "oL"
    return None


def pico_en_pantalla(live, c):
    """¿Muestra la segunda pantalla el pico? (se enciende entonces el indicador PEAK)."""
    return bool(alimentado(c, live) and est(live, c)["m"] == "med" and est(live, c).get("sec", valor(c, "ds")) == 1
                and alarma(live, c) is None)


def rele(live, c, n):
    """Estado del relé `n` (1 a 3)."""
    return bool(alimentado(c, live) and est(live, c)["rel"][n - 1])


def en_espera(live, c, n):
    """¿Está el relé `n` contando el retardo de `3xx.tn` antes de cambiar de estado? (su indicador parpadea)"""
    return bool(alimentado(c, live) and est(live, c)["espera"][n - 1] > 0)


def _pico(live, c, st, dt):
    """Detección del pico. Al encender, la primera medida pasa a ser el pico; al encender o al borrar el pico se toma como referencia el neto de ese momento; un pico nuevo se capta
    cuando el neto supera la referencia en más de `111.M2` y se mantiene así `112.MN` segundos. Entonces el mayor valor de ese
    tramo pasa a ser el pico si supera al anterior. Los picos más cortos o que no superan el umbral se descartan."""
    n = gramos(live, c, "net")
    vis = visible(live, c, "net")
    if st["pk_ref"] is None:                          # al encender: la primera medida es el primer pico
        st["pk_ref"], st["peak"] = vis, n
    if vis > st["pk_ref"] + valor(c, "mz"):
        st["pk_t"] += dt
        st["pk_max"] = n if st["pk_max"] is None else max(st["pk_max"], n)
        if st["pk_t"] >= valor(c, "mn"):
            st["peak"] = st["pk_max"] if st["peak"] is None else max(st["peak"], st["pk_max"])
    else:
        st["pk_t"], st["pk_max"] = 0.0, None


def tension_salida(live, c):
    """Tensión (V) de la salida analógica en la borna 10, o None si no da tensión: `601.AS` = 1 (VoLt) y `600.At` con un dato
    (GroSS, NEt o pEAK). El dato va de `603.Ai` (da `607.VL`, de fábrica 0 V) a `602.Ax` (da `608.Vh`, de fábrica 10 V), en las
    mismas cuentas de pantalla que los límites de los relés, y se satura en los extremos."""
    tipo = int(valor(c, "aot"))
    if int(valor(c, "aos")) != 1 or tipo == 0:
        return None
    dato = visible(live, c, ("gross", "net", "peak")[tipo - 1])
    minimo, maximo = valor(c, "aai"), valor(c, "aax")
    bajo, alto = valor(c, "avl"), valor(c, "avh")
    fraccion = 0.0 if maximo == minimo else max(0.0, min(1.0, (dato - minimo) / (maximo - minimo)))
    return bajo + fraccion * (alto - bajo)


def _reles(live, c, st, dt):
    for i in range(3):
        n = i + 1
        v = visible(live, c, ("gross", "net", "peak")[int(valor(c, f"v{n}"))])
        quiere = condicion(int(valor(c, f"m{n}")), v, valor(c, f"h{n}"), valor(c, f"l{n}"), valor(c, f"r{n}"), st["rel"][i])
        if quiere == st["rel"][i]:
            st["espera"][i] = 0.0
            continue
        if quiere:                                        # la activación es instantánea: el retardo solo vale para desactivar
            st["rel"][i], st["espera"][i] = True, 0.0
            continue
        st["espera"][i] += dt
        if st["espera"][i] >= valor(c, f"t{n}"):
            st["rel"][i], st["espera"][i] = quiere, 0.0


# --- descripción de lo que se está ajustando --------------------------------------------------------------------
NOMBRES_MENU = {"C1SyS": "Ajustes del sistema", "C2CAL": "Calibración", "C3rEL": "Relés de salida", "C4AdV": "Ajustes avanzados",
                "C5CoN": "Comunicación", "C6aNa": "Salida analógica", "C7LoG": "Contraseña", "C8FAC": "Valores de fábrica",
                "C9iNF": "Información del aparato"}
DESCRIPCION = {
    "sp": "Velocidad de muestreo", "ga": "Ajuste de ganancia", "me": "Filtro de mediana", "av": "Filtro de promedio",
    "ds": "Dato de la pantalla secundaria", "un": "Unidad de peso", "bi": "Posición del punto decimal",
    "dv": "Redondeo", "dm": "Parámetro dM", "ro": "Peso máximo", "di": "Función de entrada digital (bornas 3-4)",
    "mz": "Umbral detección de pico", "mn": "Intervalo de detección del pico (s)", "br": "Brillo de la pantalla", "up": "Tiempo de actualización de pantalla",
    "bp": "Copia de seguridad de parámetros", "fa": "Restablecer configuración de fábrica",
    "ze": "Calibración del punto cero", "mo": "Modo de calibración", "we": "Valor de peso patrón",
    "ra": "Capacidad/rango del sensor", "se": "Sensibilidad del sensor", "re": "Tensión de excitación",
    "rv": "Factor de corrección de rango", "mq": "Habilitar corrección multipunto", "mc": "Calibración multipunto",
    "mr": "Puntos de calibración",
    "cv": "Seguimiento de la deriva del punto cero", "dz": "Rango de visualización del punto cero", "tv": "Rango de seguimiento de la deriva del punto cero", "tc": "Actualización del seguimiento de la deriva del punto cero", "sv": "Visualización de peso estabilizado",
    "zr": "Rango de calibración del punto cero", "pz": "Calibración del punto cero en el encendido", "pt": "Tiempo de calibración del punto cero en el encendido",
    "pr": "Rango de calibración del punto cero en el encendido", "az": "Calibración automática del punto cero durante el funcionamiento", "at": "Tiempo de calibración automática del punto cero durante el funcionamiento",
    "ar": "Rango de calibración automática del punto cero durante el funcionamiento", "wr": "Margen de estabilidad", "wt": "Tiempo de estabilidad",
    "ad": "Dirección del equipo", "bd": "Velocidad de comunicación", "vb": "Paridad", "so": "Bits de parada",
    "as": "Modo de transmisión activa", "af": "Frecuencia de transmisión activa",
    "aot": "Variable asignada a salida analógica", "aos": "Tipo de señal analógica", "aax": "Peso máximo de escala analógica",
    "aai": "Peso mínimo de escala analógica", "aap": "Polaridad de salida analógica",
    "acl": "Límite inferior de corriente", "ach": "Límite superior de corriente", "avl": "Límite inferior de tensión",
    "avh": "Límite superior de tensión", "op": "Activar acceso con contraseña", "pw": "Cambiar contraseña",
    "ve": "Versión de software", "id": "Identificador único del equipo",
}
DESC_RELE = {"m": "Modo OUT{n}", "v": "Señal OUT{n}", "r": "Histéresis OUT{n}", "t": "Retardo OUT{n} (s)",
             "h": "Límite superior OUT{n}", "l": "Límite inferior OUT{n}"}


def _con_punto_codigo(s):
    """«100SP» -> «100.SP», «C1SyS» -> «C1.SyS»."""
    return s[:2] + "." + s[2:] if s[0] == "C" else s[:3] + "." + s[3:]


def descripcion(live, c):
    """Línea que dice qué menú o parámetro se está viendo («101.GA: Ajuste de ganancia»); vacía en la medida."""
    st = est(live, c)
    m = st["m"]
    if m == "menu":
        nombre = MENUS[st["mi"]][0]
        return f"{_con_punto_codigo(nombre)}: {NOMBRES_MENU[nombre]}"
    if m == "opc":
        return "106.bi: Posición del punto decimal" if st["op"] == "bi" else "Tara"
    if m in ("sub", "edit"):
        k, pr = lista_menu(c, st["mi"])[st["si"]]
        texto = DESC_RELE[k[0]].format(n=k[1]) if k[0] in "mvrthl" and k[1:].isdigit() else DESCRIPCION[k]
        return f"{_con_punto_codigo(pr)}: {texto}"
    return ""


# --- teclas y menús -----------------------------------------------------------------------------------------------
KEYS = ("fn", "der", "arr", "ent")


def modo(live, c):
    return est(live, c)["m"]


def larga_posible(live, c, k):
    """¿Tiene la tecla `k` una acción de pulsación larga ahora? (solo en la pantalla de medida, salvo ENT)."""
    return alimentado(c, live) and modo(live, c) == "med" and k in KEYS


def parametro(live, c):
    st = est(live, c)
    return lista_menu(c, st["mi"])[st["si"]] if st["m"] in ("sub", "edit") else None


def ancho_edicion(k):
    """Cifras que se editan en un parámetro numérico (103.AU solo usa las dos de la derecha)."""
    return 2 if k == "av" else CONTADORES


def _entra_edicion(live, c, st, k):
    st["m"], st["k"] = "edit", k
    d = PARAMS[k]
    if d[0] == "opt":
        v = valor(c, k)
        st["opi"] = next(i for i, (x, _) in enumerate(d[1]) if x == v)
    elif d[0] == "num":
        dec = d[3]
        n = int(round(valor(c, k) * (1 if dec == "bi" else 10 ** dec)))      # los de tipo «bi» ya se guardan en cuentas de pantalla
        w = ancho_edicion(k)
        st["buf"] = list(str(min(n, 10 ** w - 1)).rjust(w, "0"))
        st["cur"] = w - 1 if w < CONTADORES else 0       # con pocas cifras se empieza por la de la derecha


def tecla(live, c, k, larga=False):
    """Pulsación (corta, o larga si `larga`) de `fn`, `der` (>0V), `arr` (▲T) o `ent`. Devuelve True si cambia algo que se guarda en el componente (o una acción de cero o tara)."""
    if not alimentado(c, live):
        return False
    st = est(live, c)
    modo = {"med": _tecla_medida, "menu": _tecla_menu, "sub": _tecla_submenu, "opc": _tecla_opciones}.get(st["m"])
    if modo:
        return modo(live, c, st, k, larga)
    return _tecla_edicion(live, c, st, k)


def _tecla_medida(live, c, st, k, larga):
    """Pantalla de medida: Fn abre el menú, > la calibración y ENT cambia de segunda pantalla. Largas (2 s): Fn el punto decimal,
    > calibra el cero y lo guarda, ▲ ofrece los tres tipos de tara y ENT borra el pico."""
    if larga:
        if k == "fn":
            st.update(m="opc", op="bi", opi=int(valor(c, "bi")))
        elif k == "der":                              # calibra el cero y lo guarda
            return accion(live, c, "cz")
        elif k == "arr":                              # menú de los tres tipos de tara
            st.update(m="opc", op="tara", opi=0)
        elif k == "ent":                              # borra el peso pico
            accion(live, c, "rp")
    elif k == "fn":
        st.update(m="menu", mi=0)
    elif k == "der":                                  # interfaz de calibración (menú C2)
        st.update(m="sub", mi=1, si=0, directo=True)
    elif k == "ent":                                  # segunda pantalla: unidad, peso total, límite superior de OUT1 y pico
        orden = [2, 0, 3, 1]
        actual = st.get("sec", valor(c, "ds"))
        st["sec"] = orden[(orden.index(actual) + 1) % len(orden)] if actual in orden else orden[0]
    return False


def _tecla_menu(live, c, st, k, larga):
    """Lista de menús: Fn vuelve a la medida, ENT entra en el submenú, ▲ pasa al siguiente y > al anterior."""
    if k == "fn":
        st["m"] = "med"
    elif k == "ent":
        if MENUS[st["mi"]][1]:
            st.update(m="sub", si=0, directo=False)
    else:                                             # ▲ pasa al menú siguiente y > al anterior
        st["mi"] = (st["mi"] + (1 if k == "arr" else -1)) % len(MENUS)
    return False


def _tecla_submenu(live, c, st, k, larga):
    """Lista de parámetros de un menú: Fn sube un nivel, ENT empieza a editar el parámetro, ▲ y > se mueven por la lista."""
    lista = lista_menu(c, st["mi"])
    if k == "fn":
        st["m"] = "menu" if not st.get("directo") else "med"
    elif k == "ent":
        kk = lista[st["si"]][0]
        _entra_edicion(live, c, st, kk)               # en 200.ZE el nombre parpadea y ▲ toma el valor en pantalla como cero
    else:
        st["si"] = (st["si"] + (1 if k == "arr" else -1)) % len(lista)
    return False


def _tecla_opciones(live, c, st, k, larga):
    """Opciones de pulsación larga: posición del punto decimal (Fn) y tipo de tara (▲)."""
    op = st["op"]
    if k == "fn":
        st["m"] = "med"
    elif k == "ent":
        st["m"] = "med"
        if op == "bi":
            c["w_bi"] = st["opi"]
            return True
        return accion(live, c, ACCIONES_TARA[st["opi"]][1])
    elif op == "bi":                                  # ▲ mueve el punto a la izquierda y > a la derecha
        st["opi"] = max(0, min(4, st["opi"] + (1 if k == "arr" else -1)))
    else:                                             # tara: ▲ y > pasan por tPEEL, SPEEL y CPEEL
        st["opi"] = (st["opi"] + 1) % len(ACCIONES_TARA)
    return False


def _tecla_edicion(live, c, st, k):
    """Edición de un parámetro: opciones, número cifra a cifra o acciones. Devuelve True si algo se guarda en el componente."""
    kp, d = st["k"], PARAMS[st["k"]]
    if k == "fn" and d[0] not in ("ze", "txt", "id"):     # Fn y ENT aceptan el valor y vuelven a la lista
        k = "ent"
    if k == "fn":
        st["m"] = "sub"
    elif d[0] in ("txt", "id"):                           # solo se ven: ENT o Fn vuelven
        st["m"] = "sub"
    elif d[0] == "ze":
        if k == "arr":                                    # ▲: el valor mostrado pasa a ser el cero, y se guarda
            if accion(live, c, "cz"):
                st["m"] = "sub"
                return True                               # (si está fuera del rango de cero, se queda editando y viendo el valor)
    elif d[0] == "opt":
        if k == "ent":
            v = d[1][st["opi"]][0]
            st["m"] = "sub"
            if kp == "fa":                              # acción: restablecer valores de fábrica
                if v:
                    restaurar(live, c)
                return True
            c["w_" + kp] = v
            return True
        if kp == "bi":                                    # el punto decimal se desplaza: ▲ a la izquierda, > a la derecha
            st["opi"] = max(0, min(4, st["opi"] + (1 if k == "arr" else -1)))
        else:                                             # ▲ avanza por las opciones y > retrocede
            st["opi"] = (st["opi"] + (-1 if k == "der" else 1)) % len(d[1])
    else:
        if k == "ent":
            dec = decimales(c) if d[3] == "bi" else d[3]
            v = int("".join(st["buf"])) / 10 ** dec if d[3] != "bi" else float(int("".join(st["buf"])))
            c["w_" + kp] = max(d[1], min(d[2], v)) if d[3] != "bi" else max(d[1], min(d[2], int(v)))
            st["m"] = "sub"
            if kp == "we":
                calibra(live, c, c["w_we"])
            return True
        if k == "der":
            st["cur"] = (st["cur"] + 1) % len(st["buf"])
        else:
            i = st["cur"]
            st["buf"][i] = str((int(st["buf"][i]) + 1) % 10)
    return False


def _ajustes(c):
    return [k for k in c if k.startswith("w_") or k in ("zero_g", "tare_g", "cal")]



def restaurar(live, c):
    """Valores de fábrica: borra los ajustes del usuario, el cero y la tara guardados y vuelve a la pantalla de medida."""
    for k in _ajustes(c):
        del c[k]
    live.dev_state.pop(c["id"], None)
    est(live, c)
    live._settle()


# --- lo que muestran las pantallas ---------------------------------------------------------------------------------
def _linea(live, c, tipo):
    dec = decimales(c)
    return formato(visible(live, c, tipo) / 10 ** dec, dec)


def _limite(c, n):
    return valor(c, f"h{n}")


def pantalla(live, c, parpadeo=True):
    """(texto superior, texto inferior, punto superior, punto inferior, cifra superior en blanco) de lo que muestra el
    aparato. En la medida, arriba el peso neto y abajo la segunda pantalla; en los menús, abajo el nombre del menú o del
    parámetro y arriba su valor (o el peso en la lista de menús). `parpadeo` False: el cursor de edición está apagado."""
    st = est(live, c)
    m = st["m"]
    vacio = " " * CONTADORES
    peso, dp = _linea(live, c, "net")
    if m == "med":
        if not celda_conectada(live, c):                  # sin célula de carga: 0 arriba y Err en la segunda pantalla
            return peso, "  Err", dp, None, None
        if alarma(live, c):                               # AL.oL o AL.PEL: sustituyen a la segunda pantalla
            texto, punto = ALARMAS[alarma(live, c)]
            return peso, texto, dp, punto, None
        s = st.get("sec", valor(c, "ds"))
        if s == 1 and st["peak"] is None:
            lo, dl = "-----", None                        # sin pico válido
        elif s in (0, 1):
            lo, dl = _linea(live, c, "gross" if s == 0 else "peak")
        elif s == 2:
            lo, dl = texto_opcion("un", int(valor(c, "un"))), None
        else:
            lo, dl = formato(_limite(c, s - 2) / 10 ** decimales(c), decimales(c))
        return peso, lo, dp, dl, None
    if m == "menu":
        return peso, MENUS[st["mi"]][0], dp, 1, None
    if m == "opc":
        i = st["opi"]
        if st["op"] == "bi":
            return "88888", vacio, (4 - i if i else None), None, None
        return peso, ACCIONES_TARA[i][0], dp, None, None
    k, pr = lista_menu(c, st["mi"])[st["si"]]
    if m == "sub":                                        # abajo el parámetro; arriba sigue el peso
        return peso, pr, dp, 2, None
    pr = pr if parpadeo else vacio                        # editando: el nombre del parámetro parpadea y arriba sale el valor
    d = PARAMS[k]
    if k == "bi":                                         # todo el display encendido y el punto decimal que se elige
        return "88888", pr, (4 - st["opi"] if st["opi"] else None), 2 if parpadeo else None, None
    if d[0] == "opt":
        return d[1][st["opi"]][1], pr, None, 2 if parpadeo else None, None
    if d[0] in ("txt", "id"):
        return (d[1] if d[0] == "txt" else str(10000 + c["id"] % 90000)), pr, (d[2] if d[0] == "txt" else None), 2 if parpadeo else None, None
    if d[0] == "ze":
        t, p = formato(int(round(peso_bruto_g(live, c))), 0)
        return t, pr, p, 2 if parpadeo else None, None
    dec = decimales(c) if d[3] == "bi" else d[3]
    w = len(st["buf"])
    texto = " " * (CONTADORES - w) + "".join(st["buf"])
    return texto, pr, (4 - dec if dec else None), 2 if parpadeo else None, (None if parpadeo else CONTADORES - w + st["cur"])


# --- el dispositivo en el simulador -----------------------------------------------------------------------------
@registrar(TYPE)
class Pesaje(Dispositivo):
    ventana = "devices.pesaje_win:PesajeWindow"
    divisor_analogica = 1.0                               # el registro Modbus son gramos

    def acompanantes(self, c):
        return [("CONT_CO", 260, 0, ["17", "18", "16"]), ("CONT_CO", 360, 0, ["14", "15", "13"]),
                ("CONT_NO", 460, 0, ["11", "12"])]

    def entradas(self, c, nets, uf, fase=None):
        return (uf.find(nets[2]) == uf.find(nets[3]),)    # DI: bornas 3 y 4 unidas

    def salida(self, sim, c, en):
        if not en:                                        # sin alimentación todo vuelve al estado de encendido
            sim.dev_state.pop(c["id"], None)
            return False
        return est(sim, c)["rel"][0]

    def etapa(self, sim, c, en):
        if not en:
            return (False, False, False)
        return tuple(est(sim, c)["rel"])

    def paso(self, sim, c, en, dt):
        if not en:
            sim.dev_state.pop(c["id"], None)
            return
        st = est(sim, c)
        st["t"] += dt
        if st["aviso"]:
            st["aviso"][1] -= dt
            if st["aviso"][1] <= 0:
                st["aviso"] = None
        di = bool((sim.last.dev_in.get(c["id"]) or (False,))[0])
        if di and not st["di"]:                           # flanco de DI: acción elegida en 109.di
            a = {1: "tp", 2: "sp", 3: "cp", 4: "sz", 5: "cz", 6: "rp"}.get(int(valor(c, "di")))
            if a:
                accion(sim, c, a)
        st["di"] = di
        _pico(sim, c, st, dt)
        _reles(sim, c, st, dt)

    def salidas_analogicas(self, sim, c):
        v = tension_salida(sim, c)
        return () if v is None else ((8, v), (9, 0.0))        # borna 10: la señal; borna 9: su común (0 V)

    def _rele(self, nombres):
        return {"17": 0, "18": 0, "14": 1, "15": 1, "11": 2, "12": 2}.get(nombres[0] if nombres else "", 0)

    def contacto(self, sim, c, contacto):
        s = sim.dev_etapa.get(c["id"]) or (False, False, False)
        return bool(s[self._rele(contacto.get("tn"))])

    def texto(self, c, live=None):
        if not live or not alimentado(c, live):
            return ""
        t, d = _linea(live, c, "net")
        return f"{_con_punto(t, d)} {unidad(c)}".rstrip()

    def indicadores(self, live, c):
        return [(f"OUT{n}", rele(live, c, n), False) for n in (1, 2, 3)]


def texto_neto(live, c):
    return _con_punto(*_linea(live, c, "net"))


def texto_bruto(live, c):
    return _con_punto(*_linea(live, c, "gross"))


def _con_punto(t, d):
    return (t if d is None else t[:d + 1] + "." + t[d + 1:]).strip()
