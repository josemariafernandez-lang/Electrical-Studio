"""Revisión de código sin interfaz: nombres que se usan y no están definidos en ningún sitio del módulo (un import o una definición
olvidados), que `py_compile` no detecta y solo fallan al ejecutar esa rama. Es una versión sencilla de pyflakes: un nombre se da por definido
si se asigna, se importa, se define o es un argumento en cualquier parte del módulo."""
import ast
import builtins
import importlib
import os
import _ruta  # noqa: F401

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _modulos():
    for carpeta in ("", "devices", "symbols", "tests"):
        base = os.path.join(RAIZ, carpeta)
        for nombre in sorted(os.listdir(base)):
            if nombre.endswith(".py"):
                yield carpeta, nombre[:-3]


def nombres_sin_definir(ruta, modulo):
    """Nombres leídos en `ruta` que no se definen en ningún punto del módulo, ni son de Python ni vienen de un `import *`."""
    with open(ruta, encoding="utf-8") as f:
        arbol = ast.parse(f.read(), ruta)
    definidos, usados = set(dir(builtins)) | {"__file__", "__name__", "__doc__"}, []
    for n in ast.walk(arbol):
        if isinstance(n, ast.Name):
            (usados.append(n) if isinstance(n.ctx, ast.Load) else definidos.add(n.id))
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            definidos.add(n.name)
        elif isinstance(n, ast.arg):
            definidos.add(n.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                if a.name == "*":
                    otro = importlib.import_module(n.module)
                    definidos |= {k for k in dir(otro) if not k.startswith("__")}
                else:
                    definidos.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, ast.ExceptHandler) and n.name:
            definidos.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            definidos.update(n.names)
        elif isinstance(n, ast.MatchAs) and n.name:
            definidos.add(n.name)
    return sorted({(u.id, u.lineno) for u in usados if u.id not in definidos})


def test_calidad_nombres_definidos():
    fallos = []
    for carpeta, nombre in _modulos():
        if nombre in ("_ruta", "main"):
            continue
        ruta = os.path.join(RAIZ, carpeta, nombre + ".py")
        fallos += [f"{os.path.join(carpeta, nombre)}.py:{linea}: {n}" for n, linea in nombres_sin_definir(ruta, nombre)]
    assert not fallos, "nombres sin definir:\n" + "\n".join(fallos)


def test_calidad_tablas_de_los_bloques_coherentes():
    """Las tablas derivadas del catálogo cubren todos los bloques: ajustes que se copian al pegar, márgenes, terminales analógicos."""
    from model import (CLAVES_AJUSTES, COUNTER_DEFAULTS, COUNTER_PARAMS, LD_FUNCIONES_ANALOGICAS, ELEMENTOS_PROGRAMA, RANGOS_PARAMETROS,
                       TERMINALES_ANALOGICOS, TIMER_PARAMS, TYPES, Project)
    campos = {f for ps in (*TIMER_PARAMS.values(), *COUNTER_PARAMS.values()) for f, _ in ps}
    assert campos <= set(CLAVES_AJUSTES) and set(COUNTER_DEFAULTS) <= set(CLAVES_AJUSTES), "todo ajuste se copia al pegar"
    assert set(RANGOS_PARAMETROS) <= set(COUNTER_DEFAULTS), "cada parámetro con márgenes tiene valor por omisión"
    for tipo, idx in TERMINALES_ANALOGICOS.items():
        assert tipo in ELEMENTOS_PROGRAMA and all(0 <= k < len(TYPES[tipo]["terms"]) for k in idx), tipo
    for tipo in LD_FUNCIONES_ANALOGICAS:
        assert tipo in ELEMENTOS_PROGRAMA, tipo
    # un elemento con todos sus ajustes cambiados conserva los valores al copiarlo y pegarlo
    p = Project()
    for tipo in ("LD_RAMPA", "LD_PWM", "LD_VIGILA", "LD_MAXMIN", "LD_MEDIO", "LD_FILTRO", "LD_DIFUM", "LD_COMP"):
        c = p.add_comp(tipo, 100, 100)
        for campo, _ in TIMER_PARAMS.get(tipo, []):
            if campo not in ("delay", "delay_off"):
                c[campo] = 7
        nuevo = p.comp_by_id(p.paste_items(p.copy_items([("comp", c["id"])]), 200, 0)[0][1])
        assert all(nuevo[campo] == 7 for campo, _ in TIMER_PARAMS.get(tipo, []) if campo not in ("delay", "delay_off")), tipo


def test_pe_de_puentes_y_fuentes_sube_dos_espacios_de_rejilla():
    import export, symbols
    from model import Project
    def y_pe(tipo):
        c = Project().add_comp(tipo, 1000, 500, label="-V1")
        R = export.Recorder()
        symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
        return [i["pts"][1] for i in R.items if i["k"] == "text" and i.get("text") == "PE"]
    for tipo in ("BR1", "BR3", "PSU1", "PSU3"):
        assert y_pe(tipo) == [465], tipo                 # 500 (borna) + 5 - 40 (dos espacios de 20)
    assert y_pe("SPD1") == [555], "los demás aparatos no cambian"


def test_etiquetas_neumaticas_tienen_el_tamano_de_las_demas():
    import export, symbols
    from model import Project
    def tamanos(tipo, escala=1):
        c = Project().add_comp(tipo, 0, 0)
        R = export.Recorder()
        symbols.draw_component(R, c, w2s=lambda x, y: (x, y), scale=escala, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
        return {i["text"]: i["size"] for i in R.items if i["k"] == "text"}
    base = tamanos("COIL")["-K1"]
    for escala in (1, 0.5, 2):
        for tipo in ("CYL_SE", "CYL_DE", "ACT_GIR", "VENTOSA"):
            t = tamanos(tipo, escala)
            etiquetas = [n for n in t if n.startswith("-")]
            assert etiquetas and all(t[n] == base * escala for n in etiquetas), (tipo, escala, t)
    assert tamanos("LS_NO")["-B1"] == base and tamanos("PT100")["-B1"] == base


def test_borna_individual_posicion_nivel_y_seleccion_por_la_etiqueta():
    import export, symbols
    from model import Project, TYPES
    from mouse import MouseMixin
    p = Project()
    x = p.add_comp("X_P", 400, 300, label="-X2")
    x["borne0"] = 3
    assert symbols.texto_designacion(x, TYPES["X_P"]) == "-X2:3"
    x["nivel"] = "1"
    assert symbols.texto_designacion(x, TYPES["X_P"]) == "-X2:3.1"
    x["nivel"] = "  "
    assert symbols.texto_designacion(x, TYPES["X_P"]) == "-X2:3", "el nivel vacío no se muestra"
    R = export.Recorder()
    x["nivel"] = "A"
    symbols.draw_component(R, x, w2s=lambda a, b: (a, b), scale=1, base="#000", sel_color="#00f", pot_color=lambda v: "#000")
    assert any(i["k"] == "text" and i.get("text") == "-X2:3.A" for i in R.items)
    fake = type("F", (MouseMixin,), {})()
    fake.project = p
    hw, hh = TYPES["X_P"]["box"]
    assert fake.hit_comp(400, 300) is x and fake.hit_comp(400 + hw + 8, 300) is x, "holgura alrededor de la borna"
    assert fake.hit_comp(400 + hw + 40, 300) is None
    caja = symbols.caja_etiqueta_borne(x)
    assert caja and fake.hit_comp((caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2) is x, "un clic en la etiqueta selecciona la borna"
    assert caja[2] <= 400 and caja[3] - caja[1] > 18, "la etiqueta queda a la izquierda"
    vacia = p.add_comp("X_P", 400, 600, label="")
    assert symbols.caja_etiqueta_borne(vacia) is None


def ejecutar(solo=None):
    for nombre, f in sorted(globals().items()):
        if nombre.startswith("test_") and callable(f) and (solo is None or solo in nombre):
            f()
            print("OK ", nombre)


if __name__ == "__main__":
    ejecutar()
