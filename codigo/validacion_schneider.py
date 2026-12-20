"""Mejora B.1: validación con las instancias publicadas de Schneider, Stenger y Goeke (2014).

Origen de los datos: Mendeley Data, "E-VRPTW instances", publicado por D. Goeke (coautor),
DOI 10.17632/h3mrm5dhxw.1, copiadas sin cambios en datos/evrptw_instances/ (ver FUENTE.md).

Diseño, como en Schiffer y Walther (2017), apartado 5.2:
  - EVRP-TW y EVRP-TWPR: las estaciones de la instancia (S0 en el depósito incluida) están todas disponibles.
  - ELRP-TW y ELRP-TWPR: cualquier vértice puede tener cargador; O_UB = número de estaciones de la instancia
    (con S0) y el cargador del depósito (S0) es obligatorio.
  - N_UB: vehículos de la solución de Schneider et al. (columna vh. de la tabla 7 del artículo).
  - Objetivo (1), distancias euclídeas sin redondear, velocidad v = 1.
Uso: python validacion_schneider.py CARPETA_INSTANCIAS inst1 [inst2 ...] [--lim SEG] [--copias K] [--reforzada]
"""
import argparse, csv, json, math, time
from pathlib import Path
from elrp_twpr import resolver, rutas
from verificar import verificar

ARTICULO = {}   # (inst, variante) -> (vh, dist, st, time, gap), tabla 7
with open(Path(__file__).with_name("tabla7_articulo.csv")) as f:
    for r in csv.DictReader(f):
        ARTICULO[r["inst"], r["m"]] = r


def leer(ruta):
    lineas = [l.split() for l in Path(ruta).read_text().splitlines()]
    pts = [l for l in lineas[1:] if len(l) == 8]
    par = {}
    for l in lineas:
        t = " ".join(l)
        if "/" in t:
            par[l[0]] = float(t.split("/")[1])
    dep = next(p for p in pts if p[1] == "d")
    inst = dict(nombre=Path(ruta).stem, deposito=[float(dep[2]), float(dep[3])],
                horizonte=[float(dep[5]), float(dep[6])], Q=par["Q"], F=par["C"],
                o=par["r"], r=par["g"], v=par["v"],
                costes=dict(vehiculo=53.32, distancia=0.0508, estacion=2.47),
                clientes=[dict(id=p[0], x=float(p[2]), y=float(p[3]), p=float(p[4]), e=float(p[5]),
                               l=float(p[6]), s=float(p[7])) for p in pts if p[1] == "c"],
                estaciones=[dict(id=p[0], x=float(p[2]), y=float(p[3])) for p in pts if p[1] == "f"])
    inst["O_UB"] = len(inst["estaciones"])
    inst["cargador_obligatorio"] = ["S0"]
    return inst


def nombre_articulo(stem):          # rc105C5 -> rc105-5
    a, b = stem.split("C", 1) if not stem.startswith("c") else ("c" + stem[1:].split("C")[0], stem[1:].split("C")[1])
    return f"{a}-{b}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta"); ap.add_argument("instancias", nargs="+")
    ap.add_argument("--lim", type=float, default=600); ap.add_argument("--copias", type=int, default=2)
    ap.add_argument("--reforzada", action="store_true"); ap.add_argument("--variantes", default="EVRP-TW,EVRP-TWPR,ELRP-TW,ELRP-TWPR"); ap.add_argument("--salida", default="resultados/validacion_schneider.jsonl")
    a = ap.parse_args()
    for stem in a.instancias:
        inst = leer(Path(a.carpeta) / f"{stem}.txt")
        nom = nombre_articulo(stem)
        n_ub = int(ARTICULO[nom, "EVRP-TW"]["vh"])
        for var in a.variantes.split(","):
            t0 = time.perf_counter()
            sol = resolver(inst, var, objetivo=1, copias=a.copias, n_ub=n_ub, limite_tiempo=a.lim,
                           reforzada=a.reforzada)
            fila = dict(inst=nom, variante=var, copias=a.copias, reforzada=a.reforzada, n_ub=n_ub,
                        o_ub=inst["O_UB"], estado=sol["estado"], s=round(time.perf_counter() - t0, 1))
            if sol["arcos"]:
                err, _, inf, inst_ = verificar(inst, sol, n_ub=n_ub)
                usados = sorted({p["id"].split("'")[0] for r in inf for p in r["paradas"] if p["recarga"] > 1e-6})
                y1 = sorted({sol["nodos"][k]["id"] for k, v in sol["y"].items() if v > 0.5 and "'" not in sol["nodos"][k]["id"]})
                fila.update(dist=round(sol["valor"], 2), cota=round(sol["cota"], 2), gap=round(sol["gap"], 4),
                            vh=len(rutas(sol)), errores=err, cargan_en=usados,
                            cargadores=y1 if var.startswith("ELRP") else None,
                            rutas=["-".join(sol["nodos"][k]["id"] for k in r) for r in rutas(sol)])
            art = ARTICULO[nom, var]
            fila["articulo"] = dict(vh=int(art["vh"]), dist=float(art["dist"]), st=int(art["st"]), gap=float(art["gap"]))
            print(json.dumps(fila, ensure_ascii=False), flush=True)
            Path(a.salida).parent.mkdir(exist_ok=True)
            with open(a.salida, "a") as f:
                f.write(json.dumps(fila, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
