"""Propiedades de los elementos GRAFCET: número de etapa, condición de transición, destino de una acción y tiempo de una temporizada."""
import re
import tkinter as tk
import grafcet
from model import TYPES
from panelconst import FONT, FONT_B, FONT_S

ROJO = "#c62828"


class GrafcetMixin:
    """Formularios de las etapas, las transiciones y las acciones de una hoja GRAFCET."""

    def _props_grafcet(self, c):
        app = self.app
        self.title.config(text="Propiedades")
        self._label(TYPES[c["type"]]["name"], font=FONT_B).pack_configure(pady=(2, 6))
        form = tk.Frame(self.body)
        form.pack(fill=tk.X)
        form.columnconfigure(1, weight=1)
        tipo = c["type"]
        if tipo in ("GR_INIT", "GR_STEP"):
            self._grafcet_etapa(c, form)
        elif tipo == "GR_TRANS":
            self._grafcet_transicion(c, form)
        elif tipo == "GR_COND":                                       # lo que activa y, debajo, su condición
            self._grafcet_accion(c, form)
            self._grafcet_transicion(c, form, f0=1)
        elif tipo in ("GR_PAR_START", "GR_PAR_END"):
            self._grafcet_paralelo(c, form)
        elif tipo == "GR_COUNT":
            self._grafcet_conteo(c, form)
        elif tipo in ("GR_ACTION", "GR_SET", "GR_RESET", "GR_PULSE"):
            self._grafcet_accion(c, form)
        else:
            self._grafcet_temporizada(c, form)

    # --- ayudas -----------------------------------------------------------------------------
    def _cambia(self, c, **campos):
        """Guarda campos del componente (con deshacer) si alguno cambia, y redibuja. Un valor None borra el campo."""
        app = self.app
        if app.project.comp_by_id(c["id"]) is not c:
            return False
        if all(c.get(k, "") == ("" if v is None else v) for k, v in campos.items()):
            return False
        app.push_undo()
        for k, v in campos.items():
            if v is None:
                c.pop(k, None)
            else:
                c[k] = v
        return True

    def _ligar(self, entradas, commit):
        for e in entradas:
            e.bind("<Return>", lambda ev: (commit(), self.app.cv.focus_set()))
            e.bind("<FocusOut>", lambda ev: commit())
        self.app.pending_commit = commit

    def _aviso(self, form, fila):
        """Etiqueta roja bajo un campo, para lo que está mal escrito."""
        lab = tk.Label(form, text="", font=FONT_S, fg=ROJO, anchor="w", justify=tk.LEFT, wraplength=230)
        lab.grid(row=fila, column=0, columnspan=2, sticky="w", pady=(0, 2))
        return lab

    # --- etapas -------------------------------------------------------------------------------
    def _grafcet_etapa(self, c, form):
        app = self.app
        num = tk.StringVar(value=c["label"])
        e = self._entry_row(form, 0, "Número", num)
        aviso = self._aviso(form, 1)

        def commit():
            nuevo = num.get().strip()
            if not re.fullmatch(r"\d+", nuevo):
                aviso.config(text="El número de etapa es un número entero")
                num.set(c["label"])
                return
            nuevo = str(int(nuevo))
            otras = {o["label"] for h in app.doc.sheets for o in h.comps if o["type"] in ("GR_INIT", "GR_STEP") and o is not c}
            if nuevo in otras:
                aviso.config(text=f"Ya hay una etapa {nuevo}")
                num.set(c["label"])
                return
            aviso.config(text="")
            viejo = c["label"]
            if self._cambia(c, label=nuevo):
                grafcet.renombra(app.doc.sheets, "X" + viejo, "X" + nuevo)        # las condiciones que la usaban la siguen
                app.redraw()
            num.set(c["label"])
        self._ligar([e], commit)

    # --- transiciones ---------------------------------------------------------------------------
    def _grafcet_transicion(self, c, form, f0=0):
        app = self.app
        cond = tk.StringVar(value=c.get("cond", ""))
        e = self._entry_row(form, f0, "Condición", cond)
        e.config(width=24)
        aviso = self._aviso(form, f0 + 1)

        def inserta(texto):
            e.focus_set()
            e.insert(e.index(tk.INSERT), texto)
            comprueba()

        self._menu_operandos(form, f0 + 2, inserta)
        botones = (("OR", "+"), ("AND", "*"), ("NOT", "!")), (("(", "("), (")", ")"), ("Flanco ↑", "[P]"), ("Flanco ↓", "[N]")), \
                   (("=", "="), ("<", "<"), (">", ">"), ("<=", "<="), (">=", ">="))
        for fila, grupo in enumerate(botones):
            barra = tk.Frame(form)
            barra.grid(row=f0 + 3 + fila, column=0, columnspan=2, sticky="w", pady=(10 if fila == 0 else 2, 0))
            for texto, signo in grupo:
                tk.Button(barra, text=texto, font=FONT_S, width=8 if len(texto) > 3 else 5 if len(texto) > 1 else 3,
                          command=lambda s=signo: inserta(s)).pack(side=tk.LEFT, padx=1)

        def comprueba(*_):
            aviso.config(text=grafcet.revisa(cond.get(), grafcet.contexto(app.doc)) or "")
        cond.trace_add("write", comprueba)
        comprueba()

        def commit():
            nuevo = cond.get().strip()
            if self._cambia(c, cond=nuevo or None):
                app.redraw()
        self._ligar([e], commit)

    def _menu_operandos(self, form, fila, inserta):
        """Desplegable «Insertar» con las entradas, memorias, salidas, y temporizadores que existen."""
        ctx = grafcet.contexto(self.app.doc)
        boton = tk.Menubutton(form, text="Insertar", font=FONT_S, relief=tk.RAISED, indicatoron=True)
        menu = tk.Menu(boton, tearoff=0, font=FONT)
        boton["menu"] = menu
        nombres = self.app.doc.nombres_io()
        grupos = [("Entradas", [f"I{n}" for n in range(1, ctx["entradas"] + 1)]),
                  ("Memorias", [f"M{n}" for n in range(1, 65)]),
                  ("Salidas", [f"Q{n}" for n in range(1, ctx["salidas"] + 1)]),
                  ("Temporizadores", [t + "#3s" for t in sorted(ctx["temporizadores"], key=lambda t: int(t[1:]))]),
                  ("Contadores", [c + "=1" for c in grafcet.CONTADORES])]
        for titulo, lista in grupos:
            if not lista:
                continue
            sub = tk.Menu(menu, tearoff=0, font=FONT)
            for i, k in enumerate(lista):
                sub.add_command(label=f"{k}   {nombres[k]}" if nombres.get(k) else k, command=lambda k=k: inserta(k),
                                columnbreak=bool(i and i % 16 == 0))
            menu.add_cascade(label=titulo, menu=sub)
        boton.grid(row=fila, column=0, columnspan=2, sticky="w", pady=(4, 0))

    # --- acciones ---------------------------------------------------------------------------------
    def _grafcet_accion(self, c, form):
        app = self.app
        opciones = app.doc.opciones_programa(c["type"], c)
        if c["label"] not in opciones:
            opciones = [c["label"]] + opciones
        nombres = app.doc.nombres_asignacion()
        texto = lambda k: f"{k}   {nombres[k]}" if nombres.get(k) else k
        tk.Label(form, text={"GR_SET": "Pone a 1", "GR_RESET": "Pone a 0", "GR_PULSE": "Pulso en"}.get(c["type"], "Activa"), font=FONT, anchor="w").grid(row=0, column=0, sticky="w")
        boton = tk.Menubutton(form, text=texto(c["label"]), font=FONT, relief=tk.RAISED, indicatoron=False, anchor="w", width=30)
        menu = tk.Menu(boton, tearoff=0, font=FONT)
        boton["menu"] = menu

        def elige(k):
            if self._cambia(c, label=k):
                app.redraw()
            boton.config(text=texto(c["label"]))
        for i, k in enumerate(opciones):
            menu.add_command(label=texto(k), command=lambda k=k: elige(k), columnbreak=bool(i and i % 16 == 0))
        boton.grid(row=0, column=1, sticky="w", padx=(6, 0), pady=2)
        if c["type"] == "GR_PULSE":
            dur = tk.StringVar(value=f"{float(c.get('pulso', 0)):g}")
            e = self._entry_row(form, 1, "Duración (s)", dur)
            aviso = self._aviso(form, 2)

            def commit():
                try:
                    v = max(0.0, float(dur.get().replace(",", ".")))
                    aviso.config(text="")
                except ValueError:
                    v = float(c.get("pulso", 0))
                    aviso.config(text="La duración es un número de segundos (0 = un ciclo)")
                if self._cambia(c, pulso=v or None):
                    app.redraw()
                dur.set(f"{float(c.get('pulso', 0)):g}")
            self._ligar([e], commit)

    def _grafcet_paralelo(self, c, form):
        """Doble línea de las etapas en paralelo: su ancho (múltiplo de 20)."""
        from model import grafcet_ancho
        app = self.app
        ancho = tk.StringVar(value=str(grafcet_ancho(c) // 20))
        e = self._entry_row(form, 0, "Ancho (cuadrículas)", ancho)
        aviso = self._aviso(form, 1)

        def commit():
            try:
                v = grafcet_ancho(dict(ancho=float(ancho.get().replace(",", ".")) * 20))
                aviso.config(text="")
            except ValueError:
                v = grafcet_ancho(c)
                aviso.config(text="El ancho es un número de cuadrículas (de 2 a 60)")
            if self._cambia(c, ancho=v):
                app.redraw()
            ancho.set(str(grafcet_ancho(c) // 20))
        self._ligar([e], commit)

    def _grafcet_conteo(self, c, form):
        """Acción de conteo: contador (C1…C16), operación (establecer, incrementar o decrementar) y el valor."""
        app = self.app
        operaciones = (("set", "Establecer contador a"), ("inc", "Incrementar contador en"), ("dec", "Decrementar contador en"))
        nombre_op = dict(operaciones)
        tk.Label(form, text="Contador", font=FONT, anchor="w").grid(row=0, column=0, sticky="w")
        b1 = tk.Menubutton(form, text=c["label"], font=FONT, relief=tk.RAISED, indicatoron=False, anchor="w", width=30)
        m1 = tk.Menu(b1, tearoff=0, font=FONT)
        b1["menu"] = m1
        tk.Label(form, text="Operación", font=FONT, anchor="w").grid(row=1, column=0, sticky="w")
        b2 = tk.Menubutton(form, text=nombre_op[c.get("op", "set")], font=FONT, relief=tk.RAISED, indicatoron=False, anchor="w", width=30)
        m2 = tk.Menu(b2, tearoff=0, font=FONT)
        b2["menu"] = m2
        valor = tk.StringVar(value=str(c.get("valor", 0)))
        e = self._entry_row(form, 2, "Valor", valor)
        aviso = self._aviso(form, 3)

        def elige_contador(k):
            if self._cambia(c, label=k):
                app.redraw()
            b1.config(text=c["label"])

        def elige_op(k):
            if self._cambia(c, op=k):
                app.redraw()
            b2.config(text=nombre_op[c.get("op", "set")])
        for k in grafcet.CONTADORES:
            m1.add_command(label=k, command=lambda k=k: elige_contador(k))
        for k, texto in operaciones:
            m2.add_command(label=texto, command=lambda k=k: elige_op(k))
        b1.grid(row=0, column=1, sticky="w", padx=(6, 0), pady=2)
        b2.grid(row=1, column=1, sticky="w", padx=(6, 0), pady=2)

        def commit():
            try:
                v = int(valor.get().strip())
                aviso.config(text="")
            except ValueError:
                v = int(c.get("valor", 0))
                aviso.config(text="El valor es un número entero")
            if self._cambia(c, valor=v):
                app.redraw()
            valor.set(str(c.get("valor", 0)))
        self._ligar([e], commit)

    def _grafcet_temporizada(self, c, form):
        """Acción temporizada: elige una salida, un bit de memoria o uno de los 16 temporizadores (T1…T16, sin repetir)."""
        app = self.app
        nombres = app.doc.nombres_asignacion()
        texto = lambda k: f"{k}   {nombres[k]}" if nombres.get(k) else k
        tk.Label(form, text="Activa", font=FONT, anchor="w").grid(row=0, column=0, sticky="w")
        boton = tk.Menubutton(form, text=texto(c["label"]), font=FONT, relief=tk.RAISED, indicatoron=False, anchor="w", width=30)
        menu = tk.Menu(boton, tearoff=0, font=FONT)
        boton["menu"] = menu

        def elige(k):
            if self._cambia(c, label=k):
                app.redraw()
            boton.config(text=texto(c["label"]))
        opciones = app.doc.opciones_programa("GR_TIMER", c)
        usados = {o["label"] for h in app.doc.sheets for o in h.comps if o["type"] == "GR_TIMER" and o is not c}
        grupos = (("Temporizadores", [t for t in grafcet.TEMPORIZADORES if t not in usados]),
                  ("Salidas", [o for o in opciones if o[0] == "Q"]), ("Memorias", [o for o in opciones if o[0] == "M"]))
        for titulo, lista in grupos:
            if not lista:
                continue
            sub = tk.Menu(menu, tearoff=0, font=FONT)
            for i, k in enumerate(lista):
                sub.add_command(label=texto(k), command=lambda k=k: elige(k), columnbreak=bool(i and i % 16 == 0))
            menu.add_cascade(label=titulo, menu=sub)
        boton.grid(row=0, column=1, sticky="w", padx=(6, 0), pady=2)
