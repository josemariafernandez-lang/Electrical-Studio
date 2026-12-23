"""Pruebas de las hojas: tipos, copia, numeración e índice del proyecto, referencias cruzadas y proyectos de formato antiguo.
Ejecutar: python tests/test_hojas.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso
from model import TYPES, Document, Project
from sim import Simulator
from _sim_comun import _motor_dos_hojas, comp, marcha_paro


def test_duplicar_mover_renombrar_hojas():
    d = _motor_dos_hojas()
    n = len(d.sheets[0].comps)
    ids = {c["id"] for s in d.sheets for c in s.comps}
    new = d.duplicate_sheet(0)
    assert d.sheets[1] is new and len(new.comps) == n
    assert not ({c["id"] for c in new.comps} & ids), "la copia debe tener ids nuevos"
    assert new.name == "Potencia (copia)"
    assert d.rename_sheet(1, "Mando") == "Mando 2", "los nombres no se repiten"
    assert d.move_sheet(1, 1) == 2
    assert d.move_sheet(2, 1) == 2
    assert not Document().remove_sheet(0), "debe quedar siempre una hoja"
    assert d.remove_sheet(0) and len(d.sheets) == 2


def test_potencial_por_hoja():
    d = _motor_dos_hojas()
    sim = Simulator(d)
    # el mismo punto (240, 60) es L en la hoja Mando y L3 en la hoja Potencia
    assert sim.potential((240, 60), 1) == "L"
    assert sim.potential((240, 60), 0) == "L3"
    assert sim.potential((100, 500), 0) is None     # un punto sin nada


def test_formato_antiguo_una_hoja():
    """Un archivo de la versión anterior (sin hojas) se abre como una sola hoja."""
    p = marcha_paro()
    legacy = dict(version=2, next_id=p.next_id, comps=p.comps, wires=p.wires)
    d = Document()
    d.from_dict(legacy)
    assert len(d.sheets) == 1 and d.sheets[0].name == "Hoja 1"
    assert len(d.sheets[0].comps) == len(p.comps)
    sim = Simulator(d)
    sim.press(comp(d.sheets[0], "PB_NO", "S1")["id"])
    assert sim.outputs["-K1"]


def test_tipos_de_hoja():
    import plantilla
    d = Document()
    d.info["author"] = "Ana"
    por = d.add_sheet("Portada")
    ind = d.add_sheet("Índice")
    lst = d.add_sheet("Lista de elementos")
    for sh, kind in ((por, "portada"), (ind, "indice"), (lst, "lista")):
        plantilla.fill_sheet(d, d.sheets.index(sh), kind)
    assert [s.kind for s in d.sheets] == ["esquema", "portada", "indice", "lista"]
    assert por.shapes and ind.shapes and lst.shapes
    d2 = Document()
    d2.loads(d.dumps())
    assert [s.kind for s in d2.sheets] == ["esquema", "portada", "indice", "lista"], "el tipo se guarda"
    d2.duplicate_sheet(3)
    assert d2.sheets[4].kind == "esquema", "la copia de una lista es una hoja normal"
    ind.comps.append(dict(id=d.alloc_id(), type="LAMP", x=0, y=0, rot=0, flip=0, label="-H1"))
    plantilla.fill_sheet(d, 2, "indice")
    assert not ind.comps, "actualizar sobrescribe"


def test_conexiones_entre_hojas():
    from model import Document
    d = Document()
    a = d.sheets[0]
    b = d.add_sheet("Potencia")
    a.name = "Mando"
    def cable(pr, p, q):
        pr.add_wire(p[0], p[1], q[0], q[1])
    src = a.add_comp("X_L", 0, 0)
    sal = a.add_comp("CONN_OUT", 200, 0, label="K_LINEA")
    sal["hoja"] = "Potencia"
    ent = b.add_comp("CONN_IN", 200, 0, label="K_LINEA")
    ent["hoja"] = "Mando"
    lamp = b.add_comp("LAMP", 400, 0)
    n = b.add_comp("X_N", 400, 100)
    from model import term_points
    cable(a, term_points(src)[0], term_points(sal)[0])
    cable(b, term_points(ent)[0], term_points(lamp)[0])
    cable(b, term_points(lamp)[1], term_points(n)[0])
    sim = Simulator(d)
    sim.evaluate() if hasattr(sim, "evaluate") else None
    assert sim.last.energized.get(lamp["id"]), "la señal pasa de una hoja a otra"
    ent["hoja"] = "Otra"
    assert not Simulator(d).last.energized.get(lamp["id"]), "si la hoja no coincide no pasa"
    ent["hoja"] = "Mando"; ent["label"] = "OTRO"
    assert not Simulator(d).last.energized.get(lamp["id"]), "si el nombre no coincide no pasa"
    assert all(x % 20 == 0 and y % 20 == 0 for k in ("CONN_OUT", "CONN_IN") for x, y in TYPES[k]["terms"])


def test_referencias_entre_hojas_de_un_componente():
    d = _motor_dos_hojas()
    pot, man = d.sheets
    k1 = comp(pot, "CONT_P3", "K1")
    refs = d.cross_refs(k1)
    assert {(si, c["type"]) for si, c in refs} == {(1, "COIL"), (1, "CONT_NO")}
    assert d.cross_refs(comp(pot, "MOT_JA", "M1")) == [], "el motor no se enlaza"


def test_referencias_cruzadas():
    """Bajo las bobinas de las hojas con «Habilitar referencias cruzadas» se guardan sus contactos y dónde están (hoja.columna+fila)."""
    import referencias
    from model import GRID, PAPERS
    from cajetin import BAND
    d = Document()
    h1 = d.sheets[0]
    h2 = d.add_sheet("Hoja 2")
    for h in (h1, h2):
        h.titleblock = True
    bob = h1.add_comp("COIL", 200, 200, label="K1")
    ton = h1.add_comp("TON", 600, 200, label="T1")
    h1.add_comp("CONT_NO", 300, 400, label="K1")
    conmutado = h2.add_comp("CONT_CO", 100, 100, label="K1")
    h2.add_comp("TC_ON_NC", 100, 300, label="T1")
    h2.add_comp("PB_NO", 100, 500, label="K1")                  # un pulsador no es un contacto de la bobina
    assert all(h.referencias for h in d.sheets[:1]), "las hojas de esquema nuevas las llevan habilitadas"
    for hoja in d.sheets:
        hoja.referencias = False
    assert referencias.calcula(d) == 0 and "xref" not in bob, "sin la casilla no hay referencias"
    h1.referencias = True
    assert referencias.calcula(d) == 2
    cols, filas = PAPERS[h1.paper]["refs"]
    ancho, alto = (n * GRID for n in PAPERS[h1.paper]["cells"])

    def zona(x, y):
        return f"{chr(65 + int((x - BAND) // ((ancho - 2 * BAND) / cols)))}{int((y - BAND) // ((alto - 2 * BAND) / filas)) + 1}"
    assert bob["xref"] == [["NA", "1." + zona(300, 400), "13-14"], ["CO", "2." + zona(100, 100), "11-12-14"]], "NA en la hoja 1 y el conmutado (una sola fila) en la 2, con los números de sus terminales"
    assert ton["xref"] == [["NC", "2." + zona(100, 300), "55-56"]]
    h1.referencias = False
    referencias.calcula(d)
    assert "xref" not in bob and "xref" not in ton
    h1.referencias = True
    q = Document(); q.loads(d.dumps()); assert q.sheets[0].referencias and not q.sheets[1].referencias, "se guarda por hoja"
    h1.titleblock = False
    referencias.calcula(d)
    assert bob["xref"][0][1] == "1", "sin marco solo se indica la hoja"


def test_referencias_cruzadas_muestran_los_bornes_y_el_conmutado_lleva_su_barra():
    import export, symbols, referencias
    d = Document()
    h = d.sheets[0]
    bob = h.add_comp("COIL", 100, 100, label="KM1")
    for tipo, x in (("CONT_P3", 200), ("CONT_NO", 300), ("CONT_NC", 400), ("CONT_CO", 500)):
        h.add_comp(tipo, x, 300, label="KM1")
    h.referencias = True
    referencias.calcula(d)
    assert {x[0]: x[2] for x in bob["xref"]} == {"NAP": "", "NA": "13-14", "NC": "11-12", "CO": "11-12-14"}, "los de potencia no llevan números"
    R = export.Recorder()
    symbols.draw_component(R, bob, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
    textos = sorted(i["text"] for i in R.items if i["k"] == "text" and "-" in i["text"] and i["text"][0].isdigit())
    assert textos == ["11-12", "11-12-14", "13-14"]
    rayas = [i["pts"] for i in R.items if i["k"] == "line" and len(i["pts"]) == 4]
    inclinadas = [r for r in rayas if r[1] != r[3] and r[2] > r[0]]
    assert any(abs(r[3] - r[1]) < abs(r[2] - r[0]) * 0.6 for r in inclinadas), "el conmutado lleva una cuchilla poco inclinada"
    assert not [i for i in R.items if i["k"] == "line" and i["w"] > 2.5], "y ninguna barra gruesa"
    bob["xref"] = [["NA", "1.C2"]]                                             # un proyecto antiguo no guardaba los bornes
    R = export.Recorder()
    symbols.draw_component(R, bob, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
    assert R.items


def test_referencias_cruzadas_de_los_controladores_van_ajustadas_a_la_derecha_del_simbolo():
    import export, symbols
    from symbols.symcore import XREF_DERECHA

    def barra(tipo, **extra):
        c = Project().add_comp(tipo, 1000, 500, label="-K1", **extra)
        c["xref"] = [["NA", "1.E2", "14-15-13"], ["NC", "1.D2", "11-12"]]
        R = export.Recorder()
        symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
        verticales = [i["pts"][0] for i in R.items if i["k"] == "line" and len(i["pts"]) == 4 and i["pts"][0] == i["pts"][2] and abs(i["pts"][3] - i["pts"][1]) == 60]
        return verticales, [i for i in R.items if i["k"] == "text" and i["text"].startswith("1.")]
    from symbols.symcore import XREF_CENTRO
    assert all(t in TYPES for t in (*XREF_DERECHA, *XREF_CENTRO)) and not set(XREF_DERECHA) & set(XREF_CENTRO)
    for tipo, derecha in XREF_DERECHA.items():
        v, textos = barra(tipo)
        assert v == [1000 + derecha - 16 - 7.5 * 4], tipo
    assert XREF_CENTRO == {"CT_MFS21S": 20, "RE7ML11BU": 40}, "el ABB (a la mitad de su cuerpo y una cuadrícula más a la derecha) y el RE7ML11BU (a la mitad: -120 a 200)"
    for tipo, medio in XREF_CENTRO.items():
        assert barra(tipo)[0] == [1000 + medio], tipo
    v, _ = barra("COIL")
    assert v == [1000], "las bobinas la llevan centrada"
    v, _ = barra("WCTRL", rot=1)
    assert v == [1000], "girado, vuelve a su sitio de siempre"


def test_referencias_cruzadas_se_seleccionan_mueven_y_borran_como_conjunto():
    import symbols
    with tk_falso():
        from actions import ActionsMixin
        from mouse import MouseMixin
    d = Document()
    h = d.sheets[0]
    bob = h.add_comp("COIL", 100, 100, label="KM1")
    h.add_comp("CONT_NO", 500, 300, label="KM1")
    import referencias
    referencias.calcula(d)
    assert bob["xref"] and "xref_off" not in bob

    class F(MouseMixin, ActionsMixin):
        project = h
        sim = None
        multi = []
        sel = None
        gdrag = sdrag = xdrag = pan_last = band = drag = shape_start = None
        mode = "select"
        scale = 1.0
        deshacer = 0
        def push_undo(self): self.deshacer += 1
        def redraw(self): pass
        def s2w(self, x, y): return x, y
        def snap(self, v): return round(v / 20) * 20
        def _flush_now(self): pass
        def commit_pending(self): pass
        def hit_handle(self, wx, wy): return None
        def current_items(self): return [self.sel] if self.sel and self.sel[0] != "xref" else []
    f = F()
    x0, y0, x1, y1 = symbols.xref_caja(bob)
    assert y0 > 100 + 40 and x0 < 100 < x1, "la tabla sale bajo la bobina"
    centro = ((x0 + x1) / 2, (y0 + y1) / 2)
    assert f.hit_xref(*centro) is bob and f.hit_xref(100, 100) is None
    e = type("E", (), dict(x=centro[0], y=centro[1], state=0))()
    f._clic_seleccionar(e, *centro, f.snap(centro[0]), f.snap(centro[1]))
    assert f.sel == ("xref", bob["id"]) and f.xdrag and f.drag is None, "se selecciona la tabla, no la bobina"
    # arrastrar: 2 cuadrículas a la derecha y 1 abajo
    e.x, e.y = centro[0] + 40, centro[1] + 20
    f.on_move(e)
    assert bob["xref_off"] == [40, 20] and f.deshacer == 1
    f.on_up(e)
    assert f.xdrag is None
    assert symbols.xref_origen(bob)[0] == 100 + 40 and symbols.xref_caja(bob)[1] == y0 + 20
    # si se mueve el símbolo, la tabla va con él (mismo desplazamiento respecto a él)
    bob["x"] += 60
    assert symbols.xref_origen(bob)[0] == 100 + 60 + 40
    bob["x"] -= 60
    # volver al sitio original quita el desplazamiento
    e2 = type("E", (), dict(x=centro[0] + 40, y=centro[1] + 20, state=0))()
    nuevo_centro = (centro[0] + 40, centro[1] + 20)
    f.sel = None
    f._clic_seleccionar(e2, *nuevo_centro, f.snap(nuevo_centro[0]), f.snap(nuevo_centro[1]))
    e2.x, e2.y = centro
    f.on_move(e2)
    assert "xref_off" not in bob
    f.on_up(e2)
    # borrar con Supr y recrear con Actualizar
    f.sel = ("xref", bob["id"])
    bob["xref_off"] = [20, 0]
    f.cmd_delete()
    assert "xref" not in bob and "xref_off" not in bob and f.sel is None
    referencias.calcula(d)
    assert bob["xref"] and "xref_off" not in bob, "Actualizar la recrea en su sitio"
    bob["xref_off"] = [60, 40]
    referencias.calcula(d)
    assert "xref_off" not in bob, "y la devuelve a su sitio de siempre"
    # se guarda con el proyecto y no sobrevive a copiar la hoja
    bob["xref_off"] = [20, 20]
    q = Document(); q.from_dict(__import__("json").loads(d.dumps()))
    assert q.sheets[0].comps[0]["xref_off"] == [20, 20]
    copia = d.duplicate_sheet(0)
    assert all("xref" not in c and "xref_off" not in c for c in copia.comps)
    h.referencias = False
    assert all("xref_off" not in c for c in d.to_dict()["sheets"][0]["comps"]), "sin referencias habilitadas no se guarda nada"


def test_las_hojas_de_esquema_nuevas_llevan_las_referencias_habilitadas_y_las_demas_no():
    d = Document()
    assert d.sheets[0].referencias and d.add_sheet("otra").referencias
    from model import SHEET_KINDS
    for kind in SHEET_KINDS:
        hoja = d.add_sheet(kind)
        hoja.kind = kind
        hoja.referencias = kind == "esquema"                      # lo que hace «Hoja nueva»
    assert [h.referencias for h in d.sheets[2:]] == [k == "esquema" for k in SHEET_KINDS]


def test_referencias_cruzadas_no_se_arrastran():
    """Pegar, duplicar la hoja o guardar sin la casilla no llevan referencias obsoletas."""
    import referencias
    d = Document()
    h = d.sheets[0]
    h.referencias = True
    bob = h.add_comp("COIL", 100, 100, label="K1")
    h.add_comp("CONT_NO", 300, 100, label="K1")
    referencias.calcula(d)
    assert "xref" in bob
    copia = h.copy_item(("comp", bob["id"])) if hasattr(h, "copy_item") else None
    if copia:
        nuevo = h.paste(copia, 40, 40)
        assert "xref" not in h.comp_by_id(nuevo[1])
    d.duplicate_sheet(0)
    assert all("xref" not in c for c in d.sheets[1].comps)
    h.referencias = False
    assert all("xref" not in c for c in h.to_dict()["comps"]), "sin la casilla no se guardan"
    assert "xref" in bob, "pero siguen en memoria hasta recalcular"


def test_referencias_cruzadas_los_contactos_de_potencia_llevan_su_propio_simbolo():
    import referencias
    assert [referencias.simbolos(t) for t in ("CONT_P2", "CONT_P3", "CONT_P4")] == [["NAP"]] * 3
    assert referencias.simbolos("CONT_NO") == ["NA"] and referencias.simbolos("CONT_NC") == ["NC"] and referencias.simbolos("CONT_CO") == ["CO"]
    d = Document()
    h = d.sheets[0]
    bob = h.add_comp("COIL", 100, 100, label="KM1")
    h.add_comp("CONT_P3", 300, 300, label="KM1")
    h.add_comp("CONT_NO", 500, 300, label="KM1")
    h.referencias = True
    referencias.calcula(d)
    assert [x[0] for x in bob["xref"]] == ["NA", "NAP"] or [x[0] for x in bob["xref"]] == ["NAP", "NA"]
    import export, symbols
    R = export.Recorder()
    symbols.draw_component(R, bob, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
    arcos = [i for i in R.items if i["k"] == "line" and len(i["pts"]) > 20]
    assert len(arcos) == 1, "un solo arco: el del contacto de potencia"


def test_hojas_incluir_en_indice_del_proyecto_numeracion_y_valores_por_omision():
    import cajetin, plantilla, referencias
    from model import Document, PAPERS
    d = Document()
    assert d.sheets[0].titleblock and d.sheets[0].en_indice, "las hojas nuevas llevan marco y cajetín y entran en el índice"
    h = [d.sheets[0]] + [d.add_sheet(n) for n in ("Contactos", "Funciones", "Esquema 2")]
    h[1].kind, h[2].kind = "contactos", "funciones"
    assert all(x.titleblock for x in h)
    assert [x.en_indice for x in h] == [True, False, False, True], "por omisión todas menos las de contactos y funciones"
    assert [d.numero_hoja(x) for x in h] == [1, None, None, 2] and len(d.hojas_del_indice()) == 2
    h[1].en_indice = True
    assert [d.numero_hoja(x) for x in h] == [1, 2, None, 3]
    h[0].en_indice = False
    assert [d.numero_hoja(x) for x in h] == [None, 1, None, 2] and h[0].en_indice is False

    # se guarda y se recupera; lo que va por omisión no se escribe
    q = Document(); q.from_dict(__import__("json").loads(d.dumps()))
    assert [x.en_indice for x in q.sheets] == [False, True, False, True]
    assert [("indice" in x) for x in d.to_dict()["sheets"]] == [True, True, False, False]
    copia = d.duplicate_sheet(0)
    assert copia.en_indice is False, "la copia conserva la opción"
    d.remove_sheet(d.sheets.index(copia))

    # cajetín: sin número, la casilla «Hoja x de X» queda vacía
    cols, filas = PAPERS[h[0].paper]["refs"]
    _, textos = cajetin.build(1780, 1260, cols, filas, d.info, "H", None, 2)
    assert not any(t[2] == "Hoja:" or " de " in t[2] for t in textos)
    _, textos = cajetin.build(1780, 1260, cols, filas, d.info, "H", 2, 2)
    assert any(t[2] == "Hoja:" for t in textos) and any(t[2] == "2 de 2" for t in textos)

    # el índice solo lista las hojas incluidas, con su numeración; las referencias citan las otras por su nombre
    d.sheets[0].en_indice = True
    h[3].kind = "indice"
    plantilla.fill_sheet(d, d.sheets.index(h[3]), "indice")
    textos = [x["text"] for x in h[3].shapes if x.get("kind") == "text"]
    assert "Funciones" not in textos and "Contactos" in textos and h[3].name in textos
    bob = h[0].add_comp("COIL", 100, 100, label="KM1")
    h[0].referencias = True
    h[2].add_comp("CONT_NO", 100, 100, label="KM1")
    referencias.calcula(d)
    assert bob["xref"][0][1].startswith("Funciones"), "una hoja fuera del índice se cita por su nombre"


def test_abrir_proyecto_antiguo_repara_y_avisa():
    """Un proyecto del formato 6 con una bobina de mínima tensión (terminales a ±60) recupera sus cables en los nuevos (±40); tipos
    desconocidos y versiones más nuevas se avisan."""
    import json
    d = Document()
    h = d.sheets[0]
    b = h.add_comp("COIL_UV", 100, 300, label="-Q1")
    r = h.add_comp("COIL_SHUNT", 300, 300, rot=1, label="-Q2")
    h.add_wire(100, 200, 100, 240)                        # termina en el terminal antiguo de arriba (y - 60 = 240)
    h.add_wire(100, 360, 100, 400)                        # el de abajo (y + 60 = 360)
    h.add_wire(240, 300, 200, 300)                        # el de la bobina girada: antiguo (x - 60 girado) según xform
    datos = d.to_dict()
    datos["version"] = 6
    datos["sheets"][0]["comps"].append({"id": 99, "type": "TIPO_QUE_YA_NO_EXISTE", "x": 0, "y": 0, "label": ""})
    q = Document(); q.from_dict(json.loads(json.dumps(datos)))
    cables = {(w["x1"], w["y1"], w["x2"], w["y2"]) for w in q.sheets[0].wires}
    assert (100, 200, 100, 260) in cables and (100, 340, 100, 400) in cables, "los cables siguen al terminal nuevo"
    assert any("cambiado de tamaño" in a for a in q.avisos) and any("desconocido" in a for a in q.avisos)
    actual = Document(); actual.from_dict(d.to_dict())
    assert actual.avisos == [] and {(w["x1"], w["y1"], w["x2"], w["y2"]) for w in actual.sheets[0].wires} == {(100, 200, 100, 240), (100, 360, 100, 400), (240, 300, 200, 300)}, "un proyecto actual no se toca"
    futuro = d.to_dict(); futuro["version"] = 99
    f = Document(); f.from_dict(futuro)
    assert any("más nueva" in a for a in f.avisos)


def ejecutar(solo=None):
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
