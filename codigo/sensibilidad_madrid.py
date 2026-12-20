"""Mejora B.3: sensibilidad del caso de Madrid al factor de rodeo, a la velocidad y al coste del cargador.

Para cada combinación se recalculan con rutas_exacto (recarga parcial) las cifras en las que se apoyan las
conclusiones del apartado 4.7: estaciones fijas, solo estaciones con 1 y 2 cargadores y cualquier sitio con
1, 2 y 3 cargadores, con 80 y 100 km de autonomía. El coste del cargador se trata después, con los mismos
resultados: un cargador más compensa si ahorra al menos c^s / c^d km al día.
Uso: python sensibilidad_madrid.py   -> resultados/sensibilidad_madrid.json
"""
import copy, json, multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import caso_madrid as cm
from elrp_twpr import cargar_instancia
from rutas_exacto import cota_sin_bateria, resolver_por_rutas

AQUI = Path(__file__).resolve().parent
EST = ["E1", "E2", "E3"]


def instancia(rodeo, vel, Q):
    inst = copy.deepcopy(cargar_instancia(AQUI / "datos" / "caso_madrid.json"))
    cm.RODEO = rodeo
    for p in inst["clientes"] + inst["estaciones"]:
        p["x"], p["y"] = cm.plano(p["lat"], p["lon"])
    inst["velocidad_kmh"], inst["Q"] = vel, Q
    return inst


def uno(args):
    rodeo, vel, Q, nombre, k, sitios = args
    r = resolver_por_rutas(instancia(rodeo, vel, Q), k, sitios)
    return dict(rodeo=rodeo, vel=vel, Q=Q, caso=nombre, k=k, estado=r["estado"],
                dist=round(r["distancia"], 2) if r["estado"] == "optimo" else None, cargadores=r.get("cargadores"))


if __name__ == "__main__":
    confs = [(1.15, 50), (1.25, 50), (1.35, 50), (1.25, 40), (1.25, 60)]
    casos = [("fijas", 3, EST), ("est_k1", 1, EST), ("est_k2", 2, EST), ("libre_k1", 1, None), ("libre_k2", 2, None), ("libre_k3", 3, None)]
    tareas = [(ro, ve, Q, n, k, s) for ro, ve in confs for Q in (20, 25) for n, k, s in casos]
    with ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("spawn")) as g:
        filas = list(g.map(uno, tareas))
    minimos = {f"{ro}|{ve}": round(cota_sin_bateria(instancia(ro, ve, 25)), 2) for ro, ve in confs}
    (AQUI / "resultados").mkdir(exist_ok=True)
    (AQUI / "resultados" / "sensibilidad_madrid.json").write_text(json.dumps(dict(filas=filas, minimo_sin_bateria=minimos), indent=1, ensure_ascii=False))
    for f in filas:
        print(f)
    print(minimos)
