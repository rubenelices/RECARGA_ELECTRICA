"""Caso de la Comunidad de Madrid (apartado 4.6 del informe final): 12 clientes y 3 estaciones.

Los municipios son reales y sus coordenadas salen de OpenStreetMap (consulta del 19 de diciembre de 2026).
La empresa, las demandas, los horarios y los datos de las furgonetas son supuestos nuestros.

Cada caso se resuelve con rutas_exacto.py. Después se fijan esas rutas en el modelo del artículo, (6)-(24), para
comprobar que cumplen todas las restricciones y dan la misma distancia, y se pasan por el verificador independiente.

Uso, desde esta carpeta (versión corregida: datos en datos/, resultados en resultados/):
    python caso_madrid.py datos       # escribe la instancia en datos/caso_madrid.json
    python caso_madrid.py calcular    # autonomías, número de cargadores y costes (menos de un minuto)
    python caso_madrid.py dias        # 200 días con otras demandas y horarios
    python caso_madrid.py redes       # todas las redes de hasta 3 cargadores, para el simulador de la web
    python caso_madrid.py tiempos     # modelo compacto frente a enumerar rutas (unos 17 minutos)
"""
import copy
import itertools
import json
import math
import multiprocessing
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from cotas import cota_bin_packing
from elrp_twpr import cargar_instancia, resolver
from verificar import verificar
from rutas_exacto import cota_sin_bateria, redes_optimas, resolver_por_rutas

AQUI = Path(__file__).resolve().parent
INSTANCIA = AQUI / "datos" / "caso_madrid.json"     # copia de 04_Datos/Procesados/caso_madrid.json
TABLAS = AQUI / "resultados"
ESTACIONES_ID = ["E1", "E2", "E3"]

RODEO = 1.25        # la carretera se supone un 25 % más larga que la línea recta
DEPOSITO = ("Coslada", 40.42380, -3.55529)
# id, municipio, latitud, longitud, demanda (cajas), ventana (minutos desde las 8:00)
CLIENTES = [
    ("M1", "Alcalá de Henares", 40.48195, -3.36398, 30, 0, 480),
    ("M2", "Getafe", 40.30706, -3.73318, 25, 0, 480),
    ("M3", "Móstoles", 40.32385, -3.86492, 30, 0, 210),
    ("M4", "Alcobendas", 40.54001, -3.63585, 25, 0, 480),
    ("M5", "Pozuelo de Alarcón", 40.43465, -3.81483, 20, 0, 240),
    ("M6", "Arganda del Rey", 40.30079, -3.43816, 30, 120, 480),
    ("M7", "Tres Cantos", 40.60124, -3.70385, 20, 0, 480),
    ("M8", "Collado Villalba", 40.64835, -3.98198, 25, 60, 300),
    ("M9", "Parla", 40.23740, -3.77189, 25, 0, 480),
    ("M10", "Colmenar Viejo", 40.66206, -3.74921, 20, 0, 480),
    ("M11", "Boadilla del Monte", 40.40535, -3.87647, 20, 180, 480),
    ("M12", "Algete", 40.59613, -3.49745, 15, 0, 150),
]
ESTACIONES = [                       # una por corredor: A-6, A-1 y A-4
    ("E1", "Las Rozas", 40.49331, -3.87584),
    ("E2", "San Sebastián de los Reyes", 40.54737, -3.62606),
    ("E3", "Pinto", 40.24099, -3.70051),
]


def resumen(inst, sol, o_ub):
    if not sol["arcos"]:
        return dict(estado="infactible" if "nfeasible" in sol["estado"] else sol["estado"])
    errores, _, informe, instaladas = verificar(inst, sol, o_ub=o_ub)
    usadas = sorted({p["id"].split("'")[0] for r in informe for p in r["paradas"] if p["recarga"] > 1e-6})
    return dict(
        estado="optimo" if sol["estado"] == "Optimal" else sol["estado"],
        gap=round(sol["gap"], 4), distancia=round(sum(r["distancia"] for r in informe), 2),
        instaladas=instaladas, usadas=usadas, errores=errores,
        rutas=[dict(distancia=round(r["distancia"], 2), carga=r["carga"], paradas=[
            dict(id=p["id"].split("'")[0], llegada=round(p["llegada"], 1), inicio=round(p["inicio"], 1),
                 bateria=round(p["bateria_llegada"], 2), recarga=round(p["recarga"], 2),
                 salida=round(p["salida"], 1)) for p in r["paradas"]]) for r in informe])


def plano(lat, lon):
    """Coordenadas en km respecto al depósito, ya con el factor de rodeo."""
    _, lat0, lon0 = DEPOSITO
    x = (lon - lon0) * 111.32 * math.cos(math.radians(lat0)) * RODEO
    y = (lat - lat0) * 110.57 * RODEO
    return round(x, 2), round(y, 2)


def escribir_datos():
    def punto(lat, lon):
        x, y = plano(lat, lon)
        return dict(lat=lat, lon=lon, x=x, y=y)
    inst = dict(
        nombre="Caso de la Comunidad de Madrid (municipios reales; empresa, demandas y horarios supuestos)",
        unidades="distancias en km con un factor de rodeo de 1,25; tiempos en minutos desde las 8:00; energía en kWh",
        fuente_coordenadas="OpenStreetMap (Nominatim), 19 de diciembre de 2026, licencia ODbL",
        deposito_nombre=DEPOSITO[0], deposito_latlon=DEPOSITO[1:], deposito=[0, 0], horizonte=[0, 480],
        velocidad_kmh=50, consumo_kWh_km=0.25, potencia_cargador_kW=40, Q=25, F=100, N_UB=3, O_UB=3,
        costes=dict(vehiculo=53.32, distancia=0.0508, estacion=2.47),
        clientes=[dict(id=i, nombre=n, **punto(a, b), p=p, s=15, e=e, l=l) for i, n, a, b, p, e, l in CLIENTES],
        estaciones=[dict(id=i, nombre=n, **punto(a, b)) for i, n, a, b in ESTACIONES])
    INSTANCIA.write_text(json.dumps(inst, ensure_ascii=False, indent=1), encoding="utf-8")


def guardar(nombre, datos):
    TABLAS.mkdir(parents=True, exist_ok=True)
    (TABLAS / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


def caso(inst, variante="ELRP-TWPR", o_ub=3, sitios=None):
    """Óptimo de un caso, comprobado con el modelo del artículo y con el verificador."""
    if variante.startswith("EVRP"):
        sitios, o_ub = ESTACIONES_ID, 3
    r = resolver_por_rutas(inst, o_ub, sitios, completa=not variante.endswith("PR"))
    fila = dict(Q=inst["Q"], variante=variante, o_ub=o_ub, sitios=sitios, estado=r["estado"], tiempo_s=r["tiempo_s"],
                etiquetas=r["etiquetas"])
    if r["estado"] != "optimo":
        return fila
    copias = max([1] + [int(v.split("'")[1] or 1) for ruta in r["rutas"] for v in ruta if "'" in v])
    sol = resolver(inst, variante, o_ub=o_ub, solo_en=r["cargadores"] if variante.startswith("ELRP") else None,
                   copias=copias, fijar=r["rutas"])
    c = resumen(inst, sol, o_ub)
    assert c["estado"] == "optimo" and not c["errores"], (fila, c)
    assert abs(c["distancia"] - r["distancia"]) < 0.01, (fila, c["distancia"], r["distancia"])
    k, coste = len(r["cargadores"]), inst["costes"]
    fila.update(distancia=c["distancia"], cargadores=r["cargadores"], rutas=c["rutas"],
                coste=round(coste["vehiculo"] * len(c["rutas"]) + coste["distancia"] * c["distancia"]
                            + coste["estacion"] * k, 2))
    return fila


def calcular():
    base = cargar_instancia(INSTANCIA)
    casos = []
    for Q in (17.5, 20, 25, 30, 40):                        # 70, 80, 100, 120 y 160 km de autonomía
        casos += [(Q, "EVRP-TW", 3, None), (Q, "EVRP-TWPR", 3, None)]
        casos += [(Q, "ELRP-TWPR", k, ESTACIONES_ID) for k in (1, 2, 3)]
        casos += [(Q, "ELRP-TW", k, None) for k in (1, 2, 3)]
        casos += [(Q, "ELRP-TWPR", k, None) for k in range(5)]
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("spawn")) as grupo:
        filas = list(grupo.map(caso, [{**base, "Q": Q} for Q, *_ in casos], *list(zip(*casos))[1:]))
    for f in filas:
        print(f"{f['Q'] / 0.25:>4.0f} km {f['variante']:10} K={f['o_ub']} {'solo estaciones' if f['sitios'] else '':16}"
              f"{f['estado']:11}{f.get('distancia', ''):>8} km {f.get('coste', ''):>7} €  {f.get('cargadores', '')}")
    minimo = cota_sin_bateria(base)
    print(f"Distancia mínima sin batería ni horarios: {minimo:.2f} km")
    guardar("caso_madrid.json", dict(minimo_sin_bateria=round(minimo, 2), casos=filas))


def dia(args):
    """Un día con otras demandas y horarios: distancia con cada red de cargadores ya instalada."""
    semilla, Q, redes = args
    inst, azar = copy.deepcopy(cargar_instancia(INSTANCIA)), random.Random(semilla)
    inst["Q"] = Q
    base = [c["p"] for c in inst["clientes"]]
    while True:                                             # que la mercancía quepa en tres furgonetas
        for c, p in zip(inst["clientes"], base):
            c["p"] = round(p * azar.uniform(0.8, 1.2))
        if sum(c["p"] for c in inst["clientes"]) <= 300 and cota_bin_packing(inst) == 3:
            break
    for c in inst["clientes"]:
        c["e"], c["l"] = 0, 480
    for c in azar.sample(inst["clientes"], 5):              # cinco clientes con una franja de cuatro horas
        c["e"] = azar.randrange(0, 241, 30)
        c["l"] = c["e"] + 240
    return {n: resolver_por_rutas(inst, 3, sitios).get("distancia") for n, sitios in redes.items()}


def dias(n=200):
    """Las redes que empatan como óptimas el día base, frente a las tres estaciones, en n días distintos."""
    base, salida = cargar_instancia(INSTANCIA), {}
    for Q in (20, 25):
        optimas = {"+".join(r): r for r in redes_optimas({**base, "Q": Q}, 3)}
        redes = {"estaciones": ESTACIONES_ID, "cada_dia": None, **optimas}
        with ProcessPoolExecutor(mp_context=multiprocessing.get_context("spawn")) as grupo:
            filas = list(grupo.map(dia, [(2026 + i, Q, redes) for i in range(n)]))
        tabla = []
        for nombre in optimas:
            pares = [(f[nombre], f["estaciones"]) for f in filas if f[nombre] and f["estaciones"]]
            ahorro = sorted(100 * (1 - a / b) for a, b in pares)
            tabla.append(dict(red=nombre, dias_sin_solucion=n - len(pares), media_km=round(sum(a for a, _ in pares) / len(pares), 2),
                              ahorro_medio=round(sum(ahorro) / len(ahorro), 2), ahorro_min=round(ahorro[0], 2),
                              ahorro_max=round(ahorro[-1], 2), dias_mejor=sum(a > 0.01 for a in ahorro),
                              dias_peor=sum(a < -0.01 for a in ahorro)))
        tabla.sort(key=lambda t: -t["ahorro_medio"])
        media = {k: round(sum(f[k] for f in filas if f[k]) / sum(1 for f in filas if f[k]), 2) for k in ("estaciones", "cada_dia")}
        salida[Q] = dict(dias=n, media_km=media, redes=tabla)
        print(f"{Q / 0.25:.0f} km de autonomía. Media: {media}. Redes empatadas: {len(tabla)}", flush=True)
        for t in tabla:
            print("   ", t, flush=True)
    guardar("caso_madrid_dias.json", salida)


def red(args):
    Q, sitios = args
    f = caso({**cargar_instancia(INSTANCIA), "Q": Q}, "ELRP-TWPR", 3, list(sitios))
    if f["estado"] != "optimo":
        return Q, sitios, None
    return Q, sitios, dict(km=f["distancia"], rutas=[[r["distancia"], [
        [p["id"], p["recarga"], round(p["salida"] - p["inicio"], 1)] for p in r["paradas"] if p["id"] != "D1"]]
        for r in f["rutas"]])


def redes():
    """Óptimo con cada red posible de hasta tres cargadores (576) y cada autonomía. Las soluciones repetidas, una vez."""
    ids = [c[0] for c in CLIENTES] + ESTACIONES_ID
    casos = [(Q, s) for Q in (17.5, 20, 25, 30, 40) for k in range(4) for s in itertools.combinations(ids, k)]
    soluciones, indice, tabla = [], {}, {}
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("spawn")) as grupo:
        for n, (Q, sitios, sol) in enumerate(grupo.map(red, casos, chunksize=8), 1):
            clave = json.dumps(sol)
            if sol and clave not in indice:
                indice[clave] = len(soluciones)
                soluciones.append(sol)
            tabla[f"{Q}|{'+'.join(sitios)}"] = indice[clave] if sol else -1
            if n % 200 == 0:
                print(n, "de", len(casos), len(soluciones), flush=True)
    guardar("caso_madrid_redes.json", dict(soluciones=soluciones, redes=tabla))


def tiempos():
    """De uno en uno, para que los tiempos sean comparables. Dos cargadores como mucho y límite de 15 minutos."""
    salida = []
    for n in (6, 8, 10, 12):
        inst = copy.deepcopy(cargar_instancia(INSTANCIA))
        inst["clientes"] = inst["clientes"][:n]
        inst["N_UB"] = m = cota_bin_packing(inst)
        r = resolver_por_rutas(inst, 2)
        sol = resolver(inst, "ELRP-TWPR", o_ub=2, n_lb=m, limite_tiempo=900)
        salida.append(dict(n=n, furgonetas=m, rutas_km=round(r["distancia"], 2), rutas_s=r["tiempo_s"],
                           compacto_estado=sol["estado"], compacto_km=round(sol["valor"], 2) if sol["arcos"] else None,
                           compacto_gap=round(sol["gap"], 4) if sol["arcos"] else None,
                           compacto_s=round(sol["tiempo"], 1)))
        print(salida[-1], flush=True)
        guardar("caso_madrid_tiempos.json", salida)


if __name__ == "__main__":
    {"datos": escribir_datos, "calcular": calcular, "dias": dias, "redes": redes, "tiempos": tiempos}[sys.argv[1]]()
