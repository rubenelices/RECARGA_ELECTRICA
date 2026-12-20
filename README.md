<h1 align="center">Localización de estaciones de recarga y planificación de rutas para flotas eléctricas de reparto</h1>

<p align="center"><b>Análisis, implementación y validación del modelo ELRP-TWPR de Schiffer y Walther (2017), que decide a la vez dónde instalar los cargadores de una flota eléctrica de reparto y qué ruta hace cada furgoneta.</b></p>

<p align="center">
  <a href="docs/informe.pdf"><img src="https://img.shields.io/badge/Informe%20final-4A4F57?style=for-the-badge&logo=latex&logoColor=white" alt="Informe final"></a>
  <a href="docs/modelo.md"><img src="https://img.shields.io/badge/El%20modelo-2B5A7A?style=for-the-badge&logo=python&logoColor=white" alt="El modelo"></a>
  <a href="docs/resultados.md"><img src="https://img.shields.io/badge/Resultados-3E7A4A?style=for-the-badge&logo=checkmarx&logoColor=white" alt="Resultados"></a>
  <a href="docs/reproducir.md"><img src="https://img.shields.io/badge/Reproducirlo-8A4B2E?style=for-the-badge&logo=gnubash&logoColor=white" alt="Reproducirlo"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%20a%203.13-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/HiGHS-solucionador%20libre-5C6BC0" alt="HiGHS">
  <img src="https://img.shields.io/badge/MILP-programaci%C3%B3n%20lineal%20entera%20mixta-555555" alt="MILP">
  <img src="https://img.shields.io/badge/OpenStreetMap-caso%20de%20Madrid-7EBC6F?logo=openstreetmap&logoColor=white" alt="OpenStreetMap">
</p>

<p align="center">
  <img src="docs/img/madrid_rutas.png" width="90%" alt="Rutas óptimas del caso de Madrid con 80 km de autonomía: con las tres estaciones fijas (346,64 km) y eligiendo dónde poner tres cargadores (324,98 km)">
</p>

Proyecto final de Optimización en Redes (4.º de Ingeniería Matemática, UAX). Estudiamos el artículo

> Schiffer, M. y Walther, G. (2017). The electric location routing problem with time windows and partial recharging. *European Journal of Operational Research*, 260(3), 995-1013. https://doi.org/10.1016/j.ejor.2017.01.011

Una empresa que electrifica su flota de reparto tiene que decidir dónde pone los cargadores y qué rutas hacen sus furgonetas, y cada decisión condiciona a la otra. El ELRP-TWPR lo resuelve con un único programa lineal entero mixto, con ventanas horarias, capacidad, recarga parcial y la posibilidad de cargar en los clientes mientras se entrega. Lo hemos programado en Python con HiGHS, lo hemos validado con las instancias originales del artículo y lo hemos aplicado a un ejemplo pequeño y a un caso con doce municipios de Madrid.

El informe completo está en [`docs/informe.pdf`](docs/informe.pdf) y sus fuentes en LaTeX, en [`informe/`](informe/).

## Resultados

| Qué se comprueba | Resultado |
|---|---|
| Instancias de 5 clientes del artículo, cuatro variantes | **48 de 48** valores iguales a su tabla 7, todos con el óptimo demostrado |
| Instancias de 10 clientes | Iguales al artículo salvo **rc102-10**: encontramos **388,01** frente a sus 407,20 |
| Óptimos que el artículo dejó abiertos | Demostrados en r103-10, c202-10, rc201-10 y cuatro instancias de 15 clientes |
| Ejemplo de cinco clientes | Elegir dónde cargar baja la distancia de 206,96 a **174,71 km** (−15,6 %) |
| Madrid, 80 km de autonomía y tres cargadores | De 346,64 a **324,98 km** (−6,2 %), lo mismo que sin límite de batería |
| Madrid, 100 km de autonomía | Casi sin ahorro, salvo con un único cargador (−5,4 %) |
| Madrid, 200 días simulados | La red elegida ahorra un **4,36 %** (IC 95 %: 4,04 a 4,69) frente a las estaciones fijas |

- **Decidir dónde cargar ahorra más que la recarga parcial** en 34 de las 36 instancias del artículo y en nuestros dos casos. Con el mismo número de cargadores, el ahorro sale de poder ponerlos en clientes, donde la furgoneta carga mientras entrega.
- **La reducción (29) del artículo no siempre es válida.** En rc102-10 elimina una ruta que carga en la copia de un cliente mientras espera a que abra su ventana. Esa ruta cumple las restricciones (6)-(24) y pasa nuestro verificador.
- **Las cifras de Madrid son orientativas.** Dependen sobre todo del factor de rodeo supuesto para las carreteras, y varias redes de cargadores empatan.

El detalle de cada resultado está en [Resultados](docs/resultados.md).

## Código

| Archivo | Qué hace |
|---|---|
| [`elrp_twpr.py`](codigo/elrp_twpr.py) | Modelo compacto (6)-(24), sus variantes y la formulación reforzada |
| [`cotas.py`](codigo/cotas.py) | Cotas inferiores del número de vehículos y de estaciones |
| [`rutas_exacto.py`](codigo/rutas_exacto.py) | Segundo método exacto: enumeración de rutas y partición de conjuntos |
| [`verificar.py`](codigo/verificar.py) | Comprobación independiente de la hora, la batería y la mercancía de cada ruta |
| [`ejecutar_todo.py`](codigo/ejecutar_todo.py) | Comprobación rápida de las cifras principales del informe |
| [`ejemplo_informe2.py`](codigo/ejemplo_informe2.py) | Ejemplo de cinco clientes |
| [`caso_madrid.py`](codigo/caso_madrid.py) | Caso de los doce municipios de Madrid |
| [`validacion_schneider.py`](codigo/validacion_schneider.py), [`validacion_rutas.py`](codigo/validacion_rutas.py) | Validación con las instancias originales |

La lista completa, con el programa que genera cada cifra del informe, está en [Reproducirlo](docs/reproducir.md).

## Ponerlo en marcha

Requisitos: Python 3.10 o posterior.

```bash
pip install -r requirements.txt
cd codigo
python ejecutar_todo.py
```

En menos de dos minutos resuelve el ejemplo, el caso de Madrid, rc105-5 y rc102-10, y compara cada resultado con la cifra del informe:

```
[OK] Ejemplo de cinco clientes (4.6): cuatro variantes: 208.76 / 206.96 / 174.71 / 174.71 km (3 s)
[OK] Caso de Madrid (4.7): 80 km y tres cargadores: 346.64 frente a 324.98 km (6 s)
[OK] Validación con rc105-5 (4.5): rc105-5: 241.3 / 233.77 / 228.95 / 227.18 (73 s)
[OK] rc102-10 y la reducción (29) (4.5): rc102-10: 388,01 frente a 407,20 del artículo (0 s)
[OK] Resumen de la tabla 7 (4.3): recarga parcial: 12 instancias distintas (0 s)
[OK] Columna de estaciones de la tabla 7 (4.3): columna st.: 72 de 72 (0 s)
Todas las cifras coinciden con el informe.
```

Los experimentos largos (días simulados, tiempos y validación completa) y el programa que da cada cifra están en [Reproducirlo](docs/reproducir.md).

## Documentación

| Página | Qué contiene |
|---|---|
| [Informe final](docs/informe.pdf) | El trabajo completo: literatura, formulación, resultados, discusión y conclusiones |
| [El modelo](docs/modelo.md) | Qué decide el ELRP-TWPR, cómo está planteado y los dos métodos exactos que usamos |
| [Resultados](docs/resultados.md) | Validación con el artículo, el ejemplo, el caso de Madrid y sus limitaciones |
| [Reproducirlo](docs/reproducir.md) | Instalación, qué programa da cada cifra y estructura del repositorio |

## Datos

Las instancias de [Schneider, Stenger y Goeke (2014)](https://doi.org/10.1287/trsc.2013.0490) proceden de [Mendeley Data](https://doi.org/10.17632/h3mrm5dhxw.1) (licencia CC BY-NC 3.0) y están en [`codigo/datos/evrptw_instances/`](codigo/datos/evrptw_instances/FUENTE.md). Las coordenadas de Madrid son de OpenStreetMap (ODbL). La empresa, las demandas y los horarios del caso de Madrid son supuestos nuestros.

---

Rubén Elices Rodríguez · Optimización en Redes · Universidad Alfonso X el Sabio · curso 2026/2027
