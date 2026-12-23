"""Panel derecho y barra de herramientas: pestañas, estilos de las herramientas y estado de los botones."""
from model import PROGRAMA_KINDS, TYPES, category_of, subcategory_of


class _Bounds:
    """Lienzo falso que solo anota la zona que ocupa lo dibujado (en píxeles a escala 1)."""

    def __init__(self):
        self.x0 = self.y0 = self.x1 = self.y1 = None

    def _add(self, x, y):
        self.x0 = x if self.x0 is None else min(self.x0, x)
        self.x1 = x if self.x1 is None else max(self.x1, x)
        self.y0 = y if self.y0 is None else min(self.y0, y)
        self.y1 = y if self.y1 is None else max(self.y1, y)

    def _shape(self, *pts, **kw):
        for i in range(0, len(pts) - 1, 2):
            self._add(pts[i], pts[i + 1])
        return 0

    create_line = create_polygon = create_rectangle = create_oval = create_arc = _shape

    def create_text(self, x, y, **kw):               # también cuentan los números de terminal
        font = kw.get("font") or ("", 10)
        try:
            size = abs(int(font[1]))
        except (TypeError, ValueError, IndexError):
            size = 10
        w, h = 0.62 * size * len(str(kw.get("text", ""))), 1.3 * size
        a = kw.get("anchor", "center")
        x0 = x - w if "e" in a and a != "center" else x if "w" in a and a != "center" else x - w / 2
        y0 = y - h if "s" in a and a != "center" else y if "n" in a and a != "center" else y - h / 2
        self._add(x0, y0)
        self._add(x0 + w, y0 + h)
        return 0

    def __getattr__(self, name):                      # cualquier otra llamada se ignora
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: 0
import estilos
from consts import NON_PLACING, SHAPE_MODES, WIRE_CONNECTIONS


class PanelMixin:
    """Panel derecho y barra de herramientas: pestañas, estilos de las herramientas y estado de los botones."""

    props_win = None        # ventana de propiedades abierta (valor por defecto de la clase)

    # ---------------------------------------------------- paneles y barra --
    def _tab_for_mode(self, mode):
        """Página del panel derecho que acompaña a cada herramienta."""
        if mode == "wire":
            return "wire"
        if mode == "shape_text":
            return "text"
        if mode in SHAPE_MODES:
            return mode                       # shape_line / shape_rect / shape_circle
        if mode in ("select", "erase", "zoom_area", "paste"):
            return "props"
        if mode in WIRE_CONNECTIONS:
            return "wire"                                          # las conexiones entre hojas van con los cables
        return "ladder" if self.en_hoja_programa() else "palette"

    def en_hoja_contactos(self):
        """¿Es la hoja actual un diagrama de contactos? (no tiene componentes del esquema)"""
        return self.project.kind == "contactos"

    def en_hoja_funciones(self):
        """¿Es la hoja actual un diagrama de funciones? (tampoco tiene componentes del esquema)"""
        return self.project.kind == "funciones"

    def en_hoja_programa(self):
        """¿Es la hoja actual un diagrama del programa del PLC (de contactos o de funciones)?"""
        return self.project.kind in PROGRAMA_KINDS

    def _ajusta_hoja_programa(self):
        """Al entrar en una hoja de diagrama de contactos o de funciones la paleta de componentes pasa a la de elementos del diagrama; al salir, al revés."""
        if not self.en_hoja_programa():
            if self.panel_tab == "ladder":
                self.panel_tab = "palette"
                self.palette_cat = self.palette_sub = None
            self._lenguaje_panel = None
            return
        if self.panel_tab == "palette":
            self.panel_tab = "ladder"
            self.palette_cat = self.palette_sub = None
        if getattr(self, "_lenguaje_panel", None) != self.project.kind:       # de contactos a funciones (o al revés): otras categorías
            if self._lenguaje_panel_previo():
                self.palette_cat = self.palette_sub = None
                if self.mode not in NON_PLACING and self.mode not in SHAPE_MODES:
                    self.mode = "select"
            self._lenguaje_panel = self.project.kind
        if self.mode not in NON_PLACING and self.mode not in SHAPE_MODES:
            self.mode = "select"

    def _lenguaje_panel_previo(self):
        """¿Enseñaba el panel los elementos de otro lenguaje de programación distinto al de la hoja actual?"""
        return getattr(self, "_lenguaje_panel", None) in PROGRAMA_KINDS

    def set_panel_tab(self, tab):
        """Muestra una página del panel derecho (y lo abre si estaba plegado)."""
        if self.sim:
            return
        if tab == "palette" and self.en_hoja_programa():      # en esa hoja los componentes salen del panel del diagrama
            tab = "ladder"
        if tab == "ladder" and not self.en_hoja_programa():
            return
        # una herramienta activa que no pertenece a esa página se cancela, para no
        # seguir colocando cosas mientras el panel enseña otra
        if self.mode != "select" and self._tab_for_mode(self.mode) != tab:
            self.set_mode("select")
        if tab in ("palette", "ladder") and self.panel_tab != tab:
            self.palette_cat = None               # se entra por la lista de categorías
            self.palette_sub = None
        self.panel_tab = tab
        self.ensure_right()
        self.redraw()

    def ensure_right(self):
        if not self.show_right.get():
            self.show_right.set(True)
            self.toggle_right()

    def draw_symbol_preview(self, cv, ctype, w, h):
        """Dibuja el símbolo de un tipo, ajustado y centrado en el lienzo `cv` (miniatura).

        Primero se dibuja sobre un lienzo falso para medir lo que ocupa de verdad (así los
        símbolos descentrados, como los interruptores con mando a la izquierda, quedan
        centrados y aprovechan todo el espacio)."""
        if ctype == "PROXIMAMENTE":                 # subcategoría aún sin elementos: un cuadrado con un aviso
            cv.create_rectangle(4, h / 2 - 22, w - 4, h / 2 + 22, outline="#6b6b6b", width=2)
            cv.create_text(w / 2, h / 2, text="Próximamente", fill="#6b6b6b", font=("Segoe UI", 8, "bold"))
            return
        comp = dict(id=-1, type=ctype, x=0, y=0, rot=0, flip=0, delay=5.0,
                    label="")                       # la miniatura va sin designación
        saved = (self.cv, self.scale, self.ox, self.oy, self.sim)
        probe = _Bounds()
        self.cv, self.scale, self.ox, self.oy, self.sim = probe, 1.0, 0.0, 0.0, None
        try:
            self.draw_comp(comp)
        finally:
            self.cv, self.scale, self.ox, self.oy, self.sim = saved
        if probe.x0 is None:
            return
        info = TYPES[ctype]
        x0, x1, y0, y1 = probe.x0 - 3, probe.x1 + 3, probe.y0 - 3, probe.y1 + 3   # lo dibujado, texto incluido
        if info["kind"] == "source":                # centrado sobre los bornes (origen descentrado en pares)
            xs = [t[0] for t in info["terms"]]
            cx = (min(xs) + max(xs)) / 2
            half = max(x1 - cx, cx - x0)
            x0, x1 = cx - half, cx + half
        s = min((w - 6) / (x1 - x0), (h - 6) / (y1 - y0), 0.55)
        self.cv, self.scale, self.sim = cv, s, None
        self.ox = w / 2 - s * (x0 + x1) / 2
        self.oy = h / 2 - s * (y0 + y1) / 2
        try:
            self.draw_comp(comp)
        finally:
            self.cv, self.scale, self.ox, self.oy, self.sim = saved

    def pick_component(self, key):
        self.commit_pending()
        if self.panel_tab == "palette":
            self.palette_cat = category_of(key)
            self.palette_sub = subcategory_of(key)
        self.set_mode(key)

    def panel_key(self):
        """Resume qué debe mostrar el panel derecho; solo se reconstruye si cambia."""
        if self.sim:
            return ("sim",)
        if self.panel_tab == "palette":
            return (self.panel_tab, self.palette_cat, self.palette_sub)
        if self.panel_tab == "ladder":
            return ("ladder", self.palette_cat, self.project.kind)         # cada lenguaje tiene sus categorías
        if self.panel_tab == "config":
            return ("config",)
        if self.panel_tab == "wire":
            return ("wire", self.wire_color, self.wire_width, self.wire_tool, self.mode)
        if self.panel_tab == "text":
            return ("text", self._style_key(self.styles["text"]), tuple(self.custom_colors))
        if self.panel_tab in ("shape_line", "shape_rect", "shape_circle"):
            kind = SHAPE_MODES[self.panel_tab]
            return (self.panel_tab, self._style_key(self.styles[kind]),
                    tuple(self.custom_colors))
        return ("sheet", self.cur, self.mode, self.project.name)   # el panel no sigue a la selección

    @staticmethod
    def _style_key(d):
        return tuple(sorted((k, d[k]) for k in d if k in estilos.DEFAULT_STYLES["text"]
                            or k in ("width", "fill", "color", "dashed")))

    def style_for_new(self, kind):
        """Estilo con el que se crea una anotación nueva de ese tipo."""
        return dict(self.styles[kind])

    def _live_shape(self, kind):
        """La anotación recién colocada con la herramienta activa, si sigue seleccionada."""
        sid = self.last_placed
        if sid is not None and self.sel == ("shape", sid):
            s = self.project.shape_by_id(sid)
            if s and s["kind"] == kind:
                return s
        return None

    def set_tool_style(self, kind, **kw):
        """Cambia el estilo de una herramienta: vale para las anotaciones nuevas y para
        la que se acaba de colocar."""
        self.styles[kind].update(kw)
        s = self._live_shape(kind)
        if s:
            self.push_undo()
            for k, v in kw.items():
                if v is None:
                    s.pop(k, None)
                else:
                    s[k] = v
        self.redraw()

    def set_tool_text(self, text, size):
        """Contenido y tamaño del texto: valen para los nuevos y para el recién colocado."""
        s = self._live_shape("text")
        if s and (s.get("text") != text or s.get("size") != size):
            self.push_undo()
            s["text"], s["size"] = text, size
        self.text_value, self.text_size = text, size
        self.redraw()

    def set_shape_style(self, sid, **kw):
        """Cambia el estilo de una anotación existente (None quita la propiedad)."""
        s = self.project.shape_by_id(sid)
        if self.sim or not s:
            return
        self.push_undo()
        for k, v in kw.items():
            if v is None:
                s.pop(k, None)
            else:
                s[k] = v
        self.redraw()
        self.refresh_panel(force=True)

    def refresh_panel(self, force=False):
        if self.side_panel is None:
            return
        key = self.panel_key()
        if force or key != self._panel_key:
            self._panel_key = key
            self.side_panel.rebuild()
        elif key[0] in ("palette", "ladder"):
            self.side_panel.highlight_palette()     # solo cambia la casilla marcada
        if force and self.props_win is not None:
            self.props_win.refresh()

    def open_sheet_properties(self):
        """Abre la ventana con las propiedades de la hoja actual (nombre, tamaño...)."""
        if self.sim:
            return
        from propsdialog import PropsDialog
        self.commit_pending()
        if self.props_win is not None:
            self.props_win.close()
        self.props_win = PropsDialog(self, sheet=True)

    def open_properties(self):
        """Abre la ventana de propiedades del elemento seleccionado (o de la hoja)."""
        if self.sim:
            return
        from propsdialog import PropsDialog
        if self.props_win is not None:
            self.props_win.close()
        self.props_win = PropsDialog(self)

    def update_toolbar(self):
        b = self.tool_btns
        if not b:
            return
        sim = self.sim is not None
        ed = not sim
        mode, tab = self.mode, self.panel_tab
        sel = self.sel
        sel_kind = sel[0] if sel else None
        placing = mode not in NON_PLACING and mode not in SHAPE_MODES
        sel_line = bool(sel_kind == "shape" and self.project.shape_by_id(sel[1])
                        and self.project.shape_by_id(sel[1])["kind"] == "line")

        active = {
            "config": ed and tab == "config",
            "select": ed and mode == "select",
            "component": ed and tab == "palette",
            "ladder": ed and tab == "ladder" and self.en_hoja_contactos(),
            "funciones": ed and tab == "ladder" and self.en_hoja_funciones(),
            "grafcet": ed and tab == "ladder" and self.project.kind == "grafcet",
            "wire": ed and (mode == "wire" or tab == "wire"),
            "delete": ed and mode == "erase",
            "zoom_area": ed and mode == "zoom_area",
            "text": ed and (mode == "shape_text" or tab == "text"),
            "line": ed and (mode == "shape_line" or tab == "shape_line"),
            "rect": ed and (mode == "shape_rect" or tab == "shape_rect"),
            "circle": ed and (mode == "shape_circle" or tab == "shape_circle"),
            "play": sim and not self.sim_paused,
            "pause": sim and self.sim_paused,
        }
        enabled = {
            "config": ed, "new": ed, "open": ed, "save": ed, "pdf": ed, "image": ed,
            "stop": sim, "pause": sim, "step": sim and self.sim_paused,
            "undo": ed and bool(self.undo_stack), "redo": ed and bool(self.redo_stack),
            "copy": ed and bool(self.current_items()), "paste": ed and self.clipboard is not None,
            "select": ed, "component": ed and not self.en_hoja_programa(), "wire": ed,
            "ladder": ed and self.en_hoja_contactos(), "funciones": ed and self.en_hoja_funciones(),
            "grafcet": ed and self.project.kind == "grafcet",
            "rotate": ed and (sel_kind == "comp" or placing),
            "flip": ed and (sel_kind == "comp" or sel_line or placing),
            "delete": ed, "zoom_area": ed,
            "text": ed, "line": ed, "rect": ed, "circle": ed, "picture": ed,
        }
        for name, btn in b.items():
            btn.set_active(active.get(name, False))
            btn.set_enabled(enabled.get(name, True))

    def toggle_left_btn(self):
        self.show_left.set(not self.show_left.get())
        self.toggle_left()

    def toggle_right_btn(self):
        self.show_right.set(not self.show_right.get())
        self.toggle_right()

    def toggle_left(self):
        if self.show_left.get():
            self.paned.add(self.sheets_panel, before=self.cv_frame, minsize=130, width=170,
                           stretch="never")
        else:
            self.paned.forget(self.sheets_panel)
        self.edge_left.set_open(self.show_left.get())
        self.update_toolbar()

    def toggle_right(self):
        if self.show_right.get():
            self.paned.add(self.side_panel, minsize=230, width=300, stretch="never")
        else:
            self.paned.forget(self.side_panel)
        self.edge_right.set_open(self.show_right.get())
        self.update_toolbar()
