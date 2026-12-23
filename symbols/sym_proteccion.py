"""Símbolos de fusibles, relé térmico, seccionadores, magnetotérmicos, diferenciales y sobretensiones."""
import math
from model import FUSE_SWITCHES
from consts import RED_PALE
from .symcore import _dash_line, _lead4, _poles, symbol


_S30, _C30 = 0.5, 0.866                                  # sen y cos de 30°


def _fuse_body(p, xo, top, bot, tilted):
    """Cartucho fusible: vertical, o girado 30° sobre su articulación inferior (abierto)."""
    if not tilted:
        p.line((xo, -20), (xo, 20), color=top)
        p.poly([(xo - 6, -20), (xo + 6, -20), (xo + 6, 20), (xo - 6, 20)], fill=p.trip_fill)
        return
    tip = (xo - 40 * _S30, 20 - 40 * _C30)
    px, py = 6 * _C30, -6 * _S30                          # semiancho, perpendicular al eje
    p.poly([(xo - px, 20 - py), (xo + px, 20 + py), (tip[0] + px, tip[1] + py),
            (tip[0] - px, tip[1] - py)], fill=p.trip_fill)
    p.line((xo, 20), tip)


@symbol("FUSE1P", "FUSE1N", "FUSE3P", "FUSE3N", "FSW1", "FSW1N", "FSW3", "FSW3N")
def _fuse4(p):
    """Fusibles y seccionadores con fusible; los de «N» llevan un último polo sin fusible
    (línea con topes en los fusibles, cuchilla en los seccionadores)."""
    xs = _poles(p)
    sw = p.t in FUSE_SWITCHES
    neutral = p.t.endswith("N")
    for i, xo in enumerate(xs):
        top, bot = _lead4(p, i, xo)
        if neutral and i == len(xs) - 1:
            if sw:
                tip = (xo, -20) if p.closed else (xo - 40 * _S30, 20 - 40 * _C30)
                p.line((xo, 20), tip, color=bot if p.closed else p.base)
            else:
                p.line((xo, -20), (xo, 20), color=top)
                p.line((xo - 6, -20), (xo + 6, -20))
                p.line((xo - 6, 20), (xo + 6, 20))
        else:
            _fuse_body(p, xo, top, bot, sw and not p.closed)


@symbol("RT3")
def _thermal_relay(p):
    """Relé térmico de potencia: recuadro único con el bimetal («⊐») de cada polo."""
    xs = _poles(p)
    x0, xl = xs[0], xs[-1]
    p.poly([(x0 - 10, -20), (xl + 24, -20), (xl + 24, 20), (x0 - 10, 20)],
           fill=RED_PALE if p.tripped else "")
    for i, xo in enumerate(xs):
        top, bot = p.tcols[2 * i], p.tcols[2 * i + 1]
        p.line((xo, -40), (xo, -20), color=top)
        p.line((xo, 20), (xo, 40), color=bot)
        p.line((xo, -20), (xo, -10), (xo + 14, -10), (xo + 14, 10), (xo, 10), (xo, 20))


@symbol("DISC2", "DISC3", "DISC4")
def _disconnector(p):
    """Interruptor seccionador: cuchillas con tope y, a la izquierda, el mando con su muesca."""
    xs = _poles(p)
    for i, xo in enumerate(xs):
        bot = _lead4(p, i, xo)[1]
        p.line((xo - 8, -20), (xo + 8, -20))                   # tope
        if p.closed:
            p.line((xo, 20), (xo, -20), color=bot)
        else:
            p.line((xo, 20), (xo - 16, -28), color=p.base)
    x0 = xs[0]
    p.line((x0 - 64, -10), (x0 - 64, 10))                     # mando
    p.line((x0 - 64, 0), (x0 - 50, 0))
    p.line((x0 - 50, 0), (x0 - 40, 16), (x0 - 30, 0))
    p.line((x0 - 30, 0), (x0 - 7, 0))


@symbol("MT1P", "MT1N", "MT2P", "MT3P", "MT3N", "MT4P", "GM3")
def _magneto(p):
    """Interruptor automático magnetotérmico: cuchilla, disparador térmico y magnético por polo
    (caja de dos filas), mando con cruz a la izquierda y los polos «N» solo con cuchilla."""
    xs = _poles(p)
    neutral = p.t.endswith("N")
    bx0 = None
    for i, xo in enumerate(xs):
        top, bot = p.tcols[2 * i], p.tcols[2 * i + 1]
        p.line((xo, -80), (xo, -60), color=top)               # conductor superior
        tip = (xo, -60) if p.closed else (xo - 20, -60)
        p.line((xo, -20), tip, color=top if p.closed else p.base)   # cuchilla
        bx = xo if p.closed else xo - 10                      # donde la cruza el mando
        if i == 0:
            bx0 = bx
        p.line((bx - 8, -40), (bx + 8, -40))
        if neutral and i == len(xs) - 1:
            p.line((xo, -20), (xo, 60), color=bot)
            continue
        p.line((xo, -20), (xo, 0), color=bot if p.closed else top)
        p.poly([(xo - 20, 0), (xo + 20, 0), (xo + 20, 40), (xo - 20, 40)], fill=p.trip_fill)
        p.line((xo - 20, 20), (xo + 20, 20))
        p.line((xo, 0), (xo, 5), (xo + 9, 5), (xo + 9, 14), (xo, 14), (xo, 20))   # térmico
        p.line((xo, 24), (xo, 36), color=bot)                  # magnético: I>
        p.line((xo + 3, 24), (xo + 11, 30), (xo + 3, 36))
        p.line((xo, 40), (xo, 60), color=bot)
    x0 = xs[0]
    p.line((x0 - 90, -50), (x0 - 90, -30))                    # mando
    p.line((x0 - 90, -40), (x0 - 74, -40))
    p.poly([(x0 - 74, -52), (x0 - 50, -52), (x0 - 50, -28), (x0 - 74, -28)])
    p.line((x0 - 62, -52), (x0 - 62, -28))
    p.line((x0 - 74, -40), (x0 - 50, -40))
    p.line((x0 - 50, -40), (bx0 + 8, -40))
    _dash_line(p, (x0 - 62, -28), (x0 - 62, 30), 6, 6)        # unión mecánica con los disparadores
    _dash_line(p, (x0 - 62, 10), (x0 - 20, 10), 6, 6)
    _dash_line(p, (x0 - 62, 30), (x0 - 20, 30), 6, 6)


@symbol("RCD2", "RCD4")
def _rcd(p):
    """Interruptor automático diferencial: cuchillas, mando con cruz a la izquierda y, sobre los
    polos, el óvalo del disparador diferencial con su unión discontinua con el mando."""
    xs = _poles(p)
    x0, x1 = xs[0], xs[-1]
    bx0 = None
    for i, xo in enumerate(xs):
        top, bot = p.tcols[2 * i], p.tcols[2 * i + 1]
        p.line((xo, -60), (xo, -40), color=top)
        tip = (xo, -40) if p.closed else (xo - 20, -40)
        p.line((xo, 0), tip, color=top if p.closed else p.base)         # cuchilla
        p.line((xo, 0), (xo, 20), color=top if p.closed else bot)
        p.line((xo, 40), (xo, 60), color=bot)
        bx = xo if p.closed else xo - 10                                # donde la cruza el mando
        if i == 0:
            bx0 = bx
        p.line((bx - 8, -20), (bx + 8, -20))
    # óvalo (rectángulo con extremos semicirculares) y polos que lo atraviesan
    r, pts = 10, []
    for k in range(0, 13):                                              # extremo derecho
        a = -math.pi / 2 + math.pi * k / 12
        pts.append((x1 + 2 + r * math.cos(a), 30 + r * math.sin(a)))
    for k in range(0, 13):                                              # extremo izquierdo
        a = math.pi / 2 + math.pi * k / 12
        pts.append((x0 - 2 + r * math.cos(a), 30 + r * math.sin(a)))
    p.poly(pts, fill=p.trip_fill)
    for i, xo in enumerate(xs):
        p.line((xo, 20), (xo, 40), color=p.tcols[2 * i + 1])
    p.line((x0 - 70, -30), (x0 - 70, -10))                              # mando
    p.line((x0 - 70, -20), (x0 - 54, -20))
    p.poly([(x0 - 54, -32), (x0 - 30, -32), (x0 - 30, -8), (x0 - 54, -8)])
    p.line((x0 - 42, -32), (x0 - 42, -8))
    p.line((x0 - 54, -20), (x0 - 30, -20))
    p.line((x0 - 30, -20), (bx0 + 8, -20))
    _dash_line(p, (x0 - 42, -8), (x0 - 42, 30), 6, 6)                   # unión con el diferencial
    _dash_line(p, (x0 - 42, 30), (x0 - 12, 30), 6, 6)


@symbol("SPD1", "SPD3")
def _spd(p):
    """Limitador de sobretensiones: por cada fase dos diodos enfrentados, un común abajo
    y el recuadro discontinuo del aparato."""
    xs = _poles(p)
    x0, xl = xs[0], xs[-1]
    low = p.tcols[-1]
    for i, xo in enumerate(xs):
        p.line((xo, -60), (xo, -20), color=p.tcols[i])
        p.poly([(xo - 8, -20), (xo + 8, -20), (xo, -6)], fill=p.base)
        p.poly([(xo - 8, 20), (xo + 8, 20), (xo, 6)], fill=p.base)
        p.line((xo, 20), (xo, 30), color=low)
    p.line((x0, 30), (xl, 30), color=low)
    p.line((x0, 30), (x0, 60), color=low)
    x_a, x_b = x0 - 20, xl + 20
    for a, b in (((x_a, -40), (x_b, -40)), ((x_a, 40), (x_b, 40)),
                 ((x_a, -40), (x_a, 40)), ((x_b, -40), (x_b, 40))):
        _dash_line(p, a, b, 8, 6)
    for a, b in zip(xs, xs[1:]):                              # separación entre fases
        _dash_line(p, ((a + b) / 2, -40), ((a + b) / 2, 40), 8, 6)


COMBINED_OVP = ("SPDC1", "SPDC3")


@symbol("OVP1", "OVP3", "SPDC1", "SPDC3", "DMAG3")
def _overvoltage(p):
    """Protector de sobretensiones: cuchillas, disparador de tensión «U>» por polo y mando con
    cruz; el combinado añade térmico, «I>» y los limitadores (diodos enfrentados) con PE."""
    comb = p.t in COMBINED_OVP
    terms = p.info["terms"]
    n = (len(terms) - 1) // 2 if comb else len(terms) // 2
    xs = sorted({tx for tx, _ in terms[:2 * n]})
    x0, xl = xs[0], xs[-1]
    yt, yb_box, yb = (40, 100, 120) if comb else (20, 40, 60)
    step = min(20, 24 / (n - 1)) if n > 1 else 20
    bx0 = None
    for i, xo in enumerate(xs):
        top, bot = p.tcols[2 * i], p.tcols[2 * i + 1]
        p.line((xo, -60), (xo, -40), color=top)
        tip = (xo, -40) if p.closed else (xo - 20, -40)
        p.line((xo, 0), tip, color=top if p.closed else p.base)         # cuchilla
        bx = xo if p.closed else xo - 10                                # donde la cruza el mando
        if i == 0:
            bx0 = bx
        p.line((bx - 8, -20), (bx + 8, -20))
        p.line((xo, 0), (xo, yt), color=top if p.closed else bot)
        p.poly([(xo - 20, yt), (xo + 20, yt), (xo + 20, yb_box), (xo - 20, yb_box)], fill=p.trip_fill)
        if comb:
            p.line((xo - 20, 60), (xo + 20, 60))
            p.line((xo - 20, 80), (xo + 20, 80))
            p.line((xo, 40), (xo, 45), (xo + 9, 45), (xo + 9, 54), (xo, 54), (xo, 60))  # térmico
            p.line((xo, 64), (xo, 76), color=bot)                       # I>
            p.line((xo + 3, 64), (xo + 11, 70), (xo + 3, 76))
            p.text(xo, 90, "U>", 10, bold=True)
        else:
            p.text(xo, 30, "I>" if p.t == "DMAG3" else "U>", 10, bold=True)
        p.line((xo, yb_box), (xo, yb), color=bot)
    # mando
    p.line((x0 - 70, -30), (x0 - 70, -10))
    p.line((x0 - 70, -20), (x0 - 54, -20))
    p.poly([(x0 - 54, -32), (x0 - 30, -32), (x0 - 30, -8), (x0 - 54, -8)])
    p.line((x0 - 42, -32), (x0 - 42, -8))
    p.line((x0 - 54, -20), (x0 - 30, -20))
    p.line((x0 - 30, -20), (bx0 + 8, -20))
    rows = (50, 70, 90) if comb else (30,)
    _dash_line(p, (x0 - 42, -8), (x0 - 42, rows[-1]), 6, 6)             # unión con los disparadores
    for ry in rows:
        _dash_line(p, (x0 - 42, ry), (x0 - 20, ry), 6, 6)
    if not comb:
        return
    xr = xl + 20                                                        # limitadores
    p.poly([(xr, 40), (xr + 40 * n, 40), (xr + 40 * n, 100), (xr, 100)])
    low = p.tcols[-1]
    for k in range(n):
        cx = xl + 40 + 40 * k
        yb_k = 32 - step * k
        p.line((xs[k], yb_k), (cx, yb_k), (cx, 52), color=p.tcols[2 * k])
        p.poly([(cx - 8, 52), (cx + 8, 52), (cx, 65)], fill=p.base)
        p.poly([(cx - 8, 88), (cx + 8, 88), (cx, 75)], fill=p.base)
        p.line((cx, 88), (cx, 94), color=low)
        if k:
            _dash_line(p, (xr + 40 * k, 40), (xr + 40 * k, 100), 8, 6)
    p.line((xl + 40, 94), (xl + 40 * n, 94), color=low)
    p.line((xl + 40, 94), (xl + 40, 120), color=low)
