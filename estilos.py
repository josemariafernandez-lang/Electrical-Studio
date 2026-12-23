"""Estilos de las anotaciones (texto, línea, rectángulo, círculo) y paleta de colores."""

# Colores básicos de Paint de Microsoft (dos filas de diez).
PAINT_COLORS = [
    "#000000", "#7F7F7F", "#880015", "#ED1C24", "#FF7F27",
    "#FFF200", "#22B14C", "#00A2E8", "#3F48CC", "#A349A4",
    "#FFFFFF", "#C3C3C3", "#B97A57", "#FFAEC9", "#FFC90E",
    "#EFE4B0", "#B5E61D", "#99D9EA", "#7092BE", "#C8BFE7",
]
CUSTOM_SLOTS = 10
SHAPE_WIDTHS = [1, 2, 3, 4, 6, 8]
LEGACY_COLOR = "#455a64"          # color de las anotaciones creadas antes de poder elegirlo
DEFAULT_FAMILY = "Segoe UI"

# Estilo de cada herramienta al arrancar. fill=None significa transparente.
DEFAULT_STYLES = {
    "line": dict(color="#000000", width=2, dashed=False),
    "rect": dict(color="#000000", width=2, fill=None, dashed=False),
    "circle": dict(color="#000000", width=2, fill=None, dashed=False),
    "text": dict(color="#000000", bold=False, italic=False, underline=False,
                 family=DEFAULT_FAMILY, align="left"),
}


def font_spec(s, px):
    """Fuente de tkinter (familia, tamaño en píxeles negativo, estilos...) de un texto."""
    spec = [s.get("family") or DEFAULT_FAMILY, -abs(int(px))]
    for key in ("bold", "italic", "underline"):
        if s.get(key):
            spec.append("bold" if key == "bold" else ("italic" if key == "italic" else "underline"))
    return tuple(spec)


_FONTS = {}


def _line_measure(s):
    """Función texto -> ancho (unidades del esquema) con la fuente del texto `s`.
    Usa tkinter si se puede y, si no, los anchos de Helvetica (pruebas sin pantalla)."""
    size = s.get("size", 14)
    try:
        from tkinter import font as tkfont
        key = (s.get("family") or DEFAULT_FAMILY, bool(s.get("bold")), bool(s.get("italic")))
        f = _FONTS.get(key)
        if f is None:
            f = _FONTS[key] = tkfont.Font(**dict(zip(("family", "weight", "slant"), (
                key[0], "bold" if key[1] else "normal", "italic" if key[2] else "roman"))), size=-100)
        if not isinstance(f.measure("x"), (int, float)):   # falla pronto si no hay Tk
            raise TypeError
        return lambda text: f.measure(text) * size / 100.0
    except Exception:
        from export import _text_width
        return lambda text: _text_width(text or " ", size, "sans", s.get("bold"))


MAX_AUTO_SPACES = 40       # ancho máximo (en espacios) de un texto sin ancho fijado
LINE_HEIGHT = 1.3          # altura de una línea de texto, en tamaños de letra
TEXT_ALIGNS = (("left", "Izquierda"), ("center", "Centro"), ("right", "Derecha"),
               ("justify", "Justificado"))


_LAYOUTS = {}              # caché de repartos de texto (se vuelve a pedir en cada redibujado y cada clic)


def layout_text(s):
    """Reparte un texto en líneas. El texto se ajusta por palabras al ancho de caja (`w`) o, si no lo
    tiene, a 40 espacios. Devuelve lines [(texto, ancho, se_justifica)], w (ancho de la caja),
    lh (alto de línea), h (alto total), align y words (anchos de cada palabra de las líneas que
    se justifican, o None). El resultado se guarda en caché: no debe modificarse."""
    key = (s.get("text"), s.get("size", 14), s.get("family"), bool(s.get("bold")),
           bool(s.get("italic")), s.get("w") or 0, s.get("align"))
    lay = _LAYOUTS.get(key)
    if lay is not None:
        return lay
    size = s.get("size", 14)
    measure = _line_measure(s)
    fixed = s.get("w") or 0
    space = measure(" ")
    box = fixed or MAX_AUTO_SPACES * space             # sin ancho fijado: como mucho 40 espacios
    wcache = {}

    def wword(word):
        v = wcache.get(word)
        if v is None:
            v = wcache[word] = measure(word)
        return v

    lines = []                                         # (texto, ancho, se_justifica, palabras)
    for para in (s.get("text") or " ").split("\n"):
        cur, cur_w, cur_words = "", 0.0, []
        for word in para.split(" "):
            ww = wword(word)
            if cur_words:
                if cur_w + space + ww > box:           # línea cortada por el ancho: se justifica
                    lines.append((cur, cur_w, True, cur_words))
                    cur, cur_w, cur_words = word, ww, [ww]
                    continue
                cur, cur_w = cur + " " + word, cur_w + space + ww
            else:
                cur, cur_w = word, ww
            cur_words.append(ww)
        lines.append((cur, cur_w, False, None))        # la última línea de un párrafo no se justifica
    lh = size * LINE_HEIGHT
    lay = dict(lines=[(t, w, j) for t, w, j, _ in lines], words=[ws for *_, ws in lines],
               w=fixed or max([w for _, w, _, _ in lines] + [1]), lh=lh, h=lh * len(lines),
               align=s.get("align") or "left", measure=measure)
    if len(_LAYOUTS) >= 400:
        _LAYOUTS.clear()
    _LAYOUTS[key] = lay
    return lay


def measure_text(s):
    """Ancho real de un texto (con el límite por omisión de 40 espacios)."""
    return layout_text(dict(s, w=None))["w"]


def resolved(shape):
    """Estilo efectivo de una anotación (rellena con los valores por omisión)."""
    base = dict(DEFAULT_STYLES[shape["kind"]])
    for k in base:
        if k in shape:
            base[k] = shape[k]
    if "color" not in shape:
        base["color"] = LEGACY_COLOR
    return base
