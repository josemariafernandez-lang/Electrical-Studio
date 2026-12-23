"""Ventana de propiedades: se abre con doble clic en un componente, cable o anotación."""
import tkinter as tk
from panels import SidePanel


class PropsDialog(tk.Toplevel):
    """Muestra el mismo formulario que antes iba en el panel derecho, pero en su propia
    ventana. Los cambios se aplican con Intro o al salir del campo, y al cerrar."""

    def __init__(self, app, sheet=False):
        super().__init__(app)
        self.app = app
        self.title("Propiedades")
        self.transient(app)
        x, y = app.winfo_rootx() + 80, max(0, app.winfo_rooty() + 10)     # arriba: que se vean los botones
        self._h_max = max(360, min(660, (self.winfo_screenheight() or 900) - y - 90))        # alto máximo: que quepa en la pantalla
        self._h_min = self._h_max // 4                       # y el mínimo, la cuarta parte: el resto lo manda el contenido
        self.minsize(340, self._h_min)
        self.geometry(f"400x{self._h_max}+{x}+{y}")
        bts = self._bts = tk.Frame(self)
        bts.pack(side=tk.BOTTOM, pady=6)
        tk.Button(bts, text="Aceptar", command=self.close, width=12).pack(side=tk.LEFT, padx=4)
        tk.Button(bts, text="Cancelar", command=lambda: self.close(discard=True),
                  width=12).pack(side=tk.LEFT, padx=4)
        self.panel = SidePanel(self, app, dialog=True)
        self.panel.force_sheet = sheet         # True: propiedades de la hoja, no de la selección
        self.panel.pack(fill=tk.BOTH, expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)
        # estado al abrir, para poder descartar los cambios con Esc
        self._snap = (app.doc.dumps(), app.cur)
        self._undo_len = len(app.undo_stack)
        self._redo = list(app.redo_stack)
        self._dirty = app.dirty
        self.bind("<Return>", self._on_enter)
        self.bind("<KP_Enter>", self._on_enter)
        self.bind("<Escape>", lambda e: self.close(discard=True))
        self.panel.rebuild()
        self._ajusta()
        self.panel.focus_first()
        try:                                   # modal: hay que cerrarla para seguir editando
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass
        self.lift()                            # que la ventana quede activa y reciba el teclado
        self.focus_force()
        self.panel.focus_first()               # y el primer campo, listo para escribir

    def refresh(self):
        """Reconstruye el formulario (tras un cambio que altera lo que se muestra)."""
        self.panel.rebuild()
        self._ajusta()

    def _ajusta(self):
        """Ajusta el alto de la ventana a lo que lleva el formulario (entre el mínimo y lo que cabe en la pantalla)."""
        try:
            self.update_idletasks()
            p = self.panel
            necesario = p.body.winfo_reqheight() + p.bar.winfo_reqheight() + self._bts.winfo_reqheight() + 30
            h = max(self._h_min, min(self._h_max, necesario))
            self.geometry(f"{max(self.winfo_width(), 400) if self.winfo_width() > 1 else 400}x{h}")
        except tk.TclError:
            pass

    def _on_enter(self, event=None):
        """Intro guarda los cambios y cierra (salvo en un cuadro de texto de varias líneas)."""
        if isinstance(self.focus_get(), tk.Text):
            return None
        self.close()
        return "break"

    def close(self, discard=False):
        app = self.app
        if discard:
            app.pending_commit = None          # lo que se esté escribiendo se descarta
            if app.doc.dumps() != self._snap[0]:
                app._restore(self._snap, keep_sel=True)
                del app.undo_stack[self._undo_len:]
                app.redo_stack[:] = self._redo
            app.dirty = self._dirty
        else:
            app.commit_pending()
        app.pending_commit = None
        app.props_win = None
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()
        app.refresh_panel(force=True)
        app.redraw()
