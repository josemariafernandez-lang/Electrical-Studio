"""Pruebas del editor: guardado, movimiento, rotación y volteo, hojas, copiar y pegar, nombres de terminales y paleta.
Ejecutar: python tests/test_editor.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import GROUPS, TERM_NAMES, TYPES, Document, Project, ensure_dash, term_names, term_points
from sim import Simulator
from _panel_comun import _panel_de_pega
from _sim_comun import _mando, _motor_directo, _motor_dos_hojas, _potencia, comp, lamp_on, marcha_paro


def test_json_roundtrip():
    p = _motor_directo()
    q = Project()
    q.loads(p.dumps())
    assert q.to_dict() == p.to_dict()


def test_mover_arrastra_cables():
    """Al mover la lámpara los cables la siguen y el circuito sigue funcionando."""
    p = marcha_paro()
    lamp = comp(p, "LAMP", "H1")
    snap = p.begin_move(lamp)
    # varios movimientos seguidos desde la misma fotografía (como un arrastre)
    p.apply_move(snap, lamp["x"] + 40, lamp["y"] + 20, 0)
    p.apply_move(snap, 400, 200, 0)
    assert (lamp["x"], lamp["y"]) == (400, 200)
    for w in p.wires:
        assert w["x1"] == w["x2"] or w["y1"] == w["y2"], "cables siempre ortogonales"
        assert (w["x1"], w["y1"]) != (w["x2"], w["y2"]), "sin cables de longitud 0"
    sim = Simulator(p)
    sim.press(comp(p, "PB_NO", "S1")["id"])
    assert lamp_on(sim, p), "Tras mover, la lámpara sigue conectada"


def test_rotar_arrastra_cables():
    p = marcha_paro()
    coil = comp(p, "COIL", "K1")
    snap = p.begin_move(coil)
    p.apply_move(snap, coil["x"], coil["y"], 1)
    for w in p.wires:
        assert w["x1"] == w["x2"] or w["y1"] == w["y2"]
    sim = Simulator(p)
    sim.press(comp(p, "PB_NO", "S1")["id"])
    assert sim.outputs.get("-K1"), "La bobina girada debe seguir conectada"


def test_mover_motor_trifasico():
    p = _motor_directo()
    m1 = comp(p, "MOT_JA", "M1")
    snap = p.begin_move(m1)
    p.apply_move(snap, 260, 700, 0)
    for w in p.wires:
        assert w["x1"] == w["x2"] or w["y1"] == w["y2"]
    sim = Simulator(p)
    sim.toggle(comp(p, "DISC3", "Q1")["id"])
    sim.press(comp(p, "PB_NO", "S1")["id"])
    sim.release(comp(p, "PB_NO", "S1")["id"])
    assert sim.is_active(m1), "El motor movido sigue alimentado por las 3 fases"


def test_documento_ids_unicos_y_json():
    d = Document()
    a = d.sheets[0]
    b = d.add_sheet("Otra")
    a.add_comp("LAMP", 100, 100)
    b.add_comp("LAMP", 100, 100)
    a.add_comp("COIL", 200, 100)
    ids = [c["id"] for s in d.sheets for c in s.comps]
    assert len(ids) == len(set(ids)), "los ids deben ser únicos en todo el proyecto"
    e = Document()
    e.loads(d.dumps())
    assert e.to_dict() == d.to_dict()
    c = e.sheets[1].add_comp("LAMP", 0, 0)      # tras cargar, el contador sigue siendo común
    assert c["id"] not in ids


def test_mandos_con_la_misma_etiqueta_se_mueven_juntos():
    """Dos pulsadores, setas o selectores con el mismo nombre se accionan a la vez."""
    p = Project()
    b1 = p.add_comp("PB_NO", 0, 0, label="-S1")
    b2 = p.add_comp("PB_NO", 200, 0, label="-S1")
    b3 = p.add_comp("PB_NO", 400, 0, label="-S2")
    e1 = p.add_comp("ESTOP_NC", 0, 200, label="-S0")
    e2 = p.add_comp("ESTOP_NC", 200, 200, label="-S0")
    s1 = p.add_comp("SEL2", 0, 400, label="-S3")
    s2 = p.add_comp("SEL2", 200, 400, label="-S3")
    sim = Simulator(p)
    sim.press(b1["id"])
    assert sim.is_closed(b2) and not sim.is_closed(b3)
    sim.release(b2["id"])
    assert not sim.is_closed(b1) and not sim.is_closed(b2)
    sim.toggle(e1["id"])
    assert not sim.is_closed(e1) and not sim.is_closed(e2)
    sim.toggle(e2["id"])
    assert sim.is_closed(e1) and sim.is_closed(e2)
    sim.cycle(s1)
    assert sim.position(s1) == 1 and sim.position(s2) == 1


def test_grupos_de_la_paleta_cubren_todos_los_tipos():
    in_groups = [k for _, keys in GROUPS for k in keys]
    from model import ELEMENTOS_PROGRAMA
    assert sorted(in_groups) == sorted(set(TYPES) - {"CONN_OUT", "CONN_IN", "CONT_SUB"} - set(ELEMENTOS_PROGRAMA)), "cada símbolo debe estar en un grupo"


def test_volteo_terminales_y_cables():
    """Voltear espeja los terminales del motor y los cables siguen."""
    p = _motor_directo()
    m1 = comp(p, "MOT_JA", "M1")
    antes = term_points(m1)
    snap = p.begin_move(m1)
    p.apply_move(snap, m1["x"], m1["y"], m1.get("rot", 0), flip=1)
    despues = term_points(m1)
    assert m1["flip"] == 1
    assert despues == [(2 * m1["x"] - x, y) for x, y in antes], "los bornes se espejan"
    for w in p.wires:
        assert w["x1"] == w["x2"] or w["y1"] == w["y2"]
    sim = Simulator(p)
    sim.toggle(comp(p, "DISC3", "Q1")["id"])
    sim.press(comp(p, "PB_NO", "S1")["id"])
    sim.release(comp(p, "PB_NO", "S1")["id"])
    assert sim.is_active(m1), "el motor volteado sigue alimentado"


def test_tipos_desaparecidos_se_descartan_al_abrir():
    d = Document()
    d.loads(__import__("json").dumps(dict(version=4, next_id=3, sheets=[dict(
        name="A", comps=[dict(id=1, type="MOTOR3", x=0, y=0, rot=0, label="-M1"),
                         dict(id=2, type="LAMP", x=100, y=0, rot=0, label="-H1")], wires=[])])))
    assert [c["type"] for c in d.sheets[0].comps] == ["LAMP"]
    Simulator(d)


def test_volteo_no_cambia_terminales_de_dos_polos():
    p = Project()
    c = p.add_comp("PB_NO", 100, 100)
    t0 = term_points(c)
    c["flip"] = 1
    assert term_points(c) == t0


def test_volteo_se_guarda_y_los_archivos_antiguos_lo_aceptan():
    d = Document()
    c = d.sheets[0].add_comp("MOT_JA", 100, 100, flip=1)
    q = Document()
    q.loads(d.dumps())
    assert q.sheets[0].comps[0]["flip"] == 1
    viejo = dict(version=3, next_id=2, sheets=[dict(
        name="A", comps=[dict(id=1, type="LAMP", x=0, y=0, rot=0, label="H1", delay=5)],
        wires=[])])
    r = Document()
    r.loads(__import__("json").dumps(viejo))
    assert term_points(r.sheets[0].comps[0])       # sin clave flip: se asume 0
    assert r.sheets[0].shapes == []


def test_anotaciones_ids_y_guardado():
    d = Document()
    s = d.sheets[0]
    c = s.add_comp("LAMP", 0, 0)
    t = s.add_shape("text", 40, 40, 40, 40, text="Hola", size=16)
    r = s.add_shape("rect", 0, 0, 100, 60)
    assert len({c["id"], t["id"], r["id"]}) == 3, "ids únicos entre componentes y anotaciones"
    q = Document()
    q.loads(d.dumps())
    assert [x["kind"] for x in q.sheets[0].shapes] == ["text", "rect"]
    assert q.sheets[0].shapes[0]["text"] == "Hola"
    nuevo = q.sheets[0].add_shape("line", 0, 0, 10, 10)
    assert nuevo["id"] not in {c["id"], t["id"], r["id"]}, "no se reutilizan ids al cargar"
    q.duplicate_sheet(0)
    ids = [x["id"] for sh in q.sheets for x in sh.comps + sh.shapes]
    assert len(ids) == len(set(ids)), "la hoja duplicada recibe ids nuevos"


def test_seleccion_de_anotaciones():
    from model import shape_hit
    p = Project()
    linea = p.add_shape("line", 0, 0, 100, 0)
    rect = p.add_shape("rect", 0, 0, 100, 60)
    circ = p.add_shape("circle", 0, 0, 100, 100)
    txt = p.add_shape("text", 20, 20, 20, 20, text="ABC", size=14)
    assert shape_hit(linea, 50, 3) and not shape_hit(linea, 50, 30)
    assert shape_hit(rect, 50, 1) and shape_hit(rect, 100, 30)
    assert not shape_hit(rect, 50, 30), "dentro del rectángulo no se selecciona"
    assert shape_hit(circ, 100, 50) and shape_hit(circ, 50, 0)
    assert not shape_hit(circ, 50, 50), "el centro del círculo no se selecciona"
    assert shape_hit(txt, 30, 20) and not shape_hit(txt, 200, 20)


def test_copiar_pegar_y_borrar():
    p = Project()
    k = p.add_comp("COIL", 100, 100)               # K1 (numeración automática)
    cont = p.add_comp("CONT_NO", 200, 100, label="K1")   # sin numeración: conserva etiqueta
    w = p.add_wire(0, 0, 40, 0)
    s = p.add_shape("circle", 0, 0, 20, 20)
    item = p.copy_item(("comp", k["id"]))
    sel = p.paste(item, 40, 40)
    nuevo = p.comp_by_id(sel[1])
    assert (nuevo["x"], nuevo["y"]) == (140, 140) and nuevo["id"] != k["id"]
    assert nuevo["label"] != "-K1", "la bobina pegada recibe una etiqueta nueva"
    sel = p.paste(p.copy_item(("comp", cont["id"])), 20, 0)
    assert p.comp_by_id(sel[1])["label"] == "-K1", "el contacto conserva su etiqueta"
    sel = p.paste(p.copy_item(("wire", 0)), 0, 20)
    assert p.wires[sel[1]] == dict(x1=0, y1=20, x2=40, y2=20)
    sel = p.paste(p.copy_item(("shape", s["id"])), 5, 5)
    assert p.shape_by_id(sel[1])["x1"] == 5
    n = len(p.comps)
    p.delete_item(("comp", k["id"]))
    p.delete_item(("shape", s["id"]))
    p.delete_item(("wire", 0))
    assert len(p.comps) == n - 1 and p.shape_by_id(s["id"]) is None and len(p.wires) == 1
    assert p.copy_item(None) is None and p.copy_item(("wire", 99)) is None


def test_nombres_de_terminales_y_guion():
    for k, names in TERM_NAMES.items():
        assert len(names) == len(TYPES[k]["terms"]), k
    p = Project("t")
    bob = p.add_comp("COIL", 0, 0)
    assert bob["label"] == "-K1" and term_names(bob) == ["A1", "A2"]
    assert p.add_comp("COIL", 0, 60)["label"] == "-K2"
    assert p.add_comp("X_L", 0, 0, label="L")["label"] == "-L", "las bornas -X llevan guion"
    assert p.add_comp("GND", 0, 0, label="T")["label"] == "T", "la tierra no lleva guion"
    assert p.add_comp("CONT_NO", 0, 0, label="K1")["label"] == "-K1"
    bob["tn"] = ["X", "Y"]
    assert term_names(bob) == ["X", "Y"]
    copia = p.paste(p.copy_item(("comp", bob["id"])), 40, 0)
    assert term_names(p.comp_by_id(copia[1])) == ["X", "Y"]
    # proyectos antiguos: se añade el guion al cargar
    q = Project("viejo")
    q.from_dict(dict(name="v", comps=[dict(id=1, type="COIL", x=0, y=0, rot=0, label="K1"),
                                      dict(id=2, type="X_L", x=0, y=0, rot=0, label="L")]))
    assert [c["label"] for c in q.comps] == ["-K1", "-L"]
    assert ensure_dash("") == "" and ensure_dash(" -S1 ") == "-S1" and ensure_dash("S1") == "-S1"


def test_borneros_de_alimentacion():
    from model import GROUPS
    keys = dict(GROUPS)["Bornas y conexiones"]
    assert len(keys) == 17
    for k in keys:
        info = TYPES[k]
        if info["kind"] == "pass":                          # bornero de paso: sin conexión eléctrica
            assert info["terms"] == [] and k.startswith("BP")
            continue
        assert info["kind"] == "source" and len(info["phases"]) == len(info["terms"]), k
        assert all(x % 20 == 0 and y % 20 == 0 for x, y in info["terms"]), k
    p = Project("b")
    x = p.add_comp("X_LN", 100, 100)                       # L en (100,120), N en (140,120)
    assert x["label"] == "-X1" and p.add_comp("GND", 0, 0)["label"] == ""
    lamp = p.add_comp("LAMP", 100, 180, label="H1")
    p.add_wire(100, 120, 100, 160)
    p.add_comp("X_N", 200, 100)                            # otro N en otra posición
    p.add_wire(140, 120, 140, 220)
    p.add_wire(140, 220, 100, 220)
    p.add_wire(100, 200, 100, 220)
    s = Simulator(p)
    assert s.is_active(lamp), "lámpara entre L y N de un bornero"
    # trifásico con motor: bornero L1 L2 L3 + motor
    q = Project("m")
    q.add_comp("X_L123", 100, 40)                          # L1 en 60, L2 en 100, L3 en 140
    mot = q.add_comp("MOT_JA", 100, 180)                   # terminales en x=60..180, y=100
    for x in (60, 100, 140):
        q.add_wire(x, 60, x, 100)
    assert Simulator(q).is_active(mot)
    # PE unido a L es un cortocircuito
    r = Project("pe")
    r.add_comp("X_LNPE", 100, 40)
    r.add_wire(60, 60, 60, 80)                              # L
    r.add_wire(140, 60, 140, 80)                            # PE
    assert not Simulator(r).last.short
    r.add_wire(60, 80, 140, 80)                             # L unido a PE
    assert Simulator(r).last.short


def test_copiar_y_pegar_varios():
    p = Project()
    a = p.add_comp("COIL", 100, 100)
    b = p.add_comp("LAMP", 200, 100)
    p.add_wire(100, 140, 200, 140)
    items = [("comp", a["id"]), ("comp", b["id"]), ("wire", 0)]
    copied = p.copy_items(items)
    assert len(copied) == 3 and p.items_anchor(copied) == (100, 100)
    new = p.paste_items(copied, 300, 40)
    assert len(new) == 3 and len(p.comps) == 4 and len(p.wires) == 2
    assert new[2] == ("wire", 1) and p.wires[1]["x1"] == 400
    assert sorted(c["label"] for c in p.comps if c["type"] == "COIL") != ["-K1", "-K1"], "etiqueta nueva"


def test_numeracion_termicos_y_contactos_de_potencia():
    p = Project()
    assert [p.add_comp("RT3", 0, 0)["label"] for _ in range(2)] == ["-F1", "-F2"]
    q = Project()
    q.add_comp("FUSE3P", 0, 0)                           # si ya hay un -F1 en el esquema, el térmico es el -F2
    assert q.add_comp("RT3", 0, 0)["label"] == "-F2"
    assert [Project().add_comp(t, 0, 0)["label"] for t in ("LS_NO", "LS_NC", "LS_CO")] == ["-B1"] * 3
    assert [p.add_comp("CONT_P3", 0, 0)["label"] for _ in range(2)] == ["-KM1", "-KM2"]
    assert p.add_comp("CONT_NO", 0, 0)["label"] == "-K1" and p.add_comp("CONT_NO", 0, 0)["label"] == "-K1", \
        "los contactos auxiliares siguen enlazándose por la etiqueta de su bobina"


def test_orden_de_los_elementos_de_mando():
    from catalogo import CATEGORIES
    mando = [c for c in CATEGORIES if c[0] == "Elementos de mando"][0][2]
    assert mando[mando.index("ESTOP_NC") + 1:] == ["SW_NO", "SEL2", "SEL3_I0II", "SEL3_III", "CROSS",
                                                   "PEDAL_NO", "PEDAL_NC", "KEY_NO", "KEY_NC"]


def test_conectar_todos_los_circuitos():
    p = Project()
    q1 = p.add_comp("MT3P", 100, 100)
    q2 = p.add_comp("GM3", 300, 100)
    s1 = p.add_comp("DISC3", 500, 100)
    f1 = p.add_comp("FUSE3P", 700, 100)
    pb = p.add_comp("PB_NO", 900, 100)
    sim = Simulator(p)
    assert not any(sim.is_closed(c) for c in (q1, q2, s1))
    sim.tripped.add(f1["label"])                 # un fusible fundido
    assert not sim.is_closed(f1)
    sim.connect_all()
    assert all(sim.is_closed(c) for c in (q1, q2, s1, f1)), "protecciones cerradas y fusible repuesto"
    assert not sim.is_closed(pb), "los pulsadores no se tocan"
    sim.connect_all()                            # repetirlo no cambia nada
    assert all(sim.is_closed(c) for c in (q1, q2, s1, f1))


def test_valores_por_defecto_de_la_biblioteca():
    from biblioteca import DEFAULT_DATA, apply_defaults
    from model import TYPES
    assert DEFAULT_DATA and all(t in TYPES for t in DEFAULT_DATA)
    p = Project()
    c = p.add_comp("MT3P", 100, 100)
    assert "maker" not in c, "add_comp (carga, pegado) no rellena datos"
    apply_defaults(c)
    assert c["maker"] == DEFAULT_DATA["MT3P"]["maker"] and c["ref"]
    g = apply_defaults(p.add_comp("COIL_UV", 0, 0))      # tipo sin datos: queda igual
    assert "maker" not in g



def test_editor_cable_con_mayus_sale_recto():
    """Al tender un cable con Mayús pulsada el punto final se proyecta sobre la horizontal o la vertical del origen."""
    import types
    import mouse
    clase = next(v for v in vars(mouse).values() if isinstance(v, type) and hasattr(v, "_punto_cable"))
    a = types.SimpleNamespace(wire_start=(100, 100), wire_tool="1", wire_shift=True)
    f = lambda x, y: clase._punto_cable(a, x, y)
    assert f(300, 140) == (300, 100) and f(120, 400) == (100, 400), "gana el eje más largo"
    a.wire_shift = False
    assert f(300, 140) == (300, 140), "sin Mayús no cambia"
    a.wire_shift, a.wire_tool = True, "2h"
    assert f(300, 140) == (300, 140), "los haces de cables no cambian"
    a.wire_tool, a.wire_start = "1", None
    assert f(300, 140) == (300, 140), "sin cable en curso no cambia"


def test_editor_rueda_se_acumula_y_redibuja_una_vez():
    """Varios pasos de rueda seguidos se aplican juntos, con un solo redibujado de la vista (sin refrescar panel ni barra de herramientas)."""
    import types
    import canvasview
    V = canvasview.ViewMixin
    ev = lambda d, st=0, x=50, y=60: types.SimpleNamespace(delta=d, state=st, x=x, y=y)

    class A:
        scale, ox, oy = 1.0, 0.0, 0.0
        def __init__(s): s.trabajos, s.redib = [], []
        def after_idle(s, f): s.trabajos.append(f); return len(s.trabajos)
        def clamp_view(s): pass
        def redraw(s, vista=False): s.redib.append(vista)
    A.on_wheel, A._aplica_rueda, A.zoom_at = V.on_wheel, V._aplica_rueda, V.zoom_at
    a = A()
    for _ in range(5):
        a.on_wheel(ev(-120))
    a.on_wheel(ev(120, 0x0001))
    assert len(a.trabajos) == 1 and not a.redib, "un solo trabajo pendiente; nada se redibuja todavía"
    a.trabajos.pop()()
    assert a.oy == -350 and a.ox == 70 and a.redib == [True], "todo junto, con un redibujado de la vista"
    a.on_wheel(ev(120, 0x0004)); a.on_wheel(ev(120, 0x0004))
    a.trabajos.pop()()
    assert abs(a.scale - 1.21) < 1e-9 and a.redib == [True, True], "el zoom también redibuja una vez, solo la vista"
    a.on_wheel(ev(-120)); assert len(a.trabajos) == 1, "tras aplicar, un nuevo paso programa otro trabajo"

def ejecutar(solo=None):
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")


def test_mandos_del_panel_de_simulacion():
    """El panel de simulación lista un mando por etiqueta (pulsadores, selectores, interruptores y sensores) y lo acciona como un clic."""
    from _tkfalso import tk_falso
    with tk_falso():
        from panel_sim import mandos_de_simulacion
    p = Project()
    a = p.add_comp("PB_NO", 0, 0, label="-S1")
    p.add_comp("PB_NC", 100, 0, label="-S1")                   # misma etiqueta: un solo mando
    sel = p.add_comp("SEL3_III", 200, 0, label="-S3")
    sw = p.add_comp("SW_NO", 300, 0, label="-S4")
    p.add_comp("FUSE1P", 400, 0, label="-F1")                  # las protecciones no entran
    p.add_comp("TON", 500, 0, label="T1")
    d = Document(); d.sheets = [p]
    mandos = mandos_de_simulacion(d)
    assert [(t, c["label"]) for t, c in mandos] == [("pulsador", "-S1"), ("selector", "-S3"), ("interruptor", "-S4")]
    s = Simulator(d)
    s.press(a["id"]); assert a["id"] in s.pressed
    s.release(a["id"]); assert a["id"] not in s.pressed
    s.cycle(sel); assert s.position(sel) == 1
    s.toggle(sw["id"]); assert sw["id"] in s.switch_on


def test_pulsador_retenido_se_suelta_con_otro_clic_de_su_etiqueta():
    """El estado «retenido» (soltado fuera) vale para todos los pulsadores de la misma etiqueta: el panel y el esquema comparten el mismo conjunto."""
    p = Project()
    a = p.add_comp("PB_NO", 0, 0, label="-S1")
    b = p.add_comp("PB_NC", 100, 0, label="-S1")
    d = Document(); d.sheets = [p]
    s = Simulator(d)
    stuck = {a["id"]}
    s.press(a["id"])
    assert stuck & s._same_label(b["id"]), "el otro pulsador de la etiqueta ve el retenido"
    stuck -= stuck & s._same_label(b["id"]); s.release(b["id"])
    assert not stuck and not s.pressed


def test_paneles_de_propiedades_se_construyen():
    """Humo: con un tkinter de pega que acepta todo, los formularios de propiedades de cada tipo de elemento, hoja y configuración se
    construyen sin errores (sirve para detectar nombres perdidos al trocear los módulos del panel)."""
    import sys
    from unittest.mock import MagicMock
    from model import TYPES
    previos = {k: sys.modules.get(k) for k in ("tkinter", "tkinter.ttk", "tkinter.messagebox", "panel_props", "panel_props_elemento", "panel_props_hoja", "panel_props_neumatica")}
    for k in ("panel_props", "panel_props_elemento", "panel_props_hoja", "panel_props_neumatica"):
        sys.modules.pop(k, None)
    sys.modules["tkinter"] = MagicMock()
    try:
        import panel_props

        class Panel(panel_props.PropsMixin):
            def __init__(self, app):
                self.app, self.title, self.body, self._keep = app, MagicMock(), MagicMock(), []
                self.dialog = None

            def _text_area(self, parent, value, height=9):
                return MagicMock(), MagicMock()

            def __getattr__(self, nombre):                     # el resto del panel (etiquetas, botones, secciones...)
                return MagicMock()
        d = Document()
        d.sheets[0].titleblock = True
        d.add_sheet("Funciones").kind = "funciones"
        app = MagicMock()
        app.doc, app.project, app.sim = d, d.sheets[0], None
        panel = Panel(app)
        for tipo in TYPES:
            c = d.sheets[0].add_comp(tipo, 100, 100)
            panel._props_comp(c)
        for hoja in d.sheets:
            app.project = hoja
            panel._props_sheet()
        panel._props_multi()
        panel._build_config()
        app.project = d.sheets[0]
        app.project.add_wire(0, 0, 40, 0)
        panel._props_wire(0)
        for forma in ("text", "line", "rect", "circle"):
            panel._props_shape(app.project.add_shape(forma, 0, 0, 40, 40, text="x"))
    finally:
        for k, v in previos.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def test_redes_del_programa_se_guardan_hasta_que_algo_cambia():
    """Las redes analógicas y la comprobación de bucles se calculan otra vez solo si cambian los cables o los elementos del programa."""
    p = Project()
    p.kind = "contactos"
    a = p.add_comp("LD_AI", 100, 100, label="AI1")
    u = p.add_comp("LD_UMBRAL", 300, 100)
    llamadas = []
    original = p._calcula_redes_analogicas
    p._calcula_redes_analogicas = lambda: (llamadas.append(1), original())[1]
    r1 = p.redes_analogicas()
    r2 = p.redes_analogicas()
    assert r1 == r2 and len(llamadas) == 1, "la segunda vez sale de la memoria"
    p.add_wire(120, 100, 280, 100)
    p.redes_analogicas()
    assert len(llamadas) == 2, "un cable nuevo la invalida"
    u["x"] += 20
    p.redes_analogicas()
    assert len(llamadas) == 3, "mover un elemento también"
    c = p.add_comp("TON", 500, 500)                           # un elemento del esquema no afecta
    p.redes_analogicas()
    assert len(llamadas) == 3


def test_panel_de_una_borna_tiene_posicion_y_nivel():
    panel, app, variables, restaura = _panel_de_pega()
    try:
        p = app.project
        x = p.add_comp("X_P", 100, 100, label="-X2")
        x["borne0"] = 3
        panel._props_comp(x)
        i = next(k for k, v in enumerate(variables) if v.get() == "3")
        pos, nivel = variables[i], variables[i + 1]
        assert nivel.get() == "", "el nivel empieza vacío"
        nivel.set("1")
        app.pending_commit()
        assert x["nivel"] == "1" and x["borne0"] == 3
        pos.set("5")
        app.pending_commit()
        assert x["borne0"] == 5 and x["nivel"] == "1"
        nivel.set("")
        app.pending_commit()
        assert "nivel" not in x, "vacío no se guarda"
        copia = p.paste(dict(kind="comp", data=dict(x, nivel="7")), 40, 0)
        assert (copia if isinstance(copia, dict) else p.comps[-1]).get("nivel") == "7", "la copia conserva el nivel"
    finally:
        restaura()


def test_paneles_de_propiedades_guardan_los_cambios():
    """Cambiar un campo del formulario y confirmar (`commit`) actualiza el componente: etiqueta, parámetros, nombres de terminal y datos de la lista."""
    panel, app, variables, restaura = _panel_de_pega()
    try:
        p = app.project
        k = p.add_comp("COIL", 100, 100, label="K1")
        panel._props_comp(k)
        variables[0].set("k7")
        app.pending_commit()
        assert k["label"] == "-K7" or k["label"].lower().endswith("k7"), "la etiqueta cambia (con su guion)"
        app.push_undo.assert_called()
        variables.clear()
        u = p.add_comp("LD_UMBRAL", 300, 100)
        panel._props_comp(u)
        on, off = variables[6], variables[7]               # etiqueta, hoja, borna, npn, A, B, On, Off
        on.set("5.4"); off.set("3")
        app.pending_commit()
        assert u["um_on"] == 5 and u["um_off"] == 3, "los umbrales son enteros (se redondean)"
        on.set("no es un número")
        app.pending_commit()
        assert u["um_on"] == 5 and on.get() == "5", "un valor inválido se descarta y el campo vuelve al anterior"
        variables.clear()
        b = p.add_comp("PB_NO", 500, 100, label="S1")
        panel._props_comp(b)
        nombres = [v for v in variables[4:6]]              # los dos terminales
        nombres[0].set("23"); nombres[1].set("24")
        variables[8].set("Armario 2")                       # Localización (la única línea del bloque de la lista de elementos)
        app.pending_commit()
        assert b["tn"] == ["23", "24"] and b["loc"] == "Armario 2"
        nombres[0].set("13"); nombres[1].set("14")
        app.pending_commit()
        assert "tn" not in b, "los nombres por omisión no se guardan"
    finally:
        restaura()



def test_panel_de_simulacion_no_lista_controladores_plc_ni_temporizadores_multifuncion():
    """«Bobinas y temporizadores» solo lista bobinas, contadores y temporizadores sencillos; los dispositivos se ven en su frontal."""
    from _tkfalso import tk_falso
    with tk_falso():
        from panel_sim import etiquetas_de_bobinas
    p = Project()
    p.add_comp("COIL", 0, 0, label="-K1")
    p.add_comp("TON", 100, 0, label="T1")
    p.add_comp("WCTRL", 300, 0, label="-A1")                    # controlador de pesaje
    p.add_comp("CT_MFS21S", 600, 0, label="-KT1")               # temporizador multifunción
    p.add_comp("E5CN", 900, 0, label="-A2")                     # controlador de temperatura
    d = Document(); d.sheets = [p]
    s = Simulator(d); s.step(0.1)
    assert {"-A1", "-KT1", "-A2"} <= set(s.outputs), "los dispositivos sí están en las salidas de la simulación"
    assert etiquetas_de_bobinas(d, s) == ["-K1", "-T1"]
