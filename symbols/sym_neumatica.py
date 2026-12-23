"""Cilindros neumáticos de simple y de doble efecto, actuador giratorio y ventosa, con su válvula, sus reguladores de velocidad y sus detectores
(ver neumatica.py). Las válvulas están en sym_neumatica_valvulas.py.

Todo se dibuja en coordenadas locales: el origen es el centro del cuerpo del cilindro, el émbolo se mueve entre x = -108 (contraído) y 52
(expandido) y la toma de aire está en (X0, 30), de donde baja la línea hacia los reguladores y la válvula."""
import math
import neumatica
from consts import BLACK, BLUE, GREEN_PALE, RED
from model import LAMP_OFF
from .symcore import symbol
from .sym_neumatica_valvulas import (ANCHO_D, CUADRO, OFF2, OFF4, SOLENOIDE, X0, X2, X4, XR, _bobina, _muelle, _punta, _texto, _tope,  # noqa: F401
                                     _valvula, _valvula_doble)

CARRERA = 160                # lo que se desplaza el émbolo (de x = -108 contraído a x = 52 expandido)
VASTAGO = 250                # largo del vástago desde el émbolo: sale por la derecha del cuerpo incluso contraído
CABEZA = 32                  # ancho de la cabeza del vástago (con ella se accionan los finales de carrera)
ALTO_CABEZA = 30             # semialto de la cabeza: más alta que el vástago (±8) para que los rodillos libres no lo toquen
ESCALA = 1.3                 # el conjunto se dibuja un 30 % más grande que las coordenadas de este módulo
LADO_REG = 90                # lado del cuadro de cada regulador de velocidad
Y_REG = (60, 170)            # arriba del cuadro de «expandir» y del de «contraer»: están siempre, aunque no se lleven, y la válvula no se mueve
Y_VALVULA = 310              # altura de la válvula: la misma con y sin reguladores
Y_VALVULA_D = 250            # altura de la válvula de doble efecto
Y_ENLACE = 190               # altura del tramo horizontal de las dos líneas de aire


def _regulador(p, xlinea, y, porcentaje, invertido):
    """Regulador de velocidad con antirretorno: restrictor regulable (dos arcos y una flecha) con una derivación que lleva la válvula de
    bloqueo (una bola sobre su asiento); el segundo regulador tiene el antirretorno al revés. A la derecha, su porcentaje."""
    s = LADO_REG
    x0 = xlinea - 0.28 * s

    def q(fx, fy):
        return (x0 + fx * s, y + fy * s)

    def b(fx, fy):                                                # puntos de la derivación: se voltean en el segundo regulador
        return q(fx, 1.065 - fy if invertido else fy)
    p.poly([q(0, 0), q(1, 0), q(1, 1), q(0, 1)])
    p.line(q(0.28, 0), q(0.28, 1))                                # la línea de aire atraviesa el cuadro
    p.line(b(0.28, 0.20), b(0.83, 0.20), b(0.83, 0.46))
    p.line(b(0.83, 0.60), b(0.83, 0.865), b(0.28, 0.865))
    p.circle(*b(0.83, 0.52), 0.06 * s)
    p.line(b(0.72, 0.49), b(0.83, 0.60), b(0.94, 0.49))
    for fy in (0.20, 0.865):
        p.circle(*q(0.28, fy), 0.035 * s, fill=p.base)
    p.line(*[q(fx, fy) for fx, fy in ((0.15, 0.34), (0.17, 0.41), (0.21, 0.49), (0.225, 0.55), (0.21, 0.63), (0.17, 0.70), (0.15, 0.74))])
    p.line(*[q(fx, fy) for fx, fy in ((0.43, 0.34), (0.40, 0.41), (0.37, 0.49), (0.36, 0.55), (0.37, 0.63), (0.40, 0.70), (0.43, 0.74))])
    _punta(p, q(0.08, 0.43), q(0.63, 0.69), tam=0.14 * s)
    _texto(p, x0 + s + 8, y + s / 2, f"{porcentaje}%", (1, 0))


def _detector_magnetico(p, x, etiqueta, activo):
    """Detector magnético: un cuadro apoyado sobre el cuerpo con un rombo y dos trazos verticales; rojo y gris al actuar."""
    base = p.base
    if activo:
        p.base = RED
    p.poly([(x - 20, -70), (x + 20, -70), (x + 20, -30), (x - 20, -30)], fill=LAMP_OFF if activo else "")
    p.poly([(x - 17, -50), (x, -67.8), (x + 17, -50), (x, -32.2)])
    for dx in (-8.5, 8.5):
        h = 8.9
        p.line((x + dx, -50 - h), (x + dx, -50 + h))
    p.base = base
    _texto(p, x, -84, etiqueta)


def _final_de_carrera(p, x, etiqueta, activo, pulsado):
    """Final de carrera de rodillo: la caja arriba y el rodillo en su vástago, que sube (se contrae) cuando la cabeza del vástago pasa por
    debajo y baja (se expande) cuando queda libre. `pulsado`: 0 (libre) a 1 (apretado a fondo)."""
    base = p.base
    if activo:
        p.base = RED
    yr = -28 - 10 * pulsado                                         # centro del rodillo: libre queda sobre el vástago, apretado sobre la cabeza
    p.poly([(x - 14, -90), (x + 14, -90), (x + 14, -60), (x - 14, -60)], fill=LAMP_OFF if activo else "")
    p.line((x, -60), (x, yr - 8))
    p.circle(x, yr, 8)
    p.circle(x, yr, 3)
    p.base = base
    _texto(p, x, -104, etiqueta)


@symbol("CYL_SE", "CYL_DE", "ACT_GIR", "VENTOSA")
def _cilindro(p):
    """Cilindro de simple o de doble efecto con la válvula, los reguladores y los detectores que se hayan elegido en Propiedades."""
    p.P = lambda x, y, _P=p.P: _P(x * ESCALA, y * ESCALA)               # todo el conjunto, un poco mayor
    escala = p.scale
    p.scale = escala * ESCALA
    p.texto_div = ESCALA                                                 # los textos no crecen con el conjunto: mismo tamaño que el resto de etiquetas
    try:
        {"CYL_DE": _dibuja_cilindro_doble, "ACT_GIR": _dibuja_actuador_giratorio, "VENTOSA": _dibuja_ventosa}.get(p.t, _dibuja_cilindro)(p)
    finally:
        del p.P, p.texto_div
        p.scale = escala


def _estado(p):
    """Lo que necesita cualquier dibujo neumático: (datos, simulación o None, ¿miniatura de la paleta?, posición del vástago o de la pala, cuadro
    de la válvula frente a las tomas). Sin simular, el vástago está donde se haya elegido al empezar y la válvula en reposo (la biestable, en la
    posición que corresponde al vástago; la 3/3, con el centro cerrado)."""
    d = neumatica.datos(p.c)
    live = p.live
    cid = p.c.get("id")
    miniatura = cid == -1 and not p.c.get("label")
    pos = live.cyl_pos.get(cid, d.pos_ini) if live else d.pos_ini
    vpos0 = neumatica.posicion_valvula(d, False, False, neumatica.estado_inicial(d))
    vpos = live.cyl_vpos.get(cid, vpos0) if live else vpos0
    return d, live, miniatura, pos, vpos


def _pulsado(pos, donde):
    """Cuánto está apretado (0 a 1) un final de carrera de rodillo cuando el vástago o la pala están en `pos`: empieza a empujar el rodillo un poco antes
    de quedar justo debajo."""
    return max(0.0, min(1.0, (neumatica.BANDA + 0.05 - abs(pos - donde)) / 0.05))


def _flujo_simple(live, d, cid):
    """Qué lleva la línea de aire del simple efecto al simular, según lo que marque la válvula: «aire» (entra al cilindro), «escape» (sale hacia el
    escape de la válvula) o None (3/3 bloqueada sin órdenes)."""
    destino = live.cyl_dest.get(cid) if live else None
    if destino is None:
        return None
    return "aire" if destino == d.aire else "escape"


def _flujo_doble(live, d, cid, vpos):
    """Qué lleva cada línea de un elemento de doble efecto al simular, según las vías de la válvula: (lado izquierdo o del émbolo, lado derecho).
    Cada lado es «aire» (entra), «escape» (sale hacia un escape de la válvula) o None (vía cerrada: 5/3 de centro cerrado)."""
    if live is None:
        return None, None
    if d.tipo == "centro" and vpos == 0:                            # el centro: a escape, los dos lados salen; cerrado, ninguno
        return ("escape", "escape") if d.centro == "escape" else (None, None)
    destino = live.cyl_dest.get(cid)
    if destino is None:
        return None, None
    return ("aire", "escape") if destino == 1 else ("escape", "aire")


def _flujo_ventosa(live, cid):
    """La línea de la válvula al eyector: «aire» mientras aspira, «escape» cuando la válvula está en la otra posición (la toma 2 a escape)."""
    destino = live.cyl_dest.get(cid) if live else None
    return None if destino is None else "aire" if destino == 1 else "escape"


def _estilo_aire(flujo, grosor):
    """Argumentos de línea: azul y más gruesa donde entra aire, negra y más gruesa donde sale; normal en el resto."""
    if flujo == "aire":
        return {"color": BLUE, "width": 2 * grosor}
    if flujo == "escape":
        return {"color": BLACK, "width": 2 * grosor}
    return {}


def _aire_doble(p, d, izq, der, y_enlace, y_valvula, flujo=(None, None)):
    """Las dos líneas de aire de un elemento de doble efecto a la válvula. `izq` y `der` son los puntos de cada toma hasta donde la línea baja
    al tramo horizontal. Normalmente el lado del émbolo (izquierdo) va a la 4 y el del vástago a la 2; con una monoestable que arranca expandida
    se cruzan (a distinta altura para que se vea el cruce)."""
    cruzado = d.aire != 1
    for pts, destino, y, f in ((izq, X2 if cruzado else X4, y_enlace, flujo[0]),
                               (der, X4 if cruzado else X2, y_enlace + 20 if cruzado else y_enlace, flujo[1])):
        p.line(*pts, (pts[-1][0], y), (destino, y), (destino, y_valvula), **_estilo_aire(f, p.lw))


def _reguladores_doble(p, d, xi, xd, y):
    """Los dos reguladores de un elemento de doble efecto, iguales: el aire entra libre hacia el cilindro."""
    if d.reg_exp:
        _regulador(p, xi, y, d.vexp, False)
    if d.reg_con:
        _regulador(p, xd, y, d.vcon, False)


def _detectores(p, d, pos, live, x_ini):
    """Detectores magnéticos y finales de carrera que se lleven; `x_ini` es dónde está el émbolo con el vástago contraído."""
    for k, etiqueta, lleva, donde in d.sensores:
        if not lleva:
            continue
        activo = neumatica.sensor_accionado(d, k, pos) if live else False
        if k.startswith("mag"):
            _detector_magnetico(p, x_ini + CARRERA * donde, etiqueta, activo)
        else:
            _final_de_carrera(p, x_ini + CARRERA * donde + VASTAGO + CABEZA / 2, etiqueta, activo, _pulsado(pos, donde))


def _vastago(p, xp):
    """Vástago (dos líneas) y su cabeza, más alta, a partir del émbolo en xp."""
    p.line((xp + 6, -8), (xp + VASTAGO, -8))
    p.line((xp + 6, 8), (xp + VASTAGO, 8))
    p.poly([(xp + VASTAGO, -ALTO_CABEZA), (xp + VASTAGO + CABEZA, -ALTO_CABEZA), (xp + VASTAGO + CABEZA, ALTO_CABEZA), (xp + VASTAGO, ALTO_CABEZA)])


def _dibuja_cilindro(p):
    d, live, miniatura, pos, vpos = _estado(p)                      # miniatura de la paleta: solo el cilindro
    ext = d.reposo == "ext"                                         # carrera por muelle: el muelle está al otro lado y el aire entra por el lado del vástago
    xp = -108 + CARRERA * pos                                       # émbolo
    # cuerpo, émbolo, muelle y vástago
    p.poly([(-120, -30), (120, -30), (120, 30), (-120, 30)])
    p.poly([(xp - 6, -30), (xp + 6, -30), (xp + 6, 30), (xp - 6, 30)], fill=p.base)
    if ext:
        _muelle(p, -116, xp - 6, 0, amp=24, n=7)
    else:
        _muelle(p, xp + 6, 116, 0, amp=24, n=7)
    _vastago(p, xp)
    x_aire, x_escape = (85, -112) if ext else (X0, 85)              # tomas de aire y de escape en la base del cuerpo
    p.poly([(x_aire - 6, 30), (x_aire, 16), (x_aire + 6, 30)])
    p.line((x_escape, 30), (x_escape, 40))
    p.poly([(x_escape - 7, 40), (x_escape + 7, 40), (x_escape, 52)])
    if miniatura:
        return
    _detectores(p, d, pos, live, -108)
    # línea de aire, reguladores (en su sitio aunque no se lleven) y válvula
    estilo = _estilo_aire(_flujo_simple(live, d, p.c.get("id")), p.lw)
    if ext:
        p.line((x_aire, 30), (x_aire, 45), (X0, 45), (X0, Y_VALVULA), **estilo)
    else:
        p.line((X0, 30), (X0, Y_VALVULA), **estilo)
    for y, (lleva, pct, inv) in zip(Y_REG, ((d.reg_exp, d.vexp, False), (d.reg_con, d.vcon, True))):
        if lleva:
            _regulador(p, X0, y, pct, inv)
    _valvula(p, d, Y_VALVULA, vpos, bool(live))


XL_D, XR_D = -105, 100       # las dos tomas de aire del cilindro de doble efecto: lado del émbolo y lado del vástago


def _dibuja_cilindro_doble(p):
    d, live, miniatura, pos, vpos = _estado(p)
    xp = -80 + CARRERA * pos                                        # émbolo
    p.poly([(-120, -30), (120, -30), (120, 30), (-120, 30)])
    p.poly([(xp - 6, -30), (xp + 6, -30), (xp + 6, 30), (xp - 6, 30)], fill=p.base)
    _vastago(p, xp)
    for x in (XL_D, XR_D):                                          # tomas de aire a los dos lados del émbolo
        p.poly([(x - 6, 30), (x, 16), (x + 6, 30)])
    if miniatura:
        return
    _detectores(p, d, pos, live, -80)
    _aire_doble(p, d, [(XL_D, 30)], [(XR_D, 30)], Y_ENLACE, Y_VALVULA_D, _flujo_doble(live, d, p.c.get("id"), vpos))
    _reguladores_doble(p, d, XL_D, XR_D, Y_REG[0])
    _valvula_doble(p, d, Y_VALVULA_D, vpos, bool(live))


# ---- actuador giratorio: media luna con dos tomas de aire, una pala que gira de izquierda a derecha y finales de carrera a izquierda, mitad y derecha
R_GIR = 110                  # radio de la media luna (su base está en y = 0)
P_GIR = 90                   # las tomas de aire, a ±P_GIR de su centro
L_PALA = 28                  # lo que sobresale la pala de la media luna
XL_G, XR_G = -P_GIR, P_GIR   # líneas de aire de los reguladores: caen rectas desde las tomas
Y_REG_G, Y_ENLACE_G, Y_VALVULA_G = 50, 180, 240
RHO_CAJA, RHO_RODILLO = 168, 136       # distancia al centro de la caja de un final de carrera y del rodillo libre (apretado: 10 más)
ANGULO_FC = {"fc0": math.pi, "fcm": math.pi / 2, "fc1": 0.0}


def _radial(rho, fi, dt=0.0):
    """Punto a la distancia `rho` del centro de la media luna, en el ángulo `fi` (π = izquierda, π/2 = arriba, 0 = derecha), con un desplazamiento
    `dt` a lo largo de la tangente."""
    return (rho * math.cos(fi) + dt * math.sin(fi), -rho * math.sin(fi) + dt * math.cos(fi))


def _pala(p, pos):
    """La pala que gira con el eje: sale de la media luna en su ángulo, de la izquierda (pos 0) a la derecha (pos 1)."""
    fi = math.pi * (1 - pos)
    c = -12 * math.cos(fi)                                          # a los lados queda apoyada en la base (arriba de ella), no cortada por ella
    p.line(_radial(R_GIR - 2, fi, c - 12), _radial(R_GIR + L_PALA, fi, c - 12), _radial(R_GIR + L_PALA, fi, c + 12), _radial(R_GIR - 2, fi, c + 12))


def _fin_de_carrera_giratorio(p, fi, etiqueta, activo, pulsado):
    """Final de carrera de rodillo colocado en el ángulo `fi`: el rodillo se aparta cuando la pala llega a él. Los laterales quedan una cuadrícula
    más arriba que la base, a la altura de la pala."""
    base = p.base
    if activo:
        p.base = RED
    arriba = math.sin(fi) > 0.5
    dy = 0.0 if arriba else -20 / ESCALA

    def r(rho):
        x, y = _radial(rho, fi)
        return (x, y + dy)
    c = r(RHO_CAJA + 15)
    ancho, alto = (28, 30) if arriba else (30, 28)                      # la caja, de lado según dónde esté
    p.poly([(c[0] - ancho / 2, c[1] - alto / 2), (c[0] + ancho / 2, c[1] - alto / 2), (c[0] + ancho / 2, c[1] + alto / 2),
            (c[0] - ancho / 2, c[1] + alto / 2)], fill=LAMP_OFF if activo else "")
    rho = RHO_RODILLO + 10 * pulsado
    p.line(r(RHO_CAJA), r(rho + 8))
    rc = r(rho)
    p.circle(rc[0], rc[1], 8)
    p.circle(rc[0], rc[1], 3)
    p.base = base
    e = r(RHO_CAJA + 15 + 29) if arriba else (c[0], c[1] - alto / 2 - 14)
    _texto(p, e[0], e[1], etiqueta)


def _dibuja_actuador_giratorio(p):
    d, live, miniatura, pos, vpos = _estado(p)
    arco = [(R_GIR * math.cos(math.pi * i / 48), -R_GIR * math.sin(math.pi * i / 48)) for i in range(49)]
    p.poly(arco)
    for x in (-P_GIR, P_GIR):                                       # tomas de aire en la base
        p.poly([(x - 6, 0), (x, -14), (x + 6, 0)])
    _pala(p, pos)
    if miniatura:
        return
    for k, etiqueta, lleva, donde in d.sensores:
        if lleva:
            activo = neumatica.sensor_accionado(d, k, pos) if live else False
            _fin_de_carrera_giratorio(p, ANGULO_FC[k], etiqueta, activo, _pulsado(pos, donde))
    _aire_doble(p, d, [(XL_G, 0)], [(XR_G, 0)], Y_ENLACE_G, Y_VALVULA_G,
                _flujo_doble(live, d, p.c.get("id"), vpos))
    _reguladores_doble(p, d, XL_G, XR_G, Y_REG_G)
    _valvula_doble(p, d, Y_VALVULA_G, vpos, bool(live))


# ---- ventosa: válvula 3/2 -> eyector (venturi con escape) -> ventosa. Sin detectores ni posición inicial
EJ_X = 130                   # el eyector y la ventosa, a la derecha de la línea de la toma 2 (X0)
Y_VALVULA_V = 325


def _vacuostato(p, x, etiqueta, activo):
    """Vacuostato: un cuadro con una V, a la izquierda de la línea del eyector a la ventosa, unido a ella por un punto; rojo y gris al haber vacío."""
    base = p.base
    if activo:
        p.base = RED
    p.line((x, 80), (x - 37, 80))
    p.poly([(x - 72, 63), (x - 37, 63), (x - 37, 97), (x - 72, 97)], fill=LAMP_OFF if activo else "")
    p.circle(x, 80, 2.5, fill=p.base)
    _texto(p, x - 54.5, 80, "V")
    p.base = base
    _texto(p, x - 77, 80, etiqueta, (-1, 0))


def _dibuja_ventosa(p):
    d, live, miniatura, _, vpos = _estado(p)
    aspira = bool(live) and live.cyl_dest.get(p.c.get("id")) == 1                 # con la bobina de aspirar (o la última orden de una biestable): hace vacío
    x = EJ_X
    if not miniatura:
        p.poly([(x - 40, -26), (x + 40, -26), (x + 40, 26), (x - 40, 26)])                          # eyector
        p.line((x - 30, -18), (x - 15, -12), (x, -9), (x + 15, -12), (x + 30, -18))
        p.line((x - 30, 18), (x - 15, 12), (x, 9), (x + 15, 12), (x + 30, 18))
        p.line((X0, Y_VALVULA_V), (X0, 0), (x + 66, 0), **_estilo_aire(_flujo_ventosa(live, p.c.get("id")), p.lw))       # del 2 de la válvula, atravesándolo, al escape
        p.poly([(x + 66, -9), (x + 66, 9), (x + 86, 0)])
        p.circle(x, 0, 2.5, fill=p.base)
    p.line((x, 0), (x, 160))
    p.poly([(x - 41, 160), (x + 41, 160), (x + 41, 188), (x - 41, 188)])                             # ventosa
    p.line((x - 41, 170), (x + 41, 170))
    p.poly([(x - 41, 188), (x + 41, 188), (x + 68, 212), (x - 68, 212)], fill=GREEN_PALE if aspira else "")
    if miniatura:
        return
    if d.vacuostato:
        _vacuostato(p, x, d.evac, aspira)
    _valvula(p, d, Y_VALVULA_V, vpos, bool(live))
