"""Ejecuta todas las pruebas: python tests/test_sim.py [texto] (solo las que contengan «texto» en el nombre).
Las pruebas están por temas en los demás ficheros de esta carpeta (circuitos, editor, documentos, dispositivos, contactos...)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
import test_circuitos, test_neumatica, test_neumatica_doble, test_neumatica_giratorio, test_editor, test_hojas, test_interfaz, test_documentos, test_funciones, test_ct_mfs
import test_enlace, test_modbus, test_portada, test_re7ml, test_grt8, test_grt8x1, test_grt8k1, test_transformador, test_cables, test_erx20, test_mcb10, test_vg531t, test_e5cn, test_pesaje, test_rtd, test_ch702, test_h7cc, test_logo_pantalla, test_contactos, test_contactos_bloques, test_contactos_analogicos, test_contactos_modulos, test_calidad, test_grafcet

MODULOS = (test_circuitos, test_neumatica, test_neumatica_doble, test_neumatica_giratorio, test_editor, test_hojas, test_interfaz, test_documentos, test_funciones, test_ct_mfs, test_modbus, test_enlace, test_portada, test_re7ml, test_grt8, test_grt8x1,
           test_grt8k1, test_transformador, test_cables, test_erx20, test_mcb10, test_vg531t, test_e5cn, test_pesaje, test_rtd, test_ch702, test_h7cc, test_logo_pantalla, test_contactos,
           test_contactos_bloques, test_contactos_analogicos, test_contactos_modulos, test_calidad, test_grafcet)


def ejecutar(solo=None):
    for mod in MODULOS:
        for nombre, f in list(vars(mod).items()):
            if nombre.startswith("test_") and callable(f) and (not solo or solo in nombre):
                f()
                print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
