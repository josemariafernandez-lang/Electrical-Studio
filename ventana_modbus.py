"""Ventana «Configuración entradas/salidas»: qué elemento del esquema va en cada entrada y salida de la
instalación que se simula (por Modbus TCP).

Hay huecos fijos: 16 entradas y 16 salidas binarias, y 4 entradas y 4 salidas analógicas. Las entradas
analógicas dan la temperatura (en décimas de grado: 1000 = 100,0 °C) a un controlador de temperatura, o el peso (en gramos) a un controlador de pesaje; las
salidas analógicas todavía no tienen función. En cada hueco se escribe la etiqueta de un elemento (-S1, -H1...); el hueco n es la
dirección n-1 de su tabla. Las entradas son para los mandos y las salidas para las cargas.
"""
import tkinter as tk

import enlace
from catalogo import ensure_dash
from consts import GREEN, RED
from panelconst import FONT, FONT_B, FONT_S

PERIODO = 200                    # ms entre refrescos
ACTIVO = "#a8e6a8"               # fondo de un hueco cuyo bit vale 1
BLOQUES = (("entradas", "Entrada", enlace.ENTRADA, 0), ("salidas", "Salida", enlace.SALIDA, 3))
ANALOGICAS = (("ana_entradas", "Entrada", 0), ("ana_salidas", "Salida", 3))


class VentanaModbus(tk.Toplevel):
    """Huecos de entradas y salidas (se guardan con el proyecto)."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Configuración entradas/salidas")
        self.transient(app)
        self.resizable(False, False)
        self.bind("<Escape>", lambda e: self.close())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.geometry(f"+{app.winfo_rootx() + 120}+{max(0, app.winfo_rooty() + 20)}")
        self._job = None
        self._firma = None
        self._mapeables = {}
        self.vars, self.entradas = {}, {}

        marco = tk.Frame(self, padx=12, pady=8)
        marco.pack(fill=tk.BOTH, expand=True)
        fila = 0
        for clave, nombre, _, col in BLOQUES:
            tk.Label(marco, text=f"{nombre}s binarias", font=FONT_B).grid(
                row=fila, column=col, columnspan=2, pady=(0, 4))
        for i in range(16):
            for clave, nombre, _, col in BLOQUES:
                self._hueco(marco, clave, i, f"{nombre} {i + 1}", fila + 1 + i, col)
        fila += 17
        tk.Frame(marco, height=10).grid(row=fila, column=0)
        fila += 1
        for clave, nombre, col in ANALOGICAS:
            tk.Label(marco, text=f"{nombre}s analógicas", font=FONT_B).grid(
                row=fila, column=col, columnspan=2, pady=(0, 4))
        for i in range(4):
            for clave, nombre, col in ANALOGICAS:
                self._hueco(marco, clave, i, f"{nombre} {i + 1}", fila + 1 + i, col)
        fila += 5

        self.lbl_estado = tk.Label(marco, text="", font=FONT_S, anchor="w")
        self.lbl_estado.grid(row=fila, column=0, columnspan=5, sticky="w", pady=(4, 0))
        fila += 1
        self.lbl_aviso = tk.Label(marco, text="", font=FONT_S, fg=RED, anchor="w", justify="left",
                                  wraplength=430)
        self.lbl_aviso.grid(row=fila, column=0, columnspan=5, sticky="w")
        fila += 1
        tk.Button(marco, text="Aceptar", width=10, command=self.close).grid(
            row=fila, column=0, columnspan=5, pady=(10, 0))
        self.bind("<Return>", lambda e: self.close())
        self._cargar()
        self._tick()

    def _hueco(self, marco, clave, i, texto, fila, col):
        tk.Label(marco, text=texto, font=FONT, anchor="w").grid(
            row=fila, column=col, sticky="w", padx=(0, 8), pady=2)
        var = tk.StringVar()
        e = tk.Entry(marco, textvariable=var, width=9, font=FONT, justify="center")
        e.grid(row=fila, column=col + 1, pady=2, padx=(0, 24 if col == 0 else 0))
        e.bind("<Return>", lambda ev, k=clave, n=i: self._guardar(k, n))
        e.bind("<FocusOut>", lambda ev, k=clave, n=i: self._guardar(k, n))
        if clave in ("entradas", "salidas", "ana_entradas"):
            e.bind("<Double-Button-1>", lambda ev, k=clave, n=i: self._lista(ev, k, n))
        self.vars[(clave, i)], self.entradas[(clave, i)] = var, e

    # ------------------------------------------------------------ datos
    @property
    def cfg(self):
        return self.app.doc.modbus

    def _cargar(self):
        """Pone en la ventana lo que hay en el proyecto."""
        c = self.cfg
        for (clave, i), var in self.vars.items():
            var.set(c[clave][i])
        self._firma = self._instantanea()

    def _instantanea(self):
        c = self.cfg
        return [list(c[k]) for k in ("entradas", "salidas", "ana_entradas", "ana_salidas")]

    def _guardar(self, clave, i):
        """Guarda el texto de un hueco (con su «-» delante) si ha cambiado."""
        var = self.vars[(clave, i)]
        texto = ensure_dash(var.get().strip())
        var.set(texto)
        if texto != self.cfg[clave][i]:
            self.app.push_undo()
            self.cfg[clave][i] = texto
            self.app.dirty = True
            self._firma = self._instantanea()

    def _lista(self, ev, clave, i):
        """Doble clic: lista de los elementos que caben en ese bloque."""
        usados = set(self.cfg[clave])
        menu = tk.Menu(self, tearoff=0)
        if clave == "ana_entradas":
            candidatos = enlace.analogicos_mapeables(self.app.doc)
        else:
            sentido = enlace.ENTRADA if clave == "entradas" else enlace.SALIDA
            candidatos = {e for e, s in enlace.elementos_mapeables(self.app.doc).items() if s == sentido}
        etiquetas = [e for e in sorted(candidatos, key=enlace.clave_natural)
                     if e not in usados or e == self.cfg[clave][i]]
        for et in etiquetas:
            menu.add_command(label=et, command=lambda t=et: self._elegir(clave, i, t))
        if self.cfg[clave][i]:
            menu.add_separator()
            menu.add_command(label="Eliminar", command=lambda: self._elegir(clave, i, ""))
        if not etiquetas and not self.cfg[clave][i]:
            menu.add_command(label="(no hay elementos libres)", state="disabled")
        try:
            menu.tk_popup(ev.x_root, ev.y_root)
        finally:
            menu.grab_release()

    def _elegir(self, clave, i, texto):
        self.vars[(clave, i)].set(texto)
        self._guardar(clave, i)

    # ------------------------------------------------------------ dibujo
    def refrescar(self):
        if self._firma != self._instantanea():           # cambiado por deshacer o rehacer
            self._cargar()
        self._mapeables = enlace.elementos_mapeables(self.app.doc)
        enl = self.app.enlace
        rep = enlace.repetidos(self.cfg)
        avisos = []
        for clave, _, sentido, _ in BLOQUES:
            for i, et in enumerate(self.cfg[clave]):
                problema = enlace.estado_hueco(self._mapeables, sentido, et)
                if problema is None and et in rep:
                    problema = "está en más de un hueco"
                if problema and len(avisos) < 3:
                    avisos.append(f"{et}: {problema}")
                valor = enl.valores.get((sentido, et)) if enl and enl.conectado and et else None
                self.entradas[(clave, i)].config(fg=RED if problema else "black",
                                                 bg=ACTIVO if valor else "white")
        analogicos = enlace.analogicos_mapeables(self.app.doc)
        for i, et in enumerate(self.cfg["ana_entradas"]):
            problema = enlace.estado_hueco_analogico(analogicos, et)
            if problema is None and et in rep:
                problema = "está en más de un hueco"
            if problema and len(avisos) < 3:
                avisos.append(f"{et}: {problema}")
            valor = enl.valores.get(("analogica", et)) if enl and enl.conectado and et else None
            self.entradas[("ana_entradas", i)].config(fg=RED if problema else "black",
                                                      bg=ACTIVO if valor is not None else "white")
        self.lbl_aviso.config(text="\n".join(avisos))
        extra = enl.texto_analogicas if enl and enl.conectado else ""
        self.lbl_estado.config(text=("Conexión establecida" + (f" ({extra})" if extra else "")) if enl and enl.conectado else "", fg=GREEN)

    def _tick(self):
        self.refrescar()
        self._job = self.after(PERIODO, self._tick)

    def close(self):
        for (clave, i) in self.vars:
            self._guardar(clave, i)
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        self.app.modbus_win = None
        self.destroy()
