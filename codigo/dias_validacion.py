"""Apartado 4.6.4 corregido: elegir la red con unos días y evaluarla con otros distintos.

El informe original elegía la mejor de las redes que empatan el día base con los mismos 200 días con los que
después la evaluaba (sesgo de selección). Aquí:
  - días de selección: semillas 2026-2125 (los 100 primeros días del cálculo original);
  - días de evaluación: semillas 20000-20199 (200 días nuevos, no usados para elegir).
Cada día se genera igual que en caso_madrid.py: demandas +-20 % que quepan en tres furgonetas y cinco
clientes al azar con una franja de cuatro horas. Para cada red fija se calcula la distancia óptima del día
con rutas_exacto.resolver_por_rutas (tres cargadores como mucho, recarga parcial).

Uso: python dias_validacion.py Q [procesos]   (Q = 20 para 80 km, 25 para 100 km)
Escribe resultados/dias_validacion_Q.json con las distancias de cada red y cada día.
"""
import copy, json, multiprocessing, random, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from cotas import cota_bin_packing
from elrp_twpr import cargar_instancia
from rutas_exacto import redes_optimas, resolver_por_rutas

AQUI = Path(__file__).resolve().parent
DATOS = AQUI / "datos" / "caso_madrid.json"
ESTACIONES = ["E1", "E2", "E3"]
SELECCION = list(range(2026, 2126))
EVALUACION = list(range(20000, 20200))


def generar_dia(semilla, Q):
    inst, azar = copy.deepcopy(cargar_instancia(DATOS)), random.Random(semilla)
    inst["Q"] = Q
    base = [c["p"] for c in inst["clientes"]]
    while True:
        for c, p in zip(inst["clientes"], base):
            c["p"] = round(p * azar.uniform(0.8, 1.2))
        if sum(c["p"] for c in inst["clientes"]) <= 300 and cota_bin_packing(inst) == 3:
            break
    for c in inst["clientes"]:
        c["e"], c["l"] = 0, 480
    for c in azar.sample(inst["clientes"], 5):
        c["e"] = azar.randrange(0, 241, 30)
        c["l"] = c["e"] + 240
    return inst


def dia(args):
    semilla, Q, redes = args
    inst = generar_dia(semilla, Q)
    return semilla, {n: resolver_por_rutas(inst, 3, s).get("distancia") for n, s in redes.items()}


if __name__ == "__main__":
    Q = float(sys.argv[1])
    procesos = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    t0 = time.time()
    optimas = {"+".join(r): r for r in redes_optimas({**cargar_instancia(DATOS), "Q": Q}, 3)}
    redes = {"estaciones": ESTACIONES, **optimas}
    print(f"Q={Q}: {len(optimas)} redes empatadas el día base", flush=True)
    res = {}
    # spawn: con fork, los procesos hijos heredan los hilos de HiGHS del padre y se bloquean en Linux
    with ProcessPoolExecutor(procesos, mp_context=multiprocessing.get_context("spawn")) as grupo:
        for k, (semilla, fila) in enumerate(grupo.map(dia, [(s, Q, redes) for s in SELECCION + EVALUACION]), 1):
            res[semilla] = fila
            if k % 25 == 0:
                print(k, round(time.time() - t0), flush=True)
    salida = AQUI / "resultados" / f"dias_validacion_{Q:g}.json"
    salida.parent.mkdir(exist_ok=True)
    salida.write_text(json.dumps(dict(Q=Q, redes=redes, seleccion=SELECCION, evaluacion=EVALUACION,
                                      distancias={str(s): f for s, f in res.items()},
                                      segundos=round(time.time() - t0)), indent=1))
    print("listo", salida, round(time.time() - t0), flush=True)
