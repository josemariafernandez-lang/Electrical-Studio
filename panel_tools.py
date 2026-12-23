"""Herramientas de cables, formas y texto del panel derecho (colores, grosores, estilos)."""
import tkinter as tk
from tkinter import colorchooser, ttk
from tema import wire
from tkinter import font as tkfont
import estilos
from consts import PE_GREEN, PE_YELLOW, WIRE_PE
from consts import BLUE, BLUE_PALE, BUTTON, INK, SLATE_DARK, SLATE_LIGHT, TABLE, WHITE
ICON_FG = SLATE_DARK                            # color de los iconos de la barra de herramientas
from panelconst import FONT, FONT_S, MUTED, SHAPE_MODES_PANEL, WIRE_COLORS, WIRE_TOOLS, WIRE_TOOL_GRID, WIRE_WIDTHS


class ToolsMixin:
    """Herramientas de cables, formas y texto del panel derecho (colores, grosores, estilos)."""

    @staticmethod
    def _paint_color(cv, col, x0, y0, x1, y1, faded=False):
        """Rectángulo del color de un cable; el de tierra va a rayas verdes y amarillas."""
        def fade(c):
            c = c.lstrip("#")
            r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
            return "#%02x%02x%02x" % tuple(int(v * 0.35 + 232 * 0.65) for v in (r, g, b))
        if col == WIRE_PE:                          # verde con rayas amarillas en diagonal
            green, yellow = PE_GREEN, PE_YELLOW
            if faded:
                green, yellow = fade(green), fade(yellow)
            cv.create_rectangle(x0, y0, x1, y1, fill=wire(green), outline="")
            h = y1 - y0
            for k in range(-3, int((x1 - x0) / 7) + 2):
                xa = x0 + k * 7                     # raya de abajo-izquierda a arriba-derecha
                sx, sy, ex_, ey = xa, y1, xa + h, y0
                if sx < x0:
                    sx, sy = x0, y1 - (x0 - xa)
                if ex_ > x1:
                    ex_, ey = x1, y0 + (ex_ - x1)
                if sx < ex_ and sy > ey:
                    cv.create_line(sx, sy, ex_, ey, fill=wire(yellow), width=3)
        else:
            cv.create_rectangle(x0, y0, x1, y1, fill=wire(fade(col) if faded else col), outline="")
        cv.create_rectangle(x0, y0, x1, y1, outline="#9e9e9e" if faded else SLATE_DARK)

    def _style_pickers(self, color, width, set_color, set_width, colors_on=True):
        """Muestras de color y de grosor; la elegida aparece marcada.
        Con colors_on=False los colores se ven apagados y no se pueden elegir."""
        self._section("Color")
        grid = tk.Frame(self.body)
        grid.pack(fill=tk.X, pady=(2, 0))
        for i, (col, name) in enumerate(WIRE_COLORS):
            cur = colors_on and col == color
            cv = tk.Canvas(grid, width=30, height=24, highlightthickness=2, bg=BUTTON,
                           highlightbackground=BLUE if cur else BUTTON,
                           cursor="hand2" if colors_on else "arrow")
            self._paint_color(cv, col, 3, 3, 28, 22, faded=not colors_on)
            if colors_on:
                cv.bind("<Button-1>", lambda e, c=col: set_color(c))
                cv.bind("<Enter>", lambda e, n=name: self.app.show_tip(n))
            self._keep.append(cv)
            row, column = (0, i) if i < 5 else (1, i - 5)
            cv.grid(row=row, column=column, padx=1, pady=1)
        self._section("Grosor")
        row = tk.Frame(self.body)
        row.pack(fill=tk.X, pady=(2, 0))
        for n, wd in enumerate(WIRE_WIDTHS, 1):
            cur = (wd == width)
            cv = tk.Canvas(row, width=34, height=26, highlightthickness=2,
                           highlightbackground=BLUE if cur else TABLE,
                           bg=WHITE, cursor="hand2")
            cv.create_line(5, 13, 29, 13, width=wd, fill=INK)
            cv.bind("<Button-1>", lambda e, w=wd: set_width(w))
            cv.pack(side=tk.LEFT, padx=2)
            cv.bind("<Enter>", lambda e, n=n: self.app.show_tip(f"Grosor {n}"))

    def _wire_tool_icon(self, parent, key):
        """Casilla de una herramienta de cable: dibuja cómo quedan los cables."""
        app = self.app
        cur = app.wire_tool == key
        cv = tk.Canvas(parent, width=46, height=40, highlightthickness=2, bg=WHITE,
                       highlightbackground=BLUE if cur else TABLE, cursor="hand2")
        if key == "1":                                  # el mismo icono de la barra de herramientas, ampliado
            def at(x, y):                               # su caja de 28x28 -> esta casilla
                return 23 + (x - 14) * 1.7, 20 + (y - 14) * 1.7
            pts = [at(*p) for p in ((5, 21), (5, 14), (15, 14), (15, 7), (23, 7))]
            cv.create_line(*[v for p in pts for v in p], fill=ICON_FG, width=4, capstyle=tk.ROUND,
                           joinstyle=tk.ROUND)
            for x, y in ((5, 21), (23, 7)):
                px, py = at(x, y)
                cv.create_oval(px - 3.6, py - 3.6, px + 3.6, py + 3.6, fill=BLUE, outline=BLUE)
        else:
            cols = app.bundle_colors_for(key)
            stag = key.endswith("s")
            for k in range(3):
                x, y2 = 12 + 11 * k, (33 - 9 * k) if stag else 33
                cv.create_line(x, 7, x, y2, fill=cols[k], width=4, capstyle=tk.ROUND)

        def pick(_e=None):
            app.set_wire_tool(key)
        cv.bind("<Button-1>", pick)
        cv.bind("<Enter>", lambda e: app.show_tip(WIRE_TOOLS[key]))
        self._keep.append(cv)
        return cv

    # ------------------------------------------------- estilos de anotaciones --
    def _act(self, fn):
        """Aplica antes lo que se esté escribiendo en el panel y luego la acción."""
        def run(*_):
            self.app.commit_pending()
            fn()
        return run

    def _color_picker(self, title, current, on_pick, transparent=False):
        """Paleta de Paint, fila de colores propios, «Transparente» y «Editar colores»."""
        app = self.app
        self._section(title)
        cur = (current or "").lower()

        def swatch(parent, color, row, col, on_click):
            sel = bool(color) and color.lower() == cur
            c = tk.Canvas(parent, width=14, height=14, highlightthickness=2,
                          highlightbackground=BLUE if sel else TABLE,
                          bg=color or BUTTON, cursor="hand2")
            c.grid(row=row, column=col, padx=1, pady=1)
            c.bind("<Button-1>", on_click)
            return c

        grid = tk.Frame(self.body)
        grid.pack(fill=tk.X, pady=(2, 0))
        for i, color in enumerate(estilos.PAINT_COLORS):
            swatch(grid, color, i // 10, i % 10, self._act(lambda c=color: on_pick(c)))
        grid2 = tk.Frame(self.body)
        grid2.pack(fill=tk.X, pady=(4, 0))
        for i, color in enumerate(app.custom_colors):
            if color:
                swatch(grid2, color, 0, i, self._act(lambda c=color: on_pick(c)))
            else:                                     # hueco libre: abre el editor
                swatch(grid2, None, 0, i,
                       self._act(lambda: self._edit_colors(current, on_pick)))
        row = tk.Frame(self.body)
        row.pack(fill=tk.X, pady=(4, 0))
        if transparent:
            off = not current
            tk.Button(row, text="Transparente", font=FONT_S,
                      relief=tk.SUNKEN if off else tk.RAISED, bd=3 if off else 2,
                      command=self._act(lambda: on_pick(None))).pack(side=tk.LEFT, padx=(0, 4))
        tk.Button(row, text="Editar colores…", font=FONT_S,
                  command=self._act(lambda: self._edit_colors(current, on_pick))
                  ).pack(side=tk.LEFT)

    def _edit_colors(self, current, on_pick):
        app = self.app
        res = colorchooser.askcolor(color=current or WHITE, parent=app,
                                    title="Editar colores")
        hexc = res[1] if res else None
        if not hexc:
            return
        hexc = hexc.upper()
        slots = app.custom_colors
        if hexc not in slots and hexc not in estilos.PAINT_COLORS:
            if None in slots:
                slots[slots.index(None)] = hexc
            else:
                slots.pop(0)
                slots.append(hexc)
        on_pick(hexc)

    def _width_row(self, current, widths, on_pick):
        self._section("Grosor")
        row = tk.Frame(self.body)
        row.pack(fill=tk.X, pady=(2, 0))
        for wd in widths:
            cur = (wd == current)
            cv = tk.Canvas(row, width=30, height=24, highlightthickness=2,
                           highlightbackground=BLUE if cur else TABLE,
                           bg=WHITE, cursor="hand2")
            cv.create_line(5, 12, 25, 12, width=wd, fill=INK)
            cv.bind("<Button-1>", self._act(lambda w=wd: on_pick(w)))
            cv.pack(side=tk.LEFT, padx=1)

    def _line_controls(self, kind, style, set_style):
        """Color de línea, grosor, tipo (sólido o discontinuo) y, en rectángulo y círculo, relleno."""
        self._color_picker("Color de la línea", style.get("color"),
                           lambda c: set_style(color=c))
        self._width_row(style.get("width", 2), estilos.SHAPE_WIDTHS,
                        lambda w: set_style(width=w))
        self._section("Tipo de línea")
        row = tk.Frame(self.body)
        row.pack(fill=tk.X, pady=(2, 0))
        for dashed, text in ((False, "Sólido"), (True, "Discontinuo")):
            cur = bool(style.get("dashed")) == dashed
            cv = tk.Canvas(row, width=84, height=24, highlightthickness=2, bg=WHITE,
                           highlightbackground=BLUE if cur else TABLE, cursor="hand2")
            cv.create_line(6, 12, 78, 12, width=2, fill=INK, dash=(6, 4) if dashed else None)
            cv.bind("<Button-1>", self._act(lambda d=dashed: set_style(dashed=d)))
            cv.pack(side=tk.LEFT, padx=1)
        if kind in ("rect", "circle"):
            self._color_picker("Relleno", style.get("fill"), lambda c: set_style(fill=c),
                               transparent=True)

    def _text_controls(self, style, set_style, align=True):
        """Fuente, negrita, cursiva, subrayado y color del texto."""
        app = self.app
        self._section("Fuente")
        if app.font_families is None:
            try:
                fams = {f for f in tkfont.families(app) if not f.startswith("@")}
            except Exception:
                fams = set()
            fams.add(estilos.DEFAULT_FAMILY)
            app.font_families = sorted(fams, key=str.lower)
        var = tk.StringVar(value=style.get("family") or estilos.DEFAULT_FAMILY)
        box = ttk.Combobox(self.body, textvariable=var, values=app.font_families,
                           state="readonly")
        box.pack(fill=tk.X, pady=(2, 0))
        box.bind("<<ComboboxSelected>>", self._act(lambda: set_style(family=var.get())))
        row = tk.Frame(self.body)
        row.pack(fill=tk.X, pady=(4, 0))
        for key, label, font in (("bold", "N", ("Segoe UI", 10, "bold")),
                                 ("italic", "K", ("Segoe UI", 10, "italic")),
                                 ("underline", "S", ("Segoe UI", 10, "underline"))):
            on = bool(style.get(key))
            b = tk.Button(row, text=label, font=font, width=3,
                          relief=tk.SUNKEN if on else tk.RAISED, bd=3 if on else 2,
                          command=self._act(lambda k=key, v=not on: set_style(**{k: v})))
            b.pack(side=tk.LEFT, padx=(0, 3))
        tk.Label(row, text="Negrita · Cursiva · Subrayado", font=FONT_S, fg=MUTED
                 ).pack(side=tk.LEFT, padx=4)
        if align:
            self._section("Alineación")
            arow = tk.Frame(self.body)
            arow.pack(fill=tk.X, pady=(2, 0))
            cur_align = style.get("align") or "left"
            for key, label in estilos.TEXT_ALIGNS:
                on = cur_align == key
                tk.Button(arow, text=label, font=FONT_S, width=9 if key == "justify" else 8,
                          relief=tk.SUNKEN if on else tk.RAISED, bd=3 if on else 2,
                          command=self._act(lambda k=key: set_style(align=k))
                          ).pack(side=tk.LEFT, padx=(0, 2))
        self._color_picker("Color del texto", style.get("color"),
                           lambda c: set_style(color=c))

    def _build_shape_tool(self):
        app = self.app
        kind = SHAPE_MODES_PANEL[app.panel_tab]
        names = {"line": "Añadir línea", "rect": "Añadir rectángulo",
                 "circle": "Añadir círculo"}
        self.title.config(text=names[kind])
        self._line_controls(kind, app.styles[kind],
                            lambda **kw: app.set_tool_style(kind, **kw))

    def _build_text(self):
        app = self.app
        self.title.config(text="Añadir texto")
        form = tk.Frame(self.body)
        form.pack(fill=tk.X, pady=(2, 0))
        form.columnconfigure(1, weight=1)
        size = tk.StringVar(value=str(app.text_size))
        e_size = self._entry_row(form, 0, "Tamaño", size)

        def commit():
            try:
                new_size = max(6, min(200, int(float(size.get().replace(",", ".")))))
            except ValueError:
                new_size = app.text_size
            size.set(str(new_size))
            app.set_tool_text("Texto", new_size)

        e_size.bind("<Return>", lambda ev: (commit(), app.cv.focus_set()))
        e_size.bind("<FocusOut>", lambda ev: commit())
        app.pending_commit = commit
        self._text_controls(app.styles["text"], lambda **kw: app.set_tool_style("text", **kw),
                            align=False)

    def _build_wire(self):
        app = self.app
        self.title.config(text="Conexiones")

        def set_color(c):
            app.wire_color = c
            app.refresh_panel(force=True)
            app.redraw()

        def set_width(w):
            app.wire_width = w
            app.redraw()

        tools = tk.Frame(self.body)
        tools.pack(fill=tk.X, pady=(8, 0))
        for r, keys in enumerate(WIRE_TOOL_GRID):
            for c, key in enumerate(keys):
                if key:
                    self._wire_tool_icon(tools, key).grid(row=r, column=c, padx=3, pady=2)
        bundle = app.wire_tool != "1"                   # los haces llevan sus propios colores
        self._style_pickers(app.wire_color, app.wire_width, set_color, set_width,
                            colors_on=not bundle)
        self._section("Conexiones dentro de la hoja" if app.project.es_programa else "Conexiones entre hojas")
        for key, text in (("CONN_OUT", "Conexión de salida"), ("CONN_IN", "Conexión de entrada")):
            self._conn_tool(key, text)

    def _conn_tool(self, key, text):
        """Herramienta de conexión entre hojas: miniatura del símbolo y su nombre al lado."""
        app = self.app
        current = app.mode == key
        normal = BLUE_PALE if current else WHITE
        row = tk.Frame(self.body)
        row.pack(fill=tk.X, pady=3)
        box = tk.Frame(row, bg=normal, cursor="hand2", highlightthickness=2 if current else 1,
                       highlightbackground=BLUE if current else SLATE_LIGHT)
        box.pack(side=tk.LEFT)
        cell = tk.Canvas(box, width=110, height=50, bg=normal, cursor="hand2",
                         highlightthickness=0)
        cell.pack()
        app.draw_symbol_preview(cell, key, 110, 50)
        lab = tk.Label(row, text=text, font=FONT, anchor="w", justify="left", wraplength=90)
        lab.pack(side=tk.LEFT, padx=(8, 0))
        for w in (box, cell, lab):
            w.bind("<Button-1>", lambda e, k=key: app.do(app.pick_component, k))
        self._keep.append(cell)
