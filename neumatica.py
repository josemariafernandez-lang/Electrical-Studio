"""Cilindros neumáticos de simple (`CYL_SE`) y de doble efecto (`CYL_DE`) ventosa (`VENTOSA`: sin detectores, solo su válvula 3/2 que da o quita el vacío) y actuador giratorio (`ACT_GIR`, igual que el de doble efecto pero con
finales de carrera a izquierda, mitad y derecha) con su válvula y sus detectores en un solo símbolo.

No se simula el aire: la válvula obedece a bobinas del esquema (o salidas del PLC) con la etiqueta de «Expandir» y «Retraer», el vástago se
mueve a la velocidad elegida y los detectores (magnéticos y finales de carrera) actúan, por etiqueta, sobre los contactos del esquema con esa
misma etiqueta, como si fueran bobinas. Lo que se guarda en el componente (todo opcional, con valores por omisión):
    cil_<detector> (etiqueta) y cil_<detector>_on (¿lleva ese detector?), con <detector> en SENSORES;
    cil_reposo ("ext" = normalmente expandido, «Carrera por muelle»; si no, «Retorno por muelle»; en el de doble efecto, solo dónde empieza: expandido o contraído);
    cil_vexp / cil_vcon (velocidad de expandir y de contraer, %) y cil_vexp_on / cil_vcon_on (¿lleva regulador?);
    cil_valv (tipo de válvula: VALVULAS), cil_bexp / cil_bret (etiquetas de las bobinas), cil_t (segundos de una carrera completa al 100 %)."""
from types import SimpleNamespace

# clave, nombre en Propiedades, posición del vástago (0 = contraído, 1 = expandido), etiqueta por omisión, ¿se lleva por omisión?
SENSORES = (("mag0", "Detector magnético contraído", 0.0, "-a0", True),
            ("magm", "Detector magnético mitad", 0.5, "-as", False),
            ("mag1", "Detector magnético expandido", 1.0, "-a1", True),
            ("fc0", "Final de carrera contraído", 0.0, "-a0", False),
            ("fcm", "Final de carrera mitad", 0.5, "-as", False),
            ("fc1", "Final de carrera expandido", 1.0, "-a1", False))
# actuador giratorio: solo finales de carrera, a la izquierda (0), a la mitad (0,5) y a la derecha (1); «expandir» es girar a la derecha
SENSORES_GIRATORIO = (("fc0", "Final de carrera izquierda", 0.0, "-a0", True),
                      ("fcm", "Final de carrera mitad", 0.5, "-a1", False),
                      ("fc1", "Final de carrera derecha", 1.0, "-a2", True))
ETIQUETA_VACUOSTATO = "-B1"            # etiqueta por omisión del contacto del vacuostato de la ventosa
VALVULAS_VENTOSA = {"mono": "3/2 monoestable", "bi": "3/2 biestable"}            # ventosa
DOBLES = ("CYL_DE", "ACT_GIR")                      # los dos con válvulas 4/2, 5/2 y 5/3 y dos tomas de aire
VALVULAS = {"mono": "3/2 monoestable", "bloq": "3/3 vías bloqueadas", "bi": "3/2 biestable"}          # simple efecto
VALVULAS_DOBLE = {"m42": "4/2 monoestable", "m52": "5/2 monoestable", "c53": "5/3 vías bloqueadas", "e53": "5/3 salidas a escape",
                  "b42": "4/2 biestable", "b52": "5/2 biestable"}                  # doble efecto
# tipo de comportamiento y, en las de tres posiciones, qué pasa en el centro: cerrado o a escape (los dos lados)
FAMILIA = {"mono": ("mono", None), "bloq": ("centro", "cerrado"), "bi": ("bi", None),
           "m42": ("mono", None), "m52": ("mono", None), "c53": ("centro", "cerrado"), "e53": ("centro", "escape"),
           "b42": ("bi", None), "b52": ("bi", None)}


def valvulas_de(tipo):
    """Válvulas que se pueden elegir según el cilindro (`CYL_SE` o `CYL_DE`)."""
    return VALVULAS_DOBLE if tipo in DOBLES else VALVULAS_VENTOSA if tipo == "VENTOSA" else VALVULAS


def valvula_por_omision(tipo):
    return "m52" if tipo in DOBLES else "mono"


def sensores_de(tipo):
    """Detectores que admite cada elemento (el actuador giratorio solo lleva finales de carrera)."""
    return SENSORES_GIRATORIO if tipo == "ACT_GIR" else () if tipo == "VENTOSA" else SENSORES
BANDA = 0.1                          # un detector actúa con el vástago a ±10 % de la carrera de su posición (lo que mide la cabeza del vástago)
TIEMPO_POR_OMISION = 1.0             # segundos de una carrera completa al 100 % de velocidad
VELOCIDAD_MINIMA, VELOCIDAD_MAXIMA = 5, 100


TIPOS = ("CYL_SE", "CYL_DE", "ACT_GIR", "VENTOSA")
CLAVES_ETIQUETA = tuple("cil_" + k for k in ("mag0", "magm", "mag1", "fc0", "fcm", "fc1")) + ("cil_bexp", "cil_bret", "cil_evac")


def etiquetas_internas(c):
    """Etiquetas propias (guardadas) de un cilindro: detectores, bobinas de la válvula y vacuostato."""
    return {c[k] for k in CLAVES_ETIQUETA if c.get(k)}


def _hojas(proyecto):
    return proyecto.hermanas() if getattr(proyecto, "hermanas", None) else [proyecto]


def _usadas(proyecto, excepto=None):
    """Etiquetas internas de todos los elementos neumáticos del proyecto (de todas las hojas), salvo las de `excepto`."""
    out = set()
    for h in _hojas(proyecto):
        for o in h.comps:
            if o is not excepto and o.get("type") in TIPOS:
                out |= etiquetas_internas(o)
    return out


def etiqueta_libre(prefijo, usadas):
    """Primera etiqueta `-<prefijo><n>` que no está en `usadas` (y se añade a ella)."""
    n = 1
    while f"-{prefijo}{n}" in usadas:
        n += 1
    usadas.add(f"-{prefijo}{n}")
    return f"-{prefijo}{n}"


def sugerencias(proyecto, c):
    """Etiquetas libres para lo que `c` aún no tiene guardado: (detectores {clave: etiqueta}, bobina de expandir, de retraer, vacuostato)."""
    usadas = _usadas(proyecto, c) | etiquetas_internas(c)
    dets = {k: c.get("cil_" + k) or etiqueta_libre("B", usadas) for k, _, _, _, _ in sensores_de(c.get("type"))}
    return dets, c.get("cil_bexp") or etiqueta_libre("Y", usadas), c.get("cil_bret") or etiqueta_libre("Y", usadas), c.get("cil_evac") or etiqueta_libre("B", usadas)


def completa_etiquetas(proyecto, c):
    """Da a un elemento neumático nuevo etiquetas propias que no se repiten en ningún otro: detectores -B1, -B2, -B3..., bobinas de la válvula
    -Y1, -Y2... (solo las que lleva). Los cilindros antiguos conservan las suyas."""
    usadas = _usadas(proyecto, c) | etiquetas_internas(c)
    d = datos(c)
    for k, _, on, _ in d.sensores:
        if on and not c.get("cil_" + k):
            c["cil_" + k] = etiqueta_libre("B", usadas)
    if d.bobina_expandir and not c.get("cil_bexp"):
        c["cil_bexp"] = etiqueta_libre("Y", usadas)
    if d.bobina_retraer and not c.get("cil_bret"):
        c["cil_bret"] = etiqueta_libre("Y", usadas)
    if d.vacuostato and not c.get("cil_evac"):
        c["cil_evac"] = etiqueta_libre("B", usadas)


def bobinas_necesarias(valvula, reposo, doble):
    """(¿lleva bobina de expandir?, ¿y de retraer?) según la válvula elegida y el reposo ("ext" o "ret") elegidos."""
    tipo = FAMILIA[valvula][0]
    efectivo = "ext" if reposo == "ext" and (not doble or tipo == "mono") else "ret"
    return tipo != "mono" or efectivo == "ret", tipo != "mono" or efectivo == "ext"


def datos(c):
    """Configuración efectiva del cilindro `c` (con los valores por omisión de lo que no se ha tocado)."""
    from model import ensure_dash
    sensores = [(k, ensure_dash(c.get("cil_" + k) or et), bool(c.get(f"cil_{k}_on", on)), pos)
                for k, _, pos, et, on in sensores_de(c.get("type"))]
    doble = c.get("type") in DOBLES
    valv = c.get("cil_valv") if c.get("cil_valv") in valvulas_de(c.get("type")) else valvula_por_omision(c.get("type"))
    base = c.get("label") or "-A"
    tipo, centro = FAMILIA[valv]
    # el de doble efecto no lleva muelle, pero con una válvula monoestable y el vástago expandido de partida las tomas se conectan al revés
    # (en reposo, el aire va al lado del émbolo y la bobina retrae): se trata como la «carrera por muelle» del simple efecto
    reposo = "ext" if c.get("cil_reposo") == "ext" and (not doble or tipo == "mono") else "ret"
    inicial = "ext" if c.get("cil_reposo") == "ext" else "ret"        # el de doble efecto, sin muelle: dónde está al empezar la simulación
    return SimpleNamespace(
        sensores=sensores, valv=valv, reposo=reposo, inicial=inicial, giratorio=c.get("type") == "ACT_GIR", ventosa=c.get("type") == "VENTOSA", doble=doble,
        vacuostato=c.get("type") == "VENTOSA" and bool(c.get("cil_vac")), evac=ensure_dash(c.get("cil_evac") or ETIQUETA_VACUOSTATO), tipo=tipo, centro=centro,
        aire=1 if reposo == "ret" else 0,                 # adonde empuja el aire de la válvula: expandir (retorno por muelle) o retraer (carrera por muelle)
        pos_ini=1.0 if inicial == "ext" else 0.0,          # dónde está el vástago (o la pala) al empezar: expandido (derecha) o contraído (izquierda)
        bobina_expandir=tipo != "mono" or reposo == "ret", bobina_retraer=tipo != "mono" or reposo == "ext",
        bexp=ensure_dash(c.get("cil_bexp") or base + "+"), bret=ensure_dash(c.get("cil_bret") or base + "-"),
        vexp=_velocidad(c.get("cil_vexp", 100)) if c.get("cil_vexp_on") else 100,
        vcon=_velocidad(c.get("cil_vcon", 100)) if c.get("cil_vcon_on") else 100,
        reg_exp=bool(c.get("cil_vexp_on")), reg_con=bool(c.get("cil_vcon_on")),
        t100=max(0.05, float(c.get("cil_t", TIEMPO_POR_OMISION))))


def _velocidad(v):
    try:
        return max(VELOCIDAD_MINIMA, min(VELOCIDAD_MAXIMA, int(round(float(v)))))
    except (TypeError, ValueError):
        return 100


def sensores_activos(d, pos):
    """Etiquetas de los detectores que están accionados con el vástago en `pos` (0 a 1)."""
    activos = set()
    for _, etiqueta, lleva, donde in d.sensores:
        if not lleva:
            continue
        if abs(pos - donde) <= BANDA + 1e-9:
            activos.add(etiqueta)
    return activos


def vacuostato_activo(d, destino):
    """Etiquetas que cierra el vacuostato de la ventosa: su contacto actúa mientras la válvula da el vacío (`destino` == 1)."""
    return {d.evac} if d.vacuostato and destino == 1 else set()


def sensor_accionado(d, clave, pos):
    """¿Está accionado el detector `clave` con el vástago en `pos`? (para dibujarlo)"""
    for k, etiqueta, lleva, donde in d.sensores:
        if k == clave:
            return lleva and abs(pos - donde) <= BANDA + 1e-9
    return False


def orden(d, expandir, retraer, estado):
    """Qué hace la válvula: devuelve (destino, estado). destino: 1 = expandir, 0 = retraer, None = el vástago se queda donde está (centro
    cerrado o a escape, o una biestable que aún no ha recibido ninguna orden). `estado` es la posición que recuerda una válvula biestable (1 o 0,
    o None si aún no ha recibido ninguna orden)."""
    aire_on = expandir if d.aire == 1 else retraer
    if d.tipo == "mono":                       # el muelle la devuelve a reposo
        return (d.aire if aire_on else 1 - d.aire), estado
    if expandir and not retraer:
        return 1, (1 if d.tipo == "bi" else estado)
    if retraer and not expandir:
        return 0, (0 if d.tipo == "bi" else estado)
    if d.tipo == "bi":                         # sin órdenes (o las dos a la vez) conserva la posición
        return estado, estado
    return None, estado                        # centro cerrado o a escape: el vástago se detiene


def posicion_valvula(d, expandir, retraer, estado):
    """Qué cuadro de la válvula está frente a las tomas: 1 = el de la bobina de la izquierda (la que da el aire), 0 = el de reposo (el central
    en las de tres posiciones) y -1 = el de la bobina de la derecha (solo de tres posiciones)."""
    aire_on = expandir if d.aire == 1 else retraer
    otra = retraer if d.aire == 1 else expandir
    if d.tipo == "mono":
        return 1 if aire_on else 0
    if d.tipo == "bi":
        return 1 if estado == d.aire else 0
    return 1 if aire_on and not otra else (-1 if otra and not aire_on else 0)


def estado_inicial(d):
    """Lo que recuerda al empezar una válvula biestable: la posición en que está el vástago (None en las demás)."""
    return int(d.pos_ini) if d.tipo == "bi" else None


def avanza(d, pos, destino, dt):
    """Nueva posición del vástago tras `dt` segundos yendo hacia `destino` (1, 0 o None = quieto)."""
    if destino is None or pos == destino:
        return pos
    paso = dt / d.t100 * (d.vexp if destino > pos else d.vcon) / 100.0
    return min(destino, pos + paso) if destino > pos else max(destino, pos - paso)
