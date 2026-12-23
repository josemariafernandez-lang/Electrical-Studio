"""Pruebas del transformador (deja pasar el potencial) y de las fuentes de alimentación (dan + y -)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Project, term_points
from sim import Simulator


def _une(p, a, ia, b, ib):
    """Cable entre el terminal `ia` del componente `a` y el `ib` de `b`."""
    (x1, y1), (x2, y2) = term_points(a)[ia], term_points(b)[ib]
    p.add_wire(x1, y1, x2, y2)


def _pot(sim, c, i):
    return sim.potential(term_points(c)[i])


def test_transformador_monofasico_deja_pasar_cada_terminal():
    p = Project()
    t = p.add_comp("TR1", 0, 300, label="-T1")
    xl, xn = p.add_comp("X_L", -300, 0), p.add_comp("X_N", 300, 0)
    _une(p, xn, 0, t, 1)                                    # el neutro entra por el terminal 2...
    sim = Simulator(p)
    assert _pot(sim, t, 3) == "N" and _pot(sim, t, 1) == "N", "...y sale por el 4"
    assert _pot(sim, t, 0) is None and _pot(sim, t, 2) is None
    _une(p, xl, 0, t, 0)                                    # la fase entra por el 1 y sale por el 3
    sim = Simulator(p)
    assert (_pot(sim, t, 0), _pot(sim, t, 2), _pot(sim, t, 1), _pot(sim, t, 3)) == ("L", "L", "N", "N")
    assert not sim.last.short


def test_transformador_desde_el_secundario_tambien_pasa():
    p = Project()
    t = p.add_comp("TR1", 0, 300, label="-T1")
    xl = p.add_comp("X_L", -300, 0)
    _une(p, xl, 0, t, 2)                                    # entra por el 3
    sim = Simulator(p)
    assert _pot(sim, t, 0) == "L" and _pot(sim, t, 1) is None


def test_transformador_trifasico():
    p = Project()
    t = p.add_comp("TR3", 0, 300, label="-T1")
    xl, xn = p.add_comp("X_L", -300, 0), p.add_comp("X_N", 300, 0)
    _une(p, xl, 0, t, 0); _une(p, xn, 0, t, 1)
    sim = Simulator(p)
    assert [_pot(sim, t, i) for i in range(6)] == ["L", "N", None, "L", "N", None], "1-4, 2-5 y 3-6"


def test_fuente_de_alimentacion_monofasica_da_mas_y_menos():
    p = Project()
    f = p.add_comp("PSU1", 0, 300, label="-V1")
    xl, xn = p.add_comp("X_L", -300, 0), p.add_comp("X_N", 300, 0)
    sw = p.add_comp("SW_NO", -150, 150, label="-S1")
    _une(p, xl, 0, sw, 0); _une(p, sw, 1, f, 0); _une(p, xn, 0, f, 1)
    sim = Simulator(p)
    assert (_pot(sim, f, 2), _pot(sim, f, 3)) == (None, None) and not sim.last.energized[f["id"]]
    sim.toggle(sw["id"]); sim._settle()
    assert (_pot(sim, f, 2), _pot(sim, f, 3)) == ("+", "-"), "3 = positivo y 4 = negativo"
    assert sim.last.energized[f["id"]] and not sim.last.short
    sim.toggle(sw["id"]); sim._settle()
    assert (_pot(sim, f, 2), _pot(sim, f, 3)) == (None, None)


def test_fuente_alimenta_una_carga_en_continua():
    p = Project()
    f = p.add_comp("PSU1", 0, 300, label="-V1")
    xl, xn = p.add_comp("X_L", -300, 0), p.add_comp("X_N", 300, 0)
    lamp = p.add_comp("LAMP", 0, 600, label="-H1")
    _une(p, xl, 0, f, 0); _une(p, xn, 0, f, 1)
    _une(p, f, 2, lamp, 0); _une(p, f, 3, lamp, 1)
    sim = Simulator(p)
    assert sim.last.energized[lamp["id"]], "la lámpara recibe + y - de la fuente"


def test_fuente_trifasica():
    from sim import PSUS
    assert PSUS["PSU3"] == dict(inputs=(0, 1, 2), outputs=(3, 4))
    p = Project()
    f = p.add_comp("PSU3", 0, 300, label="-V1")
    src = p.add_comp("X_L123", -300, 0)
    for i in range(3):
        _une(p, src, i, f, i)
    sim = Simulator(p)
    assert (_pot(sim, f, 3), _pot(sim, f, 4)) == ("+", "-")
    p2 = Project()
    f2 = p2.add_comp("PSU3", 0, 300, label="-V1")
    xl = p2.add_comp("X_L", -300, 0)
    _une(p2, xl, 0, f2, 0)
    assert _pot(Simulator(p2), f2, 3) is None, "con una sola fase no se alimenta"


def _corto(extra):
    """Proyecto con la fuente de alimentación encendida y un cable entre dos terminales que no deben unirse."""
    p = Project()
    xl, xn = p.add_comp("X_L", -300, 0), p.add_comp("X_N", 300, 0)
    f = p.add_comp("PSU1", 0, 300, label="-V1")
    _une(p, xl, 0, f, 0); _une(p, xn, 0, f, 1)
    extra(p, xl, xn, f)
    return Simulator(p)


def test_cortocircuitos_entre_potenciales():
    casos = {
        "+ con neutro": lambda p, xl, xn, f: _une(p, f, 2, xn, 0),
        "+ con fase": lambda p, xl, xn, f: _une(p, f, 2, xl, 0),
        "- con neutro": lambda p, xl, xn, f: _une(p, f, 3, xn, 0),
        "- con fase": lambda p, xl, xn, f: _une(p, f, 3, xl, 0),
        "+ con -": lambda p, xl, xn, f: _une(p, f, 2, f, 3),
        "fase con neutro": lambda p, xl, xn, f: _une(p, xl, 0, xn, 0),
    }
    for nombre, extra in casos.items():
        assert _corto(extra).last.short, nombre
    assert not _corto(lambda p, xl, xn, f: None).last.short, "sin cables de más no hay cortocircuito"


def test_el_cortocircuito_para_la_simulacion_y_avisa():
    import time
    from simctl import SimMixin

    class App(SimMixin):
        def __init__(self, sim):
            self.sim, self.avisos, self._tick_id, self.dev_wins = sim, [], None, {}
            self.enlace, self.sim_paused, self.sim_last_t = None, False, time.monotonic()
            self.sim_speed = type("V", (), {"get": staticmethod(lambda: 1.0)})
            self.panel = []
        side_panel = type("P", (), {"update_sim": staticmethod(lambda: None)})
        def redraw(self): pass
        def after_cancel(self, i): pass
        def after(self, ms, fn): return 1
        def _aviso_cortocircuito(self): self.avisos.append("Cortocircuito")

    ok = App(_corto(lambda p, xl, xn, f: None))
    ok.sim_tick(); assert ok.sim is not None and not ok.avisos
    mal = App(_corto(lambda p, xl, xn, f: _une(p, f, 2, xn, 0)))
    mal.sim_tick()
    assert mal.sim is None and mal.avisos == ["Cortocircuito"], "se para y avisa una sola vez"
    mal.sim_tick(); assert mal.avisos == ["Cortocircuito"]


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)
    print("Todas las pruebas pasan.")


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
