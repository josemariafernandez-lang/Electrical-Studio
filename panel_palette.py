"""Paleta de componentes del panel derecho."""
import tkinter as tk
from model import CATEGORIES, FD_BASE, FD_CATEGORIES, GRAFCET_CATEGORIES, GRAFCET_RAIZ, LADDER_CATEGORIES, SUBCATEGORIES, TRIP_TYPES, TYPES
from consts import BLUE, BLUE_PALE, SLATE_LIGHT, WHITE
from panelconst import FONT_CAP, FONT_S, MUTED


SELECTOR_CAPTIONS = {
    "COIL_UV": "Bobina de\nmínima tensión",
    "COIL_SHUNT": "Bobina de\napertura",
    "DET2_NO": "Detector\ninductivo\n2 hilos NA",
    "DET2_NC": "Detector\ninductivo\n2 hilos NC",
    "DET3_NO": "Detector\ninductivo\n3 hilos NA",
    "DET3_NC": "Detector\ninductivo\n3 hilos NC",
    "BARR_REFLEX": "Barrera\nfotoeléctrica\nreflex",
    "EMISOR_FOTO": "Emisor\nfotoeléctrico",
    "FOTO3_NO": "Fotocélula\n3 hilos NA",
    "FOTO3_NC": "Fotocélula\n3 hilos NC",
    "DETM2_NO": "Detector\nmagnético\n2 hilos NA",
    "DETM2_NC": "Detector\nmagnético\n2 hilos NC",
    "DETM3_NO": "Detector\nmagnético\n3 hilos NA",
    "DETM3_NC": "Detector\nmagnético\n3 hilos NC",
    "DETC2_NO": "Detector\ncapacitivo\n2 hilos NA",
    "DETC2_NC": "Detector\ncapacitivo\n2 hilos NC",
    "DETC3_NO": "Detector\ncapacitivo\n3 hilos NA",
    "DETC3_NC": "Detector\ncapacitivo\n3 hilos NC",
    "CT_MFS21S": "Temporizador\nABB CT-MFS.21S",
    "RE7ML11BU": "Temporizador\nSchneider\nRE7ML11BU",
    "GRT8M1": "Temporizador\nGEYA\nGRT8-M1",
    "GRT8X1": "Temporizador\nGEYA\nGRT8-X1",
    "GRT8K1": "Temporizador\nGEYA\nGRT8-K1",
    "ERX20": "Temporizador\nSAMWHA\nERX-20",
    "MCB10": "Temporizador\nSAMWHA\nMCB-10",
    "VG531T": "Temporizador\nVENGIM\nVG531T",
    "E5CN": "Controlador\ntemperatura\nOMRON E5CN",
    "CH702": "Controlador\ntemperatura\nCH702",
    "H7CC": "Contador\nOMRON\nH7CC-AD",
    "WCTRL": "Controlador\ncélula de carga",
    "RTD": "Acondicionador\nseñal RTD",
    "VOLT": "Voltímetro",
    "CTUD": "Contador\nascendente\ndescendente",
    "CTDIR": "Contador\nascendente\ndescendente",
    **{f"TC_{f}_{pole}": f"Contacto {txt}".strip() + f"\ntemporizado\n{when}"
       for f, when in (("ON", "conexión"), ("OFF", "desconexión"),
                       ("ONOFF", "conexión y\ndesconexión"))
       for pole, txt in (("NO", "NA"), ("NC", "NC"), ("CO", ""))},
    "TRIP_OL_CO": "Contacto\naux. disparo\nsobrecarga",
    "SEL2": "Conmutador/\nSelector de\ndos posiciones",
    "SEL3_I0II": "Conmutador/\nSelector 3 pos.\nI - 0 - II",
    "SEL3_III": "Conmutador/\nSelector 3 pos.\nI - II - III",
    "CROSS": "Conmutador\ncruzamiento",
    "SPD1": "Limitador sobretensiones transitorias monofásico",
    "SPD3": "Limitador sobretensiones transitorias trifásico",
    "MOT_JT": "Motor asíncrono\ntrifásico jaula\nde ardilla\ncon termistor",
    "MOT_JA": "Motor asíncrono\ntrifásico jaula\nde ardilla",
    "MOT_YD": "Motor asíncrono\ntrifásico jaula\nde ardilla YD",
    "MOT_RB": "Motor asíncrono\ntrifásico\nrotor bobinado",
    "MOT_DAH": "Motor asíncrono\ntrifásico\nDahlander",
    "MOT_DI": "Motor asíncrono\ntrifásico\ndevanados\nindependientes",
    "MOT_SRB": "Motor síncrono\ntrifásico\nrotor bobinado",
    "MOT_SPM": "Motor síncrono\ntrifásico imanes\npermanentes",
    "MOT_M1": "Motor monofásico\nsimplificado",
    "MOT_AM1": "Motor asíncrono\nmonofásico",
    "MOT_DCPM": "Motor corriente\ncontinua imanes\npermanentes",
    "MOT_DCEX": "Motor corriente\ncontinua\nexcitación\nindependiente",
    "LOGO8": "Siemens LOGO!8\n230 RCE",
    "LOGO24": "Siemens LOGO!8\n12/24 RCE",
    "LOGO24T": "Siemens LOGO!8\n24 CE",
    "LOGO_EXP": "Módulo ampliación\nLOGO!8 DM8 230R",
    "LOGO_EXP24": "Módulo ampliación\nLOGO!8 DM8 12/24R",
    "LOGO_AM2": "Módulo ampliación\nLOGO!8 AM2 AQ",
    "LOGO_AM2_EA": "Módulo ampliación\nLOGO!8 AM2",
    "LD_TON": "Temporizador\na la conexión",
    "LD_TOFF": "Temporizador\na la desconexión",
    "LD_TONOFF": "Temporizador\nconexión-\ndesconexión",
    "LD_RS": "Relé\nautoenclavador",
    "LD_RELE_IMP": "Relé de\nimpulsos",
    "LD_AI": "Contacto\nanalógico",
    "LD_UMBRAL": "Conmutador de\nvalor umbral",
    "LD_DIFUM": "Conmutador de\nvalor umbral\ndiferencial",
    "LD_AMP": "Amplificador\nanalógico",
    "LD_MATE": "Instrucción\naritmética",
    "LD_MUX": "Multiplexor\nanalógico",
    "LD_RAMPA": "Rampa\nanalógica",
    "LD_PWM": "Modulador de\nancho de pulso\n(PWM)",
    "LD_FILTRO": "Filtro\nanalógico",
    "LD_MAXMIN": "Máx./Mín.",
    "LD_MEDIO": "Valor medio",
    "LD_QINV": "Salida\ninvertida",
    "LD_AQ": "Salida\nanalógica",
    "LD_COMP": "Comparador\nanalógico",
    "LD_VIGILA": "Vigilancia\nanalógica",
    "LD_ERRMATE": "Error de\ninstrucción\naritmética",
    "LD_TEXTO": "Texto de\naviso",
    "FD_IN": "Entrada",
    "FD_OUT": "Salida",
    "FD_TECLA": "Tecla",
    "FD_LO": "Estado 0",
    "FD_HI": "Estado 1",
    "FD_MEM": "Memoria",
    "FD_AIN": "Entrada\nanalógica",
    "FD_AOUT": "Salida\nanalógica",
    "LD_ANDF": "AND\n(flanco)",
    "LD_NANDF": "NAND\n(flanco)",
    "LD_CONTADOR": "Contador\nadelante/atrás",
    "LD_BIFUNCIONAL": "Interruptor\nbifuncional",
    "LD_ESCALERA": "Interruptor de\nalumbrado de\nescalera",
    "LD_GENERADOR": "Generador de\nimpulsos\nasíncrono",
    "LD_FLANCO": "Relé de barrido\ndisparado por\nflancos",
    "LD_PULSO": "Relé de\nbarrido",
    "LD_TONR": "Temporizador a la\nconexión con\nmemoria",
    "LD_NO": "Contacto\nnormalmente\nabierto",
    "LD_NC": "Contacto\nnormalmente\ncerrado",
    "STEP_U": "Motor paso a\npaso unipolar",
    "STEP_B": "Motor paso a\npaso bipolar",
}


def _caption(key):
    """Nombre bajo la miniatura. Los contactos de disparo van en tres líneas fijas:
    «Contacto NA» / «aux. disparo» / «sobrecarga»."""
    name = TYPES[key]["name"]
    if key in SELECTOR_CAPTIONS:
        return SELECTOR_CAPTIONS[key]
    if FD_BASE.get(key) in SELECTOR_CAPTIONS:                 # un bloque del diagrama de funciones se llama como su equivalente de contactos
        return SELECTOR_CAPTIONS[FD_BASE[key]]
    if key in TRIP_TYPES:
        w = name.split()
        return "\n".join([" ".join(w[:2]), " ".join(w[2:4]), " ".join(w[4:])])
    return name


class PaletteMixin:
    """Paleta de componentes del panel derecho."""

    # -------------------------------------------------------------- paleta --
    def _symbol_cell(self, grid, n, key, caption=None, command=None, current=None):
        """Casilla con la miniatura de un símbolo; un clic lo elige.

        Con `caption` lleva debajo un nombre (varias líneas si hace falta)."""
        app = self.app
        auto = current is None                  # si es la del modo activo, se marca sola al cambiar de modo
        if auto:
            current = (app.mode == key)
        normal = BLUE_PALE if current else WHITE
        st = dict(current=current, normal=normal)
        box = tk.Frame(grid, bg=normal, cursor="hand2", highlightthickness=2 if current else 1,
                       highlightbackground=BLUE if current else SLATE_LIGHT)
        box.grid(row=n // 3, column=n % 3, padx=2, pady=2, sticky="nsew")
        inner = tk.Frame(box, bg=normal, cursor="hand2")      # miniatura + nombre, centrados en la casilla
        inner.pack(expand=True)
        cell = tk.Canvas(inner, width=80, height=84, bg=normal, cursor="hand2",
                         highlightthickness=0)
        cell.pack()
        app.draw_symbol_preview(cell, key, 80, 84)
        parts = [box, inner, cell]
        if caption:
            if "\n" in caption:                             # líneas fijas (contactos de disparo)
                lab = tk.Frame(inner, bg=normal, cursor="hand2")
                lab.pack(fill=tk.X)
                parts.append(lab)
                lines = caption.split("\n")
                for ln in lines + [""] * (3 - len(lines)):  # siempre tres líneas de alto
                    sub = tk.Label(lab, text=ln, bg=normal, font=FONT_CAP, pady=0,
                                   cursor="hand2")
                    sub.pack(fill=tk.X)
                    parts.append(sub)
            else:
                lab = tk.Label(inner, text=caption, bg=normal,
                               font=FONT_CAP, wraplength=86,
                               justify="center", cursor="hand2",
                               height=4 if len(caption) > 38 else 3, anchor="center")
                lab.pack(fill=tk.X)
                parts.append(lab)
        tip = caption.replace("\n", " ") if caption else TYPES[key]["name"]
        pick = command or (lambda k=key: app.pick_component(k))

        def paint(color):
            for w in parts:
                w.config(bg=color)
            cell.itemconfig("blanco", fill=color)            # los cuadrados blancos del símbolo siguen el color de la casilla
        for w in parts:
            w.bind("<Button-1>", lambda e: pick())
            w.bind("<Enter>", lambda e: (paint("#e3f2fd" if not st["current"] else st["normal"]),
                                         app.show_tip(tip)))
            w.bind("<Leave>", lambda e: paint(st["normal"]))
        self._keep.append(box)
        if auto:
            self._cells.append((key, box, parts, st))

    def highlight_palette(self):
        """Marca la casilla del modo activo sin rehacer el panel (así no se mueve el desplazamiento)."""
        mode = self.app.mode
        for key, box, parts, st in self._cells:
            cur = (mode == key)
            if cur == st["current"]:
                continue
            st["current"] = cur
            st["normal"] = BLUE_PALE if cur else WHITE
            box.config(highlightthickness=2 if cur else 1,
                       highlightbackground=BLUE if cur else SLATE_LIGHT)
            for w in parts:
                w.config(bg=st["normal"])
            parts[2].itemconfig("blanco", fill=st["normal"])

    def _cell_grid(self):
        grid = tk.Frame(self.body)
        grid.pack(fill=tk.X)
        for col in range(3):
            grid.columnconfigure(col, weight=1, uniform="celdas")   # tres columnas iguales
        return grid

    def _open_category(self, idx):
        self.app.commit_pending()
        self.app.palette_cat = idx
        self.app.palette_sub = None
        self.app.redraw()

    def _open_sub(self, idx):
        self.app.commit_pending()
        self.app.palette_sub = idx
        self.app.redraw()

    def _build_ladder(self):
        """Categorías y elementos de la hoja de diagrama de contactos o de funciones."""
        cat = self.app.palette_cat
        kind = self.app.project.kind
        funciones = kind == "funciones"
        categorias = GRAFCET_CATEGORIES if kind == "grafcet" else FD_CATEGORIES if funciones else LADDER_CATEGORIES
        if cat is None or cat >= len(categorias):                # las categorías
            self.title.config(text="GRAFCET" if kind == "grafcet" else "Diagrama de funciones" if funciones else "Diagrama de contactos")
            grid = self._cell_grid()
            sueltos = GRAFCET_RAIZ if kind == "grafcet" else []   # en el GRAFCET, las etapas y la transición van directamente en la raíz
            for n, k in enumerate(sueltos):
                self._symbol_cell(grid, n, k, caption=_caption(k))
            for n, (name, icon, _) in enumerate(categorias, start=len(sueltos)):
                self._symbol_cell(grid, n, icon, caption=name.replace("Contactos y", "Contactos\ny"),
                                  command=lambda i=n - len(sueltos): self._open_category(i), current=False)
            return
        name, _, keys = categorias[cat]                           # los elementos de una categoría
        self.title.config(text=name)
        self._back(lambda: self._open_category(None))
        grid = self._cell_grid()
        for n, k in enumerate(keys):
            self._symbol_cell(grid, n, k, caption=_caption(k))
        if kind != "grafcet":
            self._label("Haz clic en la hoja para colocar. R: rotar y F: voltear antes de colocar. Esc o clic derecho: terminar.",
                        font=FONT_S, fg=MUTED, pady=0).pack_configure(pady=(6, 0))

    def _build_palette(self):
        app = self.app
        cat = app.palette_cat
        if cat is None:                                  # las categorías
            self.title.config(text="Nuevo componente")
            grid = self._cell_grid()
            for n, (name, icon, _) in enumerate(CATEGORIES):
                self._symbol_cell(grid, n, icon, caption=name.replace("Temporizadores y", "Temporizadores\ny"),
                               command=lambda i=n: self._open_category(i), current=False)
        else:                                              # los componentes de una categoría
            name, _, keys = CATEGORIES[cat]
            subs = SUBCATEGORIES.get(cat, ())
            sub = app.palette_sub if app.palette_sub is not None and app.palette_sub < len(subs) else None
            if sub is None:
                self.title.config(text=name)
                self._back(lambda: self._open_category(None))
                grid = self._cell_grid()
                inside = {k for _, _, ks in subs for k in ks}
                n = 0
                for j, (sname, sicon, _) in enumerate(subs):    # primero las subcategorías
                    self._symbol_cell(grid, n, sicon, caption=sname,
                                      command=lambda j=j: self._open_sub(j), current=False)
                    n += 1
                for k in keys:
                    if k not in inside:
                        self._symbol_cell(grid, n, k, caption=_caption(k))
                        n += 1
            else:                                          # dentro de una subcategoría
                sname, _, skeys = subs[sub]
                self.title.config(text=sname)
                self._back(lambda: self._open_sub(None))
                grid = self._cell_grid()
                for n, k in enumerate(skeys):
                    self._symbol_cell(grid, n, k, caption=_caption(k))
        if cat == 0:
            self._label("Cada terminal del bornero aporta un potencial (L, N, PE, L1, L2, L3, "
                        "+, –). Los terminales con el mismo nombre son el mismo potencial "
                        "en todas las hojas.", font=FONT_S, fg=MUTED).pack_configure(pady=(6, 0))
        if cat is not None:
            self._label("Haz clic en el esquema para colocar. R: rotar y F: voltear antes de "
                        "colocar. Esc o clic derecho: terminar.", font=FONT_S, fg=MUTED,
                        pady=0).pack_configure(pady=(6, 0))
