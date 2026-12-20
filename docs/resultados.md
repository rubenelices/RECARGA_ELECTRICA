[← Volver al README](../README.md) &nbsp;|&nbsp; [El modelo](modelo.md) &nbsp;|&nbsp; [Resultados](resultados.md) &nbsp;|&nbsp; [Reproducirlo](reproducir.md)

# Resultados

Lo que hemos comprobado del artículo y lo que sale de nuestros dos casos. Las tablas completas están en el capítulo 4 del [informe](informe.pdf).

**En esta página:**

- [Validación con las instancias del artículo](#validación-con-las-instancias-del-artículo)
- [Ejemplo de cinco clientes](#ejemplo-de-cinco-clientes)
- [Caso de Madrid](#caso-de-madrid)
- [Limitaciones](#limitaciones)

---

## Validación con las instancias del artículo

Resolvemos las instancias de Schneider, Stenger y Goeke (2014) con el diseño experimental del artículo.

| Instancias | Método | Resultado |
|---|---|---|
| 12 de 5 clientes, cuatro variantes | Modelo compacto reforzado | 48 de 48 valores iguales a la tabla 7, con el óptimo demostrado |
| 12 de 10 clientes, estaciones fijas | Enumeración de rutas | 24 de 24 iguales |
| 12 de 10 clientes, ELRP-TWPR | Enumeración de rutas | Iguales salvo rc102-10 (388,01 frente a 407,20) |
| 8 de 15 clientes, estaciones fijas | Enumeración de rutas | Todas iguales |

En r103-10, c202-10 y rc201-10 el artículo agotó las dos horas con *gaps* del 9,6, el 13,1 y el 21,9 %. Demostramos que sus soluciones eran óptimas, igual que en c103-15, r102-15, rc103-15 y rc108-15.

**rc102-10.** Una de nuestras rutas llega a C44 en el minuto 35,3, antes de que abra su ventana (36). Carga en la copia de C44 mientras espera, sigue cargando durante el servicio y llega a C45 en el minuto 82,9, justo antes del cierre (83). Sin esa carga en la copia llegaría en el 83,5. La ruta cumple (6)-(24), pero usa el arco de la copia de C44 a C44, que la reducción (29) elimina. El 407,20 del artículo es, por tanto, óptimo para su formulación reforzada y no para el modelo (6)-(24). Se comprueba con [`comprobar_rc102.py`](../codigo/comprobar_rc102.py).

**Localización frente a recarga parcial.** En los datos del artículo, elegir dónde cargar ahorra más que la recarga parcial en 34 de las 36 instancias; las excepciones son c103-15 y rc105-5. Con óptimos demostrados, el ahorro típico de la localización es del 2 al 3 %. La recarga parcial mejora la distancia en 12 instancias distintas.

## Ejemplo de cinco clientes

<p align="center"><img src="img/ejemplo_informe2_rutas.png" width="80%" alt="Rutas del ejemplo con estaciones fijas y con el modelo completo"></p>

| Modelo | Distancia |
|---|---|
| EVRP-TW (estaciones fijas, recarga completa) | 208,76 km |
| EVRP-TWPR (estaciones fijas, recarga parcial) | 206,96 km |
| ELRP-TW (elige dónde, recarga completa) | 174,71 km |
| ELRP-TWPR (modelo completo) | 174,71 km |

Los cargadores pasan a dos clientes por los que ya pasan las rutas, y la carga cabe dentro de los 10 minutos de cada entrega.

## Caso de Madrid

Una empresa con depósito en Coslada reparte en doce municipios y tiene tres estaciones posibles (Las Rozas, San Sebastián de los Reyes y Pinto). Las coordenadas son reales; la demanda y los horarios, supuestos.

| Autonomía | Tres estaciones fijas | Tres cargadores donde convenga | Ahorro |
|---|---|---|---|
| 80 km | 346,64 km | 324,98 km | 6,2 % |
| 100 km | 325,18 km | 324,98 km | 0,1 % |
| 100 km, un solo cargador | 353,52 km | 334,44 km | 5,4 % |

Con 80 km, tres cargadores en Alcalá, Getafe y Collado Villalba igualan la distancia sin límite de batería. Con los costes del artículo, un cargador más solo compensa si ahorra al menos 48,6 km al día.

**Otros días.** Con 80 km hay ocho redes de tres cargadores empatadas. Elegimos una con 100 días simulados y la evaluamos con otros 200: la de Getafe, Collado Villalba y Algete ahorra un 4,36 % (IC 95 %: 4,04 a 4,69) y gana 192 de los 200 días. No se distingue de la segunda mejor.

**Sensibilidad.** Con un factor de rodeo de 1,15 el ahorro con 80 km baja al 2,3 %, y con 1,35 sube al 6,9 %. La velocidad apenas influye.

## Limitaciones

- El modelo compacto no pasa de unos 15 clientes en las instancias del artículo.
- Con tan pocas estaciones candidatas como cargadores, ni el artículo ni nuestros casos pueden medir aparte lo que vale elegir entre estaciones; el ahorro medido es el de poder cargar en clientes.
- El modelo no distingue el coste de poner un cargador en un cliente del de una estación propia.
- La carga es lineal y no hay colas en los cargadores.
