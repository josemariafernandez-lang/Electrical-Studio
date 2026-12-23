"""Pruebas del temporizador digital SAMWHA MCB-10 (sin interfaz). Ejecutar: python tests/test_mcb10.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document, Project
from sim import Simulator
from devices import mcb10


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def _circuito(fn=0, v1=3, u1=4, v2=3, u2=4, cnt=0):
    """Fase -> -S0 -> A1 (A2 a neutro). -S1 une el neutro con T. Contactos con la etiqueta: NA y NC temporizados.
    Por defecto t = 3 s (unidad s)."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(mcb10.TYPE, -40, 300, label="-KT1")
    p.add_comp("X_N", -100, 400, rot=2)
    s1 = p.add_comp("SW_NO", -20, 120, label="-S1")
    p.add_wire(-20, 160, -20, 220)
    p.add_wire(-20, 80, 60, 80); p.add_wire(60, 80, 60, 380); p.add_wire(60, 380, -100, 380)
    no = p.add_comp("TC_ON_NO", 600, 100, label="-KT1")
    nc = p.add_comp("TC_ON_NC", 700, 100, label="-KT1")
    d.update(fn=fn, v1=v1, u1=u1, v2=v2, u2=u2, cnt=cnt)
    return Simulator(p), s0, s1, d, no, nc


def test_mcb10_ajustes_y_unidades():
    t = mcb10.t_of
    assert t(dict(u1=0, v1=599)) == 599 * 60 and t(dict(u1=1, v1=125)) == 125, "h:m en minutos, m:s en segundos"
    assert t(dict(u1=2, v1=999)) == 23 * 3600, "las horas llegan a 23"
    assert t(dict(u1=3, v1=10)) == 600 and t(dict(u1=4, v1=45)) == 45
    assert abs(t(dict(u1=7, v1=1)) - 0.1) < 1e-9, "0,1 s es el mínimo"
    assert abs(t(dict(u1=5, v1=999)) - 99.9 * 3600) < 1e-6 and abs(t(dict(u1=6, v1=15)) - 90) < 1e-9
    assert t(dict(u1=0, v1=900)) == 599 * 60, "se acota al máximo de la unidad"
    assert mcb10.func_of({}) == 9 and mcb10.t_of({}) == 3600 and mcb10.t_of({}, 2) == 3600 and not mcb10.cuenta_atras({})
    assert mcb10.LETRAS == "AbCdEFGHLn" and len(mcb10.FUNCIONES) == 10
    assert mcb10.dos_tiempos(dict(fn=8)) and mcb10.dos_tiempos(dict(fn=9)) and not mcb10.dos_tiempos(dict(fn=7))


def test_mcb10_cifras_de_la_pantalla():
    assert mcb10.cifras(50, 1) == (["0", "5", "0"], True, None), "0:50"
    assert mcb10.cifras(120, 1) == (["2", "0", "0"], True, None), "2:00"
    assert mcb10.cifras(599, 0) == (["9", "5", "9"], True, None)
    assert mcb10.cifras(7, 4) == ([" ", " ", "7"], False, None) and mcb10.cifras(59, 3)[0] == [" ", "5", "9"]
    assert mcb10.cifras(999, 5) == (["9", "9", "9"], False, 1), "99.9"
    assert mcb10.cifras(5, 7) == ([" ", "0", "5"], False, 1), "0.5"


def test_mcb10_funcion_a():
    sim, s0, s1, d, no, nc = _circuito(0)
    sim.step(0.1); assert not sim.is_closed(no) and sim.is_closed(nc)
    sim.toggle(s0["id"]); _avanza(sim, 2.0)
    assert mcb10.leds(d, sim) == (True, True, False) and not sim.is_closed(no)
    _avanza(sim, 1.2); assert sim.is_closed(no) and not sim.is_closed(nc)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)


def test_mcb10_funcion_b():
    sim, s0, s1, d, no, nc = _circuito(1)
    sim.toggle(s0["id"]); sim.step(0.1); assert sim.is_closed(no)
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.7); assert not sim.is_closed(no)


def test_mcb10_funcion_c():
    sim, s0, s1, d, no, nc = _circuito(2)
    sim.toggle(s0["id"]); _avanza(sim, 5.0); assert not sim.is_closed(no), "sin T no cuenta"
    sim.toggle(s1["id"]); _avanza(sim, 2.5); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 0.5); sim.toggle(s1["id"]); _avanza(sim, 2.5); assert not sim.is_closed(no)
    _avanza(sim, 0.7); assert sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert not sim.is_closed(no)


def test_mcb10_funcion_d_conmuta_como_mucho_t_y_sigue_a_t():
    sim, s0, s1, d, no, nc = _circuito(3)
    sim.toggle(s0["id"]); _avanza(sim, 1.0); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no), "conmuta al cerrar T"
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.7); assert not sim.is_closed(no), "acaba t aunque T siga cerrada"
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1)
    assert sim.is_closed(no); _avanza(sim, 1.0)
    sim.toggle(s1["id"]); sim.step(0.1); assert not sim.is_closed(no), "T se abre antes: suelta y se borra"
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no) and sim.dev_state[d["id"]] is not None
    _avanza(sim, 2.5); assert sim.is_closed(no), "empieza de nuevo: cuenta t completo"


def test_mcb10_funciones_e_y_f():
    sim, s0, s1, d, no, nc = _circuito(4)                        # E: flanco de subida
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1)      # T se ignora contando
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.6); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(5)                        # F: flanco de bajada
    sim.toggle(s0["id"]); sim.toggle(s1["id"]); _avanza(sim, 1.0); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.6); assert not sim.is_closed(no)


def test_mcb10_funcion_g():
    sim, s0, s1, d, no, nc = _circuito(6, v1=3, v2=5)               # ton 3 s, toff 5 s
    sim.toggle(s0["id"]); sim.toggle(s1["id"]); _avanza(sim, 2.0); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 1.0); assert not sim.is_closed(no), "T se abre contando: se borra"
    sim.toggle(s1["id"]); _avanza(sim, 3.2); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 4.5); assert sim.is_closed(no), "al abrir T sigue conmutado toff"
    _avanza(sim, 0.7); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 3.2); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 2.0); sim.toggle(s1["id"]); _avanza(sim, 9.0)
    assert sim.is_closed(no), "T se cierra durante toff: sigue conmutado"
    assert mcb10.FUNCS[6] == ("G", "Retardo conexión-desconexión") and mcb10.dos_tiempos(d)


def test_mcb10_funcion_h_pulso_que_se_reinicia():
    sim, s0, s1, d, no, nc = _circuito(7)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 2.0); assert sim.is_closed(no), "abrir T no lo interrumpe"
    sim.toggle(s1["id"]); sim.step(0.1)                           # nuevo cierre: empieza otra vez
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.7); assert not sim.is_closed(no)


def test_mcb10_funcion_l_con_ton_y_toff_distintos():
    sim, s0, s1, d, no, nc = _circuito(8, v1=2, v2=4)             # ton 2 s, toff 4 s
    sim.toggle(s0["id"]); sim.step(0.1); assert sim.is_closed(no), "empieza conmutado"
    _avanza(sim, 1.7); assert sim.is_closed(no)
    _avanza(sim, 0.5); assert not sim.is_closed(no)
    _avanza(sim, 3.5); assert not sim.is_closed(no)
    _avanza(sim, 0.7); assert sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)


def test_mcb10_funcion_n_con_control():
    sim, s0, s1, d, no, nc = _circuito(9, v1=2, v2=3)
    sim.toggle(s0["id"]); _avanza(sim, 4.0); assert not sim.is_closed(no), "sin T no parpadea"
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    _avanza(sim, 2.2); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert not sim.is_closed(no), "T se abre: suelta y se borra"
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no), "al cerrar T vuelve a empezar conmutado"


def test_mcb10_menu_de_botones():
    """Secuencia de la hoja (función A): SET&ADJ -> A -> SET -> on + unidad -> SET -> valor -> SET -> flecha -> SET -> A."""
    c = dict(fn=0, u1=4, v1=10, u2=4, v2=5, cnt=0)
    m = mcb10.Menu()
    assert m.estado == "run"
    m.set(c); assert m.estado == "run", "SET en marcha no hace nada"
    m.larga(c); assert m.estado == "fu"
    assert m.adj(c) is True and c["fn"] == 1, "ADJ cambia la función"
    m.adj(c); m.adj(c)
    for _ in range(7):
        m.adj(c)
    assert c["fn"] == 0, "da la vuelta A..n"
    m.set(c); assert m.estado == "onu"
    m.adj(c); assert c["u1"] == 3, "S -> M"
    m.adj(c); assert c["u1"] == 2, "M -> H"
    m.set(c); assert m.estado == "onv"
    m.adj(c, 1); assert c["v1"] == 11
    m.adj(c, 100); assert c["v1"] == (11 + 100) % 24, "horas: da la vuelta en 24"
    m.set(c); assert m.estado == "cnt", "una función con un solo tiempo salta del valor al sentido de la cuenta"
    m.adj(c); assert c["cnt"] == 1
    m.set(c); assert m.estado == "fu", "SET en el sentido de la cuenta vuelve a la función"
    m.larga(c); assert m.estado == "run", "pulsación larga dentro del menú: sale"
    c.update(fn=8); m.larga(c); m.set(c)                          # L: dos tiempos
    m.set(c); assert m.estado == "onv"
    m.set(c); assert m.estado == "off", "«oFF» sin elegir unidad: usa la de ton"
    m.set(c); assert m.estado == "offv"
    m.adj(c, 1); assert c["v2"] == 6
    m.set(c); assert m.estado == "cnt"
    m.larga(c); assert m.estado == "run"
    c.update(u1=0, v1=599); m.larga(c); m.set(c); m.set(c); m.adj(c, 1); assert c["v1"] == 0 and m.estado == "onv"
    m.estado = "onu"; c.update(u1=1, v1=900); m.adj(c); assert c["u1"] == 0 and c["v1"] == 599, "se acota al máximo"
    orden = []
    c["u1"] = 4
    for _ in range(8):
        orden.append(c["u1"]); m.adj(c)
    assert orden == [4, 3, 2, 1, 0, 4, 3, 2] and c["u1"] == 1, "S, M, H, S M, H M y otra vez S"
    c["u1"] = 7; m.estado = "onu"; m.adj(c); assert c["u1"] == 4, "una unidad decimal guardada pasa a S"
    for u, vmax in ((4, 59), (3, 59), (2, 23)):                 # S y M vuelven a 0 al llegar a 60; H al llegar a 24
        c.update(u1=u, v1=vmax - 1); m.estado = "onv"
        m.adj(c); assert c["v1"] == vmax
        m.adj(c); assert c["v1"] == 0, (u, vmax)


def test_mcb10_pantallas_del_menu():
    sim, s0, s1, d, no, nc = _circuito(0)
    sim.toggle(s0["id"]); sim.step(0.1)
    m = mcb10.Menu(); m.larga(d)
    p = m.pantalla(d, sim)                                      # función: solo la letra, en la cifra pequeña
    assert p.letra == "A" and p.arriba == [" "] * 3 and p.abajo == [" "] * 3 and p.unidades == "" and p.flecha is None
    m.set(d); p = m.pantalla(d, sim)                            # «on» con la unidad
    assert p.arriba == ["o", "n", " "] and p.unidades == "S" and p.letra == " " and p.parpadea == "unidad"
    m.set(d); p = m.pantalla(d, sim)                            # valor
    assert p.abajo == [" ", " ", "3"] and p.arriba == [" "] * 3 and p.unidades == "", "el valor va en la fila de abajo"
    assert p.letra == " " and p.parpadea == "abajo"
    m.set(d); p = m.pantalla(d, sim)                            # sentido de la cuenta: solo la flecha
    assert p.flecha == "u" and p.arriba == [" "] * 3 and p.unidades == "" and p.parpadea == "flecha"
    d["cnt"] = 1; assert m.pantalla(d, sim).flecha == "d"
    m.set(d); assert m.estado == "fu"


def test_mcb10_pantalla_en_marcha():
    sim, s0, s1, d, no, nc = _circuito(0, v1=3)
    m = mcb10.Menu()
    p = m.pantalla(d, sim)
    assert p.arriba == [" "] * 3 and p.abajo == [" "] * 3 and p.unidades == "", "sin alimentación, apagada"
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    p = m.pantalla(d, sim)
    assert p.letra == "A" and p.abajo == [" ", " ", "3"] and p.unidades == "S" and p.flecha == "u"
    assert p.arriba == [" ", " ", "1"] and p.flecha_parpadea, "▲ cuenta lo transcurrido y la flecha parpadea"
    d["cnt"] = 1; p = m.pantalla(d, sim)
    assert p.arriba == [" ", " ", "2"] and p.flecha == "d", "▼ muestra lo que queda"
    d["u1"], d["v1"] = 1, 125; p = m.pantalla(d, sim)
    assert p.abajo == ["2", "0", "5"] and p.dos_puntos_abajo and p.unidades == "MS"
    d["u1"], d["v1"], d["cnt"] = 4, 3, 0
    _avanza(sim, 3.0)
    p = m.pantalla(d, sim)
    assert p.arriba == [" ", " ", "3"] and not p.flecha_parpadea


def test_mcb10_pantalla_de_l_usa_la_unidad_de_cada_fase():
    sim, s0, s1, d, no, nc = _circuito(8, v1=50, u1=1, v2=2)        # ton 0:50 y toff 0:02, los dos en m:s
    sim.toggle(s0["id"]); _avanza(sim, 10.0)
    p = mcb10.Menu().pantalla(d, sim)
    assert p.abajo == ["0", "5", "0"] and p.unidades == "MS" and p.arriba == ["0", "1", "0"]
    _avanza(sim, 41.0)                                              # ya en toff (51 s)
    p = mcb10.Menu().pantalla(d, sim)
    assert p.abajo == ["0", "0", "2"] and p.unidades == "MS", "toff usa la unidad de ton"


def test_mcb10_indicadores_y_texto():
    from dispositivos import REGISTRO
    sim, s0, s1, d, no, nc = _circuito(0)
    disp = REGISTRO[d["type"]]
    assert disp.indicadores(sim, d) == [("Un", False, False), ("R", False, False)]
    assert disp.texto(d) == "3 s"
    d.update(fn=8, v1=2, v2=5); assert disp.texto(d) == "2 s / 5 s"
    d.update(fn=0, v1=3)
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    assert disp.indicadores(sim, d) == [("Un", True, True), ("R", False, False)]
    assert disp.texto(d, sim) == "1.0/3 s"
    _avanza(sim, 3.0)
    assert disp.indicadores(sim, d) == [("Un", True, False), ("R", True, False)]


def test_mcb10_se_guarda_catalogo_y_simbolo():
    from biblioteca import apply_defaults
    from catalogo import TERM_NAMES
    from dispositivos import colocar_acompanantes
    from model import TIMERS, TYPES, CATEGORIES, SUBCATEGORIES
    p = Project()
    d = p.add_comp(mcb10.TYPE, 0, 0, label="-KT1")
    d.update(fn=9, u1=1, v1=50, v2=120, cnt=1)
    doc = Document([p]); doc2 = Document(); doc2.loads(doc.dumps())
    c = doc2.sheets[0].comps[0]
    assert (c["fn"], c["u1"], c["v1"], c["v2"], c["cnt"]) == (9, 1, 50, 120, 1)
    assert TERM_NAMES[mcb10.TYPE] == ["A1", "A2", "T"] and mcb10.TYPE in TIMERS
    assert TYPES[mcb10.TYPE]["box"] == TYPES["ERX20"]["box"] and TYPES[mcb10.TYPE]["terms"] == TYPES["ERX20"]["terms"]
    nuevos = colocar_acompanantes(p, d)
    assert len(nuevos) == 1 and nuevos[0]["tn"] == ["2", "1", "3"]
    c = apply_defaults(dict(id=1, type=mcb10.TYPE, x=0, y=0, rot=0, flip=0, label="-KT1"))
    assert c["maker"] == "SAMWHA" and c["ref"] == "MCB-10"
    cat = [n for n, _, _ in CATEGORIES].index("Temporizadores y contadores")
    assert mcb10.TYPE in SUBCATEGORIES[cat][0][2] and mcb10.TYPE in CATEGORIES[cat][2]


def test_mcb10_frontal_botones():
    import sys, types
    tk = types.ModuleType("tkinter")
    for n in ("Toplevel", "Canvas", "Label", "PhotoImage", "Tk", "Frame", "Misc"):
        setattr(tk, n, object)
    tk.X, tk.EventType, tk.TclError = "x", None, Exception
    previo = sys.modules.get("tkinter")
    sys.modules["tkinter"] = tk
    try:
        import importlib
        W = importlib.import_module("devices.mcb10_win")
        assert W.SIZE == (240, 360)
        sim, s0, s1, d, no, nc = _circuito(0)
        sim.toggle(s0["id"]); sim.step(0.1)                         # alimentado

        class App:
            dirty = False
            def redraw(self): pass
        app = App(); app.sim = sim

        class Win(W.MCB10Window):
            def __init__(self):
                self.app, self.comp, self.menu = app, d, W.mcb10.Menu()
                self._pulsado, self._larga, self._rep, self._n_rep = set(), None, None, 0
                self._tocado, self.trabajos = 0, {}
            def refrescar(self): pass
            def after(self, ms, fn):
                self.trabajos[len(self.trabajos)] = (ms, fn); return len(self.trabajos) - 1
            def after_cancel(self, j): self.trabajos.pop(j, None)

        w, k = Win(), W.K
        ev = lambda xy: types.SimpleNamespace(x=xy[0] * k, y=xy[1] * k, num=1, delta=0, state=0)
        SET, ADJ = W.BTN["set"], W.BTN["adj"]
        assert w._boton(*[v * k for v in SET]) == "set" and w._boton(*[v * k for v in ADJ]) == "adj"
        assert w._boton(500 * k, 500 * k) is None
        w._press(ev(SET)); (ms, fn), = w.trabajos.values(); assert ms == W.LARGA_MS
        w.trabajos.clear(); fn()
        w._release(ev(SET)); assert w.menu.estado == "fu", "SET mantenido 2 s: entra en el menú"
        w._press(ev(ADJ)); w._release(ev(ADJ)); assert d["fn"] == 1, "ADJ cambia la función"
        w._press(ev(SET)); w.trabajos.clear(); w._release(ev(SET)); assert w.menu.estado == "onu", "SET corto: siguiente"
        w._press(ev(SET)); w.trabajos.clear(); w._release(ev(SET)); assert w.menu.estado == "onv"
        v0 = d["v1"]
        w._press(ev(ADJ)); assert d["v1"] == v0 + 1
        (ms, fn), = w.trabajos.values(); assert ms == W.REPITE_PRIMERA_MS
        w.trabajos.clear(); fn(); assert d["v1"] == v0 + 2, "mantenido repite"
        w._release(ev(ADJ)); assert not w.trabajos
        w._press(ev(SET)); (ms, fn), = w.trabajos.values(); w.trabajos.clear(); fn()
        w._release(ev(SET)); assert w.menu.estado == "run", "SET largo dentro del menú: sale"
        w._press(ev(ADJ)); (ms, fn), = w.trabajos.values(); w.trabajos.clear(); fn()
        w._release(ev(ADJ)); assert w.menu.estado == "fu", "ADJ mantenido en marcha también entra"
        sim.toggle(s0["id"]); sim.step(0.1)                         # sin alimentación no actúan
        w.menu.estado = "run"; w._press(ev(SET)); assert not w.trabajos
    finally:
        if previo is None:
            del sys.modules["tkinter"]
        else:
            sys.modules["tkinter"] = previo
        for m in ("devices.mcb10_win", "dispositivos_win", "tema"):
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
