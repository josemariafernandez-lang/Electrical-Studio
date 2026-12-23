"""Pruebas del Modbus TCP propio (sin interfaz). Ejecutar: python tests/test_modbus.py"""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import socket
import struct
import time

import modbus
from modbus import ClienteModbus, ServidorModbus, desempaquetar, empaquetar, procesar


def _espera(cond, tiempo=3.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < tiempo:
        if cond():
            return True
        time.sleep(0.01)
    return False


def _servidor():
    s = ServidorModbus(puerto=0, host="127.0.0.1")
    s.iniciar()
    return s


def test_modbus_empaquetado():
    assert empaquetar([True, False, True]) == b"\x05"
    bits = [bool(i % 3 == 0) for i in range(19)]
    assert desempaquetar(empaquetar(bits), 19) == bits
    assert empaquetar([False] * 9) == b"\x00\x00" and empaquetar([]) == b""


def test_modbus_procesar_funciones():
    bob, dis = [False] * 32, [False] * 32
    dis[1] = dis[9] = True
    assert procesar(struct.pack(">BHH", 2, 0, 10), bob, dis) == bytes([2, 2, 0b10, 0b10])
    r = procesar(struct.pack(">BHH", 5, 3, 0xFF00), bob, dis)
    assert r == struct.pack(">BHH", 5, 3, 0xFF00) and bob[3]
    procesar(struct.pack(">BHH", 5, 3, 0x0000), bob, dis)
    assert not bob[3]
    r = procesar(struct.pack(">BHHB", 15, 4, 10, 2) + b"\x55\x01", bob, dis)
    assert r == struct.pack(">BHH", 15, 4, 10)
    assert bob[4:14] == [True, False, True, False, True, False, True, False, True, False]
    assert procesar(struct.pack(">BHH", 1, 4, 10), bob, dis) == bytes([1, 2, 0x55, 0x01])


def test_modbus_procesar_excepciones():
    bob, dis = [False] * 8, [False] * 8
    assert procesar(bytes([6, 0, 0, 0, 1]), bob, dis) == bytes([0x86, 1]), "función no admitida"
    assert procesar(struct.pack(">BHH", 2, 4, 8), bob, dis) == bytes([0x82, 2]), "fuera de la tabla"
    assert procesar(struct.pack(">BHH", 1, 0, 0), bob, dis) == bytes([0x81, 3]), "cantidad cero"
    assert procesar(struct.pack(">BHH", 5, 0, 0x1234), bob, dis) == bytes([0x85, 3]), "valor raro"
    assert procesar(struct.pack(">BHH", 5, 9, 0xFF00), bob, dis) == bytes([0x85, 2])
    assert procesar(struct.pack(">BHHB", 15, 0, 9, 1) + b"\x00", bob, dis) == bytes([0x8F, 3]), "bytes mal contados"
    assert procesar(b"\x01\x00", bob, dis) == bytes([0x81, 3]), "trama corta"


def test_modbus_servidor_tramas_reales():
    srv = _servidor()
    try:
        srv.set_discreta(2, True)
        with socket.create_connection(("127.0.0.1", srv.puerto), timeout=2) as s:
            s.sendall(struct.pack(">HHHB", 7, 0, 6, 1) + struct.pack(">BHH", 2, 0, 4))
            r = s.recv(64)
            assert r == struct.pack(">HHHB", 7, 0, 4, 1) + bytes([2, 1, 0b0100])
            s.sendall(struct.pack(">HHHB", 8, 0, 6, 1) + struct.pack(">BHH", 5, 1, 0xFF00))
            assert s.recv(64)[7:] == struct.pack(">BHH", 5, 1, 0xFF00)
        assert srv.get_bobina(1) and not srv.get_bobina(0)
    finally:
        srv.detener()


def test_modbus_registros_analogicos():
    from modbus import procesar
    regs = [0, 1000, 0xFFFF - 49]                               # 1000 y -50 en complemento a dos
    assert procesar(struct.pack(">BHH", 4, 1, 2), [], [], regs) == bytes([4, 4]) + struct.pack(">HH", 1000, 0xFFCE)
    assert procesar(struct.pack(">BHH", 3, 0, 1), [], [], regs) == bytes([3, 2, 0, 0]), "la función 3 lee lo mismo"
    assert procesar(struct.pack(">BHH", 4, 2, 2), [], [], regs) == bytes([0x84, 2]), "dirección fuera de la tabla"
    assert procesar(struct.pack(">BHH", 4, 0, 0), [], [], regs) == bytes([0x84, 3]), "cantidad ilegal"
    assert procesar(struct.pack(">BHH", 4, 0, 126), [], [], regs) == bytes([0x84, 3])
    srv = _servidor()
    cli = ClienteModbus("127.0.0.1", srv.puerto, periodo=0.01)
    try:
        srv.set_analogica(1, 1000)
        srv.set_analogica(2, -50)
        cli.alcance(0, 0, 3)
        cli.iniciar()
        assert _espera(lambda: cli.analogicas() == [0, 1000, -50]), cli.analogicas()
        srv.set_analogica(0, 255)
        assert _espera(lambda: cli.analogicas()[0] == 255)
    finally:
        cli.detener()
        srv.detener()
    assert cli.analogicas() == []


def test_modbus_cliente_lee_y_escribe():
    srv = _servidor()
    cli = ClienteModbus("127.0.0.1", srv.puerto, periodo=0.01)
    try:
        cli.alcance(10, 12)
        cli.iniciar()
        assert _espera(lambda: cli.conectado), cli.estado
        assert _espera(lambda: srv.n_clientes == 1)
        srv.set_discreta(0, True)
        srv.set_discreta(9, True)
        assert _espera(lambda: cli.entradas()[:1] == [True] and cli.entradas()[9:10] == [True])
        assert cli.entradas() == [True] + [False] * 8 + [True]
        cli.poner_salida(0, True)
        cli.poner_salida(11, True)
        assert _espera(lambda: srv.get_bobina(0) and srv.get_bobina(11))
        cli.poner_salida(0, False)
        assert _espera(lambda: not srv.get_bobina(0))
        srv.set_discreta(0, False)
        assert _espera(lambda: cli.entradas()[0] is False)
    finally:
        cli.detener()
        srv.detener()
    assert cli.estado == "desconectado"


def test_modbus_cliente_sigue_conectado_si_no_hay_registros_analogicos():
    """Una instalación antigua (p. ej. Electrical Simulator) contesta «función ilegal» a la lectura de registros: no se desconecta."""
    original = modbus.procesar
    modbus.procesar = lambda pdu, *a, **k: bytes([pdu[0] | 0x80, 1]) if pdu[0] in (3, 4) else original(pdu, *a, **k)
    srv = _servidor()
    cli = ClienteModbus("127.0.0.1", srv.puerto, periodo=0.01)
    try:
        cli.alcance(4, 4, 1)
        cli.iniciar()
        assert _espera(lambda: cli.conectado), cli.estado
        srv.set_discreta(1, True)
        assert _espera(lambda: cli.entradas()[1:2] == [True]), "las entradas siguen llegando"
        time.sleep(0.2)
        assert cli.conectado and cli.analogicas() == [] and cli.funcion_analogicas == 0
        cli.poner_salida(2, True)
        assert _espera(lambda: srv.get_bobina(2))
    finally:
        modbus.procesar = original
        cli.detener()
        srv.detener()


def test_modbus_registros_analogicos_por_la_funcion_03_si_la_04_falla():
    """Un servidor que solo da los registros por la función 03 (mantenimiento) también sirve."""
    original = modbus.procesar
    modbus.procesar = lambda pdu, *a, **k: bytes([pdu[0] | 0x80, 1]) if pdu[0] == 4 else original(pdu, *a, **k)
    srv = _servidor()
    cli = ClienteModbus("127.0.0.1", srv.puerto, periodo=0.01)
    try:
        srv.set_analogica(0, 1234)
        cli.alcance(2, 2, 1)
        cli.iniciar()
        assert _espera(lambda: cli.analogicas() == [1234]), cli.estado
        assert cli.funcion_analogicas == 3 and cli.conectado
    finally:
        modbus.procesar = original
        cli.detener()
        srv.detener()


def test_modbus_cliente_se_reconecta_y_pone_entradas_a_cero():
    srv = _servidor()
    puerto = srv.puerto
    cli = ClienteModbus("127.0.0.1", puerto, periodo=0.01)
    try:
        cli.alcance(4, 4)
        cli.iniciar()
        srv.set_discreta(1, True)
        assert _espera(lambda: cli.entradas()[1:2] == [True])
        srv.detener()                                   # la instalación se cierra
        assert _espera(lambda: not cli.conectado)
        assert cli.entradas() == [], "sin conexión no quedan entradas a 1"
        assert cli.estado.startswith("desconectado")
        srv2 = ServidorModbus(puerto=puerto, host="127.0.0.1")
        srv2.iniciar()                                  # vuelve a arrancar: el cliente se reconecta solo
        try:
            srv2.set_discreta(2, True)
            assert _espera(lambda: cli.conectado and cli.entradas()[2:3] == [True], tiempo=6.0)
        finally:
            srv2.detener()
    finally:
        cli.detener()
        srv.detener()


def test_modbus_cliente_sin_servidor_no_se_cuelga():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    puerto = s.getsockname()[1]
    s.close()                                           # puerto libre: nadie escucha
    cli = ClienteModbus("127.0.0.1", puerto)
    cli.alcance(2, 2)
    cli.iniciar()
    try:
        assert _espera(lambda: "no responde" in cli.estado)
        assert not cli.conectado and cli.entradas() == []
        assert _espera(lambda: not cli._hilo.is_alive()), "tras el primer intento fallido se rinde"
        srv = ServidorModbus(puerto=puerto, host="127.0.0.1")
        srv.iniciar()                                   # aparece después: ya no lo busca
        try:
            time.sleep(1.5)
            assert not cli.conectado and srv.n_clientes == 0
        finally:
            srv.detener()
    finally:
        t0 = time.monotonic()
        cli.detener()
        assert time.monotonic() - t0 < 2.5


def test_modbus_direccion_fuera_de_la_tabla():
    srv = ServidorModbus(puerto=0, host="127.0.0.1", tamano=8)
    srv.iniciar()
    cli = ClienteModbus("127.0.0.1", srv.puerto, periodo=0.01)
    try:
        cli.alcance(16, 0)                              # más de lo que tiene el servidor
        cli.iniciar()
        assert _espera(lambda: "excepción 2" in cli.estado), cli.estado
    finally:
        cli.detener()
        srv.detener()


if __name__ == "__main__":
    import sys
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for name, fn in list(globals().items()):
        if name.startswith("test_") and (not only or only in name):
            fn()
            print("OK ", name)
    print("Todas las pruebas pasan.")
