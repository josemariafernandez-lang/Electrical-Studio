"""Proyectos de ejemplo que se pueden cargar desde Archivo > Ejemplos.

Cada función devuelve un proyecto completo (Document).
"""
import base64
import zlib

from model import Document
from ejemplo_residuos import DATA
from ejemplo_cilindros import DATA as DATA_CILINDROS


def residuos():
    """Línea de procesado de residuos sólidos urbanos (varias hojas, portada, índice y listas)."""
    doc = Document()
    doc.loads(zlib.decompress(base64.b64decode("".join(DATA.split()))).decode("utf-8"))
    return doc


def cilindros():
    """Tres cilindros neumáticos de doble efecto gobernados por un LOGO! con un diagrama de contactos (secuencia A+, C+, B-, 5 s, vuelta)."""
    doc = Document()
    doc.loads(zlib.decompress(base64.b64decode("".join(DATA_CILINDROS.split()))).decode("utf-8"))
    return doc


EJEMPLOS = {
    "residuos": ("Línea de procesado de residuos urbanos", residuos),
    "cilindros": ("Cilindros controlados por LOGO!", cilindros),
}
