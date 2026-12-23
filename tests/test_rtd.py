"""Pruebas del acondicionador de señal PT100 a 0-10 V (Weidmüller WTZ4). Ejecutar: python tests/test_rtd.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso
from model import Project, term_points, TYPES, TERM_NAMES
from sim import Simulator
from devices import rtd


def _circuito(sonda=True, medio=True, alimentar=True):
    """Fase -> -S0 -> +24V del acondicionador (0V a neutro); PT100 a la izquierda entre la borna 1 y las 2; voltímetro en 0-10V y 0V."""
    p = Project()
    p.add_comp("X_L", 0, 0)
    s0 = p.add_comp("SW_NO", 0, 80, label="-S0")
    p.add_wire(0, 20, 0, 40)
    d = p.add_comp(rtd.TYPE, 400, 300, label="-K1")
    t = term_points(d)
    p.add_wire_path(0, 120, *t[0])                                   # +24V
    x, y = t[1]                                                      # 0V en (500,340); 0-10V en (500,300)
    p.add_wire(x, y, x + 40, y); p.add_wire(x + 40, y, x + 40, y + 40)
    p.add_wire(x + 40, y + 40, x + 200, y + 40)
    p.add_comp("X_N", x + 40, y + 60, rot=2)
    v = p.add_comp("VOLT", x + 200, y, label="-PV1")                 # + en (700,300), - en (700,380)
    p.add_wire(t[2][0], t[2][1], x + 200, t[2][1])
    if sonda:
        px, py = t[3][0] - 140, t[4][1]
        p.add_comp("PT100", px, py, label="-B1")
        p.add_wire_path(px, py - 60, *t[3])                          # un extremo a la borna 1
        p.add_wire_path(px, py + 60, *t[5])                          # el otro a las dos bornas 2
        if medio:
            p.add_wire(t[4][0], t[4][1], t[5][0], t[5][1])
    sim = Simulator(p)
    if alimentar:
        sim.toggle(s0["id"])
    sim.step(0.1)
    return sim, s0, d, v


def test_rtd_catalogo_y_datos():
    assert TYPES[rtd.TYPE]["name"] == "Acondicionador de señal RTD" and len(TYPES[rtd.TYPE]["terms"]) == 6
    assert TERM_NAMES[rtd.TYPE] == ["+24V", "0V", "0-10V", "1", "2", "2"]
    from biblioteca import DEFAULT_DATA
    dd = DEFAULT_DATA[rtd.TYPE]
    assert (dd["maker"], dd["ref"], dd["comment"], dd["desc"]) == ("Weidmuller", "WTZ4 PT100/3 0-10V", "Acondicionador de señal",
                                                                   "Acondicionador señal PT100 a 0-10V. 24V CC.")
    from model import TIMER_PARAMS, COUNTER_DEFAULTS
    assert [f for f, _ in TIMER_PARAMS[rtd.TYPE]] == ["rtd_t10", "rtd_t0"]
    assert COUNTER_DEFAULTS["rtd_t10"] == 100 and COUNTER_DEFAULTS["rtd_t0"] == 0
    assert [t for f, t in TIMER_PARAMS[rtd.TYPE]] == ["Temperatura correspondiente a 10V (°C)", "Temperatura correspondiente a 0V (°C)"]
    from enlace import ENTRADAS_ANALOGICAS
    assert rtd.TYPE in ENTRADAS_ANALOGICAS
    from model import ELEMENTOS_PROGRAMA  # noqa: F401


def test_rtd_25_grados_por_defecto():
    sim, s0, d, v = _circuito()
    assert rtd.alimentado(d, sim) and rtd.sonda_conectada(sim, d)
    assert rtd.temperatura(sim, d) == 25.0
    assert abs(sim.tension_medida(v) - 2.5) < 1e-9, "25 °C de 0..100 °C: 2,5 V"


def test_rtd_proporcional_y_saturada():
    sim, s0, d, v = _circuito()
    for t, volt in ((0, 0.0), (50, 5.0), (100, 10.0), (150, 10.0), (-20, 0.0)):
        d["pvm"] = t; sim.step(0.1)
        assert abs(sim.tension_medida(v) - volt) < 1e-9, (t, volt)
    d.update(rtd_t0=-50.0, rtd_t10=150.0, pvm=50); sim.step(0.1)
    assert abs(sim.tension_medida(v) - 5.0) < 1e-9, "-50..150 °C: 50 °C es la mitad"
    d.update(rtd_t0=100.0, rtd_t10=0.0, pvm=25); sim.step(0.1)
    assert abs(sim.tension_medida(v) - 7.5) < 1e-9, "escala invertida"
    d.update(rtd_t0=10.0, rtd_t10=10.0); sim.step(0.1)
    assert sim.tension_medida(v) == 0.0, "los dos extremos iguales: 0 V"


def test_rtd_sin_sonda_marca_0_grados():
    sim, s0, d, v = _circuito(sonda=False)
    assert not rtd.sonda_conectada(sim, d) and rtd.temperatura(sim, d) == 0.0
    assert sim.tension_medida(v) == 0.0
    d.update(rtd_t0=-50.0, rtd_t10=50.0); sim.step(0.1)
    assert abs(sim.tension_medida(v) - 5.0) < 1e-9, "0 °C con escala -50..50: 5 V"
    from dispositivos import REGISTRO
    assert REGISTRO[rtd.TYPE].texto(d, sim).startswith("0.0 °C")


def test_rtd_conexion_estricta_a_tres_hilos():
    sim, s0, d, v = _circuito(medio=False)
    assert not rtd.sonda_conectada(sim, d) and rtd.temperatura(sim, d) == 0.0, "con las dos bornas 2 sin unir no mide"
    sim, s0, d, v = _circuito()
    assert rtd.sonda_conectada(sim, d)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not rtd.alimentado(d, sim) and sim.tension_medida(v) == 0.0, "sin alimentación no hay tensión"
    # sonda solo en la borna 1 (las demás sin cablear): no vale
    sim2, s02, d2, v2 = _circuito(sonda=False)
    p2 = sim2.project
    t2 = term_points(d2)
    px, py = t2[3][0] - 140, t2[4][1]
    p2.add_comp("PT100", px, py, label="-B1")
    p2.add_wire_path(px, py - 60, *t2[3])            # solo a la borna 1 de arriba; la 1 central y la 2 sin cablear
    from sim import Simulator
    sim2 = Simulator(p2); sim2.toggle(s02["id"]); sim2.step(0.1)
    assert not rtd.sonda_conectada(sim2, d2) and rtd.temperatura(sim2, d2) == 0.0


def test_rtd_entrada_modbus():
    sim, s0, d, v = _circuito()
    assert sim.set_analogica("-K1", 60.0) and rtd.pv_of(sim, d) == 60.0
    assert abs(sim.tension_medida(v) - 6.0) < 1e-9, "la entrada analógica manda sobre el valor manual"
    d["pvm"] = 10; sim.step(0.1)
    assert rtd.temperatura(sim, d) == 60.0
    sim.set_analogica("-K1", None); sim.step(0.1)
    assert rtd.temperatura(sim, d) == 10.0, "sin entrada analógica vuelve el valor manual"


def test_rtd_ventana_sube_y_baja():
    import importlib
    with tk_falso():
        W = importlib.import_module("devices.rtd_win")
        sim, s0, d, v = _circuito()

        class App:
            dirty = False
            enlace = None
            def __init__(s, sim): s.sim = sim

        class Win(W.RTDWindow):
            def __init__(self, app, comp):
                self.app, self.comp, self._rep = app, comp, None
            def after(self, ms, fn): return 1
            def after_cancel(self, i): pass

        w = Win(App(sim), d)
        w._cambia(1.0); w._cambia(1.0); sim.step(0.1)
        assert d["pvm"] == 27.0 and abs(sim.tension_medida(v) - 2.7) < 1e-9
        w._cambia(-1.0)
        assert d["pvm"] == 26.0
        d["pvm"] = 850; w._cambia(1.0)
        assert d["pvm"] == 850.0, "no pasa del máximo de la PT100"
        sim.set_analogica("-K1", 40.0); d["pvm"] = 20
        w._cambia(1.0)
        assert d["pvm"] == 20, "con entrada Modbus los botones no actúan"


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
