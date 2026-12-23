"""Pruebas del temporizador ABB CT-MFS.21S y del marco de dispositivos reales (sin interfaz).
Ejecutar: python tests/test_ct_mfs.py   (test_sim.py también las ejecuta)"""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document, Project
from sim import Simulator


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def _ct_mfs_circuito(n=1):
    """Alimentación -> pulsador -> A1 del CT-MFS.21S (A2 a neutro) y, con su misma etiqueta, un contacto
    temporizado a la conexión NA, otro NC y un contacto normal NA «2» (23-24, sigue a R2). El dial
    «Inst. Del.» está en «D»: R2 se comporta igual que R1 (el modo «I» se prueba aparte)."""
    p = Project()
    p.add_comp("X_L", -100, 0); p.add_wire(-100, 20, -100, 40)
    sw = p.add_comp("SW_NO", -100, 80, label="-S1"); p.add_wire(-100, 120, -100, 220)
    devs = [p.add_comp("CT_MFS21S", 0, 300, label="-KT1")]
    p.add_comp("X_N", -100, 400, rot=2)
    if n == 2:                                                    # segundo dispositivo
        p.add_wire(-100, 160, -500, 160); p.add_wire(-500, 160, -500, 220)
        devs.append(p.add_comp("CT_MFS21S", -400, 300, label="-KT2"))
        p.add_wire(-500, 380, -500, 360); p.add_wire(-500, 380, -100, 380)
    cts = {}
    for i, (t, lbl) in enumerate((("TC_ON_NO", "-KT1"), ("TC_ON_NC", "-KT1"), ("CONT_NO", "-KT1"),
                                  ("TC_ON_NO", "-KT2"))):
        cts[(t, lbl)] = p.add_comp(t, 600 + 100 * i, 100, label=lbl)
        if t == "CONT_NO":
            cts[(t, lbl)]["tn"] = ["23", "24"]
    for d in devs:
        d.update(func=0, inst=0)
    sim = Simulator(p)
    return sim, sw, devs, cts


def test_ct_mfs_dial_de_tiempo_de_0_1_en_0_1():
    from devices import ct_mfs
    for rng, lo in ((2, 0.5), (3, 1.5)):                            # escala blanca y amarilla
        for k in range(0, 1001):
            c = dict(range=rng, pot=k / 1000)
            v = ct_mfs.scale_value(c)
            assert abs(v * 10 - round(v * 10)) < 1e-6, (rng, k, v)
            assert abs(ct_mfs.scale_value(dict(c, pot=ct_mfs.settings(c)[1])) - v) < 1e-9, "estable"
    c = dict(range=2, pot=0.0)
    assert abs(ct_mfs.scale_value(c) - 0.5) < 1e-9
    c["pot"] = ct_mfs.pot_for(c, 3.7)
    assert abs(ct_mfs.scale_value(c) - 3.7) < 1e-9 and abs(ct_mfs.delay_of(c) - 3.7) < 1e-9
    assert abs(ct_mfs.scale_value(dict(range=2, pot=0.5)) - 5.2) < 1e-9, "5,25 salta a 5,2"
    assert abs(ct_mfs.scale_value(dict(range=3, pot=0.0)) - 1.5) < 1e-9 and \
        abs(ct_mfs.scale_value(dict(range=3, pot=1.0)) - 30.0) < 1e-9


def test_ct_mfs_ajustes_y_retardo():
    from devices import ct_mfs
    c = {}
    assert abs(ct_mfs.delay_of(c) - 3600.0) < 1e-9, "por defecto: 1 h"
    assert ct_mfs.FUNCS[ct_mfs.func_of(c)][0] == "ON/OFF", "por defecto: ON/OFF"
    assert ct_mfs.fmt_time(ct_mfs.delay_of(c)) == "1 h"
    c = dict(range=1, pot=0.0)                        # 3 s amarillo: escala 1,5 x 0,1 = 0,15 s
    assert abs(ct_mfs.delay_of(c) - 0.15) < 1e-9
    c = dict(range=1, pot=1.0)
    assert abs(ct_mfs.delay_of(c) - 3.0) < 1e-9
    c = dict(range=0, pot=0.0)                        # 1 s blanco: 0,5 x 0,1 = 0,05 s
    assert abs(ct_mfs.delay_of(c) - 0.05) < 1e-9
    c = dict(range=2, pot=1.0)                        # 10 s blanco: 10 s
    assert abs(ct_mfs.delay_of(c) - 10.0) < 1e-9
    c = dict(range=10, pot=1.0)                       # 300 h
    assert abs(ct_mfs.delay_of(c) - 300 * 3600) < 1e-6
    c = dict(range=8, pot=0.0)                        # 300 min amarillo: 1,5 x 10 min
    assert abs(ct_mfs.delay_of(c) - 15 * 60) < 1e-6
    assert ct_mfs.settings(dict(range=99, pot=7)) == (len(ct_mfs.RANGES) - 1, 1.0)


def test_ct_mfs_retardo_a_la_conexion():
    from devices import ct_mfs
    sim, sw, (d,), cts = _ct_mfs_circuito()
    no, nc, aux = cts[("TC_ON_NO", "-KT1")], cts[("TC_ON_NC", "-KT1")], cts[("CONT_NO", "-KT1")]
    closed = lambda c: sim.is_closed(c)
    assert ct_mfs.leds(d, sim) == (False, False, False, False)
    assert not closed(no) and closed(nc) and not closed(aux)
    d.update(range=2, pot=(3 - 0.5) / 9.5)             # 3 s
    sim.toggle(sw["id"]); _avanza(sim, 2.0)
    assert ct_mfs.leds(d, sim) == (True, True, False, False), "U/T alimentado y contando"
    assert not closed(no) and closed(nc), "los temporizados aún no han conmutado"
    assert not closed(aux), "con «D», R2 (contacto 2x) conmuta igual que R1: aún no"
    _avanza(sim, 1.2)
    assert ct_mfs.leds(d, sim) == (True, False, True, True), "fin de cuenta: R1 y R2"
    assert closed(no) and not closed(nc), "los temporizados conmutan al terminar"
    sim.toggle(sw["id"]); sim.step(0.1)
    assert ct_mfs.leds(d, sim) == (False, False, False, False), "sin alimentación vuelve a reposo"
    assert not closed(no) and closed(nc) and not closed(aux)
    sim.toggle(sw["id"]); _avanza(sim, 1.0)
    assert not ct_mfs.leds(d, sim)[2], "la cuenta vuelve a empezar"


def _ct_mfs_b_circuito(sup=False):
    """CT-MFS.21S en función B: A1-A2 siempre alimentado, un interruptor entre Y1 y Z2 (control) y otro
    entre X1 y Z2 (pausa); contactos temporizados NA / NC y uno normal NA con la misma etiqueta."""
    p = Project()
    p.add_comp("X_L", -100, 0)
    if sup:                                                       # interruptor de alimentación -S0
        ss = p.add_comp("SW_NO", -100, 80, label="-S0")
        p.add_wire(-100, 20, -100, 40); p.add_wire(-100, 120, -100, 220)
    else:
        p.add_wire(-100, 20, -100, 220)
    d = p.add_comp("CT_MFS21S", 0, 300, label="-KT1")
    p.add_comp("X_N", -100, 400, rot=2)
    sy = p.add_comp("SW_NO", 20, 120, label="-S1"); p.add_wire(20, 160, 20, 220)
    sx = p.add_comp("SW_NO", -40, 120, label="-S2"); p.add_wire(-40, 160, -40, 220)
    p.add_wire(-40, 80, 20, 80); p.add_wire(20, 80, 180, 80); p.add_wire(180, 80, 180, 420)
    p.add_wire(180, 420, 80, 420); p.add_wire(80, 420, 80, 380)
    cts = {t: p.add_comp(t, 600 + 100 * i, 100, label="-KT1")
           for i, t in enumerate(("TC_ON_NO", "TC_ON_NC", "CONT_NO", "TC_OFF_NO"))}
    cts["CONT_NO"]["tn"] = ["23", "24"]                           # contacto «2» (R2, con el dial en «D»)
    for i, (t, tn) in enumerate((("CONT_NC", ["21", "22"]), ("CONT_CO", None), ("CONT_P3", None))):
        cts[t + "_extra"] = p.add_comp(t, 1000 + 100 * i, 100, label="-KT1")   # otros tipos de contacto
        if tn:
            cts[t + "_extra"]["tn"] = tn
    d.update(func=1, range=2, pot=(3 - 0.5) / 9.5, inst=0)        # función B, 3 s
    if sup:
        return Simulator(p), sy, sx, d, cts, ss
    return Simulator(p), sy, sx, d, cts


def test_ct_mfs_retardo_a_la_desconexion():
    from devices import ct_mfs
    sim, sy, sx, d, cts = _ct_mfs_b_circuito()
    no, nc, aux, off = (cts[k] for k in ("TC_ON_NO", "TC_ON_NC", "CONT_NO", "TC_OFF_NO"))
    sim.step(0.1)
    assert ct_mfs.leds(d, sim) == (True, False, False, False), "alimentado y sin control: reposo"
    assert not sim.is_closed(no) and sim.is_closed(nc) and not sim.is_closed(aux)
    sim.toggle(sy["id"]); sim.step(0.1)                           # une Y1 con Z2
    assert ct_mfs.leds(d, sim) == (True, False, True, True), "los contactos cambian en el acto"
    assert sim.is_closed(no) and not sim.is_closed(nc) and sim.is_closed(aux) and sim.is_closed(off)
    _avanza(sim, 5.0)
    assert sim.is_closed(no), "mientras haya conexión Y1-Z2 se mantienen"
    sim.toggle(sy["id"]); _avanza(sim, 1.0)                       # se suelta Y1-Z2: empieza la cuenta
    assert ct_mfs.leds(d, sim) == (True, True, True, True), "contando con los contactos aún cambiados"
    assert sim.is_closed(no) and sim.is_closed(aux), "con «D», el contacto 2x sigue a R1"
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                      # X1-Z2: pausa
    assert sim.is_closed(no) and not ct_mfs.leds(d, sim)[1], "en pausa no cuenta"
    sim.toggle(sx["id"]); _avanza(sim, 1.5)                       # continúa: 1 + 1,5 s de 3
    assert sim.is_closed(no), "continúa desde donde estaba"
    _avanza(sim, 1.0)
    assert ct_mfs.leds(d, sim) == (True, False, False, False) and not sim.is_closed(no), "fin de la cuenta"
    assert sim.is_closed(nc)
    sim.toggle(sy["id"]); sim.step(0.1); sim.toggle(sy["id"]); _avanza(sim, 2.0)
    sim.toggle(sy["id"]); sim.step(0.1); sim.toggle(sy["id"]); _avanza(sim, 2.0)
    assert sim.is_closed(no), "si Y1-Z2 vuelve a unirse la cuenta se reinicia"
    _avanza(sim, 1.2)
    assert not sim.is_closed(no)


def test_ct_mfs_funcion_a_ignora_y1_z2():
    sim, sy, sx, d, cts = _ct_mfs_b_circuito()
    d["func"] = 0                                                   # función A: cuenta al alimentar
    no = cts["TC_ON_NO"]
    sim.step(0.1)
    assert not sim.is_closed(no)
    _avanza(sim, 3.0)
    assert sim.is_closed(no), "A: cierra tras el retardo sin necesidad de Y1-Z2"
    d["func"] = 1                                                   # al pasar a B sin control, vuelve a reposo
    sim.step(0.1)
    assert not sim.is_closed(no)


def test_ct_mfs_funcion_a_y1_z2_espera_x1_z2_pausa():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 0                                                   # A, 3 s
    no = cts["TC_ON_NO"]
    sim.toggle(sy["id"])                                            # Y1-Z2 unido antes de alimentar
    sim.toggle(s0["id"]); _avanza(sim, 10.0)
    assert not sim.is_closed(no) and ct_mfs.leds(d, sim) == (True, False, False, False), "espera: no cuenta"
    sim.toggle(sy["id"]); _avanza(sim, 2.0)                         # se suelta: empieza a contar
    assert ct_mfs.leds(d, sim)[1] and not sim.is_closed(no)
    sim.toggle(sy["id"]); _avanza(sim, 1.5)                         # volver a unirlo no hace nada
    assert sim.is_closed(no), "terminó los 3 s aunque Y1-Z2 se haya vuelto a unir"
    sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(sy["id"])       # sin Y1-Z2, nueva alimentación
    sim.toggle(s0["id"]); _avanza(sim, 2.0)
    assert not sim.is_closed(no) and ct_mfs.leds(d, sim)[1]
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                        # X1-Z2 pausa la cuenta
    assert not sim.is_closed(no) and not ct_mfs.leds(d, sim)[1], "en pausa"
    sim.toggle(sx["id"]); _avanza(sim, 0.7)
    assert not sim.is_closed(no), "continúa: 2 s + 0,7 s de 3"
    _avanza(sim, 0.5)
    assert sim.is_closed(no)


def test_ct_mfs_funcion_ab():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 2                                                   # AB, 3 s
    no, nc, aux, onoff = (cts[k] for k in ("TC_ON_NO", "TC_ON_NC", "CONT_NO", "TC_OFF_NO"))
    sim.toggle(s0["id"]); sim.step(0.1)
    assert ct_mfs.leds(d, sim) == (True, False, False, False), "alimentado sin control: reposo"
    sim.toggle(sy["id"]); _avanza(sim, 2.0)                         # une Y1-Z2: empieza a contar
    assert ct_mfs.leds(d, sim) == (True, True, False, False) and not sim.is_closed(no)
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                        # X1-Z2: pausa
    assert not sim.is_closed(no) and not ct_mfs.leds(d, sim)[1]
    sim.toggle(sx["id"]); _avanza(sim, 0.8)
    assert not sim.is_closed(no)
    _avanza(sim, 0.5)                                               # 2 + 0,8 + 0,5 > 3 s
    assert ct_mfs.leds(d, sim) == (True, False, True, True)
    assert sim.is_closed(no) and not sim.is_closed(nc) and sim.is_closed(aux) and sim.is_closed(onoff)
    _avanza(sim, 10.0)
    assert sim.is_closed(no), "permanece mientras Y1-Z2 siga unido"
    sim.toggle(sy["id"]); _avanza(sim, 2.0)                         # se rompe Y1-Z2: vuelve a contar
    assert sim.is_closed(no) and ct_mfs.leds(d, sim)[1] and sim.is_closed(aux)
    _avanza(sim, 1.2)
    assert not sim.is_closed(no) and sim.is_closed(nc)
    assert ct_mfs.leds(d, sim) == (True, False, False, False)
    sim.toggle(sy["id"]); _avanza(sim, 1.0); sim.toggle(sy["id"]); _avanza(sim, 5.0)
    assert not sim.is_closed(no), "si Y1-Z2 se suelta antes de acabar, no llega a conmutar"
    sim.toggle(sy["id"]); _avanza(sim, 3.5)
    assert sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no) and ct_mfs.leds(d, sim) == (False, False, False, False), "sin A1-A2 se reinicia"


def test_ct_mfs_funcion_on_off():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 3
    no, nc, aux, off = (cts[k] for k in ("TC_ON_NO", "TC_ON_NC", "CONT_NO", "TC_OFF_NO"))
    sim.step(0.1)
    assert not sim.is_closed(no) and sim.is_closed(nc) and ct_mfs.leds(d, sim) == (False, False, False, False)
    sim.toggle(s0["id"]); sim.step(0.1)                             # al alimentar cambian al instante
    assert sim.is_closed(no) and not sim.is_closed(nc) and sim.is_closed(aux) and sim.is_closed(off)
    assert ct_mfs.leds(d, sim) == (True, False, True, True)
    sim.toggle(sy["id"]); sim.toggle(sx["id"]); _avanza(sim, 20.0)   # Y1-Z2 y X1-Z2 no influyen
    assert sim.is_closed(no) and not sim.is_closed(nc)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no) and sim.is_closed(nc) and not sim.is_closed(aux)


def test_ct_mfs_pulso_a_la_conexion():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 4                                                   # CA, 3 s
    no, nc, aux = (cts[k] for k in ("TC_ON_NO", "TC_ON_NC", "CONT_NO"))
    sim.step(0.1)
    assert not sim.is_closed(no) and sim.is_closed(nc)
    sim.toggle(s0["id"]); _avanza(sim, 0.5)                         # al alimentar conmutan al instante
    assert sim.is_closed(no) and not sim.is_closed(nc) and sim.is_closed(aux)
    assert ct_mfs.leds(d, sim) == (True, True, True, True)
    _avanza(sim, 2.0)
    assert sim.is_closed(no), "sigue activo durante el tiempo"
    _avanza(sim, 1.0)
    assert not sim.is_closed(no) and sim.is_closed(nc), "vuelven a reposo al acabar el tiempo"
    assert ct_mfs.leds(d, sim) == (True, False, False, False)
    assert not sim.is_closed(aux), "con «D», el contacto 2x también vuelve a reposo"
    _avanza(sim, 10.0)
    assert not sim.is_closed(no), "no se repite mientras siga alimentado"
    sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(s0["id"]); _avanza(sim, 1.0)   # nuevo pulso
    assert sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1)                             # se quita la alimentación durante el pulso
    assert not sim.is_closed(no) and sim.is_closed(nc)
    sim.toggle(s0["id"]); _avanza(sim, 2.0)                         # la cuenta empezó de cero
    assert sim.is_closed(no)
    _avanza(sim, 1.2)
    assert not sim.is_closed(no)


def test_ct_mfs_pulso_y1_z2_espera_x1_z2_pausa():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 4                                                   # CA, 3 s
    no = cts["TC_ON_NO"]
    sim.toggle(sy["id"]); sim.toggle(s0["id"]); _avanza(sim, 5.0)    # Y1-Z2 unido al alimentar
    assert not sim.is_closed(no) and ct_mfs.leds(d, sim) == (True, False, False, False), "no arranca"
    sim.toggle(sy["id"]); sim.step(0.1)                             # se suelta: arranca el pulso
    assert sim.is_closed(no) and ct_mfs.leds(d, sim)[1]
    sim.toggle(sy["id"]); _avanza(sim, 1.0)                         # volver a unirlo no tiene efecto
    assert sim.is_closed(no)
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                        # X1-Z2: pausa
    assert sim.is_closed(no) and not ct_mfs.leds(d, sim)[1], "pausa: sigue activo y no cuenta"
    sim.toggle(sx["id"]); _avanza(sim, 1.0)
    assert sim.is_closed(no), "continúa: 1,2 + 1 s de 3"
    _avanza(sim, 1.5)
    assert not sim.is_closed(no), "fin del pulso"


def test_ct_mfs_pulso_a_la_desconexion():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 5                                                   # CB, 3 s
    no, nc, aux = (cts[k] for k in ("TC_ON_NO", "TC_ON_NC", "CONT_NO"))
    sim.toggle(s0["id"]); _avanza(sim, 5.0)
    assert not sim.is_closed(no) and sim.is_closed(nc), "alimentado sin Y1-Z2: reposo, sin pulso"
    sim.toggle(sy["id"]); _avanza(sim, 5.0)                         # Y1-Z2 unido: sigue en reposo
    assert not sim.is_closed(no) and ct_mfs.leds(d, sim) == (True, False, False, False)
    sim.toggle(sy["id"]); _avanza(sim, 1.0)                         # se suelta: pulso
    assert sim.is_closed(no) and not sim.is_closed(nc) and ct_mfs.leds(d, sim) == (True, True, True, True)
    sim.toggle(sx["id"]); _avanza(sim, 10.0)                        # X1-Z2 pausa
    assert sim.is_closed(no) and not ct_mfs.leds(d, sim)[1]
    sim.toggle(sx["id"]); _avanza(sim, 1.5)
    assert sim.is_closed(no), "continúa: 1 + 1,5 s de 3"
    _avanza(sim, 1.0)
    assert not sim.is_closed(no) and sim.is_closed(nc), "al acabar vuelve a reposo"
    _avanza(sim, 10.0)
    assert not sim.is_closed(no), "sin nuevo flanco no se repite"
    sim.toggle(sy["id"]); sim.step(0.1); sim.toggle(sy["id"]); _avanza(sim, 1.0)   # nuevo flanco
    assert sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1)                             # sin alimentación se reinicia
    assert not sim.is_closed(no)
    sim.toggle(sy["id"]); sim.toggle(sy["id"]); sim.toggle(s0["id"]); _avanza(sim, 5.0)
    assert not sim.is_closed(no), "un flanco sin alimentación no cuenta"


def test_ct_mfs_intermitencia_inicio_on():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 6                                                   # DA, 3 s
    no, nc, aux = (cts[k] for k in ("TC_ON_NO", "TC_ON_NC", "CONT_NO"))
    sim.step(0.1)
    assert not sim.is_closed(no) and ct_mfs.leds(d, sim) == (False, False, False, False)
    sim.toggle(s0["id"]); sim.step(0.05)                            # al alimentar cambian en el acto
    assert sim.is_closed(no) and not sim.is_closed(nc) and sim.is_closed(aux)
    _avanza(sim, 2.5)
    assert sim.is_closed(no), "ON el tiempo configurado"
    _avanza(sim, 1.0)                                               # 3,6 s: fase OFF
    assert not sim.is_closed(no) and sim.is_closed(nc) and ct_mfs.leds(d, sim) == (True, True, False, False)
    _avanza(sim, 2.3)                                               # 5,9 s: aún OFF
    assert not sim.is_closed(no)
    _avanza(sim, 0.6)                                               # 6,5 s: otra vez ON
    assert sim.is_closed(no)
    sim.toggle(sx["id"]); _avanza(sim, 20.0); sim.toggle(sx["id"])  # X1-Z2 no hace nada
    _avanza(sim, 0.1)
    sim.toggle(sy["id"]); _avanza(sim, 20.0)                        # Y1-Z2: pausa
    held = sim.is_closed(no)
    _avanza(sim, 20.0)
    assert sim.is_closed(no) == held and not ct_mfs.leds(d, sim)[1], "en pausa mantiene el estado"
    sim.toggle(sy["id"]); sim.step(0.05)                            # se suelta: reinicia, empieza en ON
    assert sim.is_closed(no)
    _avanza(sim, 2.5)
    assert sim.is_closed(no)
    _avanza(sim, 1.0)
    assert not sim.is_closed(no)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no) and sim.is_closed(nc)


def test_ct_mfs_intermitencia_inicio_off_y_texto():
    from devices import ct_mfs
    from types import SimpleNamespace
    from symbols import _timer_text
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 7                                                   # DB, 3 s
    no, nc = cts["TC_ON_NO"], cts["TC_ON_NC"]
    texto = lambda: _timer_text(SimpleNamespace(c=d, t=d["type"], live=sim))
    sim.toggle(s0["id"]); _avanza(sim, 2.0)
    assert not sim.is_closed(no) and sim.is_closed(nc), "al alimentar siguen en reposo"
    assert texto() == "2.0/3 s"
    _avanza(sim, 1.5)                                               # 3,5 s: conmutados
    assert sim.is_closed(no) and not sim.is_closed(nc) and texto() == "0.5/3 s", texto()
    _avanza(sim, 3.0)                                               # 6,5 s: vuelven a reposo
    assert not sim.is_closed(no)
    sim.toggle(sy["id"]); _avanza(sim, 10.0)                        # Y1-Z2: pausa
    assert not ct_mfs.leds(d, sim)[1]
    sim.toggle(sy["id"]); sim.step(0.05)                            # al soltar: reinicia (texto a cero) y empieza en OFF
    assert not sim.is_closed(no) and texto() == "0.1/3 s", texto()
    _avanza(sim, 3.0)
    assert sim.is_closed(no)
    d["func"] = 6                                                   # DA: el texto también sigue la fase
    sim.toggle(s0["id"]); sim.step(0.1); sim.toggle(s0["id"]); _avanza(sim, 3.5)
    assert texto() == "0.5/3 s", texto()


def test_ct_mfs_pulso_inicial():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 8                                                   # H, 3 s
    no, nc = cts["TC_ON_NO"], cts["TC_ON_NC"]
    sim.toggle(s0["id"]); _avanza(sim, 5.0)
    assert not sim.is_closed(no) and ct_mfs.leds(d, sim) == (True, False, False, False), "sin Y1-Z2: reposo"
    sim.toggle(sy["id"]); sim.step(0.05)                            # se une Y1-Z2: pulso
    assert sim.is_closed(no) and not sim.is_closed(nc) and ct_mfs.leds(d, sim) == (True, True, True, True)
    _avanza(sim, 1.0)
    sim.toggle(sy["id"]); _avanza(sim, 0.5); sim.toggle(sy["id"]); _avanza(sim, 0.5)   # soltar y unir: nada
    sim.toggle(sx["id"]); _avanza(sim, 0.3); sim.toggle(sx["id"])                       # X1-Z2: nada
    assert sim.is_closed(no), "sigue el mismo pulso"
    _avanza(sim, 0.4)                                               # 2,9 s
    assert sim.is_closed(no)
    _avanza(sim, 0.3)
    assert not sim.is_closed(no) and sim.is_closed(nc), "vuelve a reposo pasado el tiempo"
    _avanza(sim, 10.0)
    assert not sim.is_closed(no), "con Y1-Z2 aún unido no se repite"
    sim.toggle(sy["id"]); sim.step(0.1); sim.toggle(sy["id"]); sim.step(0.1)   # nuevo flanco
    assert sim.is_closed(no)
    _avanza(sim, 1.0)
    sim.toggle(s0["id"]); sim.step(0.1)                             # sin alimentación: se reinicia
    assert not sim.is_closed(no) and ct_mfs.leds(d, sim) == (False, False, False, False)
    sim.toggle(s0["id"]); _avanza(sim, 5.0)
    assert not sim.is_closed(no), "Y1-Z2 ya unido al alimentar: sin flanco no hay pulso"


def test_ct_mfs_estrella_triangulo():
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d["func"] = 9                                                   # FC, 3 s
    k1no, k1nc, k2no = cts["TC_ON_NO"], cts["TC_ON_NC"], cts["TC_OFF_NO"]
    k2no["tn"] = ["25", "28"]                                       # este contacto es de los «2»
    assert ct_mfs.contact_group(k1no) == 1 and ct_mfs.contact_group(k2no) == 2
    sim.step(0.1)
    assert not sim.is_closed(k1no) and not sim.is_closed(k2no) and ct_mfs.leds(d, sim) == (False, False, False, False)
    sim.toggle(s0["id"]); sim.step(0.05)                            # al alimentar cambian los «1»
    assert sim.is_closed(k1no) and not sim.is_closed(k1nc) and not sim.is_closed(k2no)
    assert ct_mfs.leds(d, sim) == (True, True, True, False)
    sim.toggle(sy["id"]); sim.toggle(sx["id"]); _avanza(sim, 2.5)   # Y1-Z2 y X1-Z2 no intervienen
    assert sim.is_closed(k1no) and not sim.is_closed(k2no)
    _avanza(sim, 0.6)                                               # 3,2 s: acabó la cuenta
    assert not sim.is_closed(k1no) and sim.is_closed(k1nc) and not sim.is_closed(k2no), "pausa de 1 s"
    assert ct_mfs.leds(d, sim) == (True, False, False, False)
    _avanza(sim, 0.7)                                               # 3,9 s: aún en la pausa
    assert not sim.is_closed(k2no)
    _avanza(sim, 0.3)                                               # 4,2 s: cambian los «2»
    assert sim.is_closed(k2no) and not sim.is_closed(k1no) and ct_mfs.leds(d, sim) == (True, False, False, True)
    _avanza(sim, 30.0)
    assert sim.is_closed(k2no), "siguen hasta quitar la alimentación"
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(k2no) and not sim.is_closed(k1no) and sim.is_closed(k1nc)
    sim.toggle(s0["id"]); sim.step(0.1)                             # al volver a alimentar, otra vez los «1»
    assert sim.is_closed(k1no) and not sim.is_closed(k2no)


def test_ct_mfs_cualquier_contacto_sigue_a_r1_o_r2():
    """Todo contacto de su etiqueta, del tipo que sea, sigue a R1; los que empiezan por 2, a R2."""
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    d.update(func=0, inst=0)                                        # función A, 3 s, R2 temporizado
    nc2, co1, p31 = cts["CONT_NC_extra"], cts["CONT_CO_extra"], cts["CONT_P3_extra"]
    no2 = cts["CONT_NO"]                                            # 23-24 (R2)
    assert [ct_mfs.contact_group(c) for c in (nc2, co1, p31, no2)] == [2, 1, 1, 2]
    sim.step(0.1)
    assert sim.is_closed(nc2) and not sim.is_closed(co1) and not sim.is_closed(p31) and not sim.is_closed(no2)
    sim.toggle(s0["id"]); _avanza(sim, 1.0)                         # contando: nada ha conmutado
    assert sim.is_closed(nc2) and not sim.is_closed(co1) and not sim.is_closed(p31)
    _avanza(sim, 2.5)                                               # fin de la cuenta: R1 y R2 (D)
    assert not sim.is_closed(nc2), "NC «2»: se abre con R2"
    assert sim.is_closed(co1) and sim.is_closed(p31) and sim.is_closed(no2)


def test_ct_mfs_dial_instantaneo_o_temporizado():
    """Dial «Inst. Del.»: con «I» R2 sigue a la señal de entrada; con «D», a R1. No afecta a ON/OFF ni FC."""
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    no1, no2 = cts["TC_ON_NO"], cts["CONT_NO"]                      # R1 (67-68) y R2 (23-24)
    d.update(func=0, inst=1)                                        # A con «I»
    assert ct_mfs.inst_of({}) and ct_mfs.inst_of(d) and not ct_mfs.inst_of(dict(inst=0))
    sim.toggle(s0["id"]); sim.step(0.1)
    assert sim.is_closed(no2) and not sim.is_closed(no1), "A con I: R2 conmuta al alimentar, R1 al acabar"
    assert ct_mfs.leds(d, sim) == (True, True, False, True), "el indicador R2 también"
    _avanza(sim, 3.5)
    assert sim.is_closed(no1) and sim.is_closed(no2)
    sim.toggle(s0["id"]); sim.step(0.1)
    assert not sim.is_closed(no1) and not sim.is_closed(no2)
    d["inst"] = 0                                                   # con «D» R2 va con R1
    sim.toggle(s0["id"]); _avanza(sim, 1.0)
    assert not sim.is_closed(no2) and ct_mfs.leds(d, sim) == (True, True, False, False)
    _avanza(sim, 2.5)
    assert sim.is_closed(no2) and sim.is_closed(no1)
    # funciones B y AB con «I»: R2 cambia solo con la alimentación A1-A2 (Y1-Z2 no le afecta)
    for func in (1, 2):
        sim.toggle(s0["id"]); sim.step(0.1)                        # apagar
        d.update(func=func, inst=1)
        ct_mfs.CTMFS.reiniciar(ct_mfs.CTMFS, sim, d)
        assert not sim.is_closed(no2)
        sim.toggle(s0["id"]); sim.step(0.1)                        # alimentar
        assert sim.is_closed(no2) and not sim.is_closed(no1), "R2 (I) conmuta al alimentar; R1 espera a Y1-Z2"
        assert ct_mfs.leds(d, sim) == (True, False, False, True)
        sim.toggle(sy["id"]); _avanza(sim, 4.0)                    # Y1-Z2 unido (en AB, cuenta el retardo)
        assert sim.is_closed(no1) and sim.is_closed(no2)
        sim.toggle(sy["id"]); _avanza(sim, 4.0)
        assert not sim.is_closed(no1) and sim.is_closed(no2), "R2 sigue con la alimentación"
        sim.toggle(s0["id"]); sim.step(0.1)
        assert not sim.is_closed(no2), "sin alimentación vuelve a reposo"
        sim.toggle(s0["id"]); sim.step(0.1)
    # ON/OFF y estrella-triángulo: el dial no influye
    for func in (3, 9):
        for inst in (0, 1):
            sim.toggle(s0["id"]); sim.step(0.1)                    # apagar
            d.update(func=func, inst=inst)
            ct_mfs.CTMFS.reiniciar(ct_mfs.CTMFS, sim, d)
            sim.toggle(s0["id"]); sim.step(0.1)
            assert sim.is_closed(no1) and not sim.is_closed(no2) if func == 9 else \
                sim.is_closed(no1) and sim.is_closed(no2), (func, inst)


def test_ct_mfs_acompanantes_al_colocarlo():
    """Al colocar el dispositivo se añaden a su derecha dos contactos conmutados 15-16-18 y 25-26-28."""
    from dispositivos import colocar_acompanantes
    from model import term_points
    p = Project()
    d = p.add_comp("CT_MFS21S", 200, 300)
    nuevos = colocar_acompanantes(p, d)
    assert [c["type"] for c in nuevos] == ["CONT_CO", "CONT_CO"]
    assert [c["tn"] for c in nuevos] == [["15", "16", "18"], ["25", "26", "28"]]
    assert all(c["label"] == d["label"] for c in nuevos)
    assert nuevos[0]["x"] > d["x"] + 120 and nuevos[1]["x"] > nuevos[0]["x"] and nuevos[0]["y"] == d["y"]
    assert all(x % 20 == 0 and y % 20 == 0 for c in nuevos for x, y in term_points(c)), "en la rejilla"
    d2 = p.add_comp("CT_MFS21S", 200, 700, rot=1)                   # girado: los contactos giran con él
    n2 = colocar_acompanantes(p, d2)
    assert n2[0]["rot"] == 1 and n2[0]["x"] == 200 and n2[0]["y"] > 700 + 120
    assert colocar_acompanantes(p, p.add_comp("PB_NO", 0, 0)) == [], "los demás componentes no traen nada"
    sim = Simulator(p)                                              # y quedan enlazados con el temporizador
    assert sim.dev_labels[d["label"]] == [d]


def test_ct_mfs_on_off_300_h_no_mueve_reles():
    """En ON/OFF con el rango «300 h» no se mueve ningún relé; en cualquier otro rango, sí."""
    from devices import ct_mfs
    sim, sy, sx, d, cts, s0 = _ct_mfs_b_circuito(sup=True)
    no1, no2 = cts["TC_ON_NO"], cts["CONT_NO"]
    for inst in (0, 1):
        d.update(func=3, range=9, pot=0.5, inst=inst)               # 30 h: funciona
        sim.toggle(s0["id"]); sim.step(0.1)
        assert sim.is_closed(no1) and sim.is_closed(no2) and ct_mfs.leds(d, sim) == (True, False, True, True)
        d["range"] = ct_mfs.RANGE_300H                              # 300 h: ningún relé
        sim.step(0.1)
        assert not sim.is_closed(no1) and not sim.is_closed(no2)
        assert ct_mfs.leds(d, sim) == (True, False, False, False), "U/T alimentado, R1 y R2 apagados"
        d["func"] = 0                                               # otra función a 300 h: normal
        assert ct_mfs.leds(d, sim)[0] and not sim.is_closed(no1)    # (cuenta; aún no conmuta)
        d["func"] = 3
        sim.toggle(s0["id"]); sim.step(0.1)


def test_biblioteca_ct_mfs():
    from biblioteca import DEFAULT_DATA, apply_defaults
    from devices import ct_mfs
    d = DEFAULT_DATA[ct_mfs.TYPE]
    assert d["maker"] == "ABB" and d["ref"] == "CT-MFS.21S" and "10 funciones" in d["desc"]
    assert not {"func", "range", "pot", "delay"} & set(d), "los ajustes del aparato no son datos de catálogo"
    c = apply_defaults(dict(id=1, type=ct_mfs.TYPE, x=0, y=0, rot=0, flip=0, label="-KT1"))
    assert c["maker"] == "ABB" and c["loc"] == "Panel de montaje"


def test_ct_mfs_varios_dispositivos():
    from devices import ct_mfs
    sim, sw, (d1, d2), cts = _ct_mfs_circuito(2)
    d1.update(range=2, pot=(2 - 0.5) / 9.5)             # 2 s
    d2.update(range=2, pot=(4 - 0.5) / 9.5)             # 4 s
    sim.toggle(sw["id"]); sim.step(0.1)
    _avanza(sim, 2.2)
    assert ct_mfs.leds(d1, sim)[2] and not ct_mfs.leds(d2, sim)[2], "cada dispositivo cuenta lo suyo"
    assert sim.is_closed(cts[("TC_ON_NO", "-KT1")]) and not sim.is_closed(cts[("TC_ON_NO", "-KT2")])
    _avanza(sim, 2.2)
    assert ct_mfs.leds(d2, sim)[2] and sim.is_closed(cts[("TC_ON_NO", "-KT2")])


def test_ct_mfs_se_guarda_y_se_copia():
    p = Project()
    d = p.add_comp("CT_MFS21S", 0, 0, label="-KT1")
    d.update(range=4, pot=0.25, func=2, inst=0)
    doc = Document([p])
    doc2 = Document()
    doc2.loads(doc.dumps())
    c = doc2.sheets[0].comps[0]
    assert (c["range"], c["pot"], c["func"], c["inst"]) == (4, 0.25, 2, 0)
    item = dict(kind="comp", data=dict(c))
    new = doc2.sheets[0].paste(item, 100, 0)
    c2 = doc2.sheets[0].comps[-1]
    assert (c2["range"], c2["pot"], c2["func"], c2["inst"]) == (4, 0.25, 2, 0)


def test_ct_mfs_indicadores_del_simbolo():
    from dispositivos import REGISTRO
    sim, sw, (d,), _ = _ct_mfs_circuito()
    d.update(range=2, pot=0.4)                                      # 4,5 s
    disp = REGISTRO[d["type"]]
    assert disp.indicadores(sim, d) == [("U/T", False, False), ("R1", False, False), ("R2", False, False)]
    sim.toggle(sw["id"]); _avanza(sim, 1.0)
    assert disp.indicadores(sim, d)[0] == ("U/T", True, True), "alimentado y contando: parpadea"
    _avanza(sim, 30.0)
    assert disp.indicadores(sim, d) == [("U/T", True, False), ("R1", True, False), ("R2", True, False)]


def ejecutar(only=None):
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
