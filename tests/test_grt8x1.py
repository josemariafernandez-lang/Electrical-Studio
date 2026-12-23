"""Pruebas del temporizador digital GEYA GRT8-X1 (sin interfaz). Ejecutar: python tests/test_grt8x1.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document, Project
from sim import Simulator
from devices import grt8x1


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def _circuito(func, t1=2, t2=1, b1=0, b2=0, modo=0):
    """Fase -> -S0 -> A1 (A2 a neutro). -S1 une el neutro con S. Contactos con la etiqueta: NA temporizado y NC."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(grt8x1.TYPE, -40, 300, label="-KT1")
    p.add_comp("X_N", -100, 400, rot=2)
    s1 = p.add_comp("SW_NO", -20, 120, label="-S1")
    p.add_wire(-20, 160, -20, 220)
    p.add_wire(-20, 80, 60, 80); p.add_wire(60, 80, 60, 380); p.add_wire(60, 380, -100, 380)
    no = p.add_comp("TC_ON_NO", 600, 100, label="-KT1")
    nc = p.add_comp("TC_ON_NC", 700, 100, label="-KT1")
    d.update(func=func - 1, t1=t1, t2=t2, b1=b1, b2=b2, modo=modo)
    return Simulator(p), s0, s1, d, no, nc


def _on(sim, s0):
    sim.toggle(s0["id"]); sim.step(0.1)


def test_x1_ajustes_y_bases():
    c = dict(t1=10, b1=0)
    assert grt8x1.t_of(c, 1) == 10 and grt8x1.func_of({}) == 19 and grt8x1.t_of({}, 2) == 3 and grt8x1.t_of({}, 1) == 5
    for b, seg in enumerate((1, 60, 3600, 86400, 0.1, 6, 360, 8640)):
        assert abs(grt8x1.t_of(dict(t1=1, b1=b), 1) - seg) < 1e-9
    assert abs(grt8x1.t_of(dict(t1=99, b1=3), 1) - 99 * 86400) < 1e-6, "hasta 99 días"
    assert grt8x1.t_of(dict(t1=500), 1) == 99 and grt8x1.func_of(dict(func=77)) == 19
    assert len(grt8x1.FUNCS) == 20 and grt8x1.dos_tiempos(dict(func=2)) and not grt8x1.dos_tiempos(dict(func=0))
    assert grt8x1.sin_tiempos(dict(func=10)) and grt8x1.sin_tiempos(dict(func=18))


def test_x1_funciones_de_alimentacion():
    sim, s0, s1, d, no, nc = _circuito(1)                     # 01 retardo a la conexión
    sim.step(0.1); assert not sim.is_closed(no)
    _on(sim, s0); _avanza(sim, 1.5); assert not sim.is_closed(no)
    _avanza(sim, 0.6); assert sim.is_closed(no) and not sim.is_closed(nc)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(2)                     # 02 intervalo
    _on(sim, s0); assert sim.is_closed(no)
    _avanza(sim, 1.5); assert sim.is_closed(no); _avanza(sim, 0.6); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(3)                     # 03 reposo t1=2, conmutado t2=1
    _on(sim, s0); assert not sim.is_closed(no)
    _avanza(sim, 2.0); assert sim.is_closed(no)
    _avanza(sim, 1.0); assert not sim.is_closed(no)
    _avanza(sim, 2.0); assert sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(4)                     # 04 conmutado t2=1, reposo t1=2
    _on(sim, s0); assert sim.is_closed(no)
    _avanza(sim, 1.0); assert not sim.is_closed(no)
    _avanza(sim, 2.0); assert sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(5)                     # 05 un impulso: espera t1=2, impulso t2=1
    _on(sim, s0); assert not sim.is_closed(no)
    _avanza(sim, 2.0); assert sim.is_closed(no)
    _avanza(sim, 1.0); assert not sim.is_closed(no)
    _avanza(sim, 5.0); assert not sim.is_closed(no), "un solo impulso"


def test_x1_funciones_con_s():
    s_on = lambda sim, s1: (sim.toggle(s1["id"]), sim.step(0.1))
    sim, s0, s1, d, no, nc = _circuito(6)                     # 06 S cerrada t1 -> conecta; al abrir S suelta
    _on(sim, s0); s_on(sim, s1); _avanza(sim, 1.5); assert not sim.is_closed(no)
    _avanza(sim, 0.6); assert sim.is_closed(no)
    s_on(sim, s1); assert not sim.is_closed(no)
    s_on(sim, s1); _avanza(sim, 1.0); s_on(sim, s1); _avanza(sim, 1.5); assert not sim.is_closed(no), "S abierta anula"
    sim, s0, s1, d, no, nc = _circuito(7)                     # 07 retardo a la desconexión
    _on(sim, s0); s_on(sim, s1); assert sim.is_closed(no)
    s_on(sim, s1); _avanza(sim, 1.0); assert sim.is_closed(no)
    s_on(sim, s1); _avanza(sim, 1.0); s_on(sim, s1); _avanza(sim, 1.5); assert sim.is_closed(no), "se reinicia"
    _avanza(sim, 0.8); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(8)                     # 08 impulso con flanco de subida
    _on(sim, s0); assert not sim.is_closed(no)
    s_on(sim, s1); assert sim.is_closed(no)
    s_on(sim, s1); s_on(sim, s1); _avanza(sim, 1.0); assert sim.is_closed(no), "no redisparable"
    _avanza(sim, 1.2); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(9)                     # 09 impulso al abrir S
    _on(sim, s0); s_on(sim, s1); assert not sim.is_closed(no)
    s_on(sim, s1); assert sim.is_closed(no)
    _avanza(sim, 2.2); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(10, t1=2, t2=1)        # 10 conexión t1, desconexión t2
    _on(sim, s0); s_on(sim, s1); _avanza(sim, 1.5); assert not sim.is_closed(no)
    _avanza(sim, 0.6); assert sim.is_closed(no)
    s_on(sim, s1); _avanza(sim, 0.8); assert sim.is_closed(no)
    _avanza(sim, 0.4); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(11)                    # 11 enclavamiento
    _on(sim, s0); s_on(sim, s1); assert sim.is_closed(no)
    s_on(sim, s1); assert sim.is_closed(no)
    s_on(sim, s1); assert not sim.is_closed(no)


def test_x1_funciones_12_a_20():
    s_on = lambda sim, s1: (sim.toggle(s1["id"]), sim.step(0.1))
    sim, s0, s1, d, no, nc = _circuito(12)                    # 12 con S: reposo t1=2, conmutado t2=1
    _on(sim, s0); _avanza(sim, 3.0); assert not sim.is_closed(no), "sin S nada"
    s_on(sim, s1); _avanza(sim, 1.7); assert not sim.is_closed(no)
    _avanza(sim, 0.4); assert sim.is_closed(no)
    s_on(sim, s1); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(13)                    # 13 con S: conmutado t2=1, reposo t1=2
    _on(sim, s0); s_on(sim, s1); assert sim.is_closed(no)
    _avanza(sim, 1.1); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(14)                    # 14 impulso con S: espera t1=2, impulso t2=1
    _on(sim, s0); s_on(sim, s1); assert not sim.is_closed(no)
    _avanza(sim, 2.1); assert sim.is_closed(no)
    _avanza(sim, 1.0); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(15)                    # 15 marcha-paro: conecta tras t1, desconecta tras t2
    _on(sim, s0); s_on(sim, s1); _avanza(sim, 1.5); assert not sim.is_closed(no)
    _avanza(sim, 0.6); assert sim.is_closed(no)
    s_on(sim, s1); s_on(sim, s1); _avanza(sim, 0.8); assert sim.is_closed(no)
    _avanza(sim, 0.4); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(16)                    # 16 al cerrar S conmuta t1; al abrir conmuta t2
    _on(sim, s0); s_on(sim, s1); assert sim.is_closed(no)
    _avanza(sim, 2.1); assert not sim.is_closed(no)
    s_on(sim, s1); assert sim.is_closed(no)
    _avanza(sim, 1.1); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(16)                    # 16: S abierta antes de acabar t1 -> t1 + t2 en total
    _on(sim, s0); s_on(sim, s1); _avanza(sim, 0.5); s_on(sim, s1); _avanza(sim, 2.0); assert sim.is_closed(no)
    _avanza(sim, 0.6); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(17)                    # 17 retardo disparado por S, queda conectado
    _on(sim, s0); s_on(sim, s1); _avanza(sim, 1.7); assert not sim.is_closed(no)
    _avanza(sim, 0.4); assert sim.is_closed(no)
    s_on(sim, s1); _avanza(sim, 3.0); assert sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(18)                    # 18 cada cierre de S rearma la cuenta
    _on(sim, s0); s_on(sim, s1); _avanza(sim, 2.2); assert sim.is_closed(no)
    s_on(sim, s1); s_on(sim, s1); assert not sim.is_closed(no)
    _avanza(sim, 2.2); assert sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(19)
    _on(sim, s0); assert sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(20)
    _on(sim, s0); assert not sim.is_closed(no) and grt8x1.forzada(d) == "OFF"


def test_x1_bases_y_pasos_grandes():
    sim, s0, s1, d, no, nc = _circuito(1, t1=2, b1=1)         # 2 minutos
    _on(sim, s0); _avanza(sim, 100, 1.0); assert not sim.is_closed(no)
    _avanza(sim, 25, 1.0); assert sim.is_closed(no)
    sim, s0, s1, d, no, nc = _circuito(5, t1=1, t2=1)         # impulso con paso grande: se ve al menos un paso
    _on(sim, s0); vistos = 0
    for _ in range(8):
        sim.step(1.0); vistos += sim.is_closed(no)
    assert vistos >= 1 and not sim.is_closed(no)


def test_x1_indicadores_texto_y_pantalla():
    from dispositivos import REGISTRO
    sim, s0, s1, d, no, nc = _circuito(1)
    disp = REGISTRO[d["type"]]
    assert disp.indicadores(sim, d) == [("Un", False, False), ("R", False, False)]
    _on(sim, s0); _avanza(sim, 0.5)
    assert disp.indicadores(sim, d) == [("Un", True, True), ("R", False, False)]
    assert disp.texto(d, sim) == "0.6/2 s" and disp.texto(d) == "2 s" and disp.texto(dict(func=2, t1=5, t2=3, id=9)) == "5 s / 3 s" and disp.texto(dict(func=19, id=9)) == "OFF"
    m = grt8x1.Menu()
    assert grt8x1.alimentado(d, sim)
    assert m.pantalla(d, sim)[0] == [("0", False), ("0", False)] or m.pantalla(d, sim)[0] == grt8x1._cifras("00")
    d["modo"] = 1
    assert m.pantalla(d, sim)[0] == grt8x1._cifras("02"), "regresiva: quedan 2 s (redondeo hacia arriba)"
    d["modo"] = 0
    _avanza(sim, 2.0)
    assert m.pantalla(d, sim)[0] == grt8x1._cifras("--")
    assert disp.indicadores(sim, d) == [("Un", True, False), ("R", True, False)]


def test_x1_sin_alimentacion_display_apagado():
    sim, s0, s1, d, no, nc = _circuito(1)
    sim.step(0.1)
    m = grt8x1.Menu()
    assert not grt8x1.alimentado(d, sim) and m.pantalla(d, sim) == (grt8x1._cifras("  "), False)
    _on(sim, s0)
    assert grt8x1.alimentado(d, sim) and m.pantalla(d, sim)[0] != grt8x1._cifras("  ")


def test_x1_menu_de_botones():
    c = dict(func=2)                                          # 03: dos tiempos
    m = grt8x1.Menu()
    assert m.pantalla(c)[0] == grt8x1._cifras("--")
    seq = []
    m.md_corta(c); seq.append(m.pantalla(c)[0])
    assert seq[-1] == [("t", True), ("1", False)]
    m.md_corta(c); assert m.pantalla(c) == (grt8x1._cifras("05"), True)
    m.sube(c); assert c["t1"] == 6
    c["t1"] = 99; m.sube(c); assert c["t1"] == 0, "pasa de 99 a 0"
    m.md_corta(c); assert m.pantalla(c)[0] == [("t", True), ("2", False)]
    m.md_corta(c); m.sube(c); assert c["t2"] == 4
    m.md_corta(c); assert m.estado == "run"
    c1 = dict(func=0); m = grt8x1.Menu()                      # función de un solo tiempo: no hay t.2
    m.md_corta(c1); m.md_corta(c1); m.md_corta(c1); assert m.estado == "run"
    m.md_larga(c); assert m.pantalla(c)[0] == grt8x1._cifras("Fu")
    m.md_corta(c); assert m.pantalla(c) == (grt8x1._cifras("03"), True)
    assert m.sube(c) is True and c["func"] == 3
    c["func"] = 19; m.sube(c); assert c["func"] == 0, "de 20 a 01"
    c["func"] = 2
    m.md_corta(c); assert m.pantalla(c)[0] == [("b", True), ("1", False)]
    m.md_corta(c); assert m.pantalla(c) == (grt8x1._cifras("S"), True)
    for esperado in ("n", "H", "d", "0.5", "0.n", "0.H", "0.d", "S"):
        m.sube(c); assert m.pantalla(c)[0] == grt8x1._cifras(esperado), esperado
    m.md_corta(c); assert m.pantalla(c)[0] == [("b", True), ("2", False)]
    m.md_corta(c); m.md_corta(c); assert m.pantalla(c)[0] == grt8x1._cifras("tn")
    m.md_corta(c); assert m.pantalla(c) == (grt8x1._cifras("U"), True)
    m.sube(c); assert c["modo"] == 1 and m.pantalla(c)[0] == grt8x1._cifras("d")
    m.md_corta(c); assert m.estado == "fu", "vuelve a Fu"
    m.md_larga(c); assert m.estado == "run"
    for ch in grt8x1.BASE_TXT + ["U", "d", "-"]:
        assert all(x in grt8x1.CARACTERES for x, _ in grt8x1._cifras(ch))


def test_x1_modo_no_pisa_los_nombres_de_terminales():
    from model import term_names
    sim, s0, s1, d, no, nc = _circuito(1)
    m = grt8x1.Menu(); m.estado = "tnv"; m.sube(d)
    assert d["modo"] == 1 and "tn" not in d
    v = dict(d); v.pop("modo"); v["tn"] = 1; grt8x1.func_of(v)
    assert v["modo"] == 1 and "tn" not in v, "se repara un esquema guardado con la versión anterior" and term_names(d) == ["A1", "A2", "S"]


def test_x1_se_guarda_catalogo_y_simbolo():
    from biblioteca import apply_defaults
    from catalogo import TERM_NAMES
    from dispositivos import colocar_acompanantes
    from model import TIMERS, TYPES
    p = Project()
    d = p.add_comp(grt8x1.TYPE, 0, 0, label="-KT1")
    d.update(func=14, t1=7, t2=3, b1=2, b2=5, modo=1)
    doc = Document([p]); doc2 = Document(); doc2.loads(doc.dumps())
    c = doc2.sheets[0].comps[0]
    assert (c["func"], c["t1"], c["t2"], c["b1"], c["b2"], c["modo"]) == (14, 7, 3, 2, 5, 1)
    assert TERM_NAMES[grt8x1.TYPE] == ["A1", "A2", "S"] and grt8x1.TYPE in TIMERS
    assert TYPES[grt8x1.TYPE]["box"] == TYPES["GRT8M1"]["box"]
    nuevos = colocar_acompanantes(p, d)
    assert len(nuevos) == 1 and nuevos[0]["tn"] == ["15", "16", "18"]
    c = apply_defaults(dict(id=1, type=grt8x1.TYPE, x=0, y=0, rot=0, flip=0, label="-KT1"))
    assert c["maker"] == "GEYA" and c["ref"] == "GRT8-X1" and "20 funciones" in c["desc"]


def test_x1_frontal_botones():
    import sys, types, time as _t
    tk = types.ModuleType("tkinter")
    for n in ("Toplevel", "Canvas", "Label", "PhotoImage", "Tk", "Frame", "Misc"):
        setattr(tk, n, object)
    tk.X, tk.EventType, tk.TclError = "x", None, Exception
    previo = sys.modules.get("tkinter")
    sys.modules["tkinter"] = tk
    try:
        import importlib
        W = importlib.import_module("devices.grt8x1_win")
        assert W.SIZE == (240, 360)

        class App:
            dirty = False
            sim = types.SimpleNamespace(last=types.SimpleNamespace(energized={1: True}), _settle=lambda: None)
            def redraw(self): pass

        class Win(W.GRT8X1Window):
            def __init__(self):
                self.app, self.comp = App(), dict(id=1, type=grt8x1.TYPE, label="-KT1", func=2)
                self.menu, self._pulsado, self._larga, self._rep, self._tocado = grt8x1.Menu(), set(), None, None, _t.monotonic()
                self.trabajos = {}
            def refrescar(self): pass
            def after(self, ms, fn):
                self.trabajos[len(self.trabajos)] = (ms, fn); return len(self.trabajos) - 1
            def after_cancel(self, j): self.trabajos.pop(j, None)

        w, k = Win(), W.K
        ev = lambda xy: types.SimpleNamespace(x=xy[0] * k, y=xy[1] * k, num=1, delta=0, state=0)
        assert w._boton(*[v * k for v in W.MD_C]) == "md" and w._boton(*[v * k for v in W.UP_C]) == "up"
        assert w._boton(500 * k, 500 * k) is None
        w._press(ev(W.MD_C)); w._release(ev(W.MD_C))
        assert w.menu.estado == "t1", "MD corta"
        w._press(ev(W.MD_C)); w._release(ev(W.MD_C)); assert w.menu.estado == "t1v"
        w._press(ev(W.UP_C)); assert w.comp["t1"] == 6
        (ms, fn), = [v for v in w.trabajos.values()]
        assert ms == W.REPITE_PRIMERA_MS
        w.trabajos.clear(); fn(); assert w.comp["t1"] == 7, "▲ mantenida repite"
        w._release(ev(W.UP_C)); assert not w.trabajos
        w.menu.estado = "run"
        w._press(ev(W.MD_C))
        (ms, fn), = [v for v in w.trabajos.values()]
        assert ms == 3000
        w.trabajos.clear(); fn(); assert w.menu.estado == "fu", "MD larga (3 s)"
        w._release(ev(W.MD_C)); assert w.menu.estado == "fu", "soltar tras la larga no hace una corta"
        w.menu.estado = "run"; w.comp["t1"] = 10
        w.app.sim.last.energized[1] = False                       # sin alimentación no se configura
        w._press(ev(W.MD_C)); w._release(ev(W.MD_C)); assert w.menu.estado == "run" and not w.trabajos
        w._press(ev(W.UP_C)); assert w.comp["t1"] == 10 and not w.trabajos
        w.app.sim.last.energized[1] = True
    finally:
        if previo is None:
            del sys.modules["tkinter"]
        else:
            sys.modules["tkinter"] = previo
        for m in ("devices.grt8x1_win", "dispositivos_win", "tema"):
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
