"""Prueba de humo del E5CN con tkinter REAL (necesita pantalla: se ejecuta en Windows/Linux con escritorio).

    python tests/humo_e5cn_tk.py

Abre la ventana del E5CN en un circuito mínimo y comprueba, pulsando de verdad los widgets: el cuadro de PV (flechas y
texto escrito), las cuatro teclas (SV con ▲▼, nivel, modo corto y mantenido), el botón R (con la ventana de confirmación
sustituida), el botón «?» y el S.Err al elegir un tipo de entrada que no corresponde al sensor. Muestra OK/FALLO por
comprobación y termina con código 1 si falla alguna. No sustituye a mirar la ventana con los ojos.
"""
import os
import sys
import time
import traceback
import tkinter as tk
from tkinter import messagebox

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
sys.path.insert(0, AQUI)

from test_e5cn import _circuito                          # circuito mínimo: fase -> -S0 -> E5CN con un termopar K
from devices import e5cn
import devices.e5cn_win as W

FALLOS = []


def comprobar(nombre, condicion, detalle=""):
    print(("OK     " if condicion else "FALLO  ") + nombre + (f"   [{detalle}]" if detalle and not condicion else ""))
    if not condicion:
        FALLOS.append(nombre)


class App(tk.Tk):
    """Lo mínimo de la aplicación que necesita la ventana del dispositivo."""

    def __init__(self, sim):
        super().__init__()
        self.sim, self.dev_wins, self.dirty = sim, {}, False
        self.geometry("200x100+50+50")

    def redraw(self):
        pass


def esperar(app, seg):
    """Deja correr la ventana (y la simulación) `seg` segundos."""
    fin = time.time() + seg
    while time.time() < fin:
        app.sim.step(0.05)
        app.update()
        time.sleep(0.02)


def clic(app, w, nombre, mantener=0.05):
    kx, ky = W.KEYS[nombre]
    x, y = (kx + W.KEY_W / 2) * W.K, (ky + W.KEY_H / 2) * W.K
    w.cv.event_generate("<ButtonPress-1>", x=x, y=y)
    esperar(app, mantener)
    w.cv.event_generate("<ButtonRelease-1>", x=x, y=y)
    esperar(app, 0.15)


def clic_en(app, w, x, y):
    w.cv.event_generate("<ButtonPress-1>", x=x * W.K, y=y * W.K)
    app.update()
    w.cv.event_generate("<ButtonRelease-1>", x=x * W.K, y=y * W.K)
    esperar(app, 0.15)


def main():
    sim, s0, d, no = _circuito(30)
    sim.toggle(s0["id"])
    sim.step(0.1)
    app = App(sim)
    w = W.E5CNWindow(app, d)
    app.dev_wins[d["id"]] = w
    esperar(app, 0.5)

    comprobar("la ventana se abre y muestra el nivel de operación", "Nivel de operación" in w.info.cget("text"), w.info.cget("text"))
    comprobar("PV y SV en una línea y OUT1/SUB1/SUB2 en la siguiente",
              "PV" in w.info.cget("text") and "OUT1" in w.info.cget("text") and "SUB2" in w.info.cget("text"))
    comprobar("sin servidor Modbus se ve el cuadro de PV", w.pv_marco.winfo_ismapped())

    # --- cuadro de PV: texto escrito y flechas estándar ---
    w.pv_txt.set("40")
    w.pv_sp.event_generate("<Return>")
    esperar(app, 0.2)
    comprobar("PV escrito con el teclado", d.get("pvm") == 40.0, str(d.get("pvm")))
    w.pv_sp.event_generate("<<Increment>>")
    esperar(app, 0.2)
    comprobar("flecha arriba del cuadro: +1 °C", d.get("pvm") == 41.0, str(d.get("pvm")))
    w.pv_sp.event_generate("<<Decrement>>")
    w.pv_sp.event_generate("<<Decrement>>")
    esperar(app, 0.2)
    comprobar("flecha abajo del cuadro: -1 °C", d.get("pvm") == 39.0, str(d.get("pvm")))
    comprobar("el PV del controlador sigue al cuadro", e5cn.pv_of(sim, d) == 39.0, str(e5cn.pv_of(sim, d)))
    sim.set_analogica("-A1", 55.0)                       # llega el valor de un servidor Modbus
    esperar(app, 0.3)
    comprobar("con valor de Modbus el cuadro se oculta", not w.pv_marco.winfo_ismapped())
    sim.set_analogica("-A1", None)
    esperar(app, 0.3)
    comprobar("al perderse Modbus el cuadro reaparece", w.pv_marco.winfo_ismapped())

    # --- teclas ---
    sp0 = e5cn.sp_of(d)
    clic(app, w, "arriba")
    comprobar("▲ sube el SV un grado", e5cn.sp_of(d) == sp0 + 1, f"{sp0} -> {e5cn.sp_of(d)}")
    clic(app, w, "abajo")
    comprobar("▼ lo baja", e5cn.sp_of(d) == sp0, str(e5cn.sp_of(d)))
    clic(app, w, "modo")
    comprobar("modo (pulsación corta) avanza al soltar", e5cn.parametro(sim, d) == "rs", e5cn.parametro(sim, d))
    clic(app, w, "modo", mantener=1.3)
    comprobar("modo mantenido 1 s retrocede un parámetro", e5cn.parametro(sim, d) == "pv", e5cn.parametro(sim, d))
    clic(app, w, "nivel")
    comprobar("nivel (corta) pasa al nivel de ajuste", e5cn.nav(sim, d)["nivel"] == "aj")
    clic(app, w, "nivel")
    comprobar("nivel (corta) vuelve al de operación", e5cn.nav(sim, d)["nivel"] == "op")
    clic(app, w, "nivel", mantener=3.3)
    comprobar("nivel mantenido 3 s entra en el nivel de selección inicial", e5cn.nav(sim, d)["nivel"] == "ini")
    clic(app, w, "nivel", mantener=1.3)
    esperar(app, 1.3)
    comprobar("nivel mantenido 1 s en inicial vuelve a operación", e5cn.nav(sim, d)["nivel"] == "op")

    # --- S.Err por tipo de entrada que no corresponde al termopar ---
    d["int"] = 0
    esperar(app, 0.3)
    comprobar("IN-t = 0 (Pt100) con un termopar: S.Err", W.textos(sim, d)[0] == "serr" and not e5cn.salida_1(sim, d))
    comprobar("la línea de información dice S.Err", "S.Err" in w.info.cget("text"))
    d["int"] = 5
    esperar(app, 0.3)
    comprobar("IN-t = 5 (K): vuelve la medida", W.textos(sim, d)[0] != "serr")

    # --- botón «?» y botón R (con las ventanas de aviso sustituidas) ---
    avisos = []
    messagebox.showinfo = lambda titulo, texto, **k: avisos.append(texto)
    ax, ay, al = W.AYUDA
    clic_en(app, w, ax + al / 2, ay + al / 2)
    comprobar("botón «?»: aparece el mensaje de ayuda", len(avisos) == 1 and "alarma" in avisos[0], str(avisos))

    d.update(sp=77.0, hys=4.0, alt1=8, al1=10.0)
    rx, ry, rl = W.RESET
    messagebox.askokcancel = lambda *a, **k: False
    clic_en(app, w, rx + rl / 2, ry + rl / 2)
    comprobar("botón R: cancelar no borra nada", d.get("hys") == 4.0)
    messagebox.askokcancel = lambda *a, **k: True
    clic_en(app, w, rx + rl / 2, ry + rl / 4)
    comprobar("botón R: aceptar borra la configuración", "hys" not in d and "sp" not in d and "alt1" not in d, str(d))
    comprobar("botón R: se enciende toda la pantalla un segundo", w._todo)
    esperar(app, 1.3)
    comprobar("... y luego vuelve a la normalidad", not w._todo)

    w.close()
    app.destroy()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        FALLOS.append("excepción")
    print()
    print("Todo bien." if not FALLOS else f"Han fallado {len(FALLOS)}: " + "; ".join(FALLOS))
    sys.exit(1 if FALLOS else 0)
