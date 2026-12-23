"""Prueba de humo de la aplicación completa con tkinter REAL (necesita pantalla: Windows o Linux con escritorio).

    python tests/humo_app_tk.py

Crea la ventana de verdad (sin portada) y recorre lo que las pruebas automáticas solo pueden simular: cargar el
ejemplo y mostrar cada una de sus hojas; colocar UN elemento de cada tipo del catálogo, seleccionarlo y construir su
panel de propiedades; crear hojas de cada tipo (portada, índice, lista, contactos, funciones) y mostrarlas; simular
con el ejemplo; exportar a PDF y a PNG; guardar, volver a abrir y comparar. Cualquier excepción dentro de un
callback de Tk cuenta como fallo. Las ventanas de aviso y los diálogos de archivo están sustituidos para que no
detengan la prueba. Muestra OK/FALLO por comprobación, los tiempos y termina con código 1 si falla algo.
No sustituye a mirar la ventana con los ojos: al terminar deja la ventana abierta 3 segundos con el ejemplo.
"""
import os
import sys
import tempfile
import time
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

FALLOS = []
AVISOS = []                                              # ventanas de aviso que la aplicación intentó abrir


def comprobar(nombre, condicion, detalle=""):
    print(("OK     " if condicion else "FALLO  ") + nombre + (f"   [{detalle}]" if detalle and not condicion else ""))
    if not condicion:
        FALLOS.append(nombre)


def paso(nombre, fn):
    """Ejecuta un paso y lo da por bueno si no lanza ninguna excepción."""
    t0 = time.perf_counter()
    try:
        r = fn()
    except Exception:
        print("FALLO  " + nombre)
        traceback.print_exc()
        FALLOS.append(nombre)
        return None
    print(f"OK     {nombre}   [{(time.perf_counter() - t0) * 1000:.0f} ms]")
    return r


def sustituir_ventanas(destino):
    """Los avisos se anotan y los diálogos de archivo devuelven rutas de la carpeta temporal."""
    for nombre in ("showinfo", "showwarning", "showerror"):
        setattr(messagebox, nombre, lambda t, m="", _n=nombre, **k: AVISOS.append((_n, str(m))))
    messagebox.askokcancel = messagebox.askyesno = lambda *a, **k: True
    messagebox.askyesnocancel = lambda *a, **k: False
    filedialog.asksaveasfilename = lambda **k: os.path.join(destino, "salida" + k.get("defaultextension", ""))
    filedialog.askopenfilename = lambda **k: os.path.join(destino, "salida.pjt")


def main():
    import app as A
    import catalogo
    import ejemplos
    from model import SHEET_KINDS

    errores_tk = []
    tmp = tempfile.mkdtemp(prefix="humo_app_")
    sustituir_ventanas(tmp)

    a = A.App()
    a.report_callback_exception = lambda *e: (errores_tk.append("".join(traceback.format_exception(*e))),
                                              print("".join(traceback.format_exception(*e))))
    a.deiconify()
    a.update()
    comprobar("la ventana principal se crea", a.winfo_exists() and a.cv.winfo_width() > 10,
              f"lienzo {a.cv.winfo_width()}x{a.cv.winfo_height()}")

    # ---- el ejemplo, hoja a hoja
    paso("cargar el ejemplo", lambda: (a.cmd_example("residuos"), a.update()))
    n_hojas = len(a.doc.sheets)
    comprobar("el ejemplo tiene varias hojas", n_hojas > 1, str(n_hojas))
    for i in range(n_hojas):
        paso(f"mostrar la hoja {i + 1} ({a.doc.sheets[i].kind})", lambda i=i: (a.switch_sheet(i), a.redraw(), a.update()))
        elementos = [("comp", c["id"]) for c in a.project.comps][:40]
        paso(f"  seleccionar sus {len(elementos)} primeros elementos y construir su panel",
             lambda e=elementos: [(setattr(a, "sel", r), a.refresh_panel(force=True), a.update_idletasks()) for r in e])
        paso("  selección múltiple", lambda e=elementos: (a.set_selection(e[:5]), a.refresh_panel(force=True)))
        a.sel = None

    # ---- un elemento de cada tipo
    paso("documento nuevo", lambda: (a.cmd_new(), a.update()))
    a.switch_sheet(0)
    tipos = list(catalogo.TYPES)
    colocados = []

    def coloca():
        for i, t in enumerate(tipos):
            c = a.project.add_comp(t, 120 + (i % 12) * 100, 120 + (i // 12) * 120)
            colocados.append((t, c["id"]))
        a.redraw()
        a.update()
    paso(f"colocar los {len(tipos)} tipos de elemento", coloca)

    def panel_de_cada_tipo():
        for t, cid in colocados:
            try:
                a.sel = ("comp", cid)
                a.refresh_panel(force=True)
                a.update_idletasks()
            except Exception:
                print(f"       -> falla el panel de {t}")
                raise
    paso("panel de propiedades de cada tipo", panel_de_cada_tipo)
    paso("redibujar con todos seleccionados", lambda: (a.set_selection([("comp", c) for _, c in colocados]),
                                                       a.redraw(), a.update()))
    a.sel = None

    # ---- hojas de cada tipo
    for k in SHEET_KINDS:
        def hoja(k=k):
            h = a.doc.add_sheet(f"Prueba {k}")
            h.kind = k
            a.sheets_panel.refresh()
            a.switch_sheet(len(a.doc.sheets) - 1)
            a.redraw()
            a.refresh_panel(force=True)
            a.update()
        paso(f"hoja de tipo «{k}»", hoja)

    # ---- simulación con el ejemplo
    paso("cargar el ejemplo para simular", lambda: (a.cmd_example("residuos"), a.update()))

    def simula():
        a.sim_start()
        comprobar("la simulación arranca", a.sim is not None, "; ".join(m for _, m in AVISOS[-2:]))
        if a.sim is None:
            return
        for _ in range(20):
            a.sim_tick()
            a.update()
        a.sim_connect_all()
        for _ in range(20):
            a.sim_tick()
            a.update()
        a.sim_stop()
        comprobar("la simulación se detiene", a.sim is None)
    paso("simular 2 s", simula)

    # ---- exportar y guardar
    def exporta():
        a.cmd_export_pdf()
        a.cmd_export_png()
        pdf, png = os.path.join(tmp, "salida.pdf"), os.path.join(tmp, "salida.png")
        comprobar("PDF generado", os.path.exists(pdf) and open(pdf, "rb").read(5) == b"%PDF-", pdf)
        comprobar("PNG generado", os.path.exists(png) and open(png, "rb").read(4) == b"\x89PNG", png)
    paso("exportar a PDF y a PNG", exporta)

    def guarda_y_abre():
        antes = a.doc.dumps()
        a.cmd_save_as()
        comprobar("proyecto guardado", os.path.exists(os.path.join(tmp, "salida.pjt")) or
                  os.path.exists(os.path.join(tmp, "salida")), os.listdir(tmp))
        if not os.path.exists(os.path.join(tmp, "salida.pjt")):
            os.replace(os.path.join(tmp, "salida"), os.path.join(tmp, "salida.pjt"))
        a.dirty = False
        a.cmd_open()
        a.update()
        from model import Document
        previo = Document()
        previo.loads(antes)                                  # lo guardado pasa por la misma carga que lo abierto
        comprobar("al abrirlo queda igual que al guardarlo", a.doc.dumps() == previo.dumps())
        comprobar("sin avisos al abrir un proyecto propio", not a.doc.avisos, str(a.doc.avisos))
    paso("guardar y volver a abrir", guarda_y_abre)

    # ---- resultado
    comprobar("ninguna excepción dentro de callbacks de Tk", not errores_tk, f"{len(errores_tk)} excepciones")
    if AVISOS:
        print("\nAvisos que la aplicación intentó mostrar (revisa que sean los esperados):")
        for t, m in AVISOS:
            print(f"  [{t}] {m[:120]!r}")
    a.dirty = False
    a.update()
    time.sleep(3)
    a.destroy()
    print("\n" + ("TODO BIEN" if not FALLOS else f"{len(FALLOS)} FALLO(S): " + ", ".join(FALLOS)))
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
