"""Pruebas de la simulación eléctrica: mandos, motores, contactos, temporizadores, contadores, protecciones y detectores.
Ejecutar: python tests/test_circuitos.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import TIMER_PARAMS, GROUPS, TERM_NAMES, TYPES, Project, term_points
from sim import Simulator
import ejemplos
from _sim_comun import _avanza, _circuito_contador, _circuito_temporizador, _mando, _motor_con_fases, _motor_directo, _motor_dos_hojas, _potencia, _pulso, comp, lamp_on, marcha_paro


def test_ejemplo_de_cilindros_con_logo_hace_el_ciclo_sin_arrancar_solo():
    from sim import Simulator
    d = ejemplos.EJEMPLOS["cilindros"][1]()
    s = Simulator(d)
    logo = next(c for sh in d.sheets for c in sh.comps if c["type"] == "LOGO24")
    mcb = next(c for sh in d.sheets for c in sh.comps if c["type"] == "MT2P")
    s2 = next(c for sh in d.sheets for c in sh.comps if c["type"] == "PB_NO")
    s.toggle(mcb["id"])
    for _ in range(30):
        s.step(0.1)
    assert not s.dev_state[logo["id"]]["m"][0], "M1 no se activa sin pulsar la marcha"
    s.press(s2["id"]); s.step(0.1); s.step(0.1); s.release(s2["id"])
    visto = set()
    for _ in range(400):
        s.step(0.1)
        visto.add(tuple(bool(x) for x in s.dev_state[logo["id"]]["q"][:4]))
    assert (True, False, False, False) in visto and (True, False, False, True) in visto, "A+ y después C+"
    assert not any(s.dev_state[logo["id"]]["q"][:4]) and not s.dev_state[logo["id"]]["m"][0], "al terminar vuelve al reposo"
    assert all(abs(s.cyl_pos[i] - v) < 1e-6 for i, v in ((33, 0), (34, 1), (35, 0))), "los cilindros vuelven a su posición inicial"


def test_ejemplo_de_cilindros_con_el_grafcet_hace_lo_mismo():
    d = ejemplos.EJEMPLOS["cilindros"][1]()
    gr = next(h for h in d.sheets if h.kind == "grafcet")
    ct = next(h for h in d.sheets if h.kind == "contactos")
    gr.simular, ct.simular = True, False
    s = Simulator(d)
    logo = next(c for sh in d.sheets for c in sh.comps if c["type"] == "LOGO24")
    mcb = next(c for sh in d.sheets for c in sh.comps if c["type"] == "MT2P")
    s2 = next(c for sh in d.sheets for c in sh.comps if c["type"] == "PB_NO")
    s.toggle(mcb["id"])
    for _ in range(30):
        s.step(0.1)
    assert not any(s.dev_state[logo["id"]]["q"][:4]), "en reposo no hay salidas"
    s.press(s2["id"]); s.step(0.1); s.step(0.1); s.release(s2["id"])
    visto = set()
    for _ in range(500):
        s.step(0.1)
        visto.add(tuple(bool(x) for x in s.dev_state[logo["id"]]["q"][:4]))
    assert (True, False, False, False) in visto and (True, False, False, True) in visto, "A+ y después C+"
    assert not any(s.dev_state[logo["id"]]["q"][:4]), "al terminar vuelve al reposo"
    assert all(abs(s.cyl_pos[i] - v) < 1e-6 for i, v in ((33, 0), (34, 1), (35, 0))), "los cilindros vuelven a su posición inicial"


def test_ejemplo_de_residuos():
    d = ejemplos.EJEMPLOS["residuos"][1]()
    assert len(d.sheets) == 9 and d.sheets[1].kind == "portada"
    assert d.info.get("title") == "Línea procesado residuos urbanos"
    Simulator(d)


def test_marcha_paro():
    p = marcha_paro()
    sim = Simulator(p)
    s0, s1 = comp(p, "PB_NC", "S0"), comp(p, "PB_NO", "S1")
    assert not sim.outputs.get("-K1") and not lamp_on(sim, p)
    sim.press(s1["id"])
    assert sim.outputs["-K1"] and lamp_on(sim, p), "K1 debe activarse al pulsar marcha"
    sim.release(s1["id"])
    assert sim.outputs["-K1"] and lamp_on(sim, p), "K1 debe mantenerse por enclavamiento"
    sim.press(s0["id"])
    assert not sim.outputs["-K1"] and not lamp_on(sim, p), "El paro debe desactivar K1"
    sim.release(s0["id"])
    assert not sim.outputs["-K1"], "Sin marcha, K1 no debe rearmarse"


def test_cortocircuito():
    p = Project()
    p.add_comp("X_L", 0, 0)
    p.add_comp("X_N", 100, 0)
    p.add_wire(0, 20, 100, 20)
    sim = Simulator(p)
    assert sim.last.short


def test_cortocircuito_entre_fases():
    p = Project()
    p.add_comp("X_L123", 0, 0)
    p.add_wire(-40, 20, 0, 20)                  # L1 con L2
    assert Simulator(p).last.short


def test_union_en_t():
    """Un cable que termina en mitad de otro debe conectar con él."""
    p = Project()
    p.add_comp("X_L", 0, 0)
    p.add_wire(0, 20, 0, 100)           # vertical largo
    p.add_comp("LAMP", 40, 80, label="H1")
    p.add_wire(0, 40, 40, 40)           # sale de la mitad del vertical
    p.add_comp("X_N", 40, 160, rot=2)
    p.add_wire(40, 120, 40, 140)
    sim = Simulator(p)
    assert lamp_on(sim, p)


def test_motor_directo():
    p = _motor_directo()
    sim = Simulator(p)
    q1, m1 = comp(p, "DISC3", "Q1"), comp(p, "MOT_JA", "M1")
    s0, s1 = comp(p, "PB_NC", "S0"), comp(p, "PB_NO", "S1")
    f2 = comp(p, "RT3", "F2")

    def motor():
        return sim.is_active(m1)

    assert not sim.outputs.get("-K1") and not motor()
    sim.press(s1["id"])                  # mando alimentado sin pasar por Q1
    assert sim.outputs["-K1"], "El mando no depende del seccionador"
    assert not motor(), "Con Q1 abierto el motor no gira"
    sim.release(s1["id"])
    sim.toggle(q1["id"])                 # cerrar Q1
    assert motor(), "K1 enclavado y Q1 cerrado: el motor gira"
    assert lamp_on(sim, p)
    sim.press(s0["id"])
    sim.release(s0["id"])
    assert not motor() and not sim.outputs["-K1"], "S0 para el motor"
    sim.press(s1["id"])
    sim.release(s1["id"])
    assert motor()
    sim.toggle_trip(f2["label"])         # sobrecarga
    assert not motor() and not sim.outputs["-K1"], "El térmico debe parar el motor"
    sim.press(s1["id"])
    sim.release(s1["id"])
    assert not motor(), "Con el térmico disparado no se puede arrancar"
    sim.toggle_trip(f2["label"])         # rearme
    sim.press(s1["id"])
    sim.release(s1["id"])
    assert motor(), "Tras rearmar vuelve a arrancar"
    assert not sim.last.short


def test_motor_dos_hojas():
    d = _motor_dos_hojas()
    assert [s.name for s in d.sheets] == ["Potencia", "Mando"]
    pot, man = d.sheets
    sim = Simulator(d)
    m1 = comp(pot, "MOT_JA", "M1")
    q1, f2 = comp(pot, "DISC3", "Q1"), comp(pot, "RT3", "F2")
    s1, s0 = comp(man, "PB_NO", "S1"), comp(man, "PB_NC", "S0")
    sim.toggle(q1["id"])
    assert not sim.is_active(m1)
    sim.press(s1["id"])                     # la bobina (Mando) cierra el contactor (Potencia)
    sim.release(s1["id"])
    assert sim.outputs["-K1"] and sim.is_active(m1), "K1 enlaza las dos hojas"
    assert sim.is_active(comp(man, "LAMP", "H1"))
    sim.toggle_trip(f2["label"])            # el térmico (Potencia) abre su contacto (Mando)
    assert not sim.outputs["-K1"] and not sim.is_active(m1)
    sim.toggle_trip(f2["label"])
    sim.press(s0["id"])
    sim.release(s0["id"])
    assert not sim.is_active(m1)
    assert not sim.last.short


def test_contacto_sigue_a_pulsador_o_interruptor():
    """Un contacto auxiliar con la etiqueta de un pulsador o interruptor se mueve con él."""
    p = Project()
    p.add_comp("X_L", 0, 0)
    p.add_wire(0, 20, 0, 40)
    p.add_comp("CONT_NO", 0, 80, label="-S9")
    p.add_wire(0, 120, 0, 140)
    p.add_comp("LAMP", 0, 180, label="H1")
    p.add_wire(0, 220, 0, 240)
    p.add_comp("X_N", 0, 260, rot=2)
    p.add_comp("PB_NO", 200, 80, label="-S9")           # el pulsador no está en el circuito
    sim = Simulator(p)
    assert not lamp_on(sim, p)
    sim.press(comp(p, "PB_NO", "-S9")["id"])
    assert lamp_on(sim, p), "pulsar S9 cierra el contacto con su misma etiqueta"
    sim.release(comp(p, "PB_NO", "-S9")["id"])
    assert not lamp_on(sim, p)


def test_contactos_de_disparo():
    """NC cierra en reposo y abre al disparar; NA al contrario. Clic = disparo por etiqueta."""
    p = Project()
    p.add_comp("X_L", 0, 0)
    p.add_wire(0, 20, 0, 40)
    nc = p.add_comp("TRIP_OL_NC", 0, 80, label="-Q1")
    no = p.add_comp("TRIP_SC_NO", 200, 80, label="-Q1")
    p.add_wire(0, 120, 0, 140)
    p.add_comp("LAMP", 0, 180, label="H1")
    p.add_wire(0, 220, 0, 240)
    p.add_comp("X_N", 0, 260, rot=2)
    sim = Simulator(p)
    assert lamp_on(sim, p) and sim.is_closed(nc) and not sim.is_closed(no)
    sim.toggle_trip("-Q1")
    assert not lamp_on(sim, p) and not sim.is_closed(nc) and sim.is_closed(no)
    sim.toggle_trip("-Q1")
    assert lamp_on(sim, p)


def test_contacto_conmutado():
    """El común va al NC en reposo y al NA cuando se acciona la bobina de su etiqueta."""
    p = Project()
    p.add_comp("X_L", 0, 0); p.add_wire(0, 20, 0, 40)
    co = p.add_comp("CONT_CO", 0, 80, label="-K1")             # común (0,40), NC (-20,120), NA (20,120)
    p.add_comp("LAMP", -20, 160, label="H1"); p.add_wire(-20, 120, -20, 120)
    p.add_comp("LAMP", 20, 160, label="H2")
    p.add_comp("X_N", -20, 240, rot=2); p.add_comp("X_N", 20, 240, rot=2)
    p.add_wire(-20, 200, -20, 220); p.add_wire(20, 200, 20, 220)
    sim = Simulator(p)
    h1, h2 = comp(p, "LAMP", "H1"), comp(p, "LAMP", "H2")
    assert sim.is_active(h1) and not sim.is_active(h2)
    sim.toggle_trip("-K1")                                     # accionado por etiqueta
    assert not sim.is_active(h1) and sim.is_active(h2)


def test_conmutadores_y_selectores():
    """Cada posición une los terminales que indica SELECTORS; el clic pasa a la siguiente."""
    from model import SELECTORS
    p = Project()
    p.add_comp("X_L", 0, 0); p.add_wire(0, 20, 0, 40)
    s3 = p.add_comp("SEL3_I0II", 0, 80, label="-S1")      # común (0,40), 2 (-20,120), 3 (20,120)
    p.add_comp("LAMP", -20, 160, label="H1"); p.add_comp("LAMP", 20, 160, label="H2")
    p.add_comp("X_N", -20, 240, rot=2); p.add_comp("X_N", 20, 240, rot=2)
    p.add_wire(-20, 200, -20, 220); p.add_wire(20, 200, 20, 220)
    sim = Simulator(p)
    h1, h2 = comp(p, "LAMP", "H1"), comp(p, "LAMP", "H2")
    assert sim.position(s3) == 1 and not sim.is_active(h1) and not sim.is_active(h2), "posición 0"
    sim.cycle(s3)
    assert sim.position(s3) == 2 and not sim.is_active(h1) and sim.is_active(h2), "posición II"
    sim.cycle(s3)
    assert sim.position(s3) == 0 and sim.is_active(h1) and not sim.is_active(h2), "posición I"
    assert all(len(v["links"]) >= 2 for v in SELECTORS.values())

    q = Project()                                          # cruzamiento: 1-4 y 2-3, o 1-3 y 2-4
    q.add_comp("X_L", -20, 0); q.add_wire(-20, 20, -20, 40)
    q.add_comp("X_N", 20, 0); q.add_wire(20, 20, 20, 40)
    x = q.add_comp("CROSS", 0, 80, label="-S2")           # 1 (-20,40) 2 (20,40) 3 (-20,120) 4 (20,120)
    q.add_comp("LAMP", 0, 200, label="H1")
    q.add_wire(-20, 120, -20, 160); q.add_wire(-20, 160, -20, 160)
    sim = Simulator(q)
    assert sim.position(x) == 0
    sim.cycle(x)
    assert sim.position(x) == 1


def test_conmutados_de_final_de_carrera_y_disparo():
    p = Project()
    ls = p.add_comp("LS_CO", 0, 0, label="-S5")
    tr = p.add_comp("TRIP_OL_CO", 200, 0, label="-Q5")
    sim = Simulator(p)
    assert not sim.is_closed(ls) and not sim.is_closed(tr)
    sim.press(ls["id"]); sim.toggle_trip("-Q5")
    assert sim.is_closed(ls) and sim.is_closed(tr), "pulsado/disparado: común con NA"
    sim.release(ls["id"])
    assert not sim.is_closed(ls)


def test_telerruptor_y_biestable():
    """Telerruptor: cada impulso cambia el estado. Biestable: A1 conecta y B1 desconecta."""
    p = Project()
    pb = p.add_comp("PB_NO", 0, 0, label="-S1")             # terminales (0,-40) y (0,40)
    p.add_comp("X_L", 0, -80); p.add_wire(0, -60, 0, -40)
    p.add_comp("TELERR", 0, 120, label="-K1")               # A1 (0,80), A2 (0,160)
    p.add_wire(0, 40, 0, 80)
    p.add_comp("X_N", 0, 180, rot=2)
    p.add_wire(0, 160, 0, 160)
    p.add_comp("CONT_NO", 300, 0, label="-K1")
    sim = Simulator(p)
    c = comp(p, "CONT_NO", "-K1")
    assert not sim.is_closed(c)
    sim.press(pb["id"]); sim.release(pb["id"])
    assert sim.is_closed(c), "el primer impulso conecta"
    sim.press(pb["id"]); sim.release(pb["id"])
    assert not sim.is_closed(c), "el segundo desconecta"
    sim.press(pb["id"]); sim.release(pb["id"])
    assert sim.is_closed(c)


def test_rele_biestable():
    p = Project()
    p.add_comp("X_L", -20, -80); p.add_wire(-20, -60, -20, -40)
    p.add_comp("X_L", 20, -80); p.add_wire(20, -60, 20, -40)
    s = p.add_comp("PB_NO", -20, 0, label="-S1")            # conecta (A1)
    r = p.add_comp("PB_NO", 20, 0, label="-S2")             # desconecta (B1)
    p.add_comp("BIESTABLE", 0, 160, label="-K1")            # A1 (-20,120) B1 (20,120) A2 (0,200)
    p.add_wire(-20, 40, -20, 120); p.add_wire(20, 40, 20, 120)
    p.add_comp("X_N", 0, 220, rot=2)
    p.add_comp("CONT_NO", 300, 0, label="-K1")
    sim = Simulator(p)
    c = comp(p, "CONT_NO", "-K1")
    assert not sim.is_closed(c)
    sim.press(s["id"]); sim.release(s["id"])
    assert sim.is_closed(c), "A1 conecta y se mantiene"
    sim.press(r["id"]); sim.release(r["id"])
    assert not sim.is_closed(c), "B1 desconecta"


def test_electrovalvula_y_estado_visible():
    p = Project()
    p.add_comp("X_L", 0, 0); p.add_wire(0, 20, 0, 40)
    v = p.add_comp("VALVE", 0, 80, label="-Y1")            # A1 (0,40), A2 (0,120)
    p.add_comp("X_N", 0, 140, rot=2)
    p.add_comp("CONT_NO", 300, 0, label="-Y1")
    sim = Simulator(p)
    assert sim.is_active(v) and sim.is_closed(comp(p, "CONT_NO", "-Y1"))

    q = Project()
    pb = q.add_comp("PB_NO", 0, 0, label="-S1")
    q.add_comp("X_L", 0, -80); q.add_wire(0, -60, 0, -40)
    t = q.add_comp("TELERR", 0, 120, label="-K1"); q.add_wire(0, 40, 0, 80)
    q.add_comp("X_N", 0, 180, rot=2)
    sim = Simulator(q)
    assert not sim.is_active(t)
    sim.press(pb["id"]); sim.release(pb["id"])
    assert sim.is_active(t), "el telerruptor conectado se ve activado aunque ya no haya pulso"
    sim.press(pb["id"]); sim.release(pb["id"])
    assert not sim.is_active(t)


def test_temporizadores():
    sim, sw, tm = _circuito_temporizador("TON", delay=2.0)             # a la conexión
    sim.toggle(sw["id"]); _avanza(sim, 1.0)
    assert not sim.outputs.get("-KT1")
    _avanza(sim, 1.2)
    assert sim.outputs.get("-KT1")
    sim.toggle(sw["id"])
    assert not sim.outputs.get("-KT1"), "TON: se apaga al instante"

    sim, sw, tm = _circuito_temporizador("TOFF", delay=2.0)            # a la desconexión
    sim.toggle(sw["id"]); sim.step(0.1)
    assert sim.outputs.get("-KT1"), "TOFF: se activa al instante"
    sim.toggle(sw["id"]); _avanza(sim, 1.0)
    assert sim.outputs.get("-KT1"), "TOFF: sigue activo durante el retardo"
    _avanza(sim, 1.2)
    assert not sim.outputs.get("-KT1")

    sim, sw, tm = _circuito_temporizador("TONOFF", delay=1.0, delay_off=2.0)
    sim.toggle(sw["id"]); _avanza(sim, 0.5)
    assert not sim.outputs.get("-KT1")
    _avanza(sim, 0.8)
    assert sim.outputs.get("-KT1")
    sim.toggle(sw["id"]); _avanza(sim, 1.0)
    assert sim.outputs.get("-KT1")
    _avanza(sim, 1.2)
    assert not sim.outputs.get("-KT1")

    sim, sw, tm = _circuito_temporizador("FLASH", delay=1.0, delay_off=1.0)
    sim.toggle(sw["id"]); sim.step(0.05)
    assert sim.outputs.get("-KT1")
    _avanza(sim, 1.0)
    assert not sim.outputs.get("-KT1"), "intermitente: fase inactiva"
    _avanza(sim, 1.0)
    assert sim.outputs.get("-KT1"), "intermitente: vuelve a activarse"


def test_contactos_temporizados():
    sim, sw, tm = _circuito_temporizador("TON", delay=2.0)
    p = sim.project
    aux = p.add_comp("CONT_NO", 600, 0, label="-KT1")
    no = p.add_comp("TC_ON_NO", 300, 0, label="-KT1")
    nc = p.add_comp("TC_ON_NC", 400, 0, label="-KT1")
    sim = Simulator(p)
    assert not sim.is_closed(no) and sim.is_closed(nc)
    sim.toggle(sw["id"])
    _avanza(sim, 1.0)
    assert not sim.is_closed(no) and sim.is_closed(nc), "sigue al temporizador: aún no"
    assert sim.is_closed(aux), "el contacto normal cambia al alimentarse la bobina"
    _avanza(sim, 1.5)
    assert sim.is_closed(no) and not sim.is_closed(nc)
    otro = p.add_comp("TC_OFF_NO", 500, 0, label="-KT1")
    sim = Simulator(p)
    sim.toggle(sw["id"]); _avanza(sim, 3.0)
    assert not sim.is_closed(otro), "a la desconexión no sigue a un TON"
    assert "delay" not in TIMER_PARAMS.get("TC_ON_NO", [])


def test_contactos_de_potencia_2p_3p_4p():
    for n in (2, 3, 4):
        k = f"CONT_P{n}"
        assert len(TYPES[k]["terms"]) == 2 * n and len(TERM_NAMES[k]) == 2 * n
        assert all(x % 20 == 0 and y % 20 == 0 for x, y in TYPES[k]["terms"])
    p = Project()
    p.add_comp("X_L", 0, 0); p.add_wire(0, 20, 0, 40)
    sw = p.add_comp("SW_NO", 0, 80, label="-S1"); p.add_wire(0, 120, 0, 160)
    p.add_comp("COIL", 0, 200, label="-KM1"); p.add_comp("X_N", 0, 260, rot=2)
    cp = p.add_comp("CONT_P3", 300, 0, label="-KM1")
    sim = Simulator(p)
    assert not sim.is_closed(cp)
    sim.toggle(sw["id"])
    assert sim.is_closed(cp)


def test_contadores():
    sim, pb, ct, p = _circuito_contador("CTUD", cnt_on=2)
    aux = comp(p, "CONT_NO", "-C1")
    assert sim.count.get(ct["id"], 0) == 0 and not sim.is_closed(aux)
    _pulso(sim, pb)
    assert sim.count[ct["id"]] == 1 and not sim.is_closed(aux)
    _pulso(sim, pb)
    assert sim.count[ct["id"]] == 2 and sim.is_closed(aux), "al llegar a ON se activa"
    sim, pb, ct, p = _circuito_contador("CTDIR", dir_alta=True)
    _pulso(sim, pb); _pulso(sim, pb)
    assert sim.count[ct["id"]] == -2, "DIR alimentada: baja"
    sim, pb, ct, p = _circuito_contador("CTDIR")
    _pulso(sim, pb)
    assert sim.count[ct["id"]] == 1, "DIR sin alimentar: sube"
    sim, pb, ct, p = _circuito_contador("CTUD")
    assert [k for k in TYPES if TYPES[k]["kind"] == "counter"] == ["CTUD", "CTDIR"]


def test_seccionadores_y_fusibles():
    from model import TERM_NAMES, MANUAL_SWITCHES, SUBCATEGORIES
    for k in ("FUSE1P", "FUSE3P", "FUSE1N", "FUSE3N", "FSW1", "FSW1N", "FSW3", "FSW3N", "DISC2", "DISC3", "DISC4",
              "MT1P", "MT1N", "MT2P", "MT3P", "MT3N", "MT4P", "RCD2", "RCD4", "SPD1", "SPD3", "OVP1", "OVP3", "SPDC1", "SPDC3", "RT3", "GM3", "DMAG3", "TR1", "TR3", "AT1", "AT3", "R1", "R3", "POT"):
        assert len(TYPES[k]["terms"]) == len(TERM_NAMES[k])
        assert all(x % 20 == 0 and y % 20 == 0 for x, y in TYPES[k]["terms"]), k
    assert set(SUBCATEGORIES[1][0][2]) <= set(dict(GROUPS)["Dispositivos de protección"])
    for k in ("FSW3", "DISC3", "MT3N", "MT4P", "RCD4", "OVP1", "OVP3", "SPDC1", "SPDC3", "GM3", "DMAG3"):
        p = Project()
        pwr = p.add_comp("X_L123", 100, 100) if "X_L123" in TYPES else None
        q = p.add_comp(k, 200, 200)
        sim = Simulator(p)
        assert not sim.is_closed(q), "los seccionadores empiezan abiertos"
        sim.toggle(q["id"])
        assert sim.is_closed(q) and k in MANUAL_SWITCHES
    pr = Project()
    rt = pr.add_comp("RT3", 0, 0, label="F2")
    sm = Simulator(pr)
    assert sm.is_closed(rt), "el relé térmico conduce hasta que dispara"
    sm.toggle_trip(rt["label"])
    assert not sm.is_closed(rt), "disparado, abre"
    f = Project().add_comp("FUSE3N", 0, 0)
    assert min(y for _, y in TYPES["DISC3"]["terms"]) == -40, "cuatro cuadrículas de alto"
    assert TYPES["FSW3"]["terms"][2][0] - TYPES["FSW3"]["terms"][0][0] == 40, "dos cuadrículas entre polos"
    assert Simulator(Project()).is_closed(f), "los fusibles conducen siempre"


def test_motores_nuevos():
    from model import term_points, MOTORS
    for k in MOTORS:
        assert all(x % 20 == 0 and y % 20 == 0 for x, y in TYPES[k]["terms"]), k
    p = Project()
    m = p.add_comp("MOT_JA", 400, 200)
    pts = term_points(m)
    srcs = [p.add_comp(k, 100 + 40 * i, 100) for i, k in enumerate(("X_L", "X_L", "X_L"))]
    for i, ph in enumerate(("X_L123",)):
        b = p.add_comp(ph, 400, 100)
    # trifásico: L1, L2, L3 en U1, V1, W1
    for i, tp in enumerate(term_points(b)):
        p.add_wire(tp[0], tp[1], pts[i][0], pts[i][1])
    assert Simulator(p).is_active(m), "el motor trifásico gira con las tres fases"
    q = Project()
    d = q.add_comp("MOT_DCPM", 400, 200)
    f = q.add_comp("X_PM", 400, 100)
    for i, tp in enumerate(term_points(f)):
        q.add_wire(tp[0], tp[1], term_points(d)[i][0], term_points(d)[i][1])
    assert Simulator(q).is_active(d), "el motor de continua gira con + y −"


def test_dispositivos_de_proteccion():
    from model import term_points
    p = Project()
    q = p.add_comp("MT1P", 200, 200, label="-Q1")
    aux = p.add_comp("CONT_NO", 400, 200, label="-Q1")      # contacto normal asociado
    auxn = p.add_comp("CONT_NC", 500, 200, label="-Q1")
    trip = p.add_comp("TRIP_OL_NO", 600, 200, label="-Q1")  # contacto de disparo
    s = Simulator(p)
    assert not s.is_closed(aux) and s.is_closed(auxn) and not s.is_closed(trip)
    s.protection_click(q["id"])                              # cierra a mano
    assert s.is_closed(q) and s.is_closed(aux) and not s.is_closed(auxn) and not s.is_closed(trip)
    s.protection_trip(q["id"])                               # sobreintensidad
    assert not s.is_closed(q) and "-Q1" in s.tripped
    assert not s.is_closed(aux) and s.is_closed(auxn), "los contactos normales siguen al estado abierto"
    assert s.is_closed(trip), "el de disparo señaliza"
    s.protection_click(q["id"])                              # rearme: sigue abierto
    assert "-Q1" not in s.tripped and not s.is_closed(q) and not s.is_closed(trip)
    s.protection_click(q["id"])
    assert s.is_closed(q) and s.is_closed(aux)
    s.protection_click(q["id"])                              # abrir a mano no es disparo
    assert not s.is_closed(q) and not s.tripped
    s.protection_trip(q["id"])
    assert not s.tripped, "solo se dispara estando cerrado"
    f = p.add_comp("FUSE1P", 200, 400, label="-F1")
    s = Simulator(p)
    assert s.is_closed(f)
    s.protection_click(f["id"])
    assert not s.is_closed(f) and "-F1" in s.tripped, "un clic funde el fusible"
    s.protection_click(f["id"])
    assert s.is_closed(f) and not s.tripped, "otro clic lo repone"
    dsc = p.add_comp("DISC3", 200, 500, label="-Q9")
    s = Simulator(p)
    s.protection_click(dsc["id"])
    assert s.is_closed(dsc)
    s.protection_trip(dsc["id"])
    assert s.is_closed(dsc) and not s.tripped, "el seccionador no simula fallo"

    # los limitadores de sobretensiones transitorias no disparan
    spd = p.add_comp("SPD3", 200, 600, label="-F5")
    s = Simulator(p)
    s.protection_trip(spd["id"])
    assert not s.tripped


def test_bobinas_de_minima_tension_y_apertura():
    def montaje(tipo):
        p = Project()
        p.add_comp("X_L", 100, 100, label="L")
        sw = p.add_comp("SW_NO", 100, 200)
        bob = p.add_comp(tipo, 100, 320, label="-Q1")
        p.add_comp("X_N", 100, 440, rot=2, label="N")
        for a, b in ((120, 160), (240, 280), (360, 420)):
            p.add_wire(100, a, 100, b)
        mt = p.add_comp("MT1P", 500, 300, label="-Q1")
        aux = p.add_comp("CONT_NO", 700, 300, label="-Q1")
        return p, sw, bob, mt, aux
    # mínima tensión: sin tensión no deja cerrar; con tensión sí; si se pierde, abre
    p, sw, bob, mt, aux = montaje("COIL_UV")
    s = Simulator(p)
    s.protection_click(mt["id"])
    assert not s.is_closed(mt), "sin tensión en la bobina no se puede cerrar"
    s.toggle(sw["id"])
    assert s.is_active(bob)
    s.protection_click(mt["id"])
    assert s.is_closed(mt) and s.is_closed(aux)
    s.toggle(sw["id"])                                        # se pierde la tensión
    assert not s.is_active(bob) and not s.is_closed(mt) and not s.is_closed(aux)
    assert not s.tripped, "la apertura por mínima tensión no es un disparo"
    # apertura: alimentada abre y no deja cerrar; sin alimentar se puede cerrar
    p, sw, bob, mt, aux = montaje("COIL_SHUNT")
    s = Simulator(p)
    s.protection_click(mt["id"])
    assert s.is_closed(mt)
    s.toggle(sw["id"])                                        # se alimenta la bobina de apertura
    assert not s.is_closed(mt)
    s.protection_click(mt["id"])
    assert not s.is_closed(mt), "mientras esté alimentada no se puede cerrar"
    s.toggle(sw["id"])
    s.protection_click(mt["id"])
    assert s.is_closed(mt)
    # las bobinas de disparo no mueven contactos normales por sí mismas
    p, sw, bob, mt, aux = montaje("COIL_SHUNT")
    s = Simulator(p)
    s.toggle(sw["id"])
    assert not s.is_closed(aux)


def test_detectores_inductivos():
    from model import term_points, DETECTORS
    for k in DETECTORS:
        assert all(x % 20 == 0 and y % 20 == 0 for x, y in TYPES[k]["terms"]), k

    def montaje(tipo, npn, cargo_a):
        p = Project()
        f = p.add_comp("X_PM", 100, 100)
        d = p.add_comp(tipo, 400, 200)
        if npn:
            d["npn"] = True
        lamp = p.add_comp("LAMP", 700, 200)
        fp, dp, lp = term_points(f), term_points(d), term_points(lamp)
        p.add_wire(fp[0][0], fp[0][1], dp[0][0], dp[0][1])      # + a +
        p.add_wire(fp[1][0], fp[1][1], dp[1][0], dp[1][1])      # - a -
        p.add_wire(dp[2][0], dp[2][1], lp[0][0], lp[0][1])      # S a la carga
        o = dp[1] if cargo_a == "-" else dp[0]
        p.add_wire(lp[1][0], lp[1][1], o[0], o[1])
        return p, d, lamp
    for tipo, activo_al_detectar in (("DET3_NO", True), ("DET3_NC", False)):
        p, d, lamp = montaje(tipo, False, "-")                 # PNP: carga entre S y -
        s = Simulator(p)
        assert s.is_active(lamp) == (not activo_al_detectar)
        s.toggle(d["id"])
        assert s.is_active(lamp) == activo_al_detectar, tipo
        p, d, lamp = montaje(tipo, True, "+")                  # NPN: carga entre + y S
        s = Simulator(p)
        assert s.is_active(lamp) == (not activo_al_detectar)
        s.toggle(d["id"])
        assert s.is_active(lamp) == activo_al_detectar, tipo
        p, d, lamp = montaje(tipo, True, "-")                  # NPN con carga al -: nunca
        s = Simulator(p)
        s.toggle(d["id"])
        assert not s.is_active(lamp)
    # 2 hilos: en serie con la carga
    p = Project()
    f = p.add_comp("X_PM", 100, 100)
    d = p.add_comp("DET2_NO", 400, 200)
    lamp = p.add_comp("LAMP", 700, 200)
    fp, dp, lp = term_points(f), term_points(d), term_points(lamp)
    p.add_wire(fp[0][0], fp[0][1], dp[0][0], dp[0][1])
    p.add_wire(dp[1][0], dp[1][1], lp[0][0], lp[0][1])
    p.add_wire(lp[1][0], lp[1][1], fp[1][0], fp[1][1])
    s = Simulator(p)
    assert not s.is_active(lamp)
    s.toggle(d["id"])
    assert s.is_active(lamp)


def test_haces_de_tres_cables():
    import haces
    h = haces.bundle([(0, 0), (0, 100), (100, 100)])
    assert h[0] == [(0, 0), (0, 100), (100, 100)]
    assert h[1][0] == (40, 0) and h[2][0] == (80, 0), "dos cuadrículas entre cables"
    assert h[1][1] == (40, 60) and h[2][1] == (80, 20), "esquinas ingleteadas, sin cruces"
    e = haces.bundle([(0, 0), (0, 100), (100, 100)], staggered=True)
    assert [p[0] for p in e] == [(0, 0), (40, 0), (80, 0)], "empiezan alineados"
    assert e[1][-1] == (60, 60) and e[2][-1] == (80, 20), "L2 acaba 2 cuadrículas antes; L3 en la esquina"
    r = haces.bundle([(0, 0), (100, 0)], True)
    assert [p[-1] for p in r] == [(100, 0), (60, 40), (20, 80)], "terminan escalonados, de 2 en 2"
    assert haces.add_points([(0, 0), (0, 40)], [(0, 80)]) == [(0, 0), (0, 80)], "tramos alineados se funden"


def test_sentido_de_giro_motor_trifasico():
    p, m = _motor_con_fases(["L1", "L2", "L3"])
    sim = Simulator(p)
    assert sim.is_active(m) and sim.direction(m) == 1
    p, m = _motor_con_fases(["L2", "L3", "L1"])
    sim = Simulator(p)
    assert sim.is_active(m) and sim.direction(m) == 1, "permutación cíclica: mismo sentido"
    p, m = _motor_con_fases(["L2", "L1", "L3"])
    sim = Simulator(p)
    assert sim.is_active(m) and sim.direction(m) == -1, "dos fases intercambiadas: sentido inverso"


def test_temporizador_contorno_rojo_mientras_cuenta():
    import export, symbols
    from export import parse_color
    sim, sw, tm = _circuito_temporizador("TON", delay=2.0)

    def caja():
        R = export.Recorder()
        symbols.draw_component(R, tm, w2s=lambda x, y: (x, y), scale=1, base="#000000",
                               sel_color="#00f", sim=sim, pot_color=lambda v: "#000000")
        return [it for it in R.items if it["k"] == "poly" and len(it["pts"]) == 8][0]
    b = caja()
    assert b["color"] == parse_color("#000000") and not b["fill"], "sin alimentar: negro y vacío"
    sim.toggle(sw["id"]); _avanza(sim, 1.0)
    b = caja()
    assert b["color"] == parse_color("#d32f2f") and not b["fill"], "contando: contorno rojo, sin relleno"
    _avanza(sim, 1.5)
    b = caja()
    assert b["fill"] == parse_color("#bdbdbd"), "terminada la cuenta: relleno gris"


def test_termostato():
    from model import SUBCATEGORIES, GROUPS
    dentro = {k for _, _, ks in SUBCATEGORIES[3] for k in ks}
    assert "THERMO" not in dentro and "PRESS" not in dentro, "el termostato y el presostato salen sueltos, al nivel de las subcategorías"
    assert "THERMO" in dict(GROUPS)["Sensores y detectores"]
    p = Project()
    t = p.add_comp("THERMO", 100, 100, 0)
    assert t["label"].startswith("-B")
    sim = Simulator(p)
    assert not sim.is_closed(t)
    sim.toggle(t["id"])
    assert sim.is_closed(t), "queda cerrado hasta que se vuelva a pulsar"
    sim.toggle(t["id"])
    assert not sim.is_closed(t)


def test_presostato():
    from model import GROUPS
    assert "PRESS" in dict(GROUPS)["Sensores y detectores"]
    p = Project()
    t = p.add_comp("PRESS", 100, 100, 0)
    sim = Simulator(p)
    assert not sim.is_closed(t)
    sim.toggle(t["id"])
    assert sim.is_closed(t)
    sim.toggle(t["id"])
    assert not sim.is_closed(t)


def test_pedal_y_llave():
    p = Project()
    pn = p.add_comp("PEDAL_NO", 100, 100, 0)
    pc = p.add_comp("PEDAL_NC", 200, 100, 0)
    kn = p.add_comp("KEY_NO", 300, 100, 0)
    kc = p.add_comp("KEY_NC", 400, 100, 0)
    sim = Simulator(p)
    assert not sim.is_closed(pn) and sim.is_closed(pc) and not sim.is_closed(kn) and sim.is_closed(kc)
    sim.press(pn["id"]); sim.press(pc["id"])               # el pedal solo conduce mientras se pisa
    assert sim.is_closed(pn) and not sim.is_closed(pc)
    sim.release(pn["id"]); sim.release(pc["id"])
    assert not sim.is_closed(pn) and sim.is_closed(pc)
    sim.toggle(kn["id"]); sim.toggle(kc["id"])             # la llave se queda en su posición
    assert sim.is_closed(kn) and not sim.is_closed(kc)
    sim.toggle(kn["id"]); sim.toggle(kc["id"])
    assert not sim.is_closed(kn) and sim.is_closed(kc)


def ejecutar(solo=None):
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")


def test_barrera_reflex_conmutada():
    """La salida de la barrera reflex es conmutada: en reposo 3 con 4; con el haz interrumpido (clic) 3 con 5."""
    p = Project()
    b = p.add_comp("BARR_REFLEX", 400, 400, label="-B1")
    tp = term_points(b)
    p.add_comp("X_L", tp[2][0], tp[2][1] - 20, label="L")          # alimenta el terminal 3 (común)
    s = Simulator(p)
    pot = lambda i: s.potential(tp[i], 0)
    assert pot(2) and pot(3) and not pot(4), "en reposo el común llega al 4"
    s.toggle(b["id"])
    assert pot(4) and not pot(3), "con el haz interrumpido pasa al 5"
    s.toggle(b["id"])
    assert pot(3) and not pot(4)
