"""Ayudantes comunes de las pruebas del motor: circuitos de ejemplo (arranque directo, mandos, temporizadores...)."""
import _ruta  # noqa: F401
from model import Document, Project, ensure_dash, term_points
from sim import Simulator


def comp(p, ctype, label):
    return next(c for c in p.comps if c["type"] == ctype and c["label"] == ensure_dash(label))


def _potencia(p, cx=200):
    """Potencia del arranque directo: X_L123, seccionador Q1, fusibles F1, contactor K1,
    térmico F2 y motor M1 (tres columnas a cx-40, cx y cx+40)."""
    p.add_comp("X_L123", cx, 40)
    p.add_comp("DISC3", cx, 140, label="Q1")
    p.add_comp("FUSE3P", cx, 260, label="F1")
    p.add_comp("CONT_P3", cx, 380, label="K1")
    p.add_comp("RT3", cx, 500, label="F2")
    p.add_comp("MOT_JA", cx, 660, label="M1")
    for x in (cx - 40, cx, cx + 40):
        for y1, y2 in ((60, 100), (180, 220), (300, 340), (420, 460), (540, 580)):
            p.add_wire(x, y1, x, y2)


def _mando(p, x0=240):
    """Mando: L - contacto de F2 - S0 - (S1 // K1) - bobina K1 - N, y un piloto H1 con K1."""
    p.add_comp("X_L", x0, 40)
    p.add_wire(x0, 60, x0, 100)
    p.add_comp("TRIP_OL_NC", x0, 140, label="F2")
    p.add_wire(x0, 180, x0, 220)
    p.add_comp("PB_NC", x0, 260, label="S0")
    p.add_wire(x0, 300, x0, 380)
    p.add_comp("PB_NO", x0, 420, label="S1")
    p.add_comp("CONT_NO", x0 + 80, 420, label="K1")          # enclavamiento
    p.add_wire(x0, 340, x0 + 80, 340)
    p.add_wire(x0 + 80, 340, x0 + 80, 380)
    p.add_wire(x0, 460, x0, 540)
    p.add_wire(x0 + 80, 460, x0 + 80, 500)
    p.add_wire(x0 + 80, 500, x0, 500)
    p.add_comp("COIL", x0, 580, label="K1")
    p.add_wire(x0, 620, x0, 660)
    p.add_comp("X_N", x0, 680, rot=2)
    xp = x0 + 160                                              # piloto de marcha
    p.add_comp("X_L", xp, 40)
    p.add_wire(xp, 60, xp, 100)
    p.add_comp("CONT_NO", xp, 140, label="K1")
    p.add_wire(xp, 180, xp, 220)
    p.add_comp("LAMP", xp, 260, label="H1")
    p.add_wire(xp, 300, xp, 660)
    p.add_comp("X_N", xp, 680, rot=2)


def _motor_directo():
    p = Project("Arranque directo")
    _potencia(p)
    _mando(p, x0=360)
    return p


def _motor_dos_hojas():
    d = Document()
    d.sheets[0].name = "Potencia"
    _potencia(d.sheets[0])
    _mando(d.add_sheet("Mando"), x0=240)
    return d


def marcha_paro():
    """Marcha-paro con enclavamiento (autorretención) y piloto."""
    p = Project("Marcha-paro")
    p.add_comp("X_L", 200, 60, label="L")
    p.add_wire(200, 80, 200, 120)
    p.add_comp("PB_NC", 200, 160, label="S0")
    p.add_wire(200, 200, 200, 220)
    p.add_comp("PB_NO", 200, 260, label="S1")
    p.add_comp("CONT_NO", 300, 260, label="K1")
    p.add_wire(200, 220, 300, 220)
    p.add_wire(200, 300, 300, 300)
    p.add_wire(200, 300, 200, 340)
    p.add_comp("COIL", 200, 380, label="K1")
    p.add_wire(200, 420, 200, 440)
    p.add_comp("X_N", 200, 460, rot=2, label="N")
    p.add_comp("X_L", 420, 60, label="L")
    p.add_wire(420, 80, 420, 100)
    p.add_comp("CONT_NO", 420, 140, label="K1")
    p.add_wire(420, 180, 420, 200)
    p.add_comp("LAMP", 420, 240, label="H1")
    p.add_wire(420, 280, 420, 440)
    p.add_comp("X_N", 420, 460, rot=2, label="N")
    return p


def lamp_on(sim, p):
    return sim.is_active(comp(p, "LAMP", "H1"))


def _circuito_temporizador(ctype, **extra):
    p = Project()
    p.add_comp("X_L", 0, 0); p.add_wire(0, 20, 0, 40)
    sw = p.add_comp("SW_NO", 0, 80, label="-S1")             # terminales (0,40) y (0,120)
    p.add_wire(0, 120, 0, 160)
    tm = p.add_comp(ctype, 0, 200, label="-KT1")             # (0,160) y (0,240)
    tm.update(extra)
    p.add_comp("X_N", 0, 260, rot=2)
    return Simulator(p), sw, tm


def _avanza(sim, segundos, paso=0.1):
    for _ in range(int(round(segundos / paso))):
        sim.step(paso)


def _circuito_contador(ctype, dir_alta=False, **extra):
    p = Project()
    p.add_comp("X_L", 80, 80); p.add_wire(80, 100, 80, 140)           # A1
    p.add_comp("X_L", 140, -60)
    pb = p.add_comp("PB_NO", 140, 40, label="-S1")
    p.add_wire(140, -40, 140, 0); p.add_wire(140, 80, 140, 140)         # CU / C
    if dir_alta:
        p.add_comp("X_L", 200, 80); p.add_wire(200, 100, 200, 140)    # CD / DIR
    ct = p.add_comp(ctype, 200, 200, label="-C1")
    ct.update(extra)
    p.add_comp("X_N", 80, 280, rot=2)                                 # A2
    p.add_comp("CONT_NO", 500, 0, label="-C1")
    return Simulator(p), pb, ct, p


def _pulso(sim, pb):
    sim.press(pb["id"]); sim.release(pb["id"])


def _png(w, h, ctype, depth, rows, plte=None, trns=None, interlace=0, filt=0):
    """PNG de prueba con los datos de fila dados (sin filtro o con el filtro indicado)."""
    import struct, zlib

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xffffffff)
    raw = b""
    prev = bytes(len(rows[0]))
    bpp = max(1, {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype] * depth // 8)
    for r in rows:
        if filt == 1:                     # Sub
            f = bytes((r[i] - (r[i - bpp] if i >= bpp else 0)) & 255 for i in range(len(r)))
        elif filt == 2:                   # Up
            f = bytes((a - b) & 255 for a, b in zip(r, prev))
        elif filt == 4:                   # Paeth
            f = bytearray()
            for i in range(len(r)):
                a = r[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                f.append((r[i] - pr) & 255)
            f = bytes(f)
        else:
            f = bytes(r)
        raw += bytes([filt]) + f
        prev = r
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, ctype, 0, 0, interlace))
    if plte:
        out += chunk(b"PLTE", plte)
    if trns:
        out += chunk(b"tRNS", trns)
    return out + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def _motor_con_fases(orden):
    """Motor trifásico alimentado directamente; `orden` = fuentes conectadas a U, V, W."""
    p = Project()
    m = p.add_comp("MOT_JA", 300, 300)
    pts = term_points(m)[:3]
    for k, (name, (x, y)) in enumerate(zip(orden, pts)):
        src = p.add_comp("X_L123", 100 * k, 0)               # bornero L1 L2 L3: se usa un solo borne
        sx, sy = term_points(src)[["L1", "L2", "L3"].index(name)]
        p.add_wire(sx, sy, x, y)
    return p, m


def BOM_KEYS_OK():
    from model import BOM_KEYS
    return "feat" not in BOM_KEYS               # las características no van a la lista de elementos
