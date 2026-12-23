"""Editor gráfico y visor de simulación (tkinter, sin dependencias externas).

Espacio de trabajo: barra de herramientas arriba, hojas del proyecto a la
izquierda, lienzo en el centro y panel contextual a la derecha (propiedades,
componentes o estado de la simulación). Las operaciones están repartidas en mixins:
panelctl, canvasview, actions, sheetsops, filesio, mouse, simctl y drawing.
"""
import copy
import json
import os
import tkinter as tk
from tkinter import ttk

import model
from model import APP_NAME, Document
import dialogs
import estilos
import ejemplos
from icons import EdgeHandle, IconButton, BG as BAR_BG
from panels import SheetsPanel, SidePanel
from consts import COL_BG, DEFAULT_VIEW
import tema
from tema import ThemedCanvas
from panelctl import PanelMixin
from canvasview import ViewMixin
from actions import ActionsMixin
from sheetsops import SheetsMixin
from filesio import FilesMixin
from mouse import MouseMixin
from simctl import SimMixin
from drawing import DrawMixin
from consts import RED, SLATE, SLATE_LIGHT


class App(tk.Tk, PanelMixin, ViewMixin, ActionsMixin, SheetsMixin, FilesMixin, MouseMixin, SimMixin, DrawMixin):
    def __init__(self):
        super().__init__()
        self._init_ventana()
        self._first_fit, self._fit_job = True, None
        self._init_documento()
        self._init_edicion()
        self._init_simulacion()
        self._init_espacio_de_trabajo()

        self._build_menu()
        tema.install()
        self._build_ui()
        self._bind_keys()
        if self.dark_mode.get():
            self._apply_theme()
        self.redraw()

    def _init_ventana(self):
        self.withdraw()                        # oculta hasta que acabe la portada
        self.title(APP_NAME)
        try:                                   # icono de la ventana: señal de riesgo eléctrico
            from iconapp import PNG_B64
            self._app_icon = tk.PhotoImage(data=PNG_B64)
            self.iconphoto(True, self._app_icon)
        except Exception:
            pass
        self.geometry("1280x820")
        self.minsize(900, 600)
        try:                                   # arranca maximizada
            self.state("zoomed")
        except Exception:
            try:
                self.attributes("-zoomed", True)
            except Exception:
                pass

    def _init_documento(self):
        self.doc = Document()
        self.cur = 0                   # hoja activa
        self.path = None
        self.dirty = False
        self.dev_wins = {}                 # id -> ventana de mandos de un dispositivo real abierta
        self.enlace = None                 # conexión Modbus con la instalación (mientras se simula)
        self.modbus_win = None             # ventana de relaciones con la tabla Modbus

    def _init_edicion(self):
        # vista
        self.scale, self.ox, self.oy = DEFAULT_VIEW
        # edición
        self.mode = "select"           # select | wire | shape_* | <tipo de componente>
        self.ghost_rot = 0
        self.ghost_flip = 0
        self.last_placed = None
        self.multi = []                # selección múltiple: lista de (tipo, ref)
        self.band = None               # rectángulo de selección en curso (coords del mundo)
        self.gdrag = None              # arrastre de un grupo de elementos
        self.xdrag = None              # arrastre de la tabla de referencias cruzadas de un componente
        self.eraser = []               # ids de la cruz roja de la herramienta borrar
        self.sel = None                # ("comp", id) | ("wire", índice) | ("shape", id) | ("xref", id): la tabla de referencias cruzadas de un componente
        self.wire_start = None
        self.shape_start = None        # inicio de una línea/rectángulo/círculo en curso
        self.wire_shift = False        # Mayús pulsada al tender un cable (tramo recto)
        self.shape_shift = False       # Mayús pulsado al dibujar (cuadrado, círculo, recta)
        self.sdrag = None              # arrastre de una anotación (mover o cambiar tamaño)
        self.clipboard = None          # lista de elementos copiados (sirve entre hojas)
        self.drag = None               # [id, offx, offy, movido, fotografía]
        self.pan_last = None
        self.mouse_w = (0, 0)
        self.undo_stack, self.redo_stack = [], []

    def _init_simulacion(self):
        # simulación
        self.sim = None
        self.sim_paused = False
        self.sim_last_t = 0.0
        self.sim_pressed = None
        self._motion_job = None        # movimiento de ratón pendiente de procesar
        self._queued_move = None
        self._queued_hover = None
        self.props_win = None          # ventana de propiedades abierta
        self.sim_stuck = set()      # pulsadores que se quedaron accionados (ratón soltado fuera)
        self._tick_id = None

    def _init_espacio_de_trabajo(self):
        # espacio de trabajo
        self.styles = copy.deepcopy(estilos.DEFAULT_STYLES)   # estilo por herramienta
        self.custom_colors = [None] * estilos.CUSTOM_SLOTS     # colores editados por el usuario
        self.font_families = None
        self.text_value = "Texto"      # contenido y tamaño de los textos nuevos
        self.text_size = 14
        self.wire_color = RED      # color de los cables nuevos
        self.wire_tool = "1"           # «1» cable; F (3 cables de fase) + v/h (primer tramo vertical/horizontal) + s (escalonado)
        self.bundle_pts = []           # recorrido del haz de 3 cables en curso (cable L1)
        self.wire_width = 2            # grosor de los cables nuevos
        self._cursor = None
        self.wire_n0 = 0               # cables que había al empezar la cadena actual
        self.hover_pt = None           # punto de conexión bajo el ratón (modo cable)
        self.palette_sub = None        # subcategoría abierta dentro de la categoría
        self.palette_cat = None        # categoría abierta en «Nuevo componente» (None = lista)
        self.panel_tab = "palette"     # al abrir se ve la paleta de componentes (props | palette | ...)
        self.pending_commit = None     # aplica lo escrito en un campo del panel
        self._panel_key = None
        self._win_title = None
        self.side_panel = None
        self.sheets_panel = None
        self.tool_btns = {}
        self.btn_bg = self.cget("bg")
        self.show_left = tk.BooleanVar(value=True)
        self.show_right = tk.BooleanVar(value=True)
        prefs = self._load_prefs()                  # ajustes del programa (no del proyecto)
        self._grid_global = bool(prefs.get("show_grid", True))     # cuadrícula del programa; una hoja puede llevar la suya (Project.grid)
        self.show_grid = tk.BooleanVar(value=self._grid_global)
        self.show_guides = tk.BooleanVar(value=prefs.get("show_guides", False))
        self.show_conns = tk.BooleanVar(value=prefs.get("show_conns", False))
        self.dark_mode = tk.BooleanVar(value=bool(prefs.get("dark_mode", False)))
        self._guides = None                         # ids de las líneas auxiliares del cursor
        self.cursor_in = False                      # el puntero está sobre el lienzo
        self.sim_speed = tk.DoubleVar(value=1.0)
        self.edge_left = None
        self.edge_right = None

    @property
    def sel(self):
        return self._sel

    @sel.setter
    def sel(self, value):
        """Seleccionar un elemento (o ninguno) anula la selección múltiple."""
        self._sel = value
        self.multi = []
        self.last_placed = None          # anotación recién colocada (sus estilos siguen vivos)

    def set_selection(self, items):
        """Fija la selección a partir de una lista de elementos."""
        items = list(dict.fromkeys(items))
        if len(items) >= 2:
            self.sel = None
            self.multi = items
        else:
            self.sel = items[0] if items else None

    def current_items(self):
        if self.multi:
            return list(self.multi)
        return [self.sel] if self.sel and self.sel[0] != "xref" else []         # la tabla de referencias no se copia ni se corta

    def is_selected(self, ref):
        return ref == self._sel or ref in self.multi

    @property
    def project(self):
        """La hoja activa."""
        return self.doc.sheets[self.cur]

    # ------------------------------------------------------------------ UI --
    def _build_menu(self):
        mb = self.menubar = tk.Menu(self)

        m = tk.Menu(mb, tearoff=0)
        m.add_command(label="Nuevo", accelerator="Ctrl+N", command=self.cmd_new)
        m.add_command(label="Abrir...", accelerator="Ctrl+O", command=self.cmd_open)
        m.add_command(label="Guardar", accelerator="Ctrl+S", command=self.cmd_save)
        m.add_command(label="Guardar como...", command=self.cmd_save_as)
        m.add_separator()
        m.add_command(label="Exportar PDF...", command=self.cmd_export_pdf)
        m.add_command(label="Exportar imagen...", command=self.cmd_export_png)
        m.add_separator()
        ex = tk.Menu(m, tearoff=0)
        for key, (title, _) in ejemplos.EJEMPLOS.items():
            ex.add_command(label=title, command=lambda k=key: self.cmd_example(k))
        m.add_cascade(label="Ejemplos", menu=ex)
        m.add_separator()
        m.add_command(label="Salir", command=self.on_close)
        mb.add_cascade(label="Archivo", menu=m)

        m = tk.Menu(mb, tearoff=0)
        m.add_command(label="Deshacer", accelerator="Ctrl+Z", command=self.cmd_undo)
        m.add_command(label="Rehacer", accelerator="Ctrl+Y", command=self.cmd_redo)
        m.add_separator()
        m.add_command(label="Cortar", accelerator="Ctrl+X", command=self.cmd_cut)
        m.add_command(label="Copiar", accelerator="Ctrl+C", command=self.cmd_copy)
        m.add_command(label="Pegar", accelerator="Ctrl+V", command=self.cmd_paste)
        m.add_command(label="Duplicar", accelerator="Ctrl+D", command=self.cmd_duplicate)
        m.add_separator()
        m.add_command(label="Rotar", accelerator="R", command=self.cmd_rotate)
        m.add_command(label="Voltear", accelerator="F", command=self.cmd_flip)
        m.add_command(label="Eliminar", accelerator="Supr", command=self.cmd_delete)
        m.add_command(label="Propiedades…", command=self.open_properties)
        mb.add_cascade(label="Editar", menu=m)

        m = sim_menu = tk.Menu(mb, tearoff=0, postcommand=lambda: self._sim_menu_state(sim_menu))
        m.add_command(label="Iniciar", accelerator="F5", command=self.sim_start)
        m.add_command(label="Conectar todos los circuitos", accelerator="F5",
                      command=self.sim_connect_all)
        m.add_command(label="Pausar / reanudar", accelerator="Espacio", command=self.sim_pause_toggle)
        m.add_command(label="Avanzar 1 s (en pausa)", accelerator="Intro", command=self.sim_step_once)
        m.add_command(label="Detener", accelerator="Esc", command=self.sim_stop)
        m.add_separator()
        sp = tk.Menu(m, tearoff=0)
        for value, text in ((0.5, "×0,5"), (1.0, "×1 (normal)"), (2.0, "×2"), (5.0, "×5"),
                            (10.0, "×10")):
            sp.add_radiobutton(label=text, variable=self.sim_speed, value=value)
        m.add_cascade(label="Velocidad de simulación", menu=sp)
        m.add_separator()
        m.add_command(label="Configuración entradas/salidas", command=self.open_modbus)
        mb.add_cascade(label="Simulación", menu=m)

        m = tk.Menu(mb, tearoff=0)
        m.add_checkbutton(label="Mostrar cuadrícula", variable=self.show_grid,
                          command=self._grid_toggled)
        m.add_checkbutton(label="Mostrar líneas auxiliares del cursor", variable=self.show_guides,
                          command=self._prefs_changed)
        m.add_checkbutton(label="Mostrar conexiones", variable=self.show_conns,
                          command=self._prefs_changed)
        m.add_separator()
        m.add_checkbutton(label="Modo oscuro", variable=self.dark_mode,
                          command=self._theme_changed)
        mb.add_cascade(label="Ver", menu=m)

        m = tk.Menu(mb, tearoff=0)
        m.add_command(label=f"Acerca de {APP_NAME}", command=self.cmd_about)
        mb.add_cascade(label="Ayuda", menu=m)
        self.config(menu=mb)

    def cmd_about(self):
        dialogs.show_about(self)

    # --------------------------------------------------- ajustes del programa --
    @staticmethod
    def _prefs_path():
        return os.path.join(os.path.expanduser("~"), ".electrical_studio.json")

    def _load_prefs(self):
        try:
            with open(self._prefs_path(), encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _apply_theme(self):
        """Pone el lienzo en modo claro u oscuro (fondo de la mesa incluido)."""
        tema.apply(self, bool(self.dark_mode.get()))
        self._grid_cache = None

    def _theme_changed(self):
        self._apply_theme()
        self.refresh_panel(force=True)          # la paleta y los formularios se dibujan de nuevo
        self._prefs_changed()

    def _grid_toggled(self):
        """La opción del menú actúa sobre la hoja activa si lleva su propia cuadrícula; si no, sobre la del programa."""
        if self.project.grid is not None:
            self.project.grid = bool(self.show_grid.get())
        else:
            self._grid_global = bool(self.show_grid.get())
        self._prefs_changed()

    def _prefs_changed(self):
        """Guarda los ajustes (cuadrícula, líneas auxiliares) y redibuja."""
        try:
            with open(self._prefs_path(), "w", encoding="utf-8") as f:
                json.dump({"show_grid": self._grid_global,
                           "show_guides": bool(self.show_guides.get()),
                           "show_conns": bool(self.show_conns.get()),
                           "dark_mode": bool(self.dark_mode.get())}, f)
        except OSError:
            pass
        self.redraw()

    def _build_toolbar(self):
        SEP = None
        spec = [
            # grupo 1: configuración y proyecto
            ("config", "Configuración", lambda: self.set_panel_tab("config")),
            ("new", "Nuevo proyecto (Ctrl+N)", self.cmd_new),
            ("open", "Abrir proyecto (Ctrl+O)", self.cmd_open),
            ("save", "Guardar proyecto (Ctrl+S)", self.cmd_save),
            ("pdf", "Exportar a PDF", self.cmd_export_pdf),
            ("image", "Exportar la hoja actual a imagen (PNG)", self.cmd_export_png),
            SEP,
            # grupo 2: simulación
            ("play", "Simular (F5)", self.sim_start),
            ("stop", "Parar simulación", self.sim_stop),
            ("pause", "Pausar / reanudar simulación", self.sim_pause_toggle),
            ("step", "Simular paso a paso (avanza 1 segundo)", self.sim_step_once),
            SEP,
            # grupo 3: zoom
            ("zoom_in", "Acercar", self.zoom_in),
            ("zoom_out", "Alejar", self.zoom_out),
            ("fit", "Hoja completa (Ctrl+0)", self.zoom_fit),
            ("zoom_area", "Ajustar zoom a ventana: dibuja un cuadro sobre la zona que quieras "
                          "ampliar", lambda: self.set_mode("zoom_area")),
            SEP,
            # grupo 4: edición
            ("undo", "Deshacer (Ctrl+Z)", self.cmd_undo),
            ("redo", "Rehacer (Ctrl+Y)", self.cmd_redo),
            ("copy", "Copiar (Ctrl+C)", self.cmd_copy),
            ("paste", "Pegar (Ctrl+V)", self.cmd_paste),
            SEP,
            # grupo 5: herramientas del esquema
            ("select", "Seleccionar / mover (Esc)", lambda: self.set_mode("select")),
            ("component", "Nuevo componente", lambda: self.set_panel_tab("palette")),
            ("wire", "Conexiones: dibujar cables (W)", lambda: self.set_mode("wire")),
            ("rotate", "Rotar (R)", self.cmd_rotate),
            ("flip", "Voltear (F)", self.cmd_flip),
            ("delete", "Borrar: clic en lo que quieras eliminar, Esc para terminar "
                       "(Supr borra la selección)", lambda: self.set_mode("erase")),
            ("ladder", "Diagrama de contactos: elementos del programa del PLC (solo en la hoja de diagrama de contactos)",
             lambda: self.set_panel_tab("ladder")),
            ("funciones", "Diagrama de funciones: elementos del programa del PLC (solo en la hoja de diagrama de funciones)",
             lambda: self.set_panel_tab("ladder")),
            ("grafcet", "GRAFCET: etapas, transiciones y acciones (solo en la hoja GRAFCET)",
             lambda: self.set_panel_tab("ladder")),
            SEP,
            # grupo 6: anotaciones
            ("text", "Añadir texto", lambda: self.set_mode("shape_text")),
            ("line", "Añadir línea (Mayús: recta)", lambda: self.set_mode("shape_line")),
            ("rect", "Añadir rectángulo (Mayús: cuadrado)", lambda: self.set_mode("shape_rect")),
            ("circle", "Añadir círculo (Mayús: círculo perfecto)",
             lambda: self.set_mode("shape_circle")),
            ("picture", "Insertar imagen (PNG con transparencia o SVG)", self.cmd_insert_image),
        ]
        for item in spec:
            if item is SEP:
                tk.Frame(self.toolbar, width=1, bg=SLATE_LIGHT).pack(
                    side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
                continue
            name, tip, fn = item
            b = IconButton(self.toolbar, name, tip, lambda fn=fn: self.do(fn),
                           on_tip=self.show_tip)
            b.pack(side=tk.LEFT, padx=1, pady=2)
            self.tool_btns[name] = b
        self.tip_label = tk.Label(self.toolbar, text="", bg=BAR_BG, anchor="e",
                                  font=("Segoe UI", 9), fg=SLATE)
        self.tip_label.pack(side=tk.RIGHT, padx=8)

    def _build_ui(self):
        self.toolbar = tk.Frame(self, bg=BAR_BG, bd=1, relief=tk.GROOVE)
        self.toolbar.pack(side=tk.TOP, fill=tk.X)
        self._build_toolbar()


        self.paned = tk.PanedWindow(self, orient=tk.HORIZONTAL, sashwidth=6,
                                    sashrelief=tk.RAISED, bd=0)
        self.paned.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.sheets_panel = SheetsPanel(self.paned, self)
        self.cv_frame = tk.Frame(self.paned)
        self.cv_frame.columnconfigure(0, weight=1)
        self.cv_frame.rowconfigure(0, weight=1)
        self.cv = ThemedCanvas(self.cv_frame, bg=COL_BG, highlightthickness=0)
        self.cv.grid(row=0, column=0, sticky="nsew")
        self.vbar = ttk.Scrollbar(self.cv_frame, orient=tk.VERTICAL,
                                 command=lambda *a: self.on_scrollbar("y", *a))
        self.hbar = ttk.Scrollbar(self.cv_frame, orient=tk.HORIZONTAL,
                                 command=lambda *a: self.on_scrollbar("x", *a))
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")
        self.side_panel = SidePanel(self.paned, self)
        self.paned.add(self.sheets_panel, minsize=130, width=170, stretch="never")
        self.paned.add(self.cv_frame, minsize=300, stretch="always")
        self.paned.add(self.side_panel, minsize=230, width=300, stretch="never")

        self.cv.bind("<Button-1>", self.on_down)
        self.cv.bind("<B1-Motion>", self.on_move_event)
        self.cv.bind("<ButtonRelease-1>", self.on_up)
        self.cv.bind("<Motion>", self.on_hover_event)
        self.cv.bind("<Enter>", lambda e: self._cursor_inside(True))
        self.cv.bind("<Leave>", lambda e: self._cursor_inside(False))
        self.cv.bind("<Double-Button-1>", self.on_double)
        self.cv.bind("<Button-3>", self.on_right)
        self.cv.bind("<ButtonPress-2>", self.on_pan_start)
        self.cv.bind("<B2-Motion>", self.on_pan_move)
        self.cv.bind("<MouseWheel>", self.on_wheel)
        self.cv.bind("<Button-4>", lambda e: self.on_wheel(e, 1))      # Linux
        self.cv.bind("<Button-5>", lambda e: self.on_wheel(e, -1))
        self.cv.bind("<Configure>", self.on_cv_configure)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # pestañas con triángulo para plegar los paneles, pegadas a los bordes del lienzo
        self.edge_left = EdgeHandle(self, "left", self.toggle_left_btn, on_tip=self.show_tip,
                                    tip="Ocultar o mostrar el panel de hojas")
        self.edge_right = EdgeHandle(self, "right", self.toggle_right_btn, on_tip=self.show_tip,
                                     tip="Ocultar o mostrar el panel derecho")
        self.edge_left.place(in_=self.cv, x=0, rely=0.5, anchor="w")
        self.edge_right.place(in_=self.cv, relx=1.0, x=0, rely=0.5, anchor="e")
        tk.Misc.tkraise(self.edge_left)
        tk.Misc.tkraise(self.edge_right)
        self.sheets_panel.refresh()

    def _bind_keys(self):
        g = self._guard
        for k in ("r", "R"):          # también con Bloq Mayús activado
            self.bind(f"<Key-{k}>", g(self.cmd_rotate))
        for k in ("w", "W"):
            self.bind(f"<Key-{k}>", g(self.key_wire))
        self.bind("<space>", g(self._space))
        self.bind("<Return>", g(self._enter_properties))
        self.bind("<KP_Enter>", g(self._enter_properties))
        for k in ("a", "A"):          # A: paleta de componentes, siempre desde la raíz
            self.bind(f"<Key-{k}>", g(self.key_palette))
        self.bind("<Delete>", g(self.cmd_delete))
        self.bind("<BackSpace>", g(self.cmd_delete))
        self.bind("<Escape>", self._on_escape)
        for k in ("z", "Z"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", g(self.cmd_undo))
        for k in ("y", "Y"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", g(self.cmd_redo))
        for k in ("d", "D"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", g(self.cmd_duplicate))
        for k in ("f", "F"):
            self.bind(f"<Key-{k}>", g(self.cmd_flip))
        for k in ("x", "X"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", g(self.cmd_cut))
        for k in ("c", "C"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", g(self.cmd_copy))
        for k in ("v", "V"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", g(self.cmd_paste))
        for k in ("s", "S"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", lambda e: self.do(self.cmd_save))
        for k in ("o", "O"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", lambda e: self.do(self.cmd_open))
        for k in ("n", "N"):          # también con Bloq Mayús activado
            self.bind(f"<Control-{k}>", lambda e: self.do(self.cmd_new))
        for k, d in (("1", -1), ("2", 1)):    # 1: hoja anterior, 2: hoja siguiente (también el teclado numérico)
            self.bind(f"<Key-{k}>", g(lambda d=d: self.key_sheet(d)))
            self.bind(f"<KP_{k}>", g(lambda d=d: self.key_sheet(d)))
        self.bind("<Control-Key-0>", lambda e: self.zoom_fit())
        self.bind("<F5>", lambda e: self.do(self.sim_f5))

    # Los atajos de una sola tecla no deben actuar mientras se escribe en un campo.
    def _typing(self):
        try:
            w = self.focus_get()
        except Exception:
            return False
        return isinstance(w, (tk.Entry, tk.Listbox))

    def _sim_menu_state(self, menu):
        """Activa solo las opciones de simulación que tienen sentido ahora."""
        running = self.sim is not None
        for i, ok in enumerate((not running, running, running, running and self.sim_paused, running)):
            menu.entryconfigure(i, state="normal" if ok else "disabled")

    def _cursor_inside(self, inside):
        """Las líneas auxiliares solo se ven mientras el puntero está sobre el lienzo."""
        self.cursor_in = inside
        self.update_guides()

    def _space(self):
        """Espacio: pausa o reanuda la simulación."""
        if self.sim:
            self.sim_pause_toggle()

    def _enter_properties(self):
        """Intro: en pausa avanza un segundo; con un solo componente seleccionado, abre sus
        propiedades."""
        if self.sim:
            if self.sim_paused:
                self.sim_step_once()
            return
        if self.mode != "select" or self.multi:
            return
        if self.sel and self.sel[0] == "comp" and self.project.comp_by_id(self.sel[1]):
            self.open_properties()

    def key_palette(self):
        """Tecla A: muestra la lista de categorías de componentes."""
        if self.sim:
            return
        self.commit_pending()
        self.do(self.set_panel_tab, "palette")                 # en la hoja de contactos abre el panel del diagrama
        self.palette_cat = None
        self.palette_sub = None
        self.redraw()

    def _guard(self, fn):
        def handler(event=None):
            if not self._typing():
                fn()
        return handler

    def _on_escape(self, event=None):
        if self._typing():
            self.cv.focus_set()
        elif self.sim:
            self.sim_stop()                    # Esc sale de la simulación
        else:
            self.cancel()

    def do(self, fn, *args):
        """Ejecuta una acción aplicando antes lo que se esté escribiendo en el panel."""
        self.commit_pending()
        return fn(*args)

    def commit_pending(self):
        if self.pending_commit:
            self.pending_commit()

    def show_tip(self, text):
        self.tip_label.config(text=text)

    # --------------------------------------------------------------- modos --
    def set_mode(self, mode):
        if self.sim:
            return
        if self.bundle_pts:
            self.commit_bundle()
        self.mode = mode
        self.wire_start = None
        self.hover_pt = None
        self.last_placed = None
        self.shape_start = None
        self.sdrag = None
        self.ghost_rot = 0
        self.ghost_flip = 0
        if mode not in ("select", "erase", "zoom_area", "paste"):   # Esc, «Seleccionar» y «Borrar» conservan la pestaña
            self.panel_tab = self._tab_for_mode(mode)
        self.redraw()

    def cancel(self):
        if self.sim:
            return
        if self.wire_start or self.mode != "select":
            self.set_mode("select")
        else:
            self.sel = None
            self.redraw()

    def on_right(self, e):
        self.cancel()

    def update_status(self):
        """Actualiza el título de la ventana (nombre del archivo y marca de cambios)."""
        name = os.path.basename(self.path) if self.path else "sin título"
        title = f"{APP_NAME} — {name}{'*' if self.dirty else ''}"
        if title != self._win_title:
            self._win_title = title
            self.title(title)

def run():
    app = App()
    import portada
    portada.mostrar(app)               # muestra la portada y luego la ventana
    app._inicia_autoguardado()
    app.mainloop()
