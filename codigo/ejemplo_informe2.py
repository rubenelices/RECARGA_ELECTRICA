"""Ejemplo resuelto del informe 2: las cuatro variantes del artículo sobre una instancia inventada.

Uso, desde esta carpeta:
    python ejemplo_informe2.py   -> resultados/ejemplo_informe2.json y resultados/ejemplo_informe2_rutas.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cotas import arbol_expansion_minimo, cota_vehiculos
from elrp_twpr import VARIANTES, cargar_instancia, resolver
from verificar import verificar

AQUI = Path(__file__).resolve().parent
INSTANCIA = AQUI / "datos" / "ejemplo_informe2.json"
TABLAS = FIGURAS = AQUI / "resultados"


def resumen(inst, sol, **cotas):
    errores, avisos, informe, estaciones = verificar(inst, sol, **cotas)
    return dict(variante=sol["variante"], objetivo=sol["objetivo"], estado=sol["estado"],
                valor=sol["valor"], gap=sol["gap"], tiempo_s=sol["tiempo"],
                vehiculos=len(informe), distancia=sum(r["distancia"] for r in informe),
                estaciones=estaciones, errores=errores, avisos=avisos, rutas=informe)


def imprimir(res):
    print(f"{res['variante']:10s} obj({res['objetivo']}) {res['estado']:8s} "
          f"valor={res['valor']:.2f} veh={res['vehiculos']} dist={res['distancia']:.2f} "
          f"estaciones={res['estaciones']} t={res['tiempo_s']:.1f}s")
    for r in res["rutas"]:
        paradas = ", ".join(f"{p['id']} llega {p['llegada']:.0f}' bat {p['bateria_llegada']:.2f}"
                            + (f" +{p['recarga']:.2f} kWh" if p["recarga"] > 1e-6 else "")
                            for p in r["paradas"])
        print(f"    {'-'.join(r['ruta'])}: {r['distancia']:.1f} km, {r['carga']:.0f} cajas | {paradas}")
    for a in res["avisos"]:
        print("    aviso:", a)
    if res["errores"]:
        print("    ERRORES:", res["errores"])


def dibujar(inst, soluciones, ruta_png):
    fig, ejes = plt.subplots(1, len(soluciones), figsize=(5.2 * len(soluciones), 4.6))
    colores = ["#1f6fb4", "#d1622a"]
    for ax, (titulo, sol, res) in zip(ejes, soluciones):
        nodos = sol["nodos"]
        for k, ruta in enumerate(res["rutas"]):
            ids = ruta["ruta"]
            pos = {n["id"]: (n["x"], n["y"]) for n in nodos}
            xs, ys = zip(*(pos[i] for i in ids))
            ax.plot(xs, ys, "-", color=colores[k % 2], lw=1.8, zorder=1,
                    label=f"Vehículo {k + 1}: {ruta['distancia']:.1f} km")
            for p in ruta["paradas"]:
                if p["recarga"] > 1e-6:
                    x, y = pos[p["id"]]
                    ax.annotate(f"+{p['recarga']:.1f} kWh", (x, y), xytext=(6, -12),
                                textcoords="offset points", fontsize=8, color="#0a7d55")
        ax.scatter(*inst["deposito"], marker="s", s=90, c="black", zorder=3)
        ax.annotate("Depósito", inst["deposito"], xytext=(6, 4), textcoords="offset points", fontsize=8)
        instaladas = set(res["estaciones"])
        for c in inst["clientes"]:
            borde = "#0a7d55" if c["id"] in instaladas else "white"
            ax.scatter(c["x"], c["y"], s=110, c="#3a3a3a", edgecolors=borde, linewidths=2.5, zorder=3)
            ax.annotate(c["id"], (c["x"], c["y"]), xytext=(6, 4), textcoords="offset points", fontsize=9)
        for e in inst["estaciones"]:
            usada = e["id"] in instaladas
            ax.scatter(e["x"], e["y"], marker="^", s=120, c="#0a7d55" if usada else "#bbbbbb",
                       zorder=3)
            ax.annotate(e["id"], (e["x"], e["y"]), xytext=(6, 4), textcoords="offset points", fontsize=9)
        ax.set_title(f"{titulo}\nDistancia total: {res['distancia']:.1f} km", fontsize=10)
        ax.set_aspect("equal")
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8, loc="lower center")
        ax.set_xlim(-38, 44)
        ax.set_ylim(-14, 42)
    fig.tight_layout()
    fig.savefig(ruta_png, dpi=200)


def main():
    inst = cargar_instancia(INSTANCIA)
    TABLAS.mkdir(parents=True, exist_ok=True)
    FIGURAS.mkdir(parents=True, exist_ok=True)
    resultados = {}

    print("== Cuatro variantes, objetivo (1), N_UB = 2, O_UB = 2, una copia por vértice")
    sols = {}
    for var in VARIANTES:
        sols[var] = resolver(inst, var, objetivo=1, copias=1)
        resultados[var] = resumen(inst, sols[var])
        imprimir(resultados[var])

    print("\n== Comprobación: con dos copias por vértice el óptimo no cambia")
    for var in VARIANTES:
        sol = resolver(inst, var, objetivo=1, copias=2)
        print(f"{var:10s} {sol['valor']:.2f}")

    print("\n== ELRP-TWPR, objetivo (1), variando el máximo de estaciones O_UB")
    resultados["sensibilidad_O_UB"] = []
    for o_ub in range(4):
        sol = resolver(inst, "ELRP-TWPR", objetivo=1, o_ub=o_ub)
        if not sol["arcos"]:
            print(f"O_UB={o_ub}: {sol['estado']}")
            resultados["sensibilidad_O_UB"].append(dict(O_UB=o_ub, estado=sol["estado"]))
            continue
        res = resumen(inst, sol, o_ub=o_ub)
        print(f"O_UB={o_ub}: dist={res['distancia']:.2f} estaciones={res['estaciones']}")
        resultados["sensibilidad_O_UB"].append(dict(O_UB=o_ub, **res))

    print("\n== Cotas inferiores de vehículos (sección 3.3.3)")
    n_lb, cotas = cota_vehiculos(inst)
    t_mst, aristas = arbol_expansion_minimo(inst)
    print(f"N_LB = {n_lb}  {cotas}; árbol de expansión mínimo: {t_mst:.1f} min")
    print("    aristas:", [(a, b, round(p, 1)) for a, b, p in aristas])
    resultados["cotas"] = dict(N_LB=n_lb, **cotas, t_min_dur=t_mst, aristas_mst=aristas)

    print("\n== Efecto de la cota (31) con los objetivos (2) y (5); límite de 90 s")
    resultados["efecto_cota"] = []
    for obj in (2, 5):
        for lb in (0, n_lb):
            sol = resolver(inst, "ELRP-TWPR", objetivo=obj, o_ub=7, n_ub=3, n_lb=lb, limite_tiempo=90)
            fila = dict(objetivo=obj, N_LB=lb, estado=sol["estado"], valor=sol["valor"],
                        cota=sol["cota"], gap=sol["gap"], tiempo_s=sol["tiempo"])
            print(fila)
            resultados["efecto_cota"].append(fila)

    print("\n== ELRP-TWPR con distintos objetivos (O_UB = 7, N_UB = 3, N_LB reforzada)")
    resultados["objetivos"] = []
    for obj in (1, 2, 3, 5):
        sol = resolver(inst, "ELRP-TWPR", objetivo=obj, o_ub=7, n_ub=3, n_lb=n_lb, limite_tiempo=300)
        res = resumen(inst, sol, o_ub=7, n_ub=3)
        c = inst["costes"]
        res["coste_diario"] = (c["vehiculo"] * res["vehiculos"] + c["distancia"] * res["distancia"]
                               + c["estacion"] * len(res["estaciones"]))
        imprimir(res)
        print(f"    coste diario recalculado: {res['coste_diario']:.2f} €")
        resultados["objetivos"].append(res)

    (TABLAS / "ejemplo_informe2.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    dibujar(inst, [("EVRP-TW (estaciones fijas, recarga completa)", sols["EVRP-TW"], resultados["EVRP-TW"]),
                   ("ELRP-TWPR (localización conjunta, recarga parcial)", sols["ELRP-TWPR"],
                    resultados["ELRP-TWPR"])],
            FIGURAS / "ejemplo_informe2_rutas.png")


if __name__ == "__main__":
    main()
