"""Mejora B.1 (segunda parte) y comprobación de B.4: las instancias de Schneider et al. (2014) resueltas con la
enumeración de rutas (rutas_exacto.py), mismo diseño que validacion_schneider.py.

Solo EVRP-TW, EVRP-TWPR y ELRP-TWPR: en el ELRP-TW, la restricción (54) obliga a llenar la batería al vehículo
que reparte a un cliente con cargador aunque no lo necesite, y la enumeración de rutas no lo impone.
La enumeración no limita el número de visitas a un mismo cargador (equivale a tener todas las copias necesarias).
Uso: python validacion_rutas.py CARPETA inst1 [inst2 ...]
"""
import json, os, sys
from pathlib import Path
from rutas_exacto import resolver_por_rutas
from elrp_twpr import resolver
from verificar import verificar
from validacion_schneider import ARTICULO, leer, nombre_articulo

carpeta, salida = Path(sys.argv[1]), Path("resultados/validacion_rutas.jsonl")
for stem in sys.argv[2:]:
    inst = leer(carpeta / f"{stem}.txt")
    nom = nombre_articulo(stem)
    inst["N_UB"] = int(ARTICULO[nom, "EVRP-TW"]["vh"])
    est = [e["id"] for e in inst["estaciones"]]
    for var, sitios, completa in (("EVRP-TW", est, True), ("EVRP-TWPR", est, False), ("ELRP-TWPR", None, False)):
        if var not in os.environ.get("VARIANTES", var):
            continue
        r = resolver_por_rutas(inst, inst["O_UB"], sitios, completa=completa, obligados=["S0"] if sitios is None else ())
        comprobacion = None
        if r["estado"] == "optimo":
            # Se fijan las rutas en el modelo compacto del artículo (6)-(24) y se pasan por el verificador:
            # si cumplen todo, la distancia es alcanzable en el modelo del artículo.
            copias = max([1] + [int(v.split("'")[1] or 1) for ruta in r["rutas"] for v in ruta if "'" in v])
            sol = resolver(inst, var, copias=copias, n_ub=inst["N_UB"], fijar=r["rutas"], limite_tiempo=120,
                           solo_en=r["cargadores"] + (["S0"] if sitios is None else []) if sitios is None else None)
            if sol["arcos"]:
                err = verificar(inst, sol, n_ub=inst["N_UB"])[0]
                comprobacion = dict(estado=sol["estado"], errores=err, copias=copias)
            else:
                comprobacion = dict(estado=sol["estado"])
        art = ARTICULO[nom, var]
        fila = dict(inst=nom, variante=var, metodo="rutas", estado=r["estado"], dist=round(r.get("distancia", float("nan")), 2),
                    s=r["tiempo_s"], vh=len(r.get("rutas", [])), comprobacion_compacto=comprobacion, cargadores=r.get("cargadores"), rutas=r.get("rutas"),
                    articulo=dict(vh=int(art["vh"]), dist=float(art["dist"]), st=int(art["st"]), gap=float(art["gap"]),
                                  time=float(art["time"])))
        print(json.dumps(fila, ensure_ascii=False), flush=True)
        salida.parent.mkdir(exist_ok=True)
        with open(salida, "a") as f:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
