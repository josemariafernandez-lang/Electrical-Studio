"""Modo oscuro: el lienzo traduce cada color del esquema a su versión para fondo negro."""
import colorsys
import tkinter as tk

_NAMED = {"white": "#ffffff", "black": "#000000"}
_CACHE = {}


def dark_color(c):
    """Versión oscura de un color. Vacío, 'transparent' y nombres desconocidos no cambian.

    Los grises se invierten (la hoja blanca pasa a casi negro y el trazo negro a casi
    blanco); los colores vivos se aclaran para que se vean sobre negro, y los pasteles
    de relleno (bobina activa, disparo...) se oscurecen para que no deslumbren."""
    if not c or not isinstance(c, str):
        return c
    r = _CACHE.get(c)
    if r is not None:
        return r
    h = _NAMED.get(c.lower(), c)
    try:
        if not h.startswith("#"):
            raise ValueError
        h = h[1:]
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        if len(h) != 6:
            raise ValueError
        rr, gg, bb = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        _CACHE[c] = c
        return c
    hh, ll, ss = colorsys.rgb_to_hls(rr, gg, bb)
    if ss < 0.2:
        ll = 0.05 + 0.85 * (1.0 - ll)
        ss = 0.0 if ss < 0.05 else ss
    elif ll < 0.7:
        ll = 0.45 + 0.3 * ll
    else:
        ll = 1.05 - ll
    out = "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb(hh, ll, ss))
    _CACHE[c] = out
    return out


try:
    _TCL = tk.TclError if issubclass(tk.TclError, BaseException) else Exception
except TypeError:                      # (Tk simulado en las pruebas)
    _TCL = Exception
class Raw(str):
    """Color que no se traduce en modo oscuro (se usa tal cual)."""


def wire(c):
    """Color de un cable: en modo oscuro conserva su color y solo el negro (o casi) pasa a
    blanco, porque sobre fondo negro no se vería."""
    if not DARK or not c or not isinstance(c, str):
        return c
    h = _NAMED.get(c.lower(), c)
    try:
        h = h.lstrip("#")
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return Raw(c)
    _, ll, ss = colorsys.rgb_to_hls(r, g, b)
    return Raw("#e6e6e6") if ll < 0.25 and ss < 0.2 else Raw(c)


DARK = False                       # ¿modo oscuro activo?
_APPLYING = False                  # mientras se aplica el tema no se vuelve a traducir

_ALIAS = {"bg": "background", "fg": "foreground"}
# opciones de color de un widget (se recuerda el color original para poder volver al claro)
_WIDGET_OPTS = ("background", "foreground", "highlightbackground", "highlightcolor",
                "activebackground", "activeforeground", "disabledforeground",
                "insertbackground", "selectbackground", "selectforeground", "selectcolor",
                "troughcolor", "readonlybackground")
# opciones de color de un elemento dibujado en un lienzo
_ITEM_OPTS = ("fill", "outline", "activefill", "activeoutline", "disabledfill",
              "disabledoutline")


class ThemedCanvas(tk.Canvas):
    """Lienzo del esquema: los colores de lo que se dibuja se traducen solos (ver install)."""

    @property
    def dark(self):
        return DARK

    def col(self, c):
        return dark_color(c) if DARK else c


def _hex(widget, color):
    """Color de Tk (nombre o #rrggbb) como #rrggbb, o None si no se entiende."""
    try:
        r, g, b = widget.winfo_rgb(color)
    except _TCL:
        return None
    return "#%02x%02x%02x" % (r >> 8, g >> 8, b >> 8)


def _theme_widget(w, dark):
    """Pone las opciones de color de un widget en claro u oscuro."""
    global _APPLYING
    if isinstance(w, tk.Menu):
        return
    try:
        keys = set(w.keys())
    except (_TCL, AttributeError, TypeError):
        return
    orig = w.__dict__.setdefault("_tema_orig", {})
    prev, _APPLYING = _APPLYING, True
    try:
        for opt in _WIDGET_OPTS:
            if opt not in keys:
                continue
            base = orig.get(opt)
            if base is None:
                try:
                    base = _hex(w, str(w.cget(opt)))
                except _TCL:
                    base = None
                if base is None:
                    continue
                orig[opt] = base
            try:
                w.configure(**{opt: dark_color(base) if dark else base})
            except _TCL:
                pass
    finally:
        _APPLYING = prev


def _walk(w):
    yield w
    for ch in w.winfo_children():
        yield from _walk(ch)


def apply(root, dark):
    """Cambia todos los widgets ya creados (y los que se creen después) a claro u oscuro."""
    global DARK
    DARK = bool(dark)
    repaint = []
    for w in _walk(root):
        _theme_widget(w, DARK)
        if hasattr(w, "_paint"):               # iconos y pestañas se dibujan con sus colores
            repaint.append(w)
    for w in repaint:
        w._paint()
    _theme_ttk(root, DARK)


_LIGHT_THEME = None


def _theme_ttk(root, dark):
    """Desplegable de fuentes y barras de desplazamiento (ttk). El tema nativo de Windows
    ignora los colores, así que en modo oscuro se usa el tema «clam», que sí los respeta, y
    al volver al claro se recupera el que había."""
    global _LIGHT_THEME
    try:
        from tkinter import ttk
        st = ttk.Style(root)
        if _LIGHT_THEME is None:
            _LIGHT_THEME = st.theme_use()
        if not dark:
            st.theme_use(_LIGHT_THEME)
            fields = ("white", "black", "#0078d7", "white")
        else:
            st.theme_use("clam")
            st.configure("TCombobox", fieldbackground="#1e1e1e", background="#3a3a3a",
                         foreground="#e6e6e6", arrowcolor="#e6e6e6", bordercolor="#555555",
                         lightcolor="#3a3a3a", darkcolor="#3a3a3a", selectbackground="#3c8dea",
                         selectforeground="#ffffff")
            st.map("TCombobox", fieldbackground=[("readonly", "#1e1e1e")],
                   foreground=[("readonly", "#e6e6e6")],
                   background=[("active", "#4a4a4a"), ("readonly", "#3a3a3a")])
            for name in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
                st.configure(name, background="#4a4a4a", troughcolor="#1a1a1a",
                             bordercolor="#1a1a1a", lightcolor="#4a4a4a", darkcolor="#4a4a4a",
                             arrowcolor="#e6e6e6")
                st.map(name, background=[("active", "#6a6a6a")])
            fields = ("#1e1e1e", "#e6e6e6", "#3c8dea", "#ffffff")
        # lista que se despliega (es un Listbox de Tk)
        root.option_add("*TCombobox*Listbox.background", fields[0])
        root.option_add("*TCombobox*Listbox.foreground", fields[1])
        root.option_add("*TCombobox*Listbox.selectBackground", fields[2])
        root.option_add("*TCombobox*Listbox.selectForeground", fields[3])
    except Exception:
        pass


def install():
    """Intercepta la configuración de colores de Tk: en modo oscuro todo color que se
    asigne a un widget o a un elemento del lienzo se traduce, y los widgets nuevos nacen
    ya oscuros. Se llama una sola vez al arrancar."""
    if getattr(tk.Misc, "_tema_installed", False) or not hasattr(tk.Misc, "_options"):
        return
    base_options = tk.Misc._options
    base_init = tk.BaseWidget.__init__

    def _options(self, cnf, kw=None):
        if not _APPLYING and not isinstance(self, tk.Menu):
            merged = dict(tk._cnfmerge((cnf, kw)) if kw else tk._cnfmerge(cnf))
            for k, v in list(merged.items()):
                if not isinstance(v, str) or isinstance(v, Raw):
                    continue
                key = _ALIAS.get(k, k)
                if key in _WIDGET_OPTS:
                    self.__dict__.setdefault("_tema_orig", {})[key] = v
                    if DARK:
                        merged[k] = dark_color(v)
                elif key in _ITEM_OPTS and DARK:
                    merged[k] = dark_color(v)
            cnf, kw = merged, None
        return base_options(self, cnf, kw)

    def __init__(self, *a, **k):
        base_init(self, *a, **k)
        if DARK:
            _theme_widget(self, True)

    tk.Misc._options = _options
    tk.BaseWidget.__init__ = __init__
    tk.Misc._tema_installed = True
