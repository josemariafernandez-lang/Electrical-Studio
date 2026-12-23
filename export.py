"""Exportación de hojas a PDF (vectorial) y PNG, sin dependencias externas.

El dibujo del esquema se "graba" con un lienzo falso (`Recorder`) que acepta las
mismas llamadas que el Canvas de tkinter y guarda las primitivas. Después:
  - `write_pdf` las escribe como gráficos vectoriales (texto en Helvetica);
  - `write_png` las rasteriza con un pequeño motor propio (con suavizado) y
    escribe el PNG con zlib. El texto usa una fuente de trazos simple en
    mayúsculas, suficiente para etiquetas.
"""
import math
import struct
import unicodedata
import zlib



# ------------------------------------------------------------------ colores --
_NAMES = {"white": (255, 255, 255), "black": (0, 0, 0)}


def parse_color(c):
    """'#rgb', '#rrggbb' o nombre -> (r, g, b); '' -> None."""
    if not c:
        return None
    c = str(c)
    if c in _NAMES:
        return _NAMES[c]
    if c.startswith("#"):
        h = c[1:]
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        if len(h) == 6:
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (0, 0, 0)


def _pdf_family(name):
    """Familia PDF estándar más parecida: 'serif', 'mono' o 'sans'."""
    n = str(name).lower()
    if any(k in n for k in ("courier", "consolas", "mono", "console", "typewriter")):
        return "mono"
    if any(k in n for k in ("times", "georgia", "serif", "garamond", "cambria", "book",
                            "palatino", "century")) and "sans" not in n:
        return "serif"
    return "sans"


# Anchos de Helvetica (milésimas de em) para centrar y alinear bien el texto en el PDF.
_HELV = {" ": 278, "-": 333, ".": 278, ",": 278, "(": 333, ")": 333, ">": 584, "<": 584, "=": 584,
         "+": 584, "/": 278, ":": 278, "%": 889, "_": 556, "'": 191, "*": 389, "!": 278}
for _ch in "0123456789":
    _HELV[_ch] = 556
_HELV.update(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                 (667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667,
                  611, 722, 667, 944, 667, 667, 611)))
_HELV.update(zip("abcdefghijklmnopqrstuvwxyz",
                 (556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500,
                  278, 556, 500, 722, 500, 500, 500)))
_HELV_B = dict(_HELV)
_HELV_B.update(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                   (722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778, 667, 778, 722, 667,
                    611, 722, 667, 944, 667, 667, 611)))
_HELV_B.update(zip("abcdefghijklmnopqrstuvwxyz",
                   (556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556,
                    333, 611, 556, 778, 556, 556, 500)))


def _text_width(text, size, fam, bold):
    """Ancho aproximado del texto en la misma unidad que `size`."""
    if fam == "mono":
        return len(text) * size * 0.6
    if fam == "serif":
        return len(text) * size * 0.5 * (1.05 if bold else 1.0)
    table = _HELV_B if bold else _HELV
    return sum(table.get(ch, 556) for ch in text) * size / 1000.0


def _font_px(font):
    """Tamaño en píxeles de una fuente tkinter: negativo = píxeles, positivo = puntos."""
    try:
        size = font[1]
    except (TypeError, IndexError):
        return 12.0
    return float(-size) if size < 0 else size * 96.0 / 72.0


# ---------------------------------------------------------------- grabadora --
class Recorder:
    """Lienzo falso: guarda las primitivas que dibuja la aplicación."""

    def __init__(self):
        self.items = []

    def create_line(self, *pts, fill="black", width=1, dash=None, **k):
        if len(pts) == 1:
            pts = tuple(pts[0])
        self.items.append(dict(k="line", pts=list(pts), color=parse_color(fill),
                               w=float(width), dash=dash))

    def create_polygon(self, *pts, fill="", outline="", width=1, **k):
        self.items.append(dict(k="poly", pts=list(pts), fill=parse_color(fill),
                               color=parse_color(outline), w=float(width), dash=None))

    def create_rectangle(self, x1, y1, x2, y2, fill="", outline="black", width=1,
                         dash=None, **k):
        self.items.append(dict(k="poly", pts=[x1, y1, x2, y1, x2, y2, x1, y2],
                               fill=parse_color(fill), color=parse_color(outline),
                               w=float(width), dash=dash))

    def create_oval(self, x1, y1, x2, y2, fill="", outline="black", width=1,
                    dash=None, **k):
        self.items.append(dict(k="oval", pts=[x1, y1, x2, y2], fill=parse_color(fill),
                               color=parse_color(outline), w=float(width), dash=dash))

    def create_text(self, x, y, text="", anchor="center", fill="black", font=None, **k):
        styles = set(font[2:]) if font and len(font) > 2 else set()
        family = font[0] if font else ""
        self.items.append(dict(k="text", pts=[x, y], text=str(text), anchor=anchor, width=k.get("width"),
                               color=parse_color(fill) or (0, 0, 0), size=_font_px(font),
                               family=_pdf_family(family), bold="bold" in styles,
                               italic="italic" in styles, underline="underline" in styles))

    def create_rgba(self, x1, y1, x2, y2, src):
        """Imagen incrustada: src = (ancho, alto, bytes RGBA) estirada al rectángulo."""
        self.items.append(dict(k="image", pts=[x1, y1, x2, y2], src=src, w=0.0))


def _ascii(text):
    t = unicodedata.normalize("NFKD", text.replace("–", "-").replace("−", "-").replace("—", "-"))
    return "".join(ch for ch in t if not unicodedata.combining(ch))


# ---------------------------------------------------------------------- PDF --
PDF_K = 0.5          # puntos PDF por píxel grabado


def _pdf_text(s):
    b = s.encode("cp1252", "replace")
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _rgb(c, stroke):
    r, g, b = (v / 255.0 for v in c)
    return "%.3f %.3f %.3f %s\n" % (r, g, b, "RG" if stroke else "rg")


class _Pagina:
    """Coordenadas de una página del PDF: del dibujo (px grabados, origen arriba a la izquierda) a puntos del PDF (origen abajo)."""

    def __init__(self, lay):
        self.k = lay["k"]                                      # pt por px grabado
        self.ox, self.oy, self.ph = lay["ox"], lay["oy"], lay["page_h"]

    def X(self, v):
        return self.ox + v * self.k

    def Y(self, v):
        return self.ph - (self.oy + v * self.k)

    def path(self, pts, close):
        s = "%.2f %.2f m\n" % (self.X(pts[0]), self.Y(pts[1]))
        for i in range(2, len(pts), 2):
            s += "%.2f %.2f l\n" % (self.X(pts[i]), self.Y(pts[i + 1]))
        return s + ("h\n" if close else "")


def _pdf_imagen(pg, it, image_name):
    """Imagen colocada en su recuadro (nada si la página no lleva imágenes)."""
    if image_name is None:
        return ""
    x1, y1, x2, y2 = it["pts"]
    xa, xb = min(x1, x2), max(x1, x2)
    ya, yb = min(y1, y2), max(y1, y2)
    return "q %.3f 0 0 %.3f %.3f %.3f cm /%s Do Q\n" % (
        (xb - xa) * pg.k, (yb - ya) * pg.k, pg.X(xa), pg.Y(yb), image_name(it["src"]))


def _pdf_texto(pg, it):
    """Texto con su fuente, color y subrayado; si es más ancho que en pantalla se comprime para que quede donde se ve en el editor."""
    k = pg.k
    out = []
    x, y = it["pts"]
    size = it["size"]
    text = it["text"]
    fam = it.get("family", "sans")
    wd = _text_width(text, size, fam, it.get("bold"))
    tz = 100.0
    if it.get("width") and wd > it["width"] * 1.002:     # la letra del PDF es más ancha que la
        tz = 100.0 * it["width"] / wd                    # de pantalla: se comprime para que
        wd = it["width"]                                 # el texto quede donde se ve en el editor
    a = "" if it["anchor"] == "center" else it["anchor"]     # «center» contiene «n» y «e»
    x0 = x if "w" in a else (x - wd if "e" in a else x - wd / 2)
    base = y + size * 0.35 if not ("n" in a or "s" in a) else (
        y + size * 0.85 if "n" in a else y - size * 0.15)
    out.append(_rgb(it["color"], False))
    res = "F%d" % (1 + 4 * ("sans", "serif", "mono").index(fam)
                   + (1 if it.get("bold") else 0) + (2 if it.get("italic") else 0))
    out.append("BT /%s %.2f Tf %.2f Tz %.2f %.2f Td (%s) Tj ET\n" % (
        res, size * k, tz, pg.X(x0), pg.Y(base), _pdf_text(text).decode("latin-1")))
    if it.get("underline"):
        out.append(_rgb(it["color"], True))
        out.append("%.2f w\n%.2f %.2f m %.2f %.2f l S\n" % (
            max(0.5, size * k / 14.0), pg.X(x0), pg.Y(base + size * 0.12),
            pg.X(x0 + wd), pg.Y(base + size * 0.12)))
    return "".join(out)


def _pdf_ovalo(pg, it):
    """Trazado de un óvalo con cuatro curvas de Bézier."""
    x1, y1, x2, y2 = it["pts"]
    cx, cy, rx, ry = (x1 + x2) / 2, (y1 + y2) / 2, abs(x2 - x1) / 2, abs(y2 - y1) / 2
    m = 0.5522847498
    P = [(cx + rx, cy), (cx + rx, cy + m * ry), (cx + m * rx, cy + ry), (cx, cy + ry),
         (cx - m * rx, cy + ry), (cx - rx, cy + m * ry), (cx - rx, cy),
         (cx - rx, cy - m * ry), (cx - m * rx, cy - ry), (cx, cy - ry),
         (cx + m * rx, cy - ry), (cx + rx, cy - m * ry), (cx + rx, cy)]
    body = "%.2f %.2f m\n" % (pg.X(P[0][0]), pg.Y(P[0][1]))
    for i in range(1, 13, 3):
        body += "%.2f %.2f %.2f %.2f %.2f %.2f c\n" % (
            pg.X(P[i][0]), pg.Y(P[i][1]), pg.X(P[i + 1][0]), pg.Y(P[i + 1][1]),
            pg.X(P[i + 2][0]), pg.Y(P[i + 2][1]))
    return body + "h\n"


def _pdf_forma(pg, it):
    """Línea, polígono, rectángulo u óvalo, con su relleno, contorno, grosor y trazo (vacío si no se ve nada)."""
    kind = it["k"]
    fill, col, w = it.get("fill"), it.get("color"), it["w"]
    body = _pdf_ovalo(pg, it) if kind == "oval" else pg.path(it["pts"], kind == "poly")
    op = None
    if fill and col:
        op = "B"
    elif fill:
        op = "f"
    elif col or kind == "line":
        op = "S"
    if op is None:
        return ""
    out = []
    if fill:
        out.append(_rgb(fill, False))
    if col is not None:
        out.append(_rgb(col, True))
    out.append("%.2f w 1 J 1 j\n" % (max(w, 0.5) * pg.k))
    d = it.get("dash")
    out.append("[%s] 0 d\n" % " ".join("%.1f" % (v * pg.k * 2) for v in d) if d else "[] 0 d\n")
    out.append(body + op + "\n")
    return "".join(out)


def _page_stream(items, lay, image_name=None):
    """Contenido de una página. lay: k (pt por px grabado), ox/oy (origen en pt desde
    arriba a la izquierda), page_h (alto en pt) y frame opcional (x, y, ancho, alto en
    px grabados) que recorta el dibujo."""
    pg = _Pagina(lay)
    out = []
    if lay.get("frame"):
        fx, fy, fw, fh = lay["frame"]
        out.append("%.2f %.2f %.2f %.2f re W n\n" % (pg.X(fx), pg.Y(fy + fh), fw * pg.k, fh * pg.k))
    for it in items:
        kind = it["k"]
        if kind == "image":
            out.append(_pdf_imagen(pg, it, image_name))
        elif kind == "rings":
            body = "".join(pg.path([v for xy in ring for v in xy], True) for ring in it["rings"])
            out.append(_rgb(it["fill"], False) + body + "f*\n")
        elif kind == "text":
            out.append(_pdf_texto(pg, it))
        else:
            out.append(_pdf_forma(pg, it))
    return "".join(out).encode("latin-1", "replace")


def write_pdf(path, pages):
    """pages: lista de páginas, una por hoja del proyecto. Cada una es (items, ancho_px,
    alto_px) —página ajustada al dibujo— o un dict con items, page (ancho, alto en pt),
    k, ox, oy y frame, para un tamaño de papel fijo."""
    objs = []          # cuerpos de objetos (bytes); el nº de objeto = índice + 1

    def add(b):
        objs.append(b)
        return len(objs)

    add(b"")                                   # 1: catálogo (se rellena luego)
    add(b"")                                   # 2: árbol de páginas
    base_fonts = ["Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique",
                  "Times-Roman", "Times-Bold", "Times-Italic", "Times-BoldItalic",
                  "Courier", "Courier-Bold", "Courier-Oblique", "Courier-BoldOblique"]
    font_ids = [add(("<< /Type /Font /Subtype /Type1 /BaseFont /%s "
                     "/Encoding /WinAnsiEncoding >>" % n).encode()) for n in base_fonts]
    fonts = " ".join("/F%d %d 0 R" % (i + 1, fid) for i, fid in enumerate(font_ids))
    kids = []
    img_ids = {}
    for pg in pages:
        if isinstance(pg, dict):
            items = pg["items"]
            pw, phh = pg["page"]
            lay = dict(k=pg["k"], ox=pg["ox"], oy=pg["oy"], page_h=phh, frame=pg.get("frame"))
        else:
            items, W, H = pg
            pw, phh = W * PDF_K, H * PDF_K
            lay = dict(k=PDF_K, ox=0, oy=0, page_h=phh)
        xobjs = {}

        def image_name(src, xobjs=xobjs):
            key = id(src)
            if key not in img_ids:
                iw, ih, rgba = src
                rgb = bytearray(iw * ih * 3)
                rgb[0::3], rgb[1::3], rgb[2::3] = rgba[0::4], rgba[1::4], rgba[2::4]
                mask = add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d "
                           b"/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode "
                           b"/Length %d >>\nstream\n" % (iw, ih, len(zlib.compress(bytes(rgba[3::4]), 6)))
                           + zlib.compress(bytes(rgba[3::4]), 6) + b"\nendstream")
                comp = zlib.compress(bytes(rgb), 6)
                img_ids[key] = add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d "
                                   b"/ColorSpace /DeviceRGB /BitsPerComponent 8 /SMask %d 0 R "
                                   b"/Filter /FlateDecode /Length %d >>\nstream\n" % (iw, ih, mask, len(comp))
                                   + comp + b"\nendstream")
            name = "Im%d" % img_ids[key]
            xobjs[name] = img_ids[key]
            return name

        stream = _page_stream(items, lay, image_name)
        cid = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        pid = len(objs) + 1
        add(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] "
             "/Resources << /Font << %s >> /XObject << %s >> >> /Contents %d 0 R >>"
             % (pw, phh, fonts, " ".join("/%s %d 0 R" % kv for kv in xobjs.items()), cid)).encode())
        kids.append(pid)
    objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objs[1] = ("<< /Type /Pages /Count %d /Kids [%s] >>" % (
        len(kids), " ".join("%d 0 R" % p for p in kids))).encode()

    buf = bytearray(b"%PDF-1.4\n")
    offs = []
    for i, body in enumerate(objs, 1):
        offs.append(len(buf))
        buf += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(buf)
    buf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        buf += b"%010d 00000 n \n" % o
    buf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    with open(path, "wb") as f:
        f.write(bytes(buf))


# ---------------------------------------------------------------- PNG / texto --
# Fuente de trazos: rejilla de 4 de ancho por 6 de alto, y hacia arriba.
_G = {
    "A": [[(0, 0), (2, 6), (4, 0)], [(.8, 2), (3.2, 2)]],
    "B": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)],
          [(3, 3), (4, 2), (4, 1), (3, 0), (0, 0)]],
    "C": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1)]],
    "D": [[(0, 0), (0, 6), (2.5, 6), (4, 4.5), (4, 1.5), (2.5, 0), (0, 0)]],
    "E": [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]],
    "F": [[(4, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]],
    "G": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 3), (2, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(1, 6), (3, 6)], [(2, 6), (2, 0)], [(1, 0), (3, 0)]],
    "J": [[(4, 6), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "K": [[(0, 0), (0, 6)], [(4, 6), (0, 3)], [(1.2, 3.9), (4, 0)]],
    "L": [[(0, 6), (0, 0), (4, 0)]],
    "M": [[(0, 0), (0, 6), (2, 3), (4, 6), (4, 0)]],
    "N": [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    "O": [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)]],
    "P": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)]],
    "Q": [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)],
          [(2.5, 2), (4, 0)]],
    "R": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    "S": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (3, 3), (4, 2), (4, 1), (3, 0),
           (1, 0), (0, 1)]],
    "T": [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    "U": [[(0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6)]],
    "V": [[(0, 6), (2, 0), (4, 6)]],
    "W": [[(0, 6), (1, 0), (2, 3), (3, 0), (4, 6)]],
    "X": [[(0, 0), (4, 6)], [(0, 6), (4, 0)]],
    "Y": [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]],
    "Z": [[(0, 6), (4, 6), (0, 0), (4, 0)]],
    "0": [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)],
          [(1, 1), (3, 5)]],
    "1": [[(1, 5), (2, 6), (2, 0)], [(1, 0), (3, 0)]],
    "2": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (0, 0), (4, 0)]],
    "3": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1.5, 3)],
          [(3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "4": [[(3, 0), (3, 6), (0, 2), (4, 2)]],
    "5": [[(4, 6), (0, 6), (0, 3), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "6": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3),
           (0, 3)]],
    "7": [[(0, 6), (4, 6), (1.5, 0)]],
    "8": [[(1, 3), (0, 4), (0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1, 3), (0, 2),
           (0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3)]],
    "9": [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3),
           (4, 3)]],
    ".": [[(2, 0), (2, .3)]],
    ",": [[(2, .5), (1.5, -1)]],
    "-": [[(.5, 3), (3.5, 3)]],
    "+": [[(.5, 3), (3.5, 3)], [(2, 1.5), (2, 4.5)]],
    "/": [[(0, 0), (4, 6)]],
    "(": [[(3, 6), (1.5, 4.5), (1.5, 1.5), (3, 0)]],
    ")": [[(1, 6), (2.5, 4.5), (2.5, 1.5), (1, 0)]],
    ":": [[(2, 1), (2, 1.3)], [(2, 4.5), (2, 4.8)]],
    "_": [[(0, -.5), (4, -.5)]],
    "~": [[(0, 2.5), (1, 3.5), (3, 2.5), (4, 3.5)]],
    "=": [[(.5, 2), (3.5, 2)], [(.5, 4), (3.5, 4)]],
    "*": [[(.5, 1.5), (3.5, 4.5)], [(.5, 4.5), (3.5, 1.5)]],
    "'": [[(2, 6), (2, 4.5)]],
    "?": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (2, 3), (2, 2)], [(2, 0), (2, .3)]],
    "°": [[(1, 6), (0, 5), (1, 4), (2, 5), (1, 6)]],
}


def _text_strokes(text, x, y, size, anchor, bold=False, italic=False, underline=False):
    """Trazos (listas de puntos) del texto en coordenadas de lienzo."""
    text = _ascii(text).upper()
    cap = size * 0.72
    u = cap / 6.0
    ux = size * 0.56 / 6.0             # avance horizontal parecido al de una fuente normal
    wd = max(0, len(text) * 6 * ux - 2 * ux)
    shear = 0.22 if italic else 0.0
    if anchor == "center":              # ojo: «center» contiene «n» y «e»
        anchor = ""
    x0 = x if "w" in anchor else (x - wd if "e" in anchor else x - wd / 2)
    # y0 = línea base
    if "n" in anchor:
        base = y + cap
    elif "s" in anchor:
        base = y
    else:
        base = y + cap / 2
    strokes = []
    for i, ch in enumerate(text):
        g = _G.get(ch)
        if g is None:
            g = [] if ch == " " else _G["?"]
        ox = x0 + i * 6 * ux
        for st in g:
            strokes.append([(ox + gx * ux + gy * u * shear, base - gy * u) for gx, gy in st])
    if underline and text:
        strokes.append([(x0, base + cap * 0.22), (x0 + wd, base + cap * 0.22)])
    return strokes, max(1.0, size / 17.0) * (1.6 if bold else 1.0)


class Raster:
    def __init__(self, w, h, bg=(250, 250, 250)):
        self.w, self.h = w, h
        self.buf = bytearray(bytes(bg) * (w * h))

    def fill_poly(self, pts, color):
        """Relleno por líneas de barrido (par-impar). pts: [(x, y), ...]."""
        n = len(pts)
        if n < 3:
            return
        ymin = max(0, int(math.floor(min(p[1] for p in pts))))
        ymax = min(self.h - 1, int(math.ceil(max(p[1] for p in pts))))
        pix = bytes(color)
        w = self.w
        for y in range(ymin, ymax + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                a = max(0, int(math.floor(xs[j] + 0.5)))
                b = min(w, int(math.floor(xs[j + 1] + 0.5)))
                if b > a:
                    o = (y * w + a) * 3
                    self.buf[o:o + (b - a) * 3] = pix * (b - a)

    def fill_rings(self, rings, color):
        """Relleno par-impar de varios contornos a la vez (los huecos quedan vacíos)."""
        edges = []
        for pts in rings:
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 != y2:
                    edges.append((x1, y1, x2, y2))
        if not edges:
            return
        ymin = max(0, int(math.floor(min(min(e[1], e[3]) for e in edges))))
        ymax = min(self.h - 1, int(math.ceil(max(max(e[1], e[3]) for e in edges))))
        pix = bytes(color)
        w = self.w
        for y in range(ymin, ymax + 1):
            yc = y + 0.5
            xs = [x1 + (yc - y1) * (x2 - x1) / (y2 - y1)
                  for x1, y1, x2, y2 in edges if (y1 <= yc < y2) or (y2 <= yc < y1)]
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                a = max(0, int(math.floor(xs[j] + 0.5)))
                b = min(w, int(math.floor(xs[j + 1] + 0.5)))
                if b > a:
                    o = (y * w + a) * 3
                    self.buf[o:o + (b - a) * 3] = pix * (b - a)

    def blit(self, x1, y1, x2, y2, src):
        """Pega una imagen RGBA estirada al rectángulo, respetando su transparencia."""
        iw, ih, rgba = src
        x0, xe = min(x1, x2), max(x1, x2)
        y0, ye = min(y1, y2), max(y1, y2)
        dw, dh = xe - x0, ye - y0
        if dw < 1 or dh < 1:
            return
        stride = iw * 4
        ax, bx = max(0, int(x0)), min(self.w, int(math.ceil(xe)))
        for y in range(max(0, int(y0)), min(self.h, int(math.ceil(ye)))):
            sy = min(ih - 1, max(0, int((y + 0.5 - y0) * ih / dh)))
            row = rgba[sy * stride:(sy + 1) * stride]
            o = (y * self.w + ax) * 3
            for x in range(ax, bx):
                sx = min(iw - 1, max(0, int((x + 0.5 - x0) * iw / dw))) * 4
                a = row[sx + 3]
                if a == 255:
                    self.buf[o:o + 3] = row[sx:sx + 3]
                elif a:
                    b = self.buf
                    b[o] = (row[sx] * a + b[o] * (255 - a)) // 255
                    b[o + 1] = (row[sx + 1] * a + b[o + 1] * (255 - a)) // 255
                    b[o + 2] = (row[sx + 2] * a + b[o + 2] * (255 - a)) // 255
                o += 3

    def disk(self, cx, cy, r, color):
        k = max(8, int(r * 3))
        self.fill_poly([(cx + r * math.cos(2 * math.pi * i / k),
                         cy + r * math.sin(2 * math.pi * i / k)) for i in range(k)], color)

    def stroke(self, pts, width, color, closed=False, dash=None):
        if closed:
            pts = list(pts) + [pts[0]]
        segs = list(zip(pts[:-1], pts[1:]))
        if dash:
            segs = _dash_segments(segs, dash)
        r = width / 2.0
        for (x1, y1), (x2, y2) in segs:
            dx, dy = x2 - x1, y2 - y1
            ln = math.hypot(dx, dy)
            if ln > 0:
                nx, ny = -dy / ln * r, dx / ln * r
                self.fill_poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                                (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
            if r >= 1.0:
                self.disk(x1, y1, r, color)
                self.disk(x2, y2, r, color)

    def downsample(self, f):
        """Reduce por un factor entero f promediando bloques."""
        w2, h2 = self.w // f, self.h // f
        out = bytearray(w2 * h2 * 3)
        w3 = self.w * 3
        div = f * f
        for y in range(h2):
            rows = [self.buf[(y * f + j) * w3:(y * f + j + 1) * w3] for j in range(f)]
            for c in range(3):
                cols = [r[c + 3 * i::3 * f] for r in rows for i in range(f)]
                out[y * w2 * 3 + c:(y + 1) * w2 * 3:3] = bytes(
                    sum(t) // div for t in zip(*cols))
        return w2, h2, out


def _dash_segments(segs, dash):
    pattern = [max(0.5, float(d)) for d in dash]
    out = []
    idx, left, on = 0, pattern[0], True
    for (x1, y1), (x2, y2) in segs:
        ln = math.hypot(x2 - x1, y2 - y1)
        if ln == 0:
            continue
        pos = 0.0
        while pos < ln:
            step = min(left, ln - pos)
            if on:
                a, b = pos / ln, (pos + step) / ln
                out.append(((x1 + (x2 - x1) * a, y1 + (y2 - y1) * a),
                            (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b)))
            pos += step
            left -= step
            if left <= 1e-9:
                idx = (idx + 1) % len(pattern)
                left = pattern[idx]
                on = not on
    return out


def _png_bytes(w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


def render_items(items, W, H, ss=2, bg=(255, 255, 255)):
    """Rasteriza las primitivas grabadas. Devuelve (ancho, alto, bytes RGB)."""
    r = Raster(W * ss, H * ss, bg)
    for it in items:
        kind = it["k"]
        if kind == "image":
            r.blit(*[v * ss for v in it["pts"]], it["src"])
            continue
        if kind == "rings":
            r.fill_rings([[(x * ss, y * ss) for x, y in ring] for ring in it["rings"]], it["fill"])
            continue
        if kind == "text":
            x, y = it["pts"]
            strokes, sw = _text_strokes(it["text"], x * ss, y * ss, it["size"] * ss,
                                        it["anchor"], it.get("bold", False),
                                        it.get("italic", False), it.get("underline", False))
            for st in strokes:
                if len(st) == 2 and st[0] == st[1]:
                    st = [st[0], (st[0][0] + 0.01, st[0][1])]
                r.stroke(st, sw * ss, it["color"])
            continue
        p = [v * ss for v in it["pts"]]
        w = max(1.0, it["w"] * ss)
        dash = [d * ss for d in it["dash"]] if it.get("dash") else None
        if kind == "oval":
            x1, y1, x2, y2 = p
            cx, cy, rx, ry = (x1 + x2) / 2, (y1 + y2) / 2, abs(x2 - x1) / 2, abs(y2 - y1) / 2
            k = max(24, int(max(rx, ry)))
            pts = [(cx + rx * math.cos(2 * math.pi * i / k),
                    cy + ry * math.sin(2 * math.pi * i / k)) for i in range(k)]
            closed = True
        else:
            pts = list(zip(p[0::2], p[1::2]))
            closed = kind == "poly"
        if it.get("fill"):
            r.fill_poly(pts, it["fill"])
        if it["color"] is not None and len(pts) >= 2:
            r.stroke(pts, w, it["color"], closed=closed, dash=dash)
    return r.downsample(ss)


def write_png(path, items, W, H, ss=2, bg=(255, 255, 255)):
    w2, h2, rgb = render_items(items, W, H, ss, bg)
    with open(path, "wb") as f:
        f.write(_png_bytes(w2, h2, rgb))
