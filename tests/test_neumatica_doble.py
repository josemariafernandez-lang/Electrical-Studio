"""Pruebas del cilindro neumático de doble efecto con sus siete válvulas (neumatica.py).
Ejecutar: python tests/test_neumatica_doble.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import neumatica
from model import Project
from sim import Simulator
from _sim_comun import _avanza
from _panel_comun import _panel_de_pega
from _neumatica_comun import _mandos_y_cilindro, _lineas_de_aire


def _doble(**extra):
    """Los mandos de siempre con un cilindro de doble efecto."""
    return _mandos_y_cilindro("CYL_DE", **extra)


def test_doble_efecto_valores_por_omision_y_lista_de_valvulas():
    c = Project().add_comp("CYL_DE", 0, 0, label="-A")
    d = neumatica.datos(c)
    assert d.doble and d.valv == "m52" and d.tipo == "mono" and not d.bobina_retraer and d.bobina_expandir and d.reposo == "ret"
    assert list(neumatica.VALVULAS_DOBLE.values()) == ["4/2 monoestable", "5/2 monoestable", "5/3 vías bloqueadas", "5/3 salidas a escape",
                                                       "4/2 biestable", "5/2 biestable"]
    c["cil_valv"] = "3/2"
    assert neumatica.datos(c).valv == "m52", "una válvula que no es de doble efecto se ignora"
    c["cil_reposo"] = "ext"
    d = neumatica.datos(c)
    assert d.inicial == "ext" and d.pos_ini == 1.0 and d.aire == 0 and d.bobina_retraer and not d.bobina_expandir, \
        "monoestable y expandido de partida: las tomas se cruzan y la única bobina retrae"
    c["cil_valv"] = "b52"
    d = neumatica.datos(c)
    assert d.pos_ini == 1.0 and d.aire == 1 and d.bobina_expandir and d.bobina_retraer, "la biestable no cruza las tomas"
    p, cil, s1, s2 = _doble(cil_reposo="ext")
    sim = Simulator(p)
    assert sim.cyl_pos[cil["id"]] == 1.0 and "-a1" in sim.det_cil
    _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 1.0, "en reposo la monoestable lo mantiene expandido"
    sim.toggle(s2["id"]); _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 0.0 and sim.cyl_vpos[cil["id"]] == 1, "la bobina de retraer lo contrae"
    sim.toggle(s2["id"]); _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 1.0, "al soltarla vuelve a expandirse"


def test_doble_efecto_monoestable_y_biestable():
    for v in ("m42", "m52"):
        p, cil, s1, s2 = _doble(cil_valv=v)
        sim = Simulator(p)
        sim.toggle(s1["id"]); _avanza(sim, 1.2)
        assert sim.cyl_pos[cil["id"]] == 1.0 and sim.cyl_vpos[cil["id"]] == 1
        sim.toggle(s1["id"]); _avanza(sim, 1.2)
        assert sim.cyl_pos[cil["id"]] == 0.0 and sim.cyl_vpos[cil["id"]] == 0
    for v in ("b42", "b52"):
        p, cil, s1, s2 = _doble(cil_valv=v)
        sim = Simulator(p)
        sim.toggle(s1["id"]); _avanza(sim, 0.3); sim.toggle(s1["id"]); _avanza(sim, 1.0)
        assert sim.cyl_pos[cil["id"]] == 1.0, "la biestable sigue hasta el final"
        sim.toggle(s2["id"]); _avanza(sim, 1.2)
        assert sim.cyl_pos[cil["id"]] == 0.0


def test_doble_efecto_biestable_expandido_empieza_con_la_valvula_en_la_posicion_de_expandir():
    for v in ("b42", "b52"):
        p, cil, s1, s2 = _doble(cil_valv=v, cil_reposo="ext")
        sim = Simulator(p)
        assert sim.cyl_pos[cil["id"]] == 1.0 and sim.cyl_vpos[cil["id"]] == 1 and sim.cyl_est[cil["id"]] == 1
        _avanza(sim, 1.0)
        assert sim.cyl_pos[cil["id"]] == 1.0 and sim.cyl_vpos[cil["id"]] == 1, "sin órdenes se queda como estaba"
        sim.toggle(s2["id"]); _avanza(sim, 1.2)
        assert sim.cyl_pos[cil["id"]] == 0.0 and sim.cyl_vpos[cil["id"]] == 0
        p, cil, s1, s2 = _doble(cil_valv=v)
        assert Simulator(p).cyl_vpos[cil["id"]] == 0


def test_doble_efecto_5_3_segun_su_centro():
    """Cerrado y a escape: el vástago se queda quieto sin órdenes."""
    for v, quieto in (("c53", True), ("e53", True)):
        p, cil, s1, s2 = _doble(cil_valv=v)
        sim = Simulator(p)
        _avanza(sim, 1.2)
        assert (sim.cyl_pos[cil["id"]] == 0.0) is quieto, v
        sim.toggle(s2["id"]); _avanza(sim, 1.2)                      # bobina de retraer
        assert sim.cyl_pos[cil["id"]] == 0.0 and sim.cyl_vpos[cil["id"]] == -1, v
        sim.toggle(s2["id"]); sim.toggle(s1["id"]); _avanza(sim, 1.2)   # bobina de expandir
        assert sim.cyl_pos[cil["id"]] == 1.0 and sim.cyl_vpos[cil["id"]] == 1, v
    p, cil, s1, s2 = _doble(cil_valv="c53")
    sim = Simulator(p)
    sim.toggle(s1["id"]); _avanza(sim, 0.4); sim.toggle(s1["id"]); _avanza(sim, 1.0)
    assert 0.3 < sim.cyl_pos[cil["id"]] < 0.5, "el centro cerrado detiene el vástago donde esté"


def test_doble_efecto_se_dibuja_con_todas_las_valvulas_y_posiciones():
    import export, symbols
    for v in neumatica.VALVULAS_DOBLE:
        p, cil, s1, s2 = _doble(cil_valv=v, cil_vexp_on=True, cil_vcon_on=True, cil_fc1_on=True)
        sim = Simulator(p)
        for orden in (None, s1, s2):
            if orden is not None:
                sim.toggle(orden["id"])
            _avanza(sim, 0.3)
            for vivo in (None, sim):
                R = export.Recorder()
                symbols.draw_component(R, cil, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", sim=vivo, pot_color=lambda v: "#000000",
                                       selected=True)
                assert R.items
            if orden is not None:
                sim.toggle(orden["id"])
    miniatura = dict(cil, id=-1, label="")
    R = export.Recorder()
    symbols.draw_component(R, miniatura, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", pot_color=lambda v: "#000000")
    assert len(R.items) < 20, "la miniatura solo lleva el cilindro"


def test_doble_efecto_pinta_el_aire_que_entra_en_azul_y_el_que_sale_en_negro():
    p, cil, s1, s2 = _doble()
    sim = Simulator(p)
    assert _lineas_de_aire(cil, None) == (0, 0) and _lineas_de_aire(cil, sim) == (0, 0), "sin simular no se resalta nada"
    _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (1, 1), "en reposo: aire a un lado y escape al otro"
    sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (1, 1), "expandiendo: entra por un lado y sale por el otro"
    _avanza(sim, 5)
    assert _lineas_de_aire(cil, sim) == (1, 1), "en el tope la línea de retorno no pierde su grosor"
    for valv, esperado in (("c53", (0, 0)), ("e53", (0, 2))):
        p, cil, s1, s2 = _doble(cil_valv=valv)
        sim = Simulator(p); _avanza(sim, 0.2)
        assert _lineas_de_aire(cil, sim) == esperado, valv + ": centro cerrado, sin resaltar; a escape, las dos líneas negras"
        sim.toggle(s1["id"]); _avanza(sim, 5)
        assert _lineas_de_aire(cil, sim) == (1, 1), valv
    p, cil, s1, s2 = _doble(cil_valv="b52")
    sim = Simulator(p); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (1, 1), "la biestable sin órdenes sigue dando aire a un lado y escape al otro"
    p, cil, s1, s2 = _doble(cil_valv="p53")
    assert neumatica.datos(cil).valv == "m52", "las 5/3 a presión ya no existen: un proyecto antiguo recibe la de por omisión"


def test_panel_del_cilindro_de_doble_efecto_elige_valvula():
    import neumatica
    panel, app, variables, restaura = _panel_de_pega()
    try:
        c = app.project.add_comp("CYL_DE", 100, 100, label="-A")
        for k in neumatica.CLAVES_ETIQUETA:                   # cilindro «antiguo»: sin etiquetas propias guardadas
            c.pop(k, None)
        panel._props_comp(c)
        i0 = next(i for i, v in enumerate(variables) if v.get() == "-a0")
        valv = variables[i0 + 16]
        assert valv.get() == "m52"
        app.pending_commit()
        assert "cil_valv" not in c, "la 5/2 monoestable es la de por omisión"
        valv.set("e53")
        app.pending_commit()
        assert c["cil_valv"] == "e53" and neumatica.datos(c).centro == "escape"
        valv.set("m52")
        app.pending_commit()
        assert "cil_valv" not in c
        variables[i0 + 20].set("ext")
        app.pending_commit()
        assert c["cil_reposo"] == "ext" and neumatica.datos(c).pos_ini == 1.0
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
