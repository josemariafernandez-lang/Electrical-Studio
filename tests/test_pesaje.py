"""Pruebas del controlador de pesaje para células de carga (sin interfaz). Ejecutar: python tests/test_pesaje.py
(test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso
from catalogo import TYPES, SUBCATEGORIES, subcategory_of, term_names
from dispositivos import REGISTRO, datos_acompanantes
from model import Project, term_points
from sim import Simulator
from _circuitos import con_celula
from devices import pesaje as P


def _circuito(peso=0.0, di=False, natural=False, celula=True):
    """Fase -> -S0 -> bornas 20-19 del controlador (19 a neutro), con los contactos de sus tres salidas: OUT1 y OUT2 (CONT_CO) y OUT3 (CONT_NO)."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    d = p.add_comp(P.TYPE, -40, 300, label="-A1")                    # 20 en (-100,220), 19 en (-100,400)
    p.add_comp("X_N", -100, 420, rot=2)
    c1 = p.add_comp("CONT_CO", 600, 100, label="-A1"); c1["tn"] = ["17", "18", "16"]
    c2 = p.add_comp("CONT_CO", 700, 100, label="-A1"); c2["tn"] = ["14", "15", "13"]
    c3 = p.add_comp("CONT_NO", 800, 100, label="-A1"); c3["tn"] = ["11", "12"]
    if celula:
        con_celula(p, d)
    d["pesom"] = peso
    if not natural:
        d["cel0"], d["celk"] = 0.0, 1.0                              # célula ideal: el valor es directamente el peso en gramos
    d["w_un"] = 1                                                     # gramos, para que las cuentas sean los gramos
    d.update(w_m1=1, w_m2=2, w_m3=0)                                   # OUT1 en modo alto y OUT2 en modo bajo (de fábrica los tres están desactivados)
    if not natural:
        d["w_bi"] = 0                                                 # sin decimales (de fábrica hay uno)
    if di:                                                            # bornas 3 y 4 unidas
        t3, t4 = term_points(d)[2], term_points(d)[3]
        p.add_wire(t3[0], t3[1], t4[0], t4[1])
    return Simulator(p), s0, d, (c1, c2, c3)


def _con_voltimetro(peso, **par):
    """Circuito del controlador con un voltímetro entre las bornas 10 y 9 y los parámetros dados (con prefijo w_)."""
    sim, s0, d, cs = _circuito(peso=peso)
    p = sim.project
    t10, t9 = term_points(d)[8], term_points(d)[9]
    v = p.add_comp("VOLT", t10[0] + 40, t10[1] + 140, label="-PV1")      # + en (t10.x+40, t10.y+100), - en (.., t10.y+180)
    p.add_wire(t10[0], t10[1], t10[0] + 40, t10[1] + 100)
    p.add_wire(t9[0], t9[1], t10[0] + 40, t10[1] + 180)
    d.update(par)
    sim = Simulator(p)
    sim.toggle(s0["id"]); sim.step(0.1)
    return sim, d, v


def test_pesaje_salida_analogica_de_tension():
    sim, d, v = _con_voltimetro(2500, w_aos=1, w_aot=1)                 # 601.AS = 1 (tensión), 600.At = GroSS; 0 a 5000 -> 0 a 10 V
    assert abs(sim.tension_medida(v) - 5.0) < 1e-9, "2500 de 0..5000 da la mitad: 5 V"
    t10 = term_points(d)[8]
    assert sim.potential(t10) == "AN" and sim.potential(term_points(d)[9]) == "AN", "las señales analógicas se iluminan en morado"
    from consts import COL_PHASE
    assert COL_PHASE["AN"] == "#8e24aa"
    d["pesom"] = 9000; sim.step(0.1)
    assert abs(sim.tension_medida(v) - 10.0) < 1e-9, "por encima del máximo se satura a 10 V"
    d["pesom"] = -100; sim.step(0.1)
    assert sim.tension_medida(v) == 0.0, "por debajo del mínimo, 0 V"
    d["w_aax"], d["w_aai"], d["pesom"] = 1000, 200, 600; sim.step(0.1)
    assert abs(sim.tension_medida(v) - 5.0) < 1e-9, "602.Ax y 603.Ai fijan el peso de 10 V y el de 0 V"
    d["w_avh"], d["w_avl"] = 8.0, 2.0; sim.step(0.1)
    assert abs(sim.tension_medida(v) - 5.0) < 1e-9, "607.VL y 608.Vh fijan los extremos de tensión: 2 a 8 V, la mitad es 5 V"


def _con_logo(ai, entrada_mas="I7", entrada_menos="N", cpu="LOGO8"):
    """Controlador de pesaje (601.AS = 1, GroSS, 0..5000 -> 0..10 V, 2500 g) alimentado junto a una CPU LOGO! con `ai` entradas
    analógicas: A0+ a la entrada `entrada_mas` y A0- a la borna `entrada_menos`."""
    p = Project()
    p.add_comp("X_L", -900, 0); p.add_comp("X_N", -900, 200, rot=2)
    d = p.add_comp(P.TYPE, -300, 300, label="-A1")
    d["pesom"], d["cel0"], d["celk"], d["w_un"], d["w_bi"], d["w_aos"], d["w_aot"] = 2500.0, 0.0, 1.0, 1, 0, 1, 1
    con_celula(p, d)
    logo = p.add_comp(cpu, 800, 500, label="-PLC1")
    if ai:
        logo["ai"] = ai
    tl, tn = term_points(logo)[0], term_points(logo)[1]
    nombres = term_names(logo)
    punto = lambda n: term_points(logo)[nombres.index(n)]
    for a, b in (((-900, 20), tl), ((-900, 180), tn), ((-900, 20), term_points(d)[0]), ((-900, 180), term_points(d)[1]),
                 (term_points(d)[8], punto(entrada_mas)), (term_points(d)[9], tn if entrada_menos == "N" else punto(entrada_menos))):
        p.add_wire(*a, *b)
    return Simulator(p), logo


def test_logo_entradas_analogicas():
    sim, logo = _con_logo(2)
    sim.step(0.1)
    assert sim.last.ai[logo["id"]] == [5.0, 0.0], "AI1 (I7) lee 5 V de A0+ y AI2 (I8) no tiene señal: 0"
    sim, logo = _con_logo(2, "I8")
    sim.step(0.1)
    assert sim.last.ai[logo["id"]] == [0.0, 5.0], "AI2 es I8"
    sim, logo = _con_logo(4, "I2")
    sim.step(0.1)
    assert sim.last.ai[logo["id"]] == [0.0, 0.0, 0.0, 5.0], "con 4 entradas, AI4 es I2"
    sim, logo = _con_logo(2, "I1")
    sim.step(0.1)
    assert sim.last.ai[logo["id"]] == [0.0, 0.0], "con 2 entradas, I1 no es analógica"
    sim, logo = _con_logo(0)
    sim.step(0.1)
    assert logo["id"] not in sim.last.ai, "0 entradas analógicas: no lee ninguna"
    sim, logo = _con_logo(2, cpu="LOGO24")
    sim.step(0.1)
    assert sim.last.ai[logo["id"]] == [5.0, 0.0], "también en la CPU de 12/24 V (A0- a M)"


def test_logo_entradas_analogicas_exigen_a0_menos_en_n():
    sim, logo = _con_logo(2, entrada_menos="I3")                        # A0- no va a N: no hay lectura
    sim.step(0.1)
    assert sim.last.ai[logo["id"]] == [0.0, 0.0]


def test_pesaje_salida_analogica_apagada():
    for par in (dict(), dict(w_aos=1, w_aot=0), dict(w_aot=1)):         # de fábrica: corriente y sin dato
        sim, d, v = _con_voltimetro(2500, **par)
        assert sim.tension_medida(v) == 0.0 and sim.potential(term_points(d)[8]) is None, par
    sim, d, v = _con_voltimetro(2500, w_aos=1, w_aot=2)                 # NEt: el neto es el bruto sin tara
    assert abs(sim.tension_medida(v) - 5.0) < 1e-9
    sim, s0, d, _ = _circuito(peso=2500)
    assert sim.potential(term_points(d)[8]) is None, "sin alimentar no hay señal"


def _arranca(**kw):
    sim, s0, d, cs = _circuito(**kw)
    sim.toggle(s0["id"]); sim.step(0.1)
    return sim, s0, d, cs


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def test_pesaje_alta_en_catalogo_y_acompanantes():
    assert P.TYPE in TYPES and REGISTRO[P.TYPE] and len(TYPES[P.TYPE]["terms"]) == 10
    assert term_names(dict(type=P.TYPE)) == ["20", "19", "4", "3", "8", "7", "6", "5", "10", "9"]
    assert subcategory_of(P.TYPE) == 1 and P.TYPE in [k for n, _, ks in SUBCATEGORIES[11] if n == "Controladores" for k in ks]
    sim, s0, d, cs = _circuito()
    ac = datos_acompanantes(d)
    assert [(a["type"], a["tn"]) for a in ac] == [("CONT_CO", ["17", "18", "16"]), ("CONT_CO", ["14", "15", "13"]), ("CONT_NO", ["11", "12"])]


def test_pesaje_formato_unidades_y_decimales():
    assert P.formato(1500, 0) == ("1500".rjust(5), None) and P.formato(0, 0) == ("    0", None)
    assert P.formato(1.5, 3) == (" 1500", 1) and P.formato(0.5, 3) == (" 0500", 1) and P.formato(-12.5, 1) == ("-125".rjust(5), 3)
    assert P.cuentas(dict(w_un=2, w_bi=3), 12.345) == 12345 and P.cuentas(dict(w_un=3, w_bi=0), 12345) == 12345, "la unidad es solo un rótulo"
    assert P.cuentas(dict(w_un=1, w_dv=5, w_bi=0), 1003) == 1005
    assert P.valor({}, "un") == 2 and P.valor({}, "m1") == 0 and P.valor({}, "m2") == 0 and P.valor({}, "m3") == 0
    assert P.unidad({}) == "kg" and P.unidad(dict(w_un=1)) == "g"


def test_pesaje_condicion_de_los_reles():
    f = P.condicion
    assert not f(0, 5000, 10, 0, 0, False)
    assert f(1, 100, 100, 0, 0, False) and not f(1, 99, 100, 0, 0, False)
    assert f(1, 95, 100, 0, 0.1, True) and not f(1, 95, 100, 0, 0.1, False), "diferencia de retorno 10 %: mantiene hasta 90"
    assert f(2, 10, 100, 10, 0, False) and not f(2, 11, 100, 10, 0, False) and f(2, 11, 100, 10, 0.2, True), "bajo: usa el límite inferior"
    assert f(3, 50, 100, 10, 0, False) and not f(3, 9, 100, 10, 0, False) and not f(3, 101, 100, 10, 0, False)
    assert f(4, 101, 100, 10, 0, False) and f(4, 9, 100, 10, 0, False) and not f(4, 50, 100, 10, 0, False)


def test_pesaje_reles_y_contactos_siguen_al_peso():
    sim, s0, d, (c1, c2, c3) = _circuito(peso=500)
    assert not sim.is_closed(c1), "sin alimentar"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert P.rele(sim, d, 2) and not P.rele(sim, d, 1) and not P.rele(sim, d, 3), "500 g <= 1000: OUT2 (bajo)"
    assert sim.is_closed(c2) and not sim.is_closed(c1) and not sim.is_closed(c3)
    d["pesom"] = 9500; sim.step(0.1)
    assert P.rele(sim, d, 1) and not P.rele(sim, d, 2) and sim.is_closed(c1)
    d["w_m3"] = 3; d["w_h3"] = 10000; d["w_l3"] = 9000; sim.step(0.1)          # OUT3 dentro de rango, con el contacto 11-12
    assert P.rele(sim, d, 3) and sim.is_closed(c3)
    assert [i[1] for i in REGISTRO[P.TYPE].indicadores(sim, d)] == [True, False, True]
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not any(P.rele(sim, d, n) for n in (1, 2, 3)) and not sim.is_closed(c1)


def test_pesaje_retardo_y_diferencia_de_retorno():
    sim, s0, d, cs = _arranca(peso=0)
    d.update(w_m1=1, w_h1=1000, w_t1=2, w_r1=0.1, w_m2=0)
    d["pesom"] = 1200; sim.step(0.1)
    assert P.rele(sim, d, 1) and not P.en_espera(sim, d, 1), "la activación es instantánea"
    d["pesom"] = 950; _avanza(sim, 3); assert P.rele(sim, d, 1), "950 > 1000 - 10 %: mantiene"
    d["pesom"] = 890; _avanza(sim, 1.5); assert P.rele(sim, d, 1) and P.en_espera(sim, d, 1), "retardo de 2 s al desactivar"
    _avanza(sim, 1); assert not P.rele(sim, d, 1)
    d["pesom"] = 1200; sim.step(0.1); d["pesom"] = 890; _avanza(sim, 1); d["pesom"] = 1200; _avanza(sim, 2)
    assert P.rele(sim, d, 1), "si la condición vuelve antes de acabar el retardo, no se desactiva"


def test_pesaje_cero_tara_neto_y_bruto():
    sim, s0, d, cs = _arranca(peso=2000)
    d.update(w_m1=0, w_m2=0); sim.step(0.1)                           # sin relés activados que impidan pelar
    assert P.visible(sim, d, "net") == 2000 and P.visible(sim, d, "gross") == 2000
    d["w_zr"] = 500                                                   # 405.Zr se edita pero no limita el cero
    P.accion(sim, d, "sz"); assert P.visible(sim, d, "gross") == 0 and "zero_g" not in d, "SZEro no se guarda"
    d["pesom"] = 3500; assert P.visible(sim, d, "gross") == 1500
    assert P.accion(sim, d, "tp") is True and P.visible(sim, d, "net") == 0 and P.visible(sim, d, "gross") == 1500
    d["pesom"] = 4000; assert P.visible(sim, d, "net") == 500 and P.visible(sim, d, "gross") == 2000
    d["pesom"] = 1000; assert not P.accion(sim, d, "tp") and P.visible(sim, d, "net") == -2500, "gross negativo: no pela"
    d["pesom"] = 4000
    assert P.accion(sim, d, "sp") and d["tare_g"] == 2000.0 and P.accion(sim, d, "cz") and d["zero_g"] == 4000.0
    sim.toggle(s0["id"]); sim.step(0.1)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert P.visible(sim, d, "gross") == 0 and P.visible(sim, d, "net") == -2000, "cero y tara guardados vuelven al alimentar"
    assert P.accion(sim, d, "cp") and d["tare_g"] == 0.0 and P.visible(sim, d, "net") == 0
    d["pesom"] = 6000
    d.update(w_m1=1, w_h1=1500, w_v1=1); sim.step(0.1)
    assert P.rele(sim, d, 1), "los relés de peso neto usan el neto: 2000"
    d["w_v1"] = 0; d["pesom"] = 5000; sim.step(0.1)
    assert not P.rele(sim, d, 1), "bruto 1000 < 1500"


def test_pesaje_no_pela_con_un_rele_activado():
    sim, s0, d, cs = _arranca(peso=9500)
    assert P.rele(sim, d, 1) and P.accion(sim, d, "tp") is False and P.visible(sim, d, "net") == 9500


def test_pesaje_entrada_di_ejecuta_la_accion_elegida():
    sim, s0, d, cs = _circuito(peso=700, di=True)
    sim.toggle(s0["id"]); sim.step(0.1); sim.step(0.1)
    assert P.visible(sim, d, "gross") == 0, "109.di = SZEro: al estar 3 y 4 unidas pone a cero"
    sim, s0, d, cs = _circuito(peso=700, di=True)
    d["w_di"] = 1
    d["w_m1"] = d["w_m2"] = 0
    sim.toggle(s0["id"]); sim.step(0.1); sim.step(0.1)
    assert P.visible(sim, d, "gross") == 700 and P.visible(sim, d, "net") == 0, "tPEEL"
    sim, s0, d, cs = _circuito(peso=700)
    sim.toggle(s0["id"]); sim.step(0.1); sim.step(0.1)
    assert P.visible(sim, d, "gross") == 700, "sin unir 3 y 4 no hace nada"


def test_pesaje_cero_al_encender_y_cero_automatico_solo_se_editan():
    sim, s0, d, cs = _circuito(peso=30)
    d.update(w_pz=1, w_pt=2, w_pr=50, w_az=1, w_at=0.5, w_ar=5.0, w_cv=3, w_dz=100, w_zr=10)   # se editan pero no intervienen
    sim.toggle(s0["id"]); sim.step(0.1); _avanza(sim, 3.0)
    assert P.visible(sim, d, "gross") == 30 and P.visible(sim, d, "net") == 30 and P.alarma(sim, d) is None
    P.est(sim, d)["tare"] = 0.0; d["pesom"] = 700
    assert P.accion(sim, d, "sz") is True and P.visible(sim, d, "gross") == 0, "405.Zr no limita el cero manual"
    assert P.texto_opcion("pz", 0) == "CLoSE" and P.texto_opcion("pz", 1) == " oPEN"


def test_pesaje_alarma_ol():
    sim, s0, d, cs = _arranca(peso=100)
    d["w_ro"] = 100; d["w_ds"] = 0
    assert P.alarma(sim, d) is None and P.pantalla(sim, d)[1] != " ALoL", "100 no supera 100"
    d["pesom"] = 101
    assert P.alarma(sim, d) == "oL" and (P.pantalla(sim, d)[1], P.pantalla(sim, d)[3]) == (" ALoL", 2), "AL.oL"
    assert P.pantalla(sim, d)[0] == "  101", "el peso sigue arriba"
    d["pesom"] = 50; assert P.alarma(sim, d) is None and P.pantalla(sim, d)[1] == "   50", "baja de ro: desaparece"


def test_pesaje_saturacion_de_la_pantalla():
    sim, s0, d, cs = _arranca(peso=4)
    d["w_dz"] = 5; assert P.visible(sim, d, "net") == 4, "401.dZ no interviene"
    d["pesom"] = 20; assert P.visible(sim, d, "net") == 20
    d["pesom"] = 250000; assert P.visible(sim, d, "net") == 99999
    d["pesom"] = -50000; assert P.visible(sim, d, "net") == -9999


def _t(sim, d, *teclas):
    for k in teclas:
        P.tecla(sim, d, k)


def test_pesaje_menus_y_edicion():
    sim, s0, d, cs = _arranca(peso=1234)
    _avanza(sim, 0.7)                                                          # el pico necesita 112.MN (0,5 s) por encima del umbral
    assert P.pantalla(sim, d)[1] == "    G", "de fábrica la segunda pantalla muestra la unidad (104.ds = uNit)"
    for esperado in (" 1234", " 9000", " 1234", "    G"):                      # ENT: peso total, límite superior de OUT1, pico (la primera medida) y unidad
        P.tecla(sim, d, "ent"); assert P.pantalla(sim, d)[1] == esperado, esperado
    _t(sim, d, "ent", "ent", "ent")
    assert P.pantalla(sim, d)[1] == " 1234"
    up, lo, du, dl, _ = P.pantalla(sim, d); assert up == " 1234" and du is None
    _t(sim, d, "fn")
    up, lo, du, dl, _ = P.pantalla(sim, d)
    assert lo == "C1SyS" and dl == 1 and up == " 1234", "Fn: el menú sale en la pantalla de abajo y arriba sigue el peso"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "C2CAL", "▲ pasa al menú siguiente"
    _t(sim, d, "der", "der"); assert P.pantalla(sim, d)[1] == "C9iNF", "> pasa al anterior (desde C1, el C9)"
    _t(sim, d, "arr", "arr", "arr", "arr"); assert P.pantalla(sim, d)[1] == "C4AdV"
    _t(sim, d, "arr", "arr", "arr"); assert P.pantalla(sim, d)[1] == "C7LoG", "el menú C7 es C7.LoG"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "C8FAC"
    _t(sim, d, "ent"); assert P.modo(sim, d) == "menu", "el menú de fábrica, sin parámetros, no se abre"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "C9iNF"
    _t(sim, d, "ent")
    up, lo, du, dl, _ = P.pantalla(sim, d)
    assert (up, lo) == (" 1234", "900VE") and P.modo(sim, d) == "sub", "en la lista de parámetros arriba sigue el peso"
    _t(sim, d, "ent"); assert P.pantalla(sim, d)[:4] == (" 3001", "900VE", 1, 2), "ENT muestra la versión"
    _t(sim, d, "ent"); assert P.modo(sim, d) == "sub"
    _t(sim, d, "arr", "ent"); assert P.pantalla(sim, d)[:2] == (str(10000 + d["id"]), "901id"), "código del aparato"
    _t(sim, d, "fn"); assert P.modo(sim, d) == "sub"
    _t(sim, d, "fn", "arr")                                                    # C1.SyS
    _t(sim, d, "ent")
    assert P.pantalla(sim, d)[:2] == (" 1234", "100SP"), "lo primero de C1 es 100.SP y el peso no cambia"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[:2] == (" 1234", "101GA")
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[:2] == (" 1234", "102ME")
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "103AU"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "104ds"
    _t(sim, d, "ent")
    up, lo, du, dl, _ = P.pantalla(sim, d)
    assert (up, lo, dl) == (" uNit", "104ds", 2), "al modificar, arriba sale el valor"
    assert P.pantalla(sim, d, False)[1] == "     " and P.pantalla(sim, d, False)[3] is None, "abajo el nombre parpadea"
    _t(sim, d, "fn"); assert P.modo(sim, d) == "sub" and d["w_ds"] == 2 and P.pantalla(sim, d)[0] == " 1234", "Fn acepta y vuelve al peso"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "105uN"
    _t(sim, d, "ent"); assert P.pantalla(sim, d)[0] == "    G"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[0] == "   KG"
    assert P.tecla(sim, d, "fn") is True and d["w_un"] == 2, "Fn acepta el valor"
    _t(sim, d, "arr", "ent")                                                   # 106.bi: punto decimal
    d["pesom"] = 1.234
    for _ in range(3): P.tecla(sim, d, "arr")
    _t(sim, d, "ent"); assert d["w_bi"] == 3 and P.visible(sim, d, "net") == 1234 and P.modo(sim, d) == "sub"
    for esperado in ("107dV", "108dM", "109ro", "110di", "111M2", "112MN", "113br", "114uP", "115bp", "117FA", "100SP"):
        _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == esperado, esperado
    _t(sim, d, "fn", "fn")
    assert P.pantalla(sim, d)[0] == " 1234" and P.pantalla(sim, d)[2] == 1, "1,234 kg con 3 decimales"
    assert P.texto_neto(sim, d) == "1.234" and REGISTRO[P.TYPE].texto(d, sim) == "1.234 kg"


def test_pesaje_sufijos_y_edicion_de_dos_cifras():
    sim, s0, d, cs = _arranca(peso=1234)
    assert [o[1] for o in P.PARAMS["sp"][1]] == ["  10h", "  40h", " 640h", "1280h"]
    assert [o[1] for o in P.PARAMS["ga"][1]] == ["   1b", "   2b", "  64b", " 128b"]
    _t(sim, d, "fn", "ent", "ent")                                             # 100.SP

    assert P.pantalla(sim, d)[0] == "  40h"
    assert P.pantalla(sim, d, True)[1] == "100SP" and P.pantalla(sim, d, False)[1] == "     ", "el inferior parpadea"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[0] == " 640h"
    _t(sim, d, "ent", "arr", "ent")                                            # 101.GA
    assert P.pantalla(sim, d)[:2] == (" 128b", "101GA")
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[0] == "   1b"
    _t(sim, d, "fn")
    _t(sim, d, "arr", "arr")                                                   # 103.AU
    _t(sim, d, "ent")
    assert P.pantalla(sim, d)[1] == "103AU"
    up = P.pantalla(sim, d, True)[0]
    assert up == "   03" and P.pantalla(sim, d, False)[4] == 4, "parpadea la cifra de la derecha"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[0] == "   04"
    _t(sim, d, "der"); assert P.pantalla(sim, d, False)[4] == 3, "ahora la de la izquierda"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[0] == "   14"
    _t(sim, d, "der"); assert P.pantalla(sim, d, False)[4] == 4
    _t(sim, d, "fn"); assert d["w_av"] == 14 and P.modo(sim, d) == "sub"
    _t(sim, d, "ent", "der", "arr", "arr", "arr", "arr", "arr", "ent"); assert d["w_av"] == 50, "se limita a 50"


def test_pesaje_unidades_y_punto_decimal():
    sim, s0, d, cs = _arranca(peso=1234)
    _t(sim, d, "fn", "ent", "arr", "arr", "arr", "arr", "arr", "ent")           # 105.uM
    assert P.pantalla(sim, d)[:2] == ("    G", "105uN")
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[0] == "   KG"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[0] == "    t"
    _t(sim, d, "der"); assert P.pantalla(sim, d)[0] == "   KG", "> retrocede"
    _t(sim, d, "der"); assert P.pantalla(sim, d)[0] == "    G"
    _t(sim, d, "fn"); assert d["w_un"] == 1
    _t(sim, d, "arr", "ent")                                                   # 106.bi
    assert P.pantalla(sim, d)[:3] == ("88888", "106bi", None), "todo encendido y sin punto"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[2] == 3, "▲ mueve el punto a la izquierda"
    _t(sim, d, "arr", "arr", "arr"); assert P.pantalla(sim, d)[2] == 0, "tope a la izquierda"
    _t(sim, d, "der"); assert P.pantalla(sim, d)[2] == 1
    _t(sim, d, "der", "der", "der", "der"); assert P.pantalla(sim, d)[2] is None
    _t(sim, d, "arr", "arr", "ent"); assert d["w_bi"] == 2
    assert P.MENUS[0][1][-2:] == [("bp", "115bp"), ("fa", "117FA")]


def test_pesaje_lectura_de_fabrica_independiente_de_los_gramos():
    sim, s0, d, cs = _arranca(peso=0, natural=True)
    sim.step(0.1)
    assert P.pantalla(sim, d)[:3] == (" 1450", "    G", 3), "de fábrica 0 g se ve como 145"
    d["pesom"] = 100; assert P.pantalla(sim, d)[0] == "14800"[-5:]
    assert P.texto_bruto(sim, d) == "1480.0"
    d["pesom"] = 0
    assert P.accion(sim, d, "sz") is True and P.texto_neto(sim, d) == "0.0", "el cero resta 145"
    d["pesom"] = 100; assert P.texto_neto(sim, d) == "1335.0", "100 g sin calibrar"
    assert P.calibra(sim, d, 1000) is True                                     # 202.WE = 100,0 con la pesa de 100 g
    assert P.texto_neto(sim, d) == "100.0" and P.texto_bruto(sim, d) == "100.0"
    d["pesom"] = 0; assert P.texto_neto(sim, d) == "0.0"
    d["pesom"] = 50; assert P.texto_neto(sim, d) == "50.0"


def test_pesaje_200ze_ent_y_flecha_arriba_ponen_el_cero():
    sim, s0, d, cs = _arranca(peso=0, natural=True)
    _t(sim, d, "der")                                                          # C2 -> 200.ZE
    assert P.pantalla(sim, d)[1] == "200ZE"
    assert P.modo(sim, d) == "sub"
    assert P.tecla(sim, d, "ent") is False and P.modo(sim, d) == "edit", "ENT: empieza a parpadear, aún sin cero"
    assert d.get("zero_g") is None and P.texto_neto(sim, d) != "0.0"
    assert P.tecla(sim, d, "ent") is False and P.modo(sim, d) == "edit", "ENT no hace nada más"
    assert P.tecla(sim, d, "arr") is True and P.modo(sim, d) == "sub", "▲: el valor en pantalla es el cero"
    assert d["zero_g"] > 0 and P.texto_neto(sim, d) == "0.0"
    d["pesom"] = 100; assert P.texto_neto(sim, d) == "1335.0"
    d["w_zr"] = 100                                                            # 405.Zr no limita el cero
    _t(sim, d, "ent", "arr"); assert P.modo(sim, d) == "sub" and P.texto_neto(sim, d) == "0.0"
    _t(sim, d, "ent", "fn"); assert P.modo(sim, d) == "sub" and P.est(sim, d).get("aviso") is None


def test_pesaje_solo_200ze_y_202we_actuan_en_c2_y_c5_a_c9_no_actuan():
    sim, s0, d, cs = _arranca(peso=300, natural=True)
    P.accion(sim, d, "cz"); d["pesom"] = 100
    antes = (P.pantalla(sim, d), P.texto_neto(sim, d), P.texto_bruto(sim, d), [P.rele(sim, d, i) for i in (1, 2, 3)])
    for mi, (nombre, lista) in enumerate(P.MENUS):
        if nombre in ("C1SyS", "C3rEL", "C4AdV"):
            continue
        for si, (k, pr) in enumerate(lista):
            if k in ("ze", "we", "ve", "id"):
                continue
            d.update(P.hace_visible(k))                             # algunos parámetros solo se ven con ciertos ajustes
            st = P.est(sim, d); st.update(m="sub", mi=mi, si=[x for x, _ in P.lista_menu(d, mi)].index(k))
            P.tecla(sim, d, "ent")
            for _ in range(3):
                P.tecla(sim, d, "arr")
            P.tecla(sim, d, "ent")
    P.est(sim, d)["m"] = "med"
    despues = (P.pantalla(sim, d), P.texto_neto(sim, d), P.texto_bruto(sim, d), [P.rele(sim, d, i) for i in (1, 2, 3)])
    assert antes == despues, "C2 (menos 200 y 202) y C5 a C9 no cambian el funcionamiento"
    d["w_rv"] = 2.0; assert P.texto_neto(sim, d) == antes[1], "206.rV se edita sin efecto"


def test_pesaje_descripcion_y_espera_de_los_reles():
    sim, s0, d, cs = _arranca(peso=500)
    assert P.descripcion(sim, d) == ""
    _t(sim, d, "fn"); assert P.descripcion(sim, d) == "C1.SyS: Ajustes del sistema"
    _t(sim, d, "ent", "arr"); assert P.descripcion(sim, d) == "101.GA: Ajuste de ganancia"
    _t(sim, d, "fn", "arr", "arr"); assert P.descripcion(sim, d).startswith("C3.rEL")
    _t(sim, d, "ent"); assert P.descripcion(sim, d) == "300.m1: Modo OUT1"
    for pr in [pr for m in P.MENUS for k, pr in m[1]]:
        assert pr
    sim2, s02, d2, cs2 = _arranca(peso=0)
    d2["w_t1"] = 2                                                             # OUT1 con retardo de 2 s
    sim2.step(0.1); d2["pesom"] = 9500; sim2.step(0.1)
    assert P.rele(sim2, d2, 1) and not P.en_espera(sim2, d2, 1), "se activa al momento"
    d2["pesom"] = 0; sim2.step(0.5)
    assert P.rele(sim2, d2, 1) and P.en_espera(sim2, d2, 1) and not P.en_espera(sim2, d2, 3), "cuenta el retardo al desactivar"
    _avanza(sim2, 2.0)
    assert not P.rele(sim2, d2, 1) and not P.en_espera(sim2, d2, 1)
    d2["pesom"] = 9500; sim2.step(0.1)
    # la pantalla secundaria enseña siempre el límite superior, sea cual sea el modo
    d2["w_m1"] = 2; d2["w_h1"] = 4000; d2["w_l1"] = 100; d2["w_ds"] = 3
    assert P.pantalla(sim2, d2)[1].strip() == "4000"
    d2["w_m1"] = 1; assert P.pantalla(sim2, d2)[1].strip() == "4000"


def test_pesaje_valores_de_fabrica_basicos():
    sim, s0, d, cs = _arranca(peso=1234)
    del d["w_bi"], d["w_un"]
    P.restaurar(sim, d)
    assert P.valor(d, "bi") == 1 and P.valor(d, "mz") == 50 and P.valor(d, "un") == 2
    assert P.pantalla(sim, d)[0] == "  0.0"[0:0] + P.pantalla(sim, d)[0] and P.pantalla(sim, d)[2] == 3, "de fábrica hay un decimal"
    _t(sim, d, "fn", "ent"); [_t(sim, d, "arr") for _ in range(10)]             # 110.di
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "111M2"
    _t(sim, d, "ent"); assert P.pantalla(sim, d)[0] == "00050" and P.pantalla(sim, d)[2] == 3, "50 cuentas con un decimal: 005.0"


def test_pesaje_ventana_botones_y_reset_con_pantalla_entera():
    with tk_falso():
        import importlib
        W = importlib.import_module("devices.pesaje_win")
        sim, s0, d, cs = _arranca(peso=500)
        bx, by, bl = W.RESET; ax, ay, al = W.AYUDA
        assert by == ay and ax + al < bx and bx + bl <= 880 and by + bl < 255, "dos botones arriba a la derecha"

        class App:
            dirty = False
            def redraw(self): pass
        app = App(); app.sim = sim
        w = W.PesajeWindow.__new__(W.PesajeWindow)
        w.app, w.comp, w._job_larga, w._pulsada, w._larga, w._t, w._todo = app, d, None, None, False, None, False
        w.refrescar = lambda: None
        pend = []
        w.after = lambda ms, f: pend.append((ms, f))
        confirma = []
        w._ayuda = lambda: confirma.append("ayuda")
        class Ev: pass
        e = Ev(); e.x, e.y = W._p(bx + bl / 2, by + bl / 2)
        assert w._en(W.RESET, e.x, e.y) and not w._en(W.AYUDA, e.x, e.y)
        e2 = Ev(); e2.x, e2.y = W._p(ax + al / 2, ay + al / 2)
        w._press(e2); assert confirma == ["ayuda"]
        d["w_ds"] = 4
        import sys, types
        sys.modules["tkinter"].messagebox = types.SimpleNamespace(askokcancel=lambda *a, **k: True)
        w._press(e)
        assert "w_ds" not in d and w._todo and pend and pend[0][0] == 1000, "pantalla entera durante 1 s"
        pend[0][1](); assert not w._todo


def test_pesaje_edicion_numerica_de_los_limites():
    sim, s0, d, cs = _arranca(peso=0)
    _t(sim, d, "fn", "arr", "arr", "ent")                                      # C3.rEL
    _t(sim, d, "arr", "arr", "arr", "arr", "ent")
    assert P.pantalla(sim, d)[:2] == ("09000", "304h1")
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[0] == "19000", "▲ sube la cifra del cursor (la primera)"
    _t(sim, d, "der", "arr", "arr")
    assert P.pantalla(sim, d)[0] == "11000"
    assert P.pantalla(sim, d, False)[4] == 1 and P.pantalla(sim, d, True)[4] is None
    _t(sim, d, "ent"); assert d["w_h1"] == 11000
    _t(sim, d, "arr", "ent")                                                   # 305.L1
    _t(sim, d, "fn"); assert d["w_h1"] == 11000 and P.pantalla(sim, d)[1] == "305L1"
    _t(sim, d, "fn", "fn"); assert P.modo(sim, d) == "med"


def test_pesaje_pulsaciones_largas_de_3_s():
    sim, s0, d, cs = _arranca(peso=300)
    d.update(w_m1=0, w_m2=0)
    assert all(P.larga_posible(sim, d, k) for k in P.KEYS)
    P.tecla(sim, d, "der", True)                                               # > larga: cero calibrado y guardado, sin menús
    assert P.modo(sim, d) == "med" and d["zero_g"] == 300.0 and P.visible(sim, d, "gross") == 0
    d["pesom"] = 700; sim.step(0.1)
    P.tecla(sim, d, "arr", True)                                               # ▲ larga: menú de los tres tipos de tara
    assert P.modo(sim, d) == "opc" and P.pantalla(sim, d)[1] == "tPEEL" and P.pantalla(sim, d)[0] == "  400"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "SPEEL"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "CPEEL"
    _t(sim, d, "arr"); assert P.pantalla(sim, d)[1] == "tPEEL"
    assert P.tecla(sim, d, "ent") is True and P.modo(sim, d) == "med" and "tare_g" not in d
    assert P.visible(sim, d, "net") == 0 and P.visible(sim, d, "gross") == 400, "tPEEL: tara sin guardar"
    P.tecla(sim, d, "arr", True); _t(sim, d, "arr")
    assert P.tecla(sim, d, "ent") is True and d["tare_g"] == 400.0, "SPEEL: tara guardada"
    P.tecla(sim, d, "arr", True); _t(sim, d, "arr", "arr")
    assert P.tecla(sim, d, "ent") is True and d["tare_g"] == 0.0 and P.visible(sim, d, "net") == 400, "CPEEL: quita la tara"
    P.tecla(sim, d, "arr", True); _t(sim, d, "fn"); assert P.modo(sim, d) == "med", "Fn sale sin hacer nada"
    P.tecla(sim, d, "fn", True); assert P.pantalla(sim, d)[:2] == ("88888", "     ")           # Fn larga: punto decimal
    _t(sim, d, "arr", "arr"); assert P.pantalla(sim, d)[2] == 2
    assert P.tecla(sim, d, "ent") is True and d["w_bi"] == 2
    _t(sim, d, "der"); assert P.pantalla(sim, d)[1] == "200ZE", "la tecla > abre la calibración (C2)"
    d["w_zr"] = 50000; d["pesom"] = 450
    assert P.tecla(sim, d, "ent") is False and P.tecla(sim, d, "arr") is True and d["zero_g"] == 450.0, "ENT y ▲ sobre 200.ZE ponen a cero y lo guardan"
    assert P.modo(sim, d) == "sub" and P.visible(sim, d, "gross") == 0
    _t(sim, d, "fn"); assert P.modo(sim, d) == "med", "Fn sale: la tecla > entró directa en C2"


def test_pesaje_ent_alterna_unidad_total_pico_y_tara_rechazada():
    sim, s0, d, cs = _arranca(peso=0)
    assert P.pantalla(sim, d)[1] == "    G" and not P.pico_en_pantalla(sim, d)
    _t(sim, d, "ent"); assert P.pantalla(sim, d)[1] == "    0" or P.pantalla(sim, d)[1].strip() == "0", "peso total"
    _t(sim, d, "ent"); assert P.pantalla(sim, d)[1] == " 9000", "límite superior de OUT1"
    _t(sim, d, "ent")
    assert P.pantalla(sim, d)[1].strip() == "0" and P.pico_en_pantalla(sim, d) and not P.pico_esperando(sim, d), "la primera medida es el pico"
    d["pesom"] = 300; _avanza(sim, 0.7)
    assert P.pantalla(sim, d)[1] == "  300" and not P.pico_esperando(sim, d) and P.pico_en_pantalla(sim, d)
    _t(sim, d, "ent"); assert P.pantalla(sim, d)[1] == "    G", "vuelve a la unidad"
    # tara rechazada: OUT2 (modo bajo) activo con 300 <= 1000 -> AL.PEL
    assert P.rele(sim, d, 2)
    P.tecla(sim, d, "arr", True); assert P.tecla(sim, d, "ent") is False
    assert P.alarma(sim, d) == "PEL" and P.pantalla(sim, d)[1] == "ALPEL"
    d["w_m2"] = 0; _avanza(sim, 0.2); _avanza(sim, P.AVISO_S)
    P.tecla(sim, d, "arr", True); assert P.tecla(sim, d, "ent") is True and P.visible(sim, d, "net") == 0, "con el relé apagado sí tara"


def test_pesaje_parametros_en_cuentas_se_editan_sin_cambiar_de_valor():
    sim, s0, d, cs = _arranca(peso=0)
    d["w_bi"] = 1                                                              # un decimal, como de fábrica
    for k in ("mz", "zr", "pr", "dz", "ro", "h1", "l1", "we"):
        antes = P.valor(d, k)
        P.est(sim, d).update(m="sub", mi=next(i for i, m in enumerate(P.MENUS) if any(x == k for x, _ in m[1])),
                             si=next(j for m in P.MENUS for j, (x, _) in enumerate(m[1]) if x == k))
        P.tecla(sim, d, "ent"); P.tecla(sim, d, "ent")                             # editar y aceptar sin tocar nada
        assert P.valor(d, k) == antes, (k, antes, P.valor(d, k))
    # 111.M2 = 50 con un decimal es 5,0: el pico no salta por debajo de 5,0 sobre la referencia
    P.est(sim, d).update(m="sub", mi=0, si=11); P.tecla(sim, d, "ent")
    assert P.pantalla(sim, d)[0] == "00050" and P.pantalla(sim, d)[2] == 3, "se ve 0005.0"
    P.tecla(sim, d, "fn"); P.est(sim, d)["m"] = "med"
    d["pesom"] = 0; _avanza(sim, 0.2); P.accion(sim, d, "rp")
    d["pesom"] = 3.0; _avanza(sim, 1.0)
    assert P.est(sim, d)["peak"] is None, "3,0 no supera 5,0"
    d["pesom"] = 7.0; _avanza(sim, 0.7)
    assert P.est(sim, d)["peak"] is not None, "7,0 sí"


def test_pesaje_deteccion_de_pico_con_umbral_e_intervalo():
    sim, s0, d, cs = _arranca(peso=0)
    d["w_mz"] = 50; d["w_mn"] = 0.5                                            # umbral 50 (5,0 con un decimal... aquí sin decimales) y 0,5 s
    d["pesom"] = 300; _avanza(sim, 0.3)
    d["pesom"] = 0; _avanza(sim, 0.2); assert P.visible(sim, d, "peak") == 0, "un pico de 0,3 s es más corto que MN: se descarta"
    d["pesom"] = 40; _avanza(sim, 1.0); assert P.visible(sim, d, "peak") == 0, "por debajo del umbral no cuenta"
    d["pesom"] = 200; _avanza(sim, 0.4); assert P.visible(sim, d, "peak") == 0, "todavía no han pasado 0,5 s"
    _avanza(sim, 0.2); assert P.visible(sim, d, "peak") == 200
    d["pesom"] = 0; _avanza(sim, 0.2); d["pesom"] = 500; _avanza(sim, 0.2); d["pesom"] = 0; _avanza(sim, 0.2)
    assert P.visible(sim, d, "peak") == 200, "un tramo nuevo que no llega a MN no sustituye al pico"
    d["pesom"] = 150; _avanza(sim, 1.0); assert P.visible(sim, d, "peak") == 200, "150 no supera al pico anterior"
    d["pesom"] = 400; _avanza(sim, 0.6); assert P.visible(sim, d, "peak") == 400
    d["w_mn"] = 0; d["pesom"] = 0; _avanza(sim, 0.2); d["pesom"] = 900; sim.step(0.1)
    assert P.visible(sim, d, "peak") == 900, "MN = 0: inmediato"


def test_pesaje_pico_y_calibracion():
    sim, s0, d, cs = _arranca(peso=100)
    d.update(w_m1=0, w_m2=0)
    d["pesom"] = 800; _avanza(sim, 0.6); d["pesom"] = 300; sim.step(0.1)
    assert P.visible(sim, d, "peak") == 800 and P.visible(sim, d, "net") == 300
    d["w_ds"] = 1; sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(s0["id"]); _avanza(sim, 0.7)
    assert P.visible(sim, d, "peak") == 300 and not P.pico_esperando(sim, d), "al volver a alimentar, la primera medida (300) es el pico"
    d["pesom"] = 340; _avanza(sim, 1.0); assert P.visible(sim, d, "peak") == 300, "340 no supera 300 + 50: el pico no salta"
    d["pesom"] = 360; _avanza(sim, 0.7); assert P.visible(sim, d, "peak") == 360 and not P.pico_esperando(sim, d), "con pico válido, PEAK fijo"
    P.tecla(sim, d, "ent", True)
    assert P.est(sim, d)["peak"] is None and P.pantalla(sim, d)[1] == "-----", "ENT largo: borra el pico y se ve -----"
    assert P.pico_en_pantalla(sim, d) and P.pico_esperando(sim, d), "PEAK parpadea esperando un pico"
    d["pesom"] = 400; _avanza(sim, 1.0); assert P.est(sim, d)["peak"] is None, "tras borrar, 400 no supera 360 + 50"
    d["pesom"] = 900; _avanza(sim, 0.6); assert P.visible(sim, d, "peak") == 900
    d.update(w_m3=1, w_v3=2, w_h3=500); sim.step(0.1)
    assert P.rele(sim, d, 3), "un relé puede seguir al pico"
    # calibración con pesa: 202.WE
    sim, s0, d, cs = _arranca(peso=0)
    d.update(w_m1=0, w_m2=0, w_zr=5000)
    P.accion(sim, d, "cz")
    d["pesom"] = 700                                                         # la célula da 700 con la pesa de 350 g
    _t(sim, d, "der", "arr", "arr", "ent")                                   # > abre C2; 202.WE
    assert P.pantalla(sim, d)[1] == "202WE"
    _t(sim, d, "der", "der", "arr", "arr", "arr", "der", "arr", "arr", "arr", "arr", "arr")
    assert P.pantalla(sim, d)[0] == "00350"
    assert P.tecla(sim, d, "ent") is True and d["w_we"] == 350 and d["w_rv"] == 0.5
    assert P.visible(sim, d, "gross") == 350, "la pesa se lee como 350 g"
    d["pesom"] = 1400; assert P.visible(sim, d, "gross") == 700


def test_pesaje_restablecer_de_fabrica():
    sim, s0, d, cs = _arranca(peso=300)
    d.update(w_un=3, w_bi=2, zero_g=10.0, tare_g=5.0, pesom=300)
    _t(sim, d, "fn", "ent")
    P.tecla(sim, d, "der"); assert P.pantalla(sim, d)[1] == "117FA", "desde 100.SP, > da la vuelta hasta 117.FA"
    _t(sim, d, "ent", "arr"); assert P.pantalla(sim, d)[0] == "  YES"
    assert P.tecla(sim, d, "ent") is True
    assert not any(k.startswith("w_") for k in d) and "zero_g" not in d and "tare_g" not in d and d["pesom"] == 300
    assert P.modo(sim, d) == "med"


def test_pesaje_todos_los_parametros_del_manual_se_ven_y_editan():
    sim, s0, d, cs = _arranca(peso=250)
    esperados = {"C1SyS": 17, "C2CAL": 10, "C3rEL": 18, "C4AdV": 14, "C5CoN": 6, "C6aNa": 9, "C7LoG": 2, "C8FAC": 0, "C9iNF": 2}
    assert {m[0]: len(m[1]) for m in P.MENUS} == esperados
    codigos = [pr for _, lista in P.MENUS for _, pr in lista]
    assert codigos[:4] == ["100SP", "101GA", "102ME", "103AU"] and len(set(codigos)) == len(codigos)
    assert [pr[:3] for pr in codigos if pr[0] == "1"] == [str(n) for n in range(100, 118) if n != 116]
    for mi, (nombre, lista) in enumerate(P.MENUS):
        for si, (k, pr) in enumerate(lista):
            d.update(P.hace_visible(k))
            st = P.est(sim, d); st.update(m="sub", mi=mi, si=[x for x, _ in P.lista_menu(d, mi)].index(k))
            up, lo, du, dl, _ = P.pantalla(sim, d)
            assert lo == pr and len(up) == 5, pr
            if k == "ze":                                 # ENT pone el cero directamente (la edición solo si está fuera de rango)
                st["m"] = "sub"; continue
            P.tecla(sim, d, "ent")
            assert P.modo(sim, d) == "edit", pr
            up, lo, du, dl, _ = P.pantalla(sim, d); assert lo == pr and len(up) == 5, pr
            assert P.pantalla(sim, d, False)[1] == "     ", "al editar el nombre parpadea"
            P.tecla(sim, d, "arr" if k not in ("ze", "fa") else "der")
            P.tecla(sim, d, "ent" if k not in ("fa",) else "der"); assert P.modo(sim, d) in ("sub", "edit")
            st["m"] = "sub"
    # cada valor por defecto y cada opción caben en la pantalla
    for k, v in P.PARAMS.items():
        if v[0] == "opt":
            assert all(len(txt) == 5 and any(x == v[2] for x, _ in v[1]) for _, txt in v[1]), k


def test_pesaje_sin_alimentacion_y_modbus_en_gramos():
    sim, s0, d, cs = _circuito(peso=0)
    assert not P.tecla(sim, d, "fn") and REGISTRO[P.TYPE].texto(d, sim) == ""
    sim.toggle(s0["id"]); sim.step(0.1)
    sim.set_analogica("-A1", 1500.0); sim.step(0.1)
    assert P.visible(sim, d, "net") == 1500 and P.peso_bruto_g(sim, d) == 1500.0
    from enlace import Enlace
    enl = Enlace.__new__(Enlace); enl.sim = sim
    assert enl._divisor("-A1") == 1.0 and Enlace._divisor(enl, "-X") == 10.0
    sim.toggle(s0["id"]); sim.step(0.1)
    assert P.est(sim, d)["rel"] == [False] * 3


def test_pesaje_ventana_dibujo_y_teclas():
    with tk_falso():
        import importlib
        W = importlib.import_module("devices.pesaje_win")
        assert W.SIZE == (round(888 * 0.48), round(455 * 0.48))
        seg = W.segmentos(0, 0, 88, 207, 22)
        assert set(seg) == set("abcdefg") and all(len(v) == 6 for v in seg.values())
        assert W.CIFRAS["8"] == "abcdefg" and W.CIFRAS["1"] == "bc" and all(set(v) <= set("abcdefg") for v in W.CIFRAS.values())
        assert (W.CIFRAS["K"], W.CIFRAS["M"], W.CIFRAS["G"], W.CIFRAS["n"], W.CIFRAS["N"]) == ("acefg", "ace", "acdef", "ceg", "abcef")
        textos = {pr for _, lista in P.MENUS for _, pr in lista} | {m[0] for m in P.MENUS}
        textos |= {txt for v in P.PARAMS.values() if v[0] == "opt" for _, txt in v[1]}
        assert not {ch for tx in textos for ch in tx if ch not in W.CIFRAS}, "todas las letras de los menús se pueden dibujar"

        class Cv:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        sim, s0, d, cs = _arranca(peso=1234)
        cv = Cv(); W.draw_static(cv); W.draw_face(cv, d, sim, "arr", True)
        poligonos = [n for n in cv.n if n[0] == "create_polygon"]
        assert len(poligonos) == 7 * 10 + 3, "cinco cifras en cada pantalla, siete segmentos, y tres puntas de flecha en las teclas"
        assert [k for nm, a, k in poligonos if k["fill"] == W.SEG_ON], "hay segmentos encendidos"
        cv2 = Cv(); W.draw_face(cv2, d, None)
        assert not [k for nm, a, k in cv2.n if nm == "create_polygon" and k["fill"] == W.SEG_ON], "sin alimentación todo apagado"
        # teclas: el centro de cada tecla se reconoce
        w = W.PesajeWindow.__new__(W.PesajeWindow)
        for nombre, x in W.TECLAS:
            cx, cy = W._p(x, W.TECLA_Y)
            assert w._tecla(cx, cy) == nombre
        assert w._tecla(5, 5) is None


def test_pesaje_ventana_pulsacion_larga_y_corta():
    with tk_falso():
        import importlib
        W = importlib.import_module("devices.pesaje_win")
        sim, s0, d, cs = _arranca(peso=100)

        class App:
            dirty = False
            def redraw(self): pass
        app = App(); app.sim = sim
        w = W.PesajeWindow.__new__(W.PesajeWindow)
        w.app, w.comp, w._job_larga, w._pulsada, w._larga, w._t = app, d, None, None, False, None
        w.refrescar = lambda: None
        w.after = lambda ms, f: f; w.after_cancel = lambda j: None
        class Ev: pass
        def ev(nombre):
            e = Ev(); e.x, e.y = W._p(dict(W.TECLAS)[nombre], W.TECLA_Y); return e
        w._press(ev("fn")); assert w._job_larga is not None, "Fn en medida admite pulsación larga"
        w._vigila(); assert P.pantalla(sim, d)[0] == "88888"                     # larga: opciones de punto decimal
        w._release(ev("fn")); assert P.pantalla(sim, d)[0] == "88888", "al soltar tras la larga no hace la corta"
        P.tecla(sim, d, "fn")
        w._press(ev("fn")); w._release(ev("fn")); assert P.pantalla(sim, d)[1] == "C1SyS", "corta: menú"
        w._press(ev("ent")); assert w._job_larga is None
        w._job = "tick"; w._press(ev("fn")); w._release(ev("fn")); assert w._job == "tick", "la pulsación no toca el refresco periódico"


def test_pesaje_simbolo_en_el_lienzo():
    from symbols import draw_component
    from symbols.symcore import RED

    class Cv:
        def __init__(s): s.n = []
        def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))

    def dibuja(c, live):
        cv = Cv()
        draw_component(cv, c, w2s=lambda x, y: (x, y), scale=1.0, base="black", sel_color="blue", sim=live, pot_color=lambda v: "black")
        return cv.n
    sim, s0, d, (c1, c2, c3) = _arranca(peso=9500)
    textos = [k["text"] for nm, a, k in dibuja(d, sim) if nm == "create_text"]
    for esperado in ("20", "19", "3", "4", "8", "7", "6", "5", "W. Controller", "OUT1", "OUT2", "OUT3"):
        assert esperado in textos, esperado
    rojos = [k for nm, a, k in dibuja(d, sim) if nm == "create_polygon" and k.get("fill") == RED]
    assert len(rojos) == 1, "solo OUT1 encendido (9500 g >= 9000)"
    assert not [k for nm, a, k in dibuja(d, None) if nm == "create_polygon" and k.get("fill") == RED]
    assert dibuja(c1, sim) and dibuja(c3, sim), "los contactos de las salidas se dibujan"


def ejecutar(solo=None):
    import sys
    for nombre, f in sorted(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")


def test_pesaje_c2_oculta_parametros_segun_el_modo_de_calibracion():
    sim, s0, d, cs = _arranca(peso=0)
    claves = lambda: [k for k, _ in P.lista_menu(d, 1)]
    assert claves() == ["ze", "mo", "we", "mq", "mc", "mr"], "de fábrica (Load): sin 203 a 206"
    d["w_mo"] = 1
    assert claves() == ["ze", "mo", "ra", "se", "re", "rv", "mq", "mc", "mr"], "Data: sin 202"
    assert P.lista_menu(d, 0) is P.MENUS[0][1]
    d["w_mo"] = 0                                                              # al recorrer el menú se saltan los ocultos
    P.est(sim, d).update(m="sub", mi=1, si=2)
    P.tecla(sim, d, "arr"); assert P.parametro(sim, d)[1] == "207mE"


def test_pesaje_la_tara_se_rechaza_con_al_pel():
    sim, s0, d, cs = _arranca(peso=300)
    d.update(w_m1=0, w_m2=0); sim.step(0.1)
    assert P.accion(sim, d, "tp") is True and P.visible(sim, d, "net") == 0 and not P.est(sim, d)["aviso"]
    d["pesom"] = -50
    assert P.accion(sim, d, "sp") is False and P.est(sim, d)["aviso"][0] == "PEL", "peso negativo"
    d.update(w_m1=1, w_h1=0, w_v1=0, pesom=450); sim.step(0.1)
    assert P.rele(sim, d, 1) and P.accion(sim, d, "tp") is False, "con una salida activa"
    assert P.accion(sim, d, "cp") is True, "quitar la tara no exige nada"


def test_pesaje_las_tres_salidas_tienen_los_mismos_valores_de_fabrica():
    for n in (1, 2, 3):
        assert [P.valor({}, f"{k}{n}") for k in "mvrthl"] == [0, 1, 0.0, 0, 9000, 1000], n
    assert P.PARAMS["r1"][1] == 0.0 and P.PARAMS["mq"][1] == [(0, "CLoSE"), (1, " oPEN")]


def test_pesaje_el_menu_de_reles_muestra_los_seis_parametros_en_cualquier_modo():
    sim, s0, d, cs = _arranca(peso=0)
    for modo in range(5):
        d["w_m1"] = modo
        assert [k for k, _ in P.lista_menu(d, 2)][:6] == ["m1", "v1", "r1", "t1", "h1", "l1"], modo


def test_pesaje_grupos_4_5_6_y_9_nombres_valores_de_fabrica_y_visibilidad():
    sim, s0, d, cs = _arranca(peso=0)
    fab = {"cv": 0, "dz": 0, "tv": 0, "tc": 0.2, "sv": 0, "zr": 50000, "pz": 0, "pt": 10, "pr": 50000, "az": 0, "at": 0.1, "ar": 1.0,
           "wr": 0, "wt": 1.0, "ad": 1, "bd": 2, "vb": 0, "so": 1, "as": 0, "af": 2,
           "aot": 2, "aos": 0, "aax": 5000, "aai": 0, "aap": 0, "acl": 4.0, "ach": 20.0, "avl": 0.0, "avh": 10.0}
    for k, v in fab.items():
        assert P.valor({}, k) == v, k
    assert P.PARAMS["bd"][1:3] == (0, 15) and P.PARAMS["ad"][1:3] == (1, 253) and P.PARAMS["wt"][1:3] == (0.01, 9.999)
    assert P.PARAMS["ach"][1:3] == (10.0, 21.0) and P.PARAMS["avh"][1:3] == (5.0, 10.0) and P.PARAMS["aai"][1:3] == (0, 99999)
    for k in ("sv", "pz", "az", "as"):
        assert P.PARAMS[k][1] == [(0, "CLoSE"), (1, " oPEN")], k
    assert P.DESCRIPCION["wr"] == "Margen de estabilidad" and P.DESCRIPCION["bd"] == "Velocidad de comunicación"
    assert P.DESCRIPCION["aot"] == "Variable asignada a salida analógica" and P.DESCRIPCION["id"] == "Identificador único del equipo"
    claves = lambda mi: [k for k, _ in P.lista_menu(d, mi)]
    c5, c6 = 4, 5
    assert claves(c5) == ["ad", "bd", "vb", "so", "as"], "505 solo aparece con 504.AS = Open"
    d["w_as"] = 1; assert claves(c5)[-1] == "af"
    assert claves(c6) == ["aot", "aos", "aax", "aai", "aap", "acl", "ach"], "con corriente: 605 y 606"
    d["w_aos"] = 1; assert claves(c6) == ["aot", "aos", "aax", "aai", "aap", "avl", "avh"], "con tensión: 607 y 608"
    # se puede entrar a cada parámetro de estos grupos, cambiarlo y volver sin que cambie nada de lo que se mide
    d["pesom"] = 300; antes = (P.texto_neto(sim, d), P.texto_bruto(sim, d), [P.rele(sim, d, i) for i in (1, 2, 3)])
    for mi in (3, 4, 5, 8):
        for k, pr in P.MENUS[mi][1]:
            if k in ("zr", "pz", "pt", "pr", "dz", "aot", "aos", "aax", "aai", "avl", "avh"):
                continue                                                # estos sí intervienen (cero y salida de tensión)
            d.update(P.hace_visible(k)); d["w_aos"] = int(k in P.SOLO_TENSION)
            P.est(sim, d).update(m="sub", mi=mi, si=[x for x, _ in P.lista_menu(d, mi)].index(k))
            P.tecla(sim, d, "ent"); P.tecla(sim, d, "arr"); P.tecla(sim, d, "ent")
    assert (P.texto_neto(sim, d), P.texto_bruto(sim, d), [P.rele(sim, d, i) for i in (1, 2, 3)]) == antes


def test_pesaje_peak_la_primera_medida_es_el_pico_y_parpadea_solo_sin_pico():
    sim, s0, d, cs = _arranca(peso=250)
    assert P.est(sim, d)["peak"] == 250.0 and P.pantalla(sim, d)[1] == "    G"
    assert not P.pico_esperando(sim, d), "al arrancar la primera medida es el pico: el LED no parpadea"
    P.tecla(sim, d, "ent", True); assert P.pico_esperando(sim, d) and not P.pico_en_pantalla(sim, d), "borrado: parpadea aunque no se vea el pico"
    d["pesom"] = 400; _avanza(sim, 1.0); assert P.est(sim, d)["peak"] == 400 and not P.pico_esperando(sim, d)


def test_pesaje_ventana_pulsacion_mantenida_con_el_temporizador_retrasado():
    with tk_falso():
        import importlib
        W = importlib.import_module("devices.pesaje_win")
        sim, s0, d, cs = _arranca(peso=100)

        class App:
            dirty = False
            def redraw(self): pass
        app = App(); app.sim = sim
        w = W.PesajeWindow.__new__(W.PesajeWindow)
        w.app, w.comp, w._job_larga, w._pulsada, w._larga, w._t, w._con_larga = app, d, None, None, False, None, False
        w.refrescar = lambda: None
        w.after = lambda ms, f: f; w.after_cancel = lambda j: None
        reloj = [10.0]; w._ahora = lambda: reloj[0]
        class Ev: pass
        def ev(nombre):
            e = Ev(); e.x, e.y = W._p(dict(W.TECLAS)[nombre], W.TECLA_Y); return e
        w._press(ev("fn")); reloj[0] += 3.2                                     # se mantiene, pero _vigila no llega a ejecutarse
        w._release(ev("fn")); assert P.pantalla(sim, d)[0] == "88888", "se suelta tras 3 s: cuenta como larga"
        P.tecla(sim, d, "fn")
        w._press(ev("fn")); reloj[0] += 1.0; w._release(ev("fn")); assert P.pantalla(sim, d)[1] == "C1SyS", "1 s: corta"


def test_pesaje_sin_celula_de_carga_muestra_err_y_peso_0():
    sim, s0, d, cs = _arranca(peso=500, celula=False)
    assert P.celda_conectada(sim, d) is False
    assert P.pantalla(sim, d)[:2] == ("    0", "  Err") and P.visible(sim, d, "gross") == 0 and P.visible(sim, d, "net") == 0
    assert not P.rele(sim, d, 1) and P.rele(sim, d, 2), "peso 0: OUT1 (límite superior) apagada y OUT2 (límite inferior) activa"
    assert P.alarma(sim, d) is None


def test_pesaje_con_la_celula_mal_cableada_tambien_da_err():
    p = Project()
    p.add_comp("X_L", -100, 0)
    d = p.add_comp(P.TYPE, -40, 300, label="-A1")
    con_celula(p, d, bien=False)                                       # BK en la borna 5 y RD en la 6
    d.update(pesom=500, cel0=0.0, celk=1.0, w_un=1)
    p.add_wire(-100, 20, -100, 220)
    p.add_comp("X_N", -100, 420, rot=2)
    sim = Simulator(p); sim.step(0.1)
    assert P.celda_conectada(sim, d) is False and P.pantalla(sim, d)[1] == "  Err"


def test_pesaje_con_la_celula_bien_cableada_mide_y_no_sale_err():
    sim, s0, d, cs = _arranca(peso=500)
    assert P.celda_conectada(sim, d) is True
    assert P.visible(sim, d, "gross") == 500 and P.pantalla(sim, d)[1] != "  Err"
    sim.project.comps[:] = [c for c in sim.project.comps if c["type"] != "LOADCELL"]      # se retira la célula
    sim2 = Simulator(sim.project); sim2.toggle(s0["id"]); sim2.step(0.1)
    assert P.pantalla(sim2, d)[:2] == ("    0", "  Err")


def test_celula_de_carga_en_el_catalogo():
    t = TYPES["LOADCELL"]
    assert t["name"] == "Célula de carga" and t["kind"] == "sensor" and len(t["terms"]) == 4 and t.get("own_names")
    assert term_names({"type": "LOADCELL"}) == ["RD", "WH", "BK", "GN"]
    from catalogo import CATEGORIES
    assert "LOADCELL" in dict((c[0], c[2]) for c in CATEGORIES)["Sensores y detectores"] and subcategory_of("LOADCELL") is None


def test_la_caja_de_seleccion_de_termostato_presostato_y_otros_contactos_cubre_todo_su_dibujo():
    import export, symbols
    from model import TYPES
    for tipo in ("THERMO", "PRESS", "PEDAL_NO", "PEDAL_NC", "KEY_NO", "KEY_NC", "LS_NO", "LS_NC", "LOADCELL"):
        (bw, bh), (ox, oy) = TYPES[tipo]["box"], TYPES[tipo].get("box_off", (0, 0))
        for cerrado in (False, True):
            c = Project().add_comp(tipo, 0, 0, label="-A"); c["closed"] = cerrado
            R = export.Recorder()
            symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
            for i in R.items:
                if i.get("k") == "text":
                    continue
                for x, y in zip(i.get("pts", [])[0::2], i.get("pts", [])[1::2]):
                    assert ox - bw <= x <= ox + bw and oy - bh <= y <= oy + bh, (tipo, cerrado, x, y)


def test_celula_de_carga_resistencias_blancas_y_etiqueta_dos_rejillas_arriba():
    import export, symbols
    from symbols.symcore import DESIGNATION_SHIFT
    assert DESIGNATION_SHIFT["LOADCELL"] == (0, -40)
    c = Project().add_comp("LOADCELL", 0, 0, label="-B1")
    R = export.Recorder()
    symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
    rellenos = [i.get("fill") for i in R.items if i.get("k") == "poly"]
    assert rellenos == [(255, 255, 255)] * 4, rellenos                  # el Recorder da los colores como (r, g, b)
