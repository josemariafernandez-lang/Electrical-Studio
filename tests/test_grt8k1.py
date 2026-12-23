"""Pruebas del temporizador digital GEYA GRT8-K1 (sin interfaz). Ejecutar: python tests/test_grt8k1.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document, Project
from sim import Simulator
from devices import grt8k1


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def _circuito(fun=0, rng=1, dec=0, uni=3):
    """Fase -> -S0 -> A1 (A2 a neutro). -S1 une el neutro con S. Contactos con la etiqueta: NA y NC temporizados.
    Por defecto 3 s (escala 1 s-99 s, cifras 03)."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(grt8k1.TYPE, -40, 300, label="-KT1")
    p.add_comp("X_N", -100, 400, rot=2)
    s1 = p.add_comp("SW_NO", -20, 120, label="-S1")
    p.add_wire(-20, 160, -20, 220)
    p.add_wire(-20, 80, 60, 80); p.add_wire(60, 80, 60, 380); p.add_wire(60, 380, -100, 380)
    no = p.add_comp("TC_ON_NO", 600, 100, label="-KT1")
    nc = p.add_comp("TC_ON_NC", 700, 100, label="-KT1")
    d.update(fun=fun, rng=rng, dec=dec, uni=uni)
    return Simulator(p), s0, s1, d, no, nc


def test_k1_ajustes_y_escalas():
    c = dict(rng=0, dec=5, uni=5)                                    # ejemplo 1 de la hoja: A, 5,5 s
    assert abs(grt8k1.delay_of(c) - 5.5) < 1e-9
    assert abs(grt8k1.delay_of(dict(rng=3, dec=3, uni=0)) - 1800) < 1e-9, "ejemplo 2: 30 min"
    assert abs(grt8k1.delay_of(dict(rng=5, dec=9, uni=9)) - 99 * 3600) < 1e-6
    assert abs(grt8k1.delay_of(dict(rng=4, dec=9, uni=9)) - 9.9 * 3600) < 1e-6
    assert abs(grt8k1.delay_of(dict(rng=2, dec=1, uni=0)) - 60) < 1e-9, "1,0 min en la escala 0,1-9,9 min"
    assert grt8k1.forced(dict(rng=6)) == "ON" and grt8k1.forced(dict(rng=7)) == "OFF" and grt8k1.forced(dict(rng=1)) is None
    assert grt8k1.delay_of(dict(rng=6)) == 0 and grt8k1.valor(dict(dec=4, uni=7)) == 47
    assert grt8k1.ESCALAS[0] == "0.1s-9.9s" and len(grt8k1.ESCALAS) == 8
    assert grt8k1.func_of({}) == 3 and grt8k1.delay_of({}) == 3600 and grt8k1.func_of(dict(fun=99)) == 3


def test_k1_microinterruptores_como_en_la_hoja():
    """Cada escala y función de la hoja se corresponde con la posición de sus microinterruptores (derecha = 1)."""
    tabla = {"0.1s-9.9s": (0, 0, 0), "1s-99s": (1, 0, 0), "0.1m-9.9m": (0, 1, 0), "1m-99m": (1, 1, 0),
             "0.1h-9.9h": (0, 0, 1), "1h-99h": (1, 0, 1), "ON": (0, 1, 1), "OFF": (1, 1, 1)}
    for nombre, (a, b, c3) in tabla.items():
        c = dict(rng=grt8k1.ESCALAS.index(nombre))
        assert tuple(int(grt8k1.fila_derecha(c, f)) for f in range(3)) == (a, b, c3), nombre
    for fun, (arriba, abajo) in zip("ABEF", ((0, 0), (1, 0), (0, 1), (1, 1))):
        c = dict(fun="ABEF".index(fun))
        assert (int(grt8k1.fila_derecha(c, 3)), int(grt8k1.fila_derecha(c, 4))) == (arriba, abajo), fun
    c = dict(rng=0, fun=0)
    grt8k1.pon_fila(c, 1, True); grt8k1.pon_fila(c, 4, True)
    assert c["rng"] == 2 and c["fun"] == 2
    grt8k1.pon_fila(c, 1, False); assert c["rng"] == 0
    c = dict(dec=9, uni=0)
    grt8k1.cambia_cifra(c, "dec", 1); grt8k1.cambia_cifra(c, "uni", -1)
    assert (c["dec"], c["uni"]) == (0, 9), "las cifras dan la vuelta"


def test_k1_funcion_a():
    sim, s0, s1, d, no, nc = _circuito(0)
    sim.step(0.1); assert not sim.is_closed(no) and sim.is_closed(nc)
    sim.toggle(s1["id"])                                             # S no interviene en A
    sim.toggle(s0["id"]); _avanza(sim, 2.0)
    assert grt8k1.leds(d, sim) == (True, True, False) and not sim.is_closed(no)
    _avanza(sim, 1.2)
    assert grt8k1.leds(d, sim) == (True, False, True) and sim.is_closed(no) and not sim.is_closed(nc)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)


def test_k1_funcion_b():
    sim, s0, s1, d, no, nc = _circuito(1)
    sim.toggle(s0["id"]); sim.step(0.1); assert sim.is_closed(no)
    _avanza(sim, 3.0); assert not sim.is_closed(no)


def test_k1_funcion_e():
    sim, s0, s1, d, no, nc = _circuito(2)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    _avanza(sim, 5.0); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 2.0); assert sim.is_closed(no)
    sim.toggle(s1["id"]); _avanza(sim, 5.0); assert sim.is_closed(no)        # S se cierra antes: se reinicia
    sim.toggle(s1["id"]); _avanza(sim, 2.8); assert sim.is_closed(no)
    _avanza(sim, 0.5); assert not sim.is_closed(no)


def test_k1_funcion_f():
    sim, s0, s1, d, no, nc = _circuito(3)
    sim.toggle(s0["id"]); sim.step(0.1); assert not sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); assert sim.is_closed(no)
    sim.toggle(s1["id"]); sim.step(0.1); sim.toggle(s1["id"]); sim.step(0.1)  # S se ignora contando
    _avanza(sim, 2.5); assert sim.is_closed(no)
    _avanza(sim, 0.6); assert not sim.is_closed(no)


def test_k1_s_unida_a_la_fase_y_escala_on_off():
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(grt8k1.TYPE, -40, 300, label="-KT1")
    p.add_comp("X_N", -100, 400, rot=2)
    s1 = p.add_comp("SW_NO", -20, 120, label="-S1")
    p.add_wire(-20, 160, -20, 220)
    p.add_wire(-20, 80, -60, 80); p.add_wire(-60, 80, -60, 20); p.add_wire(-60, 20, -100, 20)
    no = p.add_comp("TC_ON_NO", 600, 100, label="-KT1")
    d.update(fun=2, rng=1, dec=0, uni=3)
    sim = Simulator(p)
    sim.toggle(s0["id"]); sim.toggle(s1["id"]); sim.step(0.1)
    assert sim.is_closed(no), "E con S a la fase"
    d["rng"] = 6; sim.step(0.1); assert sim.is_closed(no) and grt8k1.leds(d, sim)[2]    # ON
    d["rng"] = 7; sim.step(0.1); assert not sim.is_closed(no)                           # OFF


def test_k1_indicadores_y_texto():
    from dispositivos import REGISTRO
    sim, s0, s1, d, no, nc = _circuito(0)
    disp = REGISTRO[d["type"]]
    assert disp.indicadores(sim, d) == [("Un", False, False), ("R", False, False)]
    assert disp.texto(d) == "3 s" and disp.texto(dict(rng=6)) == "ON"
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    assert disp.indicadores(sim, d) == [("Un", True, True), ("R", False, False)], "Un parpadea contando"
    assert disp.texto(d, sim) == "1.0/3 s"
    _avanza(sim, 3.0)
    assert disp.indicadores(sim, d) == [("Un", True, False), ("R", True, False)]


def test_k1_se_guarda_catalogo_y_simbolo():
    from biblioteca import apply_defaults
    from catalogo import TERM_NAMES
    from dispositivos import colocar_acompanantes
    from model import TIMERS, TYPES
    p = Project()
    d = p.add_comp(grt8k1.TYPE, 0, 0, label="-KT1")
    d.update(fun=3, rng=5, dec=4, uni=2)
    doc = Document([p]); doc2 = Document(); doc2.loads(doc.dumps())
    c = doc2.sheets[0].comps[0]
    assert (c["fun"], c["rng"], c["dec"], c["uni"]) == (3, 5, 4, 2)
    assert TERM_NAMES[grt8k1.TYPE] == ["A1", "A2", "S"] and grt8k1.TYPE in TIMERS
    assert TYPES[grt8k1.TYPE]["box"] == TYPES["GRT8M1"]["box"]
    nuevos = colocar_acompanantes(p, d)
    assert len(nuevos) == 1 and nuevos[0]["tn"] == ["15", "16", "18"]
    c = apply_defaults(dict(id=1, type=grt8k1.TYPE, x=0, y=0, rot=0, flip=0, label="-KT1"))
    assert c["maker"] == "GEYA" and c["ref"] == "GRT8-K1" and "4 funciones" in c["desc"]


def test_k1_subcategoria_de_temporizadores_multifuncion():
    from model import CATEGORIES, SUBCATEGORIES, subcategory_of
    cat = [n for n, _, _ in CATEGORIES].index("Temporizadores y contadores")
    nombre, icono, tipos = SUBCATEGORIES[cat][0]
    assert nombre == "Temporizadores multifunción" and icono in tipos
    assert tipos == ["CT_MFS21S", "RE7ML11BU", "GRT8M1", "GRT8X1", "GRT8K1", "ERX20", "MCB10", "VG531T"]
    assert set(tipos) <= set(CATEGORIES[cat][2]), "siguen en la lista plana de la categoría"
    assert all(subcategory_of(t) == 0 for t in tipos) and subcategory_of("TON") is None


def test_k1_frontal_mandos():
    import sys, types
    tk = types.ModuleType("tkinter")
    for n in ("Toplevel", "Canvas", "Label", "PhotoImage", "Tk", "Frame", "Misc"):
        setattr(tk, n, object)
    tk.X, tk.EventType, tk.TclError = "x", None, Exception
    previo = sys.modules.get("tkinter")
    sys.modules["tkinter"] = tk
    try:
        import importlib
        W = importlib.import_module("devices.grt8k1_win")
        assert W.SIZE == (240, 360)

        class App:
            dirty, sim = False, None
            def redraw(self): pass

        class Win(W.GRT8K1Window):
            def __init__(self):
                self.app, self.comp = App(), dict(id=1, type=grt8k1.TYPE, label="-KT1", rng=0, fun=0, dec=1, uni=0)
                self._pulsado, self._rep, self.trabajos = set(), None, {}
            def refrescar(self): pass
            def after(self, ms, fn):
                self.trabajos[len(self.trabajos)] = (ms, fn); return len(self.trabajos) - 1
            def after_cancel(self, j): self.trabajos.pop(j, None)

        w, k = Win(), W.K
        ev = lambda x, y: types.SimpleNamespace(x=x * k, y=y * k, num=1, delta=0, state=0)
        fila = lambda n: ((W.DIP_X0 + W.DIP_X1) / 2, W.FILAS_Y[n] + 250)
        for n in range(5):                                           # un clic pasa el microinterruptor de lado
            w._press(ev(*fila(n))); assert grt8k1.fila_derecha(w.comp, n), n
            w._press(ev(*fila(n))); assert not grt8k1.fila_derecha(w.comp, n), n
        w._press(ev(*fila(0))); w._press(ev(*fila(3)))
        assert w.comp["rng"] == 1 and w.comp["fun"] == 1
        assert w._donde(500 * k, 500 * k) is None and w._donde(*[v * k for v in (2650, 6500)]) == ("tecla", "dec-")
        c0 = dict(w.comp)
        x, y = 2650, 10300                                           # tecla + de las decenas
        w._press(ev(x, y)); assert w.comp["dec"] == 2, "+ sube la cifra"       # por defecto 1 -> 2
        (ms, fn), = list(w.trabajos.values()); assert ms == W.REPITE_PRIMERA_MS
        w.trabajos.clear(); fn(); assert w.comp["dec"] == 3, "mantenida repite"
        w._release(ev(x, y)); assert not w.trabajos
        w._press(ev(5174, 6500)); assert w.comp["uni"] == 9, "− baja y da la vuelta de 0 a 9"
        w._release(ev(5174, 6500))
    finally:
        if previo is None:
            del sys.modules["tkinter"]
        else:
            sys.modules["tkinter"] = previo
        for m in ("devices.grt8k1_win", "dispositivos_win", "tema"):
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
