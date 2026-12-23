"""Propiedades de componentes, cables, formas, hojas y configuración del proyecto (el panel de la derecha con un elemento seleccionado)."""
from types import SimpleNamespace
import tkinter as tk
from model import UMBRALES_REFERENCIABLES, RANGOS_PARAMETROS, FILTRO_MUESTRAS, tipo_base, COUNTER_DEFAULTS, LINKED, TERM_NAMES, TYPES, ensure_dash, term_names, uses_dash
from consts import BLUE
from panelconst import FONT, FONT_B, FONT_S, MUTED
from panel_props_elemento import ElementoMixin
from panel_props_hoja import HojaMixin
from panel_props_neumatica import NeumaticaMixin
from panel_props_grafcet import GrafcetMixin


class PropsMixin(ElementoMixin, HojaMixin, NeumaticaMixin, GrafcetMixin):
    """Propiedades de componentes, cables, formas, hojas y configuración del proyecto."""

    # ---------------------------------------------------------- propiedades --
    def _build_props(self):
        app = self.app
        sel = app.sel
        proj = app.project
        if not self.dialog or self.force_sheet:   # el panel solo muestra la hoja; el resto, con doble clic
            self._props_sheet()
        elif app.multi:
            self._props_multi()
        elif sel and sel[0] == "comp" and proj.comp_by_id(sel[1]):
            self._props_comp(proj.comp_by_id(sel[1]))
        elif sel and sel[0] == "wire" and 0 <= sel[1] < len(proj.wires):
            self._props_wire(sel[1])
        elif sel and sel[0] == "shape" and proj.shape_by_id(sel[1]):
            self._props_shape(proj.shape_by_id(sel[1]))
        else:
            self._props_sheet()

    def _entry_row(self, form, row, text, var):
        tk.Label(form, text=text, font=FONT, anchor="w").grid(row=row, column=0, sticky="w")
        e = tk.Entry(form, textvariable=var, width=14, font=FONT)
        e.grid(row=row, column=1, sticky="ew", padx=(6, 0), pady=2)
        if self.first_entry is None:
            self.first_entry = e
        return e

    def _props_comp(self, c):
        app = self.app
        info = TYPES[c["type"]]
        if info.get("grafcet"):                          # etapas, transiciones y acciones de la hoja GRAFCET: su propio formulario
            return self._props_grafcet(c)
        self.title.config(text="Propiedades")
        self._label(info["name"], font=FONT_B).pack_configure(pady=(2, 6))
        form = tk.Frame(self.body)
        form.pack(fill=tk.X)
        form.columnconfigure(1, weight=1)
        lab = tk.StringVar(value=c["label"])
        is_conn = info["kind"] == "conn"
        entries, asignables = self._fila_asignacion(c, info, form, lab, is_conn)
        hoja = tk.StringVar(value=c.get("hoja", ""))
        if is_conn and app.project.es_programa:          # en los lenguajes de programación solo unen líneas de la misma hoja: sin campo «Hoja»
            pass
        elif is_conn:
            entries.append(self._entry_row(form, 1, "Hoja", hoja))
            self._label("Hoja con la que se conecta (vacío = esta misma hoja). Para que la "
                        "señal pase deben coincidir el nombre y las hojas de la salida y "
                        "de la entrada.", font=FONT_S, fg=MUTED).pack_configure(pady=(4, 0))
        is_borne = bool(info.get("borne_n"))
        b_vacia = bool(info.get("borne_vacia"))             # diagrama de contactos: la borna empieza en blanco
        b0 = tk.StringVar(value="" if b_vacia and "borne0" not in c else str(c.get("borne0", 1)))
        una_borna = info.get("borne_n") == 1
        nivel = tk.StringVar(value=str(c.get("nivel", ""))) if una_borna else None
        if is_borne:
            entries.append(self._entry_row(form, 1, "Posición" if una_borna else "Borna inicial", b0))
            if una_borna:
                entries.append(self._entry_row(form, 2, "Nivel", nivel))
        npn = tk.IntVar(value=1 if c.get("npn") else 0)
        if info.get("wires") == 3:
            row = tk.Frame(form)
            row.grid(row=1, column=0, columnspan=2, sticky="w", pady=2)
            tk.Label(row, text="Tipo de salida").pack(side=tk.LEFT)
            for val, txt in ((0, "PNP"), (1, "NPN")):
                tk.Radiobutton(row, text=txt, variable=npn, value=val,
                               command=lambda: commit()).pack(side=tk.LEFT, padx=4)
        times, referencias = self._parametros_de_tiempo(c, form, entries, lambda: commit())

        if c["type"] == "LAMP":
            self._lamp_color_picker(c)
        guarda_cilindro = None
        if c["type"] in ("CYL_SE", "CYL_DE", "ACT_GIR", "VENTOSA"):
            guarda_cilindro, cuadros = self._panel_cilindro(c)
            entries.extend(cuadros)

        tvars, iovars = self._nombres_terminales(c, info, entries)

        if tipo_base(c["type"]) == "LD_MAXMIN":
            self._maxmin_reset(c)
        if tipo_base(c["type"]) in ("LD_MATE", "LD_MUX"):
            self._instruccion_aritmetica(c)
        if tipo_base(c["type"]) == "LD_ERRMATE":
            self._error_aritmetica(c)
        if tipo_base(c["type"]) == "LD_TEXTO":
            self._texto_aviso(c)

        bom = self._datos_de_lista(c, entries, lambda: commit())

        campos = SimpleNamespace(lab=lab, hoja=hoja, b0=b0, npn=npn, times=times, tvars=tvars, iovars=iovars, bom=bom,
                                 referencias=referencias, is_conn=is_conn, is_borne=is_borne, b_vacia=b_vacia, nivel=nivel, una_borna=una_borna)

        def commit():
            self._confirma_componente(c, campos)
            if guarda_cilindro:
                guarda_cilindro()

        for e in entries:
            e.bind("<Return>", lambda ev: (commit(), app.cv.focus_set()))
            e.bind("<FocusOut>", lambda ev: commit())
        app.pending_commit = commit
        if asignables:
            lab.trace_add("write", lambda *a: commit())

        if c["type"] in LINKED:
            self._section("Enlazado por etiqueta")
            refs = app.doc.cross_refs(c)
            if not refs:
                self._label("Ningún otro elemento del proyecto tiene esta etiqueta.",
                            font=FONT_S, fg=MUTED)
            for si, other in refs[:12]:
                text = f"{app.doc.sheets[si].name}: {TYPES[other['type']]['name']}"
                self._button(text, lambda si=si, o=other: app.do(app.goto_comp, si, o),
                             anchor="w", relief=tk.FLAT, fg=BLUE)
            if len(refs) > 12:
                self._label(f"… y {len(refs) - 12} más", font=FONT_S, fg=MUTED)

    def _confirma_componente(self, c, f):
        """Guarda en el componente lo escrito en su formulario (`f`: las variables del formulario) y lo redibuja, si algo cambió."""
        app, info = self.app, TYPES[c["type"]]
        lab, hoja, b0, npn, times, tvars, iovars, bom = f.lab, f.hoja, f.b0, f.npn, f.times, f.tvars, f.iovars, f.bom
        referencias, is_conn, is_borne, b_vacia = f.referencias, f.is_conn, f.is_borne, f.b_vacia
        nivel, una_borna = f.nivel, f.una_borna
        if app.project.comp_by_id(c["id"]) is not c:
            return
        new = lab.get().strip()
        if new and uses_dash(c["type"]):
            new = ensure_dash(new)
        tnew = [v.get().strip() for v in tvars]
        tchanged = bool(tvars) and tnew != term_names(c)
        newt = {}
        for field, var in times.items():
            dflt = COUNTER_DEFAULTS.get(field, 5.0)
            if field in UMBRALES_REFERENCIABLES and tipo_base(c["type"]) != "LD_DIFUM" and var.get().strip() in (et for et, _ in referencias):
                newt[field] = var.get().strip()          # referencia a un bloque con salida analógica
                continue
            try:
                v = float(var.get().replace(",", "."))
                if field == "fl_n":                          # filtro analógico: 8, 16, 32, 64, 128 o 256 muestras (la más cercana)
                    newt[field] = min(FILTRO_MUESTRAS, key=lambda n: abs(n - v))
                elif field in RANGOS_PARAMETROS:             # entero entre los márgenes del parámetro
                    newt[field] = int(round(max(RANGOS_PARAMETROS[field][0], min(RANGOS_PARAMETROS[field][1], v))))
                elif field == "um_a":                        # ganancia (la de la rampa, de 0 a 10)
                    newt[field] = round(max(0.0 if tipo_base(c["type"]) == "LD_RAMPA" else -10.0, min(10.0, v)), 2)
                else:
                    newt[field] = int(round(v)) if field in COUNTER_DEFAULTS else max(0.0, v)
            except ValueError:
                actual = c.get(field, dflt)
                var.set(actual if isinstance(actual, str) else f"{actual:g}")
        tmchanged = any(v != c.get(f, COUNTER_DEFAULTS.get(f, 5.0)) for f, v in newt.items())
        hnew = hoja.get().strip()
        hchanged = is_conn and hnew != c.get("hoja", "")
        bchanged = False
        if is_borne:
            if b_vacia and not b0.get().strip():
                bnew = None                                 # en blanco: se quita el número
                bchanged = "borne0" in c
            else:
                try:
                    bnew = max(0, int(b0.get().strip()))
                    bchanged = bnew != int(c.get("borne0", 1)) or (b_vacia and "borne0" not in c)
                except ValueError:
                    b0.set("" if b_vacia and "borne0" not in c else str(c.get("borne0", 1)))
        nivel_new = nivel.get().strip() if una_borna else ""
        nivchanged = una_borna and nivel_new != str(c.get("nivel", ""))
        nchanged = info.get("wires") == 3 and bool(npn.get()) != bool(c.get("npn"))
        bnew_ = {k: v.get().strip() for k, v in bom.items()}
        bomchanged = any(v != c.get(k, "") for k, v in bnew_.items())
        ionew = {k: v.get().strip() for k, v in iovars.items() if v.get().strip()}
        iochanged = bool(iovars) and ionew != c.get("io", {})
        changed = (bool(new and new != c["label"]) or tchanged or tmchanged or hchanged
                   or bchanged or nchanged or bomchanged or iochanged or nivchanged)
        if changed:
            app.push_undo()
            if new:
                c["label"] = new
            if nivchanged:
                if nivel_new:
                    c["nivel"] = nivel_new
                else:
                    c.pop("nivel", None)
            if bchanged:
                if bnew is None:
                    c.pop("borne0", None)
                else:
                    c["borne0"] = bnew
            if nchanged:
                if npn.get():
                    c["npn"] = True
                else:
                    c.pop("npn", None)
            if hchanged:
                if hnew:
                    c["hoja"] = hnew
                else:
                    c.pop("hoja", None)
            if tchanged:
                if tnew == TERM_NAMES[c["type"]]:
                    c.pop("tn", None)
                else:
                    c["tn"] = tnew
            if iochanged:
                if ionew:
                    c["io"] = ionew
                else:
                    c.pop("io", None)
            c.update(newt)
            for k, v in bnew_.items():
                if v:
                    c[k] = v
                else:
                    c.pop(k, None)
            app.redraw()
        lab.set(c["label"])
        for v, nm in zip(tvars, term_names(c)):
            v.set(nm)

