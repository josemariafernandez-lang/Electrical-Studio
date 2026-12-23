"""Pruebas del diagrama de funciones: elementos, hojas, simulación (lógica, temporizadores, contadores, analógicos) y lenguajes.
Ejecutar: python tests/test_funciones.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _circuitos import Diagrama, _ciclos, _con_hoja_de_funciones, _ejemplo, _seg
from model import ELEMENTOS_PROGRAMA, FD_ELEMENTS, SHEET_KINDS, TYPES, Document, term_points


def test_funciones_tipos_y_hoja():
    assert SHEET_KINDS["funciones"] == ("Hoja de diagrama de funciones", "Diagrama de funciones")
    assert len(FD_ELEMENTS) == len(set(FD_ELEMENTS)) and set(FD_ELEMENTS) <= set(TYPES)
    for k in FD_ELEMENTS:
        assert TYPES[k].get("fd"), k
    for k in ("FD_TON", "FD_CONTADOR", "FD_UMBRAL", "FD_MUX", "FD_ERRMATE"):
        base = TYPES["LD_" + k[3:]]
        assert TYPES[k]["terms"][:-1] == base["terms"] and TYPES[k]["terms"][-1] == (60, 0), "los de contactos más la salida a la derecha"
    assert TYPES["FD_IN"]["terms"] == [(40, 0)] and TYPES["FD_OUT"]["terms"] == [(-40, 0), (60, 0)] and TYPES["FD_MEM"]["terms"] == TYPES["FD_AOUT"]["terms"], "las salidas dejan pasar la señal"
    assert set(FD_ELEMENTS) <= set(ELEMENTOS_PROGRAMA)
    d = Document()
    h = d.add_sheet("F"); h.kind = "funciones"; h.simular = False
    d2 = Document(); d2.loads(d.dumps())
    assert [(s.kind, s.simular) for s in d2.sheets] == [("esquema", True), ("funciones", False)], "el tipo y «Simular hoja» se guardan"
    assert d2.lenguajes_simulados() == []
    d2.sheets[1].simular = True
    assert d2.lenguajes_simulados() == ["funciones"]
    d2.sheets[1].simular = False
    copia = d2.duplicate_sheet(1)
    assert copia.kind == "funciones" and copia.simular is False, "la copia conserva el tipo de hoja y «Simular hoja»"


def test_funciones_lenguajes_simulados():
    d, s, comp, h = _con_hoja_de_funciones()
    assert d.lenguajes_simulados() == ["funciones"], "la de contactos no se simula"
    d.sheets[1].simular = True
    assert d.lenguajes_simulados() == ["contactos", "funciones"], "mezclar lenguajes: el programa avisa al simular"
    h.simular = False
    assert d.lenguajes_simulados() == ["contactos"]


def test_funciones_entrada_salida_y_funciones_logicas():
    from sim import Simulator
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    i1 = D.elemento("FD_IN", 160, 400, label="I1")
    hi = D.elemento("FD_HI", 160, 520)
    y = D.elemento("FD_AND", 300, 460)
    q2 = D.elemento("FD_OUT", 460, 460, label="Q2")
    D.une(i1, y, -1, 0); D.une(hi, y, -1, 1); D.une(y, q2)
    n = D.elemento("FD_NOT", 300, 600)
    q3 = D.elemento("FD_OUT", 460, 600, label="Q3")
    D.une(i1, n); D.une(n, q3)
    s = Simulator(d); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]] == (False, False, True, False), "I1 = 0: AND = 0 y NOT = 1 (Q3)"
    s.press(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]] == (False, True, False, False), "I1 = 1: AND con Hi = 1 (Q2) y NOT = 0"
    assert s.potential(term_points(i1)[0], 2) == "+", "el cable con señal a 1 se ilumina"
    s.release(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]] == (False, False, True, False)


def test_funciones_tablas_de_verdad():
    from devices.logo_funciones import _puerta
    for a in (False, True):
        for b in (False, True):
            assert _puerta("AND", [a, b]) == (a and b) and _puerta("NAND", [a, b]) == (not (a and b))
            assert _puerta("OR", [a, b]) == (a or b) and _puerta("NOR", [a, b]) == (not (a or b))
            assert _puerta("XOR", [a, b]) == (a != b)
        assert _puerta("NOT", [a]) == (not a)
    assert _puerta("AND", [True, True, True, False]) is False and _puerta("OR", [False, False, False, True]) is True


def test_funciones_sin_conectar_y_encadenado():
    from sim import Simulator
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    i1 = D.elemento("FD_IN", 100, 400, label="I1")
    a1 = D.elemento("FD_NAND", 240, 400)                 # tres entradas sin conectar valen 1
    a2 = D.elemento("FD_NOR", 380, 400)                  # entradas sin conectar valen 0
    q = D.elemento("FD_OUT", 520, 400, label="Q4")
    D.une(i1, a1, -1, 0); D.une(a1, a2, -1, 0); D.une(a2, q)
    s = Simulator(d); _ciclos(s, 4)
    # I1 = 0: NAND = 1 -> NOR = 0 -> Q4 = 0
    assert not s.dev_etapa[logo["id"]][3]
    s.press(boton["id"]); _ciclos(s, 4)
    # I1 = 1: NAND (con 1, 1, 1) = 0 -> NOR (con 0, 0, 0, 0) = 1 -> Q4 = 1
    assert s.dev_etapa[logo["id"]][3], "dos funciones encadenadas se resuelven en el mismo ciclo"


def test_funciones_temporizador_y_contador():
    from sim import Simulator
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    i1 = D.elemento("FD_IN", 100, 400, label="I1")
    t = D.elemento("FD_TON", 260, 420, delay=1.0)
    q2 = D.elemento("FD_OUT", 440, 420, label="Q2")
    D.une(i1, t); D.une(t, q2)
    s = Simulator(d); _ciclos(s, 3)
    assert not s.dev_etapa[logo["id"]][1]
    s.press(boton["id"]); _seg(s, 0.5)
    assert not s.dev_etapa[logo["id"]][1], "antes del retardo no sale"
    _seg(s, 1.0)
    assert s.dev_etapa[logo["id"]][1], "pasado el retardo, Q2 = 1"
    s.release(boton["id"]); _ciclos(s, 3)
    assert not s.dev_etapa[logo["id"]][1]


def test_funciones_relé_autoenclavador_con_realimentacion():
    from sim import Simulator
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    i1 = D.elemento("FD_IN", 100, 400, label="I1")
    rs = D.elemento("FD_RS", 260, 420)
    q2 = D.elemento("FD_OUT", 440, 420, label="Q2")
    D.une(i1, rs, -1, 0); D.une(rs, q2)
    s = Simulator(d); _ciclos(s, 3)
    s.press(boton["id"]); _ciclos(s, 4); s.release(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][1], "S activa el relé y se queda aunque se suelte"


def test_funciones_analogicos():
    from sim import Simulator
    from devices.logo_bloques import texto_mate
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    hi = D.elemento("FD_HI", 100, 400)
    mux = D.elemento("FD_MUX", 260, 420, ma_v=[640, 0, 0, 0])             # En = 1: AQ = V1 = 640
    um = D.elemento("FD_UMBRAL", 440, 420, um_on=500, um_off=400)
    q4 = D.elemento("FD_OUT", 600, 420, label="Q4")
    D.une(hi, mux, -1, 0); D.une(mux, um); D.une(um, q4)
    redes, mezcla = h.redes_analogicas()
    assert term_points(mux)[-1] in redes and term_points(um)[0] in redes and not mezcla, "la salida del multiplexor y la entrada Ax son analógicas"
    assert term_points(um)[-1] not in redes
    s = Simulator(d); _ciclos(s, 8)
    assert texto_mate(s, mux) == "AQ 640"
    assert s.dev_etapa[logo["id"]][3], "640 > 500: el umbral conecta y Q4 = 1"
    assert s.potential(term_points(mux)[-1], 2) == "AN", "la señal analógica se ilumina en morado"
    # mezclar una salida analógica con una entrada normal se detecta
    D.hoja.add_wire(*term_points(mux)[-1], *term_points(q4)[0])
    assert h.redes_analogicas()[1]


def test_funciones_entrada_analogica_y_salida_analogica():
    from sim import Simulator
    d, s, comp, h = _con_hoja_de_funciones()
    d.sheets[0].add_comp("LOGO_AM2", 3000, 300)
    comp("LOGO8")["ai"] = 2
    D = Diagrama(h)
    hi = D.elemento("FD_HI", 100, 400)
    mux = D.elemento("FD_MUX", 260, 420, ma_v=[300, 0, 0, 0])
    aq = D.elemento("FD_AOUT", 440, 420, label="AQ1")
    D.une(hi, mux, -1, 0); D.une(mux, aq)
    assert d.opciones_programa("FD_AOUT", aq) == ["AQ1", "AQ2"] and d.opciones_programa("FD_AIN")[:2] == ["AI1", "AI2"]
    s = Simulator(d); _ciclos(s, 6)
    assert next(v["tim"][aq["id"]]["ax"] for v in s.dev_state.values() if aq["id"] in v["tim"]) == 300


def test_funciones_copia_de_la_hoja_deja_las_salidas_sin_asignar():
    d, s, comp, h = _con_hoja_de_funciones()
    D = Diagrama(h)
    D.elemento("FD_OUT", 440, 420, label="Q2")
    D.elemento("FD_AOUT", 440, 520, label="AQ1")
    i = d.sheets.index(h)
    copia = d.duplicate_sheet(i)
    salidas = [c for c in copia.comps if c["type"] in ("FD_OUT", "FD_AOUT")]
    assert len(salidas) == 2 and all(c["label"] == "" for c in salidas), "cada salida solo puede tener un elemento: las de la copia quedan sin asignar"
    assert [c["label"] for c in h.comps] == ["Q2", "AQ1"]


def test_funciones_aviso_si_se_mezclan_lenguajes_al_simular():
    """Con hojas de contactos y de funciones marcadas «Simular hoja» no se simula y sale el error; con una sola sí."""
    from _tkfalso import tk_falso
    d, s, comp, h = _con_hoja_de_funciones()
    with tk_falso(messagebox=True) as mb:
        mensajes = []
        getattr(mb, "messagebox", mb).showerror = lambda titulo, texto: mensajes.append(texto)
        from simctl import SimMixin

        class App(SimMixin):
            def __init__(self, doc):
                self.doc, self.sim = doc, None
                self.after = lambda *a, **k: "id"
                self.wire_start = self.drag = self.sel = None
                self.enlace = None
                self.redraw = lambda: None
                self.commit_bundle = lambda: None
        app = App(d)
        d.sheets[1].simular = True                         # contactos y funciones a la vez
        app.sim_start()
        assert app.sim is None and len(mensajes) == 1 and "sólo se puede simular con un lenguaje de programación" in mensajes[0]
        d.sheets[1].simular = False                        # solo funciones
        app.sim_start()
        assert app.sim is not None and len(mensajes) == 1, "con un solo lenguaje se simula"


def test_funciones_dibujo_simulando():
    """Todos los elementos del diagrama de funciones se dibujan, con y sin simulación (estados de entradas, funciones y bloques)."""
    from sim import Simulator
    from _circuitos import _dibuja
    from model import FD_ELEMENTS
    d, s, comp, h = _con_hoja_de_funciones()
    D = Diagrama(h)
    hi = D.elemento("FD_HI", 100, 400)
    mux = D.elemento("FD_MUX", 260, 420, ma_v=[640, 0, 0, 0])
    um = D.elemento("FD_UMBRAL", 440, 420, um_on=500, um_off=400)
    q4 = D.elemento("FD_OUT", 600, 420, label="Q4")
    D.une(hi, mux, -1, 0); D.une(mux, um); D.une(um, q4)
    for k in FD_ELEMENTS:
        if k not in ("FD_IN", "FD_MUX", "FD_UMBRAL", "FD_OUT"):
            D.elemento(k, 100, 1000)
    s = Simulator(d); _ciclos(s, 6)
    for c in h.comps:
        assert _dibuja(c, None) and _dibuja(c, s), c["type"]


def _paleta(panel_palette):
    from model import FD_CATEGORIES
    for _, icono, claves in FD_CATEGORIES:
        assert icono in claves
        for k in claves:
            assert panel_palette._caption(k), k
    assert panel_palette._caption("FD_UMBRAL") == panel_palette._caption("LD_UMBRAL"), "mismo nombre que su equivalente de contactos"


def test_funciones_opciones_nombres_y_paleta():
    from model import FD_CATEGORIES
    from _tkfalso import tk_falso
    with tk_falso():
        import panel_palette
        _paleta(panel_palette)
    d, s, comp, h = _con_hoja_de_funciones()
    entradas = d.opciones_programa("FD_IN")
    assert entradas[:8] == [f"I{n}" for n in range(1, 9)] and not [e for e in entradas if not e.startswith("I")], "la entrada solo se asigna a I1..I8 (I9..I12 con módulo)"
    d.hay_ampliacion = lambda: True
    assert d.opciones_programa("FD_IN") == [f"I{n}" for n in range(1, 13)], "con módulo de ampliación, también I9..I12"
    del d.hay_ampliacion
    assert d.opciones_programa("FD_LO") == ["Lo"] and d.opciones_programa("FD_HI") == ["Hi"]
    D = Diagrama(h)
    D.elemento("FD_OUT", 440, 420, label="Q3")
    assert "Q3" not in d.opciones_programa("FD_OUT"), "cada salida admite un solo elemento de salida"
    t = D.elemento("FD_TON", 260, 420)
    assert t["label"] == "T001"
    assert d.nombres_asignacion()["Hi"] == "(Constante 1)" and d.nombres_asignacion()["T001"] == "(Temporizador a la conexión)"
    assert [c[0] for c in FD_CATEGORIES] == ["Entradas y salidas", "Funciones básicas", "Temporizadores", "Contadores", "Otros", "Analógicos"]


def test_funciones_tecla_estados_y_memoria():
    """Tecla, estado 0, estado 1 y memoria: etiqueta fija de las constantes, bit de memoria como salida única y lectura en el ciclo."""
    from model import FD_CATEGORIES
    from sim import Simulator
    from _circuitos import _dibuja
    assert [k for k in FD_CATEGORIES[0][2]][:5] == ["FD_IN", "FD_TECLA", "FD_LO", "FD_HI", "FD_MEM"]
    d, s, comp, h = _con_hoja_de_funciones()
    D = Diagrama(h)
    assert h.add_comp("FD_HI", 0, 0)["label"] == "Hi" and h.add_comp("FD_LO", 0, 0)["label"] == "Lo"
    tecla = D.elemento("FD_TECLA", 100, 400, label="C1↑")
    hi = D.elemento("FD_HI", 100, 500)
    y = D.elemento("FD_AND", 260, 450)
    m = D.elemento("FD_MEM", 440, 450, label="M3")
    D.une(tecla, y, -1, 0); D.une(hi, y, -1, 1); D.une(y, m)
    assert "M3" not in d.opciones_programa("FD_MEM") and "M4" in d.opciones_programa("FD_MEM", m)
    assert d.opciones_programa("FD_TECLA") == ["C2↓", "C3→", "C4←"], "C1↑ ya está en uso"
    q2 = D.elemento("FD_OUT", 640, 450, label="Q2")
    D.une(m, q2)                                              # la memoria deja pasar su señal por la derecha
    lo = D.elemento("FD_LO", 100, 800)
    m2 = D.elemento("FD_MEM", 440, 800, label="M4")
    D.une(lo, m2)
    s = Simulator(d); _ciclos(s, 4)
    logo = comp("LOGO8")
    assert s.dev_etapa[logo["id"]][1] is False
    s.logo_teclas.add("C1↑"); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][1] is True, "tecla Y estado 1 -> M3 -> Q2"
    s.logo_teclas.clear(); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][1] is False
    for c in h.comps:
        assert _dibuja(c, s), c["type"]


def test_funciones_salida_unida_a_su_entrada():
    d, s, comp, h = _con_hoja_de_funciones()
    D = Diagrama(h)
    assert not h.salida_unida_a_su_entrada()
    i1 = D.elemento("FD_IN", 100, 400, label="I1")
    y = D.elemento("FD_AND", 260, 400)
    D.une(i1, y, -1, 0)
    assert not h.salida_unida_a_su_entrada(), "una entrada de otro elemento no cuenta"
    D.une(y, y, -1, 2)
    assert h.salida_unida_a_su_entrada(), "la salida de la puerta vuelve a una de sus entradas"
    h.wires.clear()
    assert not h.salida_unida_a_su_entrada()
    m = D.elemento("FD_MEM", 500, 600, label="M3")
    D.une(m, m, -1, 0)
    assert h.salida_unida_a_su_entrada(), "la memoria deja pasar su señal: su salida a su entrada es un bucle"


def test_funciones_realimentacion_retiene_el_valor():
    """Autoenclavamiento: la salida vuelve a una entrada de la puerta OR; al soltar el pulsador la salida sigue a 1 (como en el LOGO! real)."""
    from sim import Simulator
    d, s, comp, h = _con_hoja_de_funciones()
    logo, boton = comp("LOGO8"), comp("PB_NO")
    D = Diagrama(h)
    i1 = D.elemento("FD_IN", 100, 400, label="I1")
    o = D.elemento("FD_OR", 260, 400)
    q2 = D.elemento("FD_OUT", 460, 400, label="Q2")
    D.une(i1, o, -1, 1); D.une(o, q2); D.une(q2, o, -1, 0)
    s = Simulator(d); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][1] is False
    s.press(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][1] is True
    s.release(boton["id"]); _ciclos(s, 4)
    assert s.dev_etapa[logo["id"]][1] is True, "la realimentación retiene la salida"


def test_funciones_cada_entrada_se_asigna_una_sola_vez():
    d, s, comp, h = _con_hoja_de_funciones()
    D = Diagrama(h)
    a = D.elemento("FD_IN", 100, 100, label="I1")
    assert "I1" not in d.opciones_programa("FD_IN") and "I1" in d.opciones_programa("FD_IN", a), "la suya sigue disponible para ella misma"
    assert "I2" in d.opciones_programa("FD_IN")
    t = D.elemento("FD_TECLA", 100, 200, label="C1↑")
    assert "C1↑" not in d.opciones_programa("FD_TECLA") and "C2↓" in d.opciones_programa("FD_TECLA")
    D.elemento("FD_HI", 100, 300); D.elemento("FD_HI", 100, 400)
    assert d.opciones_programa("FD_HI") == ["Hi"], "las constantes se pueden repetir"
    comp("LOGO8")["ai"] = 2
    b = D.elemento("FD_AIN", 100, 500, label="AI1")
    assert "AI1" not in d.opciones_programa("FD_AIN") and "AI1" in d.opciones_programa("FD_AIN", b)


def ejecutar(solo=None):
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
