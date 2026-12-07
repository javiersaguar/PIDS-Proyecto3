# Estudio de ubicación: solape, objetivo del 84 % y patinetes por estación

En la revisión con los tutores salieron tres cambios para la red de T26–T28:

1. **Las estaciones se solapan demasiado.** Hay que corregirlo.
2. **El objetivo de cobertura pasa del 80 al 84 %** de los viajes con los dos extremos
   cubiertos. Sale de la norma de acceso de la TTC: el 84 % es el primer objetivo cuya red
   deja el 90 % de los orígenes y destinos a menos de 300 m en línea recta, unos 400 m
   andando ([estudio del objetivo](objetivo_cobertura.md)).
3. **No se aparta una semana de reserva.** Todo se calcula con los 23 370 viajes de febrero
   completo, y la estabilidad se mide por días, semanas y franjas (T30, T32 y T34).

Este estudio rehace la ubicación con esas condiciones. Fija el número de estaciones, la
posición exacta de cada una y los patinetes y anclajes que lleva, y clasifica cada viaje que
queda sin cubrir. Al final, cada estación se mueve unos metros a espacio público y hacia una
parada de transporte cercana (sección 5).

[Script](../movilidad/ubicacion.py) · [Tablas `T28_ubicacion_*`](../resultados/tablas/movilidad/) · [Figuras `T28_ubicacion_*`](../resultados/figuras/movilidad/)

## Resumen

| | Red anterior (80 %) | **Red elegida (84 %), ya ajustada** |
|---|---:|---:|
| Estaciones | 159 | **128** (cota inferior 124) |
| Radio y separación mínima | 300 m, sin separación | 300 m, **375 m** |
| Viajes con los dos extremos cubiertos | 80,0 % | **84,38 %** |
| Extremos a menos de 300 m | — | **90,67 %** |
| P90 de la distancia de acceso | 309,8 m | 296,7 m |
| Área cubierta solapada | 20,7 % | **6,2 %** |
| Extremos con dos estaciones al alcance | — | 10,6 % |
| Estación vecina más cercana (mínimo / mediana) | — | 383 m / 512 m |
| Acceso a pie a 400 m (sectores de T29) | 78,2 % | 76,0 % |
| Patinetes y anclajes (T32 y T34) | 400 y 966 | **400 y 978** |
| Distancia mediana a la parada más cercana | — | 65 m (83 m antes del ajuste) |
| Viajes cubiertos atendidos | — | 95,6 % |

## 1. De dónde viene el solape

Los candidatos de T24 son centros de celdas H3 de resolución 9, a unos 350 m entre
vecinos. Con 300 m de radio, dos celdas contiguas ya se pisan. Con esos candidatos, el MILP
exacto al 84 % pide **179 estaciones** (cota 178), con el **21,3 %** del área solapada y el
34,8 % de los extremos dentro de dos o más radios. Prohibir celdas a menos de 375 m tampoco
sirve: la mejor red que lo respeta sobre ese catálogo se queda en el **57,8 %** de los
viajes. El problema es la rejilla, no el modelo.

## 2. Método

### 2.1 Candidatos finos

Cada celda H3 de resolución 10 (barrido) u 11 (red final) con demanda aporta un
candidato, situado en el extremo observado más próximo al centro de gravedad de los
extremos de su celda: un punto donde ya se dejan patinetes. En H3 11 hay **8 550**
candidatos. Un catálogo aún más fino (H3 12, 18 215 candidatos) sembrado con la red
elegida no baja de 128 estaciones.

### 2.2 Modelo

Es el LSCP parcial de T26 (mínimo de estaciones que cubren el 84 % de los viajes con los
dos extremos dentro del radio) con una restricción más: dos estaciones no pueden quedar a
menos de una separación S. La relajación lineal se refuerza con cliques (todas las
estaciones dentro de un círculo de diámetro S son incompatibles) y da la cota inferior.

### 2.3 Cómo se resuelve

- **Barrido** (H3 10): radio × separación con una cadena heurística (voraz que respeta S,
  intercambios de una estación y eliminación sucesiva) para encontrar el codo de cada
  radio: 1,25 R a 300 m (375 m), 475 m a 350 m y 312 m a 250 m.
- **MILP en la vecindad** (H3 11): el modelo completo no termina en 40 minutos (su mejor red
  tiene 239 estaciones). Se resuelve con HiGHS sobre los **3 160** candidatos a menos de
  150 m de las mejores redes conocidas y se conserva la cota del modelo completo. Sale una
  red de **128 estaciones** con cota **124**.
- **Ubicación exacta**: cada estación se mueve dentro de su vecindad. La regla elegida
  (`recuento`) no pierde ningún viaje cubierto y acerca la estación a sus extremos: mueve
  16 estaciones y la distancia mediana de acceso pasa de 209,1 a 206,0 m. La alternativa
  (`viajes`), que maximiza los viajes cubiertos, solo mueve 6 y se queda en 208,1 m con el
  84,09 %. Se elige `recuento` porque conserva todos los viajes y acerca más las estaciones.

### 2.4 Dimensionado

Patinetes y anclajes salen de T32 (cuantil P90 del stock diario y de la subida de
inventario) y de T34 (menor flota que atiende el 95 % de los viajes cubiertos), con el
rebalanceo nocturno de 100 patinetes. Las cifras de la tabla resumen son las de esos
notebooks con la red final.

## 3. Resultados

### 3.1 Barrido de radio y separación

Separar más las estaciones reduce el solape y apenas cuesta estaciones hasta el codo; a
partir de ahí el número de estaciones sube deprisa. A 300 m: 134 estaciones con 375 m en
H3 10 y 136 con 425 m. En H3 11, 128 con 375 m y 130 con 450 m.
[Barrido](../resultados/tablas/movilidad/T28_ubicacion_barrido.csv) · [Exacto](../resultados/tablas/movilidad/T28_ubicacion_exacto.csv) · [Figura](../resultados/figuras/movilidad/T28_ubicacion_barrido.png)

### 3.2 Objetivo de cobertura

| Objetivo | Estaciones (cota) | Extremos a menos de 300 m | ¿Cumple la norma? |
|---:|---:|---:|---|
| 82 % | 122 (118) | 89,04 % | No |
| 83 % | 125 (121) | 89,86 % | No |
| **84 %** | **128 (124)** | **90,53 %** | **Sí** |
| 85 % | 131 (128) | 91,08 % | Sí |
| 86 % | 135 (131) | 91,66 % | Sí |

[Tabla](../resultados/tablas/movilidad/T28_ubicacion_objetivo.csv)

### 3.3 Finalistas

| Finalista | Estaciones | Radio y separación | Viajes cubiertos | Extremos cubiertos | P90 | Solape | A pie a 400 m |
|---|---:|---|---:|---:|---:|---:|---:|
| **Elegida** (ya ajustada) | **128** | 300 m, 375 m | 84,38 % | 90,67 % | 296,7 m | 6,2 % | 76,0 % |
| Menos estaciones | 102 | 350 m, 475 m | 84,03 % | 90,49 % | 346,9 m | 6,3 % | 60,9 % |
| Radio menor | 174 | 250 m, 312 m | 84,01 % | 90,34 % | 248,3 m | 5,6 % | 90,9 % |

La de 350 m no cumple la norma: 350 m en recta son unos 466 m andando con el rodeo de T15.
[Final](../resultados/tablas/movilidad/T28_ubicacion_final.csv) · [Mapa](../resultados/figuras/movilidad/T28_ubicacion_mapa.png)

### 3.4 Decisión multicriterio

TOPSIS con cuatro criterios (estaciones, área solapada, viajes atendidos con la flota
dimensionada y acceso a pie a 400 m), con pesos iguales y con 10 000 juegos de pesos al azar:

| Alternativa | Estaciones | Solape | A pie a 400 m | TOPSIS (pesos iguales) | Primera en los sorteos | Primera entre las de 300 m |
|---|---:|---:|---:|---:|---:|---:|
| Red anterior (80 %) | 159 | 20,7 % | 78,2 % | 0,16 | 0,0 % | 0,0 % |
| Fusión y relleno, ajustada | 147 | 12,9 % | 81,0 % | 0,52 | 0,0 % | 4,7 % |
| Heurística, ajustada | 143 | 10,5 % | 74,0 % | 0,63 | 0,0 % | 0,0 % |
| **MILP, ajustada (elegida)** | **128** | **6,2 %** | **76,0 %** | **0,83** | **28,1 %** | **95,3 %** |
| 350 m, S = 475 m | 102 | 6,3 % | 60,9 % | 0,77 | 36,8 % | — |
| 250 m, S = 312 m | 174 | 5,6 % | 90,9 % | 0,73 | 35,1 % | — |

La red anterior queda dominada por la fusión ajustada, y la heurística por el MILP. La de
350 m gana más sorteos por tener menos estaciones, pero no cumple la norma de acceso.
[Decisión](../resultados/tablas/movilidad/T28_ubicacion_decision.csv)

### 3.5 Viajes que no se cubren y por qué

| Motivo | Qué falta | Viajes | % del total |
|---|---|---:|---:|
| La estación que lo cubriría rinde menos que la menos productiva | El destino | 1 841 | 7,9 % |
| | El origen | 1 158 | 5,0 % |
| | Los dos extremos | 312 | 1,3 % |
| Necesita dos estaciones nuevas | Los dos extremos | 398 | 1,7 % |

[Resumen](../resultados/tablas/movilidad/T28_ubicacion_no_cubiertos_resumen.csv) · [Por viaje](../resultados/tablas/movilidad/T28_ubicacion_no_cubiertos.csv)

### 3.6 Patinetes por encima de la flota mínima

En el dimensionado propio del estudio (373 patinetes y 978 anclajes, que atienden el
95,0 %), los primeros patinetes de más recuperan unos cuatro viajes cada uno en el mes y
los siguientes, menos: 10 patinetes más atienden 43 viajes más y 100 más, 250. Los
rendimientos caen, por eso se adopta la flota mínima de T34.
[Coste de los rechazos](../resultados/tablas/movilidad/T28_ubicacion_coste_rechazos.csv)

## 4. Decisión

Se adopta la red de **128 estaciones a 300 m con separación mínima de 375 m**, ubicación
exacta con la regla `recuento`, ajuste a sitios accesibles (sección 5), **400 patinetes y
978 anclajes**. Cumple la norma de acceso (90,67 % de los extremos a menos de 300 m), reduce
el área solapada del 20,7 % al 6,2 % y usa 31 estaciones menos que la red anterior.

## 5. Ajuste a sitios accesibles

Las posiciones de la sección 4 son extremos observados: puntos donde se dejaron patinetes,
a veces en medio de una calzada o de un patio. Cada estación se ha movido unos metros a un
sitio de espacio público y, si hay una parada cerca, hacia ella. La guía de NACTO pide
hacer «every effort to site bike share stations near transit stops», sin estorbar el acceso a la
parada y con 6 pies (1,8 m) libres detrás del anclaje
([NACTO, *Bike Share Station Siting Guide*, 2016, p. 27](https://nacto.org/publication/bike-share-station-siting-guide/)).
La guía no da una distancia; aquí la fija la vecindad del estudio.

[Script](../movilidad/accesibilidad.py) · [Por estación](../resultados/tablas/movilidad/T28_ubicacion_accesible.csv) · [Antes y después](../resultados/tablas/movilidad/T28_ubicacion_accesible_resumen.csv)

**Datos.** Calles, zonas peatonales, aparcamientos y bocas de metro de OpenStreetMap
(Overpass, 1 de diciembre de 2026) y paradas del GTFS de Roma Mobilità con servicio el
miércoles 2 de diciembre de 2026, el día laborable con más servicios del calendario
(2 463 paradas en la zona). El GTFS es de 2026, no de 2021: las líneas pueden haber cambiado
desde febrero de 2021. Las estaciones de metro se colocan en sus bocas.

**Puntos posibles.** Un punto cada 5 m en zonas peatonales, calles de coexistencia y calles
normales, más los aparcamientos; quedan fuera autopistas, vías rápidas, escaleras, túneles,
puentes y accesos privados (1 027 863 puntos).

**Regla.** Cada estación se mueve como mucho 150 m (la vecindad del afinado) y solo si el
número de viajes cubiertos no baja (regla `recuento`) y se mantiene la separación de 375 m.
Busca primero una parada de metro o tren a menos de 150 m, después de tranvía y después de
autobús, y se queda en el punto válido más cercano a esa parada. Si no puede acercarse, va
al punto de espacio público válido más cercano.

| | Antes | Después |
|---|---:|---:|
| Viajes con los dos extremos cubiertos | 84,13 % | 84,38 % |
| Extremos a menos de 300 m | 90,55 % | 90,67 % |
| Área cubierta solapada | 6,4 % | 6,2 % |
| Estación vecina más cercana (mínimo) | 390 m | 383 m |
| Distancia mediana a la parada más cercana | 83 m | 65 m |
| Estaciones a menos de 50 m de una parada | 33 | 45 |
| Estaciones a menos de 100 m de una parada | 84 | 91 |

95 estaciones se acercan a una parada (9 de metro, 9 de tranvía y 77 de autobús) y quedan
a una mediana de 61 m de ella (37 a menos de 50 m); 29 se
mueven al espacio público más cercano (10 de ellas tienen una parada a menos de 150 m, pero
no pueden acercarse sin perder viajes o separación). Las 4 restantes no tienen un punto
válido mejor y se quedan.
76 acaban en zona peatonal y 48 en calle. El desplazamiento mediano es de 16 m y el máximo,
de 120 m. Falta comprobar sobre el terreno el espacio libre de cada emplazamiento.

**Vista web.** En [`#/estaciones`](https://javiersaguar.github.io/PIDS-Proyecto3/#/estaciones)
cada estación enseña sus coordenadas, la dirección del portal más cercano a menos de 100 m
(OpenStreetMap; 122 de 128), una foto de la calle o de un edificio cercano de Wikimedia
Commons o de la Wikipedia italiana a menos de 300 m (con autor y licencia; 98 de 128, a una
mediana de 71 m; es una foto de la zona, no del emplazamiento exacto, y se enlaza Street
View para verlo), la parada cercana y sus anclajes. La vista reproduce, día a día y hora a
hora, el diseño (128 estaciones, 978 anclajes y 400 patinetes) frente a las 23 370
solicitudes reales de febrero, con la traza del modelo de consumo A de T45: qué patinetes hay
en cada estación, con su identificador y su batería, que baja con cada viaje y se recarga en
el anclaje. Cada salida es un viaje observado del dataset; al pulsarlo se ve de qué estación
a qué estación va, los tramos a pie desde el origen y hasta el destino reales, el patinete
del diseño que lo hace y el de Helbiz que lo hizo en 2021. Las solicitudes que se pierden
(688 sin patinete, 170 sin anclaje y 3 651 fuera de cobertura en el mes) se marcan en su
origen, y un gráfico por horas compara las atendidas con las perdidas. Los datos los exporta
[`estaciones_web.py`](../movilidad/estaciones_web.py).

## 6. Migración

La red nueva, con las posiciones ya ajustadas, se ha llevado a T28–T50, la web, la memoria
y la presentación, todo con febrero completo:

- T28 lee las tablas `T28_ubicacion_*`; T29–T39, T80–T81 y T40–T46 se han vuelto a ejecutar.
- T30 pasa de «transferencia a la semana reservada» a variación por días, semanas y franjas.
- T32 y T34 comparan las semanas del mes en lugar de la semana reservada.
- T37 y T38 respetan la separación mínima en sus intercambios.
- T33: con el mes completo, la regla de beneficio marginal llega al 95 % con 39 km menos que
  la de déficit; se propone para la operación. El dimensionado de T31–T34 se mantiene con
  la de déficit.
- T38: con estaciones separadas, la variante redundante ya no reduce a la mitad las pérdidas
  por cierres (81 viajes netos frente a 84). T37 y T38 parten de las posiciones anteriores al
  ajuste accesible.

### Comprobación de T84

Se revisaron las entradas de los nueve notebooks y sus resultados publicados.

| Bloque | Comprobación | Resultado |
|---|---|---|
| T13–T17 | Muestra, calendario y energía observada | T13–T15 usan 23 370 viajes. T16 reproduce 655,212 kWh de tracción a partir de sus kilómetros y T17 concilia el número de viajes en los 28 días de febrero. |
| T20 | Suma de la matriz origen–destino | Las celdas H3 de resolución 8 suman 23 370 viajes. |
| T31 y T34 | Asignación y simulación con la red de referencia | T28, T32 y T39 coinciden en los 128 emplazamientos. Con 400 patinetes, 978 anclajes y hasta 100 traslados por noche, se reproducen 19 719 viajes cubiertos y 18 861 atendidos. |
| T50 | Traspaso de movilidad a recarga | Las 18 861 devoluciones de T44 se asignan al mismo catálogo de T39 con las mismas coordenadas y anclajes. El caso ideal del modelo A suma 578,146 kWh en corriente alterna. |

La comprobación cubre las tablas, las entradas de los notebooks y la reproducción del
caso de referencia del inventario. Queda pendiente el visto bueno de Alejandro a los
cambios en sus notebooks.

## 7. Limitaciones

- Diseño y medida usan el mismo mes; sin otro mes no hay prueba fuera de muestra.
- La cota inferior del modelo completo y la solución de la búsqueda en la vecindad
  sitúan el mínimo entre 124 y 128 estaciones en el catálogo original. La comparación
  [T101](comparacion_acogida.md#t101-soluciones-finales-de-red) encontró una red de 127
  estaciones con un catálogo posterior.
- [T112](../movilidad/minimo_estaciones.py) repite la búsqueda sin tolerancia y con la
  condición de como mucho 127 estaciones ([tabla](../resultados/tablas/movilidad/T112_minimo_estaciones.csv)).
  Entre los 3 160 sitios de la vecindad de 150 m no hay ninguna red de 127 o menos
  (demostrado en 9 minutos): con la tolerancia del 1 % el solver podía pararse en 128 sin
  haberlo comprobado. Quitar cada estación de la red de 128 y reparar tampoco la mejora. La
  red de 127 de T101, llevada a los candidatos H3 11, solo cubre 19 159 de los 19 631 viajes
  necesarios: su ventaja depende de su catálogo. En 90 minutos no se resuelven la vecindad de
  150 m ampliada con esa red (3 647 sitios, cota 127), la de 250 m (6 878 sitios, cota 125) ni
  el catálogo completo (cota 124, la misma que antes). El mínimo sigue entre 124 y 128.
- Las posiciones se han ajustado con OpenStreetMap y el GTFS. Revisada a mano en
  OpenStreetMap, la marquesina cabría en todas las estaciones.
- E031 (Corso del Rinascimento, 40) y E102 (Via del Corso, 232) caían en bloques de viviendas:
  se instalan en el punto de calle o plaza más cercano fuera de los edificios y a 4,3 m o más
  de la fachada, E031 a 6,8 m (Piazza di Sant'Eustachio) y E102 a 12,7 m (Via Marco Minghetti).
  Las cifras siguen con la posición del diseño; con los dos sitios febrero atendería 18 846
  viajes (95,63 %), 15 menos ([T122](../resultados/tablas/movilidad/T122_efecto.csv)). El
  tercer cruce cartográfico, E098, coincide con la cubierta de autobuses de Termini. [Comprobación de las huellas OSM](../resultados/tablas/movilidad/T28_ubicacion_edificios.csv)
- El diseño mide el acceso en línea recta. T94 lo mide andando en toda Roma: con la regla de
  300 m solo el 54,0 % de los extremos tiene estación (90,7 % en recta) y la red atiende
  6 874 viajes en lugar de 18 861 ([comparación de criterios](comparacion_acogida.md)).
  El rediseño y su dimensionado se recogen en [T99 y T100](comparacion_acogida.md#t99-rediseño-con-rutas-a-pie).

## 8. T85. Stock por tipo de día

Se comparan dos objetivos de stock por estación, de lunes a viernes y de sábado
a domingo. El día de servicio cambia a las 04:00, el corte ya utilizado por el
simulador de inventario. Se parte del perfil del primer día. Los viajes que
cruzan el corte mantienen su reserva de anclaje y los patinetes en ruta no se
pueden trasladar. Cada noche se intenta alcanzar el perfil del día entrante
con el mismo máximo de 100 traslados, usando la regla de déficit. El inventario
que no se consigue reponer pasa al día siguiente.

El protocolo de T100 se aplica primero a cada grupo de días: cuantil del stock
necesario y cuantil del aumento sobre el stock de arranque. Se instalan en
cada estación los anclajes del mayor de ambos dimensionados, pues se usan en
momentos distintos. Se toma la mayor de las dos flotas iniciales y se reparte
esa misma cantidad con los pesos de cada perfil. Así los dos repartos usan
todos los patinetes y no requieren una flota de reserva entre semana.
El resto del ajuste se evalúa sobre todo febrero, con el objetivo del 95 %
de los viajes cubiertos y los pasos marginales de `criterios.yaml`. Los
traslados marginales de stock se proponen según los rechazos del tipo
de día y se aceptan si mejoran el servicio mensual. Los de anclajes
respetan los dos perfiles. Se comprueba que quitar otro patinete con el
reparto entregado deja cada caso por debajo del objetivo. Es un resultado
del dimensionado ensayado, sujeto a la distribución de plazas y a la demanda.

| Red y acceso | Patinetes, fijo → por tipo | Anclajes, fijo → por tipo | Atendidos, fijo → por tipo | Traslados, fijo → por tipo | km estimados, fijo → por tipo |
|---|---:|---:|---:|---:|---:|
| Actual, 300 m en recta | 375 → 370 | 978 → 926 | 18 734 → 18 736 | 2 605 → 2 627 | 3 547 → 3 861 |
| Actual, 500 m a pie | 335 → 316 | 759 → 797 | 18 573 → 18 582 | 2 425 → 2 512 | 3 896 → 3 976 |
| Rediseño de 102, 500 m a pie | 292 → 300 | 724 → 684 | 18 675 → 18 674 | 2 182 → 2 173 | 3 776 → 3 794 |

Para aislar el efecto de los perfiles, el stock fijo de 300 m también se
dimensiona al 95 % con el mismo protocolo. El stock oficial archivado
(400 patinetes, 978 anclajes y 18 861 atendidos) se conserva como referencia.
Los dos casos de 500 m se comparan directamente con el stock fijo de T100.

| Red y acceso | Viernes a sábado, traslados / km | Domingo a lunes, traslados / km | Mismo tipo, traslados / km |
|---|---:|---:|---:|
| Actual, 300 m en recta | 400 / 624 | 291 / 414 | 1 936 / 2 823 |
| Actual, 500 m a pie | 396 / 638 | 277 / 422 | 1 839 / 2 916 |
| Rediseño de 102, 500 m a pie | 367 / 660 | 236 / 448 | 1 570 / 2 686 |

Febrero incluye cuatro cortes de viernes a sábado y tres de domingo a lunes
dentro del horizonte. Los kilómetros suman las distancias geodésicas de las
parejas origen–destino de cada traslado, con el `factor_rodeo` del simulador.
Sirven para comparar el esfuerzo. La ruta de un vehículo que agrupa varias
recogidas y entregas requiere otra planificación.

En la red de 102 estaciones se ahorran 40 anclajes a cambio de 8 patinetes
más, 1 viaje atendido menos y 18 km estimados más en todo febrero. El servicio
es del 95,01 % de los viajes cubiertos en el mes, 95,15 % en laborables y
94,66 % en fines de semana. El 95 % se aplica al mes; cada grupo se publica
por separado para que esa diferencia quede visible. Si se prioriza reducir
flota, el stock fijo de T100 sigue siendo preferible en el rediseño. Si la
restricción principal es el espacio para anclajes, los dos perfiles ofrecen
una alternativa. Para escoger por coste harían falta precios de ambas
capacidades y del rebalanceo, y para validar los perfiles harían falta
observaciones de otros meses.

[Comparación mensual](../resultados/tablas/movilidad/T85_comparacion.csv) ·
[Stock por estación](../resultados/tablas/movilidad/T85_estaciones.csv) ·
[Noche a noche](../resultados/tablas/movilidad/T85_noches.csv) ·
[Transiciones](../resultados/tablas/movilidad/T85_rebalanceo.csv) ·
[Servicio por tipo](../resultados/tablas/movilidad/T85_tipo_dia.csv) ·
[Dimensionado](../resultados/tablas/movilidad/T85_dimensionado.csv)

Desde la raíz, tras regenerar las entradas de T99 y T100 si cambian:

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
.venv/Scripts/python.exe -X utf8 movilidad/dimensionado_dia.py
```

## 9. Pendiente

- Acordar con Alejandro el `factor_rodeo` de `config.yaml` (1,329 frente al 1,331 de T15) y
  los periodos que aún describe.
