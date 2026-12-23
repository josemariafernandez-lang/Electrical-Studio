"""Panel de simulación."""
from types import SimpleNamespace

import tkinter as tk

from dispositivos import REGISTRO as DISP
from model import COUNTERS, PROTECTION, SELECTORS, TIMERS, TYPES
from sim import HELD, LATCHED
from symbols import _timer_text as timer_text
from consts import GREEN, ORANGE, RED
from panelconst import FONT, FONT_B, MUTED


def mandos_de_simulacion(doc):
    """Mandos que se pueden accionar en la simulación, uno por cada etiqueta (los de la misma etiqueta se accionan a la vez): lista de
    (tipo de mando, componente), con tipo «pulsador» (mientras se mantiene), «selector» (pasa a la posición siguiente) o «interruptor»
    (cambia entre activado y no: interruptores, llaves, setas, detectores y sensores). Los dispositivos de protección no entran."""
    vistos, res = set(), []
    for sh in doc.sheets:
        for c in sh.comps:
            t = c["type"]
            if t in PROTECTION:
                continue
            tipo = "pulsador" if t in HELD else "selector" if t in SELECTORS else "interruptor" if t in LATCHED else None
            clave = (tipo, c["label"] or c["id"], t if tipo == "selector" else None)
            if tipo and clave not in vistos:
                vistos.add(clave)
                res.append((tipo, c))
    return res


def etiquetas_de_bobinas(doc, sim):
    """Etiquetas que se listan en «Bobinas y temporizadores»: las de bobinas, contadores y temporizadores sencillos. Los dispositivos
    (controladores, PLC y temporizadores multifunción) no entran: su estado se ve en su frontal."""
    de_dispositivo = {c["label"] for s in doc.sheets for c in s.comps if c["type"] in DISP}
    return sorted(l for l in sim.outputs if l not in de_dispositivo)


class SimMixin:
    """Panel de simulación."""

    # ------------------------------------------------------------ simulación --
    def _build_sim(self):
        app = self.app
        sim = app.sim
        self.title.config(text="Simulación")
        self.live["state"] = self._label("", font=FONT_B)
        self.live["short"] = self._label("", font=FONT_B, fg=RED)
        if app.enlace:
            self.live["modbus"] = self._label("", font=FONT)

        self.mandos = mandos_de_simulacion(app.doc)
        if self.mandos:
            self._section("Mandos")
            for n, (tipo, c) in enumerate(self.mandos):
                self._boton_mando(n, tipo, c)

        self._section("Bobinas y temporizadores")
        labels = etiquetas_de_bobinas(app.doc, sim)
        if not labels:
            self._label("(ninguno)", fg=MUTED)
        for lbl in labels:
            self.live[("out", lbl)] = self._label("")
        self.tons = [c for s in app.doc.sheets for c in s.comps if c["type"] in TIMERS]
        self.cnts = [c for s in app.doc.sheets for c in s.comps if c["type"] in COUNTERS]
        for c in self.cnts:
            self.live[("cnt", c["id"])] = self._label("", fg=MUTED)
        self.timer_of = {c["label"]: c for c in self.tons}      # un temporizador por etiqueta

        self.motors = [c for s in app.doc.sheets for c in s.comps if TYPES[c["type"]]["kind"] == "motor"]
        if self.motors:
            self._section("Motores")
            for c in self.motors:
                self.live[("mot", c["id"])] = self._label("")

        self.update_sim()

    def _boton_mando(self, n, tipo, c):
        """Botón del panel que acciona un mando como si se hiciera clic en él: el pulsador, mientras se mantiene pulsado el botón."""
        app = self.app
        b = tk.Button(self.body, text="", font=FONT, anchor="w")
        b.pack(fill=tk.X, pady=1)
        self.live[("mando", n)] = b

        def refresca():
            app.redraw()
            self.update_sim()
        if tipo == "pulsador":
            estado = {"suelto_al_pulsar": False}

            def pulsa(e):
                if not app.sim:
                    return
                retenidos = app.sim_stuck & app.sim._same_label(c["id"])      # ¿retenido (también desde otro pulsador de su etiqueta)?
                if retenidos:                               # un clic lo suelta
                    app.sim_stuck -= retenidos
                    app.sim.release(c["id"])
                    estado["suelto_al_pulsar"] = True
                else:
                    estado["suelto_al_pulsar"] = False
                    app.sim.press(c["id"])
                refresca()

            def suelta(e):
                if not app.sim or estado["suelto_al_pulsar"]:
                    return
                dentro = 0 <= e.x < b.winfo_width() and 0 <= e.y < b.winfo_height()
                if dentro:
                    app.sim.release(c["id"])
                else:                                       # soltado fuera del botón: sigue accionado hasta el siguiente clic
                    app.sim_stuck.add(c["id"])
                refresca()
            b.bind("<ButtonPress-1>", pulsa)
            b.bind("<ButtonRelease-1>", suelta)
        else:
            def clic():
                if app.sim:
                    app.sim.cycle(c) if tipo == "selector" else app.sim.toggle(c["id"])
                    refresca()
            b.config(command=clic)

    def _texto_mando(self, tipo, c):
        sim = self.app.sim
        nombre = f"{c['label'] or '?'}   {TYPES[c['type']]['name']}"
        if tipo == "pulsador":
            on = c["id"] in sim.pressed
            return f"{'●' if on else '○'}  {nombre}   " + ("pulsado" if on else "")
        if tipo == "selector":
            return f"{nombre}   posición {sim.position(c) + 1}"
        on = c["id"] in sim.switch_on
        return f"{'●' if on else '○'}  {nombre}   " + ("activado" if on else "")

    def update_sim(self):
        app = self.app
        sim = app.sim
        if not sim or "state" not in self.live:
            return

        def put(key, **cfg):
            w = self.live.get(key)
            if w is None:
                return
            sig = tuple(sorted(cfg.items()))
            if self._cache.get(key) != sig:
                self._cache[key] = sig
                w.config(**cfg)

        paused = app.sim_paused
        put("state", text="⏸ En pausa" if paused else "▶ En marcha",
            fg=ORANGE if paused else GREEN)
        if app.enlace:
            put("modbus", text="Conexión establecida" if app.enlace.conectado else "", fg=GREEN)
        put("short", text="⚠ Cortocircuito entre fuentes distintas" if sim.last.short else "")
        for n, (tipo, c) in enumerate(getattr(self, "mandos", ())):
            put(("mando", n), text=self._texto_mando(tipo, c))
        for lbl, on in sim.outputs.items():
            state, color = ("activo" if on else "desactivado"), GREEN if on else MUTED
            t = self.timer_of.get(lbl)
            if t is not None:                 # temporizador: en una sola línea, también la cuenta
                en = bool(sim.last.energized.get(t["id"]))
                kind = t["type"]
                counting = (kind in ("TON", "TONOFF") and en and not on) or \
                          (kind in ("TOFF", "TONOFF") and not en and on)
                if counting:
                    text = timer_text(SimpleNamespace(c=t, t=kind, live=sim)).replace("/", " / ")
                    state, color = f"contando {text}", ORANGE
            put(("out", lbl), text=f"{'●' if on else '○'}  {lbl}   {state}", fg=color)
        for c in self.cnts:
            put(("cnt", c["id"]), text=f"     {c['label']}   valor {sim.count.get(c['id'], 0)}"
                                       f"  (ON {c.get('cnt_on', 5):g} / OFF {c.get('cnt_off', 0):g})")
        for c in self.motors:
            on = sim.is_active(c)
            put(("mot", c["id"]), text=f"{'●' if on else '○'}  {c['label']}   "
                                       + ("activo" + (" (sentido inverso)" if on and sim.direction(c) < 0
                                                       and c["type"] != "BRAKE" else "")
                                          if on else "desactivado"),
                fg=GREEN if on else MUTED)
