"""Modbus TCP mínimo, solo con sockets de Python (sin dependencias).

Solo maneja bits, que es lo que necesita la conexión de Electrical Studio con una instalación simulada:
  - bobinas (coils): lectura (función 01) y escritura (05 y 15); las escribe el cliente;
  - entradas discretas: lectura (función 02); las pone el servidor;
  - registros analógicos de entrada (16 bits con signo): lectura (funciones 03 y 04); los pone el servidor.
El servidor es el simulador de la instalación (siempre activo) y Electrical Studio es el cliente que se
conecta al entrar en simulación. Convención (la del autómata): lo que la instalación *da* al esquema
(pulsadores, finales de carrera) son entradas discretas, y lo que el esquema *da* a la instalación
(pilotos, contactores) son bobinas.

Clases:
  ServidorModbus  escucha en un puerto, atiende a varios clientes (un hilo por cliente) y guarda las dos
                  tablas de bits; la instalación las usa con `set_discreta` y `get_bobina`;
  ClienteModbus   hilo que se conecta (y se reconecta solo), lee las entradas y escribe las bobinas cada
                  `periodo` segundos; el resto del programa usa `entradas()`, `poner_salida()` y `estado`.
"""
import socket
import struct
import threading
import time

LEER_BOBINAS, LEER_DISCRETAS, ESCRIBIR_BOBINA, ESCRIBIR_BOBINAS = 1, 2, 5, 15
LEER_MANTENIMIENTO, LEER_REGISTROS = 3, 4          # los dos leen la misma tabla de registros analógicos
FUNCION_ILEGAL, DIRECCION_ILEGAL, VALOR_ILEGAL = 1, 2, 3
PUERTO_DEFECTO = 5020                    # el 502 estándar necesita permisos de administrador
TAMANO_TABLA = 256                       # bits de cada tabla del servidor
MAX_BITS = 1968                          # límite del estándar para una escritura múltiple


class ErrorModbus(Exception):
    """Respuesta de excepción o trama incorrecta."""


def empaquetar(bits):
    """Lista de bool -> bytes (el primer bit es el menos significativo del primer byte)."""
    out = bytearray((len(bits) + 7) // 8)
    for i, b in enumerate(bits):
        if b:
            out[i // 8] |= 1 << (i % 8)
    return bytes(out)


def desempaquetar(datos, n):
    """bytes -> lista de `n` bool."""
    return [bool(datos[i // 8] >> (i % 8) & 1) for i in range(n)]


def procesar(pdu, bobinas, discretas, registros=()):
    """Respuesta (PDU) del servidor a la petición `pdu`. Cambia `bobinas` si hay escritura."""
    if not pdu:
        raise ErrorModbus("petición vacía")
    fn = pdu[0]
    try:
        if fn in (LEER_MANTENIMIENTO, LEER_REGISTROS):
            if len(pdu) != 5:
                return bytes([fn | 0x80, VALOR_ILEGAL])
            dir_, n = struct.unpack(">HH", pdu[1:5])
            if not 1 <= n <= 125:
                return bytes([fn | 0x80, VALOR_ILEGAL])
            if dir_ + n > len(registros):
                return bytes([fn | 0x80, DIRECCION_ILEGAL])
            return bytes([fn, 2 * n]) + b"".join(struct.pack(">H", v & 0xFFFF) for v in registros[dir_:dir_ + n])
        if fn in (LEER_BOBINAS, LEER_DISCRETAS):
            if len(pdu) != 5:
                return bytes([fn | 0x80, VALOR_ILEGAL])
            dir_, n = struct.unpack(">HH", pdu[1:5])
            tabla = bobinas if fn == LEER_BOBINAS else discretas
            if not 1 <= n <= 2000:
                return bytes([fn | 0x80, VALOR_ILEGAL])
            if dir_ + n > len(tabla):
                return bytes([fn | 0x80, DIRECCION_ILEGAL])
            datos = empaquetar(tabla[dir_:dir_ + n])
            return bytes([fn, len(datos)]) + datos
        if fn == ESCRIBIR_BOBINA:
            if len(pdu) != 5:
                return bytes([fn | 0x80, VALOR_ILEGAL])
            dir_, valor = struct.unpack(">HH", pdu[1:5])
            if valor not in (0x0000, 0xFF00):
                return bytes([fn | 0x80, VALOR_ILEGAL])
            if dir_ >= len(bobinas):
                return bytes([fn | 0x80, DIRECCION_ILEGAL])
            bobinas[dir_] = valor == 0xFF00
            return pdu
        if fn == ESCRIBIR_BOBINAS:
            if len(pdu) < 6:
                return bytes([fn | 0x80, VALOR_ILEGAL])
            dir_, n, nbytes = struct.unpack(">HHB", pdu[1:6])
            if not 1 <= n <= MAX_BITS or nbytes != (n + 7) // 8 or len(pdu) != 6 + nbytes:
                return bytes([fn | 0x80, VALOR_ILEGAL])
            if dir_ + n > len(bobinas):
                return bytes([fn | 0x80, DIRECCION_ILEGAL])
            bobinas[dir_:dir_ + n] = desempaquetar(pdu[6:], n)
            return pdu[:5]
    except struct.error:
        return bytes([fn | 0x80, VALOR_ILEGAL])
    return bytes([fn | 0x80, FUNCION_ILEGAL])


def _recibir(sock, n):
    """Lee exactamente `n` bytes (None si el otro extremo cierra)."""
    buf = b""
    while len(buf) < n:
        parte = sock.recv(n - len(buf))
        if not parte:
            return None
        buf += parte
    return buf


def _leer_trama(sock):
    """Una trama Modbus TCP: (identificador de transacción, unidad, PDU), o None si se cierra."""
    cab = _recibir(sock, 7)
    if cab is None:
        return None
    trans, proto, longitud, unidad = struct.unpack(">HHHB", cab)
    if proto != 0 or not 2 <= longitud <= 260:
        raise ErrorModbus("trama incorrecta")
    pdu = _recibir(sock, longitud - 1)
    return None if pdu is None else (trans, unidad, pdu)


def _trama(trans, unidad, pdu):
    return struct.pack(">HHHB", trans, 0, len(pdu) + 1, unidad) + pdu


# ------------------------------------------------------------------ servidor
class ServidorModbus:
    """Servidor Modbus TCP con una tabla de bobinas y otra de entradas discretas."""

    def __init__(self, puerto=PUERTO_DEFECTO, host="0.0.0.0", tamano=TAMANO_TABLA):
        self.host, self.puerto = host, puerto
        self._bobinas = [False] * tamano
        self._discretas = [False] * tamano
        self._registros = [0] * tamano
        self._lock = threading.Lock()
        self._sock = None
        self._clientes = []
        self._parar = threading.Event()
        self._hilo = None

    # --- lo que usa la instalación
    def set_discreta(self, dir_, valor):
        with self._lock:
            self._discretas[dir_] = bool(valor)

    def set_analogica(self, dir_, valor):
        """Registro analógico de entrada (entero de 16 bits; los negativos van en complemento a dos)."""
        with self._lock:
            self._registros[dir_] = int(valor) & 0xFFFF

    def get_bobina(self, dir_):
        with self._lock:
            return self._bobinas[dir_]

    @property
    def n_clientes(self):
        with self._lock:
            return len(self._clientes)

    # --- ciclo de vida
    def iniciar(self):
        """Empieza a escuchar. Lanza OSError si el puerto está ocupado."""
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((self.host, self.puerto))
        s.listen(5)
        s.settimeout(0.2)
        self.puerto = s.getsockname()[1]            # por si se pidió el puerto 0
        self._sock = s
        self._parar.clear()
        self._hilo = threading.Thread(target=self._aceptar, daemon=True)
        self._hilo.start()

    def detener(self):
        self._parar.set()
        if self._hilo:                                # espera a que deje de aceptar: libera el puerto
            self._hilo.join(timeout=1.0)
            self._hilo = None
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        with self._lock:
            clientes, self._clientes = self._clientes, []
        for c in clientes:
            try:
                c.close()
            except OSError:
                pass

    def _aceptar(self):
        while not self._parar.is_set():
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except (OSError, AttributeError):
                return
            conn.settimeout(None)
            with self._lock:
                self._clientes.append(conn)
            threading.Thread(target=self._atender, args=(conn,), daemon=True).start()

    def _atender(self, conn):
        try:
            while not self._parar.is_set():
                trama = _leer_trama(conn)
                if trama is None:
                    break
                trans, unidad, pdu = trama
                with self._lock:
                    resp = procesar(pdu, self._bobinas, self._discretas, self._registros)
                conn.sendall(_trama(trans, unidad, resp))
        except (OSError, ErrorModbus):
            pass
        finally:
            with self._lock:
                if conn in self._clientes:
                    self._clientes.remove(conn)
            try:
                conn.close()
            except OSError:
                pass


# ------------------------------------------------------------------- cliente
class ClienteModbus:
    """Hilo cliente: lee las entradas discretas y escribe las bobinas cada `periodo` segundos.

    Si no encuentra el servidor en el primer intento, se rinde (no sigue buscándolo); si ya estaba
    conectado y se corta, sí se reconecta solo."""

    def __init__(self, host="127.0.0.1", puerto=PUERTO_DEFECTO, unidad=1, periodo=0.05):
        self.host, self.puerto, self.unidad, self.periodo = host, puerto, unidad, periodo
        self._lock = threading.Lock()
        self._entradas = []
        self._analogicas = []
        self._salidas = {}
        self._n_in = self._n_out = self._n_ana = 0
        self._fn_ana = None                           # None: sin probar; 0: el servidor no tiene registros analógicos; 3 o 4: función que sirve
        self._estado = "desconectado"
        self._conectado = False
        self._trans = 0
        self._parar = threading.Event()
        self._hilo = None

    # --- lo que usa Electrical Studio
    def alcance(self, n_entradas, n_salidas, n_analogicas=0):
        """Cuántos bits (desde la dirección 0) se leen y se escriben en cada ciclo, y cuántos registros analógicos
        de entrada se leen."""
        with self._lock:
            self._n_in, self._n_out, self._n_ana = n_entradas, n_salidas, n_analogicas

    def analogicas(self):
        """Copia de los últimos registros analógicos leídos, como enteros con signo (vacía si no hay conexión)."""
        with self._lock:
            return list(self._analogicas)

    def poner_salida(self, dir_, valor):
        with self._lock:
            self._salidas[dir_] = bool(valor)

    def entradas(self):
        """Copia de las últimas entradas leídas (vacía si no hay conexión)."""
        with self._lock:
            return list(self._entradas)

    @property
    def estado(self):
        return self._estado

    @property
    def funcion_analogicas(self):
        """Función Modbus con la que se leen los registros analógicos (4 o 3), 0 si el servidor no los ofrece, None si aún no se sabe."""
        return self._fn_ana

    @property
    def conectado(self):
        return self._conectado

    def iniciar(self):
        self._parar.clear()
        self._hilo = threading.Thread(target=self._ejecutar, daemon=True)
        self._hilo.start()

    def detener(self):
        self._parar.set()
        if self._hilo:
            self._hilo.join(timeout=2.0)
            self._hilo = None

    # --- interior
    def _peticion(self, sock, pdu):
        self._trans = (self._trans + 1) & 0xFFFF
        sock.sendall(_trama(self._trans, self.unidad, pdu))
        trama = _leer_trama(sock)
        if trama is None:
            raise ErrorModbus("conexión cerrada")
        trans, _, resp = trama
        if trans != self._trans:
            raise ErrorModbus("respuesta fuera de turno")
        if resp[0] & 0x80:
            raise ErrorModbus(f"excepción {resp[1] if len(resp) > 1 else '?'}")
        return resp

    def _ciclo(self, sock):
        with self._lock:
            n_in, n_out, n_ana = self._n_in, self._n_out, self._n_ana
            salidas = [self._salidas.get(a, False) for a in range(n_out)]
        if n_in:
            resp = self._peticion(sock, struct.pack(">BHH", LEER_DISCRETAS, 0, n_in))
            if len(resp) < 2 or len(resp) != 2 + resp[1]:
                raise ErrorModbus("respuesta incorrecta")
            bits = desempaquetar(resp[2:], n_in)
            with self._lock:
                self._entradas = bits
        if n_ana and self._fn_ana != 0:
            resp = None
            for fn in ((self._fn_ana,) if self._fn_ana else (LEER_REGISTROS, LEER_MANTENIMIENTO)):
                try:
                    resp = self._peticion(sock, struct.pack(">BHH", fn, 0, n_ana))
                    self._fn_ana = fn                         # función con la que el servidor da los registros (04 o 03)
                    break
                except ErrorModbus as e:
                    if not str(e).startswith("excepción"):
                        raise
            if resp is None:                                  # sin registros analógicos (p. ej. Electrical Simulator): se sigue sin ellos
                self._fn_ana = 0
                with self._lock:
                    self._analogicas = []
            else:
                if len(resp) < 2 or len(resp) != 2 + resp[1] or resp[1] != 2 * n_ana:
                    raise ErrorModbus("respuesta incorrecta")
                regs = list(struct.unpack(">%dh" % n_ana, resp[2:]))
                with self._lock:
                    self._analogicas = regs
        if n_out:
            datos = empaquetar(salidas)
            self._peticion(sock, struct.pack(">BHHB", ESCRIBIR_BOBINAS, 0, n_out, len(datos)) + datos)

    def _ejecutar(self):
        conecto = False                               # ¿se llegó a conectar alguna vez?
        while not self._parar.is_set():
            try:
                with socket.create_connection((self.host, self.puerto), timeout=1.0) as sock:
                    sock.settimeout(1.0)
                    self._estado, self._conectado = "conectado", True
                    self._fn_ana = None
                    conecto = True
                    while not self._parar.is_set():
                        t0 = time.monotonic()
                        self._ciclo(sock)
                        self._parar.wait(max(0.0, self.periodo - (time.monotonic() - t0)))
            except (OSError, ErrorModbus) as e:
                self._estado = f"desconectado ({e})" if not isinstance(e, ConnectionRefusedError) \
                    else "desconectado (la instalación no responde)"
            finally:
                self._conectado = False
                with self._lock:
                    self._entradas = []               # sin conexión, todas las entradas a cero
                    self._analogicas = []
            if not conecto:
                return                                # no estaba: no se vuelve a buscar (conserva el motivo)
            self._parar.wait(1.0)                     # reintento
        self._estado = "desconectado"
