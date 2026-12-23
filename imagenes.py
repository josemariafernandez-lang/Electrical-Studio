"""Imágenes incrustadas en el esquema: PNG (con su capa transparente) y SVG.

Todo en Python puro (sin PIL): un lector de PNG, un escritor de PNG, un remuestreo sencillo
y un conversor de SVG a mapa de bits que reutiliza el rasterizador de `export`. Las imágenes
se guardan dentro del proyecto como PNG en base64 (`img`), así que el archivo del esquema
sigue siendo uno solo.
"""
import base64
import math
import os
import re
import struct
import zlib
import xml.etree.ElementTree as ET

MAX_PIXELS = 6_000_000          # límite de lo que se lee de un PNG (ancho por alto)
MAX_SIDE = 1600                 # lado mayor que se conserva en el proyecto
SVG_SIDE = 900                  # lado mayor al convertir un SVG


# ------------------------------------------------------------------------ PNG --
_ADAM7 = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2),
          (0, 1, 1, 2)]


def _unfilter(raw, pos, h, rowbytes, bpp):
    """Quita los filtros de PNG de h filas que empiezan en raw[pos]. Devuelve (filas, pos)."""
    rows = []
    prev = bytearray(rowbytes)
    for _ in range(h):
        ft = raw[pos]
        r = bytearray(raw[pos + 1:pos + 1 + rowbytes])
        pos += 1 + rowbytes
        if ft == 1:
            for i in range(bpp, rowbytes):
                r[i] = (r[i] + r[i - bpp]) & 255
        elif ft == 2:
            r = bytearray([(a + b) & 255 for a, b in zip(r, prev)])
        elif ft == 3:
            for i in range(rowbytes):
                left = r[i - bpp] if i >= bpp else 0
                r[i] = (r[i] + ((left + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(rowbytes):
                a = r[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                r[i] = (r[i] + pr) & 255
        elif ft != 0:
            raise ValueError("PNG con un filtro desconocido")
        rows.append(r)
        prev = r
    return rows, pos


def _unpack(row, n, depth):
    """Valores de n muestras de una fila con profundidad de 1, 2 o 4 bits."""
    out = []
    mask = (1 << depth) - 1
    per = 8 // depth
    for i in range(n):
        byte = row[i // per]
        shift = 8 - depth * (i % per + 1)
        out.append((byte >> shift) & mask)
    return out


def _to_rgba_row(row, w, ctype, depth, pal, trns):
    """Una fila de PNG -> w píxeles RGBA de 8 bits."""
    out = bytearray(4 * w)
    if depth == 16:                       # nos quedamos con el byte alto de cada muestra
        row = row[0::2]
        depth = 8
        if trns and ctype in (0, 2):
            trns = tuple(v >> 8 for v in trns)
    if ctype == 6:
        out[:] = row[:4 * w]
    elif ctype == 2:
        out[0::4], out[1::4], out[2::4] = row[0:3 * w:3], row[1:3 * w:3], row[2:3 * w:3]
        out[3::4] = b"\xff" * w
        if trns:
            for i in range(w):
                if (row[3 * i], row[3 * i + 1], row[3 * i + 2]) == tuple(trns[:3]):
                    out[4 * i + 3] = 0
    elif ctype == 4:
        g = row[0:2 * w:2]
        out[0::4], out[1::4], out[2::4], out[3::4] = g, g, g, row[1:2 * w:2]
    elif ctype == 0:
        vals = list(row[:w]) if depth == 8 else _unpack(row, w, depth)
        mx = (1 << depth) - 1
        g = bytes(v * 255 // mx for v in vals) if depth != 8 else bytes(vals)
        out[0::4], out[1::4], out[2::4] = g, g, g
        out[3::4] = b"\xff" * w
        if trns:
            for i, v in enumerate(vals):
                if v == trns[0]:
                    out[4 * i + 3] = 0
    elif ctype == 3:
        idx = list(row[:w]) if depth == 8 else _unpack(row, w, depth)
        out[:] = b"".join([pal[i] if i < len(pal) else b"\0\0\0\xff" for i in idx])
    else:
        raise ValueError("tipo de color de PNG no válido")
    return out


def decode_png(data):
    """Lee un PNG. Devuelve (ancho, alto, bytes RGBA). Admite todos los tipos de color,
    profundidades de 1 a 16 bits, entrelazado y transparencia (canal alfa o tRNS)."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("no es un archivo PNG")
    pos = 8
    ihdr = None
    plte = b""
    trns = b""
    idat = []
    while pos + 8 <= len(data):
        ln, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif tag == b"PLTE":
            plte = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat.append(body)
        elif tag == b"IEND":
            break
    if not ihdr or not idat:
        raise ValueError("PNG dañado")
    w, h, depth, ctype, _, _, interlace = ihdr
    if w * h > MAX_PIXELS:
        raise ValueError(f"imagen demasiado grande ({w}×{h}); el límite es de unos "
                         f"{MAX_PIXELS // 1_000_000} megapíxeles")
    raw = zlib.decompress(b"".join(idat))
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    bits = channels * depth
    bpp = max(1, bits // 8)
    pal = []
    if ctype == 3:
        alpha = list(trns)
        for i in range(0, len(plte) - 2, 3):
            a = alpha[i // 3] if i // 3 < len(alpha) else 255
            pal.append(bytes((plte[i], plte[i + 1], plte[i + 2], a)))
        key = None
    elif ctype in (0, 2) and trns:
        key = struct.unpack(">%dH" % (len(trns) // 2), trns)
    else:
        key = None
    if not interlace:
        rowbytes = (w * bits + 7) // 8
        rows, _ = _unfilter(raw, 0, h, rowbytes, bpp)
        return w, h, bytes(b"".join(_to_rgba_row(r, w, ctype, depth, pal, key) for r in rows))
    img = [bytearray(4 * w) for _ in range(h)]
    pos = 0
    for xs, ys, dx, dy in _ADAM7:
        pw = (w - xs + dx - 1) // dx
        ph = (h - ys + dy - 1) // dy
        if pw <= 0 or ph <= 0:
            continue
        rowbytes = (pw * bits + 7) // 8
        rows, pos = _unfilter(raw, pos, ph, rowbytes, bpp)
        for j, r in enumerate(rows):
            px = _to_rgba_row(r, pw, ctype, depth, pal, key)
            line = img[ys + j * dy]
            for c in range(4):
                line[4 * xs + c::4 * dx] = px[c::4]
    return w, h, bytes(b"".join(img))


def encode_png(w, h, rgba):
    """PNG RGBA de 8 bits."""
    stride = w * 4
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(tag, body):
        c = struct.pack(">I", len(body)) + tag + body
        return c + struct.pack(">I", zlib.crc32(tag + body) & 0xffffffff)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ remuestreo --
def resize(rgba, w, h, nw, nh):
    """Cambia el tamaño (vecino más próximo). rgba: bytes de w*h píxeles."""
    nw, nh = max(1, int(nw)), max(1, int(nh))
    if (nw, nh) == (w, h):
        return bytes(rgba)
    xs = [min(w - 1, int((i + 0.5) * w / nw)) * 4 for i in range(nw)]
    stride = w * 4
    out = []
    last, row = -1, b""
    for j in range(nh):
        sy = min(h - 1, int((j + 0.5) * h / nh))
        if sy != last:
            src = rgba[sy * stride:(sy + 1) * stride]
            row = b"".join([src[x:x + 4] for x in xs])
            last = sy
        out.append(row)
    return b"".join(out)


def reduce_box(rgba, w, h, f):
    """Reduce la imagen un factor entero f promediando bloques (ponderado por la opacidad,
    para que los bordes transparentes no oscurezcan los colores)."""
    if f <= 1:
        return w, h, bytes(rgba)
    w2, h2 = max(1, w // f), max(1, h // f)
    stride = w * 4
    out = bytearray(w2 * h2 * 4)
    for y in range(h2):
        rows = [rgba[(y * f + j) * stride:(y * f + j + 1) * stride] for j in range(f)]
        chans = []
        for c in range(4):
            chans.append([r[c:c + 4 * f * w2:4 * f] if i == 0 else r[c + 4 * i:c + 4 * i + 4 * f * w2:4 * f]
                          for r in rows for i in range(f)])
        ra, ga, ba, aa = [list(zip(*ch)) for ch in chans]
        n = f * f
        o = y * w2 * 4
        for x in range(w2):
            a = aa[x]
            sa = sum(a)
            if sa:
                out[o + 4 * x] = sum(p * q for p, q in zip(ra[x], a)) // sa
                out[o + 4 * x + 1] = sum(p * q for p, q in zip(ga[x], a)) // sa
                out[o + 4 * x + 2] = sum(p * q for p, q in zip(ba[x], a)) // sa
            out[o + 4 * x + 3] = sa // n
    return w2, h2, bytes(out)


_decoded = {}                    # cadena base64 -> (ancho, alto, rgba, {factor: reducida})


def decoded(b64):
    """Imagen incrustada ya leída (con memoria para no repetir el trabajo)."""
    key = hash(b64)
    hit = _decoded.get(key)
    if hit is None:
        w, h, rgba = decode_png(base64.b64decode(b64))
        hit = (w, h, rgba, {})
        if len(_decoded) >= 8:
            _decoded.pop(next(iter(_decoded)))
        _decoded[key] = hit
    return hit


def scaled(b64, nw, nh):
    """RGBA de la imagen escalada a nw×nh; si se reduce a la mitad o menos, antes se
    promedia por bloques para que no salga picada."""
    w, h, rgba, mips = decoded(b64)
    f = int(min(w / max(nw, 1), h / max(nh, 1)))
    if f >= 2:
        f = min(f, 16)
        if f not in mips:
            mips[f] = reduce_box(rgba, w, h, f)
        w, h, rgba = mips[f]
    return resize(rgba, w, h, nw, nh)


def tk_png_b64(b64, nw, nh):
    """PNG (en base64) de la imagen a nw×nh, listo para tk.PhotoImage(data=...)."""
    return base64.b64encode(encode_png(nw, nh, scaled(b64, nw, nh)))


# ----------------------------------------------------------------- importación --
def _fit(w, h, rgba):
    """Reduce lo que pase de MAX_SIDE por su lado mayor."""
    f = -(-max(w, h) // MAX_SIDE)
    if f > 1:
        w, h, rgba = reduce_box(rgba, w, h, f)
    return w, h, rgba


def load_file(path):
    """Lee un PNG o un SVG. Devuelve un dict con los campos de la imagen del proyecto:
    img (PNG en base64), iw, ih (píxeles) e iname (nombre del archivo)."""
    ext = os.path.splitext(path)[1].lower()
    with open(path, "rb") as f:
        data = f.read()
    if ext == ".svg" or data.lstrip()[:5] in (b"<?xml", b"<svg ") or b"<svg" in data[:2000]:
        w, h, rgba = svg_to_rgba(data.decode("utf-8", "replace"))
    else:
        w, h, rgba = decode_png(data)
    w, h, rgba = _fit(w, h, rgba)
    png = encode_png(w, h, rgba)
    return dict(img=base64.b64encode(png).decode("ascii"), iw=w, ih=h,
                iname=os.path.basename(path))


# ------------------------------------------------------------------------ SVG --
_COLORS = {
    "black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0), "green": (0, 128, 0),
    "lime": (0, 255, 0), "blue": (0, 0, 255), "yellow": (255, 255, 0), "cyan": (0, 255, 255),
    "aqua": (0, 255, 255), "magenta": (255, 0, 255), "fuchsia": (255, 0, 255),
    "gray": (128, 128, 128), "grey": (128, 128, 128), "silver": (192, 192, 192),
    "maroon": (128, 0, 0), "olive": (128, 128, 0), "navy": (0, 0, 128), "purple": (128, 0, 128),
    "teal": (0, 128, 128), "orange": (255, 165, 0), "pink": (255, 192, 203),
    "brown": (165, 42, 42), "gold": (255, 215, 0), "darkgray": (169, 169, 169),
    "darkgrey": (169, 169, 169), "lightgray": (211, 211, 211), "lightgrey": (211, 211, 211),
    "darkblue": (0, 0, 139), "darkgreen": (0, 100, 0), "darkred": (139, 0, 0),
    "lightblue": (173, 216, 230), "lightgreen": (144, 238, 144), "whitesmoke": (245, 245, 245),
    "dimgray": (105, 105, 105), "dimgrey": (105, 105, 105), "skyblue": (135, 206, 235),
}
_NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
_PATH_TOK = re.compile(r"[MmZzLlHhVvCcSsQqTtAa]|" + _NUM.pattern)
_UNITS = {"px": 1.0, "pt": 4 / 3, "pc": 16.0, "mm": 3.7795, "cm": 37.795, "in": 96.0}


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _length(v, default):
    if not v:
        return default
    m = re.match(r"\s*(" + _NUM.pattern + r")\s*([a-z%]*)", v)
    if not m:
        return default
    if m.group(2) == "%":
        return default
    return float(m.group(1)) * _UNITS.get(m.group(2), 1.0)


def _color(v, elems):
    """Color SVG -> (r, g, b) o None si no se pinta."""
    if not v:
        return None
    v = v.strip().lower()
    if v in ("none", "transparent"):
        return None
    if v == "currentcolor":
        return (0, 0, 0)
    if v.startswith("url("):                   # degradados: primer color de parada
        m = re.match(r"url\(\s*['\"]?#([^)'\"]+)", v)
        el = elems.get(m.group(1)) if m else None
        while el is not None:
            for st in el.iter():
                if _local(st.tag) == "stop":
                    sty = _style(st)
                    return _color(sty.get("stop-color", "#808080"), elems) or (128, 128, 128)
            ref = el.get("{http://www.w3.org/1999/xlink}href") or el.get("href")
            el = elems.get(ref[1:]) if ref and ref.startswith("#") else None
        return (128, 128, 128)
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        except ValueError:
            return (0, 0, 0)
    m = re.match(r"rgba?\(([^)]*)\)", v)
    if m:
        parts = [p.strip() for p in m.group(1).replace("/", ",").split(",")][:3]
        out = []
        for p in parts:
            out.append(int(round(float(p[:-1]) * 2.55)) if p.endswith("%") else int(float(p)))
        while len(out) < 3:
            out.append(0)
        return tuple(max(0, min(255, c)) for c in out)
    return _COLORS.get(v, (0, 0, 0))


def _style(el):
    """Atributos de presentación del elemento (los de `style` mandan)."""
    st = {k: v for k, v in el.attrib.items()}
    for part in el.get("style", "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            st[k.strip()] = v.strip()
    return st


def _mul(m, n):
    a, b, c, d, e, f = m
    a2, b2, c2, d2, e2, f2 = n
    return (a * a2 + c * b2, b * a2 + d * b2, a * c2 + c * d2, b * c2 + d * d2,
            a * e2 + c * f2 + e, b * e2 + d * f2 + f)


def _transform(text):
    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(x) for x in _NUM.findall(args)]
        if name == "matrix" and len(v) == 6:
            t = tuple(v)
        elif name == "translate" and v:
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale" and v:
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate" and v:
            r = math.radians(v[0])
            c, s = math.cos(r), math.sin(r)
            t = (c, s, -s, c, 0, 0)
            if len(v) == 3:
                t = _mul(_mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "skewx" and v:
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif name == "skewy" and v:
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            continue
        m = _mul(m, t)
    return m


def _apply(m, pts):
    a, b, c, d, e, f = m
    return [(a * x + c * y + e, b * x + d * y + f) for x, y in pts]


def _bezier(p0, p1, p2, p3, n=14):
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _arc(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    if (x1, y1) == (x2, y2):
        return []
    if rx == 0 or ry == 0:
        return [(x2, y2)]
    rx, ry = abs(rx), abs(ry)
    phi = math.radians(phi)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = (x1p / rx) ** 2 + (y1p / ry) ** 2
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if fa == fs:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    n = max(4, int(abs(dt) / (math.pi / 12)) + 1)
    out = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        px, py = rx * math.cos(t), ry * math.sin(t)
        out.append((cp * px - sp * py + cx, sp * px + cp * py + cy))
    return out


def _path(d):
    """Atributo `d` de un path -> lista de (puntos, cerrado)."""
    toks = _PATH_TOK.findall(d or "")
    subs = []
    cur = []
    x = y = sx = sy = 0.0
    cmd = None
    lastc = None                              # último punto de control (para S y T)
    i = 0

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    def flush(closed):
        nonlocal cur
        if len(cur) > 1 or closed:
            subs.append((cur, closed))
        cur = []

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                if cur:
                    flush(True)
                    x, y = sx, sy
                lastc = None
                continue
        elif cmd is None:
            break
        rel = cmd.islower()
        c = cmd.upper()
        try:
            if c == "M":
                nx, ny = num(), num()
                if rel:
                    nx, ny = x + nx, y + ny
                flush(False)
                x, y = sx, sy = nx, ny
                cur = [(x, y)]
                cmd = "l" if rel else "L"
                lastc = None
                continue
            if not cur:
                cur = [(x, y)]
            if c == "L":
                nx, ny = num(), num()
                x, y = (x + nx, y + ny) if rel else (nx, ny)
                cur.append((x, y))
                lastc = None
            elif c == "H":
                nx = num()
                x = x + nx if rel else nx
                cur.append((x, y))
                lastc = None
            elif c == "V":
                ny = num()
                y = y + ny if rel else ny
                cur.append((x, y))
                lastc = None
            elif c in "CS":
                if c == "C":
                    x1, y1 = num(), num()
                    if rel:
                        x1, y1 = x + x1, y + y1
                else:
                    x1, y1 = (2 * x - lastc[0], 2 * y - lastc[1]) if lastc else (x, y)
                x2, y2, nx, ny = num(), num(), num(), num()
                if rel:
                    x2, y2, nx, ny = x + x2, y + y2, x + nx, y + ny
                cur += _bezier((x, y), (x1, y1), (x2, y2), (nx, ny))
                x, y, lastc = nx, ny, (x2, y2)
            elif c in "QT":
                if c == "Q":
                    x1, y1 = num(), num()
                    if rel:
                        x1, y1 = x + x1, y + y1
                else:
                    x1, y1 = (2 * x - lastc[0], 2 * y - lastc[1]) if lastc else (x, y)
                nx, ny = num(), num()
                if rel:
                    nx, ny = x + nx, y + ny
                cur += _bezier((x, y), ((x + 2 * x1) / 3, (y + 2 * y1) / 3),
                               ((nx + 2 * x1) / 3, (ny + 2 * y1) / 3), (nx, ny))
                x, y, lastc = nx, ny, (x1, y1)
            elif c == "A":
                rx, ry, rot, fa, fs, nx, ny = (num() for _ in range(7))
                if rel:
                    nx, ny = x + nx, y + ny
                cur += _arc(x, y, rx, ry, rot, int(fa), int(fs), nx, ny)
                x, y, lastc = nx, ny, None
            else:
                i += 1
        except (IndexError, ValueError):
            break
    flush(False)
    return subs


def _ellipse(cx, cy, rx, ry, n=64):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def _rounded_rect(x, y, w, h, rx, ry):
    rx, ry = min(rx, w / 2), min(ry, h / 2)
    if rx <= 0 or ry <= 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    pts = []
    for cx, cy, a0 in ((x + w - rx, y + ry, -90), (x + w - rx, y + h - ry, 0),
                       (x + rx, y + h - ry, 90), (x + rx, y + ry, 180)):
        for k in range(9):
            a = math.radians(a0 + 90 * k / 8)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


def _caja_svg(root):
    """(x, y, ancho, alto) del viewBox del SVG, o de sus atributos width/height."""
    vb = [float(v) for v in _NUM.findall(root.get("viewBox", ""))]
    if len(vb) == 4 and vb[2] > 0 and vb[3] > 0:
        return tuple(vb)
    vw, vh = _length(root.get("width"), 300.0), _length(root.get("height"), 150.0)
    if vw <= 0 or vh <= 0:
        raise ValueError("SVG sin tamaño")
    return 0.0, 0.0, vw, vh


def _rasteriza_con_alfa(items, W, H):
    """Dibuja los elementos sobre blanco y recupera el canal alfa a partir de una segunda pasada en negro (cobertura)."""
    import export                                  # el rasterizador de la exportación a PNG
    ss = 2
    cover = [dict(it, fill=(0, 0, 0) if it.get("fill") else None,
                  color=(0, 0, 0) if it.get("color") else None) for it in items]
    w1, h1, rgb = export.render_items(items, W, H, ss, (255, 255, 255))
    _, _, cov = export.render_items(cover, W, H, ss, (255, 255, 255))
    out = bytearray(w1 * h1 * 4)
    for p in range(w1 * h1):
        a = 255 - cov[3 * p]
        o = 4 * p
        if a:
            f = 255.0 / a
            inv = 255 - a
            for c in range(3):
                v = (rgb[3 * p + c] - inv) * f
                out[o + c] = 0 if v < 0 else (255 if v > 255 else int(v))
            out[o + 3] = a
    return w1, h1, bytes(out)


def svg_to_rgba(text, side=SVG_SIDE):
    """Convierte un SVG en un mapa de bits RGBA con fondo transparente.

    Se admiten formas básicas, paths (con curvas y arcos), transformaciones, colores,
    degradados (como color sólido), grupos, <use> y texto sencillo. Lo que no se admite
    (filtros, máscaras, recortes, imágenes enlazadas) se ignora."""
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except ET.ParseError as ex:
        raise ValueError(f"SVG no válido: {ex}")
    if _local(root.tag) != "svg":
        raise ValueError("el archivo no es un SVG")
    elems = {el.get("id"): el for el in root.iter() if el.get("id")}
    vx, vy, vw, vh = _caja_svg(root)
    k = side / max(vw, vh)
    W, H = max(1, int(round(vw * k))), max(1, int(round(vh * k)))
    base = (k, 0.0, 0.0, k, -vx * k, -vy * k)
    items = []
    count = [0]
    SKIP = {"defs", "clippath", "mask", "metadata", "title", "desc", "symbol", "style",
            "lineargradient", "radialgradient", "pattern", "marker", "filter", "script"}

    def add_shape(rings, st, m, closed_stroke=True):
        sc = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0
        fill = _color(st.get("fill", "#000000"), elems)
        stroke = _color(st.get("stroke", "none"), elems)
        sw = _length(st.get("stroke-width"), 1.0) * sc
        pr = [_apply(m, pts) for pts, _ in rings]
        count[0] += sum(len(p) for p in pr)
        if count[0] > 600_000:
            raise ValueError("el SVG es demasiado complejo")
        if fill is not None:
            items.append(dict(k="rings", rings=[p for p in pr if len(p) > 2], fill=fill))
        if stroke is not None:
            for p, (_, closed) in zip(pr, rings):
                if len(p) >= 2:
                    items.append(dict(k="poly" if closed else "line",
                                      pts=[v for xy in p for v in xy], fill=None,
                                      color=stroke, w=sw, dash=None))

    def walk(el, m, inherited):
        tag = _local(el.tag).lower()
        if tag in SKIP:
            return
        st = dict(inherited)
        st.update({kk: vv for kk, vv in _style(el).items()
                   if kk in ("fill", "stroke", "stroke-width", "display", "visibility", "font-size",
                             "text-anchor", "font-weight", "font-style", "font-family")})
        if st.get("display") == "none" or st.get("visibility") == "hidden":
            return
        m = _mul(m, _transform(el.get("transform")))
        count[0] += 1
        if count[0] > 60_000:
            raise ValueError("el SVG es demasiado complejo")
        g = lambda n, d=0.0: _length(el.get(n), d)
        if tag in ("svg", "g", "a"):
            if tag == "svg" and el is not root:
                m = _mul(m, (1, 0, 0, 1, g("x"), g("y")))
            for ch in el:
                walk(ch, m, st)
        elif tag == "use":
            ref = el.get("{http://www.w3.org/1999/xlink}href") or el.get("href") or ""
            tgt = elems.get(ref[1:]) if ref.startswith("#") else None
            if tgt is not None:
                walk(tgt, _mul(m, (1, 0, 0, 1, g("x"), g("y"))), st)
        elif tag == "rect":
            w, h = g("width"), g("height")
            if w > 0 and h > 0:
                rx = g("rx", g("ry"))
                ry = g("ry", rx)
                add_shape([(_rounded_rect(g("x"), g("y"), w, h, rx, ry), True)], st, m)
        elif tag in ("circle", "ellipse"):
            rx = g("r") if tag == "circle" else g("rx")
            ry = g("r") if tag == "circle" else g("ry")
            if rx > 0 and ry > 0:
                add_shape([(_ellipse(g("cx"), g("cy"), rx, ry), True)], st, m)
        elif tag == "line":
            st2 = dict(st, fill="none")
            add_shape([([(g("x1"), g("y1")), (g("x2"), g("y2"))], False)], st2, m)
        elif tag in ("polyline", "polygon"):
            v = [float(x) for x in _NUM.findall(el.get("points", ""))]
            pts = list(zip(v[0::2], v[1::2]))
            if len(pts) >= 2:
                closed = tag == "polygon"
                add_shape([(pts, closed)], st if closed else dict(st, fill=st.get("fill", "#000000")), m)
        elif tag == "path":
            subs = _path(el.get("d", ""))
            if subs:
                add_shape(subs, st, m)
        elif tag == "text":
            txt = " ".join("".join(el.itertext()).split())
            col = _color(st.get("fill", "#000000"), elems)
            if txt and col is not None:
                size = _length(st.get("font-size"), 16.0)
                x, y = _apply(m, [(g("x"), g("y"))])[0]
                sc = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0
                anchor = {"middle": "s", "end": "se"}.get(st.get("text-anchor"), "sw")
                items.append(dict(k="text", pts=[x, y], text=txt, anchor=anchor, color=col,
                                  size=size * sc, family="sans",
                                  bold=st.get("font-weight") in ("bold", "700", "800", "900"),
                                  italic=st.get("font-style") == "italic", underline=False))

    walk(root, base, {})
    if not items:
        raise ValueError("el SVG no tiene nada que dibujar")
    return _rasteriza_con_alfa(items, W, H)
