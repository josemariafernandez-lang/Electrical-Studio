"""Pruebas de los bloques analógicos del programa del LOGO!: umbrales, amplificador, aritmética, rampa, PWM, filtros y salidas.
Ejecutar: python tests/test_contactos_analogicos.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso
from model import SHEET_KINDS, TEMPLATE_KINDS, Document
from _circuitos import con_celula, _ciclos, _ejemplo, _dibuja, Escalera


def test_contactos_umbral_analogico_logica():
    from devices.logo_bloques import _umbral
    c, st = dict(type="LD_UMBRAL", um_a=1.0, um_b=0, um_on=600, um_off=400), {}
    sec = [(500, False), (601, True), (500, True), (400, False), (500, False), (700, True), (None, False)]
    for ax, esperado in sec:
        _umbral(c, st, ax)
        assert st["out"] is esperado, (ax, st)
    c.update(um_on=300, um_off=700)                                   # On < Off: activo entre On y Off
    for ax, esperado in ((200, False), (300, True), (699, True), (700, False)):
        _umbral(c, st, ax)
        assert st["out"] is esperado, ax
    c.update(um_a=2.0, um_b=-100, um_on=50, um_off=50)                # valor = Ax * A + B
    _umbral(c, st, 100)
    assert st["valor"] == 100.0 and st["out"] is True


def test_contactos_contacto_analogico_y_umbral_en_el_programa():
    from sim import Simulator
    from devices import pesaje as P
    from model import term_points, term_names
    d, s, comp = _ejemplo()
    logo = comp("LOGO8"); logo["ai"] = 2
    esq, hoja = d.sheets[0], d.sheets[1]
    w = esq.add_comp(P.TYPE, 3000, 300, label="-A1")
    con_celula(esq, w)
    w.update(pesom=3500.0, cel0=0.0, celk=1.0, w_un=1, w_bi=0, w_aos=1, w_aot=1)       # 3500 de 0..5000 -> 7 V
    nom = term_names(logo)
    pt = lambda c, n: term_points(c)[term_names(c).index(n)]
    for a, b in ((pt(w, "20"), pt(logo, "L1")), (pt(w, "19"), pt(logo, "N")), (pt(w, "10"), pt(logo, "I7")), (pt(w, "9"), pt(logo, "N"))):
        esq.add_wire(*a, *b)
    E = Escalera(hoja)
    ai = E.fila(800, "AI1", "LD_AI")
    um = E.bloque("LD_UMBRAL", 800, um_on=600, um_off=400)
    E.linea(900, um["label"], "LD_COIL", label="Q4")
    s = Simulator(d); _ciclos(s, 6)
    assert s.last.ai[logo["id"]][0] == 7.0, "el LOGO! lee 7 V en AI1"
    assert s.dev_etapa[logo["id"]][3], "7 V = 700 > 600: el umbral conecta y la bobina Q4 se activa"
    assert s.potential(term_points(um)[0], 1) == "AN", "la señal analógica se ilumina en morado"
    w["pesom"] = 2500.0; _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][3], "entre Off y On mantiene el estado"
    w["pesom"] = 1000.0; _ciclos(s, 4)                                # 2 V = 200 <= 400
    assert not s.dev_etapa[logo["id"]][3]
    w["pesom"] = 3500.0; logo["ai"] = 0; s = Simulator(d); _ciclos(s, 6)
    assert not s.dev_etapa[logo["id"]][3], "sin entradas analógicas habilitadas no hay señal"
    assert d.opciones_programa("LD_AI", ai) == [], "sin AI en la CPU y sin módulo, ninguna"
    logo["ai"] = 4
    assert d.opciones_programa("LD_AI", ai) == ["AI1", "AI2", "AI3", "AI4"]
    logo["ai"] = 2
    assert d.opciones_programa("LD_AI", ai) == ["AI1", "AI2"]


def test_contactos_redes_analogicas_no_se_mezclan_con_las_normales():
    from model import Project
    p = Project()
    ai = p.add_comp("LD_AI", 160, 200, label="AI1")
    um = p.add_comp("LD_UMBRAL", 320, 200)
    no = p.add_comp("LD_NO", 160, 400, label="I1")
    p.add_wire(200, 200, 280, 200)                                    # salida del contacto analógico -> Ax
    analogicos, mezcla = p.redes_analogicas()
    assert (200, 200) in analogicos and (280, 200) in analogicos and not mezcla
    assert (120, 200) not in analogicos and (120, 400) not in analogicos, "la entrada del contacto analógico y el resto son normales"
    p.add_wire(280, 200, 280, 400); p.add_wire(280, 400, 200, 400)    # Ax unida a la salida de un contacto normal
    assert p.redes_analogicas()[1], "mezcla detectada"
    p.wires.pop(); p.wires.pop()
    p.add_wire(240, 200, 240, 300); p.add_wire(240, 300, 120, 300)
    p.add_wire(120, 300, 120, 200)                                    # a la entrada (normal) del contacto analógico, desde mitad del cable
    assert p.redes_analogicas()[1], "un cable apoyado en mitad de la señal analógica también cuenta"


def test_contactos_texto_bajo_el_umbral_y_sin_decimales():
    from devices.logo_bloques import texto_umbral
    from catalogo import TIMER_PARAMS
    assert [f for f, _ in TIMER_PARAMS["LD_UMBRAL"]] == ["um_a", "um_b", "um_on", "um_off"], "sin el parámetro de decimales"
    d, s, comp = _ejemplo()
    um = d.sheets[1].add_comp("LD_UMBRAL", 320, 800)
    assert texto_umbral(None, um) == ("", "")
    cpu = next(v for v in s.dev_state.values() if "tim" in v)
    cpu["tim"][um["id"]] = dict(t=0.0, out=False, cuenta=False, ax=700, valor=70.0)
    assert texto_umbral(s, um) == ("Ax 700", "Valor 70")
    cpu["tim"][um["id"]]["valor"] = 700.0
    assert texto_umbral(s, um) == ("Ax 700", ""), "sin ganancia ni offset no se repite el valor"
    cpu["tim"][um["id"]]["ax"] = None
    assert texto_umbral(s, um) == ("Ax --", "")


def test_contactos_amplificador_analogico():
    from devices.logo_bloques import _amplificador, texto_amplificador
    c, st = dict(type="LD_AMP", um_a=2.0, um_b=-100), {}
    assert _amplificador(c, st, 700) == 1300.0 and st["valor"] == 1300.0, "AQ = Ax·A + B"
    assert _amplificador(c, st, None) is None, "sin señal no da salida"
    c.update(um_a=-10.0, um_b=10000)
    assert _amplificador(c, st, 1000) == 0.0
    c.update(um_a=10.0, um_b=10000)
    assert _amplificador(c, st, 1000) == 20000.0
    assert _amplificador(dict(um_a=10.0, um_b=10000), st, 5000) == 32767.0, "satura en 32767"
    assert _amplificador(dict(um_a=-10.0, um_b=-10000), st, 5000) == -32767.0, "y en -32767"


def test_contactos_amplificador_en_el_programa():
    from sim import Simulator
    from devices import pesaje as P
    from model import term_points, term_names
    d, s, comp = _ejemplo()
    logo = comp("LOGO8"); logo["ai"] = 2
    esq, hoja = d.sheets[0], d.sheets[1]
    w = esq.add_comp(P.TYPE, 3000, 300, label="-A1")
    con_celula(esq, w)
    w.update(pesom=2500.0, cel0=0.0, celk=1.0, w_un=1, w_bi=0, w_aos=1, w_aot=1)       # 5 V = 500
    pt = lambda c, n: term_points(c)[term_names(c).index(n)]
    for a, b in ((pt(w, "20"), pt(logo, "L1")), (pt(w, "19"), pt(logo, "N")), (pt(w, "10"), pt(logo, "I7")), (pt(w, "9"), pt(logo, "N"))):
        esq.add_wire(*a, *b)
    # y = 800: AI1 -> amplificador (A = 2, B = -100: AQ = 900); y = 900: contacto analógico del amplificador -> umbral (On 800) -> Q4
    E = Escalera(hoja)
    amp = E.linea(800, "AI1", "LD_AMP", contacto="LD_AI", um_a=2.0, um_b=-100)
    um = E.linea(900, amp["label"], "LD_UMBRAL", contacto="LD_AI", um_on=800, um_off=700)
    E.linea(1000, um["label"], "LD_COIL", label="Q4")
    s = Simulator(d); _ciclos(s, 8)
    assert s.dev_etapa[logo["id"]][3], "AQ = 500·2 - 100 = 900 > 800: el umbral conecta"
    w["pesom"] = 1000.0; _ciclos(s, 6)                               # 200·2 - 100 = 300 <= 700
    assert not s.dev_etapa[logo["id"]][3]
    from devices.logo_bloques import texto_amplificador
    assert texto_amplificador(s, amp) == ("Ax 200", "AQ 300")
    ai = hoja.add_comp("LD_AI", 160, 1100)
    assert amp["label"] in d.opciones_programa("LD_AI", ai), "el amplificador se asigna a contactos analógicos"
    assert amp["label"] not in d.opciones_programa("LD_NO"), "no a los contactos normales"
    assert amp["label"] not in d.opciones_programa("LD_NC")
    assert um["label"] in d.opciones_programa("LD_NO"), "el umbral sí (su salida es normal)"
    assert (240, 800) not in hoja.redes_analogicas()[0] and (280, 800) in hoja.redes_analogicas()[0]


def test_contactos_instruccion_aritmetica_ejemplos_del_manual():
    from devices.logo_bloques import calcula_mate
    assert calcula_mate([12, 6, 3, 1], ["+", "/", "-"], ["M", "H", "L"])[0] == 13, "[12 + (6 / 3)] - 1"
    assert calcula_mate([2, 3, 1, 4], ["+", "*", "+"], ["L", "M", "H"])[0] == 17, "2 + [3 * (1 + 4)]"
    assert calcula_mate([100, 25, 2, 1], ["-", "/", "+"], ["H", "L", "M"])[0] == 25, "(100 - 25) / [2 + 1]"
    assert calcula_mate([10, 2, 3, 4], ["-", "-", "-"], ["H", "H", "H"])[0] == 1, "a igual prioridad, de izquierda a derecha"
    assert calcula_mate([7, 2, 0, 0], ["/", "+", "+"], ["H", "M", "L"])[0] == 4, "7 / 2 = 3,5 se redondea a 4"
    assert calcula_mate([5, 0, 0, 0], ["/", "+", "+"], ["H", "M", "L"]) == (32767, True, False), "división por cero"
    assert calcula_mate([30000, 3, 0, 0], ["*", "+", "+"], ["H", "M", "L"]) == (32767, False, True), "desbordamiento positivo"
    assert calcula_mate([-30000, 3, 0, 0], ["*", "+", "+"], ["H", "M", "L"]) == (-32768, False, True), "y negativo"


def test_contactos_instruccion_aritmetica_en_el_programa():
    from sim import Simulator
    from devices import pesaje as P
    from devices.logo_bloques import texto_mate
    from model import term_points, term_names
    d, s, comp = _ejemplo()
    logo = comp("LOGO8"); logo["ai"] = 2
    esq, hoja = d.sheets[0], d.sheets[1]
    w = esq.add_comp(P.TYPE, 3000, 300, label="-A1")
    con_celula(esq, w)
    w.update(pesom=2500.0, cel0=0.0, celk=1.0, w_un=1, w_bi=0, w_aos=1, w_aot=1)       # 5 V = 500
    pt = lambda c, n: term_points(c)[term_names(c).index(n)]
    for a, b in ((pt(w, "20"), pt(logo, "L1")), (pt(w, "19"), pt(logo, "N")), (pt(w, "10"), pt(logo, "I7")), (pt(w, "9"), pt(logo, "N"))):
        esq.add_wire(*a, *b)
    # y = 800: AI1 -> amplificador (A = 2: 1000); y = 880: En (I1) -> instrucción V1 = amplificador, V2 = 50, "+" (H); y = 980: AQ -> umbral
    E = Escalera(hoja)
    amp = E.linea(800, "AI1", "LD_AMP", contacto="LD_AI", um_a=2.0)
    mate = E.linea(880, "I1", "LD_MATE", ma_v=[amp["label"], 50, 0, 0], ma_op=["+", "+", "+"], ma_pr=["H", "M", "L"])
    um = E.linea(980, mate["label"], "LD_UMBRAL", contacto="LD_AI", um_on=1000, um_off=900)
    E.linea(1080, um["label"], "LD_COIL", label="Q4")
    s = Simulator(d); _ciclos(s, 8)
    assert not s.dev_etapa[logo["id"]][3], "sin En (I1) la instrucción da 0"
    assert texto_mate(s, mate) == "AQ 0"
    s.press(comp("PB_NO")["id"]); _ciclos(s, 8)
    assert texto_mate(s, mate) == "AQ 1050", "AQ = 1000 + 50"
    assert s.dev_etapa[logo["id"]][3], "1050 > 1000: el umbral conecta"
    mate["ma_v"] = [amp["label"], 50, 0, 0]; mate["ma_qen"] = 1
    s.release(comp("PB_NO")["id"]); _ciclos(s, 8)
    assert texto_mate(s, mate) == "AQ 1050", "con Qen→0 = 1 conserva el valor al perder En"
    mate.pop("ma_qen"); _ciclos(s, 8)
    assert texto_mate(s, mate) == "AQ 0"
    assert mate["label"] in d.opciones_programa("LD_AI", hoja.add_comp("LD_AI", 160, 1180))
    assert mate["label"] not in d.opciones_programa("LD_NO")


def test_contactos_error_de_la_instruccion_aritmetica_logica():
    from devices.logo_bloques import calcula_mate, _error_mate, _mate
    assert calcula_mate([10, 0, 0, 0], ["/", "+", "+"], ["H", "M", "L"])[1:] == (True, False), "10 / 0: división por cero"
    assert calcula_mate([30000, 30000, 0, 0], ["+", "+", "+"], ["H", "M", "L"])[1:] == (False, True), "desbordamiento"
    zd, of = {"zd": True, "of": False}, {"zd": False, "of": True}
    ok = {"zd": False, "of": False}
    for modo, ve_zd, ve_of in (("ZD", True, False), ("OF", False, True), ("ZD/OF", True, True)):
        c = {"em_err": modo}
        for origen, esperado in ((zd, ve_zd), (of, ve_of)):
            st = {}
            _error_mate(c, st, True, False, origen)
            assert st["out"] == esperado, (modo, origen)
    c, st = {"em_err": "ZD/OF"}, {}                                  # sin AutoRst se queda hasta R
    _error_mate(c, st, True, False, zd); _error_mate(c, st, True, False, ok)
    assert st["out"], "el error ya pasó pero Q sigue"
    _error_mate(c, st, True, True, ok)
    assert not st["out"], "R apaga Q"
    c["em_auto"] = 1                                                  # con AutoRst sigue al error de cada ejecución
    _error_mate(c, st, True, False, zd); assert st["out"]
    _error_mate(c, st, True, False, ok); assert not st["out"]
    _error_mate(c, st, False, False, zd); assert not st["out"], "sin En no mira el error"
    _error_mate(c, st, True, False, None); assert not st["out"], "sin instrucción referenciada"
    m, sm = {"ma_v": [10, 0, 0, 0], "ma_op": ["/", "+", "+"]}, {}
    _mate(m, sm, True, {}); assert sm["zd"]
    _mate(m, sm, False, {}); assert not sm["zd"] and not sm["of"], "sin En se borran los indicadores"


def test_contactos_error_de_la_instruccion_aritmetica_en_el_programa():
    from sim import Simulator
    from devices.logo_bloques import texto_error_mate
    d, s, comp = _ejemplo()
    logo, hoja = comp("LOGO8"), d.sheets[1]
    E = Escalera(hoja)
    mate = E.linea(880, "I1", "LD_MATE", ma_v=[10, 0, 0, 0], ma_op=["/", "+", "+"], ma_pr=["H", "M", "L"])        # 10 / 0
    E.fila(980, "I1")                                                                                           # En
    E.fila(1020, "I1", "LD_NC")                                                                                 # R: con I1 sin pulsar
    err = E.bloque("LD_ERRMATE", 980, em_ref=mate["label"], em_err="ZD")
    E.linea(1080, err["label"], "LD_COIL", label="Q4")
    assert texto_error_mate(None, err) == f"→ {mate['label']}"
    s = Simulator(d); _ciclos(s, 6)
    assert not s.dev_etapa[logo["id"]][3]
    s.press(comp("PB_NO")["id"]); _ciclos(s, 6)
    assert s.dev_etapa[logo["id"]][3], "10 / 0 con En: se detecta la división por cero"
    err["em_err"] = "OF"; _ciclos(s, 6)
    assert s.dev_etapa[logo["id"]][3], "sin AutoRst, Q sigue activa hasta R"
    s.release(comp("PB_NO")["id"]); _ciclos(s, 6)
    assert not s.dev_etapa[logo["id"]][3], "R (NC de I1) apaga Q"
    assert err["label"] in d.opciones_programa("LD_NO") and err["label"] not in d.opciones_programa("LD_AI", hoja.add_comp("LD_AI", 160, 1180))


def test_contactos_comparador_y_vigilancia_logica():
    from devices.logo_bloques import _comparador, _vigilancia
    c, st = dict(um_a=1.0, um_b=0, um_on=300, um_off=100), {}
    for ax, ay, esperado, dif in ((500, 100, True, 400), (400, 200, True, 200), (300, 250, False, 50), (None, 10, False, None)):
        _comparador(c, st, ax, ay)
        assert st["out"] is esperado and st["valor"] == dif, (ax, ay, st)
    c = dict(um_a=2.0, um_b=10, um_on=0, um_off=0)                    # (Ax·2+10) - (Ay·2+10) = 2·(Ax - Ay)
    _comparador(c, st, 100, 50)
    assert st["valor"] == 100.0
    v, st = dict(um_a=1.0, um_b=0, vg_d1=50, vg_d2=20), {}
    seq = ((False, 500, False), (True, 500, False), (True, 549, False), (True, 551, True), (True, 500, False), (True, 479, True),
           (True, 480, False), (False, 700, False), (True, 700, False), (True, 751, True), (False, 751, False))
    for en, ax, esperado in seq:
        _vigilancia(v, st, en, ax)
        assert st["out"] is esperado, (en, ax, st)
    assert st["aen"] == 700, "el flanco de subida de En guarda Aen"


def test_contactos_comparador_y_vigilancia_en_el_programa():
    from sim import Simulator
    from devices import pesaje as P
    from model import term_points, term_names
    d, s, comp = _ejemplo()
    logo = comp("LOGO8"); logo["ai"] = 2
    esq, hoja = d.sheets[0], d.sheets[1]
    w = esq.add_comp(P.TYPE, 3000, 300, label="-A1")
    con_celula(esq, w)
    w.update(pesom=2500.0, cel0=0.0, celk=1.0, w_un=1, w_bi=0, w_aos=1, w_aot=1)       # 5 V = 500
    pt = lambda c, n: term_points(c)[term_names(c).index(n)]
    for a, b in ((pt(w, "20"), pt(logo, "L1")), (pt(w, "19"), pt(logo, "N")), (pt(w, "10"), pt(logo, "I7")), (pt(w, "9"), pt(logo, "N"))):
        esq.add_wire(*a, *b)
    # comparador: Ax = AI1 (500), Ay = amplificador (A = 0,2: 100) -> Δ = 400 > On = 300 -> Q3
    E = Escalera(hoja)
    E.fila(800, "AI1", "LD_AI", hasta=780)
    amp = E.bloque("LD_AMP", 940, um_a=0.2)
    E.fila(860, "AI1", "LD_AI", hasta=940)
    cmp_ = E.bloque("LD_COMP", 780, um_on=300, um_off=100)          # Ax en (280, 780), Ay en (280, 820)
    E.fila(1000, amp["label"], "LD_AI", hasta=820)
    E.linea(1060, cmp_["label"], "LD_COIL", label="Q3")
    s = Simulator(d); _ciclos(s, 10)
    assert s.dev_etapa[logo["id"]][2], "Δ = 500 - 100 = 400 > 300: el comparador conecta"
    assert s.potential(term_points(cmp_)[0], 1) == "AN" and s.potential(term_points(cmp_)[1], 1) == "AN"
    w["pesom"] = 1000.0; _ciclos(s, 6)                                   # AI1 = 200 -> amplificador 40 -> Δ = 160, entre Off y On: mantiene
    assert s.dev_etapa[logo["id"]][2]
    w["pesom"] = 500.0; _ciclos(s, 6)                                    # 100 y 20 -> Δ = 80 <= 100
    assert not s.dev_etapa[logo["id"]][2]


def test_contactos_umbrales_con_referencia_y_tipo_en_la_lista():
    from devices.logo_bloques import _umbral, _comparador, _vigilancia
    from model import TIMER_PARAMS, UMBRALES_REFERENCIABLES
    assert [x for f, x in TIMER_PARAMS["LD_VIGILA"] if f.startswith("vg")] == ["Umbral 1 (superior)", "Umbral 2 (inferior)"]
    assert set(UMBRALES_REFERENCIABLES) == {"um_on", "um_off", "vg_d1", "vg_d2", "rp_l1", "rp_l2", "mm_modo"}
    ref = {"AQ1": 600, "AQ2": 400}
    c, st = dict(um_a=1.0, um_b=0, um_on="AQ1", um_off="AQ2"), {}            # On = 600, Off = 400
    for ax, esperado in ((700, True), (500, True), (400, False), (500, False), (601, True)):
        _umbral(c, st, ax, ref)
        assert st["out"] is esperado, (ax, st)
    ref["AQ1"] = 800
    _umbral(c, st, 700, ref)
    assert st["out"] is True, "entre Off y On mantiene"
    _comparador(dict(um_a=1.0, um_b=0, um_on="AQ1", um_off=0), st, 500, 100, {"AQ1": 300})
    assert st["out"] is True and st["on"] == 300
    _comparador(dict(um_a=1.0, um_b=0, um_on="AQ1", um_off=0), st, 500, 100, {})      # referencia sin salida: vale 0
    assert st["on"] == 0
    v, st = dict(um_a=1.0, um_b=0, vg_d1="AQ1", vg_d2="AQ2"), {}
    _vigilancia(v, st, True, 500, {"AQ1": 50, "AQ2": 20})
    _vigilancia(v, st, True, 549, {"AQ1": 50, "AQ2": 20}); assert not st["out"]
    _vigilancia(v, st, True, 551, {"AQ1": 50, "AQ2": 20}); assert st["out"]
    _vigilancia(v, st, True, 479, {"AQ1": 50, "AQ2": 20}); assert st["out"]
    _vigilancia(v, st, True, 479, {"AQ1": 50, "AQ2": 25}); assert not st["out"], "la referencia cambia el margen"
    d, s, comp = _ejemplo()
    sf = d.sheets[1].add_comp("LD_COMP", 320, 800)
    amp = d.sheets[1].add_comp("LD_AMP", 320, 900)
    nom = d.nombres_asignacion()
    assert nom[sf["label"]] == "(Comparador analógico)" and nom[amp["label"]] == "(Amplificador analógico)", nom
    assert "(Tecla)" in nom.values() and "(Arranque)" in nom.values()


def test_contactos_umbral_diferencial():
    from devices.logo_bloques import _umbral
    from model import TIMER_PARAMS
    assert [f for f, _ in TIMER_PARAMS["LD_DIFUM"]] == ["um_a", "um_b", "um_on", "um_dif"]
    c, st = dict(type="LD_DIFUM", um_a=1.0, um_b=0, um_on=600, um_dif=-200), {}          # Off = 400
    for ax, esperado in ((700, True), (500, True), (400, False), (500, False), (601, True)):
        _umbral(c, st, ax)
        assert st["out"] is esperado, (ax, st)
    c.update(um_on=300, um_dif=400)                                                      # Off = 700: activo entre On y Off
    for ax, esperado in ((200, False), (300, True), (699, True), (700, False)):
        _umbral(c, st, ax)
        assert st["out"] is esperado, (ax, st)
    d, s, comp = _ejemplo()
    b = d.sheets[1].add_comp("LD_DIFUM", 320, 800)
    assert b["label"].startswith("SF") and d.nombres_asignacion()[b["label"]] == "(Conmutador analógico de valor umbral diferencial)"


def test_contactos_multiplexor_analogico():
    from devices.logo_bloques import _mux
    from model import TIPOS_CPU
    c, st = dict(ma_v=[10, "AQ9", -5, 99999]), {}
    ref = {"AQ9": 123}
    casos = ((True, 0, 0, 10), (True, 0, 1, 123), (True, 1, 0, -5), (True, 1, 1, 32767), (False, 1, 1, 0), (True, 0, 0, 10))
    for en, s1, s2, esperado in casos:
        assert _mux(c, st, en, s1, s2, ref) == esperado == st["aq"], (en, s1, s2, st)
    assert _mux(c, st, True, 0, 1, {}) == 0, "referencia sin señal: 0"
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    m = hoja.add_comp("LD_MUX", 320, 800)
    assert len(m["label"]) and d.nombres_asignacion()[m["label"]] == "(Multiplexor analógico)"
    assert m["label"] in d.opciones_programa("LD_AI"), "su salida es analógica"
    assert m["label"] not in d.opciones_programa("LD_NO"), "y no se asigna a contactos normales"


def test_contactos_multiplexor_analogico_en_el_programa():
    d, s, comp = _ejemplo()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    hoja = d.sheets[1]
    E = Escalera(hoja)
    E.fila(780)                                                 # En
    mux = E.linea(800, "I1", "LD_MUX", terminal=1, ma_v=[300, 0, 700, 0])        # S1 (I1); S2 sin conectar: 0
    um = E.linea(900, mux["label"], "LD_UMBRAL", contacto="LD_AI", um_on=500, um_off=400)
    E.linea(1000, um["label"], "LD_COIL", label="Q4")
    from sim import Simulator
    from devices.logo_bloques import texto_mate
    s = Simulator(d); _ciclos(s, 6)
    assert not s.dev_etapa[logo["id"]][3] and texto_mate(s, mux) == "AQ 300", "S1 = 0 y S2 = 0: V1 = 300 <= 400"
    s.press(boton["id"]); _ciclos(s, 6)
    assert s.dev_etapa[logo["id"]][3] and texto_mate(s, mux) == "AQ 700", "S1 = 1 y S2 = 0: V3 = 700 > 500"


def test_contactos_rampa_analogica():
    from devices.logo_bloques import _rampa
    c = dict(um_a=1.0, um_b=0, rp_rate=100, rp_max=1000, rp_st=20, rp_l1=500, rp_l2="AQ9")
    st, ref = {}, {"AQ9": 300}
    paso = lambda en, sel, stop: (_rampa(c, st, en, sel, stop, 0.1, ref), st["aq"])[1]
    assert paso(False, False, False) == 0
    assert paso(True, False, False) == 20, "arranque: StSp + B durante 100 ms"
    valores = [paso(True, False, False) for _ in range(5)]
    assert valores == [30, 40, 50, 60, 70], valores
    for _ in range(60):
        paso(True, False, False)
    assert st["aq"] == 500, "se detiene en el nivel 1"
    for _ in range(30):
        paso(True, True, False)                                           # Sel = 1: baja al nivel 2 (referencia 300)
    assert st["aq"] == 300
    c["rp_l1"] = 5000
    for _ in range(80):
        paso(True, False, False)
    assert st["aq"] == 1000, "sin pasar del valor máximo"
    for _ in range(200):
        paso(True, False, True)                                           # St: baja hasta B + StSp y vuelve a 0
        if st.get("bloq"):
            break
    assert st["aq"] == 0 and st["bloq"]
    assert paso(True, False, False) == 0, "sin reiniciar con St y En a 1"
    paso(False, False, True); assert st["bloq"]
    paso(False, False, False); assert not st["bloq"]
    assert paso(True, False, False) == 20, "St y En a 0: arranca de nuevo"
    assert paso(False, False, False) == 0, "En = 0: AQ = 0"
    c.update(um_a=2.0, um_b=100, rp_st=0, rp_l1=500)                                  # AQ = (nivel - B) / A
    st.clear()
    for _ in range(60):
        paso(True, False, False)
    assert st["nivel"] == 500 and st["aq"] == 200


def test_contactos_rampa_analogica_en_el_programa():
    d, s, comp = _ejemplo()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    hoja = d.sheets[1]
    E = Escalera(hoja)
    E.fila(780)
    r = E.bloque("LD_RAMPA", 780, rp_rate=1000, rp_st=0, rp_l1=600, rp_max=1000)       # En siempre a 1; Sel y St sin conectar
    um = E.linea(900, r["label"], "LD_UMBRAL", contacto="LD_AI", um_on=500, um_off=400)
    E.linea(1000, um["label"], "LD_COIL", label="Q4")
    from sim import Simulator
    from devices.logo_bloques import texto_mate
    s = Simulator(d); _ciclos(s, 2)
    assert not s.dev_etapa[logo["id"]][3]
    _ciclos(s, 12)
    assert texto_mate(s, r) == "AQ 600" and s.dev_etapa[logo["id"]][3], "la rampa llega a 600 y el umbral conecta"
    assert r["label"] in d.opciones_programa("LD_AI") and r["label"] not in d.opciones_programa("LD_NO")


def test_contactos_pwm_ejemplos_del_manual():
    from devices.logo_bloques import _pwm
    def secuencia(c, ax, n):
        st, res = {}, []
        for _ in range(n):
            _pwm(c, st, True, ax, 0.1)
            res.append(int(st["out"]))
        return res
    c = dict(um_a=1.0, um_b=0, pw_min=0, pw_max=1000, delay=4.0)
    assert secuencia(c, 500, 80) == ([1] * 20 + [0] * 20) * 2, "ejemplo 1: 2 s a 1, 2 s a 0"
    c["delay"] = 10.0
    assert secuencia(c, 300, 200) == ([1] * 30 + [0] * 70) * 2, "ejemplo 2: 3 s a 1, 7 s a 0"
    assert set(secuencia(c, -50, 50)) == {0} and set(secuencia(c, 2000, 50)) == {1}, "fuera de rango: siempre 0 o siempre 1"
    st = {}
    _pwm(c, st, False, 300, 0.1)
    assert not st["out"], "con En = 0, Q = 0"
    c.update(um_a=2.0, um_b=-100, delay=1.0)                                          # (Ax·2 - 100) = 500 para Ax = 300
    assert sum(secuencia(c, 300, 10)) == 5
    st = {}
    _pwm(c, st, True, None, 0.1)
    assert not st["out"], "sin señal en Ax, Q = 0"


def test_contactos_pwm_en_el_programa():
    d, s, comp = _ejemplo()
    logo = comp("LOGO8")
    hoja = d.sheets[1]
    E = Escalera(hoja)
    E.fila(780)
    mux = E.bloque("LD_MUX", 780, ma_v=[250, 0, 0, 0])                                   # Ax = 250 de 1000: un 25 % del periodo
    E.fila(880)
    E.fila(900, mux["label"], "LD_AI", hasta=920)
    pw = E.bloque("LD_PWM", 880, delay=2.0)
    E.linea(1000, pw["label"], "LD_COIL", label="Q4")
    from sim import Simulator
    from devices.logo_bloques import texto_pwm
    s = Simulator(d)
    estados = []
    for _ in range(40):
        s.step(0.1)
        estados.append(s.dev_etapa[logo["id"]][3])
    assert any(estados) and not all(estados), "Q4 sigue al PWM: se enciende y se apaga"
    assert 0.15 < sum(estados[10:]) / len(estados[10:]) < 0.35, "un 25 % del tiempo"
    assert texto_pwm(s, pw)[1] == "25 %"
    assert pw["label"] in d.opciones_programa("LD_NO") and pw["label"] not in d.opciones_programa("LD_AI")


def test_contactos_filtro_maxmin_y_valor_medio():
    from devices.logo_bloques import _filtro, _maxmin, _medio
    c, st = dict(fl_n=8), {}
    for _ in range(8):
        _filtro(c, st, 100)
    assert st["aq"] == 100
    for _ in range(4):
        _filtro(c, st, 500)
    assert st["aq"] == 300, "media móvil de 8 muestras: 4 de 100 y 4 de 500"
    for _ in range(8):
        _filtro(c, st, 500)
    assert st["aq"] == 500
    c["fl_n"] = 20                                                      # solo 8, 16, 32, 64, 128 o 256
    for _ in range(300):
        _filtro(c, st, 0)
    assert st["aq"] == 0 and len(st["muestras"]) == 16
    _filtro(c, st, None)
    assert st["aq"] is None, "sin señal, sin salida"
    # Máx./Mín.
    for modo, s1, esperado in ((0, 0, 100), (1, 0, 900), (2, 0, 100), (2, 1, 900), (3, 0, 400)):
        c, st = dict(mm_modo=modo, mm_rst=0), {}
        for ax in (500, 100, 900, 400):
            _maxmin(c, st, True, s1, ax)
        assert st["aq"] == esperado, (modo, s1, st)
    c, st = dict(mm_modo="AQ1", mm_rst=0), {}                           # el modo, de otro bloque analógico
    for ax in (500, 100, 900):
        _maxmin(c, st, True, 0, ax, {"AQ1": 1})
    assert st["aq"] == 900
    _maxmin(c, st, True, 0, 500, {"AQ1": 0})
    assert st["aq"] == 100
    _maxmin(c, st, True, 0, 500, {"AQ1": 7})
    assert st["aq"] == 500, "se limita a 3: valor de Ax"
    c, st = dict(mm_modo=3, mm_rst=0), {"aq": 400}
    _maxmin(c, st, False, 0, 50)
    assert st["aq"] == 400, "ERst = 0 y En = 0: conserva AQ"
    c["mm_rst"] = 1
    _maxmin(c, st, False, 0, 50)
    assert st["aq"] == 0 and st["mn"] is None, "ERst = 1 y En = 0: AQ = 0 y se borran los valores"
    # valor medio: St = 1 s con Sn = 10 muestras (una cada 0,1 s)
    c, st = dict(av_t=1, av_n=10), {}
    for ax in (100, 200, 300):
        _medio(c, st, True, False, ax, 0.1)
    assert st["aq"] == 200
    _medio(c, st, False, False, 900, 0.1)
    assert st["aq"] == 200, "con En = 0 conserva AQ"
    _medio(c, st, True, True, 900, 0.1)
    assert st["aq"] == 0 and not st["muestras"], "R = 1 lo pone a 0"
    for _ in range(30):
        _medio(c, st, True, False, 500, 0.1)
    assert st["aq"] == 500
    _medio(dict(av_t=1, av_n=10), st2 := {}, True, False, 700, 1.0)
    assert st2["aq"] == 700, "varias muestras en un mismo ciclo"


def test_contactos_filtro_maxmin_y_valor_medio_en_el_programa():
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    from model import TYPES
    for k in ("LD_FILTRO", "LD_MAXMIN", "LD_MEDIO"):
        b = hoja.add_comp(k, 320, 800 + 200 * ("LD_FILTRO", "LD_MAXMIN", "LD_MEDIO").index(k))
        assert TYPES[k]["ladder_analogico"] and d.nombres_asignacion()[b["label"]] == f"({TYPES[k]['name']})"
        assert b["label"] in d.opciones_programa("LD_AI") and b["label"] not in d.opciones_programa("LD_NO")
    from sim import Simulator
    from devices.logo_bloques import texto_salida_analogica
    mux = hoja.add_comp("LD_MUX", 560, 600); mux["ma_v"] = [400, 0, 0, 0]
    fl = hoja.add_comp("LD_FILTRO", 320, 500)
    E = Escalera(hoja)
    E.cable((80, 580), (520, 580))
    E.fila(700, mux["label"], "LD_AI", hasta=480)
    s = Simulator(d)
    for _ in range(12):
        s.step(0.1)
    assert texto_salida_analogica(s, fl) == ["Ax 400", "AQ 400"], texto_salida_analogica(s, fl)


def test_contactos_salida_invertida():
    d, s, comp = _ejemplo()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    hoja = d.sheets[1]
    qi = Escalera(hoja).linea(500, "I1", "LD_QINV", label="Q2")
    from sim import Simulator
    s = Simulator(d); _ciclos(s, 3)
    assert s.dev_etapa[logo["id"]] == (False, True, False, False), "sin corriente, la salida invertida Q2 está activa (Q1 no)"
    s.press(boton["id"]); _ciclos(s, 3)
    assert s.dev_etapa[logo["id"]] == (True, False, False, False), "con corriente se apaga"
    assert "Q2" not in d.opciones_programa("LD_COIL"), "cada salida admite una sola bobina, directa o invertida"
    assert "Q2" in d.opciones_programa("LD_NO") and "Q2" in d.opciones_programa("LD_QINV", qi)
    # sin conectar no se activa
    hoja.add_comp("LD_QINV", 320, 700, label="Q3")
    s = Simulator(d); _ciclos(s, 3)
    assert not s.dev_etapa[logo["id"]][2]


def test_contactos_salida_analogica():
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    mux = hoja.add_comp("LD_MUX", 560, 600); mux["ma_v"] = [640, 0, 0, 0]
    E = Escalera(hoja)
    E.cable((80, 580), (520, 580))
    E.fila(700, mux["label"], "LD_AI", hasta=500)
    aq = E.bloque("LD_AQ", 500, label="AQ1")
    assert d.opciones_programa("LD_AQ", aq) == [], "AQ1 y AQ2 solo existen con un módulo de salidas analógicas"
    d.sheets[0].add_comp("LOGO_AM2", 3000, 300)
    assert d.opciones_programa("LD_AQ", aq) == ["AQ1", "AQ2"] and d.opciones_programa("LD_AQ") == ["AQ2"], "una sola salida analógica por AQ"
    assert (280, 500) in hoja.redes_analogicas()[0], "su entrada es analógica"
    from sim import Simulator
    s = Simulator(d); _ciclos(s, 4)
    assert s.dev_state and next(v["tim"][aq["id"]]["ax"] for v in s.dev_state.values() if aq["id"] in v["tim"]) == 640
    assert s.ladder_estado[aq["id"]]


def test_contactos_bits_de_memoria_con_bloques_analogicos_en_la_hoja():
    """Con un multiplexor o una instrucción aritmética en la hoja, los bits de memoria seguían bien (un bucle machacaba su lista)."""
    d, s, comp = _ejemplo()
    logo = comp("LOGO8")
    hoja = d.sheets[1]
    hoja.add_comp("LD_MUX", 560, 900)
    hoja.add_comp("LD_MATE", 560, 1100)
    E = Escalera(hoja)
    E.fila(500)
    E.bloque("LD_COIL", 500, label="M1")
    from sim import Simulator
    s = Simulator(d); _ciclos(s, 4)
    m = s.dev_state[logo["id"]]["m"]
    assert isinstance(m, list) and len(m) == 64 and m[0] is True and not any(m[1:]), m


def ejecutar(solo=None):
    for nombre, f in sorted(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")


def test_contactos_error_de_la_instruccion_aritmetica_simbolo():
    from sim import Simulator
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    mate = hoja.add_comp("LD_MATE", 320, 900)
    err = hoja.add_comp("LD_ERRMATE", 320, 1000)
    assert _dibuja(err, None), "sin simular"
    err["em_ref"] = mate["label"]
    s = Simulator(d)
    s.state_ok = True
    assert _dibuja(err, s), "simulando, con la instrucción referenciada"
