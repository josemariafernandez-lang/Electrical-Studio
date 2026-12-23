"""Pone la carpeta del proyecto en el camino de búsqueda: así las pruebas de esta carpeta importan `model`, `sim`,
`devices`... se ejecuten desde donde se ejecuten (`python tests/test_sim.py` o `python test_sim.py` dentro de tests/)."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
