"""Dibujo del esquema en el lienzo."""
import math
import zlib
import tkinter as tk
from model import GRID, PAPERS, TYPES, SegmentIndex, shape_bbox, term_points
import cajetin
import estilos
import imagenes
import referencias
import symbols
from dispositivos import datos_acompanantes
from haces import add_points, bundle, l_path
from tema import wire
from consts import WIRE_PE, PE_GREEN, PE_YELLOW, COL_SHEET, COL_GRID, COL_LINE, COL_SEL, COL_PHASE, COL_IDLE, COL_NOTE, COMP_MARGIN, NON_PLACING, SHAPE_MODES
from consts import BLUE, BLUE_GUIDE, RED, SLATE_MID


def draw_pe_line(cv, x1, y1, x2, y2, wl, dash=None):
    """Cable de tierra: verde con trazos amarillos."""
    d = dash or max(2, int(round(10 * wl / 2)))
    cv.create_line(x1, y1, x2, y2, fill=wire(PE_GREEN), width=wl)
    cv.create_line(x1, y1, x2, y2, fill=wire(PE_YELLOW), width=wl, dash=(d, d))


class DrawMixin:
    """Dibujo del esquema en el lienzo."""

    # ---------------------------------------------------------------- dibujo --
    def redraw(self, vista=False):
        """Redibuja la escena. `vista` (desplazamiento y zoom): solo cambia lo que se ve, así que no se refrescan el panel, la barra de
        herramientas ni los nombres de entradas y salidas."""
        if self.sheets_panel is None or self.side_panel is None:
            return
        cv = self.cv
        W, H = cv.winfo_width(), cv.winfo_height()
        key = self._grid_key(W, H)
        if key != getattr(self, "_grid_cache", None):
            cv.delete("all")                      # vista nueva: se rehace también la rejilla
            self._grid_cache = None
        else:
            cv.addtag_all("old")                  # misma vista: la rejilla se conserva
            cv.dtag("grid", "old")
            cv.delete("old")
        if not vista:
            self.doc.sync_io_names()
        self.draw_sheet()
        self.draw_grid(W, H, key)
        pot = (lambda p: self.sim.potential(p, self.cur)) if self.sim else None
        self.draw_scene(pot)
        cv.addtag_all("base")                     # lo anterior es la «escena»; lo siguiente, vistas previas
        self._draw_overlay()
        self._guides = None                       # el redibujado borró las líneas auxiliares
        self.update_guides()
        self.update_scrollbars()
        self.update_cursor()
        if not vista:
            self.update_status()
            self.refresh_panel()
            self.update_toolbar()

    def redraw_overlay(self):
        """Redibuja solo las vistas previas (fantasma, cable en curso, resalte, goma), sin
        tocar la escena. Es lo que se usa al mover el ratón sin cambiar nada del proyecto."""
        if self.sheets_panel is None or self.side_panel is None:
            return
        self.cv.delete("ov")
        self._draw_overlay()
        self.update_cursor()

    @staticmethod
    def _preview_color(col):
        """Color de la vista previa de un cable (el de tierra se avanza en verde)."""
        return PE_GREEN if col == WIRE_PE else (col or COL_SEL)

    def _draw_overlay(self):
        cv = self.cv
        # vistas previas
        mx, my = self.snap(self.mouse_w[0]), self.snap(self.mouse_w[1])
        if not self.sim and self.mode == "wire" and self.wire_start and self.wire_tool == "1":
            mx, my = self._punto_cable(mx, my)
            sx, sy = self.wire_start
            pts = [self.w2s(sx, sy)]
            if sx != mx and sy != my:
                pts.append(self.w2s(mx, sy))
            pts.append(self.w2s(mx, my))
            flat = [v for p in pts for v in p]
            cv.create_line(*flat, fill=wire(self._preview_color(self.wire_color)), dash=(4, 3),
                           width=max(1, int(round(self.wire_width * self.scale))))
        if not self.sim and self.mode == "wire" and self.wire_tool != "1" and self.bundle_pts:
            pts = list(self.bundle_pts)
            add_points(pts, l_path(pts[-1], (mx, my), self.wire_tool[1] == "v")[1:])
            cols = self.bundle_colors()
            for k, poly in enumerate(bundle(pts, self.wire_tool.endswith("s"))):
                if len(poly) >= 2:
                    flat = [v for p in poly for v in self.w2s(*p)]
                    cv.create_line(*flat, fill=wire(self._preview_color(cols[k])), dash=(4, 3),
                                   width=max(1, int(round(self.wire_width * self.scale))))
        if not self.sim and self.mode == "wire" and self.hover_pt:
            hx, hy = self.w2s(*self.hover_pt)
            rr = max(5, 6 * self.scale)
            cv.create_oval(hx - rr, hy - rr, hx + rr, hy + rr, outline=BLUE, width=2)
        if not self.sim and self.mode == "paste" and self.clipboard:
            dx, dy = self.paste_offset()
            for item in self.clipboard:
                kind, d = item["kind"], item["data"]
                if kind == "comp":
                    self.draw_comp(dict(d, x=d["x"] + dx, y=d["y"] + dy, id=-1), ghost=True)
                elif kind == "shape":
                    self.draw_shape(dict(d, x1=d["x1"] + dx, y1=d["y1"] + dy,
                                         x2=d["x2"] + dx, y2=d["y2"] + dy), preview=True)
                else:
                    cv.create_line(*self.w2s(d["x1"] + dx, d["y1"] + dy),
                                   *self.w2s(d["x2"] + dx, d["y2"] + dy), fill=COL_SEL,
                                   dash=(4, 3), width=max(1, int(round(d.get("width", 2) * self.scale))))
        elif not self.sim and self.mode in SHAPE_MODES:
            if self.mode == "shape_text":        # vista previa del texto bajo el ratón
                self.draw_shape(dict(kind="text", x1=mx, y1=my, x2=mx, y2=my,
                                     text=self.text_value or "Texto", size=self.text_size,
                                     **self.styles["text"]), preview=True)
            if self.shape_start:
                kind = SHAPE_MODES[self.mode]
                ex, ey = self._shape_end(kind, self.shape_start, mx, my, self.shape_shift)
                self.draw_shape(dict(kind=kind, x1=self.shape_start[0], y1=self.shape_start[1],
                                     x2=ex, y2=ey, text="", size=14, **self.styles[kind]),
                                preview=True)
        elif not self.sim and self.mode not in NON_PLACING:
            ghost = dict(type=self.mode, x=mx, y=my, rot=self.ghost_rot,
                         flip=self.ghost_flip,
                         label=TYPES[self.mode]["default_label"], delay=5.0, id=-1)
            self.draw_comp(ghost, ghost=True)
            for aux in datos_acompanantes(ghost):      # dispositivo real: también sus contactos
                self.draw_comp(dict(aux, id=-1, delay=5.0), ghost=True)
        if not self.sim and self.band:
            x1, y1 = self.w2s(self.band[0], self.band[1])
            x2, y2 = self.w2s(self.band[2], self.band[3])
            cv.create_rectangle(x1, y1, x2, y2, outline=COL_SEL, dash=(4, 3))
        self.eraser = []
        if not self.sim and self.mode == "erase":
            self.eraser = self._draw_eraser()
        cv.addtag_all("ov")                       # marca las vistas previas para poder borrarlas solas
        cv.dtag("base", "ov")
        cv.dtag("guide", "ov")                    # las líneas auxiliares se mueven aparte

    def update_guides(self):
        """Líneas auxiliares del cursor: dos líneas que se crean una vez y después solo se
        mueven (coords), sin redibujar nada más. Es lo que las hace fluidas."""
        cv = self.cv
        ids = self._guides
        if not (self.show_guides.get() and self.cursor_in and not self.sim):
            if ids:
                cv.delete("guide")
                self._guides = None
            return
        W, H = cv.winfo_width(), cv.winfo_height()
        gx, gy = self.w2s(self.snap(self.mouse_w[0]), self.snap(self.mouse_w[1]))
        if ids:
            cv.coords(ids[0], gx, 0, gx, H)
            cv.coords(ids[1], 0, gy, W, gy)
        else:
            self._guides = (
                cv.create_line(gx, 0, gx, H, fill=BLUE_GUIDE, tags="guide"),
                cv.create_line(0, gy, W, gy, fill=BLUE_GUIDE, tags="guide"))

    def _eraser_coords(self):
        x, y = self.w2s(*self.mouse_w)
        r = 7
        return [(x - r, y - r, x + r, y + r), (x - r, y + r, x + r, y - r)]

    def _draw_eraser(self):
        return [self.cv.create_line(*c, fill=RED, width=3, capstyle="round")
                for c in self._eraser_coords()]

    def update_cursor(self):
        """Cruz al dibujar cables o anotaciones; flecha en el resto."""
        if not self.sim and self.mode == "erase":
            want = "none"                 # se dibuja una cruz roja propia
        elif not self.sim and (self.mode in ("wire", "zoom_area") or self.mode in SHAPE_MODES):
            want = "crosshair"
        else:
            want = "arrow"
        if want != self._cursor:
            self._cursor = want
            self.cv.config(cursor=want)

    def set_wire_style(self, index, **style):
        """Cambia color o grosor de un cable existente (None quita el color propio)."""
        if self.sim or not (0 <= index < len(self.project.wires)):
            return
        self.push_undo()
        w = self.project.wires[index]
        for k, v in style.items():
            if v is None:
                w.pop(k, None)
            else:
                w[k] = v
        self.redraw()
        self.refresh_panel(force=True)            # que el color y el grosor elegidos se vean marcados

    def draw_scene(self, pot):
        """Dibuja el contenido de la hoja (sin cuadrícula ni vistas previas)."""
        cv = self.cv
        pr = self.project
        vis = self._visible_world()               # solo se dibuja lo que cae en pantalla
        # puntos de unión (3 o más conexiones)
        degree = {}
        for w in pr.wires:
            for p in ((w["x1"], w["y1"]), (w["x2"], w["y2"])):
                degree[p] = degree.get(p, 0) + 1
        for c in pr.comps:
            for p in term_points(c):
                degree[p] = degree.get(p, 0) + 1
        index = SegmentIndex([((w["x1"], w["y1"]), (w["x2"], w["y2"])) for w in pr.wires])
        for p in degree:                          # un punto apoyado en mitad de un cable también cuenta
            degree[p] += len(index.through(p))

        self.draw_titleblock()
        for s in pr.shapes:                       # anotaciones al fondo, bajo los cables
            self.draw_shape(s, selected=self.is_selected(("shape", s["id"])))

        analogicos = pr.redes_analogicas()[0] if pr.es_programa else ()    # señales analógicas: cable grueso
        for i, w in enumerate(pr.wires):
            if vis and (max(w["x1"], w["x2"]) < vis[0] - 4 or min(w["x1"], w["x2"]) > vis[2] + 4
                        or max(w["y1"], w["y2"]) < vis[1] - 4 or min(w["y1"], w["y2"]) > vis[3] + 4):
                continue
            col = w.get("color") or COL_LINE
            if col == WIRE_PE and not self.is_selected(("wire", i)):       # tierra: verde con rayas amarillas
                x1, y1 = self.w2s(w["x1"], w["y1"])
                x2, y2 = self.w2s(w["x2"], w["y2"])
                wl = max(1, int(round(w.get("width", 2) * self.scale)))
                draw_pe_line(cv, x1, y1, x2, y2, wl, max(2, int(round(10 * self.scale))))
                continue
            if pot:
                col = self.pot_color(pot((w["x1"], w["y1"])))
            if self.is_selected(("wire", i)):
                col = COL_SEL
            x1, y1 = self.w2s(w["x1"], w["y1"])
            x2, y2 = self.w2s(w["x2"], w["y2"])
            wl = max(1, int(round(w.get("width", 2) * self.scale)))
            if (w["x1"], w["y1"]) in analogicos:
                wl *= 3
            cv.create_line(x1, y1, x2, y2,
                           fill=col if col == COL_SEL else wire(col), width=wl)
        r = 3 * self.scale + 1
        for p, d in degree.items():
            if d >= 3 and not (vis and not (vis[0] <= p[0] <= vis[2] and vis[1] <= p[1] <= vis[3])):
                x, y = self.w2s(*p)
                col = COL_LINE
                if pot:
                    col = self.pot_color(pot(p))
                cv.create_oval(x - r, y - r, x + r, y + r, fill=wire(col), outline=wire(col))

        shown = [c for c in pr.comps
                 if not vis or (vis[0] - COMP_MARGIN <= c["x"] <= vis[2] + COMP_MARGIN
                                and vis[1] - COMP_MARGIN <= c["y"] <= vis[3] + COMP_MARGIN)]
        for c in shown:
            self.draw_comp(c, selected=self.is_selected(("comp", c["id"])))
        if self.show_conns.get():                 # circulito azul en cada terminal
            r = max(2.5, 3 * self.scale)
            for c in shown:
                for p in term_points(c):
                    x, y = self.w2s(*p)
                    cv.create_oval(x - r, y - r, x + r, y + r, fill=BLUE, outline=BLUE)

    def _visible_world(self):
        """Rectángulo del esquema que se ve en el lienzo (None si no se puede saber, p. ej. al
        exportar, que dibuja sobre un registro y no sobre la ventana)."""
        size = getattr(self.cv, "winfo_width", None)
        if size is None:
            return None
        W, H = self.cv.winfo_width(), self.cv.winfo_height()
        if W < 50 or H < 50:
            return None
        x0, y0 = self.s2w(0, 0)
        x1, y1 = self.s2w(W, H)
        return (x0, y0, x1, y1)

    def draw_titleblock(self):
        """Marco con letras y números y cajetín de la hoja, si lo tiene activado."""
        pr = self.project
        if not pr.titleblock:
            return
        sw, sh = self.sheet_size()
        ncols, nrows = PAPERS[pr.paper]["refs"]
        lines, texts = cajetin.build(sw, sh, ncols, nrows, self.doc.info, pr.name,
                                     self.doc.numero_hoja(pr), len(self.doc.hojas_del_indice()))
        cv = self.cv
        for x1, y1, x2, y2, wd in lines:
            cv.create_line(*self.w2s(x1, y1), *self.w2s(x2, y2), fill=COL_LINE,
                           width=max(1, int(round(wd * self.scale))))
        for x, y, text, anchor, size, _bold in texts:
            px = max(5, int(round(size * self.scale)))
            cv.create_text(*self.w2s(x, y), text=text, anchor=anchor, fill=COL_LINE,
                           font=("Segoe UI", -px))

    def set_simular(self, on):
        """Marca o desmarca «Simular hoja» en la hoja activa (diagrama de contactos o de funciones)."""
        if self.sim or bool(on) == self.project.simular:
            return
        self.push_undo()
        self.project.simular = bool(on)
        self.redraw()

    def set_referencias(self, on):
        """Habilita o quita las referencias cruzadas de la hoja activa: al habilitarlas se calculan."""
        if self.sim or bool(on) == self.project.referencias:
            return
        self.push_undo()
        self.project.referencias = bool(on)
        referencias.calcula(self.doc)
        self.sheets_panel.refresh()
        self.redraw()

    def set_titleblock(self, on):
        """Activa o quita el cajetín de la hoja activa."""
        if self.sim or bool(on) == self.project.titleblock:
            return
        self.push_undo()
        self.project.titleblock = bool(on)
        self.redraw()

    def set_en_indice(self, on):
        """Incluye o quita la hoja activa del índice del proyecto: cambia la numeración («Hoja x de X») de todas las hojas."""
        if self.sim or bool(on) == self.project.en_indice:
            return
        self.push_undo()
        self.project.en_indice = bool(on)
        referencias.calcula(self.doc)
        self.sheets_panel.refresh()
        self.redraw()

    def set_info(self, changes):
        """Cambia datos del proyecto (título, empresa, autor...) que rellenan el cajetín."""
        if self.sim:
            return
        changes = {k: v for k, v in changes.items() if self.doc.info.get(k) != v}
        if not changes:
            return
        self.push_undo()
        self.doc.info.update(changes)
        self.redraw()

    def draw_sheet(self):
        """El papel: rectángulo blanco con sombra sobre la mesa de trabajo."""
        sw, sh = self.sheet_size()
        x0, y0 = self.w2s(0, 0)
        x1, y1 = self.w2s(sw, sh)
        self.cv.create_rectangle(x0 + 4, y0 + 4, x1 + 4, y1 + 4, fill="#90a4ae", outline="")
        self.cv.create_rectangle(x0, y0, x1, y1, fill=COL_SHEET, outline=SLATE_MID, width=1)

    def _grid_key(self, W, H):
        if self.scale < 0.5 or not self.show_grid.get():
            return None
        return (self.ox, self.oy, self.scale, W, H, self.project.paper, self.cv.dark)

    def draw_grid(self, W, H, key):
        """La rejilla son miles de elementos: se dibuja una vez y se reutiliza mientras la vista no cambie."""
        if key is None:
            return
        if key == getattr(self, "_grid_cache", None):
            self.cv.tag_raise("grid")             # por encima de la hoja, debajo del resto
            return
        self._grid_cache = key
        cols, rows = PAPERS[self.project.paper]["cells"]
        step = GRID * self.scale
        i0 = max(0, int(math.ceil(-self.ox / step)))
        i1 = min(cols, int(math.floor((W - self.ox) / step)))
        j0 = max(0, int(math.ceil(-self.oy / step)))
        j1 = min(rows, int(math.floor((H - self.oy) / step)))
        if i1 < i0 or j1 < j0:
            return
        if not self._draw_grid_image(i0, i1, j0, j1, step):
            for i in range(i0, i1 + 1):                   # alternativa: un elemento por punto
                x = self.ox + i * step
                for j in range(j0, j1 + 1):
                    y = self.oy + j * step
                    self.cv.create_rectangle(x, y, x + 1, y + 1, fill=COL_GRID,
                                             outline=COL_GRID, tags="grid")

    def _draw_grid_image(self, i0, i1, j0, j1, step):
        """La rejilla como una sola imagen (con transparencia) en vez de miles de elementos.

        Cada vez que se mueve una línea auxiliar Tk repinta todo el lienzo; con la rejilla
        hecha de ~5000 rectángulos eso era lo que ralentizaba el cursor."""
        try:
            gw = int(round((i1 - i0) * step)) + 1
            gh = int(round((j1 - j0) * step)) + 1
            row = tk.PhotoImage(master=self.cv, width=gw, height=1)
            for i in range(i0, i1 + 1):
                x = int(round((i - i0) * step))
                row.put(self.cv.col(COL_GRID), to=(x, 0, x + 1, 1))
            img = tk.PhotoImage(master=self.cv, width=gw, height=gh)
            for j in range(j0, j1 + 1):
                y = int(round((j - j0) * step))
                img.tk.call(img, "copy", row, "-to", 0, y, gw, y + 1)
            self._grid_img = img                          # (si no, Tk la libera)
            self.cv.create_image(int(round(self.ox + i0 * step)), int(round(self.oy + j0 * step)),
                                 image=img, anchor="nw", tags="grid")
            return True
        except Exception:
            self.cv.delete("grid")
            return False

    @staticmethod
    def pot_color(p):
        return COL_PHASE.get(p, COL_IDLE)

    def draw_shape(self, s, selected=False, preview=False):
        """Dibuja una anotación (texto, línea, rectángulo o círculo)."""
        cv = self.cv
        col = s.get("color") or COL_NOTE
        lw = max(1, int(round(s.get("width", 2) * self.scale)))
        fill = s.get("fill") or ""
        dash = (4, 3) if preview else None
        if s.get("dashed") and s["kind"] in ("line", "rect", "circle") and not preview:
            dash = (3 * lw + 3, 2 * lw + 2)             # borde discontinuo
        x1, y1 = self.w2s(s["x1"], s["y1"])
        x2, y2 = self.w2s(s["x2"], s["y2"])
        kind = s["kind"]
        if kind == "image":
            self._draw_image(s, x1, y1, x2, y2, preview)
        elif kind == "line":
            cv.create_line(x1, y1, x2, y2, fill=col, width=lw, dash=dash)
        elif kind == "rect":
            cv.create_rectangle(x1, y1, x2, y2, outline=col, fill=fill, width=lw, dash=dash)
        elif kind == "circle":
            cv.create_oval(x1, y1, x2, y2, outline=col, fill=fill, width=lw, dash=dash)
        else:
            self._draw_text(s, col)
        if selected and not preview:
            if kind == "text":
                bx0, by0, bx1, by1 = shape_bbox(s)
                a0, b0 = self.w2s(bx0 - 3, by0 - 2)
                a1, b1 = self.w2s(bx1 + 3, by1 + 2)
                cv.create_rectangle(a0, b0, a1, b1, outline=COL_SEL, dash=(3, 3))
                hx, hy = self.w2s(bx1 + 3, (by0 + by1) / 2)       # asa para fijar el ancho de la caja
                cv.create_rectangle(hx - 4, hy - 4, hx + 4, hy + 4,
                                    fill="white", outline=COL_SEL, width=1)
            else:                                  # asas para cambiar el tamaño
                if kind == "image":
                    cv.create_rectangle(x1, y1, x2, y2, outline=COL_SEL, dash=(3, 3))
                for hx, hy in ((x1, y1), (x2, y2)):
                    cv.create_rectangle(hx - 4, hy - 4, hx + 4, hy + 4,
                                        fill="white", outline=COL_SEL, width=1)

    def _draw_text(self, s, col):
        """Texto de una anotación, línea a línea: alineado a izquierda, centro, derecha o
        justificado dentro de su caja (que es el ancho del texto si no se ha fijado otro)."""
        cv = self.cv
        lay = estilos.layout_text(s)
        px = max(6, int(s.get("size", 14) * self.scale))
        font = estilos.font_spec(s, px)
        left = s["x1"]
        top = s["y1"] - lay["lh"] / 2
        align = lay["align"]
        sw = self.cv.winfo_width() if hasattr(self.cv, "winfo_width") else 0
        sh = self.cv.winfo_height() if hasattr(self.cv, "winfo_height") else 0
        lh_px = lay["lh"] * self.scale
        exp = hasattr(cv, "create_rgba")                 # exportación: la letra del PDF puede ser más ancha
        for i, (text, width, wrapped) in enumerate(lay["lines"]):
            y = self.w2s(left, top + (i + 0.5) * lay["lh"])[1]
            if sh and (y + lh_px < 0 or y - lh_px > sh):
                continue                                 # línea fuera de la vista: no se dibuja
            ws = lay["words"][i]
            xw = dict(width=width * self.scale) if exp else {}
            if align == "justify" and wrapped and ws and len(ws) > 1:
                gap = (lay["w"] - sum(ws)) / (len(ws) - 1)
                x = left
                for w, wd in zip(text.split(" "), ws):
                    sx = self.w2s(x, 0)[0]
                    if not sw or -wd * self.scale <= sx <= sw:
                        cv.create_text(sx, y, text=w, anchor="w", fill=col, font=font,
                                       **(dict(width=wd * self.scale) if exp else {}))
                    x += wd + gap
                continue
            if align == "center":
                cv.create_text(self.w2s(left + lay["w"] / 2, 0)[0], y, text=text,
                               anchor="center", fill=col, font=font, **xw)
            elif align == "right":
                cv.create_text(self.w2s(left + lay["w"], 0)[0], y, text=text, anchor="e",
                               fill=col, font=font, **xw)
            else:
                cv.create_text(self.w2s(left, 0)[0], y, text=text, anchor="w", fill=col,
                               font=font, **xw)

    def _draw_image(self, s, x1, y1, x2, y2, preview=False):
        """Imagen incrustada (PNG con su transparencia, o SVG ya convertido)."""
        if not s.get("img"):
            return
        cv = self.cv
        xa, xb = min(x1, x2), max(x1, x2)
        ya, yb = min(y1, y2), max(y1, y2)
        if hasattr(cv, "create_rgba"):             # exportación a PDF / PNG
            try:
                w, h, rgba, _ = imagenes.decoded(s["img"])
            except (ValueError, zlib.error):
                return
            cv.create_rgba(xa, ya, xb, yb, (w, h, rgba))
            return
        nw, nh = int(round(xb - xa)), int(round(yb - ya))
        if nw < 2 or nh < 2:
            return
        if xb < 0 or yb < 0 or xa > cv.winfo_width() or ya > cv.winfo_height():
            return                                  # fuera de la vista: no se prepara
        zoom = 1
        while nw * nh > 2_500_000 and zoom < 8:    # muy ampliada: se hace pequeña y Tk la agranda
            zoom += 1
            nw, nh = max(1, int(round((xb - xa) / zoom))), max(1, int(round((yb - ya) / zoom)))
        key = (hash(s["img"]), nw, nh, zoom)
        cache = self.__dict__.setdefault("_img_cache", {})
        img = cache.get(key)
        if img is None:
            try:
                data = imagenes.tk_png_b64(s["img"], nw, nh)
                img = tk.PhotoImage(data=data, format="png")
                if zoom > 1:
                    img = img.zoom(zoom, zoom)
            except (ValueError, zlib.error, tk.TclError):
                cv.create_rectangle(xa, ya, xb, yb, outline=RED, dash=(4, 3))
                cv.create_line(xa, ya, xb, yb, fill=RED)
                cv.create_line(xa, yb, xb, ya, fill=RED)
                return
            if len(cache) >= 24:
                cache.pop(next(iter(cache)))
            cache[key] = img
        cv.create_image(xa, ya, image=img, anchor="nw")
        if preview:
            cv.create_rectangle(xa, ya, xb, yb, outline=COL_SEL, dash=(4, 3))

    def draw_comp(self, c, selected=False, ghost=False):
        symbols.draw_component(
            self.cv, c, w2s=self.w2s, scale=self.scale, sim=self.sim, cur=self.cur,
            pot_color=self.pot_color, selected=selected, ghost=ghost,
            base=COL_SEL if (selected or ghost) else COL_LINE, sel_color=COL_SEL)
        if not ghost and not self.sim and self.sel == ("xref", c.get("id")):          # la tabla de referencias seleccionada: recuadro de puntos
            caja = symbols.xref_caja(c)
            if caja:
                x0, y0 = self.w2s(caja[0] - 6, caja[1] - 2)
                x1, y1 = self.w2s(caja[2] + 6, caja[3] + 2)
                self.cv.create_rectangle(x0, y0, x1, y1, outline=COL_SEL, dash=(3, 3))
