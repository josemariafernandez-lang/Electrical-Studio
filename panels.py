"""Paneles laterales: hojas (izquierda) y panel contextual (derecha)."""
import tkinter as tk
from tkinter import ttk
from model import TEMPLATE_KINDS
from consts import SLATE
from panelconst import FONT, FONT_B, FONT_S
from panel_palette import PaletteMixin
from panel_tools import ToolsMixin
from panel_props import PropsMixin
from panel_sim import SimMixin


class SheetsPanel(tk.Frame):
    """Lista de hojas del proyecto con sus acciones."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._busy = False
        tk.Label(self, text="Hojas", font=FONT_B, anchor="w").pack(
            fill=tk.X, padx=6, pady=(6, 2))
        self.lb = tk.Listbox(self, exportselection=False, activestyle="none", font=FONT)
        self.lb.pack(fill=tk.BOTH, expand=True, padx=6)
        self.lb.bind("<<ListboxSelect>>", self._on_select)
        self.lb.bind("<Double-Button-1>", lambda e: app.open_sheet_properties())
        bar = tk.Frame(self)
        bar.pack(fill=tk.X, padx=6, pady=6)
        buttons = [
            ("Nueva", app.cmd_sheet_new),
            ("Duplicar", app.cmd_sheet_duplicate),
            ("Propiedades", app.open_sheet_properties),
            ("Eliminar", app.cmd_sheet_delete),
            ("▲ Subir", lambda: app.cmd_sheet_move(-1)),
            ("▼ Bajar", lambda: app.cmd_sheet_move(1)),
        ]
        for i, (text, fn) in enumerate(buttons):
            tk.Button(bar, text=text, font=FONT_S, command=fn).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=1, pady=1)
        self.btn_update = tk.Button(bar, text="Actualizar", font=FONT_S, command=app.cmd_sheet_update)
        self.btn_update.grid(row=3, column=0, columnspan=2, sticky="ew", padx=1, pady=(6, 1))
        bar.columnconfigure(0, weight=1)
        bar.columnconfigure(1, weight=1)

    def refresh(self):
        self._busy = True
        self.lb.delete(0, tk.END)
        for s in self.app.doc.sheets:
            self.lb.insert(tk.END, "  " + s.name)
        self.lb.selection_clear(0, tk.END)
        self.lb.selection_set(self.app.cur)
        self.lb.see(self.app.cur)
        can = self.app.project.kind in TEMPLATE_KINDS or any(s.referencias for s in self.app.doc.sheets)   # portada, índice y lista; y las referencias cruzadas
        self.btn_update.config(state=tk.NORMAL if can else tk.DISABLED)
        self._busy = False

    def _on_select(self, _event):
        if self._busy:
            return
        sel = self.lb.curselection()
        if sel:
            self.app.switch_sheet(sel[0])


class SidePanel(PaletteMixin, ToolsMixin, PropsMixin, SimMixin, tk.Frame):
    """Panel derecho: cambia según la herramienta y la selección.

    - Simulación en marcha: estado de bobinas, temporizadores, motores y térmicos.
    - Pestaña «Componentes»: paleta para añadir símbolos.
    - Pestaña «Propiedades»: componente, cable u hoja seleccionados.
    """

    def __init__(self, parent, app, dialog=False):
        super().__init__(parent)
        self.app = app
        self.dialog = dialog    # True: es el contenido de la ventana de propiedades
        self.force_sheet = False  # True: la ventana enseña las propiedades de la hoja
        self.live = {}          # widgets que se actualizan en simulación
        self._cache = {}
        self.first_entry = None
        self._keep = []
        self.tons = []
        self.cnts = []
        self.motors = []
        head = tk.Frame(self)
        if not dialog:                    # en la ventana de propiedades el título ya está en su barra
            head.pack(fill=tk.X)
        self.title = tk.Label(head, text="", font=FONT_B, anchor="w")
        self.title.pack(side=tk.LEFT, padx=6, pady=6)
        self.bar = tk.Frame(self)         # franja fija (no se desplaza): botón «Atrás» de la paleta
        # La página que se ve la elige la barra de herramientas (componentes,
        # alimentaciones, configuración) o la selección (propiedades).
        # El cuerpo va en un lienzo con desplazamiento vertical (aparece solo si hace falta).
        self.bar.pack(fill=tk.X, side=tk.TOP)
        self._cv = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        # El hueco de la barra de desplazamiento está siempre reservado: así el contenido no
        # cambia de ancho (y no «salta») al pasar de una página con barra a otra sin ella.
        self._gutter = tk.Frame(self)
        self._sb = ttk.Scrollbar(self._gutter, orient=tk.VERTICAL, command=self._cv.yview)
        self._gutter.configure(width=max(12, min(self._sb.winfo_reqwidth(), 24)))
        self._gutter.pack_propagate(False)
        self._gutter.pack(side=tk.RIGHT, fill=tk.Y)
        self._cv.configure(yscrollcommand=self._on_yscroll)
        self._cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.body = tk.Frame(self._cv, padx=8, pady=2)
        self._win = self._cv.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", self._fit_body)
        self._cv.bind("<Configure>", self._fit_body)
        self._sb_on = False
        # La rueda se escucha en toda la aplicación y se aplica si el puntero está sobre este
        # panel (aunque esté encima de una casilla o un botón de dentro, no solo de la barra).
        SidePanel._panels.append(self)
        if not SidePanel._wheel_bound:
            SidePanel._wheel_bound = True
            for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.bind_all(ev, SidePanel._wheel_all, add="+")
        self.bind("<Destroy>", self._forget)

    def _fit_body(self, _e=None):
        if getattr(self, "_frozen", False):
            return
        self._cv.itemconfigure(self._win, width=self._cv.winfo_width())
        self._cv.configure(scrollregion=self._cv.bbox("all"))

    def _on_yscroll(self, a, b):
        self._sb.set(a, b)
        need = not (float(a) <= 0.0 and float(b) >= 1.0)
        if need != self._sb_on:
            self._sb_on = need
            if need:
                self._sb.place(x=0, y=0, relwidth=1, relheight=1)
            else:
                self._sb.place_forget()
                self._cv.yview_moveto(0)

    _cells = ()                   # casillas de la paleta que se marcan solas según el modo

    _panels = []                  # paneles vivos (el principal y el de la ventana de propiedades)

    _wheel_bound = False

    def _forget(self, e):
        if e.widget is self and self in SidePanel._panels:
            SidePanel._panels.remove(self)

    @staticmethod
    def _wheel_all(e):
        for panel in list(SidePanel._panels):
            try:
                if panel._pointer_inside(e):
                    panel._wheel(e)
                    return
            except tk.TclError:
                continue

    def _pointer_inside(self, e):
        w = self.winfo_containing(e.x_root, e.y_root)
        while w is not None:
            if w is self:
                return True
            w = w.master
        return False

    def _wheel(self, e):
        if not self._sb_on:
            return
        step = -1 if (getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0) else 1
        self._cv.yview_scroll(step * 2, "units")

    # ------------------------------------------------------------ utilidades --
    def _label(self, text, **kw):
        kw.setdefault("font", FONT)
        kw.setdefault("anchor", "w")
        kw.setdefault("justify", tk.LEFT)
        kw.setdefault("wraplength", 220)
        lab = tk.Label(self.body, text=text, **kw)
        lab.pack(fill=tk.X)
        return lab

    def _section(self, text):
        return self._label(text, font=("Segoe UI", 9, "bold"), fg=SLATE,
                           pady=0).pack_configure(pady=(8, 0)) or None

    def _button(self, text, command, **kw):
        kw.setdefault("font", FONT_S)
        b = tk.Button(self.body, text=text, command=command, **kw)
        b.pack(fill=tk.X, pady=1)
        return b

    def _back(self, command):
        """Botón «Atrás» en la franja fija, siempre visible aunque la lista se desplace."""
        b = tk.Button(self.bar, text="‹ Atrás", command=command, anchor="w", font=FONT)
        b.pack(fill=tk.X, padx=8, pady=(0, 2))
        return b

    def _text_area(self, parent, value, height=9):
        """Cuadro de texto de varias líneas, para escribir un párrafo entero. Con barra de
        scroll salvo los de hasta 3 líneas: la barra tiene una altura mínima que los estiraría."""
        box = tk.Frame(parent)
        small = height <= 3
        sb = None if small else ttk.Scrollbar(box, orient=tk.VERTICAL)
        t = tk.Text(box, height=height, width=26, wrap="word", font=FONT, undo=True,
                    relief=tk.SOLID, bd=1, padx=4, pady=1 if height <= 2 else 3)
        if sb:
            t.config(yscrollcommand=sb.set)
            sb.config(command=t.yview)
            sb.pack(side=tk.RIGHT, fill=tk.Y)
        t.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        t.insert("1.0", value)
        if self.first_entry is None:
            self.first_entry = t
        return box, t

    def focus_first(self):
        if isinstance(self.first_entry, tk.Text):
            self.first_entry.focus_set()
            self.first_entry.tag_add("sel", "1.0", "end-1c")
            self.first_entry.mark_set("insert", "end-1c")
            return
        if self.first_entry is not None:
            self.first_entry.focus_set()
            txt = self.first_entry.get() or ""
            self.first_entry.select_range(1 if txt.startswith("-") else 0, tk.END)   # sin el guion
            self.first_entry.icursor(tk.END)

    # -------------------------------------------------------------- reconstruir --
    def rebuild(self):
        app = self.app
        page = (bool(app.sim), self.dialog, app.panel_tab, app.palette_cat, app.palette_sub, app.project.kind)
        top = 0.0
        if page == getattr(self, "_page", None):
            try:
                top = float(self._cv.yview()[0])
            except Exception:
                pass
        same_page = page == getattr(self, "_page", None)
        self._page = page
        self._frozen = same_page       # mientras se rehace, la región de desplazamiento no cambia (sin parpadeos)
        for w in self.body.winfo_children() + self.bar.winfo_children():
            w.destroy()
        self.live, self._cache = {}, {}
        self._keep = []
        self._cells = []
        self.first_entry = None
        app.pending_commit = None
        if self.dialog:
            self._build_props()
        elif app.sim:
            self._build_sim()
        elif app.panel_tab == "palette":
            self._build_palette()
        elif app.panel_tab == "ladder":
            self._build_ladder()
        elif app.panel_tab == "config":
            self._build_config()
        elif app.panel_tab == "wire":
            self._build_wire()
        elif app.panel_tab == "text":
            self._build_text()
        elif app.panel_tab in ("shape_line", "shape_rect", "shape_circle"):
            self._build_shape_tool()
        else:
            self._build_props()
        # el panel solo se desplaza por voluntad del usuario: misma página, misma posición
        self._frozen = False
        try:
            self.update_idletasks()
            self._fit_body()
            self._cv.yview_moveto(top)
        except Exception:
            pass
