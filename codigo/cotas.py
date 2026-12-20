"""Cotas inferiores del número de vehículos de la formulación reforzada (sección 3.3.3).

N_LB = max(N_LB_bin, N_LB_tw, N_LB_dur):
    N_LB_bin  bin packing de las demandas en vehículos de capacidad F           (33)-(37)
    N_LB_tw   mayor conjunto de clientes incompatibles dos a dos por ventanas   (38)-(41)
    N_LB_dur  árbol de expansión mínimo sobre C_0 dividido por la jornada       (42)-(43)
"""
import itertools
import math

import highspy

from elrp_twpr import parametros_derivados


def _puntos(inst):
    dep = dict(id="D", x=inst["deposito"][0], y=inst["deposito"][1], e=inst["horizonte"][0],
               l=inst["horizonte"][1], s=0, p=0)
    return [dep, *inst["clientes"]]


def cota_bin_packing(inst):
    clientes, F = inst["clientes"], inst["F"]
    Z = range(len(clientes))
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    z = [h.addBinary() for _ in Z]                                            # (36)
    hh = [[h.addBinary() for _ in clientes] for _ in Z]                       # (37)
    for i in Z:                                                               # (34)
        h.addConstr(h.qsum([hh[i][j] * c["p"] for j, c in enumerate(clientes)]) <= F * z[i])
    for j in range(len(clientes)):                                            # (35)
        h.addConstr(h.qsum([hh[i][j] for i in Z]) == 1)
    h.minimize(h.qsum(z))                                                     # (33)
    return round(h.getInfo().objective_function_value)


def arcos_imposibles_por_tiempo(inst):
    """Conjunto I: arcos entre clientes que violan (25) o (26)."""
    o, r, v = parametros_derivados(inst)
    pts = _puntos(inst)
    l_fin = inst["horizonte"][1]

    def t(a, b):
        return math.hypot(a["x"] - b["x"], a["y"] - b["y"]) / v

    imposibles = set()
    for a, b in itertools.permutations(inst["clientes"], 2):
        if a["e"] + a["s"] + t(a, b) > b["l"]:                                  # (25)
            imposibles.add((a["id"], b["id"]))
        if a["e"] + a["s"] + t(a, b) + b["s"] + t(b, pts[0]) > l_fin:          # (26)
            imposibles.add((a["id"], b["id"]))
    return imposibles


def cota_ventanas(inst):
    """Clique máxima del grafo de incompatibilidades; por fuerza bruta (pocos clientes)."""
    imposibles = arcos_imposibles_por_tiempo(inst)
    ids = [c["id"] for c in inst["clientes"]]
    for k in range(len(ids), 1, -1):
        for K in itertools.combinations(ids, k):
            if all((i, j) in imposibles and (j, i) in imposibles
                   for i, j in itertools.combinations(K, 2)):
                return k
    return 1


def arbol_expansion_minimo(inst):
    """Algoritmo de Prim sobre C_0 con pesos t_ij. Devuelve (peso total, aristas)."""
    o, r, v = parametros_derivados(inst)
    pts = _puntos(inst)

    def t(a, b):
        return math.hypot(a["x"] - b["x"], a["y"] - b["y"]) / v

    dentro, aristas, total = {0}, [], 0.0
    while len(dentro) < len(pts):
        peso, a, b = min((t(pts[a], pts[b]), a, b) for a in dentro
                         for b in range(len(pts)) if b not in dentro)
        dentro.add(b)
        aristas.append((pts[a]["id"], pts[b]["id"], peso))
        total += peso
    return total, aristas


def cota_duracion(inst):
    t_min, _ = arbol_expansion_minimo(inst)                                   # (43)
    t_max = inst["horizonte"][1] - inst["horizonte"][0]
    return math.ceil(t_min / t_max)                                           # (42)


def cota_vehiculos(inst):
    cotas = dict(bin=cota_bin_packing(inst), tw=cota_ventanas(inst), dur=cota_duracion(inst))
    return max(cotas.values()), cotas


def cota_estaciones(inst, deposito_cubre=False):
    """Cota inferior O_LB del número de cargadores (sección 3.3.4, ecuaciones (44)-(53)).

    J: clientes que no se pueden visitar ida y vuelta desde el depósito sin cargar (44). Cada uno debe quedar
    cubierto por un cargador a menos de Q/o km (46)-(48), y cada cargador debe estar a menos de Q/o km de otro
    cargador o del depósito (50)-(52). En el artículo el depósito tiene cargador y puede cubrir clientes; en
    nuestras instancias no se carga en el depósito durante la jornada, así que por defecto no cubre
    (deposito_cubre=False). En (49) usamos i, j en C_0 U R: el "j en J" del artículo parece una errata.
    """
    o, r, v = parametros_derivados(inst)
    Q = inst["Q"]
    pts = _puntos(inst) + [dict(id=e["id"], x=e["x"], y=e["y"]) for e in inst["estaciones"]]

    def d(a, b):
        return math.hypot(a["x"] - b["x"], a["y"] - b["y"])

    J = [j for j in range(1, len(inst["clientes"]) + 1) if o * 2 * d(pts[0], pts[j]) > Q]      # (44)
    if not J:
        return 0
    K = range(len(pts))                                                       # 0 = depósito
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    a = [h.addBinary() for _ in K]
    b = {(i, j): h.addBinary() for i in K for j in J if (i > 0 or deposito_cubre)}
    k = {(i, j): h.addBinary() for i in K for j in K if i != j and o * d(pts[i], pts[j]) <= Q}  # (49)
    for j in J:                                                               # (46)
        h.addConstr(h.qsum([b[i, j] for i in K if (i, j) in b]) >= 1)
    for (i, j), bij in b.items():
        h.addConstr(bij <= a[i])                                              # (47)
        if o * d(pts[i], pts[j]) > Q:                                         # (48)
            h.addConstr(bij <= 0)
    for (i, j), kij in k.items():
        h.addConstr(2 * kij <= a[i] + a[j])                                   # (50)
    h.addConstr(a[0] == 1)                                                    # (51)
    for i in K:
        h.addConstr(a[i] <= h.qsum([k[i, j] for j in K if (i, j) in k]))      # (52)
    h.minimize(h.qsum(a[1:]))                                                 # (45)
    return round(h.getInfo().objective_function_value)
