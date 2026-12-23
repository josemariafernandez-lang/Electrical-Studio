"""Pantalla de 16 x 6 caracteres del LOGO!: fecha y hora, y página 1/9 con las entradas."""
import _ruta  # noqa: F401
from devices.logo_pantalla import COLS, FILAS, cambia_pagina, pantalla, reloj


def test_inicio():
    filas, inv, caja = pantalla(0, [], 0)
    assert len(filas) == FILAS and all(len(f) == COLS for f in filas)
    assert "Dom.    00:00" in filas[2] and "2020-03-01" in filas[3]
    assert not inv and caja is None
    assert "Lun." in pantalla(0, [], 86400)[0][2] and "00:01" in pantalla(0, [], 60)[0][2]
    assert reloj(0).year == 2020


def test_entradas():
    filas, inv, caja = pantalla(1, [True] + [False] * 7)
    assert all(len(f) == COLS for f in filas)
    assert filas[0].startswith("I") and filas[0].endswith("1 /9 ")
    assert filas[1] == " " * 6 + "123456789" + " "
    assert filas[2] == "  10+0123456789 " and filas[3] == "  20+01234" + " " * 6
    assert inv == {(1, 6)} and caja is not None


def test_i12_y_limite():
    filas, inv, _ = pantalla(1, [False] * 11 + [True] + [True] * 5)
    assert inv == {(2, 7)}                      # I12 es el último que se puede activar
    assert pantalla(1, [False] * 9 + [True])[1] == {(2, 5)}      # I10


def test_paginas():
    assert cambia_pagina(1, 1) == 2 and cambia_pagina(9, 1) == 0 and cambia_pagina(0, -1) == 9 and cambia_pagina(0, 1) == 1 and cambia_pagina(1, -1) == 0


def test_salidas():
    filas, inv, caja = pantalla(2, [True] * 12, 0, [True, False, False, False, False, False, False, True] + [True] * 4)
    assert filas[0] == "Q          2 /9 " and filas[2] == "  10+0123456789 " and caja is not None
    assert inv == {(1, 6), (1, 13)}                 # Q1 y Q8; no hay más de ocho salidas
    assert pantalla(2, [], 0, [])[1] == set()


def test_analogicas_memorias_y_teclas():
    f, inv, _ = pantalla(3, [], 0, [], [10, 20, 500, 0, 7, 8, 9, 1])
    assert f[0] == "A I        3 /9 " and f[3] == "3 : 000500" + " " * 6 and f[5].startswith("5 : 000007")
    f, _, _ = pantalla(4, [], 0, [], [10, 20, 500, 0, 7, 8, 9, 1])
    assert f[0].startswith("A I") and f[1].startswith("6 : 000008") and f[3].startswith("8 : 000001") and f[4].strip() == ""
    f, _, _ = pantalla(6, [], 0, [], [], [100, 200])
    assert f[0].startswith("A Q") and f[1].startswith("6 : 000000")
    f, inv, caja = pantalla(7, [], 0, [], [], [], [True] + [False] * 48 + [True] * 15)
    assert inv == {(1, 6)} and f[5] == "  40+0123456789 " and caja == (1, 5, 5, 15)
    f, inv, caja = pantalla(8, [], 0, [], [], [], [False] * 49 + [True] + [False] * 13 + [True])
    assert inv == {(1, 5), (2, 9)} and f[1].startswith("  50+") and f[2] == "  60+01234      " and caja == (1, 5, 2, 15)
    f, inv, _ = pantalla(9, [], 0, [], [], [], (), {"C3→"})
    assert f[0].startswith("ESC+C. .") and f[0].endswith("9 /9 ") and inv == {(3, 11)}


def test_ventana_navegacion_y_esc():
    import types
    from _tkfalso import tk_falso
    with tk_falso():
        from devices import logo_win as L
        sim = types.SimpleNamespace(logo_teclas=set(), last=types.SimpleNamespace(energized={7: True}))
        w = L.LogoWindow.__new__(L.LogoWindow)
        w.app, w.comp, w._pagina, w._esc, w._pulsada = types.SimpleNamespace(sim=sim), {"id": 7}, 0, False, None
        w._n_avisos = w._aviso = 0
        w.refrescar, w.winfo_exists = (lambda: None), (lambda: True)

        def clic(nombre):
            (x0, y0, x1, y1), _ = L.TECLAS[nombre]
            w._press(types.SimpleNamespace(x=(x0 + x1) / 2 * L.K, y=(y0 + y1) / 2 * L.K))

        def esc():
            x0, y0, x1, y1 = L.ESC_ZONA
            w._press(types.SimpleNamespace(x=(x0 + x1) / 2 * L.K, y=(y0 + y1) / 2 * L.K))
        clic("C4←")
        assert w._pagina == 9                                        # a la izquierda de la fecha está la 9/9
        clic("C3→")
        for _ in range(9):
            clic("C3→")
        assert w._pagina == 9 and not sim.logo_teclas                # sin ESC las flechas solo cambian de página
        clic("C4←")
        assert w._pagina == 8
        clic("C3→")
        clic("C1↑")
        assert not sim.logo_teclas                                   # sin ESC no valen como entradas
        esc()
        clic("C1↑")
        assert sim.logo_teclas == {"C1↑"} and w._pagina == 9
        w._suelta()
        assert not sim.logo_teclas
        esc()
        assert not w._esc
        w._pagina, w._n_avisos = 0, 0
        esc(); clic("C2↓")
        assert not sim.logo_teclas, "en la pantalla de fecha, ESC + tecla no hace nada"
        w._n_avisos, w._pagina = 1, 3                                # con un texto de aviso en pantalla (en cualquier página), ESC + tecla vale como entrada
        clic("C2↓")
        assert sim.logo_teclas == {"C2↓"}
        w._suelta(); esc()
        assert not sim.logo_teclas and not w._esc


def test_texto_de_aviso_en_el_catalogo():
    from model import (CLAVES_AJUSTES, COUNTER_DEFAULTS, FD_CATEGORIES, LADDER_CATEGORIES, RANGOS_PARAMETROS, TEXTO_LINEAS, TIMER_PARAMS, TYPES)
    assert "LD_TEXTO" in dict((n, ks) for n, _, ks in LADDER_CATEGORIES)["Otros"] and "FD_TEXTO" in dict((n, ks) for n, _, ks in FD_CATEGORIES)["Otros"]
    assert TYPES["LD_TEXTO"]["terms"] == [(-40, 0)] and TYPES["FD_TEXTO"]["terms"] == [(-40, 0), (60, 0)]
    assert TIMER_PARAMS["LD_TEXTO"] == [("tx_pri", "Prioridad (0 a 127)")] and RANGOS_PARAMETROS["tx_pri"] == (0, 127) and COUNTER_DEFAULTS["tx_pri"] == 0
    assert len(TEXTO_LINEAS) == 6 and set(TEXTO_LINEAS) <= set(CLAVES_AJUSTES), "las seis líneas se copian al pegar"
    assert "FD_UMBRAL" in dict((n, ks) for n, _, ks in FD_CATEGORIES)["Analógicos"]


def test_texto_de_aviso_prioridad_y_pantalla():
    from _circuitos import Diagrama, _ciclos, _con_hoja_de_funciones
    from devices.logo_avisos import avisos_activos
    from sim import Simulator
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    i1 = D.elemento("FD_IN", 100, 400, label="I1")
    a = D.elemento("FD_TEXTO", 260, 420, tx_pri=3, tx_l1="HOLA", tx_l3="  CALOR")
    q2 = D.elemento("FD_OUT", 440, 420, label="Q2")
    D.une(i1, a); D.une(a, q2)
    hi = D.elemento("FD_HI", 100, 600)
    b = D.elemento("FD_TEXTO", 260, 620, tx_pri=9, tx_l2="ALARMA")
    D.une(hi, b)
    s = Simulator(d); _ciclos(s, 4)
    tim = lambda: s.dev_state[logo["id"]]["tim"]
    assert not s.dev_etapa[logo["id"]][1], "Q sigue a En"
    assert [x["pri"] for x in avisos_activos(tim())] == [9], "solo el constante está activo"
    s.press(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][1]
    act = avisos_activos(tim())
    assert [x["pri"] for x in act] == [9, 3] and act[1]["lineas"][0] == "HOLA" and act[1]["lineas"][2] == "  CALOR"
    a["tx_pri"] = 20; _ciclos(s, 2)
    assert avisos_activos(tim())[0]["lineas"][0] == "HOLA", "manda el de mayor prioridad"
    a["tx_pri"] = 9; _ciclos(s, 2)
    assert avisos_activos(tim())[0]["lineas"][1] == "ALARMA", "a igual prioridad se queda el que llevaba más tiempo activo"
    s.release(boton["id"]); _ciclos(s, 4)
    assert len(avisos_activos(tim())) == 1
    filas, inv, _ = pantalla(0, [], 0, aviso=act[1]["lineas"])
    assert filas[0] == "HOLA" + " " * 12 and filas[2] == "  CALOR" + " " * 9 and all(len(f) == COLS for f in filas) and not inv
    assert "00:00" in pantalla(0, [], 0)[0][2], "sin aviso, la fecha y hora"
    for pg in (0, 1, 5, 9):
        assert pantalla(pg, [True], 0, aviso=act[1]["lineas"])[0][0] == "HOLA" + " " * 12, "el aviso se ve en cualquier página"


def test_texto_de_aviso_se_dibuja():
    import export, symbols
    from model import Project
    for tipo in ("LD_TEXTO", "FD_TEXTO"):
        c = Project().add_comp(tipo, 200, 200)
        c["tx_pri"] = 7
        R = export.Recorder()
        symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
        assert any(i["k"] == "text" and i.get("text") == "En" for i in R.items) and not any("Prio" in str(i.get("text")) for i in R.items), tipo


def test_texto_de_aviso_editor_de_casillas():
    """La rejilla de 6 x 16 casillas del panel (con un tk mínimo): escribir avanza, Retroceso borra y vuelve, y las líneas se guardan en el elemento."""
    import types
    from _tkfalso import tk_falso
    from model import Project
    with tk_falso():
        import panel_props_elemento as P
        tk = P.tk

        class Var:
            def __init__(self, value=""):
                self.v, self.cbs = value, []

            def get(self):
                return self.v

            def set(self, v):
                self.v = v
                for cb in list(self.cbs):
                    cb()

            def trace_add(self, modo, cb):
                self.cbs.append(cb)

        foco = {}

        class Widget:
            def __init__(self, *a, textvariable=None, **kw):
                self.var, self.bindings = textvariable, {}

            pack = grid = lambda self, *a, **kw: None
            bind = lambda self, ev, f: self.bindings.__setitem__(ev, f)
            after = lambda self, ms, f: None

            def focus_set(self):
                foco["e"] = self

            def select_range(self, a, b):
                pass
        tk.StringVar, tk.Entry, tk.Frame, tk.Button = Var, Widget, Widget, Widget
        tk.FLAT = None
        proj = Project()
        c = proj.add_comp("LD_TEXTO", 100, 100)
        pasos = []
        app = types.SimpleNamespace(commit_pending=lambda: None, project=proj, push_undo=lambda: pasos.append(1))
        panel = types.SimpleNamespace(app=app, body=Widget(), _keep=[], _section=lambda t: None, _texto_aviso=P.ElementoMixin._texto_aviso)
        panel.__dict__["_texto_aviso"](panel, c)
        casillas = panel._keep[0]
        assert len(casillas) == 6 and all(len(f) == 16 for f in casillas)
        for ch in "HOLA":                                   # se escribe en la casilla con el foco: va avanzando
            foco["e"] = foco.get("e") or casillas[0][0][1]
            fila, k = next((f, k) for f in range(6) for k in range(16) if casillas[f][k][1] is foco["e"])
            casillas[fila][k][0].set(ch)
        assert c["tx_l1"] == "HOLA" and len(pasos) == 1, "un solo deshacer por sesión de edición"
        casillas[2][3][0].set("xy")                         # dos letras en una casilla: manda la última
        assert c["tx_l3"] == "   y"
        casillas[0][3][1].bindings["<BackSpace>"](None)     # borra la A
        assert c["tx_l1"] == "HOL"
        casillas[0][2][1].bindings["<BackSpace>"](None)     # casilla con L: la borra
        casillas[0][2][1].bindings["<BackSpace>"](None)     # ya vacía: borra la anterior (la O)
        assert c["tx_l1"] == "H"


def test_texto_de_aviso_con_valores_de_bloques():
    from _circuitos import Diagrama, _ciclos, _con_hoja_de_funciones, _seg
    from devices.logo_avisos import valor_de_bloque, valores_para_avisos
    from devices.logo_avisos import con_valores
    from sim import Simulator
    assert con_valores(["T={A} y {B }", "{no}", "sin"], {"A": "12", "B": "3.5"}) == ["T=12 y 3.5", "--", "sin"]
    assert valor_de_bloque("LD_CONTADOR", {"v": 7}) == "7" and valor_de_bloque("LD_TON", {"t": 1.26}) == "1.3" and valor_de_bloque("LD_TON", {"t": 2.0}) == "2.0"
    assert valor_de_bloque("LD_MATE", {"aq": 250}) == "250" and valor_de_bloque("LD_AMP", {"valor": 80.5}) == "80.5" and valor_de_bloque("LD_TON", None) is None
    assert valor_de_bloque("LD_TON", {"t": 9.0, "out": True}, {"delay": 5.0}) == "5.0", "no pasa del tiempo programado y siempre lleva un decimal"
    assert valor_de_bloque("LD_TONOFF", {"t": 9.0, "out": True}, {"delay": 5.0, "delay_off": 7.0}) == "7.0"
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    i1 = D.elemento("FD_IN", 100, 400, label="I1")
    logo["ai"] = 2                                         # con dos AI en la CPU existen AI1 y AI2
    t = D.elemento("FD_TON", 260, 420, delay=10.0, label="T1")
    a = D.elemento("FD_TEXTO", 260, 620, tx_l1="Ta={T1}", tx_l2="AI1={AI1}")
    D.une(i1, t); D.une(i1, a)
    s = Simulator(d); _ciclos(s, 2)
    s.press(boton["id"]); _seg(s, 3)
    v = valores_para_avisos(s)
    assert 2.5 < float(v["T1"]) <= 3.5 and v["AI1"] == "0"
    from devices.logo_avisos import avisos_activos
    lineas = con_valores(avisos_activos(s.dev_state[logo["id"]]["tim"])[0]["lineas"], v)
    assert lineas[0].startswith("Ta=") and lineas[1] == "AI1=0"


def test_lcd_solo_redibuja_lo_que_cambia():
    from devices.logo_lcd import Lcd

    class Cv:
        def __init__(self):
            self.n, self.borrados = 0, []

        def delete(self, tag):
            self.borrados.append(tag)

        def __getattr__(self, nombre):
            if nombre.startswith("create_"):
                def crea(*a, **kw):
                    self.n += 1
                return crea
            raise AttributeError(nombre)
    cv = Cv()
    lcd = Lcd(cv, (0, 0, 160, 120), dict(texto="#000", inverso="#fff"), ("Courier", -10))
    f, inv, caja = pantalla(1, [True] + [False] * 7)
    lcd.dibuja(None, f, inv, caja)
    primero = cv.n
    assert primero > 20
    cv.n, cv.borrados = 0, []
    lcd.dibuja(None, f, inv, caja)
    assert cv.n == 0 and not cv.borrados, "pantalla igual: no se toca el canvas"
    f2, inv2, caja2 = pantalla(1, [True, True] + [False] * 6)             # se activa I2: solo cambia la fila de las cifras
    lcd.dibuja(None, f2, inv2, caja2)
    assert cv.borrados == ["lcd_f1"] and 0 < cv.n <= 12, "solo una fila (9 cifras y 2 casillas inversas)"
    cv.n, cv.borrados = 0, []
    lcd.dibuja("#ffb000", f2, inv2, caja2)                                # la retroiluminación tapa: se repinta todo encima
    assert "lcd_fondo" in cv.borrados and "lcd_caja" in cv.borrados and cv.n > 20
    cv.n, cv.borrados = 0, []
    lcd.dibuja("#ffb000", f2, inv2, caja2)
    assert cv.n == 0
    lcd.limpia()
    assert cv.borrados == ["lcd"]
    lcd.limpia()
    assert cv.borrados == ["lcd"], "ya vacía: nada que borrar"


def test_texto_de_aviso_muestra_la_cuenta_de_un_contador():
    from _circuitos import Diagrama, _ciclos, _con_hoja_de_funciones
    from devices.logo_avisos import avisos_activos, con_valores, valores_para_avisos
    from sim import Simulator
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    i1 = D.elemento("FD_IN", 100, 400, label="I1")
    c = D.elemento("FD_CONTADOR", 260, 420, label="C1", cnt_on=50, cnt_off=0)
    hi = D.elemento("FD_HI", 100, 600)
    a = D.elemento("FD_TEXTO", 260, 620, tx_l1="Piezas: {C1}")
    D.une(i1, c, -1, 1); D.une(hi, a)                       # Cnt es la segunda entrada (la primera es R)
    s = Simulator(d); _ciclos(s, 2)
    for _ in range(3):
        s.press(boton["id"]); _ciclos(s, 3); s.release(boton["id"]); _ciclos(s, 3)
    assert valores_para_avisos(s)["C1"] == "3"
    assert con_valores(avisos_activos(s.dev_state[logo["id"]]["tim"])[0]["lineas"], valores_para_avisos(s))[0] == "Piezas: 3"


def test_entradas_analogicas_del_modulo_siguen_a_las_de_la_cpu():
    from test_contactos_modulos import _con_am2_ea
    from _circuitos import _ciclos
    from devices.logo_ciclo import _valores_ai
    from devices.logo_avisos import valores_para_avisos
    from sim import Simulator
    d, logo, am2, w = _con_am2_ea()
    for n, nombres in ((0, ["AI1", "AI2"]), (2, ["AI1", "AI2", "AI3", "AI4"]), (4, ["AI1", "AI2", "AI3", "AI4", "AI5", "AI6"])):
        logo["ai"] = n
        assert [o for o in d.opciones_programa("LD_AI") if o.startswith("AI")] == nombres, n
        s = Simulator(d); _ciclos(s, 8)
        v = _valores_ai(s)
        assert len(v) == n + 2 and abs(v[n] - 5.0) < 1e-9, (n, v)              # la AI del módulo (U1 = 5 V) es la que sigue a las de la CPU
        assert valores_para_avisos(s)[f"AI{n + 1}"] == "500" and f"AI{n + 3}" not in valores_para_avisos(s)
