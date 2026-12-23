"""Pruebas del actuador giratorio y de la ventosa (neumatica.py).
Ejecutar: python tests/test_neumatica_giratorio.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import neumatica
from model import Project
from sim import Simulator
from _sim_comun import _avanza
from _panel_comun import _panel_de_pega
from _neumatica_comun import _mandos_y_cilindro, _lineas_de_aire


def test_actuador_giratorio_solo_lleva_finales_de_carrera_y_se_mueve_como_el_de_doble_efecto():
    import export, symbols
    from model import TYPES
    assert TYPES["ACT_GIR"]["terms"] == [] and TYPES["ACT_GIR"]["kind"] == "cilindro" and TYPES["ACT_GIR"]["name"] == "Actuador giratorio y electroválvula"
    c = Project().add_comp("ACT_GIR", 0, 0, label="-A")
    d = neumatica.datos(c)
    assert d.giratorio and d.doble and d.valv == "m52"
    assert [(k, e, on) for k, e, on, _ in d.sensores] == [("fc0", "-B1", True), ("fcm", "-a1", False), ("fc1", "-B2", True)]
    assert list(neumatica.valvulas_de("ACT_GIR")) == list(neumatica.VALVULAS_DOBLE)
    p, cil, s1, s2 = _mandos_y_cilindro("ACT_GIR", cil_fcm_on=True, cil_valv="b52")
    sim = Simulator(p)
    assert sim.det_cil == {"-a0"}
    sim.toggle(s1["id"]); _avanza(sim, 0.5)
    assert sim.det_cil == {"-a1"}, "a mitad de giro actúa el de la mitad"
    _avanza(sim, 0.7)
    assert sim.det_cil == {"-a2"} and sim.cyl_pos[cil["id"]] == 1.0
    sim.toggle(s1["id"]); sim.toggle(s2["id"]); _avanza(sim, 1.2)
    assert sim.det_cil == {"-a0"}
    p, cil, s1, s2 = _mandos_y_cilindro("ACT_GIR", cil_reposo="ext")
    assert Simulator(p).det_cil == {"-a2"}, "posición inicial a la derecha"
    for v in neumatica.VALVULAS_DOBLE:
        for pos in ("ret", "ext"):
            c = Project().add_comp("ACT_GIR", 0, 0, label="-A")
            c.update(cil_valv=v, cil_reposo=pos, cil_fcm_on=True, cil_vexp_on=True, cil_vcon_on=True)
            for vivo in (None, Simulator(p)):
                R = export.Recorder()
                symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", sim=vivo, pot_color=lambda v: "#000000")
                assert R.items
    c = dict(Project().add_comp("ACT_GIR", 0, 0), id=-1, label="")
    R = export.Recorder()
    symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", pot_color=lambda v: "#000000")
    assert len(R.items) < 12, "la miniatura solo lleva el actuador"


def test_ventosa_solo_lleva_su_valvula_3_2():
    import export, symbols
    from model import TYPES
    assert TYPES["VENTOSA"]["terms"] == [] and TYPES["VENTOSA"]["name"] == "Ventosa y electroválvula"
    c = Project().add_comp("VENTOSA", 0, 0, label="-V")
    d = neumatica.datos(c)
    assert d.ventosa and not d.sensores and d.valv == "mono" and d.bexp == "-Y1" and d.bret == "-V-" and not d.bobina_retraer
    assert list(neumatica.valvulas_de("VENTOSA").values()) == ["3/2 monoestable", "3/2 biestable"]
    for v, tras_soltar in (("mono", 0), ("bi", 1)):
        p, cil, s1, s2 = _mandos_y_cilindro("VENTOSA", cil_valv=v)
        sim = Simulator(p)
        sim.toggle(s1["id"]); _avanza(sim, 0.2)
        assert sim.cyl_dest[cil["id"]] == 1 and sim.cyl_vpos[cil["id"]] == 1, "aspira"
        R = export.Recorder()
        symbols.draw_component(R, cil, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", sim=sim, pot_color=lambda v: "#000")
        assert R.items
        sim.toggle(s1["id"]); _avanza(sim, 0.2)
        assert sim.cyl_dest[cil["id"]] == tras_soltar, "la monoestable suelta con el muelle; la biestable recuerda"
    c = dict(c, id=-1, label="")
    R = export.Recorder()
    symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", pot_color=lambda v: "#000000")
    assert len(R.items) < 10

def test_vacuostato_de_la_ventosa_es_opcional_y_cierra_su_contacto_al_aspirar():
    import export, symbols
    from model import Project
    assert neumatica.datos(Project().add_comp("VENTOSA", 0, 0, label="-V")).vacuostato is False
    def dibujo(c, sim=None):
        R = export.Recorder()
        symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", sim=sim, pot_color=lambda v: "#000")
        return R.items
    p, cil, s1, s2 = _mandos_y_cilindro("VENTOSA")
    sin = len(dibujo(cil))
    ls = p.add_comp("LS_NO", 0, 600, label="-B1")
    sim = Simulator(p)
    sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert not sim.detectando(ls), "sin vacuostato no hay contacto"
    cil["cil_vac"] = True
    d = neumatica.datos(cil)
    assert d.vacuostato and d.evac == "-B1" and len(dibujo(cil)) > sin
    sim = Simulator(p)
    assert not sim.detectando(ls)
    sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert sim.detectando(ls) and "-B1" in sim.det_cil, "aspirando, el vacuostato cierra"
    sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert not sim.detectando(ls), "al soltar se abre"
    cil["cil_evac"] = "-K9"
    assert neumatica.datos(cil).evac == "-K9"


def test_giratorio_y_ventosa_pintan_el_aire_en_simulacion():
    p, cil, s1, s2 = _mandos_y_cilindro("ACT_GIR")
    sim = Simulator(p); sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (1, 1)
    _avanza(sim, 5)
    assert _lineas_de_aire(cil, sim) == (1, 1), "en el tope las dos líneas siguen coloreadas"
    p, cil, s1, s2 = _mandos_y_cilindro("VENTOSA")
    sim = Simulator(p); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (0, 1), "sin aspirar, la toma 2 está a escape"
    sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (1, 0), "al aspirar, el aire va de la válvula al eyector"


def test_panel_de_la_ventosa_activa_el_vacuostato_y_su_etiqueta():
    import neumatica
    panel, app, variables, restaura = _panel_de_pega()
    try:
        c = app.project.add_comp("VENTOSA", 100, 100, label="-V")
        for k in neumatica.CLAVES_ETIQUETA:                   # cilindro «antiguo»: sin etiquetas propias guardadas
            c.pop(k, None)
        panel._props_comp(c)
        i = next(i for i, v in enumerate(variables) if v.get() == "-B1")
        etiqueta = variables[i]
        marca = variables[i - 1]                         # la casilla se crea justo antes que su etiqueta
        assert marca.get() == 0
        app.pending_commit()
        assert not [k for k in c if k.startswith("cil_")], "por omisión no hay vacuostato"
        etiqueta.set("-S7")
        marca.set(1)
        app.pending_commit()
        d = neumatica.datos(c)
        assert c["cil_vac"] is True and d.vacuostato and d.evac == "-S7"
        marca.set(0)
        etiqueta.set("-B1")
        app.pending_commit()
        assert not [k for k in c if k.startswith("cil_")]
    finally:
        restaura()


def ejecutar(solo=None):
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
