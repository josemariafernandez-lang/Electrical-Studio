"""Enlace de Electrical Studio con una instalación simulada por Modbus TCP.

La instalación (otro programa) es el servidor y Electrical Studio el cliente. Cada fila de la tabla
relaciona un elemento del esquema, por su etiqueta, con un bit:
  - «entrada»: la instalación da el bit al esquema (pulsador, final de carrera, interruptor...): el
    mando se acciona mientras el bit vale 1, igual que si se pulsara con el ratón (se puede seguir
    usando el ratón a la vez); es una entrada discreta del servidor;
  - «salida»: el esquema da el bit a la instalación (piloto, bobina, motor...): vale 1 mientras la carga
    esté activa; es una bobina del servidor.
El hueco n de las entradas (o de las salidas) es la dirección n-1 de su tabla; cada tabla cuenta por
separado.
Las entradas analógicas son registros de 16 bits con signo (funciones 04 o 03): el hueco n es el registro n-1 y se
relaciona con un controlador de temperatura (E5CN): el valor es la temperatura en décimas de grado (1000 = 100,0 °C),
que pasa a ser la temperatura medida (PV), o el peso en gramos (controlador de pesaje). Las salidas analógicas están reservadas, todavía sin función.
"""
import re

from model import MODBUS_SENTIDOS, TYPES
from modbus import PUERTO_DEFECTO, ClienteModbus
from dispositivos import REGISTRO as DISP
from sim import ACTUATORS

ENTRADA, SALIDA = MODBUS_SENTIDOS
ENTRADAS_ANALOGICAS = frozenset({"E5CN", "CH702", "WCTRL", "RTD"})   # tipos que reciben su medida por una entrada analógica (°C ×10 o gramos)
DECIMAS = 10.0                               # el registro vale décimas de grado
HOST, UNIDAD = "127.0.0.1", 1             # la instalación se busca siempre en este ordenador, puerto 5020


def clave_natural(etiqueta):
    """Orden alfabético que entiende los números: -S2 va antes que -S10 y las mayúsculas no cuentan."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", etiqueta)]


def elementos_mapeables(doc):
    """{etiqueta: sentido que le corresponde} de los elementos del proyecto que se pueden relacionar:
    los mandos (pulsadores, finales de carrera, interruptores...) son entradas y las cargas (pilotos,
    bobinas, motores, electroválvulas...) son salidas."""
    out = {}
    for sh in doc.sheets:
        for c in sh.comps:
            if not c.get("label"):
                continue
            if c["type"] in ACTUATORS:
                out.setdefault(c["label"], ENTRADA)
            elif TYPES[c["type"]]["kind"] in ("load", "motor"):
                out.setdefault(c["label"], SALIDA)
    return out


def filas_de(cfg):
    """Filas (etiqueta, sentido, dirección) de los huecos rellenos de entradas y salidas binarias."""
    out = []
    for sentido, clave in ((ENTRADA, "entradas"), (SALIDA, "salidas")):
        for i, et in enumerate(cfg[clave]):
            if et:
                out.append(dict(etiqueta=et, sentido=sentido, direccion=i))
    return out


def analogicos_mapeables(doc):
    """Etiquetas de los elementos que pueden recibir una entrada analógica (controladores de temperatura y de pesaje)."""
    return {c["label"] for sh in doc.sheets for c in sh.comps if c.get("label") and c["type"] in ENTRADAS_ANALOGICAS}


def filas_analogicas(cfg):
    """Filas (etiqueta, dirección del registro) de los huecos rellenos de entradas analógicas."""
    return [(et, i) for i, et in enumerate(cfg["ana_entradas"]) if et]


def hay_enlace(cfg):
    """¿Hay algo relacionado con la instalación (bits o entradas analógicas)?"""
    return bool(filas_de(cfg) or filas_analogicas(cfg))


def estado_hueco_analogico(etiquetas, texto):
    """None si el hueco analógico está bien (o vacío); si no, qué le pasa."""
    if texto and texto not in etiquetas:
        return "no hay ningún controlador con esa etiqueta"
    return None


def estado_hueco(mapeables, sentido, texto):
    """None si el hueco está bien (o vacío); si no, qué le pasa."""
    if not texto:
        return None
    s = mapeables.get(texto)
    if s is None:
        return "no hay ningún elemento con esa etiqueta"
    if s != sentido:
        return "es un mando: va en las entradas" if s == ENTRADA else "es una carga: va en las salidas"
    return None


def repetidos(cfg):
    """Etiquetas que están en más de un hueco del mismo bloque."""
    out = set()
    for clave in ("entradas", "salidas", "ana_entradas"):
        vistas = set()
        for et in cfg[clave]:
            if et and et in vistas:
                out.add(et)
            vistas.add(et)
    return out


class Enlace:
    """Conexión en curso mientras dura una simulación (`puerto` solo se cambia en las pruebas)."""

    def __init__(self, cfg, sim, puerto=None):
        self.sim = sim
        self.filas = filas_de(cfg)
        self.prev = {}                                   # etiqueta de entrada -> último valor aplicado
        self.valores = {}                                # (sentido, etiqueta) -> valor actual (para la ventana)
        n_in = max([f["direccion"] + 1 for f in self.filas if f["sentido"] == ENTRADA] + [0])
        n_out = max([f["direccion"] + 1 for f in self.filas if f["sentido"] == SALIDA] + [0])
        self.cliente = ClienteModbus(HOST, PUERTO_DEFECTO if puerto is None else puerto, UNIDAD)
        self.analogicas = filas_analogicas(cfg)
        self.cliente.alcance(n_in, n_out, max([a + 1 for _, a in self.analogicas] + [0]))
        self.cliente.iniciar()

    @property
    def estado(self):
        return self.cliente.estado

    @property
    def conectado(self):
        return self.cliente.conectado

    @property
    def texto_analogicas(self):
        """Qué pasa con los registros analógicos (vacío si el esquema no usa ninguno o aún no se sabe)."""
        if not self.analogicas or not self.conectado:
            return ""
        fn = self.cliente.funcion_analogicas
        if fn:
            return f"registros analógicos por la función {fn:02d}"
        return "el servidor no ofrece registros analógicos" if fn == 0 else ""

    def tick(self):
        """Pasa al esquema las entradas recibidas y a la instalación las salidas actuales."""
        self._tick_analogicas()
        ent = self.cliente.entradas()
        for f in self.filas:
            et, a = f["etiqueta"], f["direccion"]
            if f["sentido"] == ENTRADA:
                v = a < len(ent) and ent[a]
                self.valores[(ENTRADA, et)] = v
                if v != self.prev.get(et, False):
                    self.prev[et] = v
                    self.sim.forzar(et, v)
            else:
                v = self.sim.valor_salida(et)
                self.valores[(SALIDA, et)] = v
                self.cliente.poner_salida(a, v)

    def _divisor(self, etiqueta):
        """Cuánto se divide el registro: décimas de grado (E5CN) o 1 (gramos, controlador de pesaje)."""
        for d in self.sim.dev_labels.get(etiqueta, ()):
            return getattr(DISP[d["type"]], "divisor_analogica", DECIMAS)
        return DECIMAS

    def _tick_analogicas(self):
        regs = self.cliente.analogicas()
        for et, a in self.analogicas:
            v = regs[a] / self._divisor(et) if a < len(regs) else None      # sin conexión, el elemento vuelve a su valor propio
            self.valores[("analogica", et)] = v
            self.sim.set_analogica(et, v)

    def cerrar(self):
        self.cliente.detener()
