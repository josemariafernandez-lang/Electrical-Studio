"""Cables partidos sin conexión real: se funden para que un cruce no forme nudo."""
import _ruta  # noqa: F401
from model import Project


def test_union_de_cable_partido():
    pr = Project()
    pr.add_wire(0, 0, 0, 40)
    pr.add_wire(0, 40, 0, 100)           # mismo cable partido en (0,40)
    pr.add_wire(-50, 40, 100, 40)        # otro cable cruza por encima
    assert pr.merge_collinear_wires() == 1
    assert len(pr.wires) == 2
    assert any((w["x1"], w["y1"], w["x2"], w["y2"]) == (0, 0, 0, 100) for w in pr.wires)


def test_no_une_un_nudo_real():
    pr = Project()
    pr.add_wire(0, 0, 0, 40)
    pr.add_wire(0, 40, 0, 100)
    pr.add_wire(0, 40, 80, 40)           # un tercer cable acaba ahí: es un nudo
    assert pr.merge_collinear_wires() == 0 and len(pr.wires) == 3


def test_no_une_esquinas_ni_estilos_distintos():
    pr = Project()
    pr.add_wire(0, 0, 0, 40)
    pr.add_wire(0, 40, 60, 40)           # esquina
    pr.add_wire(100, 0, 100, 40, "#f00")
    pr.add_wire(100, 40, 100, 80)        # distinto color
    assert pr.merge_collinear_wires() == 0


def test_no_une_en_un_borne():
    pr = Project()
    pr.add_comp("GND", 0, 40, 0)         # su borne cae en el punto de partición
    from model import term_points
    t = term_points(pr.comps[0])[0]
    pr.add_wire(t[0], t[1] - 40, t[0], t[1])
    pr.add_wire(t[0], t[1], t[0], t[1] + 40)
    assert pr.merge_collinear_wires() == 0


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("OK ", n)
