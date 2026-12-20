"""Comprobación rápida de las cifras principales del informe (unos 2 minutos).

Ejecuta, uno tras otro, los programas más rápidos y compara su resultado con la cifra del informe.
Los experimentos largos (días simulados, tiempos y validación completa de 10 y 15 clientes) se lanzan
aparte; los comandos están en docs/reproducir.md.

Uso, desde la carpeta codigo/:
    python ejecutar_todo.py
"""
import json
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
INSTANCIAS = "datos/evrptw_instances"


def ejecutar(*args):
    r = subprocess.run([sys.executable, *args], cwd=AQUI, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "error")
    return r.stdout


def ejemplo():
    # Solo las cuatro variantes; ejemplo_informe2.py hace además las 200 combinaciones de tecnología (unos 4 min).
    sys.path.insert(0, str(AQUI))
    from elrp_twpr import VARIANTES, cargar_instancia, resolver
    inst = cargar_instancia(AQUI / "datos/ejemplo_informe2.json")
    valores = [round(resolver(inst, v, objetivo=1, copias=1)["valor"], 2) for v in VARIANTES]
    return valores == [208.76, 206.96, 174.71, 174.71], "cuatro variantes: " + " / ".join(map(str, valores)) + " km"


def madrid():
    ejecutar("caso_madrid.py", "calcular")
    casos = json.loads((AQUI / "resultados/caso_madrid.json").read_text(encoding="utf-8"))["casos"]
    dist = {(c["Q"], c["o_ub"], c["sitios"] is None): c.get("distancia") for c in casos if c["variante"] == "ELRP-TWPR"}
    fijas, libre = dist[20, 3, False], dist[20, 3, True]
    return (fijas, libre) == (346.64, 324.98), f"80 km y tres cargadores: {fijas} frente a {libre} km"


def validacion_5():
    salida = "resultados/comprobacion_rc105.jsonl"
    (AQUI / salida).unlink(missing_ok=True)
    ejecutar("validacion_schneider.py", INSTANCIAS, "rc105C5", "--reforzada", "--salida", salida)
    filas = [json.loads(l) for l in (AQUI / salida).read_text(encoding="utf-8").splitlines() if l.strip()]
    (AQUI / salida).unlink()
    valores = [round(f["dist"], 2) for f in filas]
    return valores == [241.30, 233.77, 228.95, 227.18], "rc105-5: " + " / ".join(map(str, valores))


def rc102():
    texto = ejecutar("comprobar_rc102.py")
    return "distancia: 388.01" in texto and "82.86" in texto, "rc102-10: 388,01 frente a 407,20 del artículo"


def tabla7():
    texto = ejecutar("analisis_tabla7.py")
    return "union: 12" in texto, "recarga parcial: 12 instancias distintas"


def estaciones():
    texto = ejecutar("comprobar_st.py", INSTANCIAS)
    return "72 de 72" in texto, "columna st.: 72 de 72"


PRUEBAS = [
    ("Ejemplo de cinco clientes (4.6)", ejemplo),
    ("Caso de Madrid (4.7)", madrid),
    ("Validación con rc105-5 (4.5)", validacion_5),
    ("rc102-10 y la reducción (29) (4.5)", rc102),
    ("Resumen de la tabla 7 (4.3)", tabla7),
    ("Columna de estaciones de la tabla 7 (4.3)", estaciones),
]

if __name__ == "__main__":
    fallos = 0
    for nombre, prueba in PRUEBAS:
        t0 = time.time()
        try:
            ok, detalle = prueba()
        except Exception as e:                      # se informa y se sigue con las demás
            ok, detalle = False, f"error: {e}"
        fallos += not ok
        print(f"[{'OK' if ok else 'FALLO'}] {nombre}: {detalle} ({time.time() - t0:.0f} s)", flush=True)
    print("Todas las cifras coinciden con el informe." if not fallos else f"{fallos} comprobaciones no coinciden.")
    sys.exit(1 if fallos else 0)
