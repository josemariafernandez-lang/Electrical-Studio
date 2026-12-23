"""Pantalla de 16 x 6 caracteres del frontal del LOGO! dibujada en un Canvas de tkinter, solo con lo que ha cambiado desde el último dibujo.

Cada fila es una parte (con su texto y sus casillas en vídeo inverso como firma), y el recuadro de la tabla y la retroiluminación, otras: en
cada refresco solo se borra y se vuelve a dibujar la parte cuya firma ha cambiado. Con la pantalla quieta (lo normal) no se toca el canvas.
"""
COLS, FILAS = 16, 6
FLECHAS = "▲◀▶▼"


class Lcd:
    """`rect` = (x0, y0, x1, y1) de la pantalla en píxeles de canvas; `colores` = dict con `texto` e `inverso` (el del texto sobre fondo negro);
    `fuente`: la de los caracteres; `radio`: mitad del lado de las flechas."""

    def __init__(self, cv, rect, colores, fuente, radio=12):
        self.cv, self.rect, self.col, self.fuente, self.radio = cv, rect, colores, fuente, radio
        self.cache = {}                                  # parte -> firma de lo que está dibujado
        self.cw, self.ch = (rect[2] - rect[0]) / COLS, (rect[3] - rect[1]) / FILAS

    def limpia(self):
        """Borra la pantalla (sin alimentar)."""
        if self.cache:
            self.cv.delete("lcd")
            self.cache.clear()

    def _parte(self, nombre, firma, dibuja):
        """Redibuja `nombre` si su firma ha cambiado; devuelve True si lo hizo."""
        if nombre in self.cache and self.cache[nombre] == firma:
            return False
        self.cv.delete(nombre)
        self.cache[nombre] = firma
        dibuja()
        return True

    def dibuja(self, fondo, filas, inversos, caja):
        """`fondo`: color de la retroiluminación o None; `filas`, `inversos` y `caja`: lo que devuelve `logo_pantalla.pantalla`."""
        x0, y0, x1, y1 = self.rect
        if self._parte("lcd_fondo", fondo, lambda: fondo and self.cv.create_rectangle(x0, y0, x1, y1, fill=fondo, outline="", tags=("lcd", "lcd_fondo"))):
            if fondo:                                    # el fondo nuevo tapa lo que había: hay que repintar encima
                for nombre in [n for n in self.cache if n != "lcd_fondo"]:
                    self.cv.delete(nombre)
                    del self.cache[nombre]
        self._parte("lcd_caja", caja, lambda: caja and self._caja(caja))
        for f, texto in enumerate(filas):
            cols = frozenset(c for (ff, c) in inversos if ff == f)
            self._parte(f"lcd_f{f}", (texto, cols), lambda f=f, texto=texto, cols=cols: self._fila(f, texto, cols))

    def _caja(self, caja):
        f0, c0, f1, c1 = caja
        x0, y0, cw, ch = self.rect[0], self.rect[1], self.cw, self.ch
        self.cv.create_rectangle(x0 + c0 * cw + 2, y0 + f0 * ch + 3, x0 + (c1 + 1) * cw - 2, y0 + (f1 + 1) * ch - 3,
                                 outline=self.col["texto"], width=2, tags=("lcd", "lcd_caja"))

    def _fila(self, f, texto, inversas):
        cv, cw, ch = self.cv, self.cw, self.ch
        etiquetas = ("lcd", f"lcd_f{f}")
        for c, car in enumerate(texto):
            inv = c in inversas
            if car == " " and not inv:
                continue
            x0, y0 = self.rect[0] + c * cw, self.rect[1] + f * ch
            color = self.col["inverso"] if inv else self.col["texto"]
            if inv:
                cv.create_rectangle(x0, y0 + 4, x0 + cw, y0 + ch - 4, fill=self.col["texto"], outline="", tags=etiquetas)
            if car in FLECHAS:                           # flechas de la página 9/9: triángulos
                cx, cy, r = x0 + cw / 2, y0 + ch / 2, self.radio
                pts = {"▲": ((cx, cy - r), (cx - r, cy + r), (cx + r, cy + r)), "▼": ((cx, cy + r), (cx - r, cy - r), (cx + r, cy - r)),
                       "◀": ((cx - r, cy), (cx + r, cy - r), (cx + r, cy + r)), "▶": ((cx + r, cy), (cx - r, cy - r), (cx - r, cy + r))}[car]
                cv.create_polygon(*[v for pt in pts for v in pt], fill=color, tags=etiquetas)
            elif car != " ":
                cv.create_text(x0 + cw / 2, y0 + ch / 2, text=car, fill=color, font=self.fuente, tags=etiquetas)
