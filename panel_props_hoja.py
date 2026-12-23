"""Propiedades de varios elementos, cables, formas y hojas, y configuración del proyecto."""
import datetime
import tkinter as tk
import cajetin
import estilos
from model import PAPERS
from panelconst import FONT, FONT_B, FONT_S, MUTED


class HojaMixin:
    """Propiedades de varios elementos, cables, formas y hojas, y configuración del proyecto."""

    def _props_multi(self):
        app = self.app
        n = len(app.multi)
        self.title.config(text="Selección")
        self._label(f"{n} elementos seleccionados", font=FONT_B).pack_configure(pady=(2, 6))
        self._label("Arrastra uno de ellos para mover todos a la vez. Ctrl+clic añade o "
                    "quita elementos. Los cables unidos a la selección se estiran.",
                    fg=MUTED)

    def _props_wire(self, i):
        app = self.app
        w = app.project.wires[i]
        length = abs(w["x2"] - w["x1"]) + abs(w["y2"] - w["y1"])
        self.title.config(text="Propiedades")
        self._label("Cable", font=FONT_B).pack_configure(pady=(2, 6))
        self._label(f"De ({w['x1']}, {w['y1']}) a ({w['x2']}, {w['y2']})\n"
                    f"Longitud: {length}", fg=MUTED)
        self._style_pickers(w.get("color"), w.get("width", 2),
                            lambda c: app.set_wire_style(i, color=c),
                            lambda wd: app.set_wire_style(i, width=wd))

    def _props_sheet(self):
        app = self.app
        sheet = app.project
        self.title.config(text="Hoja")
        form = tk.Frame(self.body)
        form.pack(fill=tk.X, pady=(2, 0))
        form.columnconfigure(1, weight=1)
        name = tk.StringVar(value=sheet.name)
        entry = self._entry_row(form, 0, "Nombre", name)

        def commit():
            if app.project is not sheet:
                return
            new = name.get().strip()
            if new and new != sheet.name:
                app.push_undo()
                app.doc.rename_sheet(app.cur, new)
                app.sheets_panel.refresh()
            name.set(sheet.name)

        entry.bind("<Return>", lambda ev: (commit(), app.cv.focus_set()))
        entry.bind("<FocusOut>", lambda ev: commit())
        app.pending_commit = commit
        self._section("Tamaño de la hoja")
        paper = tk.StringVar(value=sheet.paper)
        self._keep.append(paper)          # si Python la libera, los botones pierden su estado
        for key, info in PAPERS.items():
            tk.Radiobutton(self.body, text=info["name"], variable=paper, value=key,
                           font=FONT, anchor="w",
                           command=self._act(lambda k=key: app.set_paper(k))
                           ).pack(fill=tk.X)
        if sheet.es_programa:             # el programa del PLC de la hoja: se ejecuta al simular (solo con un lenguaje a la vez)
            sim = tk.BooleanVar(value=sheet.simular)
            self._keep.append(sim)
            tk.Checkbutton(self.body, text="Simular hoja", variable=sim, font=FONT, anchor="w",
                           command=self._act(lambda: app.set_simular(sim.get()))).pack(fill=tk.X, pady=(6, 0))
        xr = tk.BooleanVar(value=sheet.referencias)
        self._keep.append(xr)
        tk.Checkbutton(self.body, text="Habilitar referencias cruzadas", variable=xr, font=FONT, anchor="w",
                       command=self._act(lambda: app.set_referencias(xr.get()))).pack(fill=tk.X, pady=(6, 0))
        tb = tk.BooleanVar(value=sheet.titleblock)
        self._keep.append(tb)
        tk.Checkbutton(self.body, text="Marco con referencias y cajetín", variable=tb,
                       font=FONT, anchor="w",
                       command=self._act(lambda: app.set_titleblock(tb.get()))
                       ).pack(fill=tk.X, pady=(6, 0))
        ind = tk.BooleanVar(value=sheet.en_indice)
        self._keep.append(ind)
        tk.Checkbutton(self.body, text="Incluir en índice del proyecto", variable=ind, font=FONT, anchor="w",
                       command=self._act(lambda: app.set_en_indice(ind.get()))).pack(fill=tk.X, pady=(6, 0))
        hints = {
            "shape_text": "Texto: haz clic en el esquema donde quieras colocarlo.",
            "shape_line": "Línea: arrastra de un extremo a otro. Con Mayús queda recta.",
            "shape_rect": "Rectángulo: arrastra de una esquina a la opuesta. "
                          "Con Mayús queda cuadrado.",
            "shape_circle": "Círculo: arrastra sobre la caja que lo contiene. "
                            "Con Mayús queda perfectamente redondo.",
        }
        if app.mode == "wire":
            self._label("Cable: clic en el punto de origen y clic en cada punto siguiente. "
                        "Esc o clic derecho para terminar.").pack_configure(pady=(10, 0))
        elif app.mode in hints:
            self._label(hints[app.mode] + " Esc o clic derecho para terminar."
                        ).pack_configure(pady=(10, 0))

    def _props_shape(self, s):
        app = self.app
        names = {"text": "Texto", "line": "Línea", "rect": "Rectángulo", "circle": "Círculo",
                 "image": "Imagen"}
        self.title.config(text="Propiedades")
        self._label(names[s["kind"]], font=FONT_B).pack_configure(pady=(2, 6))
        if s["kind"] == "text":
            form = tk.Frame(self.body)
            form.pack(fill=tk.X)
            form.columnconfigure(1, weight=1)
            tk.Label(form, text="Texto", font=FONT, anchor="w").grid(row=0, column=0, sticky="w")
            area, txt = self._text_area(form, s["text"])
            area.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 4))
            size = tk.StringVar(value=str(s.get("size", 14)))
            e_size = self._entry_row(form, 2, "Tamaño", size)

            def commit():
                if app.project.shape_by_id(s["id"]) is not s:
                    return
                new = txt.get("1.0", "end-1c")
                try:
                    sz = max(6, min(200, int(float(size.get().replace(",", ".")))))
                except ValueError:
                    sz = s.get("size", 14)
                changed = (bool(new.strip()) and new != s["text"]) or sz != s.get("size", 14)
                if changed:
                    app.push_undo()
                    if new.strip():
                        s["text"] = new
                    s["size"] = sz
                    app.redraw()
                if not txt.get("1.0", "end-1c").strip() or txt.get("1.0", "end-1c") != s["text"]:
                    txt.delete("1.0", tk.END)
                    txt.insert("1.0", s["text"])
                size.set(str(s.get("size", 14)))

            txt.bind("<FocusOut>", lambda ev: commit())
            e_size.bind("<Return>", lambda ev: (commit(), app.cv.focus_set()))
            e_size.bind("<FocusOut>", lambda ev: commit())
            app.pending_commit = commit
        elif s["kind"] == "image":
            w, h = abs(s["x2"] - s["x1"]), abs(s["y2"] - s["y1"])
            self._label(f"{s.get('iname', '')}\nOriginal: {s.get('iw', '?')} × {s.get('ih', '?')} px\n"
                        f"Ancho {w:g} · Alto {h:g}", fg=MUTED)
            self._label("Arrastra los cuadrados de las esquinas para cambiar el tamaño (se "
                        "mantienen las proporciones). Las zonas transparentes de un PNG "
                        "dejan ver lo que hay debajo.", font=FONT_S,
                        fg=MUTED).pack_configure(pady=(4, 0))
            return
        else:
            w, h = abs(s["x2"] - s["x1"]), abs(s["y2"] - s["y1"])
            self._label(f"Desde ({s['x1']}, {s['y1']}) hasta ({s['x2']}, {s['y2']})\n"
                        f"Ancho {w} · Alto {h}", fg=MUTED)
            self._label("Arrastra los cuadrados de los extremos para cambiar el tamaño.",
                        font=FONT_S, fg=MUTED).pack_configure(pady=(4, 0))
        style = estilos.resolved(s)
        sid = s["id"]
        if s["kind"] == "text":
            self._text_controls(style, lambda **kw: app.set_shape_style(sid, **kw))
        else:
            self._line_controls(s["kind"], style, lambda **kw: app.set_shape_style(sid, **kw))

    # ----------------------------------------------------------- configuración --
    def _build_config(self):
        app = self.app
        self.title.config(text="Configuración")
        self._section("Datos del proyecto")
        form = tk.Frame(self.body)
        form.pack(fill=tk.X, pady=(2, 0))
        form.columnconfigure(1, weight=1)
        vars_ = {}

        def commit():
            app.set_info({k: v.get().strip() for k, v in vars_.items()})

        def today(key):
            vars_[key].set(datetime.date.today().strftime("%d/%m/%Y"))
            commit()

        for r, (key, text) in enumerate(cajetin.INFO_FIELDS):
            vars_[key] = tk.StringVar(value=app.doc.info.get(key, ""))
            e = self._entry_row(form, r, text, vars_[key])
            e.bind("<Return>", lambda ev: (commit(), app.cv.focus_set()))
            e.bind("<FocusOut>", lambda ev: commit())
            if key.startswith("date"):
                tk.Button(form, text="Hoy", font=FONT_S,
                          command=lambda k=key: today(k)).grid(row=r, column=2, padx=(4, 0))
        app.pending_commit = commit
