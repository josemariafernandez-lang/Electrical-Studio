"""Ventana con el frontal del Siemens LOGO! (se abre con doble clic en la CPU al simular).

Se ve la pantalla de 16 x 6 caracteres con sus nueve páginas: fecha y hora al arrancar y, con las teclas derecha e izquierda, 1/9 entradas,
2/9 salidas, 3/9 y 4/9 entradas analógicas, 5/9 y 6/9 salidas analógicas, 7/9 y 8/9 bits de memoria y 9/9 teclas de cursor. Un clic en ESC
la deja pulsada (otro clic la suelta); en la página 9/9, o con un texto de aviso en pantalla, y con ESC pulsada, las teclas de cursor valen como entradas del programa
(C1↑, C2↓, C3→, C4←) mientras se mantiene el botón del ratón. OK se dibuja pero no hace nada.
Dibujado a partir de la imagen del frontal de 910 x 570 píxeles (escala `K`).
"""
import time
import tkinter as tk

from dispositivos_win import VentanaDispositivo
from devices.logo_base import modulo, modulo_operativo
from devices.logo_avisos import avisos_activos, con_valores, valores_para_avisos
from devices.logo_lcd import Lcd
from devices.logo import _tension_aq
from devices.logo_ciclo import _valores_ai
from devices.logo_pantalla import PAGINAS, cambia_pagina, pantalla
from tema import Raw                          # colores del aparato: no cambian en modo oscuro

K = 0.5
SIZE = (round(910 * K), round(570 * K))
NEGRO, GRIS, VERDE, TURQUESA = Raw("#000000"), Raw("#cccccc"), Raw("#00a63b"), Raw("#4f9a8e")
FONDOS = (Raw("#fafafa"), Raw("#ffb000"), Raw("#ff3b30"))        # retroiluminación blanca, ámbar y roja
BLANCO, PANTALLA, PULSADA = Raw("#ffffff"), Raw("#dde5e4"), Raw("#8a8a8a")
# teclas de cursor: nombre en el programa -> (caja x0, y0, x1, y1, triángulo)
TECLAS = {
    "C1↑": ((660, 135, 753, 222), [(706, 150), (682, 203), (731, 203)]),
    "C2↓": ((660, 331, 753, 418), [(706, 403), (682, 350), (731, 350)]),
    "C3→": ((764, 232, 857, 320), [(842, 276), (788, 251), (788, 301)]),
    "C4←": ((555, 232, 648, 320), [(572, 276), (626, 251), (626, 301)]),
}
ESC_ZONA = (555, 435, 648, 523)         # tecla ESC: un clic la deja pulsada (hasta otro clic) para combinarla con las de cursor


PANTALLA_RECT = (70, 177, 476, 491)           # la pantalla en la imagen del frontal


def _fuente_lcd():
    return ("Courier", -max(7, round(34 * K)), "bold")


def _p(x, y):
    return x * K, y * K


def _fuente(px, negrita=True):
    return ("Arial", -max(6, round(px * K)), "bold") if negrita else ("Arial", -max(6, round(px * K)))


class LogoWindow(VentanaDispositivo):
    """Frontal de la CPU LOGO! de un componente."""

    def __init__(self, app, comp):
        super().__init__(app, comp, f"Siemens LOGO!  {comp.get('label', '')}")
        w, h = SIZE
        self.cv = tk.Canvas(self, width=w, height=h, highlightthickness=0, bg=BLANCO)
        self.cv.pack()
        self._pulsada = None
        self._aviso = self._n_avisos = 0       # texto de aviso que se ve (entre los activos, por prioridad) y cuántos hay
        self._esc = False                      # ESC pulsada (enclavada con el ratón)
        self._pagina = 0                       # 0: fecha y hora, 1: entradas (1/9), 2: salidas (2/9)
        self._t0 = None                        # instante en que se alimentó la CPU (para el reloj)
        self._dibuja_fijo()
        self._firma_teclas = None             # lo último dibujado de las teclas (para no repintarlas si no cambian)
        self.lcd = Lcd(self.cv, tuple(v * K for v in PANTALLA_RECT), dict(texto=NEGRO, inverso=PANTALLA), _fuente_lcd(), radio=12 * K)
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<ButtonRelease-1>", self._release)
        self.iniciar()

    # --- dibujo ---------------------------------------------------------------
    def _dibuja_fijo(self):
        cv = self.cv
        cv.create_rectangle(*_p(12, 12), *_p(897, 553), fill=NEGRO, outline=NEGRO, tags="fijo")
        cv.create_rectangle(*_p(25, 28), *_p(288, 94), fill=TURQUESA, outline="", tags="fijo")
        cv.create_text(*_p(156, 66), text="SIEMENS", fill=BLANCO, font=_fuente(40), tags="fijo")
        cv.create_text(*_p(330, 63), text="LOGO!", fill=BLANCO, font=_fuente(60), anchor="w", tags="fijo")
        cv.create_rectangle(*_p(70, 177), *_p(476, 491), fill=PANTALLA, outline="", tags="fijo")
        cv.create_rectangle(*_p(527, 25), *_p(883, 540), fill=GRIS, outline="", tags="fijo")
        cv.create_rectangle(*_p(560, 42), *_p(825, 112), fill=GRIS, outline=NEGRO, width=3, tags="fijo")
        for x0, texto, fondo in ((764, "OK", VERDE),):                          # OK: solo dibujada
            cv.create_rectangle(*_p(x0, 435), *_p(x0 + 93, 523), fill=fondo, outline=NEGRO, width=4, tags="fijo")
            cv.create_text(*_p(x0 + 46, 480), text=texto, fill=NEGRO, font=_fuente(34), tags="fijo")

    def _teclas_activas(self):
        sim = self.app.sim
        return set(sim.logo_teclas) if sim else set()

    def _pinta_teclas(self, activas):
        """ESC y las cuatro teclas de cursor, solo si ha cambiado cuáles están pulsadas."""
        firma = (frozenset(activas), self._esc)
        if firma == self._firma_teclas:
            return
        self._firma_teclas = firma
        cv = self.cv
        cv.delete("teclas")
        x0, y0, x1, y1 = ESC_ZONA
        cv.create_rectangle(*_p(x0, y0), *_p(x1, y1), fill=PULSADA if self._esc else GRIS, outline=NEGRO, width=4, tags="teclas")
        cv.create_text(*_p((x0 + x1) / 2, 480), text="ESC", fill=NEGRO, font=_fuente(34), tags="teclas")
        for nombre, ((x0, y0, x1, y1), tri) in TECLAS.items():
            cv.create_rectangle(*_p(x0, y0), *_p(x1, y1), fill=PULSADA if nombre in activas else GRIS, outline=NEGRO, width=4, tags="teclas")
            cv.create_polygon(*[v for pt in tri for v in _p(*pt)], fill=NEGRO, tags="teclas")

    def refrescar(self):
        sim = self.app.sim
        if not sim or not sim.last.energized.get(self.comp["id"]):
            self._pagina, self._t0, self._esc = 0, None, False                      # sin alimentar, la pantalla está vacía y se pierde la página
            self.lcd.limpia()
            self._pinta_teclas(self._teclas_activas())
            return
        self._pinta_teclas(self._teclas_activas())
        m = (sim.dev_state.get(self.comp["id"]) or {}).get("m") or []
        fondo = None
        for bit, color in (("M25", FONDOS[0]), ("M28", FONDOS[1]), ("M29", FONDOS[2])):         # retroiluminación (gana la última)
            if len(m) >= int(bit[1:]) and m[int(bit[1:]) - 1]:
                fondo = color
        if self._t0 is None:
            self._t0 = time.monotonic()
        ent = list(sim.last.dev_in.get(self.comp["id"]) or (False,) * 8)
        mod = modulo(sim)                                          # I9..I12 y Q5..Q8: las del módulo de ampliación, si funciona
        operativo = bool(mod and modulo_operativo(sim, mod))
        if operativo:
            ent += list(sim.last.dev_in.get(mod["id"]) or ())
        st = sim.dev_state.get(self.comp["id"]) or {}
        q = list(st.get("q") or ())[:8 if operativo else 4]
        ai = [int(round(max(0.0, min(10.0, v)) * 100)) for v in _valores_ai(sim)]
        aq = [int(round(_tension_aq(sim, f"AQ{k}") * 100)) for k in (1, 2)]
        avisos = avisos_activos(st.get("tim"))
        if len(avisos) != self._n_avisos:
            self._n_avisos, self._aviso = len(avisos), 0
        aviso = con_valores(avisos[self._aviso % len(avisos)]["lineas"], valores_para_avisos(sim)) if avisos else None
        filas, inversos, caja = pantalla(self._pagina, ent, time.monotonic() - self._t0, q, ai, aq, m, self._teclas_activas(), aviso)
        self.lcd.dibuja(fondo, filas, inversos, caja)

    # --- teclas ---------------------------------------------------------------
    def _tecla_en(self, x, y):
        for nombre, ((x0, y0, x1, y1), _) in TECLAS.items():
            if x0 * K <= x <= x1 * K and y0 * K <= y <= y1 * K:
                return nombre
        return None

    def _press(self, e):
        sim = self.app.sim
        if not sim:
            return
        x0, y0, x1, y1 = ESC_ZONA
        if x0 * K <= e.x <= x1 * K and y0 * K <= e.y <= y1 * K:
            self._esc = not self._esc
            self.refrescar()
            return
        t = self._tecla_en(e.x, e.y)
        if t is None or not sim.last.energized.get(self.comp["id"]):
            return
        if self._esc and (self._pagina == PAGINAS - 1 or self._n_avisos):     # ESC + cursor en la página 9/9 o con un aviso en pantalla: entrada del programa
            self._pulsada = t
            sim.logo_teclas.add(t)
        elif not self._esc and t in ("C1↑", "C2↓") and self._n_avisos:           # arriba y abajo pasan por los textos de aviso activos
            self._aviso += 1 if t == "C2↓" else -1
        elif not self._esc and t in ("C3→", "C4←"):                  # derecha e izquierda cambian de página
            self._pagina = cambia_pagina(self._pagina, 1 if t == "C3→" else -1)
        self.refrescar()

    def _release(self, e):
        self._suelta()

    def _suelta(self):
        sim = self.app.sim
        if self._pulsada is not None and sim:
            sim.logo_teclas.discard(self._pulsada)
        self._pulsada = None
        if self.winfo_exists():
            self.refrescar()

    def close(self):
        sim = self.app.sim
        if sim:
            sim.logo_teclas.clear()
        super().close()
