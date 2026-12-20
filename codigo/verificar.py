"""Comprobación independiente de una solución: recorre cada ruta y simula tiempo, batería y carga.

No usa los valores de tau ni q del solucionador (salvo la hora de salida del depósito), así que
detecta errores de formulación que el propio modelo no vería.
"""
import math

from elrp_twpr import lugar, parametros_derivados, rutas

EPS = 1e-5


def verificar(inst, sol, o_ub=None, n_ub=None):
    nodos = sol["nodos"]
    Q, F = inst["Q"], inst["F"]
    o, r, v = parametros_derivados(inst)
    o_ub = inst["O_UB"] if o_ub is None else o_ub
    n_ub = inst["N_UB"] if n_ub is None else n_ub
    errores, avisos, informe = [], [], []

    def d(i, j):
        return math.hypot(nodos[i]["x"] - nodos[j]["x"], nodos[i]["y"] - nodos[j]["y"])

    visitados = []
    for ruta in rutas(sol):
        hora = sol["tau"][0]
        bateria, carga = Q, 0.0
        distancia, paradas = 0.0, []
        for a, b in zip(ruta, ruta[1:]):
            nb = nodos[b]
            distancia += d(a, b)
            llegada = hora + d(a, b) / v
            bateria -= o * d(a, b)
            inicio = max(llegada, nb["e"])
            if bateria < -EPS:
                errores.append(f"{nb['id']}: batería negativa ({bateria:.2f})")
            if inicio > nb["l"] + EPS:
                errores.append(f"{nb['id']}: llega a las {inicio:.1f}, después de {nb['l']}")
            w_modelo = sol["w"].get(b, 0.0) if nb["tipo"] not in ("salida", "llegada") else 0.0
            if w_modelo > EPS and sol["y"].get(b, 0) < 0.5:
                errores.append(f"{nb['id']}: carga {w_modelo:.2f} sin cargador")
            # (19) solo acota q por arriba: el modelo puede suponer menos batería de la real y
            # declarar una recarga mayor. En la realidad se carga como mucho hasta Q, lo que
            # tarda menos; la solución sigue siendo factible. Se registra la diferencia.
            wb = min(w_modelo, Q - bateria)
            if w_modelo - wb > EPS:
                avisos.append(f"{nb['id']}: el modelo carga {w_modelo:.2f}, en realidad caben {wb:.2f}")
            if nb["tipo"] == "cliente":
                visitados.append(b)
                carga += nb["p"]
            permanencia = max(nb["s"], r * wb) if nb["tipo"] == "cliente" else r * wb
            paradas.append(dict(id=nb["id"], llegada=llegada, inicio=inicio, bateria_llegada=bateria,
                                recarga=wb, salida=inicio + permanencia))
            bateria += wb
            hora = inicio + permanencia
        if carga > F + EPS:
            errores.append(f"ruta {ruta}: carga {carga} > F")
        informe.append(dict(ruta=[nodos[k]["id"] for k in ruta], distancia=distancia,
                            carga=carga, paradas=paradas))

    clientes = [k for k, n in enumerate(nodos) if n["tipo"] == "cliente"]
    if sorted(visitados) != clientes:
        errores.append("algún cliente no se visita exactamente una vez")
    if len(informe) > n_ub:
        errores.append(f"{len(informe)} vehículos > N_UB = {n_ub}")
    instaladas = sorted({lugar(nodos, k) for k, val in sol["y"].items() if val > 0.5})
    if sol["variante"].startswith("ELRP") and len(instaladas) > o_ub:
        errores.append(f"{len(instaladas)} estaciones > O_UB = {o_ub}")
    return errores, avisos, informe, [nodos[k]["id"] for k in instaladas]
