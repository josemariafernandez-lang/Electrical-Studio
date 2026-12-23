"""Base de las ventanas de mandos de los dispositivos reales (la que se abre con doble clic al simular).

Se ocupa de lo común: una sola ventana por dispositivo, su colocación, el refresco periódico mientras
dura la simulación y el cierre (con Escape, con la X, o solo al parar la simulación). Cada dispositivo
hereda de `VentanaDispositivo`, construye sus widgets, redefine `refrescar` y termina `__init__` con
`self.iniciar()`.
"""
import importlib
import tkinter as tk

PERIODO = 100                # ms entre refrescos


def posicion_guardada(app, comp_id, ancho, alto):
    """Dónde se cerró por última vez la ventana de ese dispositivo, o None si no se ha abierto nunca o quedaría fuera de la pantalla."""
    pos = app.__dict__.setdefault("dev_win_pos", {}).get(comp_id)
    if pos and -100 < pos[0] < ancho - 100 and 0 <= pos[1] < alto - 60:
        return pos
    return None


def guarda_posicion(app, comp_id, x, y):
    app.__dict__.setdefault("dev_win_pos", {})[comp_id] = (x, y)


class VentanaDispositivo(tk.Toplevel):
    """Ventana de mandos de un dispositivo real (un componente concreto)."""

    def __init__(self, app, comp, titulo):
        super().__init__(app)
        self.app, self.comp = app, comp
        self.title(titulo.strip())
        self.resizable(False, False)
        self.transient(app)
        self.bind("<Escape>", lambda e: self.close())
        self.protocol("WM_DELETE_WINDOW", self.close)
        x, y = posicion_guardada(app, comp["id"], self.winfo_screenwidth(), self.winfo_screenheight()) or (app.winfo_rootx() + 90, max(0, app.winfo_rooty() + 10))
        self.geometry(f"+{x}+{y}")
        self._job = None

    def iniciar(self):
        """Primer dibujo y refresco periódico (se llama al final del constructor del dispositivo)."""
        self.refrescar()
        self._tick()

    def refrescar(self):
        """Redibuja la ventana con el estado actual de la simulación (lo define cada dispositivo)."""

    def _tick(self):
        if not self.app.sim:                      # la simulación ha terminado
            self.close()
            return
        self.refrescar()
        self._job = self.after(PERIODO, self._tick)

    def close(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        self.app.dev_wins.pop(self.comp["id"], None)
        try:
            guarda_posicion(self.app, self.comp["id"], self.winfo_x(), self.winfo_y())     # al volver a abrirla sale donde se cerró
        except tk.TclError:
            pass
        self.destroy()


def abrir(app, comp, registro):
    """Abre (o trae al frente) la ventana de mandos del dispositivo `comp`. Devuelve False si su tipo
    no tiene ventana."""
    disp = registro.get(comp["type"])
    if disp is None or not disp.ventana:
        return False
    win = app.dev_wins.get(comp["id"])
    if win is not None:
        win.lift()
        return True
    modulo, clase = disp.ventana.split(":")
    app.dev_wins[comp["id"]] = getattr(importlib.import_module(modulo), clase)(app, comp)
    return True
