"""Deshacer/rehacer y acciones sobre la selección (rotar, borrar, copiar...)."""
from dispositivos import REGISTRO as DISP
from dispositivos_win import abrir as abrir_ventana
from model import GRID
from consts import NON_PLACING, SHAPE_MODES


class ActionsMixin:
    """Deshacer/rehacer y acciones sobre la selección (rotar, borrar, copiar...)."""

    # ------------------------------------------------------------- deshacer --
    def push_undo(self):
        self.undo_stack.append((self.doc.dumps(), self.cur))
        if len(self.undo_stack) > 100:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self.dirty = True

    def _restore(self, snap, keep_sel=False):
        data, cur = snap
        old_sel = self.sel
        self._save_view()                      # el zoom y el desplazamiento actuales no deben cambiar
        views = [s.view for s in self.doc.sheets]
        self.doc.loads(data)
        for s, v in zip(self.doc.sheets, views):
            s.view = v
        self.cur = min(cur, len(self.doc.sheets) - 1)
        self.sel = old_sel if keep_sel else None
        self.wire_start = None
        self.bundle_pts = []
        self.dirty = True
        self._load_view()
        self.sheets_panel.refresh()
        self.refresh_panel(force=True)
        self.redraw()

    def cmd_undo(self):
        if self.sim or not self.undo_stack:
            return
        self.redo_stack.append((self.doc.dumps(), self.cur))
        self._restore(self.undo_stack.pop())

    def cmd_redo(self):
        if self.sim or not self.redo_stack:
            return
        self.undo_stack.append((self.doc.dumps(), self.cur))
        self._restore(self.redo_stack.pop())

    # -------------------------------------------------------------- acciones --
    def cmd_rotate(self):
        if self.sim:
            return
        placing = self.mode not in NON_PLACING and self.mode not in SHAPE_MODES
        if placing:
            self.ghost_rot = (self.ghost_rot + 1) % 4
        elif self.sel and self.sel[0] == "comp":
            c = self.project.comp_by_id(self.sel[1])
            if c:
                self.push_undo()
                snap = self.project.begin_move(c)
                self.project.apply_move(snap, c["x"], c["y"], (c.get("rot", 0) + 1) % 4)
        self.redraw()

    @staticmethod
    def borra_xref(c):
        """Quita la tabla de referencias cruzadas de un componente (vuelve con «Actualizar»)."""
        c.pop("xref", None)
        c.pop("xref_off", None)

    def cmd_delete(self):
        """Borra la selección (uno o varios elementos)."""
        if self.sim or not (self.sel or self.multi):
            return
        self.push_undo()
        if not self.multi and self.sel[0] == "xref":               # la tabla de referencias cruzadas de un componente
            c = self.project.comp_by_id(self.sel[1])
            if c:
                self.borra_xref(c)
            self.sel = None
            self.redraw()
            return
        if self.multi:
            self.project.delete_items(self.multi)
        else:
            self.project.delete_item(self.sel)
        self.sel = None
        self.redraw()

    def cmd_flip(self):
        """Voltea (espeja) el componente seleccionado o el que se va a colocar."""
        if self.sim or self.mode in SHAPE_MODES:
            return
        if self.mode not in NON_PLACING:
            self.ghost_flip ^= 1
        elif self.sel and self.sel[0] == "comp":
            c = self.project.comp_by_id(self.sel[1])
            if c:
                self.push_undo()
                snap = self.project.begin_move(c)
                self.project.apply_move(snap, c["x"], c["y"], c.get("rot", 0),
                                        flip=1 - c.get("flip", 0))
        elif self.sel and self.sel[0] == "shape":
            s = self.project.shape_by_id(self.sel[1])
            if s and s["kind"] == "line":           # espeja la diagonal de la línea
                self.push_undo()
                s["x1"], s["x2"] = s["x2"], s["x1"]
        self.redraw()

    def cmd_copy(self):
        """Copia la selección (uno o varios elementos)."""
        if self.sim:
            return
        copied = self.project.copy_items(self.current_items())
        if copied:
            self.clipboard = copied
            self.show_tip("Copiado: pégalo con Ctrl+V, también en otra hoja")
            self.update_toolbar()

    def cmd_cut(self):
        """Cortar: copia la selección y la borra (Ctrl+X)."""
        if self.sim:
            return
        copied = self.project.copy_items(self.current_items())
        if not copied:
            return
        self.clipboard = copied
        self.cmd_delete()                      # (guarda el estado para deshacer)
        self.show_tip("Cortado: pégalo con Ctrl+V, también en otra hoja")
        self.update_toolbar()

    def cmd_paste(self):
        """Pega lo copiado: sigue al ratón hasta que se hace clic."""
        if self.sim or not self.clipboard or self.mode == "paste":
            return
        self.set_mode("paste")
        self.show_tip("Haz clic donde quieras pegar · Esc o clic derecho cancela")

    def paste_offset(self):
        """Desplazamiento que lleva lo copiado a la cuadrícula bajo el ratón."""
        ax, ay = self.project.items_anchor(self.clipboard)
        return (self.snap(self.mouse_w[0]) - ax, self.snap(self.mouse_w[1]) - ay)

    def paste_here(self):
        """Coloca lo copiado donde está el ratón y lo deja seleccionado."""
        if not self.clipboard:
            return
        dx, dy = self.paste_offset()
        self.push_undo()
        new = self.project.paste_items(self.clipboard, dx, dy)
        self.set_mode("select")
        self.set_selection(new)
        self.redraw()

    def cmd_duplicate(self):
        if self.sim:
            return
        copied = self.project.copy_items(self.current_items())
        if copied:
            self.push_undo()
            self.set_selection(self.project.paste_items(copied, GRID * 2, 0))
            self.redraw()

    def on_double(self, e):
        if self.sim:
            c = self.hit_comp(*self.s2w(e.x, e.y))
            if c and abrir_ventana(self, c, DISP):   # dispositivo real: abre su ventana de mandos
                return
            # Tk entrega la segunda pulsación de un doble clic solo a este manejador (no a on_down):
            # en simulación vale como una pulsación más (y, en protecciones, como el doble clic)
            self.on_down(e)
            return
        if self.mode != "select":
            return
        wx, wy = self.s2w(e.x, e.y)
        ref = self.hit_any(wx, wy)
        if ref:                                  # doble clic: ventana de propiedades
            self.commit_pending()
            self.sel = ref
            self.redraw()
            self.open_properties()

    def goto_comp(self, sheet_index, comp):
        """Va a un componente de otra hoja (enlaces del panel de propiedades)."""
        if self.props_win is not None:
            self.props_win.close()
        self.switch_sheet(sheet_index)
        self.sel = ("comp", comp["id"])
        W, H = self.cv.winfo_width(), self.cv.winfo_height()
        self.ox = W / 2 - comp["x"] * self.scale
        self.oy = H / 2 - comp["y"] * self.scale
        self.redraw()
