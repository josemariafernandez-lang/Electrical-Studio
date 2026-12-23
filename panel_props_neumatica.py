"""Propiedades de los elementos neumáticos (ver neumatica.py): detectores, muelle o posición inicial, velocidad, válvula y carrera. La ventosa solo
lleva la válvula."""
import tkinter as tk
import neumatica
from model import ensure_dash
from panelconst import FONT, FONT_S, MUTED


class NeumaticaMixin:
    """Panel del cilindro, el actuador giratorio o la ventosa: devuelve la función que guarda lo escrito y los cuadros de texto (para guardar al salir de ellos)."""

    def _panel_cilindro(self, c):
        app = self.app
        d = neumatica.datos(c)
        base = c.get("label") or "-A"
        sug_det, sug_exp, sug_ret, sug_evac = neumatica.sugerencias(app.project, c)
        etiquetas = {k: tk.StringVar(value=e if (c.get("cil_" + k) or on) else sug_det[k]) for k, e, on, _ in d.sensores}   # el que no se lleva, con una libre
        lleva = {k: tk.IntVar(value=int(on)) for k, _, on, _ in d.sensores}
        vel = {"vexp": tk.StringVar(value=str(c.get("cil_vexp", 100))), "vcon": tk.StringVar(value=str(c.get("cil_vcon", 100)))}
        reg = {"vexp": tk.IntVar(value=int(d.reg_exp)), "vcon": tk.IntVar(value=int(d.reg_con))}
        valv = tk.StringVar(value=d.valv)
        bexp = tk.StringVar(value=d.bexp if d.bobina_expandir or c.get("cil_bexp") else sug_exp)
        bret = tk.StringVar(value=d.bret if d.bobina_retraer or c.get("cil_bret") else sug_ret)
        carrera = tk.StringVar(value=f"{d.t100:g}")
        reposo = tk.StringVar(value=d.inicial)
        vac, evac = tk.IntVar(value=int(d.vacuostato)), tk.StringVar(value=d.evac if (d.vacuostato or c.get("cil_evac")) else sug_evac)
        entradas = []

        def guarda(refrescar=False):
            if app.project.comp_by_id(c["id"]) is not c:
                return
            nuevo = {}
            por_omision = {k: (e, on) for k, _, _, e, on in neumatica.sensores_de(c["type"])}
            for k, (e0, on0) in por_omision.items():
                e = ensure_dash(etiquetas[k].get().strip() or e0)
                if e != (e0 if lleva[k].get() else sug_det[k]):      # la sugerida de un detector que no se lleva no se guarda (no gasta el número)
                    nuevo["cil_" + k] = e
                if bool(lleva[k].get()) != on0:
                    nuevo[f"cil_{k}_on"] = bool(lleva[k].get())
            for k in ("vexp", "vcon"):
                try:
                    v = max(neumatica.VELOCIDAD_MINIMA, min(neumatica.VELOCIDAD_MAXIMA, int(round(float(vel[k].get().replace(",", "."))))))
                except ValueError:
                    v = int(c.get("cil_" + k, 100))
                vel[k].set(str(v))
                if reg[k].get():
                    nuevo[f"cil_{k}_on"] = True
                if reg[k].get() or v != 100:
                    nuevo["cil_" + k] = v
            if valv.get() != neumatica.valvula_por_omision(c["type"]):
                nuevo["cil_valv"] = valv.get()
            if c["type"] == "VENTOSA":
                if vac.get():
                    nuevo["cil_vac"] = True
                if ensure_dash(evac.get().strip() or neumatica.ETIQUETA_VACUOSTATO) != (neumatica.ETIQUETA_VACUOSTATO if vac.get() else sug_evac):
                    nuevo["cil_evac"] = ensure_dash(evac.get().strip())
            if reposo.get() == "ext":
                nuevo["cil_reposo"] = "ext"
            n_exp, n_ret = neumatica.bobinas_necesarias(valv.get(), reposo.get(), c["type"] in neumatica.DOBLES)
            if n_exp and ensure_dash(bexp.get().strip() or base + "+") != ensure_dash(base + "+"):
                nuevo["cil_bexp"] = ensure_dash(bexp.get().strip())
            if n_ret and ensure_dash(bret.get().strip() or base + "-") != ensure_dash(base + "-"):
                nuevo["cil_bret"] = ensure_dash(bret.get().strip())
            try:
                t = max(0.05, float(carrera.get().replace(",", ".")))
            except ValueError:
                t = d.t100
            carrera.set(f"{t:g}")
            if t != neumatica.TIEMPO_POR_OMISION:
                nuevo["cil_t"] = t
            actuales = {k: v for k, v in c.items() if k.startswith("cil_")}
            if nuevo == actuales:
                return
            app.push_undo()
            for k in actuales:
                del c[k]
            c.update(nuevo)
            if refrescar:
                app.refresh_panel(force=True)
            app.redraw()

        def fila(frame, texto, var, check, row, ancho=8, al_marcar=None):
            tk.Label(frame, text=texto, font=FONT, anchor="w").grid(row=row, column=0, sticky="w")
            e = tk.Entry(frame, textvariable=var, width=ancho, font=FONT)
            e.grid(row=row, column=1, sticky="e", padx=(6, 0), pady=1)
            entradas.append(e)
            if check is not None:
                tk.Checkbutton(frame, variable=check, command=al_marcar or (lambda: guarda())).grid(row=row, column=2)

        if not d.ventosa:                                                  # la ventosa solo lleva su válvula
            self._section("Finales de carrera" if d.giratorio else "Detectores")
            f = tk.Frame(self.body)
            f.pack(fill=tk.X)
            f.columnconfigure(0, weight=1)
            for i, (k, nombre, _, _, _) in enumerate(neumatica.sensores_de(c["type"])):
                fila(f, nombre, etiquetas[k], lleva[k], i)

            if d.doble:                                                        # sin muelle: solo dónde está el vástago al empezar
                self._section("Posición inicial")
                opciones = (("ret", "Izquierda"), ("ext", "Derecha")) if d.giratorio else (("ret", "Contraído"), ("ext", "Expandido"))
            else:
                self._section("Muelle")
                opciones = (("ret", "Retorno por muelle (normalmente contraído)"), ("ext", "Carrera por muelle (normalmente expandido)"))
            for clave, nombre in opciones:
                tk.Radiobutton(self.body, text=nombre, variable=reposo, value=clave, font=FONT, anchor="w",
                               command=lambda: guarda(refrescar=True)).pack(anchor="w")

            self._section("Velocidad")
            f = tk.Frame(self.body)
            f.pack(fill=tk.X)
            f.columnconfigure(0, weight=1)
            fila(f, "Velocidad giro a la derecha %" if d.giratorio else "Velocidad expandir %", vel["vexp"], reg["vexp"], 0, ancho=5)
            fila(f, "Velocidad giro a la izquierda %" if d.giratorio else "Velocidad contraer %", vel["vcon"], reg["vcon"], 1, ancho=5)
            fila(f, "Carrera completa al 100 % (s)", carrera, None, 2, ancho=5)

        if d.ventosa:
            self._section("Vacuostato")
            f = tk.Frame(self.body)
            f.pack(fill=tk.X)
            f.columnconfigure(0, weight=1)
            fila(f, "Etiqueta del contacto", evac, vac, 0, ancho=10)
        self._section("Electroválvula")
        for clave, nombre in neumatica.valvulas_de(c["type"]).items():
            tk.Radiobutton(self.body, text=nombre, variable=valv, value=clave, font=FONT, anchor="w",
                           command=lambda: guarda(refrescar=True)).pack(anchor="w")
        f = tk.Frame(self.body)
        f.pack(fill=tk.X, pady=(4, 0))
        f.columnconfigure(0, weight=1)
        if d.bobina_expandir:                           # con una 3/2 monoestable solo hay la bobina que da el aire
            fila(f, "Bobina de aspirar" if d.ventosa else "Bobina de girar a la derecha" if d.giratorio else "Bobina de expandir", bexp, None, 0, ancho=10)
        if d.bobina_retraer:
            fila(f, "Bobina de soltar" if d.ventosa else "Bobina de girar a la izquierda" if d.giratorio else "Bobina de retraer", bret, None, 1, ancho=10)
        return guarda, entradas
