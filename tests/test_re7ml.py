"""Pruebas del temporizador Schneider RE7ML11BU (sin interfaz). Ejecutar: python tests/test_re7ml.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document, Project
from sim import Simulator
from devices import re7ml


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def _circuito(func=0):
    """Alimentación -> -S0 -> A1 del RE7ML11BU (A2 a neutro); -S1 entre Y1 y Z2; -S2 entre X1 y Z2.
    Con su etiqueta: contacto temporizado NA y NC, otro normal NA «23-24» y uno conmutado 15-16-18.
    Ajustado a 3 s (rango 10 s, 30 %)."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(re7ml.TYPE, 0, 300, label="-KT1")
    p.add_comp("X_N", -100, 400, rot=2)
    sy = p.add_comp("SW_NO", 100, 120, label="-S1"); p.add_wire(100, 160, 100, 220)
    sx = p.add_comp("SW_NO", 40, 120, label="-S2"); p.add_wire(40, 160, 40, 220)
    p.add_wire(40, 80, 100, 80); p.add_wire(100, 80, 220, 80); p.add_wire(220, 80, 220, 420)
    p.add_wire(220, 420, 160, 420); p.add_wire(160, 420, 160, 380)
    cts = {t: p.add_comp(t, 600 + 100 * i, 100, label="-KT1")
           for i, t in enumerate(("TC_ON_NO", "TC_ON_NC", "CONT_NO", "CONT_CO"))}
    cts["CONT_NO"]["tn"] = ["23", "24"]
    d.update(func=func, range=2, pot=re7ml.pot_for(30))
    return Simulator(p), s0, sy, sx, d, cts


def test_re7ml_alimentacion_por_a1_b1_o_b2():
    """Alimentado si hay tensión entre A2 y cualquiera de A1, B1 o B2."""
    for nombre, x in (("A1", -100), ("B1", -60), ("B2", -20)):
        p = Project()
        p.add_comp("X_L", x, 0); sw = p.add_comp("SW_NO", x, 80, label="-S0")
        p.add_wire(x, 20, x, 40); p.add_wire(x, 120, x, 220)
        d = p.add_comp(re7ml.TYPE, 0, 300, label="-KT1")
        p.add_comp("X_N", -100, 400, rot=2)
        no = p.add_comp("TC_ON_NO", 600, 100, label="-KT1")
        d.update(func=1, range=2, pot=re7ml.pot_for(30))              # H: conmuta al alimentar
        sim = Simulator(p)
        sim.step(0.1)
        assert re7ml.leds(d, sim) == (False, False, False), nombre
        sim.toggle(sw["id"]); sim.step(0.1)
        assert re7ml.leds(d, sim) == (True, True, True) and sim.is_closed(no), f"alimentado por {nombre}"
    p = Project()                                                    # sin A2 conectado: no hay alimentación
    p.add_comp("X_L", -60, 0); p.add_wire(-60, 20, -60, 220)
    d = p.add_comp(re7ml.TYPE, 0, 300, label="-KT1")
    sim = Simulator(p); sim.step(0.1)
    assert re7ml.leds(d, sim)[0] is False


def test_re7ml_simbolo_con_ocho_terminales():
    from catalogo import TERM_NAMES
    from model import TYPES
    t = TYPES[re7ml.TYPE]["terms"]
    assert TERM_NAMES[re7ml.TYPE] == ["A1", "A2", "B1", "B2", "X1", "Y1", "Z1", "Z2"] and len(t) == 8
    assert all(x % 20 == 0 and y % 20 == 0 for x, y in t), "terminales en la rejilla"
    assert t[0] == (-100, -80) and t[2] == (-60, -80) and t[3] == (-20, -80) and t[4] == (40, -80) and t[7] == (160, 80)


def test_re7ml_ajustes_y_retardo():
    c = dict(range=2, pot=re7ml.pot_for(30))
    assert re7ml.settings(c) == (2, 30) and abs(re7ml.delay_of(c) - 3.0) < 1e-9, "30 % x 10 s = 3 s"
    assert abs(re7ml.delay_of(dict(range=4, pot=re7ml.pot_for(60))) - 60.0) < 1e-9, "60 % x 100 s"
    assert abs(re7ml.delay_of(dict(range=3, pot=re7ml.pot_for(80))) - 24.0) < 1e-9, "80 % x 30 s = 24 s"
    assert abs(re7ml.delay_of(dict(range=0, pot=0.0)) - 0.05) < 1e-9, "mínimo: 0,05 s"
    assert abs(re7ml.delay_of(dict(range=9, pot=1.0)) - 300 * 3600) < 1e-6, "máximo: 300 h"
    assert len(re7ml.RANGES) == 10 and len(re7ml.FUNCS) == 6
    assert re7ml.settings({}) == (re7ml.DEFAULT_RANGE, re7ml.DEFAULT_PCT)
    assert [re7ml.pot_for(p) for p in (0, 5, 100, 200)] == [0.0, 0.0, 1.0, 1.0]
    for pct in range(5, 101):                                        # el ajuste fino va de 1 en 1 %
        assert re7ml.settings(dict(pot=re7ml.pot_for(pct)))[1] == pct


def test_re7ml_funcion_a_retardo_a_la_conexion():
    sim, s0, sy, sx, d, cts = _circuito(0)
    no, nc, aux, co = (cts[k] for k in ("TC_ON_NO", "TC_ON_NC", "CONT_NO", "CONT_CO"))
    sim.step(0.1)
    assert re7ml.leds(d, sim) == (False, False, False)
    assert not sim.is_closed(no) and sim.is_closed(nc) and not sim.is_closed(aux)
    sim.toggle(s0["id"]); _avanza(sim, 2.0)
    assert re7ml.leds(d, sim) == (True, True, False), "U/T alimentado y contando"
    assert not sim.is_closed(no) and sim.is_closed(nc) and not sim.is_closed(aux)
    _avanza(sim, 1.2)
    assert re7ml.leds(d, sim) == (True, False, True), "fin de cuenta: R1"
    assert sim.is_closed(no) and not sim.is_closed(nc)
    assert sim.is_closed(aux), "un contacto «2x» con la misma etiqueta también sigue a R1 (solo hay un relé)"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert re7ml.leds(d, sim) == (False, False, False) and not sim.is_closed(no)
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    assert not re7ml.leds(d, sim)[2], "la cuenta vuelve a empezar"


def test_re7ml_funcion_a_y1_z2_espera_y_x1_z2_pausa():
    sim, s0, sy, sx, d, cts = _circuito(0)
    no = cts["TC_ON_NO"]
    sim.toggle(sy["id"])                                            # Y1-Z2 unido antes de alimentar
    sim.toggle(s0["id"]); _avanza(sim, 10.0)
    assert not sim.is_closed(no) and re7ml.leds(d, sim) == (True, False, False), "espera: no cuenta"
    sim.toggle(sy["id"]); _avanza(sim, 2.0)                         # se suelta: empieza a contar
    assert re7ml.leds(d, sim)[1] and not sim.is_closed(no)
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                        # X1-Z2: parada parcial
    assert not sim.is_closed(no) and not re7ml.leds(d, sim)[1], "en pausa"
    sim.toggle(sx["id"]); _avanza(sim, 0.7)
    assert not sim.is_closed(no), "continúa: 2 s + 0,7 s de 3"
    _avanza(sim, 0.5)
    assert sim.is_closed(no)


def test_re7ml_funcion_h_pulso_a_la_conexion():
    sim, s0, sy, sx, d, cts = _circuito(1)
    no, nc = cts["TC_ON_NO"], cts["TC_ON_NC"]
    sim.toggle(sy["id"])                                            # Y1-Z2 no interviene
    sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.is_closed(no) and not sim.is_closed(nc) and re7ml.leds(d, sim) == (True, True, True)
    _avanza(sim, 2.5)
    assert sim.is_closed(no), "sigue conmutado dentro del tiempo (3 s)"
    _avanza(sim, 1.0)
    assert not sim.is_closed(no) and sim.is_closed(nc), "vuelve a reposo al acabar"
    sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(sy["id"])
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no), "si se quita la alimentación antes, vuelve a reposo"
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                        # X1-Z2 pausa la cuenta
    assert sim.is_closed(no), "en pausa sigue conmutado"
    sim.toggle(sx["id"]); _avanza(sim, 2.2)
    assert not sim.is_closed(no)


def test_re7ml_funciones_d_y_di_intermitencia():
    sim, s0, sy, sx, d, cts = _circuito(2)                          # D: empieza en reposo
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no)
    _avanza(sim, 3.0)
    assert sim.is_closed(no), "tras t conmuta"
    _avanza(sim, 3.0)
    assert not sim.is_closed(no), "otro tanto y vuelve"
    _avanza(sim, 3.0)
    assert sim.is_closed(no)
    assert re7ml.leds(d, sim)[1], "U/T parpadea mientras cuenta"
    sim.toggle(sy["id"]); _avanza(sim, 3.0)                         # Y1-Z2 no interviene: sigue intermitente
    assert not sim.is_closed(no)
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                        # X1-Z2 pausa
    assert not sim.is_closed(no)
    sim.toggle(sx["id"]); _avanza(sim, 3.1)
    assert sim.is_closed(no)
    d["func"] = 3                                                   # Di: empieza conmutado
    sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.is_closed(no), "Di: conmutado en cuanto se alimenta"
    _avanza(sim, 3.0)
    assert not sim.is_closed(no)
    _avanza(sim, 3.0)
    assert sim.is_closed(no)


def test_re7ml_funcion_c_retardo_a_la_desconexion_con_mando():
    sim, s0, sy, sx, d, cts = _circuito(4)
    no, nc = cts["TC_ON_NO"], cts["TC_ON_NC"]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no) and re7ml.leds(d, sim) == (True, False, False)
    sim.toggle(sy["id"]); sim.step(0.1)
    assert sim.is_closed(no) and not sim.is_closed(nc), "al unir Y1-Z2 conmutan en el acto"
    _avanza(sim, 5.0)
    assert sim.is_closed(no)
    sim.toggle(sy["id"]); _avanza(sim, 2.0)                         # se suelta: sigue t = 3 s
    assert sim.is_closed(no) and re7ml.leds(d, sim)[1]
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                        # parada parcial
    assert sim.is_closed(no)
    sim.toggle(sx["id"]); _avanza(sim, 1.2)
    assert not sim.is_closed(no) and sim.is_closed(nc)


def test_re7ml_funcion_w_pulso_a_la_desconexion_con_mando():
    sim, s0, sy, sx, d, cts = _circuito(5)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.toggle(sy["id"]); _avanza(sim, 1.0)
    assert not sim.is_closed(no), "con Y1-Z2 unido, reposo"
    sim.toggle(sy["id"]); sim.step(0.1)
    assert sim.is_closed(no), "al soltarlo conmuta"
    _avanza(sim, 2.5)
    assert sim.is_closed(no)
    _avanza(sim, 1.0)
    assert not sim.is_closed(no), "y vuelve a reposo pasado el tiempo"


def test_re7ml_se_guarda_se_copia_y_texto():
    from dispositivos import REGISTRO
    p = Project()
    d = p.add_comp(re7ml.TYPE, 0, 0, label="-KT1")
    d.update(range=4, pot=0.25, func=3)
    doc = Document([p])
    doc2 = Document()
    doc2.loads(doc.dumps())
    c = doc2.sheets[0].comps[0]
    assert (c["range"], c["pot"], c["func"]) == (4, 0.25, 3)
    doc2.sheets[0].paste(dict(kind="comp", data=dict(c)), 100, 0)
    c2 = doc2.sheets[0].comps[-1]
    assert (c2["range"], c2["pot"], c2["func"]) == (4, 0.25, 3)
    assert REGISTRO[re7ml.TYPE].texto(dict(range=2, pot=re7ml.pot_for(30))) == "3 s"


def test_re7ml_acompanante_y_biblioteca():
    from biblioteca import apply_defaults
    p = Project()
    d = p.add_comp(re7ml.TYPE, 0, 0, label="-KT1")
    from dispositivos import colocar_acompanantes
    nuevos = colocar_acompanantes(p, d)
    assert len(nuevos) == 1 and nuevos[0]["type"] == "CONT_CO" and nuevos[0]["tn"] == ["15", "16", "18"]
    assert nuevos[0]["label"] == "-KT1"
    c = apply_defaults(dict(id=1, type=re7ml.TYPE, x=0, y=0, rot=0, flip=0, label="-KT1"))
    assert c["maker"] == "Schneider Electric" and c["ref"] == "RE7ML11BU"
    from model import TIMERS, TYPES
    assert re7ml.TYPE in TIMERS and TYPES[re7ml.TYPE]["terms"][0] == (-100, -80)


def test_re7ml_por_defecto_intermitencia_de_1_hora():
    d = Project().add_comp(re7ml.TYPE, 0, 0, label="-KT1")             # sin ajustes guardados
    assert re7ml.FUNCS[re7ml.func_of(d)][0] == "D" and re7ml.settings(d) == (7, 20)
    assert abs(re7ml.delay_of(d) - 3600.0) < 1e-6
    from dispositivos import REGISTRO
    assert REGISTRO[re7ml.TYPE].texto(d) == "1 h"


def test_re7ml_frontal_del_mismo_tamano_que_el_abb():
    import sys, types
    tk = types.ModuleType("tkinter")
    for n in ("Toplevel", "Canvas", "Label", "PhotoImage", "Tk", "Frame", "Misc"):
        setattr(tk, n, object)
    tk.X, tk.EventType, tk.TclError = "x", None, Exception
    previo = sys.modules.get("tkinter")
    sys.modules["tkinter"] = tk
    try:
        import importlib
        re7ml_win = importlib.import_module("devices.re7ml_win")
        ct_mfs_win = importlib.import_module("devices.ct_mfs_win")
        assert re7ml_win.SIZE == ct_mfs_win.SIZE == (240, 360)
    finally:
        if previo is None:
            del sys.modules["tkinter"]
        else:
            sys.modules["tkinter"] = previo
        for m in ("devices.re7ml_win", "devices.ct_mfs_win", "dispositivos_win", "tema"):
            sys.modules.pop(m, None)


def test_re7ml_hueco_entre_b2_y_x1():
    from model import TYPES
    t = TYPES[re7ml.TYPE]["terms"]
    assert t[4][0] - t[3][0] == 60 and t[3][0] - t[2][0] == 40, "un espacio más entre B2 y X1"
    assert t[5][0] - t[4][0] == 60 and t[6][0] - t[5][0] == 60


def test_acompanantes_de_los_dos_temporizadores_en_la_vista_previa():
    """Al colocar, la vista previa dibuja el dispositivo y sus contactos (sin tocar el esquema)."""
    from dispositivos import datos_acompanantes, colocar_acompanantes
    for tipo, tn in (("CT_MFS21S", [["15", "16", "18"], ["25", "26", "28"]]), (re7ml.TYPE, [["15", "16", "18"]])):
        for rot in range(4):
            ghost = dict(type=tipo, x=100, y=60, rot=rot, flip=0, label="KT1", id=-1)
            aux = datos_acompanantes(ghost)
            assert [a["tn"] for a in aux] == tn and all(a["label"] == "KT1" and a["rot"] == rot for a in aux)
            p = Project()
            real = colocar_acompanantes(p, p.add_comp(tipo, 100, 60, rot, label="KT1"))
            assert [(c["x"], c["y"]) for c in real] == [(a["x"], a["y"]) for a in aux], "misma posición que al colocar"
    assert datos_acompanantes(dict(type="LAMP", x=0, y=0, label="H1")) == []


def test_re7ml_la_seleccion_rodea_todo_el_simbolo():
    """El símbolo va de -120 a 200 en x: el centro de su caja se desplaza 40 y el clic/selección lo cubren."""
    from model import TYPES, box_center
    from mouse import MouseMixin
    assert TYPES[re7ml.TYPE]["box"][0] - abs(TYPES[re7ml.TYPE]["box_off"][0]) == 120   # borde izquierdo -120
    assert TYPES[re7ml.TYPE]["box"][0] + TYPES[re7ml.TYPE]["box_off"][0] == 200         # borde derecho 200
    assert box_center(dict(type="LAMP", x=7, y=9)) == (7, 9), "los demás tipos, sin desplazamiento"
    p = Project()
    d = p.add_comp(re7ml.TYPE, 0, 0, label="-KT1")
    fake = type("F", (MouseMixin,), {})()
    fake.project = p
    assert fake.hit_comp(190, 0) is d and fake.hit_comp(-115, 0) is d and fake.hit_comp(230, 0) is None
    for rot, flip, ctr in ((0, 0, (40, 0)), (1, 0, (0, 40)), (2, 0, (-40, 0)), (3, 0, (0, -40)), (0, 1, (-40, 0))):
        d.update(rot=rot, flip=flip)
        assert box_center(d) == ctr, (rot, flip)
        from model import xform
        fx, fy = xform(190, 0, rot, flip)
        assert fake.hit_comp(fx, fy) is d, (rot, flip)


def test_re7ml_indicadores_del_simbolo():
    from dispositivos import REGISTRO
    sim, s0, sy, sx, d, cts = _circuito(0)
    disp = REGISTRO[d["type"]]
    assert disp.indicadores(sim, d) == [("U/T", False, False), ("R1", False, False)]
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    assert disp.indicadores(sim, d)[0] == ("U/T", True, True), "alimentado y contando: parpadea"
    _avanza(sim, 3.0)
    assert disp.indicadores(sim, d) == [("U/T", True, False), ("R1", True, False)]


def test_re7ml_el_abb_no_cambia_con_la_refactorizacion():
    from devices import ct_mfs
    c = dict(id=1, range=2, pot=(3 - 0.5) / 9.5)
    assert abs(ct_mfs.delay_of(c) - 3.0) < 1e-9


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
