"""Vista del lienzo: coordenadas, zoom, desplazamiento y barras de scroll."""
from model import GRID, PAPERS, TYPES, box_center, box_de, shape_bbox
from consts import DEFAULT_VIEW


class ViewMixin:
    """Vista del lienzo: coordenadas, zoom, desplazamiento y barras de scroll."""

    # ---------------------------------------------------------- coordenadas --
    def w2s(self, x, y):
        return x * self.scale + self.ox, y * self.scale + self.oy

    def s2w(self, x, y):
        return (x - self.ox) / self.scale, (y - self.oy) / self.scale

    @staticmethod
    def snap(v):
        return int(round(v / GRID)) * GRID

    def zoom_at(self, sx, sy, factor, vista=False):
        new = max(0.25, min(4.0, self.scale * factor))
        factor = new / self.scale
        self.ox = sx - (sx - self.ox) * factor
        self.oy = sy - (sy - self.oy) * factor
        self.scale = new
        self.redraw(vista=vista)

    def zoom_in(self):
        self.zoom_at(self.cv.winfo_width() / 2, self.cv.winfo_height() / 2, 1.25)

    def zoom_out(self):
        self.zoom_at(self.cv.winfo_width() / 2, self.cv.winfo_height() / 2, 1 / 1.25)

    def sheet_size(self, pr=None):
        """Tamaño de la hoja en unidades del esquema (ancho, alto)."""
        cols, rows = PAPERS[(pr or self.project).paper]["cells"]
        return cols * GRID, rows * GRID

    def on_cv_configure(self, e=None):
        """Redibuja; mientras arranca la ventana (se maximiza) ajusta la hoja al lienzo."""
        if self._first_fit:
            if self._fit_job:
                self.after_cancel(self._fit_job)
            self._fit_job = self.after(250, self._finish_first_fit)
        self.redraw()

    def _finish_first_fit(self):
        self._first_fit, self._fit_job = False, None
        self.zoom_fit()

    def zoom_fit(self):
        """Ajusta la vista a la hoja (y a lo que se salga de ella)."""
        sw, sh = self.sheet_size()
        cx, cy = self.content_bounds()
        xs, ys = [0, sw] + cx, [0, sh] + cy
        W, H = self.cv.winfo_width(), self.cv.winfo_height()
        if W < 50 or H < 50:
            self.scale, self.ox, self.oy = DEFAULT_VIEW
        else:
            x0, x1 = min(xs) - 20, max(xs) + 20
            y0, y1 = min(ys) - 20, max(ys) + 20
            s = max(0.25, min(1.5, W / (x1 - x0), H / (y1 - y0)))
            self.scale = s
            self.ox = (W - (x1 - x0) * s) / 2 - x0 * s
            self.oy = (H - (y1 - y0) * s) / 2 - y0 * s
        self.redraw()

    def zoom_to_rect(self, x0, y0, x1, y1):
        """Ajusta la vista para que el rectángulo (en coordenadas del esquema) llene el lienzo."""
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        W, H = self.cv.winfo_width(), self.cv.winfo_height()
        if W < 50 or H < 50 or x1 - x0 < 1 or y1 - y0 < 1:
            return
        s = max(0.25, min(4.0, W / (x1 - x0), H / (y1 - y0)))
        self.scale = s
        self.ox = (W - (x1 - x0) * s) / 2 - x0 * s
        self.oy = (H - (y1 - y0) * s) / 2 - y0 * s
        self.redraw()

    def set_paper(self, key):
        """Cambia el tamaño de la hoja activa (A4 o A3 horizontal)."""
        if self.sim or key not in PAPERS or key == self.project.paper:
            return
        self.push_undo()
        self.project.paper = key
        self.zoom_fit()
        self.refresh_panel(force=True)

    def on_wheel(self, e, direction=None):
        """Rueda: desplaza en vertical; Mayús + rueda en horizontal; Ctrl + rueda: zoom. Los eventos se acumulan y se aplican de una vez
        cuando el programa queda libre (`_aplica_rueda`), para que una rueda rápida no encole un redibujado por cada paso."""
        if direction is None:
            direction = 1 if e.delta > 0 else -1
            steps = max(1, abs(e.delta) // 120)
        else:
            steps = 1
        r = self.__dict__.setdefault("_rueda", {"dx": 0, "dy": 0, "zoom": 1.0, "pos": (0, 0), "job": None})
        if e.state & 0x0004:                          # Ctrl
            r["zoom"] *= 1.1 ** direction
            r["pos"] = (e.x, e.y)
        elif e.state & 0x0001:                        # Mayús
            r["dx"] += 70 * steps * direction
        else:
            r["dy"] += 70 * steps * direction
        if r["job"] is None:
            r["job"] = self.after_idle(self._aplica_rueda)

    def _aplica_rueda(self):
        """Aplica lo acumulado de la rueda (zoom, desplazamiento) con un solo redibujado de la vista."""
        r = self._rueda
        r["job"] = None
        zoom, dx, dy = r["zoom"], r["dx"], r["dy"]
        r.update(zoom=1.0, dx=0, dy=0)
        if zoom != 1.0:
            self.zoom_at(*r["pos"], zoom, vista=True)
        if dx or dy:
            self.ox += dx
            self.oy += dy
            self.clamp_view()
            self.redraw(vista=True)

    # ------------------------------------------------ barras de desplazamiento --
    def content_bounds(self):
        """Coordenadas (x, y) de lo dibujado en la hoja, para ajustar y desplazar."""
        pr = self.project
        xs, ys = [], []
        for c in pr.comps:
            bw, bh = box_de(c)
            if c.get("rot", 0) % 2:
                bw, bh = bh, bw
            cx, cy = box_center(c)
            xs += [cx - bw, cx + bw + 50]                # +50: espacio para la etiqueta
            ys += [cy - bh - 12, cy + bh + 12]
        for w in pr.wires:
            xs += [w["x1"], w["x2"]]
            ys += [w["y1"], w["y2"]]
        for s in pr.shapes:
            x0, y0, x1, y1 = shape_bbox(s)
            xs += [x0, x1]
            ys += [y0, y1]
        return xs, ys

    def scroll_extent(self):
        """Zona desplazable (x0, x1, y0, y1) en unidades del esquema: la hoja, lo que se
        salga de ella y un margen."""
        sw, sh = self.sheet_size()
        xs, ys = self.content_bounds()
        xs, ys = xs + [0, sw], ys + [0, sh]
        pad = 80
        return min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad

    def _view_box(self):
        W, H = self.cv.winfo_width(), self.cv.winfo_height()
        return (-self.ox / self.scale, (W - self.ox) / self.scale,
                -self.oy / self.scale, (H - self.oy) / self.scale)

    def clamp_view(self):
        """Mantiene la vista dentro de la zona desplazable (si cabe en ella)."""
        ex0, ex1, ey0, ey1 = self.scroll_extent()
        vx0, vx1, vy0, vy1 = self._view_box()
        if ex1 - ex0 > vx1 - vx0:
            left = max(ex0, min(vx0, ex1 - (vx1 - vx0)))
            self.ox = -left * self.scale
        if ey1 - ey0 > vy1 - vy0:
            top = max(ey0, min(vy0, ey1 - (vy1 - vy0)))
            self.oy = -top * self.scale

    def update_scrollbars(self):
        ex0, ex1, ey0, ey1 = self.scroll_extent()
        vx0, vx1, vy0, vy1 = self._view_box()
        for bar, (e0, e1, v0, v1) in ((self.hbar, (ex0, ex1, vx0, vx1)),
                                      (self.vbar, (ey0, ey1, vy0, vy1))):
            u0, u1 = min(e0, v0), max(e1, v1)
            bar.set((v0 - u0) / (u1 - u0), (v1 - u0) / (u1 - u0))

    def on_scrollbar(self, axis, *args):
        """Orden de una barra de desplazamiento: moveto f | scroll n units/pages."""
        ex0, ex1, ey0, ey1 = self.scroll_extent()
        vx0, vx1, vy0, vy1 = self._view_box()
        e0, e1, v0, v1 = (ex0, ex1, vx0, vx1) if axis == "x" else (ey0, ey1, vy0, vy1)
        u0, u1 = min(e0, v0), max(e1, v1)
        if args and args[0] == "moveto":
            start = u0 + float(args[1]) * (u1 - u0)
        elif args and args[0] == "scroll":
            n = int(args[1])
            step = (v1 - v0) * 0.9 if args[2] == "pages" else 60 / self.scale
            start = v0 + n * step
        else:
            return
        if axis == "x":
            self.ox = -start * self.scale
        else:
            self.oy = -start * self.scale
        self.clamp_view()
        self.redraw()

    def on_pan_start(self, e):
        self.pan_last = (e.x, e.y)

    def on_pan_move(self, e):
        if self.pan_last:
            self.ox += e.x - self.pan_last[0]
            self.oy += e.y - self.pan_last[1]
            self.pan_last = (e.x, e.y)
            self.redraw()

    def _save_view(self):
        self.project.view = (self.scale, self.ox, self.oy)

    def _load_view(self):
        if self.project.view:
            self.scale, self.ox, self.oy = self.project.view
        else:                                  # hoja sin vista guardada: se ve entera
            self.scale, self.ox, self.oy = DEFAULT_VIEW
            self.zoom_fit()
        self._ajusta_hoja_programa()
        if getattr(self, "show_grid", None) is not None:       # la opción del menú refleja la cuadrícula de esta hoja
            self.show_grid.set(self.project.grid if self.project.grid is not None else self._grid_global)
