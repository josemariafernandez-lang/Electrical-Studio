"""Arreglos de proyectos guardados con versiones anteriores del formato (`FORMAT_VERSION` en model.py): cuando un símbolo cambia de forma, sus
cables se llevan a los nuevos terminales para que sigan conectados. Cada arreglo devuelve un aviso (o None si no hizo nada)."""

# Terminales que tenían antes los tipos que han cambiado: tipo -> (versión del formato desde la que ya valen los actuales, terminales antiguos)
TERMINALES_ANTIGUOS = {
    "COIL_UV": (7, [(0, -60), (0, 60)]),         # las bobinas de disparo eran más grandes: ahora miden como una bobina normal
    "COIL_SHUNT": (7, [(0, -60), (0, 60)]),
}


# Cilindros que ya no tienen terminales (llevan dentro su válvula y sus detectores): los cables que acababan en las antiguas tomas de aire se quitan
CILINDROS_SIN_TOMAS = {"CYL_SE": (8, [(-20, -40)]), "CYL_DE": (9, [(-20, -40), (20, -40)])}


def _quita_cables_de_tomas(version, comps, wires):
    from model import xform
    puntos = set()
    for c in comps:
        desde, tomas = CILINDROS_SIN_TOMAS.get(c.get("type"), (0, None))
        if tomas is None or version >= desde:
            continue
        for tx, ty in tomas:
            rx, ry = xform(tx, ty, c.get("rot", 0), c.get("flip", 0))
            puntos.add((c["x"] + rx, c["y"] + ry))
    if not puntos:
        return []
    quedan = [w for w in wires if (w["x1"], w["y1"]) not in puntos and (w["x2"], w["y2"]) not in puntos]
    quitados = len(wires) - len(quedan)
    wires[:] = quedan
    return [f"Los cilindros de simple y doble efecto ahora llevan dentro su válvula y sus detectores y no tienen tomas de aire: se han quitado {quitados} cable(s) neumático(s)."] if quitados else []


def migra(version, comps, wires):
    """Aplica a los componentes y cables de una hoja guardada con `version` los arreglos que le faltan. Devuelve la lista de avisos."""
    from model import TYPES, xform
    avisos = _quita_cables_de_tomas(version, comps, wires)
    movidos = 0
    for c in comps:
        desde, antiguos = TERMINALES_ANTIGUOS.get(c.get("type"), (0, None))
        if antiguos is None or version >= desde:
            continue
        rot, flip = c.get("rot", 0), c.get("flip", 0)
        cambio = {}
        for (ox, oy), (nx, ny) in zip(antiguos, TYPES[c["type"]]["terms"]):
            a, b = xform(ox, oy, rot, flip), xform(nx, ny, rot, flip)
            cambio[(c["x"] + a[0], c["y"] + a[1])] = (c["x"] + b[0], c["y"] + b[1])
        for w in wires:
            for i in ("1", "2"):
                nuevo = cambio.get((w["x" + i], w["y" + i]))
                if nuevo:
                    w["x" + i], w["y" + i] = nuevo
                    movidos += 1
    if movidos:
        avisos.append(f"Las bobinas de mínima tensión y de apertura han cambiado de tamaño: se han movido {movidos} extremos de cable a sus nuevos terminales.")
    return avisos
