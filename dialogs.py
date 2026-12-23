"""Ventanas emergentes propias."""
import tkinter as tk

from model import (APP_NAME, APP_VERSION, APP_AUTHOR, APP_EMAIL, APP_YEAR, APP_LICENSE,
                   APP_LICENSE_URL)

MESSAGE = ("Se han efectuado cambios en el proyecto. ¿Está seguro de que quiere cerrarlo "
           "sin guardar los cambios?")


def ask_discard(parent):
    """Aviso de cambios sin guardar. True si el usuario elige «No guardar»."""
    result = {"discard": False}
    win = tk.Toplevel(parent)
    win.title(APP_NAME)
    win.resizable(False, False)
    win.transient(parent)

    body = tk.Frame(win, padx=18, pady=16)
    body.pack()
    icon = tk.Canvas(body, width=48, height=48, highlightthickness=0)
    icon.grid(row=0, column=0, sticky="n", padx=(0, 14))
    icon.create_polygon(24, 4, 46, 42, 2, 42, fill="#fbc02d", outline="#f57f17",
                        width=2, joinstyle="round")
    # el signo de exclamación se dibuja con formas para que quede centrado
    icon.create_line(24, 17, 24, 30, fill="#3e2723", width=4, capstyle="round")
    icon.create_oval(21.5, 34, 26.5, 39, fill="#3e2723", outline="#3e2723")
    tk.Label(body, text=MESSAGE, font=("Segoe UI", 10, "bold"), wraplength=330,
             justify=tk.LEFT, anchor="w").grid(row=0, column=1, sticky="w")

    bar = tk.Frame(win, padx=18)
    bar.pack(fill=tk.X, pady=(0, 14))

    def choose(discard):
        result["discard"] = discard
        win.destroy()

    cancel = tk.Button(bar, text="Cancelar", width=12, command=lambda: choose(False))
    cancel.pack(side=tk.RIGHT, padx=(8, 0))
    tk.Button(bar, text="No guardar", width=12,
              command=lambda: choose(True)).pack(side=tk.RIGHT)
    win.bind("<Escape>", lambda e: choose(False))
    win.protocol("WM_DELETE_WINDOW", lambda: choose(False))

    # centrada sobre la ventana principal
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - h) // 3
    win.geometry(f"+{max(0, x)}+{max(0, y)}")
    win.grab_set()
    cancel.focus_set()
    win.wait_window()
    return result["discard"]


def ask_sheets(parent, names):
    """Elige las hojas que se exportan (todas marcadas por defecto).
    Devuelve la lista de índices, o None si se cancela."""
    result = {"sel": None}
    win = tk.Toplevel(parent)
    win.title(APP_NAME)
    win.resizable(False, False)
    win.transient(parent)
    body = tk.Frame(win, padx=18, pady=14)
    body.pack(fill=tk.BOTH)
    tk.Label(body, text="¿Qué hojas quieres incluir en el PDF?", font=("Segoe UI", 10, "bold"),
             anchor="w").pack(fill=tk.X, pady=(0, 8))
    vars_ = [tk.BooleanVar(master=win, value=True) for _ in names]
    box = tk.Frame(body)
    box.pack(fill=tk.X)
    count = tk.Label(body, text="", anchor="w", fg="#555555")
    ok = None

    def refresh(*_):
        n = sum(v.get() for v in vars_)
        count.config(text=f"{n} de {len(names)} hojas")
        if ok is not None:
            ok.config(state=tk.NORMAL if n else tk.DISABLED)

    for i, (nm, v) in enumerate(zip(names, vars_)):
        tk.Checkbutton(box, text=f"{i + 1}. {nm}", variable=v, anchor="w", command=refresh).pack(fill=tk.X)
    count.pack(fill=tk.X, pady=(8, 0))
    row = tk.Frame(body)
    row.pack(fill=tk.X, pady=(6, 0))

    def set_all(val):
        for v in vars_:
            v.set(val)
        refresh()

    tk.Button(row, text="Todas", command=lambda: set_all(True)).pack(side=tk.LEFT)
    tk.Button(row, text="Ninguna", command=lambda: set_all(False)).pack(side=tk.LEFT, padx=(6, 0))
    bar = tk.Frame(win, padx=18)
    bar.pack(fill=tk.X, pady=(0, 14))

    def accept(_e=None):
        sel = [i for i, v in enumerate(vars_) if v.get()]
        if sel:
            result["sel"] = sel
            win.destroy()

    def cancel(_e=None):
        win.destroy()

    tk.Button(bar, text="Cancelar", width=12, command=cancel).pack(side=tk.RIGHT, padx=(8, 0))
    ok = tk.Button(bar, text="Exportar", width=12, command=accept)
    ok.pack(side=tk.RIGHT)
    refresh()
    win.bind("<Return>", accept)
    win.bind("<Escape>", cancel)
    win.protocol("WM_DELETE_WINDOW", cancel)
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - h) // 3
    win.geometry(f"+{max(0, x)}+{max(0, y)}")
    win.grab_set()
    ok.focus_set()
    win.wait_window()
    return result["sel"]


def ask_sheet_kind(parent, kinds):
    """Pregunta qué tipo de hoja crear. `kinds`: [(clave, texto)]. Devuelve la clave o None."""
    result = {"kind": None}
    win = tk.Toplevel(parent)
    win.title("Nueva hoja")
    win.resizable(False, False)
    win.transient(parent)
    body = tk.Frame(win, padx=18, pady=14)
    body.pack(fill=tk.BOTH)
    tk.Label(body, text="¿Qué tipo de hoja quieres añadir?", font=("Segoe UI", 10, "bold"),
             anchor="w").pack(fill=tk.X, pady=(0, 8))
    var = tk.StringVar(master=win, value=kinds[0][0])
    for key, text in kinds:
        tk.Radiobutton(body, text=text, value=key, variable=var, anchor="w").pack(fill=tk.X)
    bar = tk.Frame(win, padx=18)
    bar.pack(fill=tk.X, pady=(6, 14))

    def accept(_e=None):
        result["kind"] = var.get()
        win.destroy()

    def cancel(_e=None):
        win.destroy()

    tk.Button(bar, text="Cancelar", width=12, command=cancel).pack(side=tk.RIGHT, padx=(8, 0))
    ok = tk.Button(bar, text="Aceptar", width=12, command=accept)
    ok.pack(side=tk.RIGHT)
    win.bind("<Return>", accept)
    win.bind("<Escape>", cancel)
    win.protocol("WM_DELETE_WINDOW", cancel)
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - h) // 3
    win.geometry(f"+{max(0, x)}+{max(0, y)}")
    win.grab_set()
    ok.focus_set()
    win.wait_window()
    return result["kind"]

def ask_choice(parent, title, text, options, nombres=None):
    """Pregunta cuál de `options` (lista de textos) se elige, en un listado (`text` opcional: pregunta sobre el listado). `nombres` (opcional): {opción: nombre} que se
    muestra a continuación de cada una. Devuelve la opción elegida o None."""
    nombres = nombres or {}
    result = {"value": None}
    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    body = tk.Frame(win, padx=18, pady=14)
    body.pack(fill=tk.BOTH)
    if text:
        tk.Label(body, text=text, font=("Segoe UI", 10, "bold"), anchor="w").pack(fill=tk.X, pady=(0, 8))
    marco = tk.Frame(body)
    marco.pack(fill=tk.BOTH)
    barra = tk.Scrollbar(marco, orient=tk.VERTICAL)
    lista = tk.Listbox(marco, height=min(len(options), 8), width=28, exportselection=False, activestyle="none",
                       yscrollcommand=barra.set)
    barra.config(command=lista.yview)
    for opt in options:
        lista.insert(tk.END, f"{opt}   {nombres[opt]}" if nombres.get(opt) else opt)
    lista.selection_set(0)
    lista.activate(0)
    lista.pack(side=tk.LEFT, fill=tk.BOTH)
    if len(options) > 8:
        barra.pack(side=tk.LEFT, fill=tk.Y)
    bar = tk.Frame(win, padx=18)
    bar.pack(fill=tk.X, pady=(6, 14))

    def accept(_e=None):
        sel = lista.curselection()
        result["value"] = options[sel[0]] if sel else None
        win.destroy()

    def cancel(_e=None):
        win.destroy()

    tk.Button(bar, text="Cancelar", width=12, command=cancel).pack(side=tk.RIGHT, padx=(8, 0))
    ok = tk.Button(bar, text="Aceptar", width=12, command=accept)
    ok.pack(side=tk.RIGHT)
    lista.bind("<Double-Button-1>", accept)
    win.bind("<Return>", accept)
    win.bind("<Escape>", cancel)
    win.protocol("WM_DELETE_WINDOW", cancel)
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - h) // 3
    win.geometry(f"+{max(0, x)}+{max(0, y)}")
    win.grab_set()
    lista.focus_set()
    win.wait_window()
    return result["value"]


CREDIT_URL = "https://canalplc.blogspot.com/"


def show_about(parent):
    """«Acerca de»: versión, autor y licencia."""
    win = tk.Toplevel(parent)
    win.title(f"Acerca de {APP_NAME}")
    win.resizable(False, False)
    win.transient(parent)
    body = tk.Frame(win, padx=24, pady=18)
    body.pack()
    tk.Label(body, text=APP_NAME, font=("Segoe UI", 16, "bold")).pack(anchor="w")
    tk.Label(body, text=f"Versión {APP_VERSION}", font=("Segoe UI", 10)).pack(anchor="w")
    tk.Label(body, text="Editor y simulador de esquemas eléctricos.", font=("Segoe UI", 10),
             pady=6).pack(anchor="w")
    tk.Label(body, text=f"© {APP_YEAR} {APP_AUTHOR}", font=("Segoe UI", 10, "bold"),
             pady=2).pack(anchor="w")
    tk.Label(body, text=APP_EMAIL, font=("Segoe UI", 10)).pack(anchor="w")
    tk.Label(body, text=("Inspirado en CADe SIMU ®, desarrollado por Juan Luis Villanueva "
                         "Montoro (2000-2020)."), font=("Segoe UI", 10), wraplength=430,
             justify=tk.LEFT).pack(anchor="w", pady=(6, 0))
    credit = tk.Label(body, text=CREDIT_URL, font=("Segoe UI", 10, "underline"),
                      fg="#1565c0", cursor="hand2")
    credit.pack(anchor="w")
    credit.bind("<Button-1>", lambda e: __import__("webbrowser").open(CREDIT_URL))
    tk.Frame(body, height=1, bg="#9e9e9e").pack(fill=tk.X, pady=10)
    tk.Label(body, text="Licencia", font=("Segoe UI", 10, "bold")).pack(anchor="w")
    tk.Label(body, text=(f"{APP_LICENSE}\n\n"
                         "Se puede usar, copiar, modificar y compartir libremente para fines no "
                         "comerciales (uso personal, estudio, investigación, enseñanza y "
                         "organizaciones sin ánimo de lucro, centros educativos o "
                         "administraciones públicas). Cualquier uso comercial necesita un "
                         "permiso aparte del autor.\n\n"
                         "El programa se ofrece «tal cual», sin garantía de ningún tipo; el "
                         "autor no es responsable de los daños que pueda causar su uso.\n\n"
                         "Texto completo de la licencia:"),
             font=("Segoe UI", 10), wraplength=430, justify=tk.LEFT).pack(anchor="w", pady=(2, 0))
    link = tk.Label(body, text=APP_LICENSE_URL, font=("Segoe UI", 10, "underline"),
                    fg="#1565c0", cursor="hand2")
    link.pack(anchor="w")

    def open_url(_e=None):
        import webbrowser
        webbrowser.open(APP_LICENSE_URL)

    link.bind("<Button-1>", open_url)
    bar = tk.Frame(win, padx=24)
    bar.pack(fill=tk.X, pady=(0, 14))
    ok = tk.Button(bar, text="Cerrar", width=12, command=win.destroy)
    ok.pack(side=tk.RIGHT)
    win.bind("<Escape>", lambda e: win.destroy())
    win.bind("<Return>", lambda e: win.destroy())
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - h) // 3
    win.geometry(f"+{max(0, x)}+{max(0, y)}")
    win.grab_set()
    ok.focus_set()
