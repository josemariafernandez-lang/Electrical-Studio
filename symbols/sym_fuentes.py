"""Símbolos de alimentaciones, bornas y conexiones entre hojas."""
from consts import BLUE, INK, WHITE
from .symcore import FONT, POT_TEXT, TEXT_PX, first_borne, kind_symbol, symbol


def _borne_number(p, x, rl, i):
    """Número pequeño de la borna i, a la derecha de su círculo (si hay varias)."""
    if not p.c.get("label") or p.info.get("borne_n", 1) < 2:
        return
    nrx, _, nanc = p.direction(1, 0)
    sx, sy = p.P(x + rl + 2, -4)
    p.cv.create_text(sx + nrx * p.scale, sy, text=str(first_borne(p.c) + i), anchor=nanc,
                     fill=p.base if not p.live else INK,
                     font=(FONT, max(6, int((TEXT_PX - 8) * p.scale)), "bold"))


@symbol("BP1", "BP2", "BP3", "BP4")
def _bornero_paso(p):
    """Bornero de paso: solo círculos, sin terminales."""
    for i, x in enumerate(p.info["circles"]):
        p.circle(x, 0, 7, fill=WHITE)
        _borne_number(p, x, 7, i)


@kind_symbol("source")
def _source(p):
    info = p.info
    if info.get("earth"):                                   # símbolo de tierra
        p.line((0, -20), (0, 4), color=p.tcols[0] if not p.ghost else p.base)
        p.line((-16, 4), (16, 4))
        p.line((-10, 10), (10, 10))
        p.line((-4, 16), (4, 16))
    elif info.get("phases"):                                # bornero: círculo con patilla
        rl = 7                                              # radio del círculo (unidades)
        font = (FONT, max(6, int(TEXT_PX * p.scale)))
        for i, ((tx, ty), ph) in enumerate(zip(info["terms"], info["phases"])):
            p.circle(tx, 0, rl, fill=WHITE)
            p.line((tx, rl), (tx, ty), color=p.tcols[i])
            rx, ry, anc = p.direction(0, -1)
            qx, qy = p.P(tx, 0)
            p.cv.create_text(qx + rx * (rl + 2) * p.scale, qy + ry * (rl + 2) * p.scale,
                             text=POT_TEXT.get(ph, ph), anchor=anc, font=font,
                             fill=p.base if not p.live else INK)
            _borne_number(p, tx, rl, i)
    else:                                                   # alimentación antigua (barra)
        col = p.tcols[0] if not p.ghost else p.base
        if p.live:
            col = p.pot_color(info["phase"])
        p.line((0, 0), (0, 20), color=col)
        p.line((-9, 0), (9, 0), color=col, width=p.lw * 2)


@symbol("CONN_OUT", "CONN_IN")
def _connection(p):
    """Conexión entre hojas: triángulo negro apuntando a la derecha (un espacio de alto y uno de ancho) con una línea de un espacio.
    La de salida tiene el terminal a la izquierda, unido a la base, y los textos a la derecha; la de entrada, el terminal a la derecha,
    unido a la punta, y los textos a la izquierda. Nombre con el formato habitual y, debajo, la hoja en azul."""
    out = p.t == "CONN_OUT"
    if out:
        p.line((-40, 0), (-20, 0), color=p.tcols[0])
        x0, tip = -20, 0
    else:
        p.line((20, 0), (40, 0), color=p.tcols[0])
        x0, tip = 0, 20
    p.poly([(x0, -10), (tip, 0), (x0, 10)], fill=p.base)
    name = p.c.get("label", "")
    hoja = p.c.get("hoja", "")
    gap = 8
    tx = tip + gap if out else x0 - gap
    anchor = p.direction(1 if out else -1, 0)[2]
    color = p.base if not p.live else INK       # mismo formato que las demás designaciones
    ox, oy = p.P(tx, 0)                                  # los textos se colocan en pantalla: siempre horizontales y sin pisar la flecha
    f1, f2 = max(6, int(TEXT_PX * p.scale)), max(6, int((TEXT_PX - 4) * p.scale))
    lh = p.scale * 20
    if anchor in ("w", "e"):                             # flecha horizontal: nombre arriba y hoja debajo
        y1, y2 = oy - 9 * p.scale, oy + 11 * p.scale
    elif anchor == "n":                                  # el texto queda debajo de la punta
        y1, y2 = oy, oy + lh
    else:                                                # el texto queda encima de la punta: el nombre pegado a ella y la hoja más arriba
        y1, y2 = oy, oy - lh
    if name:
        p.cv.create_text(ox, y1, text=name, anchor=anchor, fill=color, font=(FONT, f1))
    if hoja:
        p.cv.create_text(ox, y2, text=hoja, anchor=anchor, fill=BLUE, font=(FONT, f2))
