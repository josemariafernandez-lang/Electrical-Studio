"""Ayudantes comunes de las pruebas del diagrama de contactos: construyen circuitos de ejemplo, simulan ciclos y dibujan con un lienzo falso."""
import _ruta  # noqa: F401
from _tkfalso import tk_falso
from model import SHEET_KINDS, TEMPLATE_KINDS, Document, term_points


def con_celula(p, d, bien=True):
    """Célula de carga a la derecha del controlador de pesaje `d`, cableada a las bornas 8 (GN), 7 (WH), 6 (BK) y 5 (RD)
    (`bien` False: BK y RD cambiadas)."""
    t = term_points(d)
    cx, cy = t[4][0] + 320, t[4][1] + 30
    cel = p.add_comp("LOADCELL", cx, cy)
    p.add_wire_path(t[4][0], t[4][1], cx - 80, cy)                   # 8 (S+) a GN
    p.add_wire_path(t[5][0], t[5][1], cx + 80, cy)                   # 7 (S-) a WH
    rd, bk = (cx, cy - 80), (cx, cy + 80)
    if not bien:
        rd, bk = bk, rd
    p.add_wire_path(t[6][0], t[6][1], *bk)                           # 6 (E-) a BK
    p.add_wire(t[7][0], t[7][1], cx + 160, t[7][1]); p.add_wire(cx + 160, t[7][1], cx + 160, rd[1]); p.add_wire(cx + 160, rd[1], *rd)    # 5 (E+) a RD
    return cel


class _Boton:
    def __init__(self):
        self.activo = self.habilitado = None

    def set_active(self, v):
        self.activo = v

    def set_enabled(self, v):
        self.habilitado = v


def _app(kind):
    from panelctl import PanelMixin

    class App(PanelMixin):
        def __init__(self):
            self.sim, self.sim_paused = None, False
            self.mode, self.panel_tab, self.sel = "select", "palette", None
            self.undo_stack, self.redo_stack, self.clipboard = [], [], None
            self.tool_btns = {n: _Boton() for n in ("component", "ladder", "funciones", "delete", "wire", "select", "rotate", "text")}
            self.project = type("P", (), {"kind": kind, "shape_by_id": lambda s, i: None})()
            self.redraws = 0

        def current_items(self):
            return []

        def set_mode(self, m):
            self.mode = m

        def redraw(self):
            self.redraws += 1

        def ensure_right(self):
            pass

    return App()


def _ejemplo():
    """Proyecto de ejemplo (tests/datos/ejemplo_plc.pjt): pulsador en I1, programa I1 -> Q1 y piloto en la salida Q1."""
    import os
    from model import Document
    from sim import Simulator
    d = Document()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "ejemplo_plc.pjt"), encoding="utf-8") as f:
        d.loads(f.read())
    comp = lambda tipo: next(c for h in d.sheets for c in h.comps if c["type"] == tipo)
    s = Simulator(d)
    s.step(0.1)
    return d, s, comp


def _ciclos(s, n=3):
    for _ in range(n):
        s.step(0.1)


class _Lienzo:
    def __init__(self):
        self.n = []

    def __getattr__(self, nombre):
        return lambda *a, **k: self.n.append((nombre, a, k))


def _dibuja(c, s):
    from symbols import draw_component
    from consts import COL_PHASE
    cv = _Lienzo()
    draw_component(cv, c, w2s=lambda x, y: (x, y), scale=1.0, base="black", sel_color="blue", sim=s, cur=1,
                   pot_color=lambda f: COL_PHASE.get(f, "gray"))
    return cv.n


def _con_temporizador(tipo, delay, delay_off=None):
    """Ejemplo + segunda línea del programa: I1 -> temporizador T001 y, aparte, contacto de T001 -> bobina Q2."""
    d, s, comp = _ejemplo()
    hoja = d.sheets[1]
    E = Escalera(hoja)
    E.fila(400, "I1")
    tem = E.bloque(tipo, 400, delay=delay)
    if delay_off is not None:
        tem["delay_off"] = delay_off
    E.linea(560, tem["label"], "LD_COIL", label="Q2")
    from sim import Simulator
    s = Simulator(d); _ciclos(s)
    return d, s, comp("LOGO8"), comp("PB_NO"), tem


def _seg(s, segundos):
    for _ in range(int(round(segundos / 0.1))):
        s.step(0.1)


def _con_am2(valor1=730, valor2=250, alimentar_modulo=True, alimentar_cpu=True):
    """LOGO!8, módulo AM2 y dos voltímetros (en U1+/M1 y en U2+/M2); el programa lleva `valor1` a AQ1 y `valor2` a AQ2."""
    from model import Document, term_points
    d = Document()
    p = d.sheets[0]
    p.add_comp("X_L", 200, -20, label="-X1")                   # terminal en (200, 0)
    p.add_comp("X_N", 360, 40, label="-X2")                    # terminal en (360, 60)
    logo = p.add_comp("LOGO8", 600, 700, label="-PLC1")
    am2 = p.add_comp("LOGO_AM2", 1600, 700, label="-PLC2")
    pt = term_points(am2)                                      # L+, M, L+, M, U1+, M1, I1, U2+, M2, I2
    pl = dict(zip(__import__("model").term_names(logo), term_points(logo)))

    def cable(*pts):
        for a, b in zip(pts, pts[1:]):
            p.add_wire(a[0], a[1], b[0], b[1])
    cable((200, 0), (200, 1700))
    cable((360, 60), (1510, 60))
    if alimentar_modulo:
        cable((200, 100), (pt[0][0], 100), pt[0])
        cable((1510, 60), pt[1])
    if alimentar_cpu:
        cable((200, 150), (pl["L1"][0], 150), pl["L1"])
        cable((360, 60), pl["N"])
    voltimetros = []
    for k, (mas, menos) in enumerate(((pt[4], pt[5]), (pt[7], pt[8]))):
        v = p.add_comp("VOLT", mas[0] + 40, mas[1] + 640 + 400 * k, label=f"-PV{k + 1}")      # + en (x + 40, y + 600), - en (x + 40, y + 680)
        p.add_wire(mas[0], mas[1], mas[0] + 40, mas[1] + 600 + 400 * k)
        p.add_wire(menos[0], menos[1], mas[0] + 40, mas[1] + 680 + 400 * k)
        voltimetros.append(v)
    h = d.add_sheet("Contactos")
    h.kind = "contactos"
    h.add_comp("LD_P", 80, 80, label="")
    h.add_wire(80, 100, 80, 1580)
    for k, (valor, aq) in enumerate(((valor1, "AQ1"), (valor2, "AQ2"))):
        y = 400 + 500 * k                                       # En siempre a 1, el multiplexor da `valor` y un contacto analógico lo lleva a la salida AQ
        mux = h.add_comp("LD_MUX", 560, y + 200); mux["ma_v"] = [valor, 0, 0, 0]
        E = Escalera(h)
        E.cable((80, y + 180), (520, y + 180))
        E.fila(y + 300, mux["label"], "LD_AI", hasta=y)
        E.bloque("LD_AQ", y, label=aq)
    return d, logo, am2, voltimetros


def _con_am2_ea(peso=2500.0, conectar_m=True, alimentar_modulo=True):
    """LOGO!8, módulo AM2 y un controlador de pesaje (5 V con el peso por omisión) con A0+ en U1 y A0- en M1."""
    from devices import pesaje as P
    from model import Document, term_points, term_names
    d = Document()
    p = d.sheets[0]
    p.add_comp("X_L", 200, -20, label="-X1")
    p.add_comp("X_N", 360, 40, label="-X2")
    logo = p.add_comp("LOGO8", 600, 700, label="-PLC1")
    logo["ai"] = 4                                               # con cuatro AI en la CPU, las del módulo son AI5 y AI6
    am2 = p.add_comp("LOGO_AM2_EA", 1600, 700, label="-PLC2")
    w = p.add_comp(P.TYPE, 3000, 300, label="-A1")
    con_celula(p, w)
    w.update(pesom=peso, cel0=0.0, celk=1.0, w_un=1, w_bi=0, w_aos=1, w_aot=1)
    pe, pl, pw = term_points(am2), dict(zip(term_names(logo), term_points(logo))), dict(zip(term_names(w), term_points(w)))

    def cable(*pts):
        for a, b in zip(pts, pts[1:]):
            p.add_wire(a[0], a[1], b[0], b[1])
    cable((200, 0), (200, 1700))
    cable((360, 60), (1510, 60))
    cable((200, 100), (pe[0][0], 100), pe[0])
    if alimentar_modulo:
        cable((1510, 60), pe[1])
    cable((200, 150), (pl["L1"][0], 150), pl["L1"])
    cable((360, 60), pl["N"])
    cable((200, 200), (pw["20"][0], 200), pw["20"])             # el controlador, a la red
    cable((360, 60), (pw["19"][0] + 20, 60), (pw["19"][0] + 20, 260), pw["19"])
    p.add_wire(*pw["10"], *pe[6])                                # A0+ a U1
    if conectar_m:
        p.add_wire(*pw["9"], *pe[5])                             # A0- a M1
    h = d.add_sheet("Contactos")
    h.kind = "contactos"
    h.add_comp("LD_P", 80, 80, label="")
    h.add_wire(80, 100, 80, 1080)
    E = Escalera(h)
    um = E.linea(400, "AI5", "LD_UMBRAL", contacto="LD_AI", um_on=400, um_off=300)
    E.linea(560, um["label"], "LD_COIL", label="Q1")
    return d, logo, am2, w


def _textos(c):
    from symbols import draw_component

    class Cv:
        def __init__(s): s.n = []
        def __getattr__(s, name): return lambda *a, **k: s.n.append((name, a, k))

    cv = Cv()
    draw_component(cv, c, w2s=lambda x, y: (x, y), scale=1.0, base="black", sel_color="blue", sim=None, pot_color=lambda v: "black")
    return [k["text"] for nm, a, k in cv.n if nm == "create_text" and k["text"]]


def _con_ampliacion(con_cpu=True, alimentar_modulo=True, alimentar_cpu=True):
    """Esquema con LOGO! (opcional), módulo de ampliación, pulsador en I9 y lámpara en Q5; programa: I9 -> Q5 y contacto Q5 -> Q1."""
    from model import Document, term_points, term_names
    d = Document()
    p = d.sheets[0]
    p.add_comp("X_L", 200, -20, label="-X1")                   # terminal en (200, 0)
    p.add_comp("X_N", 360, 40, label="-X2")                    # terminal en (360, 60)
    logo = p.add_comp("LOGO8", 600, 700, label="-PLC1") if con_cpu else None
    exp = p.add_comp("LOGO_EXP", 1600, 700, label="-PLC2")
    pb = p.add_comp("PB_NO", 1100, 300, label="-S1")
    lamp = p.add_comp("LAMP", 2000, 700, label="-H1")

    def cable(*pts):
        for a, b in zip(pts, pts[1:]):
            p.add_wire(a[0], a[1], b[0], b[1])
    pe = dict(zip(term_names(exp), term_points(exp)))
    cable((200, 0), (200, 1700))                               # carril +
    cable((360, 60), (1510, 60), (2000, 60))                   # línea del neutro
    if alimentar_modulo:
        cable((200, 100), (pe["L1"][0], 100), pe["L1"])
        cable((1510, 60), pe["N"])
    if logo:
        pl = dict(zip(term_names(logo), term_points(logo)))
        if alimentar_cpu:
            cable((200, 150), (pl["L1"][0], 150), pl["L1"])
            cable((360, 60), pl["N"])
    a, b = term_points(pb)
    cable((200, a[1] - 40), (a[0], a[1] - 40), a)
    cable(b, (1250, b[1]), (1250, 160), (pe["I9"][0], 160), pe["I9"])
    la, lb = term_points(lamp)
    cable((2000, 60), la)
    cable(pe["Q5.1"], (pe["Q5.1"][0], 1700), (200, 1700))
    cable(pe["Q5.2"], (pe["Q5.2"][0], 1650), (lb[0], 1650), lb)
    h = d.add_sheet("Contactos")
    h.kind = "contactos"
    h.add_comp("LD_P", 80, 80, label="")
    h.add_wire(80, 100, 80, 1080)
    E = Escalera(h)
    E.linea(400, "I9", "LD_COIL", label="Q5")
    E.linea(560, "Q5", "LD_COIL", label="Q1")
    return d, logo, exp, pb, lamp


class Escalera:
    """Construye el diagrama de contactos de una hoja por filas, sin escribir coordenadas ni cables a mano. Los contactos van en x = 160 y los
    bloques con su terminal en x = 280; el raíl de alimentación está en x = 80 (la hoja del ejemplo lo tiene entre y = 780 y y = 1100).

        E = Escalera(hoja)
        amp = E.linea(800, "AI1", "LD_AMP", contacto="LD_AI", um_a=2.0)        # AI1 -> amplificador
        E.linea(900, amp["label"], "LD_UMBRAL", contacto="LD_AI", um_on=800)   # su AQ -> umbral
        E.linea(1000, "Q4", "LD_COIL")                                         # sin contacto: raíl -> bobina
    """

    X_RAIL, X_CONTACTO, X_BLOQUE, X_TERMINAL = 80, 160, 320, 280

    def __init__(self, hoja):
        self.hoja = hoja

    def cable(self, a, b):
        self.hoja.add_wire(*a, *b)

    def fila(self, y, etiqueta=None, contacto="LD_NO", hasta=None):
        """Cable del raíl hasta el terminal (x = 280) a la altura `y` (o a la de `hasta`, con un cable en diagonal); con `etiqueta`, pasando
        por un contacto de ese tipo. Devuelve el contacto."""
        destino = y if hasta is None else hasta
        if etiqueta is None:
            self.cable((self.X_RAIL, y), (self.X_TERMINAL, destino))
            return None
        self.cable((self.X_CONTACTO - 40, y), (self.X_RAIL, y))
        self.cable((self.X_CONTACTO + 40, y), (self.X_TERMINAL, destino))
        return self.hoja.add_comp(contacto, self.X_CONTACTO, y, label=etiqueta)

    def bloque(self, tipo, y, terminal=0, **campos):
        """Coloca un bloque con su terminal número `terminal` en (280, y) y le da los ajustes `campos`. No dibuja cables."""
        from model import TYPES
        tx, ty = TYPES[tipo]["terms"][terminal]
        c = self.hoja.add_comp(tipo, self.X_TERMINAL - tx, y - ty, **({"label": campos.pop("label")} if "label" in campos else {}))
        c.update(campos)
        return c

    def linea(self, y, etiqueta, tipo, terminal=0, contacto="LD_NO", **campos):
        """Una fila completa: raíl -> contacto (si hay `etiqueta`) -> terminal `terminal` de un bloque nuevo. Devuelve el bloque."""
        self.fila(y, etiqueta, contacto)
        return self.bloque(tipo, y, terminal, **campos)


class Diagrama:
    """Construye una hoja de diagrama de funciones: coloca elementos y los une con cables (de un terminal de uno a un terminal de otro).

        D = Diagrama(hoja)
        a = D.elemento("FD_IN", 160, 400, label="I1")
        q = D.elemento("FD_OUT", 400, 400, label="Q2")
        D.une(a, q)                                   # salida de `a` (su último terminal) a la entrada de `q`
    """

    def __init__(self, hoja):
        self.hoja = hoja

    def elemento(self, tipo, x, y, **campos):
        c = self.hoja.add_comp(tipo, x, y, **({"label": campos.pop("label")} if "label" in campos else {}))
        c.update(campos)
        return c

    def une(self, origen, destino, i_origen=-1, i_destino=0):
        """Cable desde el terminal `i_origen` (por omisión, el último: la salida) de `origen` al terminal `i_destino` de `destino`."""
        from model import term_points
        a, b = term_points(origen)[i_origen], term_points(destino)[i_destino]
        self.hoja.add_wire(*a, *b)


def _con_hoja_de_funciones():
    """Ejemplo con su hoja de contactos sin simular y una hoja de diagrama de funciones nueva: devuelve (d, s, comp, hoja de funciones)."""
    d, s, comp = _ejemplo()
    d.sheets[1].simular = False
    h = d.add_sheet("Funciones")
    h.kind = "funciones"
    return d, s, comp, h
