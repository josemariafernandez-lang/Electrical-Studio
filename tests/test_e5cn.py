"""Pruebas del controlador de temperatura OMRON E5CN (sin interfaz). Ejecutar: python tests/test_e5cn.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso
from model import Document, Project
from sim import Simulator
from devices import e5cn


def _circuito(sp=30, sensor=True):
    """Fase -> -S0 -> terminal 9 del E5CN (10 a neutro). Contacto NA «1-2» con su etiqueta, en serie con una lámpara."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(e5cn.TYPE, -40, 300, label="-A1")                 # 9 en (-100,220), 10 en (-100,380)
    p.add_comp("X_N", -100, 400, rot=2)
    no = p.add_comp("CONT_NO", 600, 100, label="-A1")
    d["sp"] = sp
    if sensor:                                                          # termopar K en las bornas 4 (-) y 5 (+): sin sensor hay S.Err
        from model import term_points
        t4 = term_points(d)[3]
        p.add_comp("TERMOPAR", t4[0] - 20, t4[1] + 20, label="-B1")
    return Simulator(p), s0, d, no


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def test_e5cn_logica_on_off_con_histeresis():
    s = e5cn.siguiente
    assert s(False, 25, 30) and s(True, 25, 30), "PV muy por debajo de SP: conecta"
    assert not s(False, 25, 25) and not s(True, 25, 25) and not s(True, 25, 20), "PV >= SP: desconecta"
    assert s(False, 25.0, 26.0) and not s(False, 25.1, 26.0) and s(True, 25.1, 26.0), "los décimos no pierden precisión"
    assert s(True, 25, 26) and not s(False, 25.5, 26.4) and s(True, 25.5, 26.4), "dentro de la histéresis mantiene"
    assert e5cn.sp_of({}) == 0 and e5cn.sp_of(dict(sp=5000)) == 1300.0 and e5cn.sp_of(dict(sp=-999)) == -200.0
    assert e5cn.sp_of(dict(sp=12.34, int=10)) == 12.3 and e5cn.sp_of(dict(sp=12.6)) == 13.0, "K: enteros; tipo 1: décimas"
    assert e5cn.sp_of(dict(sp="x")) == 0


def test_e5cn_alimentacion_y_salida():
    sim, s0, d, no = _circuito(30)
    sim.step(0.1)
    assert not sim.is_closed(no) and not e5cn.alimentado(d, sim) and not e5cn.salida_1(sim, d)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert e5cn.alimentado(d, sim) and sim.is_closed(no) and e5cn.salida_1(sim, d), "SP 30 > PV 25: calienta"
    d["sp"] = 25; sim.step(0.1)
    assert not sim.is_closed(no), "SP = PV: desconecta"
    d["sp"] = 26; sim.step(0.1)
    assert sim.is_closed(no), "SP - 1 = PV: vuelve a conectar"
    d["sp"] = 0; _avanza(sim, 1.0)
    assert not sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no) and not e5cn.salida_1(sim, d), "sin alimentación todo en reposo"


def test_e5cn_por_defecto_consigna_0_no_conecta():
    sim, s0, d, no = _circuito()
    d.pop("sp")
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    assert not sim.is_closed(no) and DispTexto(d) == "SV 0 °C"


def DispTexto(d):
    from dispositivos import REGISTRO
    return REGISTRO[e5cn.TYPE].texto(d)


def test_e5cn_pv_por_la_entrada_analogica():
    sim, s0, d, no = _circuito(30)
    assert e5cn.pv_of(sim, d) == 25.0
    sim.toggle(s0["id"]); sim.step(0.1); assert sim.is_closed(no)
    assert sim.set_analogica("-A1", 31.0) and sim.analogicas == {"-A1": 31.0}
    assert e5cn.pv_of(sim, d) == 31.0 and not sim.is_closed(no), "PV 31 >= SP 30: desconecta"
    assert not sim.set_analogica("-A1", 31.0), "sin cambios"
    sim.set_analogica("-A1", 29.5); assert not sim.is_closed(no), "entre SP-1 y SP mantiene"
    sim.set_analogica("-A1", 29.0); assert sim.is_closed(no), "PV <= SP - 1: conecta"
    assert sim.set_analogica("-A1", None) and e5cn.pv_of(sim, d) == 25.0 and not sim.set_analogica("-A1", None)


def test_e5cn_se_guarda_catalogo_y_simbolo():
    from biblioteca import apply_defaults
    from catalogo import TERM_NAMES, CATEGORIES, TIMERS
    from dispositivos import colocar_acompanantes, REGISTRO
    from model import TYPES
    p = Project()
    d = p.add_comp(e5cn.TYPE, 0, 0, label="-A1")
    d["sp"] = 120
    doc2 = Document(); doc2.loads(Document([p]).dumps())
    assert doc2.sheets[0].comps[0]["sp"] == 120
    t = TYPES[e5cn.TYPE]
    assert TERM_NAMES[e5cn.TYPE] == ["9", "10", "3", "4", "5"] and len(t["terms"]) == 5 and e5cn.TYPE in TIMERS
    assert all(x % 20 == 0 and y % 20 == 0 for x, y in t["terms"]), "terminales en la rejilla"
    nuevos = colocar_acompanantes(p, d)
    assert [n["type"] for n in nuevos] == ["CONT_NO", "CONT_SUB"] and nuevos[0]["tn"] == ["1", "2"]
    assert nuevos[1]["tn"] == ["8", "7", "6"], "SUB1/SUB2: común 8 y bornas 7 (izquierda) y 6 (derecha)"
    assert all(n["label"] == "-A1" for n in nuevos)
    c = apply_defaults(dict(id=1, type=e5cn.TYPE, x=0, y=0, rot=0, flip=0, label="-A1"))
    assert c["maker"] == "OMRON" and "E5CN" in c["ref"]
    assert any(n == "PLCs y controladores" and e5cn.TYPE in tipos for n, _, tipos in CATEGORIES)
    from catalogo import SUBCATEGORIES, subcategory_of
    assert [x[0] for x in SUBCATEGORIES[11]] == ["PLC", "Controladores"] and subcategory_of(e5cn.TYPE) == 1
    assert TYPES[e5cn.TYPE]["prefix"] == "K" if "prefix" in TYPES[e5cn.TYPE] else True
    sim, s0, dd, no = _circuito(30)
    assert REGISTRO[e5cn.TYPE].indicadores(sim, dd) == [("OUT1", False, False), ("SUB1", False, False), ("SUB2", False, False)]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert REGISTRO[e5cn.TYPE].indicadores(sim, dd) == [("OUT1", True, False), ("SUB1", False, False), ("SUB2", False, False)]


def test_e5cn_frontal_cifras_teclas_y_tamano():
    import sys, types
    with tk_falso() as tk:
        mb = getattr(tk, "messagebox", None)
        import importlib
        W = importlib.import_module("devices.e5cn_win")
        from devices import e5cn
        assert W.SIZE == (320, 340), "frontal al 80 % de 400 x 425"
        assert W.digitos(25) == "  25" and W.digitos("") == "    " and W.digitos(1300) == "1300"
        assert W.formato(25)[0] == " 250" and W.formato(100.0)[0] == "1000" and W.formato(0)[0] == "  00"
        assert W.formato(-5)[0] == " -50" and W.formato(0.5)[0] == "  05" and W.formato(-99.9)[0] == "-999"
        assert W.formato(5000) == ("2300", False) and W.formato(-500) == ("-200", False), "se satura en los extremos"
        assert W.formato(1300) == ("1300", False) and W.formato(-200) == ("-200", False) and W.formato(999.9) == ("9999", True)
        assert W.formato(-99.9) == ("-999", True) and W.formato(25) == (" 250", True)
        assert len(W.trazo(W.FLECHA)) > 30 and W.trazo("M 0,0 L 10,0 10,10 Z") == [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0)]

        class Cv:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        cv = Cv(); W.draw_static(cv)
        sim, s0, d, no = _circuito(30)
        sim.toggle(s0["id"]); sim.step(0.1)
        cv = Cv(); W.draw_face(cv, d, sim, "arriba"); assert cv.n
        # solo se encienden los segmentos de las cifras mostradas
        luz = [a for nm, a, k in cv.n if nm == "create_polygon" and k.get("fill") == W.SEG_ON]
        assert len(luz) > 10

        class App:
            dirty, redrawn = False, 0
            def __init__(s, sim): s.sim = sim
            def redraw(s): s.redrawn += 1

        class Win(W.E5CNWindow):
            def __init__(self, app, comp):
                self.app, self.comp, self._pulsada, self._rep, self._n = app, comp, None, None, 0
                self._oculto, self._todo, self._tn, self._cons, self._rn, self.t, self.pend = False, False, None, False, None, 0.0, []
                self._tm, self._nm, self._rm = None, 0, None
            def _ahora(self): return self.t
            def refrescar(self): pass
            def after(self, ms, fn): self.pend.append(fn) if ms == 1000 else None; return 1
            def after_cancel(self, i): pass

        w = Win(App(sim), d)
        k = W.K
        ev = lambda nombre, dx=100: types.SimpleNamespace(x=(W.KEYS[nombre][0] + dx) * k, y=(W.KEYS[nombre][1] + 100) * k)
        assert w._tecla(ev("arriba").x, ev("arriba").y) == "arriba" and w._tecla(5, 5) is None
        d["int"] = 10                                       # sensor con décimas
        w._press(ev("arriba")); assert d["sp"] == 30.1; w._release(ev("arriba"))
        w._press(ev("abajo")); w._release(ev("abajo")); w._press(ev("abajo")); assert d["sp"] == 29.9
        w._n = 12; assert w._paso() == 0.5
        w._n = 40; assert w._paso() == 1.0
        w._n = 0; w._release(None)
        d["int"] = 5; d["sp"] = 1299.8; w._press(ev("arriba")); w._release(None); w._press(ev("arriba"))
        assert d["sp"] == 1300.0, "tope en 1300"
        # navegación por niveles con las teclas
        d["sp"] = 30
        nv = lambda: e5cn.nav(sim, d)["nivel"]
        def mantener(seg, tecla="nivel", comprobar=None):
            w.t = 0.0; w._press(ev(tecla))
            for t in (0.5, 1.0, 1.25, 1.5, 2.0, 3.0, 3.5):
                if t <= seg and w._tn is not None:
                    w.t = t; w._vigila_nivel()
                    if comprobar: comprobar(t)
            w.t = seg; w._release(None)
        mantener(0.3); assert nv() == "aj" and e5cn.parametro(sim, d) == "ladj", "pulsación corta: operación -> ajuste (L.Adj)"
        assert W.textos(sim, d) == ("ladj", "    ", 0, False)
        orden = []
        for _ in range(len(e5cn.LISTA_AJUSTE)):
            w._press(ev("modo")); w._release(None); orden.append(e5cn.parametro(sim, d))
        assert orden == e5cn.LISTA_AJUSTE[1:] + ["ins"], "el bucle del nivel de ajuste salta L.Adj al dar la vuelta"
        e5cn.nav(sim, d)["idx"] = e5cn.LISTA_AJUSTE.index("hys")
        w._press(ev("arriba")); w._release(None); assert d["hys"] == 2.0, "K: de grado en grado"
        mantener(0.3); assert nv() == "op", "pulsación corta: ajuste -> operación"
        mantener(2.0); assert nv() == "op", "1-3 s: parpadea y al soltar no cambia"
        mantener(0.3); assert nv() == "aj"
        vistos = []
        mantener(2.0, comprobar=lambda t: vistos.append((t, w._oculto)))
        assert nv() == "aj" and (1.0, True) in vistos, "en ajuste, de 1 a 3 s también parpadea y al soltar no cambia"
        mantener(3.2); assert nv() == "ini", "ajuste -> inicial con 3 s"
        mantener(1.2); w.pend.pop()(); assert nv() == "op"
        # de 1 a 3 s parpadea toda la pantalla; si se suelta, sigue en operación
        vistos = []
        mantener(2.0, comprobar=lambda t: vistos.append((t, w._oculto)))
        assert nv() == "op" and not w._oculto and (1.0, True) in vistos and (1.25, False) in vistos
        mantener(3.2); assert nv() == "ini", "operación -> inicial con 3 s"
        assert e5cn.nav(sim, d)["stop"] and not e5cn.salida_1(sim, d), "control parado"
        assert e5cn.parametro(sim, d) == "int" and W.textos(sim, d) == ("cn-t", "   5", False, False)
        orden = []
        for _ in range(12):
            w._press(ev("modo")); w._release(None); orden.append(e5cn.parametro(sim, d))
        assert orden == ["du", "slh", "sll", "cntl", "shc", "ptrn", "orev", "alt1", "alh1", "alt2", "alh2", "int"], \
            "orden del aparato real (sin St, CP ni C-CP con ON/OFF) y vuelta al primero"
        assert W.textos(sim, d)[:2] == ("cn-t", "   5")
        for par, esperado in (("du", (" d-u", "   c")), ("slh", ("sl-h", "1300")), ("sll", ("sl-l", "-200")), ("cntl", ("cntl", "onof"))):
            e5cn.nav(sim, d)["idx"] = e5cn.LISTA_INICIAL.index(par); assert W.textos(sim, d)[:2] == esperado, par
        # in-t 0-25, d-u C/F, cntl onof/pid (no afectan a la simulación)
        e5cn.nav(sim, d)["idx"] = 0
        for _ in range(30): e5cn.ajusta(sim, d, 1, 0.1)
        assert d["int"] == 25 and W.textos(sim, d)[1] == "  25"
        for _ in range(30): e5cn.ajusta(sim, d, -1, 0.1)
        assert d["int"] == 0 and W.textos(sim, d)[1] == "   0"
        d["int"] = 5
        e5cn.nav(sim, d)["idx"] = e5cn.LISTA_INICIAL.index("du")
        e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == "   f" and e5cn.fahrenheit(d)
        e5cn.ajusta(sim, d, -1, 0.1); assert W.textos(sim, d)[1] == "   c"
        assert len(W.unidad_segs(True)) == 4 and W.unidad_segs(True) != W.unidad_segs(False)
        e5cn.nav(sim, d)["idx"] = e5cn.LISTA_INICIAL.index("cntl")
        e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == " pid" and e5cn.pid(d)
        e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == "onof"
        assert all(ch in W.CIFRAS for n in ("d-u", "cn-t", "sl-h", "sl-l", "cntl", "orev", "or-r", "or-d", "onof", " pid", " oFF", "sp-m", "hys", "sprt") for ch in n), "todas las letras de los nombres tienen dibujo"
        c_n = Cv(); W._cifra(c_n, W.PV_SEG, W.PV_X0, W.PV_X0, W.CIFRAS["n"])
        assert sum(1 for nm, a, k in c_n.n if nm == "create_polygon" and k.get("fill") == W.SEG_ON) == 6, "la N enciende sus diagonales"
        assert W.CIFRAS["h"] == "bcefg", "H mayúscula"
        assert W.CIFRAS["u"] == "bcdef" and W.CIFRAS["o"] == "acdeg" and W.CIFRAS["n"] == "efbcqr" and W.CIFRAS["F"] == "aefg"
        # límites: sl-h de 0 a 1300 y sl-l de -200 a 0, de 1 en 1
        e5cn.nav(sim, d)["idx"] = e5cn.LISTA_INICIAL.index("slh")
        e5cn.ajusta(sim, d, -1, 0.1); assert d["slh"] == 1299
        e5cn.ajusta(sim, d, -1, 1.0); assert d["slh"] == 1289
        for _ in range(200): e5cn.ajusta(sim, d, -1, 1.0)
        assert d["slh"] == 0.1 or d["slh"] == 0, "sl-h no baja de 0"
        d["slh"] = 1300.0
        e5cn.nav(sim, d)["idx"] = e5cn.LISTA_INICIAL.index("sll")
        e5cn.ajusta(sim, d, 1, 0.1); assert d["sll"] == -199
        for _ in range(100): e5cn.ajusta(sim, d, 1, 1.0)
        assert d["sll"] <= 0, "sl-l no pasa de 0"
        d["sll"], d["sp"] = -200.0, 30.0
        e5cn.nav(sim, d)["idx"] = e5cn.lista("ini", d).index("orev")
        w._press(ev("arriba")); w._release(None); assert d["orev"] == 1 and d["sp"] == 30, "orev cambia una vez"
        # inicial -> operación: a 1 s se enciende toda la pantalla 1 s y entonces vuelve a operación
        w.pend.clear(); mantener(1.2)
        assert nv() == "ini" and w._todo and w.pend, "aún en el nivel inicial con toda la pantalla encendida"
        w.pend.pop()(); assert nv() == "op" and not w._todo and not e5cn.nav(sim, d)["stop"]
        sim.step(0.1)
        sim.toggle(s0["id"]); sim.step(0.1)
        d["sp"] = 40; w._press(ev("arriba")); assert d["sp"] == 40, "sin alimentación las teclas no actúan"
        w._press(ev("nivel")); w._release(None); w._press(ev("modo")); assert d["sp"] == 40
        cv = Cv(); W.draw_face(cv, d, sim, None, False, True)


def test_e5cn_parametros_del_nivel_inicial_pid_y_calor_frio():
    sim, s0, d, no = _circuito(30)
    sim.toggle(s0["id"]); sim.step(0.1)
    st = e5cn.nav(sim, d); st["nivel"] = "ini"
    assert e5cn.lista("ini", d) == ["int", "du", "slh", "sll", "cntl", "shc", "ptrn", "orev", "alt1", "alh1", "alt2", "alh2"]
    d["cntl"] = 1                                                    # PID: aparecen St y CP
    assert e5cn.lista("ini", d) == ["int", "du", "slh", "sll", "cntl", "shc", "st", "ptrn", "cp", "orev", "alt1", "alh1", "alt2", "alh2"]
    d["shc"] = 1                                                     # calor/frío: aparece C-CP
    assert e5cn.lista("ini", d) == ["int", "du", "slh", "sll", "cntl", "shc", "ptrn", "cp", "ccp", "orev", "alt1", "alh1"], \
        "con calor/frío desaparece St y ALt2 y aparece C-CP"
    d["cntl"] = 0                                                    # sin PID desaparecen CP, C-CP y St aunque siga en H-C
    assert e5cn.lista("ini", d) == ["int", "du", "slh", "sll", "cntl", "shc", "ptrn", "orev", "alt1", "alh1"], "y sigue sin ALt2"
    assert not {"ccp", "st", "cp", "alt2"} & set(e5cn.lista("ini", d))
    d.pop("cntl"); d.pop("shc")
    import types, importlib, sys
    with tk_falso() as tk:
        mb = getattr(tk, "messagebox", None)
        W = importlib.import_module("devices.e5cn_win")
        def ve(k):
            st["idx"] = e5cn.lista("ini", d).index(k); return W.textos(sim, d)[:2]
        d["cntl"] = 1; d["shc"] = 0
        assert ve("st") == ("  st", "  on")
        d["shc"] = 1
        assert ve("shc") == ("s-hc", " h-c") and ve("ptrn") == ("ptrn", " off")
        assert ve("cp") == ("  cp", "  20") and ve("ccp") == ("c-cp", "  20")
        assert ve("orev") == ("orev", "or-r") and ve("alt1") == ("alt1", "   2")
        e5cn.ajusta(sim, d, 1, 0.1); e5cn.nav(sim, d)["idx"] = e5cn.lista("ini", d).index("shc")
        ve("shc"); e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == "stnd" and e5cn.conmutado(d, "shc") == 0
        d["shc"] = 1
        for k, lo, hi in (("cp", 1, 20), ("ccp", 1, 20), ("alt1", 0, 13)):
            ve(k)
            for _ in range(40): e5cn.ajusta(sim, d, -1, 0.1)
            assert d[k] == lo, k
            for _ in range(40): e5cn.ajusta(sim, d, 1, 0.1)
            assert d[k] == hi, k
        d["shc"] = 0; ve("st"); e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == " off"; d["shc"] = 1
        ve("ptrn")
        for esperado in ("stop", "cont", "cont"):                      # oFF -> StoP -> CoNt, sin dar la vuelta
            e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == esperado
        e5cn.ajusta(sim, d, -1, 0.1); assert W.textos(sim, d)[1] == "stop"
        e5cn.ajusta(sim, d, -1, 0.1); e5cn.ajusta(sim, d, -1, 0.1); assert W.textos(sim, d)[1] == " off"
        assert all(ch in W.CIFRAS for t in ("stop", "cont") for ch in t)
        ve("orev"); e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == "or-d"
        st["nivel"], st["idx"] = "op", 0
        d["shc"] = 0
        e5cn.pulsa_modo(sim, d)                                       # tras la vista principal viene r-S (sin Ct1 ni LCr1)
        assert e5cn.parametro(sim, d) == "rs" and "ct1" not in e5cn.lista("op", d) and "lcr1" not in e5cn.lista("op", d)
        st["idx"] = 1
        assert W.textos(sim, d)[:2] == (" r-s", " run")
        assert all(ch in W.CIFRAS for ch in " r-s run stop")
        d["orev"] = 0; d["sp"] = 40; sim.step(0.1); assert e5cn.salida_1(sim, d) is True, "PV 25 < SP 40: calentando"
        class Cv2:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        def led_stop():
            cv = Cv2(); W.draw_face(cv, d, sim)
            bx, by = [(x, y) for n, x, y, _, _, _ in W.LEDS if n == "STOP"][0]
            x, y = W._p(bx, by)
            return [k.get("fill") for nm, a, k in cv.n if nm == "create_rectangle" and abs(a[0] - x) < 1 and abs(a[1] - y) < 1][0] == W.AMB_ON
        assert not led_stop()
        e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == "stop" and e5cn.parado(sim, d)
        sim.step(0.1); assert e5cn.salida_1(sim, d) is False, "en StoP la salida se desconecta"
        assert led_stop(), "se enciende el led STOP"
        e5cn.ajusta(sim, d, -1, 0.1); sim.step(0.1); assert not led_stop()
        assert W.textos(sim, d)[1] == " run" and e5cn.salida_1(sim, d) is True and not e5cn.parado(sim, d)
        d["sp"] = 30
        e5cn.pulsa_modo(sim, d); assert e5cn.parametro(sim, d) == "al1"
        assert W.textos(sim, d) == ("al-1", "   0", False, False) and e5cn.UNIDAD >= {"al1", "al2"}, "K: sin decimales"
        d["int"] = 10; assert W.textos(sim, d) == ("al-1", "  00", False, True)
        for _ in range(5): e5cn.ajusta(sim, d, 1, 0.1)
        assert d["al1"] == 0.5 and W.textos(sim, d)[1] == "  05"
        for _ in range(3000): e5cn.ajusta(sim, d, -1, 1.0)
        assert d["al1"] == -99.9 and W.textos(sim, d)[1] == "-999"
        for _ in range(3000): e5cn.ajusta(sim, d, 1, 1.0)
        assert d["al1"] == 999.9 and W.textos(sim, d)[1] == "9999"
        e5cn.pulsa_modo(sim, d); assert e5cn.parametro(sim, d) == "al2" and W.textos(sim, d)[0] == "al-2"
        d["shc"] = 1; assert "al2" not in e5cn.lista("op", d), "con calor/frío no hay AL-2"; d["shc"] = 0
        # tipos de alarma 1, 4 y 5: dos valores (AL1H y AL1L) en lugar de AL-1; igual con la alarma 2
        for tipo in (1, 4, 5):
            d["alt1"] = tipo; d["alt2"] = tipo
            assert e5cn.lista("op", d) == ["pv", "rs", "al1h", "al1l", "al2h", "al2l"], tipo
        d["alt1"], d["alt2"] = 4, 2
        assert e5cn.lista("op", d) == ["pv", "rs", "al1h", "al1l", "al2"]
        d["alt1"], d["alt2"] = 3, 5
        assert e5cn.lista("op", d)[-3:] == ["al1", "al2h", "al2l"]
        d["shc"] = 1; assert e5cn.lista("op", d)[-1] == "al1", "con calor/frío ninguna de la alarma 2"; d["shc"] = 0
        d["alt1"], d["alt2"] = 1, 1
        st["idx"] = e5cn.lista("op", d).index("al1h")
        assert W.textos(sim, d) == ("al1h", "  00", False, True)
        st["idx"] = e5cn.lista("op", d).index("al2l"); assert W.textos(sim, d)[0] == "al2l"
        assert e5cn.ajusta(sim, d, 1, 0.1) and d["al2l"] == 0.1
        d["alt1"], d["alt2"] = 2, 2
        st["idx"] = e5cn.lista("op", d).index("al2")
        e5cn.pulsa_modo(sim, d); assert e5cn.parametro(sim, d) == "pv", "vuelve a PV/SP"
        assert W.CIFRAS["1"] == "bc" and all(ch in W.CIFRAS for ch in "ct 1")
        # letras nuevas
        assert W.CIFRAS["r"] == "abefgr" and W.CIFRAS["v"] == "efpt" and W.CIFRAS["e"] == "adefg"
        for k in e5cn.LISTA_INICIAL:
            assert e5cn.DESCRIPCION[k]
        for t in ("s-hc", "stnd", " h-c", "ptrn", "c-cp", "alt1", "or-d"):
            assert all(ch in W.CIFRAS for ch in t), t


def test_e5cn_nivel_de_ajuste_y_alarmas_histeresis():
    sim, s0, d, no = _circuito(30)
    d["int"] = 10                                        # sensor con décimas (el K por defecto va en enteros)
    sim.toggle(s0["id"]); sim.step(0.1)
    st = e5cn.nav(sim, d); st["nivel"] = "aj"
    L = e5cn.lista
    assert L("aj", d) == ["ladj", "ins", "hys", "sprt"], "ON/OFF estándar"
    d["shc"] = 1; assert L("aj", d) == ["ladj", "ins", "cdb", "hys", "chys", "sprt"], "ON/OFF calor/frío"
    d["cntl"] = 1; assert L("aj", d) == ["ladj", "at", "ins", "p", "i", "d", "csc", "cdb", "sprt", "olh", "oll", "orl"], "PID calor/frío"
    d["shc"] = 0; assert L("aj", d) == ["ladj", "at", "ins", "p", "i", "d", "sprt"], "PID estándar"
    d["cntl"] = 0
    import types, importlib, sys
    with tk_falso() as tk:
        mb = getattr(tk, "messagebox", None)
        W = importlib.import_module("devices.e5cn_win")
        def ve(k, nivel="aj"):
            st["nivel"] = nivel; st["idx"] = e5cn.lista(nivel, d).index(k); return W.textos(sim, d)
        # valores de fábrica que se ven en cada pantalla
        d["shc"], d["cntl"] = 1, 1                       # PID calor/frío: están todos los parámetros
        for k, esperado in (("ins", (" ins", "  00")), ("hys", (" hys", "  10")), ("sprt", ("sprt", " oFF")),
                            ("cdb", ("c-db", "  00")), ("p", ("   p", "  80")), ("i", ("   i", " 233")), ("d", ("   d", "  40")),
                            ("csc", ("c-sc", " 100")), ("olh", ("ol-h", "1050")), ("oll", ("ol-l", "~050")),
                            ("orl", (" orl", "  00"))):
            d["cntl"] = 0 if k == "hys" else 1
            t = ve(k)
            assert (t[0].strip(), t[1]) == (esperado[0].strip(), esperado[1]) and len(t[0]) == 4, (k, t)
            assert all(ch in W.CIFRAS for ch in t[0] + t[1]), k
        d["cntl"] = 1
        assert (ve("at")[0].strip(), ve("at")[1]) == ("at", " off") and e5cn.DESCRIPCION["at"]
        e5cn.ajusta(sim, d, 1, 0.1); assert W.textos(sim, d)[1] == "at-2"
        d.pop("at")
        assert ve("csc")[3] == 1 and ve("i")[3] is False and ve("p")[3] is True, "puntos decimales"
        d["shc"] = 1
        for k in ("ladj", "ins", "hys", "chys", "cdb", "p", "i", "d", "csc", "olh", "oll", "orl", "sprt"):
            assert e5cn.DESCRIPCION[k], k
        ve("ladj"); assert e5cn.ajusta(sim, d, 1, 0.1) is False and e5cn.ajusta(sim, d, -1, 0.1) is False, "L.Adj no se edita"
        # rangos de los editables
        for k, lo, hi in (("ins", -199.9, 999.9), ("cdb", -19.9, 99.9), ("chys", 0.1, 999.9), ("p", 0.1, 999.9),
                          ("i", 0.0, 3999.0), ("d", 0.0, 3999.0), ("csc", 0.01, 99.99), ("orl", 0.0, 100.0)):
            if k == "chys": d["cntl"] = 0
            else: d["cntl"] = 1
            ve(k)
            n = 500 if k in ("i", "d") else 2                 # los enteros avanzan de 10 en 10 como máximo
            for _ in range(n): e5cn.ajusta(sim, d, -1, 1000.0)
            assert d[k] == lo, (k, d[k])
            for _ in range(n): e5cn.ajusta(sim, d, 1, 1000.0)
            assert d[k] == hi, (k, d[k])
            d.pop(k)
        d["cntl"] = 1
        ve("olh"); [e5cn.ajusta(sim, d, 1, 1000.0) for _ in range(2)]; assert d["olh"] == 105.0
        ve("oll"); [e5cn.ajusta(sim, d, 1, 1000.0) for _ in range(5)]; assert d["oll"] == 104.9
        d.pop("oll"); d.pop("olh"); d["shc"] = 0; assert e5cn.num(d, "oll") == -5.0, "estándar: -5,0 de fábrica"
        d["shc"], d["cntl"] = 0, 0
        # L.Adj: el punto decimal va tras la primera cifra
        ve("ladj")
        class Cv3:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        cv = Cv3(); W.draw_face(cv, d, sim)
        ovales = [a for nm, a, k in cv.n if nm == "create_oval" and k.get("fill") == W.SEG_ON or nm == "create_oval" and k.get("fill") == W.RED_ON]
        assert ovales, "punto rojo encendido de PV"
        assert abs((ovales[0][0] + ovales[0][2]) / 2 - W._p(W.PV_PUNTO[0] + W.PV_X[0] - W.PV_X[2], 0)[0]) < 1.0, "tras la L"
        # todo: se encienden todos los indicadores
        cv = Cv3(); W.draw_face(cv, d, sim, None, False, True)
        encendidos = [k.get("fill") for nm, a, k in cv.n if nm == "create_rectangle" and k.get("fill") in (W.ALM_ON, W.AMB_ON)]
        assert len(encendidos) == 9, "SUB1-3, HA, OUT1, OUT2, STOP, CMW y MANU"
        # letras nuevas
        for ch, segs in (("w", "efbcrt"), ("q", "abcfg"), ("b", "cdefg"), ("j", "bcde")):
            assert W.CIFRAS[ch] == segs
        # alarmas: ALH1 tras ALt1 y ALH2 tras ALt2 (esta desaparece con calor/frío)
        d["cntl"] = 0
        lista = e5cn.lista("ini", d)
        assert lista[lista.index("alt1") + 1] == "alh1" and lista[lista.index("alt2") + 1] == "alh2"
        assert ve("alh1", "ini")[:2] == ("alh1", "  02") and ve("alh2", "ini")[:2] == ("alh2", "  02")
        d["shc"] = 1; assert "alh2" not in e5cn.lista("ini", d) and "alh1" in e5cn.lista("ini", d); d["shc"] = 0
        ve("alh1", "ini")
        for _ in range(3): e5cn.ajusta(sim, d, -1, 0.1)
        assert d["alh1"] == 0.1
        for _ in range(2): e5cn.ajusta(sim, d, 1, 1000.0)
        assert d["alh1"] == 999.9
    # InS suma un desplazamiento al PV (y es lo que usa el control)
    d["ins"] = 2.5
    assert e5cn.pv_of(sim, d) == 27.5
    d["ins"] = -30.0; d["sp"] = 0.0; d["hys"] = 1.0; d["orev"] = 0; sim.step(0.1)
    assert e5cn.pv_of(sim, d) == -5.0 and e5cn.salida_1(sim, d) is True, "PV desplazado -5 < SP 0 - hys: calienta"


def test_e5cn_parametros_accion_directa_limites_y_rampa():
    # acción directa (refrigeración): conecta con PV >= SP y desconecta con PV <= SP - hys
    assert e5cn.siguiente(False, 30.0, 30.0, 1.0, True) is True
    assert e5cn.siguiente(True, 29.5, 30.0, 1.0, True) is True and e5cn.siguiente(True, 29.0, 30.0, 1.0, True) is False
    assert e5cn.siguiente(False, 29.5, 30.0, 1.0, False) is False
    sim, s0, d, no = _circuito(30)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert e5cn.lista("op", d) == ["pv", "rs", "al1", "al2"] and e5cn.lista("aj", d) == e5cn.LISTA_AJUSTE
    d["orev"] = 1
    sim.step(0.1); assert e5cn.salida_1(sim, d) is False, "PV 25 < SP 30: refrigeración desconectada"
    d["sp"] = 20; sim.step(0.1); assert e5cn.salida_1(sim, d) is True
    d["orev"] = 0
    # límites de SP
    d["slh"], d["sll"] = 50.0, -10.0
    d["sp"] = 80; assert e5cn.sp_of(d) == 50.0
    d["sp"] = -50; assert e5cn.sp_of(d) == -10.0
    d["sp"] = 30
    e5cn.nav(sim, d)["nivel"] = "ini"; e5cn.nav(sim, d)["idx"] = 3          # sl-l
    for _ in range(500): e5cn.ajusta(sim, d, 1, 1.0)
    assert d["sll"] == 0.0, "sl-l no pasa de 0"
    d["slh"], d["sll"], d["sp"] = 999.9, -99.9, 30
    # rampa: sp-m sube a 6 °C/min desde PV (25 °C) hacia SP 30 °C
    d["sprt"] = 6.0
    assert e5cn.lista("op", d) == ["pv", "spm", "rs", "al1", "al2"]
    e5cn.nav(sim, d)["nivel"], e5cn.nav(sim, d)["idx"] = "op", 0
    sim.step(0.1)
    assert abs(sim.dev_state[d["id"]]["spm"] - 25.01) < 0.02
    e5cn.pulsa_modo(sim, d); assert e5cn.parametro(sim, d) == "spm"
    assert e5cn.ajusta(sim, d, 1, 0.1) is False, "sp-m no se edita"
    for _ in range(100): sim.step(1.0)
    assert e5cn.sp_efectivo(sim, d) == 30.0
    # sin alimentación vuelve a operación
    sim.toggle(s0["id"]); sim.step(0.1)
    assert e5cn.nav(sim, d)["nivel"] == "op" and e5cn.nav(sim, d)["idx"] == 0


def test_e5cn_limites_por_sensor_alh_y_modo_atras():
    sim, s0, d, no = _circuito(30)
    sim.toggle(s0["id"]); sim.step(0.1)
    # por defecto (K, tipo 5): 1300 / -200
    assert (e5cn.num(d, "slh"), e5cn.num(d, "sll")) == (1300.0, -200.0)
    esperado = {0: (850, -200), 1: (500, -199.9), 2: (100, 0), 6: (500, -20), 9: (400, -200), 16: (1700, 0),
                18: (1800, 100), 19: (90, 0), 24: (2300, 0), 25: (1300, 0), 23: (100, 0)}
    nav = e5cn.nav(sim, d); nav["nivel"] = "ini"; nav["idx"] = 0
    assert e5cn.parametro(sim, d) == "int"
    for t, (h, l) in esperado.items():
        d["int"] = 5; d.pop("slh", None); d.pop("sll", None)
        d["int"] = t - 1 if t > 0 else 1
        e5cn.ajusta(sim, d, 1, 1.0) if t > 0 else e5cn.ajusta(sim, d, -1, 1.0)
        assert d["int"] == t and (e5cn.num(d, "slh"), e5cn.num(d, "sll")) == (float(h), float(l)), (t, d)
    # un SP fuera del nuevo rango se recorta al cambiar de sensor
    d["int"], d["sp"] = 5, 900
    d.pop("slh", None); d.pop("sll", None)
    e5cn.ajusta(sim, d, -1, 1.0)                       # tipo 4: 0..100
    assert e5cn.sp_of(d) == 100.0
    assert "alh1" in e5cn.UNIDAD and "alh2" in e5cn.UNIDAD
    # modo hacia atrás
    nav["nivel"], nav["idx"] = "op", 0
    e5cn.retrocede_modo(sim, d); assert nav["idx"] == len(e5cn.lista("op", d)) - 1
    e5cn.retrocede_modo(sim, d); assert nav["idx"] == len(e5cn.lista("op", d)) - 2
    nav["nivel"], nav["idx"] = "aj", 1
    e5cn.retrocede_modo(sim, d); assert nav["idx"] == len(e5cn.lista("aj", d)) - 1


def test_e5cn_tecla_modo_mantenida_retrocede_cada_segundo():
    import sys, types, importlib
    with tk_falso() as tk:
        mb = getattr(tk, "messagebox", None)
        W = importlib.import_module("devices.e5cn_win")
        _modo_mantenido(W, types)


def _modo_mantenido(W, types):
    sim, s0, d, no = _circuito(30)
    sim.toggle(s0["id"]); sim.step(0.1)

    class App:
        dirty = False
        def __init__(s, sim): s.sim = sim
        def redraw(s): pass

    class Win(W.E5CNWindow):
        def __init__(self, app, comp):
            self.app, self.comp, self._pulsada, self._rep, self._n = app, comp, None, None, 0
            self._oculto, self._todo, self._tn, self._cons, self._rn, self.t = False, False, None, False, None, 0.0
            self._tm, self._nm, self._rm = None, 0, None
        def _ahora(self): return self.t
        def refrescar(self): pass
        def after(self, ms, fn): return 1
        def after_cancel(self, i): pass

    w = Win(App(sim), d)
    ev = types.SimpleNamespace(x=(W.KEYS["modo"][0] + 100) * W.K, y=(W.KEYS["modo"][1] + 100) * W.K)
    nav = e5cn.nav(sim, d); n = len(e5cn.lista("op", d))
    w._press(ev); w.t = 0.5; w._vigila_modo(); w._release(None)
    assert nav["idx"] == 1, "pulsación corta: avanza al soltar"
    w.t = 10.0; w._press(ev)
    for dt in (0.9, 1.0, 1.5, 2.0, 2.9, 3.0):
        w.t = 10.0 + dt; w._vigila_modo()
    w._release(None)
    assert nav["idx"] == (1 - 3) % n, "a 1, 2 y 3 s retrocede tres parámetros y no avanza al soltar"


def test_e5cn_decimales_segun_sensor():
    sim, s0, d, no = _circuito(30)
    sim.toggle(s0["id"]); sim.step(0.1)
    sin = {0, 5, 7, 9, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25}      # 23 (analógica) supuesta en enteros
    for t in range(26):
        d["int"] = t
        assert e5cn.decimales(d) == (t not in sin), t
    d.update(int=5, sp=30.37)
    assert e5cn.sp_of(d) == 30.0 and e5cn.pv_of(sim, d) == 25.0 and e5cn.num(d, "hys") == 1.0
    assert e5cn.rango(d, "al1")[:2] == (-99.0, 999.0)
    nav = e5cn.nav(sim, d); nav["idx"] = 0
    e5cn.ajusta(sim, d, 1, 0.1); assert d["sp"] == 31.0, "sensor 0: de grado en grado"
    sim.analogicas["-A1"] = 123.4
    assert e5cn.pv_of(sim, d) == 123.0
    d["int"] = 10; d["sp"] = 30.37
    assert e5cn.sp_of(d) == 30.4 and e5cn.pv_of(sim, d) == 123.4 and e5cn.rango(d, "al1")[:2] == (-99.9, 999.9)
    e5cn.ajusta(sim, d, 1, 0.1); assert d["sp"] == 30.5
    import types, importlib, sys
    with tk_falso() as tk:
        mb = getattr(tk, "messagebox", None)
        W = importlib.import_module("devices.e5cn_win")
        assert W.formato(25.0, False) == ("  25", False) and W.formato(-200, False) == ("-200", False)
        assert W.formato(25.0, True) == (" 250", True) and W.formato(-199.9, True) == ("~999", True) and W.formato(-100.0, True) == ("~000", True) and W.formato(-199.9, False) == ("-199", False) and W.CIFRAS["~"] == "bcg"
        d["int"] = 5; d["sp"] = 40
        assert W.textos(sim, d)[:4] == ("123".rjust(4), "  40", False, False)
        # LED SUB1 encendido cuando la alarma 1 está activa
        class Cv3:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        def alm1():
            cv = Cv3(); W.draw_face(cv, d, sim)
            bx, by = [(x, y) for n, x, y, _, _, _ in W.LEDS if n == "SUB1"][0]
            x, y = W._p(bx, by)
            return [k.get("fill") for nm, a, k in cv.n if nm == "create_rectangle" and abs(a[0] - x) < 1 and abs(a[1] - y) < 1][0] == W.ALM_ON
        d.update(alt1=8, al1=200.0); sim.step(0.1); assert not alm1()
        d["al1"] = 50.0; sim.step(0.1); assert alm1(), "PV 123 >= 50: SUB1 encendido"


def test_e5cn_boton_restablecer_de_fabrica():
    import sys, types, importlib
    with tk_falso(messagebox=True) as tk:
        mb = getattr(tk, "messagebox", None)
        W = importlib.import_module("devices.e5cn_win")
        sim, s0, d, no = _circuito(30)
        sim.toggle(s0["id"]); sim.step(0.1)
        d.update(int=10, slh=100.0, sll=-10.0, hys=3.0, orev=1, cntl=1, alt1=4, rs=1, sp=50.0)
        e5cn.nav(sim, d)["nivel"] = "aj"

        class App:
            dirty = False
            def __init__(s, sim): s.sim = sim
            def redraw(s): pass

        class Win(W.E5CNWindow):
            def __init__(self, app, comp):
                self.app, self.comp, self._pulsada, self._todo, self.pend = app, comp, None, False, []
            def refrescar(self): pass
            def after(self, ms, fn): self.pend.append((ms, fn)); return 1

        w = Win(App(sim), d)
        rx, ry, rl = W.RESET
        ev = types.SimpleNamespace(x=(rx + rl / 2) * W.K, y=(ry + rl / 2) * W.K)
        assert w._en_reset(ev.x, ev.y) and not w._en_reset(5, 5)
        mb.askokcancel = lambda *a, **k: False
        w._press(ev); assert d["int"] == 10 and d["hys"] == 3.0, "cancelar no cambia nada"
        mb.askokcancel = lambda *a, **k: True
        w._press(ev)
        assert w._todo and w.pend and w.pend[-1][0] == 1000, "al restablecer se enciende toda la pantalla 1 s"
        w.pend[-1][1](); assert not w._todo
        for k in ("int", "slh", "sll", "hys", "orev", "cntl", "alt1", "rs", "sp"):
            assert k not in d, k
        assert d["label"] == "-A1" and e5cn.nav(sim, d)["nivel"] == "op" and e5cn.sp_of(d) == 0
        assert (e5cn.tipo_entrada(d), e5cn.num(d, "slh"), e5cn.num(d, "sll")) == (5, 1300.0, -200.0) and w.app.dirty
        class Cv:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        cv = Cv(); W.draw_static(cv); assert any(nm == "create_text" and k.get("text") == "R" for nm, a, k in cv.n), "se dibuja la R"


def test_e5cn_alarmas_tipos_0_a_11():
    f = e5cn.alarma_cond
    # superior (2): PV >= SP+H, con histéresis sigue activa hasta bajar de SP+H-hys
    assert f(2, 36, 35, None) and not f(2, 34.9, 35, None)
    assert f(2, 34.5, 35, None, 1.0, True) and not f(2, 34.0, 35, None, 1.0, True)
    # inferior (3): PV <= SP-L
    assert f(3, 24, None, 25) and not f(3, 25.1, None, 25) and f(3, 25.5, None, 25, 1.0, True) and not f(3, 26.0, None, 25, 1.0, True)
    # 1: fuera de [lo, hi]; 4: dentro (lo < PV < hi)
    assert f(1, 36, 35, 25) and f(1, 24, 35, 25) and not f(1, 30, 35, 25)
    assert f(4, 30, 35, 25) and not f(4, 36, 35, 25) and not f(4, 24, 35, 25)
    assert not any(f(t, 1000, 5, 5) for t in (0, 12, 13)), "0, 12 y 13 no hacen nada"
    sim, s0, d, no = _circuito(30)
    sim.toggle(s0["id"]); sim.step(0.1)
    ana = sim.analogicas
    d.update(int=10, slh=500.0, sll=0.0)
    def estado(pv, n=1):
        ana["-A1"] = pv; sim.step(0.1); return e5cn.alarma(sim, d, n)
    # 2: desviación superior respecto a SP=30 con H=5 (alarma si PV >= 35)
    d.update(alt1=2, al1=5.0, alh1=1.0)
    assert not estado(34.9) and estado(35.0) and estado(34.5) and not estado(33.9)
    # 8: absoluta: PV >= 40
    d.update(alt1=8, al1=40.0)
    assert not estado(39.9) and estado(40.0) and not estado(38.0)
    # 9: absoluta inferior: PV <= 10
    d.update(alt1=9, al1=10.0)
    assert not estado(10.5) and estado(10.0) and estado(10.5) and not estado(11.5)
    # 5: límites superior/inferior con standby: con PV bajo al alimentar NO salta hasta pasar una vez por la zona normal
    d.update(alt1=5, al1h=5.0, al1l=5.0, alh1=0.1)
    ana["-A1"] = 20.0; sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(s0["id"]); sim.step(0.1)       # apaga y alimenta
    assert not estado(20.0), "standby: PV por debajo no activa la alarma"
    assert not estado(30.0) and estado(24.0), "tras estar en la zona normal sí salta"
    # tipo 4/1 sin standby salta enseguida
    d.update(alt1=1)
    assert estado(20.0)
    # alarma 2 independiente y LED
    d.update(alt2=3, al2=5.0)
    assert estado(24.0, 2) and not estado(30.0, 2)
    d["shc"] = 1; assert not estado(24.0, 2), "con calor/frío no hay alarma 2"; d["shc"] = 0
    # la alarma se apaga al quitar la alimentación
    sim.toggle(s0["id"]); sim.step(0.1); assert not e5cn.alarma(sim, d, 1)


def test_e5cn_contactos_sub1_sub2_siguen_a_las_alarmas():
    from model import Project, TYPES
    from sim import Simulator
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(e5cn.TYPE, -40, 300, label="-A1")
    p.add_comp("X_N", -100, 400, rot=2)
    d["int"] = 10; d["slh"] = 500.0; d["sll"] = 0.0
    from model import term_points as _tp
    _t4 = _tp(d)[3]; p.add_comp("TERMOPAR", _t4[0] - 20, _t4[1] + 20, label="-B1")      # sin sensor habría S.Err
    d.update(alt1=8, al1=40.0, alt2=9, al2=10.0)
    # el común 8 recibe fase; las bornas 7 y 6 alimentan una lámpara cada una (a neutro)
    sub = p.add_comp("CONT_SUB", 600, 100, label="-A1")
    assert TYPES["CONT_SUB"]["kind"] == "dualno"
    from model import term_points
    com, izq, der = term_points(sub)
    p.add_comp("X_L", com[0], com[1] - 100)
    p.add_wire(com[0], com[1] - 80, com[0], com[1])
    sim = Simulator(p)
    sim.toggle(s0["id"]); sim.step(0.1)
    sim.analogicas["-A1"] = 25.0; sim.step(0.1)
    assert sim.sub_cerrados(sub) == (False, False)
    sim.analogicas["-A1"] = 45.0; sim.step(0.1)
    assert sim.sub_cerrados(sub) == (True, False), "alarma 1 (PV >= 40): SUB1 = contacto izquierdo, borna 7"
    assert sim.potential(izq, 0) == sim.potential(com, 0) and sim.potential(der, 0) != sim.potential(com, 0), "la fase llega a la 7"
    sim.analogicas["-A1"] = 5.0; sim.step(0.1)
    assert sim.sub_cerrados(sub) == (False, True), "alarma 2 (PV <= 10): SUB2 = contacto derecho, borna 6"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.sub_cerrados(sub) == (False, False), "sin alimentación todo abierto"
    # el símbolo se dibuja en sus dos estados
    from symbols import SYMBOLS
    assert "CONT_SUB" in SYMBOLS


def test_e5cn_boton_ayuda():
    import sys, types, importlib
    with tk_falso(messagebox=True) as tk:
        mb = getattr(tk, "messagebox", None)
        W = importlib.import_module("devices.e5cn_win")
        mensajes = []
        mb.showinfo = lambda titulo, texto, **k: mensajes.append(texto)
        sim, s0, d, no = _circuito(30)

        class App:
            dirty = False
            def __init__(s, sim): s.sim = sim
            def redraw(s): pass

        class Win(W.E5CNWindow):
            def __init__(self, app, comp):
                self.app, self.comp, self._pulsada = app, comp, None
            def refrescar(self): pass

        w = Win(App(sim), d)
        ax, ay, al = W.AYUDA
        w._press(types.SimpleNamespace(x=(ax + al / 2) * W.K, y=(ay + al / 2) * W.K))
        assert len(mensajes) == 1 and "ON/OFF en modo estándar" in mensajes[0] and "Todos los tipos de alarma están implementados" in mensajes[0]
        assert ax + al < W.RESET[0] and ay == W.RESET[1], "a la izquierda del botón R"
        class Cv:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        cv = Cv(); W.draw_static(cv)
        assert any(nm == "create_text" and k.get("text") == "?" for nm, a, k in cv.n)


def test_e5cn_standby_se_rearma_al_reiniciar_la_simulacion():
    from sim import Simulator
    sim, s0, d, no = _circuito(30)
    d.update(int=10, slh=500.0, sll=0.0, alt1=5, al1h=5.0, al1l=5.0)
    p = sim.sheets[0]
    s1 = Simulator(p)
    s1.toggle(s0["id"]); s1.analogicas["-A1"] = 20.0; s1.step(0.1)
    assert not e5cn.alarma(s1, d, 1), "standby: arranca con PV en zona de alarma sin alarma"
    s1.analogicas["-A1"] = 30.0; s1.step(0.1); s1.analogicas["-A1"] = 20.0; s1.step(0.1)
    assert e5cn.alarma(s1, d, 1), "pasó por la zona normal: ya salta"
    s2 = Simulator(p)                                                    # parar y volver a arrancar: dispositivo nuevo
    s2.toggle(s0["id"]); s2.analogicas["-A1"] = 20.0; s2.step(0.1)
    assert not e5cn.alarma(s2, d, 1), "el standby se rearma al reiniciar la simulación"


def test_e5cn_standby_con_lectura_del_sensor_tardia():
    """La lectura Modbus llega después del primer paso (antes vale 25 °C por defecto): no debe anular el standby."""
    sim, s0, d, no = _circuito(30)
    d.update(int=10, slh=500.0, sll=0.0, alt1=5, al1h=5.0, al1l=5.0, alt2=5, al2h=10.0, al2l=10.0)
    s = Simulator(sim.sheets[0]); s.toggle(s0["id"]); s.step(0.1)                    # PV por defecto: 25 °C (zona normal)
    s.set_analogica("-A1", 10.0); s.step(0.1)
    assert not e5cn.alarma(s, d, 1) and not e5cn.alarma(s, d, 2), "arranca midiendo 10 °C: standby, sin alarmas"
    s.set_analogica("-A1", 30.0); s.step(0.1)
    s.set_analogica("-A1", 10.0); s.step(0.1)
    assert e5cn.alarma(s, d, 1) and e5cn.alarma(s, d, 2), "tras pasar por la zona normal, saltan las dos"


def test_e5cn_cambiar_el_sv_no_reinicia_el_standby():
    sim, s0, d, no = _circuito(30)
    d.update(int=10, slh=500.0, sll=0.0, alt1=10, al1=60.0, alt2=5, al2h=5.0, al2l=5.0)
    s = Simulator(sim.sheets[0]); s.toggle(s0["id"]); s.set_analogica("-A1", 20.0); s.step(0.1)
    s.set_analogica("-A1", 70.0); s.step(0.1)
    assert e5cn.alarma(s, d, 1), "tipo 10: PV 70 >= 60 tras haber estado por debajo"
    for sp in (40.0, 50.0, 20.0):
        d["sp"] = sp; s.step(0.1)
        assert e5cn.alarma(s, d, 1), "cambiar el SV no apaga ni rearma la alarma"
    d["sp"] = 70.0; s.set_analogica("-A1", 70.0); s.step(0.1); assert e5cn.alarma(s, d, 2) is False
    s.set_analogica("-A1", 100.0); s.step(0.1)
    assert e5cn.alarma(s, d, 2), "tipo 5 ya desarmada: sigue la condición"
    d["sp"] = 95.0; s.step(0.1); d["sp"] = 100.0; s.step(0.1)
    assert e5cn.alarma(s, d, 1)


def test_e5cn_pv_manual_sin_servidor_y_lienzo_sin_movimientos():
    sim, s0, d, no = _circuito(30)
    d["int"] = 10; d["slh"], d["sll"] = 500.0, -199.9
    sim.toggle(s0["id"]); sim.step(0.1)
    assert e5cn.pv_of(sim, d) == 25.0
    d["pvm"] = 41.0
    assert e5cn.pv_of(sim, d) == 41.0, "sin servidor Modbus manda el PV fijado a mano"
    sim.set_analogica("-A1", 12.0)
    assert e5cn.pv_of(sim, d) == 12.0, "si llega el valor del servidor, manda éste"
    sim.set_analogica("-A1", None)
    assert e5cn.pv_of(sim, d) == 41.0
    # ventana: _aplica_pv
    import sys, types, importlib
    with tk_falso() as tk:
        mb = getattr(tk, "messagebox", None)
        W = importlib.import_module("devices.e5cn_win")
        class App:
            dirty = False
        a = App(); a.sim = sim
        class Win(W.E5CNWindow):
            def __init__(self, app, comp): self.app, self.comp = app, comp
        w = Win(a, d)
        assert w._aplica_pv("63,5") and d["pvm"] == 63.5 and a.dirty and e5cn.pv_of(sim, d) == 63.5
        assert w._aplica_pv("9999") and d["pvm"] == e5cn.SP_MAX and w._aplica_pv("-") is False and d["pvm"] == e5cn.SP_MAX
        assert w._texto_pv() == "2300"
    # lienzo: la designación y el SV no se mueven al empezar la simulación; el PV aparece debajo
    from symbols import draw_component
    def textos(live):
        class Cv:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        cv = Cv()
        draw_component(cv, d, w2s=lambda x, y: (x, y), scale=1.0, base="black", sel_color="blue", sim=live,
                       pot_color=lambda v: "black")
        return {k["text"].split(" ")[0]: a[1] for nm, a, k in cv.n if nm == "create_text" and k.get("text", "").startswith(("-A1", "SV", "PV"))}
    antes, durante = textos(None), textos(sim)
    assert antes["-A1"] == durante["-A1"] and antes["SV"] == durante["SV"], "designación y SV no se mueven"
    assert "PV" not in antes and durante["PV"] > durante["SV"], "al simular aparece el PV debajo"


def test_e5cn_sensor_conectado_segun_in_t():
    from model import term_points
    from dispositivos import REGISTRO
    # 1) termopar cableado a las bornas 4 (-) y 5 (+)
    sim, s0, d, no = _circuito(30, sensor=False)
    p = sim.sheets[0]
    t3, t4, t5 = term_points(d)[2:5]
    tc = p.add_comp("TERMOPAR", t4[0] - 20, t4[1] + 20, label="-B1")
    assert term_points(tc) == [t4, t5], "«-» arriba en la borna 4 y «+» abajo en la 5"
    s = Simulator(p); s.toggle(s0["id"]); s.step(0.1)
    assert e5cn.sensor_conectado(s, d) == "tc" and not e5cn.error_sensor(s, d) and e5cn.salida_1(s, d), "K con termopar: bien"
    d["int"] = 0
    s.step(0.1)
    assert e5cn.error_sensor(s, d) and not e5cn.salida_1(s, d), "Pt100 elegido con un termopar: S.Err y sin salida"
    d["alt1"], d["al1"] = 8, 0.0; s.step(0.1)
    assert not e5cn.alarma(s, d, 1), "con error de entrada no hay alarmas"
    for t in (19, 23):
        d["int"] = t; s.step(0.1); assert e5cn.error_sensor(s, d), t
    d["int"] = 16; s.step(0.1); assert not e5cn.error_sensor(s, d) and e5cn.salida_1(s, d)
    # 2) PT100 entre la 3 (A) y la 4 (B)
    sim, s0, d, no = _circuito(30, sensor=False)
    p = sim.sheets[0]
    t3, t4, t5 = term_points(d)[2:5]
    pt = p.add_comp("PT100", t4[0] + 60, t4[1] + 20, label="-B1")
    assert term_points(pt) == [(t4[0] + 60, t3[1]), (t4[0] + 60, t4[1] + 80)]
    p.add_wire(t3[0], t3[1], t4[0] + 60, t3[1])
    p.add_wire(t4[0], t4[1], t4[0] + 30, t4[1]); p.add_wire(t4[0] + 30, t4[1], t4[0] + 30, t4[1] + 80)
    p.add_wire(t4[0] + 30, t4[1] + 80, t4[0] + 60, t4[1] + 80)
    s = Simulator(p); s.toggle(s0["id"]); s.step(0.1)
    assert e5cn.sensor_conectado(s, d) == "mal", "PT100 sin unir las bornas 4 y 5: mal cableada"
    d["int"] = 0; s.step(0.1); assert e5cn.error_sensor(s, d) and not e5cn.salida_1(s, d)
    p.add_wire(t4[0], t4[1], t5[0], t5[1])                              # puente entre la 4 y la 5
    s = Simulator(p); s.toggle(s0["id"]); s.step(0.1)
    assert e5cn.sensor_conectado(s, d) == "pt"
    d["int"] = 0; s.step(0.1); assert not e5cn.error_sensor(s, d) and e5cn.salida_1(s, d)
    d["int"] = 5; s.step(0.1); assert e5cn.error_sensor(s, d) and not e5cn.salida_1(s, d), "K elegido con una Pt100: S.Err"
    # 2b) pantalla: «S.Err»
    import sys, types, importlib
    with tk_falso() as tk:
        mb = getattr(tk, "messagebox", None)
        W = importlib.import_module("devices.e5cn_win")
        assert W.textos(s, d)[0] == "serr" and W.textos(s, d)[2] == 0 and all(ch in W.CIFRAS for ch in "serr")
        assert REGISTRO[e5cn.TYPE].texto(d, s).endswith("PV S.Err")


    # 3) termopar con la polaridad invertida o un sensor en bornas equivocadas = «mal»
    s.sensors = [(tc if False else s.sensors[0][0], [s.dev_nets[d["id"]][4], s.dev_nets[d["id"]][3]])]
    assert e5cn.sensor_conectado(s, d) == "mal"
    # 4) sin ningún sensor cableado hay error de entrada: S.Err y sin salida ni alarmas
    sim, s0, d, no = _circuito(30, sensor=False); sim.toggle(s0["id"]); sim.step(0.1)
    assert e5cn.sensor_conectado(sim, d) is None and e5cn.error_sensor(sim, d) and not e5cn.salida_1(sim, d)


def test_e5cn_alh_no_se_aplica_a_alarmas_de_dos_niveles_pero_sigue_visible():
    sim, s0, d, no = _circuito(30)
    d.update(int=10, slh=400.0, sll=0.0, alh1=5.0, alh2=5.0)
    sim.toggle(s0["id"]); sim.step(0.1)
    for t in (1, 4):                                   # sin standby; la histéresis de 5 °C no mantiene la alarma
        d.update(alt1=t, al1h=5.0, al1l=5.0)
        for pv, esperado in ((20.0, t == 1), (30.0, t == 4), (36.0, t == 1), (34.0, t == 4), (36.0, t == 1)):
            sim.set_analogica("-A1", pv); sim.step(0.1)
            assert e5cn.alarma(sim, d, 1) is esperado, (t, pv)
    d.update(alt1=2, al1=5.0)                          # un solo límite: la histéresis sí actúa
    sim.set_analogica("-A1", 36.0); sim.step(0.1); sim.set_analogica("-A1", 33.0); sim.step(0.1)
    assert e5cn.alarma(sim, d, 1), "tipo 2: sigue activa hasta bajar de SV+5-ALH"
    for t in range(14):                                # ALH1 y ALH2 siguen en el nivel inicial con cualquier tipo de alarma
        d.update(alt1=t, alt2=t)
        assert "alh1" in e5cn.lista("ini", d) and "alh2" in e5cn.lista("ini", d), t


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
