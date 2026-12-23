"""Siemens LOGO! 8 230RCE (6ED1052-1FB00-0BA8), el PLC de los esquemas.

Terminales (por este orden): L1 y N (alimentación 115..240 V CA/CC), I1..I8 (entradas: están activas con tensión entre la
entrada y N) y los dos contactos de cada una de las cuatro salidas de relé Q1..Q4 (Q1.1, Q1.2, Q2.1...): cada salida se
comporta como un contacto que une sus dos terminales cuando el relé está activado.

El estado vive en `sim.dev_state[id]`: `q` (cuatro booleanos, las salidas) e `i` (las ocho entradas leídas). Sin alimentación
las salidas están abiertas. El programa que gobierna las salidas todavía no existe: de momento `q` solo lo cambian las pruebas.
"""
from dispositivos import Dispositivo, registrar
from devices.logo_base import N_ENTRADAS, N_EXP, N_MEMORIAS, N_Q, N_SALIDAS, TYPE, TYPE_EXP, _rellena, cpu, est, modulo, modulo_operativo
from devices.logo_ciclo import ciclo
from devices.logo_funciones import ciclo_funciones
from devices.logo_grafcet import ciclo_grafcet
from devices.logo_bloques import estado_temporizador, texto_amplificador, texto_comparador, texto_contador, texto_error_mate, texto_mate, texto_pwm, texto_salida_analogica, texto_temporizador, texto_umbral, texto_vigilancia  # noqa: F401  (los usan los símbolos)


@registrar(TYPE)
class Logo(Dispositivo):
    ventana = "devices.logo_win:LogoWindow"            # frontal con las teclas de cursor (doble clic al simular)

    def entradas(self, c, nets, uf, fase=None):
        """Las ocho entradas: activas con un potencial en I distinto del de N."""
        pn = fase(nets[1]) if fase else None
        return tuple(pn is not None and fase(nets[2 + k]) not in (None, pn) for k in range(N_ENTRADAS))

    def entradas_analogicas(self, c, nets, uf, analog):
        """AI1 y AI2 son I7 e I8 y AI3 y AI4 son I1 e I2, según el desplegable `ai` (0, 2 o 4): la lectura es la señal analógica en
        esa entrada respecto a N (o M); hace falta que N/M y la entrada lleven señal analógica, es decir, A0- en N/M y A0+ en la entrada."""
        n = int(c.get("ai", 0))
        if n not in (2, 4):
            return ()
        ref = analog.get(uf.find(nets[1]))
        valores = []
        for entrada in ("I7", "I8", "I1", "I2")[:n]:
            v = analog.get(uf.find(nets[1 + int(entrada[1:])]))
            valores.append(0.0 if v is None or ref is None else max(0.0, v - ref))
        return valores

    def salida(self, sim, c, en):
        return en

    def etapa(self, sim, c, en):
        if not en:
            return (False,) * N_SALIDAS
        return tuple(_rellena(est(sim, c)["q"], N_Q)[:N_SALIDAS])

    def uniones(self, sim, c, nets):
        q = sim.dev_etapa.get(c["id"]) or (False,) * N_SALIDAS
        return [(nets[10 + 2 * k], nets[11 + 2 * k]) for k in range(N_SALIDAS) if q[k]]

    def paso(self, sim, c, en, dt):
        """Un ciclo de programa por paso: lee las entradas y recalcula las salidas con las hojas de diagrama de contactos."""
        st = est(sim, c)
        if c["id"] != cpu(sim)["id"]:                              # solo se ejecuta el programa en la primera CPU del proyecto
            st["q"] = [False] * N_Q
            st["i"] = [False] * N_ENTRADAS
            return
        if not en:
            st["q"] = [False] * N_Q
            st["i"] = [False] * N_ENTRADAS
            sim.ladder_on = sim.ladder_analog = frozenset()
            sim.ladder_estado = {}
            sim.grafcet_t = {}
            sim.grafcet_c = {}
            st["tim"] = {}
            st["m"] = [False] * N_MEMORIAS
            st["arrancado"] = False
            return
        st["i"] = _rellena(sim.last.dev_in.get(c["id"]), N_ENTRADAS)
        mod = modulo(sim)                                  # entradas I9..I12: las del módulo de ampliación, si funciona
        ext = _rellena(sim.last.dev_in.get(mod["id"]), N_EXP) if mod and modulo_operativo(sim, mod) else [False] * N_EXP
        from catalogo import LOGO_ARRANQUE
        mem = list(_rellena(st.get("m"), N_MEMORIAS))
        mem[int(LOGO_ARRANQUE[1:]) - 1] = not st.get("arrancado")          # M8: solo en el primer ciclo tras alimentar la CPU
        programa = (ciclo_funciones if any(h.simulada_en("funciones") for h in sim.sheets)
                    else ciclo_grafcet if any(h.simulada_en("grafcet") for h in sim.sheets) else ciclo)     # el lenguaje de las hojas simuladas
        st["q"], st["m"] = programa(sim, st["i"] + ext, st["q"], dt, st.setdefault("tim", {}), mem)
        if programa is ciclo_grafcet:
            st["tim"].pop("avisos", None)                      # el GRAFCET no tiene textos de aviso
        st["arrancado"] = True

    def indicadores(self, live, c):
        q = live.dev_etapa.get(c["id"]) or (False,) * N_SALIDAS
        return [(f"Q{k + 1}", bool(q[k]), False) for k in range(N_SALIDAS)]


registrar("LOGO24")(Logo)                          # la CPU de 24 V se comporta igual


@registrar("LOGO24T")
class LogoTransistor(Logo):
    """LOGO!8 24 CE: igual que las demás CPU (mismo programa y mismas entradas), pero sus cuatro salidas son a transistor: cada una tiene un
    terminal Q y uno M (Q1 y M, Q2 y M...) y, cuando la salida está activa, ese par se comporta como una fuente de tensión continua (Q es + y M
    es -). Con la salida desactivada no dan nada."""

    def uniones(self, sim, c, nets):
        return ()

    def fuentes(self, sim, c, nets):
        q = sim.dev_etapa.get(c["id"]) or (False,) * N_SALIDAS
        res = []
        for k in range(N_SALIDAS):
            if q[k]:
                res += [("+", nets[10 + 2 * k]), ("-", nets[11 + 2 * k])]
        return res


@registrar("LOGO_AM2_EA")
class LogoAM2EA(Dispositivo):
    """Módulo de ampliación LOGO! AM2: dos entradas analógicas de tensión (U1 con M1 y U2 con M2) que dan al programa AI5 y AI6 (0 a 10 V =
    0 a 1000). Como las entradas analógicas de la CPU, para que funcionen sus M tienen que estar a una señal negativa o M común. Hace falta que
    el módulo esté alimentado y que la CPU exista y esté alimentada. Las dos parejas L+ y M de arriba están unidas por dentro; I1 e I2
    (corriente) no se usan."""

    def uniones(self, sim, c, nets):
        return [(nets[0], nets[2]), (nets[1], nets[3])]

    def entradas_analogicas(self, c, nets, uf, analog):
        valores = []
        for u, m in ((nets[6], nets[5]), (nets[9], nets[8])):
            vu, vm = analog.get(uf.find(u)), analog.get(uf.find(m))
            valores.append(0.0 if vu is None or vm is None else max(0.0, vu - vm))
        return valores


@registrar("LOGO_AM2")
class LogoAM2(Dispositivo):
    """Módulo de ampliación LOGO! AM2: dos salidas analógicas de tensión (U1+ con M1 y U2+ con M2) que dan lo que la CPU recibe en AQ1 y AQ2
    (0 a 1000 = 0 a 10 V). Hace falta que esté alimentado (L+ y M) y que la CPU exista y esté alimentada. Las dos parejas L+ y M de arriba
    están unidas por dentro. Las entradas de corriente I1 e I2 no se usan."""

    def uniones(self, sim, c, nets):
        return [(nets[0], nets[2]), (nets[1], nets[3])]

    def salidas_analogicas(self, sim, c):
        return ((4, _tension_aq(sim, "AQ1")), (5, 0.0), (7, _tension_aq(sim, "AQ2")), (8, 0.0))


def _tension_aq(sim, etiqueta):
    """Tensión (V) que da la salida analógica `etiqueta` (AQ1 o AQ2): el valor que le llega al bloque de salida analógica del programa, de 0 a 1000
    para 0 a 10 V (se satura); 0 V si no hay bloque, no llega señal o la CPU no está funcionando."""
    cp = cpu(sim)
    last = getattr(sim, "last", None)
    if cp is None or last is None or not last.energized.get(cp["id"]):
        return 0.0
    tim = (sim.dev_state.get(cp["id"]) or {}).get("tim", {})
    for hoja in sim.sheets:
        if not hoja.simulada_en():
            continue
        for comp in hoja.comps:
            if comp["type"] in ("LD_AQ", "FD_AOUT") and comp["label"] == etiqueta:
                ax = (tim.get(comp["id"]) or {}).get("ax")
                return 0.0 if ax is None else max(0.0, min(10.0, ax / 100.0))
    return 0.0


@registrar("LOGO_EXP24")
@registrar(TYPE_EXP)
class LogoExp(Dispositivo):
    """Módulo de ampliación LOGO! DM8 230R: L1, N, cuatro entradas (I9..I12) y cuatro salidas de relé (Q5..Q8). Para que funcione
    tiene que estar alimentado y existir la CPU (alimentada): sus salidas son las Q5..Q8 del programa de la CPU."""

    def entradas(self, c, nets, uf, fase=None):
        pn = fase(nets[1]) if fase else None
        return tuple(pn is not None and fase(nets[2 + k]) not in (None, pn) for k in range(N_EXP))

    def salida(self, sim, c, en):
        return en

    def etapa(self, sim, c, en):
        cp = cpu(sim)
        if not en or cp is None or not sim.last.energized.get(cp["id"]):
            return (False,) * N_EXP
        return tuple(_rellena(sim.dev_state.get(cp["id"], {}).get("q"), N_Q)[N_SALIDAS:])

    def uniones(self, sim, c, nets):
        q = sim.dev_etapa.get(c["id"]) or (False,) * N_EXP
        return [(nets[6 + 2 * k], nets[7 + 2 * k]) for k in range(N_EXP) if q[k]]
