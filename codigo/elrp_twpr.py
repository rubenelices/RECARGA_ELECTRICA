"""Modelo ELRP-TWPR de Schiffer y Walther (2017) y sus variantes de comparación.

Los números entre paréntesis en los comentarios son los de las ecuaciones del artículo.
Variantes (tabla 4 del artículo):
    EVRP-TW     estaciones fijas, recarga completa          (55)-(60)
    EVRP-TWPR   estaciones fijas, recarga parcial           (55)-(59)
    ELRP-TW     localización conjunta, recarga completa     (6)-(24) + (54)
    ELRP-TWPR   localización conjunta, recarga parcial      (6)-(24)
"""
import json
import math

import highspy

VARIANTES = ("EVRP-TW", "EVRP-TWPR", "ELRP-TW", "ELRP-TWPR")


def cargar_instancia(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def parametros_derivados(inst):
    """Consumo o (kWh/km), tasa de recarga r (min/kWh) y velocidad v (km/min).

    Las instancias de Schneider et al. (2014) dan o, r y v directamente (claves "o", "r" y "v")."""
    if "r" in inst:
        return inst["o"], inst["r"], inst["v"]
    return inst["consumo_kWh_km"], 60 / inst["potencia_cargador_kW"], inst["velocidad_kmh"] / 60


def construir_grafo(inst, variante, copias):
    """Crea los vértices 0, C, R, S y n+1 con sus parámetros.

    Cada vértice que puede tener cargador recibe `copias` vértices ficticios (S_kappa)
    para poder visitarlo más de una vez. En las variantes EVRP solo se copian las estaciones R.
    """
    dep = inst["deposito"]
    e0, l0 = inst["horizonte"]
    nodos = [dict(id="D0", tipo="salida", x=dep[0], y=dep[1], e=e0, l=l0, s=0, p=0)]
    for c in inst["clientes"]:
        nodos.append(dict(id=c["id"], tipo="cliente", x=c["x"], y=c["y"],
                          e=c["e"], l=c["l"], s=c["s"], p=c["p"]))
    for r in inst["estaciones"]:
        nodos.append(dict(id=r["id"], tipo="estacion", x=r["x"], y=r["y"], e=e0, l=l0, s=0, p=0))

    localiza = variante.startswith("ELRP")
    originales = [k for k, n in enumerate(nodos)
                  if n["tipo"] == "estacion" or (localiza and n["tipo"] == "cliente")]
    for k in originales:
        n = nodos[k]
        for m in range(copias):
            # Una copia es un punto de recarga en el mismo sitio, sin servicio ni demanda.
            # Suponemos el cargador accesible durante todo el horizonte.
            nodos.append(dict(id=f"{n['id']}'{'' if m == 0 else m + 1}", tipo="copia", origen=k,
                              x=n["x"], y=n["y"], e=e0, l=l0, s=0, p=0))
    nodos.append(dict(id="D1", tipo="llegada", x=dep[0], y=dep[1], e=e0, l=l0, s=0, p=0))
    return nodos


def lugar(nodos, k):
    """Vértice físico al que corresponde k (él mismo o el original de una copia)."""
    return nodos[k].get("origen", k)


def resolver(inst, variante="ELRP-TWPR", objetivo=1, copias=1, o_ub=None, n_ub=None, n_lb=0,
             y_sobre_copias=False, limite_tiempo=600, mostrar=False, solo_en=None, fijar=None,
             reforzada=False, o_lb=0, arcos_copia_origen=False):
    """reforzada=True añade la formulación reforzada del artículo (sección 3.3): quita los arcos
    imposibles (25)-(29), cambia (7) por (30) y acota el número de vehículos (31) y de estaciones (32)
    por debajo. Si no se dan n_lb u o_lb, se calculan con cotas.py."""
    assert variante in VARIANTES
    nodos = construir_grafo(inst, variante, copias)
    N = len(nodos)
    ini, fin = 0, N - 1
    V = range(1, N - 1)
    C = [k for k in V if nodos[k]["tipo"] == "cliente"]
    S = [k for k in V if nodos[k]["tipo"] == "copia"]
    no_C = [k for k in V if k not in C]
    reales = [k for k in V if k not in S]
    localiza = variante.startswith("ELRP")
    parcial = variante.endswith("PR")

    Q, F = inst["Q"], inst["F"]
    o, r, v = parametros_derivados(inst)
    l0 = inst["horizonte"][1]
    o_ub = inst["O_UB"] if o_ub is None else o_ub
    n_ub = inst["N_UB"] if n_ub is None else n_ub

    def d(i, j):
        return math.hypot(nodos[i]["x"] - nodos[j]["x"], nodos[i]["y"] - nodos[j]["y"])

    def t(i, j):
        return d(i, j) / v

    # Arcos (i, j) con i en V_0 y j en V_{n+1}. Se quitan los de longitud cero entre un
    # vértice y sus copias (29) y el arco vacío D0 -> D1.
    # Por defecto se quitan los arcos de longitud cero entre un vértice y sus copias, como hace (29). Con
    # arcos_copia_origen=True se conservan los arcos de una copia a su cliente original: permiten cargar en la copia
    # mientras se espera a que abra la ventana del cliente, algo que (6)-(24) admite y (29) elimina.
    def arco_valido(i, j):
        if lugar(nodos, i) != lugar(nodos, j):
            return True
        return arcos_copia_origen and nodos[i]["tipo"] == "copia" and nodos[j]["tipo"] == "cliente"
    arcos = [(i, j) for i in [ini, *V] for j in [*V, fin]
             if i != j and not (i == ini and j == fin) and arco_valido(i, j)]
    if reforzada:
        from cotas import cota_estaciones, cota_vehiculos
        ln = nodos[fin]["l"]

        def posible(i, j):
            a, b = nodos[i], nodos[j]
            if a["e"] + a["s"] + t(i, j) > b["l"]:                                     # (25)
                return False
            if j != fin and a["e"] + a["s"] + t(i, j) + b["s"] + t(j, fin) > ln:      # (26)
                return False
            if a["tipo"] == "cliente" and b["tipo"] == "cliente" and a["p"] + b["p"] > F:  # (27)
                return False
            return o * d(i, j) <= Q                                                  # (28)
        arcos = [a for a in arcos if posible(*a)]                                    # (29) ya aplicado
        if not n_lb:
            n_lb = cota_vehiculos(inst)[0]
        if localiza and not o_lb and solo_en is None:
            o_lb = cota_estaciones(inst)

    h = highspy.Highs()
    h.setOptionValue("output_flag", mostrar)
    h.setOptionValue("time_limit", float(limite_tiempo))
    # HiGHS da por óptima una solución a menos del 0,01 % de la cota (mip_rel_gap = 1e-4 por defecto).
    # Lo bajamos a cero: con 1e-4 aparecían diferencias de 0,02 en instancias de unos 200 km.
    h.setOptionValue("mip_rel_gap", 0.0)
    inf = highspy.kHighsInf

    x = {a: h.addBinary(name=f"x_{nodos[a[0]]['id']}_{nodos[a[1]]['id']}") for a in arcos}
    tau = {k: h.addVariable(lb=nodos[k]["e"], ub=nodos[k]["l"]) for k in range(N)}   # (11)
    q = {k: h.addVariable(lb=0, ub=Q) for k in range(N)}                               # (19)-(20)
    f = {k: h.addVariable(lb=0, ub=F) for k in range(N)}                               # (16)-(17)
    w = {k: h.addVariable(lb=0, ub=Q) for k in V}
    if localiza:
        y = {k: h.addBinary() for k in V}
    else:
        # EVRP: las estaciones R (y sus copias) existen; en clientes no se puede cargar (57)-(58).
        y = {k: 1 for k in V if nodos[lugar(nodos, k)]["tipo"] == "estacion"}
        y.update({k: 0 for k in C})

    sale = {k: [x[a] for a in arcos if a[0] == k] for k in range(N)}
    entra = {k: [x[a] for a in arcos if a[1] == k] for k in range(N)}

    for i in C:                                                    # (6) cada cliente, una vez
        h.addConstr(h.qsum(sale[i]) == 1)
    for i in no_C:                                                 # (7) / (56) como mucho una vez
        if reforzada and localiza:
            h.addConstr(h.qsum(sale[i]) <= y[i])                   # (30) solo si tiene cargador
        else:
            h.addConstr(h.qsum(sale[i]) <= 1)
    for j in V:                                                    # (8) conservación de flujo
        h.addConstr(h.qsum(entra[j]) - h.qsum(sale[j]) == 0)

    for (i, j), xij in x.items():
        if i == ini or i in C:                                     # (9) tiempo con servicio
            h.addConstr(tau[j] >= tau[i] + (t(i, j) + nodos[i]["s"]) * xij - l0 * (1 - xij))
        if i != ini:                                               # (10) / (55) tiempo con recarga
            h.addConstr(tau[j] >= tau[i] + t(i, j) * xij + r * w[i] - (l0 + r * Q) * (1 - xij))
        h.addConstr(f[j] <= f[i] - nodos[i]["p"] * xij + F * (1 - xij))        # (16)
        if i == ini:                                               # (18) salida del depósito
            h.addConstr(q[j] <= q[ini] - o * d(ini, j) * xij + Q * (1 - xij))
        else:                                                      # (19) / (57)-(58) balance
            h.addConstr(q[j] <= q[i] + w[i] - o * d(i, j) * xij + Q * (1 - xij))

    for i in V:
        h.addConstr(q[i] + w[i] <= Q)                              # (21) / (59)
        if localiza:
            h.addConstr(w[i] <= Q * y[i])                          # (12)
        elif y[i] == 0:
            h.addConstr(w[i] <= 0)
        if not parcial and (localiza or y[i] == 1):                # (54) / (60) recarga completa
            h.addConstr(q[i] + w[i] >= Q * y[i])
    if localiza:
        for i in S:
            h.addConstr(y[i] <= w[i])                              # (13)
            h.addConstr(y[nodos[i]["origen"]] >= y[i])             # (15)
        h.addConstr(h.qsum([y[i] for i in reales]) <= o_ub)        # (14)
        if o_lb:
            h.addConstr(h.qsum([y[i] for i in reales]) >= o_lb)    # (32) cota inferior reforzada
        for i in reales:                                           # cargadores obligatorios (p. ej. el del depósito)
            if nodos[i]["id"] in inst.get("cargador_obligatorio", ()):
                h.addConstr(y[i] >= 1)
        if solo_en is not None:                                    # solo se puede instalar en estos sitios
            for i in reales:
                if nodos[i]["id"] not in solo_en:
                    h.addConstr(y[i] <= 0)
    h.addConstr(h.qsum(sale[ini]) <= n_ub)                         # (22)
    if n_lb:
        h.addConstr(h.qsum(sale[ini]) >= n_lb)                     # (31) cota inferior reforzada

    if fijar is not None:                                          # rutas dadas: solo se comprueban y se completan
        num = {n["id"]: k for k, n in enumerate(nodos)}
        usados = {(num[a], num[b]) for ruta in fijar for a, b in zip(ruta, ruta[1:])}
        for a, xa in x.items():
            h.addConstr(xa == (1 if a in usados else 0))

    vehiculos = h.qsum(sale[ini])
    distancia = h.qsum([d(i, j) * xij for (i, j), xij in x.items()])
    estaciones_y = [y[i] for i in (V if y_sobre_copias else reales) if localiza]
    estaciones = h.qsum(estaciones_y) if estaciones_y else 0
    cv, cd, cs = inst["costes"]["vehiculo"], inst["costes"]["distancia"], inst["costes"]["estacion"]
    objetivos = {1: distancia, 2: vehiculos, 3: estaciones,
                 5: cv * vehiculos + cd * distancia + cs * estaciones}
    if fijar is None:
        h.minimize(objetivos[objetivo])
    else:                                                          # con las rutas dadas, cargar lo mínimo
        h.minimize(h.qsum(list(w.values())))

    estado = h.modelStatusToString(h.getModelStatus())
    info = h.getInfo()
    sol = dict(variante=variante, objetivo=objetivo, estado=estado, n_lb=n_lb, o_lb=o_lb, n_arcos=len(arcos),
               valor=info.objective_function_value, cota=info.mip_dual_bound, gap=info.mip_gap,
               tiempo=h.getRunTime(), nodos=nodos, arcos=[], w={}, y={}, tau={}, q={})
    if info.primal_solution_status == 0:
        return sol
    sol["arcos"] = [(i, j) for (i, j), xij in x.items() if h.val(xij) > 0.5]
    sol["w"] = {k: h.val(w[k]) for k in V}
    sol["y"] = {k: (h.val(y[k]) if localiza else y[k]) for k in V if k in y}
    sol["tau"] = {k: h.val(tau[k]) for k in range(N)}
    sol["q"] = {k: h.val(q[k]) for k in range(N)}
    return sol


def rutas(sol):
    """Reconstruye las rutas siguiendo los arcos desde D0 (el modelo no tiene índice de vehículo)."""
    siguiente = dict(sol["arcos"])
    fin = len(sol["nodos"]) - 1
    resultado = []
    for i, j in sol["arcos"]:
        if i == 0:
            ruta = [0, j]
            while ruta[-1] != fin:
                ruta.append(siguiente[ruta[-1]])
            resultado.append(ruta)
    return resultado
