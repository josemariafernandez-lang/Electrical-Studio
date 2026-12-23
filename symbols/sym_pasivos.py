"""Símbolos de transformadores, resistencias, condensador, diodo, puentes y fuentes de alimentación."""
import math
from .symcore import TEXT_PX, symbol


@symbol("TR1", "TR3")
def _transformer(p):
    """Transformador: dos barras gruesas (primario arriba, secundario abajo) y dos líneas finas
    entre ellas; los terminales salen por los extremos (y por el centro si es trifásico)."""
    terms = p.info["terms"]
    n = len(terms) // 2
    for i in range(n):
        x = terms[i][0]
        p.line((x, -60), (x, -40), color=p.tcols[i])
        p.line((x, 20), (x, 40), color=p.tcols[n + i])
    x0, x1 = terms[0][0], terms[n - 1][0]
    p.poly([(x0, -40), (x1, -40), (x1, -20), (x0, -20)], fill=p.base)
    p.poly([(x0, 0), (x1, 0), (x1, 20), (x0, 20)], fill=p.base)
    p.line((x0, -14), (x1, -14))
    p.line((x0, -7), (x1, -7))


@symbol("AT1", "AT3")
def _autotransformer(p):
    """Autotransformador: una barra gruesa por fase con la toma central a su derecha."""
    terms = p.info["terms"]
    for k in range(len(terms) // 3):
        x = terms[3 * k][0]
        p.line((x, -60), (x, -40), color=p.tcols[3 * k])
        p.line((x, 40), (x, 60), color=p.tcols[3 * k + 1])
        p.poly([(x - 10, -40), (x + 10, -40), (x + 10, 40), (x - 10, 40)], fill=p.base)
        p.line((x + 10, 0), (x + 20, 0), color=p.tcols[3 * k + 2])


@symbol("R1", "R3", "POT")
def _resistor(p):
    """Resistencias (una por fase) y potenciómetro (con su toma central a la derecha)."""
    terms = p.info["terms"]
    for i in range(len(terms) // 2):
        x = terms[2 * i][0]
        p.line((x, -60), (x, -30), color=p.tcols[2 * i])
        p.line((x, 30), (x, 60), color=p.tcols[2 * i + 1])
        p.poly([(x - 10, -30), (x + 10, -30), (x + 10, 30), (x - 10, 30)])
    if p.t == "POT":
        p.line((10, 0), (40, 0), color=p.tcols[2])


@symbol("CAP")
def _capacitor(p):
    """Condensador: dos placas paralelas con sus patillas."""
    p.line((0, -40), (0, -6), color=p.tcols[0])
    p.line((0, 6), (0, 40), color=p.tcols[1])
    p.line((-20, -6), (20, -6), width=p.lw * 2)
    p.line((-20, 6), (20, 6), width=p.lw * 2)


@symbol("DIODE")
def _diode(p):
    """Diodo: triángulo macizo con el ánodo arriba y la barra del cátodo abajo."""
    p.line((0, -40), (0, -20), color=p.tcols[0])
    p.line((0, 20), (0, 40), color=p.tcols[1])
    p.poly([(-16, -20), (16, -20), (0, 20)], fill=p.base)
    p.line((-16, 20), (16, 20))


def _rect_box(p, hw):
    """Recuadro del aparato (±hw de ancho, ±60 de alto) y sus patillas hasta cada terminal."""
    terms = p.info["terms"]
    p.poly([(-hw, -60), (hw, -60), (hw, 60), (-hw, 60)])
    for i, (tx, ty) in enumerate(terms):
        if tx > hw - 1:                                      # PE: sale por la derecha
            p.line((hw, ty), (tx, ty), color=p.tcols[i])
        else:
            p.line((tx, -60 if ty < 0 else 60), (tx, ty), color=p.tcols[i])
    n = len(terms) - 1
    top = [t for t in terms[:n] if t[1] < 0]
    names = ["L", "N"] if len(top) == 2 else ["L1", "L2", "L3"]
    for (tx, _), nm in zip(top, names):
        p.text(tx, -36, nm, TEXT_PX - 4)
    bot = [t for t in terms[:n] if t[1] > 0]
    p.text(bot[0][0], 42, "+", TEXT_PX - 2)
    p.text(bot[1][0], 42, "–", TEXT_PX - 2)


@symbol("BR1", "BR3")
def _bridge(p):
    """Puente rectificador: recuadro con un diodo horizontal."""
    hw = 80 if p.t == "BR1" else 120
    _rect_box(p, hw)
    p.line((-30, 0), (-10, 0))
    p.poly([(-10, -12), (-10, 12), (10, 0)], fill=p.base)
    p.line((10, -12), (10, 12))
    p.line((10, 0), (30, 0))


@symbol("PSU1", "PSU3")
def _supply_unit(p):
    """Fuente de alimentación CA/CC: diagonal con «~» a la entrada y «=» a la salida."""
    hw = 80 if p.t == "PSU1" else 120
    _rect_box(p, hw)
    p.line((hw, -60), (-hw, 60))
    sx = -38 if hw == 80 else -65
    pts = [(sx - 20 + 40 * k / 16, -2 - 8 * math.sin(2 * math.pi * k / 16)) for k in range(17)]
    p.line(*pts)
    ex = 35 if hw == 80 else 72
    p.line((ex - 15, 14), (ex + 15, 14))
    p.line((ex - 15, 24), (ex + 15, 24))
