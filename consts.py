"""Colores y constantes de la interfaz."""

# ---- paleta común (todos los colores repetidos del programa salen de aquí) ----
WHITE = "#ffffff"
BLACK = "#000000"
INK = "#222222"                # trazo normal de esquemas y textos
BLUE = "#1976d2"               # azul principal: selección, conexiones, potencial N
BLUE_PALE = "#bbdefb"          # fondo de un elemento activo o marcado
BLUE_GUIDE = "#42a5f5"         # líneas auxiliares del cursor
RED = "#d32f2f"                # rojo principal: fase L, bobina alimentada, avisos
RED_PALE = "#ef9a9a"           # relleno de un dispositivo disparado
GREEN = "#2e7d32"              # verde principal: activo, motor en marcha
GREEN_PALE = "#c8e6c9"         # relleno de un motor o carga activos
AMBER_PALE = "#ffe082"         # relleno de una bobina activa
ORANGE = "#ef6c00"
PURPLE = "#7b1fa2"
BROWN = "#8d5a2b"              # fase L1
SLATE = "#455a64"              # anotaciones y textos secundarios
SLATE_DARK = "#37474f"
SLATE_MID = "#607d8b"
SLATE_LIGHT = "#b0bec5"        # separadores
TABLE = "#cfd8dc"              # mesa de trabajo, fuera de la hoja
BUTTON = "#f0f0f0"             # fondo de barras y botones
GREY = "#757575"

COL_BG = TABLE            # fondo de la mesa de trabajo, fuera de la hoja
COL_SHEET = WHITE         # papel
COL_GRID = "#a8a8a8"
COL_LINE = INK
COL_SEL = BLUE
COL_L = RED
COL_N = BLUE
COL_PHASE = {"L": COL_L, "N": COL_N, "L1": BROWN, "L2": BLACK, "L3": "#9e9e9e",
             "PE": "#9e9d24", "+": RED, "-": BLACK,
             "AN": "#8e24aa"}          # señal analógica (0-10 V): morado
COL_IDLE = "#555555"
WIRE_PE = "PE"                 # color especial del cable de tierra: verde con rayas amarillas
PE_GREEN = "#2e9e4a"
PE_YELLOW = "#fdd835"
COL_NOTE = SLATE            # color de las anotaciones (texto, líneas, formas)

# modos que no son «colocar un componente»
NON_PLACING = ("select", "wire", "erase", "zoom_area", "paste")

# herramientas de anotación: modo -> tipo de forma
SHAPE_MODES = {"shape_text": "text", "shape_line": "line",
               "shape_rect": "rect", "shape_circle": "circle"}

# holgura (unidades del esquema) con la que se dibuja un símbolo aunque su centro quede
# fuera de la pantalla: el mayor mide unas 280 de ancho y las designaciones sobresalen
COMP_MARGIN = 320

TICK_MS = 50
DEFAULT_VIEW = (1.0, 120.0, 60.0)

# Conexiones entre hojas: herramientas de colocación que aparecen en la página de los cables
WIRE_CONNECTIONS = ("CONN_OUT", "CONN_IN")
