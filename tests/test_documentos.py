"""Pruebas de los documentos: imágenes, listas de elementos, portada e índice, textos y PDF.
Ejecutar: python tests/test_documentos.py [texto] (test_sim.py también las ejecuta)."""
import os
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document, Project
from _sim_comun import BOM_KEYS_OK, _png


def test_imagenes_png_y_svg():
    import imagenes, export
    from model import Document
    # RGBA con transparencia (y cada filtro)
    rows = [bytes([255, 0, 0, 255, 0, 255, 0, 0, 0, 0, 255, 128]),
            bytes([10, 20, 30, 255, 40, 50, 60, 0, 70, 80, 90, 255])]
    for f in (0, 1, 2, 4):
        w, h, px = imagenes.decode_png(_png(3, 2, 6, 8, rows, filt=f))
        assert (w, h) == (3, 2) and px == b"".join(rows), f
    assert px[7] == 0 and px[11] == 128, "la capa transparente se conserva"
    # RGB, gris, gris con alfa, paleta con transparencia
    w, h, px = imagenes.decode_png(_png(2, 1, 2, 8, [bytes([1, 2, 3, 4, 5, 6])]))
    assert px == bytes([1, 2, 3, 255, 4, 5, 6, 255])
    w, h, px = imagenes.decode_png(_png(2, 1, 0, 8, [bytes([9, 200])]))
    assert px == bytes([9, 9, 9, 255, 200, 200, 200, 255])
    w, h, px = imagenes.decode_png(_png(2, 1, 4, 8, [bytes([50, 7, 60, 255])]))
    assert px == bytes([50, 50, 50, 7, 60, 60, 60, 255])
    w, h, px = imagenes.decode_png(_png(4, 1, 3, 2, [bytes([0b00011011])],
                                        plte=bytes([255, 0, 0, 0, 255, 0, 0, 0, 255, 9, 9, 9]),
                                        trns=bytes([0, 255])))
    assert px[3] == 0 and px[7] == 255 and px[8:11] == bytes([0, 0, 255]), "paleta con tRNS"
    w, h, px = imagenes.decode_png(_png(1, 1, 2, 16, [bytes([255, 0, 128, 0, 0, 0])]))
    assert px == bytes([255, 128, 0, 255]), "16 bits"
    # entrelazado Adam7 (2x2: pasos 1, 6 y 7 con un píxel cada uno)
    import struct, zlib
    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xffffffff)
    pix = [bytes([i * 10, i * 10, i * 10]) for i in range(4)]
    raw = b"\0" + pix[0] + b"\0" + pix[1] + b"\0" + pix[2] + b"\0" + pix[3]
    # orden de los pasos para 2x2: (0,0) paso 1; (1,0) paso 6; (0,1) paso 7 con 2 píxeles
    raw = b"\0" + pix[0] + b"\0" + pix[1] + b"\0" + pix[2] + pix[3]
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 1))
           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    w, h, px = imagenes.decode_png(png)
    got = [px[4 * i:4 * i + 3] for i in range(4)]
    assert got == pix, got
    # ida y vuelta, remuestreo y reducción
    big = bytes([200, 100, 50, 255] * 64)
    assert imagenes.decode_png(imagenes.encode_png(8, 8, big)) == (8, 8, big)
    assert len(imagenes.resize(big, 8, 8, 20, 5)) == 20 * 5 * 4
    assert imagenes.reduce_box(big, 8, 8, 2)[:2] == (4, 4)
    # SVG: rectángulo rojo con un círculo y un trazo; fondo transparente
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50">'
           '<rect x="10" y="10" width="30" height="30" fill="#ff0000"/>'
           '<circle cx="75" cy="25" r="15" fill="blue" stroke="black" stroke-width="2"/>'
           '<path d="M0 0 L5 0 L5 5 Z M60 5 a5 5 0 0 1 10 0" fill="none" stroke="green"/></svg>')
    w, h, px = imagenes.svg_to_rgba(svg, 200)
    assert (w, h) == (200, 100)
    def at(x, y):
        o = 4 * (y * w + x)
        return tuple(px[o:o + 4])
    assert at(50, 50)[3] > 250 and at(50, 50)[:3][0] > 240, at(50, 50)       # dentro del rectángulo
    assert at(100, 10)[3] == 0, "fuera de las formas es transparente"
    assert at(150, 50)[2] > 240 and at(150, 50)[3] > 250, at(150, 50)       # dentro del círculo
    try:
        imagenes.svg_to_rgba("<html/>")
        raise AssertionError("debía fallar")
    except ValueError:
        pass
    # imagen como anotación: se guarda, se copia y se exporta
    p = Project("img")
    b64 = __import__("base64").b64encode(imagenes.encode_png(2, 2, bytes([255, 0, 0, 255] * 4))).decode()
    s = p.add_shape("image", 0, 0, 40, 40, img=b64, iw=2, ih=2, iname="x.png")
    assert s["kind"] == "image" and s["iw"] == 2 and s["img"] == b64
    from model import shape_hit, shape_bbox
    assert shape_hit(s, 20, 20) and not shape_hit(s, 200, 200)
    q = Project("copia")
    q.from_dict(p.to_dict())
    assert q.shapes[0]["img"] == b64
    ref = q.paste(dict(kind="shape", data=q.shapes[0]), 100, 0)
    assert q.shape_by_id(ref[1])["img"] == b64 and q.shape_by_id(ref[1])["x1"] == 100
    rec = export.Recorder()
    rec.create_rgba(0, 0, 40, 40, (2, 2, bytes([255, 0, 0, 255] * 4)))
    rec.create_line(0, 0, 40, 40, fill="#000000", width=1)
    import tempfile, os
    with tempfile.TemporaryDirectory() as d:
        export.write_png(os.path.join(d, "a.png"), rec.items, 40, 40)
        w2, h2, px2 = imagenes.decode_png(open(os.path.join(d, "a.png"), "rb").read())
        assert (w2, h2) == (40, 40) and px2[4 * (5 * 40 + 30):4 * (5 * 40 + 30) + 3] == bytes([255, 0, 0])
        export.write_pdf(os.path.join(d, "a.pdf"), [(rec.items, 40, 40)])
        pdf = open(os.path.join(d, "a.pdf"), "rb").read()
        assert b"/SMask" in pdf and b" Do " in pdf and pdf.startswith(b"%PDF")


def test_lista_de_materiales():
    import plantilla
    d = Document()
    fuerza = d.sheets[0]
    for i in range(30):
        c = fuerza.add_comp("MT3P", 100 + (i % 10) * 160, 100 + (i // 10) * 200, 0, label=f"-Q{i + 1}")
        c.update(maker="Schneider", ref=f"A9F{i}", desc="Interruptor automático magnetotérmico C 3P 16A")
    lamp = fuerza.add_comp("LAMP", 40, 40, 0, label="-H1")
    bom = d.add_sheet("Lista")
    cur = d.sheets.index(bom)
    rows, pages = plantilla.fill_bom(d, cur)
    assert rows == 31 and pages >= 2, "30 magnetotérmicos y la lámpara: no caben en una hoja"
    assert [s.name for s in d.sheets][-1] == f"Lista ({pages})"
    txt = [s["text"] for s in bom.shapes if s["kind"] == "text"]
    assert "-Q1" in txt and "Fabricante" in txt and "/1.A1" in txt or "/1.B1" in txt
    names = [s.name for s in d.sheets]
    plantilla.fill_bom(d, cur)
    assert [s.name for s in d.sheets] == names, "repetir no crea hojas nuevas"
    fuerza.comps = fuerza.comps[:3]
    assert plantilla.fill_bom(d, cur) == (3, 1) and len(d.sheets) == 2, "sobran páginas: se quitan"
    # contactos: solo con el tick; mismo designador: fila doble
    fuerza.comps = [x for x in fuerza.comps if x["label"] in ("-Q1",)]
    fuerza.comps[0].update(maker="Siemens", loc="Panel de montaje", comment="Base", ref="3NW7033")
    k = fuerza.add_comp("CONT_NO", 40, 40, 0, label="-Q1")
    assert plantilla.fill_bom(d, cur) == (1, 1) and not any(
        s["text"] == "Contacto" for s in bom.shapes if s["kind"] == "text")
    k.update(bom=True, comment="Fusible", ref="3NW8103-1", maker="Siemens", loc="Panel de montaje")
    assert plantilla.fill_bom(d, cur) == (1, 1), "un designador, una fila (doble)"
    txt = [s["text"] for s in bom.shapes if s["kind"] == "text"]
    assert txt.count("Siemens") == 1 and txt.count("Panel de montaje") == 1, "datos iguales: celda fundida"
    assert "Base" in txt and "Fusible" in txt and "3NW7033" in txt and "3NW8103-1" in txt
    xl = fuerza.add_comp("X_L", 300, 40, 0, label="-X1")
    assert plantilla.fill_bom(d, cur)[0] == 2, "los borneros también entran"
    # muchas piezas con el mismo designador y sin datos: una sola línea, sin hojas absurdas
    fuerza.comps = [fuerza.add_comp("X_L123", 40 + 20 * i, 300, 0, label="-X3") for i in range(25)]
    assert plantilla.fill_bom(d, cur) == (1, 1)
    assert sum(1 for s in bom.shapes if s["kind"] == "text" and s["text"] == "-X3") == 1
    for i, x in enumerate(fuerza.comps):
        x["ref"] = f"R{i}"                          # borneros: se ignoran los repetidos, aunque difieran
    assert plantilla.fill_bom(d, cur) == (1, 1)
    assert [s["text"] for s in bom.shapes if s["kind"] == "text"].count("R0") == 1
    fuerza.comps = [fuerza.add_comp("MT3P", 40 + 20 * i, 300, 0, label="-Q9") for i in range(25)]
    for i, x in enumerate(fuerza.comps):
        x["ref"] = f"R{i}"                          # no borneros con datos distintos: varias filas, mismo Nº
    rows, pages = plantilla.fill_bom(d, cur)
    assert rows == 1 and all(s["text"] != "" for s in bom.shapes if s["kind"] == "text")
    bom.paper = "A3"                                 # en A3 también: más ancho y con más filas por hoja
    fuerza.comps = [fuerza.add_comp("MT3P", 100 + 40 * i, 300, 0, label=f"-Q{i + 1}") for i in range(40)]
    rows, pages = plantilla.fill_bom(d, cur)
    assert rows == 40 and pages == 3 and all(s.paper == "A3" for s in d.sheets[-3:])
    assert max(s["x2"] for s in bom.shapes if s["kind"] == "line") <= 2600 - 20
    c = Project().add_comp("MT3P", 0, 0)
    assert "maker" not in c


def test_texto_con_caja_y_alineacion():
    import estilos
    from model import shape_bbox, SHAPE_STYLE_KEYS
    assert "w" in SHAPE_STYLE_KEYS and "align" in SHAPE_STYLE_KEYS
    t = dict(kind="text", x1=0, y1=0, x2=0, y2=0, size=14, align="justify",
             text="uno dos tres cuatro cinco seis siete ocho nueve diez\nfin")
    libre = estilos.layout_text(t)
    assert libre["w"] <= 40 * libre["measure"](" ") + 1e-6, "sin caja, como mucho 40 espacios"
    corto = estilos.layout_text(dict(t, text="Texto"))
    assert len(corto["lines"]) == 1 and corto["w"] < 40 * corto["measure"](" ")
    caja = dict(t, w=60)
    lay = estilos.layout_text(caja)
    assert len(lay["lines"]) > 2 and lay["w"] == 60
    assert all(ln[1] <= 60 for ln in lay["lines"] if " " in ln[0]), "cada línea cabe en la caja"
    assert lay["lines"][-1][2] is False, "la última línea no se justifica"
    assert any(ln[2] for ln in lay["lines"]), "las cortadas por el ancho sí"
    b = shape_bbox(caja)
    assert abs((b[2] - b[0]) - 60) < 1e-6 and b[3] - b[1] > shape_bbox(t)[3] - shape_bbox(t)[1]
    assert estilos.DEFAULT_STYLES["line"]["dashed"] is False


def test_portada_e_indice_sin_recortes():
    import plantilla, estilos
    p = Project()
    plantilla.add_cover(p, 1780, 1260, "Cinta recogedora residuos")
    tit = next(s for s in p.shapes if s["kind"] == "text" and s["text"].startswith("Proyecto"))
    assert tit["x1"] == 28 and tit["w"] == 1712 and tit["align"] == "center"
    ciudades = sorted(s["w"] for s in p.shapes if s.get("text") == "41703 Dos Hermanas (Sevilla)")
    assert ciudades == [617, 758]
    q = Project()
    plantilla.add_index(q, 1780, 1260, ["Portada", "Mando"], dict(date_drawn="04/12/2026",
                        author="José María Fernández Olmo"))
    aut = [s for s in q.shapes if s.get("text", "").startswith("José")]
    heads = [s for s in q.shapes if s.get("text") == "Autor"][0]
    xs = sorted({s["x1"] for s in q.shapes if s["kind"] == "line" and s["x1"] == s["x2"]})
    celda = (xs[-2], xs[-1])
    sp = estilos.layout_text(dict(text=" ", size=aut[0]["size"], w=10 ** 6))["measure"](" ")
    assert celda[1] - celda[0] >= 28 * sp, "columna Autor: al menos 28 espacios"
    assert all(celda[0] < s["x1"] < celda[0] + 30 for s in aut), "el autor empieza en su celda"
    assert all(s["w"] >= 28 * sp and s.get("align") == "center" for s in aut)
    ec = next(s for s in p.shapes if s.get("text") == "Empresa/Cliente")
    assert ec["y1"] == 276, "Empresa/Cliente subido una cuadrícula (antes 296)"


def test_lista_respeta_saltos_de_linea():
    import plantilla
    ln = plantilla._wrap("Base portafusibles 3P \n3 x Fusible 10x38mm", 18, False, 2000)
    assert ln == ["Base portafusibles 3P", "3 x Fusible 10x38mm"], ln
    assert plantilla._wrap("uno\n\n  \ndos", 18, False, 2000) == ["uno", "dos"]
    larga = plantilla._wrap("palabra " * 80, 18, False, 300)
    assert len(larga) == plantilla.BOM_MAXLINES and larga[-1].endswith("…")


def test_datos_visibles_en_el_esquema():
    import export, symbols
    from consts import BLUE
    p = Project()
    c = p.add_comp("COIL", 100, 100, 0)
    c.update(feat="3P 32A\n690V", maker="Solera", ref="S24FH")

    def textos():
        R = export.Recorder()
        symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000000",
                               sel_color="#00f", pot_color=lambda v: "#000", selected=False)
        return [it for it in R.items if it["k"] == "text"]
    assert not any("Solera" in it["text"] for it in textos()), "sin casilla marcada no se dibuja"
    c.update(show_feat=True, show_maker=True)
    tx = textos()
    azules = [it for it in tx if it["color"] == export.parse_color(BLUE)]
    assert [it["text"] for it in azules] == ["3P 32A", "690V", "Solera"], "ref sin marcar no sale"
    nombre = next(it for it in tx if it["text"] == c["label"])
    assert all(it["pts"][1] > nombre["pts"][1] for it in azules), "van debajo de la designación"
    assert azules[0]["size"] < nombre["size"]
    q = Project()
    q.paste(dict(kind="comp", data=dict(c)), 0, 0)
    assert q.comps[0].get("feat") == c["feat"] and q.comps[0].get("show_feat") is True
    d = Project()
    d.add_comp("COIL", 0, 0).update(feat="a")
    from plantilla import bom_groups
    assert BOM_KEYS_OK()


def test_incluir_en_lista_para_todos():
    from model import in_bom, Document
    import plantilla
    d = Document()
    sh = d.sheets[0]
    mot = sh.add_comp("MOT_JA", 100, 100)
    cont = sh.add_comp("CONT_NO", 200, 100)
    fuente = sh.add_comp("CONN_IN", 300, 100)
    assert in_bom(mot) and not in_bom(cont) and not in_bom(fuente), "valores por omisión, como antes"
    cont["bom"] = True
    fuente["bom"] = True
    mot["bom"] = False
    assert not in_bom(mot) and in_bom(cont) and in_bom(fuente)
    etiquetas = {l for _, l, _ in plantilla.bom_groups(d)}
    assert cont["label"] in etiquetas and fuente["label"] in etiquetas and mot["label"] not in etiquetas
    q = Project()
    q.paste(dict(kind="comp", data=dict(mot)), 0, 0)
    assert q.comps[0].get("bom") is False, "al copiar se conserva la exclusión"


def test_indice_agrupa_las_listas_de_elementos():
    import plantilla
    nombres = ["Portada", "Índice", "Fuerza", "Mando", "Lista de elementos", "Lista de elementos (2)",
               "Lista de elementos (3)"]
    tipos = ["portada", "indice", "esquema", "esquema", "lista", "lista", "lista"]
    assert plantilla.index_rows(nombres, tipos)[-1] == ("Lista de elementos", "5-7")
    assert len(plantilla.index_rows(nombres, tipos)) == 5
    assert plantilla.index_rows(nombres[:5], tipos[:5])[-1] == ("Lista de elementos", "5")
    assert plantilla.index_rows(["A", "B"])[1] == ("B", "2")
    p = Project()
    plantilla.add_index(p, 1780, 1260, nombres, dict(date_drawn="", author=""), tipos)
    assert any(s.get("text") == "5-7" for s in p.shapes)
    assert not any(s.get("text") == "Lista de elementos (2)" for s in p.shapes)


def test_reparto_de_texto_en_cache():
    import estilos
    t = dict(text="uno dos tres " * 60, size=30, w=720, align="justify")
    a = estilos.layout_text(t)
    assert estilos.layout_text(dict(t)) is a, "mismo texto y estilo: se reutiliza el reparto"
    assert estilos.layout_text(dict(t, w=500)) is not a
    assert estilos.layout_text(dict(t, text=t["text"] + "x")) is not a
    for (txt, w, wrapped), ws in zip(a["lines"], a["words"]):
        assert (ws is not None) == (len(ws or []) > 0)
        assert w <= 720 + 1e-6 or len(txt.split(" ")) == 1


def test_pdf_ajusta_el_ancho_del_texto():
    import export
    R = export.Recorder()
    R.create_text(100, 50, text="Proyecto: Linea procesado residuos urbanos", anchor="center",
                  font=("Segoe UI", -80, "bold"), width=1500)
    it = R.items[0]
    assert it["width"] == 1500
    st = export._page_stream(R.items, dict(k=1, ox=0, oy=0, page_h=200))
    assert b"100.00 Tz" not in st, "si la letra del PDF es más ancha que la de pantalla, se comprime"
    R2 = export.Recorder()
    R2.create_text(100, 50, text="Hola", anchor="center", font=("Segoe UI", -80), width=5000)
    assert b"100.00 Tz" in export._page_stream(R2.items, dict(k=1, ox=0, oy=0, page_h=200)), "nunca se ensancha"


def test_version_y_licencia():
    import model, os
    assert model.APP_VERSION == "0.1.0" and "PolyForm Noncommercial" in model.APP_LICENSE
    txt = open(os.path.join(os.path.dirname(model.__file__), "LICENSE"), encoding="utf-8").read()
    assert model.APP_AUTHOR in txt and model.APP_LICENSE_URL in txt and "Required Notice" in txt


def ejecutar(solo=None):
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")


def test_autoguardado_escribe_recupera_y_borra():
    import os
    import tempfile
    import autoguardado
    from model import Document
    base = tempfile.mkdtemp()
    assert autoguardado.lee_meta(base) is None
    d = Document()
    d.sheets[0].add_comp("LD_NO", 100, 100)
    assert autoguardado.escribe(d, "C:/proyectos/uno.pjt", base)
    ruta, hora = autoguardado.lee_meta(base)
    assert ruta == "C:/proyectos/uno.pjt" and hora > 0
    d2 = Document()
    d2.load(autoguardado.ruta_copia(base))
    assert [c["type"] for c in d2.sheets[0].comps] == ["LD_NO"], "la copia contiene el proyecto"
    assert not [f for f in os.listdir(base) if f.endswith(".tmp")], "no quedan temporales"
    autoguardado.borra(base)
    assert autoguardado.lee_meta(base) is None and not autoguardado.existe(base)
    assert autoguardado.escribe(d, "", "/proc/no/se/puede/escribir") is False, "un fallo al escribir no lanza excepciones"


def test_autoguardado_solo_con_cambios_y_recuperacion():
    import tempfile
    import autoguardado
    from model import Document
    original = autoguardado.carpeta
    autoguardado.carpeta = lambda b=tempfile.mkdtemp(): b            # carpeta de pruebas, no la del usuario
    try:
        class Falsa:
            def __init__(self):
                self.doc, self.path, self.dirty = Document(), "p.pjt", False
                self.agenda, self.cargados = [], []

            def after(self, ms, f):
                self.agenda.append(ms)

            def _autoguarda(self):
                autoguardado.autoguarda(self)

            def update_status(self):
                pass

            def _load_doc(self, doc, path=None):
                self.cargados.append(path)
                self.doc, self.path, self.dirty = doc, path, False
                autoguardado.borra()

        a = Falsa()
        autoguardado.autoguarda(a)
        assert a.agenda == [5 * 60 * 1000], "se repite cada 5 minutos"
        assert not autoguardado.existe(), "sin cambios no se escribe nada"
        a.dirty = True
        a.doc.sheets[0].add_comp("LD_NC", 100, 100)
        autoguardado.autoguarda(a)
        assert autoguardado.existe() and autoguardado.lee_meta()[0] == "p.pjt"
        autoguardado.ofrece_recuperar(a, lambda t: False, print)           # el usuario no quiere recuperarla
        assert not autoguardado.existe() and not a.cargados, "se descarta"
        autoguardado.escribe(a.doc, "p.pjt")
        textos = []
        autoguardado.ofrece_recuperar(a, lambda t: textos.append(t) or True, print)
        assert "p.pjt" in textos[0] and a.cargados == ["p.pjt"] and a.dirty, "se recupera y queda pendiente de guardar"
        assert [c["type"] for c in a.doc.sheets[0].comps] == ["LD_NC"]
        assert autoguardado.existe(), "la copia sigue hasta que se guarde"
    finally:
        autoguardado.carpeta = original


def test_guardar_y_salir_borran_la_copia_automatica():
    src = open(os.path.join(os.path.dirname(__file__), "..", "filesio.py"), encoding="utf-8").read()
    assert src.split("def cmd_save(self)")[1].split("def cmd_save_as")[0].count("autoguardado.borra()") == 1
    assert "autoguardado.borra()" in src.split("def on_close")[1] and "autoguardado.borra()" in src.split("def _load_doc")[1].split("def cmd_new")[0]


def test_portada_logo_en_la_esquina_inferior_izquierda():
    import base64, portada
    png = base64.b64decode("".join(portada.LOGO_B64))
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    ancho = int.from_bytes(png[16:20], "big")
    assert ancho == 68 and 0 < portada.LOGO_X < 0.1 and 0.9 < portada.LOGO_Y < 1.0, "el logo cabe en la esquina inferior izquierda"
