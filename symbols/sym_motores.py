"""Símbolos de motores, freno y paso a paso (los elementos neumáticos están en sym_neumatica.py)."""
import math
import time
from model import term_names
from consts import GREEN, GREEN_PALE, SLATE
from .symcore import FONT, SPIN, TEXT_PX, _dash_line, symbol


def _sine(p, x0, y0, w=30, h=7):
    """Onda senoidal (símbolo de corriente alterna) con su inicio en (x0, y0)."""
    p.line(*[(x0 + w * k / 12, y0 - h * math.sin(2 * math.pi * k / 12)) for k in range(13)])


def _spin_dot(p, r):
    if p.active:                                            # punto que gira mientras funciona
        cx, cy = p.P(0, 0)
        ang = SPIN["t"] * 7.0 * (p.spin_dir or 1)
        ro, rd = (r - 12) * p.scale, 4 * p.scale
        ax, ay = cx + ro * math.cos(ang), cy + ro * math.sin(ang)
        p.cv.create_oval(ax - rd, ay - rd, ax + rd, ay + rd, fill=GREEN, outline=GREEN)


@symbol("MOT_JA", "MOT_JT", "MOT_YD", "MOT_RB", "MOT_DAH", "MOT_DI", "MOT_SRB", "MOT_SPM", "MOT_M1", "MOT_AM1")
def _motor_ac(p):
    """Motores de corriente alterna: círculo con las bornas arriba (y abajo) y PE por la
    derecha, con su pequeño símbolo de unión a la carcasa."""
    info = p.info
    ring = info.get("ring")
    ro = 60 if ring else 56
    for i, ((tx, ty), nm) in enumerate(zip(info["terms"], info["tnames"])):
        if nm == "PE":
            p.line((tx, ty), (tx, 0), color=p.tcols[i])
            p.line((tx, 0), (ro + 10, 0), color=p.tcols[i])
        else:
            yc = math.sqrt(max(0.0, ro * ro - tx * tx))
            p.line((tx, ty), (tx, yc if ty > 0 else -yc), color=p.tcols[i])
    p.circle(0, 0, ro, fill=GREEN_PALE if p.active else "")
    if ring:
        p.circle(0, 0, 48, fill=GREEN_PALE if p.active else "")
    p.line((ro + 4, -14), (ro + 4, 14))                     # unión de PE a la carcasa
    p.line((ro + 10, -14), (ro + 10, 14))
    if info.get("thermistor"):                              # termistor (resistencia variable) en la parte baja
        for i, ((tx, ty), nm) in enumerate(zip(info["terms"], info["tnames"])):
            if nm in ("T1", "T2"):
                yc = math.sqrt(max(0.0, ro * ro - tx * tx))
                p.line((tx, yc), (tx, 42), (tx / 2, 42), color=p.tcols[i])
        p.poly([(-20, 36), (20, 36), (20, 48), (-20, 48)])
        p.line((-14, 54), (16, 30))
    p.text(0, -18, "M", 16, bold=True)
    p.text(-22, 16, "1" if info.get("phases_n") == 1 else "3", 14)
    _sine(p, 6, 16)
    if info.get("extra_text"):
        p.text(-72, -48, info["extra_text"], TEXT_PX - 4)
    if info.get("magnet"):                                  # imán permanente bajo el rotor
        p.poly([(-40, 60), (-28, 60), (-28, 72), (28, 72), (28, 60), (40, 60), (40, 88), (-40, 88)],
               fill=p.base)
    _spin_dot(p, ro)


def _bumps_v(p, x, y0, y1, n, color=None):
    """n semicírculos seguidos hacia la derecha, de (x, y0) a (x, y1)."""
    h = (y1 - y0) / n / 2
    for k in range(n):
        cy = y0 + (2 * k + 1) * h
        p.line(*[(x + h * math.sin(math.pi * t / 10), cy - h * math.cos(math.pi * t / 10))
                 for t in range(11)], color=color)


def _bumps_h(p, x0, x1, y, n, color=None):
    """n semicírculos seguidos hacia arriba, de (x0, y) a (x1, y)."""
    h = (x1 - x0) / n / 2
    for k in range(n):
        cx = x0 + (2 * k + 1) * h
        p.line(*[(cx - h * math.cos(math.pi * t / 10), y - h * math.sin(math.pi * t / 10))
                 for t in range(11)], color=color)


@symbol("STEP_U", "STEP_B")
def _stepper(p):
    """Motor paso a paso: círculo con M y el símbolo de paso, un devanado vertical a la
    izquierda y otro horizontal debajo. El unipolar lleva toma central en cada devanado."""
    uni = p.t == "STEP_U"
    terms = p.info["terms"]
    nv = 3 if uni else 2                                    # terminales del devanado vertical
    for i, (tx, ty) in enumerate(terms):
        if i < nv:
            p.line((tx, ty), (-64, ty), color=p.tcols[i])
        else:
            p.line((tx, ty), (tx, 62), color=p.tcols[i])
    _bumps_v(p, -64, -40, 40, 4)
    _bumps_h(p, -40, 40, 62, 4 if uni else 3)
    p.circle(0, 0, 32)
    p.text(0, -2, "M", 14)
    p.line((-18, 8), (-18, 14), (18, 14), (18, 8))          # símbolo de motor paso a paso
    if p.c.get("id") == -1:                                 # miniatura del panel: sin nombres
        return
    names = term_names(p.c)
    font = (FONT, max(6, int(TEXT_PX * p.scale)))
    col = p.base if not p.live else SLATE
    for i, (tx, ty) in enumerate(terms):
        px, py = p.P(tx + 4, ty + 13) if i < nv else p.P(tx + 4, 92)
        p.cv.create_text(px, py, text=names[i], anchor="w", font=font, fill=col)


@symbol("BRAKE")
def _brake(p):
    """Freno: trapecio con las tres conexiones (U1, N y PE) a la derecha."""
    p.poly([(-60, -80), (0, -60), (0, 60), (-60, 80)], fill=GREEN_PALE if p.active else "")
    names = term_names(p.c)
    font = (FONT, max(6, int(TEXT_PX * p.scale)))
    for i, (tx, ty) in enumerate(p.info["terms"]):
        p.line((0, ty), (tx, ty), color=p.tcols[i])
        if p.c.get("id") != -1:                             # miniatura del panel: sin nombres
            px, py = p.P(6, ty - 12)
            p.cv.create_text(px, py, text=names[i], anchor="w", font=font,
                             fill=p.base if not p.live else SLATE)


@symbol("MOT_DCPM", "MOT_DCEX")
def _motor_dc(p):
    """Motores de corriente continua: escobillas a los lados, imán arriba o devanado de
    excitación abajo. Mismo diámetro que los de alterna."""
    info = p.info
    pm = info["dc"] == "pm"
    r = 56
    bx = r + 12                                             # exterior de las escobillas
    (a1x, _), (a2x, _) = info["terms"][0], info["terms"][1]
    p.line((a1x, 0), (-bx, 0), color=p.tcols[0])
    p.line((a2x, 0), (bx, 0), color=p.tcols[1])
    p.circle(0, 0, r, fill=GREEN_PALE if p.active else "")
    for sgn in (-1, 1):                                     # escobillas
        p.poly([(sgn * r, -12), (sgn * bx, -12), (sgn * bx, 12), (sgn * r, 12)], fill=p.base)
    p.text(0, -14, "M", 16, bold=True)
    p.line((-14, 12), (14, 12))
    _dash_line(p, (-14, 22), (14, 22), 4, 3)
    names = term_names(p.c)
    font = (FONT, max(6, int(TEXT_PX * p.scale)))
    col = p.base if not p.live else SLATE

    def put(x, y, text, anchor):
        if p.c.get("id") == -1:                             # miniatura del panel: sin nombres
            return
        px, py = p.P(x, y)
        p.cv.create_text(px, py, text=text, anchor=anchor, font=font, fill=col)

    if pm:
        p.line((0, -r - 10), (0, -100), color=p.tcols[2])
        p.line((-14, -r - 4), (14, -r - 4))                # unión de PE a la carcasa
        p.line((-14, -r - 10), (14, -r - 10))
        p.poly([(-40, 60), (-28, 60), (-28, 72), (28, 72), (28, 60), (40, 60),     # imán: U bajo el rotor
                (40, 88), (-40, 88)], fill=p.base)
        put(-bx + 4, 22, names[0], "e")
        put(bx - 4, 22, names[1], "w")
        put(6, -88, names[2], "w")
    else:
        p.line((0, -r - 10), (0, -100), color=p.tcols[4])
        p.line((-14, -r - 4), (14, -r - 4))                # unión de PE a la carcasa
        p.line((-14, -r - 10), (14, -r - 10))
        put(6, -88, names[4], "w")
        for i, (tx, ty) in enumerate(info["terms"][2:4], start=2):
            p.line((tx, ty), (-36 if tx < 0 else 36, ty), color=p.tcols[i])
        p.poly([(-36, 94), (36, 94), (36, 106), (-36, 106)], fill=p.base)       # devanado de campo
        put(a1x + 4, 24, names[0], "w")
        put(-a1x - 4, 24, names[1], "e")
        put(a1x + 4, 84, names[2], "w")
        put(-a1x - 4, 84, names[3], "e")
    _spin_dot(p, r)
