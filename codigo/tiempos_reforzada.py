"""Apartado 4.6.1: tiempos del modelo compacto (con la cota de vehículos y con la formulación reforzada
completa (25)-(32)) frente a la enumeración de rutas, en el caso de Madrid con 6, 8, 10 y 12 clientes.

Cada resolución se lanza sola, una detrás de otra, en el mismo equipo. Dos cargadores como mucho, objetivo (1),
100 km de autonomía y un límite de 900 s por resolución.
Uso: python tiempos_reforzada.py [salida.json]
"""
import copy, json, platform, sys, time
from pathlib import Path
import highspy
from cotas import cota_bin_packing, cota_estaciones, cota_vehiculos
from elrp_twpr import cargar_instancia, resolver
from rutas_exacto import resolver_por_rutas

AQUI = Path(__file__).resolve().parent
DATOS = AQUI / "datos" / "caso_madrid.json"
salida_json = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "resultados" / "tiempos_reforzada.json"
salida_json.parent.mkdir(parents=True, exist_ok=True)
LIM = 900
filas = []
for n in (6, 8, 10, 12):
    inst = copy.deepcopy(cargar_instancia(DATOS))
    inst["clientes"] = inst["clientes"][:n]
    inst["N_UB"] = m = cota_bin_packing(inst)
    fila = dict(n=n, furgonetas=m, n_lb=cota_vehiculos(inst)[0], o_lb=cota_estaciones(inst))
    r = resolver_por_rutas(inst, 2)
    fila.update(rutas_km=round(r["distancia"], 2), rutas_s=r["tiempo_s"])
    for nombre, kw in (("cota", dict(n_lb=m)), ("reforzada", dict(reforzada=True))):
        t0 = time.perf_counter()
        sol = resolver(inst, "ELRP-TWPR", o_ub=2, limite_tiempo=LIM, **kw)
        fila[nombre] = dict(estado=sol["estado"], km=round(sol["valor"], 2) if sol["arcos"] else None,
                            cota_inf=round(sol["cota"], 2), gap=round(sol["gap"], 4) if sol["arcos"] else None,
                            s_solver=round(sol["tiempo"], 1), s_total=round(time.perf_counter() - t0, 1),
                            arcos=sol["n_arcos"])
    filas.append(fila)
    print(json.dumps(fila, ensure_ascii=False), flush=True)
    salida_json.write_text(json.dumps(dict(equipo=platform.platform(), python=platform.python_version(),
                                            highs=highspy.Highs().version() if hasattr(highspy.Highs(), "version") else "",
                                            limite_s=LIM, filas=filas), ensure_ascii=False, indent=1))
