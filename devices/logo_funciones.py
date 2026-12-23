"""LOGO! 8: ciclo del programa en diagrama de funciones. Las señales van de la salida de un elemento (a la derecha) a las entradas de otros por los
cables. Cada ciclo se repite hasta que las señales de las funciones lógicas y de los bloques analógicos se asientan; los bloques con estado
(temporizadores, contadores, relés...) dan en su salida el valor del ciclo anterior y avanzan una sola vez con las señales ya asentadas. Reutiliza la lógica
del diagrama de contactos: los elementos se pasan a las mismas funciones con el tipo de su equivalente de contactos (`FD_BASE`)."""
from types import SimpleNamespace
from catalogo import FD_ALIAS, FD_BASE, FD_FIJAS, FD_PUERTAS, LOGO_AI_TODAS, TYPES
from model import term_points
from devices.logo_base import N_I, N_MEMORIAS, N_Q
from devices.logo_bloques import _amplificador, _mate, _mux
from devices.logo_ciclo import (_Ciclo, _avanza_bloques_con_estado, _bloques_con_salida_normal, _salidas_y_temporizadores, _valores_ai)

# Tipos (de contactos) de los bloques cuya salida es analógica: llevan en su salida el valor AQ y no un 0 o un 1
_ANALOGICOS = ("LD_AMP", "LD_MATE", "LD_MUX", "LD_RAMPA", "LD_FILTRO", "LD_MAXMIN", "LD_MEDIO")
_ENTRADAS_SIN_CONECTAR = {"AND": True, "NAND": True, "OR": False, "NOR": False, "XOR": False, "NOT": False}


def _puerta(nombre, entradas):
    """Salida de una función lógica básica con sus entradas (ya con el valor de las que están sin conectar)."""
    if nombre in ("AND", "NAND"):
        r = all(entradas)
    elif nombre in ("OR", "NOR"):
        r = any(entradas)
    elif nombre == "XOR":
        r = sum(bool(e) for e in entradas) % 2 == 1
    else:                                                  # NOT
        return not entradas[0]
    return (not r) if nombre in ("NAND", "NOR") else r


class _HojaFD:
    """Una hoja de diagrama de funciones en un ciclo, con la misma interfaz que `_Hoja` (viva, analogica, red, de_tipo, puntos, salida_amp...)
    para que las fases del diagrama de contactos sirvan también aquí. `hoja.comps` son copias de los elementos con el tipo de su equivalente de
    contactos (las entradas y las funciones lógicas conservan el suyo)."""

    @staticmethod
    def _proxy(c):
        """Copia del elemento con el tipo que da su lógica: tecla, estado 0 y estado 1 son entradas (los estados con su constante)."""
        tipo = c["type"]
        if tipo in FD_ALIAS and FD_ALIAS[tipo] == "FD_IN":
            return dict(c, type="FD_IN", label=FD_FIJAS.get(tipo, c["label"]))
        if tipo in FD_BASE and tipo not in ("FD_IN", "FD_AIN"):
            return dict(c, type=FD_BASE[tipo])
        return c

    def __init__(self, ciclo, si, hoja):
        self.c, self.si, self.sim = ciclo, si, ciclo.sim
        self.originales = {c["id"]: c for c in hoja.comps}
        self.proxys = [self._proxy(c) for c in hoja.comps]
        self.hoja = SimpleNamespace(comps=self.proxys)
        self.puntos = {}                             # red -> cuántos puntos tiene (una entrada sola está sin conectar)
        for (sj, _), n in self.sim.pt_net.items():
            if sj == si:
                self.puntos[n] = self.puntos.get(n, 0) + 1
        self.dig = set(ciclo.tim.get("fd_dig", {}).get(si, ()))   # redes a 1 (solo esas); parte de las del ciclo anterior: así una realimentación retiene su valor
        self.ana = {}                                # red -> señal analógica
        self.salida_amp = {}                         # etiqueta del bloque con salida analógica -> su AQ (None sin señal)

    def red(self, comp):
        """Redes de las entradas del elemento (las de su equivalente de contactos: sin el terminal de salida)."""
        return [self.sim.pt_net[(self.si, p)] for p in term_points(comp)]

    def red_salida(self, comp):
        """Red del terminal de salida de un elemento del diagrama de funciones (el último terminal; el de una entrada es el único)."""
        original = self.originales[comp["id"]]
        return self.sim.pt_net[(self.si, term_points(original)[-1])]

    def viva(self, n):
        return n in self.dig

    def analogica(self, n):
        return self.ana.get(n)

    def de_tipo(self, *tipos):
        return [c for c in self.proxys if c["type"] in tipos]


def _entrada(h, comp):
    """Valor lógico que da una entrada (I1, Q1, M1, una tecla, Hi, Lo o un bloque)."""
    return h.c.activo(comp["label"])


def _senales_funciones(h):
    """Repite hasta que se asienten: entradas, funciones lógicas y bloques analógicos. Deja `h.dig`, `h.ana` y `h.salida_amp`."""
    c = h.c
    valores_ai = _valores_ai(h.sim)
    amplificadores, matematicas, multiplexores = h.de_tipo("LD_AMP"), h.de_tipo("LD_MATE"), h.de_tipo("LD_MUX")
    rampas, registrados = h.de_tipo("LD_RAMPA"), h.de_tipo("LD_FILTRO", "LD_MAXMIN", "LD_MEDIO")
    puertas = [p for p in h.proxys if p["type"] in FD_PUERTAS]
    analogicos = [p for p in h.proxys if p["type"] in _ANALOGICOS]
    bloques_digitales = [p for p in h.proxys if p["type"] in FD_BASE.values() and p["type"] not in _ANALOGICOS and p["type"] not in ("LD_NO", "LD_COIL", "LD_AI", "LD_AQ")]
    salidas = [p for p in h.proxys if p["type"] in ("LD_COIL", "LD_AQ")]                   # la señal que reciben sigue por su terminal de salida
    ntotal = len(puertas) + len(analogicos) + len(salidas) + 3
    for _ in range(ntotal):
        dig, ana = set(), {}
        for comp in h.proxys:
            tipo = comp["type"]
            if tipo == "FD_IN":
                if _entrada(h, comp):
                    dig.add(h.red_salida(comp))
            elif tipo == "FD_AIN":
                et = comp["label"]
                if et in LOGO_AI_TODAS:
                    k = LOGO_AI_TODAS.index(et)
                    ana[h.red_salida(comp)] = int(round(max(0.0, min(10.0, valores_ai[k] if k < len(valores_ai) else 0.0)) * 100))
                elif h.salida_amp.get(et) is not None:
                    ana[h.red_salida(comp)] = h.salida_amp[et]
        for comp in bloques_digitales:                          # los bloques con estado dan la salida del ciclo anterior
            if c.tim[comp["id"]].get("out"):
                dig.add(h.red_salida(comp))
        for comp in analogicos:
            v = h.salida_amp.get(comp["label"])
            if v is not None:
                ana[h.red_salida(comp)] = v
        for comp in puertas:                                    # funciones lógicas con las señales del paso anterior
            nombre = FD_PUERTAS[comp["type"]]
            por_omision = _ENTRADAS_SIN_CONECTAR[nombre]
            entradas = [(h.viva(n) if h.puntos[n] >= 2 else por_omision) for n in h.red(comp)[:-1]]        # sin el terminal de salida
            if _puerta(nombre, entradas):
                dig.add(h.red_salida(comp))
        for comp in salidas:
            entrada, salida = h.red(comp)[0], h.red_salida(comp)
            if entrada in h.dig:
                dig.add(salida)
            if entrada in h.ana:
                ana[salida] = h.ana[entrada]
        anterior = (h.dig, h.ana, h.salida_amp)
        h.dig, h.ana = dig, ana                                 # los amplificadores y demás leen ya las señales nuevas
        nuevas = {a["label"]: _amplificador(a, c.tim[a["id"]], h.analogica(h.red(a)[0])) for a in amplificadores}
        for m in matematicas:
            nuevas[m["label"]] = _mate(m, c.tim[m["id"]], h.viva(h.red(m)[0]), h.salida_amp)
        for m in multiplexores:
            e, s1, s2 = (h.viva(n) for n in h.red(m))
            nuevas[m["label"]] = _mux(m, c.tim[m["id"]], e, s1, s2, h.salida_amp)
        for r in rampas:
            nuevas[r["label"]] = c.tim[r["id"]].setdefault("aq", 0)
        for r in registrados:
            nuevas[r["label"]] = c.tim[r["id"]].setdefault("aq", None)
        h.salida_amp = nuevas
        if (dig, ana, nuevas) == anterior:
            break


def _estados_de_entradas(h):
    """Anota el valor de cada entrada y de cada función lógica (para el dibujo) y guarda el valor de las entradas analógicas."""
    c = h.c
    for comp in h.proxys:
        tipo = comp["type"]
        if tipo == "FD_IN":
            c.estado[comp["id"]] = h.red_salida(comp) in h.dig
        elif tipo == "FD_AIN":
            c.tim.setdefault(comp["id"], {})["ax"] = h.analogica(h.red_salida(comp))
            c.estado[comp["id"]] = c.tim[comp["id"]]["ax"] is not None
        elif tipo in FD_PUERTAS:
            c.estado[comp["id"]] = h.red_salida(comp) in h.dig


def _marca_redes(h):
    """Anota las redes de la hoja con señal lógica a 1 o con señal analógica (para colorear los cables)."""
    for (sj, _), n in h.sim.pt_net.items():
        if sj == h.si and n in h.dig:
            h.c.con_tension.add(n)
        elif sj == h.si and n in h.ana:
            h.c.con_analogica.add(n)


def ciclo_funciones(sim, entradas, salidas, dt=0.0, tim=None, memorias=None):
    """Ciclo de programa con las hojas de diagrama de funciones simuladas. Devuelve las nuevas salidas y bits de memoria y deja en
    `sim.ladder_on` las redes a 1 y en `sim.ladder_analog` las que llevan señal analógica (para colorear los cables)."""
    c = _Ciclo(sim, entradas, salidas, dt, {} if tim is None else tim, memorias)
    for si, hoja in enumerate(sim.sheets):
        if hoja.simulada_en("funciones"):
            h = _HojaFD(c, si, hoja)
            _senales_funciones(h)
            _estados_de_entradas(h)
            _avanza_bloques_con_estado(h)
            _bloques_con_salida_normal(h)
            _salidas_y_temporizadores(h)
            _marca_redes(h)
            c.tim.setdefault("fd_dig", {})[si] = frozenset(h.dig)
    sim.ladder_on = frozenset(c.con_tension)
    sim.ladder_analog = frozenset(c.con_analogica)
    c.tim["avisos"] = c.avisos
    return c.q, c.m
