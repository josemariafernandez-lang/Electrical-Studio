"""Motor de simulación de esquemas (sin dependencias gráficas).

Idea:
  1. Los terminales y extremos de cable que coinciden en coordenadas forman
     "redes" (nets), hoja por hoja. Un extremo apoyado en mitad de otro cable
     también conecta.
  2. En cada evaluación, los polos cerrados unen redes.
  3. Cada fuente aporta un potencial con nombre (L, N, L1, L2, L3...). Las
     fuentes con el mismo nombre son el mismo potencial aunque estén en hojas
     distintas. Una red con dos potenciales distintos es un cortocircuito.
  4. Una carga de 2 terminales se activa si sus terminales están en redes con
     potenciales distintos. Un motor trifásico gira si sus tres terminales
     están en L1, L2 y L3 (en cualquier orden).
  5. Las bobinas actualizan sus contactos (misma etiqueta, en cualquier hoja)
     y se repite hasta que el estado es estable.

El simulador acepta una hoja suelta (Project) o un proyecto con varias (Document).
"""
import neumatica
import devices  # noqa: F401  (registra los dispositivos reales: CT-MFS.21S, RE7ML11BU, GRT8-M1, -X1 y -K1)
from dispositivos import REGISTRO as DISP
from model import BLOWABLE, DISCONNECTORS, COUNTER_DEFAULTS, DETECTORS, MAGNETOS, MANUAL_SWITCHES, RELEASE_COILS, PROTECTION, THERMALS, TYPES, DEFAULT_CLOSED, SELECTORS, TIMED, TIMERS, TRIP_TYPES, SegmentIndex, term_points

# Contactos de la biblioteca que siguen a un dispositivo real de su misma etiqueta (R1 o R2)
CONTACTOS = frozenset({"CONT_NO", "CONT_NC", "CONT_CO", "CONT_P2", "CONT_P3", "CONT_P4"}) | frozenset(TIMED)

# pulsan mientras se mantiene el ratón; los otros (interruptores, setas) se quedan accionados
HELD = {"PB_NO", "PB_NC", "LS_NO", "LS_NC", "LS_CO", "PEDAL_NO", "PEDAL_NC"}
LATCHED = {"SW_NO", "ESTOP_NO", "ESTOP_NC", "KEY_NO", "KEY_NC", "THERMO", "PRESS", "BARR_REFLEX"} | set(MANUAL_SWITCHES) | set(DETECTORS)
ACTUATORS = HELD | LATCHED
MAX_SETTLE = 15   # impar a propósito: un circuito oscilante vibra en cada paso
PHASES_3 = {"L1", "L2", "L3"}
TRANSFORMERS = ("TR1", "TR3")      # dejan pasar el potencial de cada terminal del primario al del secundario
# Fuentes de alimentación: terminales (0 = el primero) de las entradas y de las salidas + y -
PSUS = {"PSU1": dict(inputs=(0, 1), outputs=(2, 3)), "PSU3": dict(inputs=(0, 1, 2), outputs=(3, 4))}


class UnionFind:
    def __init__(self, n=0):
        self.p = list(range(n))

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


class Result:
    """Resultado de una evaluación."""
    def __init__(self):
        self.energized = {}    # id de carga -> bool
        self.motor_on = {}     # id de motor -> bool
        self.motor_dir = {}    # id de motor trifásico -> +1 (L1,L2,L3) o -1 (invertido)
        self.analog = {}       # raíz de red -> tensión de la señal analógica (V)
        self.ai = {}           # id de dispositivo -> sus entradas analógicas (V)
        self.short = False     # dos potenciales distintos unidos
        self.uf = None
        self.root_phase = {}   # raíz de red -> nombre del potencial (si es único)
        self.dev_in = {}       # id de dispositivo real -> sus entradas de control (ver dispositivos.py)


class Simulator:
    def __init__(self, project):
        self.project = project
        self.sheets = list(getattr(project, "sheets", None) or [project])
        self.pressed = set()      # ids de pulsadores accionados
        self.logo_teclas = set()  # teclas de cursor del LOGO! pulsadas en su ventana ("C1↑"...)
        self.toff_armed = {}      # id TOFF -> la salida sigue activa tras perder la bobina
        self.tstate = {}          # id TONOFF -> estado de la salida
        self.dev_state = {}       # id de dispositivo real -> su estado interno (diccionario propio)
        self.analogicas = {}      # etiqueta -> valor analógico que la instalación da al esquema (p. ej. °C del E5CN)
        self.dev_etapa = {}       # id de dispositivo real -> instantánea que usan sus contactos
        self._etapa_new = {}
        self._dev_in = {}         # entradas de control de la evaluación en curso
        self.latch = {}           # id relé biestable o telerruptor -> estado
        self.imp_prev = {}        # id telerruptor -> bobina alimentada en la evaluación anterior
        self.sel_pos = {}         # id de conmutador/selector -> posición
        self.switch_on = set()    # ids de interruptores/seccionadores cerrados
        self.tripped = set()      # etiquetas de relés térmicos disparados
        self.count = {}           # id contador -> valor actual
        self.cout = {}            # id contador -> salida (ON/OFF con histéresis)
        self.cprev = {}           # id contador -> entradas CU/CD/C anteriores (para los flancos)
        self.fed = {}             # etiqueta de temporizador -> su bobina está alimentada
        self.outputs = {}         # etiqueta -> estado de salida (bobina/temporizador)
        self.timer_el = {}        # id temporizador -> segundos acumulados
        self.cyl_pos = {}         # id cilindro -> posición del vástago (0 contraído, 1 expandido)
        self.cyl_est = {}         # id cilindro -> posición que recuerda su válvula biestable
        self.cyl_dest = {}        # id cilindro -> hacia dónde empuja su válvula (1 expandir, 0 retraer, None bloqueada)
        self.cyl_vpos = {}        # id cilindro -> cuadro de su válvula frente a las tomas (ver neumatica.posicion_valvula)
        self.det_cil = frozenset()   # etiquetas de los detectores de los cilindros que están accionados (siguen a los finales de carrera y detectores con esa etiqueta)
        self.last = Result()
        self.grafcet_c = {}            # contador de GRAFCET (C1...) -> su valor
        self.grafcet_t = {}            # temporizador de GRAFCET (T1...) -> segundos que lleva contando
        self.ladder_estado = {}        # id de contacto o bobina del programa -> cerrado / con tensión (último ciclo)
        self.ladder_analog = frozenset()   # redes con señal analógica en las hojas de diagrama de contactos
        self.ladder_on = frozenset()   # redes con tensión en las hojas de diagrama de contactos (el programa del PLC)
        self._build_topology()
        self._settle()

    # --- topología ---------------------------------------------------------
    def _build_topology(self):
        self._build_nets()
        self._clasifica_componentes()

    def _build_nets(self):
        """Une cables, terminales y conexiones entre hojas en redes compactas: deja `pt_net` ((hoja, punto) -> red) y `n_nets`."""
        pts = {}                  # (hoja, punto) -> índice

        def node(si, p):
            k = (si, p)
            if k not in pts:
                pts[k] = len(pts)
            return pts[k]

        edges = []
        segs = {}
        for si, pr in enumerate(self.sheets):
            segs[si] = []
            for w in pr.wires:
                a, b = (w["x1"], w["y1"]), (w["x2"], w["y2"])
                edges.append((node(si, a), node(si, b)))
                segs[si].append((a, b))
            for c in pr.comps:
                for p in term_points(c):
                    node(si, p)

        uf = UnionFind(len(pts))
        for a, b in edges:
            uf.union(a, b)
        # extremos o terminales apoyados en mitad de un cable (de su misma hoja)
        index = {si: SegmentIndex(sg) for si, sg in segs.items()}
        for (si, p), i in list(pts.items()):
            for a, b in index[si].through(p):
                uf.union(i, pts[(si, a)])

        # conexiones entre hojas: salida y entrada se unen si coinciden el nombre y las hojas
        # (la salida apunta a la hoja de la entrada y la entrada a la hoja de la salida;
        # una hoja vacía es la propia, así que dentro de una misma hoja basta el nombre)
        outs, ins = [], []
        for si, pr in enumerate(self.sheets):
            for c in pr.comps:
                if c["type"] in ("CONN_OUT", "CONN_IN"):
                    name = (c.get("label") or "").strip()
                    hoja = (c.get("hoja") or "").strip() or pr.name
                    p = term_points(c)[0]
                    (outs if c["type"] == "CONN_OUT" else ins).append(
                        (name, pr.name, hoja, pts[(si, p)]))
        programa = {pr.name for pr in self.sheets if pr.es_programa}      # las hojas de programa (contactos, funciones, GRAFCET) no se unen con otras hojas
        for n_o, own_o, h_o, i_o in outs:
            for n_i, own_i, h_i, i_i in ins:
                if n_o and n_o == n_i and h_o == own_i and h_i == own_o and (own_o == own_i or not {own_o, own_i} & programa):
                    uf.union(i_o, i_i)

        # redes compactas
        roots = {}
        self.pt_net = {}
        for k, i in pts.items():
            r = uf.find(i)
            if r not in roots:
                roots[r] = len(roots)
            self.pt_net[k] = roots[r]
        self.n_nets = len(roots)

    def _clasifica_componentes(self):
        """Reparte los componentes según su tipo (interruptores, cargas, motores, dispositivos, fuentes...) con las redes de sus terminales."""
        self.switches = []   # (comp, [(netA, netB), ...])  un par por polo
        self.loads = []      # (comp, netA, netB)
        self.motors = []     # (comp, [n0, n1, n2])
        self.selectors = []  # (comp, nets)
        self.counters = []   # (comp, [A1, CU/C, CD/DIR, LD, RST, A2])
        self.bistables = []  # (comp, [A1, B1, A2])
        self.timer_kinds = {}  # etiqueta -> tipos de temporizador que la llevan
        self.changeovers = []  # (comp, [común, reposo NC, accionado NA])
        self.sensors = []      # (comp, [red -, red +] o [A, B]) de las sondas PT100 y termopares
        self.dev_nets = {}     # id de dispositivo real -> sus redes por terminal
        self.dualnos = []      # (comp, [común, izquierdo, derecho]): dos contactos NA con un común (SUB1/SUB2 del E5CN)
        self.devices = []      # (comp, nets) de los dispositivos reales (CT-MFS.21S...)
        self.dev_labels = {}   # etiqueta -> dispositivos reales que la llevan
        self.meters = {}     # id de voltímetro -> sus redes (+, -)
        self.sources = []    # (fase, net)
        self.links = []      # (netA, netB) uniones permanentes: los transformadores dejan pasar el potencial
        self.psus = []       # (comp, nets) de las fuentes de alimentación: dan + y - cuando se alimentan
        self.by_id = {}      # id -> mando (pulsador, seta, interruptor, selector)
        self.breakers = {}            # etiqueta -> ids de interruptores magnetotérmicos
        self.protect_labels = set()   # etiquetas de dispositivos de protección (su disparo no «acciona» contactos normales)
        self.cilindros = []  # cilindros neumáticos con su válvula y detectores (se mueven con las bobinas de su etiqueta)
        self.actuators = {}  # etiqueta -> [(comp)] pulsadores, finales de carrera e interruptores
        for si, pr in enumerate(self.sheets):
            for c in pr.comps:
                info = TYPES[c["type"]]
                kind = info["kind"]
                nets = [self.pt_net[(si, p)] for p in term_points(c)]
                if kind == "detector":
                    # 2 hilos: conduce entre sus dos bornes; 3 hilos: la salida S se une
                    # a + (PNP, por defecto) o a - (NPN)
                    if len(nets) == 3:
                        poles = [(nets[2], nets[1] if c.get("npn") else nets[0])]
                    else:
                        poles = [(nets[0], nets[1])]
                    self.switches.append((c, poles))
                elif kind == "switch":
                    self.switches.append(
                        (c, [(nets[i], nets[i + 1]) for i in range(0, len(nets) - len(nets) % 2, 2)]))
                elif kind == "bistable":
                    self.bistables.append((c, nets))
                elif kind == "counter":
                    self.counters.append((c, nets))
                elif kind == "selector":
                    self.selectors.append((c, nets))
                elif kind == "changeover":
                    self.changeovers.append((c, nets))
                elif kind == "dualno":
                    self.dualnos.append((c, nets))
                elif kind == "sensor" and c["type"] == "BARR_REFLEX":
                    self.changeovers.append((c, nets[2:]))        # salida conmutada: 3 común, 4 en reposo y 5 con el haz interrumpido
                elif kind == "sensor":
                    self.sensors.append((c, nets))
                elif kind == "load":
                    self.loads.append((c, nets[0], nets[1]))
                    if c["type"] in DISP:
                        self.devices.append((c, nets))
                        self.dev_nets[c["id"]] = nets
                        self.dev_labels.setdefault(c["label"], []).append(c)
                elif kind == "cilindro":
                    self.cilindros.append(c)
                    d0 = neumatica.datos(c)
                    self.cyl_pos[c["id"]] = d0.pos_ini
                    self.cyl_est[c["id"]] = neumatica.estado_inicial(d0)        # la biestable empieza en la posición del vástago
                    self.cyl_vpos[c["id"]] = neumatica.posicion_valvula(d0, False, False, self.cyl_est[c["id"]])
                elif kind == "meter":
                    self.meters[c["id"]] = nets
                elif kind == "motor":
                    self.motors.append((c, nets))
                elif c["type"] == "LD_P":
                    continue                             # la alimentación del programa del PLC no es del esquema eléctrico
                elif kind == "source":
                    for ph, net in zip(info.get("phases") or [info["phase"]], nets):
                        self.sources.append((ph, net))
                elif c["type"] in TRANSFORMERS:
                    n = len(nets) // 2                   # arriba (primario) y abajo (secundario), terminal a terminal
                    self.links.extend((nets[i], nets[i + n]) for i in range(n))
                elif c["type"] in PSUS:
                    self.psus.append((c, nets))
        for si, pr in enumerate(self.sheets):
            for c in pr.comps:
                if c["type"] in ACTUATORS:
                    self.actuators.setdefault(c["label"], []).append(c)
                if c["type"] in PROTECTION:
                    self.protect_labels.add(c["label"])
                if c["type"] in MAGNETOS:
                    self.breakers.setdefault(c["label"], []).append(c["id"])
                if c["type"] in TIMERS and c["type"] not in DISP:
                    # la etiqueta tiene temporizador: sus contactos normales siguen a la bobina y los
                    # temporizados, a su tipo (los de un dispositivo real los decide él, en is_closed)
                    self.timer_kinds.setdefault(c["label"], set()).add(c["type"])
                if c["type"] in ACTUATORS or c["type"] in SELECTORS:
                    self.by_id[c["id"]] = c
        for c, _, _ in self.loads:
            if c["type"] in TIMERS:
                self.timer_el[c["id"]] = 0.0
        self._actualiza_detectores_de_cilindros()

    # --- estado de los elementos --------------------------------------------
    def is_closed(self, c):
        t = c["type"]
        if t in ("LS_NO", "LS_NC", "LS_CO") and c["label"] in self.det_cil:     # lo acciona un detector de cilindro con su etiqueta
            return t != "LS_NC"
        if t == "LS_CO":                     # final de carrera conmutado: pulsado = al NA
            return c["id"] in self.pressed
        if t == "TRIP_OL_CO":                # conmutado de disparo: disparado = al NA
            return c["label"] in self.tripped
        if t in ("PB_NO", "LS_NO", "PEDAL_NO"):
            return c["id"] in self.pressed
        if t in ("PB_NC", "LS_NC", "PEDAL_NC"):
            return c["id"] not in self.pressed
        if t == "BARR_REFLEX":               # haz interrumpido
            return self.detectando(c)
        if t in ("SW_NO", "ESTOP_NO", "KEY_NO", "THERMO", "PRESS") or t in MANUAL_SWITCHES:
            return c["id"] in self.switch_on
        if t in DETECTORS:
            return self.detectando(c) != bool(TYPES[t].get("nc"))
        if t in BLOWABLE:                    # fusible o limitador: sano salvo que haya disparado
            return c["label"] not in self.tripped
        if t in ("ESTOP_NC", "KEY_NC"):
            return c["id"] not in self.switch_on
        if t in CONTACTOS:                   # contacto de la etiqueta de un dispositivo real: lo decide él
            propios = [r for r in (DISP[d["type"]].contacto(self, d, c)
                                   for d in self.dev_labels.get(c["label"], ())) if r is not None]
            if propios:
                return not any(propios) if t.endswith("_NC") else any(propios)
        if t in TIMED:                       # temporizado: sigue a su etiqueta con retardo
            want = {"ON": "TON", "OFF": "TOFF", "ONOFF": "TONOFF"}[TIMED[t][0]]
            on = (want in self.timer_kinds.get(c["label"], ())
                  and bool(self.outputs.get(c["label"], False)))
            return not on if TIMED[t][1] == "NC" else on
        if t == "CONT_CO":                   # conmutado: «cerrado» = accionado (común con NA)
            return self._aux_on(c["label"])
        if t in TRIP_TYPES:                  # señalizan que su aparato (misma etiqueta) ha disparado
            return (c["label"] in self.tripped) == t.endswith("_NO")
        if t in ("CONT_NO", "CONT_P2", "CONT_P3", "CONT_P4"):
            return self._aux_on(c["label"])
        if t == "CONT_NC":
            return not self._aux_on(c["label"])
        if t in THERMALS:
            return c["label"] not in self.tripped
        return t in DEFAULT_CLOSED       # fusibles: siempre cerrados

    def sub_cerrados(self, c):
        """(izquierdo, derecho) de un `CONT_SUB`: siguen a las salidas auxiliares del dispositivo con su etiqueta."""
        for d in self.dev_labels.get(c["label"], ()):
            f = getattr(DISP[d["type"]], "subs", None)
            if f:
                return f(self, d, c)
        return False, False

    def _aux_on(self, label):
        """Contactos normales: con un temporizador de esa etiqueta cambian en cuanto se
        alimenta su bobina, sin esperar a que acabe la cuenta."""
        if label in self.timer_kinds:
            return (self.fed.get(label, False) or self._tripped_actuates(label)
                    or any(c["id"] in (self.switch_on if c["type"] in LATCHED else self.pressed)
                           for c in self.actuators.get(label, ())))
        return self.actuated(label)

    def _tripped_actuates(self, label):
        """Un relé térmico disparado acciona sus contactos; un dispositivo de protección que ha
        disparado no: sus contactos normales siguen a su estado (abierto/cerrado) y solo los de
        disparo señalizan el fallo."""
        return label in self.tripped and label not in self.protect_labels

    def actuated(self, label):
        """¿Está accionado lo que se llama así? Bobina o temporizador activos, pulsador o final
        de carrera pulsado, interruptor cerrado o relé térmico disparado."""
        if self.outputs.get(label, False) or self._tripped_actuates(label):
            return True
        for c in self.actuators.get(label, ()):
            if c["id"] in (self.switch_on if c["type"] in LATCHED else self.pressed):
                return True
        return False

    def evaluate(self):
        """Resultado de la red. Las fuentes de alimentación dan + y - solo si sus entradas tienen tensión, lo que
        depende del propio resultado: se repite añadiendo las que se alimentan hasta que no cambia nada."""
        activas = frozenset()
        for _ in range(len(self.psus) + 2):
            res = self._evaluate(activas)
            # solo se van añadiendo: un cortocircuito causado por una fuente no debe apagarla y volver a encenderla
            nuevas = activas | frozenset(c["id"] for c, nets in self.psus if self._psu_alimentada(c, nets, res))
            if nuevas == activas:
                break
            activas = nuevas
        for c, _ in self.psus:
            res.energized[c["id"]] = c["id"] in activas
        return res

    @staticmethod
    def _psu_alimentada(c, nets, res):
        """¿Tiene la fuente tensión en su entrada? Monofásica: dos potenciales distintos en 1 y 2; trifásica: L1, L2
        y L3 en 1, 2 y 3."""
        n = len(PSUS[c["type"]]["inputs"])
        phs = [res.root_phase.get(res.uf.find(nets[i])) for i in range(n)]
        if None in phs:
            return False
        return set(phs) == PHASES_3 if n == 3 else phs[0] != phs[1]

    def _evaluate(self, psu_on=frozenset()):
        uf = UnionFind(self.n_nets)
        for a, b in self.links:
            uf.union(a, b)
        for c, pole_nets in self.switches:
            if self.is_closed(c):
                for a, b in pole_nets:
                    uf.union(a, b)
        for c, nets in self.devices:                 # contactos internos de los dispositivos (salidas de relé del LOGO!)
            for a, b in DISP[c["type"]].uniones(self, c, nets):
                uf.union(a, b)
        for c, (com, nc, no) in self.changeovers:
            uf.union(com, no if self.is_closed(c) else nc)
        for c, (com, izq, der) in self.dualnos:
            izquierdo, derecho = self.sub_cerrados(c)
            if izquierdo:
                uf.union(com, izq)
            if derecho:
                uf.union(com, der)
        for c, nets in self.selectors:
            for a, b in SELECTORS[c["type"]]["links"][self.position(c)]:
                uf.union(nets[a], nets[b])
        # las fuentes con el mismo nombre son el mismo potencial ideal
        first = {}
        fuentes = list(self.sources)
        for c, nets in self.psus:                    # salidas de las fuentes de alimentación alimentadas: + y -
            if c["id"] in psu_on:
                pos, neg = PSUS[c["type"]]["outputs"]
                fuentes += [("+", nets[pos]), ("-", nets[neg])]
        for c, nets in self.devices:                 # salidas a transistor activas: Q es + y M es -
            fuentes += DISP[c["type"]].fuentes(self, c, nets)
        for ph, net in fuentes:
            if ph in first:
                uf.union(first[ph], net)
            else:
                first[ph] = net
        by_root = {}
        for ph, net in fuentes:
            by_root.setdefault(uf.find(net), set()).add(ph)

        res = Result()
        res.uf = uf
        for r, phs in by_root.items():
            if len(phs) == 1:
                res.root_phase[r] = next(iter(phs))
            else:
                res.short = True

        def phase(net):
            return res.root_phase.get(uf.find(net))

        for c, a, b in self.loads:
            pa, pb = phase(a), phase(b)
            res.energized[c["id"]] = pa is not None and pb is not None and pa != pb
        res.coils2 = {}
        for c, (a1, b1, a2) in self.bistables:
            pc = phase(a2)
            seton = phase(a1) is not None and pc is not None and phase(a1) != pc
            reset = phase(b1) is not None and pc is not None and phase(b1) != pc
            res.coils2[c["id"]] = (seton, reset)
            res.energized[c["id"]] = seton or reset
        res.cin = {}
        for c, nets in self.counters:                # entradas respecto a A2
            pc = phase(nets[5])
            on = [phase(n) is not None and pc is not None and phase(n) != pc for n in nets[:5]]
            res.cin[c["id"]] = on
            res.energized[c["id"]] = on[0]
        for c, nets in self.devices:                 # entradas de control de los dispositivos reales
            res.dev_in[c["id"]] = DISP[c["type"]].entradas(c, nets, uf, phase)
            en = DISP[c["type"]].alimentacion(c, nets, phase)
            if en is not None:
                res.energized[c["id"]] = bool(en)
            if res.energized.get(c["id"]):           # salidas analógicas del dispositivo
                for k, v in DISP[c["type"]].salidas_analogicas(self, c):
                    res.analog[uf.find(nets[k])] = v
        for c, nets in self.devices:                 # entradas analógicas: ya están todas las señales analógicas de la red
            ai = DISP[c["type"]].entradas_analogicas(c, nets, uf, res.analog)
            if ai:
                res.ai[c["id"]] = ai
        for c, nets in self.motors:
            feed = TYPES[c["type"]].get("feed", (0, 1, 2))
            phs = [phase(nets[i]) for i in feed]
            if len(feed) == 3:                       # trifásico: L1, L2 y L3 en cualquier orden
                ok = set(phs) == PHASES_3
                res.motor_on[c["id"]] = ok
                if ok:                               # sentido: orden cíclico de las fases en U, V, W
                    res.motor_dir[c["id"]] = 1 if (phs[1], phs[2]) in (("L2", "L3"), ("L3", "L1"), ("L1", "L2")) else -1
            else:                                    # monofásico o continua: dos potenciales distintos
                res.motor_on[c["id"]] = None not in phs and phs[0] != phs[1]
        return res

    def _timer_output(self, c, en):
        """Salida de un temporizador según su tipo y el estado de su bobina."""
        cid, t = c["id"], c["type"]
        d, off = c.get("delay", 0.0), c.get("delay_off", 5.0)
        el = self.timer_el.get(cid, 0.0)
        if t == "TON":                                       # a la conexión
            return en and el >= d
        if t in DISP:                                        # dispositivo real (CT-MFS.21S...): lo decide él
            return DISP[t].salida(self, c, en)
        if t == "TOFF":                                      # a la desconexión
            if en:
                self.toff_armed[cid] = True
            return en or self.toff_armed.get(cid, False)
        if t == "TONOFF":                                    # a la conexión y a la desconexión
            return self.tstate.get(cid, False)
        return en and d + off > 0 and el % (d + off) < d     # FLASH: activo y luego inactivo

    def _release_breakers(self, res):
        """Bobinas de mínima tensión (sin alimentar) y de apertura (alimentadas): mantienen
        abierto el interruptor magnetotérmico de su misma etiqueta. Devuelve si abrieron alguno."""
        opened = False
        for c, _, _ in self.loads:
            opens_when = RELEASE_COILS.get(c["type"])
            if opens_when is None or bool(res.energized[c["id"]]) != opens_when:
                continue
            for bid in self.breakers.get(c["label"], ()):
                if bid in self.switch_on:
                    self.switch_on.discard(bid)
                    opened = True
        return opened

    def _outputs_from(self, res):
        energized = res.energized
        out = {}
        fed = {}
        self._dev_in = res.dev_in
        self._etapa_new = {c["id"]: DISP[c["type"]].etapa(self, c, bool(energized[c["id"]]))
                           for c, _ in self.devices}
        for c, _, _ in self.loads:
            if c["type"] in TIMERS and c["type"] not in DISP:
                fed[c["label"]] = fed.get(c["label"], False) or bool(energized[c["id"]])
        self._fed_new = fed
        for c, _, _ in self.loads:                     # telerruptor: cada impulso cambia el estado
            if c["type"] == "TELERR":
                cid, now = c["id"], energized[c["id"]]
                if now and not self.imp_prev.get(cid, False):
                    self.latch[cid] = not self.latch.get(cid, False)
                self.imp_prev[cid] = now
                out[c["label"]] = out.get(c["label"], False) or self.latch.get(cid, False)
        for c, _ in self.counters:
            out[c["label"]] = self._counter_step(c, res.cin[c["id"]]) or out.get(c["label"], False)
        for c, _ in self.bistables:                    # biestable: A1 conecta, B1 desconecta
            seton, reset = res.coils2[c["id"]]
            if reset:
                self.latch[c["id"]] = False
            elif seton:
                self.latch[c["id"]] = True
            out[c["label"]] = out.get(c["label"], False) or self.latch.get(c["id"], False)
        for c, _, _ in self.loads:
            if c["type"] in ("COIL", "VALVE"):      # la electroválvula también mueve contactos
                on = energized[c["id"]]
            elif c["type"] in TIMERS:
                on = self._timer_output(c, energized[c["id"]])
            else:
                continue
            out[c["label"]] = out.get(c["label"], False) or on
        for etiqueta in self.det_cil:                  # los detectores de los cilindros actúan como bobinas de su etiqueta
            out[etiqueta] = True
        return out

    def _actualiza_detectores_de_cilindros(self):
        activos = set()
        for c in self.cilindros:
            d = neumatica.datos(c)
            activos |= neumatica.sensores_activos(d, self.cyl_pos.get(c["id"], 0.0)) | neumatica.vacuostato_activo(d, self.cyl_dest.get(c["id"]))
        self.det_cil = frozenset(activos)

    def detectando(self, c):
        """¿Está accionado el detector o la barrera `c`? (lo ha accionado el usuario o lo acciona un detector de cilindro con su misma etiqueta)"""
        return c["id"] in self.switch_on or c["label"] in self.det_cil

    def _counter_step(self, c, inp):
        """Contador: con A1-A2 alimentado cuenta flancos de CU/CD (o C según DIR), LD carga PV
        y RST pone a cero. Sin alimentación se pierde la cuenta. Devuelve la salida: ON cuando
        el valor llega a ON y OFF cuando baja a OFF (entre ambos mantiene el estado)."""
        cid = c["id"]
        en, a, b, ld, rst = inp
        pa, pb = self.cprev.get(cid, (False, False))
        self.cprev[cid] = (a, b)
        if not en:
            self.count[cid], self.cout[cid] = 0, False
            return False
        cnt = self.count.get(cid, 0)
        pv = int(c.get("cnt_pv", COUNTER_DEFAULTS["cnt_pv"]))
        if rst:
            cnt = 0
        elif ld:
            cnt = pv
        elif c["type"] == "CTUD":
            cnt += int(a and not pa) - int(b and not pb)
        elif a and not pa:                           # CTDIR: C cuenta; DIR sin alimentar sube
            cnt += -1 if b else 1
        self.count[cid] = cnt
        on_v = c.get("cnt_on", COUNTER_DEFAULTS["cnt_on"])
        off_v = c.get("cnt_off", COUNTER_DEFAULTS["cnt_off"])
        if cnt >= on_v:
            self.cout[cid] = True
        elif cnt <= off_v:
            self.cout[cid] = False
        return self.cout.get(cid, False)

    def _settle(self):
        for _ in range(MAX_SETTLE):
            res = self.evaluate()
            out = self._outputs_from(res)
            released = self._release_breakers(res)
            if (out == self.outputs and self._fed_new == self.fed and self._etapa_new == self.dev_etapa
                    and not released):
                break
            self.outputs, self.fed, self.dev_etapa = out, self._fed_new, self._etapa_new
        self.last = self.evaluate()

    # --- interfaz pública ----------------------------------------------------
    def step(self, dt):
        """Avanza la simulación dt segundos."""
        self._settle()
        for c, _, _ in self.loads:
            if c["type"] in TIMERS:
                self._timer_step(c, bool(self.last.energized.get(c["id"])), dt)
        self._mueve_cilindros(dt)
        self._settle()

    def _mueve_cilindros(self, dt):
        """Cada válvula obedece a las bobinas con su etiqueta de expandir y de retraer y el vástago avanza a la velocidad elegida."""
        for c in self.cilindros:
            cid, d = c["id"], neumatica.datos(c)
            exp = d.bobina_expandir and self.actuated(d.bexp)
            ret = d.bobina_retraer and self.actuated(d.bret)
            destino, self.cyl_est[cid] = neumatica.orden(d, exp, ret, self.cyl_est.get(cid))
            self.cyl_dest[cid] = destino
            self.cyl_vpos[cid] = neumatica.posicion_valvula(d, exp, ret, self.cyl_est[cid])
            self.cyl_pos[cid] = neumatica.avanza(d, self.cyl_pos.get(cid, d.pos_ini), destino, dt)
        self._actualiza_detectores_de_cilindros()

    def _timer_step(self, c, en, dt):
        cid, t = c["id"], c["type"]
        d, off = c.get("delay", 0.0), c.get("delay_off", 5.0)
        el = self.timer_el.get(cid, 0.0)
        if t in DISP:                                        # dispositivo real: su propio avance
            DISP[t].paso(self, c, en, dt)
        elif t in ("TON", "FLASH"):                          # cuentan mientras hay bobina
            self.timer_el[cid] = el + dt if en else 0.0
        elif t == "TOFF":                                    # cuenta al perder la bobina
            if en or not self.toff_armed.get(cid):
                self.timer_el[cid] = 0.0
            else:
                self.timer_el[cid] = el + dt
                if self.timer_el[cid] >= d:
                    self.toff_armed[cid] = False
        elif t == "TONOFF":                                  # cuenta mientras la bobina y la salida difieran
            if en != self.tstate.get(cid, False):
                self.timer_el[cid] = el + dt
                if self.timer_el[cid] >= (d if en else off):
                    self.tstate[cid] = en
                    self.timer_el[cid] = 0.0
            else:
                self.timer_el[cid] = 0.0

    def _same_label(self, cid, family=None):
        """Ids de los mandos con la misma etiqueta que `cid` (y de su misma familia):
        se accionan juntos, estén donde estén."""
        c = self.by_id.get(cid)
        if c is None:
            return {cid}
        fam = family or (HELD if c["type"] in HELD else LATCHED if c["type"] in LATCHED
                         else {c["type"]})
        return {o["id"] for o in self.by_id.values()
                if o["label"] == c["label"] and o["type"] in fam}

    def press(self, cid):
        self.pressed |= self._same_label(cid)
        self._settle()

    def release(self, cid):
        self.pressed -= self._same_label(cid)
        self._settle()

    def position(self, c):
        """Posición actual (0, 1, 2...) de un conmutador o selector."""
        return self.sel_pos.get(c["id"], SELECTORS[c["type"]]["default"])

    def cycle(self, c):
        """Pasa el selector a la posición siguiente (y de la última a la primera)."""
        n = len(SELECTORS[c["type"]]["links"])
        new = (self.position(c) + 1) % n
        for cid in self._same_label(c["id"]):
            self.sel_pos[cid] = new
        self._settle()

    def toggle(self, cid):
        group = self._same_label(cid)
        if cid in self.switch_on:
            self.switch_on -= group
        else:
            self.switch_on |= group
        self._settle()

    def connect_all(self):
        """Cierra de una vez todos los dispositivos de protección y maniobra manual (que arrancan
        abiertos) y rearma los que hubieran disparado o se hubieran fundido."""
        for pr in self.sheets:
            for c in pr.comps:
                if c["type"] in MANUAL_SWITCHES:
                    self.switch_on.add(c["id"])
        self.tripped.clear()
        self._settle()

    def save_state(self):
        """Estado de los mandos y disparos, para poder deshacer un clic (doble clic = trip)."""
        return (set(self.switch_on), set(self.tripped))

    def restore_state(self, state):
        self.switch_on, self.tripped = set(state[0]), set(state[1])
        self._settle()

    def protection_click(self, cid):
        """Clic en un dispositivo de protección: si había disparado, lo rearma (queda abierto);
        si no, lo abre o lo cierra a mano. Un fusible sano se funde con un clic y uno fundido
        se repone con otro."""
        c = self.by_id.get(cid) or self._comp(cid)
        if c is None:
            return
        label = c["label"]
        if label in self.tripped:
            self.tripped.discard(label)
            self._settle()
        elif c["type"] in BLOWABLE:
            self.protection_trip(cid)                # un clic: el fusible sano se funde
        else:
            self.toggle(cid)

    def protection_trip(self, cid):
        """Doble clic: sobreintensidad. Solo actúa si el dispositivo está cerrado: lo abre, marca
        el disparo (contactos de disparo y color rojo) y no se puede cerrar hasta rearmarlo."""
        c = self.by_id.get(cid) or self._comp(cid)
        if c is None or not self.is_closed(c) or c["type"] in DISCONNECTORS:
            return                                  # los seccionadores no simulan fallo
        if c["type"] not in BLOWABLE:
            self.switch_on -= self._same_label(cid)
        self.tripped.add(c["label"])
        self._settle()

    def _comp(self, cid):
        for pr in self.sheets:
            for c in pr.comps:
                if c["id"] == cid:
                    return c
        return None

    def toggle_trip(self, label):
        """Dispara / rearma el relé térmico con esa etiqueta."""
        if label in self.tripped:
            self.tripped.discard(label)
        else:
            self.tripped.add(label)
        self._settle()

    def potential(self, point, sheet=0):
        """Nombre del potencial de un punto de una hoja ('L', 'N', 'L1'...) o None."""
        net = self.pt_net.get((sheet, point))
        if net is None:
            return None
        if self.sheets[sheet].es_programa:       # programa del PLC: tensión donde llega la alimentación
            return "+" if net in self.ladder_on else "AN" if net in self.ladder_analog else None
        raiz = self.last.uf.find(net)
        if raiz in self.last.root_phase:
            return self.last.root_phase[raiz]
        return "AN" if raiz in self.last.analog else None      # señal analógica

    def tension_medida(self, c):
        """Tensión (V) que marca un voltímetro: la de la red de su borna + menos la de la -; una red sin señal analógica vale 0."""
        a, b = (self.last.analog.get(self.last.uf.find(n), 0.0) for n in self.meters[c["id"]])
        return a - b

    def direction(self, c):
        """Sentido de giro de un motor trifásico en marcha: +1 directo, -1 invertido."""
        return self.last.motor_dir.get(c["id"], 1)

    def forzar(self, label, valor):
        """Acciona (o suelta) desde fuera los mandos de esa etiqueta, como si se pulsaran con el ratón:
        un pulsador o final de carrera se mantiene pulsado mientras `valor` sea cierto, y un interruptor
        pasa a la posición accionada o a la de reposo. Devuelve False si no hay ningún mando así."""
        mandos = [c for c in self.by_id.values() if c["label"] == label and c["type"] in ACTUATORS]
        if not mandos:
            return False
        c = mandos[0]
        if c["type"] in HELD:
            (self.press if valor else self.release)(c["id"])
        elif (c["id"] in self.switch_on) != bool(valor):
            self.toggle(c["id"])
        return True

    def set_analogica(self, label, valor):
        """Da (o quita, con None) un valor analógico desde fuera a los elementos con esa etiqueta. Devuelve True si
        ha cambiado."""
        if valor is None:
            if label not in self.analogicas:
                return False
            del self.analogicas[label]
        elif self.analogicas.get(label) == valor:
            return False
        else:
            self.analogicas[label] = valor
        self._settle()
        return True

    def valor_salida(self, label):
        """¿Está activa alguna carga o motor con esa etiqueta (piloto encendido, bobina alimentada...)?"""
        return any(self.is_active(c) for c, *_ in self.loads + self.motors if c["label"] == label)

    def is_active(self, c):
        """Bobina/temporizador/lámpara/motor activos (para dibujarlos)."""
        if c["type"] in TIMERS:
            return self.outputs.get(c["label"], False)
        if TYPES[c["type"]]["kind"] == "motor":
            return self.last.motor_on.get(c["id"], False)
        if c["type"] in ("TELERR", "BIESTABLE"):      # se ven activados mientras están conectados
            return self.latch.get(c["id"], False)
        return self.last.energized.get(c["id"], False)
