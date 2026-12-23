"""Pruebas de la hoja de diagrama de contactos: tipo de hoja, barra, paneles, pantalla, asignación y bits de memoria.
Ejecutar: python tests/test_contactos.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso
from model import SHEET_KINDS, TEMPLATE_KINDS, Document
from _circuitos import _Boton, _Lienzo, _app, _ciclos, _con_temporizador, _dibuja, _ejemplo, _seg, _textos, Escalera


def test_contactos_tipo_de_hoja():
    assert SHEET_KINDS["contactos"] == ("Hoja de diagrama de contactos", "Diagrama de contactos")
    assert "contactos" not in TEMPLATE_KINDS, "no se rellena ni se actualiza como una plantilla"
    doc = Document()
    sh = doc.add_sheet(SHEET_KINDS["contactos"][1])
    sh.kind = "contactos"
    doc2 = Document(); doc2.loads(doc.dumps())
    assert [s.kind for s in doc2.sheets] == ["esquema", "contactos"], "el tipo se guarda y se carga"
    assert doc2.sheets[1].name == "Diagrama de contactos"


def test_contactos_barra_de_herramientas():
    with tk_falso():
        for kind, componente, escalera, funciones in (("esquema", True, False, False), ("contactos", False, True, False),
                                                      ("funciones", False, False, True), ("portada", True, False, False)):
            app = _app(kind)
            app.update_toolbar()
            b = app.tool_btns
            assert b["component"].habilitado is componente, kind
            assert b["ladder"].habilitado is escalera and b["funciones"].habilitado is funciones, kind
            assert b["ladder"].activo is False and b["funciones"].activo is False
            app.panel_tab = "ladder"; app.update_toolbar()
            assert b["ladder"].activo is escalera and b["funciones"].activo is funciones, "el botón de su lenguaje se marca con el panel abierto"
            assert b["delete"].habilitado and b["wire"].habilitado, "el resto sigue igual"


def test_contactos_panel_de_elementos_en_lugar_de_la_paleta():
    with tk_falso():
        app = _app("contactos")
        app.set_panel_tab("palette")
        assert app.panel_tab == "ladder", "pedir la paleta en esa hoja abre el panel del diagrama"
        app.panel_tab = "palette"; app._ajusta_hoja_programa()
        assert app.panel_tab == "ladder", "al entrar en la hoja la paleta pasa al panel del diagrama"
        app.set_panel_tab("ladder"); assert app.panel_tab == "ladder"
        assert app._tab_for_mode("X_P") == "ladder", "colocar un elemento acompaña al panel del diagrama"
        assert app.panel_key() == ("ladder", None, "contactos")
        app.mode = "MOTOR3"; app._ajusta_hoja_programa(); assert app.mode == "select", "se cancela la colocación"
        esquema = _app("esquema")
        esquema.set_panel_tab("ladder"); assert esquema.panel_tab == "palette", "fuera de esa hoja no se abre"
        esquema.set_panel_tab("palette"); assert esquema.panel_tab == "palette"
        assert esquema._tab_for_mode("X_P") == "palette"
        esquema.panel_tab = "ladder"; esquema._ajusta_hoja_programa()
        assert esquema.panel_tab == "palette", "al salir de la hoja de contactos vuelve la paleta"


def test_contactos_panel_al_cambiar_de_lenguaje():
    """De una hoja de contactos a una de funciones (y al revés) el panel vuelve a la lista de categorías y se cancela lo que se estaba colocando."""
    from model import Project
    with tk_falso():
        app = _app("contactos")
        app._ajusta_hoja_programa()
        app.palette_cat, app.mode = 2, "LD_TON"
        app.project = Project(); app.project.kind = "funciones"
        app._ajusta_hoja_programa()
        assert app.panel_tab == "ladder" and app.palette_cat is None and app.mode == "select"
        app.palette_cat = 1
        app._ajusta_hoja_programa()
        assert app.palette_cat == 1, "sin cambiar de lenguaje el panel se queda donde estaba"
        app.project.kind = "contactos"
        app._ajusta_hoja_programa()
        assert app.palette_cat is None
        app.project.kind = "esquema"
        app._ajusta_hoja_programa()
        assert app.panel_tab == "palette"


def test_contactos_elementos_del_diagrama():
    from model import LADDER_ELEMENTS, TYPES, Project
    assert LADDER_ELEMENTS == ["LD_P", "LD_NO", "LD_NC", "LD_COIL", "LD_QINV", "LD_TON", "LD_TOFF", "LD_TONOFF", "LD_TONR", "LD_PULSO", "LD_FLANCO", "LD_GENERADOR", "LD_ESCALERA", "LD_BIFUNCIONAL", "LD_CONTADOR", "LD_ANDF", "LD_NANDF", "LD_RS", "LD_RELE_IMP", "LD_ERRMATE", "LD_TEXTO", "LD_AI", "LD_UMBRAL", "LD_DIFUM", "LD_AMP", "LD_MATE", "LD_MUX", "LD_RAMPA", "LD_PWM", "LD_FILTRO", "LD_MAXMIN", "LD_MEDIO", "LD_COMP", "LD_VIGILA", "LD_AQ"], "alimentación, contactos, bobina y temporizadores"
    assert "LD_M" not in TYPES
    assert TYPES["LD_P"]["terms"] == TYPES["X_P"]["terms"] and TYPES["LD_P"]["phase"] == "+"
    p = Project()
    c = p.add_comp("LD_P", 0, 0)
    assert c["label"] == "" and "borne0" not in c, "la etiqueta y la borna inicial empiezan en blanco"
    assert p.add_comp("X_P", 0, 40)["label"] == "-X1", "las bornas del esquema no cambian"


def test_contactos_hoja_nueva_con_alimentacion():
    from model import GRID, PAPERS, Document, term_points
    for papel, fondo in (("A4", 1080), ("A3", 1660)):
        d = Document(); s = d.add_sheet("Contactos"); s.paper = papel; s.kind = "contactos"; s.titleblock = True
        b = s.alimentacion_contactos()
        assert PAPERS[papel]["cells"][1] * GRID - 180 == fondo
        assert b["type"] == "LD_P" and b["label"] == "" and (b["x"], b["y"]) == (80, 80), "alimentación pegada a la izquierda"
        assert [(c["x"], c["y"]) for c in s.comps] == [(80, 80)]
        (tx, ty), = term_points(b)
        assert len(s.wires) == 1
        w = s.wires[0]
        assert (w["x1"], w["y1"]) == (tx, ty) == (80, 100) and (w["x2"], w["y2"]) == (80, fondo), "línea hasta el cajetín"
        assert w["color"] == "#d32f2f" and w["width"] == 4, "línea roja gruesa"
        d = Document(); s = d.add_sheet("Contactos"); s.paper = papel; s.kind = "contactos"; s.titleblock = False
        s.alimentacion_contactos()
        assert s.wires[0]["y2"] == PAPERS[papel]["cells"][1] * GRID - 2 * GRID, "sin cajetín baja casi hasta el borde"


def test_contactos_logo_simulacion():
    from model import Project, term_points, term_names
    from sim import Simulator
    p = Project()
    logo = p.add_comp("LOGO8", 600, 640, label="-A1")
    pos = p.add_comp("X_L", 200, -20, label="-X1")           # terminal en (200, 0)
    neu = p.add_comp("X_N", 360, 40, label="-X2")             # terminal en (360, 60)
    lamp = p.add_comp("LAMP", 1000, 700, label="-H1")
    pt = dict(zip(term_names(logo), term_points(logo)))
    assert term_points(pos)[0] == (200, 0) and term_points(neu)[0] == (360, 60) and pt["L1"] == (300, 200)
    la, lb = term_points(lamp)

    def cable(*pts):
        for a, b in zip(pts, pts[1:]):
            p.add_wire(a[0], a[1], b[0], b[1])
    cable((200, 0), (200, 1250))                               # carril +
    cable((200, 200), pt["L1"])                                # alimentación del LOGO!: L1 al carril y N a la línea del neutro
    cable(pt["N"], (360, 60))
    cable((200, 150), (480, 150), pt["I2"])                    # I2 recibe el +
    cable((360, 60), (1000, 60), la)                           # el neutro llega a la lámpara
    cable(pt["Q1.1"], (300, 1250), (200, 1250))                # Q1: del carril a la lámpara
    cable(pt["Q1.2"], (360, 1250), (1000, 1250), lb)
    s = Simulator(p); s._settle()
    assert s.last.energized[logo["id"]], "L1 y N alimentan el LOGO!"
    assert tuple(s.last.dev_in[logo["id"]]) == (False, True, False, False, False, False, False, False), "solo I2 tiene tensión"
    assert not s.last.energized[lamp["id"]], "con Q1 abierta la lámpara no luce"
    s.dev_state[logo["id"]]["q"][0] = True
    s._settle()
    assert s.last.energized[lamp["id"]], "Q1 cerrada une Q1.1 con Q1.2 y la lámpara luce"
    assert s.dev_etapa[logo["id"]] == (True, False, False, False)
    s.dev_state[logo["id"]]["q"][1] = True                     # Q2 cerrada no afecta (no está cableada)
    s._settle()
    assert s.last.energized[lamp["id"]]
    s.dev_state[logo["id"]]["q"][0] = False
    s._settle()
    assert not s.last.energized[lamp["id"]], "al abrir Q1 se apaga"


def test_contactos_logo_sin_alimentacion():
    from model import Project
    from sim import Simulator
    p = Project()
    logo = p.add_comp("LOGO8", 600, 700, label="-A1")
    s = Simulator(p); s._settle()
    s.dev_state[logo["id"]] = dict(q=[True] * 4, i=[False] * 8)
    s._settle()
    assert s.dev_etapa[logo["id"]] == (False,) * 4, "sin alimentación todas las salidas están abiertas"


def test_contactos_elementos_del_programa():
    from model import LOGO_ENTRADAS, LOGO_SALIDAS, LOGO_TECLAS, TYPES, Project, term_points, uses_dash
    es = LOGO_ENTRADAS + LOGO_TECLAS + LOGO_SALIDAS
    assert LOGO_TECLAS == ["C1↑", "C2↓", "C3→", "C4←"]
    assert TYPES["LD_NO"]["ladder"] == es and TYPES["LD_NC"]["ladder"] == es, "contactos: entradas, teclas y salidas"
    assert TYPES["LD_COIL"]["ladder"] == LOGO_SALIDAS + [f"M{n}" for n in range(1, 65)], "bobina: salidas y 64 bits de memoria"
    assert len(TYPES["LD_COIL"]["terms"]) == 1 and len(TYPES["LD_NO"]["terms"]) == 2, "la bobina solo tiene un terminal"
    assert not any(uses_dash(k) for k in ("LD_NO", "LD_NC", "LD_COIL")), "sin «-» delante"
    assert TYPES["LOGO8"]["default_label"] == "PLC1"
    p = Project()
    assert p.add_comp("LOGO8", 0, 0)["label"] == "-PLC1", "el LOGO! se llama -PLC1 por defecto"
    assert p.add_comp("LOGO8", 0, 1200)["label"] == "-PLC2"
    c = p.add_comp("LD_NO", 0, 0)
    assert c["label"] == "" and term_points(c) == [(-40, 0), (40, 0)]


def test_contactos_dibujo_de_los_elementos():
    from model import Project
    with tk_falso():
        p = Project()
        for tipo, lineas in (("LD_NO", 4), ("LD_NC", 5), ("LD_COIL", 3)):
            c = p.add_comp(tipo, 0, 0)
            assert _textos(c) == [], "sin asignar no hay texto"
            c["label"] = "I1" if tipo != "LD_COIL" else "Q5"
            assert _textos(c) == [c["label"]], "el nombre va encima, una sola vez"
            from symbols import draw_component

            class Cv:
                def __init__(s): s.n = []
                def __getattr__(s, name): return lambda *a, **k: s.n.append(name)
            cv = Cv()
            draw_component(cv, c, w2s=lambda x, y: (x, y), scale=1.0, base="black", sel_color="blue", sim=None, pot_color=lambda v: "black")
            assert cv.n.count("create_line") == lineas, (tipo, cv.n.count("create_line"))


def test_contactos_programa_del_ejemplo():
    d, s, comp = _ejemplo()
    logo, boton, piloto = comp("LOGO8"), comp("PB_NO"), comp("LAMP")
    assert s.last.energized[logo["id"]], "el LOGO! está alimentado"
    assert tuple(s.last.dev_in[logo["id"]]) == (False,) * 8 and s.dev_etapa[logo["id"]] == (False,) * 4
    assert not s.last.energized[piloto["id"]]
    s.press(boton["id"]); _ciclos(s)
    assert s.last.dev_in[logo["id"]][0], "al cerrar el pulsador I1 pasa a on"
    assert s.dev_etapa[logo["id"]] == (True, False, False, False), "la bobina Q1 activa la salida Q1"
    assert s.last.energized[piloto["id"]], "el contacto de salida Q1 se cierra y el piloto se enciende"
    s.release(boton["id"]); _ciclos(s)
    assert s.dev_etapa[logo["id"]] == (False,) * 4 and not s.last.energized[piloto["id"]], "al soltar se apaga"


def test_contactos_tension_en_el_programa():
    d, s, comp = _ejemplo()
    boton = comp("PB_NO")
    hoja = d.sheets[1]
    contacto = next(c for c in hoja.comps if c["type"] == "LD_NO")
    from model import term_points
    der = term_points(contacto)[1]
    assert s.potential((80, 100), 1) == "+", "el carril tiene tensión con el LOGO! alimentado"
    assert s.potential(der, 1) is None, "tras el contacto abierto no hay tensión"
    s.press(boton["id"]); _ciclos(s)
    assert s.potential(der, 1) == "+", "con el contacto cerrado pasa la tensión"


def test_contactos_programa_sin_alimentacion():
    d, s, comp = _ejemplo()
    s.press(comp("PB_NO")["id"]); _ciclos(s)
    assert s.dev_etapa[comp("LOGO8")["id"]][0]
    for h in d.sheets[:1]:                                # se quita el cable de L1
        h.wires = [w for w in h.wires if (w["x1"], w["y1"], w["x2"], w["y2"]) != (560, 80, 560, 140)]
    from sim import Simulator
    s2 = Simulator(d); _ciclos(s2)
    assert not s2.last.energized[comp("LOGO8")["id"]]
    assert s2.dev_etapa[comp("LOGO8")["id"]] == (False,) * 4 and s2.potential((80, 160), 1) is None, "sin alimentación no hay programa"


def test_contactos_autoretencion_y_nc():
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    ret = hoja.add_comp("LD_NO", 160, 320, label="Q1")          # contacto de la propia salida, en paralelo con I1
    hoja.add_wire(120, 320, 80, 320)
    hoja.add_wire(200, 320, 200, 240)
    from sim import Simulator
    s = Simulator(d); _ciclos(s)
    logo, boton = comp("LOGO8"), comp("PB_NO")
    s.press(boton["id"]); _ciclos(s)
    s.release(boton["id"]); _ciclos(s)
    assert s.dev_etapa[logo["id"]][0], "la salida se mantiene sola"
    hoja.comps.remove(ret)
    hoja.wires = [w for w in hoja.wires if (w["x1"], w["y1"], w["x2"], w["y2"]) not in ((120, 320, 80, 320), (200, 320, 200, 240))]
    nc = hoja.add_comp("LD_NC", 160, 320, label="I1")
    hoja.add_wire(120, 320, 80, 320)
    bob2 = hoja.add_comp("LD_COIL", 320, 320, label="Q2")
    hoja.add_wire(200, 320, 280, 320)
    s = Simulator(d); _ciclos(s)
    assert s.dev_etapa[logo["id"]][1], "NC con I1 inactiva: conduce y activa Q2"
    s.press(boton["id"]); _ciclos(s)
    assert not s.dev_etapa[logo["id"]][1] and s.dev_etapa[logo["id"]][0], "con I1 activa el NC abre"


def test_contactos_pantalla_del_logo():
    from consts import RED
    d, s, comp = _ejemplo()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    cuadros = lambda: [k["fill"] for nm, a, k in _dibuja(logo, s) if nm == "create_polygon" and len(a) == 8 and k.get("fill") in ("black", "#ffffff") and abs(a[2] - a[0]) < 30]
    assert len(cuadros()) == 12, "ocho cuadraditos de entradas y cuatro de salidas"
    assert cuadros().count("black") == 0
    s.press(boton["id"]); _ciclos(s)
    assert cuadros().count("black") == 2, "I1 y Q1 activas"
    assert cuadros()[0] == "black" and cuadros()[8] == "black"
    textos = [k["text"] for nm, a, k in _dibuja(logo, s) if nm == "create_text"]
    assert all(f"I{k}" in textos for k in range(1, 9)) and all(f"Q{k}" in textos for k in range(1, 5)), "todas las letras en la pantalla"
    assert textos.count("Q1") == 2
    assert not [1 for nm, a, k in _dibuja(logo, s) if nm == "create_oval" and k.get("fill") == RED], "sin punto rojo en las salidas"
    assert not [1 for nm, a, k in _dibuja(logo, None) if nm == "create_polygon" and len(a) == 8 and k.get("fill") in ("black",) and abs(a[2] - a[0]) < 30], "sin simular no hay cuadraditos"


def test_contactos_pantalla_sin_alimentacion():
    d, s, comp = _ejemplo()
    d.sheets[0].wires = [w for w in d.sheets[0].wires if (w["x1"], w["y1"], w["x2"], w["y2"]) != (560, 80, 560, 140)]
    from sim import Simulator
    s2 = Simulator(d); _ciclos(s2)
    pequenos = [1 for nm, a, k in _dibuja(comp("LOGO8"), s2) if nm == "create_polygon" and len(a) == 8 and k.get("fill") in ("black", "#ffffff") and abs(a[2] - a[0]) < 30]
    assert not pequenos, "apagado, la pantalla está en blanco"


def test_contactos_colores_en_simulacion():
    from consts import RED
    d, s, comp = _ejemplo()
    boton = comp("PB_NO")
    no, bobina = comp("LD_NO"), comp("LD_COIL")
    nc = d.sheets[1].add_comp("LD_NC", 160, 400, label="I1")
    from sim import Simulator
    s = Simulator(d); _ciclos(s)
    rojas = lambda c: [1 for nm, a, k in _dibuja(c, s) if nm == "create_line" and k.get("fill") == RED]
    # (las patillas con tensión también se ven en rojo: el NA abierto solo tiene la izquierda, pegada al carril)
    assert len(rojas(no)) == 1 and not rojas(bobina), "NA abierto y bobina sin tensión: sin rojo propio"
    assert len(rojas(nc)) == 3, "NC en reposo: cerrado, en rojo"
    s.press(boton["id"]); _ciclos(s)
    assert len(rojas(no)) == 4, "NA activo: barras en rojo y tensión en las dos patillas"
    assert len(rojas(bobina)) == 3, "bobina con tensión: paréntesis en rojo y su patilla"
    assert not rojas(nc), "NC accionado: corta y deja de estar en rojo"
    s.release(boton["id"]); _ciclos(s)
    assert len(rojas(no)) == 1 and not rojas(bobina) and len(rojas(nc)) == 3


def test_contactos_ventana_de_asignacion():
    import sys, types
    from model import TYPES
    from mouse import MouseMixin
    pedidas = []
    falso = types.ModuleType("dialogs")
    nombres_pasados, textos_pasados = [], []
    falso.ask_choice = lambda parent, titulo, texto, opciones, nombres=None: (pedidas.append(list(opciones)), nombres_pasados.append(nombres), textos_pasados.append(texto)) and ("Q3" if "Q3" in opciones else "I3" if "I3" in opciones else None)
    previo = sys.modules.get("dialogs")
    sys.modules["dialogs"] = falso
    try:
        m = MouseMixin()
        from model import Document
        m.doc = Document()
        m.doc.sheets[0].add_comp("LOGO8", 0, 0).update(io={"I1": "Seta"})
        for tipo, esperadas, elegida in (("LD_NO", 13, "I3"), ("LD_NC", 13, "I3"), ("LD_COIL", 67, "Q3")):   # sin bobinas, los contactos no ven las salidas
            c = dict(type=tipo, label="", id=1)
            m._pedir_asignacion(c)
            assert c["label"] == elegida and len(pedidas[-1]) == esperadas, tipo
            assert textos_pasados[-1] is None, "sin mensaje sobre el listado"
            assert nombres_pasados[-1] == {"I1": "Seta", "C1↑": "(Tecla)", "C2↓": "(Tecla)", "C3→": "(Tecla)", "C4←": "(Tecla)",
                                         "M8": "(Arranque)", "M25": "(Retroiluminación blanco)", "M28": "(Retroiluminación ámbar)", "M29": "(Retroiluminación rojo)"}, "el listado muestra los nombres puestos a las entradas y salidas"
        c = dict(type="LD_NO", label="", id=2)
        falso.ask_choice = lambda *a, **k: None
        m._pedir_asignacion(c)
        assert c["label"] == "", "si se cancela, queda sin asignar"
        n = len(pedidas)
        m._pedir_asignacion(dict(type="LD_P", label="", id=3)); m._pedir_asignacion(dict(type="PB_NO", label="-S1", id=4))
        assert len(pedidas) == n, "solo los contactos y bobinas preguntan"
    finally:
        if previo is not None:
            sys.modules["dialogs"] = previo
        else:
            del sys.modules["dialogs"]


def test_contactos_nombres_de_entradas_y_salidas():
    from model import Document
    d = Document()
    hoja = d.sheets[0]
    logo = hoja.add_comp("LOGO8", 0, 0)
    contacto = hoja.add_comp("LD_NO", 0, 100, label="I1")
    otro = hoja.add_comp("LD_NC", 0, 200, label="I2")
    bobina = hoja.add_comp("LD_COIL", 0, 300, label="Q1")
    d.sync_io_names()
    assert not any("nom" in c for c in (contacto, otro, bobina)), "sin nombres no hay segunda línea"
    logo["io"] = {"I1": "Seta_Emergencia", "Q1": "Piloto_Marcha"}
    d.sync_io_names()
    assert contacto["nom"] == "Seta_Emergencia" and bobina["nom"] == "Piloto_Marcha" and "nom" not in otro
    logo["io"] = {"I2": "Paro"}
    d.sync_io_names()
    assert "nom" not in contacto and otro["nom"] == "Paro" and "nom" not in bobina, "se actualizan al cambiar los nombres"
    d2 = Document(); d2.loads(d.dumps())
    assert next(c for c in d2.sheets[0].comps if c["type"] == "LOGO8")["io"] == {"I2": "Paro"}, "los nombres se guardan con el proyecto"
    copia = d.sheets[0].paste(dict(kind="comp", data=logo), 40, 40)
    assert d.sheets[0].comp_by_id(copia[1])["io"] == {"I2": "Paro"}, "y se copian al pegar"


def test_contactos_nombre_en_el_simbolo():
    from model import Project
    with tk_falso():
        p = Project()
        c = p.add_comp("LD_NO", 0, 0, label="I1")
        sin = [(a[1], k["text"]) for nm, a, k in _dibuja(c, None) if nm == "create_text"]
        assert sin == [(-34, "I1")] or [t for _, t in sin] == ["I1"]
        c["nom"] = "Seta_Emergencia"
        textos = [(a[1], k["text"]) for nm, a, k in _dibuja(c, None) if nm == "create_text"]
        assert [t for _, t in textos] == ["I1", "Seta_Emergencia"], "primero I1 y debajo el nombre"
        assert textos[0][0] < textos[1][0] < 0, "los dos encima del símbolo, I1 la primera"


def test_contactos_teclas_del_logo():
    """Los contactos asignados a C1↑... se cierran mientras la tecla está pulsada (y solo con el LOGO! alimentado)."""
    from sim import Simulator
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    E = Escalera(hoja)
    no = E.fila(400, "C3→"); E.bloque("LD_COIL", 400, label="Q3")
    nc = E.fila(560, "C1↑", "LD_NC"); E.bloque("LD_COIL", 560, label="Q4")
    s = Simulator(d); _ciclos(s)
    logo = comp("LOGO8")
    assert s.dev_etapa[logo["id"]] == (False, False, False, True), "NC sin pulsar: Q4"
    s.logo_teclas.add("C3→"); _ciclos(s, 3)
    assert s.dev_etapa[logo["id"]][2] is True, "con la tecla pulsada el contacto NA cierra Q3"
    s.logo_teclas.add("C1↑"); _ciclos(s, 3)
    assert s.dev_etapa[logo["id"]][3] is False, "y el NC se abre con la suya"
    s.logo_teclas.clear(); _ciclos(s, 3)
    assert s.dev_etapa[logo["id"]] == (False, False, False, True)
    assert d.nombres_io()["C2↓"] == "(Tecla)"


def test_contactos_ventana_frontal_del_logo():
    """La ventana se importa y está registrada para el doble clic; las teclas están donde las dibuja."""
    from dispositivos import REGISTRO
    assert REGISTRO["LOGO8"].ventana == "devices.logo_win:LogoWindow"
    with tk_falso():
        from devices import logo_win
        assert set(logo_win.TECLAS) == {"C1↑", "C2↓", "C3→", "C4←"}
        win = logo_win.LogoWindow.__new__(logo_win.LogoWindow)
        for nombre, ((x0, y0, x1, y1), _) in logo_win.TECLAS.items():
            assert win._tecla_en((x0 + x1) / 2 * logo_win.K, (y0 + y1) / 2 * logo_win.K) == nombre
        assert win._tecla_en(5, 5) is None, "ESC, OK y el resto del frontal no son teclas"


def test_contactos_categorias_del_panel():
    from model import LADDER_CATEGORIES
    assert [n for n, _, _ in LADDER_CATEGORIES] == ["Contactos y bobinas", "Temporizadores", "Contadores", "Otros", "Analógicos"]
    assert LADDER_CATEGORIES[3][2] == ["LD_ANDF", "LD_NANDF", "LD_RS", "LD_RELE_IMP", "LD_ERRMATE", "LD_TEXTO"]
    assert LADDER_CATEGORIES[2][2] == ["LD_CONTADOR"]
    assert LADDER_CATEGORIES[1][2] == ["LD_TON", "LD_TOFF", "LD_TONOFF", "LD_TONR", "LD_PULSO", "LD_FLANCO", "LD_GENERADOR", "LD_ESCALERA", "LD_BIFUNCIONAL"]


def test_contactos_color_de_la_caja_segun_el_tipo():
    from consts import RED
    from model import LAMP_OFF
    for tipo, d_on, d_off in (("LD_TOFF", 2.0, None), ("LD_TONOFF", 1.0, 2.0)):
        d, s, logo, boton, tem = _con_temporizador(tipo, d_on, d_off)
        caja = lambda: next(k["fill"] for nm, a, k in _dibuja(tem, s) if nm == "create_polygon")
        contorno = lambda: next(k.get("outline") for nm, a, k in _dibuja(tem, s) if nm == "create_polygon")
        assert caja() == "#ffffff", tipo
        s.press(boton["id"]); _seg(s, 0.5)
        if tipo == "LD_TOFF":
            assert caja() == LAMP_OFF, "a la desconexión: con la entrada la salida está activa y sin contar"
        else:
            assert caja() == "#ffffff" and contorno() == RED, "a la conexión-desconexión: contando el retardo de conexión, líneas rojas"
            _seg(s, 1.0)
            assert caja() == LAMP_OFF and contorno() == RED, "terminado, gris y líneas rojas"
        s.release(boton["id"]); _seg(s, 0.5)
        assert caja() == "#ffffff" and contorno() == RED, "contando el retardo de desconexión: relleno blanco y líneas rojas"
        _seg(s, 2.5)
        assert caja() == "#ffffff", "terminado todo, vuelve a blanco"


def test_contactos_bits_de_memoria_asignacion():
    from model import Document
    d = Document()
    hoja = d.sheets[0]
    c1, c2 = hoja.add_comp("LD_COIL", 0, 0), hoja.add_comp("LD_COIL", 0, 100)
    nc = hoja.add_comp("LD_NO", 0, 200)
    assert len(d.opciones_programa("LD_COIL", c1)) == 67 and d.opciones_programa("LD_COIL", c1)[-1] == "M64" and "M8" not in d.opciones_programa("LD_COIL", c1)
    assert [o for o in d.opciones_programa("LD_NO", nc) if o.startswith("M")] == ["M8"], "sin bobina asignada, no hay bits de memoria para los contactos"
    c1["label"] = "M3"
    assert "M3" in d.opciones_programa("LD_NO", nc) and "M3" in d.opciones_programa("LD_NC"), "con su bobina asignada, ya se pueden usar en contactos"
    assert "M4" not in d.opciones_programa("LD_NO", nc)
    assert "M3" not in d.opciones_programa("LD_COIL", c2), "una bobina por bit de memoria"
    assert "M3" in d.opciones_programa("LD_COIL", c1), "la propia bobina lo conserva"
    c1["label"] = "Q2"
    assert "Q2" not in d.opciones_programa("LD_COIL", c2) and "M3" in d.opciones_programa("LD_COIL", c2), "y una por salida"
    assert "M3" not in d.opciones_programa("LD_NO", nc), "sin bobina, el bit deja de ofrecerse"
    c1["label"] = "M3"
    copia = d.sheets[0].paste(dict(kind="comp", data=c1), 40, 40)
    assert hoja.comp_by_id(copia[1])["label"] == "", "al pegar una bobina asignada, la copia queda sin asignar"
    d.duplicate_sheet(0)
    assert [c["label"] for c in d.sheets[1].comps if c["type"] == "LD_COIL"] == [""] * 3, "al duplicar la hoja, sus bobinas quedan sin asignar"
    assert not any("arca" in o for o in d.opciones_programa("LD_NO", nc)), "la palabra no aparece"


def test_contactos_plantilla_sin_cuadricula():
    from model import Document
    d = Document()
    s = d.add_sheet("Contactos"); s.kind = "contactos"; s.grid = False
    esq = d.add_sheet("Otra")
    assert esq.grid is None, "las hojas normales siguen la opción del programa"
    d2 = Document(); d2.loads(d.dumps())
    assert [h.grid for h in d2.sheets] == [None, False, None], "se guarda con el proyecto"
    d2.duplicate_sheet(1)
    assert d2.sheets[2].grid is False, "y se conserva al duplicar"
    assert "grid" not in d.sheets[0].to_dict() and d.sheets[1].to_dict()["grid"] is False


def test_contactos_aviso_de_bloques_repetidos():
    d = _con_temporizador("LD_TON", 1.0)[0]
    assert d.bloques_repetidos() == []
    hoja = d.sheets[1]
    tem = next(c for c in hoja.comps if c["type"] == "LD_TON")
    otro = hoja.add_comp("LD_CONTADOR", 600, 420)
    otro["label"] = tem["label"]
    assert d.bloques_repetidos() == [tem["label"]]
    otro["label"] = "C001"
    assert d.bloques_repetidos() == []


def test_contactos_marca_de_arranque_m8():
    from sim import Simulator
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    Escalera(hoja).linea(800, "M8", "LD_COIL", label="Q4")
    logo = comp("LOGO8")
    s = Simulator(d)
    seq = []
    for _ in range(10):
        s.step(0.1)
        seq.append(bool(s.dev_etapa[logo["id"]][3]))
    assert sum(seq) == 1, f"M8 vale 1 solo en el primer ciclo: {seq}"
    assert s.dev_state[logo["id"]]["arrancado"]


def test_contactos_retroiluminacion_de_la_pantalla():
    from catalogo import LOGO_FONDO
    assert LOGO_FONDO == {"M25": "blanco", "M28": "ámbar", "M29": "rojo"}
    from model import Document
    d = Document()
    c = d.sheets[0].add_comp("LD_COIL", 0, 0)
    assert all(m in d.opciones_programa("LD_COIL", c) for m in LOGO_FONDO), "se pueden asignar a bobinas"


def test_contactos_no_simula_con_etiquetas_repetidas():
    from simctl import SimMixin
    class App(SimMixin):
        sim = None
        def commit_bundle(self): pass
        def _aviso_repetidos(self, r): self.avisos = r
    d = _con_temporizador("LD_TON", 1.0)[0]
    hoja = d.sheets[1]
    tem = next(c for c in hoja.comps if c["type"] == "LD_TON")
    hoja.add_comp("LD_CONTADOR", 600, 420)["label"] = tem["label"]
    a = App(); a.doc = d
    a.sim_start()
    assert a.sim is None and a.avisos == [tem["label"]], "no se inicia la simulación"


def test_contactos_icono_en_la_barra():
    with tk_falso():
        import icons
        llamadas = []

        class Lienzo:
            def __getattr__(self, nombre):
                return lambda *a, **k: llamadas.append((nombre, a, k))

        icons.ICONS["ladder"](Lienzo())
        nombres = [n for n, a, k in llamadas]
        assert nombres.count("create_line") == 4 and nombres.count("create_arc") == 2, "dos barras, dos hilos y los dos arcos de la bobina"


def ejecutar(solo=None):
    for nombre, f in sorted(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")


def test_contactos_cuadrados_blancos_siguen_el_color_de_la_casilla():
    """Los cuadrados blancos de los símbolos llevan la etiqueta «blanco»: la paleta los pinta del color de la casilla (al pasar el ratón)."""
    from consts import WHITE
    from symbols import draw_component
    from model import Project
    p = Project()
    for tipo in ("LD_TON", "LD_MATE", "LD_ERRMATE", "LD_COIL"):
        c = p.add_comp(tipo, 0, 0)

        class Cv:
            def __init__(s): s.poligonos = []
            def create_polygon(s, *a, **k): s.poligonos.append(k)
            def __getattr__(s, name): return lambda *a, **k: None
        cv = Cv()
        draw_component(cv, c, w2s=lambda x, y: (x, y), scale=1.0, base="black", sel_color="blue", sim=None, pot_color=lambda v: "black")
        for k in cv.poligonos:
            assert (k.get("fill") == WHITE) == ("blanco" in k.get("tags", ())), (tipo, k)
