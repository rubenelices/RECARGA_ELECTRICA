"""Apartado 4.7 (días): resume resultados/dias_validacion_{20,25}.json.
Elige la red con los días de selección y la evalúa con los de evaluación: ahorro medio frente a las tres
estaciones con IC 95 % (t, pareado por día), días ganados y perdidos, peor día, y comparación de la red elegida
con cada una de las demás (prueba t pareada con corrección de Holm). Necesita numpy y scipy.
Uso: python resumen_dias.py  -> resultados/dias_validacion_resumen.json"""
import json
from pathlib import Path
import numpy as np
from scipy import stats

AQUI = Path(__file__).resolve().parent
res = {}
for Q in ("20", "25"):
    d = json.loads((AQUI / "resultados" / f"dias_validacion_{Q}.json").read_text())
    redes = [r for r in d["redes"] if r != "estaciones"]
    M = lambda sem: {r: np.array([d["distancias"][str(s)][r] for s in sem], float) for r in d["redes"]}
    S, E = M(d["seleccion"]), M(d["evaluacion"])
    sel = {r: 100 * np.mean(1 - S[r] / S["estaciones"]) for r in redes}
    elegida = max(sel, key=sel.get)
    t = stats.t.ppf(0.975, len(d["evaluacion"]) - 1)
    filas = []
    for r in redes:
        a = 100 * (1 - E[r] / E["estaciones"])
        m, se = a.mean(), a.std(ddof=1) / np.sqrt(len(a))
        filas.append(dict(red=r, ahorro_sel=round(sel[r], 2), ahorro_eval=round(m, 2), ic95=[round(m - t * se, 2), round(m + t * se, 2)],
                          km_eval=round(E[r].mean(), 2), gana=int((a > 0.01).sum()), pierde=int((a < -0.01).sum()), peor=round(a.min(), 2)))
    filas.sort(key=lambda f: -f["ahorro_eval"])
    comp = []
    for r in redes:
        if r == elegida:
            continue
        dif = E[r] - E[elegida]
        se = dif.std(ddof=1) / np.sqrt(len(dif))
        comp.append(dict(red=r, dif_km=round(dif.mean(), 2), ic95=[round(dif.mean() - t * se, 2), round(dif.mean() + t * se, 2)],
                         p=float(stats.ttest_rel(E[r], E[elegida]).pvalue)))
    orden, acc = np.argsort([c["p"] for c in comp]), 0.0
    for rango, i in enumerate(orden):                       # Holm
        acc = max(acc, min(1.0, (len(comp) - rango) * comp[i]["p"]))
        comp[i]["p_holm"] = round(acc, 4)
    for c in comp:
        c["p"] = round(c["p"], 4)
    rho = stats.spearmanr([sel[r] for r in redes], [next(f["ahorro_eval"] for f in filas if f["red"] == r) for r in redes])
    res[Q] = dict(elegida=elegida, km_estaciones_eval=round(E["estaciones"].mean(), 2), spearman=round(float(rho.statistic), 3),
                  redes=filas, comparacion=sorted(comp, key=lambda c: c["dif_km"]))
    print(json.dumps(res[Q], ensure_ascii=False, indent=1))
(AQUI / "resultados" / "dias_validacion_resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
