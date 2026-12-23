"""Pruebas de la interfaz: simulación (play y menús), ventanas de dispositivos y paleta (subcategorías vacías).
Ejecutar: python tests/test_interfaz.py [texto] (test_sim.py también las ejecuta)."""
import _ruta  # noqa: F401  (pone la carpeta del proyecto en sys.path)
from _tkfalso import tk_falso


def test_play_con_la_simulacion_en_marcha_conecta_todos_los_circuitos_y_los_menus_se_desactivan():
    from simctl import SimMixin

    class Barra:
        def __init__(self): self.estados = {}
        def entryconfigure(self, i, state): self.estados[i] = state

    class App(SimMixin):
        sim = None
        sim_paused = False
        def __init__(self): self.menubar, self.llamadas = Barra(), []
        def sim_connect_all(self): self.llamadas.append("conectar")
        def sim_pause_toggle(self): self.llamadas.append("pausa"); self.sim_paused = not self.sim_paused
    a = App()
    a.sim = object()
    a.sim_start()
    assert a.llamadas == ["conectar"], "en marcha y sin pausa, play conecta todos los circuitos"
    a.sim_paused = True
    a.sim_start()
    assert a.llamadas == ["conectar", "pausa"], "en pausa, play reanuda"
    a.sim_paused = False
    a._menus_segun_simulacion()
    assert a.menubar.estados == {"Archivo": "disabled", "Editar": "disabled", "Ver": "disabled"}, "Archivo, Editar y Ver se desactivan al simular"
    a.sim = None
    a._menus_segun_simulacion()
    assert a.menubar.estados == {"Archivo": "normal", "Editar": "normal", "Ver": "normal"}
    del a.menubar
    a._menus_segun_simulacion()                      # sin barra de menús (pruebas) no hace nada


def test_menus_que_se_desactivan_existen_en_la_barra_y_simulacion_queda_activa():
    import re
    texto = open("app.py", encoding="utf-8").read()
    menus = re.findall(r'mb\.add_cascade\(label="([^"]+)"', texto)
    from simctl import SimMixin
    assert list(SimMixin.MENUS_SIN_SIMULAR) == ["Archivo", "Editar", "Ver"] and all(m in menus for m in SimMixin.MENUS_SIN_SIMULAR)
    assert "Simulación" in menus and "Simulación" not in SimMixin.MENUS_SIN_SIMULAR


def test_ventana_de_dispositivo_recuerda_donde_se_cerro():
    from types import SimpleNamespace
    with tk_falso():
        import dispositivos_win as dw
    app = SimpleNamespace()
    assert dw.posicion_guardada(app, 7, 1920, 1080) is None, "sin cerrarla nunca, no hay posición"
    dw.guarda_posicion(app, 7, 400, 300)
    assert dw.posicion_guardada(app, 7, 1920, 1080) == (400, 300)
    assert dw.posicion_guardada(app, 8, 1920, 1080) is None, "cada dispositivo la suya"
    dw.guarda_posicion(app, 7, 3000, 300)
    assert dw.posicion_guardada(app, 7, 1920, 1080) is None, "si quedaría fuera de la pantalla se descarta"


def test_subcategorias_de_electronica_de_potencia_sin_elementos_muestran_proximamente():
    from model import SUBCATEGORIES, CATEGORIES
    from panelctl import PanelMixin
    subs = SUBCATEGORIES[[n for n, _, _ in CATEGORIES].index("Electrónica de potencia")]
    nuevas = [s for s in subs if s[0] in ("Variadores de frecuencia", "Arrancadores progresivos", "Controladores motores paso-paso")]
    assert len(nuevas) == 3 and all(icono == "PROXIMAMENTE" and not tipos for _, icono, tipos in nuevas)

    class Lienzo:
        def __init__(self): self.items = []
        def create_rectangle(self, *a, **k): self.items.append(("rect", a))
        def create_text(self, *a, **k): self.items.append(("texto", k["text"]))
    cv = Lienzo()
    PanelMixin.draw_symbol_preview(object(), cv, "PROXIMAMENTE", 80, 84)
    assert [i[0] for i in cv.items] == ["rect", "texto"] and cv.items[1][1] == "Próximamente"


def ejecutar(solo=None):
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    import sys
    ejecutar(sys.argv[1] if len(sys.argv) > 1 else None)
    print("Todas las pruebas pasan.")
