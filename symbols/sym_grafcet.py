"""Símbolos GRAFCET: etapas (con su número), transiciones (con su condición) y acciones (asignadas a una salida o a un temporizador)."""
import grafcet
from consts import RED
from .symcore import TEXT_PX, symbol

_FONDO = "#d0d0d0"        # relleno gris de una etapa o acción activa al simular (con el borde rojo)
LADO = 20                 # medio lado del cuadrado de una etapa


def _activo(p):
    """Simulando: ¿está activa la etapa (o la acción de una etapa activa)?"""
    return bool(p.live and p.live.ladder_estado.get(p.c["id"]))


def _numero(p):
    """Número de la etapa dentro de su cuadrado (la miniatura de la paleta lleva uno de ejemplo)."""
    texto = p.c["label"] or ("1" if p.c["id"] == -1 else "")
    if texto:
        p.text(0, 0, texto, TEXT_PX, bold=True)


@symbol("GR_STEP")
def _etapa(p):
    """Etapa: un cuadrado con su número y, arriba y abajo, los enlaces con la transición anterior y la siguiente."""
    p.poly([(-LADO, -LADO), (LADO, -LADO), (LADO, LADO), (-LADO, LADO)], fill=_FONDO if _activo(p) else "", outline=RED if _activo(p) else None)
    _numero(p)


@symbol("GR_INIT")
def _etapa_inicial(p):
    """Etapa inicial: el cuadrado doble."""
    p.poly([(-LADO, -LADO), (LADO, -LADO), (LADO, LADO), (-LADO, LADO)], fill=_FONDO if _activo(p) else "", outline=RED if _activo(p) else None)
    p.poly([(-LADO + 5, -LADO + 5), (LADO - 5, -LADO + 5), (LADO - 5, LADO - 5), (-LADO + 5, LADO - 5)], outline=RED if _activo(p) else None)
    _numero(p)


def texto_condicion(c):
    """Condición de una transición tal y como se escribe a su derecha (con un 1 de ejemplo en la miniatura de la paleta)."""
    return (c.get("cond") or "").strip() or (("I1" if c["type"] == "GR_COND" else "I1 * !M1") if c["id"] == -1 else "")


def caja_condicion(c):
    """Rectángulo (x0, y0, x1, y1) que ocupa la condición de una transición (para poder seleccionarla haciendo clic en ella), o None."""
    texto = texto_condicion(c)
    if not texto:
        return None
    if c["type"] == "GR_COND":                       # la condición va centrada encima de la caja, unida a ella por una línea
        mitad = len(texto) * 5 + 6
        return c["x"] - mitad, c["y"] - 52 - TEXT_PX / 2 - 3, c["x"] + mitad, c["y"] - 52 + TEXT_PX / 2 + 3
    return c["x"] + 8, c["y"] - TEXT_PX / 2 - 3, c["x"] + 22 + len(texto) * 10, c["y"] + TEXT_PX / 2 + 3


@symbol("GR_TRANS")
def _transicion(p):
    """Transición: la línea del enlace cruzada por una raya corta, y a su derecha la condición (en rojo si está mal escrita)."""
    p.line((0, -20), (0, 20))
    p.line((-10, 0), (10, 0), width=p.lw * 2, color=RED if _activo(p) else None)      # roja si la condición se cumple
    texto = texto_condicion(p.c)
    if texto:
        x, y = p._w2s(p.c["x"] + 18, p.c["y"])
        mal = grafcet.error(texto)
        p.cv.create_text(x, y, text=texto, anchor="w", fill=RED if mal else p.base, font=("Segoe UI", max(6, int(TEXT_PX * p.scale))))


def _rectangulo(p, w=60):
    p.poly([(-w, -LADO), (w, -LADO), (w, LADO), (-w, LADO)], fill=_FONDO if _activo(p) else "", outline=RED if _activo(p) else None)


@symbol("GR_ACTION")
def _accion(p):
    """Acción: un rectángulo a la derecha de su etapa con la salida o el bit de memoria que activa."""
    _rectangulo(p)
    texto = p.c["label"] or ("Q1" if p.c["id"] == -1 else "")
    if texto:
        p.text(0, 0, texto, TEXT_PX, bold=True)


def _celda(p, letra, texto, w=60):
    """Rectángulo (de medio ancho `w`) con una celda estrecha a la izquierda con `letra` en negrita y, a su lado, `texto`."""
    _rectangulo(p, w)
    p.line((20 - w, -LADO), (20 - w, LADO))
    p.text(10 - w, 0, letra, TEXT_PX + 2, bold=True)
    if texto:
        p.text(10, 0, texto, TEXT_PX, bold=True)


@symbol("GR_TIMER")
def _accion_temporizada(p):
    """Acción temporizada: celda con la T y el nombre del temporizador. Simulando, debajo, los segundos que lleva contando."""
    _celda(p, "T", p.c["label"] or ("T1" if p.c["id"] == -1 else ""))
    if p.live is not None and p.c["id"] != -1 and p.c["label"].startswith("T"):
        seg = getattr(p.live, "grafcet_t", {}).get(p.c["label"], 0.0)
        p.text(10, LADO + 12, f"{seg:.1f} s", TEXT_PX)


@symbol("GR_SET")
def _accion_set(p):
    """Acción de Set: como la temporizada, con una S y la salida o bit de memoria que pone a 1."""
    _celda(p, "S", p.c["label"] or ("Q1" if p.c["id"] == -1 else ""))


@symbol("GR_PULSE")
def _accion_pulso(p):
    """Acción de pulso: como la temporizada, con una P y la salida o bit de memoria que activa durante un pulso al activarse la acción."""
    _celda(p, "P", p.c["label"] or ("Q1" if p.c["id"] == -1 else ""))


@symbol("GR_RESET")
def _accion_reset(p):
    """Acción de Reset: como la temporizada, con una R y la salida o bit de memoria que pone a 0."""
    _celda(p, "R", p.c["label"] or ("Q1" if p.c["id"] == -1 else ""))


@symbol("GR_COND")
def _accion_condicionada(p):
    """Acción condicionada: un rectángulo con la salida o el bit que activa y, siempre, un palito hacia arriba con su condición encima (en rojo si
    está mal escrita). Ella y las acciones que se encadenan a su derecha solo actúan cuando se cumple la condición."""
    _rectangulo(p)
    texto = p.c["label"] or ("Q1" if p.c["id"] == -1 else "")
    if texto:
        p.text(0, 0, texto, TEXT_PX, bold=True)
    p.line((0, -LADO), (0, -LADO - 18))
    cond = texto_condicion(p.c)
    if cond:
        x, y = p._w2s(p.c["x"], p.c["y"] - 52)
        mal = grafcet.error(cond)
        p.cv.create_text(x, y, text=cond, anchor="center", fill=RED if mal else p.base, font=("Segoe UI", max(6, int(TEXT_PX * p.scale))))


def texto_conteo(c):
    """Lo que hace una acción de conteo, como en el lienzo: «C1 := 0», «C1 := C1 + 3» o «C1 := C1 - 1»."""
    n, op = c["label"] or "C1", c.get("op", "set")
    try:
        v = int(c.get("valor", 0))
    except (TypeError, ValueError):
        v = 0
    return f"{n} := {v}" if op == "set" else f"{n} := {n} {'+' if op == 'inc' else '-'} {v}"


@symbol("GR_COUNT")
def _accion_conteo(p):
    """Acción de conteo: celda con una C y la operación sobre uno de los 16 contadores (se hace una sola vez, al pasar a actuar). Simulando, debajo,
    el valor del contador."""
    _celda(p, "C", texto_conteo(p.c), w=100)
    if p.live is not None and p.c["id"] != -1:
        nombre = p.c["label"]
        p.text(10, LADO + 12, f"{nombre} = {getattr(p.live, 'grafcet_c', {}).get(nombre, 0)}", TEXT_PX)


@symbol("GR_PAR_START", "GR_PAR_END")
def _paralelo(p):
    """Etapas en paralelo: la doble línea (con el ancho que se le da) y su enlace con la transición. En el comienzo la línea de abajo y en el fin la
    de arriba están sobre el origen, que cae en la cuadrícula: los cables que llegan ahí quedan unidos a la doble línea."""
    from model import grafcet_ancho
    mitad = grafcet_ancho(p.c) // 2 if p.c["id"] != -1 else 70
    comienzo = p.t == "GR_PAR_START"
    a, b = (-8, 0) if comienzo else (0, 8)                  # las dos líneas, a 8 unidades una de otra
    rojo = RED if _activo(p) else None                       # el fin, en rojo cuando todas sus etapas están activas y falta la transición
    p.line((-mitad, a), (mitad, a), color=rojo)
    p.line((-mitad, b), (mitad, b), color=rojo)
    p.line((0, a if comienzo else b), (0, -20 if comienzo else 20), color=rojo)        # el enlace con la transición, hasta su terminal
