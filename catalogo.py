"""Catálogo de tipos de componente: terminales, nombres, categorías de la paleta y
parámetros configurables (temporizadores, contadores, selectores...).

Es solo datos y utilidades sobre ellos; `model` los reexporta, así que el resto del
programa sigue importando desde `model`.
"""
from consts import BLUE_GUIDE, BLUE_PALE, GREEN_PALE, WHITE


def poles(n, spacing=20, half=20):
    """Terminales de un elemento de n polos: (arriba, abajo) por cada polo."""
    out = []
    for i in range(n):
        x = int(round((i - (n - 1) / 2) * spacing))
        out += [(x, -half), (x, half)]
    return out


def _t(name, terms, kind, label, prefix, box=(16, 20), **extra):
    d = dict(name=name, terms=terms, kind=kind, default_label=label,
             prefix=prefix, box=box)
    d.update(extra)
    return d


def _borne(nombre, phases):
    """Bornero de alimentación «-X»: un terminal por potencial, separados 40 (dos cuadrículas).

    Los terminales caen siempre en puntos de la cuadrícula; el origen es el terminal
    central (o el anterior al centro si hay un número par).
    """
    n = len(phases)
    terms = [((i - (n - 1) // 2) * 40, 20) for i in range(n)]
    d = _t(nombre, terms, "source", "X1", None, phase=phases[0], phases=list(phases), dash=True,
           box=(max(abs(terms[0][0]), abs(terms[-1][0])) + 8, 20), borne_n=n)
    return d


AC3 = [(-40, -80), (0, -80), (40, -80), (80, -80)]       # U1 V1 W1 y PE (arriba)


def _motor_t(nombre, terms, names, **extra):
    """Motor: círculo de radio 56 con las bornas arriba (y abajo); PE sale por la derecha."""
    d = _t(nombre, terms, "motor", "M1", "M", box=extra.pop("box", (86, 80)), **extra)
    d["tnames"] = list(names)
    return d


def _paso(n):
    """Bornero de paso: n círculos sin ninguna conexión eléctrica, que se colocan sobre los cables."""
    xs = [(i - (n - 1) // 2) * 40 for i in range(n)]
    return _t("Borna" if n == 1 else f"{n} bornas", [], "pass", "X1", None,
              box=(max(abs(xs[0]), abs(xs[-1])) + 8, 20), borne_n=n, circles=xs)


# Definición de los tipos de componente.
#   terms:  posición de los terminales (relativa al centro, sin rotar)
#   kind:   source | switch | changeover | selector | bistable | load | motor
#           switch: los terminales van por pares (un par = un polo)
#   prefix: prefijo para etiquetas automáticas (None = no se autonumera)
#   box:    semiancho y semialto de la zona de selección
#   phase:  (fuentes) nombre del potencial que aportan
TYPES = {
    # borneros de alimentación (los que aparecen en la paleta)
    "GND": _t("Tierra", [(0, -20)], "source", "", None, phase="PE", phases=["PE"],
              box=(18, 20), earth=True),
    # conexiones entre hojas (o dentro de una misma): el nombre y la hoja deben coincidir
    "CONN_OUT": _t("Conexión de salida", [(-40, 0)], "conn", "Conexión", None, box=(24, 10), box_off=(-20, 0)),
    "CONN_IN": _t("Conexión de entrada", [(40, 0)], "conn", "Conexión", None, box=(24, 10), box_off=(20, 0)),
    "BP1": _paso(1), "BP2": _paso(2), "BP3": _paso(3), "BP4": _paso(4),
    "X_L": _borne("Borna L", ["L"]),
    "X_N": _borne("Borna N", ["N"]),
    "X_PE": _borne("Borna PE", ["PE"]),
    "X_LN": _borne("Bornero L N", ["L", "N"]),
    "X_LNPE": _borne("Bornero L N PE", ["L", "N", "PE"]),
    "X_L123": _borne("Bornero L1 L2 L3", ["L1", "L2", "L3"]),
    "X_L123PE": _borne("Bornero L1 L2 L3 PE", ["L1", "L2", "L3", "PE"]),
    "X_L123N": _borne("Bornero L1 L2 L3 N", ["L1", "L2", "L3", "N"]),
    "X_L123NPE": _borne("Bornero L1 L2 L3 N PE", ["L1", "L2", "L3", "N", "PE"]),
    "X_P": _borne("Borna +", ["+"]),
    "X_M": _borne("Borna −", ["-"]),
    "X_PM": _borne("Bornero + −", ["+", "-"]),
    "PB_NO": _t("Pulsador NA", [(0, -40), (0, 40)], "switch", "S1", "S", box=(30, 40)),
    "PB_NC": _t("Pulsador NC", [(0, -40), (0, 40)], "switch", "S0", "S", box=(30, 40)),
    "LS_NO": _t("Final de carrera NA", [(0, -40), (0, 40)], "switch", "B1", "B", box=(33, 40), box_off=(-3, 0)),
    "LS_NC": _t("Final de carrera NC", [(0, -40), (0, 40)], "switch", "B2", "B", box=(33, 40), box_off=(-3, 0)),
    "ESTOP_NO": _t("Seta de emergencia NA", [(0, -40), (0, 40)], "switch", "S1", "S",
                   box=(40, 40)),
    "ESTOP_NC": _t("Seta de emergencia NC", [(0, -40), (0, 40)], "switch", "S0", "S",
                   box=(40, 40)),
    "PEDAL_NO": _t("Pedal NA", [(0, -40), (0, 40)], "switch", "S1", "S", box=(36, 40), box_off=(-6, 0)),
    "PEDAL_NC": _t("Pedal NC", [(0, -40), (0, 40)], "switch", "S0", "S", box=(36, 40), box_off=(-6, 0)),
    "KEY_NO": _t("Llave NA", [(0, -40), (0, 40)], "switch", "S1", "S", box=(37, 40), box_off=(-7, 0)),
    "KEY_NC": _t("Llave NC", [(0, -40), (0, 40)], "switch", "S0", "S", box=(37, 40), box_off=(-7, 0)),
    "PT100": _t("Sonda de temperatura PT100", [(0, -60), (0, 60)], "sensor", "B1", "B", box=(20, 60)),
    "TERMOPAR": _t("Termopar", [(20, -20), (20, 20)], "sensor", "B1", "B", box=(30, 30)),
    "LOADCELL": _t("Célula de carga", [(0, -80), (80, 0), (0, 80), (-80, 0)], "sensor", "B1", "B", box=(80, 80), own_names=True),
    "THERMO": _t("Termostato", [(0, -40), (0, 40)], "switch", "B1", "B", box=(40, 40), box_off=(-10, 0)),
    "PRESS": _t("Presostato", [(0, -40), (0, 40)], "switch", "B1", "B", box=(40, 40), box_off=(-10, 0)),
    "SW_NO": _t("Interruptor / Selector", [(0, -40), (0, 40)], "switch", "S1", "S", box=(38, 40)),
    "SEL2": _t("Conmutador/Selector de dos posiciones", [(0, -40), (-20, 40), (20, 40)],
               "selector", "S1", "S", box=(66, 40)),
    "SEL3_I0II": _t("Conmutador/Selector de tres posiciones I - 0 - II",
                    [(0, -40), (-20, 40), (20, 40)], "selector", "S1", "S", box=(66, 40)),
    "SEL3_III": _t("Conmutador/Selector de tres posiciones I - II - III",
                   [(0, -40), (-40, 40), (0, 40), (40, 40)], "selector", "S1", "S", box=(90, 40)),
    "CROSS": _t("Conmutador cruzamiento", [(-20, -40), (20, -40), (-20, 40), (20, 40)],
                "selector", "S1", "S", box=(66, 40)),
    "TRIP_OL_NC": _t("Contacto NC aux. disparo sobrecarga", [(0, -40), (0, 40)], "switch", "Q1",
                    None, box=(50, 40)),
    "TRIP_OL_NO": _t("Contacto NA aux. disparo sobrecarga", [(0, -40), (0, 40)], "switch", "Q1",
                    None, box=(50, 40)),
    "TRIP_SC_NC": _t("Contacto NC aux. disparo cortocircuito", [(0, -40), (0, 40)], "switch", "Q1",
                    None, box=(50, 40)),
    "TRIP_SC_NO": _t("Contacto NA aux. disparo cortocircuito", [(0, -40), (0, 40)], "switch", "Q1",
                    None, box=(50, 40)),
    "TRIP_OLSC_NC": _t("Contacto NC aux. disparo sobreintensidad", [(0, -40), (0, 40)], "switch", "Q1",
                    None, box=(50, 40)),
    "TRIP_OLSC_NO": _t("Contacto NA aux. disparo sobreintensidad", [(0, -40), (0, 40)], "switch", "Q1",
                    None, box=(50, 40)),
    "FUSE1P": _t("Fusible 1P", poles(1, 40, 40), "switch", "F1", "F", box=(34, 40)),
    "FUSE1N": _t("Fusible 1P+N", poles(2, 40, 40), "switch", "F1", "F", box=(54, 40)),
    "FUSE3P": _t("Fusible 3P", poles(3, 40, 40), "switch", "F1", "F", box=(94, 40)),
    "FUSE3N": _t("Fusible 3P+N", poles(4, 40, 40), "switch", "F1", "F", box=(94, 40)),
    "FSW1": _t("Seccionador fusible 1P", poles(1, 40, 40), "switch", "F1", "F", box=(34, 40)),
    "FSW1N": _t("Seccionador fusible 1P+N", poles(2, 40, 40), "switch", "F1", "F", box=(54, 40)),
    "FSW3": _t("Seccionador fusible 3P", poles(3, 40, 40), "switch", "F1", "F", box=(74, 40)),
    "FSW3N": _t("Seccionador fusible 3P+N", poles(4, 40, 40), "switch", "F1", "F", box=(94, 40)),
    "DISC2": _t("Interruptor seccionador 2P", poles(2, 40, 40), "switch", "S1", "S", box=(94, 40)),
    "DISC3": _t("Interruptor seccionador 3P", poles(3, 40, 40), "switch", "S1", "S", box=(114, 40)),
    "DISC4": _t("Interruptor seccionador 4P", poles(4, 40, 40), "switch", "S1", "S", box=(134, 40)),
    "MT1P": _t("Interruptor magnetotérmico 1P", [(x, y) for x in poles(1, 40, 0)[::2] for x in [x[0]] for y in (-80, 60)], "switch", "Q1", "Q", box=(100, 80)),
    "MT1N": _t("Interruptor magnetotérmico 1P+N", [(x, y) for x in poles(2, 40, 0)[::2] for x in [x[0]] for y in (-80, 60)], "switch", "Q1", "Q", box=(120, 80)),
    "MT2P": _t("Interruptor magnetotérmico 2P", [(x, y) for x in poles(2, 40, 0)[::2] for x in [x[0]] for y in (-80, 60)], "switch", "Q1", "Q", box=(120, 80)),
    "MT3P": _t("Interruptor magnetotérmico 3P", [(x, y) for x in poles(3, 40, 0)[::2] for x in [x[0]] for y in (-80, 60)], "switch", "Q1", "Q", box=(140, 80)),
    "MT3N": _t("Interruptor magnetotérmico 3P+N", [(x, y) for x in poles(4, 40, 0)[::2] for x in [x[0]] for y in (-80, 60)], "switch", "Q1", "Q", box=(160, 80)),
    "MT4P": _t("Interruptor magnetotérmico 4P", [(x, y) for x in poles(4, 40, 0)[::2] for x in [x[0]] for y in (-80, 60)], "switch", "Q1", "Q", box=(160, 80)),
    "RCD2": _t("Interruptor diferencial 2P", poles(2, 40, 60), "switch", "F1", "F", box=(100, 60)),
    "RCD4": _t("Interruptor diferencial 4P", poles(4, 40, 60), "switch", "F1", "F", box=(140, 60)),
    "SPD1": _t("Limitador de sobretensiones transitorias monofásico",
               [(-20, -60), (20, -60), (-20, 60)], "surge", "F1", "F", box=(40, 60)),
    "SPD3": _t("Limitador de sobretensiones transitorias trifásico",
               [(-60, -60), (-20, -60), (20, -60), (60, -60), (-60, 60)], "surge", "F1", "F", box=(80, 60)),
    "OVP1": _t("Protector sobretensiones permanentes monofásico", poles(2, 40, 60), "switch", "Q1", "Q", box=(100, 60)),
    "OVP3": _t("Protector sobretensiones permanentes trifásico", poles(4, 40, 60), "switch", "Q1", "Q", box=(140, 60)),
    "SPDC1": _t("Protector sobretensiones combinado monofásico",
                [(x, y) for x in (-20, 20) for y in (-60, 120)] + [(60, 120)], "switch", "Q1", "Q", box=(120, 120)),
    "SPDC3": _t("Protector sobretensiones combinado trifásico",
                [(x, y) for x in (-60, -20, 20, 60) for y in (-60, 120)] + [(100, 120)], "switch", "Q1", "Q",
                box=(240, 120)),
    "RT3": _t("Relé térmico", poles(3, 40, 40), "switch", "F1", None, box=(60, 40)),
    "GM3": _t("Guardamotor", [(x, y) for x in poles(3, 40, 0)[::2] for x in [x[0]] for y in (-80, 60)], "switch", "Q1", "Q",
              box=(140, 80)),
    "DMAG3": _t("Disyuntor magnético", poles(3, 40, 60), "switch", "Q1", "Q", box=(130, 60)),
    "TR1": _t("Transformador monofásico", [(-40, -60), (40, -60), (-40, 40), (40, 40)], "passive", "T1", "T",
              box=(40, 60)),
    "TR3": _t("Transformador trifásico", [(-40, -60), (0, -60), (40, -60), (-40, 40), (0, 40), (40, 40)],
              "passive", "T1", "T", box=(40, 60)),
    "AT1": _t("Autotransformador monofásico", [(0, -60), (0, 60), (20, 0)], "passive", "T1", "T", box=(30, 60)),
    "AT3": _t("Autotransformador trifásico",
              [(x + d, y) for x in (-80, 0, 80) for d, y in ((0, -60), (0, 60), (20, 0))], "passive", "T1", "T",
              box=(100, 60)),
    "CAP": _t("Condensador", [(0, -40), (0, 40)], "passive", "C", None, box=(24, 40)),
    "DIODE": _t("Diodo", [(0, -40), (0, 40)], "passive", "D", None, box=(20, 40)),
    "BR1": _t("Puente rectificador monofásico", [(-40, -100), (40, -100), (-40, 100), (40, 100), (120, 0)],
              "passive", "V", None, box=(120, 100)),
    "BR3": _t("Puente rectificador trifásico", [(-80, -100), (0, -100), (80, -100), (-40, 100), (40, 100), (160, 0)],
              "passive", "V", None, box=(160, 100)),
    "PSU1": _t("Fuente de alimentación monofásica", [(-40, -100), (40, -100), (-40, 100), (40, 100), (120, 0)],
               "passive", "V", None, box=(120, 100)),
    "PSU3": _t("Fuente de alimentación trifásica", [(-80, -100), (0, -100), (80, -100), (-40, 100), (40, 100), (160, 0)],
               "passive", "V", None, box=(160, 100)),
    "R1": _t("Resistencia monofásica", [(0, -60), (0, 60)], "passive", "R1", "R", box=(20, 60)),
    "R3": _t("Resistencia trifásica", [(x, y) for x in (-40, 0, 40) for y in (-60, 60)], "passive", "R1", "R",
             box=(60, 60)),
    "POT": _t("Potenciómetro", [(0, -60), (0, 60), (40, 0)], "passive", "W1", "W", box=(50, 60)),
    "CONT_NO": _t("Contacto NA auxiliar", [(0, -40), (0, 40)], "switch", "K1", None,
                  box=(24, 40)),
    "CONT_NC": _t("Contacto NC auxiliar", [(0, -40), (0, 40)], "switch", "K1", None,
                  box=(24, 40)),
    "CONT_SUB": _t("Contactos de las salidas auxiliares SUB1 y SUB2 (común)", [(0, -60), (-20, 40), (20, 40)], "dualno", "K1",
                   None, box=(34, 60)),
    "CONT_CO": _t("Contacto conmutado", [(0, -40), (-20, 40), (20, 40)], "changeover", "K1",
                  None, box=(30, 40)),
    "DET2_NO": _t("Detector inductivo 2 hilos NA", [(0, -60), (0, 60)], "detector", "B1", "B",
                  box=(88, 60), wires=2, nc=False),
    "DET2_NC": _t("Detector inductivo 2 hilos NC", [(0, -60), (0, 60)], "detector", "B1", "B",
                  box=(88, 60), wires=2, nc=True),
    "DET3_NO": _t("Detector inductivo 3 hilos NA", [(0, -60), (0, 60), (120, 0)], "detector", "B1", "B",
                  box=(124, 60), wires=3, nc=False),
    "DET3_NC": _t("Detector inductivo 3 hilos NC", [(0, -60), (0, 60), (120, 0)], "detector", "B1", "B",
                  box=(124, 60), wires=3, nc=True),
    "DETC2_NO": _t("Detector capacitivo 2 hilos NA", [(0, -60), (0, 60)], "detector", "B1", "B",
                  box=(88, 60), wires=2, nc=False, sensor="cap"),
    "DETC2_NC": _t("Detector capacitivo 2 hilos NC", [(0, -60), (0, 60)], "detector", "B1", "B",
                  box=(88, 60), wires=2, nc=True, sensor="cap"),
    "DETC3_NO": _t("Detector capacitivo 3 hilos NA", [(0, -60), (0, 60), (120, 0)], "detector", "B1", "B",
                  box=(124, 60), wires=3, nc=False, sensor="cap"),
    "DETC3_NC": _t("Detector capacitivo 3 hilos NC", [(0, -60), (0, 60), (120, 0)], "detector", "B1", "B",
                  box=(124, 60), wires=3, nc=True, sensor="cap"),
    "DETM2_NO": _t("Detector magnético 2 hilos NA", [(0, -60), (0, 60)], "detector", "B1", "B",
                  box=(88, 60), wires=2, nc=False, sensor="mag"),
    "DETM2_NC": _t("Detector magnético 2 hilos NC", [(0, -60), (0, 60)], "detector", "B1", "B",
                  box=(88, 60), wires=2, nc=True, sensor="mag"),
    "DETM3_NO": _t("Detector magnético 3 hilos NA", [(0, -60), (0, 60), (120, 0)], "detector", "B1", "B",
                  box=(124, 60), wires=3, nc=False, sensor="mag"),
    "DETM3_NC": _t("Detector magnético 3 hilos NC", [(0, -60), (0, 60), (120, 0)], "detector", "B1", "B",
                  box=(124, 60), wires=3, nc=True, sensor="mag"),
    "FOTO3_NO": _t("Fotocélula 3 hilos NA", [(0, -60), (0, 60), (120, 0)], "detector", "B1", "B",
                  box=(124, 60), wires=3, nc=False, sensor="foto"),
    "FOTO3_NC": _t("Fotocélula 3 hilos NC", [(0, -60), (0, 60), (120, 0)], "detector", "B1", "B",
                  box=(124, 60), wires=3, nc=True, sensor="foto"),
    "BARR_REFLEX": _t("Barrera fotoeléctrica reflex",
                      [(-60, -120), (60, -120), (-100, 120), (-60, 120), (-20, 120)], "sensor", "B1", "B",
                      box=(124, 120)),
    "EMISOR_FOTO": _t("Emisor fotoeléctrico", [(0, -60), (0, 60)], "sensor", "B1", "B", box=(116, 60)),
    "LS_CO": _t("Final de carrera conmutado", [(0, -40), (-20, 40), (20, 40)], "changeover",
                "B1", "B", box=(46, 40)),
    "TRIP_OL_CO": _t("Contacto aux. disparo sobrecarga conmutado",
                     [(0, -40), (-20, 40), (20, 40)], "changeover", "Q1", None, box=(50, 40)),
    **{f"CONT_P{n}": _t(f"Contactos potencia {n}P", poles(n, 40, 40), "switch", "KM1", None,
                        box=(20 * n + 10, 40)) for n in (2, 3, 4)},
    **{k: _t("Contador ascendente descendente",
             [(-120, -60), (-60, -60), (0, -60), (60, -60), (120, -60), (-120, 60)],
             "counter", "C1", "C", box=(140, 60)) for k in ("CTUD", "CTDIR")},
    "COIL": _t("Bobina contactor / relé", [(0, -40), (0, 40)], "load", "K1", "K",
               box=(32, 40)),
    "COIL_UV": _t("Bobina de mínima tensión", [(0, -40), (0, 40)], "load", "Q1", None, box=(32, 40)),
    "COIL_SHUNT": _t("Bobina de apertura", [(0, -40), (0, 40)], "load", "Q1", None, box=(32, 40)),
    "TON": _t("Temporizador conexión TON", [(0, -40), (0, 40)], "load", "KT1", "KT",
              box=(32, 40)),
    "TOFF": _t("Temporizador desconexión TOFF", [(0, -40), (0, 40)], "load", "KT1",
               "KT", box=(32, 40)),
    "TONOFF": _t("Temporizador conexión desconexión", [(0, -40), (0, 40)], "load",
                 "KT1", "KT", box=(32, 40)),
    "CT_MFS21S": _t("Temporizador ABB CT-MFS.21S",
                    [(-100, -80), (-100, 80), (-40, -80), (20, -80), (80, -80), (80, 80)],
                    "load", "KT1", "KT", box=(120, 80), own_names=True),
    "RE7ML11BU": _t("Temporizador Schneider RE7ML11BU",
                    [(-100, -80), (-100, 80), (-60, -80), (-20, -80), (40, -80), (100, -80), (160, -80),
                     (160, 80)],
                    "load", "KT1", "KT", box=(160, 80), box_off=(40, 0), own_names=True),
    "GRT8M1": _t("Temporizador GEYA GRT8-M1", [(-60, -80), (-60, 80), (20, -80)],
                 "load", "KT1", "KT", box=(90, 80), box_off=(10, 0), own_names=True),
    "GRT8X1": _t("Temporizador GEYA GRT8-X1", [(-60, -80), (-60, 80), (20, -80)],
                 "load", "KT1", "KT", box=(90, 80), box_off=(10, 0), own_names=True),
    "GRT8K1": _t("Temporizador GEYA GRT8-K1", [(-60, -80), (-60, 80), (20, -80)],
                 "load", "KT1", "KT", box=(90, 80), box_off=(10, 0), own_names=True),
    "ERX20": _t("Temporizador SAMWHA ERX-20", [(-60, -80), (-60, 80), (20, -80)],
                "load", "KT1", "KT", box=(90, 80), box_off=(10, 0), own_names=True),
    "MCB10": _t("Temporizador SAMWHA MCB-10", [(-60, -80), (-60, 80), (20, -80)],
                "load", "KT1", "KT", box=(90, 80), box_off=(10, 0), own_names=True),
    "VG531T": _t("Temporizador VENGIM VG531T", [(-60, -80), (-60, 80), (20, -80)],
                 "load", "KT1", "KT", box=(90, 80), box_off=(10, 0), own_names=True),
    "E5CN": _t("Controlador de temperatura OMRON E5CN", [(-60, -80), (-60, 80), (120, -40), (120, 0), (120, 40)],
               "load", "K1", "K", box=(100, 80), box_off=(20, 0), own_names=True),
    # Controlador de temperatura CH702: alimentación (1 arriba, 2 abajo) a la izquierda, sensor (16, 17, 18) a la derecha y 4 y 3 abajo, sin función
    "CH702": _t("Controlador de temperatura CH702", [(-60, -100), (-60, 100), (120, -60), (120, -20), (120, 20), (0, 100), (80, 100)],
                "load", "K1", "K", box=(100, 100), box_off=(20, 0), own_names=True),
    # Contador OMRON H7CC-AD: arriba 2, 11 (+12 V), 7 (reset), 8 (CP2), 9 (CP1) y 10 (reset total); abajo 1 y 6 (0 V)
    "H7CC": _t("Contador OMRON H7CC-AD", [(0, 120), (0, -60), (120, -60), (180, -60), (240, -60), (300, -60), (60, 120), (60, -60)],
               "load", "K1", "K", box=(150, 100), box_off=(140, 30), own_names=True),
    "WCTRL": _t("Controlador de células de carga (pesaje)", [(-60, -80), (-60, 100), (0, -80), (60, -80), (220, 0), (220, 20), (220, 40), (220, 60), (120, -80), (180, -80)],
                "load", "K1", "K", box=(140, 90), box_off=(60, 10), own_names=True),
    # Acondicionador de señal PT100 a 0-10 V: alimentación (+24V, 0V) y salida a la derecha, sonda PT100 de tres hilos a la izquierda
    "RTD": _t("Acondicionador de señal RTD", [(100, -40), (100, 40), (100, 0), (-100, -40), (-100, 0), (-100, 40)],
              "load", "K1", "K", box=(100, 60), own_names=True),
    # Voltímetro: mide la tensión de las señales analógicas (0-10 V) entre sus dos bornas
    "VOLT": _t("Voltímetro", [(0, -40), (0, 40)], "meter", "PV1", "PV", box=(26, 40)),
    "FLASH": _t("Relé intermitente", [(0, -40), (0, 40)], "load", "KT1", "KT", box=(32, 40)),
    "TELERR": _t("Telerruptor (relé de impulso)", [(0, -40), (0, 40)], "load", "K1", "K",
                 box=(32, 40)),
    "BIESTABLE": _t("Relé biestable", [(-20, -40), (20, -40), (0, 40)], "bistable", "K1", "K",
                    box=(32, 40)),
    "VALVE": _t("Electroválvula", [(0, -40), (0, 40)], "load", "Y1", "Y", box=(54, 40)),
    "BUZZER": _t("Zumbador", [(0, -40), (0, 40)], "load", "H1", "H", box=(44, 40)),
    "LAMP": _t("Piloto de señalización", [(0, -40), (0, 40)], "load", "H1", "H", box=(26, 40)),
    "MOT_JA": _motor_t("Motor asíncrono trifásico de jaula de ardilla", AC3, ["U1", "V1", "W1", "PE"]),
    "MOT_JT": _motor_t("Motor asíncrono trifásico de jaula de ardilla con termistor", AC3 + [(-40, 80), (40, 80)],
                       ["U1", "V1", "W1", "PE", "T1", "T2"], thermistor=True),
    "MOT_YD": _motor_t("Motor asíncrono trifásico de jaula de ardilla YD", AC3 + [(-40, 80), (0, 80), (40, 80)],
                       ["U1", "V1", "W1", "PE", "W2", "U2", "V2"]),
    "MOT_RB": _motor_t("Motor asíncrono trifásico de rotor bobinado", AC3 + [(-40, 80), (0, 80), (40, 80)],
                       ["U1", "V1", "W1", "PE", "K", "L", "M"], ring=True),
    "MOT_DAH": _motor_t("Motor asíncrono trifásico Dahlander", AC3 + [(-40, 80), (0, 80), (40, 80)],
                        ["1U", "1V", "1W", "PE", "2W", "2U", "2V"], extra_text="D"),
    "MOT_DI": _motor_t("Motor asíncrono trifásico devanados independientes", AC3 + [(-40, 80), (0, 80), (40, 80)],
                       ["U1", "V1", "W1", "PE", "U2", "V2", "W2"], extra_text="I-II"),
    "MOT_SRB": _motor_t("Motor síncrono trifásico rotor bobinado", AC3 + [(-40, 80), (40, 80)],
                        ["U1", "V1", "W1", "PE", "F1", "F2"], ring=True),
    "MOT_SPM": _motor_t("Motor síncrono trifásico imanes permanentes", AC3,
                        ["U1", "V1", "W1", "PE"], magnet=True),
    "MOT_M1": _motor_t("Motor monofásico simplificado", [(-40, -80), (40, -80), (80, -80)],
                       ["U1", "V1", "PE"], feed=(0, 1), phases_n=1),
    "MOT_AM1": _motor_t("Motor asíncrono monofásico", [(-40, -80), (40, -80), (80, -80), (-40, 80), (40, 80)],
                        ["U1", "V1", "PE", "U2", "V2"], feed=(0, 1), phases_n=1),
    "MOT_DCPM": _motor_t("Motor corriente continua imanes permanentes", [(-100, 0), (100, 0), (0, -100)],
                         ["A1", "A2", "PE"], feed=(0, 1), dc="pm", box=(106, 100), own_names=True),
    "MOT_DCEX": _motor_t("Motor corriente continua excitación independiente",
                         [(-100, 0), (100, 0), (-100, 100), (100, 100), (0, -100)], ["A1", "A2", "F1", "F2", "PE"],
                         feed=(0, 1), dc="ex", box=(106, 106), own_names=True),
    "STEP_U": _t("Motor paso a paso unipolar", [(-80, -40), (-80, 0), (-80, 40), (-40, 80), (0, 80), (40, 80)],
                 "passive", "M", None, box=(88, 80), own_names=True),
    "STEP_B": _t("Motor paso a paso bipolar", [(-80, -40), (-80, 40), (-40, 80), (40, 80)],
                 "passive", "M", None, box=(88, 80), own_names=True),
    "BRAKE": dict(_motor_t("Freno", [(40, -40), (40, 0), (40, 40)], ["U1", "N", "PE"], feed=(0, 1),
                           box=(70, 80), own_names=True), default_label="V", prefix=None),
    # neumática (ver neumatica.py): cada elemento lleva dentro su válvula y sus detectores y no tiene terminales: sus bobinas y detectores actúan
    # por etiqueta. Cilindro de simple efecto (válvulas 3/2 y 3/3), de doble efecto y actuador giratorio (4/2, 5/2 y 5/3) y ventosa (3/2).
    "CYL_SE": _t("Cilindro simple efecto y electroválvula", [], "cilindro", "-A", None, box=(403, 360), box_off=(52, 215)),
    "CYL_DE": _t("Cilindro doble efecto y electroválvula", [], "cilindro", "-A", None, box=(390, 310), box_off=(87, 161)),
    "VENTOSA": _t("Ventosa y electroválvula", [], "cilindro", "-A", None, box=(300, 290), box_off=(-10, 252)),
    "ACT_GIR": _t("Actuador giratorio y electroválvula", [], "cilindro", "-A", None, box=(330, 292), box_off=(-50, 142)),
}

# Nombres de los terminales por omisión (en el orden de `terms`). Se pueden cambiar
# en cada componente (campo "tn"). Las fuentes no tienen nombres de terminal.
MOTOR_TERMS = {k: v["tnames"] for k, v in TYPES.items() if "tnames" in v}
MOTORS = tuple(k for k, v in TYPES.items() if v["kind"] == "motor")      # MOTOR3 y los nuevos
TERM_NAMES = {
    "PB_NO": ["13", "14"], "PB_NC": ["11", "12"],
    "LS_NO": ["13", "14"], "LS_NC": ["11", "12"],
    "DET2_NO": ["1", "2"], "DET2_NC": ["1", "2"], "DET3_NO": ["+", "-", "S"], "DET3_NC": ["+", "-", "S"],
    "DETC2_NO": ["1", "2"], "DETC2_NC": ["1", "2"], "DETC3_NO": ["+", "-", "S"], "DETC3_NC": ["+", "-", "S"],
    "DETM2_NO": ["1", "2"], "DETM2_NC": ["1", "2"], "DETM3_NO": ["+", "-", "S"], "DETM3_NC": ["+", "-", "S"],
    "FOTO3_NO": ["+", "-", "S"], "FOTO3_NC": ["+", "-", "S"],
    "BARR_REFLEX": ["1", "2", "3", "4", "5"], "EMISOR_FOTO": ["1", "2"],
    "ESTOP_NO": ["13", "14"], "ESTOP_NC": ["11", "12"],
    "PEDAL_NO": ["13", "14"], "PEDAL_NC": ["11", "12"],
    "LOADCELL": ["RD", "WH", "BK", "GN"], "KEY_NO": ["13", "14"], "KEY_NC": ["11", "12"], "THERMO": ["3", "4"], "PRESS": ["3", "4"], "PT100": ["A", "B"], "TERMOPAR": ["-", "+"],
    "CONT_CO": ["11", "12", "14"], "LS_CO": ["11", "12", "14"],
    "TRIP_OL_CO": ["95", "96", "98"],
    "TRIP_OL_NC": ["95", "96"], "TRIP_OL_NO": ["97", "98"],
    "TRIP_SC_NC": ["95", "96"], "TRIP_SC_NO": ["97", "98"],
    "TRIP_OLSC_NC": ["95", "96"], "TRIP_OLSC_NO": ["97", "98"],
    "SW_NO": ["13", "14"],
    "SEL2": ["11", "12", "14"], "SEL3_I0II": ["1", "2", "3"],
    "SEL3_III": ["1", "2", "3", "4"], "CROSS": ["1", "2", "3", "4"],
    "RT3": [str(i + 1) for i in range(6)], "GM3": [str(i + 1) for i in range(6)],
    "DMAG3": [str(i + 1) for i in range(6)],
    "TR1": ["1", "2", "3", "4"], "TR3": [str(i + 1) for i in range(6)],
    "AT1": ["1", "2", "3"], "AT3": [str(i + 1) for i in range(9)],
    **{k: v for k, v in MOTOR_TERMS.items()},
    "STEP_U": ["1", "5", "3", "2", "6", "4"], "STEP_B": ["1", "2", "3", "4"],
    "CAP": ["1", "2"], "DIODE": ["1", "2"], "BR1": ["1", "2", "3", "4", "PE"], "PSU1": ["1", "2", "3", "4", "PE"],
    "BR3": ["1", "2", "3", "4", "5", "PE"], "PSU3": ["1", "2", "3", "4", "5", "PE"],
    "R1": ["1", "2"], "R3": [str(i + 1) for i in range(6)], "POT": ["1", "2", "3"],
    "SPD1": ["1", "2", "PE"], "SPD3": ["1", "2", "3", "4", "PE"],
    "OVP1": ["1", "2", "3", "4"], "OVP3": [str(i + 1) for i in range(8)],
    "SPDC1": ["1", "2", "3", "4", "PE"], "SPDC3": [str(i + 1) for i in range(8)] + ["PE"],
    **{k: [str(i + 1) for i in range(2 * n)] for k, n in
       (("FUSE1P", 1), ("FUSE3P", 3), ("FUSE1N", 2), ("FUSE3N", 4), ("FSW1", 1), ("FSW1N", 2), ("FSW3", 3), ("FSW3N", 4),
        ("DISC2", 2), ("DISC3", 3), ("DISC4", 4), ("MT1P", 1), ("MT1N", 2), ("MT2P", 2),
        ("MT3P", 3), ("MT3N", 4), ("MT4P", 4), ("RCD2", 2), ("RCD4", 4))},
    "CONT_NO": ["13", "14"], "CONT_NC": ["11", "12"], "CONT_SUB": ["8", "7", "6"],
    "CTUD": ["A1", "CU", "CD", "LD", "RST", "A2"], "CTDIR": ["A1", "C", "DIR", "LD", "RST", "A2"],
    "CONT_P2": ["1", "2", "3", "4"], "CONT_P3": ["1", "2", "3", "4", "5", "6"],
    "CONT_P4": ["1", "2", "3", "4", "5", "6", "7", "8"],
    "COIL_UV": ["D1", "D2"], "COIL_SHUNT": ["C1", "C2"],
    "COIL": ["A1", "A2"], "TELERR": ["A1", "A2"], "VALVE": ["A1", "A2"], "BUZZER": ["X1", "X2"],
    "BIESTABLE": ["A1", "B1", "A2"], "TON": ["A1", "A2"], "TOFF": ["A1", "A2"], "TONOFF": ["A1", "A2"],
    "FLASH": ["A1", "A2"], "CT_MFS21S": ["A1", "A2", "X1", "Y1", "Z1", "Z2"],
    "RE7ML11BU": ["A1", "A2", "B1", "B2", "X1", "Y1", "Z1", "Z2"], "GRT8M1": ["A1", "A2", "S"], "GRT8X1": ["A1", "A2", "S"], "GRT8K1": ["A1", "A2", "S"], "ERX20": ["A1", "A2", "T"], "MCB10": ["A1", "A2", "T"], "VG531T": ["A1", "A2", "S"], "E5CN": ["9", "10", "3", "4", "5"], "CH702": ["1", "2", "16", "17", "18", "4", "3"], "H7CC": ["1", "2", "7", "8", "9", "10", "6", "11"], "RTD": ["+24V", "0V", "0-10V", "1", "2", "2"], "WCTRL": ["20", "19", "4", "3", "8", "7", "6", "5", "10", "9"], "VOLT": ["+", "-"], "LOGO8": ["L1", "N"] + [f"I{n}" for n in range(1, 9)] + [f"Q{q}.{t}" for q in range(1, 5) for t in (1, 2)], "LOGO24": ["L+", "M"] + [f"I{n}" for n in range(1, 9)] + [f"Q{q}.{t}" for q in range(1, 5) for t in (1, 2)],
    "LOGO24T": ["L+", "M"] + [f"I{n}" for n in range(1, 9)] + [x for q in range(1, 5) for x in (f"Q{q}", "M")],      # salidas a transistor: Q y M
   
    "LAMP": ["X1", "X2"],
    "LOGO_EXP24": ["L+", "M"] + [f"I{n}" for n in range(9, 13)] + [f"Q{q}.{t}" for q in range(5, 9) for t in (1, 2)],
    "LOGO_EXP": ["L1", "N"] + [f"I{n}" for n in range(9, 13)] + [f"Q{q}.{t}" for q in range(5, 9) for t in (1, 2)],
    "LOGO_AM2": ["L+", "M", "L+", "M", "U1+", "M1", "I1", "U2+", "M2", "I2"],
    "LOGO_AM2_EA": ["L+", "M", "L+", "M", "I1", "M1", "U1", "I2", "M2", "U2"],
}


def term_names(comp):
    """Nombres de los terminales de un componente (los suyos o los de por omisión)."""
    base = list(TERM_NAMES.get(comp["type"], []))
    custom = comp.get("tn")
    if custom:
        for i, v in enumerate(custom[:len(base)]):
            base[i] = v
    return base


def uses_dash(ctype):
    """¿Su designación lleva «-»? Todos menos las alimentaciones sueltas antiguas (L, N...)."""
    info = TYPES[ctype]
    if info.get("ladder") or info.get("ladder_timer") or info.get("grafcet"):    # los elementos del programa se llaman I1, Q2, T001, 3... sin «-»
        return False
    return info["kind"] not in ("source", "conn") or bool(info.get("dash"))


def ensure_dash(label):
    """Las designaciones de los símbolos empiezan por «-» (-K1, -S2...)."""
    label = (label or "").strip()
    return label if not label or label.startswith("-") else "-" + label


# Colores del piloto: clave, nombre, color encendido y tono suave (edición)
LAMP_COLORS = [("green", "Verde", "#66bb6a", GREEN_PALE),
               ("red", "Rojo", "#ef5350", "#ffcdd2"),
               ("yellow", "Amarillo", "#ffee58", "#fff9c4"),
               ("blue", "Azul", BLUE_GUIDE, BLUE_PALE),
               ("white", "Blanco", WHITE, "")]
LAMP_DEFAULT = "yellow"
LAMP_OFF = "#bdbdbd"             # piloto apagado en la simulación


def lamp_colors(comp):
    """(encendido, suave) del color elegido para un piloto."""
    key = comp.get("color", LAMP_DEFAULT)
    for k, _, on, soft in LAMP_COLORS:
        if k == key:
            return on, soft
    return LAMP_COLORS[2][2], LAMP_COLORS[2][3]


# Elementos cuyo estado en reposo es "cerrado" (se dibujan así en edición)
DEFAULT_CLOSED = {"DET2_NC", "DET3_NC", "DETC2_NC", "DETC3_NC", "DETM2_NC", "DETM3_NC", "FOTO3_NC", "TC_ON_NC", "TC_OFF_NC", "TC_ONOFF_NC", "TRIP_OL_NC", "TRIP_SC_NC", "TRIP_OLSC_NC", "PB_NC", "LS_NC", "ESTOP_NC", "PEDAL_NC", "KEY_NC", "CONT_NC", "FUSE1P", "FUSE3P", "FUSE1N", "FUSE3N", "RT3"}

# Seccionadores con fusible: se abren y cierran a mano en la simulación
FUSE_SWITCHES = ("FSW1", "FSW1N", "FSW3", "FSW3N")
DISCONNECTORS = ("DISC2", "DISC3", "DISC4")        # interruptores seccionadores
MAGNETOS = ("MT1P", "MT1N", "MT2P", "MT3P", "MT3N", "MT4P", "GM3")   # interruptores automáticos magnetotérmicos
THERMALS = ("RT3",)                # relés térmicos (disparan por etiqueta)
OVERVOLTAGE = ("OVP1", "OVP3", "SPDC1", "SPDC3", "DMAG3")      # protectores de sobretensiones permanentes
DIFFERENTIALS = ("RCD2", "RCD4")                   # interruptores automáticos diferenciales
INDUCTIVE = ("DET2_NO", "DET2_NC", "DET3_NO", "DET3_NC")
CAPACITIVE = ("DETC2_NO", "DETC2_NC", "DETC3_NO", "DETC3_NC")
MAGNETIC = ("DETM2_NO", "DETM2_NC", "DETM3_NO", "DETM3_NC")
PHOTOCELLS = ("FOTO3_NO", "FOTO3_NC")
DETECTORS = INDUCTIVE + CAPACITIVE + MAGNETIC + PHOTOCELLS
MANUAL_SWITCHES = FUSE_SWITCHES + DISCONNECTORS + MAGNETOS + DIFFERENTIALS + OVERVOLTAGE
FUSES = ("FUSE1P", "FUSE1N", "FUSE3P", "FUSE3N")   # fusibles: se funden (doble clic) y se reponen (clic)
# Dispositivos de protección: clic = abrir/cerrar; doble clic estando cerrados = disparo por sobreintensidad
# Bobinas que actúan sobre el interruptor automático magnetotérmico de su misma etiqueta:
# la de mínima tensión lo abre si NO está alimentada; la de apertura, si lo está.
RELEASE_COILS = {"COIL_UV": False, "COIL_SHUNT": True}     # tipo -> alimentada = ¿abre?
# Datos de la lista de elementos (clave del componente, texto). Los tipos que los llevan:
BOM_FIELDS = (("comment", "Comentario"), ("loc", "Localización"), ("maker", "Fabricante"),
              ("ref", "Referencia"), ("desc", "Descripción"))
BOM_KEYS = tuple(k for k, _ in BOM_FIELDS)
# Características (no van a la lista de elementos) y casillas que muestran datos en el esquema,
# debajo de la designación: (clave de la casilla, clave del dato, texto).
FEAT_KEY = "feat"
SHOW_FIELDS = (("show_feat", "feat", "Características"), ("show_maker", "maker", "Fabricante"),
               ("show_ref", "ref", "Referencia"))
EXTRA_KEYS = (FEAT_KEY,) + tuple(k for k, _, _ in SHOW_FIELDS)
# La lista de elementos incluye casi todos los elementos; los de la categoría «Contactos»
# solo cuando se marca su casilla (campo "bom"). Quedan fuera las fuentes, conexiones y cruces.
BLOWABLE = FUSES                                    # sin posición abierta/cerrada propia: sanos o fundidos
PROTECTION = frozenset(MANUAL_SWITCHES) | frozenset(BLOWABLE)

# Elementos que se enlazan con otros por la etiqueta (K1, T1, F2...), incluso
# aunque estén en hojas distintas.
# Contactos auxiliares temporizados (conexión, desconexión, conexión-desconexión) NA/NC/conmutado:
# siguen al temporizador de su etiqueta (no tienen tiempos propios).
TIMED = {}                           # tipo -> (función, polo)
for _f, _txt in (("ON", "conexión"), ("OFF", "desconexión"), ("ONOFF", "conexión desconexión")):
    for _p, _pn, _kind, _terms, _tn in (
            ("NO", "NA", "switch", [(0, -40), (0, 40)], ["67", "68"]),
            ("NC", "NC", "switch", [(0, -40), (0, 40)], ["55", "56"]),
            ("CO", "conmutado", "changeover", [(0, -40), (-20, 40), (20, 40)],
             ["55", "56", "58"])):
        _key = f"TC_{_f}_{_p}"
        TYPES[_key] = _t(f"Contacto aux. temporizado {_txt} {_pn}", _terms, _kind, "KT1", None,
                         box=(68 if _p == "CO" else 48, 40))
        TERM_NAMES[_key] = _tn
        TIMED[_key] = (_f, _p)

# Contactos auxiliares de señalización de disparo (de un guardamotor o magnetotérmico)
TRIP_TYPES = {"TRIP_OL_NC", "TRIP_OL_NO", "TRIP_SC_NC", "TRIP_SC_NO", "TRIP_OLSC_NC",
              "TRIP_OLSC_NO"}
LINKED = TRIP_TYPES | set(TIMED) | {"COIL_UV", "COIL_SHUNT", "TOFF", "TONOFF", "FLASH", "VALVE", "TELERR", "BIESTABLE", "TRIP_OL_CO", "LS_CO", "COIL", "TON", "CT_MFS21S", "RE7ML11BU", "GRT8M1", "GRT8X1", "GRT8K1", "ERX20", "MCB10", "VG531T", "E5CN", "CH702", "H7CC", "WCTRL", "RTD", "CONT_NO", "CONT_NC", "CONT_CO", "CONT_SUB", "CTUD", "CTDIR", "CONT_P2", "CONT_P3", "CONT_P4", "RT3",
          "PB_NO", "PB_NC", "LS_NO", "LS_NC", "ESTOP_NO", "ESTOP_NC",
          "PEDAL_NO", "PEDAL_NC", "KEY_NO", "KEY_NC", "THERMO", "PRESS", "SW_NO"} | set(MANUAL_SWITCHES)

# Tipos sin prefijo propio cuyo identificador, aun así, se numera solo al colocarlos
AUTONUMBER = {"RT3", "CONT_P2", "CONT_P3", "CONT_P4"}

# Temporizadores: campos de tiempo que se editan en las propiedades (campo, texto)
# Umbrales que, en vez de un número, pueden tomar la salida de un bloque con salida analógica (se guarda su etiqueta)
UMBRALES_REFERENCIABLES = ("um_on", "um_off", "vg_d1", "vg_d2", "rp_l1", "rp_l2", "mm_modo")
# Márgenes de los parámetros de la rampa analógica (mínimo, máximo)
RANGOS_PARAMETROS = {"tx_pri": (0, 127), "rp_rate": (1, 10000), "rp_max": (-10000, 20000), "rp_st": (0, 20000), "rp_l1": (-10000, 20000), "rp_l2": (-10000, 20000),
                     "mm_modo": (0, 3), "mm_rst": (0, 1), "av_t": (1, 31536000), "av_n": (1, 32767),
                     "um_b": (-10000, 10000), "um_on": (-20000, 20000), "um_off": (-20000, 20000), "um_dif": (-20000, 20000),
                     "pw_min": (-20000, 20000), "pw_max": (-20000, 20000), "vg_d1": (0, 20000), "vg_d2": (0, 20000)}
TEXTO_COLS, TEXTO_FILAS = 16, 6                         # tamaño de la pantalla del LOGO!: los textos de aviso tienen 6 líneas de 16 caracteres
TEXTO_LINEAS = tuple(f"tx_l{k}" for k in range(1, TEXTO_FILAS + 1))
FILTRO_MUESTRAS = (8, 16, 32, 64, 128, 256)             # número de muestras Sn del filtro analógico
TIMER_PARAMS = {
    "LD_TON": [("delay", "Retardo a la conexión (s)")],
    "LD_TOFF": [("delay", "Retardo a la desconexión (s)")],
    "LD_TONOFF": [("delay", "Retardo a la conexión (s)"), ("delay_off", "Retardo a la desconexión (s)")],
    "LD_TONR": [("delay", "Retardo a la conexión (s)")],
    "LD_PULSO": [("delay", "Duración del impulso (s)")],
    "LD_CONTADOR": [("cnt_ini", "Valor inicial"), ("cnt_on", "ON"), ("cnt_off", "OFF")],
    "LD_COMP": [("um_a", "Ganancia A (-10 a 10)"), ("um_b", "Offset B"), ("um_on", "Umbral de conexión On"),
                ("um_off", "Umbral de desconexión Off")],
    "LD_VIGILA": [("um_a", "Ganancia A (-10 a 10)"), ("um_b", "Offset B"), ("vg_d1", "Umbral 1 (superior)"),
                  ("vg_d2", "Umbral 2 (inferior)")],
    "LD_DIFUM": [("um_a", "Ganancia A (-10 a 10)"), ("um_b", "Offset B"), ("um_on", "On"), ("um_dif", "Delta")],
    "LD_RAMPA": [("um_a", "Ganancia A (0 a 10)"), ("um_b", "Offset B"), ("rp_rate", "Velocidad de cambio (pasos/s)"),
                 ("rp_max", "Valor de salida máximo"), ("rp_st", "Offset de arranque/parada"), ("rp_l1", "Nivel 1 (L1)"), ("rp_l2", "Nivel 2 (L2)")],
    "LD_PWM": [("um_a", "Ganancia A (-10 a 10)"), ("um_b", "Offset B"), ("pw_min", "Rango mín."), ("pw_max", "Rango máx."),
               ("delay", "Tiempo periódico T (s)")],
    "LD_FILTRO": [("fl_n", "Número de muestras Sn (8, 16, 32, 64, 128, 256)")],
    "LD_MAXMIN": [("mm_modo", "Modo (0 a 3)")],
    "LD_MEDIO": [("av_t", "Tiempo de muestreo St (s)"), ("av_n", "Número de muestras Sn")],
    "LD_AMP": [("um_a", "Ganancia A (-10 a 10)"), ("um_b", "Offset B")],
    "LD_TEXTO": [("tx_pri", "Prioridad (0 a 127)")],
    "LD_UMBRAL": [("um_a", "Ganancia A (-10 a 10)"), ("um_b", "Offset B"), ("um_on", "Umbral de conexión On"),
                  ("um_off", "Umbral de desconexión Off")],
    "LD_BIFUNCIONAL": [("delay", "Tiempo de desconexión T (s)"), ("delay_tl", "Pulsación larga TL (s)"),
                       ("delay_pre", "Tiempo de preaviso T! (s)"), ("delay_aviso", "Duración del aviso T!L (s)")],
    "LD_ESCALERA": [("delay", "Tiempo de desconexión T (s)"), ("delay_pre", "Tiempo de preaviso (s)"),
                    ("delay_aviso", "Duración del impulso de aviso (s)")],
    "LD_GENERADOR": [("delay", "Tiempo en bajo TL (s)"), ("delay_off", "Tiempo en alto TH (s)")],
    "LD_FLANCO": [("delay", "Tiempo de pausa TL (s)"), ("delay_off", "Duración del impulso TH (s)")],
    "TON": [("delay", "Retardo a la conexión (s)")],
    "TOFF": [("delay", "Retardo a la desconexión (s)")],
    "TONOFF": [("delay", "Retardo a la conexión (s)"), ("delay_off", "Retardo a la desconexión (s)")],
    "FLASH": [("delay", "Tiempo activo (s)"), ("delay_off", "Tiempo inactivo (s)")],
    "RTD": [("rtd_t10", "Temperatura correspondiente a 10V (°C)"), ("rtd_t0", "Temperatura correspondiente a 0V (°C)")],
}
# Contadores: campos configurables (campo, texto) y valores por defecto
COUNTER_PARAMS = {k: [("cnt_on", "Valor ON"), ("cnt_off", "Valor OFF"), ("cnt_pv", "Valor PV")]
                  for k in ("CTUD", "CTDIR")}
COUNTER_DEFAULTS = {"cnt_on": 5, "cnt_off": 0, "cnt_pv": 5, "delay_pre": 2.0, "delay_aviso": 1.0, "delay_tl": 2.0, "cnt_ini": 0,
                    "um_a": 1.0, "um_b": 0, "um_on": 0, "um_off": 0, "vg_d1": 0, "vg_d2": 0, "um_dif": 0, "rp_rate": 10, "rp_max": 1000, "rp_st": 0, "rp_l1": 0, "rp_l2": 0, "pw_min": 0, "pw_max": 1000, "fl_n": 8, "mm_modo": 0, "mm_rst": 0, "av_t": 1, "av_n": 10, "rtd_t10": 100.0, "rtd_t0": 0.0, "tx_pri": 0}
COUNTERS = {"CTUD", "CTDIR"}
# Ajustes de un elemento que se copian al pegarlo o duplicarlo: los de los temporizadores y contadores (derivados de sus tablas) y los de las
# funciones analógicas que no son un número suelto. Un parámetro nuevo basta con añadirlo a TIMER_PARAMS y a COUNTER_DEFAULTS.
CLAVES_AJUSTES = tuple(dict.fromkeys(("range", "pot", "func", "inst", "ma_v", "ma_op", "ma_pr", "ma_qen", "em_ref", "em_err", "em_auto", *TEXTO_LINEAS, *COUNTER_DEFAULTS,
                                      *(f for ps in (*TIMER_PARAMS.values(), *COUNTER_PARAMS.values()) for f, _ in ps))))
# Descripción de cada terminal del contador (para el panel de propiedades)
COUNTER_TERMS = {
    "CTUD": ("Alimentación superior", "Incrementar", "Decrementar", "Cargar", "Reset",
             "Alimentación inferior"),
    "CTDIR": ("Alimentación superior", "Contar", "Dirección", "Cargar", "Reset",
              "Alimentación inferior")}
# Modelos de CPU (230 V: L1, N; 12/24 V: L+, M) y de módulo de ampliación: mismo programa, mismos terminales y mismo funcionamiento.
TIPOS_CPU = ("LOGO8", "LOGO24", "LOGO24T")
TIPOS_EXP = ("LOGO_EXP", "LOGO_EXP24")
TIMERS = {"TON", "TOFF", "TONOFF", "FLASH", "CT_MFS21S", "RE7ML11BU", "GRT8M1", "GRT8X1", "GRT8K1", "ERX20", "MCB10", "VG531T", "E5CN", "CH702", "H7CC", "WCTRL", "RTD", "LOGO8", "LOGO24", "LOGO24T"}

# Conmutadores y selectores: por posición, qué terminales (índices) quedan unidos.
SELECTORS = {
    "SEL2": dict(links=[[(0, 1)], [(0, 2)]], default=0),
    "SEL3_I0II": dict(links=[[(0, 1)], [], [(0, 2)]], default=1),
    "SEL3_III": dict(links=[[(0, 1)], [(0, 2)], [(0, 3)]], default=0),
    "CROSS": dict(links=[[(0, 3), (1, 2)], [(0, 2), (1, 3)]], default=0),
}

# Agrupación de los símbolos en la paleta de componentes: (categoría, símbolo que la
# representa, componentes). Las alimentaciones tienen su propia página.
# Elementos de la hoja de diagrama de contactos (panel que abre su botón de la barra de herramientas). De momento solo la alimentación;
# los demás se irán añadiendo.
# Alimentación del diagrama de contactos: como la borna + del esquema, pero con la designación y la borna inicial en blanco
# (se escriben después: -X1:1).
TYPES["LD_P"] = dict(TYPES["X_P"], name="Alimentación", default_label="", borne_vacia=True)

# Siemens LOGO! 8 230RCE (6ED1052-1FB00-0BA8): 8 entradas y 4 salidas de relé. Origen en el centro del cuerpo. Entre terminales
# hay tres cuadrículas (60); arriba L1, N, I1..I4, un hueco y I5..I8; abajo, los dos contactos de cada Q (1 y 2) por parejas.
LOGO_X_ARRIBA = [-300 + 60 * k for k in (0, 1, 2, 3, 4, 5, 7, 8, 9, 10)]
LOGO_X_ABAJO = [-300 + 60 * k for k in (0, 1, 3, 4, 6, 7, 9, 10)]
LOGO_Y = 440                                           # los terminales están 60 por fuera del cuerpo (que mide ±380 de alto)
LOGO24_X_ARRIBA = [-300 + 60 * k for k in range(10)]          # LOGO! 24 RCE: L+, M, I1..I8 seguidos (la última borna queda vacía)
TYPES["LOGO24"] = _t("Siemens LOGO!8 12/24 RCE", [(x, -LOGO_Y) for x in LOGO24_X_ARRIBA] + [(x, LOGO_Y) for x in LOGO_X_ABAJO],
                     "load", "PLC1", "PLC", box=(340, 440), own_names=True)
TYPES["LOGO24T"] = _t("Siemens LOGO!8 24 CE", [(x, -LOGO_Y) for x in LOGO24_X_ARRIBA] + [(x, LOGO_Y) for x in LOGO_X_ABAJO],
                      "load", "PLC1", "PLC", box=(340, 440), own_names=True)       # como la de 24 V, pero con cuatro salidas a transistor (Q y M)
TYPES["LOGO8"] = _t("Siemens LOGO!8 230RCE", [(x, -LOGO_Y) for x in LOGO_X_ARRIBA] + [(x, LOGO_Y) for x in LOGO_X_ABAJO],
                      "load", "PLC1", "PLC", box=(340, 440), own_names=True)

# Elementos del programa (diagrama de contactos). Su etiqueta es la entrada o salida del LOGO! a la que se asignan (sin «-»):
# los contactos, a una entrada (I1..I8) o a una salida (Q1..Q4); la bobina, solo a una salida. Empiezan sin asignar.
LOGO_ENTRADAS = [f"I{n}" for n in range(1, 9)]
LOGO_SALIDAS = [f"Q{n}" for n in range(1, 5)]
LOGO_ENTRADAS_EXP = [f"I{n}" for n in range(9, 13)]       # las del módulo de ampliación (solo si está en el proyecto)
LOGO_SALIDAS_EXP = [f"Q{n}" for n in range(5, 9)]
# Módulo de ampliación LOGO! DM8 230R: L1, N, cuatro entradas (I9..I12) y cuatro salidas de relé (Q5..Q8, dos terminales cada una).
# Entre terminales hay tres cuadrículas (60).
LOGO_EXP_X_ARRIBA = [-160 + 60 * k for k in range(6)]
LOGO_EXP_X_ABAJO = [-220 + 60 * k for k in range(8)]
TYPES["LOGO_EXP"] = _t("Siemens LOGO!8 DM8 230R (ampliación)", [(x, -LOGO_Y) for x in LOGO_EXP_X_ARRIBA] + [(x, LOGO_Y) for x in LOGO_EXP_X_ABAJO],
                       "load", "PLC2", "PLC", box=(250, 440), box_off=(-10, 0), own_names=True)
TYPES["LOGO_EXP24"] = _t("Siemens LOGO!8 DM8 12/24R (ampliación)", [(x, -LOGO_Y) for x in LOGO_EXP_X_ARRIBA] + [(x, LOGO_Y) for x in LOGO_EXP_X_ABAJO],
                         "load", "PLC2", "PLC", box=(250, 440), box_off=(-10, 0), own_names=True)
# Módulo de ampliación LOGO! AM2 (2 salidas analógicas): arriba L+ y M dos veces (unidas por dentro), abajo U1+, M1, I1, U2+, M2 e I2 (I1 e I2,
# las entradas de corriente, no se usan: solo se simulan las salidas de tensión de 0 a 10 V). Mismo ancho que los demás módulos de ampliación.
LOGO_AM2_X_ARRIBA = [LOGO_EXP_X_ARRIBA[k] for k in (0, 1, 3, 4)]
LOGO_AM2_X_ABAJO = [-220 + 80 * k for k in range(6)]
TIPOS_EXP_AQ = ("LOGO_AM2",)                              # módulos con salidas analógicas: con uno, ya están disponibles AQ1 y AQ2
TYPES["LOGO_AM2"] = _t("Siemens LOGO!8 AM2 AQ (ampliación)", [(x, -LOGO_Y) for x in LOGO_AM2_X_ARRIBA] + [(x, LOGO_Y) for x in LOGO_AM2_X_ABAJO],
                       "load", "PLC2", "PLC", box=(250, 440), box_off=(-10, 0), own_names=True)
# Módulo de ampliación LOGO! AM2 (2 entradas analógicas): mismo cuerpo y regleta de arriba; abajo I1, M1, U1, I2, M2 y U2 (I1 e I2, las entradas de
# corriente, no se usan). Con uno en el proyecto ya existen AI5 y AI6 (U1 y U2, respecto a su M).
TIPOS_EXP_EA = ("LOGO_AM2_EA",)
TYPES["LOGO_AM2_EA"] = _t("Siemens LOGO!8 AM2 (ampliación)", [(x, -LOGO_Y) for x in LOGO_AM2_X_ARRIBA] + [(x, LOGO_Y) for x in LOGO_AM2_X_ABAJO],
                          "load", "PLC2", "PLC", box=(250, 440), box_off=(-10, 0), own_names=True)
LOGO_TECLAS = ["C1↑", "C2↓", "C3→", "C4←"]                # teclas de cursor de la CPU, que se pulsan en su ventana frontal
LOGO_ARRANQUE = "M8"                                     # marca de arranque: vale 1 solo en el primer ciclo de la simulación
LOGO_FONDO = {"M25": "blanco", "M28": "ámbar", "M29": "rojo"}      # bits que retroiluminan la pantalla de la CPU
LOGO_MEMORIAS = [f"M{n}" for n in range(1, 65)]          # bits de memoria M1..M64: una bobina los activa y los contactos los leen
TYPES["LD_NO"] = _t("Contacto normalmente abierto", [(-40, 0), (40, 0)], "passive", "", None, box=(40, 24),
                    ladder=LOGO_ENTRADAS + LOGO_TECLAS + LOGO_SALIDAS, ladder_temporizadores=True, own_names=True)
TYPES["LD_NC"] = _t("Contacto normalmente cerrado", [(-40, 0), (40, 0)], "passive", "", None, box=(40, 24),
                    ladder=LOGO_ENTRADAS + LOGO_TECLAS + LOGO_SALIDAS, ladder_temporizadores=True, own_names=True)
TYPES["LD_COIL"] = _t("Bobina", [(-40, 0)], "passive", "", None, box=(40, 24), ladder=LOGO_SALIDAS + LOGO_MEMORIAS,
                      ladder_unica=True, own_names=True)
# Salida invertida: su salida está activa cuando NO le llega corriente. Salida analógica (AQ1, AQ2...): recibe una señal analógica (cable grueso);
# de momento solo guarda su valor, hasta que haya un módulo con salidas analógicas
LOGO_AQ = ["AQ1", "AQ2"]
TYPES["LD_QINV"] = _t("Salida invertida", [(-40, 0)], "passive", "", None, box=(40, 24), ladder=LOGO_SALIDAS + LOGO_MEMORIAS,
                      ladder_unica=True, own_names=True)
TYPES["LD_AQ"] = _t("Salida analógica", [(-40, 0)], "passive", "", None, box=(40, 24), ladder=LOGO_AQ, ladder_unica=True, own_names=True)
TIPOS_BOBINA = ("LD_COIL", "LD_QINV", "LD_AQ")           # elementos que dan salida: cada salida o bit de memoria admite uno solo
# Temporizadores del programa (T001, T002...): un terminal de entrada; su salida se usa con un contacto asignado a su nombre.
for _k, _n in (("LD_TON", "Temporizador a la conexión"), ("LD_TOFF", "Temporizador a la desconexión"),
               ("LD_TONOFF", "Temporizador a la conexión-desconexión")):
    TYPES[_k] = _t(_n, [(-40, -20)], "passive", "T001", "T", box=(40, 40), ladder_timer=True, own_names=True)
# Relé de barrido: un flanco de subida en la entrada activa la salida mientras siga la entrada, como mucho el tiempo configurado
TYPES["LD_PULSO"] = _t("Relé de barrido", [(-40, -20)], "passive", "T001", "T", box=(40, 40), ladder_timer=True, own_names=True)
# Relé de barrido disparado por flancos: el flanco de subida inicia la pausa TL y, pasada, la salida se activa durante TH
TYPES["LD_FLANCO"] = _t("Relé de barrido disparado por flancos", [(-40, -20)], "passive", "T001", "T", box=(40, 40), ladder_timer=True,
                        own_names=True)
# Generador de impulsos asíncrono: con En alimentada, la salida alterna TH en alto y TL en bajo; Inv invierte la salida
TYPES["LD_GENERADOR"] = _t("Generador de impulsos asíncrono", [(-40, -20), (-40, 20)], "passive", "T001", "T", box=(40, 40),
                           ladder_timer=True, own_names=True)
# Interruptor para alumbrado de escalera: cada flanco de subida activa la salida y reinicia el tiempo T; poco antes de acabar
# (tiempo de preaviso) la salida se apaga un instante (impulso de aviso) y vuelve a activarse hasta T
TYPES["LD_ESCALERA"] = _t("Interruptor para alumbrado de escalera", [(-40, -20)], "passive", "T001", "T", box=(40, 40),
                          ladder_timer=True, own_names=True)
# Interruptor bifuncional: un flanco en Trg activa la salida con retardo a la desconexión T (con preaviso); si Trg se mantiene TL,
# la salida queda activada de forma permanente; otro flanco en Trg la apaga; R la anula y manda sobre todo
TYPES["LD_BIFUNCIONAL"] = _t("Interruptor bifuncional", [(-40, -20), (-40, 20)], "passive", "T001", "T", box=(40, 40),
                             ladder_timer=True, own_names=True)
# Contador adelante/atrás (C001, C002...): R pone el valor inicial, cada flanco de Cnt suma (Dir = 0) o resta (Dir = 1); la salida
# se activa según los umbrales ON y OFF y se usa con un contacto asignado a su nombre
TYPES["LD_CONTADOR"] = _t("Contador adelante/atrás", [(-40, -40), (-40, 0), (-40, 40)], "passive", "C001", "C", box=(40, 60),
                          ladder_timer=True, ladder_contador=True, own_names=True)
# Temporizador a la conexión con memoria: dos entradas, Trg (arriba: la que inicia la cuenta) y R (reset, que tiene prioridad)
TYPES["LD_TONR"] = _t("Temporizador a la conexión con memoria", [(-40, -20), (-40, 20)], "passive", "T001", "T", box=(40, 40),
                      ladder_timer=True, own_names=True)
# Terminales analógicos (cable grueso, morado) de los elementos del programa: el resto son normales. Una red no puede mezclar ambos
TERMINALES_ANALOGICOS = {"LD_AI": (1,), "LD_UMBRAL": (0,), "LD_DIFUM": (0,), "LD_AMP": (0,), "LD_COMP": (0, 1), "LD_VIGILA": (1,), "LD_PWM": (1,),
                         "LD_FILTRO": (0,), "LD_MAXMIN": (2,), "LD_MEDIO": (2,), "LD_AQ": (0,)}
# Funciones analógicas del programa (ciclo() las evalúa aparte de los temporizadores, contadores y puertas)
LD_FUNCIONES_ANALOGICAS = ("LD_UMBRAL", "LD_DIFUM", "LD_AMP", "LD_MATE", "LD_MUX", "LD_RAMPA", "LD_PWM", "LD_FILTRO", "LD_MAXMIN", "LD_MEDIO",
                           "LD_COMP", "LD_VIGILA", "LD_ERRMATE")
# Categorías del panel del diagrama de contactos: (nombre, símbolo de la categoría, elementos)
LADDER_CATEGORIES = [("Contactos y bobinas", "LD_NO", ["LD_P", "LD_NO", "LD_NC", "LD_COIL", "LD_QINV"]),
                     ("Temporizadores", "LD_TON", ["LD_TON", "LD_TOFF", "LD_TONOFF", "LD_TONR", "LD_PULSO", "LD_FLANCO", "LD_GENERADOR", "LD_ESCALERA", "LD_BIFUNCIONAL"])]
# Funciones lógicas con evaluación de flancos (SF001, SF002...): cuatro entradas; una sin conectar vale 1. La salida dura un ciclo
for _k, _n in (("LD_ANDF", "AND (flanco)"), ("LD_NANDF", "NAND (flanco)")):
    TYPES[_k] = _t(_n, [(-40, y) for y in (-60, -20, 20, 60)], "passive", "SF001", "SF", box=(40, 80),
                   ladder_timer=True, ladder_puerta=True, own_names=True)
# Relé autoenclavador (S, R) y relé de impulsos (Trg, S, R): como el biestable y el telerruptor; las entradas sin conectar valen 0
TYPES["LD_RS"] = _t("Relé autoenclavador", [(-40, -20), (-40, 20)], "passive", "SF001", "SF", box=(40, 40),
                    ladder_timer=True, own_names=True)
TYPES["LD_RELE_IMP"] = _t("Relé de impulsos", [(-40, -40), (-40, 0), (-40, 40)], "passive", "SF001", "SF", box=(40, 60),
                          ladder_timer=True, own_names=True)
# Entradas analógicas de la CPU (0 a 10 V = 0 a 1000 internos). El contacto analógico, habilitado por su entrada, da su señal en la salida
# (cable grueso) y el conmutador de valor umbral la lee en Ax; su salida se usa con un contacto asignado a su nombre
LOGO_AI = ["AI1", "AI2", "AI3", "AI4"]
LOGO_AI_EXP = ["AI5", "AI6"]                                # las del módulo AM2 (solo si está en el proyecto)
LOGO_AI_TODAS = LOGO_AI + LOGO_AI_EXP


def n_ai_cpu(cpu):
    """Entradas analógicas que habilita la CPU (0, 2 o 4). Las del módulo AM2 de entradas analógicas se numeran a continuación: sin AI en la CPU
    son AI1 y AI2; con dos, AI3 y AI4; con cuatro, AI5 y AI6."""
    n = int(cpu.get("ai", 0)) if cpu else 0
    return n if n in (2, 4) else 0
TYPES["LD_AI"] = _t("Contacto analógico", [(-40, 0), (40, 0)], "passive", "", None, box=(40, 24), ladder=LOGO_AI, own_names=True)
TYPES["LD_UMBRAL"] = _t("Conmutador analógico de valor umbral", [(-40, 0)], "passive", "SF001", "SF", box=(40, 40),
                        ladder_timer=True, own_names=True)
# Multiplexor analógico (manual 4.4.28): con En = 1 da en AQ el valor V1..V4 que eligen S1 y S2; con En = 0, 0. AQ es analógica (solo contactos
# analógicos, otros bloques o referencias)
TYPES["LD_MUX"] = _t("Multiplexor analógico", [(-40, -20), (-40, 0), (-40, 20)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True,
                     ladder_analogico=True, own_names=True)
# Rampa analógica (manual 4.4.29): lleva su salida AQ, a la velocidad indicada, al nivel 1 o 2 (según Sel); St la baja hasta el nivel de parada
TYPES["LD_RAMPA"] = _t("Rampa analógica", [(-40, -20), (-40, 0), (-40, 20)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True,
                       ladder_analogico=True, own_names=True)
# Modulador de ancho de pulso, PWM (manual 4.4.31): Q a 1 durante la parte de cada periodo T que marca (Ax - Min) / (Max - Min)
TYPES["LD_PWM"] = _t("Modulador de ancho de pulso (PWM)", [(-40, -20), (-40, 20)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True,
                     own_names=True)
# Filtro analógico (4.4.34), Máx./Mín. (4.4.35) y Valor medio (4.4.36): su salida AQ es analógica; su salida AQ es analógica
TYPES["LD_FILTRO"] = _t("Filtro analógico", [(-40, -20)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True, ladder_analogico=True,
                        own_names=True)
TYPES["LD_MAXMIN"] = _t("Máx./Mín.", [(-40, -20), (-40, 0), (-40, 20)], "passive", "SF001", "SF", box=(40, 40),
                        ladder_timer=True, ladder_analogico=True, own_names=True)
TYPES["LD_MEDIO"] = _t("Valor medio", [(-40, -20), (-40, 0), (-40, 20)], "passive", "SF001", "SF", box=(40, 40),
                       ladder_timer=True, ladder_analogico=True, own_names=True)
# Conmutador analógico de valor umbral diferencial (manual 4.4.19): como el de umbral, pero con Off = On + Δ (sin referencias)
TYPES["LD_DIFUM"] = _t("Conmutador analógico de valor umbral diferencial", [(-40, 0)], "passive", "SF001", "SF", box=(40, 40),
                       ladder_timer=True, own_names=True)
# Amplificador analógico (manual 4.4.22): Ax·A + B en su salida AQ, que no es una señal normal: solo se asigna a contactos analógicos
TYPES["LD_AMP"] = _t("Amplificador analógico", [(-40, 0)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True,
                     ladder_analogico=True, own_names=True)
# Instrucción aritmética (manual 4.4.32): cuatro operandos (un número o la salida de otro bloque analógico), tres operadores y su prioridad
TYPES["LD_MATE"] = _t("Instrucción aritmética", [(-40, -20)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True,
                      ladder_analogico=True, own_names=True)
# Comparador analógico (manual 4.4.20): Ax y Ay analógicas, Q según la diferencia Ax - Ay y los umbrales On y Off
TYPES["LD_COMP"] = _t("Comparador analógico", [(-40, -20), (-40, 20)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True, own_names=True)
# Vigilancia de valor analógico (manual 4.4.21): un flanco de subida de En guarda Ax (Aen); Q = 1 si Ax sale de Aen - Δ2 .. Aen + Δ1
TYPES["LD_VIGILA"] = _t("Vigilancia de valor analógico", [(-40, -20), (-40, 20)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True,
                        own_names=True)
# Detección de errores de la instrucción aritmética (manual 4.4.33): En y R normales, Q normal; se refiere a una instrucción aritmética
TYPES["LD_ERRMATE"] = _t("Detección de errores de la instrucción aritmética", [(-40, -20), (-40, 20)], "passive", "SF001", "SF", box=(40, 40),
                         ladder_timer=True, own_names=True)
# Texto de aviso (manual 4.4.25): con En a 1 muestra en la pantalla de la CPU sus 6 líneas de 16 caracteres; si hay varios activos se ve el de
# mayor prioridad (0 a 127). Q vale lo mismo que En
TYPES["LD_TEXTO"] = _t("Texto de aviso", [(-40, 0)], "passive", "SF001", "SF", box=(40, 40), ladder_timer=True, own_names=True)
MATE_ERRORES = ["ZD", "OF", "ZD/OF"]                      # división por cero, desbordamiento o cualquiera de los dos
MATE_OPERADORES = ["+", "-", "*", "/"]
MATE_PRIORIDADES = ["H", "M", "L"]                       # alta (la primera en resolverse), media y baja
LADDER_CATEGORIES.append(("Contadores", "LD_CONTADOR", ["LD_CONTADOR"]))
LADDER_CATEGORIES.append(("Otros", "LD_ANDF", ["LD_ANDF", "LD_NANDF", "LD_RS", "LD_RELE_IMP", "LD_ERRMATE", "LD_TEXTO"]))
LADDER_CATEGORIES.append(("Analógicos", "LD_UMBRAL", ["LD_AI", "LD_UMBRAL", "LD_DIFUM", "LD_AMP", "LD_MATE", "LD_MUX", "LD_RAMPA", "LD_PWM", "LD_FILTRO", "LD_MAXMIN", "LD_MEDIO", "LD_COMP", "LD_VIGILA", "LD_AQ"]))
LADDER_ELEMENTS = [k for _, _, ks in LADDER_CATEGORIES for k in ks]

# ---------------------------------------------------------------------------------------------------------------------------------------
# Diagrama de funciones (FBD): los elementos se unen con cables que llevan la señal de la salida de un elemento a las entradas de otros.
# Entradas (a la derecha de su caja: el terminal es la salida de la señal) y salidas (a la izquierda: el terminal es la entrada)
_ENT = dict(box=(40, 40), fd=True, own_names=True)                              # entradas: caja blanca de 4 cuadrículas de alto, patilla a la derecha
_SAL = dict(box=(50, 40), box_off=(10, 0), fd=True, own_names=True, ladder_unica=True)   # salidas: entrada a la izquierda y la señal sigue por la derecha
TYPES["FD_IN"] = _t("Entrada", [(40, 0)], "passive", "", None, ladder=LOGO_ENTRADAS, **_ENT)
TYPES["FD_OUT"] = _t("Salida", [(-40, 0), (60, 0)], "passive", "", None, ladder=LOGO_SALIDAS, **_SAL)
TYPES["FD_AIN"] = _t("Entrada analógica", [(40, 0)], "passive", "", None, ladder=LOGO_AI, **_ENT)
TYPES["FD_AOUT"] = _t("Salida analógica", [(-40, 0), (60, 0)], "passive", "", None, ladder=LOGO_AQ, **_SAL)
# Variantes de la entrada y de la salida con su propia ficha: tecla de cursor, estado 0, estado 1 y bit de memoria. Comparten su lógica con FD_IN / FD_OUT
TYPES["FD_TECLA"] = _t("Tecla", [(40, 0)], "passive", "", None, ladder=LOGO_TECLAS, **_ENT)
TYPES["FD_LO"] = _t("Estado 0", [(40, 0)], "passive", "", None, ladder=["Lo"], **_ENT)
TYPES["FD_HI"] = _t("Estado 1", [(40, 0)], "passive", "", None, ladder=["Hi"], **_ENT)
TYPES["FD_MEM"] = _t("Memoria", [(-40, 0), (60, 0)], "passive", "", None, ladder=LOGO_MEMORIAS, **_SAL)
FD_ALIAS = {"FD_TECLA": "FD_IN", "FD_LO": "FD_IN", "FD_HI": "FD_IN", "FD_MEM": "FD_OUT"}   # tipo -> el que da su lógica
FD_FIJAS = {"FD_LO": "Lo", "FD_HI": "Hi"}                                                   # las constantes no se asignan: su etiqueta es fija
TIPOS_BOBINA = TIPOS_BOBINA + ("FD_OUT", "FD_AOUT", "FD_MEM")       # también dan salida: cada salida o bit de memoria admite uno solo
# Funciones lógicas básicas: AND, NAND, OR y NOR con cuatro entradas (una sin conectar vale 1 en AND y NAND y 0 en OR y NOR), XOR con dos y NOT con una
FD_PUERTAS = {"FD_AND": "AND", "FD_NAND": "NAND", "FD_OR": "OR", "FD_NOR": "NOR", "FD_XOR": "XOR", "FD_NOT": "NOT"}
for _k, _n in FD_PUERTAS.items():
    _ent = {"FD_XOR": [-20, 20], "FD_NOT": [0]}.get(_k, [-60, -20, 20, 60])
    TYPES[_k] = _t(_n, [(-40, y) for y in _ent] + [(60, 0)], "passive", "", None, box=(40, 80 if len(_ent) == 4 else 40), fd=True, own_names=True,
                   fd_puerta=_n)
# Los bloques del diagrama de contactos con un terminal más: la salida, a la derecha. Comparten con ellos su lógica (`fd_base`)
FD_BLOQUES = ("LD_TON", "LD_TOFF", "LD_TONOFF", "LD_TONR", "LD_PULSO", "LD_FLANCO", "LD_GENERADOR", "LD_ESCALERA", "LD_BIFUNCIONAL", "LD_CONTADOR",
              "LD_ANDF", "LD_NANDF", "LD_RS", "LD_RELE_IMP", "LD_ERRMATE", "LD_TEXTO", "LD_UMBRAL", "LD_DIFUM", "LD_AMP", "LD_MATE", "LD_MUX", "LD_RAMPA",
              "LD_PWM", "LD_FILTRO", "LD_MAXMIN", "LD_MEDIO", "LD_COMP", "LD_VIGILA")
for _k in FD_BLOQUES:
    _d = dict(TYPES[_k])
    _d["terms"] = list(_d["terms"]) + [(60, 0)]
    _d.update(fd=True, fd_base=_k)
    TYPES["FD_" + _k[3:]] = _d
FD_BASE = {"FD_" + k[3:]: k for k in FD_BLOQUES}           # tipo del diagrama de funciones -> tipo del diagrama de contactos que comparte su lógica
FD_BASE.update({"FD_IN": "LD_NO", "FD_OUT": "LD_COIL", "FD_AIN": "LD_AI", "FD_AOUT": "LD_AQ",
                "FD_TECLA": "LD_NO", "FD_LO": "LD_NO", "FD_HI": "LD_NO", "FD_MEM": "LD_COIL"})
FD_CATEGORIES = [("Entradas y salidas", "FD_IN", ["FD_IN", "FD_TECLA", "FD_LO", "FD_HI", "FD_MEM", "FD_OUT", "FD_AIN", "FD_AOUT"]),
                 ("Funciones básicas", "FD_AND", ["FD_AND", "FD_NAND", "FD_OR", "FD_NOR", "FD_XOR", "FD_NOT", "FD_ANDF", "FD_NANDF"]),
                 ("Temporizadores", "FD_TON", ["FD_" + k[3:] for k in FD_BLOQUES[:9]]),
                 ("Contadores", "FD_CONTADOR", ["FD_CONTADOR"]),
                 ("Otros", "FD_RS", ["FD_RS", "FD_RELE_IMP", "FD_ERRMATE", "FD_TEXTO"]),
                 ("Analógicos", "FD_UMBRAL", ["FD_" + k[3:] for k in FD_BLOQUES[FD_BLOQUES.index("LD_UMBRAL"):]])]
FD_ELEMENTS = [k for _, _, ks in FD_CATEGORIES for k in ks]
ELEMENTOS_PROGRAMA = tuple(LADDER_ELEMENTS) + tuple(FD_ELEMENTS)      # todos los elementos de los diagramas de contactos y de funciones
# Terminales analógicos de los elementos del diagrama de funciones: los de su equivalente de contactos y, si su salida es analógica, el último
for _k in FD_BLOQUES:
    TERMINALES_ANALOGICOS["FD_" + _k[3:]] = tuple(TERMINALES_ANALOGICOS.get(_k, ())) + (
        (len(TYPES[_k]["terms"]),) if TYPES[_k].get("ladder_analogico") else ())
TERMINALES_ANALOGICOS.update({"FD_AIN": (0,), "FD_AOUT": (0, 1)})
for _k in FD_BLOQUES:                                       # y los mismos ajustes que su equivalente de contactos
    for _tabla in (TIMER_PARAMS, COUNTER_PARAMS):
        if _k in _tabla:
            _tabla["FD_" + _k[3:]] = _tabla[_k]


def tipo_base(tipo):
    """Tipo del diagrama de contactos que comparte la lógica de un tipo del diagrama de funciones (el mismo si no es de este)."""
    return FD_BASE.get(tipo, tipo)
SUPPLIES = ["GND", "X_L", "X_N", "X_PE", "X_LN", "X_LNPE", "X_L123", "X_L123PE",
            "X_L123N", "X_L123NPE", "X_P", "X_M", "X_PM", "BP1", "BP2", "BP3", "BP4"]
CATEGORIES = [
    ("Bornas y conexiones", "X_L", SUPPLIES),
    ("Dispositivos de protección", "FUSE1P", ["FUSE1P", "FUSE1N", "FUSE3P", "FUSE3N", "FSW1", "FSW1N",
                                          "FSW3", "FSW3N", "DISC2", "DISC3", "DISC4", "MT1P", "MT1N", "MT2P", "MT3P", "MT3N", "MT4P", "RCD2", "RCD4", "SPD1", "SPD3", "OVP1", "OVP3", "SPDC1", "SPDC3", "RT3", "GM3", "DMAG3"]),
    ("Elementos de mando", "PB_NO", ["PB_NO", "PB_NC", "ESTOP_NO", "ESTOP_NC", "SW_NO", "SEL2", "SEL3_I0II",
                                  "SEL3_III", "CROSS", "PEDAL_NO", "PEDAL_NC", "KEY_NO", "KEY_NC"]),
    ("Sensores y detectores", "LS_NO", ["LS_NO", "LS_NC", "LS_CO"] + list(DETECTORS) + ["BARR_REFLEX", "EMISOR_FOTO", "THERMO", "PRESS", "PT100", "TERMOPAR", "LOADCELL"]),
    ("Contactos", "CONT_NO", ["CONT_NO", "CONT_NC", "CONT_CO", "CONT_P2", "CONT_P3", "CONT_P4"] + list(TIMED) + [
                              "TRIP_OL_NC", "TRIP_OL_NO", "TRIP_SC_NC", "TRIP_SC_NO",
                              "TRIP_OLSC_NC", "TRIP_OLSC_NO", "TRIP_OL_CO"]),
    ("Bobinas y elementos de señalización", "COIL", ["COIL", "COIL_UV", "COIL_SHUNT", "LAMP", "TELERR", "BIESTABLE", "VALVE", "BUZZER"]),
    ("Temporizadores y contadores", "TON", ["TON", "TOFF", "TONOFF", "FLASH", "CT_MFS21S", "RE7ML11BU", "GRT8M1", "GRT8X1", "GRT8K1", "ERX20", "MCB10", "VG531T", "CTUD", "CTDIR"]),
    ("Motores eléctricos", "MOT_JA", ["MOT_JA", "MOT_JT", "MOT_YD", "MOT_RB", "MOT_DAH", "MOT_DI", "MOT_SRB", "MOT_SPM",
                                  "MOT_M1", "MOT_AM1", "MOT_DCPM", "MOT_DCEX", "BRAKE", "STEP_U", "STEP_B"]),
    ("Transformadores", "TR3", ["TR1", "TR3", "AT1", "AT3"]),
    ("Componentes pasivos", "R3", ["R1", "R3", "POT", "CAP"]),
    ("Electrónica de potencia", "BR1", ["DIODE", "BR1", "BR3", "PSU1", "PSU3"]),
    ("PLCs y controladores", "LOGO8", ["LOGO8", "LOGO24", "LOGO24T", "LOGO_EXP", "LOGO_EXP24", "LOGO_AM2", "LOGO_AM2_EA", "E5CN", "CH702", "H7CC", "WCTRL", "RTD", "VOLT"]),
    ("Elementos neumáticos", "CYL_DE", ["CYL_SE", "CYL_DE", "ACT_GIR", "VENTOSA"]),
]
# Subcategorías dentro de una categoría: {índice de categoría: [(nombre, icono, [tipos])]}.
# Los tipos siguen estando también en la lista plana de la categoría.
SUBCATEGORIES = {
    3: [("Finales de carrera", "LS_NO", ["LS_NO", "LS_NC", "LS_CO"]),
        ("Detectores inductivos", "DET2_NO", list(INDUCTIVE)),
        ("Detectores capacitivos", "DETC2_NO", list(CAPACITIVE)),
        ("Detectores magnéticos", "DETM2_NO", list(MAGNETIC)),
        ("Fotocélulas", "FOTO3_NO", list(PHOTOCELLS) + ["BARR_REFLEX", "EMISOR_FOTO"])],
    1: [("Fusibles y seccionadores", "FSW3",
         ["FUSE1P", "FUSE1N", "FUSE3P", "FUSE3N", "FSW1", "FSW1N", "FSW3", "FSW3N",
          "DISC2", "DISC3", "DISC4"]),
        ("Interruptores automáticos magnetotérmicos", "MT2P", ["MT1P", "MT1N", "MT2P", "MT3P", "MT3N", "MT4P"]),
        ("Interruptores automáticos diferenciales", "RCD2", ["RCD2", "RCD4"]),
        ("Protección de motores", "RT3", ["RT3", "GM3", "DMAG3"]),
        ("Protección sobretensiones", "SPD3", ["SPD1", "SPD3", "OVP1", "OVP3", "SPDC1", "SPDC3"])],
    4: [("Contactos de potencia", "CONT_P3", ["CONT_P2", "CONT_P3", "CONT_P4"]),
        ("Contactos temporizados", "TC_ON_NO",
         ["TC_ON_NO", "TC_ON_NC", "TC_ON_CO", "TC_OFF_NO", "TC_OFF_NC", "TC_OFF_CO",
          "TC_ONOFF_NO", "TC_ONOFF_NC", "TC_ONOFF_CO"]),
        ("Señalización de disparo de protección", "TRIP_OL_NC",
         ["TRIP_OL_NC", "TRIP_OL_NO", "TRIP_SC_NC", "TRIP_SC_NO", "TRIP_OLSC_NC",
          "TRIP_OLSC_NO", "TRIP_OL_CO"])],
    6: [("Temporizadores multifunción", "CT_MFS21S",
         ["CT_MFS21S", "RE7ML11BU", "GRT8M1", "GRT8X1", "GRT8K1", "ERX20", "MCB10", "VG531T"])],
    10: [("Variadores de frecuencia", "PROXIMAMENTE", []),          # de momento vacías: los elementos se añadirán más adelante
         ("Arrancadores progresivos", "PROXIMAMENTE", []),
         ("Controladores motores paso-paso", "PROXIMAMENTE", [])],
    11: [("PLC", "LOGO8", ["LOGO8", "LOGO24", "LOGO24T", "LOGO_EXP", "LOGO_EXP24", "LOGO_AM2", "LOGO_AM2_EA"]),
         ("Controladores", "E5CN", ["E5CN", "CH702", "H7CC", "WCTRL", "RTD", "VOLT"])],
    7: [("Motores asíncronos trifásicos", "MOT_JA",
         ["MOT_JA", "MOT_JT", "MOT_YD", "MOT_RB", "MOT_DAH", "MOT_DI"]),
        ("Motores asíncronos monofásicos", "MOT_AM1", ["MOT_M1", "MOT_AM1"]),
        ("Motores síncronos", "MOT_SPM", ["MOT_SRB", "MOT_SPM"]),
        ("Motores corriente continua", "MOT_DCPM", ["MOT_DCPM", "MOT_DCEX"]),
        ("Motores paso a paso", "STEP_U", ["STEP_U", "STEP_B"])],
}
GROUPS = [(n, keys) for n, _, keys in CATEGORIES]


def subcategory_of(ctype):
    """Índice de la subcategoría (dentro de su categoría) a la que pertenece un tipo, o None."""
    cat = category_of(ctype)
    for j, (_, _, keys) in enumerate(SUBCATEGORIES.get(cat, ())):
        if ctype in keys:
            return j
    return None


def category_of(ctype):
    """Índice de la categoría de la paleta a la que pertenece un tipo (None si no tiene)."""
    for i, (_, _, keys) in enumerate(CATEGORIES):
        if ctype in keys:
            return i
    return None


CONTACT_TYPES = frozenset(next(keys for name, _, keys in CATEGORIES if name == "Contactos"))
BOM_TYPES = frozenset(k for _, _, keys in CATEGORIES for k in keys
                      if (TYPES[k]["kind"] not in ("source", "conn") or TYPES[k].get("borne_n"))
                      and k not in ("GND", "CROSS"))
# «Incluir en la lista de elementos» (campo "bom" del componente) lo tienen todos los tipos.
# Sin valor propio, entran los de BOM_DEFAULT (casi todos) y no entran los contactos, las
# fuentes, conexiones y cruces; el campo solo se guarda cuando difiere de ese valor.
BOM_DEFAULT = BOM_TYPES - CONTACT_TYPES


def in_bom(c):
    """¿Entra el componente `c` en la lista de elementos?"""
    return bool(c.get("bom", c["type"] in BOM_DEFAULT))


BORNE_TYPES = frozenset(k for name, _, keys in CATEGORIES if name == "Bornas y conexiones"
                        for k in keys if k != "GND")     # borneros: en la lista solo cuenta el primero


# --- GRAFCET: hoja de tipo «grafcet» ----------------------------------------------------------------------------------------------
# Etapas (número en `label`: es la variable interna X<n>), transiciones (condición en `cond`) y acciones (se asignan a una salida Q o a un bit de
# memoria M; las temporizadas son un temporizador T<n> con su tiempo en `delay`, cuya salida se usa en las condiciones). Se unen con cables.
TYPES["GR_INIT"] = _t("Etapa inicial", [(0, -20), (0, 20), (20, 0)], "passive", "1", None, box=(20, 20), grafcet=True, own_names=True)
TYPES["GR_STEP"] = _t("Etapa", [(0, -20), (0, 20), (20, 0)], "passive", "1", None, box=(20, 20), grafcet=True, own_names=True)
TYPES["GR_TRANS"] = _t("Transición", [(0, -20), (0, 20)], "passive", "", None, box=(14, 20), grafcet=True, own_names=True)
TYPES["GR_ACTION"] = _t("Acción", [(-60, 0), (60, 0)], "passive", "Q1", None, box=(60, 20), grafcet=True, own_names=True,
                        grafcet_destinos=LOGO_SALIDAS + LOGO_MEMORIAS)
TYPES["GR_TIMER"] = _t("Acción temporizada", [(-60, 0), (60, 0)], "passive", "T1", None, box=(60, 20), grafcet=True, own_names=True,
                       grafcet_destinos=LOGO_SALIDAS + LOGO_MEMORIAS)
TYPES["GR_SET"] = _t("Acción de activación", [(-60, 0), (60, 0)], "passive", "Q1", None, box=(60, 20), grafcet=True, own_names=True,
                     grafcet_destinos=LOGO_SALIDAS + LOGO_MEMORIAS)
TYPES["GR_RESET"] = _t("Acción de desactivación", [(-60, 0), (60, 0)], "passive", "Q1", None, box=(60, 20), grafcet=True, own_names=True,
                       grafcet_destinos=LOGO_SALIDAS + LOGO_MEMORIAS)
TYPES["GR_COND"] = _t("Acción condicionada", [(-60, 0), (60, 0)], "passive", "Q1", None, box=(60, 20), grafcet=True, own_names=True,
                      grafcet_destinos=LOGO_SALIDAS + LOGO_MEMORIAS)
TYPES["GR_PULSE"] = _t("Acción de pulso", [(-60, 0), (60, 0)], "passive", "Q1", None, box=(60, 20), grafcet=True, own_names=True,
                       grafcet_destinos=LOGO_SALIDAS + LOGO_MEMORIAS)
TYPES["GR_COUNT"] = _t("Acción de conteo", [(-100, 0), (100, 0)], "passive", "C1", None, box=(100, 20), grafcet=True, own_names=True)
TYPES["GR_PAR_START"] = _t("Comienzo de etapas en paralelo", [(0, -20)], "passive", "", None, box=(100, 20), grafcet=True, own_names=True, paralelo=True, box_off=(0, -4))
TYPES["GR_PAR_END"] = _t("Fin de etapas en paralelo", [(0, 20)], "passive", "", None, box=(100, 20), grafcet=True, own_names=True, paralelo=True, box_off=(0, 4))
GRAFCET_RAIZ = ["GR_INIT", "GR_STEP", "GR_TRANS"]                  # etapas y transiciones: directamente en la raíz del panel
GRAFCET_CATEGORIES = [("Etapas en paralelo", "GR_PAR_START", ["GR_PAR_START", "GR_PAR_END"]),
                      ("Acciones", "GR_ACTION", ["GR_ACTION", "GR_TIMER", "GR_SET", "GR_RESET", "GR_PULSE", "GR_COND", "GR_COUNT"])]
GRAFCET_ELEMENTS = GRAFCET_RAIZ + [k for _, _, ks in GRAFCET_CATEGORIES for k in ks]
GRAFCET_ETAPAS = ("GR_INIT", "GR_STEP")
ELEMENTOS_PROGRAMA = tuple(ELEMENTOS_PROGRAMA) + tuple(GRAFCET_ELEMENTS)      # los elementos GRAFCET también son del programa del PLC
