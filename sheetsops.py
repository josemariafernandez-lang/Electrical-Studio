"""Operaciones con las hojas del proyecto."""
from tkinter import messagebox
import dialogs
import plantilla
import referencias
from model import APP_NAME, SHEET_KINDS, TEMPLATE_KINDS


class SheetsMixin:
    """Operaciones con las hojas del proyecto."""

    # ----------------------------------------------------------------- hojas --
    def switch_sheet(self, i):
        if not 0 <= i < len(self.doc.sheets):
            return
        self.commit_pending()
        self.commit_bundle()
        if i != self.cur:
            self._save_view()
            self.cur = i
            self._load_view()
            self.sel = None
            self.wire_start = None
            self.drag = None
        self.sheets_panel.refresh()
        self.redraw()

    def cmd_sheet_new(self):
        if self.sim:
            return
        self.commit_pending()
        kind = dialogs.ask_sheet_kind(self, [(k, v[0]) for k, v in SHEET_KINDS.items()])
        if not kind:
            return
        self.push_undo()
        sheet = self.doc.add_sheet(SHEET_KINDS[kind][1])
        if kind != "esquema":                      # las plantillas y el diagrama de contactos heredan el papel de la hoja actual
            sheet.paper = self.project.paper
        sheet.kind = kind
        sheet.referencias = kind == "esquema"        # las referencias cruzadas, habilitadas por omisión solo en las hojas de esquema
        self._save_view()
        self.cur = self.doc.sheets.index(sheet)
        if kind == "contactos":
            sheet.grid = True                      # la cuadrícula visible
            self.project.alimentacion_contactos()
        elif kind in ("funciones", "grafcet"):
            sheet.grid = True                      # el diagrama de funciones, igual pero sin alimentación: las señales van por los cables
        if kind in TEMPLATE_KINDS:
            self._fill_template()
        else:
            self._after_sheet_change()

    def cmd_sheet_update(self):
        """Regenera la hoja de portada, índice o lista de elementos (previo aviso)."""
        if self.sim:
            return
        self.commit_pending()
        kind = self.project.kind
        if kind not in TEMPLATE_KINDS:
            if any(s.referencias for s in self.doc.sheets):          # en las demás hojas, «Actualizar» recalcula las referencias cruzadas
                self.push_undo()
                con = referencias.calcula(self.doc)
                self.redraw()
                self.show_tip(f"Referencias cruzadas actualizadas: {con} {'bobina' if con == 1 else 'bobinas'} con contactos.")
            return
        if not messagebox.askyesno(
                APP_NAME, "Lo que se haya añadido o editado se perderá.\n\n¿Deseas continuar?"):
            return
        self.push_undo()
        if any(s.referencias for s in self.doc.sheets):
            referencias.calcula(self.doc)
        self._fill_template()

    def _fill_template(self):
        """Rellena la hoja activa según su tipo."""
        res = plantilla.fill_sheet(self.doc, self.cur, self.project.kind)
        self._after_sheet_change()
        if res:
            self.show_tip(f"Lista de elementos: {res[0]} componentes en {res[1]} "
                          f"{'hoja' if res[1] == 1 else 'hojas'}. Ctrl+Z deshace los cambios.")

    def cmd_sheet_duplicate(self):
        if self.sim:
            return
        self.commit_pending()
        self.push_undo()
        self._save_view()
        self.doc.duplicate_sheet(self.cur)
        self.cur += 1
        self._after_sheet_change()

    def cmd_sheet_delete(self):
        if self.sim:
            return
        self.commit_pending()
        if len(self.doc.sheets) <= 1:
            messagebox.showinfo(APP_NAME, "El proyecto necesita al menos una hoja.")
            return
        if not messagebox.askyesno(
                APP_NAME, f"¿Eliminar la hoja «{self.project.name}» y todo su contenido?"):
            return
        self.push_undo()
        self.doc.remove_sheet(self.cur)
        self.cur = min(self.cur, len(self.doc.sheets) - 1)
        self._after_sheet_change()

    def key_sheet(self, delta):
        """Teclas 1 y 2: pasa a la hoja anterior o siguiente (sin dar la vuelta)."""
        self.switch_sheet(self.cur + delta)

    def cmd_sheet_move(self, delta):
        if self.sim:
            return
        self.commit_pending()
        if not 0 <= self.cur + delta < len(self.doc.sheets):
            return
        self.push_undo()
        self.cur = self.doc.move_sheet(self.cur, delta)
        self.sheets_panel.refresh()
        self.redraw()

    def _after_sheet_change(self):
        self.sel = None
        self.wire_start = None
        self.bundle_pts = []
        self.drag = None
        self._load_view()
        self.sheets_panel.refresh()
        self.refresh_panel(force=True)
        self.redraw()
