"""LOGO! 8: ciclo del programa. Resuelve las hojas de diagrama de contactos en fases: contactos, señales analógicas, bloques con estado, bloques con salida normal, bobinas y temporizadores."""
from catalogo import LD_FUNCIONES_ANALOGICAS, TIPOS_EXP_EA, LOGO_AI_TODAS, tipo_base
from devices.logo_base import N_I, N_MEMORIAS, N_Q, _indice, _rellena, cpu, modulo_operativo
from devices.logo_bloques import TEMPORIZADORES, _amplificador, _comparador, _contador, _error_mate, _filtro, _mate, _maxmin, _medio, _mux, _puerta, _pwm, _rampa, _rele, _temporizador, _umbral, _vigilancia


class _Ciclo:
    """Lo que comparten las hojas de diagrama de contactos durante un ciclo de programa."""

    def __init__(self, sim, entradas, salidas, dt, tim, memorias):
        from catalogo import LOGO_TECLAS
        self.sim, self.dt, self.tim = sim, dt, tim                   # tim: id de bloque -> su estado entre ciclos
        self.entradas, self.salidas = _rellena(entradas, N_I), _rellena(salidas, N_Q)
        self.q = [False] * N_Q                                       # salidas activadas por las bobinas en este ciclo
        self.m = [False] * N_MEMORIAS                                # bits de memoria activados por sus bobinas en este ciclo
        self.memorias = memorias or [False] * N_MEMORIAS             # los del ciclo anterior (los leen los contactos)
        self.teclas = getattr(sim, "logo_teclas", ())                # teclas de cursor pulsadas en la ventana de la CPU
        self.teclas_conocidas = LOGO_TECLAS
        sim.ladder_estado = self.estado = {}                         # id de contacto -> cerrado; id de bobina o bloque -> con tensión
        self.con_tension, self.con_analogica = set(), set()
        self.avisos = {}                                             # id del texto de aviso -> su estado en este ciclo (activo, prioridad, líneas)
        self.salida_tim = {}                                         # etiqueta -> salida del bloque en el ciclo anterior
        for hoja in sim.sheets:
            if hoja.simulada_en():
                for comp in hoja.comps:
                    if tipo_base(comp["type"]) in TEMPORIZADORES:
                        est_t = tim.setdefault(comp["id"], dict(t=0.0, out=False, cuenta=False))
                        self.salida_tim[comp["label"]] = self.salida_tim.get(comp["label"], False) or est_t["out"]

    def activo(self, et):
        """¿Está activa la entrada, salida, bit de memoria, tecla o bloque llamado `et`? (el estado del ciclo anterior; Hi vale 1 y Lo, 0)"""
        if et in ("Hi", "Lo"):
            return et == "Hi"
        i, s, b = _indice(et, "I", N_I), _indice(et, "Q", N_Q), _indice(et, "M", N_MEMORIAS)
        return (bool(self.entradas[i]) if i is not None else bool(self.salidas[s]) if s is not None
                else bool(self.memorias[b]) if b is not None
                else (et in self.teclas) if et in self.teclas_conocidas else self.salida_tim.get(et, False))


class _Hoja:
    """Una hoja de diagrama de contactos en un ciclo: sus redes eléctricas, cuáles tienen tensión y qué señal analógica lleva cada una."""

    def __init__(self, ciclo, si, hoja):
        from sim import UnionFind
        from model import term_points
        self.c, self.si, self.hoja, self.sim = ciclo, si, hoja, ciclo.sim
        self.uf = UnionFind(self.sim.n_nets)
        self._puntos_de = term_points
        self.puntos = {}                             # red -> cuántos puntos tiene (una entrada de puerta sola está sin conectar)
        for (sj, _), n in self.sim.pt_net.items():
            if sj == si:
                self.puntos[n] = self.puntos.get(n, 0) + 1
        self.vivas = set()                           # raíces de las redes con tensión
        self.analogicas = {}                         # raíz de red -> señal analógica (AI de 0 a 1000 o la AQ de otro bloque)
        self.salida_amp = {}                         # etiqueta del bloque con salida analógica -> su AQ (None sin señal)

    def red(self, comp):
        """Redes de los terminales de `comp`."""
        return [self.sim.pt_net[(self.si, p)] for p in self._puntos_de(comp)]

    def viva(self, n):
        """¿Tiene tensión la red `n`?"""
        return self.uf.find(n) in self.vivas

    def analogica(self, n):
        """Señal analógica que lleva la red `n` (None si no lleva)."""
        return self.analogicas.get(self.uf.find(n))

    def de_tipo(self, *tipos):
        return [c for c in self.hoja.comps if c["type"] in tipos]


def _cierra_contactos(h):
    """Fuentes de tensión y contactos cerrados: un contacto NA deja pasar si su entrada, salida, bit de memoria, tecla o bloque está
    activo (el NC, si no lo está). Deja en `h.vivas` las redes con tensión."""
    c = h.c
    fuentes = []
    for comp in h.hoja.comps:
        t = comp["type"]
        if t == "LD_P":
            fuentes += h.red(comp)
        elif t in ("LD_NO", "LD_NC"):
            activo = c.activo(comp["label"])
            cerrado = activo == (t == "LD_NO")
            c.estado[comp["id"]] = cerrado
            if cerrado:
                a, z = h.red(comp)
                h.uf.union(a, z)
    h.vivas = {h.uf.find(n) for n in fuentes}


def _valores_ai(sim):
    """Lecturas de las entradas analógicas (V), numeradas AI1.. seguidas: primero las que habilita la CPU (0, 2 o 4) y a continuación las dos del
    módulo AM2 de entradas analógicas, si existe y funciona (sin AI en la CPU son AI1 y AI2; con dos, AI3 y AI4; con cuatro, AI5 y AI6)."""
    cp = cpu(sim)
    valores = list((sim.last.ai.get(cp["id"]) or ()) if cp is not None else ())
    mod_ea = next((c for c, _ in sim.devices if c["type"] in TIPOS_EXP_EA), None)
    if mod_ea is not None and modulo_operativo(sim, mod_ea):
        valores += list(sim.last.ai.get(mod_ea["id"]) or [0.0, 0.0])
    return valores


def _senales_analogicas(h):
    """Señales analógicas de la hoja: los contactos analógicos habilitados dan su AI (0 a 1000 = 0 a 10 V) o la AQ de otro bloque, y los
    amplificadores, instrucciones aritméticas, multiplexores y demás bloques con salida analógica se encadenan: se repite hasta que se asientan
    (los bloques con estado, como la rampa o el filtro, dan aquí su AQ del ciclo anterior). Deja `h.analogicas` y `h.salida_amp`."""
    c = h.c
    valores_ai = _valores_ai(h.sim)
    amplificadores, matematicas, multiplexores = h.de_tipo("LD_AMP"), h.de_tipo("LD_MATE"), h.de_tipo("LD_MUX")
    rampas, registrados = h.de_tipo("LD_RAMPA"), h.de_tipo("LD_FILTRO", "LD_MAXMIN", "LD_MEDIO")
    salida_amp = {}
    for _ in range(len(amplificadores) + len(matematicas) + len(multiplexores) + len(rampas) + 1):
        analogicas = {}
        for comp in h.de_tipo("LD_AI"):
            et = comp["label"]
            habilitado = h.viva(h.red(comp)[0])
            c.estado[comp["id"]] = habilitado and (et in LOGO_AI_TODAS or salida_amp.get(et) is not None)
            if not habilitado:
                continue
            if et in LOGO_AI_TODAS:
                k = LOGO_AI_TODAS.index(et)
                analogicas[h.uf.find(h.red(comp)[1])] = int(round(max(0.0, min(10.0, valores_ai[k] if k < len(valores_ai) else 0.0)) * 100))
            elif salida_amp.get(et) is not None:
                analogicas[h.uf.find(h.red(comp)[1])] = salida_amp[et]
        h.analogicas = analogicas
        nuevas = {a["label"]: _amplificador(a, c.tim[a["id"]], h.analogica(h.red(a)[0])) for a in amplificadores}
        for mate in matematicas:
            nuevas[mate["label"]] = _mate(mate, c.tim[mate["id"]], h.viva(h.red(mate)[0]), salida_amp)
        for mux in multiplexores:
            e, s1, s2 = (h.viva(n) for n in h.red(mux))
            nuevas[mux["label"]] = _mux(mux, c.tim[mux["id"]], e, s1, s2, salida_amp)
        for r in rampas:
            nuevas[r["label"]] = c.tim[r["id"]].setdefault("aq", 0)
        for r in registrados:
            nuevas[r["label"]] = c.tim[r["id"]].setdefault("aq", None)
        if nuevas == salida_amp:
            break
        salida_amp = nuevas
    h.salida_amp = salida_amp


def _avanza_bloques_con_estado(h):
    """Los bloques cuya AQ depende del tiempo o de las muestras anteriores (filtro, Máx./Mín., valor medio, rampa) avanzan una sola vez por
    ciclo, con las señales ya asentadas. También guarda el valor de cada contacto analógico, para mostrarlo debajo."""
    c = h.c
    for comp in h.de_tipo("LD_AI"):
        c.tim.setdefault(comp["id"], {})["ax"] = h.analogica(h.red(comp)[1]) if h.viva(h.red(comp)[0]) else None
    for r in h.de_tipo("LD_FILTRO", "LD_MAXMIN", "LD_MEDIO"):
        n = h.red(r)
        if r["type"] == "LD_FILTRO":
            _filtro(r, c.tim[r["id"]], h.analogica(n[0]))
        elif r["type"] == "LD_MAXMIN":
            _maxmin(r, c.tim[r["id"]], h.viva(n[0]), h.viva(n[1]), h.analogica(n[2]), h.salida_amp)
        else:
            _medio(r, c.tim[r["id"]], h.viva(n[0]), h.viva(n[1]), h.analogica(n[2]), c.dt)
    for r in h.de_tipo("LD_RAMPA"):
        en, sel, stop = (h.viva(n) for n in h.red(r))
        _rampa(r, c.tim[r["id"]], en, sel, stop, c.dt, h.salida_amp)


def _bloques_con_salida_normal(h):
    """Umbrales, comparador, PWM y vigilancia: leen señales analógicas y dan una salida normal (Q) que usan los contactos."""
    c = h.c
    mates = {m["label"]: c.tim[m["id"]] for m in h.de_tipo("LD_MATE")}
    for comp in h.de_tipo("LD_UMBRAL", "LD_DIFUM", "LD_COMP", "LD_PWM", "LD_VIGILA", "LD_ERRMATE"):
        st, r, t = c.tim[comp["id"]], h.red(comp), comp["type"]
        if t in ("LD_UMBRAL", "LD_DIFUM"):
            _umbral(comp, st, h.analogica(r[0]), h.salida_amp)
        elif t == "LD_ERRMATE":
            _error_mate(comp, st, h.viva(r[0]), h.viva(r[1]), mates.get(comp.get("em_ref")))
        elif t == "LD_COMP":
            _comparador(comp, st, h.analogica(r[0]), h.analogica(r[1]), h.salida_amp)
        elif t == "LD_PWM":
            _pwm(comp, st, h.viva(r[0]), h.analogica(r[1]), c.dt)
        else:
            _vigilancia(comp, st, h.viva(r[0]), h.analogica(r[1]), h.salida_amp)
        c.estado[comp["id"]] = st["out"]


def _salidas_y_temporizadores(h):
    """Bobinas, salidas invertidas y analógicas, y los temporizadores, contadores, relés y puertas del programa."""
    c = h.c
    for comp in h.hoja.comps:
        t = comp["type"]
        if t in ("LD_COIL", "LD_QINV"):
            s, b = _indice(comp["label"], "Q", N_Q), _indice(comp["label"], "M", N_MEMORIAS)
            n = h.red(comp)[0]
            if t == "LD_COIL":
                activa = (s is not None or b is not None) and h.viva(n)
            else:                                           # la invertida está activa cuando no le llega corriente (y está conectada)
                activa = (s is not None or b is not None) and h.puntos[n] >= 2 and not h.viva(n)
            c.estado[comp["id"]] = activa
            if activa and s is not None:
                c.q[s] = True
            elif activa:
                c.m[b] = True
        elif t == "LD_AQ":                                  # salida analógica: guarda su valor (lo lee el módulo de salidas analógicas)
            ax = h.analogica(h.red(comp)[0])
            c.tim.setdefault(comp["id"], {})["ax"] = ax
            c.estado[comp["id"]] = ax is not None
        elif t in TEMPORIZADORES and t not in LD_FUNCIONES_ANALOGICAS:
            viva = h.viva(h.red(comp)[0])
            c.estado[comp["id"]] = viva
            st = c.tim[comp["id"]]
            if t in ("LD_RS", "LD_RELE_IMP"):
                _rele(comp, st, [h.viva(n) if h.puntos[n] >= 2 else False for n in h.red(comp)])         # sin conectar: 0
            elif t in ("LD_ANDF", "LD_NANDF"):
                _puerta(comp, st, [h.viva(n) if h.puntos[n] >= 2 else True for n in h.red(comp)])        # sin conectar: 1
            elif t == "LD_CONTADOR":
                _contador(comp, st, *(h.viva(n) for n in h.red(comp)))
            elif t == "LD_TEXTO":
                _texto_aviso(c, comp, st, viva)
            else:
                reset = t in ("LD_TONR", "LD_GENERADOR", "LD_BIFUNCIONAL") and h.viva(h.red(comp)[1])
                _temporizador(comp, st, viva, c.dt, reset)


def _texto_aviso(c, comp, st, viva):
    """Texto de aviso: Q sigue a En y se anota el aviso (activo o no, prioridad y líneas) para la pantalla del LOGO!. `act` ordena los avisos con la
    misma prioridad: el que lleva activo más tiempo conserva la pantalla, como en el aparato (un aviso nuevo solo la toma con prioridad mayor)."""
    st["out"] = viva
    anterior = c.tim.get("avisos", {}).get(comp["id"])
    if viva and anterior and anterior["on"]:
        act = anterior["act"]
    else:
        act = c.tim["avisos_n"] = c.tim.get("avisos_n", 0) + 1
    c.avisos[comp["id"]] = dict(on=viva, act=act, pri=int(comp.get("tx_pri", 0)),
                                lineas=[str(comp.get(f"tx_l{k}") or "") for k in range(1, 7)], etiqueta=comp.get("label", ""))


def _marca_redes(h):
    """Anota las redes de la hoja con tensión o con señal analógica (para colorear los cables)."""
    for (sj, _), n in h.sim.pt_net.items():
        if sj == h.si and h.viva(n):
            h.c.con_tension.add(n)
        elif sj == h.si and h.uf.find(n) in h.analogicas:
            h.c.con_analogica.add(n)


def ciclo(sim, entradas, salidas, dt=0.0, tim=None, memorias=None):
    """Ciclo de programa: con las entradas `i` y las salidas anteriores `q`, resuelve las hojas de diagrama de contactos.
    Un contacto NA deja pasar si su entrada o salida está activa (el NC, si no lo está); las bobinas con tensión activan su
    salida. Devuelve las nuevas salidas y bits de memoria y deja en `sim.ladder_on` las redes con tensión (para colorear los cables)."""
    c = _Ciclo(sim, entradas, salidas, dt, {} if tim is None else tim, memorias)
    for si, hoja in enumerate(sim.sheets):
        if hoja.simulada_en("contactos"):
            h = _Hoja(c, si, hoja)
            _cierra_contactos(h)
            _senales_analogicas(h)
            _avanza_bloques_con_estado(h)
            _bloques_con_salida_normal(h)
            _salidas_y_temporizadores(h)
            _marca_redes(h)
    sim.ladder_on = frozenset(c.con_tension)
    sim.ladder_analog = frozenset(c.con_analogica)
    c.tim["avisos"] = c.avisos
    return c.q, c.m
