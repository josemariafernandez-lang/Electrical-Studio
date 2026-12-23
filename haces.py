"""Haces de tres cables para instalaciones trifásicas: solo geometría, sin interfaz.

Un haz se dibuja a partir del recorrido de su primer cable (L1). El segundo (L2) y el tercero
(L3) van paralelos, a 2 cuadrículas uno de otro y a su derecha (si el tramo es vertical) o
debajo (si es horizontal), girando con el recorrido. En las esquinas los cables quedan
ingleteados, de modo que no se cruzan. En el haz «escalonado» los cables empiezan alineados
y acaban desalineados: L1 llega hasta el final, L2 acaba 2 cuadrículas antes y L3 otras 2
antes."""
from consts import BROWN, GREY, INK

GAP = 40                                         # dos cuadrículas entre cables
PHASE_COLORS = (BROWN, INK, GREY)  # L1 marrón, L2 negro, L3 gris


def _sgn(v):
    return (v > 0) - (v < 0)


def direction(a, b):
    """Sentido (-1, 0 o 1 en cada eje) del tramo de a a b."""
    return (_sgn(b[0] - a[0]), _sgn(b[1] - a[1]))


def l_path(a, b, vertical_first):
    """Recorrido en L de a a b: primero vertical o primero horizontal."""
    if a[0] == b[0] or a[1] == b[1]:
        return [a, b]
    corner = (a[0], b[1]) if vertical_first else (b[0], a[1])
    return [a, corner, b]


def add_points(pts, new):
    """Añade puntos al recorrido fusionando tramos alineados y descartando retrocesos."""
    for p in new:
        if p == pts[-1]:
            continue
        if len(pts) >= 2:
            old = direction(pts[-2], pts[-1])
            nxt = direction(pts[-1], p)
            if nxt == old:
                pts[-1] = p
                continue
            if nxt == (-old[0], -old[1]):
                continue
        pts.append(p)
    return pts


def bundle(pts, staggered=False):
    """Recorridos de L1, L2 y L3 (listas de puntos; vacía si el cable no llega a existir)."""
    if len(pts) < 2:
        return [[], [], []]
    dirs = [direction(a, b) for a, b in zip(pts, pts[1:])]
    d0 = dirs[0]
    sigma = -d0[1] if d0[0] == 0 else d0[0]       # vertical: L2 a la derecha; horizontal: debajo
    nrm = [(-sigma * d[1], sigma * d[0]) for d in dirs]
    out = []
    for k in range(3):
        off = k * GAP
        corners = [(pts[i][0] + off * (nrm[i - 1][0] + nrm[i][0]),
                    pts[i][1] + off * (nrm[i - 1][1] + nrm[i][1])) for i in range(1, len(pts) - 1)]
        corners.append((pts[-1][0] + off * nrm[-1][0], pts[-1][1] + off * nrm[-1][1]))
        start = (pts[0][0] + off * nrm[0][0], pts[0][1] + off * nrm[0][1])
        poly = [start] + corners
        if staggered and k:                        # acaba `off` antes que L1, si el último tramo da de sí
            dl = dirs[-1]
            leg_start = poly[-2]
            cut = (poly[-1][0] - off * dl[0], poly[-1][1] - off * dl[1])
            ahead = (cut[0] - leg_start[0]) * dl[0] + (cut[1] - leg_start[1]) * dl[1]
            poly[-1] = cut if ahead > 0 else leg_start   # si no, el cable acaba en la esquina
        poly = [p for i, p in enumerate(poly) if i == 0 or p != poly[i - 1]]
        out.append(poly if len(poly) >= 2 else [])
    return out
