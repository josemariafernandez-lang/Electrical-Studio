"""Consultas sobre el programa del PLC (hojas de diagrama de contactos y de funciones): qué elementos hay, a qué se asignan, qué redes
mezclan señales... Son métodos de `Project` (una hoja) y de `Document` (el proyecto) que viven aquí para no engordar model.py."""
from catalogo import (n_ai_cpu, ELEMENTOS_PROGRAMA, FD_ELEMENTS, LOGO_AI, LOGO_AI_EXP, LOGO_AI_TODAS, LOGO_ARRANQUE, LOGO_ENTRADAS_EXP, LOGO_FONDO,
                      LOGO_MEMORIAS, LOGO_SALIDAS_EXP, LOGO_TECLAS, TERMINALES_ANALOGICOS, TIPOS_BOBINA, TIPOS_CPU, TIPOS_EXP, TIPOS_EXP_AQ,
                      TIPOS_EXP_EA, TYPES, tipo_base)

PROGRAMA_KINDS = ("contactos", "funciones", "grafcet")          # las hojas con el programa del PLC (cada una en un lenguaje: solo se simula con uno)


class HojaPrograma:
    """Lo que una hoja (`Project`) sabe de su programa del PLC."""

    def _bobina_repetida(self, c):
        """¿Hay otra bobina del proyecto con la misma asignación que `c`? (cada salida o bit de memoria admite una sola)"""
        hojas = self.hermanas() if self.hermanas else [self]
        return any(o is not c and o["type"] in TIPOS_BOBINA and o["label"] == c["label"] for h in hojas for o in h.comps)

    def alimentacion_contactos(self):
        """Plantilla de la hoja de diagrama de contactos: la alimentación (borna +, sin designación ni número) pegada a la
        izquierda y, desde ella, una línea roja gruesa que baja hasta el cajetín, o casi hasta el borde si no lo lleva (vale para A3 y A4)."""
        from model import GRID, PAPERS, term_points                       # aquí y no arriba: model.py importa este módulo
        _, filas = PAPERS[self.paper]["cells"]
        borna = self.add_comp("LD_P", 4 * GRID, 4 * GRID)
        (tx, ty), = term_points(borna)
        self.add_wire(tx, ty, tx, filas * GRID - (9 if self.titleblock else 2) * GRID, color="#d32f2f", width=4)
        return borna

    def _con_cache(self, nombre, calcula):
        """Resultado de `calcula()` guardado mientras no cambien los cables ni los elementos del programa (su tipo, posición y giro): dibujar
        o trazar un cable no repite el cálculo de redes."""
        firma = (tuple((w["x1"], w["y1"], w["x2"], w["y2"]) for w in self.wires),
                 tuple((c["type"], c["x"], c["y"], c.get("rot", 0), c.get("flip", 0), c.get("ancho"))
                       + ((c.get("label"), c.get("hoja")) if c["type"] in ("CONN_OUT", "CONN_IN") else ())      # las conexiones de la hoja unen por su nombre
                       for c in self.comps if c["type"] in ELEMENTOS_PROGRAMA or c["type"] in ("CONN_OUT", "CONN_IN")))
        guardado = self.__dict__.setdefault("_cache_programa", {})
        if guardado.get(nombre, (None,))[0] != firma:
            guardado[nombre] = (firma, calcula())
        return guardado[nombre][1]

    def redes_analogicas(self):
        """(puntos de las redes con señal analógica, ¿hay alguna red que mezcle señal analógica y normal?). Solo para los diagramas de
        contactos y de funciones: son analógicos la salida del contacto analógico y la entrada Ax del conmutador de valor umbral; el resto de bornas
        de los elementos del programa son normales."""
        return self._con_cache("analogicas", self._calcula_redes_analogicas)

    def _calcula_redes_analogicas(self):
        from model import term_points                       # aquí y no arriba: model.py importa este módulo
        analogicos, normales = set(), set()
        for c in self.comps:
            if c["type"] not in ELEMENTOS_PROGRAMA:
                continue
            for k, p in enumerate(term_points(c)):
                (analogicos if k in TERMINALES_ANALOGICOS.get(c["type"], ()) else normales).add(p)
        raiz, padre = self._raiz_de_redes(analogicos | normales)
        ra = {raiz(p) for p in analogicos}
        rn = {raiz(p) for p in normales}
        return frozenset(p for p in padre if raiz(p) in ra), bool(ra & rn)

    def salida_unida_a_su_entrada(self):
        """¿Hay en el diagrama de funciones algún elemento cuya salida (último terminal) esté unida a una de sus propias entradas?"""
        return self._con_cache("bucle", self._calcula_salida_unida)

    def _calcula_salida_unida(self):
        from model import term_points                       # aquí y no arriba: model.py importa este módulo
        elementos = [c for c in self.comps if c["type"] in FD_ELEMENTS and len(TYPES[c["type"]]["terms"]) > 1]
        raiz, _ = self._raiz_de_redes({p for c in elementos for p in term_points(c)})
        for c in elementos:
            *entradas, salida = (raiz(p) for p in term_points(c))
            if salida in entradas:
                return True
        return False

    @property
    def es_programa(self):
        """¿Es una hoja con el programa del PLC (diagrama de contactos o de funciones)?"""
        return self.kind in PROGRAMA_KINDS

    def simulada_en(self, lenguaje=None):
        """¿Se ejecuta el programa de esta hoja al simular? (con `lenguaje`, solo si es de ese lenguaje: «contactos», «funciones» o «grafcet»)"""
        return self.simular and self.es_programa and (lenguaje is None or self.kind == lenguaje)


class DocumentoPrograma:
    """Lo que el proyecto (`Document`) sabe de su programa del PLC."""

    def opciones_programa(self, tipo, comp=None):
        """A qué se puede asignar un elemento del programa (ver `_opciones_programa`). En el diagrama de funciones cada entrada, tecla o
        entrada analógica del LOGO! se asigna a una sola función de entrada."""
        opciones = self._opciones_programa(tipo, comp)
        if tipo == "GR_TIMER":                                    # acción temporizada: primero los temporizadores que no usa otra acción
            import grafcet
            usados = {c["label"] for s in self.sheets for c in s.comps if c["type"] == "GR_TIMER" and c is not comp}
            opciones = [t for t in grafcet.TEMPORIZADORES if t not in usados] + opciones
        if tipo in ("FD_IN", "FD_TECLA", "FD_AIN"):
            usadas = {c["label"] for s in self.sheets for c in s.comps if c["type"] == tipo and c is not comp}
            opciones = [o for o in opciones if o not in usadas or (tipo == "FD_AIN" and o not in LOGO_AI_TODAS)]
        return opciones

    def _opciones_programa(self, tipo, comp=None):
        """A qué se puede asignar un elemento del programa. Contacto: entradas, salidas y bits de memoria que ya tienen una bobina
        y temporizadores existentes. Bobina: salidas y bits de memoria que aún no tiene otra bobina (los de `comp` siguen
        disponibles para ella misma)."""
        info = TYPES[tipo]
        if info.get("grafcet_destinos"):                              # acción de GRAFCET: salidas y bits de memoria (varias etapas pueden activar la misma)
            opciones = [o for o in info["grafcet_destinos"] if o != LOGO_ARRANQUE]       # M8 la activa el propio LOGO! en el primer ciclo
            if self.hay_ampliacion():
                i = opciones.index("Q4") + 1
                opciones[i:i] = LOGO_SALIDAS_EXP
            return opciones                                           # el GRAFCET es independiente de las bobinas de los demás lenguajes
        opciones = list(info.get("ladder") or [])
        if self.hay_ampliacion() and "I8" in opciones:                 # con el módulo de ampliación: I9..I12
            i = opciones.index("I8") + 1
            opciones[i:i] = LOGO_ENTRADAS_EXP
        if self.hay_ampliacion() and "Q4" in opciones:                 # y Q5..Q8
            i = opciones.index("Q4") + 1
            opciones[i:i] = LOGO_SALIDAS_EXP
        bobinas = [c for s in self.sheets for c in s.comps if c["type"] in TIPOS_BOBINA and c is not comp and c["label"]]
        base = tipo_base(tipo)                                        # en el diagrama de funciones, como su equivalente de contactos
        if base == "LD_AQ":                                           # AQ1 y AQ2 existen solo con un módulo de salidas analógicas
            return [o for o in opciones if o not in {c["label"] for c in bobinas}] if self.hay_modulo_analogico() else []
        if base == "LD_AI":                                           # solo las entradas analógicas que habilita la CPU
            cpu = next((c for s in self.sheets for c in s.comps if c["type"] in TIPOS_CPU), None)
            total = n_ai_cpu(cpu) + (2 if self.hay_modulo_entradas_analogicas() else 0)       # las del módulo siguen a las de la CPU
            amplificadores = sorted({c["label"] for s in self.sheets for c in s.comps
                                     if TYPES[c["type"]].get("ladder_analogico") and c["label"]})      # su salida AQ también es analógica
            return [f"AI{k}" for k in range(1, total + 1)] + amplificadores
        if info.get("ladder_unica"):                                  # cada salida o bit de memoria, una sola bobina
            usadas = {c["label"] for c in bobinas} | {LOGO_ARRANQUE}       # M8 la activa el propio LOGO! en el primer ciclo
            return [o for o in opciones if o not in usadas]
        if info.get("ladder_temporizadores"):
            en_uso = {c["label"] for c in bobinas}
            opciones = [o for o in opciones if o[0] != "Q" or o in en_uso]       # una salida solo si ya tiene su bobina
            opciones += [m for m in LOGO_MEMORIAS if m in en_uso or m == LOGO_ARRANQUE]      # M8 (arranque) siempre se puede leer
            opciones += sorted({c["label"] for s in self.sheets for c in s.comps
                                if TYPES[c["type"]].get("ladder_timer") and not TYPES[c["type"]].get("ladder_analogico") and c["label"]})
        return opciones

    def lenguajes_simulados(self):
        """Los lenguajes del programa del PLC (tipos de hoja «contactos» y «funciones») de las hojas con «Simular hoja» marcada. Solo se puede
        simular con uno."""
        return sorted({s.kind for s in self.sheets if s.simulada_en()})

    def bloques_repetidos(self):
        """Nombres (T001, C001, SF001...) que llevan dos o más bloques (temporizadores, contadores y demás) de las hojas de diagrama
        de contactos del proyecto: se confundirían en los contactos y en la simulación."""
        cuenta = {}
        for s in self.sheets:
            for c in s.comps:
                if TYPES[c["type"]].get("ladder_timer") and c["label"]:
                    cuenta[c["label"]] = cuenta.get(c["label"], 0) + 1
        return sorted(k for k, n in cuenta.items() if n > 1)

    def hay_modulo_analogico(self):
        """¿Hay un módulo de ampliación con salidas analógicas (AQ1 y AQ2) en el proyecto?"""
        return any(c["type"] in TIPOS_EXP_AQ for s in self.sheets for c in s.comps)

    def hay_modulo_entradas_analogicas(self):
        """¿Hay un módulo de ampliación con entradas analógicas (AI5 y AI6) en el proyecto?"""
        return any(c["type"] in TIPOS_EXP_EA for s in self.sheets for c in s.comps)

    def hay_ampliacion(self):
        """¿Hay un módulo de ampliación (I9..I12 y Q5..Q8) en el proyecto?"""
        return any(c["type"] in TIPOS_EXP for s in self.sheets for c in s.comps)

    def nombres_asignacion(self):
        """Lo que se muestra junto a cada opción al asignar un elemento del programa: los nombres de entradas y salidas y, entre
        paréntesis, el tipo de bloque (temporizador, comparador...) de cada etiqueta de bloque."""
        res = self.nombres_io()
        if any(s.kind == "funciones" for s in self.sheets):
            res.update({"Hi": "(Constante 1)", "Lo": "(Constante 0)"})      # constantes del diagrama de funciones
        for s in self.sheets:
            for c in s.comps:
                if TYPES[c["type"]].get("ladder_timer") and c["label"] and c["label"] not in res:
                    res[c["label"]] = f"({TYPES[c['type']]['name']})"
        return res

    def nombres_io(self):
        """Nombres que el usuario ha puesto a las entradas y salidas del LOGO! y de su módulo de ampliación (los primeros del
        proyecto): {"I1": "Seta"...}."""
        res, vistos = {k: "(Tecla)" for k in LOGO_TECLAS}, set()      # las teclas de la CPU se llaman así en los listados
        res[LOGO_ARRANQUE] = "(Arranque)"
        res.update({k: f"(Retroiluminación {v})" for k, v in LOGO_FONDO.items()})
        for s in self.sheets:
            for c in s.comps:
                clase = "CPU" if c["type"] in TIPOS_CPU else ("EXP" if c["type"] in TIPOS_EXP else c["type"])      # cualquier CPU cuenta como la CPU
                if clase in ("CPU", "EXP") and clase not in vistos:
                    vistos.add(clase)
                    res.update(c.get("io") or {})
        return res

    def sync_io_names(self):
        """Copia el nombre de cada entrada o salida del LOGO! (`nom`) a los contactos y bobinas del programa que la usan,
        para que se dibuje bajo su etiqueta. Se recalcula al dibujar: no hay que mantenerlo a mano."""
        nombres = self.nombres_io()
        for s in self.sheets:
            for c in s.comps:
                if TYPES[c["type"]].get("ladder") and c["type"] != "LD_P":
                    nom = nombres.get(c["label"], "")
                    if nom:
                        c["nom"] = nom
                    else:
                        c.pop("nom", None)
