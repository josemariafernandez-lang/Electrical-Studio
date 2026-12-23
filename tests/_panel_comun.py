"""Ayudante de las pruebas de los paneles de Propiedades: un tkinter de pega con variables que funcionan."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from model import Document


def _panel_de_pega():
    """Panel de propiedades con un tkinter de pega cuyas variables funcionan (get/set) y queda registro de las creadas, en orden.
    Devuelve (panel, app, variables, restaura)."""
    import sys
    from unittest.mock import MagicMock
    previos = {k: sys.modules.get(k) for k in ("tkinter", "tkinter.ttk", "tkinter.messagebox", "panel_props", "panel_props_elemento", "panel_props_hoja", "panel_props_neumatica", "panel_props_grafcet")}
    for k in ("panel_props", "panel_props_elemento", "panel_props_hoja", "panel_props_neumatica", "panel_props_grafcet"):
        sys.modules.pop(k, None)
    variables = []

    class Var:
        def __init__(self, master=None, value=None, **kw):
            self.v = value
            variables.append(self)

        def get(self):
            return self.v

        def set(self, v):
            self.v = v

        def trace_add(self, *a):
            pass
    tk = MagicMock()
    tk.StringVar = tk.IntVar = tk.BooleanVar = Var
    sys.modules["tkinter"] = tk
    import panel_props

    class Panel(panel_props.PropsMixin):
        def __init__(self, app):
            self.app, self.title, self.body, self._keep = app, MagicMock(), MagicMock(), []
            self.dialog = None

        def _text_area(self, parent, value, height=9):
            return MagicMock(), MagicMock()

        def __getattr__(self, nombre):
            return MagicMock()
    d = Document()
    app = MagicMock()
    app.doc, app.project, app.sim = d, d.sheets[0], None

    def restaura():
        for k, v in previos.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return Panel(app), app, variables, restaura
