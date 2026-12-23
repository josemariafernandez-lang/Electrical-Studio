"""Fuentes, colores y tablas de datos de los paneles laterales."""
from consts import WIRE_PE
from consts import BLUE, BROWN, GREY, INK, ORANGE, PURPLE, RED, SLATE_MID

FONT = ("Segoe UI", 9)
FONT_S = ("Segoe UI", 8)
FONT_CAP = ("Segoe UI", -10)                    # nombres bajo las miniaturas de la paleta
FONT_B = ("Segoe UI", 10, "bold")
MUTED = SLATE_MID
WIRE_COLORS = [(BROWN, "Marrón"), (GREY, "Gris"), (INK, "Negro"),
               (BLUE, "Azul"), (WIRE_PE, "Tierra (PE): verde-amarillo"),
               (RED, "Rojo"), (ORANGE, "Naranja"), (PURPLE, "Violeta"),
               ("#fdd835", "Amarillo"), ("#2e9e4a", "Verde"), ("#f8a5c2", "Rosa")]
WIRE_WIDTHS = [1, 2, 4, 6]            # grosores 1 a 4 (en píxeles del esquema)
WIRE_BUNDLE_WIDTH = WIRE_WIDTHS[3]    # los haces de 3 cables se dibujan con el grosor 4
# herramientas de cable: clave -> descripción. «1» = un cable (color elegido); F = 3 cables con
# los colores de fase (marrón, negro, gris); v = primer tramo vertical; s = escalonado.
WIRE_TOOLS = {
    "1": "Cable",
    "Fv": "3 cables L1 L2 L3 (marrón, negro, gris)",
    "Fvs": "3 cables L1 L2 L3 (marrón, negro, gris), escalonados",
}
WIRE_TOOL_GRID = [("1", "Fv"), (None, "Fvs")]
SHAPE_MODES_PANEL = {"shape_line": "line", "shape_rect": "rect", "shape_circle": "circle"}
