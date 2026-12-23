"""Pruebas del contador OMRON H7CC-AD (sin interfaz). Ejecutar: python tests/test_h7cc.py (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import types
from _tkfalso import tk_falso
from model import Project, TYPES, TERM_NAMES, term_points
from sim import Simulator
from devices import h7cc


def _circuito(bus="11", **ajustes):
    """Fase -> -S0 -> borna 1 del H7CC (2 a neutro). Interruptores -Srst, -Scp2, -Scp1 y -Str de las bornas 7, 8, 9 y 10 a la 6 (el 0 V de las entradas).
    Contacto NA «-K1» con la etiqueta del aparato."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 420); p.add_wire(-100, 420, 0, 420)
    d = p.add_comp(h7cc.TYPE, 0, 300, label="-K1")                      # 1 en (0,420), 2 en (0,240), 11 en (60,240), 7 a 10 en (120..300,240), 6 en (60,420)
    p.add_comp("X_N", -60, 260, rot=2); p.add_wire(-60, 240, 0, 240)
    sw = {}
    for nombre, x in (("rst", 120), ("cp2", 180), ("cp1", 240), ("tr", 300)):
        sw[nombre] = p.add_comp("SW_NO", x, 160, label="-S" + nombre)
        p.add_wire(x, 200, x, 240); p.add_wire(x, 120, x, 100)
    for x0, x1 in ((120, 180), (180, 240), (240, 300), (300, 360)):
        p.add_wire(x0, 100, x1, 100)
    if bus == "6":                                                      # el bus de los interruptores, al 0 V (borna 6)
        p.add_wire(360, 100, 360, 500); p.add_wire(360, 500, 60, 500); p.add_wire(60, 500, 60, 420)
    elif bus == "ext":                                                  # o a una fase externa, con el neutro en la borna 6
        p.add_comp("X_L", 360, 60); p.add_wire(360, 80, 360, 100); p.add_comp("X_N", 60, 440, rot=2)
    elif bus == "sin":                                                  # o a nada (lo cablea la prueba)
        pass
    else:                                                               # o a los +12 V (borna 11)
        p.add_wire(60, 100, 120, 100); p.add_wire(60, 100, 60, 240)
    no = p.add_comp("CONT_NO", 600, 100, label="-K1")
    d.update(ajustes)
    return Simulator(p), s0, sw, d, no


def _marcha(sim, s0, segundos=0.5):
    sim.toggle(s0["id"])
    for _ in range(int(segundos / 0.1) + 1):
        sim.step(0.1)


def _pulsos(sim, sw, n, entrada="cp1"):
    for _ in range(n):
        sim.toggle(sw[entrada]["id"]); sim.step(0.05)
        sim.toggle(sw[entrada]["id"]); sim.step(0.05)


def _pv(sim, d):
    return h7cc.nav(sim, d)["pv"] / 1000


def test_h7cc_catalogo_simbolo_y_datos():
    t = TYPES[h7cc.TYPE]
    assert TERM_NAMES[h7cc.TYPE] == ["1", "2", "7", "8", "9", "10", "6", "11"] and len(t["terms"]) == 8
    from catalogo import TIMERS, LINKED, SUBCATEGORIES, CATEGORIES
    from symbols import SYMBOLS
    assert h7cc.TYPE in TIMERS and h7cc.TYPE in LINKED and h7cc.TYPE in SYMBOLS
    assert any(n == "PLCs y controladores" and h7cc.TYPE in tipos for n, _, tipos in CATEGORIES)
    assert "H7CC" in dict((n, tipos) for n, _, tipos in SUBCATEGORIES[11])["Controladores"]
    from biblioteca import DEFAULT_DATA
    assert DEFAULT_DATA[h7cc.TYPE]["ref"] == "H7CC-AD" and DEFAULT_DATA[h7cc.TYPE]["maker"] == "OMRON"
    assert [a[0] for a in h7cc.H7CC().acompanantes({})] == ["CONT_CO"]


def test_h7cc_dibuja_su_simbolo():
    import export, symbols
    sim, s0, sw, d, no = _circuito()
    rec = export.Recorder()
    symbols.draw_component(rec, d, w2s=lambda a, b: (a, b), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
    textos = [i["text"] for i in rec.items if i["k"] == "text"]
    for t in ("1", "2", "7", "8", "9", "10", "6", "11", "RST", "CP2", "CP1", "TR", "OUT1", "OMRON", "7HCC-AD"):
        assert t in textos, t


def test_h7cc_sin_alimentacion_todo_apagado_y_arranque():
    sim, s0, sw, d, no = _circuito()
    assert not h7cc.alimentado(d, sim) and h7cc.pantalla(sim, d)["main"] == " " * 6 and not h7cc.rele(sim, d)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert h7cc.pantalla(sim, d)["main"] == "888888", "arranque: todos los segmentos"
    for _ in range(4): sim.step(0.1)
    p = h7cc.pantalla(sim, d)
    assert p["main"] == "     0" and p["sub"] == "     0" and p["set"] and not p["total"]
    assert h7cc.rele(sim, d), "de fábrica SV = 0 = PV: la salida conecta (lo dice el manual)"


def test_h7cc_cuenta_ascendente_y_salida_n():
    sim, s0, sw, d, no = _circuito(sv=5)
    _marcha(sim, s0)
    assert not h7cc.rele(sim, d)
    _pulsos(sim, sw, 4)
    assert _pv(sim, d) == 4 and not h7cc.rele(sim, d) and h7cc.pantalla(sim, d)["main"] == "     4"
    _pulsos(sim, sw, 1)
    assert _pv(sim, d) == 5 and h7cc.rele(sim, d) and sim.contact_state(no) if hasattr(sim, "contact_state") else h7cc.rele(sim, d)
    _pulsos(sim, sw, 3)
    assert _pv(sim, d) == 5, "modo N: la cuenta se detiene"
    sim.toggle(sw["rst"]["id"]); sim.step(0.1)
    assert _pv(sim, d) == 0 and not h7cc.rele(sim, d), "el reset de la entrada apaga la salida"
    _pulsos(sim, sw, 2)
    assert _pv(sim, d) == 0, "con la entrada de reset activa no se cuenta"
    sim.toggle(sw["rst"]["id"]); sim.step(0.1)
    _pulsos(sim, sw, 2)
    assert _pv(sim, d) == 2


def test_h7cc_el_contacto_sigue_al_rele():
    sim, s0, sw, d, no = _circuito(sv=1)
    _marcha(sim, s0)
    et = sim.dev_etapa.get(d["id"])
    assert et == (False, True)
    _pulsos(sim, sw, 1)
    assert sim.dev_etapa.get(d["id"]) == (True, True) and h7cc.H7CC().contacto(sim, d, no)
    d["oti"] = "n-c"
    sim.step(0.1)
    assert sim.dev_etapa.get(d["id"]) == (False, True), "inversión n-c"


def test_h7cc_modos_de_entrada():
    sim, s0, sw, d, no = _circuito(sv=100, cntm="down")
    _marcha(sim, s0)
    assert _pv(sim, d) == 100, "en DOWN la cuenta empieza en el valor de ajuste"
    _pulsos(sim, sw, 3)
    assert _pv(sim, d) == 97
    sim, s0, sw, d, no = _circuito(sv=100, cntm="ud-a")
    _marcha(sim, s0)
    _pulsos(sim, sw, 3)
    sim.toggle(sw["cp2"]["id"]); sim.step(0.1)
    _pulsos(sim, sw, 1)
    assert _pv(sim, d) == 2, "UD-A: CP2 activa cuenta hacia atrás"
    sim, s0, sw, d, no = _circuito(sv=100, cntm="ud-b")
    _marcha(sim, s0)
    _pulsos(sim, sw, 3)
    _pulsos(sim, sw, 1, "cp2")
    assert _pv(sim, d) == 2, "UD-B: CP1 suma y CP2 resta"
    sim, s0, sw, d, no = _circuito(sv=100)
    _marcha(sim, s0)
    sim.toggle(sw["cp2"]["id"]); sim.step(0.1)
    _pulsos(sim, sw, 3)
    assert _pv(sim, d) == 0, "UP: con CP2 activa (compuerta) no se cuenta"


def test_h7cc_prescale_y_decimales():
    sim, s0, sw, d, no = _circuito(sv=1000, pscl=2500, dp=2)
    _marcha(sim, s0)
    _pulsos(sim, sw, 3)
    assert abs(_pv(sim, d) - 7.5) < 1e-9 and not h7cc.rele(sim, d)
    p = h7cc.pantalla(sim, d)
    assert p["main"] == "   750" and p["pmain"] == 3, "dos decimales: 7,50"
    assert p["sub"] == "  1000" and p["psub"] == 3, "el valor de ajuste está en las unidades de la pantalla: 10,00"
    _pulsos(sim, sw, 1)
    assert h7cc.rele(sim, d), "10,00 = 4 pulsos de 2,5"


def test_h7cc_salidas_de_un_impulso():
    sim, s0, sw, d, no = _circuito(sv=2, outm="c", otim=30)
    _marcha(sim, s0)
    _pulsos(sim, sw, 2)
    assert h7cc.rele(sim, d) and _pv(sim, d) == 0, "C: el valor de ajuste se alcanza, se pone a 0 y la salida dura un impulso"
    for _ in range(4): sim.step(0.1)
    assert not h7cc.rele(sim, d)
    sim, s0, sw, d, no = _circuito(sv=2, outm="r", otim=50)
    _marcha(sim, s0)
    _pulsos(sim, sw, 2)
    assert h7cc.rele(sim, d) and _pv(sim, d) == 2
    _pulsos(sim, sw, 2)
    assert _pv(sim, d) == 2, "R: durante el impulso no se cuenta"
    for _ in range(6): sim.step(0.1)
    assert not h7cc.rele(sim, d) and _pv(sim, d) == 0
    sim, s0, sw, d, no = _circuito(sv=2, outm="k-1", otim=50)
    _marcha(sim, s0)
    _pulsos(sim, sw, 2)
    assert h7cc.rele(sim, d)
    for _ in range(6): sim.step(0.1)
    assert not h7cc.rele(sim, d) and _pv(sim, d) == 2, "K-1: la cuenta sigue"
    sim, s0, sw, d, no = _circuito(sv=2, outm="f")
    _marcha(sim, s0)
    _pulsos(sim, sw, 5)
    assert h7cc.rele(sim, d) and _pv(sim, d) == 5, "F: sigue contando con la salida conectada"


def test_h7cc_modos_d_y_l_siguen_el_valor():
    sim, s0, sw, d, no = _circuito(sv=3, outm="d")
    _marcha(sim, s0)
    _pulsos(sim, sw, 2)
    assert not h7cc.rele(sim, d)
    _pulsos(sim, sw, 1)
    assert h7cc.rele(sim, d)
    _pulsos(sim, sw, 1)
    assert not h7cc.rele(sim, d), "D: solo mientras la cuenta es igual al valor"
    sim, s0, sw, d, no = _circuito(sv=3, outm="l")
    _marcha(sim, s0)
    assert h7cc.rele(sim, d)
    _pulsos(sim, sw, 4)
    assert not h7cc.rele(sim, d), "L: conectada mientras la cuenta no pasa del valor"


def test_h7cc_desbordamiento_en_modo_k2():
    sim, s0, sw, d, no = _circuito(sv=3, outm="k-2")
    _marcha(sim, s0)
    h7cc.nav(sim, d)["pv"] = 999999 * 1000
    _pulsos(sim, sw, 1)
    p = h7cc.pantalla(sim, d)
    assert p["main"] == "ffffff" and p["parp"]
    sim.toggle(sw["rst"]["id"]); sim.step(0.1)
    assert h7cc.pantalla(sim, d)["main"] == "     0"
    sim, s0, sw, d, no = _circuito(sv=3)
    _marcha(sim, s0)
    h7cc.nav(sim, d)["pv"] = 999999 * 1000
    _pulsos(sim, sw, 1)
    assert _pv(sim, d) == 0, "en los demás modos da la vuelta a 0"


def test_h7cc_las_entradas_se_activan_al_unirlas_a_un_positivo():
    for imod in ("npn", "pnp"):
        sim, s0, sw, d, no = _circuito(sv=3, imod=imod)
        _marcha(sim, s0)
        assert sim.last.dev_in[d["id"]] == (False,) * 4
        sim.toggle(sw["cp1"]["id"]); sim.step(0.1)
        assert sim.last.dev_in[d["id"]] == (False, False, True, False), f"unida a la 11 con {imod}"
        sim.toggle(sw["cp1"]["id"]); sim.step(0.1)
        _pulsos(sim, sw, 2)
        assert _pv(sim, d) == 3, "el primer flanco al cerrar el interruptor y dos pulsos más"
        sim, s0, sw, d, no = _circuito(bus="6", sv=3, imod=imod)
        _marcha(sim, s0)
        sim.toggle(sw["cp1"]["id"]); sim.step(0.1)
        assert sim.last.dev_in[d["id"]] == (False,) * 4, f"unida al 0 V (salida NPN) no activa nada con {imod}"


def test_h7cc_entrada_a_un_positivo_externo():
    """Alimentación externa: el contacto lleva la entrada a su positivo y su negativo está en la borna 6."""
    sim, s0, sw, d, no = _circuito(bus="ext", sv=3, imod="npn")
    _marcha(sim, s0)
    assert not any(sim.last.dev_in[d["id"]])
    sim.toggle(sw["cp1"]["id"]); sim.step(0.1)
    assert sim.last.dev_in[d["id"]] == (False, False, True, False)
    sim.toggle(sw["rst"]["id"]); sim.step(0.1)
    assert sim.last.dev_in[d["id"]][0] and h7cc.pantalla(sim, d)["rst"]


def test_h7cc_con_sensores_de_la_biblioteca_pnp_y_npn():
    """El sensor de 3 hilos PNP une su salida al positivo (activa la entrada); el NPN, al negativo (no la activa)."""
    for npn in (False, True):
        sim, s0, sw, d, no = _circuito(bus="sin", sv=3)
        p = sim.sheets[0] if hasattr(sim, "sheets") else None
        det = p.add_comp("DET3_NO", 60, 100, label="-B1")
        if npn:
            det["npn"] = True
        p.add_comp("X_P", 60, 20); p.add_comp("X_M", 60, 180, rot=2); p.add_comp("X_M", 60, 440, rot=2)
        p.add_wire(180, 100, 180, 240)                                      # salida S a la entrada CP2 (borna 8)
        sim = Simulator(p)
        sim.toggle(s0["id"])
        for _ in range(5): sim.step(0.1)
        sim.toggle(det["id"]); sim.step(0.1)
        assert sim.last.dev_in[d["id"]] == ((False,) * 4 if npn else (False, True, False, False)), "NPN" if npn else "PNP"


def test_h7cc_la_borna_11_da_tension_solo_alimentado():
    sim, s0, sw, d, no = _circuito(sv=3)
    pt = term_points(d)[7]
    red = sim.pt_net[(0, pt)]
    assert sim.last.root_phase.get(sim.last.uf.find(red)) is None
    _marcha(sim, s0)
    assert sim.last.root_phase.get(sim.last.uf.find(red)) == "+", "con tensión: el cable de la 11 se ilumina"
    cable = sim.pt_net[(0, (60, 100))]                                     # el bus de los interruptores está unido a la 11
    assert sim.last.root_phase.get(sim.last.uf.find(cable)) == "+"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.last.root_phase.get(sim.last.uf.find(red)) is None, "sin alimentación no da tensión"


def test_h7cc_espera_de_arranque_y_copia_de_seguridad():
    sim, s0, sw, d, no = _circuito(sv=5)
    _marcha(sim, s0)
    _pulsos(sim, sw, 3)
    sim.toggle(s0["id"]); sim.step(0.2)
    assert not h7cc.alimentado(d, sim)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert _pv(sim, d) == 3, "bkup on: la cuenta se conserva"
    d["bkup"] = "off"
    sim.toggle(s0["id"]); sim.step(0.2); sim.toggle(s0["id"]); sim.step(0.1)
    assert _pv(sim, d) == 0, "bkup off: se pierde"
    sim.toggle(sw["cp1"]["id"]); sim.step(0.1)
    for _ in range(5): sim.step(0.1)
    sim.toggle(sw["cp1"]["id"]); sim.step(0.1)
    assert _pv(sim, d) == 0, "una entrada ya activa al alimentar no cuenta el flanco de subida"


def test_h7cc_teclas_ajuste_y_navegacion():
    sim, s0, sw, d, no = _circuito()
    _marcha(sim, s0)
    assert h7cc.ajusta(sim, d, 1, 1) and d["sv"] == 1
    assert h7cc.ajusta(sim, d, 3, 1) and d["sv"] == 101
    assert h7cc.ajusta(sim, d, 1, -1) and d["sv"] == 100
    assert h7cc.ajusta(sim, d, 1, -1) and d["sv"] == 109, "cada cifra da la vuelta sin acarreo"
    d["slh"] = 120
    assert h7cc.ajusta(sim, d, 3, 1) and d["sv"] == 120, "el límite sl-h recorta"
    assert not h7cc.ajusta(sim, d, 6, 1) and d["sv"] == 120
    assert not h7cc.cambia_pantalla(sim, d), "en 1cnt no hay pantalla de total"
    h7cc.acorde(sim, d, {("U", 1), ("U", 6)}, 2.5)
    assert h7cc.nav(sim, d)["modo"] == "cfg" and h7cc.pantalla(sim, d)["main"] == "  func"
    h7cc.ajusta(sim, d, 1, 1)
    assert d["cfg"] == "tcnt" and d["sv"] == 0
    h7cc.acorde(sim, d, {("D", 1), ("D", 6)}, 2.5)
    assert h7cc.nav(sim, d)["modo"] == "run"
    assert h7cc.acorde(sim, d, {("U", 1), ("U", 3)}, 0) and h7cc.nav(sim, d)["pant"] == "tot"
    p = h7cc.pantalla(sim, d)
    assert p["total"] and not p["set"]
    h7cc.acorde(sim, d, {("D", 1), ("D", 3)}, 0)
    assert h7cc.nav(sim, d)["pant"] == "sv"
    assert h7cc.acorde(sim, d, {("U", 1), ("U", 3)}, 2.0) and h7cc.nav(sim, d)["modo"] == "func"
    assert h7cc.pantalla(sim, d)["main"] == "  cntm" and h7cc.pantalla(sim, d)["sub"] == "    up"
    h7cc.ajusta(sim, d, 1, 1)
    assert d["cntm"] == "down"
    h7cc.cambia_pantalla(sim, d)
    assert h7cc.pantalla(sim, d)["main"] == "  outm"
    d["outm"] = "k-1"
    h7cc.cambia_pantalla(sim, d)
    assert h7cc.pantalla(sim, d)["main"] == "  otim" and h7cc.pantalla(sim, d)["sub"] == "  0.50".replace(".", "")[-6:].rjust(6) and h7cc.pantalla(sim, d)["psub"] == 3
    h7cc.acorde(sim, d, {("U", 1), ("U", 3)}, 2.0)
    assert h7cc.nav(sim, d)["modo"] == "run" and d["cntm"] == "down" and _pv(sim, d) == 0


def test_h7cc_sentido_de_las_teclas_de_modo_en_el_ajuste_de_funciones():
    sim, s0, sw, d, no = _circuito()
    _marcha(sim, s0)
    h7cc.acorde(sim, d, {("U", 1), ("U", 3)}, 2.0)
    assert h7cc.nav(sim, d)["idx"] == 0
    h7cc.acorde(sim, d, {("D", 1), ("D", 3)}, 0)
    assert h7cc.pantalla(sim, d)["main"] == "  outm", "las de abajo bajan por la lista"
    h7cc.acorde(sim, d, {("U", 1), ("U", 3)}, 0)
    assert h7cc.pantalla(sim, d)["main"] == "  cntm", "las de arriba suben"


def test_h7cc_apagado_casi_del_color_del_fondo_y_puntos_apagados():
    with tk_falso():
        import devices.h7cc_win as H
        assert H.MAIN_CONTORNO == "#3b3b3b" and H.SUB_CONTORNO == "#3b3b3b" and H.SUB_OFF == H.PANEL


def test_h7cc_total_y_reset_total():
    sim, s0, sw, d, no = _circuito(sv=100, cfg="tcnt")
    _marcha(sim, s0)
    _pulsos(sim, sw, 7)
    assert h7cc.nav(sim, d)["tot"] == 7000
    sim.toggle(sw["rst"]["id"]); sim.step(0.1); sim.toggle(sw["rst"]["id"]); sim.step(0.1)
    assert h7cc.nav(sim, d)["tot"] == 7000 and _pv(sim, d) == 0, "el reset no borra el total"
    sim.toggle(sw["tr"]["id"]); sim.step(0.1)
    assert h7cc.nav(sim, d)["tot"] == 0


def test_h7cc_proteccion_de_teclas_y_reset_manual():
    sim, s0, sw, d, no = _circuito(sv=100, kypt="kp-3")
    _marcha(sim, s0)
    _pulsos(sim, sw, 5)
    h7cc.alterna_proteccion(sim, d)
    assert h7cc.pantalla(sim, d)["lock"]
    assert not h7cc.ajusta(sim, d, 1, 1), "KP-3: teclas inválidas"
    assert not h7cc.acorde(sim, d, {("U", 1), ("U", 3)}, 2.0), "con el interruptor, cambiar de modo siempre inválido"
    assert h7cc.acorde(sim, d, {("U", 6), ("D", 6)}, 1.2) and _pv(sim, d) == 0, "KP-3: el reset sí vale"
    d["kypt"] = "kp-2"
    _pulsos(sim, sw, 5)
    assert not h7cc.acorde(sim, d, {("U", 6), ("D", 6)}, 1.2) and _pv(sim, d) == 5, "KP-2: reset inválido"
    h7cc.alterna_proteccion(sim, d)
    assert h7cc.acorde(sim, d, {("U", 6), ("D", 6)}, 1.2) and _pv(sim, d) == 0
    assert not h7cc.acorde(sim, d, {("U", 6), ("D", 6)}, 0.5), "hay que mantener 1 s"


def test_h7cc_restaurar_borra_la_configuracion():
    sim, s0, sw, d, no = _circuito(sv=7, outm="f", imod="pnp", cfg="tcnt")
    _marcha(sim, s0)
    h7cc.restaurar(sim, d)
    assert "sv" not in d and "outm" not in d and "cfg" not in d and d["label"] == "-K1"
    assert h7cc.ajuste(d, "outm") == "n" and h7cc.ajuste(d, "imod") == "npn"


def test_h7cc_indicadores_de_estado_en_las_teclas():
    sim, s0, sw, d, no = _circuito(sv=6)
    _marcha(sim, s0)
    assert h7cc.pantalla(sim, d)["luces"] == [False] * 6
    _pulsos(sim, sw, 3)
    assert h7cc.pantalla(sim, d)["luces"] == [True] * 3 + [False] * 3
    d["indc"] = "allt"
    assert h7cc.pantalla(sim, d)["luces"] == [True] * 6


def _ventana(sim, d):
    import importlib
    W = importlib.import_module("devices.h7cc_win")

    class App:
        dirty = False
        enlace = None
        def __init__(s, sim): s.sim = sim
        def redraw(s): pass

    class Win(W.H7CCWindow):
        def __init__(self, app, comp):
            self.app, self.comp, self._vig = app, comp, None
            self._down, self._lat, self._acorde = {}, set(), None
            self.t, self.pend = 0.0, []
        def refrescar(self): pass
        def after(self, ms, fn): self.pend.append(fn); return len(self.pend)
        def after_cancel(self, i): pass
        def _ahora(self): return self.t
    return W, Win(App(sim), d)


def test_h7cc_ventana_ratón():
    with tk_falso(messagebox=True) as tk:
        mb = tk.messagebox
        mensajes = []
        mb.showinfo = lambda titulo, texto, **k: mensajes.append(texto)
        mb.askokcancel = lambda *a, **k: True
        sim, s0, sw, d, no = _circuito(sv=5)
        _marcha(sim, s0)
        W, w = _ventana(sim, d)
        K = W.K
        ev = lambda caja, dy=10: types.SimpleNamespace(x=(caja[0] + 10) * K, y=(caja[1] + dy) * K)
        st = h7cc.nav(sim, d)
        # un clic en la mitad de arriba de la cifra 1 suma; en la de abajo resta
        w._press(ev(W.KEYS[("U", 1)])); w._release(ev(W.KEYS[("U", 1)]))
        assert d["sv"] == 6
        w._press(ev(W.KEYS[("D", 1)])); w._release(ev(W.KEYS[("D", 1)]))
        assert d["sv"] == 5
        # RST: 1 s mantenido
        _pulsos(sim, sw, 2)
        z = types.SimpleNamespace(x=(W.ZONA_RST[0] + 10) * K, y=(W.ZONA_RST[1] + 10) * K)
        w.t = 1.0; w._press(z); w.t = 1.4; w._vigila(); assert _pv(sim, d) == 2
        w.t = 2.2; w._vigila(); assert _pv(sim, d) == 0, "a 1 s hace el reset"
        w._release(z)
        # MODE: corta cambia de pantalla (en 1cnt no hay), larga entra en el ajuste de funciones y se vuelve a salir
        zm = types.SimpleNamespace(x=(W.ZONA_MODE[0] + 10) * K, y=(W.ZONA_MODE[1] + 10) * K)
        w.t = 5.0; w._press(zm); w.t = 6.0; w._vigila(); assert st["modo"] == "run"
        w.t = 7.1; w._vigila(); assert st["modo"] == "func"
        w._release(zm)
        w.t = 8.0; w._press(zm); w._release(zm)
        n = len(h7cc.lista(d))
        assert st["idx"] == n - 1, "corto con las de arriba (UP1+UP3): parámetro anterior"
        w._press_dcho(zm); w._release(zm)
        assert st["idx"] == 0, "botón derecho (DW1+DW3): parámetro siguiente"
        w.t = 10.0; w._press(zm); w.t = 12.2; w._vigila(); w._release(zm)
        assert st["modo"] == "run"
        # candado
        zl = types.SimpleNamespace(x=(W.LOCK[0] + 10) * K, y=(W.LOCK[1] + 10) * K)
        w._press(zl)
        assert st["kp"]
        # UP1+UP6 con una tecla retenida: se suelta fuera de la tecla y se pulsa la otra
        st["kp"] = False
        fuera = types.SimpleNamespace(x=-50, y=-50)
        w.t = 20.0; w._press(ev(W.KEYS[("U", 1)])); w._release(fuera)
        assert ("U", 1) in w._lat and st["modo"] == "run"
        w.t = 21.0; w._press(ev(W.KEYS[("U", 6)])); w.t = 23.2; w._vigila(); w._release(ev(W.KEYS[("U", 6)]))
        assert st["modo"] == "cfg" and not w._lat
        # botones ? y R
        h7cc.acorde(sim, d, {("U", 1), ("U", 6)}, 2.5)
        w._press(types.SimpleNamespace(x=(W.AYUDA[0] + 5), y=(W.AYUDA[1] + 5)))
        assert mensajes and "H7CC" in mensajes[0]
        d["sv"] = 9
        w._press(types.SimpleNamespace(x=(W.RESET[0] + 5), y=(W.RESET[1] + 5)))
        assert "sv" not in d


def test_h7cc_ventana_dibuja_sin_errores():
    with tk_falso():
        sim, s0, sw, d, no = _circuito(sv=5)
        _marcha(sim, s0)
        W, w = _ventana(sim, d)
        import devices.h7cc_win as H
        class Cv:
            def __init__(s): s.n = 0
            def __getattr__(s, nombre):
                def f(*a, **k):
                    s.n += 1
                return f
        cv = Cv()
        H.draw_static(cv)
        H.draw_face(cv, d, sim, {("U", 1)}, True)
        H.draw_face(cv, d, None, (), False)
        assert cv.n > 100


if __name__ == "__main__":
    import sys
    fallos = 0
    for nombre, f in sorted(globals().items()):
        if nombre.startswith("test_") and callable(f):
            try:
                f()
                print("ok  ", nombre)
            except Exception as e:                     # noqa: BLE001
                import traceback
                traceback.print_exc()
                print("FALLA", nombre, e)
                fallos += 1
    sys.exit(1 if fallos else 0)
