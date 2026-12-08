# Comparación de criterios de acogida

## T87. Definición

La referencia de 300 m mantiene el límite geométrico inclusivo por extremo y la
red accesible de T86. Se añaden los criterios de [movilidad/criterios.yaml](../movilidad/criterios.yaml).

| Criterio | Condición de acogida | Justificación |
|---|---|---|
| 400 m | Distancia geométrica inferior a 400 m en ambos extremos | Escenario de comparación. Amplía el radio de referencia en un tercio y coincide con el extremo superior del contraste previo de radios de T29. |
| 500 m | Distancia geométrica inferior a 500 m en ambos extremos | Escenario de comparación. Amplía el radio de referencia en dos tercios para medir cuánto servicio adicional se obtiene al exigir más recorrido a pie. |
| 2,5 veces | Al menos un par de estaciones abiertas cumple el límite estricto sobre la longitud completa de acceso, desplazamiento y salida | Escenario de comparación. El suplemento permitido es proporcional a la distancia observada. Un viaje corto tiene una tolerancia absoluta menor que uno largo. |

Para estimar un tramo a pie se multiplica su distancia geodésica por el
`factor_rodeo = 1,329` fijado en T15. Se usa el mismo factor para comparar los
tres radios y para sumar los tramos a pie del recorrido relativo. Los radios
siguen siendo geométricos. T29 midió también rutas sobre dos sectores de un
grafo peatonal. El factor es una aproximación común para todo febrero y
segmentos sin ruta medida. La longitud en patinete entre estaciones se aproxima
con la geodésica. Los tres umbrales alternativos son escenarios del estudio.
[Rodeo de T15](conclusiones_eda.md#t15-recorridos-y-radios-de-acceso-alejandro) ·
[Validación local de T29](conclusiones_eda.md#t29-cuánto-acceso-se-pierde-al-caminar)

Para un viaje de distancia observada D, el par de estaciones i y j es válido
si `1,329 × d(origen,i) + d(i,j) + 1,329 × d(j,destino) < 2,5 × D`. Esto
también admite i = j cuando ambos accesos a pie cumplen la condición. La función
de cobertura cuenta cada viaje una sola vez cuando al menos un par válido está
abierto. Se pueden descartar pares si cualquiera de sus tramos ya agota el
presupuesto. La contribución de una estación nueva depende de qué otras están
abiertas. T91 calcula la condición para todos los pares potencialmente válidos
de cada red ensayada. Para T88, la selección por el criterio relativo debe
contar los pares mediante la apertura de sus dos estaciones, o medir de nuevo
esta condición en cada red candidata de una búsqueda heurística.

## T91. Barrido del número de estaciones

Se usan los 23 370 viajes elegibles de febrero y 16 tamaños por criterio.
Los cuatro criterios comparten los emplazamientos de cada tamaño. Para pasar
de 128 a 60 estaciones, se retira cada vez la que deja fuera a menos viajes
con el radio de referencia. Para pasar de 128 a 200 se añaden candidatos H3 11
con ganancia de cobertura a 300 m, con un peso adicional por los extremos
que ganan acceso. Se verifica la separación de 375 m. Los puntos añadidos
se revisarán para accesibilidad en T88.

El diseño provisional usa el menor cuantil diario de T32 que permite atender
al menos el 95 % de los viajes cubiertos, con hasta 100 movimientos por noche.
En el punto de 300 m y 128 estaciones se usa el reparto archivado de 400
patinetes y 978 anclajes. En los demás puntos el cuantil vuelve a calcular
stock y anclajes. El ajuste marginal y la reducción de flota quedan para T89.
Los kWh/día se estiman con los kilómetros observados de los viajes atendidos
y 13,5 Wh/km del Modelo A. Se expresan en batería antes de pérdidas del cargador.

### Comparación sobre los 128 emplazamientos de T86

| Criterio | Viajes cubiertos | Viajes atendidos | Patinetes | Anclajes | kWh/día | P90 a pie en origen / destino |
|---|---:|---:|---:|---:|---:|---:|
| 300 m, reparto archivado | 84,38 % | 18 861 | 400 | 978 | 18,58 | 363 / 362 m |
| 400 m | 90,95 % | 20 340 | 385 | 780 | 20,07 | 373 / 380 m |
| 500 m | 93,77 % | 21 036 | 322 | 644 | 20,78 | 388 / 406 m |
| 2,5 veces | 97,12 % | 22 427 | 231 | 460 | 23,23 | 568 / 629 m |

El simulador comprueba el par usado incluso cuando desvía una recogida o una
devolución. En el criterio relativo, el 17,77 % de los viajes atendidos en la
red de 128 sale y vuelve a la misma estación, frente al 14,10 % de la referencia.
La proporción forma parte del resultado porque la fórmula permite ese caso.

### Lectura de las curvas

- De 60 a 120 estaciones, los atendidos suben de 11 069 a 18 485 a 300 m,
  de 12 013 a 19 475 a 400 m, de 12 881 a 20 471 a 500 m y de 19 061 a
  22 361 con el criterio relativo.
- De 160 a 200 estaciones, el beneficio cae a 903, 529, 229 y 83 viajes
  atendidos adicionales, respectivamente. Con 500 m, el cuantil elegido
  cambia de 0,70 a 0,60 al pasar de 170 a 180 estaciones. Por eso descienden
  momentáneamente la flota, las plazas y el recuento atendido, aun cuando
  la cobertura sigue subiendo.
- En las redes comunes ensayadas, el primer punto con al menos el 84 % de
  cobertura completa es 128 estaciones a 300 m, 120 a 400 m, 110 a 500 m y
  70 con el criterio relativo. Son resultados del barrido. T88 calcula
  el tamaño y revisar los emplazamientos para cada criterio.
- Con 400 m y 128 emplazamientos se atienden 1 479 viajes más que en la
  referencia y el P90 estimado a pie en origen aumenta unos 11 m. A 500 m
  se recuperan 696 viajes adicionales sobre 400 m, con mayor distancia a pie.
  Con 60 estaciones, el criterio relativo atiende más viajes que la
  referencia archivada de 128 y el P90 en origen llega a 1,75 km. Conviene
  contrastar los radios de 400 y 500 m con acceso por calles y tratar el
  criterio relativo como una sensibilidad a recorridos de acceso largos.

[Curvas de los cuatro criterios](../resultados/figuras/movilidad/T91_comparacion.pdf) ·
[300 m](../resultados/tablas/movilidad/T91_barrido_r300.csv) ·
[400 m](../resultados/tablas/movilidad/T91_barrido_r400.csv) ·
[500 m](../resultados/tablas/movilidad/T91_barrido_r500.csv) ·
[2,5 veces](../resultados/tablas/movilidad/T91_barrido_x25.csv)

Para reproducir el barrido desde la raíz en PowerShell:

```powershell
$env:PYTHONPATH = ".;movilidad"
$env:PYTHONIOENCODING = "utf-8"
.venv/Scripts/python.exe movilidad/barrido_acogida.py
```

## T88. Redes de diseño

Se parte del catálogo de extremos observados en H3 11. Cada candidato se
ajusta a un punto de la cartografía local filtrada de T86 (aparcamiento,
tramo peatonal o calle). Se descartan desplazamientos superiores a 150 m
y posiciones duplicadas. El catálogo conserva el punto original, su
desplazamiento, el tipo de vía y la parada más próxima. Es una propuesta
cartográfica, pendiente de verificar sobre el terreno.

Para 400 y 500 m se abre por ganancia de cobertura, con separación de
375 m, hasta el 84 % de viajes completos y el 90 % de extremos. Se retiran
las estaciones que se pueden quitar manteniendo los dos objetivos.
Para 2,5 veces, se parte de la red accesible de 400 m y se prueba retirar
cada estación contando exactamente los pares válidos que quedarían.
Se retira la de menor pérdida mientras se mantiene el 84 %. Los tamaños
son factibles de este procedimiento heurístico. El criterio relativo
carece de un radio fijo al que aplicar el objetivo de extremos.

| Criterio | Estaciones | Cobertura completa | Extremos en radio | Separación efectiva mínima |
|---|---:|---:|---:|---:|
| 400 m | 86 | 84,04 % | 90,79 % | 377,26 m |
| 500 m | 59 | 84,32 % | 91,22 % | 425,64 m |
| 2,5 veces | 16 | 84,21 % | — | 927,76 m |

El P90 geométrico hasta la estación más cercana en la red relativa es de
1 210 m sobre todos los extremos. La acogida relativa y el acceso absoluto
se interpretan conjuntamente.

[Red de 400 m](../resultados/tablas/movilidad/T88_red_r400.csv) ·
[Red de 500 m](../resultados/tablas/movilidad/T88_red_r500.csv) ·
[Red relativa](../resultados/tablas/movilidad/T88_red_x25.csv)

## T89. Capacidad y operación

Se ensayan los cuantiles de T32, se reduce la flota hasta el primer
incumplimiento del 95 % de servicio sobre viajes cubiertos y se repite
la reducción tras hasta seis traslados marginales de recursos.
La asignación respeta las parejas válidas de cada viaje. Cada salida
reserva plaza en destino y el rebalanceo de referencia permite
hasta 100 traslados a las 04:00.

| Criterio | Patinetes | Anclajes | Atendidos | Fuera de cobertura | Sin patinete | Sin anclaje |
|---|---:|---:|---:|---:|---:|---:|
| 400 m | 271 | 674 | 18 669 | 3 731 | 821 | 149 |
| 500 m | 220 | 490 | 18 721 | 3 664 | 739 | 246 |
| 2,5 veces | 60 | 153 | 18 701 | 3 689 | 980 | 0 |

Las salidas incluyen la matriz OD, el resultado por viaje, el stock y
ocupación por estación, el rebalanceo por noche y la sensibilidad
a su capacidad. Se repiten los traslados de anclajes de T80 y el
despliegue de T81 para las tres redes. Los recuentos se concilian con
las 23 370 solicitudes y se comprueba la conservación de la flota.

[Tablas](../resultados/tablas/movilidad/) ·
[Script](../movilidad/dimensionado_acogida.py)

## T90. Consumo y recarga

Se unen por identificador las asignaciones atendidas con los dos modelos
energéticos de T43. T44 agrega la reposición al destino y conserva la energía
en los perfiles horarios. T45 vuelve a simular las parejas y baterías
individuales con reserva del 20 %. T50 usa el modelo de sesiones y cola
existente, con carga ideal, y un cargador por anclaje, la mitad o un cuarto.
La candidata de recarga se selecciona con el ranking de energía, pico y
energía fuera de horas solares. La demanda en AC incluye el rendimiento
del cargador. La estación candidata requiere la evaluación física de T51.

La alternativa relativa atiende un volumen parecido a 300 m, pero acepta
viajes observados más largos y eleva la demanda de 18,58 a 21,83 kWh/día
en batería. Su batería mínima simulada con el Modelo A queda en 20,02 %,
muy cerca de la reserva. Se conservan perfiles y trazas con sufijo para
cada alternativa. [Comparación consolidada](../resultados/tablas/movilidad/T90_comparacion.csv)

## T92. Web

En `#/estaciones` se puede elegir el criterio y el tamaño de red.
La referencia de 300 m y 128 estaciones conserva la reproducción
operativa. Las alternativas ofrecen la ficha individual de cada
estación con su ubicación y, para las redes de diseño, stock,
anclajes, salidas y llegadas. La opción de barrido muestra su
dimensionado preliminar y el emplazamiento de cada estación.

En `#/comparacion`, la tabla de redes de diseño va acompañada de
seis curvas interactivas de T91. Cada curva compara los criterios
para emplazamientos comunes y permite ampliar, desplazar y descargar
la gráfica. Las tablas y el mapa se alimentan de
[los datos exportados por Python](../movilidad/web_acogida.py).

## T94–T98. Acceso a pie, carga y escenarios en el mapa

**T94. Distancia a pie.** [`distancias_a_pie.py`](../movilidad/distancias_a_pie.py) mide,
con Dijkstra sobre el grafo peatonal de OpenStreetMap de toda Roma (calles, vías peatonales,
callejones y accesos de servicio), la distancia andando de los 46 740 extremos de febrero a
las estaciones de las cuatro redes, hasta 1 500 m. Frente a T29 en los dos sectores con
barreras la diferencia es de −0,7 puntos en Tíber y −1,2 en Termini. Con la red de
referencia, el 90,7 % de los extremos tiene estación a menos de 300 m en recta, pero solo el
54,0 % andando: la mediana pasa de 206 a 288 m y el percentil 90, de 297 a 489 m.
[Resumen por red](../resultados/tablas/movilidad/T94_resumen.csv)

**T95. Escenarios.** [`estaciones_web.py`](../movilidad/estaciones_web.py) simula febrero
para cada combinación de criterio, objetivo y distancia con el inventario, el rebalanceo y la
batería de cada patinete. «Ahorrar» es la red de T88–T89; «acoger más» son las 128 estaciones
de T86 con el stock y los anclajes que T91 les da para cada regla.

| Escenario | Estaciones | Patinetes | Anclajes | Atendidos en recta | Atendidos a pie |
|---|---:|---:|---:|---:|---:|
| 300 m (referencia) | 128 | 400 | 978 | 18 861 | 6 874 |
| 400 m · ahorrar | 86 | 271 | 674 | 18 669 | 7 718 |
| 500 m · ahorrar | 59 | 220 | 490 | 18 721 | 7 305 |
| ×2,5 · ahorrar | 16 | 60 | 153 | 18 705 | 14 684 |
| 400 m · acoger más | 128 | 385 | 780 | 20 340 | 15 237 |
| 500 m · acoger más | 128 | 322 | 644 | 21 036 | 18 077 |
| ×2,5 · acoger más | 128 | 231 | 460 | 22 427 | 21 861 |

Relajar la regla sobre las mismas 128 estaciones acepta hasta 3 566 viajes más con menos
patinetes y anclajes. Las redes de ahorro se diseñaron en recta y pierden más de la mitad de
los viajes cuando el acceso se mide andando; el criterio relativo es el que menos cae porque
compara el rodeo real con el trayecto. Con la red actual sin redimensionar (400 patinetes y
978 anclajes) las reglas de 400 m, 500 m y ×2,5 atienden 20 566, 21 481 y 22 601 viajes.
[Escenarios](../resultados/tablas/movilidad/T95_escenarios.csv) ·
[Red actual](../resultados/tablas/movilidad/T95_red_actual.csv)

**T96. Carga y flota** sobre la referencia de 300 m en recta. El pico es la potencia máxima
de toda la red en intervalos de 15 minutos, en el lado AC (rendimiento del 90 %), con las
sesiones de carga reales de la simulación. Por eso no coincide con el perfil de T90, que
abre una sesión por llegada con la energía del viaje.

| Estrategia | Atendidos | Potencia instalada | Pico | Energía sin sol | Batería mínima |
|---|---:|---:|---:|---:|---:|
| Cargador en cada anclaje | 18 861 | 89,4 kW | 3,85 kW | 55 % | 41,2 % |
| Un cargador cada 2 anclajes | 18 861 | 47,4 kW | 3,85 kW | 55 % | 41,2 % |
| Un cargador cada 4 anclajes | 18 861 | 26,2 kW | 3,63 kW | 55 % | 41,2 % |
| Solo por debajo del 80 % | 18 861 | 89,4 kW | 3,82 kW | 61 % | 28,9 % |
| Solo con sol (altura ≥ 10°) | 18 861 | 89,4 kW | 13,63 kW | 0 % | 20,4 % |
| 350 patinetes | 18 511 | 89,4 kW | 3,64 kW | 55 % | 41,2 % |
| 300 patinetes | 18 087 | 89,4 kW | 3,56 kW | 55 % | 41,2 % |

Un cargador cada 4 anclajes basta: no se pierde ningún viaje y la potencia instalada baja
un 71 %. Cargar solo con sol elimina la energía nocturna, pero concentra la carga al
amanecer (pico 3,5 veces mayor) y deja la batería mínima en la reserva: una solicitud se
rechaza por batería, aunque el total atendido no cambia. Quitar 50 o 100 patinetes ahorra poco pico y pierde 350 y 774 viajes.

**T97–T98. Mapa.** En `#/mapa` los capítulos de red, jornada y energía se ven con el
escenario elegido (criterio, objetivo, distancia, carga y flota) y conservan día y hora al
cambiarlo. Las cifras muestran la diferencia con la referencia y un quinto capítulo compara
todos los escenarios con las curvas de T91. La batería de cada patinete se reconstruye en
el navegador a partir de los eventos de carga y corte; coincide con la simulación con un
error máximo de 0,13 Wh. La interfaz usa controles accesibles, cifras animadas, ayuda
guiada y modo presentación (tecla P).

## T93. Recomendación

La red de 400 m es la candidata para una comprobación sobre el terreno.
Sobre las 23 370 solicitudes de febrero mantiene el objetivo del 84 % y,
frente al diseño de referencia, reduce 42 estaciones, 129 patinetes y
304 anclajes con 192 viajes atendidos menos. La demanda en batería se mantiene
cerca de la referencia y el pico AC baja de 4,22 a 3,96 kW. Este balance
prioriza conservar acceso y margen eléctrico junto al ahorro de infraestructura.

La red de 500 m reduce otras 27 estaciones y atiende 52 viajes más que la de
400 m. El coste para el usuario se aprecia en el percentil 90 de distancia
geométrica hasta la estación más cercana, calculado para todos los extremos:
492 m frente a 395 m. El margen mínimo sobre la reserva del 20 % del Modelo A
baja de 4,16 a 1,10 puntos porcentuales y el pico AC aumenta a 4,55 kW.
Con el criterio relativo el P90 geométrico llega a 1 210 m, el margen de
batería es de 0,02 puntos y son habituales los pares en la misma estación.
Este escenario muestra cuánta cobertura puede registrar una definición
que tolera accesos largos y aporta una sensibilidad para el estudio.

Los tres diseños se ajustan y se simulan sobre febrero. Para decidir un
despliegue faltan rutas peatonales completas, comprobación física de los
puntos, otro periodo de demanda y la evaluación de la instalación de recarga.
El número de estaciones corresponde a las soluciones encontradas con la
búsqueda descrita en T88.

Con las entradas de febrero y T86 ya calculadas se pueden regenerar solo
estas alternativas. Desde la raíz, el siguiente tramo del ejecutor enlaza
barrido, ubicación, dimensionado, energía y exportación web:

```powershell
$env:PYTHONPATH = ".;movilidad"
$env:PYTHONIOENCODING = "utf-8"
.venv/Scripts/python.exe ejecutar_todo.py --desde movilidad/barrido_acogida.py
```

[Memoria](../memoria/G05-P3.pdf) · [Presentación](../presentacion/presentacion.html)

## T99. Rediseño con rutas a pie

Se vuelve a elegir la ubicación a partir de las rutas a pie del grafo de
T94. Sobre los 23 370 viajes de febrero se miden 3 967 772 pares
extremo–candidato de hasta 500 m. El catálogo conserva las 128 posiciones
exactas de T86 y aporta 8 442 emplazamientos distintos de T88. Todos los
candidatos enlazan al grafo. Los 18 extremos sin enganche se mantienen
en el denominador. Se conservan las reglas de paso, los sentidos de
marcha y las barreras de T94. Al reevaluar la red actual, los cuatro
recuentos de viajes cubiertos coinciden con T95.

### Selección

- Para 300, 400 y 500 m se aprovecha la máscara dispersa de orígenes y
  destinos alcanzables. Se exige al menos 375 m de separación geodésica
  entre dos estaciones. Las tres búsquedas voraces ponderan de forma
  distinta los extremos sin cubrir para salir del mismo punto de partida
  con distintas distribuciones. Se reutilizan los intercambios de T83
  para mejorar la red de 128 posiciones.
- Se fija el tamaño de comparación en 128 y se deja ampliar hasta 256
  para medir cuánto servicio puede ganar el radio más estricto con
  infraestructura adicional. Cuando una red alcanza el 84 % de viajes
  cubiertos y el 90 % de extremos, se retiran emplazamientos mientras se
  mantienen ambos objetivos. El número publicado es el menor encontrado
  en las búsquedas ensayadas. La tabla indica si cumple la meta.
- Con la regla relativa se miden accesos de hasta 1 500 m, como en T94.
  Se prueban las cuatro redes separadas de 128 posiciones: referencia y
  tres rediseños. Se usa el coste de caminar hasta la salida, la longitud
  geodésica entre estaciones y el coste de caminar hasta el destino. Un
  viaje cuenta una vez si existe una pareja que suma menos de 2,5 veces
  su distancia observada. La búsqueda elimina la estación que invalida
  menos viajes, considerando todos los pares válidos de cada semilla.
  En este escenario se mantiene solo el objetivo del 84 % de viajes.

### Resultados

| Acceso a pie | Actual, 128 estaciones | Rediseño, 128 estaciones | Estaciones, tamaño variable | Cobertura, tamaño variable | Cumple la meta |
|---|---:|---:|---:|---:|:---:|
| 300 m | 30,12 % | 56,25 % | 256 | 74,38 % | No |
| 400 m | 69,40 % | 78,15 % | 155 | 84,10 % | Sí |
| 500 m | 83,65 % | 90,98 % | 102 | 84,10 % | Sí |
| Relativo ×2,5 | 94,69 % | 95,92 % | 23 | 84,53 % | Sí |

Con 128 estaciones, el rediseño de 300 m añade 6 107 viajes cubiertos y
lleva los extremos a menos del umbral del 53,98 % al 72,98 %. El percentil
90 de acceso a cualquier estación pasa de 489 m a más de 500 m. La
prioridad por cubrir viajes dentro del radio admite que empeore el
acceso de los extremos más alejados. El diseño de
256 estaciones alcanza 85,85 % de extremos, por debajo de la meta.

Las redes de 400 y 500 m de tamaño variable cubren ambas 19 654 viajes.
La primera da acceso a pie en 400 m a un 91,23 % de los extremos y deja
el P90 en 392 m. La segunda utiliza 53 estaciones menos, cubre un 90,89 %
de extremos dentro de 500 m y deja el P90 en 491 m. Para estudiar un
rediseño con menos infraestructura, la red de 102 estaciones es una
candidata para el dimensionado operativo; la de 155 permite comparar
cuánto cuesta limitar el acceso a pie a 400 m.

La red relativa de 23 estaciones deja el P90 a 1 169 m. De sus 19 755
viajes cubiertos, 6 563 solo tienen parejas válidas con la misma
estación de salida y llegada. Es una sensibilidad a la definición de
acogida. T100 compara la operación de la alternativa de 102 estaciones. Los cálculos de T94
usan cartografía, y el análisis se ajusta y evalúa con el mismo febrero.

El menú de comparación de la web incluye los cuatro criterios y permite
superponer la red actual a cada red rediseñada sobre el mapa de Roma.
Los valores de P90 que superan el límite explorado se muestran como
mayores que ese límite. El CSV conserva el valor vacío en esos casos.

[Comparación](../resultados/tablas/movilidad/T99_comparacion.csv) ·
[Coordenadas](../resultados/tablas/movilidad/T99_estaciones.csv) ·
[Catálogo](../resultados/tablas/movilidad/T99_catalogo.csv) ·
[Gráfica de cobertura](../resultados/figuras/movilidad/T99_cobertura_peatonal.pdf) ·
[Mapas de 128 estaciones](../resultados/figuras/movilidad/T99_mapas_128.pdf)

Desde la raíz, con las capas locales de T94 y las tablas de T86 y T88:

```powershell
$env:PYTHONPATH = ".;movilidad"
$env:PYTHONIOENCODING = "utf-8"
.venv/Scripts/python.exe movilidad/red_peatonal.py
```

La primera ejecución guarda dos matrices dispersas en `datos/procesados/`.
Usa `--recalcular` tras un cambio de las capas de entrada, fechas o catálogo.

## T100. Dimensionado de la red peatonal

El simulador recorre las mismas 23 370 solicitudes de febrero. Para comparar
ubicaciones se mantiene un límite estricto de 500 m por calles en los dos
extremos y un máximo de 100 traslados por noche. Se conserva además la
referencia oficial de 300 m en recta con sus recursos archivados.

Se reproduce el stock de la red actual y se dimensionan ambas redes con el
mismo protocolo. Se ensayan los cuantiles diarios de T32 a partir de las
estaciones accesibles por cada extremo. Se escoge el primero que permite
servir al menos el 95 % de los viajes cubiertos, se reduce la flota y se
prueban hasta seis traslados marginales de recursos. Con el reparto final
se reduce un patinete cada vez hasta el primer incumplimiento. El cuantil
seleccionado fue 0,80 en la red actual y 0,85 en la nueva. Con una unidad
menos se incumple el 95 % en las dos. Los anclajes son los del dimensionado
ensayado y la flota depende de ese reparto.

| Red y acceso | Estaciones | Patinetes | Anclajes | Cubiertos | Atendidos | % de cubiertos atendidos |
|---|---:|---:|---:|---:|---:|---:|
| Actual, 300 m en recta | 128 | 400 | 978 | 19 719 | 18 861 | 95,65 |
| Actual, 500 m a pie, stock archivado | 128 | 400 | 978 | 19 549 | 18 896 | 96,66 |
| Actual, 500 m a pie, redimensionada | 128 | 335 | 759 | 19 549 | 18 573 | 95,01 |
| Rediseño de 102, 500 m a pie | 102 | 292 | 724 | 19 654 | 18 675 | 95,02 |

A igual criterio y protocolo, el rediseño atiende 102 viajes adicionales,
con 26 estaciones, 43 patinetes y 35 anclajes menos. La ganancia en
cobertura evita 105 rechazos. Los rechazos por falta de patinete pasan
de 652 a 774 y los de anclaje bajan de 324 a 205. Frente a la red actual
con el stock archivado y el mismo acceso a pie, se atienden 221 viajes
menos y se ahorran 108 patinetes y 254 anclajes.

En la red de 102 estaciones se ejecutan 2 182 traslados nocturnos
(3 776 km aproximados con el factor de rodeo). Sin rebalanceo se atienden 16 950 viajes,
el 86,24 % de los cubiertos. Subir de 100 a 220 traslados máximos por
noche conserva los 18 675 atendidos. La mejor red ensayada depende del
objetivo de servicio, del rebalanceo y de la demanda de febrero. Se
compara el inventario operativo; la energía y el coste de implantar este
trazado requieren su propio análisis.

[T85](estudio_ubicacion.md#8-t85-stock-por-tipo-de-día) compara este stock fijo con dos
repartos de la misma flota para laborables y fines de semana.

[Comparación](../resultados/tablas/movilidad/T100_comparacion.csv) ·
[Stock y anclajes de la red nueva](../resultados/tablas/movilidad/T100_estaciones.csv) ·
[Sensibilidad al rebalanceo](../resultados/tablas/movilidad/T100_rebalanceo.csv)

Para repetir el dimensionado desde la raíz, con las entradas de T99:

```powershell
$env:PYTHONPATH = ".;movilidad"
$env:PYTHONIOENCODING = "utf-8"
.venv/Scripts/python.exe movilidad/dimensionado_peatonal.py
```

## T101. Soluciones finales de red

Se evalúan los 23 370 viajes elegibles de febrero en el mismo catálogo de
8 570 emplazamientos de T99. La cobertura exige acceso en el origen y en el
destino. El límite es estricto en los seis escenarios; el archivo de la red
actual incluye los 300 m exactos. El recuento de la red actual coincide con
T95 en los seis casos. Las posiciones de T99 a 400 m y 500 m a pie
reproducen los 19 654 viajes cubiertos con 155 y 102 estaciones.

La cota superior abre todo el catálogo y omite la separación. Si es menor
que la meta de viajes o la de extremos, el resultado es **inviable demostrada
para el catálogo**. Si la cota permite la meta, la búsqueda reutiliza los
prefijos, intercambios y recortes de T99. En recta también prueba como semilla
el extremo del barrido de T91 ajustado al catálogo común y reparado para
respetar la separación. Se mantiene la separación geodésica de 375 m y el tope
de 256 estaciones de T99. Se publica la menor red encontrada, con su cobertura
de viajes y extremos. Si ninguna red ensayada cumple las dos, el estado
**búsqueda sin solución** conserva el mejor resultado obtenido. Esta búsqueda
heurística no certifica el mínimo ni la inviabilidad con separación.

| Acceso | Cota de viajes | Cota de extremos | 84 % de viajes | 90 % de viajes | 95 % de viajes | Máximo beneficio |
|---|---:|---:|---:|---:|---:|---|
| 300 m en recta | 100,00 % | 100,00 % | 127 | 155 | 194 | Condicionado a costes (6 opciones) |
| 400 m en recta | 100,00 % | 100,00 % | 85 | 100 | 125 | Condicionado a costes (5 opciones) |
| 500 m en recta | 100,00 % | 100,00 % | 56 | 68 | 83 | Condicionado a costes (5 opciones) |
| 300 m a pie | 99,52 % | 99,76 % | Sin solución | Sin solución | Sin solución | Condicionado a costes (2 opciones) |
| 400 m a pie | 99,54 % | 99,77 % | 155 | 200 | Sin solución | Condicionado a costes (4 opciones) |
| 500 m a pie | 99,55 % | 99,77 % | 102 | 124 | 158 | Condicionado a costes (6 opciones) |

Las celdas numéricas indican estaciones y cumplen también el 90 % de
extremos. A 300 m a pie, la mejor red ensayada tiene 256 estaciones y
cubre el 74,38 % de los viajes y el 85,85 % de los extremos. A 400 m a pie,
la mejor red para el 95 % cubre el 93,17 % de los viajes y el 96,48 % de los
extremos con 256 estaciones. Las seis cotas superan las dos condiciones
de todas las metas.

[Cobertura y cotas](../resultados/tablas/movilidad/T101_cobertura.csv) ·
[Emplazamientos](../resultados/tablas/movilidad/T101_estaciones.csv)

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
$env:PYTHONIOENCODING = "utf-8"
.venv/Scripts/python.exe -X utf8 movilidad/soluciones_red.py
```

### Operación y beneficio

El inventario usa el 95 % de los viajes cubiertos como objetivo y hasta
100 traslados por noche. Se simulan las metas encontradas, las 128
estaciones con su inventario archivado y una red reducida por criterio.
En recta a 300 m también se redimensiona la referencia al mismo objetivo
para separar el efecto de cambiar el stock del de cambiar la ubicación.
En las finalistas peatonales se comparan los perfiles de T85 con el stock fijo.
Los porcentajes de cobertura y de viajes atendidos sobre el total usan
las mismas 23 370 solicitudes.

| Red y acceso | Estaciones | Patinetes | Anclajes | Cubiertos | Atendidos |
|---|---:|---:|---:|---:|---:|
| Oficial, 300 m en recta, stock archivado | 128 | 400 | 978 | 19 719 | 18 861 |
| Actual, 500 m a pie, stock archivado | 128 | 400 | 978 | 19 549 | 18 896 |
| Meta 84 %, 400 m a pie | 155 | 396 | 1 056 | 19 654 | 18 672 |
| Meta 90 %, 400 m a pie | 200 | 517 | 1 248 | 21 050 | 20 000 |
| Meta 84 %, 500 m a pie | 102 | 292 | 724 | 19 654 | 18 675 |
| Meta 90 %, 500 m a pie | 124 | 338 | 805 | 21 049 | 20 007 |
| Meta 95 %, 500 m a pie | 158 | 381 | 918 | 22 202 | 21 099 |

Con 500 m a pie, pasar del 84 % al 90 % añade 22 estaciones, 46 patinetes,
81 anclajes y 1 332 viajes atendidos. Del 90 % al 95 % añade 34 estaciones,
43 patinetes, 113 anclajes y 1 092 atendidos. A 400 m a pie, del 84 % al 90 %
se añaden 45 estaciones, 121 patinetes, 192 anclajes y 1 328 atendidos.
A 158 estaciones, los dos perfiles requieren 7 patinetes más y 30 anclajes
menos y atienden 7 viajes menos. A 200 estaciones y 400 m requieren 37
patinetes menos y 174 anclajes más, y atienden 7 viajes más.

El ingreso se calcula por viaje realmente atendido con la tarifa nominal
de T18 y se reproduce el total de T18 antes de seleccionar esos viajes.
Se resta la electricidad de la energía de tracción, convertida al lado AC
con el rendimiento de T50 y valorada al precio de T59. El horizonte anual
escala los flujos de febrero por `365/28`. Representa un febrero repetido,
sin estacionalidad ni respuesta de la demanda al precio.

Para cada criterio se prueba qué redes pueden maximizar el margen parcial
menos los costes desconocidos con un vector de costes no negativos.
Cada par de alternativas del frente tiene una desigualdad de equilibrio.
Si el multiplicador de tarifa es `t` y el de demanda servida es `d`,
la alternativa supera a la base cuando

```text
d × (t × Δingreso − Δelectricidad − Δtraslados × coste/traslado − Δkm × coste/km)
  ≥ Δestaciones × coste anual/estación + Δanclajes × coste anual/anclaje
    + Δflota × coste anual/patinete + Δcargadores × coste anual/cargador
```

El coste anual por patinete incluye su mantenimiento. Cada partida se
define sin solapar las demás. Los cortes de una sola variable de la tabla
de equilibrio suponen nulos los otros costes desconocidos y mantienen
la tarifa y demanda de febrero. Un corte negativo puede indicar que esa
variable no invierte por sí sola el orden para precios no negativos.
Variar `d` escala los flujos observados a capacidad fija. Para evaluar
congestión o elasticidad se necesitaría volver a simular las solicitudes.
Para la comparación económica inicial se cuenta un cargador por anclaje,
por lo que ambas partidas se mueven juntas.

- **Electricidad.** T59 y T101 usan 0,3887 €/kWh, la tarifa no doméstica de Italia (banda IA)
  del primer semestre de 2026 sin IVA, de Eurostat. [Ficha y huella](../datos/externos/costes/eurostat_it_2026s1_ia.meta.json)
  La de 2021, 0,2719 €/kWh, queda como sensibilidad. [Ficha y huella](../datos/externos/eurostat/eurostat_nrg_pc_205_IT_2021.meta.json)
- **Equipo.** La guía de Clean Mobility Options de California publica rangos
  en USD para patinetes, estaciones de anclaje y cables de carga. Es un
  contraste para presupuestos de otro mercado, sin desglose de electrónica,
  instalación y anclaje ni vidas útiles para este diseño. [Guía de costes](https://cleanmobilityoptions.org/wp-content/uploads/2023/06/Calculate-Cost-Guide_Project-Implementation-Toolkit_2023.pdf) · [Ficha y huella](../datos/externos/micromovilidad/california_calculate_costs_2023.meta.json)
- **Canon.** El aviso de Roma publicado en 2026 fija un mínimo de 1 € por
  vehículo autorizado y mes (apartado 6.2). Se conserva aparte del caso
  de febrero de 2021. [Aviso público de Roma](https://www.comune.roma.it/web-resources/cms/documents/QG20260047132AvvisoPubblico.pdf) · [Ficha y huella](../datos/externos/micromovilidad/roma_avviso_qg1803_2026.meta.json)

Quedan sin precio local comparable el emplazamiento, los anclajes, los
patinetes, los cargadores, el mantenimiento y el rebalanceo. Se necesitan
también sus vidas útiles y un presupuesto de instalación. Se publica la
fila económica como decisión condicionada a esos costes.

Por ejemplo, a 500 m a pie la red de 124 estaciones gana 47 320 €/año de
margen parcial sobre la de 102 con febrero repetido. Compensa si la suma
del coste anual de los recursos y traslados adicionales es menor que ese
margen. Si solo variase el coste por emplazamiento, el cruce sería
2 151 €/estación·año. Es un umbral derivado de los viajes atendidos.

[Matriz de 24 casos](../resultados/tablas/movilidad/T101_matriz.csv) ·
[Dimensionado](../resultados/tablas/movilidad/T101_dimensionado.csv) ·
[Recursos por estación](../resultados/tablas/movilidad/T101_operacion_estaciones.csv) ·
[Alternativas económicas](../resultados/tablas/movilidad/T101_beneficio.csv) ·
[Puntos de equilibrio](../resultados/tablas/movilidad/T101_equilibrio.csv)

```powershell
.venv/Scripts/python.exe -X utf8 movilidad/dimensionado_soluciones.py
.venv/Scripts/python.exe -X utf8 movilidad/beneficio_soluciones.py
```

## T102. Cargadores por estación y aprovechamiento solar

Se mantiene la flota, el stock y los anclajes de tres redes de T101: la
referencia de 128 estaciones y las redes peatonales de 102 y 158. Se
ensayan carga inmediata con un cargador por anclaje, uno por cada dos y
cuatro anclajes y un reparto por estación. Se reduce primero a un
cargador por estación. Si se pierden viajes o aumentan los rechazos por
batería, el ajuste ensaya refuerzos en las estaciones de salida de los
viajes afectados. Se valida en febrero y con las solicitudes reforzadas.

Las políticas por nivel, solo con sol y con sol más reserva de patinetes
listos usan el pico simultáneo observado en las dos demandas para
dimensionar el hardware de cada estación. Esos cupos permiten reproducir
las sesiones calculadas. Las proporciones y el reparto ajustado sí
simulan la cola de cargadores compartidos. Las tablas por estación
publican la disponibilidad media, las horas sin patinetes listos por
franja y la espera observada al comienzo de cada hora. En las estrategias
por nivel o solares, una espera puede ser deliberada.

| Red | Cargadores, por anclaje → ajustados | Potencia instalada, kW | Pico horario de carga, kW | Viajes atendidos en febrero | Atendidos con demanda reforzada |
|---|---:|---:|---:|---:|---:|
| Oficial, 128 estaciones | 978 → 128 | 89,42 → 11,70 | 3,48 → 2,97 | 18 861 | 21 891 |
| 84 % a pie, 102 estaciones | 724 → 102 | 66,19 → 9,33 | 3,27 → 3,01 | 18 675 | 21 951 |
| 95 % a pie, 158 estaciones | 918 → 158 | 83,93 → 14,45 | 3,98 → 3,32 | 21 099 | 24 774 |

Con un cargador por estación se conservan los viajes atendidos y hay cero
rechazos por batería en ambas demandas. Las tres redes alcanzan en febrero
el objetivo del 95 % de los viajes cubiertos. Con un 25 % de solicitudes
adicionales, el servicio baja al 88,90–89,43 % aun con un cargador por
anclaje: el cuello de botella observado es el inventario, no los
cargadores. El contraste usa los factores de T60: se remuestrean viajes
completos con el mismo origen, destino y duración y se ubican dentro de
su hora observada. Se aplica también el 40 % de reducción solar, por
separado y en combinación. Es un ensayo de febrero, distinto del estrés
anual de T60.

La prioridad solar en toda la red concentra la demanda. En la de
102 estaciones, la carga con sol y reserva necesita 425 cargadores y
eleva el pico horario de 3,01 a 8,82 kW. Con alta demanda, la carga solo
con sol registra dos rechazos por batería; la política con reserva registra
cero. En la operación ajustada de 102 estaciones el nivel mínimo bajo
estrés es del 20,13 %, cerca de la reserva del 20 %. En esta red la
mayor espera observada al comienzo de una hora fue de seis patinetes
en una estación en febrero y ocho con el refuerzo. Conviene comprobar
la holgura en otros meses antes de adoptar este dimensionado en campo.

### Balance de red y solar

Se usa el perfil horario AC de T52 y el módulo de 445 W y la batería
estacionaria de 4 kWh de T55. En la red de referencia se aplica en
Via del Colosseo. Para las finalistas se elige el punto con mayor
solape horario entre carga y generación, suponiendo la exposición de T52.
En ambas es `8b1e8052ac02fff`. Faltan la comprobación de sombras,
superficie y conexión en ese punto. El panel abastece solo el sitio
evaluado y las demás estaciones mantienen su suministro de red.

| Red con cargadores ajustados | Red sin solar, kWh en el sitio | Red con solar directa | Red con solar y batería | Red con batería y ambos estreses |
|---|---:|---:|---:|---:|
| Oficial, Via del Colosseo | 7,68 | 5,03 | 0,00 | 0,00 |
| 102 estaciones, punto candidato | 13,61 | 6,36 | 0,00 | 0,83 |
| 158 estaciones, punto candidato | 11,10 | 4,87 | 0,00 | 0,20 |

La energía solar útil de febrero con batería es de 7,68, 13,61 y
11,10 kWh, respectivamente. Con el precio de T59, equivale a unos
2,09, 3,70 y 3,02 € de red evitada en febrero. En la red de 102
estaciones, por ejemplo, el ahorro eléctrico cubriría como máximo
unos 48 €/año de coste adicional del equipo si se repitiera febrero,
o unos 26 €/año con solar directa. El balance es horario: hay que
comprobar el pico instantáneo y el respaldo antes de dimensionar la
acometida.

A igualdad de coste anual por cargador, el paso de 102 a 158 estaciones
añadiría 56 cargadores compartidos, frente a los 194 que presupone el
comparador económico de T101 con un cargador por anclaje. El término
incremental de cargadores del equilibrio disminuye en 138 veces ese
coste unitario. Quedan por presupuestar la electrónica de reparto,
la maniobra si se requiere, la instalación y la vida útil. Sin ese
presupuesto, la comparación de red, solar y batería se expresa en
servicio, energía y umbrales de amortización.

[Comparación de carga](../resultados/tablas/movilidad/T102_comparacion.csv) ·
[Cargadores y disponibilidad por estación](../resultados/tablas/movilidad/T102_estaciones.csv) ·
[Balances solares](../resultados/tablas/movilidad/T102_solar.csv)

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
$env:PYTHONIOENCODING = "utf-8"
.venv/Scripts/python.exe -X utf8 movilidad/optimizacion_carga.py
```
