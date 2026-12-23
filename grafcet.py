"""GRAFCET: expresiones de las condiciones de transición.

Una condición se escribe con operandos —entradas (I1…), memorias (M1…), salidas (Q1…), temporizadores con su tiempo (T1#3s), contadores comparados con un número (C1>=3) y etapas (X1…)—, el
Y lógico `*`, el O lógico `+`, la negación `!` y paréntesis. La negación se aplica primero, luego `*` y, por último, `+`; los paréntesis
cambian ese orden. `1` y `0` son las constantes verdadero y falso.

`analiza(texto)` devuelve un árbol (tuplas) o lanza `ErrorCondicion` con un mensaje en castellano; `evalua(arbol, valor)` lo calcula
(`valor(nombre)` da el estado de un operando) y `operandos(arbol)` lista los operandos que usa.
"""
import re

TOKEN = re.compile(r"\s*(?:([A-Za-z]+\d*#[0-9.,]*[A-Za-z]*)|([A-Za-z]+\d*)|(\d+)|(.))")   # T1#3s, operando, número o un carácter suelto
TIEMPO = re.compile(r"^(T)(\d+)#(\d+(?:[.,]\d+)?)(ms|s)?$", re.IGNORECASE)
OPERANDO = re.compile(r"^([IMQTXC])(\d+)$")
N_CONTADORES = 16
CONTADORES = [f"C{n}" for n in range(1, N_CONTADORES + 1)]      # los 16 contadores del GRAFCET: siempre existen


class ErrorCondicion(ValueError):
    """Condición mal escrita: el mensaje dice qué falla y dónde (posición, empezando en 1)."""


def _fichas(texto):
    fichas, pos = [], 0
    while pos < len(texto):
        if not texto[pos:].strip():
            break
        m = TOKEN.match(texto, pos)
        tmp, op, num, otro = m.groups()
        ini = m.start(1 if tmp else 2 if op else 3 if num else 4) + 1
        if tmp:
            fichas.append(("tmp", tmp, ini))
        elif op:
            fichas.append(("op", op.upper(), ini))
        elif num:
            fichas.append(("num", num, ini))
        else:
            fichas.append((otro, otro, ini))
        pos = m.end()
    return fichas


class _Analizador:
    def __init__(self, fichas, texto):
        self.f, self.i, self.texto = fichas, 0, texto

    def ver(self):
        return self.f[self.i] if self.i < len(self.f) else None

    def toma(self):
        ficha = self.f[self.i]
        self.i += 1
        return ficha

    def _o(self):
        izq = self._y()
        while self.ver() and self.ver()[0] == "+":
            self.toma()
            izq = ("o", izq, self._y())
        return izq

    def _y(self):
        izq = self._no()
        while self.ver() and self.ver()[0] == "*":
            self.toma()
            izq = ("y", izq, self._no())
        return izq

    def _no(self):
        ficha = self.ver()
        if ficha and ficha[0] == "!":
            self.toma()
            return ("no", self._no())
        return self._atomo()

    def _flanco(self, nodo):
        """Los flancos van delante del operando: un `[P]` o `[N]` detrás es un error."""
        if self.ver() and self.ver()[0] == "[":
            raise ErrorCondicion(f"«[{self.f[self.i + 1][1] if self.i + 1 < len(self.f) else ''}]» va antes del operando, no después: [P]I1 o [N]I1 "
                                 f"(posición {self.ver()[2]})")
        return nodo

    def _comparacion(self, nombre, pos):
        """Tras un contador, la comparación con un número: `C1=5`, `C1<3`, `C1>3`, `C1>=1` o `C1<=1`."""
        ayuda = f"escribe {nombre}=5, {nombre}<3, {nombre}>3, {nombre}>=1 o {nombre}<=1"
        ficha = self.ver()
        if ficha is None or ficha[0] not in ("<", ">", "="):
            raise ErrorCondicion(f"«{nombre}» necesita compararse con un número: {ayuda}")
        op = self.toma()[0]
        if op in ("<", ">") and self.ver() and self.ver()[0] == "=":
            self.toma()
            op += "="
        signo = 1
        if self.ver() and self.ver()[0] == "-":
            self.toma()
            signo = -1
        num = self.ver()
        if num is None or num[0] != "num":
            raise ErrorCondicion(f"Después de «{nombre}{op}» va un número entero ({ayuda})")
        self.toma()
        return ("cmp", nombre, op, signo * int(num[1]))

    def _con_flanco(self, pos):
        """`[P]` (flanco positivo: pasa de 0 a 1) o `[N]` (flanco negativo: de 1 a 0) delante de un operando."""
        self.toma()
        letra = self.ver()
        if letra is None or letra[0] != "op" or letra[1] not in ("P", "N"):
            raise ErrorCondicion(f"Entre corchetes solo va P (flanco positivo) o N (flanco negativo), en la posición {pos}")
        self.toma()
        if not (self.ver() and self.ver()[0] == "]"):
            raise ErrorCondicion(f"Falta cerrar el corchete abierto en la posición {pos}")
        self.toma()
        sig = self.ver()
        if sig is None or sig[0] not in ("op", "tmp"):
            raise ErrorCondicion(f"Después de [{letra[1]}] va el operando (I1, M1, Q1, T1#3s, X1…), en la posición {pos}")
        return ("flanco", letra[1], self._atomo())

    def _atomo(self):
        ficha = self.ver()
        if ficha is None:
            raise ErrorCondicion("La condición termina antes de tiempo: falta un operando")
        tipo, valor, pos = ficha
        if tipo == "op":
            self.toma()
            if valor.upper() in ("TRUE", "FALSE"):
                return ("const", valor.upper() == "TRUE")
            if re.fullmatch(r"[Tt]\d+", valor):
                raise ErrorCondicion(f"«{valor}» necesita su tiempo: escribe {valor}#3s (el temporizador {valor} llega a 3 s)")
            if not OPERANDO.match(valor) or int(valor[1:]) == 0:
                raise ErrorCondicion(f"«{valor}» no es un operando válido (usa I1, M1, Q1, T1#3s, X1 o C1=5)")
            if valor[0] in "Cc":
                return self._comparacion("C" + str(int(valor[1:])), pos)
            return self._flanco(("var", valor[0] + str(int(valor[1:]))))
        if tipo == "tmp":
            self.toma()
            m = TIEMPO.match(valor)
            if not m or int(m.group(2)) == 0:
                raise ErrorCondicion(f"«{valor}» no es un tiempo válido en la posición {pos}: escribe T1#3s (o T1#500ms)")
            seg = float(m.group(3).replace(",", "."))
            if (m.group(4) or "s").lower() == "ms":
                seg /= 1000
            return self._flanco(("tmp", "T" + str(int(m.group(2))), seg))
        if tipo == "num":
            self.toma()
            if valor not in ("0", "1"):
                raise ErrorCondicion(f"«{valor}» no vale: solo se admiten las constantes 0 y 1")
            return ("const", valor == "1")
        if tipo == "(":
            self.toma()
            if self.ver() and self.ver()[0] == ")":
                raise ErrorCondicion(f"Paréntesis vacío en la posición {pos}")
            dentro = self._o()
            cierre = self.ver()
            if cierre is None or cierre[0] != ")":
                raise ErrorCondicion(f"Falta cerrar el paréntesis abierto en la posición {pos}")
            self.toma()
            return dentro
        if tipo == ")":
            raise ErrorCondicion(f"Paréntesis «)» sin abrir en la posición {pos}")
        if tipo == "[":
            return self._con_flanco(pos)
        if tipo in ("+", "*"):
            raise ErrorCondicion(f"«{tipo}» en la posición {pos}: falta el operando de su izquierda")
        raise ErrorCondicion(f"Carácter «{valor}» no permitido en la posición {pos}")


def analiza(texto):
    """Árbol de la condición: ("var", "I1"), ("const", True), ("no", a), ("y", a, b) o ("o", a, b). Un texto vacío da None."""
    texto = texto or ""
    fichas = _fichas(texto)
    if not fichas:
        return None
    a = _Analizador(fichas, texto)
    arbol = a._o()
    sobra = a.ver()
    if sobra is not None:
        if sobra[0] == ")":
            raise ErrorCondicion(f"Paréntesis «)» sin abrir en la posición {sobra[2]}")
        if sobra[0] in ("op", "num", "tmp", "(", "["):
            raise ErrorCondicion(f"Falta un operador (+ o *) antes de «{sobra[1]}» en la posición {sobra[2]}")
        raise ErrorCondicion(f"Carácter «{sobra[1]}» no permitido en la posición {sobra[2]}")
    return arbol


def error(texto):
    """Mensaje de lo que está mal escrito en la condición, o None si es correcta (o está vacía)."""
    try:
        analiza(texto)
    except ErrorCondicion as e:
        return str(e)
    return None


def operandos(arbol):
    """Los operandos («I1», «M3»...) que usa la condición, sin repetir y por orden de aparición."""
    if arbol is None or arbol[0] == "const":
        return []
    if arbol[0] in ("var", "tmp", "cmp"):
        return [arbol[1]]
    if arbol[0] == "flanco":
        return operandos(arbol[2])
    res = []
    for sub in arbol[1:]:
        for n in operandos(sub):
            if n not in res:
                res.append(n)
    return res


def flancos(arbol):
    """Los operandos con flanco de la condición: [(clave, subárbol)], la clave es su texto («I1[P]»)."""
    if arbol is None or arbol[0] in ("var", "tmp", "const", "cmp"):
        return []
    if arbol[0] == "flanco":
        return [(a_texto(arbol), arbol[2])]
    return [f for sub in arbol[1:] for f in flancos(sub)]


def evalua(arbol, valor, transcurrido=None, previo=None, contador=None):
    """Valor de la condición; `valor(nombre)` devuelve el estado (True o False) de un operando y `transcurrido(nombre)` los segundos que
    lleva un temporizador (T1#3s vale cuando T1 llega a 3 s); `previo(clave)` da el valor del operando con flanco en el ciclo anterior (None si no
    se sabe: entonces no hay flanco). Sin condición (None) vale False."""
    if arbol is None:
        return False
    tipo = arbol[0]
    if tipo == "var":
        return bool(valor(arbol[1]))
    if tipo == "const":
        return arbol[1]
    if tipo == "flanco":
        ahora = evalua(arbol[2], valor, transcurrido, previo, contador)
        antes = previo(a_texto(arbol)) if previo else None
        antes = ahora if antes is None else antes
        return (ahora and not antes) if arbol[1] == "P" else (antes and not ahora)
    if tipo == "tmp":
        return transcurrido is not None and transcurrido(arbol[1]) >= arbol[2]
    if tipo == "cmp":                              # contador comparado con un número
        v = contador(arbol[1]) if contador else 0
        return {"=": v == arbol[3], "<": v < arbol[3], ">": v > arbol[3], "<=": v <= arbol[3], ">=": v >= arbol[3]}[arbol[2]]
    if tipo == "no":
        return not evalua(arbol[1], valor, transcurrido, previo, contador)
    if tipo == "y":
        return evalua(arbol[1], valor, transcurrido, previo, contador) and evalua(arbol[2], valor, transcurrido, previo, contador)
    return evalua(arbol[1], valor, transcurrido, previo, contador) or evalua(arbol[2], valor, transcurrido, previo, contador)


def a_texto(arbol, _prioridad=0):
    """La condición escrita de forma normalizada, con los paréntesis que hagan falta (0 = O, 1 = Y, 2 = NO)."""
    if arbol is None:
        return ""
    tipo = arbol[0]
    if tipo == "var":
        return arbol[1]
    if tipo == "tmp":
        return f"{arbol[1]}#{arbol[2]:g}s"
    if tipo == "cmp":
        return f"{arbol[1]}{arbol[2]}{arbol[3]}"
    if tipo == "flanco":
        return f"[{arbol[1]}]" + a_texto(arbol[2])
    if tipo == "const":
        return "1" if arbol[1] else "0"
    if tipo == "no":
        return "!" + a_texto(arbol[1], 2)
    nivel, signo = (0, " + ") if tipo == "o" else (1, " * ")
    texto = signo.join(a_texto(a, nivel) for a in arbol[1:])
    return f"({texto})" if _prioridad > nivel else texto


def operando_valido(nombre, entradas=8, salidas=4, memorias=64):
    """¿Existe ese operando en el LOGO!? Las entradas, salidas y memorias llegan hasta lo que haya (los límites dependen del módulo de
    ampliación); los temporizadores y etapas se comprueban aparte (dependen de lo que haya dibujado)."""
    m = OPERANDO.match(nombre)
    if not m:
        return False
    letra, n = m.group(1), int(m.group(2))
    limite = {"I": entradas, "Q": salidas, "M": memorias}.get(letra)
    return n >= 1 and (limite is None or n <= limite)


# ------------------------------------------------------------------ temporizadores fijos --
N_TEMPORIZADORES = 16
TEMPORIZADORES = [f"T{n}" for n in range(1, N_TEMPORIZADORES + 1)]      # los 16 temporizadores del GRAFCET: siempre existen


# ------------------------------------------------------------------ etiquetas de los elementos --
def _usadas(hojas, tipos):
    return {c["label"] for h in hojas for c in h.comps if c["type"] in tipos}


def numeros_de_etapa(hojas):
    """Números de las etapas (las iniciales y las normales) de las hojas GRAFCET dadas."""
    return _usadas(hojas, ("GR_INIT", "GR_STEP"))


def etiqueta_libre(ctype, hojas):
    """Etiqueta por omisión de un elemento GRAFCET nuevo: el primer número de etapa libre («1», «2»…), el primer temporizador libre («T1»…)
    o, para una acción, «Q1»; las transiciones no llevan etiqueta."""
    if ctype in ("GR_INIT", "GR_STEP"):
        usadas = numeros_de_etapa(hojas)
        n = 1
        while str(n) in usadas:
            n += 1
        return str(n)
    if ctype == "GR_TIMER":                    # el primer temporizador sin acción; si se agotan, una salida
        usadas = _usadas(hojas, ("GR_TIMER",))
        return next((t for t in TEMPORIZADORES if t not in usadas), "Q1")
    if ctype == "GR_COUNT":
        return "C1"
    return "Q1" if ctype in ("GR_ACTION", "GR_SET", "GR_RESET", "GR_PULSE", "GR_COND") else ""


# ------------------------------------------------------------------ comprobaciones con el proyecto --
def contexto(doc):
    """Lo que existe en el proyecto para comprobar una condición: entradas y salidas del LOGO! (con o sin ampliación), temporizadores y etapas."""
    hojas = doc.sheets
    ampliado = doc.hay_ampliacion()
    return dict(entradas=12 if ampliado else 8, salidas=8 if ampliado else 4,
                temporizadores=set(TEMPORIZADORES),
                etapas={"X" + c["label"] for h in hojas for c in h.comps if c["type"] in ("GR_INIT", "GR_STEP")})


def revisa(texto, ctx):
    """Primer problema de una condición ya escrita —sintaxis, o un operando que no existe en el proyecto—, o None si está bien."""
    try:
        arbol = analiza(texto)
    except ErrorCondicion as e:
        return str(e)
    for nombre in operandos(arbol):
        letra, n = nombre[0], int(nombre[1:])
        if letra == "I" and n > ctx["entradas"]:
            return f"{nombre}: el LOGO! tiene solo {ctx['entradas']} entradas"
        if letra == "Q" and n > ctx["salidas"]:
            return f"{nombre}: el LOGO! tiene solo {ctx['salidas']} salidas"
        if letra == "M" and n > 64:
            return f"{nombre}: solo hay memorias hasta M64"
        if letra == "T" and nombre not in ctx["temporizadores"]:
            return f"{nombre}: solo hay temporizadores de T1 a T{N_TEMPORIZADORES}"
        if letra == "C" and n > N_CONTADORES:
            return f"{nombre}: solo hay contadores de C1 a C{N_CONTADORES}"
        if letra == "X" and nombre not in ctx["etapas"]:
            return f"{nombre}: no hay ninguna etapa con ese número"
    return None


def renombra(hojas, viejo, nuevo):
    """Cambia en las condiciones de las transiciones el operando `viejo` (X3, T2...) por `nuevo`."""
    patron = re.compile(r"(?<![A-Za-z0-9])" + re.escape(viejo) + r"(?!\d)", re.IGNORECASE)
    for h in hojas:
        for c in h.comps:
            if c["type"] in ("GR_TRANS", "GR_COND") and c.get("cond"):
                c["cond"] = patron.sub(nuevo, c["cond"])


# ------------------------------------------------------------------ etapas en paralelo --
def acompanantes_paralelo(hoja, c):
    """Al colocar el comienzo o el fin de unas etapas en paralelo, añade de ejemplo la transición y las dos etapas (con sus cables a la doble línea).
    Comienzo: la transición arriba y las etapas debajo; fin: las etapas arriba y la transición debajo. Las posiciones giran con el componente."""
    from model import xform
    if c["type"] not in ("GR_PAR_START", "GR_PAR_END"):
        return
    rot, flip = c.get("rot", 0), c.get("flip", 0)
    punto = lambda dx, dy: (c["x"] + xform(dx, dy, rot, flip)[0], c["y"] + xform(dx, dy, rot, flip)[1])
    sentido = 1 if c["type"] == "GR_PAR_START" else -1           # hacia donde cuelgan las etapas (+: abajo)
    hoja.add_comp("GR_TRANS", *punto(0, -40 * sentido), rot=rot, flip=flip)
    for dx in (-60, 60):
        x, y = punto(dx, 40 * sentido)
        hoja.add_comp("GR_STEP", x, y, rot=rot, flip=flip)
        hoja.add_wire(*punto(dx, 0), *punto(dx, 20 * sentido))      # de la doble línea a la etapa
