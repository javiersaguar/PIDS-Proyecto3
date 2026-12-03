# Auditoría de los viajes excluidos en T10

De los **25 186** registros de febrero de 2021, T10 admite **23 370** y marca **1 816** como no elegibles. La revisión propone recuperar **229 desplazamientos cortos plausibles** para un escenario de demanda observada y ensayar **67 casos adicionales** únicamente para la sensibilidad de cobertura origen–destino. El CSV original y la serie de referencia de las demás fases conservan su versión publicada.

## Evidencia por viaje

Se vuelve a calcular T10 sobre el CSV con la huella registrada en el proyecto. El expediente asigna a cada exclusión su `trip_id`, línea original del CSV (cabecera en la línea 1), marcas T10, horas, distancia medida, distancia en línea recta, velocidad y dictamen. Incluye los viajes inmediatamente anterior y posterior del mismo patinete **antes de filtrar**, sus saltos espaciales y pausas, y la cobertura de cada extremo en la red de referencia. Se han contrastado individualmente los candidatos de rescate, los cierres de varios días, las dos velocidades altas y casos frontera. Las decisiones para las 1 816 filas se reproducen con las mismas reglas y quedan inspeccionables en el expediente.

Un vecino aporta evidencia si es elegible, está a **50 m o menos** del extremo que debería enlazar, queda al menos **25 m más lejos** del otro extremo y la pausa está entre 0 y 24 horas. En los pares consecutivos con ambos viajes elegibles y pausas de hasta 24 h, más del 90 % enlaza a menos de 50 m en cada franja analizada. El margen respecto al otro extremo evita que un único punto cercano a ambos confirme un desplazamiento pequeño. Un salto grande o la ausencia de vecinos quita corroboración, pero el vehículo pudo haber sido recolocado o estar fuera de observación.

Solo se dispone de extremos y totales de sesión. Un enlace espacial ayuda a distinguir movimiento del ruido en los extremos. Para saber quién movió el equipo, si se usó el motor y cuándo terminó la marcha harían falta posiciones intermedias, telemetría o partes del operador.

## Dictamen de las 1 816 exclusiones

| Dictamen | Registros | Uso |
|---|---:|---|
| Cortos por distancia y velocidad | 150 | Demanda observada en el escenario de rescate |
| Cortos corroborados por el historial | 79 | Demanda observada en el escenario de rescate |
| Lentos con indicios de desplazamiento | 51 | Sensibilidad de cobertura OD, sin inventario ni consumo |
| Cierres largos con indicios de desplazamiento | 15 | Sensibilidad de cobertura OD, sin hora de retorno imputada |
| Ligeramente por encima de 25 km/h | 1 | Sensibilidad de cobertura OD |
| Casi inmóviles | 720 | Indicador de sesiones con movimiento mínimo |
| Casi inmóviles con salida posterior del mismo equipo | 138 | Indicador de posibles reintentos |
| Cortos o circulares sin evidencia suficiente | 267 | Conservar como inciertos |
| Lentos sin evidencia suficiente | 297 | Conservar como inciertos |
| Cierres largos inciertos de menos de un día | 87 | Conservar como incidencias de cierre |
| Cierres de al menos un día | 10 | Incidencias de ocupación y cierre |
| Velocidad extrema | 1 | Incidencia de tiempo, distancia o tipo de movimiento |
| **Total** | **1 816** | |

Entre los **229** rescates, **152** incumplían solo el minuto, **33** solo los 100 m y **44** ambos límites. Hay **11** que la antigua variante permisiva tampoco recuperaba. A la vez, la permisiva incorpora **319** registros que esta revisión deja fuera de la demanda principal, además de **58** que considera aptos solo para la sensibilidad OD. Reducir todos los umbrales a la vez resuelve peor la separación entre viajes y sesiones.

### Casos inspeccionados

| `trip_id` | Evidencia individual | Dictamen |
|---:|---|---|
| 10224 | 59 s, 270 m registrados y 269 m en recta. Enlaza por ambos lados con viajes elegibles. | Recuperar. El minuto era el único descarte. |
| 1200 | 61 s, 93 m registrados y 90 m en recta. El anterior termina a 3 m del origen y el siguiente sale a 11 m del destino. | Recuperar. El corte de 100 m descarta un desplazamiento corroborado. |
| 23167 | 40 s, 99 m registrados y 98 m en recta. Los dos vecinos enlazan a menos de 1 m de los extremos respectivos. | Recuperar. Fallaba ambos cortes. El siguiente viaje se conserva como registro separado. |
| 13069 | 50 s, 99 m registrados y 94 m en recta. Los dos vecinos están cerca de los extremos, con pausas de unas 97 h y 28 h. | Candidato dudoso. La geometría es compatible y falta corroboración temporal con el corte propuesto. |
| 21722 | 99 s, 61 m registrados y 59 m en recta. Sale otro viaje a menos de 1 m del destino unos 3 min después. | Entra en el escenario amplio. Útil para medir sensibilidad al corte de 60 m. |
| 20721 | 50 s, 106 m registrados y solo 7 m entre extremos. Hay un viaje siguiente a 1 m, aproximadamente un minuto después. | Mantener incierto. Puede ser circular y el vecino cercano apenas distingue salida de llegada. |
| 11729 | 935 m registrados en 41 min, 875 m en recta y continuidad a 9 m y 4 m. | Útil para sensibilidad OD. La media de 1,36 km/h deja incierto el modo y el tiempo de marcha. |
| 23253 | 2 h 00 min 28 s, 2,31 km registrados y 1,47 km en recta. El siguiente sale a 3 m del destino. | Útil para sensibilidad OD. La duración por sí sola daría un resultado distinto 29 segundos antes. |
| 14376 | 3 h 11 min, 10,47 km registrados y 4,94 km en recta. Sin vecinos del mismo patinete. T13 identifica su destino como aislado. | Mantener incierto y comprobar con el operador si se dispone de trazas. |
| 21031 | 356 m en 50 s. Media registrada de 25,66 km/h y cota en recta de 20,61 km/h. El anterior termina a 27 m del origen. | Conservar el par OD para sensibilidad y marcar la velocidad. |
| 13504 | 3,54 km registrados en 209 s a 61,03 km/h. Incluso en recta exige 49,03 km/h de media. | Excluir del escenario de demanda de patinetes hasta aclarar el registro. |
| 22425 | Reserva de casi seis días. Se registran 1,29 km, pero el origen y el destino distan 11 m. | Incidencia. Su tiempo de cierre desvirtuaría inventario e importe. |

## Criterios finales recomendados

Para este CSV, la serie de demanda observada revisada suma los **229** rescates a los
**23 370** viajes publicados. La selección de **23 599** solicitudes puede usarse para
describir la demanda sin anclajes. Los 67 casos de sensibilidad OD, las sesiones casi
inmóviles y las incidencias se conservan con sus etiquetas, fuera de esa serie.

1. **Validar los campos que necesita cada análisis.** Comprobar duplicados, orden temporal, solapes y coordenadas. En febrero ninguno de estos controles estructurales provoca una exclusión. Comprobar que la velocidad coincide con distancia dividida por duración, o que el precio coincide con la tarifa, verifica la coherencia interna. El modo de movimiento, la trayectoria y el cobro efectivo requieren evidencia independiente. Si en otros datos solo falla el importe, conservar los extremos y revisar el registro para análisis económicos.
2. **Usar el minuto y los 100 m como alertas.** Para rescatar un corto, exigir de 20 a 7 200 s y de 2 a 25 km/h, límites incluidos. Admitir si la distancia registrada es de al menos 100 m y los extremos se separan al menos 75 m. También puede entrar con **60 m en recta y un enlace discriminante**, o **45 m y dos enlaces**. En sensibilidad, se suben o bajan estos tres cortes 15 m en bloque. Son umbrales definidos para esta muestra.
3. **Conservar los registros casi inmóviles como señal de servicio.** Para los casos cortos y lentos, si la distancia registrada baja de 25 m y el desplazamiento de 15 m, la evidencia de viaje útil es débil. Entre ellos hay 138 casos seguidos de otro viaje elegible del mismo equipo en cinco minutos y a menos de 30 m. Es una señal de posible reintento. El patinete es el mismo, la identidad del usuario se desconoce.
4. **Separar cobertura OD de ocupación y consumo en cierres o velocidades anómalos.** Hasta dos horas, un lento entra en la sensibilidad OD con 100 m en recta y dos apoyos, o 150 m y un apoyo. Para cierres de más de dos horas y menos de un día se piden 150 m y dos apoyos, o 500 m y un apoyo. Entre más de 25 y hasta 26 km/h, se conserva para sensibilidad OD si el desplazamiento recto mide al menos 100 m, su velocidad en recta es de hasta 25 km/h y hay un apoyo. La serie revisada conserva los 78 casos con paradas ya admitidos por T10. Conviene mantenerlos marcados al estimar ocupación y consumo, porque el tiempo de reserva puede incluir paradas.
5. **Tratar por separado los circulares y las reaperturas.** Una distancia pequeña entre extremos también se observa al volver al punto de inicio. Conviene conservar ese caso si la trayectoria o la descarga de batería corroboran la circulación. Con los totales actuales queda incierto. Para una serie de viajes enlazados, el análisis puede ensayar la unión, manteniendo el identificador de cada reserva. El enlace por tiempo y espacio por sí solo tampoco identifica al usuario.
6. **Validar si el viaje plausible sigue interesando con estaciones.** La limpieza comprueba el movimiento observado. La acogida de la red debe considerar el acceso a pie, el par de estaciones y el rodeo en una decisión posterior. En particular, simular una salida con retorno a la misma estación presupone un viaje circular, aunque los extremos observados de la reserva sean dos puntos distintos.

Como contraste, Gkavra y Susilo usan cortes de 1 min y 100 m en datos de Múnich. Heumann y colaboradores distinguen viajes circulares con descarga de batería, una variable que aquí falta. Sus métodos apoyan el uso de comprobaciones complementarias a los cortes cuando hay evidencia disponible. [Gkavra y Susilo](https://link.springer.com/article/10.1007/s11116-025-10665-y) · [Heumann et al.](https://www.mdpi.com/2071-1050/13/22/12527)

## Efecto en la red publicada

Se mantienen las 128 estaciones de T39, el umbral geométrico de 300 m, los 400 patinetes, los 978 anclajes y el rebalanceo de hasta 100 movimientos al día. Para escenarios con horarios utilizables se repite el simulador de inventario. La sensibilidad solo OD mide cobertura geométrica, sin simular devoluciones de hora dudosa. La energía es el equivalente de tracción a 13,5 Wh/km para viajes atendidos.

| Escenario | Solicitudes | Añadidas | Cubiertas | Cobertura | Atendidas | Energía en batería (kWh) |
|---|---:|---:|---:|---:|---:|---:|
| T10 publicada | 23 370 | 0 | 19 719 | 84,377 % | 18 861 | 520,33 |
| Rescate estricto | 23 564 | 194 | 19 884 | 84,383 % | 19 023 | 520,72 |
| Rescate propuesto | 23 599 | 229 | 19 913 | 84,381 % | 19 051 | 520,69 |
| Rescate amplio | 23 632 | 262 | 19 942 | 84,386 % | 19 079 | 520,72 |
| Rescate y casos solo OD | 23 666 | 296 | 19 973 | 84,395 % | — | — |
| Permisiva de T10 | 23 965 | 595 | 20 232 | 84,423 % | 19 346 | 521,77 |

El rescate propuesto suma **190 atendidos netos**. De los 229 registros nuevos, **194** quedan cubiertos y **188** son atendidos. Al cambiar las trayectorias del inventario, se atienden además dos solicitudes netas de las que ya pertenecían a la serie de referencia. La energía de tracción sube **0,36 kWh** en el mes y la cobertura de extremos pasa de **90,67 % a 90,64 %**. El resultado respalda la estabilidad de la red fija frente a la limpieza. Para concluir que la red de 128 sigue siendo la preferida entre todas las alternativas haría falta volver a optimizar y comparar.

De esos 194 viajes cubiertos, **163** tienen la misma estación más próxima en los dos extremos. Una prueba separada aplica el criterio de recorrido inferior a 2,5 veces la distancia original con el factor de rodeo de T15, sobre las mismas 128 ubicaciones. Solo **60 de 229** cumplen y **ninguno** con un par de estaciones distintas. Esto explica por qué conviene **recuperar los 229 para caracterizar el uso observado** y, para proyectar la demanda del sistema con anclajes, contrastar si el viaje sigue siendo útil después de caminar hasta las estaciones.

### Qué recuperados aportan desplazamientos entre estaciones

Se vuelven a medir los 229 por el grafo peatonal de T94 en las redes existentes de
128 y 102 estaciones. Las pruebas de radio y de rodeo se evalúan por separado.

| Red | Ambos extremos a menos de 500 m a pie | Cumplen el rodeo de 2,5 veces | Cumplen el rodeo con estaciones distintas | Cumplirían al incluir el circuito completo |
|---|---:|---:|---:|---:|
| 128 estaciones de referencia | 194 | 49 | 0 | 15 |
| 102 estaciones de T100 | 203 | 44 | 0 | 23 |

El criterio relativo publicado mide el tramo entre estaciones en recta. Si se usa la misma
estación, ese tramo vale cero y solo se cuenta la caminata de los extremos. Para la
última columna se ensaya una vuelta en patinete de la longitud observada completa y se
añade la caminata de los dos extremos. Los 15 y 23 son sensibilidades de ida y vuelta,
sin confirmación de que el usuario elegiría hacer un circuito.

Ninguno de los 229 cumple la definición exploratoria de circular de T15
(extremos a menos de 100 m y recorrido de al menos 500 m). Por tanto, en estas dos redes
se propone **recuperar los 229 como demanda observada** e **incorporar cero como viajes
adicionales entre estaciones** si se aplica el límite de rodeo de 2,5 veces. Los circuitos
deben contabilizarse cuando haya evidencia del uso circular y guardarse como sensibilidad
cuando solo sean admisibles por la geometría. Esta decisión separa la limpieza de la
aceptación y se puede reevaluar con otras ubicaciones o límites de acceso.

## Decisión sobre los viajes de menos de 2 km/h

Se revisan uno a uno los **157** viajes que incumplen solo la velocidad mínima. Se mira cuánto
se separan el principio y el final y si el viaje anterior y el siguiente del mismo patinete
encajan con esos puntos.

| Grupo | Criterio | Viajes | Decisión |
|---|---|---:|---|
| A | Menos de 100 m en recta | 62 | Fuera: no se puede saber si hubo viaje |
| B | Al menos 100 m y confirmado por los dos vecinos | 20 | **Cuentan para la ubicación (cobertura)** |
| C | Al menos 100 m y un solo vecino | 38 | Fuera |
| D | Al menos 100 m y ningún vecino | 37 | Fuera |

- Los 20 del grupo B **no** entran en inventario, flota, anclajes ni consumo: duran una mediana
  de 25 minutos y no se sabe cuánto estuvieron en marcha.
- Para la ubicación quedan 23 390 viajes (23 370 elegibles más 20). 19 de los 20 tienen
  estación a 300 m en los dos extremos y la cobertura pasa del 84,38 % al 84,39 %.
- La red de 128 estaciones sigue cumpliendo el 84 %. No se ha vuelto a optimizar.
- No cambian `config.yaml` ni la columna `elegible`: las demás fases usan los mismos viajes.

Detalle por viaje: [T10_lentos_revisados.csv](../resultados/tablas/exploracion/T10_lentos_revisados.csv).
Resumen: [T10_lentos_resumen.csv](../resultados/tablas/exploracion/T10_lentos_resumen.csv).
Se reproduce con `python exploracion/rescate_lentos.py`.

## Qué cambia si el objetivo es económico

El informe de T18 reproduce los 25 186 valores de `price` con **1 € más 0,15 € por
minuto de reserva**. El CSV permite calcular importes nominales. Para conocer el ingreso
real habría que conciliar esos importes con los cobros y devoluciones del operador.
Una sesión corta, circular o con paradas puede generar ingresos si se cobró.
Una reserva de varios días también puede estar registrada como incidencia y requerir
una devolución. Por ello, la elegibilidad de un viaje para dimensionar una red y su saldo
económico son dos campos independientes.

Los **1 816 excluidos** suman **13 213,90 €** nominales, el **17,29 %** de todo el
CSV. Los **112 excluidos de más de dos horas** concentran **10 143,81 €**. Los
10 de un día o más suponen **4 528,53 €** por sí solos. La concentración indica que
aplicar el filtro de movilidad a una cuenta de ingresos puede omitir importes relevantes.
Sumar todos los importes como cobros produciría una estimación igualmente dependiente
de cierres y cargos sin validar.

| Grupo de alquileres largos excluidos | Viajes | Importe nominal | Uso en la revisión |
|---|---:|---:|---|
| Exclusiones con evidencia suficiente para sensibilidad OD | 15 | 603,71 € | Candidatos al escenario económico |
| Otros con uno o dos extremos corroborados | 15 | 634,73 € | Añadir al escenario económico, incluso si son cortos o pueden ser circulares |
| Sin apoyos y con cierre en menos de un día | 72 | 4 376,84 € | Mantener el importe nominal y ensayar el efecto de incluirlos |
| Cierres de uno o más días | 10 | 4 528,53 € | Prioridad de conciliación. Ensayo de estrés |

Los **15 adicionales** a los que ya seleccionó el análisis OD son los `trip_id`
**1358, 3589, 4897, 5008, 6986, 8117, 9043, 9711, 13715, 14355, 16037, 17028, 17448,
19005 y 23068**. Para este escenario se conserva un largo de menos de un día si al
menos un extremo está corroborado. Por ejemplo, el `14355` tiene dos apoyos, 861 m
de recorrido, 54 m entre extremos y **23,68 €** nominales. Es candidato al escenario
económico aunque el desplazamiento recto se quede por debajo del umbral usado en OD.

### Ensayo con el inventario de la red de referencia

Se añaden alquileres largos a la serie de T10 y se simulan las 128 estaciones con radio de 300 m,
400 patinetes, 978 anclajes y el mismo rebalanceo. Se mantiene la ocupación durante el
tiempo de reserva, como hipótesis de que el patinete no estuvo disponible hasta el
cierre. Se comparan el importe nominal de las reservas atendidas y un escenario
que aplica un **tope hipotético de 19 € solo a los largos añadidos** (la tarifa
nominal hasta dos horas). El cambio incluye los viajes previamente elegibles que
se ganan o pierden al variar el inventario. Los importes son brutos y se presentan
antes de costes, impuestos y devoluciones.

| Largos añadidos a T10 | Largos atendidos | Cambio neto de viajes atendidos | Cambio de importe nominal | Cambio con tope hipotético |
|---|---:|---:|---:|---:|
| 15 de la sensibilidad OD | 14 | +7 | +563,65 € | +245,01 € |
| **30 con al menos un extremo corroborado** | **27** | **+23** | **+1 035,07 €** | **+503,58 €** |
| 102 con cierre antes de un día | 83 | +73 | +4 196,19 € | +1 538,52 € |
| 112, incluidos los multidía | 87 | +76 | +5 877,07 € | +1 615,64 € |

En el escenario de 30, los 27 largos atendidos suman **1 044,49 €** nominales y
ocupan **113,05 horas de patinete** acumuladas. Los demás viajes atendidos pasan de
18 861 a 18 857, con un saldo de **−9,42 €** de importe nominal. `9043` queda sin
patinete, y `17028` y `23253` quedan fuera de cobertura. El CSV de sensibilidad
incluye el resultado de cada largo. El salto del escenario de 102 al de 112 añade
cuatro largos atendidos y aumenta el importe nominal en **1 680,88 €**. Con el tope
hipotético el incremento es de **77,13 €**. Conviene comprobar el cobro efectivo
de los cierres de varios días antes de usarlos para escoger una red por beneficio.

### Decisión para el proyecto

- **Ingresos de la operación histórica.** Conservar en el inventario de importes todos
  los registros y sus motivos. Incluir como ingreso cobrado cualquier importe liquidado
  que confirme el operador, independientemente de la duración y la utilidad del viaje
  para la red. Con el CSV actual, el indicador disponible es el importe nominal.
- **Demanda e inventario de una red futura.** Usar los 30 como primera sensibilidad
  económica con respaldo, y los 102 y 112 como pruebas de amplitud. Para elegir una red
  por rentabilidad hay que comparar el importe esperado de los viajes que atendería,
  el coste de ocupar el patinete y los demás costes de operación. La prueba usa una red
  fija de 128 estaciones, y el umbral geométrico estima cobertura en esa red.
- **Energía.** La duración de reserva sirve para una hipótesis de indisponibilidad.
  Los Wh de tracción requieren distancia utilizable. Las horas de parada requieren
  un tratamiento propio si hay detalle de telemetría.

## Reproducir

Desde la raíz del proyecto:

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
$env:PYTHONIOENCODING = "utf-8"
.venv/Scripts/python.exe -X utf8 exploracion/auditoria_limpieza.py --pie
```

El programa exporta la auditoría completa y el impacto. `T10_viajes_a_recuperar.csv`
contiene únicamente los 229 `trip_id` seleccionados. Con `--pie` también escribe
`T10_rescate_acogida_a_pie.csv` con las comprobaciones por viaje y red. Todas las salidas
se generan en `datos/procesados/`, fuera de Git. La ejecución sin `--pie` prescinde
del grafo peatonal. La columna `dictamen_amplio` del expediente completo localiza el
siguiente grupo de cortos para sensibilidad.

Con el mismo entorno, `.venv/Scripts/python.exe -X utf8 exploracion/auditoria_ingresos.py`
genera `datos/procesados/T18_largos_revision_importes.csv`, que tiene los 112 IDs, y
`datos/procesados/T18_largos_impacto_economico.csv`, con los escenarios y sus saldos.
