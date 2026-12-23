"""tkinter falso para probar las ventanas de los dispositivos sin pantalla (el sandbox no tiene tkinter)."""
import sys
import types
from contextlib import contextmanager

_MODULOS_VENTANA = ("devices.e5cn_win", "devices.ch702_win", "devices.h7cc_win", "dispositivos_win", "tema")


@contextmanager
def tk_falso(messagebox=False):
    """Instala un `tkinter` de pega en sys.modules (con `tkinter.messagebox` si se pide) y lo retira al salir,
    junto con los módulos de ventana importados mientras tanto. Devuelve el módulo falso (o el messagebox falso
    si `messagebox` es True, para poder sustituir showinfo/askokcancel)."""
    tk = types.ModuleType("tkinter")
    for n in ("Toplevel", "Canvas", "Label", "PhotoImage", "Tk", "Frame", "Misc"):
        setattr(tk, n, object)
    tk.X, tk.EventType, tk.TclError = "x", None, Exception
    previo = sys.modules.get("tkinter")
    sys.modules["tkinter"] = tk
    if messagebox:
        tk.messagebox = types.ModuleType("tkinter.messagebox")
        sys.modules["tkinter.messagebox"] = tk.messagebox
    try:
        yield tk
    finally:
        if previo is None:
            del sys.modules["tkinter"]
        else:
            sys.modules["tkinter"] = previo
        sys.modules.pop("tkinter.messagebox", None)
        for m in _MODULOS_VENTANA:
            sys.modules.pop(m, None)
