"""Símbolos de dispositivos reales (de un fabricante concreto)."""
from devices import ct_mfs, re7ml, grt8, grt8x1, grt8k1, erx20, mcb10, vg531t, e5cn, ch702, h7cc, pesaje, rtd
from dispositivos import REGISTRO as DISP
from model import term_names
from consts import RED, WHITE
from .symcore import SPIN, symbol

LED_ROWS = (("U/T", -22), ("R1", 2), ("R2", 26))          # indicadores del CT-MFS (nombre, y)


@symbol(ct_mfs.TYPE)
def _ct_mfs21s(p):
    """Temporizador ABB CT-MFS.21S: caja con A1 X1 Y1 Z1 arriba, A2 Z2 abajo y tres indicadores
    que se encienden al simular. Sus contactos son los de la biblioteca (misma etiqueta)."""
    terms = p.info["terms"]
    for i, (tx, ty) in enumerate(terms):                    # patillas hasta la caja
        p.line((tx, ty), (tx, -60 if ty < 0 else 60), color=p.tcols[i])
    p.poly([(-120, -60), (120, -60), (120, 60), (-120, 60)])
    c = p.c
    if not c["label"]:                                      # miniatura de la paleta: sin textos
        return

    for (tx, ty), nm in zip(terms, term_names(c)):
        p.text(tx, -46 if ty < 0 else 46, nm, 14)
    p.text(-45, -8, "TIMER ABB", 14)
    p.text(-45, 12, "CT-MFS.21S", 14)
    inds = DISP[ct_mfs.TYPE].indicadores(p.live, c) if p.live else []
    blink_on = (int(SPIN["t"] * 4) % 2 == 0)
    for i, (name, y) in enumerate(LED_ROWS):                # apagados salvo que la simulación los encienda
        _, on, blink = inds[i] if i < len(inds) else (name, False, False)
        lit = on and (not blink or blink_on)
        p.text(34, y, name, 14)
        p.poly([(58, y - 8), (74, y - 8), (74, y + 8), (58, y + 8)], fill=RED if lit else WHITE)


LED_ROWS_RE7 = (("U/T", -8), ("R1", 18))                  # indicadores del RE7ML11BU (nombre, y)


@symbol(re7ml.TYPE)
def _re7ml11bu(p):
    """Temporizador Schneider RE7ML11BU: caja con A1 B1 B2 X1 Y1 Z1 arriba, A2 Z2 abajo y dos indicadores
    (U/T y R1) que se encienden al simular. Su contacto es el de la biblioteca (misma etiqueta)."""
    terms = p.info["terms"]
    for i, (tx, ty) in enumerate(terms):                    # patillas hasta la caja
        p.line((tx, ty), (tx, -60 if ty < 0 else 60), color=p.tcols[i])
    p.poly([(-120, -60), (200, -60), (200, 60), (-120, 60)])
    c = p.c
    if not c["label"]:                                      # miniatura de la paleta: sin textos
        return

    for (tx, ty), nm in zip(terms, term_names(c)):
        p.text(tx, -46 if ty < 0 else 46, nm, 14)
    p.text(-30, -14, "SCHNEIDER", 14)
    p.text(-30, 6, "RE7ML11BU", 14)
    inds = DISP[re7ml.TYPE].indicadores(p.live, c) if p.live else []
    blink_on = (int(SPIN["t"] * 4) % 2 == 0)
    for i, (name, y) in enumerate(LED_ROWS_RE7):            # apagados salvo que la simulación los encienda
        _, on, blink = inds[i] if i < len(inds) else (name, False, False)
        lit = on and (not blink or blink_on)
        p.text(114, y, name, 14)
        p.poly([(138, y - 8), (154, y - 8), (154, y + 8), (138, y + 8)], fill=RED if lit else WHITE)


LED_ROWS_GRT8 = (("Un", -8), ("R", 18))                    # indicadores del GRT8-M1 (nombre, y)


def _grt8m1(p, tipo=grt8.TYPE, nombre="GRT8-M1", marca="GEYA"):
    """Temporizador GEYA GRT8-M1: caja con A1 y S arriba, A2 abajo y dos indicadores (Un y R) que se encienden
    al simular. Su contacto es el de la biblioteca (misma etiqueta)."""
    terms = p.info["terms"]
    for i, (tx, ty) in enumerate(terms):                    # patillas hasta la caja
        p.line((tx, ty), (tx, -60 if ty < 0 else 60), color=p.tcols[i])
    p.poly([(-80, -60), (100, -60), (100, 60), (-80, 60)])
    c = p.c
    if not c["label"]:                                      # miniatura de la paleta: sin textos
        return

    for (tx, ty), nm in zip(terms, term_names(c)):
        p.text(tx, -46 if ty < 0 else 46, nm, 14)
    p.text(-28, -14, marca, 14)
    p.text(-28, 6, nombre, 14)
    inds = DISP[tipo].indicadores(p.live, c) if p.live else []
    for i, (name, y) in enumerate(LED_ROWS_GRT8):           # apagados salvo que la simulación los encienda
        _, on, blink = inds[i] if i < len(inds) else (name, False, False)
        lit = on and (not blink or int(SPIN["t"] * 4) % 2 == 0)       # Un parpadea mientras temporiza
        p.text(54, y, name, 14)
        p.poly([(76, y - 8), (92, y - 8), (92, y + 8), (76, y + 8)], fill=RED if lit else WHITE)


@symbol(grt8.TYPE)
def _sym_grt8m1(p):
    _grt8m1(p)


@symbol(grt8x1.TYPE)
def _sym_grt8x1(p):
    """Temporizador GEYA GRT8-X1: el mismo símbolo que el GRT8-M1."""
    _grt8m1(p, grt8x1.TYPE, "GRT8-X1")


@symbol(grt8k1.TYPE)
def _sym_grt8k1(p):
    """Temporizador GEYA GRT8-K1: el mismo símbolo que el GRT8-M1."""
    _grt8m1(p, grt8k1.TYPE, "GRT8-K1")


@symbol(erx20.TYPE)
def _sym_erx20(p):
    """Temporizador SAMWHA ERX-20: el mismo símbolo que el GRT8-M1, con T en lugar de S."""
    _grt8m1(p, erx20.TYPE, "ERX-20", "SAMWHA")


@symbol(mcb10.TYPE)
def _sym_mcb10(p):
    """Temporizador SAMWHA MCB-10: el mismo símbolo que el ERX-20 (T en lugar de S)."""
    _grt8m1(p, mcb10.TYPE, "MCB-10", "SAMWHA")


@symbol(vg531t.TYPE)
def _sym_vg531t(p):
    """Temporizador VENGIM VG531T: el mismo símbolo que el GRT8-M1."""
    _grt8m1(p, vg531t.TYPE, "VG531T", "VENGIM")


@symbol(e5cn.TYPE)
def _sym_e5cn(p):
    """Controlador de temperatura OMRON E5CN: caja con la alimentación (9 arriba, 10 abajo) a la izquierda, la entrada
    del sensor (3, 4 y 5) a la derecha y un indicador OUT1 que se enciende cuando conecta la salida de control."""
    terms = p.info["terms"]
    for i, (tx, ty) in enumerate(terms):                    # patillas hasta la caja
        if tx < 0:
            p.line((tx, ty), (tx, -60 if ty < 0 else 60), color=p.tcols[i])
        else:
            p.line((tx, ty), (100, ty), color=p.tcols[i])
    p.poly([(-80, -60), (100, -60), (100, 60), (-80, 60)])
    c = p.c
    if not c["label"]:                                      # miniatura de la paleta: sin textos
        return
    names = term_names(c)
    p.text(-60, -44, names[0], 14)
    p.text(-56, 46, names[1], 14)
    for (tx, ty), nm in zip(terms[2:], names[2:]):
        p.text(84, ty, nm, 14)
    p.text(10, -34, "OMRON E5CN", 14)
    inds = DISP[e5cn.TYPE].indicadores(p.live, c) if p.live else []
    for i, nombre in enumerate(("OUT1", "SUB1", "SUB2")):           # indicadores como los del CT-MFS: letra 14, cuadrados de 16 cada 24
        on = bool(len(inds) > i and inds[i][1])
        y = -10 + 24 * i
        p.text(30, y, nombre, 14)
        p.poly([(54, y - 8), (70, y - 8), (70, y + 8), (54, y + 8)], fill=RED if on else WHITE)


FUNCIONES_PESAJE = ("DC+", "DC-", "DI+", "DI-", "S+", "S-", "E-", "E+", "A0+", "A0-")      # función de cada borna, en el orden de sus terminales


@symbol(pesaje.TYPE)
def _sym_pesaje(p):
    """Controlador de pesaje: caja con la alimentación (20 arriba a la izquierda, 19 abajo), la entrada de conmutación
    (3 y 4) y la salida analógica (10 y 9) arriba, las bornas de las células de carga (8, 7, 6, 5) a la derecha y los indicadores OUT1, OUT2 y OUT3."""
    terms = p.info["terms"]
    for i, (tx, ty) in enumerate(terms):                    # patillas hasta la caja
        if tx > 200:
            p.line((tx, ty), (200, ty), color=p.tcols[i])
        else:
            p.line((tx, ty), (tx, -60 if ty < 0 else 80), color=p.tcols[i])
    p.poly([(-80, -60), (200, -60), (200, 80), (-80, 80)])
    c = p.c
    if not c["label"]:                                      # miniatura de la paleta: sin textos
        return
    for (tx, ty), nm, fn in zip(terms, term_names(c), FUNCIONES_PESAJE):     # número de la borna y, junto a él, su función
        if tx > 200:
            p.text(158, ty, fn, 14)
            p.text(186, ty, nm, 14)
        elif ty < 0:
            p.text(tx, -42, nm, 14)
            p.text(tx, -26, fn, 14)
        else:
            p.text(tx, 50, fn, 14)
            p.text(tx, 66, nm, 14)
    p.text(-20, 16, "W. Controller", 14)
    inds = DISP[pesaje.TYPE].indicadores(p.live, c) if p.live else []
    for i, nombre in enumerate(("OUT1", "OUT2", "OUT3")):   # indicadores como los del E5CN: letra 14, cuadrados de 16 cada 24
        on = bool(len(inds) > i and inds[i][1])
        y = 16 + 24 * i
        p.text(80, y, nombre, 14)
        p.poly([(104, y - 8), (120, y - 8), (120, y + 8), (104, y + 8)], fill=RED if on else WHITE)


@symbol(rtd.TYPE)
def _sym_rtd(p):
    """Acondicionador de señal RTD: caja con la sonda PT100 (resistencia con diagonal) dentro, la entrada de tres hilos a la
    izquierda (1, 2, 2) y la alimentación (+24V, 0V) y la salida 0-10V a la derecha."""
    terms = p.info["terms"]
    for i, (tx, ty) in enumerate(terms):                    # patillas hasta la caja
        p.line((tx, ty), (60 if tx > 0 else -60, ty), color=p.tcols[i])
    p.poly([(-60, -60), (60, -60), (60, 60), (-60, 60)])
    p.poly([(-24, -18), (-12, -18), (-12, 18), (-24, 18)])   # la PT100 (pequeña y a la izquierda): resistencia variable con la temperatura
    p.line((-31, 21), (-5, -21))
    p.line((-18, -18), (-18, -30))
    p.line((-18, 18), (-18, 30))
    if not p.c["label"]:                                    # miniatura de la paleta: sin textos
        return
    names = term_names(p.c)
    for i, ((tx, ty), nm) in enumerate(zip(terms, names)):
        if i == 5:
            continue                                         # las dos bornas 2 comparten un solo rótulo
        if i == 4:
            ty += 20                                         # entre las dos bornas 2
        p.text(-46 if tx < 0 else 34, ty, nm, 14)


@symbol(ch702.TYPE)
def _sym_ch702(p):
    """Controlador de temperatura CH702: caja con la alimentación (1 arriba, 2 abajo) a la izquierda, la entrada del sensor (16, 17 y 18) a la
    derecha, las bornas 4 y 3 abajo (sin función) y los indicadores OUT1, ALM1 y ALM2, que se encienden cuando conecta la salida o la alarma."""
    terms = p.info["terms"]
    for i, (tx, ty) in enumerate(terms):                    # patillas hasta la caja
        if tx > 100:
            p.line((tx, ty), (100, ty), color=p.tcols[i])
        else:
            p.line((tx, ty), (tx, -80 if ty < 0 else 80), color=p.tcols[i])
    p.poly([(-80, -80), (100, -80), (100, 80), (-80, 80)])
    c = p.c
    if not c["label"]:                                      # miniatura de la paleta: sin textos
        return
    names = term_names(c)
    p.text(-60, -64, names[0], 14)
    p.text(-60, 64, names[1], 14)
    for (tx, ty), nm in zip(terms[2:5], names[2:5]):
        p.text(84, ty, nm, 14)
    for (tx, ty), nm in zip(terms[5:], names[5:]):
        p.text(tx, 64, nm, 14)
    p.text(10, -64, "CH702", 14)
    inds = DISP[ch702.TYPE].indicadores(p.live, c) if p.live else []
    for i, nombre in enumerate(("OUT1", "ALM1", "ALM2")):
        on = bool(len(inds) > i and inds[i][1])
        y = -28 + 24 * i
        p.text(26, y, nombre, 14)
        p.poly([(52, y - 8), (68, y - 8), (68, y + 8), (52, y + 8)], fill=RED if on else WHITE)


@symbol(h7cc.TYPE)
def _sym_h7cc(p):
    """Contador OMRON H7CC-AD: caja con 2, 11 (+12 V), 7 (RST), 8 (CP2), 9 (CP1) y 10 (TR) arriba, 1 y 6 (0 V) abajo, y un indicador OUT1 que se enciende
    cuando conecta la salida (su contacto 3-5-4 va junto al aparato)."""
    terms = p.info["terms"]
    for i, (tx, ty) in enumerate(terms):                    # patillas hasta la caja
        p.line((tx, ty), (tx, -40 if ty < 0 else 100), color=p.tcols[i])
    p.poly([(-20, -40), (320, -40), (320, 100), (-20, 100)])
    c = p.c
    if not c["label"]:                                      # miniatura de la paleta: sin textos
        return
    names = term_names(c)
    for i, (tx, ty) in enumerate(terms):
        p.text(tx, -22 if ty < 0 else 84, names[i], 14)
    for i, rotulo in ((2, "RST"), (3, "CP2"), (4, "CP1"), (5, "TR")):
        p.text(terms[i][0], -2, rotulo, 14)
    p.text(60, -2, "12V", 16)
    p.text(66, 64, "0V", 16)
    p.text(27, 28, "OMRON", 14)
    p.text(31, 44, "7HCC-AD", 14)
    inds = DISP[h7cc.TYPE].indicadores(p.live, c) if p.live else []
    on = bool(inds and inds[0][1])
    p.text(242, 58, "OUT1", 14)
    p.poly([(264, 50), (280, 50), (280, 66), (264, 66)], fill=RED if on else WHITE)
