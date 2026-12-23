"""Símbolos de contactos auxiliares, temporizados, conmutados, selectores y de potencia."""
import math
from model import SELECTORS, TIMED, TRIP_TYPES
from consts import RED_PALE
from .symcore import AUX_CONTACTS, NC_TYPES, _dashed, _poles, symbol


# --------------------------------------------------------------------- contactos --
@symbol(*AUX_CONTACTS)
def _aux_contact(p):
    """Pulsadores y contactos auxiliares: cuatro cuadrículas de alto."""
    top, bot = p.tcols[0], p.tcols[1]
    nc = p.t in NC_TYPES
    p.line((0, -40), (0, -20), color=top)
    p.line((0, 20), (0, 40), color=bot)
    if nc:
        p.line((0, -20), (20, -20), color=top)              # gancho donde apoya la cuchilla
        tip = (20, -20) if p.closed else (-20, -20)
    else:
        tip = (0, -20) if p.closed else (-20, -20)
    p.line((0, 20), tip, color=bot if p.closed else p.base)
    if p.t == "LS_NO" or p.t == "LS_NC":                    # final de carrera: rodillo
        xs = -24
        p.circle(-30, 0, 6)
    elif p.t in ("ESTOP_NO", "ESTOP_NC"):                   # seta: media circunferencia hacia la izquierda
        xs = -24
        arc = [(-24, -11), (-30, -10), (-35, -6), (-37, 0), (-35, 6), (-30, 10), (-24, 11)]
        p.poly(arc)
    elif p.t in ("PEDAL_NO", "PEDAL_NC"):                   # pedal: marca de verificación con enlace discontinuo
        p.line((-42, 5), (-37, 10), (-27, -10))
        _dashed(p, -32, _link_end(p, nc))
        return
    elif p.t in ("THERMO", "PRESS"):                        # sensor de temperatura o presión: recuadro con θ o P
        p.poly([(-50, -13), (-24, -13), (-24, 13), (-50, 13)])
        if p.t == "THERMO":
            p.line(*[(-37 + 4.5 * math.cos(math.radians(a)), 6.5 * math.sin(math.radians(a)))
                     for a in range(0, 361, 20)])
            p.line((-42, 0), (-32, 0))
        else:
            p.line((-41, 8), (-41, -8), (-34, -8), (-31, -5), (-31, -2), (-34, 1), (-41, 1))
        _dashed(p, -24, _link_end(p, nc))
        return
    elif p.t in ("KEY_NO", "KEY_NC"):                       # llave: ojo de cerradura con enlace discontinuo
        p.circle(-36, -6, 6)
        p.line((-39, 0), (-43, 11), (-29, 11), (-33, 0))
        _dashed(p, -29, _link_end(p, nc))
        return
    elif p.t == "SW_NO":                         # interruptor: enclavamiento
        xs = -30
        p.line((-30, -10), (-30, 10))
        p.line((-30, -10), (-22, -10))
        p.line((-38, 10), (-30, 10))
    elif p.t in TRIP_TYPES:                                 # recuadro con el símbolo de la protección
        xs = -24
        _trip_box(p)
    elif p.t in TIMED:                                      # contacto temporizado
        _tc_head(p, -20, tip[0] / 2)
        return
    elif p.t in ("PB_NO", "PB_NC"):                         # cabeza del pulsador
        xs = -30
        p.line((-30, -11), (-30, 11))
        p.line((-30, -11), (-20, -11))
        p.line((-30, 11), (-20, 11))
    else:
        return                                              # contactos auxiliares: sin enlace
    mx = tip[0] / 2                                         # enlace con la cuchilla
    if nc and p.closed:                                     # NC en reposo: punta, hueco y raya
        p.line((xs, 0), (-20, 0))
        p.line((-13, 0), (mx - 10, 0))
    else:                                                   # el enlace llega hasta la cuchilla
        p.line((xs, 0), (mx, 0))


def _link_end(p, nc):
    """Punto de la cuchilla hasta el que llega el enlace discontinuo."""
    tip = (20, -20) if (nc and p.closed) else ((0, -20) if p.closed else (-20, -20))
    return tip[0] / 2


def _trip_box(p):
    """Recuadro del actuador de disparo: sobrecarga (térmico), cortocircuito (I>) o ambos."""
    both = "OLSC" in p.t
    h = 26 if both else 13
    p.poly([(-50, -h), (-24, -h), (-24, h), (-50, h)], fill=RED_PALE if p.tripped else "")   # rojo si ha disparado
    ol = p.t.startswith("TRIP_OL")                          # TRIP_OL_* y TRIP_OLSC_*
    sc = p.t.startswith("TRIP_SC") or both
    if both:
        p.line((-50, 0), (-24, 0))
    cx = -37
    if sc:
        cy = -13 if both else 0
        p.line((cx - 6, cy - 7), (cx - 6, cy + 7))
        p.line((cx - 1, cy - 7), (cx + 7, cy), (cx - 1, cy + 7))
    if ol:
        cy = 13 if both else 0
        p.line((cx - 5, cy - 10), (cx - 5, cy - 4), (cx + 5, cy - 4), (cx + 5, cy + 5),
               (cx - 5, cy + 5), (cx - 5, cy + 10))


@symbol("CONT_CO", "LS_CO", "TRIP_OL_CO", *[k for k, (_, pole) in TIMED.items() if pole == "CO"])
def _changeover(p):
    """Contacto conmutado: común arriba, reposo (NC) abajo a la izquierda y NA a la derecha."""
    com, nc, no = p.tcols
    p.line((0, -40), (0, -20), color=com)
    p.line((-20, 20), (-20, 40), color=nc)
    p.line((20, 20), (20, 40), color=no)
    p.line((-20, 20), (-12, 20), color=nc)                  # topes donde apoya la cuchilla
    p.line((12, 20), (20, 20), color=no)
    tip = (16, 20) if p.closed else (-16, 20)
    p.line((0, -20), tip, color=no if p.closed else nc)
    if p.t == "LS_CO":                                      # final de carrera: rodillo y enlace
        p.circle(-40, 0, 6)
        _dashed(p, -34, tip[0] / 2)
    elif p.t == "TRIP_OL_CO":                               # disparo por sobrecarga
        _trip_box(p)
        _dashed(p, -24, tip[0] / 2)
    elif p.t in TIMED:                                      # contacto temporizado
        _tc_head(p, -40, tip[0] / 2)


def _tc_head(p, x0, mx):
    """Cabeza de un contacto temporizado: arco hacia la izquierda (a la conexión), hacia la
    derecha (a la desconexión) o círculo (ambas), con enlace discontinuo hasta la cuchilla.
    `x0` es donde empieza el enlace."""
    func = TIMED[p.t][0]
    r = 13
    sweep = [math.radians(a) for a in range(-90, 91, 15)]
    if func == "ON":                                        # «(»: curva a la izquierda
        c = x0 - 7
        p.line(*[(c - r * math.cos(a), r * math.sin(a)) for a in sweep])
        p.line((x0 - 20, 0), (c, 0))
    elif func == "OFF":                                     # «)»: curva a la derecha
        c = x0 - 20
        p.line(*[(c + r * math.cos(a), r * math.sin(a)) for a in sweep])
        p.line((c, 0), (x0 - 7, 0))
    else:                                                   # círculo con la barra por el centro
        cx = x0 - r                                         # dos semicírculos sin unir
        for s0, s1 in ((115, 245), (-65, 65)):
            p.line(*[(cx + r * math.cos(math.radians(a)), -r * math.sin(math.radians(a)))
                     for a in range(s0, s1 + 1, 10)])
        p.line((x0 - 2 * r, 0), (x0, 0))
    _dashed(p, x0, mx, dash=12, gap=8)


HEAD_X = {"SEL2": -55, "SEL3_I0II": -55, "SEL3_III": -80, "CROSS": -60}


POSITION_TEXT = {"SEL3_I0II": "I -0 -II", "SEL3_III": "I -II -III"}


@symbol("SEL2", "SEL3_I0II", "SEL3_III", "CROSS")
def _selector(p):
    """Conmutadores y selectores: cabeza con enlace discontinuo y contactos con tope."""
    t, hx = p.t, HEAD_X[p.t]
    terms = p.info["terms"]
    links = SELECTORS[t]["links"][p.pos]
    p.line((hx, -10), (hx, 10))                             # cabeza del selector
    p.line((hx, -10), (hx + 8, -10))
    p.line((hx - 8, 10), (hx, 10))
    if t == "CROSS":
        for i, (tx, ty) in enumerate(terms):                # patillas y topes
            y = 20 if ty > 0 else -20
            p.line((tx, ty), (tx, y), color=p.tcols[i])
            p.line((tx, y), (tx + (8 if tx < 0 else -8), y), color=p.tcols[i])
        for a, b in links:                                  # cada unión va de un tope a otro
            (ax, ay), (bx, by) = terms[a], terms[b]
            p.line((ax * 0.8, -20 if ay < 0 else 20), (bx * 0.8, -20 if by < 0 else 20),
                   color=p.tcols[a])
        bx = 0 if p.pos == 0 else -16
        _dashed(p, hx, bx)
        return
    p.line((0, -40), (0, -20), color=p.tcols[0])
    tip = 0
    for i in range(1, len(terms)):                          # patillas inferiores con su tope
        tx = terms[i][0]
        p.line((tx, 20), (tx, 40), color=p.tcols[i])
        if tx == 0:                                         # tope central, simétrico
            p.line((-8, 20), (8, 20), color=p.tcols[i])
        else:
            p.line((tx, 20), (tx + (8 if tx < 0 else -8), 20), color=p.tcols[i])
    on = None
    for a, b in links:
        on = b
    if on is None:                                          # posición 0: cuchilla recta, sin tocar
        p.line((0, -20), (0, 20), color=p.base)
        tip = 0
    else:
        tx = terms[on][0]
        tip = tx + (4 if tx < 0 else -4 if tx > 0 else 0)
        p.line((0, -20), (tip, 20), color=p.tcols[0])
    _dashed(p, hx, tip / 2)
    if t in POSITION_TEXT:                                  # posiciones, sobre el enlace
        p.text(-48 if t == "SEL3_I0II" else -60, -26, POSITION_TEXT[t], 11)


@symbol("CONT_P2", "CONT_P3", "CONT_P4")
def _power_contacts(p):
    """Contactos de potencia de 2, 3 o 4 polos (cuatro cuadrículas de alto)."""
    xs = _poles(p)
    mids = []
    for i, xo in enumerate(xs):
        top, bot = p.tcols[2 * i], p.tcols[2 * i + 1]
        p.line((xo, -40), (xo, -20), color=top)
        p.line((xo, 20), (xo, 40), color=bot)
        tip = (xo, -20) if p.closed else (xo - 20, -20)
        p.line((xo, 20), tip, color=bot if p.closed else p.base)
        mids.append(tip[0] / 2 + xo / 2)
    for m in mids:
        p.line((m - 6, 0), (m + 8, 0))
    for a, b in zip(mids, mids[1:]):
        _dashed(p, a + 8, b - 6, dash=6, gap=4)


@symbol("CONT_SUB")
def _contactos_sub(p):
    """Dos contactos NA con el común arriba (8) y cada uno a su borna abajo (7 a la izquierda, 6 a la derecha)."""
    com, izq, der = p.tcols
    p.line((0, -60), (0, -28), color=com)
    p.line((-20, -28), (20, -28), color=com)
    for x, col, cerrado in ((-20, izq, p.dual[0]), (20, der, p.dual[1])):
        p.line((x, -28), (x, -20), color=com)
        p.line((x, 20), (x, 40), color=col)
        tip = (x, -20) if cerrado else (x - 15, -20)
        p.line((x, 20), tip, color=col if cerrado else p.base)
