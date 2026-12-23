"""Iconos de la barra de herramientas.

Están dibujados aquí con primitivas de tkinter (líneas, polígonos, óvalos), así
que no hacen falta archivos de imagen y el programa sigue siendo un único .exe.
Cada icono se dibuja en una caja de 28x28 dentro de un botón de 32x32.
"""
import math
import tkinter as tk
from consts import BLUE, BLUE_PALE, RED, GREEN, AMBER_PALE, ORANGE, PURPLE, SLATE_DARK, BUTTON, GREY

FG = SLATE_DARK
BG = BUTTON
HOVER = "#dde6ee"
ACTIVE = BLUE_PALE

ICONS = {}


def icon(name):
    def register(fn):
        ICONS[name] = fn
        return fn
    return register


def _ln(c, *pts, col=FG, w=2, dash=None, smooth=False):
    opts = dict(fill=col, width=w, capstyle="round", joinstyle="round")
    if dash:
        opts["dash"] = dash
    if smooth:
        opts["smooth"] = True
    c.create_line(*pts, **opts)


def _lens(c):
    c.create_oval(5, 5, 18, 18, outline=FG, width=2)
    _ln(c, 16.5, 16.5, 23, 23, w=3)


@icon("new")
def _new(c):
    c.create_polygon(5, 3, 15, 3, 20, 8, 20, 24, 5, 24,
                     fill="white", outline=FG, width=2, joinstyle="round")
    _ln(c, 15, 3, 15, 8, 20, 8, w=1)
    c.create_oval(14, 14, 26, 26, fill=BLUE, outline=BLUE)       # distintivo «+»
    _ln(c, 20, 17, 20, 23, col="white", w=2)
    _ln(c, 17, 20, 23, 20, col="white", w=2)


@icon("open")
def _open(c):
    c.create_polygon(3, 6, 10, 6, 12, 9, 21, 9, 21, 23, 3, 23,
                     fill="white", outline=FG, width=2, joinstyle="round")
    c.create_polygon(3, 23, 7, 13, 26, 13, 22, 23,
                     fill=AMBER_PALE, outline=FG, width=2, joinstyle="round")


@icon("save")
def _save(c):
    c.create_rectangle(5, 5, 23, 23, outline=FG, width=2)
    c.create_rectangle(9, 5, 19, 11, fill=FG, outline=FG)
    c.create_rectangle(9, 15, 19, 23, outline=FG, width=2)


def _doc_outline(c):
    c.create_polygon(7, 3, 17, 3, 22, 8, 22, 25, 7, 25,
                     fill="white", outline=FG, width=2, joinstyle="round")
    _ln(c, 17, 3, 17, 8, 22, 8, w=1)


@icon("pdf")
def _pdf(c):
    _doc_outline(c)
    c.create_rectangle(3, 13, 21, 23, fill=RED, outline=RED)
    c.create_text(12, 18, text="PDF", fill="white", font=("Segoe UI", 6, "bold"))


@icon("image")
def _picture(c):
    c.create_rectangle(4, 6, 24, 22, fill="white", outline=FG, width=2)
    c.create_oval(8, 9, 12, 13, fill=ORANGE, outline=ORANGE)
    c.create_polygon(5, 21, 11, 14, 15, 18, 19, 12, 23, 21, fill=GREEN, outline=GREEN)


def _arrow_head(c, x, y, dx, dy, size=5.5):
    """Punta de flecha en (x, y) apuntando en la dirección (dx, dy)."""
    n = math.hypot(dx, dy) or 1
    dx, dy = dx / n, dy / n
    px, py = -dy, dx
    c.create_polygon(x + dx * size, y + dy * size,
                     x - dx * 1.5 + px * size * 0.8, y - dy * 1.5 + py * size * 0.8,
                     x - dx * 1.5 - px * size * 0.8, y - dy * 1.5 - py * size * 0.8,
                     fill=FG, outline=FG, joinstyle="round")


def _curved_arrow(c, mirror):
    cx, cy, r = 14, 16, 7.5
    pts = []
    for k in range(0, 13):
        a = math.radians(-35 + k * 17)
        x, y = cx + r * math.cos(a), cy - r * math.sin(a)
        pts += [28 - x if mirror else x, y]
    _ln(c, *pts, smooth=True)
    a = math.radians(-35 + 12 * 17)
    ex, ey = pts[-2], pts[-1]
    dx, dy = -math.sin(a), -math.cos(a)
    _arrow_head(c, ex, ey, -dx if mirror else dx, dy)


@icon("undo")
def _undo(c):
    _curved_arrow(c, False)


@icon("redo")
def _redo(c):
    _curved_arrow(c, True)


@icon("play")
def _play(c):
    c.create_polygon(9, 5, 9, 23, 23, 14, fill=GREEN, outline=GREEN,
                     width=2, joinstyle="round")


@icon("pause")
def _pause(c):
    c.create_rectangle(8, 6, 12, 22, fill=ORANGE, outline=ORANGE)
    c.create_rectangle(16, 6, 20, 22, fill=ORANGE, outline=ORANGE)


@icon("stop")
def _stop(c):
    c.create_rectangle(7, 7, 21, 21, fill=RED, outline=RED)


@icon("step")
def _step(c):
    c.create_polygon(6, 6, 6, 22, 18, 14, fill=PURPLE, outline=PURPLE,
                     width=2, joinstyle="round")
    c.create_rectangle(20, 6, 23, 22, fill=PURPLE, outline=PURPLE)


@icon("zoom_in")
def _zoom_in(c):
    _lens(c)
    _ln(c, 8.5, 11.5, 14.5, 11.5, col=BLUE)
    _ln(c, 11.5, 8.5, 11.5, 14.5, col=BLUE)


@icon("zoom_out")
def _zoom_out(c):
    _lens(c)
    _ln(c, 8.5, 11.5, 14.5, 11.5, col=BLUE)


@icon("fit")
def _fit(c):
    _ln(c, 6, 11, 6, 6, 11, 6)
    _ln(c, 17, 6, 22, 6, 22, 11)
    _ln(c, 6, 17, 6, 22, 11, 22)
    _ln(c, 22, 17, 22, 22, 17, 22)


@icon("zoom_area")
def _zoom_area(c):
    c.create_rectangle(3, 4, 17, 15, outline=BLUE, width=2, dash=(3, 2))
    c.create_oval(11, 10, 21, 20, outline=FG, width=2)
    _ln(c, 19.5, 18.5, 25, 24, w=3)


@icon("select")
def _select(c):
    c.create_polygon(8, 5, 8, 21, 12.5, 17, 15.5, 23, 18, 22, 15, 16, 21, 16,
                     fill="white", outline=FG, width=2, joinstyle="round")


@icon("wire")
def _wire(c):
    _ln(c, 5, 21, 5, 14, 15, 14, 15, 7, 23, 7)
    c.create_oval(3, 19, 7, 23, fill=BLUE, outline=BLUE)
    c.create_oval(21, 5, 25, 9, fill=BLUE, outline=BLUE)


@icon("component")
def _component(c):
    _ln(c, 14, 3, 14, 10)
    c.create_rectangle(6, 10, 22, 18, outline=FG, width=2)
    _ln(c, 14, 18, 14, 25)


@icon("ladder")
def _ladder(c):
    """Contacto normalmente abierto y bobina: -| |-( )."""
    _ln(c, 1.5, 14, 7.5, 14)
    _ln(c, 7.5, 8, 7.5, 20)
    _ln(c, 11.5, 8, 11.5, 20)
    _ln(c, 11.5, 14, 15.5, 14)
    c.create_arc(15, 4, 27, 24, start=130, extent=100, style="arc", outline=FG, width=2)
    c.create_arc(15, 4, 27, 24, start=-50, extent=100, style="arc", outline=FG, width=2)


@icon("funciones")
def _funciones(c):
    """Bloque de función con su salida a la derecha: una caja y una patilla."""
    c.create_rectangle(7, 8, 18, 20, outline=FG, width=2)
    _ln(c, 18, 14, 23, 14, w=2)


@icon("grafcet")
def _grafcet(c):
    """Una etapa (el cuadrado) y, bajo ella, el enlace con la raya de la transición (simétrica respecto al enlace)."""
    c.create_rectangle(9, 6, 19, 15, outline=FG, width=2)
    c.create_rectangle(13, 15, 15, 25, fill=FG, outline="")      # enlace: píxeles 13 y 14
    c.create_rectangle(10, 21, 18, 23, fill=FG, outline="")      # raya: píxeles 10 a 17, centrada en el enlace


@icon("rotate")
def _rotate(c):
    c.create_arc(6, 6, 22, 22, start=90, extent=270, style="arc", outline=FG, width=2)
    c.create_polygon(18, 15, 26, 15, 22, 9, fill=FG, outline=FG)


@icon("delete")
def _delete(c):
    _ln(c, 7, 7, 21, 21, col=RED, w=3)
    _ln(c, 21, 7, 7, 21, col=RED, w=3)


@icon("props")
def _props(c):
    for y, x in ((8, 9), (14, 18), (20, 11)):
        _ln(c, 5, y, 23, y)
        c.create_oval(x - 2.5, y - 2.5, x + 2.5, y + 2.5, fill=BLUE, outline=BLUE)


@icon("panel_left")
def _panel_left(c):
    c.create_rectangle(4, 6, 24, 22, outline=FG, width=2)
    c.create_rectangle(4, 6, 11, 22, fill=FG, outline=FG)


@icon("panel_right")
def _panel_right(c):
    c.create_rectangle(4, 6, 24, 22, outline=FG, width=2)
    c.create_rectangle(17, 6, 24, 22, fill=FG, outline=FG)


@icon("config")
def _config(c):
    cx = cy = 14
    pts = []
    for k in range(8):                       # contorno con 8 dientes
        a0 = k * math.pi / 4
        for da, rad in ((-0.30, 8.2), (-0.20, 11.6), (0.20, 11.6), (0.30, 8.2)):
            a = a0 + da
            pts += [cx + rad * math.cos(a), cy + rad * math.sin(a)]
    c.create_polygon(*pts, fill=BLUE, outline=BLUE, width=1, joinstyle="round")
    c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=c.cget("bg"), outline=c.cget("bg"))


@icon("copy")
def _copy(c):
    c.create_rectangle(5, 4, 17, 18, outline=FG, width=2)
    c.create_polygon(11, 9, 20, 9, 24, 13, 24, 24, 11, 24,
                     fill="white", outline=FG, width=2, joinstyle="round")


@icon("paste")
def _paste(c):
    c.create_rectangle(5, 6, 21, 24, outline=FG, width=2)
    c.create_rectangle(9, 3, 17, 8, fill=FG, outline=FG)
    c.create_polygon(13, 12, 21, 12, 24, 15, 24, 25, 13, 25,
                     fill="white", outline=BLUE, width=2, joinstyle="round")


@icon("flip")
def _flip(c):
    _ln(c, 14, 3, 14, 25, w=1.5, dash=(2, 2))
    c.create_polygon(11, 8, 11, 22, 3, 22, fill=BLUE_PALE, outline=FG,
                     width=2, joinstyle="round")
    c.create_polygon(17, 8, 17, 22, 25, 22, fill="", outline=FG,
                     width=2, joinstyle="round")


@icon("supply")
def _supply(c):
    # rectángulos rellenos: así todo queda centrado en el mismo píxel
    def bar(x1, y1, x2, y2):
        c.create_rectangle(x1, y1, x2, y2, fill=FG, outline="")
    bar(13, 3, 15, 12)
    bar(5, 11, 23, 13)
    bar(8, 16, 20, 18)
    bar(11, 21, 17, 23)


@icon("text")
def _text(c):
    _ln(c, 6, 23, 14, 5, 22, 23, col=BLUE, w=3)
    _ln(c, 9.3, 17, 18.7, 17, col=BLUE, w=3)


@icon("picture")
def _image(c):
    c.create_rectangle(4, 6, 24, 22, outline=BLUE, width=2)
    _ln(c, 5, 21, 11, 13, 15, 18, 18, 15, 23, 21, col=BLUE, w=2)
    c.create_oval(16, 8, 20, 12, outline=BLUE, width=2)


@icon("line")
def _line(c):
    _ln(c, 6, 22, 22, 6, col=BLUE, w=3)
    c.create_rectangle(3, 20, 8, 25, fill=BLUE, outline=BLUE)
    c.create_rectangle(20, 3, 25, 8, fill=BLUE, outline=BLUE)


@icon("rect")
def _rect(c):
    c.create_rectangle(5, 7, 23, 21, outline=BLUE, width=3)


@icon("circle")
def _circle(c):
    c.create_oval(5, 5, 23, 23, outline=BLUE, width=3)


class IconButton(tk.Canvas):
    """Botón de la barra de herramientas con un icono dibujado."""
    SIZE = 32

    def __init__(self, parent, icon_name, tip, command, on_tip=None):
        super().__init__(parent, width=self.SIZE, height=self.SIZE,
                         highlightthickness=0, bd=0, bg=BG, cursor="hand2")
        self._icon = icon_name
        self._tipText = tip
        self._cmd = command
        self._onTip = on_tip
        self._isActive = False
        self._isHover = False
        self._isEnabled = True
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
        self._paint()

    def _paint(self):
        self.delete("all")
        hover = self._isHover and self._isEnabled
        bg = ACTIVE if self._isActive else HOVER if hover else BG
        self.config(bg=bg)
        ICONS[self._icon](self)
        self.move("all", 2, 2)
        if not self._isEnabled:              # velo para que parezca desactivado
            self.create_rectangle(0, 0, self.SIZE + 2, self.SIZE + 2, fill=bg,
                                  outline="", stipple="gray50")

    def set_active(self, value):
        value = bool(value)
        if value != self._isActive:
            self._isActive = value
            self._paint()

    def set_enabled(self, value):
        value = bool(value)
        if value != self._isEnabled:
            self._isEnabled = value
            self.config(cursor="hand2" if value else "arrow")
            self._paint()

    def _enter(self, _event):
        self._isHover = True
        self._paint()
        if self._onTip:
            self._onTip(self._tipText)

    def _leave(self, _event):
        self._isHover = False
        self._paint()
        if self._onTip:
            self._onTip("")

    def _click(self, _event):
        if self._isEnabled:
            self._cmd()


class EdgeHandle(tk.Canvas):
    """Pestaña con un triángulo para plegar o desplegar un panel lateral.

    Se coloca sobre el borde del lienzo, pegada al panel. El triángulo apunta
    hacia donde se plegaría el panel (si está abierto) o hacia donde se abre
    (si está plegado).
    """
    W, H = 12, 64
    COLOR, COLOR_HOVER = GREY, "#424242"

    def __init__(self, parent, side, command, on_tip=None, tip=""):
        super().__init__(parent, width=self.W, height=self.H, highlightthickness=0,
                         bd=0, bg=self.COLOR, cursor="hand2")
        self._side = side              # "left" o "right": en qué lado está el panel
        self._cmd = command
        self._onTip = on_tip
        self._tipText = tip
        self._isOpen = True
        self._isHover = False
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", lambda _e: self._cmd())
        self._paint()

    def set_open(self, value):
        value = bool(value)
        if value != self._isOpen:
            self._isOpen = value
            self._paint()

    def _paint(self):
        self.delete("all")
        self.config(bg=self.COLOR_HOVER if self._isHover else self.COLOR)
        cy = self.H / 2
        points_left = (self._side == "left") == self._isOpen
        if points_left:
            pts = (8, cy - 6, 8, cy + 6, 3, cy)
        else:
            pts = (4, cy - 6, 4, cy + 6, 9, cy)
        self.create_polygon(*pts, fill="white", outline="white")

    def _enter(self, _event):
        self._isHover = True
        self._paint()
        if self._onTip:
            self._onTip(self._tipText)

    def _leave(self, _event):
        self._isHover = False
        self._paint()
        if self._onTip:
            self._onTip("")
