"""rc102-10 (ELRP-TWPR): la solución de 388,01 de la enumeración, fijada en el modelo compacto (6)-(24) con y sin
los arcos de una copia a su cliente (los que elimina (29)), y pasada por el verificador independiente.
Uso: python comprobar_rc102.py"""
import math
from elrp_twpr import resolver
from validacion_schneider import leer
from verificar import verificar

inst = leer("datos/evrptw_instances/rc102C10.txt")
inst["N_UB"] = 4
R = [["D0", "C92", "C54", "D1"], ["D0", "C11", "C53", "D1"], ["D0", "C57", "C49", "C26", "D1"],
     ["D0", "C44'", "C44", "C45", "C70", "D1"]]
for con_arcos in (False, True):
    sol = resolver(inst, "ELRP-TWPR", copias=1, n_ub=4, fijar=R, solo_en=["C26", "C44", "C57", "S0"],
                   arcos_copia_origen=con_arcos, limite_tiempo=60)
    print(f"arcos copia->cliente: {con_arcos}: {sol['estado']}")
    if sol["arcos"]:
        err, avisos, informe, _ = verificar(inst, sol, n_ub=4)
        print("   verificador:", "sin errores" if not err else err, "| distancia:", round(sum(r["distancia"] for r in informe), 2))
# holgura en C45 con y sin la carga en la copia (cálculo directo)
P = {"D0": (40, 50), "C44": (55, 82), "C45": (20, 82), "C70": (35, 69)}
d = lambda a, b: math.dist(P[a], P[b])
r, Q, s = 0.39, 77.75, 10
w = d("D0", "C44") + d("C44", "C45") + d("C45", "C70") + d("C70", "D0") - Q       # energía que hay que cargar
t = d("D0", "C44")
previa = max(0.0, w - s / r)
con = max(36, t + previa * r) + s + d("C44", "C45")
sin = 36 + max(s, r * w) + d("C44", "C45")
print(f"llegada a C45 (ventana hasta 83): con carga en la copia {con:.2f}, sin ella {sin:.2f}")
