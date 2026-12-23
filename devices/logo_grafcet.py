"""LOGO! 8: ciclo del programa con las hojas GRAFCET simuladas.

Cada ciclo: los temporizadores cuentan mientras su etapa está activa; se evalúan las condiciones de las transiciones con las entradas, salidas y
memorias del ciclo anterior, las etapas (X1…) y los temporizadores (T1#3s); las transiciones habilitadas (todas sus etapas anteriores activas) y
con la condición cumplida se disparan a la vez (si dos compiten por la misma etapa gana la de arriba); y las acciones de las etapas activas
activan sus salidas (Q) o bits de memoria (M) mientras la etapa está activa. Las etapas iniciales están activas al arrancar la CPU.

La estructura (qué etapa va a qué transición) sale de los cables: la salida de una etapa (terminal de abajo) unida a la entrada de una transición
(arriba), la salida de la transición (abajo) a la entrada de otra etapa (arriba) y el terminal de la derecha de una etapa al de una acción."""
import grafcet
from catalogo import tipo_base
from devices.logo_base import N_MEMORIAS, N_Q, _indice
from devices.logo_ciclo import _Ciclo
from model import term_points

ETAPAS = ("GR_INIT", "GR_STEP")
ORDEN = ("GR_SET", "GR_ACTION", "GR_TIMER", "GR_COND", "GR_PULSE", "GR_COUNT", "GR_RESET")      # orden de aplicación: el Reset gana al Set
ACCIONES = ("GR_ACTION", "GR_TIMER", "GR_SET", "GR_RESET", "GR_COND", "GR_PULSE", "GR_COUNT")


def estructura(hoja):
    """(transiciones, acciones) de la hoja según sus cables. transiciones: [(id, ids de las etapas anteriores, ids de las siguientes)] de arriba a
    abajo; acciones: [(id de la acción, ids de las etapas a las que está unida, ids de las acciones encadenadas a su izquierda)]. Dos acciones
    se encadenan juntando el terminal de la derecha de una con el de la izquierda de la otra (pegadas o con un cable). Se recalcula solo si cambian los cables o los elementos."""
    return hoja._con_cache("grafcet", lambda: _calcula(hoja))


def _calcula(hoja):
    comps = [c for c in hoja.comps if c["type"].startswith("GR_")]
    raiz, _ = hoja._raiz_de_redes({p for c in comps for p in term_points(c)})
    red = lambda c, k: raiz(term_points(c)[k])
    etapas = [c for c in comps if c["type"] in ETAPAS]
    trans, acciones = [], []
    for t in sorted((c for c in comps if c["type"] == "GR_TRANS"), key=lambda c: (c["y"], c["x"], c["id"])):
        antes = [e["id"] for e in etapas if red(e, 1) == red(t, 0)]
        despues = [e["id"] for e in etapas if red(e, 0) == red(t, 1)]
        trans.append((t["id"], antes, despues))
    for a in comps:
        if a["type"] in ACCIONES:
            acciones.append((a["id"], [e["id"] for e in etapas if red(e, 2) == red(a, 0)],
                             [b["id"] for b in comps if b is not a and b["type"] in ACCIONES and red(b, 1) == red(a, 0)]))
    return trans, acciones


def _encendidas(acciones, activas, si, ok=lambda ident: True):
    """Ids de las acciones que actúan: las de una etapa activa y, encadenadas, las que tienen a su izquierda una que actúa. Una acción
    condicionada (`ok(id)` falso) no actúa ni deja pasar a las de su derecha mientras no se cumple su condición."""
    res = {ident for ident, pasos, _ in acciones if any((si, e) in activas for e in pasos) and ok(ident)}
    while True:
        mas = {ident for ident, _, previas in acciones if ident not in res and any(p in res for p in previas) and ok(ident)}
        if not mas:
            return res
        res |= mas


def _cuenta(contadores, a):
    """Aplica una acción de conteo: establece el contador a un valor, o lo incrementa o decrementa."""
    nombre, op = a["label"], a.get("op", "set")
    try:
        n = int(a.get("valor", 0))
    except (TypeError, ValueError):
        n = 0
    v = contadores.get(nombre, 0)
    contadores[nombre] = n if op == "set" else v + n if op == "inc" else v - n


def _pon(q, m, etiqueta):
    i, b = _indice(etiqueta, "Q", N_Q), _indice(etiqueta, "M", N_MEMORIAS)
    if i is not None:
        q[i] = True
    elif b is not None:
        m[b] = True


def paralelos(hoja):
    """[(id del fin de etapas en paralelo, ids de las etapas que llegan a su doble línea)] según los cables de la hoja."""
    return hoja._con_cache("grafcet_par", lambda: _calcula_paralelos(hoja))


def _calcula_paralelos(hoja):
    comps = [c for c in hoja.comps if c["type"].startswith("GR_")]
    raiz, _ = hoja._raiz_de_redes({p for c in comps for p in term_points(c)})
    etapas = [c for c in comps if c["type"] in ETAPAS]
    return [(f["id"], [e["id"] for e in etapas if raiz(term_points(e)[1]) == raiz(term_points(f)[0])]) for f in comps if f["type"] == "GR_PAR_END"]


def ciclo_grafcet(sim, entradas, salidas, dt=0.0, tim=None, memorias=None):
    """Un ciclo del programa GRAFCET. Devuelve las nuevas salidas y bits de memoria. El estado (etapas activas y temporizadores) vive en `tim`."""
    c = _Ciclo(sim, entradas, salidas, dt, {} if tim is None else tim, memorias)
    q, m = [False] * N_Q, [False] * N_MEMORIAS
    nuevos_previos = {}
    est = c.tim.setdefault("grafcet", dict(activas=None, t={}, fijas={}, previas=set(), pulsos={}, c={}))
    previas_nuevas, activa_pulso = set(), {}
    for si, hoja in enumerate(sim.sheets):
        if not hoja.simulada_en("grafcet"):
            continue
        por_id = {x["id"]: x for x in hoja.comps}
        trans, acciones = estructura(hoja)
        if est["activas"] is None:
            est["activas"] = set()
        activas = est["activas"]
        if not est.setdefault("hojas", {}).get(si):                      # primer ciclo: las etapas iniciales
            est["hojas"][si] = True
            activas |= {(si, x["id"]) for x in hoja.comps if x["type"] == "GR_INIT"}
        etapas_x = {"X" + x["label"]: (si, x["id"]) in activas for x in hoja.comps if x["type"] in ETAPAS}
        previo = est.setdefault("previo", {}).get

        def valor(nombre):
            return etapas_x.get(nombre, False) if nombre[0] == "X" else c.activo(nombre)

        def condicion(ident):
            """¿Se cumple la condición de la transición o acción condicionada `ident`? (anota los operandos con flanco)"""
            try:
                arbol = grafcet.analiza(por_id[ident].get("cond"))
            except grafcet.ErrorCondicion:
                return False
            t = lambda n: est["t"].get(n, 0.0)
            for f, sub in grafcet.flancos(arbol):                    # valor actual de los operandos con flanco, para el ciclo siguiente
                nuevos_previos[(si, ident, f)] = grafcet.evalua(sub, valor, t, None, lambda n: est["c"].get(n, 0))
            return grafcet.evalua(arbol, valor, t, lambda f: previo((si, ident, f)), lambda n: est["c"].get(n, 0))

        def cumple(ident):
            return por_id[ident]["type"] != "GR_COND" or condicion(ident)
        encendidas = _encendidas(acciones, activas, si, cumple)
        # temporizadores: cuentan mientras su acción actúa
        for ident, _, _ in acciones:
            a = por_id[ident]
            if a["type"] == "GR_TIMER" and a["label"].startswith("T"):
                est["t"][a["label"]] = est["t"].get(a["label"], 0.0) + dt if ident in encendidas else 0.0
        a_quitar, a_poner = set(), set()
        for ident, antes, despues in trans:
            if not condicion(ident):
                continue
            c.estado[ident] = True                                      # condición cumplida: la raya de la transición sale roja
            if antes and all((si, e) in activas and (si, e) not in a_quitar for e in antes):
                a_quitar |= {(si, e) for e in antes}
                a_poner |= {(si, e) for e in despues}
        activas -= a_quitar
        activas |= a_poner
        # acciones de las etapas que quedan activas (el ciclo ya ha cambiado de etapa)
        encendidas = _encendidas(acciones, activas, si, cumple)
        for ident in sorted(encendidas, key=lambda i: (ORDEN.index(por_id[i]["type"]), i)):      # el Reset gana al Set
            a = por_id[ident]
            if a["type"] == "GR_PULSE":
                if (si, ident) not in est["previas"]:                    # recién activada: empieza el pulso (un ciclo si no se da duración)
                    if float(a.get("pulso", 0)) > 0:
                        est["pulsos"][(si, ident)] = float(a["pulso"])
                    else:
                        activa_pulso[(si, ident)] = True
                continue
            c.estado[ident] = True
            if a["type"] == "GR_COUNT":
                if (si, ident) not in est["previas"]:                     # una sola vez, al pasar a actuar (al entrar en la etapa)
                    _cuenta(est["c"], a)
            elif a["type"] == "GR_SET":
                est["fijas"][a["label"]] = True                        # Set: se queda a 1 hasta un Reset
            elif a["type"] == "GR_RESET":
                est["fijas"][a["label"]] = False
            elif a["type"] in ("GR_ACTION", "GR_COND") or (a["type"] == "GR_TIMER" and not a["label"].startswith("T")):
                _pon(q, m, a["label"])
        previas_nuevas |= {(si, i) for i in encendidas}
        for clave in set(activa_pulso) | {k for k in est["pulsos"] if k[0] == si}:      # pulsos en curso (los de duración 0 duran este ciclo)
            if clave[0] != si:
                continue
            _pon(q, m, por_id[clave[1]]["label"])
            c.estado[clave[1]] = True
            if clave in est["pulsos"]:
                est["pulsos"][clave] -= dt
                if est["pulsos"][clave] <= 0:
                    del est["pulsos"][clave]
        for ident, antes in paralelos(hoja):                          # la doble línea de salida, en rojo con todas sus etapas activas (a la espera de la transición)
            if antes and all((si, e) in activas for e in antes):
                c.estado[ident] = True
        for et in activas:
            if et[0] == si:
                c.estado[et[1]] = True
    for et, v in est["fijas"].items():
        if v:
            _pon(q, m, et)
    est["previo"] = nuevos_previos
    est["previas"] = previas_nuevas
    sim.grafcet_t = dict(est["t"])
    sim.grafcet_c = dict(est["c"])
    c.q, c.m = q, m
    sim.ladder_on = sim.ladder_analog = frozenset()
    return q, m
