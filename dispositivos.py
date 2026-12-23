"""Marco común de los dispositivos reales con comportamiento propio (temporizador ABB CT-MFS.21S...).

Cada dispositivo vive en su propio módulo (ct_mfs.py, ...) y se registra aquí con `@registrar(TIPO)`.
El simulador (sim.py) no sabe nada de ningún dispositivo en concreto: solo llama a estos métodos para
los componentes cuyo tipo esté en `REGISTRO`. Para añadir un dispositivo nuevo basta con:

  1. definir su tipo en catalogo.py (terminales, categoría de la paleta) y su símbolo
     (sym_dispositivos.py);
  2. escribir su módulo con una clase que herede de `Dispositivo` y decorarla con `@registrar`;
  3. importar el módulo desde sim.py (para que se registre);
  4. (opcional) `acompanantes`: contactos que se colocan junto a él al ponerlo en el esquema;
  5. (opcional) su ventana de mandos: una clase que herede de `VentanaDispositivo` (dispositivos_win.py),
     indicada en `ventana = "modulo:Clase"`; se abre con doble clic en simulación.

El estado que necesite entre pasos lo guarda en `sim.dev_state[id]` (un diccionario por componente) y,
si cuenta tiempo, en `sim.timer_el[id]`, que es lo que muestran el esquema y el panel de simulación.
"""

REGISTRO = {}                # tipo de componente -> instancia de su Dispositivo


def datos_acompanantes(comp):
    """Contactos que trae de serie el dispositivo `comp` (colocado o no): lista de diccionarios con
    tipo, posición, giro, simetría, etiqueta (la del dispositivo) y nombres de terminales."""
    disp = REGISTRO.get(comp["type"])
    if disp is None:
        return []
    from model import xform
    res = []
    for tipo, dx, dy, nombres in disp.acompanantes(comp):
        rx, ry = xform(dx, dy, comp.get("rot", 0), comp.get("flip", 0))
        res.append(dict(type=tipo, x=comp["x"] + rx, y=comp["y"] + ry, rot=comp.get("rot", 0),
                        flip=comp.get("flip", 0), label=comp["label"], tn=list(nombres)))
    return res


def colocar_acompanantes(project, comp):
    """Tras colocar `comp` en el esquema, añade los contactos que su dispositivo trae de serie
    (`acompanantes`), con su misma etiqueta y girados como él. Devuelve los componentes nuevos."""
    nuevos = []
    for d in datos_acompanantes(comp):
        c = project.add_comp(d["type"], d["x"], d["y"], d["rot"], label=d["label"], flip=d["flip"])
        c["tn"] = d["tn"]
        nuevos.append(c)
    return nuevos


def registrar(tipo):
    """Decorador de clase: registra un dispositivo para el tipo de componente `tipo`."""
    def deco(cls):
        REGISTRO[tipo] = cls()
        return cls
    return deco


class Dispositivo:
    """Contrato entre un dispositivo y el simulador. Todos los métodos tienen un valor por omisión."""

    ventana = None           # "modulo:Clase" de su ventana de mandos (se abre con doble clic al simular)

    def entradas(self, c, nets, uf, fase=None):
        """Entradas de control que el dispositivo lee de la red (por ejemplo, terminales unidos entre sí).
        `nets` son las redes de sus terminales, `uf` la unión de redes ya calculada y `fase(red)` la fase
        de una red (o None; sirve para leer una entrada con tensión). Lo que devuelva
        se guarda en `res.dev_in[id]` y llega después a salida, etapa y paso."""
        return ()

    def alimentacion(self, c, nets, fase):
        """¿Está alimentado? Solo para dispositivos con más de una entrada de alimentación: `fase(red)` da la
        fase de una red (o None). Devuelve None para que lo decida el simulador (A1 contra A2)."""
        return None

    def salidas_analogicas(self, sim, c):
        """Señales analógicas que da el dispositivo (alimentado): lista de (índice de terminal, tensión en V)."""
        return ()

    def entradas_analogicas(self, c, nets, uf, analog):
        """Valores analógicos (V) que lee el dispositivo de la red: `analog` da la tensión de cada raíz de red con señal
        analógica (la raíz se obtiene con `uf.find`). Devuelve una lista, o () si no lee ninguna."""
        return ()

    def uniones(self, sim, c, nets):
        """Conexiones internas del dispositivo en este momento (por ejemplo, un contacto de relé cerrado): lista de pares
        de redes (de las de sus terminales, `nets`) que quedan unidas. Dependen de su estado, no del esquema."""
        return ()

    def fuentes(self, sim, c, nets):
        """Fuentes de tensión continua que da el dispositivo en este momento (salidas a transistor): lista de (polo, red) con el polo
        "+" o "-"; como las fuentes de alimentación, las redes con el mismo polo quedan al mismo potencial."""
        return ()

    def salida(self, sim, c, en):
        """Salida del dispositivo: ¿está «activo» lo que lleva su etiqueta? (`en`: ¿alimentado?)."""
        return en

    def etapa(self, sim, c, en):
        """Instantánea (comparable con ==) del estado de sus salidas, que leen `contacto` y el propio
        simulador para saber cuándo ha dejado de cambiar algo. None si no hay."""
        return None

    def contacto(self, sim, c, contacto):
        """¿Está accionado este contacto (de cualquier tipo) que lleva la misma etiqueta? True/False, o
        None para que lo decida el simulador como si no hubiese dispositivo."""
        return None

    def acompanantes(self, c):
        """Contactos que se colocan junto al dispositivo al ponerlo en el esquema: lista de
        (tipo, dx, dy, nombres de terminales), con dx y dy respecto de su centro (sin girar)."""
        return []

    def paso(self, sim, c, en, dt):
        """Avanza `dt` segundos (cuenta de tiempo y estado interno)."""

    def reiniciar(self, sim, c):
        """Vuelve a empezar (por ejemplo, al cambiar de función en su ventana)."""
        sim.dev_state.pop(c["id"], None)
        sim.timer_el[c["id"]] = 0.0

    def texto(self, c, live=None):
        """Tiempo que se muestra en el esquema y en el panel: programado (sin `live`) o en curso."""
        return ""

    def contando(self, live, c):
        """¿Está contando tiempo ahora mismo? (lo usa el panel de simulación)"""
        return False

    def indicadores(self, live, c):
        """Indicadores luminosos del símbolo durante la simulación: lista de (nombre, encendido, parpadea),
        en el orden en que se dibujan. `parpadea` = encendido intermitente mientras cuenta."""
        return []
