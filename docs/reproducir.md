[← Volver al README](../README.md) &nbsp;|&nbsp; [El modelo](modelo.md) &nbsp;|&nbsp; [Resultados](resultados.md) &nbsp;|&nbsp; [Reproducirlo](reproducir.md)

# Reproducirlo

Instalación, qué programa genera cada cifra del informe y estructura del repositorio.

**En esta página:**

- [Instalación](#instalación)
- [Qué programa da cada cifra](#qué-programa-da-cada-cifra)
- [Estructura del repositorio](#estructura-del-repositorio)

---

## Instalación

Requisitos: Python 3.10 o posterior (probado con 3.13).

```bash
pip install -r requirements.txt
cd codigo
```

Todos los programas se ejecutan desde la carpeta `codigo/` y escriben en `codigo/resultados/`. Los resultados del informe ya están en esa carpeta, así que no hace falta recalcularlos para consultarlos.

**Comprobación rápida.** `python ejecutar_todo.py` lanza los experimentos más rápidos (el ejemplo, Madrid, rc105-5, rc102-10 y el análisis de la tabla 7) y compara cada resultado con la cifra del informe. Tarda menos de dos minutos.

## Qué programa da cada cifra

| Apartado del informe | Comando | Tiempo aproximado |
|---|---|---|
| 4.3, resumen de la tabla 7 | `python analisis_tabla7.py` | segundos |
| 4.3, columna de estaciones | `python comprobar_st.py datos/evrptw_instances` | segundos |
| 4.5, validación con 5 clientes | `python validacion_schneider.py datos/evrptw_instances c101C5 c103C5 ... --reforzada` | 3 min |
| 4.5, validación con 10 y 15 clientes | `python validacion_rutas.py datos/evrptw_instances c101C10 ...` | de minutos a una hora por instancia |
| 4.5, tabla de validación | `python tabla_validacion.py` | segundos |
| 4.5, rc102-10 | `python comprobar_rc102.py` | segundos |
| 4.6, ejemplo de cinco clientes | `python ejemplo_informe2.py` | segundos |
| 4.7, caso de Madrid | `python caso_madrid.py calcular` | 1 a 2 min |
| 4.7.1, tiempos de los dos métodos | `python tiempos_reforzada.py` | 20 min |
| 4.7.5, sensibilidad | `python sensibilidad_madrid.py` | 2 min |
| 4.7.6, otros días | `python dias_validacion.py 20` y `python dias_validacion.py 25`, después `python resumen_dias.py` | 7 min |

Los tiempos son de un equipo de dos núcleos. `validacion_rutas.py` acepta la variable de entorno `VARIANTES` (por ejemplo, `VARIANTES=EVRP-TWPR`) para resolver solo algunas variantes.

## Estructura del repositorio

```
RECARGA_ELECTRICA/
├── README.md
├── requirements.txt
├── codigo/
│   ├── elrp_twpr.py            modelo compacto, variantes y formulación reforzada
│   ├── cotas.py                cotas de vehículos y estaciones
│   ├── rutas_exacto.py         enumeración de rutas y partición de conjuntos
│   ├── verificar.py            comprobación independiente de las rutas
│   ├── ejecutar_todo.py        comprobación rápida de las cifras del informe
│   ├── ...                     programas de cada experimento (tabla de arriba)
│   ├── tabla7_articulo.csv     tabla 7 de Schiffer y Walther (2017), transcrita
│   ├── datos/
│   │   ├── caso_madrid.json
│   │   ├── ejemplo_informe2.json
│   │   └── evrptw_instances/   36 instancias de Schneider et al. (2014)
│   └── resultados/             resultados usados en el informe
├── docs/
│   ├── informe.pdf
│   ├── modelo.md, resultados.md, reproducir.md
│   └── img/
└── informe/                    fuentes LaTeX del informe
```

Para compilar el informe: `cd informe` y `tectonic main.tex` (o `pdflatex` y `bibtex` en Overleaf).
