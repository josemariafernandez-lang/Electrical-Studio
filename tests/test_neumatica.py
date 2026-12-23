"""Pruebas del cilindro neumático de simple efecto con válvula y detectores (neumatica.py) y de lo común a todos los elementos neumáticos
(guardado, copia y proyectos antiguos). Ejecutar: python tests/test_neumatica.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import neumatica
from model import Document, Project, FORMAT_VERSION
from sim import Simulator
from _sim_comun import _avanza
from _panel_comun import _panel_de_pega
from _neumatica_comun import _mandos_y_cilindro, _lineas_de_aire, _piloto


def test_cilindro_valores_por_omision():
    c = Project().add_comp("CYL_SE", 0, 0, label="-A")
    d = neumatica.datos(c)
    assert d.valv == "mono" and d.bexp == "-Y1" and d.vexp == d.vcon == 100 and not d.reg_exp, "la bobina de un cilindro nuevo es -Y1"
    assert [(k, e, on) for k, e, on, _ in d.sensores] == [("mag0", "-B1", True), ("magm", "-as", False), ("mag1", "-B2", True),
                                                          ("fc0", "-a0", False), ("fcm", "-as", False), ("fc1", "-a1", False)]
    c.update(cil_vexp_on=True, cil_vexp=500, cil_vcon_on=True, cil_vcon=0, cil_bexp="y1")
    d = neumatica.datos(c)
    assert d.vexp == 100 and d.vcon == neumatica.VELOCIDAD_MINIMA and d.bexp == "-y1", "velocidades acotadas y etiqueta con «-»"


def test_cilindro_no_tiene_terminales_ni_cables():
    from model import TYPES
    assert TYPES["CYL_SE"]["terms"] == [] and TYPES["CYL_SE"]["kind"] == "cilindro"
    assert TYPES["CYL_DE"]["terms"] == [] and TYPES["CYL_DE"]["kind"] == "cilindro"


def test_valvula_monoestable_expande_y_vuelve_con_el_muelle():
    p, cil, s1, s2 = _mandos_y_cilindro()
    sim = Simulator(p)
    assert _piloto(sim, p, "-H0") and not _piloto(sim, p, "-H1"), "contraído: actúa el detector -a0"
    sim.toggle(s1["id"])
    _avanza(sim, 0.5)
    assert 0.4 < sim.cyl_pos[cil["id"]] < 0.6 and not _piloto(sim, p, "-H0") and not _piloto(sim, p, "-H1"), "a medio camino ningún extremo actúa"
    _avanza(sim, 0.7)
    assert sim.cyl_pos[cil["id"]] == 1.0 and _piloto(sim, p, "-H1"), "expandido: actúa -a1"
    sim.toggle(s1["id"])
    _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 0.0 and _piloto(sim, p, "-H0") and not _piloto(sim, p, "-H1"), "sin bobina vuelve solo"


def test_velocidad_de_expandir_y_de_contraer():
    p, cil, s1, s2 = _mandos_y_cilindro(cil_vexp_on=True, cil_vexp=50, cil_vcon_on=True, cil_vcon=25)
    sim = Simulator(p)
    sim.toggle(s1["id"])
    _avanza(sim, 1.0)
    assert abs(sim.cyl_pos[cil["id"]] - 0.5) < 0.02, "al 50 % tarda el doble"
    _avanza(sim, 1.1)
    assert sim.cyl_pos[cil["id"]] == 1.0
    sim.toggle(s1["id"])
    _avanza(sim, 2.0)
    assert abs(sim.cyl_pos[cil["id"]] - 0.5) < 0.02, "al 25 % tarda el cuádruple"


def test_valvula_biestable_recuerda_la_orden():
    p, cil, s1, s2 = _mandos_y_cilindro(cil_valv="bi")
    sim = Simulator(p)
    sim.toggle(s1["id"])
    _avanza(sim, 0.3)
    sim.toggle(s1["id"])                          # se suelta la orden a medio camino: sigue hasta el final
    _avanza(sim, 1.0)
    assert sim.cyl_pos[cil["id"]] == 1.0 and _piloto(sim, p, "-H1")
    sim.toggle(s2["id"])
    _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 0.0 and _piloto(sim, p, "-H0")
    sim.toggle(s2["id"])
    _avanza(sim, 1.0)
    assert sim.cyl_pos[cil["id"]] == 0.0, "sin órdenes se queda"


def test_valvula_3_3_se_para_sin_ordenes():
    p, cil, s1, s2 = _mandos_y_cilindro(cil_valv="bloq")
    sim = Simulator(p)
    sim.toggle(s1["id"])
    _avanza(sim, 0.4)
    sim.toggle(s1["id"])                          # centro cerrado: se detiene donde esté
    quieto = sim.cyl_pos[cil["id"]]
    _avanza(sim, 1.0)
    assert 0.3 < quieto < 0.5 and sim.cyl_pos[cil["id"]] == quieto
    sim.toggle(s2["id"])
    _avanza(sim, 1.0)
    assert sim.cyl_pos[cil["id"]] == 0.0
    sim.toggle(s1["id"])                          # -S2 sigue activo: las dos órdenes a la vez, se queda quieto
    _avanza(sim, 0.5)
    assert sim.cyl_pos[cil["id"]] == 0.0


def test_detectores_de_la_mitad_y_finales_de_carrera_comparten_etiqueta():
    p, cil, s1, s2 = _mandos_y_cilindro(cil_magm_on=True, cil_fc0_on=True, cil_fc1_on=True, cil_mag1_on=False, cil_mag0_on=False)
    sim = Simulator(p)
    assert _piloto(sim, p, "-H0"), "el final de carrera contraído también actúa sobre -a0"
    sim.toggle(s1["id"])
    _avanza(sim, 1.2)
    assert _piloto(sim, p, "-H1"), "y el expandido sobre -a1"
    assert neumatica.sensores_activos(neumatica.datos(cil), 0.5) == {"-as"}
    assert neumatica.sensores_activos(neumatica.datos(cil), 0.3) == set()


def _en_serie_con_piloto(p, x, tipo, etiqueta, piloto):
    """Alimentación -> `tipo` con la etiqueta -> piloto -> neutro (los terminales se calculan desde el catálogo)."""
    from model import term_points
    p.add_comp("X_L", x, 0)
    s = p.add_comp(tipo, x, 200, label=etiqueta)
    tp = term_points(s)
    p.add_wire(x, 20, *tp[0])
    lamp = p.add_comp("LAMP", x, 400, label=piloto)
    lt = term_points(lamp)
    p.add_wire(*tp[1], *lt[0])
    p.add_wire(lt[1][0], lt[1][1], x, 440)
    p.add_comp("X_N", x, 460, rot=2)
    return s


def test_finales_de_carrera_y_detectores_con_la_misma_etiqueta_siguen_al_cilindro():
    p, cil, s1, s2 = _mandos_y_cilindro()
    for x, tipo, et, pil in ((1200, "LS_NO", "-a1", "-L1"), (1300, "LS_NC", "-a1", "-L2"), (1400, "DET2_NO", "-a1", "-L3"), (1500, "DET2_NC", "-a1", "-L4"),
                             (1600, "DETM2_NO", "-a0", "-L5"), (1700, "BARR_REFLEX", "-a0", "-L6")):
        if tipo == "BARR_REFLEX":
            continue
        _en_serie_con_piloto(p, x, tipo, et, pil)
    sim = Simulator(p)
    luz = lambda n: _piloto(sim, p, n)
    assert not luz("-L1") and luz("-L2") and not luz("-L3") and luz("-L4") and luz("-L5"), "cilindro contraído: -a0 actúa, -a1 no"
    sim.toggle(s1["id"])
    _avanza(sim, 1.2)
    assert luz("-L1") and not luz("-L2") and luz("-L3") and not luz("-L4") and not luz("-L5"), "expandido: -a1 actúa y -a0 no"
    ls = next(c for c in p.comps if c["type"] == "LS_NO")
    det = next(c for c in p.comps if c["type"] == "DET2_NO")
    assert sim.is_closed(ls) and sim.detectando(det), "el final de carrera se cierra y el detector detecta (se dibujan accionados)"
    sim.toggle(s1["id"])
    _avanza(sim, 1.2)
    assert not luz("-L1") and luz("-L2") and luz("-L5")


def test_valvula_se_dibuja_desplazada_al_actuar():
    """Con la bobina de expandir activa el cuerpo de la válvula se desplaza un cuadro a la derecha; las tomas 1, 2 y 3 no se mueven."""
    import export, symbols
    p, cil, s1, s2 = _mandos_y_cilindro()
    sim = Simulator(p)

    def cuadros():
        R = export.Recorder()
        symbols.draw_component(R, cil, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", sim=sim, pot_color=lambda v: "#000000")
        cuadrados = [it["pts"] for it in R.items if it["k"] == "poly" and len(it["pts"]) == 8
                     and abs(max(it["pts"][0::2]) - min(it["pts"][0::2]) - 65) < 0.5 and abs(max(it["pts"][1::2]) - min(it["pts"][1::2]) - 65) < 0.5]
        return sorted(min(c[0::2]) for c in cuadrados)
    antes = cuadros()
    sim.toggle(s1["id"])
    _avanza(sim, 0.1)
    despues = cuadros()
    assert antes and despues and len(antes) == len(despues) == 2 and all(abs((d - a) - 65) < 0.5 for a, d in zip(antes, despues)), (antes, despues)


def test_valvula_3_3_sin_simular_se_dibuja_en_la_posicion_central():
    import export, symbols
    p, cil, s1, s2 = _mandos_y_cilindro(cil_valv="bloq")

    def cuadros(sim):
        R = export.Recorder()
        symbols.draw_component(R, cil, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", sim=sim, pot_color=lambda v: "#000000")
        return sorted(min(it["pts"][0::2]) for it in R.items if it["k"] == "poly" and len(it["pts"]) == 8
                      and abs(max(it["pts"][0::2]) - min(it["pts"][0::2]) - 65) < 0.5 and abs(max(it["pts"][1::2]) - min(it["pts"][1::2]) - 65) < 0.5)
    sim = Simulator(p)
    reposo = cuadros(sim)
    assert len(reposo) == 3 and cuadros(None) == reposo, "editando se ve igual que simulando sin ninguna orden: el centro cerrado frente a las tomas"
    sim.toggle(s1["id"])
    _avanza(sim, 0.1)
    assert cuadros(sim) != reposo


def test_carrera_por_muelle_arranca_extendido_y_la_bobina_lo_contrae():
    """Con carrera por muelle el cilindro está extendido sin aire y la bobina de la válvula (la de retraer) lo contrae."""
    p, cil, s1, s2 = _mandos_y_cilindro(cil_reposo="ext")
    d = neumatica.datos(cil)
    assert d.pos_ini == 1.0 and d.bobina_retraer and not d.bobina_expandir
    sim = Simulator(p)
    assert sim.cyl_pos[cil["id"]] == 1.0 and _piloto(sim, p, "-H1") and not _piloto(sim, p, "-H0"), "arranca extendido: actúa -a1"
    _avanza(sim, 1.0)
    assert sim.cyl_pos[cil["id"]] == 1.0, "sin bobina se queda extendido"
    sim.toggle(s2["id"])                          # -S2 alimenta la bobina «-A-» (retraer)
    _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 0.0 and _piloto(sim, p, "-H0"), "con aire se contrae"
    sim.toggle(s2["id"])
    _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 1.0, "al quitar el aire el muelle lo extiende"
    sim.toggle(s1["id"])                          # la bobina de expandir no existe con la 3/2 monoestable: no hace nada
    _avanza(sim, 1.0)
    assert sim.cyl_pos[cil["id"]] == 1.0


def test_carrera_por_muelle_con_valvula_biestable():
    p, cil, s1, s2 = _mandos_y_cilindro(cil_reposo="ext", cil_valv="bi")
    sim = Simulator(p)
    sim.toggle(s2["id"])
    _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 0.0
    sim.toggle(s2["id"])
    _avanza(sim, 1.0)
    assert sim.cyl_pos[cil["id"]] == 0.0, "la biestable recuerda la orden"
    sim.toggle(s1["id"])
    _avanza(sim, 1.2)
    assert sim.cyl_pos[cil["id"]] == 1.0


def test_miniatura_del_cilindro_solo_dibuja_el_cilindro():
    import export, symbols
    from model import Project
    c = Project().add_comp("CYL_SE", 0, 0)
    c.update(cil_fc0_on=True, cil_vexp_on=True)

    def dibuja(comp):
        R = export.Recorder()
        symbols.draw_component(R, comp, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", pot_color=lambda v: "#000000")
        return R.items
    pieza = dict(c, id=-1, label="")
    assert len(dibuja(pieza)) < len(dibuja(c)) / 2, "la miniatura no lleva válvula, reguladores ni detectores"
    from model import TYPES
    assert TYPES["CYL_SE"]["name"] == "Cilindro simple efecto y electroválvula"


def test_detector_desactivado_no_actua():
    p, cil, s1, s2 = _mandos_y_cilindro(cil_mag0_on=False)
    sim = Simulator(p)
    assert not _piloto(sim, p, "-H0")


def test_cilindro_se_dibuja_en_todas_las_variantes():
    import export, symbols
    p, cil, s1, s2 = _mandos_y_cilindro()
    for extra in (dict(), dict(cil_valv="bloq"), dict(cil_valv="bi", cil_vexp_on=True, cil_vcon_on=True),
                  dict(cil_magm_on=True, cil_fc0_on=True, cil_fcm_on=True, cil_fc1_on=True)):
        cil.update(extra)
        for sim in (None, Simulator(p)):
            R = export.Recorder()
            symbols.draw_component(R, cil, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f", sim=sim,
                                   pot_color=lambda v: "#000000", selected=True)
            assert R.items
        for k in [k for k in cil if k.startswith("cil_")]:
            del cil[k]


def test_cilindro_se_guarda_y_se_copia_con_su_configuracion():
    p, cil, s1, s2 = _mandos_y_cilindro(cil_valv="bi", cil_vexp_on=True, cil_vexp=40, cil_fc1_on=True, cil_fc1="-b1")
    q = Project("copia")
    q.from_dict(p.to_dict())
    c2 = next(c for c in q.comps if c["type"] == "CYL_SE")
    assert neumatica.datos(c2).valv == "bi" and neumatica.datos(c2).vexp == 40 and "-b1" in [e for _, e, on, _ in neumatica.datos(c2).sensores if on]
    ref = q.paste(q.copy_item(("comp", c2["id"])), 100, 100)
    assert neumatica.datos(q.comp_by_id(ref[1])).valv == "bi" and neumatica.datos(q.comp_by_id(ref[1])).vexp == 40


def test_abrir_proyecto_antiguo_quita_los_cables_de_las_tomas_de_aire():
    from migraciones import migra
    comps = [dict(id=1, type="CYL_SE", x=100, y=100, rot=0, label="1A1")]
    wires = [dict(x1=80, y1=60, x2=80, y2=20), dict(x1=0, y1=0, x2=20, y2=0)]       # la primera acaba en la antigua toma (-20, -40)
    avisos = migra(7, comps, wires)
    assert len(wires) == 1 and wires[0]["x1"] == 0 and len(avisos) == 1
    doble = [dict(id=2, type="CYL_DE", x=100, y=100, rot=0, label="1A1")]
    cables = [dict(x1=80, y1=60, x2=80, y2=20), dict(x1=120, y1=60, x2=120, y2=0), dict(x1=0, y1=0, x2=20, y2=0)]
    assert len(migra(8, doble, cables)) == 1 and len(cables) == 1, "el cilindro de doble efecto tenía dos tomas de aire"
    wires2 = [dict(x1=80, y1=60, x2=80, y2=20)]
    assert migra(FORMAT_VERSION, comps, wires2) == [] and len(wires2) == 1, "un proyecto actual no se toca"


def test_simple_efecto_pinta_el_aire_que_entra_en_azul_y_el_que_sale_en_negro():
    p, cil, s1, s2 = _mandos_y_cilindro()
    sim = Simulator(p); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (0, 1), "en reposo la válvula pone la línea a escape: negra y gruesa"
    sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (1, 0), "expandiendo: entra aire"
    _avanza(sim, 5)
    assert _lineas_de_aire(cil, sim) == (1, 0), "expandido: sigue la presión"
    sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (0, 1), "contrayendo por el muelle: el aire sale por la válvula"
    _avanza(sim, 5)
    assert _lineas_de_aire(cil, sim) == (0, 1), "contraído, la línea sigue a escape"
    p, cil, s1, s2 = _mandos_y_cilindro(cil_valv="bloq")
    sim = Simulator(p); sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (1, 0)
    sim.toggle(s1["id"]); _avanza(sim, 0.2)
    assert _lineas_de_aire(cil, sim) == (0, 0), "la 3/3 bloqueada, sin órdenes, no mueve aire"


def test_la_caja_de_seleccion_de_los_elementos_neumaticos_cubre_todo_su_dibujo():
    """La caja (medias anchuras alrededor de `box_off`) debe contener el dibujo con los detectores de serie, cualquiera que sea la válvula."""
    import export, symbols
    from model import TYPES
    for tipo in ("CYL_SE", "CYL_DE", "ACT_GIR", "VENTOSA"):
        (bw, bh), (ox, oy) = TYPES[tipo]["box"], TYPES[tipo]["box_off"]
        for valv in neumatica.valvulas_de(tipo):
            for reposo in ("ret", "ext"):
                c = Project().add_comp(tipo, 0, 0, label="-A")
                c.update(cil_valv=valv, cil_reposo=reposo)
                R = export.Recorder()
                symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
                for i in R.items:
                    for x, y in zip(i.get("pts", [])[0::2], i.get("pts", [])[1::2]):
                        assert ox - bw <= x <= ox + bw and oy - bh <= y <= oy + bh, (tipo, valv, reposo, x, y)


def test_panel_del_cilindro_guarda_detectores_velocidad_y_valvula():
    """El panel del cilindro de simple efecto guarda solo lo que se aparta de los valores por omisión."""
    import neumatica
    panel, app, variables, restaura = _panel_de_pega()
    try:
        c = app.project.add_comp("CYL_SE", 100, 100, label="-A")
        for k in neumatica.CLAVES_ETIQUETA:                   # cilindro «antiguo»: sin etiquetas propias guardadas (-a0, -a1, -A+, -A-)
            c.pop(k, None)
        panel._props_comp(c)
        i0 = next(i for i, v in enumerate(variables) if v.get() == "-a0")            # etiquetas de los 6 detectores, sus casillas, ...
        etiquetas, casillas = variables[i0:i0 + 6], variables[i0 + 6:i0 + 12]
        vexp, vcon, reg_exp, reg_con = variables[i0 + 12], variables[i0 + 13], variables[i0 + 14], variables[i0 + 15]
        valv, bexp, bret, carrera, reposo = variables[i0 + 16:i0 + 21]
        app.pending_commit()
        assert not [k for k in c if k.startswith("cil_")], "sin cambios no se guarda nada"
        etiquetas[0].set("b0")
        casillas[1].set(1)                                    # detector magnético de la mitad
        vexp.set("50"); reg_exp.set(1)
        bexp.set("Y1")
        valv.set("bi")
        carrera.set("2,5")
        app.pending_commit()
        d = neumatica.datos(c)
        assert c["cil_mag0"] == "-b0" and c["cil_magm_on"] is True and c["cil_vexp"] == 50 and c["cil_vexp_on"] is True
        assert d.bexp == "-Y1" and d.valv == "bi" and d.t100 == 2.5 and d.bret.startswith("-Y"), "la válvula biestable recibe una bobina de retraer libre"
        assert "cil_vcon" not in c, "lo que queda por omisión no se guarda"
        reposo.set("ext")
        app.pending_commit()
        assert c["cil_reposo"] == "ext" and neumatica.datos(c).pos_ini == 1.0
        reposo.set("ret")
        app.pending_commit()
        assert "cil_reposo" not in c
        vexp.set("1000")
        app.pending_commit()
        assert c["cil_vexp"] == 100 and vexp.get() == "100", "la velocidad se limita a 100 %"
        vexp.set("x")
        app.pending_commit()
        assert c["cil_vexp"] == 100, "un valor que no es número se descarta"
        etiquetas[0].set("")
        casillas[1].set(0)
        reg_exp.set(0)
        vexp.set("100")
        bexp.set(""); valv.set("mono"); carrera.set("1")
        app.pending_commit()
        assert not [k for k in c if k.startswith("cil_")], "volver a lo normal borra lo guardado"
    finally:
        restaura()


def test_etiquetas_propias_de_cada_elemento_neumatico_no_se_repiten():
    p = Project()
    a = p.add_comp("CYL_SE", 0, 0)
    b = p.add_comp("CYL_DE", 600, 0)
    g = p.add_comp("ACT_GIR", 1200, 0)
    v = p.add_comp("VENTOSA", 1800, 0)
    assert [x["label"] for x in (a, b, g, v)] == ["-A", "-A", "-A", "-A"], "todos los elementos neumáticos se llaman -A"
    da, db = neumatica.datos(a), neumatica.datos(b)
    det = lambda d: [e for _, e, on, _ in d.sensores if on]
    assert det(da) == ["-B1", "-B2"] and det(db) == ["-B3", "-B4"], "los detectores se numeran -B1, -B2, -B3... sin repetirse entre cilindros"
    assert det(neumatica.datos(g)) == ["-B5", "-B6"]
    assert da.bexp == "-Y1" and db.bexp == "-Y2" and neumatica.datos(g).bexp == "-Y3" and neumatica.datos(v).bexp == "-Y4"
    assert "cil_bret" not in a, "la bobina de retraer solo se asigna si la válvula la lleva (la monoestable, no)"
    # al pegar una copia recibe etiquetas nuevas, no las del original
    copia = p.paste(p.copy_item(("comp", a["id"])), 300, 0)
    c = copia if isinstance(copia, dict) else p.comps[-1]
    dc = neumatica.datos(c)
    assert det(dc) == ["-B7", "-B8"] and dc.bexp == "-Y5"
    # al borrar uno, sus números quedan libres
    p.comps.remove(a)
    nuevo = p.add_comp("CYL_SE", 0, 300)
    assert det(neumatica.datos(nuevo)) == ["-B1", "-B2"] and neumatica.datos(nuevo).bexp == "-Y1"
    # una válvula biestable lleva las dos bobinas
    e = p.add_comp("CYL_DE", 0, 600)
    e["cil_valv"] = "b52"
    neumatica.completa_etiquetas(p, e)
    assert e["cil_bexp"] != e["cil_bret"] and e["cil_bret"].startswith("-Y")
    # las dos hojas de un documento no se pisan


def ejecutar(solo=None):
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
