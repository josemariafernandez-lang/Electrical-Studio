"""Símbolos del Siemens LOGO! 8 230RCE y de su módulo de ampliación DM8 230R, para la hoja de diagrama de contactos.

Las medidas están en unidades (20 por cuadrícula): la CPU mide 34 x 38 cuadrículas (680 x 760) sin las patillas, y el módulo
25 x 38 (500 x 760). Los terminales están 60 por fuera de la caja.
"""
from consts import RED, WHITE
from model import LAMP_OFF
from model import LOGO_AM2_X_ABAJO, LOGO_AM2_X_ARRIBA, LOGO_EXP_X_ABAJO, LOGO_EXP_X_ARRIBA, LOGO_X_ARRIBA, term_names
from devices.logo_base import cpu, modulo_operativo
from devices.logo_bloques import estado_temporizador, texto_contador, texto_temporizador, texto_umbral, texto_amplificador, texto_mate, texto_comparador, texto_vigilancia, texto_error_mate, texto_pwm, texto_salida_analogica
from .symcore import FONT, SYMBOLS, symbol



def _texto(p, x, y, s, size, anchor="center", bold=False):
    """Texto en el punto local (x, y) con el ancla indicada ("w" = empieza en x)."""
    cx, cy = p.P(x, y)
    font = (FONT, max(6, int(size * p.scale)), "bold") if bold else (FONT, max(6, int(size * p.scale)))
    p.cv.create_text(cx, cy, text=s, anchor=anchor, fill=p.base, font=font)


def _caja(p, x0, y0, x1, y1, fill=""):
    p.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=fill)


def _patillas(p, borde):
    """Patillas desde el borde de la caja (a ±borde) hasta cada terminal."""
    for i, (tx, ty) in enumerate(p.info["terms"]):
        p.line((tx, ty), (tx, -borde if ty < 0 else borde), color=p.tcols[i])


def _salida_rele(p, x1, y, nombre, n=None):
    """Dos bornas (x1 y x1 + 60) con el contacto de relé dibujado debajo, los números 1 y 2 y el nombre de la salida."""
    p.circle(x1, y, 22)
    p.circle(x1 + 60, y, 22)
    yc = y + 40
    p.line((x1 + 8, yc), (x1 + 22, yc), (x1 + 36, yc - 14))
    p.line((x1 + 40, yc), (x1 + 52, yc))
    if p.c["label"]:
        _texto(p, x1 - 13, yc, "1", 16)
        _texto(p, x1 + 73, yc, "2", 16)
        _texto(p, x1 + 30, yc + 30, nombre, 22)


def _salida_transistor(p, x1, y, nombre):
    """Salida a transistor: dos bornas (x1 y x1 + 60), la de la salida (Q) y la M, con su nombre debajo."""
    p.circle(x1, y, 22)
    p.circle(x1 + 60, y, 22)
    if p.c["label"]:
        _texto(p, x1, y + 70, nombre, 22)
        _texto(p, x1 + 60, y + 70, "M", 22)


def _color_programa(p):
    """En simulación, rojo para el contacto cerrado (deja pasar la corriente) y la bobina con tensión; si no, el de siempre."""
    if p.live and p.live.ladder_estado.get(p.c["id"]):
        return RED
    return None


def _etiqueta_programa(p):
    """Entrada o salida asignada, encima del elemento (sin asignar: nada)."""
    if not p.c["label"]:
        return
    if p.c.get("nom"):                       # tres líneas: la entrada o salida, el nombre que se le ha dado y el símbolo
        p.text(0, -54, p.c["label"], 14)
        p.text(0, -36, p.c["nom"], 14)
    else:
        p.text(0, -34, p.c["label"], 14)


@symbol("LD_NO", "LD_NC")
def _contacto(p):
    """Contacto del programa: dos barras entre las patillas; el normalmente cerrado lleva una barra oblicua."""
    p.line((-40, 0), (-10, 0), color=p.tcols[0])
    p.line((10, 0), (40, 0), color=p.tcols[1])
    col = _color_programa(p)
    p.line((-10, -20), (-10, 20), color=col)
    p.line((10, -20), (10, 20), color=col)
    if p.t == "LD_NC":
        p.line((-5, 20), (12, -20), color=col)
    _etiqueta_programa(p)


@symbol("LD_COIL")
def _bobina(p):
    """Bobina del programa: «( )» con un solo terminal (el otro lado va al negativo)."""
    p.line((-40, 0), (-12, 0), color=p.tcols[0])
    col = _color_programa(p)
    for lado in (-1, 1):
        p.line(*[(lado * (6 + 6 * (1 - t * t)), 20 * t) for t in (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1)], color=col)
    _etiqueta_programa(p)


@symbol("LD_QINV")
def _salida_invertida(p):
    """Salida invertida: como la bobina, con una barra oblicua; está activa cuando no le llega corriente."""
    _bobina(p)
    p.line((-4, 20), (6, -20), color=_color_programa(p))


@symbol("LD_AQ")
def _salida_analogica(p):
    """Salida analógica: como la bobina con un círculo arriba a la derecha y la patilla gruesa (la señal es analógica). Simulando, debajo, su valor."""
    p.line((-40, 0), (-12, 0), color=p.tcols[0], width=p.lw * 3)
    col = _color_programa(p)
    for lado in (-1, 1):
        p.line(*[(lado * (6 + 6 * (1 - t * t)), 20 * t) for t in (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1)], color=col)
    p.circle(16, -22, 4)
    _etiqueta_programa(p)
    if p.live and p.live.dev_state:
        v = next((s["tim"][p.c["id"]].get("ax") for s in p.live.dev_state.values() if p.c["id"] in s.get("tim", {})), None)
        p.text(0, 34, "--" if v is None else f"{round(v, 2):g}", 14)


@symbol("LD_AI")
def _contacto_analogico(p):
    """Contacto analógico: como un contacto normalmente abierto con un círculo arriba a la derecha. Lo habilita su entrada (a la izquierda)
    y da la señal analógica de la entrada AI asignada en su salida (a la derecha)."""
    p.line((-40, 0), (-10, 0), color=p.tcols[0])
    p.line((10, 0), (40, 0), color=p.tcols[1], width=p.lw * 3)           # la salida es analógica: patilla gruesa
    col = _color_programa(p)
    p.line((-10, -20), (-10, 20), color=col)
    p.line((10, -20), (10, 20), color=col)
    p.circle(16, -16, 4)
    _etiqueta_programa(p)
    if p.live and p.live.dev_state:                                      # simulando, debajo, su valor (0 a 1000 = 0 a 10 V) o «--» sin señal
        v = next((s["tim"][p.c["id"]].get("ax") for s in p.live.dev_state.values() if p.c["id"] in s.get("tim", {})), None)
        p.text(0, 34, "--" if v is None else f"{round(v, 2):g}", 14)


@symbol("LD_UMBRAL", "LD_DIFUM")
def _umbral_programa(p):
    """Conmutador analógico de valor umbral: caja blanca de 60 de ancho (de y = -40 a 40) con «Ax» sobre la patilla, una barra oblicua con
    la «A» y el cronograma de la salida; encima su nombre (SF001...)."""
    col = _color_programa(p)
    est = estado_temporizador(p.live, p.c) if p.live else None
    activo = bool(est and est["out"])
    if activo:
        col = RED
    p.line((-40, 0), (-20, 0), color=p.tcols[0], width=p.lw * 3)         # la entrada Ax es analógica: patilla gruesa
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    _texto(p, -24, -9, "Ax", 12, "e")
    p.line((-8, -12), (12, -32), color=col)                            # barra oblicua
    p.text(26, -22, "A", 20, color=col)
    if p.t == "LD_DIFUM":                                              # triángulo «Δ» y el cronograma de la salida
        p.poly([(-16, 32), (-6, 8), (4, 32)], outline=col)
        p.line((10, 30), (16, 30), (16, 12), (28, 12), (28, 30), (34, 30), color=col)
    else:
        p.line((-14, 30), (0, 30), (0, 8), (20, 8), (20, 30), (34, 30), color=col)     # salida: sube con On y baja con Off
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        l1, l2 = texto_umbral(p.live, p.c)
        if l1:
            p.text(10, 58, l1, 14)
            if l2:
                p.text(10, 74, l2, 14)


@symbol("LD_AMP")
def _amplificador_programa(p):
    """Amplificador analógico: caja blanca de 60 de ancho con «Ax» sobre la patilla gruesa, «A →» y el triángulo del amplificador; su salida AQ
    se asigna a un contacto analógico. Encima su nombre (SF001...); simulando, debajo la señal que le llega y su salida."""
    col = _color_programa(p)
    p.line((-40, 0), (-20, 0), color=p.tcols[0], width=p.lw * 3)         # la entrada Ax es analógica: patilla gruesa
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=WHITE)
    _texto(p, -24, -9, "Ax", 12, "e")
    p.text(-4, -18, "A", 24, color=col)
    p.line((10, -18), (28, -18), color=col)                            # flecha «→»
    p.line((22, -24), (28, -18), (22, -12), color=col)
    p.line((-14, 18), (-4, 18), color=col)                             # triángulo del amplificador
    p.poly([(-4, 6), (-4, 30), (16, 18)])
    p.line((16, 18), (32, 18), color=col)
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        l1, l2 = texto_amplificador(p.live, p.c)
        if l1:
            p.text(10, 58, l1, 14)
            if l2:
                p.text(10, 74, l2, 14)


@symbol("LD_MUX")
def _mux_programa(p):
    """Multiplexor analógico: caja blanca de 60 de ancho con «En», «S1» y «S2» sobre las patillas, las líneas de los valores y «A →»; su
    salida AQ se asigna a un contacto analógico. Encima su nombre (SF001...); simulando, debajo AQ."""
    col = _color_programa(p)
    for k, nombre in enumerate(("En", "S1", "S2")):
        p.line((-40, -20 + 20 * k), (-20, -20 + 20 * k), color=p.tcols[k])
        _texto(p, -24, -29 + 20 * k, nombre, 12, "e")
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=WHITE)
    for y in (-31, -25, -19, -13):                                     # las cuatro líneas de los valores V1..V4 (medidas sobre el dibujo)
        p.line((-7, y), (3, y), color=col)
    p.line((8, -28), (18, -28), color=col)                             # y los tres guiones
    p.line((8, -17), (18, -17), color=col)
    p.line((21, -22), (31, -22), color=col)
    p.text(-5, 14, "A", 31, color=col)
    p.line((8, 23), (27, 23), color=col)                               # flecha «→»
    p.line((21, 17), (27, 23), (21, 29), color=col)
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        l1 = texto_mate(p.live, p.c)
        if l1:
            p.text(10, 58, l1, 14)


@symbol("LD_RAMPA")
def _rampa_programa(p):
    """Rampa analógica: caja blanca de 60 de ancho con «En», «Sel» y «St» sobre las patillas, el trazo de la rampa y «A →»; su salida AQ se
    asigna a un contacto analógico. Encima su nombre (SF001...); simulando, debajo AQ."""
    col = _color_programa(p)
    for k, nombre in enumerate(("En", "Sel", "St")):
        p.line((-40, -20 + 20 * k), (-20, -20 + 20 * k), color=p.tcols[k])
        _texto(p, -24, -29 + 20 * k, nombre, 12, "e")
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=WHITE)
    p.line((-12, -14), (0, -30), (14, -30), (14, -22), (32, -22), color=col)        # la rampa: sube, se mantiene y baja
    p.text(-5, 20, "A", 26, color=col)
    p.line((8, 20), (27, 20), color=col)                               # flecha «→»
    p.line((21, 14), (27, 20), (21, 26), color=col)
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        l1 = texto_mate(p.live, p.c)
        if l1:
            p.text(10, 58, l1, 14)


@symbol("LD_PWM")
def _pwm_programa(p):
    """Modulador de ancho de pulso: caja blanca de 60 de ancho con «En» (normal) y «Ax» (analógica, patilla gruesa), «~ →» y el tren de pulsos
    de la salida; encima su nombre (SF001...); simulando, debajo Ax y el porcentaje con Q = 1."""
    col = _color_programa(p)
    est = estado_temporizador(p.live, p.c) if p.live else None
    activo = bool(est and est["out"])
    if activo:
        col = RED
    p.line((-40, -20), (-20, -20), color=p.tcols[0])
    p.line((-40, 20), (-20, 20), color=p.tcols[1], width=p.lw * 3)
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    _texto(p, -24, -29, "En", 12, "e")
    _texto(p, -24, 11, "Ax", 12, "e")
    p.line((-12, -21), (-10, -25), (-7, -27), (-4, -25), (-1, -21), (2, -19), (5, -21), (7, -25), color=col)       # «~»
    p.line((10, -24), (28, -24), color=col)                            # flecha «→»
    p.line((22, -30), (28, -24), (22, -18), color=col)
    p.line((-14, 30), (-14, 10), (-2, 10), (-2, 30), (10, 30), (10, 10), (22, 10), (22, 30), (34, 30), color=col)     # tren de pulsos
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        for k, linea in enumerate(texto_pwm(p.live, p.c)):
            if linea:
                p.text(10, 58 + 16 * k, linea, 14)


@symbol("LD_FILTRO", "LD_MAXMIN", "LD_MEDIO")
def _analogico_con_ax_programa(p):
    """Filtro analógico (Ax), Máx./Mín. (En, S1 y Ax) y valor medio (En, R y Ax): caja blanca de 60 de ancho con «Ax» grande y el signo de cada
    función. Encima su nombre (SF001...); simulando, debajo Ax y AQ."""
    col = _color_programa(p)
    tipo = p.t
    nombres = ("Ax",) if tipo == "LD_FILTRO" else ("En", "S1" if tipo == "LD_MAXMIN" else "R", "Ax")
    for k, nombre in enumerate(nombres):
        y = -20 + 20 * k if tipo != "LD_FILTRO" else -20
        p.line((-40, y), (-20, y), color=p.tcols[k], width=p.lw * 3 if nombre == "Ax" else None)
        _texto(p, -24, y - 9, nombre, 12, "e")
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=WHITE)
    if tipo == "LD_FILTRO":
        p.line((-8, -12), (-8, -21), (-3, -25), color=col)
        p.line((2, -25), (12, -25), color=col)
    elif tipo == "LD_MAXMIN":
        p.line((-9, -30), (6, -30), color=col)
        p.line((6, -17), (20, -17), color=col)
    else:
        p.line((-9, -17), (20, -17), color=col)
    p.text(8, 14 if tipo != "LD_FILTRO" else 8, "Ax", 26, color=col)
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        for k, linea in enumerate(texto_salida_analogica(p.live, p.c)):
            p.text(10, 58 + 16 * k, linea, 14)


@symbol("LD_MATE")
def _mate_programa(p):
    """Instrucción aritmética: caja blanca de 60 de ancho con «En» sobre la patilla, «+=» y «A →»; su salida AQ se asigna a un contacto
    analógico o se usa como operando de otra. Encima su nombre (SF001...); simulando, debajo AQ."""
    col = _color_programa(p)
    p.line((-40, -20), (-20, -20), color=p.tcols[0])
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=WHITE)
    _texto(p, -24, -29, "En", 12, "e")
    p.line((-12, -22), (0, -22), color=col)                            # «+»
    p.line((-6, -28), (-6, -16), color=col)
    p.line((8, -25), (22, -25), color=col)                   # «=»
    p.line((8, -19), (22, -19), color=col)
    p.text(-6, 14, "A", 24, color=col)
    p.line((8, 14), (26, 14), color=col)                               # flecha «→»
    p.line((20, 8), (26, 14), (20, 20), color=col)
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        l1 = texto_mate(p.live, p.c)
        if l1:
            p.text(10, 58, l1, 14)


@symbol("LD_COMP", "LD_VIGILA")
def _comparador_programa(p):
    """Comparador analógico (Ax y Ay analógicas; «Δ A» y el cronograma) y vigilancia de valor analógico (En normal y Ax analógica; flanco, «A»,
    «±» y «Δ»): cajas blancas de 60 de ancho; encima su nombre (SF001...); simulando, debajo los valores."""
    col = _color_programa(p)
    est = estado_temporizador(p.live, p.c) if p.live else None
    activo = bool(est and est["out"])
    if activo:
        col = RED
    comp = p.t == "LD_COMP"
    p.line((-40, -20), (-20, -20), color=p.tcols[0], width=p.lw * 3 if comp else None)
    p.line((-40, 20), (-20, 20), color=p.tcols[1], width=p.lw * 3)
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    for (nombre, ty) in ((("Ax", -20), ("Ay", 20)) if comp else (("En", -20), ("Ax", 20))):
        _texto(p, -24, ty - 9, nombre, 12, "e")
    if comp:
        p.poly([(-12, -4), (-2, -30), (8, -4)], outline=col)                       # «Δ»
        p.text(24, -20, "A", 24, color=col)
        p.line((-14, 30), (6, 30), (6, 12), (18, 12), (18, 30), (34, 30), color=col)   # cronograma de la salida
    else:
        p.line((-14, -6), (-4, -6), (-4, -30), (8, -30), color=col)               # flanco de subida de En
        p.text(24, -20, "A", 24, color=col)
        p.text(-4, 22, "±", 26, color=col)
        p.poly([(10, 32), (22, 8), (34, 32)], outline=col)                         # «Δ»
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        for k, linea in enumerate((texto_comparador if comp else texto_vigilancia)(p.live, p.c)):
            p.text(10, 58 + 16 * k, linea, 14)


@symbol("LD_TEXTO")
def _texto_aviso_programa(p):
    """Texto de aviso: caja blanca con «En» sobre la patilla y dos filas de guiones (la pantalla con texto); encima su nombre. Con el
    aviso activo la caja lleva borde rojo."""
    est = estado_temporizador(p.live, p.c) if p.live else None
    activo = bool(est and est["out"])
    p.line((-40, 0), (-20, 0), color=p.tcols[0])
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    _texto(p, -24, -11, "En", 12, "e")
    for y in (-12, 14):
        for x0, x1 in ((-11, 0), (10, 21)):
            p.line((x0, y), (x1, y), color=RED if activo else None, width=p.lw * 2)
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)


@symbol("LD_ERRMATE")
def _error_aritmetica_programa(p):
    """Detección de errores de la instrucción aritmética: caja blanca de 60 de ancho con «En» y «R» sobre las patillas y «+=» tachado con
    «!»; encima su nombre (SF001...); debajo la instrucción a la que se refiere."""
    col = _color_programa(p)
    est = estado_temporizador(p.live, p.c) if p.live else None
    activo = bool(est and est["out"])
    if activo:
        col = RED
    p.line((-40, -20), (-20, -20), color=p.tcols[0])
    p.line((-40, 20), (-20, 20), color=p.tcols[1])
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    _texto(p, -24, -29, "En", 12, "e")
    _texto(p, -24, 11, "R", 12, "e")
    p.line((-6, -14), (6, -14), color=col)                             # «+»
    p.line((0, -20), (0, -8), color=col)
    p.line((12, -17), (24, -17), color=col)                            # «=»
    p.line((12, -11), (24, -11), color=col)
    p.line((10, 6), (10, 24), color=col, width=p.lw * 2)               # «!»
    p.line((10, 30), (10, 31), color=col, width=p.lw * 2)
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        if p.live:
            p.text(10, 58, texto_error_mate(p.live, p.c), 14)


# Cronogramas dentro de la caja de cada temporizador: entrada arriba y salida abajo, con una línea de puntos en los flancos
# que retrasan. Puntos (x, y) en la caja, que va de x = -20 a 40 y de y = -40 a 40.
_CRONOGRAMAS = {
    "LD_TON": ([(-14, -8), (-6, -8), (-6, -28), (22, -28), (22, -8), (34, -8)],
               [(-14, 30), (8, 30), (8, 10), (22, 10), (22, 30), (34, 30)], [-6]),
    "LD_TOFF": ([(-14, -8), (-6, -8), (-6, -28), (6, -28), (6, -8), (34, -8)],
                [(-14, 30), (-6, 30), (-6, 10), (22, 10), (22, 30), (34, 30)], [6]),
    "LD_BIFUNCIONAL": ([(-4, -8), (0, -8), (0, -28), (8, -28), (8, -8), (14, -8), (14, -28), (22, -28), (22, -8), (34, -8)],
                       [(-4, 30), (0, 30), (0, 10), (12, 10), (12, 30), (16, 30), (16, 10), (28, 10), (28, 30), (34, 30)], []),
    "LD_ESCALERA": ([(-14, -8), (-6, -8), (-6, -28), (0, -28), (0, -8), (34, -8)],
                    [(-14, 30), (-6, 30), (-6, 10), (16, 10), (16, 30), (20, 30), (20, 10), (28, 10), (28, 30), (34, 30)], []),
    "LD_GENERADOR": ([],
                    [(-8, 15), (-8, -5), (0, -5), (0, 15), (8, 15), (8, -5), (16, -5), (16, 15), (24, 15), (24, -5), (32, -5)], []),
    "LD_FLANCO": ([(-14, -8), (-6, -8), (-6, -28), (14, -28), (14, -8), (34, -8)],
                  [(-14, 30), (2, 30), (2, 10), (22, 10), (22, 30), (34, 30)], []),
    "LD_PULSO": ([(-14, -8), (-6, -8), (-6, -28), (22, -28), (22, -8), (34, -8)],
                 [(-14, 30), (-6, 30), (-6, 10), (4, 10), (4, 30), (34, 30)], []),
    "LD_TONR": ([(-12, -8), (-6, -8), (-6, -28), (2, -28), (2, -8), (34, -8)],
                [(0, 30), (14, 30), (14, 10), (34, 10)], [-6]),
    "LD_TONOFF": ([(-14, -8), (-6, -8), (-6, -28), (14, -28), (14, -8), (34, -8)],
                  [(-14, 30), (6, 30), (6, 10), (26, 10), (26, 30), (34, 30)], [-6, 14]),
}


@symbol("LD_TON", "LD_TOFF", "LD_TONOFF", "LD_TONR", "LD_PULSO", "LD_FLANCO", "LD_GENERADOR", "LD_ESCALERA", "LD_BIFUNCIONAL")
def _temporizador_programa(p):
    """Temporizador del programa: caja blanca con su cronograma y un terminal de entrada; encima, su nombre (T001...)."""
    entrada, salida, puntos = _CRONOGRAMAS[p.t]
    col = _color_programa(p)
    est = estado_temporizador(p.live, p.c) if p.live else None
    cuenta, terminada = bool(est and est["cuenta"]), bool(est and est["out"] and not est["cuenta"])
    if cuenta or terminada:
        col = RED                                        # alimentado y contando, o con la cuenta terminada: líneas rojas
    for k, (_, ty) in enumerate(p.info["terms"]):         # una patilla por entrada (Trg y, en el de memoria, R)
        p.line((-40, ty), (-20, ty), color=p.tcols[k])
    # el relleno sigue blanco mientras cuenta y pasa a gris (como los temporizadores del esquema) al terminar
    p.poly([(-20, -40), (40, -40), (40, 40), (-20, 40)], fill=LAMP_OFF if terminada else WHITE,
           outline=RED if (cuenta or terminada) else None)
    if entrada:
        p.line(*entrada, color=col)
    p.line(*salida, color=col)
    for x in puntos:
        p.line((x, -8), (x, 30), dash=(2, 2))
    if p.t in ("LD_TONR", "LD_BIFUNCIONAL"):
        p.text(-12, 20, "R", 12)
    if p.t == "LD_GENERADOR":
        p.text(-30, 10, "Inv", 11)                          # segunda entrada: invierte la salida
    if p.t == "LD_FLANCO":                                  # punta de flecha en el flanco de subida
        p.line((-11, -21), (-6, -29), (-1, -21), color=col)
    if p.c["label"]:
        p.text(10, -52, p.c["label"], 14)
        p.text(10, 54, texto_temporizador(p.live, p.c), 14)          # tiempo programado y, simulando, el que lleva la cuenta


@symbol("LD_CONTADOR")
def _contador_programa(p):
    """Contador adelante/atrás del programa: caja blanca de 60 x 120 con R, Cnt y Dir a la izquierda, el flanco de cuenta y el símbolo
    +/-; encima su nombre (C001...) y debajo el valor y los umbrales."""
    col = _color_programa(p)
    est = estado_temporizador(p.live, p.c) if p.live else None
    activo = bool(est and est["out"])
    if activo:
        col = RED
    for k, (_, ty) in enumerate(p.info["terms"]):
        p.line((-40, ty), (-20, ty), color=p.tcols[k])
    p.poly([(-20, -60), (40, -60), (40, 60), (-20, 60)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    for ty, nombre in zip((-40, 0, 40), ("R", "Cnt", "Dir")):         # nombres de las entradas, a la izquierda de la caja
        _texto(p, -24, ty - 9, nombre, 12, "e")
    p.line((-6, -22), (14, -22), (14, -40), (34, -40), color=col)                  # flanco de subida de Cnt (con su punta de flecha)
    p.line((8, -32), (14, -40), (20, -32), color=col)
    p.line((-4, 24), (6, 24), color=col)                                # «+/-» dibujado con líneas, del mismo trazo que el resto
    p.line((1, 19), (1, 29), color=col)
    p.line((9, 34), (17, 14), color=col)
    p.line((20, 24), (26, 24), color=col)
    if p.c["label"]:
        p.text(10, -72, p.c["label"], 14)
        l1, l2 = texto_contador(p.live, p.c).split("\n")
        p.text(10, 74, l1, 14)
        p.text(10, 90, l2, 14)


@symbol("LD_ANDF", "LD_NANDF")
def _puerta_programa(p):
    """AND / NAND con flancos: caja blanca de 60 x 160 con cuatro entradas y «&» con una flecha (arriba: flanco de subida, abajo: de
    bajada); encima, su nombre (SF001...)."""
    col = _color_programa(p)
    est = estado_temporizador(p.live, p.c) if p.live else None
    activo = bool(est and est["out"])
    if activo:
        col = RED
    for k, (_, ty) in enumerate(p.info["terms"]):
        p.line((-40, ty), (-20, ty), color=p.tcols[k])
    p.poly([(-20, -80), (40, -80), (40, 80), (-20, 80)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    p.text(2, -56, "&", 24, color=col)
    if p.t == "LD_ANDF":                                                # flecha hacia arriba
        p.line((22, -44), (22, -66), color=col)
        p.line((16, -59), (22, -67), (28, -59), color=col)
    else:                                                               # flecha hacia abajo
        p.line((22, -66), (22, -44), color=col)
        p.line((16, -51), (22, -43), (28, -51), color=col)
    if p.c["label"]:
        p.text(10, -92, p.c["label"], 14)


_ONDAS_IMPULSOS = (
    [(-14, -30), (-8, -30), (-8, -46), (2, -46), (2, -30), (10, -30), (10, -46), (20, -46), (20, -30), (32, -30)],   # Trg
    [(-14, -8), (-8, -8), (-8, -24), (10, -24), (10, -8), (32, -8)])                                               # salida


@symbol("LD_RS", "LD_RELE_IMP")
def _rele_programa(p):
    """Relé autoenclavador (S, R) y relé de impulsos (Trg, S, R): caja blanca de 60 de ancho con «RS» (y, en el de impulsos, el cronograma);
    el nombre de cada entrada sobre su patilla y el del relé encima."""
    col = _color_programa(p)
    est = estado_temporizador(p.live, p.c) if p.live else None
    activo = bool(est and est["out"])
    if activo:
        col = RED
    terms = p.info["terms"]
    for k, (_, ty) in enumerate(terms):
        p.line((-40, ty), (-20, ty), color=p.tcols[k])
    alto = 40 if p.t == "LD_RS" else 60
    p.poly([(-20, -alto), (40, -alto), (40, alto), (-20, alto)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    for (_, ty), nombre in zip(terms, ("S", "R") if p.t == "LD_RS" else ("Trg", "S", "R")):
        _texto(p, -24, ty - 9, nombre, 12, "e")                  # a la izquierda de la caja, sin pisar su borde
    if p.t == "LD_RS":
        p.text(10, 0, "RS", 26, color=col)
    else:
        for onda in _ONDAS_IMPULSOS:
            p.line(*onda, color=col)
        p.text(10, 40, "RS", 26, color=col)
    if p.c["label"]:
        p.text(10, -alto - 12, p.c["label"], 14)


@symbol("LOGO8", "LOGO24", "LOGO24T")
def _logo(p):
    _patillas(p, 380)
    p.poly([(-340, -380), (340, -380), (340, 380), (-340, 380)])           # cuerpo: 34 x 38 cuadrículas
    for y in (-260, -220, 200, 240):                                      # regletas y bandas
        p.line((-340, y), (340, y))
    p.line((50, -220), (50, 200))                                         # pantalla | teclado
    for x in range(-300, 301, 60):                                        # las once bornas de la regleta de entradas (alguna queda libre)
        p.circle(x, -300, 22)
    for k, x1 in enumerate((-300, -120, 60, 240)):                        # salidas de relé Q1 a Q4
        (_salida_transistor if p.t == "LOGO24T" else _salida_rele)(p, x1, 280, f"Q{k + 1}")
    _caja(p, -320, -210, -190, -170)                                      # SIEMENS
    _caja(p, -310, -110, -10, 120)                                        # pantalla
    _caja(p, 60, -205, 310, -145)                                         # ranura
    for x0, y0, x1, y1 in ((150, -120, 230, -60), (60, -50, 140, 10), (240, -50, 320, 10), (150, 30, 230, 90),
                           (60, 120, 140, 180), (240, 120, 320, 180)):    # teclas
        _caja(p, x0, y0, x1, y1)
    p.poly([(190, -112), (176, -76), (204, -76)])                         # flechas de las teclas
    p.poly([(75, -20), (95, -33), (95, -7)])
    p.poly([(305, -20), (285, -33), (285, -7)])
    p.poly([(176, 40), (204, 40), (190, 78)])
    if not p.c["label"]:                                                  # miniatura de la paleta: sin textos
        return
    for (x, _), nombre in zip(p.info["terms"][:10], term_names(p.c)[:10]):
        _texto(p, x, -340, nombre, 22)
    _texto(p, -255, -190, "SIEMENS", 22, "center", True)
    _texto(p, -170, -190, "LOGO!", 52, "w", True)
    _texto(p, 100, 150, "ESC", 18, "center", True)
    _texto(p, 280, 150, "OK", 18, "center", True)
    _pantalla(p)


def _pantalla(p):
    """Pantalla del LOGO! con el equipo alimentado y en simulación: un cuadradito por cada entrada (arriba, I1 a I8) y por cada
    salida (abajo, Q1 a Q4), relleno si está activa."""
    live = p.live
    if not live or not live.last.energized.get(p.c["id"]):
        return
    ent = live.last.dev_in.get(p.c["id"]) or (False,) * 8
    sal = live.dev_etapa.get(p.c["id"]) or (False,) * 4
    for estados, y0 in ((ent, -70), (sal, 30)):
        for k, on in enumerate(estados):
            x0 = -300 + 34 * k
            _caja(p, x0, y0, x0 + 22, y0 + 22, fill=p.base if on else WHITE)
    for k in range(8):
        _texto(p, -289 + 34 * k, -36, f"I{k + 1}", 14, "center", True)
    for k in range(4):
        _texto(p, -289 + 34 * k, 64, f"Q{k + 1}", 14, "center", True)


@symbol("LOGO_EXP", "LOGO_EXP24")
def _modulo_ampliacion(p):
    """Módulo de ampliación LOGO! DM8 230R (25 x 38 cuadrículas, de x = -260 a 240): regleta de L1, N y cuatro entradas arriba, un
    panel con el indicador RUN/STOP y, en simulación, un cuadradito por entrada (I9..I12) y por salida (Q5..Q8), y dos regletas
    de salidas de relé abajo."""
    _patillas(p, 380)
    p.poly([(-260, -380), (240, -380), (240, 380), (-260, 380)])
    for y in (-260, -220, 100, 240):
        p.line((-260, y), (240, y))
    for x in LOGO_EXP_X_ARRIBA:
        p.circle(x, -300, 22)
    _salida_rele(p, LOGO_EXP_X_ABAJO[0], 140, "Q5")
    _salida_rele(p, LOGO_EXP_X_ABAJO[2], 140, "Q6")
    _salida_rele(p, LOGO_EXP_X_ABAJO[4], 280, "Q7")
    _salida_rele(p, LOGO_EXP_X_ABAJO[6], 280, "Q8")
    _caja(p, -235, -195, -215, -175)                                      # indicador RUN/STOP
    _caja(p, 120, -200, 220, -150)
    if not p.c["label"]:                                                  # miniatura de la paleta: sin textos
        return
    for x, nombre in zip(LOGO_EXP_X_ARRIBA, term_names(p.c)[:6]):
        _texto(p, x, -340, nombre, 22)
    _texto(p, -205, -185, "RUN/STOP", 16, "w")
    live = p.live
    if not live:
        return
    mod = p.c
    ok = modulo_operativo(live, mod)                                      # alimentado y con CPU: las entradas y salidas funcionan
    ent = sal = (False,) * 4
    if ok:
        _caja(p, -235, -195, -215, -175, fill=p.base)                     # RUN
        ent = live.last.dev_in.get(mod["id"]) or (False,) * 4
        sal = live.dev_etapa.get(mod["id"]) or (False,) * 4
    for fila, y in ((0, -100), (1, 0)):
        for k in range(4):
            on = bool(ok and (ent if fila == 0 else sal)[k])
            x = LOGO_EXP_X_ARRIBA[k]
            _caja(p, x - 10, y, x + 10, y + 20, fill=p.base if on else WHITE)
            _texto(p, x, y + 38, f"I{k + 9}" if fila == 0 else f"Q{k + 5}", 16, "center", True)


@symbol("LOGO_AM2", "LOGO_AM2_EA")
def _modulo_salidas_analogicas(p):
    """Módulos de ampliación LOGO! AM2 AQ y AM2 (mismo cuerpo que el DM8): regleta de L+ M · L+ M arriba, el panel con el indicador RUN/STOP y,
    abajo, la regleta de la salidas (U1+, M1, I1, U2+, M2, I2) o de las entradas (I1, M1, U1, I2, M2, U2)."""
    _patillas(p, 380)
    p.poly([(-260, -380), (240, -380), (240, 380), (-260, 380)])
    for y in (-260, -220, 100, 240):
        p.line((-260, y), (240, y))
    for x in LOGO_EXP_X_ARRIBA:
        p.circle(x, -300, 22)
    for x in LOGO_AM2_X_ABAJO:
        p.circle(x, 280, 22)
    _caja(p, -235, -195, -215, -175)                                      # indicador RUN/STOP
    _caja(p, 120, -200, 220, -150)
    if not p.c["label"]:                                                  # miniatura de la paleta: sin textos
        return
    for x, nombre in zip(LOGO_AM2_X_ARRIBA, ("L+", "M", "L+", "M")):
        _texto(p, x, -340, nombre, 22)
    for x, nombre in zip(LOGO_AM2_X_ABAJO, term_names(p.c)[4:]):
        _texto(p, x, 330, nombre, 22)
    _texto(p, -205, -185, "RUN/STOP", 16, "w")
    if p.live and p.live.last.energized.get(p.c["id"]):
        _caja(p, -235, -195, -215, -175, fill=p.base)                     # RUN
    if p.live and modulo_operativo(p.live, p.c):
        if p.t == "LOGO_AM2":                                              # valores de AQ1 y AQ2 sobre sus bornas
            from devices.logo import _tension_aq
            for x, nombre in ((LOGO_AM2_X_ABAJO[0], "AQ1"), (LOGO_AM2_X_ABAJO[3], "AQ2")):
                _texto(p, x + 40, 160, nombre, 16)
                _texto(p, x + 40, 190, f"{_tension_aq(p.live, nombre):.2f} V", 16)
        else:                                                              # valores de sus dos AI (tensión en U1 y U2 respecto a su M)
            from catalogo import n_ai_cpu
            n = n_ai_cpu(cpu(p.live))                                      # se numeran a continuación de las de la CPU
            ai = list(p.live.last.ai.get(p.c["id"]) or [0.0, 0.0]) + [0.0, 0.0]
            for x, nombre, v in ((LOGO_AM2_X_ABAJO[2], f"AI{n + 1}", ai[0]), (LOGO_AM2_X_ABAJO[5], f"AI{n + 2}", ai[1])):
                _texto(p, x, 160, nombre, 16)
                _texto(p, x, 190, f"{v:.2f} V", 16)


# --- Diagrama de funciones -------------------------------------------------------------------------------------------------------------
def _valor_guardado(p):
    """Valor que guardó el elemento en el último ciclo (`ax`), o None (fuera de la simulación también)."""
    if p.live and p.live.dev_state:
        return next((s["tim"][p.c["id"]].get("ax") for s in p.live.dev_state.values() if p.c["id"] in s.get("tim", {})), None)
    return None


_LETRAS_ES = {"FD_IN": "I", "FD_TECLA": "C", "FD_LO": "lo", "FD_HI": "hi", "FD_MEM": "M", "FD_OUT": "Q", "FD_AIN": "AI", "FD_AOUT": "AQ"}
_NOMBRES_FIJOS = {"FD_LO": "Low", "FD_HI": "High"}


@symbol("FD_IN", "FD_TECLA", "FD_LO", "FD_HI", "FD_MEM", "FD_OUT", "FD_AIN", "FD_AOUT")
def _entrada_salida_funciones(p):
    """Entrada o salida del diagrama de funciones: una caja blanca de 3 por 4 cuadrículas con su tipo dentro (I, C, lo, hi, M, Q, AI, AQ),
    su nombre encima y la patilla de la señal (a la derecha en las entradas; las salidas tienen entrada a la izquierda y la señal sigue por
    la derecha). Las patillas son gruesas si la señal es analógica. Rojo si vale 1; simulando, una analógica lleva debajo su valor."""
    entrada = len(p.info["terms"]) == 1
    analogica = p.t in ("FD_AIN", "FD_AOUT")
    activo = bool(p.live and p.live.ladder_estado.get(p.c["id"]))
    x0, x1 = (-40, 20) if entrada else (-20, 40)
    grueso = p.lw * 3 if analogica else None
    for k, ((tx, _), (a, b)) in enumerate(zip(p.info["terms"], ((20, 40),) if entrada else ((-40, -20), (40, 60)))):
        p.line((a, 0), (b, 0), color=p.tcols[k], width=grueso)
    p.poly([(x0, -40), (x1, -40), (x1, 40), (x0, 40)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    p.text((x0 + x1) / 2, 0, _LETRAS_ES[p.t], 20, color=RED if activo else None)
    nombre = _NOMBRES_FIJOS.get(p.t) or p.c["label"]
    if nombre:
        p.text((x0 + x1) / 2, -52, nombre, 14)
    if analogica and p.live and p.live.dev_state:
        v = _valor_guardado(p)
        p.text((x0 + x1) / 2, 52, "--" if v is None else f"{round(v, 2):g}", 14)
    elif p.c.get("nom"):
        p.text((x0 + x1) / 2, 52, p.c["nom"], 14)


_SIMBOLO_PUERTA = {"AND": "&", "NAND": "&", "OR": "≥1", "NOR": "≥1", "XOR": "=1", "NOT": "1"}


@symbol("FD_AND", "FD_NAND", "FD_OR", "FD_NOR", "FD_XOR", "FD_NOT")
def _puerta_funciones(p):
    """Función lógica básica: caja blanca de 60 de ancho con «&», «≥1», «=1» o «1»; las negadas llevan un círculo en la salida. Rojo si
    la salida vale 1."""
    from catalogo import FD_PUERTAS
    nombre = FD_PUERTAS[p.t]
    activo = bool(p.live and p.live.ladder_estado.get(p.c["id"]))
    alto = 80 if len(p.info["terms"]) > 3 else 40
    for k, (_, ty) in enumerate(p.info["terms"][:-1]):
        p.line((-40, ty), (-20, ty), color=p.tcols[k])
    p.poly([(-20, -alto), (40, -alto), (40, alto), (-20, alto)], fill=LAMP_OFF if activo else WHITE, outline=RED if activo else None)
    p.text(10, -alto + 22, _SIMBOLO_PUERTA[nombre], 24, color=RED if activo else None)
    negada = nombre in ("NAND", "NOR", "NOT")
    if negada:
        p.circle(46, 0, 6)
    p.line((52 if negada else 40, 0), (60, 0), color=p.tcols[-1])


def _bloque_funciones(p):
    """Bloque del diagrama de funciones: el símbolo de su equivalente del diagrama de contactos y, a la derecha, la patilla de la salida."""
    from catalogo import FD_BASE
    from model import TYPES
    base = FD_BASE[p.t]
    tipo, comp, info = p.t, p.c, p.info
    p.t, p.c, p.info = base, dict(comp, type=base), TYPES[base]
    try:
        SYMBOLS[base](p)
    finally:
        p.t, p.c, p.info = tipo, comp, info
    analogica = bool(TYPES[base].get("ladder_analogico"))
    p.line((40, 0), (60, 0), color=p.tcols[-1], width=p.lw * 3 if analogica else None)


def _registra_bloques_funciones():
    from catalogo import FD_BASE
    for tipo in FD_BASE:
        if tipo not in _LETRAS_ES:
            SYMBOLS[tipo] = _bloque_funciones


_registra_bloques_funciones()
