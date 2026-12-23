"""Pruebas del enlace con la instalación por Modbus (sin interfaz). Ejecutar: python tests/test_enlace.py"""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import time

import enlace
from enlace import Enlace, elementos_mapeables, estado_hueco, filas_de, repetidos
from model import Document, Project, clean_modbus, default_modbus
from modbus import ServidorModbus
from sim import Simulator


def _espera(cond, tiempo=3.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < tiempo:
        if cond():
            return True
        time.sleep(0.01)
    return False


def _circuito(boton="PB_NO"):
    """L - pulsador -S1 - piloto -H1 - N."""
    p = Project()
    p.add_comp("X_L", -100, 0); p.add_wire(-100, 20, -100, 40)
    s1 = p.add_comp(boton, -100, 80, label="-S1"); p.add_wire(-100, 120, -100, 220)
    h1 = p.add_comp("LAMP", -100, 260, label="-H1")
    p.add_comp("X_N", -100, 320, rot=2)
    return Document([p]), s1, h1


def _cfg(entradas=None, salidas=None):
    """Configuración con `entradas` y `salidas` dados como {hueco (desde 0): etiqueta}."""
    c = default_modbus()
    for clave, huecos in (("entradas", entradas or {}), ("salidas", salidas or {})):
        for i, et in huecos.items():
            c[clave][i] = et
    return c


def test_sim_forzar_pulsador_interruptor_y_nc():
    doc, s1, h1 = _circuito()
    sim = Simulator(doc)
    assert not sim.is_active(h1) and sim.forzar("-S1", True) and sim.is_active(h1)
    assert sim.forzar("-S1", False) and not sim.is_active(h1)
    assert not sim.forzar("-XX", True), "etiqueta sin mando"
    assert sim.valor_salida("-H1") is False and sim.valor_salida("-NADA") is False
    sim.forzar("-S1", True)
    assert sim.valor_salida("-H1") is True
    doc, s1, h1 = _circuito("SW_NO")                     # interruptor: se queda en la posición pedida
    sim = Simulator(doc)
    sim.forzar("-S1", True); sim.forzar("-S1", True)
    assert sim.is_active(h1), "dos veces seguidas lo mismo no lo cambia"
    sim.forzar("-S1", False)
    assert not sim.is_active(h1)
    doc, s1, h1 = _circuito("PB_NC")                     # pulsador normalmente cerrado: accionado abre
    sim = Simulator(doc)
    assert sim.is_active(h1)
    sim.forzar("-S1", True)
    assert not sim.is_active(h1)
    sim.forzar("-S1", False)
    assert sim.is_active(h1)


def test_enlace_elementos_huecos_y_avisos():
    doc, s1, h1 = _circuito()
    mapeables = elementos_mapeables(doc)
    assert mapeables == {"-S1": "entrada", "-H1": "salida"}
    cfg = _cfg({0: "-S1", 4: "-S1"}, {2: "-H1"})
    assert filas_de(cfg) == [dict(etiqueta="-S1", sentido="entrada", direccion=0),
                             dict(etiqueta="-S1", sentido="entrada", direccion=4),
                             dict(etiqueta="-H1", sentido="salida", direccion=2)], "hueco n = dirección n-1"
    assert repetidos(cfg) == {"-S1"} and repetidos(_cfg({0: "-S1"}, {0: "-H1"})) == set()
    assert estado_hueco(mapeables, "entrada", "") is None and estado_hueco(mapeables, "entrada", "-S1") is None
    assert "ningún elemento" in estado_hueco(mapeables, "entrada", "-XX")
    assert "mando" in estado_hueco(mapeables, "salida", "-S1") and "carga" in estado_hueco(mapeables, "entrada", "-H1")


def test_enlace_modbus_se_guarda_y_se_limpia():
    doc, s1, h1 = _circuito()
    assert doc.modbus == default_modbus()
    assert [len(doc.modbus[k]) for k in ("entradas", "salidas", "ana_entradas", "ana_salidas")] == [16, 16, 4, 4]
    doc.modbus["entradas"][1] = "-S1"
    doc.modbus["ana_salidas"][3] = "-V1"
    doc2 = Document()
    doc2.loads(doc.dumps())
    assert doc2.modbus == doc.modbus
    sucio = clean_modbus(dict(host="x", puerto=1, entradas=["-A"] + [5, None] + ["-B"] * 30,
                              salidas="basura", ana_entradas=["-C"]))
    assert set(sucio) == {"entradas", "salidas", "ana_entradas", "ana_salidas"}
    assert len(sucio["entradas"]) == 16 and sucio["entradas"][:4] == ["-A", "", "", "-B"], sucio["entradas"]
    assert sucio["salidas"] == [""] * 16 and sucio["ana_entradas"] == ["-C", "", "", ""]
    assert clean_modbus(None) == default_modbus()
    antiguo = Document()
    antiguo.loads('{"version": 6, "sheets": []}')       # un proyecto sin la clave
    assert antiguo.modbus == default_modbus()


def test_enlace_extremo_a_extremo():
    srv = ServidorModbus(puerto=0, host="127.0.0.1")
    srv.iniciar()
    doc, s1, h1 = _circuito()
    sim = Simulator(doc)
    enl = Enlace(_cfg({3: "-S1"}, {5: "-H1"}), sim, puerto=srv.puerto)
    try:
        assert _espera(lambda: enl.conectado), enl.estado
        enl.tick()
        assert not sim.is_active(h1) and not srv.get_bobina(5)
        srv.set_discreta(3, True)                            # la instalación pulsa S1
        assert _espera(lambda: (enl.tick(), sim.is_active(h1))[1]), "el piloto se enciende"
        assert enl.valores[("entrada", "-S1")] is True
        assert _espera(lambda: (enl.tick(), srv.get_bobina(5))[1]), "y la instalación lo ve en su bobina"
        srv.set_discreta(3, False)
        assert _espera(lambda: (enl.tick(), not sim.is_active(h1))[1])
        assert _espera(lambda: (enl.tick(), not srv.get_bobina(5))[1])
        srv.set_discreta(3, True)                            # pulsado y se cae la instalación
        assert _espera(lambda: (enl.tick(), sim.is_active(h1))[1])
        srv.detener()
        assert _espera(lambda: (enl.tick(), not sim.is_active(h1))[1]), "sin conexión se suelta el pulsador"
    finally:
        enl.cerrar()
        srv.detener()


def test_enlace_entrada_analogica_del_controlador_de_temperatura():
    from enlace import analogicos_mapeables, estado_hueco_analogico, filas_analogicas, hay_enlace
    p = Project()
    p.add_comp("X_L", -100, 0); p.add_wire(-100, 20, -100, 40)
    p.add_comp("X_N", -100, 400, rot=2)
    k1 = p.add_comp("E5CN", -40, 300, label="-K1")
    p.add_comp("LAMP", 400, 260, label="-H1")
    doc = Document([p])
    cfg = default_modbus()
    assert not hay_enlace(cfg) and analogicos_mapeables(doc) == {"-K1"}
    cfg["ana_entradas"][1] = "-K1"
    assert filas_analogicas(cfg) == [("-K1", 1)] and hay_enlace(cfg)
    assert estado_hueco_analogico({"-K1"}, "-K1") is None and estado_hueco_analogico({"-K1"}, "") is None
    assert "controlador" in estado_hueco_analogico({"-K1"}, "-H1")
    cfg["ana_entradas"][0] = "-K1"
    assert "-K1" in repetidos(cfg), "una etiqueta en dos huecos analógicos"
    cfg["ana_entradas"][0] = ""
    srv = ServidorModbus(puerto=0, host="127.0.0.1")
    srv.iniciar()
    sim = Simulator(doc)
    enl = Enlace(cfg, sim, puerto=srv.puerto)
    try:
        assert _espera(lambda: enl.conectado), enl.estado
        srv.set_analogica(1, 1000)                           # 100,0 °C
        assert _espera(lambda: (enl.tick(), sim.analogicas.get("-K1") == 100.0)[1]), sim.analogicas
        assert enl.valores[("analogica", "-K1")] == 100.0
        srv.set_analogica(1, -55)                            # -5,5 °C
        assert _espera(lambda: (enl.tick(), sim.analogicas.get("-K1") == -5.5)[1])
        srv.detener()
        assert _espera(lambda: (enl.tick(), "-K1" not in sim.analogicas)[1]), "sin conexión vuelve a su valor propio"
    finally:
        enl.cerrar()
        srv.detener()


def test_enlace_el_raton_sigue_funcionando():
    srv = ServidorModbus(puerto=0, host="127.0.0.1")
    srv.iniciar()
    doc, s1, h1 = _circuito()
    sim = Simulator(doc)
    enl = Enlace(_cfg({0: "-S1"}), sim, puerto=srv.puerto)
    try:
        assert _espera(lambda: enl.conectado)
        enl.tick()
        sim.press(s1["id"])                                  # pulsado con el ratón
        assert sim.is_active(h1)
        enl.tick()
        assert sim.is_active(h1), "el bit a 0 no suelta lo que pulsa el ratón"
        sim.release(s1["id"])
        assert not sim.is_active(h1)
    finally:
        enl.cerrar()
        srv.detener()


class _Planta:
    """Instalación mínima con su servidor Modbus: entrada 2 = S2 y 6 = B2 (final de carrera);
    salida 5 = KM1 (mueve el carro de 0 a 1 a 0,125 por segundo)."""

    def __init__(self):
        self.srv = ServidorModbus(puerto=0, host="127.0.0.1")
        self.srv.iniciar()
        self.s2, self.pos = False, 0.0
        self.paso(0.0)

    @property
    def b2(self):
        return self.pos >= 0.99

    def salidas(self):
        return [self.srv.get_bobina(i) for i in range(6)]

    def paso(self, dt):
        if self.srv.get_bobina(4):
            self.pos = min(1.0, self.pos + 0.125 * dt)
        self.srv.set_discreta(1, self.s2)
        self.srv.set_discreta(5, self.b2)


def test_enlace_con_una_instalacion_completa():
    """Instalación mínima: S2 (pulsador) -> B2 (final de carrera NC) -> bobina KM1: una instalación mínima va al otro extremo y se para sola."""
    p = Project()
    p.add_comp("X_L", -100, 0); p.add_wire(-100, 20, -100, 40)
    p.add_comp("PB_NO", -100, 80, label="-S2"); p.add_wire(-100, 120, -100, 160)
    p.add_comp("LS_NC", -100, 200, label="-B2"); p.add_wire(-100, 240, -100, 260)
    p.add_comp("COIL", -100, 300, label="-KM1")
    p.add_comp("LAMP", -40, 300, label="-H4")
    p.add_wire(-100, 340, -40, 340); p.add_wire(-100, 160, -40, 160); p.add_wire(-40, 160, -40, 260)
    p.add_comp("X_N", -100, 360, rot=2)
    # la lámpara cuelga de la misma red que la bobina: se enciende con la bobina
    doc = Document([p])
    sim = Simulator(doc)
    inst = _Planta()
    cfg = default_modbus()
    cfg["entradas"][1], cfg["entradas"][5] = "-S2", "-B2"      # Entrada 2 (S2) y Entrada 6 (B2)
    cfg["salidas"][4], cfg["salidas"][3] = "-KM1", "-H4"       # Salida 5 (KM1) y Salida 4 (H4)
    enl = Enlace(cfg, sim, puerto=inst.srv.puerto)
    try:
        assert _espera(lambda: enl.conectado), enl.estado

        def vuelta(n=1):
            for _ in range(n):
                enl.tick()
                inst.paso(0.1)
                time.sleep(0.015)
        def hasta(cond, n=100):
            for _ in range(n):
                if cond():
                    return True
                vuelta()
            return cond()
        vuelta(10)
        assert not sim.valor_salida("-KM1") and inst.pos == 0.0, "sin pulsar no hay nada"
        inst.s2 = True                       # arranque
        assert hasta(lambda: sim.valor_salida("-KM1") and inst.pos > 0.0), "la bobina se alimenta y sale"
        inst.s2 = False
        assert hasta(lambda: not sim.valor_salida("-KM1")), "sin enclavamiento, al soltar S2 se para"
        inst.s2 = True
        for _ in range(200):                                   # mantiene pulsado hasta que llega
            vuelta()
            if inst.b2:
                break
        assert inst.b2, inst.pos
        assert hasta(lambda: not sim.valor_salida("-KM1")), "el final de carrera B2 corta la bobina"
        assert hasta(lambda: not inst.salidas()[4]), "y la instalación recibe KM1 a cero"
        assert inst.pos == 1.0
    finally:
        enl.cerrar()
        inst.srv.detener()


def test_enlace_orden_natural_de_etiquetas():
    from enlace import clave_natural
    et = ["-S10", "-S2", "-b1", "-S1", "-KM10", "-KM2", "-B2"]
    assert sorted(et, key=clave_natural) == ["-b1", "-B2", "-KM2", "-KM10", "-S1", "-S2", "-S10"]


if __name__ == "__main__":
    import sys
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)
    print("Todas las pruebas pasan.")
