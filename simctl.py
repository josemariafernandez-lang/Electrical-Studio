"""Control de la simulación."""
import time
from sim import Simulator
from model import APP_NAME
from consts import TICK_MS
from symbols.symcore import SPIN
from enlace import Enlace, hay_enlace


class SimMixin:
    """Control de la simulación."""

    # ------------------------------------------------------------ simulación --
    def toggle_sim(self):
        if self.sim:
            self.sim_stop()
        else:
            self.sim_start()

    def sim_start(self):
        if self.sim:
            if self.sim_paused:
                self.sim_pause_toggle()
            else:
                self.sim_connect_all()              # con la simulación en marcha, play hace lo mismo que F5: conectar todos los circuitos
            return
        self.commit_bundle()
        repetidos = self.doc.bloques_repetidos()
        if repetidos:                            # dos bloques con la misma etiqueta: no se simula
            self._aviso_repetidos(repetidos)
            return
        if any(s.es_programa and s.redes_analogicas()[1] for s in self.doc.sheets):
            self._aviso_mezcla()
            return
        if any(s.kind == "funciones" and s.salida_unida_a_su_entrada() for s in self.doc.sheets):
            self._aviso_bucle()
            return
        if len(self.doc.lenguajes_simulados()) > 1:      # hojas de contactos y de funciones con «Simular hoja»
            self._aviso_lenguajes()
            return
        self.sel = None                          # al simular no queda nada seleccionado
        self.sim = Simulator(self.doc)
        self._menus_segun_simulacion()
        self.sim_paused = False
        self.sim_last_t = time.monotonic()
        if hay_enlace(self.doc.modbus):            # hay elementos relacionados: se conecta a la instalación
            self.enlace = Enlace(self.doc.modbus, self.sim)
        self.mode = "select"
        self.wire_start = None
        self.drag = None
        self._tick_id = self.after(TICK_MS, self.sim_tick)
        self.redraw()

    def _aviso_bucle(self):
        from tkinter import messagebox
        messagebox.showerror(APP_NAME, "En un diagrama de funciones hay un elemento con su salida unida a una de sus propias entradas. No es posible simular")

    def _aviso_mezcla(self):
        from tkinter import messagebox
        messagebox.showerror(APP_NAME, "Hay señales normales y analógicas unidas en el programa del PLC. No es posible simular")

    def _aviso_lenguajes(self):
        from tkinter import messagebox
        messagebox.showerror(APP_NAME, "Error: sólo se puede simular con un lenguaje de programación.\n\nDesmarca «Simular hoja» en las hojas "
                                       "de diagrama de contactos, de diagrama de funciones o GRAFCET que sobren.")

    def _aviso_repetidos(self, repetidos):
        from tkinter import messagebox
        messagebox.showerror(APP_NAME, "Hay bloques con la misma etiqueta. No es posible simular")

    def open_modbus(self):
        """Ventana de relaciones entre los elementos del esquema y la tabla Modbus."""
        if self.modbus_win is not None:
            self.modbus_win.lift()
            return
        from ventana_modbus import VentanaModbus
        self.modbus_win = VentanaModbus(self)

    def sim_connect_all(self):
        """«Conectar todos los circuitos»: cierra todos los dispositivos de protección."""
        if not self.sim:
            return
        self.sim.connect_all()
        self.redraw()
        self.side_panel.update_sim()
        self.show_tip("Todos los circuitos conectados.")

    def _menus_segun_simulacion(self):
        """Durante la simulación, los menús Archivo, Editar y Ver quedan desactivados."""
        menubar = getattr(self, "menubar", None)
        if menubar is None:
            return
        for i in self.MENUS_SIN_SIMULAR:
            menubar.entryconfigure(i, state="disabled" if self.sim else "normal")

    MENUS_SIN_SIMULAR = ("Archivo", "Editar", "Ver")           # se buscan por su texto: la barra de menús de Tk cuenta además una entrada de «tearoff» al principio

    def sim_f5(self):
        """F5: inicia la simulación y, con ella en marcha, conecta todos los circuitos."""
        if self.sim:
            self.sim_connect_all()
        else:
            self.sim_start()

    def sim_stop(self):
        if not self.sim:
            return
        if self._tick_id is not None:
            self.after_cancel(self._tick_id)
            self._tick_id = None
        for win in list(self.dev_wins.values()):     # las ventanas de los dispositivos se cierran
            win.close()
        if self.enlace:
            self.enlace.cerrar()
            self.enlace = None
        self.sim = None
        self._menus_segun_simulacion()
        self.sim_paused = False
        self.sim_pressed = None
        self._prot_last = None
        self.sim_stuck = set()
        self.redraw()

    def sim_pause_toggle(self):
        if not self.sim:
            return
        self.sim_paused = not self.sim_paused
        self.sim_last_t = time.monotonic()
        self.redraw()
        self.side_panel.update_sim()

    def sim_step_once(self):
        if not self.sim or not self.sim_paused:      # solo se avanza paso a paso en pausa
            return
        self.sim.step(1.0)
        if self._cortocircuito():
            return
        self.redraw()
        self.side_panel.update_sim()

    def sim_trip(self, label):
        if self.sim:
            self.sim.toggle_trip(label)
            self.redraw()
            self.side_panel.update_sim()

    def _cortocircuito(self):
        """Si dos potenciales distintos (fase, neutro, +, −...) están unidos, para la simulación y avisa con una
        ventana de error. Devuelve True si había cortocircuito."""
        if not self.sim or not self.sim.last.short:
            return False
        self.sim_stop()
        self._aviso_cortocircuito()
        return True

    def _aviso_cortocircuito(self):
        from tkinter import messagebox
        messagebox.showerror(APP_NAME, "Cortocircuito")

    def sim_tick(self):
        if not self.sim:
            return
        if self._cortocircuito():                    # también al arrancar o tras un clic con la simulación en pausa
            return
        now = time.monotonic()
        if self.enlace:                              # entradas e instalación y salidas hacia ella
            self.enlace.tick()
        if not self.sim_paused:
            SPIN["t"] += now - self.sim_last_t
            self.sim.step((now - self.sim_last_t) * self.sim_speed.get())
        self.sim_last_t = now
        if self._cortocircuito():
            return
        self.redraw()
        self.side_panel.update_sim()
        self._tick_id = self.after(TICK_MS, self.sim_tick)
