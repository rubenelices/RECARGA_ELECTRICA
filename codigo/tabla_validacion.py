"""Genera la tabla de validación del informe (secciones/tabla_validacion.tex) a partir de
resultados/validacion_5.jsonl (modelo compacto, 5 clientes) y resultados/validacion_rutas*.jsonl (10 clientes).
Imprime también el resumen de coincidencias que se cita en el texto."""
import csv, glob, json, os
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)   # rutas relativas a esta carpeta

def cargar(patron):
    filas = []
    for f in sorted(glob.glob(patron)):
        filas += [json.loads(l) for l in open(f) if l.strip()]
    return filas

ART = {(r["inst"], r["m"]): r for r in csv.DictReader(open("tabla7_articulo.csv"))}
c5 = cargar("resultados/validacion_5.jsonl")
ult5 = {}
for f in c5:                                    # la última ejecución de cada par manda (las de 40 s se repitieron con 170 s)
    if f.get("dist") is not None:
        ult5[f["inst"], f["variante"]] = f
iguales = sum(abs(f["dist"] - f["articulo"]["dist"]) < 0.005 and f["estado"] == "Optimal" and not f["errores"] for f in ult5.values())
print(f"5 clientes: {len(ult5)} pares resueltos, {iguales} con el óptimo demostrado e igual al artículo")
for k, f in sorted(ult5.items()):
    if abs(f["dist"] - f["articulo"]["dist"]) >= 0.005 or f["estado"] != "Optimal":
        print("   distinto:", k, f["dist"], f["articulo"]["dist"], f["estado"])

r10 = {}
for f in cargar("resultados/validacion_rutas*.jsonl"):
    if f["inst"].endswith("-10"):
        r10[f["inst"], f["variante"]] = f
insts = sorted({i for i, _ in r10}, key=lambda s: (s[:2] != "c1" and s[:2] != "c2", s))
lin = [r"\begin{table}[htbp]", r"\centering\small",
       r"\caption{Instancias de 10 clientes de \citet{SchneiderStengerGoeke2014}, resueltas con la enumeración de rutas: distancia óptima de cada variante. Entre paréntesis, la distancia del artículo cuando difiere; en la última columna, el \textit{gap} con que el artículo terminó el ELRP-TWPR (0 si demostró el óptimo). Elaborada por el autor; valores del artículo de \citet[tabla~7]{SchifferWalther2017}.}\label{tab:validacion}",
       r"\begin{tabular}{@{}lrrrr@{}}", r"\toprule",
       r"\textbf{Instancia} & \textbf{EVRP-TW} & \textbf{EVRP-TWPR} & \textbf{ELRP-TWPR} & \textbf{\textit{Gap} art. (\%)} \\", r"\midrule"]
fmt = lambda x: f"{x:.2f}".replace(".", "{,}")
resumen = dict(iguales=0, total=0, cerradas=[])
for i in insts:
    celdas = []
    for v in ("EVRP-TW", "EVRP-TWPR", "ELRP-TWPR"):
        f = r10.get((i, v))
        if not f or f["estado"] != "optimo":
            celdas.append("--"); continue
        resumen["total"] += 1
        a = f["articulo"]["dist"]
        if abs(f["dist"] - a) < 0.005:
            resumen["iguales"] += 1; celdas.append(fmt(f["dist"]))
        else:
            celdas.append(f"{fmt(f['dist'])} ({fmt(a)})")
        if v == "ELRP-TWPR" and f["articulo"]["gap"] > 0 and f["dist"] <= a + 0.005:
            resumen["cerradas"].append((i, f["dist"], a, f["articulo"]["gap"]))
    gap = float(ART[i, "ELRP-TWPR"]["gap"])
    lin.append(f"{i} & {' & '.join(celdas)} & {fmt(gap) if gap is not None else '--'} \\\\")
lin += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
destino = Path("../secciones") if Path("../secciones").is_dir() else Path("resultados")   # en el zip, resultados/
(destino / "tabla_validacion.tex").write_text("\n".join(lin) + "\n", encoding="utf-8")
print("10 clientes:", resumen)

r15 = {}
for f in cargar("resultados/validacion_rutas*.jsonl"):
    if f["inst"].endswith("-15") and f["estado"] == "optimo":
        r15[f["inst"], f["variante"]] = f
ig15 = [k for k, f in r15.items() if abs(f["dist"] - f["articulo"]["dist"]) < 0.005]
cer15 = sorted(k for k, f in r15.items() if f["articulo"]["gap"] > 0 and abs(f["dist"] - f["articulo"]["dist"]) < 0.005)
comp = [k for k, f in list(r10.items()) + list(r15.items()) if (f.get("comprobacion_compacto") or {}).get("estado") not in ("Optimal", None)]
print(f"15 clientes: {len(r15)} casos, {len(ig15)} iguales; óptimos demostrados donde el artículo tenía gap: {cer15}")
print("comprobación en el compacto distinta de Optimal:", comp)
