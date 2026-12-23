"""Marco con referencias (letras arriba y abajo, números a los lados) y cajetín.

`build` devuelve líneas y textos en unidades del esquema, sin depender de tkinter, para
que lo usen igual el lienzo y la exportación a PDF/PNG.
"""

from export import _text_width

BAND = 20            # grosor de la banda de referencias (una cuadrícula)
BLOCK_H = 120        # alto del cajetín (seis cuadrículas)
# anchos de las seis columnas del cajetín, como fracción del ancho interior
COLS = [0.091, 0.091, 0.182, 0.218, 0.328, 0.090]
FRAME_W = 1.6
LINE_W = 1.2
LABEL = 18           # tamaño del texto de las etiquetas
VALUE = 18           # tamaño del texto de los datos
BAND_FONT = 9        # letras y números de las bandas del marco
BIG = 30            # tamaño del título del proyecto y de la entidad
GROW_L = 40          # la casilla de la entidad se ensancha 2 cuadrículas por la izquierda
GROW_R = 60          # y 3 por la derecha
PAD = 5              # sangría del texto dentro de cada celda

INFO_FIELDS = [
    ("title", "Título"),
    ("company", "Empresa"),
    ("author", "Autor"),
    ("verifier", "Verificador"),
    ("date_drawn", "Elaboración"),
    ("date_checked", "Comprobación"),
    ("version", "Versión"),
]


def fit(text, size, width):
    """Recorta el texto con «…» si no cabe en `width` (anchura media estimada)."""
    limit = width / 1.04                         # pequeño margen por si la fuente es algo más ancha
    if _text_width(text, size, "sans", False) <= limit:
        return text
    while text and _text_width(text + "…", size, "sans", False) > limit:
        text = text[:-1]
    return text.rstrip() + "…"


def build(w, h, ncols, nrows, info, sheet_name, num, total):          # num: None = sin número de hoja
    """Líneas [(x1, y1, x2, y2, grosor)] y textos [(x, y, texto, ancla, tamaño, negrita)]."""
    b = BAND
    lines, texts = [], []

    def rect(x0, y0, x1, y1, wd):
        lines.extend([(x0, y0, x1, y0, wd), (x1, y0, x1, y1, wd),
                      (x1, y1, x0, y1, wd), (x0, y1, x0, y0, wd)])

    rect(0, 0, w, h, FRAME_W)
    rect(b, b, w - b, h - b, FRAME_W)

    iw, ih = w - 2 * b, h - 2 * b
    cw, rh = iw / ncols, ih / nrows
    for i in range(ncols):
        if i:
            x = b + i * cw
            lines.append((x, 0, x, b, LINE_W))
            lines.append((x, h - b, x, h, LINE_W))
        letter = chr(ord("A") + i)
        texts.append((b + (i + 0.5) * cw, b / 2, letter, "center", BAND_FONT, False))
        texts.append((b + (i + 0.5) * cw, h - b / 2, letter, "center", BAND_FONT, False))
    for j in range(nrows):
        if j:
            y = b + j * rh
            lines.append((0, y, b, y, LINE_W))
            lines.append((w - b, y, w, y, LINE_W))
        texts.append((b / 2, b + (j + 0.5) * rh, str(j + 1), "center", BAND_FONT, False))
        texts.append((w - b / 2, b + (j + 0.5) * rh, str(j + 1), "center", BAND_FONT, False))

    # --- cajetín -------------------------------------------------------------
    x0, x1 = b, w - b
    y1 = h - b
    y0 = y1 - BLOCK_H
    bx = [x0]
    for f in COLS:
        bx.append(bx[-1] + f * iw)
    bx[-1] = x1
    bx[3] -= GROW_L                                               # entidad más ancha: las columnas
    bx[4] += GROW_R                                               # vecinas ceden ese espacio
    rh3 = BLOCK_H / 3.0
    split = y0 + 0.6 * BLOCK_H                                   # título / hoja y número
    lines.append((x0, y0, x1, y0, LINE_W))                       # borde superior
    for i in range(1, 5):                                        # separadores verticales
        lines.append((bx[i], y0, bx[i], y1, LINE_W))
    lines.append((bx[5], split, bx[5], y1, LINE_W))              # solo bajo la línea
    for r in (1, 2):                                             # filas del bloque izquierdo
        lines.append((x0, y0 + r * rh3, bx[3], y0 + r * rh3, LINE_W))
    lines.append((bx[4], split, x1, split, LINE_W))

    def yc(r):
        return y0 + (r + 0.5) * rh3

    def label(x, y, text):
        texts.append((x + PAD, y, text, "w", LABEL, False))

    def value(x, y, text, width, size=VALUE):
        if text:
            texts.append((x + PAD, y, fit(text, size, width - 2 * PAD), "w", size, False))

    wid = [bx[i + 1] - bx[i] for i in range(6)]
    if info.get("version"):
        value(bx[0], yc(0), "Versión: " + info["version"], wid[0], LABEL)
    label(bx[1], yc(0), "Fecha")
    label(bx[2], yc(0), "Nombre")
    label(bx[0], yc(1), "Dibujado")
    label(bx[0], yc(2), "Comprobado")
    value(bx[1], yc(1), info.get("date_drawn", ""), wid[1])
    value(bx[1], yc(2), info.get("date_checked", ""), wid[1])
    value(bx[2], yc(1), info.get("author", ""), wid[2])
    value(bx[2], yc(2), info.get("verifier", ""), wid[2])
    if info.get("company"):                                      # entidad centrada en su casilla
        texts.append(((bx[3] + bx[4]) / 2, (y0 + y1) / 2,
                      fit(info["company"], BIG, wid[3] - 2 * PAD), "center", BIG, False))
    value(bx[4], y0 + 0.3 * BLOCK_H, info.get("title", ""), x1 - bx[4], BIG)
    ylow = (split + y1) / 2
    value(bx[4], ylow, sheet_name, wid[4])
    if num is not None:                                          # las hojas fuera del índice dejan vacía esta casilla
        label(bx[5], ylow, "Hoja:")
        texts.append((bx[5] + wid[5] * 0.5, ylow, f"{num} de {total}", "w", VALUE, False))
    return lines, texts


def ref_cell(x, y, w, h, ncols, nrows):
    """Referencia del marco («F5») de un punto: columna con letra y fila con número."""
    iw, ih = w - 2 * BAND, h - 2 * BAND
    col = min(ncols - 1, max(0, int((x - BAND) / (iw / ncols))))
    row = min(nrows - 1, max(0, int((y - BAND) / (ih / nrows))))
    return "%s%d" % (chr(ord("A") + col), row + 1)
