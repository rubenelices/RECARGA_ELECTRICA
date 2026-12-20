[← Volver al README](../README.md) &nbsp;|&nbsp; [El modelo](modelo.md) &nbsp;|&nbsp; [Resultados](resultados.md) &nbsp;|&nbsp; [Reproducirlo](reproducir.md)

# El modelo

Qué decide el ELRP-TWPR, cómo lo plantean Schiffer y Walther y cómo lo resolvemos. La formulación completa, restricción a restricción, está en el capítulo 3 del [informe](informe.pdf).

**En esta página:**

- [Qué decide](#qué-decide)
- [Cómo está planteado](#cómo-está-planteado)
- [Las cuatro variantes](#las-cuatro-variantes)
- [Cómo lo resolvemos](#cómo-lo-resolvemos)

---

## Qué decide

El modelo toma tres decisiones a la vez:

| Variable | Tipo | Decisión |
|---|---|---|
| $y_i$ | binaria | Si se instala un cargador en el punto $i$ (una estación o un cliente) |
| $x_{ij}$ | binaria | Si alguna furgoneta va directamente de $i$ a $j$ |
| $w_i$ | continua | Cuánta energía carga en $i$ |

Otras tres variables continuas siguen la hora de llegada, la batería y la mercancía a bordo a lo largo de cada ruta. El objetivo principal es minimizar la distancia total, con un número máximo de cargadores y de furgonetas. El artículo estudia otros cuatro objetivos (vehículos, estaciones, una combinación de los dos y el coste diario total).

## Cómo está planteado

- **El depósito aparece dos veces**, como salida y como llegada, para que cada ruta sea un camino y no un ciclo.
- **Cada punto de carga tiene copias.** Las restricciones de rutas solo permiten entrar una vez en cada vértice, así que la segunda carga en el mismo sitio se hace en una copia.
- **Las variables no llevan índice de vehículo.** Cada camino del depósito de salida al de llegada es la ruta de una furgoneta.
- **Cargar en un cliente no alarga la parada** si la carga dura menos que la entrega: la parada dura el máximo de las dos.
- **La recarga parcial sale gratis.** Ninguna restricción obliga a llenar la batería, así que el modelo carga solo lo necesario.

## Las cuatro variantes

| Modelo | Elige dónde cargar | Recarga parcial | Carga en clientes |
|---|---|---|---|
| EVRP-TW | No | No | No |
| EVRP-TWPR | No | Sí | No |
| ELRP-TW | Sí | No | Sí |
| ELRP-TWPR | Sí | Sí | Sí |

Comparándolas, el artículo mide por separado lo que aporta la localización y lo que aporta la recarga parcial.

## Cómo lo resolvemos

**Modelo compacto** ([`elrp_twpr.py`](../codigo/elrp_twpr.py)). Las restricciones (6)-(24) del artículo, tal cual, con el solucionador libre HiGHS. Con la formulación reforzada (25)-(32) resuelve hasta el óptimo el caso de Madrid con doce clientes en unos 4 minutos.

**Enumeración de rutas** ([`rutas_exacto.py`](../codigo/rutas_exacto.py)). Un algoritmo de etiquetas genera todas las rutas que respetan capacidad, horarios y batería, y un modelo de partición de conjuntos elige las mejores y los cargadores. Es exacto porque solo descarta rutas dominadas y usa una cota inferior válida. Resuelve los doce clientes de Madrid en 0,12 segundos.

**Verificador** ([`verificar.py`](../codigo/verificar.py)). Reconstruye cada ruta siguiendo los arcos y simula la hora, la batería y la mercancía sin usar los valores del solucionador. Todas las soluciones del trabajo lo pasan.
