"""Acondicionador de señal PT100 a 0-10 V (Weidmüller WTZ4 PT100/3 0-10V).

Bornas (en el orden de `catalogo.py`):
  +24V, 0V  alimentación (24 V CC), a la derecha
  0-10V     salida analógica: 0 V a la temperatura `rtd_t0` y 10 V a la `rtd_t10` (de fábrica 0 °C y 100 °C), proporcional entre
            las dos y saturada en 0 y 10 V; su común es la borna 0V
  1, 2, 2   sonda PT100 de tres hilos, a la izquierda: un extremo de la sonda a la borna 1 y el otro a las dos bornas 2, unidas
La temperatura llega por una entrada analógica Modbus (1000 = 100,0 °C) o, sin servidor, del valor manual `pvm` de la ventana
(25 °C de fábrica). Sin sonda PT100 cableada a las bornas de la izquierda, el aparato mide 0 °C. Sin alimentación no da tensión.
"""
from dispositivos import Dispositivo, registrar

TYPE = "RTD"
PV = 25.0                                      # temperatura de fábrica sin Modbus
T_MIN, T_MAX = -200.0, 850.0                   # margen de una PT100
T10, T0 = 100.0, 0.0                           # temperaturas de fábrica de 10 V y de 0 V


def alimentado(c, live):
    return bool(live is not None and live.last.energized.get(c["id"]))


def sonda_conectada(live, c):
    """¿Hay una PT100 bien cableada a tres hilos? El extremo de un solo hilo va a la borna 1 (arriba) y el otro, con dos hilos, a las
    dos bornas 2, que deben quedar unidas entre sí. Con las dos 2 sin unir, con la sonda en otras bornas o sin sonda, no se mide."""
    nets = getattr(live, "dev_nets", {}).get(c["id"])
    if not nets or len(nets) < 6:
        return False
    uno, dos_a, dos_b = nets[3], nets[4], nets[5]
    if dos_a != dos_b or uno == dos_a:
        return False
    return any(sc["type"] == "PT100" and set(sn) == {uno, dos_a} for sc, sn in getattr(live, "sensors", []))


def manual(c):
    """Temperatura fijada a mano en la ventana, en el margen de la sonda."""
    try:
        return max(T_MIN, min(T_MAX, float(c.get("pvm", PV))))
    except (TypeError, ValueError):
        return PV


def pv_of(live, c):
    """Temperatura que da la fuente: la entrada analógica Modbus de la etiqueta o, sin ella, la fijada a mano."""
    v = getattr(live, "analogicas", {}).get(c.get("label"))
    if v is None:
        return manual(c)
    try:
        return max(T_MIN, min(T_MAX, float(v)))
    except (TypeError, ValueError):
        return manual(c)


def temperatura(live, c):
    """Temperatura que mide el aparato: la de la fuente si hay sonda y 0 °C si no la hay."""
    return pv_of(live, c) if sonda_conectada(live, c) else 0.0


def _num(c, k, defecto):
    try:
        return float(c.get(k, defecto))
    except (TypeError, ValueError):
        return defecto


def tension(live, c):
    """Tensión de la salida (V): proporcional a la temperatura entre la de 0 V y la de 10 V, saturada entre 0 y 10 V."""
    t0, t10 = _num(c, "rtd_t0", T0), _num(c, "rtd_t10", T10)
    if t10 == t0:
        return 0.0
    return 10.0 * max(0.0, min(1.0, (temperatura(live, c) - t0) / (t10 - t0)))


@registrar(TYPE)
class Acondicionador(Dispositivo):
    ventana = "devices.rtd_win:RTDWindow"

    def salidas_analogicas(self, sim, c):
        return ((2, tension(sim, c)), (1, 0.0))      # la borna 0-10V y su común (0V)

    def texto(self, c, live=None):
        if live is None:
            return ""
        t = f"{temperatura(live, c):.1f} °C"
        return f"{t}\n{tension(live, c):.2f} V" if alimentado(c, live) else t
