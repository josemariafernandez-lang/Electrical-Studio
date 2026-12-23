"""Plantilla de portada: textos del proyecto, de la empresa y el logotipo.

Se diseñó sobre una hoja A4 y se escala al tamaño de la hoja activa.
"""

import re

PX = 0.682                            # píxeles por unidad en la captura sobre la que se diseñó
X0, Y0 = 11, 9                        # esquina de la hoja en esa captura
W0, H0 = 1780, 1260                   # hoja A4 (unidades del esquema)
LOGO = (763, 184, 259, 265)           # x, y, ancho y alto del logotipo en la captura (píxeles)

# (texto, x, y del centro, tamaño de letra, negrita), todo en píxeles de la captura
TITLE = ("Proyecto: ", 30.1, 112, 56, True)          # se completa con el título del proyecto
CLIENT = [("Empresa/Cliente", 54, 211 - 20 * PX, 34, True)] + [      # título subido una cuadrícula (20)
    (t, 54, 247 + 41.7 * k, 27.5, False) for k, t in enumerate([
        "Aceitunas del Sur S.L.", "CIF: B41645078", "Calle Foro Nº8 PI Carretera de la Isla",
        "41703 Dos Hermanas (Sevilla)", "Representante legal:", "Juan Fernández Martinez",
        "CIF: 30255417X", "info@mecanizadosnazarenos.es", "Teléfono: 959666228"])] + [
    ("Número de diseño: 10187-25", 54, 641, 34, True), ("Fecha: 16/12/2025", 54, 712, 34, True)]
# Ancho de caja (unidades de una hoja A4) y alineación de los textos que no son de una sola
# línea corta; el resto se queda con el ancho automático. Es el diseño de la portada definitiva.
COVER_BOX = {
    "Proyecto: ": (1712, "center"),
    "Calle Foro Nº8 PI Carretera de la Isla": (657, "left"),
    "41703 Dos Hermanas (Sevilla)": (617, "left"),
    "Juan Fernández Martinez": (557, "left"),
    "Número de diseño: 10187-25": (737, "left"),
    "Fecha: 16/12/2025": (577, "left"),
    "AUTOMATIZACIONES ARENAL S.L": (838, "left"),
    "OFICINA CENTRAL / TALLERES": (578, "left"),
    "Polig. Ind. Ctra. La Isla - C/ Calcio, nº 8": (758, "left"),
    "proyectos@auto-arenal.es": (718, "left"),
    "Tlf. 955 677 147": (338, "left"),
}
COVER_BOX_COMPANY_CITY = 758        # en la columna de la empresa, la ciudad mide 758 (en la del cliente, 617)

COMPANY = [("AUTOMATIZACIONES ARENAL S.L", 626, 487, 32, True)] + [
    (t, 626, 556 + 41.7 * k, 27, True) for k, t in enumerate([
        "OFICINA CENTRAL / TALLERES", "Polig. Ind. Ctra. La Isla - C/ Calcio, nº 8",
        "41703 Dos Hermanas (Sevilla)", "proyectos@auto-arenal.es", "Tlf. 955 677 147"])]

LOGO_B64 = (
    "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"
)


def add_cover(project, width, height, title=""):
    """Añade a la hoja los textos y el logotipo, escalados al tamaño de la hoja (width × height)."""
    s = min(width / W0, height / H0)
    ox, oy = (width - W0 * s) / 2, (height - H0 * s) / 2

    def X(px):
        return round(ox + (px - X0) / PX * s)

    def Y(py):
        return round(oy + (py - Y0) / PX * s)

    lx, ly, lw, lh = LOGO
    project.add_shape("image", X(lx), Y(ly), X(lx + lw), Y(ly + lh), img=LOGO_B64, iw=lw, ih=lh,
                      iname="logotipo.png")
    slack = 1.0 if abs(s - 1) < 1e-9 else 1.03        # al escalar, el redondeo de la letra no debe partir líneas
    for text, x, y, size, bold in [TITLE] + CLIENT + COMPANY:
        extra = {}
        key = text
        if key == "41703 Dos Hermanas (Sevilla)" and x == COMPANY[0][1]:
            box = (COVER_BOX_COMPANY_CITY, "left")
        else:
            box = COVER_BOX.get(key)
        if (text, x, y, size, bold) == TITLE:
            text = (text + title).strip()
        if box:
            extra["w"] = round(box[0] * s * slack)
            if box[1] != "left":
                extra["align"] = box[1]
        project.add_shape("text", X(x), Y(y), X(x), Y(y), text=text,
                          size=max(6, round(size / PX * s)), color="#000000", bold=bold, **extra)


def _width(text, size, bold):
    """Ancho natural del texto en una línea (medida real con tkinter si está disponible)."""
    import estilos
    lay = estilos.layout_text(dict(text=text, size=size, bold=bold, w=10 ** 6))
    return max(w for _, w, _ in lay["lines"])


def _put_text(project, x, y, text, size, bold=False, **extra):
    """Añade un texto que debe quedar en una línea: si supera el ancho automático (40 espacios)
    le fija su propio ancho para que no se parta."""
    import estilos
    if "w" not in extra:
        space = estilos.layout_text(dict(text=" ", size=size, bold=bold, w=10 ** 6))["measure"](" ")
        natural = _width(text, size, bold)
        if natural > estilos.MAX_AUTO_SPACES * space:
            extra["w"] = int(natural) + 4
    return project.add_shape("text", x, y, x, y, text=text, size=size, color="#000000", bold=bold, **extra)


AUTHOR_SPACES = 28          # ancho mínimo (en espacios) del campo Autor del índice


def index_rows(names, kinds=None):
    """Filas del índice: [(descripción, número de hoja o rango)]. Las hojas consecutivas de
    tipo «lista» (la lista de elementos y sus continuaciones) ocupan una sola fila, con un
    rango como «5-7»."""
    kinds = kinds or ["esquema"] * len(names)
    rows, i = [], 0
    while i < len(names):
        j = i
        if kinds[i] == "lista":
            while j + 1 < len(names) and kinds[j + 1] == "lista":
                j += 1
        rows.append((names[i], str(i + 1) if j == i else f"{i + 1}-{j + 1}"))
        i = j + 1
    return rows


def add_index(project, width, height, names, info, kinds=None):
    """Añade a la hoja una tabla índice: descripción, hoja, fecha y responsable de cada hoja
    (las hojas de la lista de elementos, en una sola fila con su rango)."""
    import estilos
    entries = index_rows(names, kinds)
    k = width / W0
    cols = [round(w * k / 20) * 20 for w in (560, 200, 260, 580)]
    x0 = 80
    y0 = 160
    rows = len(entries) + 1
    rh = max(40, min(80, int((height - y0 - 160) / rows) // 20 * 20))
    size = max(6, round(rh * 0.35))
    pad = 14
    space = estilos.layout_text(dict(text=" ", size=size, w=10 ** 6))["measure"](" ")
    need = -(-(AUTHOR_SPACES * space + 2 * pad) // 20) * 20          # columna Autor: al menos 28 espacios
    cols[3] = max(cols[3], int(need))
    xs = [x0]
    for w in cols:
        xs.append(xs[-1] + w)
    y1 = y0 + rows * rh

    def line(ax, ay, bx, by):
        project.add_shape("line", ax, ay, bx, by, color="#000000", width=2)

    def text(x, y, s, sz, bold=False, center=None):
        if not s:
            return
        if center is not None:
            x = round(center - _width(s, sz, bold) / 2)
        _put_text(project, x, y, s, sz, bold)

    text(x0, 110, "Índice", round(rh * 0.65), True)
    for i in range(rows + 1):                                  # filas
        line(xs[0], y0 + i * rh, xs[-1], y0 + i * rh)
    for x in xs:                                               # columnas
        line(x, y0, x, y1)
    heads = ("Descripción", "Hoja", "Fecha", "Autor")
    for c, h in enumerate(heads):
        text(0, y0 + rh // 2, h, size, True, center=(xs[c] + xs[c + 1]) / 2)
    for r, (name, num) in enumerate(entries):
        yc = y0 + rh * (r + 1) + rh // 2
        if name:
            _put_text(project, xs[0] + pad, yc, name, size)
        text(0, yc, num, size, center=(xs[1] + xs[2]) / 2)
        text(0, yc, info.get("date_drawn", ""), size, center=(xs[2] + xs[3]) / 2)
        if info.get("author"):                                  # Autor: empieza en su celda, mínimo 28 espacios
            _put_text(project, xs[3] + pad, yc, info["author"], size,
                      w=int(max(cols[3] - 2 * pad, AUTHOR_SPACES * space)), align="center")


# ------------------------------------------------------------ lista de elementos --
BOM_HEADS = ("Nº", "Componente", "Comentario", "Localización", "Posición", "Fabricante",
             "Referencia", "Descripción")
BOM_COLS = (60, 140, 320, 160, 140, 160, 200, 480)        # anchos (unidades) en una hoja A4
BOM_X0, BOM_Y0, BOM_SIZE, BOM_MAXLINES = 60, 160, 18, 6
BOM_MAX_LINES = 10                         # líneas máximas de una misma fila
BOM_STEP = round(BOM_SIZE * 1.25)                          # interlineado
BOM_HEAD_H, BOM_MIN1, BOM_MIN2, BOM_PAD = 60, 60, 40, 24  # alturas y margen vertical (A4)
BOM_TITLE, BOM_TOFF, BOM_H = 52, 50, 63 * 20              # título, su distancia a la tabla, alto de hoja
_BOM_A4_COLS = BOM_COLS


def _geometry(paper):
    """Ajusta las medidas de la lista de elementos al tamaño de papel (A4 o A3)."""
    global BOM_COLS, BOM_X0, BOM_Y0, BOM_SIZE, BOM_STEP, BOM_HEAD_H, BOM_MIN1, BOM_MIN2, BOM_PAD
    global BOM_TITLE, BOM_TOFF, BOM_H
    from model import PAPERS, GRID
    cols, rows = PAPERS[paper]["cells"]
    k = cols * GRID / 1780.0
    g = lambda v: max(20, round(v * k / 20) * 20)             # a la cuadrícula
    BOM_COLS = tuple(g(w) if w > 60 else max(60, g(w)) for w in _BOM_A4_COLS)
    BOM_X0, BOM_Y0 = g(60), g(160)
    BOM_SIZE = round(18 * k)
    BOM_STEP = round(BOM_SIZE * 1.25)
    BOM_HEAD_H, BOM_MIN1, BOM_MIN2 = g(60), g(60), g(40)
    BOM_PAD = round(24 * k)
    BOM_TITLE, BOM_TOFF = round(52 * k), round(50 * k)
    BOM_H = rows * GRID
BOM_ALWAYS_SPLIT = (2, 6, 7)             # columnas que en una fila doble llevan un dato por línea
BOM_MERGEABLE = (3, 5)                   # se funden si el dato es el mismo en todas las líneas
# La posición (columna 4) es siempre una sola: la del primer elemento con ese designador.


def _wrap(text, size, bold, width):
    """Divide el texto en líneas que quepan en `width` (máximo BOM_MAXLINES). Los saltos de
    línea escritos en el texto se respetan: cada párrafo se ajusta por separado."""
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split():
            trial = (cur + " " + word).strip()
            if cur and _width(trial, size, bold) > width:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        if cur:
            lines.append(cur)
    if len(lines) > BOM_MAXLINES:
        lines = lines[:BOM_MAXLINES]
        lines[-1] = lines[-1].rstrip(".,; ") + "…"
    return lines or [""]


def _natural(label):
    import re
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", label)]


def bom_groups(doc, skip=()):
    """Componentes de la lista de elementos agrupados por designador y en orden alfabético: [(etiqueta, [(hoja, comp)])].
    Entran los de los tipos con datos de lista; los contactos, solo si tienen el tick marcado."""
    from model import BORNE_TYPES, in_bom
    groups, borne_seen = {}, set()
    for sh in doc.sheets:
        if sh in skip:
            continue
        found = [c for c in sh.comps if c.get("label") and in_bom(c)]
        found.sort(key=lambda c: _natural(c["label"]))
        for c in found:
            if c["type"] in BORNE_TYPES:                # borneros: solo el primero de cada designador
                if c["label"] in borne_seen:
                    continue
                borne_seen.add(c["label"])
            groups.setdefault(c["label"], []).append((sh, c))
    out = []
    ordered = sorted(groups.items(), key=lambda kv: _natural(kv[0].lstrip("-")))   # orden alfabético
    for n, (label, entries) in enumerate(ordered, 1):
        seen, uniq = set(), []                     # piezas con los mismos datos: una sola línea
        for sh, c in entries:
            key = tuple(c.get(k, "") for k in ("comment", "loc", "maker", "ref", "desc"))
            if key not in seen:
                seen.add(key)
                uniq.append((sh, c))
        for i in range(0, len(uniq), BOM_MAX_LINES):        # una fila no puede pasar de una hoja
            out.append((n, label, uniq[i:i + BOM_MAX_LINES]))
    return out


def _pos(doc, sh, c, placeholder=False):
    import cajetin
    from model import PAPERS, GRID
    info = PAPERS[sh.paper]
    w, h = info["cells"][0] * GRID, info["cells"][1] * GRID
    cell = cajetin.ref_cell(c["x"], c["y"], w, h, *info["refs"])
    return "/%s.%s" % (99 if placeholder else doc.numero_hoja(sh) or sh.name, cell)


def _bom_group(doc, number, label, entries, placeholder=False):
    """Contenido de una fila (simple o doble…): líneas envueltas por columna y alturas."""
    k = len(entries)
    vals = {2: [c.get("comment", "") for _, c in entries],
            3: [c.get("loc", "") for _, c in entries],
            4: [_pos(doc, sh, c, placeholder) for sh, c in entries],
            5: [c.get("maker", "") for _, c in entries],
            6: [c.get("ref", "") for _, c in entries],
            7: [c.get("desc", "") for _, c in entries]}
    vals[4] = vals[4][:1]
    split = set(BOM_ALWAYS_SPLIT) if k > 1 else set()
    for col in BOM_MERGEABLE:
        distinct = {v for v in vals[col] if v}
        if k > 1 and len(distinct) > 1:
            split.add(col)
        elif k > 1:
            vals[col] = [next(iter(distinct), "")]
    if k == 1:
        split = set()
    wrapped = {col: [_wrap(v, BOM_SIZE, False, BOM_COLS[col] - 16) for v in vs] for col, vs in vals.items()}
    wrapped[0] = [[str(number)]]
    wrapped[1] = [_wrap(label, BOM_SIZE, False, BOM_COLS[1] - 16)]
    minh = BOM_MIN1 if k == 1 else BOM_MIN2
    heights = []
    for i in range(k):
        lines = max([len(wrapped[col][i]) for col in split] or [1])
        heights.append(max(minh, -(-(lines * BOM_STEP + BOM_PAD) // 20) * 20))
    if k == 1:                                   # fila simple: manda la celda más alta
        lines = max(len(wrapped[col][0]) for col in range(8))
        heights[0] = max(BOM_MIN1, -(-(lines * BOM_STEP + BOM_PAD) // 20) * 20)
    else:                                        # las celdas fundidas también tienen que caber
        lines = max(len(wrapped[col][0]) for col in (0, 1, *[c for c in BOM_MERGEABLE if c not in split]))
        need = -(-(lines * BOM_STEP + BOM_PAD) // 20) * 20
        if sum(heights) < need:
            heights[-1] += need - sum(heights)
    return dict(n=number, k=k, split=split, wrapped=wrapped, heights=heights)


def _bom_layout(doc, groups, titleblock):
    """Reparte las filas en páginas (una fila doble no se parte): [[grupo, ...]]."""
    bottom = BOM_H - (20 + 120 + 20 if titleblock else 40)
    pages, cur, y = [], [], BOM_Y0 + BOM_HEAD_H
    for i, (n, label, entries) in enumerate(groups):
        g = _bom_group(doc, n, label, entries, placeholder=True)
        rh = sum(g["heights"])
        if cur and y + rh > bottom:
            pages.append(cur)
            cur, y = [], BOM_Y0 + BOM_HEAD_H
        cur.append(i)
        y += rh
    pages.append(cur)
    return pages


def fill_bom(doc, cur):
    """Crea la lista de elementos en la hoja `cur` y en las hojas de continuación que haga
    falta (las demás hojas de tipo «lista», a continuación de la primera). Devuelve (filas, páginas)."""
    doc.sheets[cur].kind = "lista"
    mine = [s for s in doc.sheets if s.kind == "lista"]
    first, conts = mine[0], mine[1:]
    _geometry(first.paper)
    groups = bom_groups(doc, skip=mine)
    pages = _bom_layout(doc, groups, first.titleblock)
    while len(conts) < len(pages) - 1:                           # faltan hojas: se crean
        last = (conts or [first])[-1]
        base = re.sub(r"\s*\(\d+\)$", "", first.name)             # «Lista de elementos» + (2), (3)...
        s = doc.add_sheet(f"{base} ({len(conts) + 2})", doc.sheets.index(last) + 1)
        s.kind = "lista"
        s.referencias = False
        conts.append(s)
    while len(conts) > len(pages) - 1:                           # sobran: desaparecen
        doc.remove_sheet(doc.sheets.index(conts.pop()))
    for page, sh in zip(pages, [first] + conts):
        sh.comps.clear()
        sh.wires.clear()
        sh.shapes.clear()
        sh.paper, sh.titleblock = first.paper, first.titleblock
        _draw_bom_page(doc, sh, [groups[i] for i in page])
    return len({n for n, _, _ in groups}), len(pages)


def fill_sheet(doc, i, kind):
    """Rellena la hoja i según su tipo (portada, índice o lista de elementos), borrando lo que había."""
    from model import PAPERS, GRID
    sh = doc.sheets[i]
    sh.kind = kind
    if kind == "lista":
        return fill_bom(doc, i)
    sh.comps.clear()
    sh.wires.clear()
    sh.shapes.clear()
    w, h = (v * GRID for v in PAPERS[sh.paper]["cells"])
    if kind == "portada":
        add_cover(sh, w, h, doc.info.get("title", ""))
    elif kind == "indice":
        incluidas = doc.hojas_del_indice()
        add_index(sh, w, h, [s.name for s in incluidas], doc.info, [s.kind for s in incluidas])
    return None


def _draw_bom_page(doc, sh, page):
    xs = [BOM_X0]
    for w in BOM_COLS:
        xs.append(xs[-1] + w)

    def line(ax, ay, bx, by):
        sh.add_shape("line", ax, ay, bx, by, color="#000000", width=2)

    def text(c, top, h, lines, bold=False):
        cx = (xs[c] + xs[c + 1]) / 2
        y = top + h / 2 - BOM_STEP * (len(lines) - 1) / 2
        for ln in lines:
            if ln:
                x = round(cx - _width(ln, BOM_SIZE, bold) / 2)
                _put_text(sh, x, round(y), ln, BOM_SIZE, bold)
            y += BOM_STEP

    y = BOM_Y0
    x = BOM_X0
    _put_text(sh, x, BOM_Y0 - BOM_TOFF, "Lista de elementos", BOM_TITLE, True)
    groups = [_bom_group(doc, n, label, entries) for n, label, entries in page]
    total = BOM_HEAD_H + sum(sum(g["heights"]) for g in groups)
    for c, head in enumerate(BOM_HEADS):
        text(c, y, BOM_HEAD_H, [head], True)
    line(xs[0], y, xs[-1], y)
    y += BOM_HEAD_H
    line(xs[0], y, xs[-1], y)
    for g in groups:
        top, hs = y, g["heights"]
        full = sum(hs)
        for col in range(8):
            w = g["wrapped"][col]
            if col in g["split"]:
                yy = top
                for i, h in enumerate(hs):
                    text(col, yy, h, w[i])
                    if i:
                        line(xs[col], yy, xs[col + 1], yy)
                    yy += h
            else:
                text(col, top, full, w[0])
        y += full
        line(xs[0], y, xs[-1], y)
    for x in xs:
        line(x, BOM_Y0, x, BOM_Y0 + total)
