"""Dibujo de los símbolos eléctricos.

Cada símbolo se dibuja en coordenadas locales (el origen es el punto de colocación y las
unidades son las del esquema) con un `Painter`, que se ocupa de girar, voltear, escalar y
pintar sobre el lienzo. Para añadir un componente nuevo basta con definirlo en
`model.TYPES` y registrar su función de dibujo con `@symbol("TIPO")` en el módulo de su familia
(`symbols/sym_*.py`); `symbols/symcore.py` tiene el `Painter` y las ayudas comunes.

Este módulo no depende de la ventana: `draw_component` recibe el lienzo (o un `Recorder`
al exportar) y la función que convierte coordenadas del esquema en coordenadas de lienzo."""
import math
from model import DISCONNECTORS, TIMED, TIMERS, TYPES, box_center, box_de, term_names, xform
from consts import BLUE, INK, RED, SLATE
from catalogo import SHOW_FIELDS
from .symcore import DESIGNATION_SHIFT, FONT, KIND_SYMBOLS, LABEL_ARRIBA, LABEL_LEFT, LABEL_SOBRE_CAJA, Painter, SYMBOLS, TEXT_PX, XREF_CENTRO, XREF_DERECHA, borne_inicial, first_borne
import devices  # noqa: F401  (registra los dispositivos reales)
from dispositivos import REGISTRO as DISP
from . import sym_cargas  # noqa: F401  (registra sus símbolos)
from . import sym_contactos  # noqa: F401  (registra sus símbolos)
from . import sym_dispositivos  # noqa: F401  (registra sus símbolos)
from . import sym_fuentes  # noqa: F401  (registra sus símbolos)
from . import sym_grafcet  # noqa: F401  (registra sus símbolos)
from .sym_grafcet import caja_condicion  # noqa: F401  (la usa el ratón)
from . import sym_logo  # noqa: F401  (registra sus símbolos)
from . import sym_motores  # noqa: F401  (registra sus símbolos)
from . import sym_neumatica  # noqa: F401  (registra sus símbolos)
from . import sym_pasivos  # noqa: F401  (registra sus símbolos)
from . import sym_proteccion  # noqa: F401  (registra sus símbolos)
from . import sym_sensores  # noqa: F401  (registra sus símbolos)


# ----------------------------------------------------- texto, nombres y selección --
def _timer_text(p):
    """Tiempo de un temporizador: programado al editar y «transcurrido/total» al simular."""
    c, t = p.c, p.t
    d, off = c.get("delay", 0.0), c.get("delay_off", 5.0)
    if t in DISP:                                           # dispositivo real: su propio tiempo (de sus diales)
        return DISP[t].texto(c, p.live)
    live = p.live
    if not live:
        if t == "FLASH":                                    # el intermitente no muestra el tiempo
            return ""                                       # configurado fuera de la simulación
        return f"{d:g}/{off:g} s" if t == "TONOFF" else f"{d:g} s"
    el, en = live.timer_el.get(c["id"], 0.0), bool(live.last.energized.get(c["id"]))
    if t == "TONOFF":
        total = off if live.tstate.get(c["id"]) else d
    elif t == "FLASH":
        total = d + off
        if en and total > 0:
            el %= total
            if el < d:
                total = d
            else:
                el, total = el - d, off
        else:
            el, total = 0.0, d
    else:
        total = d
    return f"{min(el, total):.1f}/{total:g} s"


def _info_lines(p, x, y, anchor, step_dir):
    """Datos que el usuario ha marcado para verse en el esquema (características, fabricante,
    referencia): en azul y con el tamaño de la hoja en las conexiones, uno por línea, empezando
    en (x, y) pantalla y alejándose de la designación en la dirección `step_dir` (+1 abajo)."""
    c = p.c
    lines = []
    for show, key, _ in SHOW_FIELDS:
        if c.get(show) and c.get(key):
            lines += [ln.strip() for ln in str(c[key]).split("\n") if ln.strip()]
    if not lines:
        return
    px = max(6, int((TEXT_PX - 4) * p.scale))
    step = (TEXT_PX - 4) * 1.2 * p.scale
    for i, ln in enumerate(lines):
        p.cv.create_text(x, y + step_dir * (TEXT_PX * 1.2 * p.scale + i * step), text=ln,
                         anchor=anchor, fill=BLUE, font=(FONT, px))


def texto_designacion(c, info):
    """Texto de la designación: la etiqueta y, en un bornero de una sola borna, su posición y su nivel («-X2:3» o «-X2:3.1»)."""
    text = c["label"]
    if text and info.get("borne_n") == 1:
        n = borne_inicial(c, info)
        if n is not None:
            text = f"{text}:{n}"                            # bornero de una sola borna: -X1:1
            nivel = str(c.get("nivel", "")).strip()
            if nivel:
                text = f"{text}.{nivel}"                    # con nivel: -X1:1.2
    return text


def caja_etiqueta_borne(c):
    """Rectángulo (x0, y0, x1, y1) que ocupa la designación de un bornero (para poder seleccionarlo haciendo clic en ella), o None."""
    info = TYPES[c["type"]]
    text = texto_designacion(c, info)
    if not text or info["kind"] not in ("pass", "source"):
        return None
    rot, flip = c.get("rot", 0), c.get("flip", 0)
    if info["kind"] == "pass" or (info.get("phases") and not info.get("earth")):
        x0 = (info["terms"] or [(info["circles"][0], 0)])[0][0]
        rx, ry = xform(x0 - 22, 0, rot, flip)
        lx, ly = c["x"] + rx, c["y"] + ry
        anchor = "e" if rx < 0 or (rx == 0 and rot == 0) else "w"
        if abs(ry) > abs(rx):
            anchor = "s" if ry < 0 else "n"
    else:
        lx, ly = c["x"], c["y"] + (-10 if rot == 0 else 10)
        anchor = "s" if rot == 0 else "n"
    w, h = len(text) * 11 + 8, TEXT_PX + 8
    if anchor == "e":
        return lx - w, ly - h / 2, lx + 4, ly + h / 2
    if anchor == "w":
        return lx - 4, ly - h / 2, lx + w, ly + h / 2
    if anchor == "s":
        return lx - w / 2, ly - h, lx + w / 2, ly + 4
    return lx - w / 2, ly - 4, lx + w / 2, ly + h


def _designation(p):
    """Designación del componente (-K1...) y su posición."""
    c, info, rot, flip = p.c, p.info, p.rot, p.flip
    text = texto_designacion(c, info)
    bw, _ = info["box"]
    dx, dy = DESIGNATION_SHIFT.get(p.t, (0, 0))             # desplazamiento propio de algunos símbolos
    if rot % 2 == 0:                                        # a la izquierda del símbolo
        lext = LABEL_LEFT.get(p.t, bw + 8)
        lx, ly = p._w2s(c["x"] - lext + dx, c["y"] + dy)
        anchor = "e"
    else:
        lx, ly = p._w2s(c["x"] + dx, c["y"] - bw - 8 + dy)
        anchor = "s"
    legacy = p.kind == "source" and not info.get("phases")
    if p.kind == "pass" or (p.kind == "source" and info.get("phases") and not info.get("earth")):
        x0 = (info["terms"] or [(info["circles"][0], 0)])[0][0]                            # a la izquierda del primer círculo
        rx, ry = xform(x0 - 22, 0, rot, flip)
        lx, ly = p._w2s(c["x"] + rx, c["y"] + ry)
        anchor = "e" if rx < 0 or (rx == 0 and rot == 0) else "w"
        if abs(ry) > abs(rx):
            anchor = "s" if ry < 0 else "n"
    elif p.kind == "source":
        lx, ly = p._w2s(c["x"], c["y"] + (-10 if rot == 0 else 10))
        anchor = "s" if rot == 0 else "n"
    size = 9 if legacy else TEXT_PX
    font = (FONT, max(6, int(size * p.scale)))
    color = p.base if not p.live else INK
    if p.t in LABEL_ARRIBA and rot % 2 == 0:               # PLC y módulo: la designación sobre la caja, a la altura de su borde izquierdo
        if c["label"]:
            lx, ly = p._w2s(c["x"] - LABEL_ARRIBA[p.t], c["y"] - 386)      # justo sobre la línea superior de la caja
            p.cv.create_text(lx, ly, text=text, anchor="sw", fill=color, font=font)
            _info_lines(p, lx, ly - 2 * TEXT_PX * p.scale, "w", -1)
        return
    if p.t in TIMERS or p.t in TIMED:      # designación junto al símbolo y, debajo, el tiempo
        if not c["label"]:
            return                         # miniatura del panel: sin textos
        extra = _timer_text(p) if p.t in TIMERS else ""
        if rot % 2 == 0 and p.t in LABEL_SOBRE_CAJA:
            bx, bh = LABEL_SOBRE_CAJA[p.t]                   # la designación sobre el borde izquierdo de la caja y el texto bajo ella
            lx, ly = p._w2s(c["x"] + bx, c["y"] - bh - 6)
            p.cv.create_text(lx, ly, text=text, anchor="sw", fill=color, font=font)
            if extra:
                tx, ty = p._w2s(c["x"] + bx, c["y"] + bh + 6)
                for i, fila in enumerate(extra.split("\n")):
                    p.cv.create_text(tx, ty + i * TEXT_PX * 1.2 * p.scale, text=fila, anchor="nw", fill=color, font=font)
            return
        if rot % 2 == 0:
            lext = LABEL_LEFT[p.t]
            lx, ly = p._w2s(c["x"] - lext, c["y"] - (11 if extra else 0))
            p.cv.create_text(lx, ly, text=text, anchor="e", fill=color, font=font)
            if extra:
                tx, ty = p._w2s(c["x"] - lext, c["y"] + 11)
                filas_txt = extra.split("\n")                    # varias filas (E5CN): la primera no se mueve, las demás bajan
                for i, fila in enumerate(filas_txt):
                    p.cv.create_text(tx, ty + i * TEXT_PX * 1.2 * p.scale, text=fila, anchor="e", fill=color, font=font)
                _info_lines(p, tx, ty + (len(filas_txt) - 1) * TEXT_PX * 1.2 * p.scale, "e", 1)
            else:
                _info_lines(p, lx, ly, "e", 1)
        else:
            p.cv.create_text(lx, ly, text=text, anchor=anchor, fill=color, font=font)
            if extra:
                tx, ty = p._w2s(c["x"], c["y"] + bw + 8)
                p.cv.create_text(tx, ty, text=extra, anchor="n", fill=color, font=font)
        return
    p.cv.create_text(lx, ly, text=text, anchor=anchor, fill=color, font=font)
    if text:                                    # a la izquierda: debajo; girado: hacia arriba
        _info_lines(p, lx, ly, anchor, 1 if anchor in ("e", "w", "n") else -1)


def _terminal_names(p):
    """Nombres de los terminales, a la derecha de cada patilla."""
    if p.kind == "source" or p.info.get("own_names"):
        return
    if p.kind == "motor" and p.c.get("id") == -1:        # miniatura del panel: motores sin nombres
        return
    info, t = p.info, p.t
    font = (FONT, max(6, int(TEXT_PX * p.scale)))
    for i, ((tx, ty), nm) in enumerate(zip(info["terms"], term_names(p.c))):
        if not nm:
            continue
        qy, ddx, ddy = (ty - 5 if ty > 0 else ty + 5), 1, 0     # a la derecha de la patilla
        if p.kind == "motor":   # arriba centrado sobre la patilla, abajo a su derecha
            qy, ddx, ddy = (ty - 1, 0, -1) if ty < 0 else (ty + 5, 1, 0)
            if ty < 0:
                tx += 20                     # un espacio a la derecha, para no cruzarse con los cables
        elif p.kind == "detector" and i == 2:     # salida S: encima del cable, no al lado
            qy, ddx, ddy = ty - 1, 0, -1
            tx -= 12
        if t in ("BR1", "BR3", "PSU1", "PSU3") and nm == "PE":
            qy -= 40                         # puentes rectificadores y fuentes: el PE sube dos espacios de rejilla
        off = 4                              # separación entre la patilla y el texto
        if t in ("PB_NC", "CONT_NC", "LS_NC", "PEDAL_NC", "KEY_NC") and ty < 0:
            off = 10                         # evita el trazo del contacto NC
        px, py = p.P(tx, qy)
        rx, ry, anc = p.direction(ddx, ddy)
        px, py = px + rx * off * p.scale, py + ry * off * p.scale
        p.cv.create_text(px, py, text=nm, anchor=anc, font=font,
                         fill=p.base if not p.live else SLATE)


def _selection_box(p, color):
    bw, bh = box_de(p.c)
    hw, hh = (bh, bw) if p.rot % 2 else (bw, bh)
    cx, cy = box_center(p.c)
    x1, y1 = p._w2s(cx - hw - 6, cy - hh - 2)
    x2, y2 = p._w2s(cx + hw + 6, cy + hh + 2)
    p.cv.create_rectangle(x1, y1, x2, y2, outline=color, dash=(3, 3))


def _generic(p):
    """Dibujo de reserva para un tipo sin función propia: patillas y una caja."""
    for i, (tx, ty) in enumerate(p.info["terms"]):
        p.line((tx, ty), (tx, ty // 2), color=p.tcols[i])
    bw, bh = p.info["box"]
    p.poly([(-bw // 2, -bh // 2), (bw // 2, -bh // 2), (bw // 2, bh // 2), (-bw // 2, bh // 2)])


XREF_BAJA = {"H7CC": 20}           # tablas que empiezan una cuadrícula más abajo (el H7CC tiene bornas abajo)
XREF_FILA = 30                      # alto de cada fila de la tabla de referencias cruzadas


def xref_origen(c):
    """Dónde está la línea vertical de la tabla de referencias de un componente y su borde superior (coordenadas del esquema): su sitio por omisión
    —bajo la bobina o ajustada al controlador o temporizador— más lo que el usuario la haya movido (`xref_off`)."""
    cx, y0 = c["x"], c["y"] + 100 + XREF_BAJA.get(c["type"], 0)
    sin_girar = not c.get("rot", 0) % 4 and not c.get("flip", 0)
    if c["type"] in XREF_DERECHA and sin_girar:                   # controladores y temporizadores multifunción: la tabla, ajustada a la derecha del símbolo
        ancho = max((len(f[1]) for f in c.get("xref", ())), default=0) * 7.5      # lo que ocupan los textos de hoja y zona, a la derecha de la línea
        cx += XREF_DERECHA[c["type"]] - 16 - ancho
    elif c["type"] in XREF_CENTRO and sin_girar:
        cx += XREF_CENTRO[c["type"]]                              # la línea de la tabla, a la mitad del cuerpo
    dx, dy = c.get("xref_off") or (0, 0)
    return cx + dx, y0 + dy


def xref_caja(c):
    """Rectángulo (x0, y0, x1, y1) que ocupa la tabla de referencias de un componente, o None si no la tiene."""
    filas = c.get("xref")
    if not filas:
        return None
    cx, y0 = xref_origen(c)
    izq = max((len(f[2]) for f in filas if len(f) > 2), default=0) * 6.5       # los números de los terminales, a la izquierda del símbolo
    der = max(len(f[1]) for f in filas) * 7.5
    return (cx - max(44, 46 + izq), y0, cx + 8 + der, y0 + XREF_FILA * len(filas))


def _referencias(p):
    """Tabla de referencias cruzadas bajo una bobina (`xref`, ver referencias.py): una línea vertical a la altura de la bobina y, a cada
    lado, el símbolo del contacto (NA o NC) y la hoja y zona donde está («1.C2»). Siempre hacia abajo, sin girar con el componente."""
    cx, y0 = xref_origen(p.c)
    fila = XREF_FILA
    def pt(x, y):
        return p._w2s(cx + x, y0 + y)
    def raya(x1, y1, x2, y2):
        cv_x1, cv_y1 = pt(x1, y1)
        cv_x2, cv_y2 = pt(x2, y2)
        p.cv.create_line(cv_x1, cv_y1, cv_x2, cv_y2, fill=p.base, width=p.lw)
    filas = p.c["xref"]
    raya(0, 0, 0, fila * len(filas))
    for k, (simbolo, texto, *resto) in enumerate(filas):          # los proyectos antiguos no guardaban los bornes
        y = fila * k + fila / 2
        if resto and resto[0]:                                 # números de los terminales, a la izquierda del símbolo
            bx, by = pt(-46, y + 2)
            p.cv.create_text(bx, by, text=resto[0], anchor="e", fill=p.base, font=("Segoe UI", -max(5, int(round(12 * p.scale)))))
        if simbolo == "NC":                                    # cuchilla casi horizontal (10°) que apoya en un tope que baja hasta la patilla
            subida = 20 * math.tan(math.radians(10))
            raya(-40, y + 6, -32, y + 6)
            raya(-32, y + 6, -12, y + 6 - subida)
            raya(-12, y + 6 - subida, -12, y + 6)
            raya(-12, y + 6, -4, y + 6)                        # acaba donde el NA
        elif simbolo == "CO":                                  # conmutado: cuchilla poco inclinada desde la patilla izquierda, más alta, hasta la patilla de arriba
            raya(-40, y, -32, y)
            raya(-32, y, -12, y - 7.5)
            raya(-12, y - 7.5, -4, y - 7.5)                    # contacto de arriba
            raya(-12, y + 6, -4, y + 6)                        # contacto de abajo
        else:                                                  # NA: cuchilla inclinada y patillas
            raya(-40, y + 6, -32, y + 6)
            raya(-12, y + 6, -4, y + 6)
            raya(-32, y + 6, -14, y - 10)
            if simbolo == "NAP":                               # contacto de potencia: la patilla derecha, más larga, lleva un arco encima
                raya(-4, y + 6, -1, y + 6)
                pts = [pt(-7.5 + 3 * math.cos(math.pi * i / 12), y + 6 - 4 * math.sin(math.pi * i / 12)) for i in range(13)]
                p.cv.create_line(*[v for q in pts for v in q], fill=p.base, width=p.lw)
        px, py = pt(8, y)
        p.cv.create_text(px, py, text=texto, anchor="w", fill=p.base, font=("Segoe UI", -max(5, int(round(14 * p.scale)))))


def draw_component(cv, comp, *, w2s, scale, base, sel_color, sim=None, cur=0,
                   pot_color=None, selected=False, ghost=False):
    """Dibuja un componente completo: símbolo, designación, nombres de terminal y selección."""
    p = Painter(cv, comp, w2s, scale, base, sim=sim, cur=cur, pot_color=pot_color,
                ghost=ghost, selected=selected)
    p.pot_color = pot_color
    if p.tripped and p.t in DISCONNECTORS and not selected:
        p.base = RED                # sin cuerpo que rellenar: sus líneas pasan a rojo
    draw = SYMBOLS.get(p.t) or KIND_SYMBOLS.get(p.kind) or _generic
    draw(p)
    if p.kind != "conn" and not (p.info.get("ladder") or p.info.get("ladder_timer") or p.info.get("fd") or p.info.get("grafcet")):    # las conexiones y los elementos del programa dibujan su propio nombre
        _designation(p)
    _terminal_names(p)
    if comp.get("xref") and not ghost:
        _referencias(p)
    if selected and not ghost:
        _selection_box(p, sel_color)
