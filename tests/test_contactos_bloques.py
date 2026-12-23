"""Pruebas de los bloques del programa del LOGO!: temporizadores, contadores, relés, puertas y generadores.
Ejecutar: python tests/test_contactos_bloques.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso
from model import SHEET_KINDS, TEMPLATE_KINDS, Document
from _circuitos import _Lienzo, _ciclos, _con_temporizador, _dibuja, _ejemplo, _seg, Escalera


def test_contactos_temporizadores_en_el_catalogo():
    from model import Document, TYPES
    for k in ("LD_TON", "LD_TOFF", "LD_TONOFF"):
        assert len(TYPES[k]["terms"]) == 1 and TYPES[k]["ladder_timer"], "un solo terminal de entrada"
    d = Document()
    hoja = d.sheets[0]
    a = hoja.add_comp("LD_TON", 0, 0)
    b = d.add_sheet("Otra").add_comp("LD_TOFF", 0, 0)
    assert (a["label"], b["label"]) == ("T001", "T002"), "T001, T002... sin repetir entre hojas"
    assert hoja.add_comp("LD_TONOFF", 0, 100)["label"] == "T003"
    assert d.opciones_programa("LD_NO")[:8] == [f"I{n}" for n in range(1, 9)]
    assert d.opciones_programa("LD_NO")[8:12] == ["C1↑", "C2↓", "C3→", "C4←"], "las teclas del LOGO! como entradas"
    assert d.opciones_programa("LD_NO")[13:] == ["T001", "T002", "T003"], "los contactos pueden asignarse a los temporizadores existentes"
    assert d.opciones_programa("LD_NC")[13:] == ["T001", "T002", "T003"]
    assert d.opciones_programa("LD_COIL") == ["Q1", "Q2", "Q3", "Q4"] + [f"M{n}" for n in range(1, 65) if n != 8], "las bobinas, a salidas y bits de memoria"


def test_contactos_temporizador_con_memoria_logica():
    """Trg inicia la cuenta con un flanco y ya da igual lo que pase con él; R anula la salida y tiene prioridad."""
    from devices.logo_bloques import _temporizador
    c = dict(type="LD_TONR", delay=2.0)
    st = dict(t=0.0, out=False, cuenta=False)

    def avanza(segundos, trg, r=False):
        for _ in range(int(round(segundos / 0.1))):
            _temporizador(c, st, trg, 0.1, r)
    avanza(0.5, True); avanza(0.5, False)                      # un pulso corto de Trg
    assert st["cuenta"] and not st["out"], "sigue contando aunque Trg se haya soltado"
    avanza(0.9, False)
    assert not st["out"]
    avanza(0.3, False)
    assert st["out"] and not st["cuenta"], "tras el retardo la salida se activa"
    avanza(3, True); avanza(1, False)
    assert st["out"], "y se mantiene hasta que llegue R, sin importar Trg"
    avanza(0.1, False, True)
    assert not st["out"] and st["t"] == 0.0, "R la desactiva"
    avanza(1, True, True)
    assert not st["out"] and not st["cuenta"], "con R activo, Trg no arranca"
    avanza(0.5, False); avanza(0.5, True)
    assert st["cuenta"], "tras soltar R, un nuevo flanco de Trg la arranca"
    avanza(1.0, False, True)
    assert not st["cuenta"] and not st["out"] and st["t"] == 0.0, "R tiene prioridad también contando"
    avanza(0.5, False); avanza(0.1, True, True)
    assert not st["cuenta"], "Trg y R a la vez: manda R"
    avanza(0.1, True); avanza(0.1, False)
    st2 = dict(t=0.0, out=False, cuenta=False)
    for _ in range(25):
        _temporizador(c, st2, True, 0.1, False)
    assert st2["out"], "con Trg fijo también arranca (un solo flanco al empezar)"


def test_contactos_temporizador_con_memoria_en_el_programa():
    from model import TYPES, term_points
    assert len(TYPES["LD_TONR"]["terms"]) == 2 and TYPES["LD_TONR"]["ladder_timer"]
    d, s, logo, boton, tem = _con_temporizador("LD_TONR", 2.0)
    assert term_points(tem) == [(280, 400), (280, 440)], "Trg arriba y R abajo"
    s.press(boton["id"]); _seg(s, 0.5); s.release(boton["id"]); _seg(s, 0.5)
    assert s.dev_state[logo["id"]]["tim"][tem["id"]]["cuenta"], "cuenta aunque el pulsador ya se haya soltado"
    assert s.dev_etapa[logo["id"]][1] is False
    _seg(s, 1.5)
    assert s.dev_etapa[logo["id"]][1] is True, "la salida T001 cierra Q2 y se mantiene"
    _seg(s, 2)
    assert s.dev_etapa[logo["id"]][1] is True


def test_contactos_temporizador_con_memoria_reset_en_el_programa():
    """R alimentado por un contacto del programa (aquí, el de Q2): al activarse la salida, R la anula."""
    d, s, logo, boton, tem = _con_temporizador("LD_TONR", 1.0)
    hoja = d.sheets[1]
    Escalera(hoja).fila(440, "Q2")
    from sim import Simulator
    s = Simulator(d); _ciclos(s)
    logo = next(c for h in d.sheets for c in h.comps if c["type"] == "LOGO8")
    boton = next(c for h in d.sheets for c in h.comps if c["type"] == "PB_NO")
    s.press(boton["id"]); _seg(s, 0.3); s.release(boton["id"])
    vistos = set()
    for _ in range(30):
        s.step(0.1); vistos.add(s.dev_etapa[logo["id"]][1])
    assert True in vistos, "llega a activarse Q2"
    assert s.dev_etapa[logo["id"]][1] is False, "pero Q2 activa R, que la anula y no vuelve a arrancar sin otro flanco"


def test_contactos_simbolo_temporizador_con_memoria():
    from model import Project
    p = Project(); t = p.add_comp("LD_TONR", 100, 100)
    textos = [k["text"] for nm, a, k in _dibuja(t, None) if nm == "create_text"]
    assert "R" in textos and "T001" in textos and "5 s" in textos
    patillas = [a for nm, a, k in _dibuja(t, None) if nm == "create_line" and a[0] in (60, 80) and len(a) == 4]
    assert len(patillas) == 2, "dos patillas de entrada"


def test_contactos_rele_de_barrido():
    """La salida sigue a la entrada hasta el tiempo configurado; hace falta un nuevo flanco para repetir."""
    from devices.logo_bloques import _temporizador
    c = dict(type="LD_PULSO", delay=2.0)
    st = dict(t=0.0, out=False, cuenta=False)

    def avanza(segundos, trg):
        for _ in range(int(round(segundos / 0.1))):
            _temporizador(c, st, trg, 0.1)
    avanza(1.0, False)
    assert not st["out"]
    avanza(0.1, True)
    assert st["out"] and st["cuenta"], "con la entrada, la salida se activa"
    avanza(1.5, True)
    assert st["out"], "y sigue mientras no pase el tiempo"
    avanza(0.6, True)
    assert not st["out"] and not st["cuenta"], "al cumplirse el tiempo se apaga aunque siga la entrada"
    avanza(3, True)
    assert not st["out"], "no vuelve a activarse sin un nuevo flanco"
    avanza(0.5, False); avanza(0.5, True)
    assert st["out"], "con un nuevo flanco, otro impulso"
    avanza(0.5, False)
    assert not st["out"] and st["t"] == 0.0, "si la entrada cae antes de tiempo, la salida cae con ella"
    avanza(0.1, True); avanza(0.1, False); avanza(0.1, True)
    assert st["out"], "un nuevo impulso corto arranca otra vez"


def test_contactos_rele_de_barrido_en_el_programa():
    from model import TYPES
    assert len(TYPES["LD_PULSO"]["terms"]) == 1 and TYPES["LD_PULSO"]["ladder_timer"]
    d, s, logo, boton, tem = _con_temporizador("LD_PULSO", 1.0)
    assert tem["label"] == "T001"
    s.press(boton["id"]); _seg(s, 0.5)
    assert s.dev_etapa[logo["id"]][1] is True, "el contacto del relé cierra Q2 con la entrada"
    _seg(s, 1.0)
    assert s.dev_etapa[logo["id"]][1] is False, "y se abre al pasar el tiempo aunque siga pulsado"
    s.release(boton["id"]); _seg(s, 0.3); s.press(boton["id"]); _seg(s, 0.3)
    assert s.dev_etapa[logo["id"]][1] is True


def test_contactos_rele_de_barrido_por_flancos():
    """Flanco de subida: pausa TL y luego impulso TH; otro flanco antes de TL + TH reinicia el período."""
    from devices.logo_bloques import _temporizador
    c = dict(type="LD_FLANCO", delay=1.0, delay_off=2.0)
    st = dict(t=0.0, out=False, cuenta=False)

    def avanza(segundos, trg):
        for _ in range(int(round(segundos / 0.1))):
            _temporizador(c, st, trg, 0.1)
    avanza(1.0, False)
    assert not st["out"] and not st["cuenta"]
    avanza(0.1, True); avanza(0.5, False)
    assert st["cuenta"] and not st["out"], "en la pausa TL la salida está apagada, aunque la entrada ya no esté"
    avanza(0.6, False)
    assert st["out"], "pasada la pausa, la salida se activa"
    avanza(1.5, False)
    assert st["out"], "y dura TH"
    avanza(0.6, False)
    assert not st["out"] and not st["cuenta"], "al acabar TH se apaga"
    avanza(0.1, True); avanza(1.2, True)
    assert st["out"], "con la entrada fija sigue habiendo un solo período"
    avanza(2.5, True)
    assert not st["out"], "no se repite sin un nuevo flanco"
    avanza(0.1, False); avanza(0.1, True); avanza(0.5, False)
    assert not st["out"] and st["cuenta"], "nuevo flanco: pausa otra vez"
    avanza(0.6, False)
    assert st["out"]
    avanza(1.0, False); avanza(0.1, True)
    assert not st["out"] and st["cuenta"] and st["t"] == 0.0, "un flanco durante el impulso lo cancela y reinicia en la pausa"
    avanza(1.2, False)
    assert st["out"]


def test_contactos_rele_de_barrido_por_flancos_en_el_programa():
    from model import TYPES
    from devices.logo_bloques import texto_temporizador
    assert len(TYPES["LD_FLANCO"]["terms"]) == 1 and TYPES["LD_FLANCO"]["ladder_timer"]
    d, s, logo, boton, tem = _con_temporizador("LD_FLANCO", 1.0, 2.0)
    assert texto_temporizador(None, tem) == "1/2 s"
    s.press(boton["id"]); _seg(s, 0.5); s.release(boton["id"]); _seg(s, 0.3)
    assert s.dev_etapa[logo["id"]][1] is False, "durante TL no hay salida"
    _seg(s, 0.5)
    assert s.dev_etapa[logo["id"]][1] is True
    _seg(s, 2.0)
    assert s.dev_etapa[logo["id"]][1] is False


def test_contactos_generador_de_impulsos_asincrono():
    """Con En: TH en alto y TL en bajo, repetidos; Inv invierte la salida (solo con En)."""
    from devices.logo_bloques import _temporizador
    c = dict(type="LD_GENERADOR", delay=1.0, delay_off=2.0)           # TL = 1 s, TH = 2 s
    st = dict(t=0.0, out=False, cuenta=False)

    def avanza(segundos, en, inv=False):
        for _ in range(int(round(segundos / 0.1))):
            _temporizador(c, st, en, 0.1, inv)
    avanza(1.0, False)
    assert not st["out"] and not st["cuenta"]
    avanza(0.1, True)
    assert st["out"], "al activar En empieza con el tiempo en alto"
    avanza(1.5, True)
    assert st["out"]
    avanza(0.9, True)
    assert not st["out"], "pasado TH, tiempo en bajo"
    avanza(1.0, True)
    assert st["out"], "pasado TL, otra vez en alto"
    avanza(2.1, True)
    assert not st["out"]
    avanza(0.3, False)
    assert not st["out"] and not st["cuenta"], "sin En la salida es 0"
    avanza(0.1, True)
    assert st["out"], "al volver En, empieza de nuevo por el alto"
    avanza(0.5, True, True)
    assert not st["out"], "Inv invierte la salida"
    avanza(1.8, True, True)
    assert st["out"], "invertida, el tiempo en bajo se ve en alto"
    avanza(0.5, False, True)
    assert not st["out"], "Inv no activa la salida sin En"


def test_contactos_generador_de_impulsos_en_el_programa():
    from model import TYPES, term_points
    from devices.logo_bloques import texto_temporizador
    assert len(TYPES["LD_GENERADOR"]["terms"]) == 2 and TYPES["LD_GENERADOR"]["ladder_timer"]
    d, s, logo, boton, tem = _con_temporizador("LD_GENERADOR", 1.0, 1.0)
    assert texto_temporizador(None, tem) == "1/1 s" and term_points(tem) == [(280, 400), (280, 440)]
    s.press(boton["id"])
    vistos = []
    for _ in range(45):
        s.step(0.1); vistos.append(s.dev_etapa[logo["id"]][1])
    assert True in vistos and False in vistos, "la salida alterna mientras está activada En"
    s.release(boton["id"]); _seg(s, 0.3)
    assert s.dev_etapa[logo["id"]][1] is False


def test_contactos_alumbrado_de_escalera():
    """Cada flanco activa la salida y reinicia T; antes de acabar, un impulso de aviso apaga la salida un instante."""
    from devices.logo_bloques import _temporizador
    c = dict(type="LD_ESCALERA", delay=10.0, delay_pre=3.0, delay_aviso=1.0)
    st = dict(t=0.0, out=False, cuenta=False)

    def avanza(segundos, trg):
        for _ in range(int(round(segundos / 0.1))):
            _temporizador(c, st, trg, 0.1)
    avanza(1.0, False)
    assert not st["out"] and not st["cuenta"]
    avanza(0.1, True)
    assert st["out"] and st["cuenta"], "el flanco activa la salida"
    avanza(0.4, False); avanza(5.0, False)
    assert st["out"], "se mantiene aunque la entrada ya no esté"
    avanza(1.7, False)                                 # t ~ 7,1 s: empieza el preaviso (T - 3 s)
    assert not st["out"], "impulso de aviso: la salida se apaga un momento"
    avanza(1.0, False)
    assert st["out"], "y vuelve a activarse"
    avanza(2.0, False)
    assert not st["out"] and not st["cuenta"], "al acabar T se apaga"
    avanza(0.1, True); avanza(6.0, False); avanza(0.1, True)
    assert st["out"] and st["t"] == 0.0, "un nuevo flanco reinicia el tiempo"
    avanza(6.0, False)
    assert st["out"], "y vuelve a dar los T segundos completos"
    avanza(5.0, False)
    assert not st["out"]
    c["delay_pre"] = 0.0
    avanza(0.1, True); avanza(9.0, False)
    assert st["out"], "sin preaviso no hay impulso de aviso"


def test_contactos_alumbrado_de_escalera_en_el_programa():
    from model import TYPES
    from devices.logo_bloques import texto_temporizador
    assert len(TYPES["LD_ESCALERA"]["terms"]) == 1 and TYPES["LD_ESCALERA"]["ladder_timer"]
    d, s, logo, boton, tem = _con_temporizador("LD_ESCALERA", 3.0)
    assert texto_temporizador(None, tem) == "3 s"
    s.press(boton["id"]); _seg(s, 0.3); s.release(boton["id"]); _seg(s, 0.5)
    assert s.dev_etapa[logo["id"]][1] is True
    vistos = set()
    for _ in range(30):
        s.step(0.1); vistos.add(s.dev_etapa[logo["id"]][1])
    assert False in vistos and s.dev_etapa[logo["id"]][1] is False, "acaba apagándose"
    assert d.sheets[0].paste(dict(kind="comp", data=dict(tem, delay_pre=4.0, delay_aviso=2.0)), 0, 0) is not None


def test_contactos_interruptor_bifuncional():
    from devices.logo_bloques import _temporizador
    c = dict(type="LD_BIFUNCIONAL", delay=10.0, delay_tl=2.0, delay_pre=3.0, delay_aviso=1.0)
    st = dict(t=0.0, out=False, cuenta=False)

    def avanza(segundos, trg, r=False):
        for _ in range(int(round(segundos / 0.1))):
            _temporizador(c, st, trg, 0.1, r)
    avanza(1.0, False)
    assert not st["out"]
    avanza(0.5, True); avanza(0.5, False)                           # pulsación corta
    assert st["out"] and st["cuenta"], "el impulso activa la salida con retardo a la desconexión"
    avanza(5.0, False)
    assert st["out"]
    avanza(1.7, False)                                              # t ~ 7,2 s: preaviso (T - 3 s)
    assert not st["out"], "impulso de aviso"
    avanza(1.0, False)
    assert st["out"]
    avanza(2.0, False)
    assert not st["out"] and not st["cuenta"], "se apaga al cumplirse T"
    avanza(0.5, True); avanza(0.5, False); avanza(2.0, False)
    assert st["out"]
    avanza(0.2, True); avanza(0.3, False)
    assert not st["out"] and not st["cuenta"], "otro flanco en Trg la apaga"
    avanza(2.5, True)                                               # pulsación larga (>= TL)
    assert st["out"] and not st["cuenta"], "luz permanente: sin tiempo de cuenta"
    avanza(0.5, False); avanza(30.0, False)
    assert st["out"], "la luz permanente no se apaga sola"
    avanza(0.2, True); avanza(0.3, False)
    assert not st["out"], "un nuevo flanco en Trg desactiva la luz permanente"
    avanza(0.1, True); avanza(0.3, False)
    assert st["out"]
    avanza(0.1, False, True)
    assert not st["out"] and not st["cuenta"], "R anula el tiempo y la salida"
    avanza(3.0, True, True)
    assert not st["out"], "con R, Trg no hace nada"
    avanza(0.5, False); avanza(0.5, True)
    avanza(1.0, True, True)
    assert not st["out"], "R manda también durante una pulsación"


def test_contactos_interruptor_bifuncional_en_el_programa():
    from model import TYPES, term_points
    assert len(TYPES["LD_BIFUNCIONAL"]["terms"]) == 2 and TYPES["LD_BIFUNCIONAL"]["ladder_timer"]
    d, s, logo, boton, tem = _con_temporizador("LD_BIFUNCIONAL", 3.0)
    assert term_points(tem) == [(280, 400), (280, 440)]
    s.press(boton["id"]); _seg(s, 0.3); s.release(boton["id"]); _seg(s, 0.3)
    assert s.dev_etapa[logo["id"]][1] is True
    s.release(boton["id"]); _seg(s, 5)
    assert s.dev_etapa[logo["id"]][1] is False, "con pulsación corta, se apaga pasado T"
    s.press(boton["id"]); _seg(s, 3.0)
    assert s.dev_etapa[logo["id"]][1] is True, "con pulsación larga queda permanente"
    s.release(boton["id"]); _seg(s, 10)
    assert s.dev_etapa[logo["id"]][1] is True


def test_contactos_contador_logica():
    from devices.logo_bloques import _contador
    c = dict(type="LD_CONTADOR", cnt_ini=2, cnt_on=5, cnt_off=3)
    st = {}

    def cuenta(n=1, dir_=False, r=False):
        for _ in range(n):
            _contador(c, st, r, True, dir_); _contador(c, st, r, False, dir_)
    _contador(c, st, False, False, False)
    assert st["v"] == 2 and not st["out"], "empieza en el valor inicial"
    cuenta(2)
    assert st["v"] == 4 and not st["out"], "cada flanco de Cnt suma con Dir = 0"
    cuenta()
    assert st["v"] == 5 and st["out"], "con ON >= OFF la salida se activa con v >= ON"
    cuenta(dir_=True)
    assert st["v"] == 4 and st["out"], "entre OFF y ON la salida se mantiene"
    cuenta(dir_=True)
    assert st["v"] == 3 and st["out"]
    cuenta(dir_=True)
    assert st["v"] == 2 and not st["out"], "y con v < OFF se desactiva"
    _contador(c, st, False, True, False); _contador(c, st, False, True, False)
    assert st["v"] == 3, "con Cnt fijo solo cuenta el flanco"
    cuenta(3)
    assert st["out"]
    cuenta(r=True)
    assert st["v"] == 2 and not st["out"], "R vuelve al valor inicial"
    _contador(c, st, True, False, False); _contador(c, st, True, True, False)
    assert st["v"] == 2, "con R activa no cuenta"
    c.update(cnt_on=3, cnt_off=6)                                    # ON < OFF: activa entre ON y OFF
    st.clear(); st["v"] = 0
    cuenta(2); assert not st["out"] and st["v"] == 2
    cuenta(); assert st["out"] and st["v"] == 3
    cuenta(3); assert not st["out"] and st["v"] == 6
    st["v"] = 999999; cuenta(); assert st["v"] == 999999, "tope"


def test_contactos_contador_en_el_programa():
    from model import TYPES, term_points, term_names
    from devices.logo_bloques import texto_contador
    info = TYPES["LD_CONTADOR"]
    assert len(info["terms"]) == 3 and info["ladder_timer"] and info["prefix"] == "C"
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    cont = hoja.add_comp("LD_CONTADOR", 320, 420)
    assert cont["label"] == "C001" and hoja.add_comp("LD_CONTADOR", 320, 700)["label"] == "C002", "C001, C002..."
    hoja.comps.pop()
    cont.update(cnt_ini=0, cnt_on=3, cnt_off=1)
    assert term_points(cont) == [(280, 380), (280, 420), (280, 460)], "R, Cnt y Dir"
    E = Escalera(hoja)
    E.fila(420, "I1")
    E.linea(560, "C001", "LD_COIL", label="Q2")
    assert "C001" in d.opciones_programa("LD_NO"), "los contactos pueden asignarse al contador"
    assert texto_contador(None, cont) == "V. Inicial 0\nON 3 / OFF 1"
    from sim import Simulator
    s = Simulator(d); _ciclos(s)
    logo = next(c for h in d.sheets for c in h.comps if c["type"] == "LOGO8")
    boton = next(c for h in d.sheets for c in h.comps if c["type"] == "PB_NO")
    for n in range(1, 4):
        assert s.dev_etapa[logo["id"]][1] is False
        s.press(boton["id"]); _ciclos(s, 3); s.release(boton["id"]); _ciclos(s, 3)
        assert s.dev_state[logo["id"]]["tim"][cont["id"]]["v"] == n
    assert s.dev_etapa[logo["id"]][1] is True, "al llegar a ON el contacto del contador activa Q2"
    assert texto_contador(s, cont).split("\n")[0] == "Valor 3"


def test_contactos_contador_simbolo():
    from model import Project
    p = Project(); c = p.add_comp("LD_CONTADOR", 100, 100)
    textos = [k["text"] for nm, a, k in _dibuja(c, None) if nm == "create_text"]
    for t in ("R", "Cnt", "Dir", "C001", "V. Inicial 0", "ON 5 / OFF 0"):
        assert t in textos, t


def test_contactos_caja_de_seleccion_del_contador():
    """La caja de selección rodea el símbolo: terminales a la izquierda (x = -40) y caja blanca hasta x = 40 (igual que la AND y la NAND)."""
    from model import TYPES
    for tipo, alto in (("LD_CONTADOR", 60), ("LD_ANDF", 80), ("LD_NANDF", 80)):
        (bw, bh), (ox, oy) = TYPES[tipo]["box"], TYPES[tipo].get("box_off", (0, 0))
        assert (ox - bw, ox + bw) == (-40, 40) and (oy - bh, oy + bh) == (-alto, alto), tipo
    mod = TYPES["LOGO_EXP"]
    assert (mod["box_off"][0] - mod["box"][0], mod["box_off"][0] + mod["box"][0]) == (-260, 240), "el cuerpo del módulo va de x = -260 a 240"


def test_contactos_puertas_con_flancos_logica():
    from devices.logo_bloques import _puerta
    a, n = dict(type="LD_ANDF"), dict(type="LD_NANDF")
    sa, sn = {}, {}
    sec = [(0, 0), (1, 0), (1, 1), (1, 1), (0, 1), (1, 1), (1, 1), (0, 0)]
    sal_a, sal_n = [], []
    for x, y in sec:
        _puerta(a, sa, [bool(x), bool(y), True, True]); _puerta(n, sn, [bool(x), bool(y), True, True])
        sal_a.append(sa["out"]); sal_n.append(sn["out"])
    assert sal_a == [False, False, True, False, False, True, False, False], "AND: un ciclo al pasar todas a 1"
    assert sal_n == [False, False, False, False, True, False, False, True], "NAND: un ciclo al pasar alguna a 0 estando todas a 1"
    s = {}
    _puerta(a, s, [True] * 4); assert s["out"], "arrancando con todas a 1 también hay flanco"
    _puerta(a, s, [True] * 4); assert not s["out"], "y dura un solo ciclo"


def test_contactos_puertas_con_flancos_en_el_programa():
    from model import TYPES, term_points
    for k in ("LD_ANDF", "LD_NANDF"):
        assert len(TYPES[k]["terms"]) == 4 and TYPES[k]["ladder_timer"] and TYPES[k]["prefix"] == "SF"
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    p1 = hoja.add_comp("LD_ANDF", 320, 440)
    p2 = hoja.add_comp("LD_NANDF", 320, 800)
    assert (p1["label"], p2["label"]) == ("SF001", "SF002"), "SF001, SF002... se comparten"
    assert term_points(p1) == [(280, 380), (280, 420), (280, 460), (280, 500)]
    # I1 en la primera entrada de la AND; el resto sin conectar (valen 1); contacto de SF001 -> Q2
    E = Escalera(hoja)
    E.fila(380, "I1")
    E.linea(620, p1["label"], "LD_COIL", label="Q2")
    from sim import Simulator
    s = Simulator(d); _ciclos(s)
    logo = next(c for h in d.sheets for c in h.comps if c["type"] == "LOGO8")
    boton = next(c for h in d.sheets for c in h.comps if c["type"] == "PB_NO")
    vistos = []
    s.press(boton["id"])
    for _ in range(6):
        s.step(0.1); vistos.append(s.dev_etapa[logo["id"]][1])
    assert vistos.count(True) == 1, "al activarse I1 la AND con flanco da un solo ciclo de salida"
    s.release(boton["id"]); _ciclos(s, 3)
    assert s.dev_etapa[logo["id"]][1] is False


def test_contactos_reles_logica():
    from devices.logo_bloques import _rele
    rs, ri = dict(type="LD_RS"), dict(type="LD_RELE_IMP")
    s1 = {}
    for ent, esperado in (((0, 0), False), ((1, 0), True), ((0, 0), True), ((0, 1), False), ((0, 0), False), ((1, 1), False), ((1, 0), True)):
        _rele(rs, s1, [bool(v) for v in ent])
        assert s1["out"] is esperado, ent
    s2 = {}
    for ent, esperado in (((0, 0, 0), False), ((1, 0, 0), True), ((1, 0, 0), True), ((0, 0, 0), True), ((1, 0, 0), False),
                          ((0, 0, 0), False), ((0, 1, 0), True), ((1, 1, 0), True), ((0, 0, 1), False), ((1, 0, 1), False),
                          ((1, 1, 1), False), ((0, 0, 0), False), ((1, 0, 0), True)):
        _rele(ri, s2, [bool(v) for v in ent])
        assert s2["out"] is esperado, ent


def test_contactos_reles_en_el_programa():
    from model import TYPES, term_points
    assert len(TYPES["LD_RS"]["terms"]) == 2 and len(TYPES["LD_RELE_IMP"]["terms"]) == 3
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    rs = hoja.add_comp("LD_RS", 320, 400)
    assert rs["label"] == "SF001" and term_points(rs) == [(280, 380), (280, 420)]
    E = Escalera(hoja)
    E.fila(380, "I1")
    E.linea(560, rs["label"], "LD_COIL", label="Q2")
    from sim import Simulator
    s = Simulator(d); _ciclos(s)
    logo = next(c for h in d.sheets for c in h.comps if c["type"] == "LOGO8")
    boton = next(c for h in d.sheets for c in h.comps if c["type"] == "PB_NO")
    s.press(boton["id"]); _ciclos(s, 4); s.release(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][1] is True, "S activa y la salida se mantiene aunque se suelte"


def test_contactos_reles_simbolo():
    from model import Project
    p = Project()
    for tipo, textos_esperados in (("LD_RS", ("S", "R", "RS", "SF001")), ("LD_RELE_IMP", ("Trg", "S", "R", "RS", "SF001"))):
        c = p.add_comp(tipo, 100, 100)
        c["label"] = "SF001"
        textos = [k["text"] for nm, a, k in _dibuja(c, None) if nm == "create_text"]
        for t in textos_esperados:
            assert t in textos, (tipo, t)


def test_contactos_temporizador_a_la_conexion():
    d, s, logo, boton, tem = _con_temporizador("LD_TON", 2.0)
    q2 = lambda: s.dev_etapa[logo["id"]][1]
    assert tem["label"] == "T001" and not q2()
    s.press(boton["id"]); _seg(s, 1.0)
    assert not q2(), "aún no ha terminado la cuenta"
    _seg(s, 1.5)
    assert q2(), "terminada la cuenta, el contacto de T001 cambia de estado y alimenta Q2"
    s.release(boton["id"]); _seg(s, 0.5)
    assert not q2(), "al perder la entrada, la salida cae enseguida"
    s.press(boton["id"]); _seg(s, 1.0); s.release(boton["id"]); _seg(s, 0.5); s.press(boton["id"]); _seg(s, 1.5)
    assert not q2(), "si se interrumpe, la cuenta empieza de nuevo"


def test_contactos_temporizador_a_la_desconexion():
    d, s, logo, boton, tem = _con_temporizador("LD_TOFF", 2.0)
    q2 = lambda: s.dev_etapa[logo["id"]][1]
    s.press(boton["id"]); _seg(s, 0.5)
    assert q2(), "con la entrada activa, la salida está activa"
    s.release(boton["id"]); _seg(s, 1.0)
    assert q2(), "sigue activa durante el retardo"
    _seg(s, 1.5)
    assert not q2(), "pasado el retardo se desactiva"
    s.press(boton["id"]); _seg(s, 0.5); s.release(boton["id"]); _seg(s, 1.0); s.press(boton["id"]); _seg(s, 2.0)
    assert q2(), "si vuelve la entrada durante el retardo, no cae"


def test_contactos_temporizador_conexion_desconexion():
    d, s, logo, boton, tem = _con_temporizador("LD_TONOFF", 1.0, 2.0)
    q2 = lambda: s.dev_etapa[logo["id"]][1]
    s.press(boton["id"]); _seg(s, 0.5)
    assert not q2()
    _seg(s, 1.0)
    assert q2(), "tras el retardo de conexión se activa"
    s.release(boton["id"]); _seg(s, 1.0)
    assert q2(), "y sigue activa durante el retardo de desconexión"
    _seg(s, 1.5)
    assert not q2()


def test_contactos_temporizador_sin_alimentacion_pierde_la_cuenta():
    d, s, logo, boton, tem = _con_temporizador("LD_TON", 2.0)
    s.press(boton["id"]); _seg(s, 1.5)
    assert s.dev_state[logo["id"]]["tim"][tem["id"]]["t"] > 1.0
    for h in d.sheets[:1]:
        h.wires = [w for w in h.wires if (w["x1"], w["y1"], w["x2"], w["y2"]) != (560, 80, 560, 140)]
    from sim import Simulator
    s2 = Simulator(d); _seg(s2, 0.3)
    assert not s2.dev_state[logo["id"]]["tim"], "sin alimentación no hay cuenta"


def test_contactos_simbolo_del_temporizador():
    from consts import RED
    from model import LAMP_OFF
    d, s, logo, boton, tem = _con_temporizador("LD_TON", 2.0)
    dib = _dibuja(tem, None)
    cajas = [k for nm, a, k in dib if nm == "create_polygon"]
    assert len(cajas) == 1 and cajas[0]["fill"] == "#ffffff", "caja blanca"
    textos = [k["text"] for nm, a, k in dib if nm == "create_text"]
    assert textos == ["T001", "2 s"], "su nombre encima y el tiempo programado debajo"
    assert [k["text"] for nm, a, k in _dibuja(dict(tem, type="LD_TONOFF", delay_off=3.0), None) if nm == "create_text"][1] == "2/3 s"
    tiempo = lambda: [k["text"] for nm, a, k in _dibuja(tem, s) if nm == "create_text"][1]
    _contorno = lambda: next(k.get("outline") for nm, a, k in _dibuja(tem, s) if nm == "create_polygon")
    assert tiempo() == "0.0/2 s", "parado: 0 de 2 s"
    assert next(k["fill"] for nm, a, k in _dibuja(tem, s) if nm == "create_polygon") == "#ffffff", "en reposo, blanca"
    rojas = lambda: [1 for nm, a, k in _dibuja(tem, s) if nm == "create_line" and k.get("fill") == RED]
    s.press(boton["id"]); _seg(s, 1.0)
    assert 0.5 <= float(tiempo().split("/")[0]) <= 1.2 and tiempo().endswith("/2 s"), tiempo()
    caja = lambda: next(k["fill"] for nm, a, k in _dibuja(tem, s) if nm == "create_polygon")
    assert caja() == "#ffffff", "contando: el relleno sigue blanco"
    assert len(rojas()) >= 2 and _contorno() == RED, "contando: líneas rojas"
    _seg(s, 2.0)
    assert tiempo() == "2.0/2 s", "terminada la cuenta se queda en el total"
    assert caja() == LAMP_OFF, "terminada la cuenta, la caja pasa a gris"
    assert len(rojas()) >= 2 and _contorno() == RED, "y las líneas siguen rojas"
    s.release(boton["id"]); _seg(s, 0.5)
    assert caja() == "#ffffff" and not rojas(), "al soltarse vuelve a blanco y sin rojo"
    for tipo in ("LD_TOFF", "LD_TONOFF"):
        otro = dict(tem, type=tipo)
        assert [1 for nm, a, k in _dibuja(otro, None) if nm == "create_polygon" and k["fill"] == "#ffffff"]


def test_contactos_bits_de_memoria_simulacion():
    """I1 -> M1 (bobina); contacto de M1 -> Q2. Y autorretención con M2."""
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    E = Escalera(hoja)
    E.linea(400, "I1", "LD_COIL", label="M1")
    E.linea(560, "M1", "LD_COIL", label="Q2")
    from sim import Simulator
    s = Simulator(d); _ciclos(s)
    logo, boton = comp("LOGO8"), comp("PB_NO")
    assert s.dev_etapa[logo["id"]] == (False,) * 4
    s.press(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]] == (True, True, False, False), "I1 activa M1 y el contacto de M1 activa Q2"
    assert s.dev_state[logo["id"]]["m"][0] and not any(s.dev_state[logo["id"]]["m"][1:])
    s.release(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]] == (False,) * 4 and not any(s.dev_state[logo["id"]]["m"])


def ejecutar(solo=None):
    for nombre, f in sorted(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
