"""Copia automática del proyecto: cada pocos minutos, si hay cambios sin guardar, se escribe una copia en la carpeta del usuario. Si el programa
se cierra de golpe, al abrirlo de nuevo se ofrece recuperarla. Se borra al guardar, al abrir o crear otro proyecto y al salir normalmente.
Solo hay una copia: la del último proyecto con cambios."""
import json
import os
import time

PERIODO_MS = 5 * 60 * 1000


def carpeta():
    return os.path.join(os.path.expanduser("~"), ".electrical_studio_autoguardado")


def _rutas(base=None):
    base = base or carpeta()
    return os.path.join(base, "copia.pjt"), os.path.join(base, "copia.json")


def escribe(doc, ruta_original, base=None):
    """Guarda la copia (primero en un temporal, para no dejar nunca una copia a medias). Devuelve True si se pudo."""
    copia, meta = _rutas(base)
    try:
        os.makedirs(os.path.dirname(copia), exist_ok=True)
        doc.save(copia + ".tmp")
        with open(meta + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"ruta": ruta_original or "", "hora": time.time()}, f)
        os.replace(copia + ".tmp", copia)
        os.replace(meta + ".tmp", meta)
        return True
    except Exception:
        return False


def existe(base=None):
    copia, meta = _rutas(base)
    return os.path.isfile(copia) and os.path.isfile(meta)


def lee_meta(base=None):
    """(ruta del proyecto original o "", hora de la copia) de la copia guardada, o None."""
    if not existe(base):
        return None
    try:
        with open(_rutas(base)[1], encoding="utf-8") as f:
            d = json.load(f)
        return str(d.get("ruta", "")), float(d.get("hora", 0))
    except Exception:
        return None


def ruta_copia(base=None):
    return _rutas(base)[0]


def borra(base=None):
    for r in _rutas(base):
        for x in (r, r + ".tmp"):
            try:
                os.remove(x)
            except OSError:
                pass


def autoguarda(app):
    """Tarea periódica de la ventana principal: escribe la copia si hay cambios sin guardar y se programa de nuevo."""
    try:
        if app.dirty:
            escribe(app.doc, app.path)
    finally:
        app.after(PERIODO_MS, app._autoguarda)


def ofrece_recuperar(app, pregunta, avisa):
    """Si hay una copia de una sesión que se cerró sin guardar, pregunta (`pregunta(texto)` -> bool) y la carga en `app`."""
    meta = lee_meta()
    if meta is None:
        return
    from model import Document
    ruta, hora = meta
    cuando = time.strftime("%d/%m/%Y %H:%M", time.localtime(hora))
    nombre = os.path.basename(ruta) if ruta else "un proyecto sin título"
    if not pregunta(f"El programa se cerró sin guardar «{nombre}». Hay una copia automática de las {cuando}.\n\n¿Quieres recuperarla?"):
        borra()
        return
    try:
        doc = Document()
        doc.load(ruta_copia())
    except Exception as ex:
        avisa(f"No se pudo recuperar la copia:\n{ex}")
        return
    app._load_doc(doc, ruta or None)
    app.dirty = True                               # queda pendiente de guardar (la copia se borra al hacerlo)
    escribe(app.doc, app.path)
    app.update_status()
