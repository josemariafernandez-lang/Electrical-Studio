"""Banco de rendimiento: mide cuánto tardan las operaciones principales en esquemas grandes (sin pantalla).

    python3 tests/rendimiento.py            # tamaños por defecto: 100, 400 y 1600 elementos por hoja, 4 hojas
    python3 tests/rendimiento.py 3000 8     # elementos por hoja y número de hojas

Mide: construir el esquema, guardar y cargar (JSON), preparar el simulador, un ciclo de evaluación, 100 pasos de
simulación, dibujar la escena (con un grabador en vez del lienzo) y exportar a PDF. No hace pruebas de pasa/falla:
sirve para comparar entre versiones y detectar si algo se vuelve lento. Los tiempos dependen del equipo.
"""
import os
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

import export
import symbols
from model import Document
from sim import Simulator


def esquema(n_hojas, n_elem):
    """Hojas de esquema con n_elem elementos cada una: filas de pulsador - contacto - bobina - piloto unidos con cables
    (así hay simulación real, no solo elementos sueltos)."""
    d = Document()
    while len(d.sheets) < n_hojas:
        d.add_sheet()
    por_fila = 4
    for h, p in enumerate(d.sheets):
        p.kind = "esquema"
        for i in range(n_elem // por_fila):
            x, y = 80 + (i % 20) * 160, 80 + (i // 20) * 100
            et = f"{h}_{i}"
            p.add_comp("PB_NO", x, y, label=f"-S{et}")
            p.add_comp("CONT_NO", x + 40, y, label=f"-K{et}")
            p.add_comp("COIL", x + 80, y, label=f"-K{et}")
            p.add_comp("LAMP", x + 120, y, label=f"-H{et}")
            for a in (x, x + 40, x + 80):
                p.add_wire(a + 20, y, a + 40, y)
    return d


def medir(nombre, fn, repeticiones=1):
    t0 = time.perf_counter()
    for _ in range(repeticiones):
        r = fn()
    dt = (time.perf_counter() - t0) / repeticiones
    print(f"  {nombre:<34}{dt * 1000:>10.1f} ms")
    return r


def dibuja(doc, idx, sim=None):
    rec = export.Recorder()
    p = doc.sheets[idx]
    for c in p.comps:
        symbols.draw_component(rec, c, w2s=lambda x, y: (x, y), scale=1, base="#000000", sel_color="#00f",
                               sim=sim, pot_color=lambda v: "#000000")
    return rec.items


def banco(n_hojas, n_elem):
    print(f"\n{n_hojas} hojas x {n_elem} elementos ({n_hojas * n_elem} en total)")
    doc = medir("construir el esquema", lambda: esquema(n_hojas, n_elem))
    texto = medir("guardar (dumps)", doc.dumps)
    medir("cargar (loads)", lambda: Document().loads(texto))
    medir("sincronizar nombres (redibujado)", doc.sync_io_names, 5)
    medir("bloques repetidos", doc.bloques_repetidos, 5)
    sim = medir("preparar el simulador", lambda: Simulator(doc))
    medir("evaluar un ciclo", sim.evaluate, 5)
    medir("100 pasos de simulación", lambda: [sim.step(0.05) for _ in range(100)])
    items = medir("dibujar una hoja (sin pantalla)", lambda: dibuja(doc, 0))
    medir("dibujar una hoja simulando", lambda: dibuja(doc, 0, sim))
    with tempfile.TemporaryDirectory() as d:
        pag = dict(items=items, page=(842, 595), k=0.3, ox=20, oy=20, frame=(0, 0, 3000, 2000))
        medir("exportar una hoja a PDF", lambda: export.write_pdf(os.path.join(d, "a.pdf"), [pag]))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        banco(int(sys.argv[2]) if len(sys.argv) > 2 else 4, int(sys.argv[1]))
    else:
        for n in (100, 400, 1600):
            banco(4, n)
