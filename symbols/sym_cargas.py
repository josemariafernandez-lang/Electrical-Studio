"""Símbolos de bobinas, pilotos, temporizadores, contadores, biestables, válvulas y zumbador."""
import math
from model import COUNTER_DEFAULTS, LAMP_OFF, lamp_colors
from consts import BLACK, WHITE
from .symcore import COIL_ON_LINE, COL_ACTIVE, TEXT_PX, symbol


# ------------------------------------------------------------------------ cargas --
@symbol("COIL", "LAMP")
def _load(p):
    e = p.info["terms"][1][1]                               # distancia del terminal al centro
    hh = {"COIL": 15, "LAMP": 20}.get(p.t, 10)
    p.line((0, -e), (0, -hh), color=p.tcols[0])
    p.line((0, hh), (0, e), color=p.tcols[1])
    if p.t == "LAMP":
        on, _ = lamp_colors(p.c)                            # círculo de dos cuadrículas
        if p.live and p.active:                             # alimentado: se ilumina
            fill = LAMP_OFF if on == WHITE else on      # el blanco se ilumina en gris
        else:
            fill = ""                                       # sin alimentar o en edición: blanco
        p.circle(0, 0, 20, fill=fill)
        p.line((-14, -14), (14, 14))
        p.line((-14, 14), (14, -14))
    else:
        hw = 30 if p.t == "COIL" else 12
        coil_on = p.t == "COIL" and p.active                # bobina alimentada: gris y contorno rojo
        p.poly([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)],
               fill=LAMP_OFF if coil_on else (COL_ACTIVE if p.active else ""),
               outline=COIL_ON_LINE if coil_on else None)


@symbol("COIL_UV", "COIL_SHUNT")
def _release_coil(p):
    """Bobinas de disparo: de mínima tensión («U<») y de apertura (contacto abierto)."""
    p.line((0, -40), (0, -15), color=p.tcols[0])
    p.line((0, 15), (0, 40), color=p.tcols[1])
    _relay_box(p)                                           # del tamaño de una bobina normal
    if p.t == "COIL_UV":
        p.text(-6, -1, "U", 14)
        p.line((14, -6), (8, 0), (14, 6))                   # chevrón «<»
    else:
        p.line((-22, 4), (-12, 4))
        p.line((-12, 4), (10, -6))
        p.line((14, 4), (22, 4))


def _relay_box(p, hw=30, hh=15, counting=False):
    """Rectángulo de una bobina; alimentada se rellena de gris y el contorno pasa a rojo.
    `counting`: temporizador con la bobina alimentada que aún no ha terminado de contar
    (solo el contorno en rojo, sin relleno)."""
    on = p.active
    p.poly([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)],
           fill=LAMP_OFF if on else "", outline=COIL_ON_LINE if (on or counting) else None)


PULSE_GLYPH = [(-26, 4), (-21, 4), (-21, -5), (-15, -5), (-15, 4), (-11, 4)]


@symbol("TON", "TOFF", "TONOFF", "FLASH")
def _timer(p):
    """Temporizadores: bobina con una cabecera que indica la función (aspa, negro, impulsos)."""
    t = p.t
    p.line((0, -40), (0, -15), color=p.tcols[0])
    p.line((0, 15), (0, 40), color=p.tcols[1])
    counting = bool(p.live and not p.active and p.live.last.energized.get(p.c["id"]))
    _relay_box(p, counting=counting)
    if t == "TON":                                          # aspa: retardo a la conexión
        p.line((-8, -15), (-8, 15))
        p.line((-30, -15), (-8, 15))
        p.line((-30, 15), (-8, -15))
    elif t == "TOFF":                                       # cabecera negra: a la desconexión
        p.poly([(-30, -15), (-8, -15), (-8, 15), (-30, 15)], fill=BLACK, outline=BLACK)
    elif t == "TONOFF":                                     # aspa y negro: conexión-desconexión
        p.line((-20, -15), (-20, 15))
        p.line((-30, -15), (-20, 15))
        p.line((-30, 15), (-20, -15))
        p.poly([(-20, -15), (-6, -15), (-6, 15), (-20, 15)], fill=BLACK, outline=BLACK)
    else:                                                   # relé intermitente
        p.line((-8, -15), (-8, 15))
        p.line(*PULSE_GLYPH)


@symbol("CTUD", "CTDIR")
def _counter(p):
    """Contador: rectángulo ancho con cinco entradas arriba (A1 y cuatro señales) y A2 abajo.
    Debajo del rectángulo se escriben ON, OFF y PV; al simular, el valor de cuenta."""
    for i in range(5):
        x = -120 + 60 * i
        p.line((x, -60), (x, -40), color=p.tcols[i])
    p.line((-120, 40), (-120, 60), color=p.tcols[5])
    c = p.c
    on = bool(p.live and p.live.cout.get(c["id"]))          # gris oscuro solo con la salida en ON
    p.poly([(-140, -40), (140, -40), (140, 40), (-140, 40)], fill="#616161" if on else "")
    if c["label"]:                                          # sin textos en las miniaturas
        for x, key, nm in ((-36, "cnt_on", "ON"), (36, "cnt_off", "OFF"), (112, "cnt_pv", "PV")):
            p.text(x, 54, f"{nm}: {c.get(key, COUNTER_DEFAULTS[key]):g}", 14)
        if p.live:
            p.text(0, 0, f"CV: {p.live.count.get(c['id'], 0)}", TEXT_PX,
                   color=WHITE if on else None)


@symbol("TELERR")
def _telerruptor(p):
    """Telerruptor (relé de impulso): bobina con el escalón y la salida mecánica a la derecha."""
    p.line((0, -40), (0, -15), color=p.tcols[0])
    p.line((0, 15), (0, 40), color=p.tcols[1])
    _relay_box(p)
    p.line((-17, 7), (0, 7), (0, -6), (17, -6))
    p.line((30, 0), (40, 0))


@symbol("BIESTABLE")
def _biestable(p):
    """Relé biestable: dos devanados (A1 conecta, B1 desconecta) y un común A2."""
    p.line((-20, -40), (-20, -15), color=p.tcols[0])
    p.line((20, -40), (20, -15), color=p.tcols[1])
    p.line((0, 15), (0, 40), color=p.tcols[2])
    _relay_box(p)
    p.line((-22, 15), (-8, -15))
    p.line((8, -15), (22, 15))


@symbol("VALVE")
def _valve(p):
    """Electroválvula: bobina con diagonal y el símbolo de válvula unido a la derecha."""
    p.line((0, -40), (0, -15), color=p.tcols[0])
    p.line((0, 15), (0, 40), color=p.tcols[1])
    _relay_box(p)
    p.line((-15, 15), (15, -15))
    p.line((30, 0), (45, 0))
    p.poly([(38, -22), (52, -22), (45, 0)])
    p.poly([(38, 22), (52, 22), (45, 0)])


@symbol("BUZZER")
def _buzzer(p):
    """Zumbador: las patillas terminan en una media luna (lado plano a la derecha).
    Alimentado se rellena de gris y el contorno pasa a rojo."""
    p.line((0, -40), (0, -13), color=p.tcols[0])
    p.line((0, 13), (0, 40), color=p.tcols[1])
    xs = 40 - math.sqrt(20 ** 2 - 13 ** 2)                  # donde las patillas tocan la curva
    arc = [(40 - 20 * math.cos(math.radians(a)), 20 * math.sin(math.radians(a)))
           for a in range(-90, 91, 15)]
    if p.active:
        p.poly(arc, fill=LAMP_OFF, outline=LAMP_OFF)
    col = COIL_ON_LINE if p.active else None
    p.line(*arc, color=col)
    p.line((40, -20), (40, 20), color=col)
    p.line((0, -13), (xs, -13), color=col)
    p.line((0, 13), (xs, 13), color=col)


@symbol("VOLT")
def _voltimetro(p):
    """Voltímetro: círculo de dos cuadrículas con «V»; simulando, la tensión que mide a su derecha."""
    p.line((0, -40), (0, -20), color=p.tcols[0])
    p.line((0, 20), (0, 40), color=p.tcols[1])
    p.circle(0, 0, 20)
    p.text(0, 0, "V", 24)
    if p.live:
        p.text(58, 0, f"{p.live.tension_medida(p.c):.2f} V", TEXT_PX, color="#8e24aa")
