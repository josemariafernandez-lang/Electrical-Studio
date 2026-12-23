"""Archivos del proyecto y exportación a PDF e imagen."""
import os
from zlib import error as zlib_error
from tkinter import filedialog, messagebox
from model import APP_NAME, GRID, MARGIN_MM, PAPERS, Document, Project
import dialogs
import export
import imagenes
import ejemplos
import autoguardado
import portada


class FilesMixin:
    """Archivos del proyecto y exportación a PDF e imagen."""

    # ----------------------------------------------------------- archivos --
    def confirm_discard(self):
        if not self.dirty:
            return True
        return dialogs.ask_discard(self)

    def _load_doc(self, doc, path=None):
        self.sim_stop()
        self.dev_win_pos = {}                       # las ventanas de dispositivos del proyecto anterior no cuentan
        self.doc = doc
        self.cur = 0
        self.path, self.dirty = path, False
        autoguardado.borra()                        # ya no hay nada sin guardar
        self.sel = None
        self.wire_start = None
        self.bundle_pts = []
        self.drag = None
        self.mode = "select"
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.sheets_panel.refresh()
        self.refresh_panel(force=True)
        self.zoom_fit()

    def cmd_new(self):
        if self.sim or not self.confirm_discard():
            return
        self._load_doc(Document())

    def cmd_open(self):
        if self.sim or not self.confirm_discard():
            return
        p = filedialog.askopenfilename(filetypes=[("Proyecto", "*.pjt"), ("Proyecto antiguo (json)", "*.json"),
                                                   ("Todos", "*.*")])
        if not p:
            return
        try:
            doc = Document()
            doc.load(p)
        except Exception as ex:
            messagebox.showerror(APP_NAME, f"No se pudo abrir el archivo:\n{ex}")
            return
        self._load_doc(doc, p)
        if doc.avisos:
            messagebox.showwarning(APP_NAME, "Al abrir el proyecto:\n\n- " + "\n- ".join(doc.avisos))

    @staticmethod
    def _write_error(ex, path):
        """Mensaje claro cuando no se puede escribir un archivo."""
        name = os.path.basename(path)
        if isinstance(ex, PermissionError):
            if getattr(ex, "winerror", None) in (32, 33):
                return (f"No se puede sobrescribir el archivo «{name}» porque se encuentra "
                        "abierto en otro programa.\n\nCiérralo e inténtalo de nuevo.")
            return (f"No se puede escribir en «{name}».\n\nPuede que esté abierto en otro "
                    "programa o que no tengas permiso en esa carpeta.")
        return f"No se pudo guardar «{name}»:\n{ex}"

    def cmd_save(self):
        if self.sim:
            return
        if not self.path:
            return self.cmd_save_as()
        try:
            self.doc.save(self.path)
        except OSError as ex:
            messagebox.showerror(APP_NAME, self._write_error(ex, self.path))
            return
        self.dirty = False
        autoguardado.borra()
        self.update_status()

    def cmd_save_as(self):
        if self.sim:
            return
        p = filedialog.asksaveasfilename(defaultextension=".pjt",
                                         filetypes=[("Proyecto", "*.pjt")])
        if p:
            self.path = p
            self.cmd_save()

    def _paper_page(self, idx):
        """Página de PDF con el tamaño de papel de la hoja y sus márgenes."""
        saved = (self.cv, self.cur, self.scale, self.ox, self.oy, self.sel)
        saved_multi = list(self.multi)
        S = 2.0                                   # píxeles grabados por unidad del esquema
        rec = export.Recorder()
        self.cv, self.cur, self.scale, self.ox, self.oy, self.sel = rec, idx, S, 0, 0, None
        try:
            self.draw_scene(None)
            sw, sh = self.sheet_size()
            fw, fh = sw * S, sh * S
            if not self.doc.sheets[idx].titleblock:      # con cajetín el marco ya está
                rec.create_rectangle(2, 2, fw - 2, fh - 2, outline="#000000", width=4)
        finally:
            self.cv, self.cur, self.scale, self.ox, self.oy, self.sel = saved
            self.multi = saved_multi
        mm = 72 / 25.4                            # puntos PDF por milímetro
        info = PAPERS[self.doc.sheets[idx].paper]
        return dict(items=rec.items, page=(info["mm"][0] * mm, info["mm"][1] * mm),
                    k=info["cell_mm"] / (GRID * S) * mm,
                    ox=MARGIN_MM["left"] * mm, oy=MARGIN_MM["top"] * mm,
                    frame=(0, 0, fw, fh))

    def _export_name(self):
        base = os.path.splitext(os.path.basename(self.path))[0] if self.path else "esquema"
        return base

    def cmd_export_pdf(self):
        if self.sim:
            return
        idxs = list(range(len(self.doc.sheets)))
        if len(idxs) > 1:                           # varias hojas: elegir cuáles (todas por defecto)
            idxs = dialogs.ask_sheets(self, [sh.name for sh in self.doc.sheets])
            if not idxs:
                return
        p = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile=self._export_name(),
                                         filetypes=[("PDF", "*.pdf")])
        if not p:
            return
        try:
            pages = [self._paper_page(i) for i in idxs]
            export.write_pdf(p, pages)
        except OSError as ex:
            messagebox.showerror(APP_NAME, self._write_error(ex, p))
            return
        self.show_tip(f"PDF exportado ({len(pages)} hoja(s))")

    def cmd_insert_image(self):
        """Inserta una imagen (PNG con transparencia o SVG) en el centro de la vista."""
        if self.sim:
            return
        path = filedialog.askopenfilename(
            filetypes=[("Imágenes PNG y SVG", "*.png *.svg"), ("PNG", "*.png"),
                       ("SVG", "*.svg"), ("Todos los archivos", "*.*")])
        if not path:
            return
        self.cv.config(cursor="watch")
        self.update_idletasks()
        try:
            info = imagenes.load_file(path)
        except (OSError, ValueError, KeyError, zlib_error) as ex:
            self.cv.config(cursor="")
            messagebox.showerror(APP_NAME, f"No se pudo abrir la imagen:\n{ex}")
            return
        self.cv.config(cursor="")
        iw, ih = info["iw"], info["ih"]
        f = min(1.0, 300.0 / max(iw, ih))              # como mucho 15 cuadrículas de lado
        w, h = max(GRID, iw * f), max(GRID, ih * f)
        cx, cy = self.s2w(self.cv.winfo_width() / 2, self.cv.winfo_height() / 2)
        x1, y1 = self.snap(cx - w / 2), self.snap(cy - h / 2)
        self.set_mode("select")
        self.push_undo()
        s = self.project.add_shape("image", x1, y1, x1 + w, y1 + h, **info)
        self.sel = ("shape", s["id"])
        self.redraw()
        self.show_tip("Imagen insertada: arrástrala para moverla o tira de las esquinas para cambiar su tamaño")

    def cmd_export_png(self):
        if self.sim:
            return
        name = f"{self._export_name()}_{self.project.name}"
        p = filedialog.asksaveasfilename(defaultextension=".png", initialfile=name,
                                         filetypes=[("Imagen PNG", "*.png")])
        if not p:
            return
        try:
            page = self._paper_page(self.cur)          # la hoja actual entera, con su marco
            fw, fh = page["frame"][2], page["frame"][3]
            export.write_png(p, page["items"], int(fw), int(fh))
        except OSError as ex:
            messagebox.showerror(APP_NAME, self._write_error(ex, p))
            return
        self.show_tip("Imagen exportada (hoja actual)")

    def cmd_example(self, key):
        if self.sim or not self.confirm_discard():
            return
        self._load_doc(ejemplos.EJEMPLOS[key][1]())

    # -------------------------------------------------------- autoguardado --
    def _inicia_autoguardado(self):
        """Programa la copia automática y, si el programa se cerró de golpe la última vez, ofrece recuperarla."""
        self.after(autoguardado.PERIODO_MS, self._autoguarda)
        self.after(portada.DURACION_MS + 400, self.ofrece_recuperar)         # cuando ya se ve la ventana, no durante la portada

    def _autoguarda(self):
        autoguardado.autoguarda(self)

    def ofrece_recuperar(self):
        autoguardado.ofrece_recuperar(self, lambda t: messagebox.askyesno(APP_NAME, t, parent=self),
                                      lambda t: messagebox.showerror(APP_NAME, t))

    def on_close(self):
        if self.confirm_discard():
            self.sim_stop()
            autoguardado.borra()
            self.destroy()
