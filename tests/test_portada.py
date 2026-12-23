"""Pruebas de la portada (sin tkinter real): datos, imagen y robustez."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import base64, io, struct
import model
import portada


def test_portada_textos_siguen_a_model():
    t = [x[0] for x in portada.textos()]
    assert t[0] == model.APP_NAME
    assert model.APP_VERSION in t[1]
    assert model.APP_YEAR in t[2] and model.APP_AUTHOR in t[2]
    assert t[3] == model.APP_LICENSE
    old = model.APP_VERSION
    model.APP_VERSION = "9.9.9"
    try:
        assert "9.9.9" in portada.textos()[1][0]
    finally:
        model.APP_VERSION = old


def test_portada_imagen_png_valida():
    d = base64.b64decode("".join(portada.PNG_B64))
    assert d[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", d[16:24])
    assert (w, h) == (portada.ANCHO_IMG, portada.ALTO_IMG)


def test_portada_fallo_no_impide_arrancar():
    class Raiz:
        shown = False
        def deiconify(self): self.shown = True
    r = Raiz()
    assert portada.mostrar(r) is None      # Toplevel falla con raíz falsa
    assert r.shown


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("OK ", n)
