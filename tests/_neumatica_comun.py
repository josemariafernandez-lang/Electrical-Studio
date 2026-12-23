"""Ayudantes comunes de las pruebas de los elementos neumáticos (cilindros, actuador giratorio y ventosa)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Project


def _mandos_y_cilindro(tipo="CYL_SE", **extra):
    """Dos interruptores (-S1 y -S2) con sus bobinas «-A+» y «-A-», un piloto en el contacto -a1, otro en -a0 y el elemento neumático -A (por omisión
    el cilindro de simple efecto)."""
    p = Project()
    for x, nombre, bobina in ((0, "-S1", "-A+"), (100, "-S2", "-A-")):
        p.add_comp("X_L", x, 0); p.add_wire(x, 20, x, 40)
        p.add_comp("SW_NO", x, 80, label=nombre); p.add_wire(x, 120, x, 160)
        p.add_comp("COIL", x, 200, label=bobina); p.add_wire(x, 240, x, 260)
        p.add_comp("X_N", x, 280, rot=2)
    for x, sensor, piloto in ((300, "-a1", "-H1"), (400, "-a0", "-H0")):
        p.add_comp("X_L", x, 0); p.add_wire(x, 20, x, 40)
        p.add_comp("CONT_NO", x, 80, label=sensor); p.add_wire(x, 120, x, 160)
        p.add_comp("LAMP", x, 200, label=piloto); p.add_wire(x, 240, x, 260)
        p.add_comp("X_N", x, 280, rot=2)
    cil = p.add_comp(tipo, 800, 100, label="-A")
    import neumatica
    for k in neumatica.CLAVES_ETIQUETA:                  # etiquetas «antiguas» por omisión (-A+, -A-, -a0, -a1): las de los cilindros ya guardados
        cil.pop(k, None)
    cil.update(extra)
    s1 = next(c for c in p.comps if c["label"] == "-S1")
    s2 = next(c for c in p.comps if c["label"] == "-S2")
    return p, cil, s1, s2


def _piloto(sim, p, nombre):
    return sim.is_active(next(c for c in p.comps if c["type"] == "LAMP" and c["label"] == nombre))


def _lineas_de_aire(cil, sim):
    """Las líneas gruesas del dibujo del elemento: (cantidad de azules —entra aire—, cantidad de negras —sale—)."""
    import export, symbols
    R = export.Recorder()
    symbols.draw_component(R, cil, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", sim=sim, pot_color=lambda v: "#000")
    lineas = [i for i in R.items if i["k"] == "line"]
    fino = min(i["w"] for i in lineas)
    gruesas = [i for i in lineas if i["w"] > fino + 0.01]
    azul = sum(1 for i in gruesas if i["color"] == (25, 118, 210))
    return azul, len(gruesas) - azul
