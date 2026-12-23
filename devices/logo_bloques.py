"""LOGO! 8: funciones de cada bloque del programa (temporizadores, contadores, relés, puertas y bloques analógicos) y los textos que se ven bajo ellos al simular."""
from catalogo import LD_FUNCIONES_ANALOGICAS, FILTRO_MUESTRAS


def _puerta(c, st, entradas):
    """AND / NAND con evaluación de flancos. `entradas`: valor de cada entrada (una sin conectar vale 1). AND: la salida es 1 un
    solo ciclo cuando todas las entradas pasan a 1 (alguna valía 0 en el ciclo anterior); NAND: un solo ciclo cuando, habiendo
    estado todas a 1, alguna pasa a 0."""
    todas = all(entradas)
    antes = st.get("prev", False)
    st["out"] = (todas and not antes) if c["type"] == "LD_ANDF" else (not todas and antes)
    st["prev"] = todas
    st["cuenta"] = False


def _rele(c, st, entradas):
    """Relé autoenclavador (S, R) y relé de impulsos (Trg, S, R). Autoenclavador: S activa la salida y R la desactiva (R manda).
    De impulsos: R la desactiva y manda sobre todo, S la activa y cada flanco de subida de Trg la cambia de estado."""
    st.setdefault("out", False)
    if c["type"] == "LD_RS":
        s, r = entradas
        st["out"] = (bool(st.get("out")) or s) and not r
    else:
        trg, s, r = entradas
        if r:
            st["out"] = False
        elif s:
            st["out"] = True
        elif trg and not st.get("ant"):
            st["out"] = not st.get("out", False)
        st["ant"] = bool(trg)
    st["cuenta"] = False


def _contador(c, st, r, cnt, dir_):
    """Contador adelante/atrás del programa. `st`: {"v": valor, "out": salida, "ant": Cnt anterior}. R lo pone al valor inicial; cada
    flanco de subida de Cnt suma (Dir = 0) o resta (Dir = 1). Umbrales: con ON >= OFF la salida se activa con v >= ON y se
    desactiva con v < OFF; con ON < OFF está activa con ON <= v < OFF."""
    ini, on, off = (int(float(c.get(k, d))) for k, d in (("cnt_ini", 0), ("cnt_on", 5), ("cnt_off", 0)))
    if "v" not in st:
        st["v"] = ini
    if r:
        st["v"] = ini
    elif cnt and not st.get("ant"):
        st["v"] = max(-999999, min(999999, st["v"] + (-1 if dir_ else 1)))
    st["ant"] = bool(cnt)
    v = st["v"]
    if on >= off:
        if v >= on:
            st["out"] = True
        elif v < off:
            st["out"] = False
    else:
        st["out"] = on <= v < off
    st["cuenta"] = False


def _aviso(c, st, d):
    """¿Está en el impulso de aviso (la salida se apaga un momento antes de acabar el tiempo)?"""
    pre, aviso = min(float(c.get("delay_pre", 2.0)), d), float(c.get("delay_aviso", 1.0))
    return pre > 0 and d - pre <= st["t"] < d - pre + aviso


def _t_bifuncional(c, st, entra, dt, reset, d, off):
    """Bifuncional: impulso con retardo a la desconexión o luz permanente."""
    if reset:                                      # R anula el tiempo y la salida, y manda sobre Trg
        st["arr"], st["perm"], st["t"], st["pul"], st["held"] = False, False, 0.0, False, 0.0
    else:
        if entra and not st.get("ant"):            # flanco de subida de Trg
            if st.get("arr") or st.get("perm"):    # con la salida activada, otro flanco la apaga
                st["arr"], st["perm"], st["t"], st["pul"] = False, False, 0.0, False
            else:                                  # y apagada, la activa y empieza a contar T (y la pulsación)
                st["arr"], st["t"], st["pul"], st["held"] = True, 0.0, True, 0.0
        if st.get("pul") and entra:                # pulsación larga (>= TL): luz permanente
            st["held"] = st.get("held", 0.0) + dt
            if st["held"] >= float(c.get("delay_tl", 2.0)) and st.get("arr"):
                st["arr"], st["perm"] = False, True
        elif not entra:
            st["pul"] = False
        if st.get("arr"):
            st["t"] += dt
            if st["t"] >= d:
                st["arr"] = False
    en_aviso = bool(st.get("arr")) and _aviso(c, st, d)
    st["out"] = bool(st.get("perm")) or (bool(st.get("arr")) and not en_aviso)
    st["ant"] = bool(entra)
    st["cuenta"] = bool(st.get("arr"))


def _t_escalera(c, st, entra, dt, reset, d, off):
    """Alumbrado de escalera: salida durante T desde el último flanco."""
    if entra and not st.get("ant"):                # cada flanco de subida la activa y reinicia el tiempo
        st["arr"], st["t"] = True, 0.0
    elif st.get("arr"):
        st["t"] += dt
        if st["t"] >= d:
            st["arr"] = False
    st["out"] = bool(st.get("arr")) and not _aviso(c, st, d)
    st["ant"] = bool(entra)
    st["cuenta"] = bool(st.get("arr"))


def _t_generador(c, st, entra, dt, reset, d, off):
    """Generador asíncrono: alterna TH en alto y TL en bajo mientras esté En."""
    if not entra:
        st["raw"], st["t"], st["out"], st["act"] = False, 0.0, False, False
        st["cuenta"] = False
        return
    if not st.get("act"):                          # al activarse En empieza por el tiempo en alto
        st["act"], st["raw"], st["t"] = True, True, 0.0
    else:
        st["t"] += dt
        if st["raw"] and st["t"] >= off:
            st["raw"], st["t"] = False, 0.0
        elif not st["raw"] and st["t"] >= d:
            st["raw"], st["t"] = True, 0.0
    st["out"] = bool(st["raw"]) != bool(reset)     # Inv invierte la salida (solo con En)
    st["cuenta"] = True


def _t_flanco(c, st, entra, dt, reset, d, off):
    """Disparado por flancos: pausa TL y luego impulso TH."""
    if entra and not st.get("ant"):                # cada flanco de subida reinicia el período
        st["arr"], st["t"], st["out"] = True, 0.0, False
    elif st.get("arr"):
        st["t"] += dt
        if not st["out"] and st["t"] >= d:         # acabó la pausa: empieza el impulso
            st["out"], st["t"] = True, 0.0
        elif st["out"] and st["t"] >= off:         # acabó el impulso
            st["arr"], st["out"], st["t"] = False, False, 0.0
    st["ant"] = bool(entra)
    st["cuenta"] = bool(st.get("arr"))


def _t_pulso(c, st, entra, dt, reset, d, off):
    """Relé de barrido: sale con la entrada, como mucho `d` s."""
    if entra and not st.get("ant"):                # flanco de subida: empieza el impulso
        st["arr"], st["t"], st["out"] = True, 0.0, True
    elif st.get("arr"):
        st["t"] += dt
        if not entra or st["t"] >= d:              # termina al soltar la entrada o al cumplirse el tiempo
            st["arr"], st["out"], st["t"] = False, False, 0.0
    st["ant"] = bool(entra)
    st["cuenta"] = bool(st.get("arr"))


def _t_tonr(c, st, entra, dt, reset, d, off):
    """A la conexión con memoria: un flanco en Trg inicia la cuenta; R la anula."""
    if reset:                                      # el reset manda sobre todo y mientras esté activo no se arranca
        st["t"], st["out"], st["arr"] = 0.0, False, False
    else:
        if entra and not st.get("ant") and not st.get("arr") and not st["out"]:
            st["arr"], st["t"] = True, 0.0
        if st.get("arr") and not st["out"]:
            st["t"] += dt
            if st["t"] >= d:
                st["out"], st["arr"] = True, False
    st["ant"] = bool(entra)
    st["cuenta"] = bool(st.get("arr")) and not st["out"]


def _t_ton(c, st, entra, dt, reset, d, off):
    """A la conexión: sale tras `d` s con la entrada activa."""
    st["t"] = st["t"] + dt if entra else 0.0
    st["out"] = bool(entra) and st["t"] >= d
    st["cuenta"] = bool(entra) and not st["out"]


def _t_toff(c, st, entra, dt, reset, d, off):
    """A la desconexión: sale con la entrada y sigue `d` s tras perderla."""
    if entra:
        st["out"], st["t"] = True, 0.0
    elif st["out"]:
        st["t"] += dt
        if st["t"] >= d:
            st["out"], st["t"] = False, 0.0
    st["cuenta"] = st["out"] and not entra


def _t_tonoff(c, st, entra, dt, reset, d, off):
    """A la conexión-desconexión."""
    if entra != st["out"]:
        st["t"] += dt
        if st["t"] >= (d if entra else off):
            st["out"], st["t"] = bool(entra), 0.0
    else:
        st["t"] = 0.0
    st["cuenta"] = bool(entra) != st["out"]


FUNCIONES_TEMPORIZADOR = {"LD_BIFUNCIONAL": _t_bifuncional, "LD_ESCALERA": _t_escalera, "LD_GENERADOR": _t_generador, "LD_FLANCO": _t_flanco,
                          "LD_PULSO": _t_pulso, "LD_TONR": _t_tonr, "LD_TON": _t_ton, "LD_TOFF": _t_toff}


def _temporizador(c, st, entra, dt, reset=False):
    """Avanza un temporizador del programa (`st`: {"t": segundos contados, "out": salida, "cuenta": contando}) con su entrada
    `entra` (y, en el de memoria, su entrada de reset `reset`). Cada tipo tiene su función en `FUNCIONES_TEMPORIZADOR`; el que no
    aparece (a la conexión-desconexión) usa `_t_tonoff`."""
    d, off = float(c.get("delay", 5.0)), float(c.get("delay_off", 5.0))
    FUNCIONES_TEMPORIZADOR.get(c["type"], _t_tonoff)(c, st, entra, dt, reset, d, off)


TEMPORIZADORES = LD_FUNCIONES_ANALOGICAS + ("LD_TON", "LD_TOFF", "LD_TONOFF", "LD_TONR", "LD_PULSO", "LD_FLANCO", "LD_GENERADOR", "LD_ESCALERA", "LD_BIFUNCIONAL",
                                            "LD_CONTADOR", "LD_ANDF", "LD_NANDF", "LD_RS", "LD_RELE_IMP", "LD_TEXTO")


def estado_temporizador(live, c):
    """Estado del temporizador del programa `c` en la simulación: {"t": segundos contados, "out": salida activa}."""
    return next((v["tim"][c["id"]] for v in live.dev_state.values() if c["id"] in v.get("tim", {})), None) or dict(t=0.0, out=False, cuenta=False)


def texto_umbral(live, c):
    """Líneas bajo un conmutador analógico de valor umbral al simular: la señal que le llega (0 a 1000) y, si la ganancia o el offset la
    cambian, el valor con el que compara. Fuera de la simulación, nada."""
    if live is None or not live.dev_state:
        return "", ""
    st = estado_temporizador(live, c)
    ax = st.get("ax")
    if ax is None:
        return "Ax --", ""
    valor = st.get("valor")
    return f"Ax {ax}", ("" if valor is None or valor == ax else f"Valor {round(valor, 2):g}")


def texto_amplificador(live, c):
    """Líneas bajo un amplificador analógico al simular: la señal que le llega (Ax) y su salida AQ. Fuera de la simulación, nada."""
    if live is None or not live.dev_state:
        return "", ""
    st = estado_temporizador(live, c)
    if st.get("ax") is None:
        return "Ax --", ""
    return f"Ax {st['ax']}", f"AQ {round(st['valor'], 2):g}"


def texto_mate(live, c):
    """Línea bajo una instrucción aritmética al simular: su salida AQ. Fuera de la simulación, nada."""
    if live is None or not live.dev_state:
        return ""
    st = estado_temporizador(live, c)
    return f"AQ {st['aq']}" if "aq" in st else ""


def texto_pwm(live, c):
    """Líneas bajo un modulador de ancho de pulso al simular: Ax y el porcentaje del periodo con Q = 1. Fuera de la simulación, nada."""
    if live is None or not live.dev_state:
        return []
    st = estado_temporizador(live, c)
    ax, frac = st.get("ax"), st.get("frac")
    return ["Ax --" if ax is None else f"Ax {round(ax, 2):g}", "" if frac is None else f"{round(frac * 100)} %"]


def texto_salida_analogica(live, c):
    """Líneas bajo un filtro, un Máx./Mín. o un valor medio al simular: Ax y su salida AQ. Fuera de la simulación, nada."""
    if live is None or not live.dev_state:
        return []
    st = estado_temporizador(live, c)
    f = lambda v: "--" if v is None else f"{round(v, 2):g}"
    return [f"Ax {f(st.get('ax'))}", f"AQ {f(st.get('aq'))}"]


def texto_comparador(live, c):
    """Líneas bajo un comparador analógico al simular: Ax, Ay y su diferencia. Fuera de la simulación, nada."""
    if live is None or not live.dev_state:
        return []
    st = estado_temporizador(live, c)
    f = lambda v: "--" if v is None else f"{round(v, 2):g}"
    return [f"Ax {f(st.get('ax'))}", f"Ay {f(st.get('ay'))}", f"Δ {f(st.get('valor'))}"]


def texto_vigilancia(live, c):
    """Líneas bajo una vigilancia de valor analógico al simular: Ax y el valor guardado Aen. Fuera de la simulación, nada."""
    if live is None or not live.dev_state:
        return []
    st = estado_temporizador(live, c)
    f = lambda v: "--" if v is None else f"{round(v, 2):g}"
    return [f"Ax {f(st.get('ax'))}", f"Aen {f(st.get('aen'))}"]


def texto_error_mate(live, c):
    """Línea bajo la detección de errores al simular: la instrucción aritmética a la que se refiere. Fuera de la simulación, nada."""
    return f"→ {c['em_ref']}" if c.get("em_ref") else "sin referencia"


def texto_contador(live, c):
    """Dos líneas bajo un contador del programa: el valor (el inicial o, simulando, el actual) y sus umbrales ON / OFF."""
    ini, on, off = (int(float(c.get(k, d))) for k, d in (("cnt_ini", 0), ("cnt_on", 5), ("cnt_off", 0)))
    st = estado_temporizador(live, c) if live is not None else None
    valor = f"Valor {st['v']}" if st is not None and "v" in st else f"V. Inicial {ini}"
    return f"{valor}\nON {on} / OFF {off}"


def texto_temporizador(live, c):
    """Tiempo que se ve bajo un temporizador del programa: el programado («2 s», «1/2 s») o, simulando, «transcurrido/total s»."""
    d, off = float(c.get("delay", 5.0)), float(c.get("delay_off", 5.0))
    if live is None:
        return f"{d:g}/{off:g} s" if c["type"] in ("LD_TONOFF", "LD_FLANCO", "LD_GENERADOR") else f"{d:g} s"
    est_t = estado_temporizador(live, c)
    if c["type"] == "LD_GENERADOR":
        total = off if est_t.get("raw") else d         # la fase en curso: TH (alto) o TL (bajo)
    else:
        total = off if c["type"] in ("LD_TONOFF", "LD_FLANCO") and est_t["out"] else d
    return f"{min(est_t['t'], total):.1f}/{total:g} s"


def _amplificador(comp, st, ax):
    """Amplificador analógico (manual 4.4.22): AQ = Ax·A + B, de -32767 a 32767. Sin señal en Ax no da salida (None)."""
    st["ax"] = ax
    st["valor"] = None if ax is None else max(-32767.0, min(32767.0, ax * float(comp.get("um_a", 1.0)) + float(comp.get("um_b", 0))))
    return st["valor"]


def calcula_mate(valores, operadores, prioridades):
    """Instrucción aritmética (manual 4.4.32): resuelve primero el operador de mayor prioridad (H, luego M y L) y, a igual prioridad, el
    de más a la izquierda. Devuelve (AQ redondeado y saturado a -32768..32767, ¿división por cero?, ¿desbordamiento?): con una división por
    cero o un desbordamiento positivo AQ = 32767 y con uno negativo, -32768."""
    vals, ops, pri = [float(v) for v in valores], list(operadores), [MATE_RANGO[p] for p in prioridades]
    while ops:
        k = max(range(len(ops)), key=lambda i: (pri[i], -i))
        a, b, op = vals[k], vals[k + 1], ops[k]
        if op == "/" and b == 0:
            return 32767, True, False
        vals[k:k + 2] = [a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else a / b]
        del ops[k], pri[k]
    r = int(round(vals[0]))
    return (32767, False, True) if r > 32767 else (-32768, False, True) if r < -32768 else (r, False, False)


MATE_RANGO = {"H": 3, "M": 2, "L": 1}


def _mux(comp, st, en, s1, s2, referencias):
    """Multiplexor analógico (manual 4.4.28): con En = 1, AQ = V1..V4 según S1 y S2 (V1: 0 0, V2: 0 1, V3: 1 0, V4: 1 1); con En = 0, AQ = 0.
    Cada V es un número o la etiqueta de otro bloque con salida analógica (sin señal vale 0); se limita a -32768..32767."""
    v = (list(comp.get("ma_v") or []) + [0] * 4)[2 * bool(s1) + bool(s2)]
    if isinstance(v, str):
        r = referencias.get(v)
        v = 0 if r is None else r
    st["aq"] = int(round(max(-32768.0, min(32767.0, v)))) if en else 0
    st["sel"] = 1 + 2 * bool(s1) + bool(s2)
    return st["aq"]


def _filtro(comp, st, ax):
    """Filtro analógico (manual 4.4.34): AQ es la media de Ax en las últimas Sn muestras (una por ciclo; Sn = 8, 16, 32, 64, 128 o 256). Sin
    señal en Ax no hay salida (None) y se vacían las muestras."""
    st["ax"] = ax
    if ax is None:
        st.update(aq=None, muestras=[])
        return
    n = min(FILTRO_MUESTRAS, key=lambda k: abs(k - float(comp.get("fl_n", 8))))
    m = (st.get("muestras") or []) + [ax]
    st["muestras"] = m = m[-n:]
    st["aq"] = int(round(sum(m) / len(m)))


def _maxmin(comp, st, en, s1, ax, referencias=None):
    """Máx./Mín. (manual 4.4.35): con En = 1 se anotan el menor y el mayor valor de Ax y AQ da, según el modo, el mínimo (0), el máximo (1),
    el mínimo con S1 = 0 o el máximo con S1 = 1 (2) o el valor actual de Ax (3). Con En = 0, AQ = 0 si ERst = 1 (y se borran los valores
    anotados) y, si no, conserva su valor."""
    st["ax"] = ax
    if not en:
        if int(comp.get("mm_rst", 0)):
            st.update(aq=0, mn=None, mx=None)
        st.setdefault("aq", 0)
        return
    if ax is not None:
        st["mn"] = ax if st.get("mn") is None else min(st["mn"], ax)
        st["mx"] = ax if st.get("mx") is None else max(st["mx"], ax)
    modo = int(round(_umbral_de(comp, "mm_modo", referencias, 0.0, 3.0)))             # un número o la salida de otro bloque analógico
    if modo == 2:
        modo = 1 if s1 else 0
    v = ax if modo == 3 else st.get("mx") if modo == 1 else st.get("mn")
    st["aq"] = int(round(v)) if v is not None else st.get("aq", 0)


def _medio(comp, st, en, r, ax, dt):
    """Valor medio (manual 4.4.36): con En = 1 toma Sn muestras de Ax cada St segundos (una cada St / Sn) y AQ es la media de las últimas Sn;
    con En = 0 conserva AQ y con R = 1 lo pone a 0 y borra las muestras. Para St hasta 59 s, Sn va de 1 a St·100."""
    st["ax"] = ax
    if r:
        st.update(aq=0, muestras=[], acc=0.0)
        return
    st.setdefault("aq", 0)
    if not en or ax is None:
        return
    t = max(1.0, float(comp.get("av_t", 1)))
    n = max(1, int(comp.get("av_n", 10)))
    if t <= 59:
        n = min(n, int(t * 100))
    intervalo = t / n
    st["acc"] = st.get("acc", 0.0) + dt
    m = st.get("muestras") or []
    toma = min(n, int(st["acc"] / intervalo + 1e-9)) if dt > 0 else 0
    if toma:
        st["acc"] -= toma * intervalo
        m = (m + [ax] * toma)[-n:]
        st["aq"] = int(round(sum(m) / len(m)))
    st["muestras"] = m


RAMPA_TICK = 0.1                                       # el nivel actual se actualiza cada 100 ms


def _rampa(comp, st, en, sel, stop, dt, referencias):
    """Rampa analógica (manual 4.4.29). Con En = 1 el nivel actual pasa a Offset B + StSp durante 100 ms y luego sube o baja, a la velocidad
    `rp_rate` (pasos por segundo), hasta el nivel 1 (Sel = 0) o el 2 (Sel = 1), sin pasar de `rp_max`. St baja el nivel hasta B + StSp, lo mantiene
    100 ms y vuelve a B (AQ = 0): hasta que St y En vuelvan a 0 no se puede arrancar otra vez. Con En = 0 el nivel es B. AQ = (nivel - B) / A,
    de 0 a 32767."""
    a = max(0.0, min(10.0, float(comp.get("um_a", 1.0))))
    b = float(comp.get("um_b", 0))
    st.setdefault("fase", "off")
    st.setdefault("nivel", b)
    st.setdefault("acc", 0.0)
    if not en:
        st.update(fase="off", nivel=b, acc=0.0)
        if not stop:
            st["bloq"] = False
        st["aq"] = 0
        return
    if st.get("bloq"):
        st.update(nivel=b, aq=0)
        return
    base = b + float(comp.get("rp_st", 0))
    maxl = float(comp.get("rp_max", 1000))
    paso = max(1.0, float(comp.get("rp_rate", 10))) * RAMPA_TICK
    if st["fase"] == "off":                              # arranque: nivel de arranque durante 100 ms
        st.update(fase="arranque", nivel=base, acc=0.0, espera=RAMPA_TICK)
    st["acc"] += dt
    while st["acc"] >= RAMPA_TICK - 1e-9:
        st["acc"] -= RAMPA_TICK
        f = st["fase"]
        if stop and f in ("arranque", "rampa"):
            f = st["fase"] = "parada"
        if f == "arranque":
            st["espera"] -= RAMPA_TICK
            if st["espera"] <= 1e-9:
                st["fase"] = "rampa"
        elif f in ("rampa", "parada"):
            if f == "parada":
                meta = base
            else:
                meta = _umbral_de(comp, "rp_l2" if sel else "rp_l1", referencias, -10000.0, 20000.0)
            meta = min(meta, maxl)
            n = st["nivel"]
            n = min(n + paso, meta) if n < meta else max(n - paso, meta)
            st["nivel"] = min(n, maxl)
            if f == "parada" and st["nivel"] == base:
                st.update(fase="parada_fin", espera=RAMPA_TICK)
        elif f == "parada_fin":
            st["espera"] -= RAMPA_TICK
            if st["espera"] <= 1e-9:
                st.update(nivel=b, bloq=True)
                break
    st["aq"] = 0 if st.get("bloq") or a == 0 else int(round(max(0.0, min(32767.0, (st["nivel"] - b) / a))))


def _mate(comp, st, en, referencias):
    """Un ciclo de la instrucción aritmética. `referencias`: etiqueta -> salida de los bloques analógicos. Con En = 0, AQ se pone a 0 o
    conserva su último valor según `Qen→0` (`ma_qen`). Devuelve AQ."""
    if not en:
        st["zd"] = st["of"] = False
        if not int(comp.get("ma_qen", 0)):
            st["aq"] = 0
        st.setdefault("aq", 0)
        return st["aq"]
    valores = []
    for v in (list(comp.get("ma_v") or []) + [0] * 4)[:4]:
        if isinstance(v, str):
            r = referencias.get(v)
            v = 0 if r is None else max(-32768.0, min(32767.0, r))      # un bloque sin salida vale 0; el valor se limita al rango de V1..V4
        valores.append(v)
    ops = (list(comp.get("ma_op") or []) + ["+"] * 3)[:3]
    pri = (list(comp.get("ma_pr") or []) + ["H", "M", "L"][len(comp.get("ma_pr") or []):])[:3]
    st["aq"], st["zd"], st["of"] = calcula_mate(valores, ops, pri)
    return st["aq"]


def _error_mate(comp, st, en, r, mate):
    """Detección de errores de la instrucción aritmética (manual 4.4.33): con En, Q se activa si la instrucción aritmética referenciada
    (`mate`: su estado, o None) dio el error elegido (ZD, OF o ZD/OF). Con AutoRst Q sigue al error de cada ejecución; sin él se queda
    activa hasta que llega R, aunque el error desaparezca. R apaga Q."""
    st.setdefault("out", False)
    if r:
        st["out"] = False
    elif en and mate is not None:
        modo = comp.get("em_err", "ZD")
        error = (bool(mate.get("zd")) and modo in ("ZD", "ZD/OF")) or (bool(mate.get("of")) and modo in ("OF", "ZD/OF"))
        st["out"] = error if int(comp.get("em_auto", 0)) else (st["out"] or error)


def _umbral_de(comp, campo, referencias, lo=-20000.0, hi=20000.0):
    """Valor de un umbral: el número guardado o, si es la etiqueta de un bloque con salida analógica, la salida actual de ese bloque (0 si no
    tiene señal), limitado al rango del umbral."""
    v = comp.get(campo, 0)
    if isinstance(v, str):
        r = (referencias or {}).get(v)
        v = 0.0 if r is None else max(lo, min(hi, float(r)))
    return float(v)


def _conmuta(comp, st, valor, referencias=None):
    """Salida con dos umbrales (manual 4.4.18 y 4.4.20): con On ≥ Off, Q = 1 si valor > On y Q = 0 si valor ≤ Off (entre ambos mantiene su
    estado); con On < Off, Q = 1 si On ≤ valor < Off."""
    on, off = _umbral_de(comp, "um_on", referencias), _umbral_de(comp, "um_off", referencias)
    st["on"], st["off"] = on, off
    if on >= off:
        if valor > on:
            st["out"] = True
        elif valor <= off:
            st["out"] = False
    else:
        st["out"] = on <= valor < off


def _comparador(comp, st, ax, ay, referencias=None):
    """Comparador analógico (manual 4.4.20): Ax y Ay se corrigen con A y B y la salida depende de su diferencia. Sin señal en alguna, Q = 0."""
    st.setdefault("out", False)
    st["ax"], st["ay"] = ax, ay
    if ax is None or ay is None:
        st["out"], st["valor"] = False, None
        return
    a, b = float(comp.get("um_a", 1.0)), float(comp.get("um_b", 0))
    st["valor"] = (ax * a + b) - (ay * a + b)
    _conmuta(comp, st, st["valor"], referencias)


def _vigilancia(comp, st, en, ax, referencias=None):
    """Vigilancia de valor analógico (manual 4.4.21): un flanco de subida de En guarda el valor de Ax (Aen); con En = 1, Q = 1 si el valor
    actual sale del margen Aen - Δ2 a Aen + Δ1 y Q = 0 dentro de él o al bajar En."""
    previo = st.get("en", False)
    st["en"] = en
    st["ax"] = ax
    a, b = float(comp.get("um_a", 1.0)), float(comp.get("um_b", 0))
    valor = None if ax is None else ax * a + b
    if en and not previo:
        st["aen"] = valor
    if not en:
        st["aen"] = st.get("aen")
        st["out"] = False
        return
    aen = st.get("aen")
    if aen is None or valor is None:
        st["out"] = False
        return
    st["out"] = (valor > aen + _umbral_de(comp, "vg_d1", referencias, 0.0)
                 or valor < aen - _umbral_de(comp, "vg_d2", referencias, 0.0))


def _pwm(comp, st, en, ax, dt):
    """Modulador de ancho de pulso (manual 4.4.31): valor = Ax·A + B; Q = 1 durante la parte (valor - Min) / (Max - Min) de cada periodo T
    (limitada de 0 a 1) y Q = 0 el resto. El periodo empieza con En = 1 (por Q = 1); con En = 0 o sin señal en Ax, Q = 0."""
    st.setdefault("out", False)
    st["ax"] = ax
    if not en or ax is None:
        st.update(out=False, t=0.0)
        st["frac"] = None if ax is None else st.get("frac")
        return
    valor = ax * float(comp.get("um_a", 1.0)) + float(comp.get("um_b", 0))
    mn, mx = float(comp.get("pw_min", 0)), float(comp.get("pw_max", 1000))
    frac = (1.0 if valor >= mx else 0.0) if mx == mn else max(0.0, min(1.0, (valor - mn) / (mx - mn)))
    periodo = max(0.01, float(comp.get("delay", 5.0)))
    t = st.get("t", 0.0)
    st["frac"], st["valor"] = frac, valor
    st["out"] = round(t, 6) < round(frac * periodo, 6)
    t = round(t + dt, 6)
    st["t"] = 0.0 if t >= round(periodo, 6) else t


def _umbral(comp, st, ax, referencias=None):
    """Conmutador analógico de valor umbral (manual 4.4.18): valor = Ax·A + B. Con On ≥ Off, Q = 1 si el valor > On y Q = 0 si ≤ Off (entre
    ambos mantiene su estado); con On < Off, Q = 1 si On ≤ valor < Off. Sin señal analógica en Ax (contacto sin habilitar), Q = 0."""
    st.setdefault("out", False)
    st["ax"] = ax
    if ax is None:
        st["out"], st["valor"] = False, None
        return
    valor = ax * float(comp.get("um_a", 1.0)) + float(comp.get("um_b", 0))
    if comp.get("type") == "LD_DIFUM":                   # umbral diferencial: Off = On + Δ
        on = float(comp.get("um_on", 0))
        _conmuta(dict(um_on=on, um_off=on + float(comp.get("um_dif", 0))), st, valor)
    else:
        _conmuta(comp, st, valor, referencias)
    st["valor"] = valor

