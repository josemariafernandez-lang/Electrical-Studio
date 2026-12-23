"""Textos de aviso del LOGO! (manual 4.4.25) en la pantalla: cuáles están activos y en qué orden se ven, y los valores de los bloques que se
pueden poner dentro del texto con `{nombre}`. Sin tkinter."""
import re

from catalogo import LD_FUNCIONES_ANALOGICAS
from devices.logo_bloques import TEMPORIZADORES


def avisos_activos(tim):
    """Textos de aviso activos de `tim` (el estado del programa), el primero el que se ve: mayor prioridad y, a igual prioridad, el más antiguo."""
    activos = [a for a in ((tim or {}).get("avisos") or {}).values() if a.get("on")]
    return sorted(activos, key=lambda a: (-a["pri"], a["act"]))


def con_valores(lineas, valores):
    """Líneas de un texto de aviso con cada `{nombre}` sustituido por el valor de ese bloque (`valores`: nombre -> texto). Si no hay valor para el
    nombre (no existe o no ha corrido), se deja `--`."""
    return [re.sub(r"\{([^{}]*)\}", lambda m: valores.get(m.group(1).strip(), "--"), linea) for linea in lineas]


def _redondea(v):
    v = round(float(v), 1)
    return f"{int(v)}" if v == int(v) else f"{v:g}"


def valor_de_bloque(tipo, st, comp=None):
    """Valor que un texto de aviso muestra de un bloque (`{nombre}`): la cuenta del contador, la salida AQ de los bloques analógicos o el tiempo
    contado (s) de los temporizadores (sin pasar del tiempo programado, `comp` es el bloque). Es None si el bloque no tiene estado (todavía no ha corrido)."""
    if not st:
        return None
    if tipo == "LD_CONTADOR":
        clave = "v"
    elif tipo == "LD_AMP":
        clave = "valor"
    elif tipo in LD_FUNCIONES_ANALOGICAS:
        clave = "aq" if st.get("aq") is not None else "ax"
    else:
        clave = "t"
    v = st.get(clave)
    if v is None:
        return None
    if clave == "t" and comp is not None:                      # el contador interno puede seguir corriendo: se muestra hasta el tiempo programado
        d, off = float(comp.get("delay", 5.0)), float(comp.get("delay_off", 5.0))
        if tipo == "LD_GENERADOR":
            total = off if st.get("raw") else d
        else:
            total = off if tipo in ("LD_TONOFF", "LD_FLANCO") and st.get("out") else d
        v = min(v, total)
    return f"{float(v):.1f}" if clave == "t" else _redondea(v)        # el tiempo siempre con un decimal (4.0)


def valores_para_avisos(sim):
    """Etiqueta -> valor (texto) de todos los bloques del programa simulado y de las entradas analógicas AI1..AI6, para los textos de aviso."""
    from catalogo import tipo_base
    from devices.logo_base import cpu
    cp = cpu(sim)
    tim = (sim.dev_state.get(cp["id"]) or {}).get("tim", {}) if cp is not None else {}
    valores = {}
    for hoja in sim.sheets:
        if not hoja.simulada_en():
            continue
        for comp in hoja.comps:
            tipo = tipo_base(comp["type"])
            if tipo in TEMPORIZADORES and tipo != "LD_TEXTO" and comp.get("label"):
                v = valor_de_bloque(tipo, tim.get(comp["id"]), comp)
                if v is not None:
                    valores[comp["label"]] = v
    from devices.logo_ciclo import _valores_ai
    for k, v in enumerate(_valores_ai(sim)):
        valores[f"AI{k + 1}"] = str(int(round(max(0.0, min(10.0, v)) * 100)))
    return valores

