"""LOGO! 8: constantes y utilidades comunes (tipos, número de entradas y salidas, CPU y módulo del proyecto)."""
from catalogo import TIPOS_CPU, TIPOS_EXP


TYPE = "LOGO8"
N_ENTRADAS, N_SALIDAS, N_MEMORIAS = 8, 4, 64       # las propias del LOGO! y los bits de memoria
N_EXP = 4                                           # entradas (I9..I12) y salidas (Q5..Q8) del módulo de ampliación
N_I, N_Q = N_ENTRADAS + N_EXP, N_SALIDAS + N_EXP    # las que ve el programa
TYPE_EXP = "LOGO_EXP"


def _rellena(lista, n):
    """`lista` como lista de n booleanos (recortada o completada con False)."""
    return (list(lista or []) + [False] * n)[:n]


def modulo(sim):
    """El módulo de ampliación del proyecto (el primero) o None."""
    return next((c for c, _ in sim.devices if c["type"] in TIPOS_EXP), None)


def cpu(sim):
    """La CPU (el primer LOGO!) del proyecto o None."""
    return next((c for c, _ in sim.devices if c["type"] in TIPOS_CPU), None)


def modulo_operativo(sim, mod):
    """El módulo de ampliación funciona si está alimentado y existe la CPU (y está alimentada)."""
    cp = cpu(sim)
    return bool(cp and sim.last.energized.get(mod["id"]) and sim.last.energized.get(cp["id"]))


def est(live, c):
    st = live.dev_state.get(c["id"])
    if st is None:
        st = live.dev_state[c["id"]] = dict(q=[False] * N_Q, i=[False] * N_ENTRADAS)
    return st


def _indice(etiqueta, prefijo, n):
    """Número (0..n-1) de una entrada o salida «I3» / «Q1», o None si no es de ese tipo o no existe."""
    if etiqueta[:1] == prefijo and etiqueta[1:].isdigit() and 1 <= int(etiqueta[1:]) <= n:
        return int(etiqueta[1:]) - 1
    return None
