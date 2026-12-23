"""Símbolos de detectores, fotocélulas y barreras."""
import math
from model import DETECTORS
from consts import RED
from model import LAMP_OFF
from .symcore import TEXT_PX, WHITE, symbol


@symbol(*DETECTORS)
def _detector(p):
    """Detector inductivo: recuadro con el sensor (rombo) y un pequeño contacto NA/NC.
    Los terminales salen del centro del recuadro; el contacto es solo un dibujo."""
    nc = p.info.get("nc")
    three = p.info.get("wires") == 3
    on = bool(p.live and p.live.detectando(p.c))      # detectando: líneas en rojo y fondo gris, como un temporizador activo
    if on:
        p.base = RED
    p.poly([(-80, -40), (80, -40), (80, 40), (-80, 40)], fill=LAMP_OFF if on else "")
    p.line((0, -60), (0, -40), color=p.tcols[0])
    p.line((0, 40), (0, 60), color=p.tcols[1])
    if p.info.get("sensor") == "mag":                        # imán en forma de C, macizo
        p.poly([(-61, -13), (-45, -13), (-45, -5), (-53, -5), (-53, 5), (-45, 5), (-45, 13), (-61, 13)],
               fill=p.base)
    elif p.info.get("sensor") == "cap":                        # condensador: dos placas
        p.line((-54, -28), (-54, -6))
        p.line((-72, -6), (-36, -6))
        p.line((-72, 6), (-36, 6))
        p.line((-54, 6), (-54, 28))
    elif p.info.get("sensor") != "foto":                     # placa con vástago
        p.line((-54, -28), (-54, 28))
        p.poly([(-62, -14), (-46, -14), (-46, 14), (-62, 14)], fill=p.base)
    if p.info.get("sensor") == "foto":                       # fotocélula: luz entrante, fototransistor y «R»
        p.line((-108, 0), (-90, 0))
        p.poly([(-80, 0), (-92, -5), (-92, 5)], fill=p.base)
        p.line((-62, -16), (-62, 16), width=p.lw * 2)        # base
        p.line((-62, -6), (-46, -16), (-46, -28))            # colector
        p.line((-62, 6), (-46, 16), (-46, 28))               # emisor, con su flecha
        p.poly([(-46, 16), (-56, 15), (-50, 7)], fill=p.base)
        p.text(2, 0, "R", TEXT_PX + 4)
    else:
        p.poly([(-28, 0), (0, -28), (28, 0), (0, 28)])       # sensor: cuadrado girado 45º
        p.line((-14, -14), (-14, 14))
        p.line((14, -14), (14, 14))
    if nc:                                                   # gancho arriba a la izquierda y cuchilla
        p.line((58, -28), (58, -16), (70, -16))
        p.line((58, 26), (58, 12))
        p.line((58, 12), (70, -16) if p.closed else (74, -6))
    else:
        p.line((58, -26), (58, -12))
        tip = (58, -12) if p.closed else (46, -10)
        p.line((58, 22), tip)
    if three:
        p.line((80, 0), (120, 0), color=p.tcols[2])


def _arrow(p, x0, x1, y):
    """Flecha horizontal de x0 a x1 (la punta, maciza, en x1)."""
    s = 1 if x1 > x0 else -1
    p.line((x0, y), (x1 - 9 * s, y))
    p.poly([(x1, y), (x1 - 10 * s, y - 4), (x1 - 10 * s, y + 4)], fill=p.base)


def _led(p, x, y):
    """Diodo emisor de luz: triángulo macizo con la punta abajo, barra y patillas."""
    p.poly([(x - 11, y), (x + 11, y), (x, y + 24)], fill=p.base)
    p.line((x - 11, y + 24), (x + 11, y + 24))
    p.line((x, y + 24), (x, y + 33))


@symbol("EMISOR_FOTO")
def _photo_emitter(p):
    """Emisor fotoeléctrico: recuadro con «E», el LED y la flecha de luz saliente."""
    p.poly([(-80, -40), (80, -40), (80, 40), (-80, 40)])
    p.line((0, -60), (0, -40), color=p.tcols[0])
    p.line((0, 40), (0, 60), color=p.tcols[1])
    p.text(-29, 0, "E", TEXT_PX + 4)
    p.line((40, -24), (40, -14))
    _led(p, 40, -14)
    _arrow(p, 88, 112, 0)


def _ray(p, x0, y0, x1, y1):
    """Flecha diagonal corta (luz): de (x0,y0) a (x1,y1), punta maciza en el final."""
    import math
    d = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    bx, by = x1 - 7 * ux, y1 - 7 * uy
    p.line((x0, y0), (bx, by))
    p.poly([(x1, y1), (bx - 3 * uy, by + 3 * ux), (bx + 3 * uy, by - 3 * ux)], fill=p.base)


@symbol("BARR_REFLEX")
def _reflex_barrier(p):
    """Barrera fotoeléctrica reflex: LED emisor, fototransistor receptor y contacto de salida conmutado (en reposo, 3 con 4; con el haz
    interrumpido, 3 con 5). Interrumpida: líneas en rojo, fondo gris y la cuchilla pasa al otro contacto."""
    on = bool(p.live and p.live.detectando(p.c))
    if on:
        p.base = RED
    p.poly([(-120, -80), (120, -80), (120, 80), (-120, 80)], fill=LAMP_OFF if on else "")
    for i, (tx, ty) in enumerate(p.info["terms"][:2]):      # 1 y 2, arriba
        p.line((tx, -80), (tx, ty), color=p.tcols[i])
    for i in (2, 3, 4):                                     # 3, 4 y 5, abajo
        tx, ty = p.info["terms"][i]
        p.line((tx, 80), (tx, ty), color=p.tcols[i])
    # contacto de salida (NC): 3 es el fijo con la barra superior, 4 y 5 los bornes de la cuchilla
    p.line((-100, 80), (-100, -46), (-34, -46))
    p.line((-34, -46), (-28, 27) if on else (-40, 27))        # la cuchilla pasa al contacto 5
    p.line((-60, 80), (-60, 27), (-40, 27))
    p.line((-20, 80), (-20, 27), (-28, 27))
    # emisor: LED alimentado por el terminal 2
    p.line((60, -80), (60, -62))
    p.poly([(48, -62), (72, -62), (60, -37)], fill=p.base)
    p.line((48, -37), (72, -37))
    p.line((60, -37), (60, -28))
    _ray(p, 79, -60, 92, -46)
    _ray(p, 79, -51, 92, -37)
    _arrow(p, 120, 155, -42)                                # haz hacia el reflector
    # receptor: fototransistor
    p.line((74, 13), (74, 50))
    p.line((61, 5), (61, 14), (74, 23))                     # colector
    p.line((74, 41), (60, 50))                              # emisor
    p.poly([(58, 52), (65, 44), (68, 51)], fill=p.base)
    p.line((60, 50), (60, 61))
    _ray(p, 100, 15, 88, 27)
    _ray(p, 100, 26, 88, 38)
    _arrow(p, 155, 120, 41)                                 # haz de vuelta


@symbol("PT100")
def _pt100(p):
    """Sonda PT100: como la resistencia, con una diagonal que la atraviesa (resistencia variable con la temperatura)."""
    p.line((0, -60), (0, -30), color=p.tcols[0])
    p.line((0, 30), (0, 60), color=p.tcols[1])
    p.poly([(-10, -30), (10, -30), (10, 30), (-10, 30)])
    p.line((-22, 32), (22, -32))


@symbol("TERMOPAR")
def _termopar(p):
    """Termopar: la unión (punto) a la izquierda y dos ramas hacia los terminales «-» (arriba) y «+» (abajo)."""
    neg, pos = p.tcols
    p.line((-20, 0), (0, -20), (20, -20), color=neg)
    p.line((-20, 0), (0, 20), (20, 20), color=pos)
    p.circle(-20, 0, 2.5, fill=p.base)


@symbol("LOADCELL")
def _celula_de_carga(p):
    """Célula de carga: puente de cuatro galgas (resistencias variables) en rombo, con las letras de los colores de los cables:
    RD (rojo) arriba, WH (blanco) a la derecha, BK (negro) abajo y GN (verde) a la izquierda."""
    rd, wh, bk, gn = p.tcols
    p.line((0, -80), (0, -60), color=rd)
    p.line((80, 0), (60, 0), color=wh)
    p.line((0, 80), (0, 60), color=bk)
    p.line((-80, 0), (-60, 0), color=gn)
    for sx, sy, c1, c2 in ((-1, -1, rd, gn), (1, -1, rd, wh), (-1, 1, bk, gn), (1, 1, bk, wh)):     # las cuatro galgas
        def Q(x, y, sx=sx, sy=sy):
            return (sx * x, sy * y)
        p.line(Q(0, 60), Q(11.8, 48.2), color=c1)                      # patilla desde el vértice de arriba o de abajo
        p.line(Q(44.2, 15.8), Q(60, 0), color=c2)                      # patilla hasta el vértice de la izquierda o la derecha
        p.poly([Q(5.4, 41.9), Q(18.2, 54.6), Q(50.6, 22.2), Q(37.8, 9.4)], fill=WHITE)
        p.line(Q(50, 29.6), Q(5.6, 36.2))                              # trazo oblicuo: resistencia variable
    for x, y, t in ((-12, -68, "RD"), (70, -9, "WH"), (-12, 68, "BK"), (-71, -9, "GN")):
        p.text(x, y, t, 12)
