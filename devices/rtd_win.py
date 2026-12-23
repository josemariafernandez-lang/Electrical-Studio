"""Ventana del acondicionador de señal PT100 (se abre con doble clic al simular).

Solo permite subir y bajar la temperatura de la sonda (de 1 en 1 °C; más deprisa si se mantiene pulsado el botón). Con una
entrada analógica Modbus asignada la temperatura la manda el servidor y los botones quedan sin efecto.
"""
import tkinter as tk

from . import rtd
from dispositivos_win import VentanaDispositivo

REPITE_PRIMERA_MS, REPITE_MS = 500, 80


class RTDWindow(VentanaDispositivo):
    def __init__(self, app, comp):
        super().__init__(app, comp, "Acondicionador de señal PT100")
        marco = tk.Frame(self, padx=18, pady=12)
        marco.pack()
        tk.Label(marco, text="Weidmüller WTZ4 PT100/3 0-10V", font=("Segoe UI", 9)).pack(pady=(0, 6))
        self.temp = tk.StringVar()
        tk.Label(marco, textvariable=self.temp, font=("Consolas", 26, "bold"), width=9, relief=tk.SUNKEN, bg="#101010",
                 fg="#ff8030").pack(pady=4)
        fila = tk.Frame(marco)
        fila.pack(pady=(6, 0))
        self.botones = []
        for txt, paso in (("▼", -1.0), ("▲", 1.0)):
            b = tk.Button(fila, text=txt, width=6, font=("Segoe UI", 12))
            b.pack(side=tk.LEFT, padx=6)
            b.bind("<ButtonPress-1>", lambda e, d=paso: self._pulsa(d))
            b.bind("<ButtonRelease-1>", lambda e: self._suelta())
            self.botones.append(b)
        self._rep = None
        self.iniciar()

    def _modbus(self):
        sim, enl = self.app.sim, self.app.enlace
        return sim is not None and (self.comp.get("label") in sim.analogicas or (enl is not None and enl.conectado))

    def _pulsa(self, paso):
        self._suelta()
        self._cambia(paso)
        self._rep = self.after(REPITE_PRIMERA_MS, lambda: self._repite(paso))

    def _repite(self, paso):
        self._cambia(paso)
        self._rep = self.after(REPITE_MS, lambda: self._repite(paso))

    def _suelta(self):
        if self._rep is not None:
            self.after_cancel(self._rep)
            self._rep = None

    def _cambia(self, paso):
        if self._modbus() or self.app.sim is None:
            return
        v = max(rtd.T_MIN, min(rtd.T_MAX, round(rtd.manual(self.comp) + paso)))
        if self.comp.get("pvm") != v:
            self.comp["pvm"] = v
            self.app.dirty = True
            self.app.sim._settle()

    def refrescar(self):
        sim = self.app.sim
        if sim is not None:
            self.temp.set(f"{rtd.temperatura(sim, self.comp):.1f} °C")
        for b in self.botones:
            b.config(state=tk.DISABLED if self._modbus() else tk.NORMAL)

    def close(self):
        self._suelta()
        super().close()
