"""Dispositivos reales de fabricante (temporizadores, etc.): uno por módulo, con su ventana de mandos `*_win`.

Cada módulo define una clase que hereda de `dispositivos.Dispositivo` y se registra con `@registrar(TIPO)`; su ventana
(el frontal que se abre con doble clic al simular) se carga por nombre, por eso `crear_exe.bat` las lista. Importar
este paquete registra todos los dispositivos. Para añadir uno: crear su módulo aquí, importarlo en esta lista y
dar de alta su tipo en `catalogo.py` y su símbolo en `sym_dispositivos.py`.
"""
from . import ct_mfs, re7ml, grt8, grt8x1, grt8k1, erx20, mcb10, vg531t, e5cn, ch702, h7cc, pesaje, rtd, logo  # noqa: F401
