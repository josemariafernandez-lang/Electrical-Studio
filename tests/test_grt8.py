"""Pruebas del temporizador GEYA GRT8-M1 (sin interfaz). Ejecutar: python tests/test_grt8.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document, Project
from sim import Simulator
from devices import grt8


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def _circuito(func=0, rango=1, pos=2):
    """Alimentación -> -S0 -> A1 del GRT8-M1 (A2 a neutro). -S1 une el neutro con S (disparo: tensión entre S y A1).
    Con su etiqueta: un
    contacto temporizado NA y NC y uno normal NA «23-24». Por defecto 3 s (10 s al 30 %)."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(grt8.TYPE, -40, 300, label="-KT1")                # A1 en (-100,220), A2 (-100,380), S (-20,220)
    p.add_comp("X_N", -100, 400, rot=2)
    s1 = p.add_comp("SW_NO", -20, 120, label="-S1")                  # entre el neutro y S
    p.add_wire(-20, 160, -20, 220)
    p.add_wire(-20, 80, 60, 80); p.add_wire(60, 80, 60, 380); p.add_wire(60, 380, -100, 380)
    cts = {t: p.add_comp(t, 600 + 100 * i, 100, label="-KT1")
           for i, t in enumerate(("TC_ON_NO", "TC_ON_NC", "CONT_NO"))}
    cts["CONT_NO"]["tn"] = ["23", "24"]
    d.update(func=func, range=rango, pot=grt8.pot_for(pos))
    return Simulator(p), s0, s1, d, cts


def test_grt8_ajustes_y_retardo():
    assert len(grt8.RANGES) == 10 and len(grt8.FUNCS) == 10 and [f[0] for f in grt8.FUNCS] == list("ABCDEFGHIJ")
    c = dict(range=1, pot=grt8.pot_for(2))
    assert grt8.settings(c) == (1, 2) and grt8.pct_of(c) == 30 and abs(grt8.delay_of(c) - 3.0) < 1e-9
    assert abs(grt8.delay_of(dict(range=0, pot=0.0)) - 0.1) < 1e-9, "0,1 s: 10 % de 1 s"
    assert abs(grt8.delay_of(dict(range=2, pot=0.0)) - 6.0) < 1e-9, "6 s: 10 % de 1 min"
    assert abs(grt8.delay_of(dict(range=4, pot=grt8.pot_for(9))) - 3600.0) < 1e-9, "100 % de 1 h"
    assert abs(grt8.delay_of(dict(range=7, pot=1.0)) - 864000.0) < 1e-9, "10 días"
    assert grt8.delay_of(dict(range=8, pot=1.0)) == 0.0 and grt8.forced(dict(range=8)) == "ON"
    assert grt8.forced(dict(range=9)) == "OFF" and grt8.forced(dict(range=3)) is None
    assert grt8.settings({}) == (grt8.DEFAULT_RANGE, grt8.DEFAULT_PCT_POS)
    assert [grt8.settings(dict(pot=grt8.pot_for(i)))[1] for i in range(10)] == list(range(10))
    assert grt8.pot_for(-4) == 0.0 and grt8.pot_for(40) == 1.0


def test_grt8_alimentacion_y_disparo_por_s():
    sim, s0, s1, d, cts = _circuito(4)                              # E: S controla
    no = cts["TC_ON_NO"]
    sim.toggle(s1["id"]); sim.step(0.1)
    assert not sim.is_closed(no) and grt8.leds(d, sim) == (False, False, False), "sin alimentación no hay nada"
    sim.toggle(s1["id"]); sim.step(0.1)
    assert not sim.is_closed(no) and sim.last.dev_in[d["id"]] == (False, False), "S abierta: sin tensión con A1"
    sim.toggle(s1["id"]); sim.step(0.1)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.is_closed(no), "alimentado y con tensión entre S y A1: conmuta"
    sim.toggle(s1["id"]); sim.step(0.1)
    assert sim.is_closed(no) and grt8.leds(d, sim)[1], "al abrir S empieza a contar"


def test_grt8_funcion_a_retardo_a_la_conexion():
    sim, s0, s1, d, cts = _circuito(0)
    no, nc, aux = cts["TC_ON_NO"], cts["TC_ON_NC"], cts["CONT_NO"]
    sim.step(0.1)
    assert grt8.leds(d, sim) == (False, False, False) and not sim.is_closed(no) and sim.is_closed(nc)
    sim.toggle(s1["id"])                                            # S cerrada: no interviene en A
    sim.toggle(s0["id"]); _avanza(sim, 2.0)
    assert grt8.leds(d, sim) == (True, True, False) and not sim.is_closed(no)
    _avanza(sim, 1.2)
    assert grt8.leds(d, sim) == (True, False, True) and sim.is_closed(no) and not sim.is_closed(nc)
    assert sim.is_closed(aux), "un contacto «2x» con la misma etiqueta también sigue al relé"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no) and grt8.leds(d, sim) == (False, False, False)


def test_grt8_funciones_b_c_d():
    sim, s0, s1, d, cts = _circuito(1)                              # B: intervalo a la conexión
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.is_closed(no)
    _avanza(sim, 3.0)
    assert not sim.is_closed(no), "B: vuelve a reposo pasado t"
    d["func"] = 2                                                   # C: intermitencia empezando en reposo
    sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no)
    _avanza(sim, 3.0); assert sim.is_closed(no)
    _avanza(sim, 3.0); assert not sim.is_closed(no)
    d["func"] = 3                                                   # D: empezando conmutado
    sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.is_closed(no)
    _avanza(sim, 3.0); assert not sim.is_closed(no)
    _avanza(sim, 3.0); assert sim.is_closed(no)


def test_grt8_funcion_e_retardo_a_la_desconexion():
    sim, s0, s1, d, cts = _circuito(4)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no), "alimentado sin S: reposo"
    sim.toggle(s1["id"]); sim.step(0.1)
    assert sim.is_closed(no)
    _avanza(sim, 5.0); assert sim.is_closed(no), "con S cerrada no cuenta"
    sim.toggle(s1["id"]); _avanza(sim, 2.0)
    assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 5.0)                         # S se vuelve a cerrar: cuenta a cero
    assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 2.8); assert sim.is_closed(no)
    _avanza(sim, 0.5); assert not sim.is_closed(no), "t después de abrir S"


def test_grt8_funcion_f_un_disparo():
    sim, s0, s1, d, cts = _circuito(5)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1)
    assert sim.is_closed(no), "flanco de subida de S"
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1)   # S se ignora durante la cuenta
    _avanza(sim, 2.5)
    assert sim.is_closed(no)
    _avanza(sim, 0.6); assert not sim.is_closed(no), "dura t desde el primer disparo"
    sim.step(0.1)
    assert not sim.is_closed(no), "con S aún cerrada no se redispara"
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1)
    assert sim.is_closed(no), "un nuevo flanco dispara otra vez"


def test_grt8_funcion_g_flanco_de_bajada():
    sim, s0, s1, d, cts = _circuito(6)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.toggle(s1["id"]); sim.step(0.1)
    assert not sim.is_closed(no), "S cerrada: nada"
    sim.toggle(s1["id"]); sim.step(0.1)
    assert sim.is_closed(no), "al abrir S conmuta"
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1)   # no redisparable
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.8); assert not sim.is_closed(no)


def test_grt8_funcion_h_retardo_a_la_conexion_y_a_la_desconexion():
    sim, s0, s1, d, cts = _circuito(7)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.step(0.1)
    sim.toggle(s1["id"]); _avanza(sim, 2.0)
    assert not sim.is_closed(no) and grt8.leds(d, sim)[1], "contando"
    _avanza(sim, 1.2); assert sim.is_closed(no), "tras t conmuta"
    _avanza(sim, 5.0); assert sim.is_closed(no), "sigue mientras S cerrada"
    sim.toggle(s1["id"]); _avanza(sim, 2.0); assert sim.is_closed(no)
    _avanza(sim, 1.2); assert not sim.is_closed(no), "t después de abrir S vuelve"
    # S se cierra y se abre antes de acabar la conexión: conecta igualmente y luego cuenta la desconexión
    sim.toggle(s1["id"]); _avanza(sim, 1.0); sim.toggle(s1["id"])
    _avanza(sim, 1.5); assert not sim.is_closed(no)
    _avanza(sim, 0.8); assert sim.is_closed(no), "a los 3 s conmuta"
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.8); assert not sim.is_closed(no), "y t después se suelta"


def test_grt8_funcion_i_enclavamiento():
    sim, s0, s1, d, cts = _circuito(8)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no)
    for esperado in (True, False, True):                            # cada cierre de S cambia la salida
        sim.toggle(s1["id"]); sim.step(0.1)
        assert sim.is_closed(no) == esperado
        _avanza(sim, 1.0); assert sim.is_closed(no) == esperado, "S mantenida: no vuelve a cambiar"
        sim.toggle(s1["id"]); sim.step(0.1)
        assert sim.is_closed(no) == esperado, "al soltar S, no cambia"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no), "sin alimentación vuelve a reposo"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no), "y al alimentar de nuevo empieza en reposo"


def test_grt8_funcion_j_generador_de_impulsos():
    sim, s0, s1, d, cts = _circuito(9)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); _avanza(sim, 2.5)
    assert not sim.is_closed(no)
    _avanza(sim, 0.7); assert sim.is_closed(no), "impulso a los 3 s"
    _avanza(sim, 0.6); assert not sim.is_closed(no), "dura 0,5 s"
    _avanza(sim, 20.0); assert not sim.is_closed(no), "un solo impulso"
    sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(s0["id"]); _avanza(sim, 3.2)
    assert sim.is_closed(no), "al volver a alimentar, otro impulso"


def test_grt8_rangos_on_y_off():
    sim, s0, s1, d, cts = _circuito(0, rango=grt8.RANGE_ON)
    no = cts["TC_ON_NO"]
    sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.is_closed(no) and grt8.leds(d, sim) == (True, False, True), "ON: conecta al alimentar, sin tiempo"
    d["func"] = 5                                                   # ON vale para cualquier función
    sim.step(0.1); assert sim.is_closed(no)
    d["range"] = grt8.RANGE_OFF
    sim.step(0.1); assert not sim.is_closed(no) and grt8.leds(d, sim) == (True, False, False), "OFF: nunca"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no)


def test_grt8_se_guarda_se_copia_y_texto():
    from dispositivos import REGISTRO
    p = Project()
    d = p.add_comp(grt8.TYPE, 0, 0, label="-KT1")
    d.update(range=5, pot=0.5, func=6)
    doc = Document([p])
    doc2 = Document()
    doc2.loads(doc.dumps())
    c = doc2.sheets[0].comps[0]
    assert (c["range"], c["pot"], c["func"]) == (5, 0.5, 6)
    doc2.sheets[0].paste(dict(kind="comp", data=dict(c)), 100, 0)
    c2 = doc2.sheets[0].comps[-1]
    assert (c2["range"], c2["pot"], c2["func"]) == (5, 0.5, 6)
    disp = REGISTRO[grt8.TYPE]
    assert disp.texto(dict(range=1, pot=grt8.pot_for(2))) == "3 s"
    assert disp.texto(dict(range=8)) == "ON" and disp.texto(dict(range=9)) == "OFF"


def test_grt8_catalogo_simbolo_y_acompanante():
    from biblioteca import apply_defaults
    from catalogo import TERM_NAMES
    from dispositivos import colocar_acompanantes, datos_acompanantes
    from model import TIMERS, TYPES, box_center
    t = TYPES[grt8.TYPE]
    assert TERM_NAMES[grt8.TYPE] == ["A1", "A2", "S"] and len(t["terms"]) == 3 and grt8.TYPE in TIMERS
    assert all(x % 20 == 0 and y % 20 == 0 for x, y in t["terms"]), "terminales en la rejilla"
    assert t["box"][0] - t["box_off"][0] == 80 and t["box"][0] + t["box_off"][0] == 100, "caja de -80 a 100"
    p = Project()
    d = p.add_comp(grt8.TYPE, 0, 0, label="-KT1")
    nuevos = colocar_acompanantes(p, d)
    assert len(nuevos) == 1 and nuevos[0]["tn"] == ["15", "16", "18"] and nuevos[0]["label"] == "-KT1"
    assert [a["tn"] for a in datos_acompanantes(dict(type=grt8.TYPE, x=0, y=0, rot=0, flip=0, label="K"))] == [["15", "16", "18"]]
    c = apply_defaults(dict(id=1, type=grt8.TYPE, x=0, y=0, rot=0, flip=0, label="-KT1"))
    assert c["maker"] == "GEYA" and c["ref"] == "GRT8-M1" and "10 funciones" in c["desc"]


def _circuito_s_a_fase(func):
    """Como _circuito, pero -S1 lleva a S la fase (la de antes de -S0), como en la hoja de características."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(grt8.TYPE, -40, 300, label="-KT1")
    p.add_comp("X_N", -100, 400, rot=2)
    s1 = p.add_comp("SW_NO", -20, 120, label="-S1")
    p.add_wire(-20, 160, -20, 220)
    p.add_wire(-20, 80, -60, 80); p.add_wire(-60, 80, -60, 20); p.add_wire(-60, 20, -100, 20)
    no = p.add_comp("TC_ON_NO", 600, 100, label="-KT1")
    d.update(func=func, range=1, pot=grt8.pot_for(2))
    return Simulator(p), s0, s1, d, no


def test_grt8_s_unida_a_la_fase_tambien_cierra():
    for func in (4, 5, 6, 8):                                       # E, F, G, I
        sim, s0, s1, d, no = _circuito_s_a_fase(func)
        sim.toggle(s0["id"]); sim.step(0.1)
        assert sim.last.dev_in[d["id"]] == (False, False)
        sim.toggle(s1["id"]); sim.step(0.1)
        assert sim.last.dev_in[d["id"]][0], f"función {func}: S con la fase cuenta como cerrada"
    sim, s0, s1, d, no = _circuito_s_a_fase(4)
    sim.toggle(s0["id"]); sim.toggle(s1["id"]); sim.step(0.1)
    assert sim.is_closed(no)


def test_grt8_j_con_pasos_grandes_se_ve_el_impulso():
    sim, s0, s1, d, cts = _circuito(9)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); vistos = 0
    for _ in range(12):
        sim.step(1.0)                                              # simulación rápida
        vistos += sim.is_closed(no)
    assert vistos >= 1 and not sim.is_closed(no)


def test_grt8_d_empieza_conmutado():
    sim, s0, s1, d, cts = _circuito(3)
    no = cts["TC_ON_NO"]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.is_closed(no), "D: al alimentar conmuta ya"
    _avanza(sim, 3.0); assert not sim.is_closed(no)


def test_grt8_indicadores_del_simbolo():
    from dispositivos import REGISTRO
    sim, s0, s1, d, cts = _circuito(0)
    disp = REGISTRO[d["type"]]
    assert disp.indicadores(sim, d) == [("Un", False, False), ("R", False, False)]
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    assert disp.indicadores(sim, d) == [("Un", True, True), ("R", False, False)], "Un parpadea mientras temporiza"
    _avanza(sim, 3.0)
    assert disp.indicadores(sim, d) == [("Un", True, False), ("R", True, False)]


def test_grt8_frontal_mandos_y_tamano():
    """El frontal mide lo mismo que los otros y sus selectores responden a clic, arrastre y rueda."""
    import sys, types
    from math import cos, radians, sin
    tk = types.ModuleType("tkinter")
    for n in ("Toplevel", "Canvas", "Label", "PhotoImage", "Tk", "Frame", "Misc"):
        setattr(tk, n, object)
    tk.X, tk.EventType, tk.TclError = "x", None, Exception
    previo = sys.modules.get("tkinter")
    sys.modules["tkinter"] = tk
    try:
        import importlib
        W = importlib.import_module("devices.grt8_win")
        assert W.SIZE == (240, 360)

        class App:
            dirty, sim = False, None
            def redraw(self): pass

        class Win(W.GRT8Window):
            def __init__(self):
                self.app, self.comp, self._grab = App(), dict(id=1, type=grt8.TYPE, label="-KT1"), None
            def refrescar(self): pass

        w, k = Win(), W.K
        ev = lambda x, y, num=1, delta=0: types.SimpleNamespace(x=x * k, y=y * k, num=num, delta=delta, state=0)

        def apunta(key, pos):                                       # punto sobre el rótulo de la posición `pos`
            cx, cy = W.KNOBS[key]
            a = radians(W.angle_of(pos))
            return cx + 1500 * sin(a), cy - 1500 * cos(a)
        assert w._which(*[v * k for v in W.KNOBS["pct"]]) == "pct" and w._which(7000 * k, 400 * k) is None
        for key in ("range", "pct", "func"):
            for pos in (0, 3, 9, 5):
                w._press(ev(*apunta(key, pos)))
                assert W.positions(w.comp)[key] == pos, (key, pos)
        w._press(ev(*apunta("range", 4)))
        w._press(ev(*W.KNOBS["range"], num=3)); assert w.comp["range"] == 3, "clic derecho: una atrás"
        for _ in range(20):
            w._wheel(ev(*W.KNOBS["func"]), 1)
        assert w.comp["func"] == 9, "la rueda llega al tope"
        w._wheel(ev(*W.KNOBS["func"]), -1); assert w.comp["func"] == 8
        w._press(ev(*apunta("pct", 1))); w._drag(ev(*apunta("pct", 8)))
        assert grt8.settings(w.comp)[1] == 8, "arrastrar mueve el selector"
        assert W.position_of(-170) == 0 and W.position_of(170) == 9 and W.position_of(0) in (4, 5)
    finally:
        if previo is None:
            del sys.modules["tkinter"]
        else:
            sys.modules["tkinter"] = previo
        for m in ("devices.grt8_win", "dispositivos_win", "tema"):
            sys.modules.pop(m, None)


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
