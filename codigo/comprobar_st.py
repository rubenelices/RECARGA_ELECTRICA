"""A.3: compara la columna st. de la tabla 7 del artículo con el número de estaciones de cada instancia
(incluida S0, la del depósito). Uso: python comprobar_st.py CARPETA_INSTANCIAS"""
import glob, os, sys
from validacion_schneider import ARTICULO, leer, nombre_articulo
filas = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*C*.txt"))):
    n = nombre_articulo(os.path.basename(f)[:-4])
    k = len(leer(f)["estaciones"])
    filas.append((n, k, [int(ARTICULO[n, m]["st"]) for m in ("EVRP-TW", "EVRP-TWPR", "ELRP-TW", "ELRP-TWPR")]))
elrp = [x == k for _, k, a in filas for x in a[2:]]
print(f"instancias: {len(filas)}; st. de los ELRP igual al número de estaciones con S0: {sum(elrp)} de {len(elrp)}")
print(f"st. de los EVRP: menor que ese número en {sum(x < k for _, k, a in filas for x in a[:2])} de {2*len(filas)}")
