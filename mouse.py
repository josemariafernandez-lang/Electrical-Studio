"""Ratón: selección, arrastre, cables y herramientas de dibujo."""
from biblioteca import apply_defaults
from dispositivos import colocar_acompanantes
from model import GRID, BLOWABLE, DISCONNECTORS, PROTECTION, THERMALS, SELECTORS, TRIP_TYPES, TYPES, box_center, box_de, puntos_paralelo, shape_bbox, shape_hit, term_points
from sim import LATCHED
from consts import NON_PLACING, SHAPE_MODES
import grafcet
import symbols
import time
import types
from haces import PHASE_COLORS, add_points, bundle, l_path
from panelconst import WIRE_BUNDLE_WIDTH


BORNE_MARGEN = 12                    # holgura (unidades del esquema) con que se selecciona una borna


class MouseMixin:
    """Ratón: selección, arrastre, cables y herramientas de dibujo."""

    # ------------------------------------------------------------ hit tests --
    def hit_comp(self, wx, wy):
        for c in reversed(self.project.comps):
            hw, hh = box_de(c)
            cx, cy = box_center(c)
            dx, dy = abs(wx - cx), abs(wy - cy)
            if c.get("rot", 0) % 2:
                dx, dy = dy, dx
            if dx <= hw and dy <= hh:
                return c
            if TYPES[c["type"]].get("borne_n") or TYPES[c["type"]]["kind"] == "pass":      # las bornas: más fáciles de seleccionar
                if dx <= hw + BORNE_MARGEN and dy <= hh + BORNE_MARGEN:
                    return c
                caja = symbols.caja_etiqueta_borne(c)                                        # y también haciendo clic en su etiqueta
                if caja and caja[0] <= wx <= caja[2] and caja[1] <= wy <= caja[3]:
                    return c
            if c["type"] in ("GR_TRANS", "GR_COND"):                                           # la transición o la acción condicionada, también haciendo clic en su condición
                caja = symbols.caja_condicion(c)
                if caja and caja[0] <= wx <= caja[2] and caja[1] <= wy <= caja[3]:
                    return c
        return None

    def hit_wire(self, wx, wy):
        tol = max(4, 6 / self.scale)
        for i in range(len(self.project.wires) - 1, -1, -1):
            w = self.project.wires[i]
            x1, y1, x2, y2 = w["x1"], w["y1"], w["x2"], w["y2"]
            if min(x1, x2) - tol <= wx <= max(x1, x2) + tol and \
               min(y1, y2) - tol <= wy <= max(y1, y2) + tol:
                return i
        return None

    def hit_xref(self, wx, wy):
        """Componente cuya tabla de referencias cruzadas está bajo el punto (la de arriba, si se solapan), o None."""
        for c in reversed(self.project.comps):
            caja = symbols.xref_caja(c)
            if caja and caja[0] <= wx <= caja[2] and caja[1] <= wy <= caja[3]:
                return c
        return None

    def hit_any(self, wx, wy):
        """Elemento bajo el punto: ("comp", id), ("wire", índice) o ("shape", id)."""
        c = self.hit_comp(wx, wy)
        if c:
            return ("comp", c["id"])
        w = self.hit_wire(wx, wy)
        if w is not None:
            return ("wire", w)
        s = self.hit_shape(wx, wy)
        return ("shape", s["id"]) if s else None

    def box_items(self, x0, y0, x1, y1):
        """Elementos que quedan dentro del rectángulo (coordenadas del mundo)."""
        xa, xb, ya, yb = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)

        def inside(x, y):
            return xa <= x <= xb and ya <= y <= yb

        pr = self.project
        items = [("comp", c["id"]) for c in pr.comps if inside(c["x"], c["y"])]
        items += [("wire", i) for i, w in enumerate(pr.wires)
                  if inside(w["x1"], w["y1"]) and inside(w["x2"], w["y2"])]
        for s in pr.shapes:
            bx0, by0, bx1, by1 = shape_bbox(s)
            if inside(bx0, by0) and inside(bx1, by1):
                items.append(("shape", s["id"]))
        return items

    def hit_shape(self, wx, wy):
        tol = max(4, 6 / self.scale)
        for s in reversed(self.project.shapes):
            if shape_hit(s, wx, wy, tol):
                return s
        return None

    def hit_handle(self, wx, wy):
        """Asa ('h1' o 'h2') de la anotación seleccionada bajo el cursor, si la hay."""
        if not self.sel or self.sel[0] != "shape":
            return None
        s = self.project.shape_by_id(self.sel[1])
        if not s:
            return None
        tol = max(6, 8 / self.scale)
        if s["kind"] == "text":                      # asa del borde derecho: ancho de la caja
            bx0, by0, bx1, by1 = shape_bbox(s)
            if abs(wx - (bx1 + 3)) <= tol and abs(wy - (by0 + by1) / 2) <= tol:
                return "w"
            return None
        for name, (x, y) in (("h1", (s["x1"], s["y1"])), ("h2", (s["x2"], s["y2"]))):
            if abs(wx - x) <= tol and abs(wy - y) <= tol:
                return name
        return None

    def _start_shape_drag(self, s, how, sx, sy):
        self.sdrag = dict(mode=how, id=s["id"], start=(sx, sy), moved=False,
                          orig=dict(x1=s["x1"], y1=s["y1"], x2=s["x2"], y2=s["y2"]))
        if how == "w":
            self.sdrag["orig_w"] = s.get("w")
        self.redraw()

    def _shape_drag_move(self, wx, wy):
        d = self.sdrag
        s = self.project.shape_by_id(d["id"])
        if not s:
            return
        sx, sy = self.snap(wx), self.snap(wy)
        o = d["orig"]
        if d["mode"] == "w":                         # ancho de la caja de un texto
            new_w = max(2 * GRID, sx - s["x1"])
            if s.get("w") != new_w:
                if not d["moved"]:
                    self.push_undo()
                    d["moved"] = True
                s["w"] = new_w
                self.redraw()
            return
        if d["mode"] == "move":
            dx, dy = sx - d["start"][0], sy - d["start"][1]
            new = dict(x1=o["x1"] + dx, y1=o["y1"] + dy, x2=o["x2"] + dx, y2=o["y2"] + dy)
        elif d["mode"] == "h1":
            new = dict(o, x1=sx, y1=sy)
        else:
            new = dict(o, x2=sx, y2=sy)
        if s["kind"] == "image" and d["mode"] != "move" and s.get("iw") and s.get("ih"):
            fx, fy = (o["x2"], o["y2"]) if d["mode"] == "h1" else (o["x1"], o["y1"])
            mx, my = (new["x1"], new["y1"]) if d["mode"] == "h1" else (new["x2"], new["y2"])
            ratio = s["ih"] / s["iw"]                     # las imágenes conservan sus proporciones
            w, h = abs(mx - fx), abs(my - fy)
            if h > w * ratio:
                w = h / ratio
            else:
                h = w * ratio
            if w < 4:
                return
            mx = fx + (w if mx >= fx else -w)
            my = fy + (h if my >= fy else -h)
            new = dict(o, x1=mx, y1=my) if d["mode"] == "h1" else dict(o, x2=mx, y2=my)
        if any(s[k] != v for k, v in new.items()):
            if not d["moved"]:
                self.push_undo()
                d["moved"] = True
            s.update(new)
            self.redraw()

    @staticmethod
    def _shape_end(kind, start, ex, ey, shift):
        """Punto final de una forma; con Mayús: recta, cuadrado o círculo perfecto."""
        if not shift:
            return ex, ey
        dx, dy = ex - start[0], ey - start[1]
        if kind == "line":
            return (ex, start[1]) if abs(dx) >= abs(dy) else (start[0], ey)
        d = max(abs(dx), abs(dy))
        return start[0] + (d if dx >= 0 else -d), start[1] + (d if dy >= 0 else -d)

    def _shape_tool_down(self, sx, sy):
        kind = SHAPE_MODES[self.mode]
        if kind == "text":
            self.push_undo()
            s = self.project.add_shape("text", sx, sy, sx, sy,
                                       text=self.text_value or "Texto", size=self.text_size,
                                       **self.style_for_new("text"))
            self.sel = ("shape", s["id"])
            self.last_placed = s["id"]
            self.redraw()
        else:
            self.shape_start = (sx, sy)
            self.shape_shift = False

    def _finish_shape(self, e):
        wx, wy = self.s2w(e.x, e.y)
        kind = SHAPE_MODES[self.mode]
        x0, y0 = self.shape_start
        self.shape_start = None
        ex, ey = self._shape_end(kind, (x0, y0), self.snap(wx), self.snap(wy),
                                 bool(e.state & 0x0001))
        flat = kind in ("rect", "circle") and (ex == x0 or ey == y0)
        if (ex, ey) != (x0, y0) and not flat:
            self.push_undo()
            s = self.project.add_shape(kind, x0, y0, ex, ey, **self.style_for_new(kind))
            self.sel = ("shape", s["id"])
            self.last_placed = s["id"]
        self.redraw()

    # --------------------------------------------------------------- ratón --
    def on_down(self, e):
        self._flush_now()
        if self.mode == "shape_text":
            # un clic en el lienzo coloca otro texto: lo que se esté escribiendo vale
            # para el nuevo, no para el anterior
            self.last_placed = None
        self.commit_pending()
        self.cv.focus_set()
        wx, wy = self.s2w(e.x, e.y)
        cableando = not self.sim and self.mode == "wire" and self.wire_start is not None and self.wire_tool == "1"
        if e.state & 0x0001 and not cableando and not self._mayus_traza():    # Mayús + clic: desplazar vista (al tender un cable, Mayús lo deja recto)
            self.pan_last = (e.x, e.y)
            return
        if self.sim:
            self._clic_simulando(wx, wy)
            return
        sx, sy = self.snap(wx), self.snap(wy)
        if self.mode == "select":
            self._clic_seleccionar(e, wx, wy, sx, sy)
        elif self.mode == "zoom_area":           # empieza el cuadro de zoom
            self.band = [wx, wy, wx, wy]
            self.band_px = (e.x, e.y)
            self.band_start_sel = []
        elif self.mode == "erase":
            self._clic_borrar(wx, wy)
        elif self.mode == "wire" and self.wire_tool != "1":
            self._bundle_click(sx, sy)
        elif self.mode == "wire":
            self.wire_shift = bool(e.state & 0x0001)
            self._clic_cable(*self._punto_cable(sx, sy))
        elif self.mode == "paste":
            self.paste_here()
        elif self.mode in SHAPE_MODES:
            self._shape_tool_down(sx, sy)
        else:
            self._clic_colocar(sx, sy)

    def _clic_simulando(self, wx, wy):
        """Clic con la simulación en marcha: acciona el mando, el interruptor, el selector o la protección que haya bajo el ratón."""
        c = self.hit_comp(wx, wy)
        if c:
            if c["type"] in ("PB_NO", "PB_NC", "LS_NO", "LS_NC", "LS_CO", "PEDAL_NO", "PEDAL_NC"):
                retenidos = self.sim_stuck & self.sim._same_label(c["id"])
                if retenidos:                       # estaba retenido (él u otro de su etiqueta): un clic lo suelta
                    self.sim_stuck -= retenidos
                    self.sim.release(c["id"])
                else:
                    self.sim.press(c["id"])
                    self.sim_pressed = c["id"]
            elif c["type"] in PROTECTION:
                self._protection_press(c)
            elif c["type"] in SELECTORS:
                self.sim.cycle(c)
            elif c["type"] in LATCHED:
                self.sim.toggle(c["id"])
            elif c["type"] in THERMALS or c["type"] in TRIP_TYPES or c["type"] == "TRIP_OL_CO":
                self.sim.toggle_trip(c["label"])
            self.redraw()
            self.side_panel.update_sim()

    def _clic_seleccionar(self, e, wx, wy, sx, sy):
        """Clic con la herramienta de selección: asas de una forma, selección múltiple, arrastre de un grupo, un componente, un cable o una forma,
        o el rectángulo para seleccionar varios."""
        handle = self.hit_handle(wx, wy)
        if handle:                           # asa de la anotación seleccionada
            self._start_shape_drag(self.project.shape_by_id(self.sel[1]), handle, sx, sy)
            return
        ref = self.hit_any(wx, wy)
        if e.state & 0x0004 and ref:         # Ctrl + clic: añadir o quitar de la selección
            items = self.current_items()
            if ref in items:
                items.remove(ref)
            else:
                items.append(ref)
            self.set_selection(items)
            self.redraw()
            return
        if ref and ref in self.multi:        # arrastrar un grupo seleccionado
            self.gdrag = dict(snap=self.project.begin_group_move(self.multi),
                              sx=sx, sy=sy, moved=False)
            return
        c = self.hit_comp(wx, wy)
        if c:
            self.sel = ("comp", c["id"])
            self.drag = [c["id"], c["x"] - sx, c["y"] - sy, False, None]
        elif self.hit_xref(wx, wy):          # la tabla de referencias cruzadas: se selecciona y se arrastra respecto a su símbolo
            c = self.hit_xref(wx, wy)
            self.sel = ("xref", c["id"])
            self.xdrag = dict(id=c["id"], sx=sx, sy=sy, off=list(c.get("xref_off") or (0, 0)), moved=False)
        else:
            w = self.hit_wire(wx, wy)
            if w is not None:
                self.sel = ("wire", w)
                wr = self.project.wires[w]      # arrastrar el cable (en perpendicular)
                axis = "y" if wr["y1"] == wr["y2"] else ("x" if wr["x1"] == wr["x2"] else None)
                self.gdrag = dict(snap=self.project.begin_group_move([("wire", w)]),
                                  sx=sx, sy=sy, moved=False, axis=axis)
            else:
                s = self.hit_shape(wx, wy)
                if s:
                    self.sel = ("shape", s["id"])
                    self._start_shape_drag(s, "move", sx, sy)
                else:
                    if not e.state & 0x0004:
                        self.sel = None
                    self.band = [wx, wy, wx, wy]  # rectángulo para seleccionar varios
                    self.band_start_sel = self.current_items()
                    self.band_px = (e.x, e.y)
        self.redraw()

    def _clic_borrar(self, wx, wy):
        """Clic con la goma: borra lo que haya bajo el ratón."""
        ref = self.hit_any(wx, wy)
        if ref:
            self.push_undo()
            self.project.delete_item(ref)
            self.sel = None
            self.redraw()
        elif self.hit_xref(wx, wy):                  # la goma también borra una tabla de referencias cruzadas
            self.push_undo()
            self.borra_xref(self.hit_xref(wx, wy))
            self.sel = None
            self.redraw()

    def _mayus_traza(self):
        """Con la herramienta de cable (de líneas) o de formas, Mayús + clic no desplaza la vista: empieza el trazo recto."""
        return not self.sim and ((self.mode == "wire" and self.wire_tool == "1") or self.mode in SHAPE_MODES)

    def _punto_cable(self, sx, sy):
        """Punto al que llega el cable en curso: con Mayús pulsada, sobre la horizontal o la vertical de su origen (tramo recto, sin
        codo), la que más se acerque al ratón."""
        if not getattr(self, "wire_shift", False) or self.wire_start is None or self.wire_tool != "1":
            return sx, sy
        x0, y0 = self.wire_start
        return (sx, y0) if abs(sx - x0) >= abs(sy - y0) else (x0, sy)

    def _clic_cable(self, sx, sy):
        """Clic con la herramienta de cable: empieza o continúa un cable. En los diagramas del programa no deja unir señales normales y
        analógicas ni la salida de un elemento con su propia entrada."""
        if self.wire_start is None:
            if self.project.merge_collinear_wires():     # restos partidos de cables anteriores
                self.sel = None
            if self.project.wire_through((sx, sy)) is not None:   # nudo en un cable
                self.push_undo()
                self.project.split_wire_at((sx, sy))
            self.wire_start = (sx, sy)
            self.wire_n0 = len(self.project.wires)
        elif (sx, sy) != self.wire_start:
            p = (sx, sy)
            on_wire = self.project.wire_through(p, self.wire_n0) is not None
            end = on_wire or p in self.connection_points() or self.project.punto_de_paralelo(p)   # antes de añadir el tramo
            self.push_undo()
            if on_wire:                       # el cable existente se parte en el nudo
                self.project.split_wire_at(p, self.wire_n0)
            antes = len(self.project.wires)
            en_contactos = self.project.es_programa
            habia_mezcla = en_contactos and self.project.redes_analogicas()[1]
            habia_bucle = self.project.kind == "funciones" and self.project.salida_unida_a_su_entrada()
            gr = self.project.kind == "grafcet"                # los enlaces del GRAFCET son líneas finas del color normal del esquema
            self.project.add_wire_path(*self.wire_start, sx, sy,
                                       None if gr else self.wire_color, None if gr else self.wire_width)
            if self.project.kind == "funciones" and not habia_bucle and self.project.salida_unida_a_su_entrada():
                del self.project.wires[antes:]        # la salida de un elemento no se une a su propia entrada
                self.show_tip("No se puede unir la salida de un elemento a su propia entrada")
                self.redraw()
                return
            if en_contactos and not habia_mezcla and self.project.redes_analogicas()[1]:
                del self.project.wires[antes:]        # no se unen señales normales y analógicas
                self.show_tip("No se pueden unir señales normales y analógicas")
                self.redraw()
                return
            # llegar a un punto de conexión o a un cable termina la conexión
            self.wire_start = None if end else (sx, sy)
        self.redraw()

    def _clic_colocar(self, sx, sy):
        """Clic con un componente elegido: lo coloca (con sus acompañantes y, si es del programa, pregunta a qué se asigna)."""
        self.push_undo()
        c = apply_defaults(self.project.add_comp(self.mode, sx, sy, self.ghost_rot,
                                                 flip=self.ghost_flip))
        colocar_acompanantes(self.project, c)          # dispositivo real: con sus contactos
        grafcet.acompanantes_paralelo(self.project, c)  # etapas en paralelo: con dos etapas y su transición de ejemplo
        self._pedir_asignacion(c)
        self.sel = ("comp", c["id"])
        self.redraw()

    def _pedir_asignacion(self, c):
        """Contacto o bobina del programa recién colocado: pregunta a qué entrada o salida del LOGO! se asigna."""
        opciones = self.doc.opciones_programa(c["type"], c)
        if not opciones or c["type"] == "LD_P":
            return
        import dialogs
        elegido = dialogs.ask_choice(self, "Asignar", None, opciones, nombres=self.doc.nombres_asignacion())
        if elegido:
            c["label"] = elegido

    def on_move(self, e):
        wx, wy = self.s2w(e.x, e.y)
        self.mouse_w = (wx, wy)
        self.wire_shift = bool(e.state & 0x0001)
        if self.pan_last:
            self.ox += e.x - self.pan_last[0]
            self.oy += e.y - self.pan_last[1]
            self.pan_last = (e.x, e.y)
            self.redraw()
            return
        if self.sdrag and not self.sim:
            self._shape_drag_move(wx, wy)
            return
        if self.xdrag and not self.sim:
            x = self.xdrag
            c = self.project.comp_by_id(x["id"])
            dx, dy = self.snap(wx) - x["sx"], self.snap(wy) - x["sy"]
            if c and ((dx, dy) != (0, 0) or x["moved"]):
                if not x["moved"]:
                    self.push_undo()
                    x["moved"] = True
                nuevo = [x["off"][0] + dx, x["off"][1] + dy]
                if nuevo == [0, 0]:
                    c.pop("xref_off", None)
                else:
                    c["xref_off"] = nuevo
                self.redraw()
            return
        if self.gdrag and not self.sim:
            g = self.gdrag
            dx, dy = self.snap(wx) - g["sx"], self.snap(wy) - g["sy"]
            if g.get("axis") == "y":          # un cable horizontal solo sube o baja
                dx = 0
            elif g.get("axis") == "x":
                dy = 0
            if (dx, dy) != (0, 0) or g["moved"]:
                if not g["moved"]:
                    self.push_undo()
                    g["moved"] = True
                self.project.apply_group_move(g["snap"], dx, dy)
                self.redraw()
            return
        if self.band and not self.sim:
            self.band[2], self.band[3] = wx, wy
            self.redraw_overlay()
            return
        if self.shape_start and not self.sim:
            self.shape_shift = bool(e.state & 0x0001)
            self.redraw()
            return
        if self.drag and not self.sim:
            cid, ox, oy, moved, snap = self.drag
            c = self.project.comp_by_id(cid)
            nx, ny = self.snap(wx) + ox, self.snap(wy) + oy
            if c and (nx, ny) != (c["x"], c["y"]):
                if not moved:
                    self.push_undo()
                    self.drag[3] = True
                    snap = self.drag[4] = self.project.begin_move(c)
                # los cables unidos al componente lo siguen
                self.project.apply_move(snap, nx, ny, c.get("rot", 0))
                self.redraw()

    def _prune_wires(self):
        """Quita cables de longitud cero (tras mover un grupo) conservando la selección."""
        wires = self.project.wires
        keep = [i for i, w in enumerate(wires) if (w["x1"], w["y1"]) != (w["x2"], w["y2"])]
        if len(keep) == len(wires):
            return
        new = {old: n for n, old in enumerate(keep)}
        items = [(k, new[r]) if k == "wire" else (k, r) for k, r in self.current_items()
                 if k != "wire" or r in new]
        self.project.wires = [wires[i] for i in keep]
        self.set_selection(items)

    # Tk puede entregar cientos de eventos de movimiento por segundo; si cada uno redibuja, se
    # acumulan y el componente va «detrás» del ratón. Se procesa solo el último de cada ráfaga.
    def on_move_event(self, e):
        self._queued_move = (self.on_move, e)
        self._schedule_motion()

    def on_hover_event(self, e):
        self._queued_hover = (self.on_hover, e)
        self._schedule_motion()

    def _schedule_motion(self):
        if self._motion_job is None:
            self._motion_job = self.after(12, self._flush_motion)

    def _flush_motion(self):
        self._motion_job = None
        move, hover = self._queued_move, self._queued_hover
        self._queued_move = self._queued_hover = None
        for item in (move, hover):
            if item:
                item[0](item[1])

    def _flush_now(self):
        """Aplica ya el último movimiento pendiente (antes de soltar o pulsar el ratón)."""
        job = self._motion_job
        if job is not None:
            self.after_cancel(job)
            self._flush_motion()

    DOUBLE_CLICK_MS = 450
    _prot_last = None            # (id, instante, estado previo) del último clic en una protección

    def _protection_press(self, c):
        """Dispositivos de protección en simulación: un clic abre/cierra al instante (el fusible se funde o se repone);
        en los demás, si llega un
        segundo clic seguido sobre el mismo, se deshace el primero y, estando cerrado, se simula
        una sobreintensidad."""
        if c["type"] in DISCONNECTORS or c["type"] in BLOWABLE:
            self.sim.protection_click(c["id"])       # sin doble clic: seccionadores y fusibles
            return
        now = time.monotonic()
        last = self._prot_last
        if last and last[0] == c["id"] and (now - last[1]) * 1000 <= self.DOUBLE_CLICK_MS:
            self._prot_last = None
            self.sim.restore_state(last[2])
            self.sim.protection_trip(c["id"])
            return
        self._prot_last = (c["id"], now, self.sim.save_state())
        self.sim.protection_click(c["id"])

    def on_up(self, e):
        self._flush_now()
        self.pan_last = None
        self.drag = None
        self.xdrag = None
        if self.gdrag:
            moved = self.gdrag["moved"]
            self.gdrag = None
            if moved:
                self._prune_wires()
                self.refresh_panel(force=True)
                self.redraw()
        if self.band:
            x0, y0, x1, y1 = self.band
            self.band = None
            far = abs(e.x - self.band_px[0]) > 4 or abs(e.y - self.band_px[1]) > 4
            if self.mode == "zoom_area" and not self.sim:
                if far:
                    self.zoom_to_rect(x0, y0, x1, y1)
                self.set_mode("select")
                return
            if far and not self.sim:
                found = self.box_items(x0, y0, x1, y1)
                base = self.band_start_sel if (e.state & 0x0004) else []
                self.set_selection(base + found)
            self.redraw()
        if self.sdrag:
            moved = self.sdrag["moved"]
            self.sdrag = None
            if moved:
                self.refresh_panel(force=True)
        if self.shape_start and not self.sim and self.mode in SHAPE_MODES:
            self._finish_shape(e)
        if self.sim and self.sim_pressed is not None:
            wx, wy = self.s2w(e.x, e.y)
            over = self.hit_comp(wx, wy)
            if over and over["id"] == self.sim_pressed:
                self.sim.release(self.sim_pressed)
            else:                                       # soltado fuera: sigue accionado
                self.sim_stuck.add(self.sim_pressed)
            self.sim_pressed = None
            self.redraw()
            self.side_panel.update_sim()

    # ----------------------------------------------------- haces de 3 cables --
    def key_wire(self):
        """Tecla W. Fuera del modo cable lo activa conservando la herramienta, el color y el grosor
        que hubiera; dentro, hace lo que haría un clic en el puntero con la herramienta, el color y el grosor actuales."""
        if self.sim:
            return
        if self.mode != "wire":
            self.set_mode("wire")
            self.refresh_panel(force=True)
            self.redraw()
            return
        if self.cursor_in:
            sx, sy = self.w2s(*self.mouse_w)
            self.on_down(types.SimpleNamespace(x=sx, y=sy, state=0))

    def bundle_colors_for(self, key):
        """Colores de L1, L2 y L3 de una herramienta de haz: los de fase (marrón, negro, gris)."""
        return PHASE_COLORS

    def bundle_colors(self):
        return self.bundle_colors_for(self.wire_tool)

    def set_wire_tool(self, key):
        """Elige la herramienta de cable (uno o haz de 3); termina el haz que hubiera en curso."""
        if self.sim:
            return
        if self.mode != "wire":                   # elegir una herramienta de cable ya activa el modo cable
            self.set_mode("wire")
        elif key == self.wire_tool:
            return
        self.commit_bundle()
        self.wire_tool = key
        if key != "1":                            # los haces de 3 cables llevan el grosor 4
            self.wire_width = WIRE_BUNDLE_WIDTH
        self.hover_pt = None
        self.refresh_panel(force=True)
        self.redraw()

    def _bundle_click(self, sx, sy):
        p = (sx, sy)
        vertical = self.wire_tool[1] == "v"
        if not self.bundle_pts:
            self.bundle_pts = [p]
            self.wire_start = p
            self.wire_n0 = len(self.project.wires)
            self.redraw()
            return
        if p == self.bundle_pts[-1]:
            return
        pts = list(self.bundle_pts)
        add_points(pts, l_path(pts[-1], p, vertical)[1:])
        self.bundle_pts = pts
        self.wire_start = pts[-1]
        ends = [poly[-1] for poly in bundle(pts, self.wire_tool.endswith("s")) if poly]
        conns = self.connection_points()
        if any(e in conns or self.project.wire_through(e, self.wire_n0) is not None for e in ends):
            self.commit_bundle()                  # llegar a un borne o a un cable termina el haz
        else:
            self.redraw()

    def commit_bundle(self):
        """Pasa al esquema los tres cables del haz en curso (si hay recorrido)."""
        pts, self.bundle_pts = self.bundle_pts, []
        self.wire_start = None
        if len(pts) < 2 or self.wire_tool == "1" or self.sim:
            return
        paths = bundle(pts, self.wire_tool.endswith("s"))
        self.push_undo()
        for poly in paths:                        # extremos apoyados en un cable: nudo
            if poly:
                for p in (poly[0], poly[-1]):
                    self.project.split_wire_at(p)
        colors = self.bundle_colors()
        for k, poly in enumerate(paths):
            for a, b in zip(poly, poly[1:]):
                self.project.add_wire(a[0], a[1], b[0], b[1], colors[k], self.wire_width)
        self.redraw()

    def connection_points(self):
        """Puntos donde se puede conectar un cable: bornes y extremos de cables.

        Mientras se dibuja una cadena no cuentan los puntos creados por ella misma."""
        pr = self.project
        pts = set()
        for c in pr.comps:
            pts.update(term_points(c))
            if TYPES[c["type"]].get("paralelo"):
                pts.update(puntos_paralelo(c))              # y los de la doble línea de las etapas en paralelo
        n = len(pr.wires)
        if self.wire_start is not None:
            n = min(self.wire_n0, n)
        for w in pr.wires[:n]:
            pts.add((w["x1"], w["y1"]))
            pts.add((w["x2"], w["y2"]))
        return pts

    def on_hover(self, e):
        self.mouse_w = self.s2w(e.x, e.y)
        self.wire_shift = bool(e.state & 0x0001)
        self.cursor_in = True
        if not self.sim and self.mode == "erase":
            if self.eraser:
                for item, c in zip(self.eraser, self._eraser_coords()):
                    self.cv.coords(item, *c)
            else:
                self.redraw_overlay()
            return
        placing = self.mode not in NON_PLACING and self.mode not in SHAPE_MODES
        hover = None
        if not self.sim and self.mode == "wire":
            p = self._punto_cable(self.snap(self.mouse_w[0]), self.snap(self.mouse_w[1]))
            n = self.wire_n0 if self.wire_start is not None else None
            if p != self.wire_start and (p in self.connection_points()
                                         or self.project.wire_through(p, n) is not None):
                hover = p
        moved_hover = hover != self.hover_pt
        self.hover_pt = hover
        cell = (self.snap(self.mouse_w[0]), self.snap(self.mouse_w[1]))
        moved_cell = cell != getattr(self, "_hover_cell", None)   # la vista previa va a saltos de rejilla
        self._hover_cell = cell
        if moved_cell:
            self.update_guides()            # barato: solo mueve dos líneas
        if not self.sim and (((self.wire_start or placing or self.mode in ("shape_text", "paste"))
                              and moved_cell) or moved_hover):
            self.redraw_overlay()           # solo las vistas previas: la escena no cambia
