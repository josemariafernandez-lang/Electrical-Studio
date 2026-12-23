"""Válvulas de los elementos neumáticos (ver sym_neumatica.py): 3/2 monoestable, 3/3 y 3/2 biestable del simple efecto y de la ventosa, y 4/2, 5/2 y 5/3
del doble efecto y del actuador giratorio. Las tomas no se mueven y el cuerpo se desplaza un cuadro al actuar una bobina.

Coordenadas locales (las del elemento que las usa): la válvula se coloca por la altura de su borde superior."""
import math
from consts import GREEN_PALE
from .symcore import FONT, TEXT_PX

X0 = -100                    # la línea de aire baja por aquí
PA, PB = 9, 41               # dentro de un cuadro de la válvula: dónde caen las tomas 2 y 1 (PA) y la 3 (PB)
XR = X0 - PA                 # borde izquierdo del cuadro de la válvula que está frente a las tomas en reposo (las tomas no se mueven)
CUADRO = 50                  # lado de los cuadros de la válvula
SOLENOIDE = 30               # ancho de la bobina de la válvula


def _punta(p, a, b, tam=8):
    """Línea de `a` a `b` con una punta de flecha rellena en `b`."""
    p.line(a, b)
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    bx, by = b[0] - ux * tam, b[1] - uy * tam
    p.poly([b, (bx - uy * tam * 0.4, by + ux * tam * 0.4), (bx + uy * tam * 0.4, by - ux * tam * 0.4)], fill=p.base)


def _muelle(p, x0, x1, y, amp=8, n=5):
    """Muelle en zigzag entre x0 y x1 a la altura y."""
    pts = [(x0, y)]
    for k in range(n):
        pts.append((x0 + (x1 - x0) * (k + 0.5) / n, y + (-amp if k % 2 == 0 else amp)))
    pts.append((x1, y))
    p.line(*pts)


def _texto(p, x, y, texto, direccion=(0, 0), color=None, size=TEXT_PX):
    """Texto en el punto local (x, y); `direccion` (dx, dy) dice hacia dónde sale del punto (el ancla sigue al giro del símbolo)."""
    cx, cy = p.P(x, y)
    if direccion == (0, 0):
        anchor = "center"
    else:
        anchor = p.direction(*direccion)[2]
    p.cv.create_text(cx, cy, text=texto, anchor=anchor, fill=color or p.base, font=(FONT, max(6, int(size * p.scale / (getattr(p, "texto_div", 1) if size == TEXT_PX else 1) + 1e-6))))   # las etiquetas no crecen con el conjunto


def _tope(p, x, y, hacia):
    """Vía cerrada: un trazo con una barra en su extremo (`hacia` = +1 cerrada por abajo del trazo, -1 por arriba)."""
    p.line((x, y), (x, y + 10 * hacia))
    p.line((x - 6, y + 10 * hacia), (x + 6, y + 10 * hacia))


def _cuadro(p, x0, y0, activo=False):
    """Cuadro de la válvula; el que está frente a las tomas (activo, solo simulando) se rellena de verde."""
    p.poly([(x0, y0), (x0 + CUADRO, y0), (x0 + CUADRO, y0 + CUADRO), (x0, y0 + CUADRO)], fill=GREEN_PALE if activo else "")


def _cuadro_escape(p, x0, y0, activo=False):
    """Posición de escape: la toma 2 sale por la 3 y la 1 queda cerrada."""
    _cuadro(p, x0, y0, activo)
    _punta(p, (x0 + PA, y0 + 2), (x0 + PB, y0 + CUADRO - 2))
    _tope(p, x0 + PA, y0 + CUADRO, -1)


def _cuadro_paso(p, x0, y0, activo=False):
    """Posición de paso: el aire va de la toma 1 a la 2 y la 3 queda cerrada."""
    _cuadro(p, x0, y0, activo)
    _punta(p, (x0 + PA, y0 + CUADRO), (x0 + PA, y0 + 2))
    _tope(p, x0 + PB, y0 + CUADRO, -1)


def _cuadro_cerrado(p, x0, y0, activo=False):
    """Centro cerrado de la 3/3: las tres tomas bloqueadas."""
    _cuadro(p, x0, y0, activo)
    _tope(p, x0 + PA, y0, 1)
    _tope(p, x0 + PA, y0 + CUADRO, -1)
    _tope(p, x0 + PB, y0 + CUADRO, -1)


def _bobina(p, x0, x1, yc, alto=13):
    """Electroimán de la válvula: un rectángulo (de semialto `alto`) con una raya."""
    p.poly([(x0, yc - alto), (x1, yc - alto), (x1, yc + alto), (x0, yc + alto)])
    p.line((x0 + 4, yc + alto - 4), (x1 - 4, yc - alto + 4))


def _valvula(p, d, yv, vpos, live):
    """Válvula 3/2 monoestable, 3/3 con centro cerrado o 3/2 biestable bajo los reguladores. Las tomas 1, 2 y 3 no se mueven: al actuar una
    bobina, todo el cuerpo (los cuadrados, las bobinas, los muelles y sus etiquetas) se desplaza un cuadro para poner enfrente la posición que toca
    (`vpos`: 1 = el de la bobina de la izquierda, la que da el aire; 0 = el de reposo; -1 = el de la bobina de la derecha)."""
    yc = yetiqueta = yv + CUADRO / 2
    if d.tipo == "centro":
        dx = vpos * CUADRO
        e, c, v = XR - CUADRO + dx, XR + dx, XR + CUADRO + dx
        _cuadro_paso(p, e, yv, live and vpos == 1)
        _cuadro_cerrado(p, c, yv, live and vpos == 0)
        _cuadro_escape(p, v, yv, live and vpos == -1)
        izq, der = e, v + CUADRO
        yb = yv + CUADRO - 12                                       # como en el símbolo normalizado: el muelle arriba y la bobina abajo, a cada lado
        _muelle(p, izq - SOLENOIDE, izq, yv + 12, amp=6)
        _bobina(p, izq - SOLENOIDE, izq, yb, alto=11)
        _muelle(p, der, der + SOLENOIDE, yv + 12, amp=6)
        _bobina(p, der, der + SOLENOIDE, yb, alto=11)
        xl, xd = izq - SOLENOIDE - 6, der + SOLENOIDE + 6
        yetiqueta = yb
    else:
        dx = CUADRO if vpos == 1 else 0
        e = XR - CUADRO + dx
        _cuadro_paso(p, e, yv, live and vpos == 1)
        _cuadro_escape(p, XR + dx, yv, live and vpos != 1)
        _bobina(p, e - SOLENOIDE, e, yc)
        xl = e - SOLENOIDE - 6
        if d.tipo == "mono":
            _muelle(p, XR + dx + CUADRO, XR + dx + CUADRO + 30, yc)
            xd = None
        else:
            _bobina(p, XR + dx + CUADRO, XR + dx + CUADRO + SOLENOIDE, yc)
            xd = XR + dx + CUADRO + SOLENOIDE + 6
    izquierda, derecha = (d.bexp, d.bret) if d.aire == 1 else (d.bret, d.bexp)       # con carrera por muelle la bobina del aire es la de retraer
    _texto(p, xl, yetiqueta, izquierda, (-1, 0))
    if xd is not None:
        _texto(p, xd, yetiqueta, derecha, (1, 0))
    x1, x3 = X0, X0 + PB - PA                                      # tomas 1 y 3 (la 2 es la línea que baja del cilindro)
    p.line((x1, yv + CUADRO), (x1, yv + CUADRO + 16))             # alimentación
    p.poly([(x1 - 14, yv + CUADRO + 40), (x1 + 14, yv + CUADRO + 40), (x1, yv + CUADRO + 16)])
    p.line((x3, yv + CUADRO), (x3, yv + CUADRO + 12))            # escape
    p.poly([(x3 - 9, yv + CUADRO + 12), (x3 + 9, yv + CUADRO + 12), (x3, yv + CUADRO + 25)])
    _texto(p, X0 + 6, yv - 10, "2", (1, 0), size=14)
    _texto(p, X0 - 6, yv + CUADRO + 10, "1", (-1, 0), size=14)
    _texto(p, x3 + 14, yv + CUADRO + 12, "3", (1, 0), size=14)


# ------------------------------------------------------------- válvulas 4/2, 5/2 y 5/3 (doble efecto) --
ANCHO_D = 70                 # ancho de los cuadros de las válvulas de doble efecto
X4, X2 = -27, 27             # las tomas 4 y 2 (arriba) no se mueven
OFF4, OFF2 = 8, 62          # dónde caen las tomas 4 y 2 dentro de un cuadro


def _cuadro_d(p, x0, y0, activo=False):
    p.poly([(x0, y0), (x0 + ANCHO_D, y0), (x0 + ANCHO_D, y0 + CUADRO), (x0, y0 + CUADRO)], fill=GREEN_PALE if activo else "")


def _vias(p, x0, y0, d, posicion, activo):
    """Cuadro de una válvula de doble efecto. posicion: 'e' (la bobina de la izquierda: 1 a 4 y 2 a escape), 'r' (reposo o bobina de la derecha: 1 a 2 y
    4 a escape) o, en las de tres posiciones, 'c' (centro: cerrado o a escape según el tipo)."""
    _cuadro_d(p, x0, y0, activo)
    b = y0 + CUADRO
    cinco = d.valv in ("m52", "b52", "c53", "e53")
    t4, t2 = (x0 + OFF4, y0), (x0 + OFF2, y0)
    e3, e1, e5 = ((x0 + 8, b), (x0 + 35, b), (x0 + 62, b)) if cinco else ((x0 + OFF2, b), (x0 + OFF4, b), None)    # 4/2: la 1 bajo la 4 y la 3 bajo la 2
    if posicion == "e":
        _punta(p, e1, t4)                                           # 1 a 4 (en las 4/2, vertical; en las 5/2, inclinada)
        _punta(p, t2, e5 if cinco else e3)                          # 2 al escape (5, vertical, o en las 4/2 el 3)
        if cinco:
            _tope(p, e3[0], e3[1], -1)                              # el escape 3 queda cerrado
    elif posicion == "r":
        _punta(p, e1, t2)                                           # 1 a 2
        _punta(p, t4, e3)                                           # 4 al escape 3 (en las 5/2, vertical)
        if cinco:
            _tope(p, e5[0], e5[1], -1)                              # el escape 5 queda cerrado
    elif d.centro == "cerrado":
        for pt, hacia in ((t4, 1), (t2, 1), (e3, -1), (e1, -1)) + (((e5, -1),) if cinco else ()):
            _tope(p, pt[0], pt[1], hacia)
    else:                                                           # a escape: la 4 y la 2 van a los escapes 3 y 5
        _punta(p, t4, e3)
        _punta(p, t2, e5)
        _tope(p, e1[0], e1[1], -1)


def _valvula_doble(p, d, yv, vpos, live):
    """Válvula 4/2, 5/2 o 5/3 de un cilindro de doble efecto o del actuador giratorio: las tomas 4, 2, 3, 1 y 5 no se mueven y el cuerpo se desplaza un cuadro al actuar
    una bobina (`vpos`: 1 = la bobina de expandir, a la izquierda; 0 = reposo; -1 = la de retraer, a la derecha)."""
    yc = yv + CUADRO / 2
    reposo = X4 - OFF4                                              # borde izquierdo del cuadro que está frente a las tomas en reposo
    if d.tipo == "centro":
        dx = vpos * ANCHO_D
        e, c, v = reposo - ANCHO_D + dx, reposo + dx, reposo + ANCHO_D + dx
        _vias(p, e, yv, d, "e", live and vpos == 1)
        _vias(p, c, yv, d, "c", live and vpos == 0)
        _vias(p, v, yv, d, "r", live and vpos == -1)
        izq, der = e, v + ANCHO_D
        yb = yv + CUADRO - 12
        _muelle(p, izq - SOLENOIDE, izq, yv + 12, amp=6)
        _bobina(p, izq - SOLENOIDE, izq, yb, alto=11)
        _muelle(p, der, der + SOLENOIDE, yv + 12, amp=6)
        _bobina(p, der, der + SOLENOIDE, yb, alto=11)
        xl, xd, yetiqueta = izq - SOLENOIDE - 6, der + SOLENOIDE + 6, yb
    else:
        dx = ANCHO_D if vpos == 1 else 0
        e = reposo - ANCHO_D + dx
        _vias(p, e, yv, d, "e", live and vpos == 1)
        _vias(p, reposo + dx, yv, d, "r", live and vpos != 1)
        _bobina(p, e - SOLENOIDE, e, yc)
        xl, yetiqueta = e - SOLENOIDE - 6, yc
        if d.tipo == "mono":
            _muelle(p, reposo + dx + ANCHO_D, reposo + dx + ANCHO_D + 30, yc)
            xd = None
        else:
            _bobina(p, reposo + dx + ANCHO_D, reposo + dx + ANCHO_D + SOLENOIDE, yc)
            xd = reposo + dx + ANCHO_D + SOLENOIDE + 6
    _texto(p, xl, yetiqueta, d.bexp if d.aire == 1 else d.bret, (-1, 0))        # con las tomas cruzadas la bobina de la izquierda retrae
    if xd is not None:
        _texto(p, xd, yetiqueta, d.bret, (1, 0))
    b = yv + CUADRO
    cinco = d.valv in ("m52", "b52", "c53", "e53")
    x3, x1, x5 = (reposo + 8, reposo + 35, reposo + 62) if cinco else (reposo + OFF2, reposo + OFF4, None)
    for x, nombre in ((x3, "3"), (x1, "1")) + (((x5, "5"),) if cinco else ()):
        p.line((x, b), (x, b + 14))
        if nombre == "1":                                           # alimentación: triángulo con la punta hacia la toma
            p.poly([(x - 14, b + 38), (x + 14, b + 38), (x, b + 14)])
        else:                                                       # escapes: triángulo con la punta hacia abajo
            p.poly([(x - 8, b + 14), (x + 8, b + 14), (x, b + 26)])
        _texto(p, x + (10 if nombre != "1" else 18), b + 12 if nombre != "1" else b + 30, nombre, (1, 0), size=14)
    _texto(p, X4 - 6, yv - 10, "4", (-1, 0), size=14)
    _texto(p, X2 + 6, yv - 10, "2", (1, 0), size=14)
