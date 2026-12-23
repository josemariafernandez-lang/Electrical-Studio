"""Pruebas del temporizador SAMWHA ERX-20 (sin interfaz). Ejecutar: python tests/test_erx20.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document, Project
from sim import Simulator
from devices import erx20


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def _circuito(fn=0, tm=0, xn=2):
    """Fase -> -S0 -> A1 (A2 a neutro). -S1 une el neutro con T. Contactos con la etiqueta: NA y NC temporizados.
    Por defecto retardo de 3 s (tm 1 s, Xn 0,3 -> aquí tm 1 s x 0,3 = 0,3 s: se ajusta con `tm`/`xn`)."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(erx20.TYPE, -40, 300, label="-KT1")
    p.add_comp("X_N", -100, 400, rot=2)
    s1 = p.add_comp("SW_NO", -20, 120, label="-S1")
    p.add_wire(-20, 160, -20, 220)
    p.add_wire(-20, 80, 60, 80); p.add_wire(60, 80, 60, 380); p.add_wire(60, 380, -100, 380)
    no = p.add_comp("TC_ON_NO", 600, 100, label="-KT1")
    nc = p.add_comp("TC_ON_NC", 700, 100, label="-KT1")
    d.update(fn=fn, tm=tm, xn=xn)
    return Simulator(p), s0, s1, d, no, nc


# tm = 2 (10 s) y xn = 2 (x0,3): retardo de 3 s
T3 = dict(tm=2, xn=2)


def test_erx20_ajustes():
    assert abs(erx20.delay_of(dict(tm=7, xn=4)) - 1800) < 1e-9, "ejemplo de la hoja: 60 min x 0,5"
    assert abs(erx20.delay_of(dict(tm=6, xn=4)) - 900) < 1e-9, "30 min x 0,5 = 15 min"
    assert abs(erx20.delay_of(dict(tm=0, xn=0)) - 0.1) < 1e-9 and abs(erx20.delay_of(dict(tm=9, xn=9)) - 108000) < 1e-6
    assert [t[1] for t in erx20.TM] == ["1s", "5s", "10s", "30s", "60s", "10min", "30min", "60min", "10h", "30h"]
    assert erx20.func_of({}) == 7 and erx20.delay_of({}) == 3600.0 and erx20.func_of(dict(fn=99)) == 9
    assert len(erx20.FUNCIONES) == 10 and erx20.FUNCS[9][0] == "10"


def test_erx20_f1_retardo_a_la_conexion():
    sim, s0, s1, d, no, nc = _circuito(0, **T3)
    sim.step(0.1); assert not sim.is_closed(no) and sim.is_closed(nc)
    sim.toggle(s0["id"]); _avanza(sim, 2.0)
    assert erx20.leds(d, sim) == (True, True, False) and not sim.is_closed(no)
    _avanza(sim, 1.2); assert sim.is_closed(no) and not sim.is_closed(nc) and erx20.leds(d, sim) == (True, False, True)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s0["id"]); _avanza(sim, 2.0); assert not sim.is_closed(no), "al volver a alimentar, cuenta de nuevo"


def test_erx20_f2_retardo_a_la_desconexion():
    sim, s0, s1, d, no, nc = _circuito(1, **T3)
    sim.toggle(s0["id"]); sim.step(0.1); assert sim.is_closed(no), "conmuta al alimentar"
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.7); assert not sim.is_closed(no)


def test_erx20_f3_retardo_a_la_conexion_con_control():
    sim, s0, s1, d, no, nc = _circuito(2, **T3)
    sim.toggle(s0["id"]); _avanza(sim, 5.0); assert not sim.is_closed(no), "sin T no hay cuenta"
    sim.toggle(s1["id"]); _avanza(sim, 2.5); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 0.5); assert not sim.is_closed(no)             # T se abre: se borra
    sim.toggle(s1["id"]); _avanza(sim, 2.5); assert not sim.is_closed(no), "vuelve a contar desde cero"
    _avanza(sim, 0.7); assert sim.is_closed(no)
    _avanza(sim, 5.0); assert sim.is_closed(no), "sigue mientras T esté cerrada"
    sim.toggle(s1["id"]); sim.step(0.1); assert not sim.is_closed(no)


def test_erx20_f4_retardo_a_la_desconexion_con_control():
    sim, s0, s1, d, no, nc = _circuito(3, **T3)
    sim.toggle(s0["id"]); _avanza(sim, 1.0); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no), "conmuta al cerrar T"
    _avanza(sim, 5.0); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 2.0); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 5.0); assert sim.is_closed(no), "T se cierra durante la cuenta: se borra"
    sim.toggle(s1["id"]); _avanza(sim, 2.8); assert sim.is_closed(no)
    _avanza(sim, 0.5); assert not sim.is_closed(no)


def test_erx20_f5_un_disparo_flanco_de_subida():
    sim, s0, s1, d, no, nc = _circuito(4, **T3)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1)          # T se ignora contando
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.6); assert not sim.is_closed(no), "T sigue cerrada: no vuelve a disparar"
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)


def test_erx20_f6_un_disparo_flanco_de_bajada():
    sim, s0, s1, d, no, nc = _circuito(5, **T3)
    sim.toggle(s0["id"]); sim.toggle(s1["id"]); _avanza(sim, 1.0); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.6); assert not sim.is_closed(no)


def test_erx20_f7_conexion_y_desconexion_con_control():
    sim, s0, s1, d, no, nc = _circuito(6, **T3)
    sim.toggle(s0["id"]); sim.toggle(s1["id"]); _avanza(sim, 2.0); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 1.0); assert not sim.is_closed(no)              # abrir T borra la cuenta
    sim.toggle(s1["id"]); _avanza(sim, 2.5); assert not sim.is_closed(no)
    _avanza(sim, 0.7); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 2.5); assert sim.is_closed(no), "al abrir T sigue t más"
    _avanza(sim, 0.7); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 3.2); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 2.0); sim.toggle(s1["id"]); _avanza(sim, 5.0)
    assert sim.is_closed(no), "T se cierra durante la cuenta de desconexión: sigue conmutado"


def test_erx20_f8_impulso_en_cada_cambio_de_t():
    sim, s0, s1, d, no, nc = _circuito(7, **T3)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    _avanza(sim, 3.0); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no), "también al abrir T"
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1)
    _avanza(sim, 3.0); assert not sim.is_closed(no), "los cambios durante el impulso se ignoran"


def test_erx20_f9_intermitente():
    sim, s0, s1, d, no, nc = _circuito(8, **T3)
    sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1); assert sim.is_closed(no), "empieza conmutado"
    _avanza(sim, 2.8); assert sim.is_closed(no)
    _avanza(sim, 0.6); assert not sim.is_closed(no)
    _avanza(sim, 3.0); assert sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)


def test_erx20_f10_intermitente_con_control():
    sim, s0, s1, d, no, nc = _circuito(9, **T3)
    sim.toggle(s0["id"]); _avanza(sim, 4.0); assert not sim.is_closed(no), "sin T no parpadea"
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    _avanza(sim, 3.0); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no), "al cerrar T empieza de nuevo conmutado"


def test_erx20_indicadores_y_texto():
    from dispositivos import REGISTRO
    sim, s0, s1, d, no, nc = _circuito(0, **T3)
    disp = REGISTRO[d["type"]]
    assert disp.indicadores(sim, d) == [("Un", False, False), ("R", False, False)]
    assert disp.texto(d) == "3 s"
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    assert disp.indicadores(sim, d) == [("Un", True, True), ("R", False, False)], "Un parpadea contando"
    assert disp.texto(d, sim) == "1.0/3 s" and not erx20.senal_t(d, sim)
    sim.toggle(s1["id"]); sim.step(0.1); assert erx20.senal_t(d, sim), "indicador S: T cerrada"
    _avanza(sim, 3.0)
    assert disp.indicadores(sim, d) == [("Un", True, False), ("R", True, False)]


def test_erx20_se_guarda_catalogo_y_simbolo():
    from biblioteca import apply_defaults
    from catalogo import TERM_NAMES
    from dispositivos import colocar_acompanantes
    from model import TIMERS, TYPES, CATEGORIES, SUBCATEGORIES
    p = Project()
    d = p.add_comp(erx20.TYPE, 0, 0, label="-KT1")
    d.update(fn=6, tm=3, xn=7)
    doc = Document([p]); doc2 = Document(); doc2.loads(doc.dumps())
    c = doc2.sheets[0].comps[0]
    assert (c["fn"], c["tm"], c["xn"]) == (6, 3, 7)
    assert TERM_NAMES[erx20.TYPE] == ["A1", "A2", "T"] and erx20.TYPE in TIMERS
    assert TYPES[erx20.TYPE]["box"] == TYPES["GRT8M1"]["box"]
    nuevos = colocar_acompanantes(p, d)
    assert len(nuevos) == 1 and nuevos[0]["tn"] == ["2", "1", "3"], "común 2, reposo 1, activado 3"
    c = apply_defaults(dict(id=1, type=erx20.TYPE, x=0, y=0, rot=0, flip=0, label="-KT1"))
    assert c["maker"] == "SAMWHA" and c["ref"] == "ERX-20"
    cat = [n for n, _, _ in CATEGORIES].index("Temporizadores y contadores")
    assert erx20.TYPE in SUBCATEGORIES[cat][0][2] and erx20.TYPE in CATEGORIES[cat][2]


def test_erx20_frontal_mandos():
    import sys, types
    tk = types.ModuleType("tkinter")
    for n in ("Toplevel", "Canvas", "Label", "PhotoImage", "Tk", "Frame", "Misc"):
        setattr(tk, n, object)
    tk.X, tk.EventType, tk.TclError = "x", None, Exception
    previo = sys.modules.get("tkinter")
    sys.modules["tkinter"] = tk
    try:
        import importlib
        W = importlib.import_module("devices.erx20_win")
        assert W.SIZE == (240, 360)
        for i in range(10):
            assert W.position_of(W.angle_of(i)) == i, i
        assert abs((W.angle_of(8)) % 360) < 1e-9, "la posición 9 apunta hacia arriba"

        class App:
            dirty, sim = False, None
            def redraw(self): pass

        class Win(W.ERX20Window):
            def __init__(self):
                self.app, self.comp = App(), dict(id=1, type=erx20.TYPE, label="-KT1", fn=0, tm=0, xn=0)
            def refrescar(self): pass

        w, k = Win(), W.K
        import math
        for key, (cx, cy) in W.KNOBS.items():
            for i in (0, 1, 5, 8, 9):                                  # apuntar con el ratón a cada posición
                a = math.radians(W.angle_of(i))
                x, y = cx + 1200 * math.sin(a), cy - 1200 * math.cos(a)
                w._press(types.SimpleNamespace(x=x * k, y=y * k, num=1, delta=0))
                assert w.comp[key] == i, (key, i)
        x, y = W.KNOBS["fn"]
        w._press(types.SimpleNamespace(x=x * k, y=y * k, num=3, delta=0)); assert w.comp["fn"] == 8, "clic derecho: atrás"
    finally:
        if previo is None:
            del sys.modules["tkinter"]
        else:
            sys.modules["tkinter"] = previo
        for m in ("devices.erx20_win", "devices.grt8_win", "dispositivos_win", "tema"):
            sys.modules.pop(m, None)


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)
    print("Todas las pruebas pasan.")


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
