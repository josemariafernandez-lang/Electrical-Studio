"""Pruebas de la CPU y los módulos de ampliación del LOGO!: bornas, tamaños, ampliaciones y módulos analógicos AM2.
Ejecutar: python tests/test_contactos_modulos.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso
from model import SHEET_KINDS, TEMPLATE_KINDS, Document
from _circuitos import _Lienzo, _ciclos, _con_am2, _con_am2_ea, _con_ampliacion, _dibuja, _ejemplo, _textos


def test_contactos_logo_terminales():
    from model import TYPES, term_names, term_points
    info = TYPES["LOGO8"]
    assert info["name"] == "Siemens LOGO!8 230RCE" and "LOGO8" not in __import__("model").LADDER_ELEMENTS
    assert len(info["terms"]) == 18
    c = dict(type="LOGO8", x=0, y=0, rot=0, flip=0, label="-A1", id=1)
    nombres = term_names(c)
    assert nombres == ["L1", "N", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8",
                       "Q1.1", "Q1.2", "Q2.1", "Q2.2", "Q3.1", "Q3.2", "Q4.1", "Q4.2"]
    pt = dict(zip(nombres, term_points(c)))
    assert all(x % 20 == 0 and y % 20 == 0 for x, y in pt.values()), "los terminales caen en la rejilla"
    for a, b in (("L1", "N"), ("N", "I1"), ("I1", "I2"), ("I2", "I3"), ("I3", "I4"), ("I5", "I6"), ("I7", "I8"),
                 ("Q1.1", "Q1.2"), ("Q2.1", "Q2.2"), ("Q3.1", "Q3.2"), ("Q4.1", "Q4.2")):
        assert pt[b][0] - pt[a][0] == 60 and pt[a][1] == pt[b][1], (a, b)
    assert pt["I5"][0] - pt["I4"][0] == 120, "hueco de una borna entre I4 e I5"
    for a, b in (("Q1.2", "Q2.1"), ("Q2.2", "Q3.1"), ("Q3.2", "Q4.1")):
        assert pt[b][0] - pt[a][0] == 120, (a, b)
    assert {y for n, (x, y) in pt.items() if n[0] in "LNI"} == {-440} and {y for n, (x, y) in pt.items() if n[0] == "Q"} == {440}
    assert max(x for x, y in pt.values()) - min(x for x, y in pt.values()) == 600
    assert pt["I4"][0] == 0, "centrado: el origen es el centro del cuerpo"


def test_contactos_datos_del_logo():
    from biblioteca import apply_defaults
    c = apply_defaults(dict(type="LOGO8", label="-PLC1"))
    assert c["maker"] == "Siemens" and c["ref"] == "6ED1052-1FB08-0BA2" and "230 RCE" in c["desc"] and "8 entradas" in c["desc"], c


def test_contactos_logo_24_rce():
    from biblioteca import apply_defaults
    from model import GRID, TYPES, Project, term_names, term_points
    from sim import Simulator
    info = TYPES["LOGO24"]
    assert info["name"] == "Siemens LOGO!8 12/24 RCE" and len(info["terms"]) == 18
    c = Project().add_comp("LOGO24", 0, 0)
    assert c["label"] == "-PLC1"
    assert term_names(c) == ["L+", "M", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8",
                             "Q1.1", "Q1.2", "Q2.1", "Q2.2", "Q3.1", "Q3.2", "Q4.1", "Q4.2"]
    pt = dict(zip(term_names(c), term_points(c)))
    assert pt["I5"][0] - pt["I4"][0] == 60, "sin borna vacía entre I4 e I5"
    assert pt["I8"][0] == 240 and pt["Q4.2"][0] == 300, "la última borna de arriba queda vacía"
    assert all(x % GRID == 0 and y % GRID == 0 for x, y in pt.values())
    d = apply_defaults(dict(type="LOGO24", label="-PLC1"))
    assert d["comment"] == "CPU LOGO!8 12/24 RCE" and d["ref"] == "6ED1052-1CC08-0BA2" and d["maker"] == "Siemens"
    assert d["desc"].startswith("Módulo lógico LOGO!8 12/24 RCE con pantalla, alimentación 12/24 V CC") and d["desc"].endswith("Ethernet")
    textos = [k["text"] for nm, a, k in _dibuja(c, None) if nm == "create_text"]
    assert "L+" in textos and "M" in textos and "L1" not in textos
    # funciona como la otra CPU: el ejemplo con un LOGO! 24 V
    d2, s, comp = _ejemplo()
    for hoja in d2.sheets:
        for cc in hoja.comps:
            if cc["type"] == "LOGO8":
                cc["type"] = "LOGO24"
    s = Simulator(d2); _ciclos(s)
    logo, boton = comp("LOGO24"), comp("PB_NO")
    s.press(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][0] is True, "el programa funciona igual con la CPU de 24 V"
    assert s.last.energized[logo["id"]]


def test_contactos_logo_24_ce_salidas_a_transistor():
    from biblioteca import apply_defaults
    from model import TYPES, Project, term_names, term_points, CATEGORIES, TIPOS_CPU
    from sim import Simulator
    info = TYPES["LOGO24T"]
    assert info["name"] == "Siemens LOGO!8 24 CE" and len(info["terms"]) == 18 and "LOGO24T" in TIPOS_CPU
    assert any("LOGO24T" in c[2] for c in CATEGORIES if c[0] == "PLCs y controladores")
    c = Project().add_comp("LOGO24T", 0, 0)
    assert term_names(c) == ["L+", "M", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8", "Q1", "M", "Q2", "M", "Q3", "M", "Q4", "M"]
    assert [p for p in term_points(c)] == [p for p in term_points(Project().add_comp("LOGO24", 0, 0))], "mismos terminales que la de relés"
    d = apply_defaults(dict(type="LOGO24T", label="-PLC1"))
    assert d["comment"] == "CPU LOGO!8 24 CE" and d["feat"] == "Módulo lógico programable 8 entradas / 4 salidas transistor"
    assert d["ref"] == "6ED1052-1CC08-0BA2" and d["maker"] == "Siemens"
    assert d["desc"] == "Módulo lógico LOGO!8 24 CE con pantalla, alimentación 24 V CC, 8 entradas digitales, 4 salidas transistor, Ethernet"
    textos = [k["text"] for nm, a, k in _dibuja(c, None) if nm == "create_text"]
    assert textos.count("M") >= 5 and "Q1" in textos and "Q4" in textos
    d2, s, comp = _ejemplo()
    for hoja in d2.sheets:
        for cc in hoja.comps:
            if cc["type"] == "LOGO8":
                cc["type"] = "LOGO24T"
    s = Simulator(d2); _ciclos(s)
    logo, boton = comp("LOGO24T"), comp("PB_NO")
    nets = next(n for cc, n in s.devices if cc["id"] == logo["id"])

    from dispositivos import REGISTRO
    disp = REGISTRO["LOGO24T"]
    assert disp.fuentes(s, logo, nets) == [] and disp.uniones(s, logo, nets) == ()
    s.press(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][0] is True
    assert disp.fuentes(s, logo, nets) == [("+", nets[10]), ("-", nets[11])], "con Q1 activa, Q1 es + y M es -"
    s.release(boton["id"]); _ciclos(s, 4)
    assert disp.fuentes(s, logo, nets) == []


def test_logo_24_ce_q_y_m_dan_tension_continua_a_una_carga():
    """Una lámpara entre Q1 y M se enciende cuando el programa activa Q1 (I1 -> Q1) y se apaga al soltar el pulsador."""
    from model import term_names, term_points
    from sim import Simulator
    d, s, comp = _ejemplo()
    p = d.sheets[0]
    logo, boton = comp("LOGO8"), comp("PB_NO")
    logo["type"] = "LOGO24T"
    for c in list(p.comps):                                          # se deja solo la CPU y el pulsador y se vuelve a cablear todo
        if c is not logo and c is not boton:
            p.comps.remove(c)
    p.wires.clear()
    pl = dict(zip(["L+", "M", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8", "Q1", "M1", "Q2", "M2", "Q3", "M3", "Q4", "M4"], term_points(logo)))
    pos = p.add_comp("X_P", pl["L+"][0], pl["L+"][1] - 200, label="-X1")          # encima de L+ y de M
    neg = p.add_comp("X_M", pl["M"][0], pl["M"][1] - 200, label="-X2")
    boton.update(x=pl["L+"][0] + 340, y=pl["L+"][1] - 40, rot=0, flip=0)          # sus bornas, en y = L+ - 80 y L+ (+ 0)
    lampara = p.add_comp("LAMP", pl["Q1"][0] + 940, pl["Q1"][1] + 480, label="-H1")
    pp, pn = term_points(pos)[0], term_points(neg)[0]
    pb = term_points(boton)
    pt = term_points(lampara)
    y_lin = pb[0][1]

    def cable(*pts):
        for a, b in zip(pts, pts[1:]):
            p.add_wire(a[0], a[1], b[0], b[1])
    cable(pp, pl["L+"])
    cable(pn, pl["M"])
    cable((pp[0], y_lin), (pb[0][0], y_lin), pb[0])
    cable(pb[1], (pb[1][0], pb[1][1] + 20), (pl["I1"][0], pb[1][1] + 20), pl["I1"])
    cable(pl["M1"], (pl["M1"][0], pl["M1"][1] + 80), (pt[0][0], pl["M1"][1] + 80), pt[0])          # sin cruzarse: M por arriba y Q por abajo
    cable(pl["Q1"], (pl["Q1"][0], pl["Q1"][1] + 120), (pt[1][0] + 100, pl["Q1"][1] + 120), (pt[1][0] + 100, pt[1][1]), pt[1])
    s = Simulator(d); _ciclos(s)
    assert not s.last.energized[lampara["id"]] and not s.last.short
    s.press(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][0] is True
    assert s.last.energized[lampara["id"]] and not s.last.short, "Q1 (+) y M (-) alimentan la lámpara"
    s.release(boton["id"]); _ciclos(s, 4)
    assert not s.last.energized[lampara["id"]]


def test_contactos_solo_hace_caso_a_la_cpu1():
    from sim import Simulator
    d, s, comp = _ejemplo()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    otra = d.sheets[0].add_comp("LOGO24", logo["x"], logo["y"], label="-PLC2")      # segunda CPU en los mismos terminales
    s = Simulator(d); _ciclos(s)
    s.press(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][0] is True, "la CPU1 ejecuta el programa"
    assert not any(s.dev_etapa[otra["id"]]), "la segunda CPU no ejecuta nada"
    assert not any(s.dev_state[otra["id"]]["q"])


def test_contactos_modulo_salidas_analogicas_am2():
    from sim import Simulator
    from model import TYPES, TERM_NAMES, CATEGORIES, term_points
    from biblioteca import DEFAULT_DATA as BIBLIOTECA
    info = TYPES["LOGO_AM2"]
    assert info["name"] == "Siemens LOGO!8 AM2 AQ (ampliación)" and info["kind"] == "load"
    assert TERM_NAMES["LOGO_AM2"] == ["L+", "M", "L+", "M", "U1+", "M1", "I1", "U2+", "M2", "I2"]
    assert info["box"] == TYPES["LOGO_EXP"]["box"] and info["box_off"] == TYPES["LOGO_EXP"]["box_off"], "mismo ancho que los demás módulos"
    assert any("LOGO_AM2" in c[2] for c in CATEGORIES if c[0] == "PLCs y controladores")
    assert BIBLIOTECA["LOGO_AM2"]["ref"] == "6ED1055-1MM00-0BA2"
    assert BIBLIOTECA["LOGO_AM2"]["desc"] == "Módulo de ampliación para LOGO!8 con 2 salidas analógicas 0 a 10V, 0/4 a 20mA"
    d, logo, am2, (v1, v2) = _con_am2()
    s = Simulator(d); _ciclos(s, 8)
    assert abs(s.tension_medida(v1) - 7.3) < 1e-9 and abs(s.tension_medida(v2) - 2.5) < 1e-9, "AQ1 = 730 -> 7,3 V y AQ2 = 250 -> 2,5 V"
    pt = term_points(am2)
    assert s.potential(pt[4], 0) == "AN" and s.potential(pt[5], 0) == "AN", "las señales analógicas se iluminan en morado"
    assert s.last.energized[am2["id"]]
    textos = []
    import symbols.sym_logo as sl
    original = sl._texto
    sl._texto = lambda p, x, y, texto, *a, **k: (textos.append(texto), original(p, x, y, texto, *a, **k))[1]
    try:
        _dibuja(am2, s)
    finally:
        sl._texto = original
    assert "7.30 V" in textos and "2.50 V" in textos and "AQ1" in textos and "AQ2" in textos, textos


def test_contactos_modulo_salidas_analogicas_am2_condiciones():
    from sim import Simulator
    d, logo, am2, (v1, v2) = _con_am2(alimentar_cpu=False)
    s = Simulator(d); _ciclos(s, 8)
    assert s.tension_medida(v1) == 0.0 and s.tension_medida(v2) == 0.0, "sin la CPU alimentada, 0 V"
    d, logo, am2, (v1, v2) = _con_am2(alimentar_modulo=False)
    s = Simulator(d); _ciclos(s, 8)
    assert not s.last.energized[am2["id"]] and s.tension_medida(v1) in (None, 0.0), "sin alimentar el módulo no da tensión"
    d, logo, am2, (v1, v2) = _con_am2(valor1=1500, valor2=-40)
    s = Simulator(d); _ciclos(s, 8)
    assert s.tension_medida(v1) == 10.0 and s.tension_medida(v2) == 0.0, "se satura de 0 a 10 V"


def test_contactos_modulo_entradas_analogicas_am2_2ea():
    from sim import Simulator
    from model import TYPES, TERM_NAMES, CATEGORIES
    from biblioteca import DEFAULT_DATA
    info = TYPES["LOGO_AM2_EA"]
    assert info["name"] == "Siemens LOGO!8 AM2 (ampliación)" and info["box"] == TYPES["LOGO_EXP"]["box"] and info["box_off"] == TYPES["LOGO_EXP"]["box_off"]
    assert TERM_NAMES["LOGO_AM2_EA"] == ["L+", "M", "L+", "M", "I1", "M1", "U1", "I2", "M2", "U2"]
    assert any("LOGO_AM2_EA" in c[2] for c in CATEGORIES if c[0] == "PLCs y controladores")
    assert DEFAULT_DATA["LOGO_AM2_EA"]["ref"] == "6ED1055-1MA00-0BA2"
    assert DEFAULT_DATA["LOGO_AM2_EA"]["desc"] == "Módulo de ampliación, 2 entradas analógicas de 0 a 10 V o de 0 a 20 mA, resolución de 10 bits"
    d, logo, am2, w = _con_am2_ea()
    assert "AI5" in d.opciones_programa("LD_AI") and "AI6" in d.opciones_programa("LD_AI")
    s = Simulator(d); _ciclos(s, 8)
    assert s.dev_etapa[logo["id"]][0], "U1 = 5 V (500) > 400: el umbral conecta"
    assert abs(s.last.ai[am2["id"]][0] - 5.0) < 1e-9 and s.last.ai[am2["id"]][1] == 0.0
    ai = next(c for c in d.sheets[1].comps if c["type"] == "LD_AI")
    assert s.dev_state[logo["id"]]["tim"][ai["id"]]["ax"] == 500, "el contacto analógico guarda su valor para mostrarlo debajo"
    textos = []
    import symbols.sym_logo as sl
    original = sl._texto
    sl._texto = lambda p, x, y, texto, *a, **k: (textos.append(texto), original(p, x, y, texto, *a, **k))[1]
    try:
        _dibuja(am2, s)
        _dibuja(ai, s)
    finally:
        sl._texto = original
    assert "AI5" in textos and "AI6" in textos and "5.00 V" in textos and "0.00 V" in textos, textos
    w["pesom"] = 4000.0; _ciclos(s, 6)                         # 8 V -> 800: sigue conectado
    assert s.dev_etapa[logo["id"]][0]
    w["pesom"] = 500.0; _ciclos(s, 6)                          # 1 V -> 100 <= 300
    assert not s.dev_etapa[logo["id"]][0]
    _dibuja(am2, s)


def test_contactos_modulo_entradas_analogicas_am2_2ea_condiciones():
    from sim import Simulator
    d, logo, am2, w = _con_am2_ea(conectar_m=False)
    s = Simulator(d); _ciclos(s, 8)
    assert not s.dev_etapa[logo["id"]][0], "sin M1 a la señal negativa, la entrada no funciona"
    d, logo, am2, w = _con_am2_ea(alimentar_modulo=False)
    s = Simulator(d); _ciclos(s, 8)
    assert not s.dev_etapa[logo["id"]][0], "sin alimentar el módulo, tampoco"
    d, logo, am2, w = _con_am2_ea()
    d.sheets[0].comps.remove(am2)
    assert "AI5" not in d.opciones_programa("LD_AI"), "AI5 y AI6 solo existen con el módulo"


def test_contactos_designacion_de_las_bornas():
    from model import Project
    with tk_falso():
        p = Project()
        c = p.add_comp("LD_P", 0, 0)
        assert _textos(c) == ["+"], "en blanco: solo el potencial"
        c["label"] = "-X1"
        assert "-X1" in _textos(c) and "-X1:1" not in _textos(c), "con etiqueta y sin borna: -X1"
        c["borne0"] = 1
        assert "-X1:1" in _textos(c), "etiqueta y borna: -X1:1"
        c["borne0"] = 7; c["label"] = "-X2"
        assert "-X2:7" in _textos(c)
        e = p.add_comp("X_P", 0, 100)
        assert "-X1:1" in _textos(e), "la borna del esquema sigue mostrando -X1:1"


def test_contactos_modulo_de_ampliacion_en_el_catalogo():
    from model import TYPES, TERM_NAMES, CATEGORIES, term_points
    info = TYPES["LOGO_EXP"]
    assert info["kind"] == "load" and len(info["terms"]) == 14
    assert TERM_NAMES["LOGO_EXP"] == ["L1", "N", "I9", "I10", "I11", "I12", "Q5.1", "Q5.2", "Q6.1", "Q6.2", "Q7.1", "Q7.2", "Q8.1", "Q8.2"]
    xs = [t[0] for t in info["terms"][:6]]
    assert all(b - a == 60 for a, b in zip(xs, xs[1:])), "tres cuadrículas entre terminales"
    assert any("LOGO_EXP" in c[2] for c in CATEGORIES if c[0] == "PLCs y controladores")
    from model import Project
    assert Project().add_comp("LOGO_EXP", 0, 0)["label"] == "-PLC1", "se numera como los PLC"


def test_contactos_salida_solo_con_bobina():
    from model import Document
    d = Document()
    no, b1 = d.sheets[0].add_comp("LD_NO", 0, 0), d.sheets[0].add_comp("LD_COIL", 0, 100)
    nc = d.sheets[0].add_comp("LD_NC", 0, 200)
    for c in (no, nc):
        assert not [o for o in d.opciones_programa(c["type"], c) if o[0] == "Q"], "sin bobina no hay salidas"
    b1["label"] = "Q2"
    for c in (no, nc):
        assert [o for o in d.opciones_programa(c["type"], c) if o[0] == "Q"] == ["Q2"]
    b1["label"] = ""
    assert not [o for o in d.opciones_programa("LD_NO", no) if o[0] == "Q"], "al quitar la bobina, deja de ofrecerse"


def test_contactos_tamano_de_las_cajas():
    """CPU: 34 x 38 cuadrículas de caja; módulo: 25 x 38. Las patillas salen 3 cuadrículas por fuera."""
    from model import GRID, Project
    for tipo, ancho in (("LOGO8", 34), ("LOGO_EXP", 25)):
        c = Project().add_comp(tipo, 0, 0)
        cuerpos = [a for nm, a, k in _dibuja(c, None) if nm == "create_polygon" and len(a) == 8]
        xs = [v for a in cuerpos for v in a[0::2]]
        ys = [v for a in cuerpos for v in a[1::2]]
        assert (max(xs) - min(xs)) / GRID == ancho and (max(ys) - min(ys)) / GRID == 38, tipo
        assert {abs(y) for x, y in __import__("model").TYPES[tipo]["terms"]} == {440}, "patillas 3 cuadrículas fuera de la caja"


def test_contactos_terminales_en_la_cuadricula():
    """Para poder conectarlos, los terminales del LOGO! y de su módulo caen en la rejilla colocados en un punto de la rejilla."""
    from model import GRID, Project, term_points
    for tipo in ("LOGO8", "LOGO_EXP"):
        c = Project().add_comp(tipo, 600, 700)
        assert all(x % GRID == 0 and y % GRID == 0 for x, y in term_points(c)), tipo


def test_contactos_modulo_de_ampliacion_opciones():
    from model import Document
    d = Document()
    h = d.add_sheet("C"); h.kind = "contactos"
    no, bob = h.add_comp("LD_NO", 0, 0), h.add_comp("LD_COIL", 0, 100)
    assert "I9" not in d.opciones_programa("LD_NO", no) and "Q5" not in d.opciones_programa("LD_COIL", bob), "sin módulo no hay I9..I12 ni Q5..Q8"
    d.sheets[0].add_comp("LOGO_EXP", 0, 0)
    ent, sal = d.opciones_programa("LD_NO", no), d.opciones_programa("LD_COIL", bob)
    assert ent == [f"I{n}" for n in range(1, 13)] + ["C1↑", "C2↓", "C3→", "C4←", "M8"], "sin bobinas, los contactos no ven las salidas"
    assert sal[:8] == [f"Q{n}" for n in range(1, 9)] and sal[8] == "M1"
    bob["label"] = "Q6"
    assert "Q6" not in d.opciones_programa("LD_COIL", h.add_comp("LD_COIL", 0, 200)), "una bobina por salida también en las ampliadas"
    assert [o for o in d.opciones_programa("LD_NO", no) if o[0] == "Q"] == ["Q6"], "un contacto solo ve las salidas que tienen bobina"
    d.sheets[0].comps[-1]["io"] = {"I9": "Paro", "Q5": "Piloto"}
    assert d.nombres_io()["I9"] == "Paro"


def test_contactos_modulo_de_ampliacion_simulacion():
    from sim import Simulator
    d, logo, exp, pb, lamp = _con_ampliacion()
    s = Simulator(d); _ciclos(s)
    assert s.last.energized[exp["id"]] and s.last.energized[logo["id"]]
    assert s.dev_etapa[exp["id"]] == (False,) * 4 and not s.last.energized[lamp["id"]]
    s.press(pb["id"]); _ciclos(s, 4)
    assert tuple(s.last.dev_in[exp["id"]]) == (True, False, False, False), "I9 recibe tensión"
    assert s.dev_etapa[exp["id"]] == (True, False, False, False), "I9 activa Q5 del módulo"
    assert s.last.energized[lamp["id"]], "el relé Q5 cierra y la lámpara luce"
    assert s.dev_etapa[logo["id"]] == (True, False, False, False), "y el contacto de Q5 activa Q1 de la CPU"
    s.release(pb["id"]); _ciclos(s, 4)
    assert s.dev_etapa[exp["id"]] == (False,) * 4 and not s.last.energized[lamp["id"]]


def test_contactos_modulo_de_ampliacion_12_24():
    from sim import Simulator
    from model import TYPES, TERM_NAMES, Project, term_names, CATEGORIES
    assert TYPES["LOGO_EXP24"]["name"] == "Siemens LOGO!8 DM8 12/24R (ampliación)"
    assert TERM_NAMES["LOGO_EXP24"][:2] == ["L+", "M"] and TERM_NAMES["LOGO_EXP24"][2:] == TERM_NAMES["LOGO_EXP"][2:]
    assert TYPES["LOGO_EXP24"]["terms"] == TYPES["LOGO_EXP"]["terms"]
    assert any("LOGO_EXP24" in c[2] for c in CATEGORIES if c[0] == "PLCs y controladores")
    assert term_names(Project().add_comp("LOGO_EXP24", 0, 0))[:2] == ["L+", "M"]
    d, logo, exp, pb, lamp = _con_ampliacion()
    exp["type"] = "LOGO_EXP24"
    s = Simulator(d); _ciclos(s)
    s.press(pb["id"]); _ciclos(s, 4)
    assert s.dev_etapa[exp["id"]] == (True, False, False, False) and s.last.energized[lamp["id"]]
    assert s.dev_etapa[logo["id"]] == (True, False, False, False)


def test_contactos_modulo_de_ampliacion_necesita_alimentacion_y_cpu():
    from sim import Simulator
    for kw in (dict(con_cpu=False), dict(alimentar_modulo=False), dict(alimentar_cpu=False)):
        d, logo, exp, pb, lamp = _con_ampliacion(**kw)
        s = Simulator(d); _ciclos(s); s.press(pb["id"]); _ciclos(s, 4)
        assert s.dev_etapa[exp["id"]] == (False,) * 4 and not s.last.energized[lamp["id"]], kw


def test_contactos_modulo_de_ampliacion_dibujo():
    from sim import Simulator
    from symbols.sym_logo import _modulo_ampliacion  # noqa: F401
    d, logo, exp, pb, lamp = _con_ampliacion()
    s = Simulator(d); _ciclos(s)
    for pulsado in (False, True):
        if pulsado:
            s.press(pb["id"]); _ciclos(s, 4)
        _dibuja(exp, s)                                          # no debe fallar, con o sin entradas activas


def ejecutar(solo=None):
    for nombre, f in sorted(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
