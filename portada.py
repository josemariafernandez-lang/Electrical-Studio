"""Pantalla de presentación (portada) que se muestra al arrancar.

La imagen de fondo va incrustada (PNG en base64, sin texto) para que funcione
también en el .exe de un solo archivo. El nombre, la versión, el año, el autor y la
licencia se dibujan encima con los datos de model.py, así se actualizan solos.
"""
import model
from portada_imagen import LOGO_B64, PNG_B64

ANCHO_IMG, ALTO_IMG = 700, 404
DURACION_MS = 4200
LOGO_X, LOGO_Y = 0.030, 0.964              # esquina inferior izquierda del logo, relativa al ancho y al alto de la portada


def textos():
    """Líneas de texto de la portada: (texto, tamaño relativo al ancho, y relativa al alto)."""
    return [
        (model.APP_NAME, 120 / 1309, 545 / 756),
        ("Versión " + model.APP_VERSION, 36 / 1309, 630 / 756),
        ("\u00a9 %s %s" % (model.APP_YEAR, model.APP_AUTHOR), 36 / 1309, 680 / 756),
        (model.APP_LICENSE, 36 / 1309, 727 / 756),
    ]


def mostrar(root, duracion=DURACION_MS):
    """Muestra la portada centrada y sin bordes; se cierra sola y luego muestra root.

    Cualquier fallo se ignora: la portada nunca debe impedir arrancar el programa.
    """
    try:
        import tkinter as tk
        win = tk.Toplevel(root)
        win.overrideredirect(True)
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        w = min(ANCHO_IMG, int(sw * 0.8))
        h = round(w * ALTO_IMG / ANCHO_IMG)
        win.geometry("%dx%d+%d+%d" % (w, h, (sw - w) // 2, (sh - h) // 2))
        img = tk.PhotoImage(data="".join(PNG_B64))
        logo = tk.PhotoImage(data="".join(LOGO_B64))
        if w != ANCHO_IMG:  # pantalla pequeña: reducir por submuestreo entero
            f = max(1, round(ANCHO_IMG / w))
            img = img.subsample(f, f)
            logo = logo.subsample(f, f)
            w, h = img.width(), img.height()
            win.geometry("%dx%d+%d+%d" % (w, h, (sw - w) // 2, (sh - h) // 2))
        cv = tk.Canvas(win, width=w, height=h, highlightthickness=0, bd=0)
        cv.pack()
        cv.create_image(0, 0, image=img, anchor="nw")
        cv.image = img
        cv.create_image(round(LOGO_X * w), round(LOGO_Y * h), image=logo, anchor="sw")
        cv.logo = logo
        for txt, rel, y in textos():
            size = max(8, round(rel * w))
            cv.create_text(w - round(w * 0.0145), round(y * h), text=txt, anchor="e",
                           fill="#ffffff", font=("Segoe UI", -size, "bold"))
        win.attributes("-topmost", True)
        win.update()

        def cerrar():
            try:
                win.destroy()
            finally:
                root.deiconify()
        root.after(duracion, cerrar)
        return win
    except Exception:
        try:
            root.deiconify()
        except Exception:
            pass
        return None
