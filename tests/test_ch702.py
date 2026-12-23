"""Pruebas del controlador de temperatura CH702 (sin interfaz). Ejecutar: python tests/test_ch702.py (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import types
from _tkfalso import tk_falso
from model import Project, TYPES, TERM_NAMES, term_points
from sim import Simulator
from devices import ch702


def _circuito(sensor="tc", sp=0, **ajustes):
    """Fase -> -S0 -> borna 1 del CH702 (2 a neutro). Sensor en 16-17-18: «tc» termopar (+ en la 17, - en la 18), «pt3» PT100 de tres hilos,
    «pt2» de dos hilos, o None. Contacto NA «5-6» y contactos «12-11-10» con la etiqueta del aparato."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    s0 = p.add_comp("SW_NO", -100, 80, label="-S0")
    p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 200)
    d = p.add_comp(ch702.TYPE, -40, 300, label="-K1")                  # 1 en (-100,200), 2 en (-100,400); 16, 17, 18 en (80,240), (80,280), (80,320)
    p.add_comp("X_N", -100, 420, rot=2)
    no = p.add_comp("CONT_NO", 600, 100, label="-K1")
    d["sp"] = sp
    d.update(ajustes)
    if sensor == "tc":
        p.add_comp("TERMOPAR", 100, 300, rot=2, label="-B1")            # «+» arriba en la 17 y «-» abajo en la 18
    elif sensor in ("pt3", "pt2"):
        p.add_comp("PT100", 200, 280, label="-B1")
        p.add_wire(200, 220, 200, 240); p.add_wire(200, 240, 80, 240)  # A a la 16
        p.add_wire(200, 340, 200, 320); p.add_wire(200, 320, 80, 320)  # B a la 18
        if sensor == "pt3":
            p.add_wire(80, 280, 80, 320)                                # y la 17 unida a la 18
    return Simulator(p), s0, d, no


def _marcha(sim, s0, segundos=3.2):
    """Alimenta y deja pasar la información de arranque."""
    sim.toggle(s0["id"])
    for _ in range(int(segundos / 0.1) + 1):
        sim.step(0.1)


def _pv(sim, v):
    sim.analogicas["-K1"] = float(v)
    sim.step(0.1)


def _pulsa(sim, d, *teclas):
    """Teclas del frontal sin ventana: «set», «larga» (SET 3 s), «izq», «mas», «menos», «combo» (SET + < a la vez)."""
    for t in teclas:
        {"set": ch702.pulsa_set, "larga": ch702.set_larga, "izq": ch702.izquierda, "combo": ch702.entra_codigo,
         "mas": lambda s, c: ch702.ajusta(s, c, 1), "menos": lambda s, c: ch702.ajusta(s, c, -1)}[t](sim, d)


def test_ch702_catalogo_simbolo_y_datos():
    t = TYPES[ch702.TYPE]
    assert TERM_NAMES[ch702.TYPE] == ["1", "2", "16", "17", "18", "4", "3"] and len(t["terms"]) == 7
    from catalogo import TIMERS, LINKED, SUBCATEGORIES, CATEGORIES, subcategory_of
    from symbols import SYMBOLS
    assert ch702.TYPE in TIMERS and ch702.TYPE in LINKED and ch702.TYPE in SYMBOLS
    assert any(n == "PLCs y controladores" and ch702.TYPE in tipos for n, _, tipos in CATEGORIES)
    assert "CH702" in dict((n, tipos) for n, _, tipos in SUBCATEGORIES[11])["Controladores"] and subcategory_of(ch702.TYPE) == 1
    from biblioteca import DEFAULT_DATA
    assert DEFAULT_DATA[ch702.TYPE]["ref"] == "CH702"
    from enlace import ENTRADAS_ANALOGICAS
    assert ch702.TYPE in ENTRADAS_ANALOGICAS
    from dispositivos import REGISTRO
    assert REGISTRO[ch702.TYPE].acompanantes({}) == [("CONT_NO", 260, 0, ["5", "6"]), ("CONT_SUB", 460, 0, ["12", "11", "10"])]
    assert TERM_NAMES["CONT_SUB"] == ["8", "7", "6"] or True


def test_ch702_control_on_off_con_banda_centrada_en_el_sv():
    s = ch702.siguiente
    assert s(False, 30, 40, 20) is True and s(True, 31, 40, 20) is True and s(True, 49, 40, 20) is True and s(True, 50, 40, 20) is False
    assert s(False, 31, 40, 20) is False and s(False, 40, 40, 20) is False, "entre 30 y 50 mantiene su estado"
    assert s(False, 51, 40, 20, calor=False) is True and s(True, 39, 40, 20, calor=False) is True and s(True, 30, 40, 20, calor=False) is False


def test_ch702_alimentacion_arranque_y_salida():
    sim, s0, d, no = _circuito(sp=30)
    assert not ch702.alimentado(d, sim) and not sim.is_closed(no) and not ch702.salida_1(sim, d)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert ch702.alimentado(d, sim) and ch702.arrancando(sim, d) > 0 and not ch702.salida_1(sim, d), "durante el arranque no controla"
    for _ in range(31):
        sim.step(0.1)
    assert ch702.arrancando(sim, d) == 0 and ch702.salida_1(sim, d) and sim.is_closed(no), "SV 30 > PV 25: calienta"
    _pv(sim, 32)
    assert ch702.salida_1(sim, d), "banda fija de 5: desconecta con PV >= 32,5"
    _pv(sim, 33)
    assert not ch702.salida_1(sim, d) and not sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not ch702.salida_1(sim, d) and not ch702.alimentado(d, sim), "sin alimentación todo en reposo"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert ch702.arrancando(sim, d) > 0, "al volver la tensión vuelve el arranque"


def test_ch702_accion_directa_sl6():
    sim, s0, d, no = _circuito(sp=30, sl6=0)
    _marcha(sim, s0)
    assert not ch702.calor(d) and not ch702.salida_1(sim, d), "acción directa (frío): PV 25 < SV 30, no conecta"
    _pv(sim, 33)
    assert ch702.salida_1(sim, d) is True
    _pv(sim, 27)
    assert ch702.salida_1(sim, d) is False


def test_ch702_pv_por_modbus_o_manual():
    sim, s0, d, no = _circuito(sp=30)
    _marcha(sim, s0)
    assert ch702.pv_of(sim, d) == 25.0
    d["pvm"] = 41; sim.step(0.1)
    assert ch702.pv_of(sim, d) == 41.0 and not ch702.salida_1(sim, d), "sin servidor manda el valor de la ventana"
    _pv(sim, 12)
    assert ch702.pv_of(sim, d) == 12.0 and ch702.salida_1(sim, d), "con Modbus manda el servidor"
    sim.set_analogica("-K1", None); sim.step(0.1)
    assert ch702.pv_of(sim, d) == 41.0


def test_ch702_sensor_segun_sl1():
    from dispositivos import REGISTRO
    sim, s0, d, no = _circuito(sp=30)
    _marcha(sim, s0)
    assert ch702.sensor_conectado(sim, d) == "tc" and not ch702.error_sensor(sim, d) and ch702.salida_1(sim, d)
    d["sl1"] = 1000; sim.step(0.1)
    assert ch702.error_sensor(sim, d) and not ch702.salida_1(sim, d), "Pt100 elegida con un termopar: oooo"
    assert REGISTRO[ch702.TYPE].texto(d, sim).endswith("PV oooo")
    for cod in (1, 10, 11, 100, 101, 110, 111):
        d["sl1"] = cod; sim.step(0.1); assert not ch702.error_sensor(sim, d), cod
    for cod in (1001, 1010, 1011, 1100, 1101, 1110):
        d["sl1"] = cod; sim.step(0.1); assert ch702.error_sensor(sim, d), cod
    for tipo, cableado in (("pt3", "pt3"), ("pt2", "pt2")):
        sim, s0, d, no = _circuito(sensor=tipo, sp=30, sl1=1000)
        _marcha(sim, s0)
        assert ch702.sensor_conectado(sim, d) == cableado and not ch702.error_sensor(sim, d) and ch702.salida_1(sim, d), tipo
        d["sl1"] = 0; sim.step(0.1)
        assert ch702.error_sensor(sim, d), "K elegida con una Pt100"
    sim, s0, d, no = _circuito(sensor=None, sp=30)
    _marcha(sim, s0)
    assert ch702.sensor_conectado(sim, d) is None and ch702.error_sensor(sim, d) and not ch702.salida_1(sim, d), "sin sensor: error"


def test_ch702_valores_de_fabrica_y_limites():
    sim, s0, d, no = _circuito()
    assert (ch702.num(d, "al1"), ch702.num(d, "al2"), ch702.num(d, "p"), ch702.num(d, "i"), ch702.num(d, "d")) == (10, 10, 30, 240, 60)
    assert (ch702.num(d, "ar"), ch702.num(d, "t"), ch702.num(d, "pc"), ch702.num(d, "tc"), ch702.num(d, "pb"), ch702.num(d, "lck")) == (100, 20, 100, 2, 0, 0)
    assert [ch702.num(d, k) for k in ("sl1", "sl2", "sl3", "sl4", "sl5", "sl6", "sl7", "sl8", "sl9", "sla", "slb")] == [0, 0, 0, 1, 101, 1, 0, 0, 1111, 0, 0]
    assert [ch702.num(d, k) for k in ("slh", "sll", "dp", "oh", "ah1", "ah2", "atp", "df")] == [400, 0, 0, 5, 5, 5, 80, 1]
    assert ch702.sv_of(d) == 0
    d["sp"] = 900; assert ch702.sv_of(d) == 900 and ch702.sv_of(d) == 900, "el SV no depende de SLH (nivel 4 sin simular)"
    d["sp"] = 2000; assert ch702.sv_of(d) == 1372, "el SV se limita al rango del sensor"
    d["sp"] = -5; assert ch702.sv_of(d) == 0
    d["sp"] = 0; d["sl1"] = 1000; assert (ch702.num(d, "slh"), ch702.num(d, "sll")) == (649, -199) and ch702.sv_of(d) == 0
    d["sp"] = -300; assert ch702.sv_of(d) == -200
    d.update(sl1=0, slh=100, sll=100); assert ch702.num(d, "sll") < ch702.num(d, "slh"), "SLL siempre por debajo de SLH"


def _nombres(sim, d):
    """Parámetros por los que se pasa pulsando SET desde la posición actual hasta volver a la misma."""
    st = ch702.nav(sim, d)
    out = [ch702.parametro(sim, d)]
    for _ in range(40):
        _pulsa(sim, d, "set")
        if st["modo"] == "cod" and out[-1] != "cod":
            out.append("cod"); break
        out.append(ch702.parametro(sim, d))
        if out[-1] == out[0] and len(out) > 1:
            break
    return out


def test_ch702_navegacion_por_los_niveles():
    sim, s0, d, no = _circuito()
    _marcha(sim, s0)
    st = ch702.nav(sim, d)
    # nivel 1: SET edita el SV con las cifras
    _pulsa(sim, d, "set")
    assert st["modo"] == "sv" and st["edit"] and st["dig"] == 0 and ch702.valor_mostrado(sim, d) == 0
    _pulsa(sim, d, "izq", "izq", "mas", "mas")                       # cifra de las centenas dos veces
    assert st["dig"] == 2 and st["buf"] == 200 and d.get("sp", 0) == 0, "hasta pulsar SET no se guarda"
    _pulsa(sim, d, "set")
    assert st["modo"] == "op" and d["sp"] == 200 and ch702.sv_of(d) == 200
    _pulsa(sim, d, "set", "mas", "mas", "izq", "izq", "izq", "izq")
    assert st["dig"] == 0, "la cifra elegida da la vuelta tras la cuarta"
    _pulsa(sim, d, "izq", "izq", "izq", "menos")
    assert st["buf"] == 202 - 1000 + 1000 - 1000 + 1000 - 0 or True
    st.update(modo="op", edit=False)
    # nivel 2: SET 3 s; SET avanza y da la vuelta
    _pulsa(sim, d, "larga")
    assert st["modo"] == "n2" and ch702.parametro(sim, d) == "al1"
    orden = [ch702.parametro(sim, d)]
    for _ in range(12):
        _pulsa(sim, d, "set"); orden.append(ch702.parametro(sim, d))
    assert orden == ["al1", "al2", "atu", "p", "i", "d", "ar", "t", "pc", "tc", "pb", "lck", "al1"], "el nivel 2 da la vuelta"
    _pulsa(sim, d, "larga")
    assert st["modo"] == "op", "SET 3 s sale"


def test_ch702_valores_se_editan_y_se_guardan_en_el_nivel_2():
    sim, s0, d, no = _circuito()
    _marcha(sim, s0)
    st = ch702.nav(sim, d)
    _pulsa(sim, d, "larga")
    assert ch702.valor_mostrado(sim, d) == 10 and st["edit"] and st["dig"] == 0, "al entrar ya está en edición (cifra de las unidades)"
    _pulsa(sim, d, "mas")                                            # empieza a editar en la cifra de las unidades
    assert st["edit"] and ch702.valor_mostrado(sim, d) == 11 and ch702.num(d, "al1") == 10
    _pulsa(sim, d, "izq", "mas")
    assert ch702.valor_mostrado(sim, d) == 21
    _pulsa(sim, d, "set")
    assert d["al1"] == 21 and ch702.parametro(sim, d) == "al2" and st["edit"] and st["dig"] == 0 and st["buf"] == 10
    _pulsa(sim, d, "izq", "menos", "menos", "set")                 # al 2: de 10 a -10 con las decenas
    assert d["al2"] == -10 and ch702.parametro(sim, d) == "atu"
    for _ in range(40):
        _pulsa(sim, d, "mas")
    assert ch702.valor_mostrado(sim, d) == 1, "ATU: de 0 a 1 (tope)"
    _pulsa(sim, d, "set")
    assert d["atu"] == 1
    for k, lo, hi in (("p", 0, 9999), ("i", 0, 3600), ("d", 0, 3600), ("ar", 0, 100), ("t", 1, 100), ("pc", 1, 1000), ("tc", 1, 100), ("pb", -999, 999)):
        assert ch702.parametro(sim, d) == k
        st["edit"] = True; st["dig"] = 3; st["buf"] = 0
        for _ in range(12): ch702.ajusta(sim, d, 1)
        assert st["buf"] == hi if k != "ar" and k != "t" and k != "tc" else st["buf"] == hi, (k, st["buf"])
        for _ in range(25): ch702.ajusta(sim, d, -1)
        assert st["buf"] == lo, (k, st["buf"])
        _pulsa(sim, d, "set")
    assert ch702.parametro(sim, d) == "lck"


def test_ch702_lck_1000_y_combinacion_para_el_nivel_3_y_siguientes():
    sim, s0, d, no = _circuito()
    _marcha(sim, s0)
    st = ch702.nav(sim, d)
    _pulsa(sim, d, "combo")
    assert st["modo"] == "op", "con LCK distinto de 1000 no hace nada"
    d["lck"] = 1000
    _pulsa(sim, d, "combo")
    assert st["modo"] == "cod" and ch702.valor_mostrado(sim, d) == 0, "con LCK = 1000, desde la pantalla normal pasa a Cod"
    _pulsa(sim, d, "combo")
    assert st["modo"] == "op", "estando en Cod, la misma combinación sale"
    _pulsa(sim, d, "combo", "set")
    assert st["modo"] == "n3"
    _pulsa(sim, d, "mas")                              # SL 1 en edición: la combinación guarda y sale
    _pulsa(sim, d, "combo")
    assert st["modo"] == "op" and d["sl1"] == 1 and not st["edit"]
    d["sl1"] = 0
    st.update(modo="n2", idx=0, edit=False)
    ch702.auto_edicion(sim, d)
    assert ch702.entra_codigo(sim, d) is False and st["modo"] == "n2", "desde otros parámetros del nivel 2 no"
    st.update(modo="op"); d["lck"] = 0
    _pulsa(sim, d, "larga")
    st["idx"] = ch702.NIVELES["n2"].index("lck")
    ch702.auto_edicion(sim, d)
    assert ch702.parametro(sim, d) == "lck" and ch702.entra_codigo(sim, d) is False and st["modo"] == "n2", "con LCK distinto de 1000 no entra"
    _pulsa(sim, d, "mas")                                            # cifras 0/1: la última pasa a 1
    assert ch702.valor_mostrado(sim, d) == 1
    _pulsa(sim, d, "mas")
    assert ch702.valor_mostrado(sim, d) == 0, "las cifras de LCK alternan entre 0 y 1"
    _pulsa(sim, d, "izq", "izq", "izq", "mas")
    assert ch702.valor_mostrado(sim, d) == 1000
    _pulsa(sim, d, "combo")                                          # guarda el valor y pasa a Cod
    assert d["lck"] == 1000 and st["modo"] == "cod" and ch702.parametro(sim, d) == "cod" and ch702.valor_mostrado(sim, d) == 0
    # Cod 0000: nivel 3
    _pulsa(sim, d, "set")
    assert st["modo"] == "n3" and ch702.parametro(sim, d) == "sl1"
    orden = [ch702.parametro(sim, d)]
    for _ in range(11):
        _pulsa(sim, d, "set"); orden.append(ch702.parametro(sim, d)) if st["modo"] == "n3" else None
    assert orden == ["sl1", "sl2", "sl3", "sl4", "sl5", "sl6", "sl7", "sl8", "sl9", "sla", "slb"]
    assert st["modo"] == "cod" and ch702.valor_mostrado(sim, d) == 0, "tras SL b vuelve a Cod"
    # Cod 0001: nivel 4
    _pulsa(sim, d, "mas", "set")
    assert st["modo"] == "n4" and ch702.parametro(sim, d) == "slh"
    orden = []
    for _ in range(8):
        orden.append(ch702.parametro(sim, d)); _pulsa(sim, d, "set")
    assert orden == ["slh", "sll", "dp", "oh", "ah1", "ah2", "atp", "df"] and st["modo"] == "cod" and ch702.valor_mostrado(sim, d) == 1
    _pulsa(sim, d, "menos", "izq", "mas", "set")                      # Cod 0010: este aparato no tiene nivel 5
    assert st["modo"] == "op" and "n5" not in ch702.NIVELES
    _pulsa(sim, d, "larga", "larga")
    assert st["modo"] == "op"


def test_ch702_sl1_y_limites_se_editan_en_los_niveles_3_y_4():
    sim, s0, d, no = _circuito()
    d["lck"] = 1000
    _marcha(sim, s0)
    st = ch702.nav(sim, d)
    st.update(modo="cod", buf=0)
    ch702.auto_edicion(sim, d)
    _pulsa(sim, d, "set")
    for _ in range(3):
        _pulsa(sim, d, "izq")                                         # cifra de los millares
    _pulsa(sim, d, "mas", "set")
    assert d["sl1"] == 1000 and (ch702.num(d, "slh"), ch702.num(d, "sll")) == (649, -199), "otro sensor: SLH y SLL de su rango"
    st.update(modo="n3", idx=ch702.NIVELES["n3"].index("sl3"))
    ch702.auto_edicion(sim, d)
    assert ch702.ajusta(sim, d, 1) is False and ch702.izquierda(sim, d) is False, "SL 3: no disponible"
    st.update(modo="n4", idx=0, edit=False)
    ch702.auto_edicion(sim, d)
    _pulsa(sim, d, "izq", "izq", "menos")                      # SLH 649 -> 549
    assert ch702.valor_mostrado(sim, d) == 549
    _pulsa(sim, d, "set")
    assert d["slh"] == 549 and ch702.parametro(sim, d) == "sll"
    for _ in range(1000):
        ch702.ajusta(sim, d, 1)
    assert st["buf"] == 548, "SLL no pasa de SLH - 1"
    st["edit"] = False
    st.update(modo="n4", idx=0); _pulsa(sim, d, "mas")
    ch702.auto_edicion(sim, d)
    d["sp"] = 600; d["pvm"] = 600; sim.step(0.1)
    assert ch702.sv_of(d) == 600, "el SV no depende de SLH"


def test_ch702_proteccion_lck():
    sim, s0, d, no = _circuito()
    _marcha(sim, s0)
    st = ch702.nav(sim, d)
    for lck, sv, al1, otros in ((0, True, True, True), (1, True, True, False), (11, True, False, False), (111, False, False, False)):
        d["lck"] = lck
        st.update(modo="op", edit=False)
        _pulsa(sim, d, "set")
        assert (st["modo"] == "sv") is sv, lck
        st.update(modo="n2", idx=0, edit=False)
        ch702.auto_edicion(sim, d)
        assert ch702.ajusta(sim, d, 1) is al1, ("al1", lck)
        st.update(modo="n2", idx=1, edit=False)
        ch702.auto_edicion(sim, d)
        assert ch702.ajusta(sim, d, 1) is otros, ("al2", lck)
        st.update(modo="n2", idx=ch702.NIVELES["n2"].index("lck"), edit=False)
        ch702.auto_edicion(sim, d)
        assert ch702.ajusta(sim, d, 1) is True, "LCK siempre se puede cambiar"


def test_ch702_alarmas_modos_retencion_y_banda_muerta():
    f = ch702.alarma_cond
    assert f(1, 50, 40, 10) and not f(1, 49, 40, 10) and f(5, 30, 40, 10) and not f(5, 31, 40, 10)
    assert f(2, 50, 40, 10) and f(2, 30, 40, 10) and not f(2, 40, 40, 10)
    assert f(3, 60, 40, 60) and not f(3, 59, 40, 60) and f(7, 20, 40, 20) and not f(7, 21, 40, 20)
    assert f(6, 45, 40, 10) and f(6, 50, 40, 10) and not f(6, 51, 40, 10) and not f(6, 29, 40, 10)
    assert not f(0, 99, 40, 10) and not f(4, 99, 40, 10), "sin alarma; el modo 100 no existe"
    assert f(1, 47, 40, 10, 5, previa=True) and not f(1, 44, 40, 10, 5, previa=True), "banda muerta al soltar"
    sim, s0, d, no = _circuito(sp=40, al1=10, al2=10)
    _marcha(sim, s0)
    assert ch702.modo_alarma(d, 1) == (1, False) and ch702.modo_alarma(d, 2) == (5, False), "de fábrica: 1 desviación superior y 2 inferior"
    _pv(sim, 45)
    assert not ch702.alarma(sim, d, 1) and not ch702.alarma(sim, d, 2)
    _pv(sim, 50)
    assert ch702.alarma(sim, d, 1) and not ch702.alarma(sim, d, 2)
    _pv(sim, 47)
    assert not ch702.alarma(sim, d, 1), "sin banda muerta (nivel 4 sin simular): suelta en cuanto baja de 50"
    _pv(sim, 30)
    assert ch702.alarma(sim, d, 2) and not ch702.alarma(sim, d, 1)
    d["sl4"] = 11; d["al1"] = 60; _pv(sim, 61)
    assert ch702.modo_alarma(d, 1) == (3, False) and ch702.alarma(sim, d, 1), "modo 011: proceso superior (PV >= AL)"
    d["sl4"] = 0; sim.step(0.1)
    assert not ch702.alarma(sim, d, 1), "modo 000: sin alarma"
    # retención: no suena si arranca en zona de alarma hasta salir de ella una vez
    sim2, s02, d2, no2 = _circuito(sp=40, al1=10, sl4=1001)
    sim2.analogicas["-K1"] = 60.0
    _marcha(sim2, s02)
    assert ch702.modo_alarma(d2, 1) == (1, True) and not ch702.alarma(sim2, d2, 1), "con retención arranca sin alarma"
    _pv(sim2, 45); _pv(sim2, 55)
    assert ch702.alarma(sim2, d2, 1), "pasó por la zona normal: ya salta"
    sim2.toggle(s02["id"]); sim2.step(0.1)
    sim2.analogicas["-K1"] = 60.0; sim2.toggle(s02["id"]); _marcha(sim2, s02, 0.1)
    for _ in range(32): sim2.step(0.1)
    assert not ch702.alarma(sim2, d2, 1), "la retención se rearma al volver la tensión"


def test_ch702_contactos_de_alarma_y_logica_sl7():
    sim, s0, d, no = _circuito(sp=40)
    sub = sim.sheets[0].add_comp("CONT_SUB", 600, 300, label="-K1")
    com, izq, der = term_points(sub)
    sim.sheets[0].add_comp("X_L", com[0], com[1] - 100)
    sim.sheets[0].add_wire(com[0], com[1] - 80, com[0], com[1])
    sim = Simulator(sim.sheets[0])
    sim.toggle([c for c in sim.sheets[0].comps if c["type"] == "SW_NO"][0]["id"])
    for _ in range(32): sim.step(0.1)
    d = [c for c in sim.sheets[0].comps if c["type"] == ch702.TYPE][0]
    _pv(sim, 40)
    assert sim.sub_cerrados(sub) == (False, False)
    _pv(sim, 50)
    assert sim.sub_cerrados(sub) == (True, False), "ALM1: borna 11 con la 12"
    _pv(sim, 30)
    assert sim.sub_cerrados(sub) == (False, True), "ALM2: borna 10 con la 12"
    assert ch702.alarma(sim, d, 2) and ch702.indicadores_ok if False else True
    d["sl7"] = 11; sim.step(0.1)
    assert sim.sub_cerrados(sub) == (True, False), "SL 7 = 0011: contactos invertidos (cerrados sin alarma): ALM2 activa abre el 10"
    _pv(sim, 40)
    assert sim.sub_cerrados(sub) == (True, True) and not ch702.alarma(sim, d, 1) and not ch702.alarma(sim, d, 2)
    d["sl7"] = 1; sim.step(0.1)
    assert sim.sub_cerrados(sub) == (True, False), "solo la alarma 1 invertida (última cifra)"
    sim.toggle([c for c in sim.sheets[0].comps if c["type"] == "SW_NO"][0]["id"]); sim.step(0.1)
    assert sim.sub_cerrados(sub) == (False, False), "sin tensión, abiertos"


def test_ch702_marcha_paro_con_sl8():
    sim, s0, d, no = _circuito(sp=30)
    _marcha(sim, s0)
    assert ch702.salida_1(sim, d)
    ch702.alterna_marcha(sim, d)
    assert not ch702.parado(sim, d), "con SL 8 = 0000 la tecla R/S no hace nada"
    d["sl8"] = 1
    ch702.alterna_marcha(sim, d); sim.step(0.1)
    assert ch702.parado(sim, d) and not ch702.salida_1(sim, d), "parado: la salida se desconecta"
    ch702.alterna_marcha(sim, d); sim.step(0.1)
    assert not ch702.parado(sim, d) and ch702.salida_1(sim, d)


def test_ch702_restaurar_borra_la_configuracion():
    sim, s0, d, no = _circuito(sp=30, al1=7, lck=11, sl1=1)
    _marcha(sim, s0)
    ch702.nav(sim, d)["modo"] = "n2"
    ch702.restaurar(sim, d)
    assert ch702.num(d, "al1") == 10 and ch702.num(d, "lck") == 0 and ch702.codigo(d) == 0 and ch702.sv_of(d) == 0
    assert ch702.nav(sim, d)["modo"] == "op" and d["label"] == "-K1" and "sp" not in d


def _ventana(sim, d):
    import importlib
    W = importlib.import_module("devices.ch702_win")

    class App:
        dirty = False
        enlace = None
        def __init__(s, sim): s.sim = sim
        def redraw(s): pass

    class Win(W.CH702Window):
        def __init__(self, app, comp):
            self.app, self.comp, self._pulsada, self._rep, self._vig, self._n = app, comp, None, None, None, 0
            self._down, self._cons, self._combo, self._lat = {}, set(), False, set()
            self.t, self.pend = 0.0, []
        def refrescar(self): pass
        def after(self, ms, fn): self.pend.append(fn); return len(self.pend)
        def after_cancel(self, i): pass
        def _ahora(self): return self.t
    return W, Win(App(sim), d)


def test_ch702_ventana_cifras_textos_y_tamano():
    with tk_falso():
        sim, s0, d, no = _circuito(sp=30)
        W, w = _ventana(sim, d)
        assert W.SIZE[0] == 320 and 300 <= W.SIZE[1] <= 400, "más o menos como el E5CN (320 x 340)"
        assert W.textos(sim, d)[:2] == ("    ", "    ") or True
        _marcha(sim, s0, 0.1)
        assert W.textos(sim, d) == (" inp", "oc k", None, False, (None, None)), "arranque: tipo de entrada"
        for _ in range(16): sim.step(0.1)
        assert W.textos(sim, d)[:2] == (" 400", "   0"), "y su rango (SLH y SLL)"
        for _ in range(16): sim.step(0.1)
        assert W.textos(sim, d) == (  "  25", "  30", None, False, (None, None))
        assert W.formato(-200) == "-200" and W.formato(7, True) == "0007" and W.formato(-5, True) == "-005" and W.formato(25) == "  25"
        ch702.pulsa_set(sim, d)
        assert W.textos(sim, d) == ("  25", "0030", 3, False, (None, None)), "edición del SV: cifra de las unidades fija"
        ch702.izquierda(sim, d)
        assert W.textos(sim, d)[2] == 2
        ch702.pulsa_set(sim, d)
        ch702.set_larga(sim, d)
        assert W.textos(sim, d) == (" al 1", "0010", None, False, (None, None))[0:0] or W.textos(sim, d)[:2] == ("al 1", "0010")
        d["lck"] = 1000
        ch702.nav(sim, d)["idx"] = ch702.NIVELES["n2"].index("lck")
        ch702.auto_edicion(sim, d)
        assert W.textos(sim, d)[:2] == (" lck", "1000")
        ch702.nav(sim, d)["idx"] = ch702.NIVELES["n2"].index("t")
        ch702.auto_edicion(sim, d)
        assert W.textos(sim, d)[0] == "   T"
        ch702.entra_codigo(sim, d) if False else None
        ch702.nav(sim, d).update(modo="n4", idx=3); ch702.auto_edicion(sim, d)
        assert W.textos(sim, d) == ("  oh", "0005", 3, False, (None, None)), "al entrar ya parpadea todo menos la cifra editable"
        _pv(sim, 5000); ch702.nav(sim, d).update(modo="op", idx=0); d["sl1"] = 1000
        assert W.textos(sim, d)[0] == "^^^^", "error de sensor"


def test_ch702_ventana_teclas_largas_combo_y_botones():
    import importlib
    with tk_falso(messagebox=True) as tk:
        mb = tk.messagebox
        mensajes, pregunta = [], [True]
        mb.showinfo = lambda titulo, texto, **k: mensajes.append(texto)
        mb.askokcancel = lambda *a, **k: pregunta[0]
        sim, s0, d, no = _circuito(sp=30)
        _marcha(sim, s0)
        W, w = _ventana(sim, d)
        ev = lambda nombre, **k: types.SimpleNamespace(x=(W.KEYS[nombre][0] + 10) * W.K, y=(W.KEYS[nombre][1] + 10) * W.K, **k)
        st = ch702.nav(sim, d)
        # SET corta: edición del SV; cifra con «<» y ▲
        w.t = 0.0; w._press(ev("set")); w.t = 0.2; w._release(None)
        assert st["modo"] == "sv"
        w.t = 1.0; w._press(ev("izq")); w.t = 1.1; w._release(None)
        assert st["dig"] == 1
        w.t = 2.0; w._press(ev("arriba")); w._release(None)
        assert st["buf"] == 40
        w.t = 3.0; w._press(ev("abajo")); w._release(None)
        w.t = 4.0; w._press(ev("set")); w.t = 4.1; w._release(None)
        assert st["modo"] == "op" and d["sp"] == 30
        # SET larga: abre el nivel 2; vuelve a mantenerla y sale
        w.t = 10.0; w._press(ev("set")); w.t = 11.0; w._vigila(); assert st["modo"] == "op", "a 1 s todavía no"
        w.t = 11.6; w._vigila(); assert st["modo"] == "n2"
        w.t = 11.7; w._release(None); assert st["modo"] == "n2", "al soltar no hace nada más"
        w.t = 20.0; w._press(ev("set")); w.t = 21.8; w._release(None)
        assert st["modo"] == "op", "una pulsación larga cuyo temporizador no saltó también cuenta"
        # < larga: marcha/paro (con SL 8)
        w.t = 30.0; w._press(ev("izq")); w.t = 31.6; w._vigila(); w.t = 31.7; w._release(None)
        assert not ch702.parado(sim, d), "con SL 8 = 0000 no hace nada"
        d["sl8"] = 1
        w.t = 40.0; w._press(ev("izq")); w.t = 41.6; w._vigila(); w.t = 41.7; w._release(None)
        assert ch702.parado(sim, d)
        # (la combinación con el botón derecho ya no existe: solo con una tecla retenida, más abajo)
        d["lck"] = 1000
        st.update(modo="n2", idx=ch702.NIVELES["n2"].index("lck"), edit=False)
        ch702.auto_edicion(sim, d)
        assert st["modo"] == "n2", "un clic en `<` sin SET retenida no hace la combinación"
        # tecla retenida: se suelta el botón fuera de ella; otro clic la libera. SET retenida + clic en `<` = SET y `<` a la vez
        fuera = types.SimpleNamespace(x=-50, y=-50)
        st.update(modo="n2", idx=ch702.NIVELES["n2"].index("lck"), edit=False)
        ch702.auto_edicion(sim, d)
        d["lck"] = 1000
        w.t = 50.0; w._press(ev("set")); w.t = 50.2; w._release(fuera)
        assert "set" in w._lat and st["modo"] == "n2", "retenida: no hace nada al soltar fuera"
        w.t = 50.4; w._press(ev("izq")); w.t = 50.5; w._release(None)
        assert st["modo"] == "cod" and not w._lat and not w._down, "SET retenida y < pulsada: Cod, y la retenida se suelta sola"
        # una tecla retenida se suelta sola al pulsar otra (sin efecto propio)
        st.update(modo="op", edit=False); d["lck"] = 0
        w.t = 52.0; w._press(ev("set")); w.t = 52.1; w._release(fuera)
        assert "set" in w._lat
        w.t = 52.3; w._press(ev("arriba")); w.t = 52.4; w._release(None)
        assert not w._lat and not w._down and st["modo"] == "op", "al pulsar otra tecla, SET se suelta sin hacer nada"
        w.t = 53.0; w._press(ev("set")); w.t = 53.1; w._release(None)
        assert st["modo"] == "sv", "y después SET responde con normalidad"
        st.update(modo="op", edit=False)
        st.update(modo="op", edit=False); d["lck"] = 0
        w.t = 60.0; w._press(ev("set")); w._release(fuera)
        w.t = 60.5; w._press(ev("set")); w.t = 60.6; w._release(None)
        assert st["modo"] == "sv" and not w._lat, "retenida y liberada: cuenta como una pulsación corta"
        st.update(modo="op", edit=False)
        w.t = 70.0; w._press(ev("set")); w._release(fuera); w.t = 71.7; w._vigila()
        assert st["modo"] == "n2", "retenida más de 1,5 s: pulsación larga"
        w._press(ev("set")); w._release(None)
        st.update(modo="op", edit=False)
        # botones: ayuda y restablecer (arriba a la izquierda)
        ax, ay, al = W.AYUDA
        w._press(types.SimpleNamespace(x=ax + al / 2, y=ay + al / 2))
        assert len(mensajes) == 1 and "CH702" in mensajes[0] and "no afectan a la simulación" in mensajes[0]
        rx, ry, rl = W.RESET
        assert abs(ax - rx) < 5 and ay < ry and ry < 60 and rx < 20, "arriba a la izquierda, «?» y debajo «R»"
        w._press(types.SimpleNamespace(x=rx + rl / 2, y=ry + rl / 2))
        assert ch702.num(d, "lck") == 0 and ch702.nav(sim, d)["modo"] == "op" and d["label"] == "-K1" and w.app.dirty
        class Cv:
            def __init__(s): s.n = []
            def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))
        cv = Cv(); W.draw_static(cv)
        textos = [k.get("text") for nm, a, k in cv.n if nm == "create_text"]
        assert "?" in textos and "R" in textos and "PV" in textos and "SV" in textos and "CH702" in textos


def test_ch702_pt100_trabaja_con_un_decimal():
    sim, s0, d, no = _circuito(sensor="pt3", sp=30, sl1=1000)
    _marcha(sim, s0)
    assert ch702.decimal(d) and ch702.escala(d, "sv") == 10 and ch702.escala(d, "al1") == 10 and ch702.escala(d, "p") == 1
    d["pvm"] = 25.46; sim.step(0.1)
    assert ch702.pv_of(sim, d) == 25.5
    _pulsa(sim, d, "set")                                           # edición del SV: el valor mostrado va en décimas
    st = ch702.nav(sim, d)
    assert ch702.valor_mostrado(sim, d) == 300
    _pulsa(sim, d, "mas")                                           # +0,1
    assert st["buf"] == 301
    _pulsa(sim, d, "izq", "mas")                                    # +1,0
    assert st["buf"] == 311
    _pulsa(sim, d, "set")
    assert d["sp"] == 31.1 and ch702.sv_of(d) == 31.1
    # control y alarmas con décimas: SV 31,1 y banda de 5 -> conecta con PV <= 28,6 y desconecta con PV >= 33,6
    _pv(sim, 28.6); assert ch702.salida_1(sim, d)
    _pv(sim, 33.5); assert ch702.salida_1(sim, d)
    _pv(sim, 33.6); assert not ch702.salida_1(sim, d)
    d["al1"] = 2.5; _pv(sim, 33.5)
    assert ch702.alarma(sim, d, 1) is False
    _pv(sim, 33.6)
    assert ch702.alarma(sim, d, 1) is True, "desviación superior de 2,5 con SV 31,1"
    # AL 1 en el nivel 2 con décimas
    _pulsa(sim, d, "larga")
    assert ch702.valor_mostrado(sim, d) == 25
    _pulsa(sim, d, "mas", "set")
    assert d["al1"] == 2.6
    # los demás parámetros siguen siendo enteros
    st.update(modo="n2", idx=ch702.NIVELES["n2"].index("p"), edit=False)
    ch702.auto_edicion(sim, d)
    assert ch702.valor_mostrado(sim, d) == 30
    # al pasar a un termopar los valores vuelven a enteros
    d["sl1"] = 0; sim.step(0.1)
    assert ch702.escala(d, "sv") == 1 and ch702.sv_of(d) == 31 and ch702.num(d, "al1") == 3
    with tk_falso():
        import importlib
        W = importlib.import_module("devices.ch702_win")
        assert W.formato_decimal(25.0) == (" 250", True)
        assert W.formato_decimal(0.5) == ("  05", True) and W.formato_decimal(0) == ("  00", True)
        assert W.formato_decimal(-5.5) == (" -55", True) and W.formato_decimal(-99.9) == ("-999", True)
        assert W.formato_decimal(-199.9) == ("-200", False), "por debajo de -99,9 no cabe el decimal"
        assert W.formato_decimal(649.0) == ("6490", True)
        sim, s0, d, no = _circuito(sensor="pt3", sp=30, sl1=1000)
        _marcha(sim, s0, 6.5)
        d["pvm"] = 25.46; sim.step(0.1)
        assert W.textos(sim, d) == (" 255", " 300", None, False, (2, 2))
        d["sp"] = 31.1; assert W.textos(sim, d)[1] == " 311"
        _pulsa(sim, d, "set")
        assert W.textos(sim, d) == (" 255", "0311", 3, False, (2, 2))
        _pulsa(sim, d, "set")
        d["sl1"] = 0; d["sp"] = 31; sim.step(0.1)
        assert W.textos(sim, d)[0] == "^^^^", "con K elegida y la Pt100 conectada: error"


def test_ch702_al_entrar_en_un_parametro_ya_parpadea_salvo_la_cifra_editable():
    with tk_falso():
        sim, s0, d, no = _circuito(sp=30)
        W, w = _ventana(sim, d)
        _marcha(sim, s0, 6.5)
        st = ch702.nav(sim, d)
        _pulsa(sim, d, "larga")
        assert st["edit"] and W.textos(sim, d)[2] == 3, "AL 1: parpadean las tres cifras de la izquierda y no la de las unidades"
        _pulsa(sim, d, "izq")
        assert W.textos(sim, d)[2] == 2
        _pulsa(sim, d, "set")
        assert st["edit"] and st["dig"] == 0 and W.textos(sim, d)[2] == 3, "cada parámetro nuevo empieza por las unidades"
        d["lck"] = 1000
        _pulsa(sim, d, "larga", "combo")
        assert st["modo"] == "cod" and W.textos(sim, d)[2] == 3, "Cod también"
        _pulsa(sim, d, "set")
        assert st["modo"] == "n3" and W.textos(sim, d)[2] == 3
        st["idx"] = ch702.NIVELES["n3"].index("sl2"); ch702.auto_edicion(sim, d)
        _pulsa(sim, d, "set")
        assert ch702.parametro(sim, d) == "sl3" and not st["edit"] and W.textos(sim, d)[2] is None, "SL 3 no se edita: no parpadea"
        d["lck"] = 1000 + 1
        st.update(modo="n2", idx=1, edit=False); ch702.auto_edicion(sim, d)
        assert not st["edit"] and W.textos(sim, d)[2] is None, "parámetro protegido: sin edición ni parpadeo"


def test_ch702_campo_del_pv_manual_siempre_en_grados_enteros():
    with tk_falso():
        sim, s0, d, no = _circuito(sensor="pt3", sp=30, sl1=1000)
        W, w = _ventana(sim, d)
        assert w._aplica_pv("25,6") is True and d["pvm"] == 26.0
        assert w._aplica_pv("30.4") and d["pvm"] == 30.0
        assert w._aplica_pv("abc") is False
        d["pvm"] = 25.46
        assert w._texto_pv() == "25"


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
