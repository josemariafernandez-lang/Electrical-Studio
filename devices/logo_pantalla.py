"""Modelo de la pantalla del LOGO! (16 columnas x 6 filas de caracteres), sin tkinter para poder probarlo.

Al alimentar la CPU se ve la pantalla de fecha y hora (empieza en Dom. 00:00, 2020-03-01 y avanza con el tiempo). Con la tecla
derecha se pasa a la página 1/9, el estado de las entradas (la activa se ve en vídeo inverso); con la izquierda se vuelve.
`pantalla` devuelve (seis textos de 16 caracteres, conjunto de celdas (fila, columna) en vídeo inverso, recuadro o None).
"""
import datetime

COLS, FILAS = 16, 6
N_PAGINAS = 9
PAGINAS = 10                                 # inicio (0) y las nueve páginas 1/9..9/9
DIAS = ("Lun.", "Mar.", "Mié.", "Jue.", "Vie.", "Sáb.", "Dom.")
INICIO = datetime.datetime(2020, 3, 1, 0, 0, 0)
MAX_SALIDAS = 8                              # Q1..Q4 de la CPU más Q5..Q8 del módulo de ampliación
MAX_ENTRADAS = 12                            # se pueden activar hasta I12 (I1..I8 de la CPU más I9..I12 del módulo de ampliación)
N_MEMORIAS = 64                              # M1..M64
N_MOSTRADAS = 24                             # la pantalla muestra I1..I24


def reloj(segundos):
    """Fecha y hora mostradas tras `segundos` desde que arrancó la CPU."""
    return INICIO + datetime.timedelta(seconds=segundos)


def cambia_pagina(pagina, delta):
    return (pagina + delta) % PAGINAS                          # circular: tras la 9/9 vuelve la fecha y hora, y a la izquierda de ésta está la 9/9


def _pon(filas, f, c, texto):
    fila = list(filas[f])
    for k, ch in enumerate(texto):
        if 0 <= c + k < COLS:
            fila[c + k] = ch
    filas[f] = "".join(fila)


def _valores(filas, titulo, primero, valores):
    _pon(filas, 0, 0, "A")
    _pon(filas, 0, 2, titulo)
    for k, v in enumerate(valores):
        _pon(filas, 1 + k, 0, f"{primero + k} : {max(-99999, min(999999, int(v))):06d}")


def pantalla(pagina, entradas, segundos=0.0, salidas=(), ai=(), aq=(), memorias=(), teclas=(), aviso=None):
    """Texto de la pantalla: (seis textos de 16 caracteres, celdas (fila, columna) en vídeo inverso, recuadro (f0, c0, f1, c1) o None).
    Páginas: 0 fecha y hora; 1/9 entradas (I1..I12 activables); 2/9 salidas (Q1..Q8); 3/9 AI1..AI5; 4/9 AI6..AI8; 5/9 AQ1..AQ5;
    6/9 AQ6..AQ8; 7/9 y 8/9 bits de memoria M1..M64; 9/9 teclas de cursor (con ESC). `teclas`: las de cursor pulsadas (C1↑ C2↓ C3→ C4←). `aviso`: las seis líneas del texto de aviso que se muestra."""
    filas = [" " * COLS] * FILAS
    inversos, caja = set(), None
    if aviso is not None:                                          # un texto de aviso activo se ve siempre, en cualquier página
        return [(str(linea) + " " * COLS)[:COLS] for linea in (list(aviso) + [""] * FILAS)[:FILAS]], inversos, caja
    if pagina == 0:
        t = reloj(segundos)
        _pon(filas, 2, (COLS - 13) // 2, f"{DIAS[t.weekday()]}    {t:%H:%M}")
        _pon(filas, 3, (COLS - 10) // 2, f"{t:%Y-%m-%d}")
        return filas, inversos, caja
    _pon(filas, 0, COLS - 5, f"{pagina} /{N_PAGINAS}")
    if pagina in (1, 2):
        _pon(filas, 0, 0, "I" if pagina == 1 else "Q")
        activos, tope = (entradas, MAX_ENTRADAS) if pagina == 1 else (salidas, MAX_SALIDAS)
        for k in range(N_MOSTRADAS):
            fila, col = (1, 6 + k) if k < 9 else (2 + (k - 9) // 10, 5 + (k - 9) % 10)
            _pon(filas, fila, col, str((k + 1) % 10))
            if k < min(len(activos), tope) and activos[k]:
                inversos.add((fila, col))
        _pon(filas, 2, 2, "10+")
        _pon(filas, 3, 2, "20+")
        return filas, inversos, (1, 5, 3, 15)
    if pagina in (3, 4):
        _valores(filas, "I", 1 if pagina == 3 else 6, [(list(ai) + [0] * 8)[k] for k in range(*((0, 5) if pagina == 3 else (5, 8)))])
        return filas, inversos, caja
    if pagina in (5, 6):
        _valores(filas, "Q", 1 if pagina == 5 else 6, [(list(aq) + [0] * 8)[k] for k in range(*((0, 5) if pagina == 5 else (5, 8)))])
        return filas, inversos, caja
    if pagina in (7, 8):
        _pon(filas, 0, 0, "M")
        desde = 0 if pagina == 7 else 49                           # índice del primer bit de la página
        for n in range(desde + 1, (49 if pagina == 7 else N_MEMORIAS) + 1):
            if pagina == 7:
                fila, col = (1, 5 + n) if n < 10 else (2 + (n - 10) // 10, 5 + n % 10)
            else:
                fila, col = 1 + (n - 50) // 10, 5 + n % 10
            _pon(filas, fila, col, str(n % 10))
            if n <= len(memorias) and memorias[n - 1]:
                inversos.add((fila, col))
        for k, e in enumerate(("10+", "20+", "30+", "40+") if pagina == 7 else ("50+", "60+")):
            _pon(filas, 2 + k if pagina == 7 else 1 + k, 2, e)
        return filas, inversos, (1, 5, 5, 15) if pagina == 7 else (1, 5, 2, 15)
    _pon(filas, 0, 0, "ESC+C. .")                                   # 9/9: teclas de cursor
    for car, f, c, nombre in (("▲", 2, 8, "C1↑"), ("◀", 3, 5, "C4←"), ("▶", 3, 11, "C3→"), ("▼", 4, 8, "C2↓")):
        _pon(filas, f, c, car)
        if nombre in teclas:
            inversos.add((f, c))
    return filas, inversos, caja
