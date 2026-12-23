import os
"""Pruebas de la hoja GRAFCET (sin interfaz): condiciones de transición, componentes, ratón, propiedades y guardado.
Ejecutar: python tests/test_grafcet.py (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import export
import grafcet
import symbols
from _panel_comun import _panel_de_pega
from model import Document, SHEET_KINDS, TYPES
from mouse import MouseMixin
from sim import Simulator


def _hoja():
    d = Document()
    d.add_sheet("GRAFCET")
    s = d.sheets[-1]
    s.kind = "grafcet"
    return d, s


def _valor(**vals):
    return lambda n: vals.get(n, False)


def test_condiciones_respetan_el_orden_de_los_operadores_y_los_parentesis():
    ev = lambda t, **v: grafcet.evalua(grafcet.analiza(t), _valor(**v))
    assert ev("I1 + I2 * I3", I1=True) and not ev("I1 + I2 * I3", I2=True), "* manda sobre +"
    assert not ev("(I1 + I2) * I3", I1=True) and ev("(I1 + I2) * I3", I2=True, I3=True), "los paréntesis cambian el orden"
    assert ev("!I1 * M2", M2=True) and not ev("!(I1 * M2)", I1=True, M2=True) and ev("!(I1 * M2)", I1=True), "! solo afecta a lo que tiene pegado"
    assert ev("!!I1", I1=True) and ev("1") and not ev("0")
    assert ev("M1 * !X2 + Q3", M1=True) and ev("m1*!x2", M1=True), "mayúsculas o minúsculas, con o sin espacios"
    tmp = grafcet.analiza("T1#3s * I1")
    assert grafcet.evalua(tmp, _valor(I1=True), lambda n: 3.0) and not grafcet.evalua(tmp, _valor(I1=True), lambda n: 2.9)
    assert not grafcet.evalua(tmp, _valor(I1=True)), "sin temporizadores el tiempo no se cumple"
    assert grafcet.analiza("T2#500ms") == ("tmp", "T2", 0.5) and grafcet.analiza("t1#2,5S") == ("tmp", "T1", 2.5)
    assert grafcet.a_texto(grafcet.analiza("T1#3s+!I1")) == "T1#3s + !I1" and grafcet.operandos(tmp) == ["T1", "I1"]
    assert grafcet.a_texto(grafcet.analiza("I1+I2*I3")) == "I1 + I2 * I3"
    assert grafcet.a_texto(grafcet.analiza("((I1+I2))*!(M1+M2)")) == "(I1 + I2) * !(M1 + M2)"
    assert grafcet.operandos(grafcet.analiza("I2*(I1+I2)*!M4*1")) == ["I2", "I1", "M4"]


def test_condiciones_mal_escritas_dan_un_mensaje_claro():
    casos = {"(I1": "paréntesis", "I1)": "sin abrir", "()": "vacío", "I1 I2": "falta un operador", "I1 +": "falta un operando", "I1 ** I2": "falta el operando",
             "T1": "necesita su tiempo", "T1#": "no es un tiempo", "T1#3x": "no es un tiempo", "T0#3s": "no es un tiempo", "A1": "no es un operando", "I0": "no es un operando", "I": "no es un operando", "I1$": "no permitido", "2": "constantes"}
    for texto, trozo in casos.items():
        msg = grafcet.error(texto)
        assert msg and trozo in msg.lower(), (texto, msg)
    assert grafcet.error("") is None and grafcet.analiza("   ") is None, "una condición vacía no es un error"
    assert grafcet.error("(I1 + !M2) * (T1#3s + Q3)") is None


def test_condiciones_se_comprueban_contra_el_proyecto():
    d, s = _hoja()
    s.add_comp("GR_INIT", 100, 100)
    s.add_comp("GR_TIMER", 300, 100)
    ctx = grafcet.contexto(d)
    assert grafcet.revisa("I1 * T1#2s * X1", ctx) is None
    assert grafcet.revisa("T16#1s", ctx) is None and "T16" in grafcet.revisa("T17#1s", ctx) and "X7" in grafcet.revisa("X7", ctx)
    assert "8 entradas" in grafcet.revisa("I9", ctx) and "4 salidas" in grafcet.revisa("Q5", ctx) and "M64" in grafcet.revisa("M65", ctx)
    d.sheets[0].add_comp("LOGO_EXP", 100, 100, label="-PLC2")
    assert grafcet.revisa("I9 + Q5", grafcet.contexto(d)) is None, "con el módulo de ampliación hay I9..I12 y Q5..Q8"


def test_hoja_grafcet_numera_las_etapas_y_los_temporizadores_sin_repetir():
    d, s = _hoja()
    assert "grafcet" in SHEET_KINDS and not s.en_indice
    a, b, c = s.add_comp("GR_INIT", 100, 100), s.add_comp("GR_STEP", 100, 200), s.add_comp("GR_STEP", 100, 300)
    assert (a["label"], b["label"], c["label"]) == ("1", "2", "3")
    b["label"] = "7"
    assert s.add_comp("GR_STEP", 100, 400)["label"] == "2", "el primer número libre"
    t1, t2 = s.add_comp("GR_TIMER", 300, 100), s.add_comp("GR_TIMER", 300, 200)
    assert (t1["label"], t2["label"]) == ("T1", "T2")
    assert s.add_comp("GR_TRANS", 100, 150)["label"] == "" and s.add_comp("GR_ACTION", 300, 300)["label"] == "Q1"
    assert len(TYPES["GR_STEP"]["terms"]) == 3, "arriba, abajo y el enlace de las acciones a la derecha"


def test_hoja_grafcet_se_guarda_y_no_se_simula():
    d, s = _hoja()
    s.add_comp("GR_INIT", 100, 100)
    t = s.add_comp("GR_TRANS", 100, 160)
    t["cond"] = "I1 * !M2"
    s.add_comp("GR_ACTION", 300, 100, label="M3")
    d2 = Document()
    d2.loads(d.dumps())
    g = d2.sheets[-1]
    assert g.kind == "grafcet" and [c["type"] for c in g.comps] == ["GR_INIT", "GR_TRANS", "GR_ACTION"]
    assert g.comps[1]["cond"] == "I1 * !M2" and g.comps[2]["label"] == "M3"
    assert g.simulada_en("grafcet") and d2.lenguajes_simulados() == ["grafcet"], "«Simular hoja» está marcada por omisión"
    g.simular = False
    assert not g.simulada_en() and d2.lenguajes_simulados() == []
    d3 = Document()
    d3.loads(d2.dumps())
    assert d3.sheets[-1].simular is False, "«Simular hoja» desmarcada se guarda"
    Simulator(d2)


def test_acciones_ofrecen_salidas_y_memorias_libres():
    d, s = _hoja()
    a = s.add_comp("GR_ACTION", 300, 100)
    op = d.opciones_programa("GR_ACTION", a)
    assert "Q1" in op and "M1" in op and "M8" not in op and "I1" not in op and "Q5" not in op
    h = d.sheets[0]
    h.kind = "contactos"
    h.add_comp("LD_COIL", 100, 100, label="Q2")
    h.add_comp("LD_COIL", 100, 200, label="M4")
    op = d.opciones_programa("GR_ACTION", a)
    assert "Q2" in op and "M4" in op and "M8" not in op, "el GRAFCET es independiente: también se ofrecen las que ya tienen bobina de contactos"
    h.add_comp("LD_COIL", 100, 300, label="Q1")
    assert "Q1" in d.opciones_programa("GR_ACTION", a) and "Q2" not in d.opciones_programa("LD_COIL", h.add_comp("LD_COIL", 100, 400, label="Q3")), \
        "y las bobinas de contactos siguen sin repetirse entre ellas"


def test_simbolos_grafcet_dibujan_su_texto_y_marcan_los_errores():
    d, s = _hoja()
    etapa, ini = s.add_comp("GR_STEP", 100, 100), s.add_comp("GR_INIT", 100, 200)
    tr, tmp, ac = s.add_comp("GR_TRANS", 100, 160), s.add_comp("GR_TIMER", 300, 100), s.add_comp("GR_ACTION", 300, 200)
    ac["label"], tr["cond"] = "Q2", "I1 * (M1 + I2"
    R = export.Recorder()
    for c in (etapa, ini, tr, tmp, ac):
        symbols.draw_component(R, c, w2s=lambda a, b: (a, b), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
    textos = [i["text"] for i in R.items if i["k"] == "text"]
    for esperado in ("1", "T1", "T", "Q2", "I1 * (M1 + I2"):
        assert esperado in textos, (esperado, textos)
    rojo = [i for i in R.items if i["k"] == "text" and i["text"] == "I1 * (M1 + I2"]
    assert rojo and rojo[0]["color"] != (0, 0, 0), "la condición con un paréntesis sin cerrar sale en rojo"
    assert not any(i["k"] == "text" and i["text"].startswith("-") for i in R.items), "sin designación con guion"


def test_un_clic_en_la_condicion_selecciona_la_transicion():
    d, s = _hoja()
    tr = s.add_comp("GR_TRANS", 400, 300)
    fake = type("F", (MouseMixin,), {})()
    fake.project = s
    assert fake.hit_comp(405, 300) is tr and fake.hit_comp(400, 315) is tr
    assert fake.hit_comp(500, 300) is None, "sin condición solo cuenta la propia transición"
    tr["cond"] = "I1 * !M2 + T1#3s"
    assert fake.hit_comp(500, 300) is tr, "con condición escrita, el clic sobre su texto la selecciona"
    assert fake.hit_comp(400 + 40 + 20 * 10, 300) is None


def test_copiar_etapas_y_temporizadores_da_numeros_nuevos_y_conserva_la_condicion():
    d, s = _hoja()
    st, tm, tr = s.add_comp("GR_STEP", 100, 100), s.add_comp("GR_TIMER", 300, 100), s.add_comp("GR_TRANS", 100, 160)
    tr["cond"] = "I3 + X1"
    ac = s.add_comp("GR_ACTION", 300, 200, label="M9")
    copias = [s.paste(s.copy_item(("comp", c["id"])), 0, 300) for c in (st, tm, tr, ac)]
    nuevos = [s.comp_by_id(x[1]) if isinstance(x, tuple) else x for x in copias]
    assert nuevos[0]["label"] == "2" and nuevos[1]["label"] == "T2", "la etapa y el temporizador copiados no repiten número"
    assert nuevos[2]["cond"] == "I3 + X1" and nuevos[3]["label"] == "M9"


def test_panel_de_la_etapa_cambia_su_numero_y_arrastra_las_condiciones():
    panel, app, variables, restaura = _panel_de_pega()
    try:
        d = app.doc
        d.add_sheet("G")
        s = d.sheets[-1]
        s.kind = "grafcet"
        app.project = s
        a, b = s.add_comp("GR_INIT", 100, 100), s.add_comp("GR_STEP", 100, 200)
        t = s.add_comp("GR_TRANS", 100, 150)
        t["cond"] = "X2 * !X20 + I1"
        panel._props_comp(b)
        num = variables[-1]
        num.set("12")
        app.pending_commit()
        assert b["label"] == "12" and t["cond"] == "X12 * !X20 + I1", "las condiciones que usaban X2 pasan a X12 (y no tocan X20)"
        num.set("1")
        app.pending_commit()
        assert b["label"] == "12", "ya hay una etapa 1"
        num.set("abc")
        app.pending_commit()
        assert b["label"] == "12"
    finally:
        restaura()


def test_panel_de_la_transicion_y_de_las_acciones_guarda_lo_escrito():
    panel, app, variables, restaura = _panel_de_pega()
    try:
        d = app.doc
        d.add_sheet("G")
        s = d.sheets[-1]
        s.kind = "grafcet"
        app.project = s
        t = s.add_comp("GR_TRANS", 100, 150)
        panel._props_comp(t)
        variables[-1].set("  I1 * (M2 + !Q3) ")
        app.pending_commit()
        assert t["cond"] == "I1 * (M2 + !Q3)"
        variables[-1].set("")
        app.pending_commit()
        assert "cond" not in t, "vacía no se guarda"
        tm = s.add_comp("GR_TIMER", 300, 100)
        t["cond"] = "T1#3s + T2#1s"
        panel._props_comp(tm)
        cn = s.add_comp("GR_COUNT", 700, 100)
        panel._props_comp(cn)
        variables[-1].set("7")
        app.pending_commit()
        assert cn["valor"] == 7, "el cuadro de valor de la acción de conteo"
        variables[-1].set("x")
        app.pending_commit()
        assert cn["valor"] == 7
        panel._props_comp(s.add_comp("GR_COND", 500, 100))
        cc = s.comps[-1]
        variables[-1].set("I1 + !M2")
        app.pending_commit()
        assert cc["cond"] == "I1 + !M2" and cc["label"] == "Q1", "la condicionada muestra «Activa» y debajo su condición"
        assert "Q1" in d.opciones_programa("GR_TIMER", tm) and "M1" in d.opciones_programa("GR_TIMER", tm), "puede activar salidas y memorias"
    finally:
        restaura()


def _ciclo_de_dos_etapas():
    """Etapa 1 (inicial) -I1-> etapa 2 (Q1 y el temporizador T1) -T1#2s-> etapa 1."""
    d, s = _hoja()
    s.add_comp("GR_INIT", 100, 100)
    s.add_comp("GR_TRANS", 100, 140)["cond"] = "I1"
    s.add_comp("GR_STEP", 100, 180)
    s.add_comp("GR_TRANS", 100, 220)["cond"] = "T1#2s"
    s.add_comp("GR_ACTION", 200, 180, label="Q1")
    s.add_comp("GR_TIMER", 200, 240)
    for a in ((100, 120, 100, 120), (100, 160, 100, 160), (100, 200, 100, 200), (120, 180, 140, 180), (140, 180, 140, 240),
              (100, 240, 100, 270), (100, 270, 40, 270), (40, 270, 40, 60), (40, 60, 100, 60), (100, 60, 100, 80)):
        if a[:2] != a[2:]:
            s.add_wire(*a)
    return d, s


def test_estructura_del_grafcet_sale_de_los_cables():
    from devices.logo_grafcet import estructura
    d, s = _ciclo_de_dos_etapas()
    trans, acciones = estructura(s)
    ids = {c["type"] + c["label"]: c["id"] for c in s.comps if c["type"] != "GR_TRANS"}
    assert [(a, d_) for _, a, d_ in trans] == [([ids["GR_INIT1"]], [ids["GR_STEP2"]]), ([ids["GR_STEP2"]], [ids["GR_INIT1"]])]
    assert sorted(acciones) == sorted([(ids["GR_ACTION" + "Q1"], [ids["GR_STEP2"]], []), (ids["GR_TIMER" + "T1"], [ids["GR_STEP2"]], [])])


def test_el_grafcet_se_ejecuta_con_entradas_temporizador_y_salidas():
    from devices.logo_grafcet import ciclo_grafcet
    d, s = _ciclo_de_dos_etapas()
    sim = Simulator(d)
    tim, q, m = {}, [False] * 8, [False] * 64

    def ciclo(i1, dt=0.1):
        nonlocal q, m
        q, m = ciclo_grafcet(sim, [i1] + [False] * 7, q, dt, tim, m)
        return q[0]
    assert not ciclo(False) and not ciclo(False), "en la etapa inicial la acción de la etapa 2 no actúa"
    assert ciclo(True), "con I1 pasa a la etapa 2 y Q1 se activa en el mismo ciclo"
    n = 0
    while ciclo(False):
        n += 1
        assert n < 30, "T1 tiene que acabar"
    assert 18 <= n <= 21, f"Q1 dura unos 2 s ({n} ciclos de 0,1 s)"
    assert tim["grafcet"]["activas"] == {(d.sheets.index(s), s.comps[0]["id"])}, "después de T1#2s se vuelve a la etapa 1"
    assert not ciclo(False) and not ciclo(False)
    assert ciclo(True), "y vuelve a empezar"


def test_acciones_encadenadas_y_colores_de_la_simulacion():
    from devices.logo_grafcet import ciclo_grafcet
    d, s = _hoja()
    e = s.add_comp("GR_INIT", 100, 100)
    t = s.add_comp("GR_TRANS", 100, 140)
    t["cond"] = "I1"
    e2 = s.add_comp("GR_STEP", 100, 180)
    a1 = s.add_comp("GR_ACTION", 200, 100, label="Q1")
    a2 = s.add_comp("GR_ACTION", 320, 100, label="Q2")          # pegada a la derecha de la primera
    a3 = s.add_comp("GR_TIMER", 440, 100)                        # y esta pegada a la segunda
    a4 = s.add_comp("GR_ACTION", 200, 180, label="Q3")
    s.add_wire(120, 100, 140, 100)                              # la etapa inicial con la primera acción
    s.add_wire(120, 180, 140, 180)
    sim = Simulator(d)
    q, m, tim = [False] * 8, [False] * 64, {}
    q, m = ciclo_grafcet(sim, [False] * 8, q, 0.1, tim, m)
    assert q[:3] == [True, True, False], "Q1 con la etapa inicial y Q2, encadenada a su derecha, con ella; Q3 es de la etapa 2, inactiva"
    est = sim.ladder_estado
    assert est[e["id"]] and est[a1["id"]] and est[a2["id"]] and est[a3["id"]], "la acción temporizada encadenada también sale activa"
    assert not est.get(a4["id"]) and not est.get(e2["id"]) and not est.get(t["id"])
    q, m = ciclo_grafcet(sim, [True] + [False] * 7, q, 0.1, tim, m)
    assert sim.ladder_estado[t["id"]], "la raya de la transición se pone roja cuando su condición se cumple"


def test_flancos_positivo_y_negativo_en_las_condiciones():
    a = grafcet.analiza("[P]I1 * ![N]M2 + [P]T1#2s")
    assert grafcet.a_texto(a) == "[P]I1 * ![N]M2 + [P]T1#2s" and grafcet.operandos(a) == ["I1", "M2", "T1"]
    assert [f for f, _ in grafcet.flancos(a)] == ["[P]I1", "[N]M2", "[P]T1#2s"]
    for malo, trozo in (("[X]I1", "p (flanco positivo)"), ("[P", "corchete"), ("[]I1", "p (flanco positivo)"), ("[P]", "va el operando"),
                          ("I1[P]", "antes del operando"), ("[P]*I1", "va el operando")):
        msg = grafcet.error(malo)
        assert msg and trozo in msg.lower().replace("solo va ", ""), (malo, msg)
    previo = {"[P]I1": False}
    p = grafcet.analiza("[P]I1")
    assert grafcet.evalua(p, _valor(I1=True), None, previo.get) and not grafcet.evalua(p, _valor(I1=True), None, lambda k: True)
    assert not grafcet.evalua(p, _valor(I1=True)), "sin ciclo anterior no hay flanco"
    n = grafcet.analiza("[N]I1")
    assert grafcet.evalua(n, _valor(I1=False), None, lambda k: True) and not grafcet.evalua(n, _valor(I1=False), None, lambda k: False)


def test_un_flanco_dispara_una_sola_vez_y_set_reset_memorizan():
    from devices.logo_grafcet import ciclo_grafcet
    d, s = _hoja()
    s.add_comp("GR_INIT", 100, 100)
    s.add_comp("GR_TRANS", 100, 140)["cond"] = "[P]I1"
    s.add_comp("GR_STEP", 100, 180)
    s.add_comp("GR_TRANS", 100, 220)["cond"] = "I2"
    s.add_comp("GR_STEP", 100, 260)
    s.add_comp("GR_SET", 200, 180, label="Q1")
    s.add_comp("GR_RESET", 200, 260, label="Q1")
    s.add_wire(120, 180, 140, 180)
    s.add_wire(120, 260, 140, 260)
    sim = Simulator(d)
    q, m, tim = [False] * 8, [False] * 64, {}

    def ciclo(i1=False, i2=False):
        nonlocal q, m
        q, m = ciclo_grafcet(sim, [i1, i2] + [False] * 6, q, 0.1, tim, m)
        return q[0]
    assert not ciclo(True), "I1 ya estaba a 1 al arrancar: no es un flanco"
    assert not ciclo(True)
    assert not ciclo(False) and ciclo(True), "el flanco positivo activa la etapa 2 y el Set pone Q1 a 1"
    assert ciclo(True) and ciclo(False), "Q1 se queda a 1 aunque I1 vuelva a 0 (Set memorizado)"
    assert not ciclo(False, True), "I2 pasa a la etapa 3 (la etapa 3 con la acción de Reset): Q1 a 0"
    assert not ciclo(False)


def test_la_accion_temporizada_muestra_los_segundos_que_lleva():
    d, s = _ciclo_de_dos_etapas()
    from devices.logo_grafcet import ciclo_grafcet
    sim = Simulator(d)
    tim, q, m = {}, [False] * 8, [False] * 64
    for i1 in (False, True, False, False, False):
        q, m = ciclo_grafcet(sim, [i1] + [False] * 7, q, 0.5, tim, m)
    assert sim.grafcet_t == {"T1": 1.5}, sim.grafcet_t
    tm = next(c for c in s.comps if c["type"] == "GR_TIMER")
    R = export.Recorder()
    symbols.draw_component(R, tm, w2s=lambda a, b: (a, b), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000", sim=sim)
    assert "1.5 s" in [i["text"] for i in R.items if i["k"] == "text"]


def test_la_accion_temporizada_puede_activar_una_salida_o_memoria_y_hay_16_temporizadores():
    from devices.logo_grafcet import ciclo_grafcet
    d, s = _hoja()
    s.add_comp("GR_INIT", 100, 100)
    t = s.add_comp("GR_TIMER", 200, 100)
    t2 = s.add_comp("GR_TIMER", 320, 100)
    assert (t["label"], t2["label"]) == ("T1", "T2"), "las nuevas toman el primer temporizador libre"
    t["label"], t2["label"] = "Q2", "M5"
    s.add_wire(120, 100, 140, 100)
    ctx = grafcet.contexto(d)
    assert grafcet.revisa("T9#1s + T16#2s", ctx) is None, "los 16 temporizadores existen aunque no haya ninguna acción con ellos"
    sim = Simulator(d)
    q, m = ciclo_grafcet(sim, [False] * 8, [False] * 8, 0.1, {}, [False] * 64)
    assert q[1] and m[4], "una acción temporizada con una salida o una memoria la activa"
    s.paste({"kind": "comp", "data": dict(t, x=t["x"], y=t["y"] + 100)}, 0, 0)
    assert s.comps[-1]["label"] == "Q2", "al copiarla conserva su salida"
    assert sum(1 for c in s.comps if c["type"] == "GR_TIMER") == 3
    for _ in range(14):
        s.add_comp("GR_TIMER", 500, 100 + 40 * _)
    assert sorted({c["label"] for c in s.comps if c["type"] == "GR_TIMER" and c["label"][0] == "T"}, key=lambda x: int(x[1:])) == [f"T{n}" for n in range(1, 15)]


def test_accion_condicionada_deja_actuar_a_las_encadenadas_solo_si_se_cumple_su_condicion():
    from devices.logo_grafcet import ciclo_grafcet
    d, s = _hoja()
    e = s.add_comp("GR_INIT", 100, 100)
    c = s.add_comp("GR_COND", 200, 100)
    assert c["cond"] == "I1", "una acción condicionada nueva lleva la condición I1"
    c["cond"] = "I1 + I2"
    c["label"] = "M9"
    a = s.add_comp("GR_ACTION", 320, 100, label="Q1")           # pegada a la condicionada
    tm = s.add_comp("GR_TIMER", 440, 100)                        # y la temporizada, detrás
    libre = s.add_comp("GR_ACTION", 200, 200, label="Q3")        # sin enlazar con nada: no actúa
    s.add_wire(120, 100, 140, 100)
    sim = Simulator(d)
    assert (s.add_comp("GR_COND", 600, 600)["label"], TYPES["GR_COND"]["name"]) == ("Q1", "Acción condicionada")
    assert "M1" in d.opciones_programa("GR_COND", c) and "Q2" in d.opciones_programa("GR_COND", c), "se asigna a una salida o a un bit de memoria"
    q, m, tim = [False] * 8, [False] * 64, {}

    def ciclo(i1=False, i2=False):
        nonlocal q, m
        q, m = ciclo_grafcet(sim, [i1, i2] + [False] * 6, q, 0.1, tim, m)
        return q[0]
    assert not ciclo() and not sim.ladder_estado.get(c["id"]) and sim.grafcet_t == {"T1": 0.0}
    assert ciclo(i2=True) and sim.ladder_estado[c["id"]] and sim.ladder_estado[a["id"]], "con la condición, la condicionada y las de su derecha actúan"
    assert m[8], "la condicionada activa su propio bit de memoria"
    ciclo(i1=True)
    assert sim.grafcet_t["T1"] > 0
    assert not ciclo() and sim.grafcet_t["T1"] == 0.0 and not m[8], "sin la condición dejan de actuar y el temporizador vuelve a 0"
    assert not q[2], "una acción suelta, sin etapa, no actúa"
    c["cond"] = "[P]X1"                                          # evento: al activarse la etapa (flanco de su variable interna)
    q, m, tim = [False] * 8, [False] * 64, {}
    assert [ciclo(), ciclo(), ciclo()] == [False, False, False], "la etapa inicial ya estaba activa al arrancar: sin flanco"
    c["cond"] = "I1 + ("
    assert not ciclo(i1=True) and symbols.caja_condicion(c) is not None
    c["cond"] = ""
    assert symbols.caja_condicion(c) is None


def test_accion_de_pulso_activa_la_salida_solo_al_activarse():
    from devices.logo_grafcet import ciclo_grafcet
    d, s = _hoja()
    s.add_comp("GR_INIT", 100, 100)
    s.add_comp("GR_TRANS", 100, 140)["cond"] = "I1"
    s.add_comp("GR_STEP", 100, 180)
    s.add_comp("GR_TRANS", 100, 220)["cond"] = "I2"
    s.add_wire(100, 240, 100, 260)
    s.add_wire(100, 260, 40, 260)
    s.add_wire(40, 260, 40, 60)
    s.add_wire(40, 60, 100, 60)
    s.add_wire(100, 60, 100, 80)
    p1 = s.add_comp("GR_PULSE", 200, 180, label="Q1")
    p2 = s.add_comp("GR_PULSE", 320, 180, label="M2")            # encadenada a la derecha de la primera
    s.add_wire(120, 180, 140, 180)
    assert TYPES["GR_PULSE"]["name"] == "Acción de pulso" and s.add_comp("GR_PULSE", 500, 500)["label"] == "Q1"
    sim = Simulator(d)
    q, m, tim = [False] * 8, [False] * 64, {}

    def ciclo(i1=False, i2=False):
        nonlocal q, m
        q, m = ciclo_grafcet(sim, [i1, i2] + [False] * 6, q, 0.1, tim, m)
        return q[0], m[1]
    assert ciclo() == (False, False)
    assert ciclo(i1=True) == (True, True), "al activarse la etapa, un pulso de un ciclo en las dos"
    assert ciclo() == (False, False) and ciclo() == (False, False), "y se apaga aunque la etapa siga activa"
    assert ciclo(i2=True) == (False, False) and ciclo() == (False, False)
    assert ciclo(i1=True) == (True, True), "al volver a activarse, otro pulso"
    p1["pulso"] = 0.25                                            # con duración: unos 0,25 s
    ciclo(i2=True); ciclo()
    visto = [ciclo(i1=True)[0]] + [ciclo()[0] for _ in range(5)]
    assert visto == [True, True, True, False, False, False], visto


def test_true_y_false_valen_como_1_y_0():
    ev = lambda t, **v: grafcet.evalua(grafcet.analiza(t), _valor(**v))
    assert ev("TRUE") and not ev("false") and ev("True * !FALSE") and not ev("I1 * FALSE", I1=True) and ev("I1 + FALSE", I1=True)
    assert grafcet.a_texto(grafcet.analiza("TRUE + false")) == "1 + 0" and grafcet.error("TRUE * (I1 + FALSE)") is None


def test_condiciones_con_contadores():
    cont = lambda v: (lambda n: v)
    casos = {"C1=5": (5, True), "C1=5 ": (4, False), "C1<3": (2, True), "C1>3": (3, False), "C1>=1": (1, True), "C1<=1": (2, False), "C1 >= 1": (0, False),
             "c2>-1": (0, True)}
    for texto, (v, esperado) in casos.items():
        assert grafcet.evalua(grafcet.analiza(texto), _valor(), None, None, cont(v)) is esperado, (texto, v)
    a = grafcet.analiza("C3>=2 * !I1 + [P]C4=0")
    assert grafcet.operandos(a) == ["C3", "I1", "C4"] and grafcet.a_texto(a) == "C3>=2 * !I1 + [P]C4=0"
    for malo, trozo in (("C1", "necesita compararse"), ("C1>", "va un número"), ("C1=x", "va un número"), ("C1=>2", "va un número"), ("5>C1", "no vale")):
        msg = grafcet.error(malo)
        assert msg and trozo in msg, (malo, msg)
    assert "C16" in grafcet.revisa("C17=1", {"entradas": 8, "salidas": 4, "temporizadores": set(), "etapas": set()})


def test_accion_de_conteo_se_hace_una_sola_vez_al_entrar_en_la_etapa():
    from devices.logo_grafcet import ciclo_grafcet
    d, s = _hoja()
    s.add_comp("GR_INIT", 100, 100)
    s.add_comp("GR_TRANS", 100, 140)["cond"] = "I1"
    s.add_comp("GR_STEP", 100, 180)
    s.add_comp("GR_TRANS", 100, 220)["cond"] = "I2"
    for a in ((100, 240, 100, 260), (100, 260, 40, 260), (40, 260, 40, 60), (40, 60, 100, 60), (100, 60, 100, 80), (120, 180, 140, 180)):
        s.add_wire(*a)
    ini = s.add_comp("GR_COUNT", 240, 100)
    inc = s.add_comp("GR_COUNT", 240, 180)
    assert (inc["label"], TYPES["GR_COUNT"]["name"]) == ("C1", "Acción de conteo")
    inc["op"], inc["valor"] = "inc", 2
    dec = s.add_comp("GR_COUNT", 440, 180, label="C2")           # pegada a la derecha (200 de la anterior)
    dec["op"], dec["valor"] = "dec", 1
    sim = Simulator(d)
    q, m, tim = [False] * 8, [False] * 64, {}

    def ciclo(i1=False, i2=False):
        ciclo_grafcet(sim, [i1, i2] + [False] * 6, q, 0.1, tim, m)
        return dict(sim.grafcet_c)
    assert ciclo() == {} and ciclo(i1=True) == {"C1": 2, "C2": -1}, "al entrar en la etapa 2: C1 += 2 y C2 -= 1"
    for _ in range(5):
        assert ciclo() == {"C1": 2, "C2": -1}, "aunque la etapa siga activa, no vuelve a contar"
    ciclo(i2=True); ciclo()
    assert ciclo(i1=True) == {"C1": 4, "C2": -2}, "cada entrada en la etapa cuenta otra vez"
    assert symbols_texto(inc) == "C1 := C1 + 2" and symbols_texto(dec) == "C2 := C2 - 1" and symbols_texto(ini) == "C1 := 0"


def symbols_texto(c):
    from symbols.sym_grafcet import texto_conteo
    return texto_conteo(c)


def test_etapas_en_paralelo_con_doble_linea_que_une_todo_lo_que_llega_a_ella():
    from devices.logo_grafcet import ciclo_grafcet, estructura
    from model import grafcet_ancho, banda_paralelo
    d, s = _hoja()
    ini = s.add_comp("GR_INIT", 300, 60)                        # etapa 0
    s.add_comp("GR_TRANS", 300, 100)["cond"] = "I1"              # bajo ella
    ini["label"] = "0"
    com = s.add_comp("GR_PAR_START", 300, 160)                   # el comienzo: terminal arriba, en (300, 140)
    assert TYPES["GR_PAR_START"]["name"] == "Comienzo de etapas en paralelo" and grafcet_ancho(com) == 200
    e1, e2, e3 = (s.add_comp("GR_STEP", x, 200) for x in (220, 300, 380))    # tres etapas colgadas de la línea: sus terminales de arriba (y=180) tocan la banda
    fin = s.add_comp("GR_PAR_END", 300, 260)                     # el fin: las etapas llegan por arriba, la transición sale por abajo
    for e in (e1, e2, e3):
        s.add_wire(e["x"], 220, e["x"], 260)                     # de abajo de cada etapa a la doble línea
    s.add_comp("GR_TRANS", 300, 300)["cond"] = "I2"
    for a in ((300, 120, 300, 140),):
        s.add_wire(*a)
    trans, _ = estructura(s)
    t1, t2 = trans
    assert sorted(t1[2]) == sorted([e1["id"], e2["id"], e3["id"]]), "la transición de arriba activa las tres etapas a la vez"
    assert sorted(t2[1]) == sorted([e1["id"], e2["id"], e3["id"]]), "y la de abajo espera a que estén activas las tres"
    assert banda_paralelo(com) == (200, 140, 400, 180)
    com["ancho"] = 100
    assert grafcet_ancho(com) == 100 and banda_paralelo(com)[0] == 250
    com["ancho"] = 100
    trans, _ = estructura(s)
    assert len(trans[0][2]) == 1, "con la línea más estrecha solo llega la etapa central"
    com["ancho"] = 200
    sim = Simulator(d)
    q, m, tim = [False] * 8, [False] * 64, {}

    def ciclo(i1=False, i2=False):
        ciclo_grafcet(sim, [i1, i2] + [False] * 6, q, 0.1, tim, m)
        return sorted(x[1] for x in tim["grafcet"]["activas"])
    assert ciclo() == [ini["id"]] and not sim.ladder_estado.get(fin["id"])
    assert ciclo(i1=True) == sorted([e1["id"], e2["id"], e3["id"]]), "al cumplirse I1 se activan las tres etapas"
    assert len(ciclo(i2=False)) == 3, "siguen activas hasta que se cumple la condición de salida"
    assert sim.ladder_estado.get(fin["id"]), "con las tres etapas activas, la doble línea del fin sale roja (falta la transición de salida)"
    assert not sim.ladder_estado.get(com["id"])
    assert ciclo(i2=True) == [], "al cumplirse I2, con las tres activas, se desactivan las tres"
    assert not sim.ladder_estado.get(fin["id"]), "y la doble línea deja de estar en rojo"


def test_comienzo_y_fin_de_paralelo_traen_sus_etapas_y_su_transicion_de_ejemplo():
    from devices.logo_grafcet import estructura
    for tipo, rot in (("GR_PAR_START", 0), ("GR_PAR_END", 0), ("GR_PAR_START", 2), ("GR_PAR_END", 1)):
        d, s = _hoja()
        c = s.add_comp(tipo, 400, 300, rot=rot)
        grafcet.acompanantes_paralelo(s, c)
        assert [x["type"] for x in s.comps] == [tipo, "GR_TRANS", "GR_STEP", "GR_STEP"], (tipo, rot)
        trans, _ = estructura(s)
        (_, antes, despues), = trans
        if tipo == "GR_PAR_START":
            assert antes == [] and len(despues) == 2, (rot, antes, despues)
        else:
            assert len(antes) == 2 and despues == [], (rot, antes, despues)
        assert not s.sobre_paralelo((400, 400)) or rot, "fuera de la banda no hay conexión"
    d, s = _hoja()
    c = s.add_comp("GR_PAR_START", 400, 300)
    assert s.sobre_paralelo((400, 300)) and s.sobre_paralelo((340, 320)) and s.sobre_paralelo((500, 280)) and not s.sobre_paralelo((520, 300))
    c["ancho"] = 80
    assert not s.sobre_paralelo((500, 300)) and s.sobre_paralelo((440, 300))
    grafcet.acompanantes_paralelo(s, s.add_comp("GR_STEP", 0, 0))      # otros tipos no traen nada
    assert len(s.comps) == 2


def test_doble_linea_seleccion_ajustada_y_puntos_de_conexion_marcados():
    from catalogo import GRAFCET_CATEGORIES, GRAFCET_RAIZ
    from model import puntos_paralelo
    assert GRAFCET_RAIZ == ["GR_INIT", "GR_STEP", "GR_TRANS"] and [n for n, _, _ in GRAFCET_CATEGORIES] == ["Etapas en paralelo", "Acciones"]
    d, s = _hoja()
    for tipo in ("GR_PAR_START", "GR_PAR_END"):
        c = s.add_comp(tipo, 400, 300)
        fake = type("F", (MouseMixin,), {})()
        fake.project = s
        linea = 296 if tipo == "GR_PAR_START" else 304         # el centro entre las dos líneas
        assert fake.hit_comp(400, linea) is c and fake.hit_comp(300, linea) is c, "se selecciona sobre las líneas"
        assert fake.hit_comp(400, 320) is None and fake.hit_comp(400, 280) is None, "y no alrededor: el área de selección es solo la de la doble línea"
        s.comps.remove(c)
    c = s.add_comp("GR_PAR_START", 400, 300)
    c["ancho"] = 100
    pts = puntos_paralelo(c)
    assert (360, 300) in pts and (440, 300) in pts and len(pts) == 5 and all(y == 300 for _, y in pts)
    assert s.punto_de_paralelo((380, 300)) is True and s.punto_de_paralelo((380, 320)) is False and s.punto_de_paralelo((480, 300)) is False
    fake = type("F", (MouseMixin,), {})()
    fake.project, fake.wire_start = s, None
    assert set(pts) <= fake.connection_points(), "con la herramienta de cable se marcan y se pueden elegir"
    r = s.add_comp("GR_PAR_END", 600, 300)
    r["rot"] = 1
    assert all(x == 600 for x, _ in puntos_paralelo(r)), "girada, los puntos van en vertical"


def test_conexiones_entre_hojas_solo_en_esquemas():
    d = Document()
    a = d.sheets[0]
    a.name = "A"
    a.add_comp("CONN_OUT", 240, 120, label="K").update(hoja="B")
    d.add_sheet("B")
    b = d.sheets[-1]
    b.add_comp("CONN_IN", 240, 120, label="K").update(hoja="A")
    sim = Simulator(d)
    pa, pb = (240 - 40, 120), (240 + 40, 120)
    assert sim.pt_net[(0, pa)] == sim.pt_net[(1, pb)], "entre hojas de esquema la conexión une las redes"
    b.kind = "contactos"
    sim = Simulator(d)
    assert sim.pt_net[(0, pa)] != sim.pt_net[(1, pb)], "con una hoja de programa no se unen"
    b.kind, a.kind = "grafcet", "esquema"
    assert Simulator(d).pt_net[(0, pa)] != Simulator(d).pt_net[(1, pb)]
    b.kind = "esquema"
    assert Simulator(d).pt_net[(0, pa)] == Simulator(d).pt_net[(1, pb)]


def test_textos_de_las_conexiones_rotadas_no_pisan_la_flecha():
    d, s = _hoja()
    for tipo in ("CONN_OUT", "CONN_IN"):
        for rot in (0, 1, 2, 3):
            c = s.add_comp(tipo, 200, 200, label="NOMBRE")
            c["hoja"], c["rot"] = "HOJA", rot
            R = export.Recorder()
            symbols.draw_component(R, c, w2s=lambda a, b: (a, b), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
            t = {i["text"]: i for i in R.items if i["k"] == "text"}
            n, h = {"x": t["NOMBRE"]["pts"][0], "y": t["NOMBRE"]["pts"][1]}, {"x": t["HOJA"]["pts"][0], "y": t["HOJA"]["pts"][1]}
            assert n["y"] != h["y"], (tipo, rot, "nombre y hoja en filas distintas")
            if rot in (1, 3):
                assert abs(n["x"] - 200) < 1 and abs(h["x"] - 200) < 1, (tipo, rot, "centrados sobre la flecha")
                assert abs(n["y"] - 200) >= 8 and abs(h["y"] - 200) >= 8, (tipo, rot, "fuera de la flecha")
            else:
                assert n["y"] < h["y"], (tipo, rot, "el nombre siempre arriba de la hoja")


def test_atajos_de_una_tecla_tambien_con_bloq_mayus():
    src = open(os.path.join(os.path.dirname(__file__), "..", "app.py")).read()
    for k in ("r", "R", "w", "W", "f", "F"):
        assert f'"{k}"' in src.split("def _bind_keys")[1].split("def _typing")[0], k


def test_conexiones_de_entrada_y_salida_dentro_de_una_hoja_grafcet():
    from devices.logo_grafcet import estructura
    d, s = _hoja()
    s.add_comp("GR_INIT", 100, 100)
    s.add_comp("GR_TRANS", 100, 140)["cond"] = "I1"
    s.add_comp("GR_STEP", 100, 180)
    s.add_comp("GR_TRANS", 100, 220)["cond"] = "I2"
    s.add_wire(100, 240, 140, 240)
    s.add_comp("CONN_OUT", 180, 240, label="L")                  # terminal en (140, 240)
    s.add_comp("CONN_IN", 60, 80, label="L")                     # terminal en (100, 80): arriba de la etapa inicial
    (t1, t2) = estructura(s)[0]
    assert t2[2] == [s.comps[0]["id"]], "el lazo de vuelta a la etapa inicial hecho con conexiones cierra"
    s.comps[-1]["label"] = "OTRA"
    assert estructura(s)[0][1][2] == [], "con otro nombre no se unen"


def test_el_grafcet_no_se_ejecuta_sin_simular_hoja_y_el_lenguaje_es_unico():
    d, s = _ciclo_de_dos_etapas()
    d.add_sheet("Contactos")
    d.sheets[-1].kind = "contactos"
    assert d.lenguajes_simulados() == ["contactos", "grafcet"], "dos lenguajes a la vez: la simulación avisa"
    s.simular = False
    assert d.lenguajes_simulados() == ["contactos"]


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
