"""Propiedades de un componente: formulario de etiqueta o asignación, tiempos, nombres de terminales, datos de la lista y los bloques del programa."""
import tkinter as tk
from model import MATE_OPERADORES, MATE_PRIORIDADES, UMBRALES_REFERENCIABLES, FILTRO_MUESTRAS, TIPOS_CPU, TIPOS_EXP, ELEMENTOS_PROGRAMA, tipo_base, LOGO_ENTRADAS, LOGO_ENTRADAS_EXP, LOGO_SALIDAS, LOGO_SALIDAS_EXP, BOM_DEFAULT, BOM_FIELDS, SHOW_FIELDS, in_bom, COUNTER_DEFAULTS, COUNTER_PARAMS, COUNTER_TERMS, LAMP_COLORS, LAMP_DEFAULT, TERM_NAMES, TIMER_PARAMS, TYPES, term_names
from model import TEXTO_COLS, TEXTO_FILAS, TEXTO_LINEAS
from panelconst import FONT, FONT_B, FONT_S, MUTED
from panel_props_datos import _TextVar, BOM_MULTILINE, NO_ELEMENT_DATA


class ElementoMixin:
    """Partes del formulario de propiedades de un componente."""

    def _fila_asignacion(self, c, info, form, lab, is_conn):
        """Primera fila del formulario: etiqueta (o nombre) del elemento, o «Asignado a» con la lista de entradas y salidas si es del programa.
        Devuelve (campos de texto, opciones de asignación o None)."""
        app = self.app
        asignables = app.doc.opciones_programa(c["type"], c) if info.get("ladder") else None   # elemento del programa: la etiqueta se elige de una lista
        if asignables:
            tk.Label(form, text="Asignado a", font=FONT, anchor="w").grid(row=0, column=0, sticky="w")
            fila = tk.Frame(form)
            fila.grid(row=0, column=1, sticky="w", padx=(6, 0), pady=2)
            nombres = app.doc.nombres_asignacion()                     # nombre que el LOGO! da a cada entrada o salida
            texto = lambda k: f"{k}   {nombres[k]}" if nombres.get(k) else k
            boton = tk.Menubutton(fila, font=FONT, relief=tk.RAISED, indicatoron=False, anchor="w", width=40)    # ancho para los nombres largos
            menu = tk.Menu(boton, tearoff=0, font=FONT)
            boton["menu"] = menu
            for i, k in enumerate(asignables):
                menu.add_command(label=texto(k), command=lambda k=k: lab.set(k), columnbreak=bool(i and i % 16 == 0))   # en columnas: son muchas
            boton.pack(side=tk.LEFT)
            lab.trace_add("write", lambda *a: boton.config(text=texto(lab.get())))
            boton.config(text=texto(c["label"]))
            entries = []
        elif info.get("ladder"):                           # elemento del programa sin nada a lo que asignarse (sin módulo de salidas analógicas)
            tk.Label(form, text="Asignado a", font=FONT, anchor="w").grid(row=0, column=0, sticky="w")
            tk.Label(form, text="(falta un módulo con salidas analógicas)", font=FONT_S, fg=MUTED, anchor="w").grid(row=0, column=1, sticky="w", padx=(6, 0))
            entries = []
        else:
            entries = [self._entry_row(form, 0, "Nombre" if is_conn else "Etiqueta", lab)]
        return entries, asignables

    def _parametros_de_tiempo(self, c, form, entries, al_cambiar):
        """Campos de tiempo, de umbral y de contador del elemento. Devuelve ({campo: variable}, [(etiqueta, nombre) de los bloques con salida
        analógica a los que puede referirse un umbral])."""
        app = self.app
        times = {}                                   # campo de tiempo -> variable del formulario
        referencias = sorted((x["label"], TYPES[x["type"]]["name"]) for s in app.doc.sheets for x in s.comps
                             if TYPES[x["type"]].get("ladder_analogico") and x["label"] and x is not c)
        params = TIMER_PARAMS.get(c["type"]) or COUNTER_PARAMS.get(c["type"], [])
        for n, (field, text) in enumerate(params):
            valor = c.get(field, COUNTER_DEFAULTS.get(field, 5.0))
            times[field] = tk.StringVar(value=valor if isinstance(valor, str) else f"{valor:g}")
            if field == "fl_n":                          # filtro analógico: desplegable con los números de muestras posibles
                tk.Label(form, text=text, font=FONT, anchor="w").grid(row=n + 1, column=0, sticky="w")
                boton = tk.Menubutton(form, textvariable=times[field], font=FONT, relief=tk.RAISED, indicatoron=True, anchor="w", width=8)
                menu = tk.Menu(boton, tearoff=0, font=FONT)
                boton["menu"] = menu
                for m in FILTRO_MUESTRAS:
                    menu.add_command(label=str(m), command=lambda m=m, var=times[field]: (var.set(str(m)), al_cambiar()))
                boton.grid(row=n + 1, column=1, sticky="w", padx=(6, 0), pady=2)
                continue
            entries.append(self._entry_row(form, n + 1, text, times[field]))
            if field in UMBRALES_REFERENCIABLES and tipo_base(c["type"]) != "LD_DIFUM":           # el umbral puede ser un número o la salida de un bloque analógico
                ref = tk.Menubutton(form, text="Referencia", font=FONT, relief=tk.RAISED, indicatoron=False)
                menu = tk.Menu(ref, tearoff=0, font=FONT)
                ref["menu"] = menu
                for et, nombre in referencias:
                    menu.add_command(label=f"{et}   ({nombre})", command=lambda et=et, var=times[field]: (var.set(et), al_cambiar()))
                if not referencias:
                    menu.add_command(label="(no hay bloques con salida analógica)", state=tk.DISABLED)
                ref.grid(row=n + 1, column=2, padx=(6, 0))
                if field == "mm_modo":                       # Máx./Mín.: desplegable con los modos posibles
                    modos = tk.Menubutton(form, text="Valores", font=FONT, relief=tk.RAISED, indicatoron=True)
                    mm = tk.Menu(modos, tearoff=0, font=FONT)
                    modos["menu"] = mm
                    for v, txt in ((0, "0  Salida = Mín"), (1, "1  Salida = Máx"), (2, "2  Según S1 (Mín o Máx)"), (3, "3  Salida = Ax")):
                        mm.add_command(label=txt, command=lambda v=v, var=times[field]: (var.set(str(v)), al_cambiar()))
                    modos.grid(row=n + 1, column=3, padx=(6, 0))

        return times, referencias

    def _nombres_terminales(self, c, info, entries):
        """Nombres de los terminales (no los tienen las fuentes) o, en el LOGO!, de sus entradas y salidas. Devuelve (variables de los
        terminales, {entrada o salida: variable})."""
        tvars = []
        iovars = {}                                  # LOGO!: nombre de cada entrada y salida (en vez del de los terminales)
        if c["type"] in TIPOS_CPU + TIPOS_EXP:
            self._section("Nombres de entradas y salidas")
            ioform = tk.Frame(self.body)
            ioform.pack(fill=tk.X)
            ioform.columnconfigure(1, weight=1)
            nombrables = (LOGO_ENTRADAS + LOGO_SALIDAS if c["type"] not in TIPOS_EXP else LOGO_ENTRADAS_EXP + LOGO_SALIDAS_EXP)
            for i, k in enumerate(nombrables):
                iovars[k] = tk.StringVar(value=c.get("io", {}).get(k, ""))
                entries.append(self._entry_row(ioform, i, k, iovars[k]))
            if c["type"] in TIPOS_CPU:
                self._entradas_analogicas(c)
        elif c["type"] in TERM_NAMES:
            self._section("Nombres de los terminales")
            tform = tk.Frame(self.body)
            tform.pack(fill=tk.X)
            tform.columnconfigure(1, weight=1)
            terms = info["terms"]
            poles = len(terms) // 2 if info["kind"] not in ("motor", "selector", "bistable", "counter", "sensor") else 0
            for i, ((tx, ty), nm) in enumerate(zip(terms, term_names(c))):
                if info["kind"] == "changeover":
                    title = ("Común", "Normalmente cerrado", "Normalmente abierto")[i]
                elif info["kind"] == "dualno":
                    title = ("Común", "Contacto izquierdo", "Contacto derecho")[i]
                elif info["kind"] == "counter":
                    title = COUNTER_TERMS[c["type"]][i]
                elif info["kind"] in ("motor", "selector", "bistable", "sensor"):
                    title = f"Terminal {i + 1}"
                else:
                    pos = "superior" if ty < 0 else "inferior"
                    title = f"Polo {i // 2 + 1} {pos}" if poles > 1 else f"Terminal {pos}"
                v = tk.StringVar(value=nm)
                tvars.append(v)
                entries.append(self._entry_row(tform, i, title, v))

        return tvars, iovars

    def _datos_de_lista(self, c, entries, al_cambiar):
        """Características y datos de la lista de elementos (marca, referencia, descripción...). Devuelve {campo: variable}."""
        app = self.app
        bom = {}                                     # datos de la lista de elementos
        show_keys = {key: show for show, key, _ in SHOW_FIELDS}

        def show_check(parent, key, row):
            """Casilla «Mostrar en el esquema» de un dato: lo escribe en azul bajo la designación."""
            show = show_keys[key]
            var = tk.BooleanVar(value=bool(c.get(show)))
            self._keep.append(var)

            def toggle():
                app.commit_pending()
                app.push_undo()
                if var.get():
                    c[show] = True
                else:
                    c.pop(show, None)
                app.redraw()

            tk.Checkbutton(parent, text="Mostrar en el esquema", variable=var, font=FONT_S,
                           anchor="w", command=toggle).grid(row=row, column=0, columnspan=2, sticky="w")

        if c["type"] not in NO_ELEMENT_DATA and c["type"] not in ELEMENTOS_PROGRAMA:   # sin datos de lista: tierra, conexiones entre hojas y elementos del programa
            self._section("Características")
            fform = tk.Frame(self.body)
            fform.pack(fill=tk.X)
            fform.columnconfigure(1, weight=1)
            area, txt = self._text_area(fform, c.get("feat", ""), height=2)
            area.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(2, 2))
            bom["feat"] = _TextVar(txt)
            txt.bind("<FocusOut>", lambda ev: al_cambiar())
            show_check(fform, "feat", 1)
            self._section("Lista de elementos")
            inc = tk.BooleanVar(value=in_bom(c))
            self._keep.append(inc)

            def toggle_bom():
                app.commit_pending()
                app.push_undo()
                if inc.get() == (c["type"] in BOM_DEFAULT):      # igual que el valor por omisión: no se guarda
                    c.pop("bom", None)
                else:
                    c["bom"] = bool(inc.get())

            tk.Checkbutton(self.body, text="Incluir en la lista de elementos", variable=inc,
                           font=FONT, anchor="w", command=toggle_bom).pack(fill=tk.X)
            bform = tk.Frame(self.body)
            bform.pack(fill=tk.X)
            bform.columnconfigure(1, weight=1)
            row = 0
            for key, text in BOM_FIELDS:
                if key in BOM_MULTILINE:                 # comentario y descripción: varias líneas
                    tk.Label(bform, text=text, font=FONT, anchor="w").grid(
                        row=row, column=0, columnspan=2, sticky="w", pady=(4, 0))
                    area, txt = self._text_area(bform, c.get(key, ""), height=BOM_MULTILINE[key])
                    area.grid(row=row + 1, column=0, columnspan=2, sticky="ew", pady=(2, 2))
                    bom[key] = _TextVar(txt)
                    txt.bind("<FocusOut>", lambda ev: al_cambiar())
                    row += 2
                    if key in show_keys:
                        show_check(bform, key, row)
                        row += 1
                else:
                    bom[key] = tk.StringVar(value=c.get(key, ""))
                    entries.append(self._entry_row(bform, row, text, bom[key]))
                    row += 1

        return bom

    def _lamp_color_picker(self, c):
        """Color con el que se ilumina el piloto; el elegido aparece hundido."""
        app = self.app
        self._section("Color del piloto")
        row = tk.Frame(self.body)
        row.pack(fill=tk.X, pady=(2, 0))
        cur = c.get("color", LAMP_DEFAULT)

        def choose(key):
            app.commit_pending()
            if app.project.comp_by_id(c["id"]) is c and c.get("color", LAMP_DEFAULT) != key:
                app.push_undo()
                c["color"] = key
                app.refresh_panel(force=True)
                app.redraw()
        for key, name, on, _ in LAMP_COLORS:
            b = tk.Button(row, bg=on, activebackground=on, width=3, height=1,
                          relief=tk.SUNKEN if key == cur else tk.RAISED,
                          bd=3 if key == cur else 1, command=lambda k=key: choose(k))
            b.pack(side=tk.LEFT, padx=2)
            b.bind("<Enter>", lambda e, n=name: app.show_tip(n))
        self._label("Solo se ve en la simulación: se ilumina de este color y apagado se ve gris.",
                    font=FONT_S, fg=MUTED).pack_configure(pady=(4, 0))

    def _entradas_analogicas(self, c):
        """Desplegable de las entradas analógicas de la CPU (0, 2 o 4): AI1 y AI2 son I7 e I8, y AI3 y AI4 son I1 e I2."""
        app = self.app
        self._section("Entradas analógicas")
        opciones = {0: "0 Entradas analógicas (0 AI)", 2: "2 Entradas analógicas (AI1 = I7, AI2 = I8)",
                    4: "4 Entradas analógicas (AI1 = I7, AI2 = I8, AI3 = I1, AI4 = I2)"}
        boton = tk.Menubutton(self.body, font=FONT, relief=tk.RAISED, indicatoron=True, anchor="w", text=opciones[int(c.get("ai", 0))])
        menu = tk.Menu(boton, tearoff=0, font=FONT)
        boton["menu"] = menu

        def elige(n):
            app.commit_pending()
            if app.project.comp_by_id(c["id"]) is c and int(c.get("ai", 0)) != n:
                app.push_undo()
                if n:
                    c["ai"] = n
                else:
                    c.pop("ai", None)
                app.refresh_panel(force=True)
                app.redraw()
        for n, texto in opciones.items():
            menu.add_command(label=texto, command=lambda n=n: elige(n))
        boton.pack(anchor="w", pady=(2, 0))
        self._label("A0+ del controlador a una entrada analógica y A0- al terminal N o M de la CPU.",
                    font=FONT_S, fg=MUTED).pack_configure(pady=(4, 0))

    def _maxmin_reset(self, c):
        """Máx./Mín.: qué da cada modo y la casilla «Cuando Activar = 0, reset Máx/Mín» (ERst)."""
        app = self.app
        self._section("Máx./Mín.")
        self._label("Modo = 0, Salida = Mín;\nModo = 1, Salida = Máx;\nModo = 2, si S1 = 0, Salida = Mín;\nModo = 2, si S1 = 1, Salida = Máx;\n"
                    "de lo contrario, Salida = Ax.", font=FONT_S).pack_configure(anchor="w", pady=(2, 4))
        rst = tk.IntVar(value=int(c.get("mm_rst", 0)))

        def cambia():
            app.commit_pending()
            if app.project.comp_by_id(c["id"]) is not c:
                return
            app.push_undo()
            if rst.get():
                c["mm_rst"] = 1
            else:
                c.pop("mm_rst", None)
        tk.Checkbutton(self.body, text="Cuando Activar = 0, reset Máx/Mín", variable=rst, font=FONT_S, command=cambia).pack(anchor="w")

    def _texto_aviso(self, c):
        """Texto de aviso (manual 4.4.25): la pantalla del LOGO! como una rejilla de 6 líneas x 16 casillas, una letra por casilla (`tx_l1`..`tx_l6`).
        Al escribir en una casilla el cursor pasa a la siguiente; las flechas mueven el cursor y Retroceso borra y vuelve a la anterior."""
        app = self.app
        self._section("Texto del aviso (6 x 16; {nombre} = valor)")
        cols, filas = TEXTO_COLS, TEXTO_FILAS
        casillas = []
        estado = {"undo": False}
        caja = tk.Frame(self.body)
        caja.pack(anchor="w", pady=(2, 4))

        def guarda(f):
            texto = "".join(v.get() or " " for v, _ in casillas[f]).rstrip()
            if (c.get(TEXTO_LINEAS[f]) or "") == texto:
                return
            app.commit_pending()
            if app.project.comp_by_id(c["id"]) is not c:
                return
            if not estado["undo"]:                                   # un solo paso de deshacer por sesión de edición del panel
                app.push_undo()
                estado["undo"] = True
            if texto:
                c[TEXTO_LINEAS[f]] = texto
            else:
                c.pop(TEXTO_LINEAS[f], None)

        def ve(f, k):
            f, k = divmod((f * cols + k) % (filas * cols), cols)
            casillas[f][k][1].focus_set()
            casillas[f][k][1].select_range(0, "end")

        def atras(f, k):
            v = casillas[f][k][0]
            if v.get():
                v.set("")
            elif f * cols + k > 0:
                f, k = divmod(f * cols + k - 1, cols)
                casillas[f][k][0].set("")
                ve(f, k)
            return "break"

        for f in range(filas):
            fila = []
            actual = (c.get(TEXTO_LINEAS[f]) or "").ljust(cols)[:cols]
            for k in range(cols):
                v = tk.StringVar(value=actual[k].strip())
                e = tk.Entry(caja, textvariable=v, width=2, justify="center", font=("Courier", 10, "bold"), bg="#8fc98a", relief=tk.FLAT,
                             highlightthickness=1, highlightbackground="#3d7a3a", highlightcolor="#ffd400")
                e.grid(row=f, column=k, padx=0, pady=0)
                fila.append((v, e))

                def cambia(*_, v=v, f=f, k=k):
                    t = v.get()
                    if len(t) > 1:
                        v.set(t[-1])                                  # solo una letra por casilla: manda la última escrita
                        return
                    guarda(f)
                    if t and k + 1 < cols:
                        ve(f, k + 1)
                v.trace_add("write", cambia)
                e.bind("<FocusIn>", lambda ev, e=e: e.after(1, lambda: e.select_range(0, "end")))
                e.bind("<Left>", lambda ev, f=f, k=k: (ve(f, k - 1), "break")[1] if k > 0 else "break")
                e.bind("<Right>", lambda ev, f=f, k=k: (ve(f, k + 1), "break")[1] if k + 1 < cols else "break")
                e.bind("<Up>", lambda ev, f=f, k=k: (ve(f - 1, k), "break")[1] if f > 0 else "break")
                e.bind("<Down>", lambda ev, f=f, k=k: (ve(f + 1, k), "break")[1] if f + 1 < filas else "break")
                e.bind("<BackSpace>", lambda ev, f=f, k=k: atras(f, k))
                e.bind("<Return>", lambda ev, f=f: (ve(f + 1, 0), "break")[1] if f + 1 < filas else "break")
            casillas.append(fila)
        self._keep.append(casillas)

        def borra():
            for fila in casillas:
                for v, _ in fila:
                    v.set("")
        tk.Button(self.body, text="Borrar el texto", font=FONT_S, command=borra).pack(anchor="w")

    def _error_aritmetica(self, c):
        """Detección de errores de la instrucción aritmética (manual 4.4.33): qué instrucción vigila (`em_ref`, su nombre), qué error
        (`em_err`: ZD, OF o ZD/OF) y la casilla «Reset automático» (`em_auto`, AutoRst del manual)."""
        app = self.app
        self._section("Detección de errores")
        mates = sorted(x["label"] for s in app.doc.sheets for x in s.comps if tipo_base(x["type"]) == "LD_MATE" and x["label"])

        def guarda(clave, valor):
            app.commit_pending()
            if app.project.comp_by_id(c["id"]) is not c:
                return
            app.push_undo()
            if valor in (None, "", 0):
                c.pop(clave, None)
            else:
                c[clave] = valor
            app.refresh_panel(force=True)
            app.redraw()

        fila = tk.Frame(self.body)
        fila.pack(fill=tk.X, pady=(2, 0))
        tk.Label(fila, text="Bloque de instrucción aritmética referenciado:", font=FONT, anchor="w", justify="left",
                 wraplength=170).pack(side=tk.LEFT)
        b = tk.Menubutton(fila, text=c.get("em_ref") or "----------", font=FONT, relief=tk.RAISED, indicatoron=True, anchor="w")
        m = tk.Menu(b, tearoff=0, font=FONT)
        b["menu"] = m
        m.add_command(label="----------", command=lambda: guarda("em_ref", None))
        for v in mates:
            m.add_command(label=v, command=lambda v=v: guarda("em_ref", v))
        b.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))
        tk.Label(self.body, text="Error que detectar:", font=FONT, anchor="w").pack(fill=tk.X, pady=(6, 0))
        error = tk.StringVar(value=c.get("em_err", "ZD"))
        for valor, texto in (("ZD", "División por cero"), ("OF", "Desbordamiento"), ("ZD/OF", "División por cero o desbordamiento")):
            tk.Radiobutton(self.body, text=texto, variable=error, value=valor, font=FONT, anchor="w",
                           command=lambda v=valor: guarda("em_err", v)).pack(fill=tk.X)
        self._keep.append(error)
        auto = tk.IntVar(value=int(c.get("em_auto", 0)))
        tk.Checkbutton(self.body, text="Reset automático", variable=auto, font=FONT, anchor="w",
                       command=lambda: guarda("em_auto", auto.get())).pack(fill=tk.X, pady=(4, 0))
        self._keep.append(auto)

    def _instruccion_aritmetica(self, c):
        """Ventana de la instrucción aritmética (manual 4.4.32): cuatro operandos V1..V4 (un número o, con «Referencia», la salida de
        otro bloque con salida analógica; no valen las entradas AI), tres operadores y la prioridad de cada uno (H, M o L)."""
        app = self.app
        mux = tipo_base(c["type"]) == "LD_MUX"                  # multiplexor analógico: cuatro valores y nada más
        self._section("Valores" if mux else "Instrucción")
        referencias = sorted((x["label"], TYPES[x["type"]]["name"]) for s in app.doc.sheets for x in s.comps
                             if TYPES[x["type"]].get("ladder_analogico") and x["label"] and x is not c)

        def guarda(clave, k, valor, n):
            app.commit_pending()
            if app.project.comp_by_id(c["id"]) is not c:
                return
            lista = list(c.get(clave) or ([0] * 4 if clave == "ma_v" else ["+"] * 3 if clave == "ma_op" else ["H", "M", "L"]))
            lista = (lista + [lista[-1]] * n)[:n]
            if lista[k] == valor:
                return
            app.push_undo()
            lista[k] = valor
            c[clave] = lista
            app.refresh_panel(force=True)
            app.redraw()

        def valor_de(texto):
            try:
                return int(round(float(texto.replace(",", "."))))
            except ValueError:
                return None

        vs = list(c.get("ma_v") or [0] * 4) + [0] * 4
        ops = list(c.get("ma_op") or ["+"] * 3) + ["+"] * 3
        prs = list(c.get("ma_pr") or ["H", "M", "L"]) + ["L"] * 3
        for k in range(4):
            marco = tk.Frame(self.body, bd=1, relief=tk.GROOVE)
            marco.pack(fill=tk.X, pady=2)
            fila = tk.Frame(marco)
            fila.pack(fill=tk.X, padx=4, pady=2)
            tk.Label(marco, text=f"V{k + 1} (S1={k // 2}; S2={k % 2})", font=FONT_B, anchor="w").pack(fill=tk.X, padx=4, before=fila) if mux else \
                tk.Label(fila, text=f"V{k + 1}", font=FONT_B, width=3, anchor="w").pack(side=tk.LEFT)
            var = tk.StringVar(value=str(vs[k]))
            entrada = tk.Entry(fila, textvariable=var, width=12, font=FONT)
            entrada.pack(side=tk.LEFT)
            ref = tk.Menubutton(fila, text="Referencia", font=FONT, relief=tk.RAISED, indicatoron=False)
            menu = tk.Menu(ref, tearoff=0, font=FONT)
            ref["menu"] = menu
            for et, nombre in referencias:
                menu.add_command(label=f"{et}   ({nombre})", command=lambda et=et, k=k, var=var: (var.set(et), guarda("ma_v", k, et, 4)))
            if not referencias:
                menu.add_command(label="(no hay bloques con salida analógica)", state=tk.DISABLED)
            ref.pack(side=tk.LEFT, padx=(6, 0))

            def aplica(e=None, k=k, var=var):
                actual = (list(c.get("ma_v") or []) + [0] * 4)[k]            # lo guardado ahora, no lo que había al dibujar el panel
                texto = var.get().strip()
                if texto in (et for et, _ in referencias):
                    guarda("ma_v", k, texto, 4)
                    return
                v = valor_de(texto)
                if v is None:
                    var.set(str(actual))
                else:
                    guarda("ma_v", k, v, 4)
            entrada.bind("<Return>", aplica)
            entrada.bind("<FocusOut>", aplica)
            if k < 3 and not mux:
                fila2 = tk.Frame(marco)
                fila2.pack(fill=tk.X, padx=4, pady=2)
                for texto, clave, valores, actual in (("Operador", "ma_op", MATE_OPERADORES, ops[k]), ("Prioridad", "ma_pr", MATE_PRIORIDADES, prs[k])):
                    tk.Label(fila2, text=f"{texto} {k + 1}", font=FONT_S).pack(side=tk.LEFT)
                    b = tk.Menubutton(fila2, text=actual, font=FONT, relief=tk.RAISED, indicatoron=True, width=3)
                    m = tk.Menu(b, tearoff=0, font=FONT)
                    b["menu"] = m
                    for v in valores:
                        m.add_command(label=v, command=lambda v=v, k=k, clave=clave: guarda(clave, k, v, 3))
                    b.pack(side=tk.LEFT, padx=(2, 10))
        if mux:
            self._label("Con En = 0, AQ vale 0.", font=FONT_S, fg=MUTED).pack_configure(pady=(4, 0))
            return
        qen = tk.IntVar(value=int(c.get("ma_qen", 0)))

        def cambia_qen():
            app.commit_pending()
            app.push_undo()
            if qen.get():
                c["ma_qen"] = 1
            else:
                c.pop("ma_qen", None)
        tk.Checkbutton(self.body, text="Con En = 0 conservar el último valor de AQ", variable=qen, font=FONT_S,
                       command=cambia_qen).pack(anchor="w", pady=(4, 0))
        self._label("H es la prioridad más alta: se resuelve primero. Sin la casilla, AQ vale 0 cuando En = 0.",
                    font=FONT_S, fg=MUTED).pack_configure(pady=(4, 0))
