# Conclusiones de la exploración (fase 0)

Decisiones que fija la fase 0 para las fases siguientes. Cada valor sale de una tabla o
figura generada por los notebooks de `exploracion/` (los ejecuta `ejecutar_todo.py`). Las
rutas son relativas a `resultados/`. Las mismas gráficas, interactivas, están en la
[web de resultados](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase0).
Las cifras que fijan parámetros se calculan con los 28 días de febrero. No se reserva
ninguna semana: con un solo mes, la última semana es la de más demanda y apartarla para
validar dejaría el diseño por debajo de lo que pide el final del mes. Los parámetros
acordados están en `config.yaml`.

Columnas de las tablas de decisiones: qué decide, valor propuesto, evidencia, periodo,
limitaciones y qué cambia en el [plan](PLAN.md).

## T10. Limpieza (Javier)

De 25 186 viajes quedan **23 370 elegibles (92,8 %)**. Ningún viaje se borra; los demás
llevan sus marcas en `motivo`.

La [auditoría posterior de las exclusiones](auditoria_limpieza.md) encuentra 229 viajes
cortos plausibles y 67 casos adicionales aprovechables para sensibilidad OD.
En la red fija, el rescate mantiene el 84,38 % de cobertura y suma 190 viajes atendidos
netos en la simulación. La serie de referencia conserva la limpieza publicada.

- **Datos estructuralmente limpios.** No hay nulos, duplicados ni solapes del mismo
  patinete. La duración, la velocidad y el precio cuadran en todos los viajes: el precio
  es exactamente `1 € + 0,15 €/min` y la velocidad `3,6 · dis / tt`. Ningún extremo cae
  fuera de Roma. Por eso solo se excluyen viajes por umbrales de comportamiento.
- **Embudo** (`tablas/exploracion/T10_embudo.csv`):
  - 112 viajes de más de 2 h;
  - 2 de más de 25 km/h;
  - 949 de menos de 60 s;
  - 596 más de menos de 100 m;
  - 157 más de menos de 2 km/h.
- **El pico de ~1 000 viajes a casi 0 km/h** del histograma es compatible con desbloqueos
  con poco o ningún movimiento. La auditoría posterior contrasta el desplazamiento
  entre extremos, la distancia recorrida y el historial de cada patinete.
  Ya los quitan las reglas de duración y distancia: de los 976 viajes por debajo de
  1 km/h, 894 caen por ellas y 22 son viajes con paradas (punto siguiente). Los 157 que
  añade la regla `vel_baja` recorren poco (mediana de 318 m) y duran mucho para esa
  distancia: mediana de 19,7 min. No se sabe cuánto de ese tiempo estuvo en movimiento;
  la revisión viaje a viaje está en `auditoria_limpieza.md`
  (`tablas/exploracion/T10_viajes_lentos.csv`).
- **Viajes con paradas** (apartado 4 del notebook, `tablas/exploracion/T10_viajes_con_paradas.csv`,
  `figuras/exploracion/T10_viajes_con_paradas`). Al revisar los excluidos por `vel_baja`
  y `tt_largo` aparecen desplazamientos reales en los que el usuario mantiene la reserva
  mientras para (una tienda, un monumento). Un viaje de **al menos 1 km** puede
  incumplir **una** de las dos reglas, no las dos: si es lento, debe durar como mucho
  2 h; si es largo, ir a 2 km/h o más y durar como mucho 2,5 h
  (`limpieza.viaje_con_paradas` en `config.yaml`). Recupera **78 viajes** (+0,3 %):
  - 68 lentos que recorren lo mismo que un viaje normal (mediana de 1 636 m frente a
    1 634 m) y acaban a 782 m en línea recta del origen (el 62 % a más de 500 m), pero
    duran 91 min en vez de 8 y dan más rodeo (2,0 frente a 1,4);
  - 10 largos de 2 h 0 min a 2 h 7 min, con 4,1 a 12,6 km a entre 2 y 6 km/h.

  Los 52 viajes de al menos 1 km que son a la vez largos y lentos siguen fuera: duran
  4 h 27 min de mediana (hasta 143 h) a 0,6 km/h y la mitad acaba a menos de 500 m del
  origen. Sin trayectorias no se ven las paradas; la excepción se apoya en la distancia
  recorrida y en el desplazamiento entre origen y destino.

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| Duración mínima | 60 s | `figuras/exploracion/T10_umbrales`, `T10_sensibilidad_umbrales` | Mes completo | La curva sube sin codo; 60 s es el criterio natural de "menos de un minuto no es un viaje" y excluye por sí solo el 3,8 % | Ninguno |
| Distancia mínima | 100 m | Mismas figuras | Mes completo | Por debajo de 25 m está el salto principal (3,7 %); a partir de 100 m la curva es lineal | Ninguno |
| Velocidad mínima | 2 km/h (regla nueva `vel_baja`) | Histograma de velocidad: valle entre el pico de desbloqueos y la distribución principal | Mes completo | Sus orígenes y destinos son reales; se pierde el 0,7 % de la demanda | Se añade al contrato de limpieza |
| Excepción para viajes con paradas | Con al menos 1 km, un viaje puede incumplir 2 km/h o 2 h (hasta 2,5 h), no las dos: 78 viajes vuelven a ser elegibles | `tablas/exploracion/T10_viajes_con_paradas.csv`, `figuras/exploracion/T10_viajes_con_paradas` | Mes completo | 1 km es un criterio prudente, no un corte natural; con 500 m entrarían 49 viajes lentos más (+0,2 %). Sin trayectorias no se ven las paradas | Entra en el contrato de limpieza; todas las fases parten de 23 370 viajes |
| Velocidad máxima | 25 km/h | `T10_sensibilidad_umbrales` | Mes completo | Solo 2 viajes; límite del patinete | Ninguno |
| Duración máxima | 2 h | `T10_sensibilidad_umbrales` | Mes completo | La curva se aplana a partir de 2 h (0,29 % por encima) | Ninguno |
| Sensibilidad a los umbrales | La cobertura de la red fija es estable | `tablas/exploracion/T10_comparacion_limpiezas.csv`, [auditoría por viaje](auditoria_limpieza.md#efecto-en-la-red-publicada) | Mes completo | La variante permisiva añade 595 solicitudes y deja la cobertura en el 84,42 %. El rescate con evidencia de movimiento añade 229 y deja la cobertura en el 84,38 %. Los escenarios tienen distintos grados de incertidumbre en las solicitudes añadidas | Comparar antes de cambiar la demanda de diseño |

## T11. Solapes y recolocaciones (Javier)

Se encadenan los 25 186 viajes de cada patinete (22 855 pares consecutivos) y se mide el
salto entre el final de un viaje y el inicio del siguiente.

- **Distribución con dos grupos.** El ruido de GPS (mediana 16,9 m, P75 57,8 m) y las
  recolocaciones (mediana 3,67 km) están separados por un valle casi vacío de unos 100 a
  500 m (`figuras/exploracion/T11_saltos`).
- **No son rebalanceos dentro del día.**
  - El patinete recolocado ha estado parado una mediana de **98,8 h**, frente a 5,8 h
    cuando no hay salto.
  - Solo el 0,9 % de las recolocaciones ocurre en menos de 6 h, y el 98,8 % incluye al
    menos una noche.
  - Encaja con recogidas para recarga o mantenimiento que devuelven el patinete días
    después a otro punto (`figuras/exploracion/T11_parado`).
- **Volumen.**
  - 5 111 recolocaciones en el mes (22,4 % de los pares consecutivos; 182,5 al día de media).
  - Afectan a 2 094 de los 2 331 patinetes.
  - La cifra es estable con el umbral: de 5 269 a 100 m a 4 683 a 1 km (`tablas/exploracion/T11_saltos_sensibilidad.csv`).
- **Dónde.**
  - Se recogen por todo el área de servicio y reaparecen en muchos menos puntos: 628 celdas H3 de resolución 10, frente a 1 972 donde se recogen (`T11_resumen.csv`, `figuras/exploracion/T11_mapa_recolocaciones`).
  - El saldo neto por celda está en `tablas/exploracion/T11_celdas_res8.csv`: la celda que más recibe gana 90 patinetes netos en el mes.
  - Medido con cuotas en resolución 9, las 20 celdas con más entregas reciben el 25,4 % de ellas. Las 20 principales de las recogidas reúnen el 13,9 % y las de los orígenes elegibles, el 18,0 % (`T11_concentracion_res9.csv`, figura `T11_concentracion`). El 93,5 % de las entregas cae a menos de 300 m de la red elegida (T30).
- **Viajes encadenados** (apartado 6). Son pares de viajes elegibles del mismo patinete en los que el segundo sale a menos de 50 m y como mucho 5 min después: hay 1 045, el 4,47 % de los elegibles.
  - No parecen trayectos partidos. El segundo sigue la dirección del primero en el 28,7 % de los pares y vuelve en el 47,3 %, frente a 20,3 % y 55,5 % en pares separados de 1 a 6 h. Uno de cada cinco es una ida y vuelta.
  - Las pausas dan un salto a los 20 min (145 pares de 20 a 21 min frente a 37–47 por minuto antes), seguramente por una regla de la aplicación.
  - Unirlos cambia la cobertura de la red en 0,1 puntos (T30) (`T11_encadenados.csv`, figura `T11_encadenados`).

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| Umbral de recolocación | 200 m | `T11_saltos`, `T11_saltos_sensibilidad.csv` | Mes completo | Son indicios: puede haber viajes fuera de la muestra o deriva de GPS | Ninguno |
| ¿Rebalanceaba el piloto? | Sí, pero con recogidas de varios días, no dentro del día | `T11_resumen.csv`, `T11_parado` | Mes completo | No hay registros del operador | El escenario de rebalanceo de la fase 1 se plantea nocturno; con estaciones de recarga desaparecen las recogidas para cargar |
| Saldo del operador por zona | Contrastar con el saldo de T14 | `T11_celdas_res8.csv` | Mes completo | Resolución 8 | Las celdas donde el operador entrega más son candidatas a más stock inicial |
| Viajes encadenados (≤ 50 m, ≤ 5 min) | Se mantienen como viajes separados | `T11_encadenados.csv`, `T30_robustez_encadenados.csv` | Mes completo | Sin identificador de usuario no se sabe si es la misma persona | Ninguno: la cobertura de la red cambia 0,1 puntos si se unen |

## T12. Patrones temporales y viajes simultáneos (Javier)

- **Volumen.**
  - 834,6 viajes al día de media en febrero, y la demanda crece durante el mes: 762,0 y 746,9 viajes al día en las dos primeras semanas, 884,9 y 944,9 en las dos últimas.
  - La tendencia es de +10,1 viajes al día por cada día, y la última semana (22–28/02) tiene un **18,4 %** más que las tres primeras (`tablas/exploracion/T12_resumen.csv`, `figuras/exploracion/T12_serie_diaria`). Por eso el diseño usa el mes completo.
  - El día con menos viajes es el domingo 07/02 (403), pendiente de la meteorología de T17.
- **Laborable frente a fin de semana.**
  - El volumen diario es el mismo (836,8 frente a 829,2), pero cambia la forma.
  - El laborable tiene una punta de mañana de 7 a 10 h (14,1 % de los viajes frente al 4,3 %) y su máximo a las 18 h.
  - El fin de semana concentra más en la punta de tarde (43,3 % frente a 37,4 %) y su máximo es a las 16 h.
  - Los dos perfiles difieren en un 12,3 % de los viajes (distancia de variación total) (`T12_perfil_horario`, `T12_calor_dia_hora`, `tablas/exploracion/T12_franjas.csv`).
- **Viajes simultáneos.**
  - Como mucho hay **44 viajes en curso a la vez** (28/02 a las 17:40).
  - El percentil 99 por minuto es 28 (`T12_simultaneos`).
  - Cada día se usan de media 510,1 patinetes distintos (máximo 654) de los 2 305 que aparecen en viajes elegibles.
- **Noche y toque de queda** (apartado 5). En febrero de 2021 rigió en toda Italia un toque de queda de 22 a 5 h. Solo se podía salir por trabajo, necesidad o salud: DPCM de 14/01/2021, art. 1, apartado 3 (GU Serie Generale n.º 11 de 15/01/2021, supl. ord. n.º 2).
  - Solo el 2,47 % de las salidas es de 22 a 5 h.
  - De 21 a 22 h las salidas caen un 60,0 % (de 985 a 394), frente al 30,1 % de 20 a 21 h. 172 viajes empiezan antes de las 22 h y acaban después (`T12_noche.csv`, figura `T12_noche`).

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| Franjas horarias | Madrugada 0–7, punta de mañana 7–10, mediodía 10–16, punta de tarde 16–20, noche 20–24 | `T12_perfil_horario`, `T12_franjas.csv` | Mes completo | Las provisionales encajan con los cambios del perfil; se fijan como definitivas | Ninguno: ya están en `config.yaml` |
| Tipos de día | Separar laborable y fin de semana en las matrices OD y en el simulador | `T12_perfil_horario`, `T12_calor_dia_hora` | Mes completo | Solo hay 8 días de fin de semana en el mes | Ninguno |
| Cota inferior de la flota | 44 patinetes (máximo de viajes en curso) | `T12_simultaneos_diarios.csv` | Mes completo | Es una cota muy floja | El tamaño de flota lo decidirá dónde hacen falta patinetes, no cuántos se usan a la vez: la simulación de inventario por estación es la que manda |
| Crecimiento de la demanda | La última semana tiene un 18,4 % más de viajes al día que las tres primeras: el diseño usa el mes completo | `T12_viajes_diarios.csv`, `T12_resumen.csv` | Mes completo | Crecimiento de un mes de invierno | Ninguna semana se aparta; T30, T32 y T34 miden el diseño semana a semana |
| Demanda nocturna | Es la de un mes con toque de queda de 22 a 5 h: no se extrapola | `T12_noche.csv`, DPCM 14/01/2021 | Mes completo | No hay un mes sin restricciones para comparar | Limitación en la memoria; la estación nocturna recibe poca energía en este escenario |

## T13. Densidad de orígenes y destinos (Alejandro)

Viajes elegibles de febrero (23 370) con el origen y el destino en celdas H3
(`exploracion/T13_densidad.ipynb`).

| Resolución | Área media | Arista media | Celdas con demanda | Mediana de extremos por celda | Celdas para el 50 / 80 / 90 / 95 % de los extremos | Extremos en el 10 / 20 % de celdas más usadas |
|---|---|---|---|---|---|---|
| 8 | 0,74 km² | 531 m | 112 | 259 | 19 / 45 / 61 / 72 | 37,4 % / 56,6 % |
| 9 | 0,105 km² | 201 m | 615 | 44 | 95 / 229 / 317 / 386 | 37,7 % / 58,4 % |

Fuentes: `tablas/exploracion/T13_resoluciones_h3.csv`, `T13_concentracion.csv` y
`T13_densidad_celdas.csv`; figuras `figuras/exploracion/T13_densidad_res8` y `T13_concentracion`.

- **Puntos aislados.** Con el criterio de la tarea (celda de resolución 8 con 2 extremos o menos
  en el mes y a más de 1 km de una celda con 10 o más) sale un solo extremo, el destino del
  viaje `trip_id` 14376, que ya está excluido por `tt_largo` (`T13_puntos_aislados.csv`,
  `T13_puntos_aislados_resumen.csv`, figura `T13_puntos_aislados`).

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| Resolución de los candidatos a estación | Resolución 9 (arista de 201 m, del orden del radio de acceso). La 8 se queda para mapas, saldos y matrices O-D | `T13_resoluciones_h3.csv` | Mes completo | La arista es un valor medio de H3 | Añade la resolución 9 para los candidatos de T24 |
| Rango de estaciones del barrido | Área de las celdas de resolución 9 que reúnen del 80 al 95 % de los extremos, cubierta con círculos de radio R en malla hexagonal: **233–392 estaciones con 200 m, 149–251 con 250 m, 104–174 con 300 m y 59–98 con 400 m** | `T13_estaciones_orden_magnitud.csv` | Mes completo | Es una cuenta de área, no una localización: supone demanda uniforme dentro de cada celda | Fija el rango de k de T25–T28 para cada radio |
| Marca `fuera_de_zona` | No hace falta otra regla: el único extremo aislado ya no es elegible | `T13_puntos_aislados.csv` | Mes, todos los viajes | Umbrales de la tarea, sin calibrar | Ninguno |
| ¿Está la demanda limitada por la oferta? | **No en las celdas con más salidas.** En las 30 principales de resolución 9, la mediana del tiempo sin ningún patinete esperando es del 6,5 % de 8 a 21 h (máximo 26,1 %). Las celdas con más salidas se vacían menos (Spearman −0,48). La flota está en viaje el 0,28 % del tiempo, con 1,64 viajes por patinete activo y día | `T13_oferta_celdas.csv`, figura `T13_oferta` | Mes completo | Cota superior: no cuenta los patinetes recién entregados. 17 de las 100 celdas analizadas pasan más del 25 % del tiempo vacías | La demanda observada es la de diseño; en las celdas periféricas puede estar recortada (limitación) |

## T14. Saldo neto por zona (Alejandro)

Saldo O − D por celda de resolución 8 en febrero (`exploracion/T14_saldo.ipynb`). Solo cuentan
las celdas con al menos 30 extremos: 93 de 112, con el 99,54 % de los extremos. Si una celda
estuviera equilibrada, cada extremo sería origen o destino al 50 % y `saldo_rel` tendría una
desviación típica de 1/√n, que con n = 30 es 0,18; por debajo, el ruido domina.

- **Emisoras y receptoras.** 38 celdas emisoras, 52 receptoras y 3 equilibradas; 22 tienen un
  desequilibrio mayor que dos desviaciones típicas del caso equilibrado (`T14_resumen.csv`,
  `T14_saldo_celdas.csv`, figura `T14_saldo`).
- **Persistencia.** En las 10 celdas con más saldo absoluto, el saldo acumulado tiene el mismo
  signo que el total en el 75–100 % de los días (el 100 % en siete de ellas): crece sin volver a
  cero (`T14_persistencia.csv`, figura `T14_saldo_acumulado`).
- **Cota inferior del rebalanceo** (suma de |saldo| de todas las celdas cada día, entre 2):
  - resolución 8: **103,1 patinetes/día de media y 138 como máximo** (12,5 % de los viajes);
  - resolución 9: 228,3 y 285,5 (27,7 %);
  - la parte estructural (saldo del mes repartido por día) es de 42,1 y 101,7
    patinetes/día (`T14_resumen.csv`, `T14_rebalanceo_diario.csv`).
- **Franjas.** En la punta de mañana el flujo neto desplaza 29,7 patinetes/día, el 31,5 % de
  sus salidas; mediodía y punta de tarde desplazan 26,6 y 27,4, pero solo el 8,8 % y el 8,4 %
  de las suyas. El centro recibe patinetes por la mañana y los devuelve por la tarde
  (`T14_desequilibrio_franjas.csv`, figura `T14_saldo_franjas`).
- **Respuesta a la pregunta abierta sobre T11.** Sí coinciden. Con todos los viajes del mes, las entregas
  netas del operador por celda siguen al saldo O − D de los viajes: Spearman de 0,89 y
  pendiente de 0,75 en 115 celdas. Las recolocaciones compensan el 62,1 % del saldo
  (`T14_saldo_frente_operador.csv`, figura `T14_saldo_frente_operador`). La celda en la que el
  operador entrega más (`881e805089fffff`) es también la principal emisora de T14.

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| ¿Hace falta rebalanceo? | **Sí.** El saldo es estructural y el piloto ya lo compensaba con las recogidas del operador | `T14_persistencia.csv`, `T14_saldo_frente_operador.csv` | Mes completo | Saldo por celda, no por estación | El rebalanceo nocturno es parte del escenario base de T32–T33, no una ampliación |
| Orden de magnitud diario | **Unos 100 patinetes/día** en resolución 8 y unos 230 en resolución 9 (cota inferior) | `T14_resumen.csv` | Mes completo | Por celda, no por estación; no cuenta los desequilibrios dentro del día | Capacidad de traslado de T33 |
| Zonas con más anclajes (receptoras) | La principal es `881e8052adfffff` (41,905 N, 12,480 E; entre San Pedro y Termini, al norte del Coliseo), con −3,6 patinetes/día | `T14_saldo_celdas.csv`, figura `T14_saldo` | Mes completo | Celdas de 0,74 km² | Más anclajes libres que stock inicial en T32 |
| Zonas con más stock inicial (emisoras) | La principal es `881e805089fffff` (41,874 N, 12,522 E; al sureste del Coliseo), con +3,7 patinetes/día, y varias celdas del sur | ídem | Mes completo | ídem | Más stock inicial en T32 |
| Franjas del desequilibrio | Sobre todo la punta de mañana, en proporción a sus salidas; el desequilibrio se invierte por la tarde | `T14_desequilibrio_franjas.csv` | Mes completo | El saldo diario esconde la inversión | El simulador debe trabajar por franjas o en continuo |

## T15. Recorridos y radios de acceso (Alejandro)

Viajes elegibles de febrero (`exploracion/T15_recorridos.ipynb`).

| Variable | P5 | P25 | Mediana | P75 | P95 | P99 |
|---|---|---|---|---|---|---|
| Distancia recorrida (m) | 351 | 895 | 1 635 | 2 832 | 5 288 | 7 501 |
| Duración (s) | 121 | 279 | 490 | 870 | 1 719 | 3 230 |
| Velocidad media (km/h) | 5,0 | 9,3 | 12,5 | 15,3 | 18,5 | 20,2 |
| Distancia en línea recta (m) | 108 | 501 | 955 | 1 722 | 3 312 | 4 844 |

Fuentes: `tablas/exploracion/T15_distribuciones.csv` y figura `figuras/exploracion/T15_distribuciones`.
Las medianas por franja y tipo de día están en `T15_medianas_franja_tipo_dia.csv`.

- **Rodeo** (`dis_m` / línea recta, viajes con línea recta de 200 m o más): mediana **1,331**,
  P25 1,187, P75 1,657 y P95 4,60, en 21 294 viajes (`T15_resumen.csv`, figura `T15_rodeo`).
- **Viajes circulares** (línea recta < 100 m y `dis_m` ≥ 500 m): 840, el **3,59 %**.
- **Radios de acceso.** Caso peor: R en cada extremo; caso medio: 2R/3 en cada extremo. Ambos
  por el rodeo y a 1,3 m/s (`T15_radios_acceso.csv`, figura `T15_radios_acceso`):

| R | Andar tarda más que el viaje, caso peor | Ídem, caso medio | `dis_m` ≤ 2R | Andar todo el trayecto es más rápido, caso medio |
|---|---|---|---|---|
| 150 m | 28,78 % | 15,01 % | 3,60 % | 29,56 % |
| 200 m | 41,22 % | 24,74 % | 6,50 % | 34,02 % |
| 250 m | 52,17 % | 33,62 % | 9,61 % | 38,51 % |
| 300 m | 60,04 % | 41,22 % | 13,15 % | 43,41 % |
| 400 m | 72,47 % | 54,76 % | 21,26 % | 52,34 % |
| 500 m | 80,92 % | 64,62 % | 28,91 % | 59,67 % |

Velocidad a pie: 1,3 m/s, dentro del rango de 1,24–1,43 m/s de velocidad normal de los adultos
de 20 a 69 años recogido por Bohannon, R. W. y Andrews, A. W. (2011), «Normal walking speed: a
descriptive meta-analysis», *Physiotherapy* 97(3), 182–189,
[doi:10.1016/j.physio.2010.12.004](https://doi.org/10.1016/j.physio.2010.12.004). Es una hipótesis.

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| Factor de rodeo | 1,331 como hipótesis para pasar de línea recta a distancia andando | `T15_resumen.csv`, figura `T15_rodeo` | Mes completo | Es el rodeo del patinete, no el del peatón; la cola larga son paseos. T29 lo contrasta con la red peatonal. `config.yaml` conserva 1,329, el valor de la primera versión, hasta acordar el cambio | Las distancias de acceso de T25–T28 pueden multiplicarse por este factor |
| Radios del barrido | **Mantener 200 y 300 m, añadir 250 m y dejar 400 m como sensibilidad.** Con 400 m, en el caso medio el 54,76 % de los viajes tardaría más andando a las estaciones que en el propio viaje, y el 21,26 % recorre menos de 2R | `T15_radios_acceso.csv` | Mes completo | Velocidad a pie como hipótesis; compara tiempos, no la utilidad de cada usuario | `movilidad.radios_acceso_m` pasa a [200, 250, 300, 400] |
| Demanda que deja de tener sentido con estaciones | En el caso medio, el 24,74 % de los viajes con 200 m y el 41,22 % con 300 m; andar todo el trayecto sería más rápido en el 34,02 % y el 43,41 % | `T15_radios_acceso.csv` | Mes completo | Los paseos (rodeo alto) inflan el último indicador | Informar la cobertura junto con la demanda que seguiría usando el servicio |
| Viajes circulares | 3,59 % de los viajes cumplen el indicador de circular de T15 | `T15_resumen.csv` | Mes completo | Extremos a menos de 100 m y recorrido de al menos 500 m. La estación de origen y destino depende de la asignación. | El simulador debe admitir origen y destino iguales |

## T16. Energía de referencia por patinete y día (Alejandro)

Modelo del enunciado: `energia_wh = 13,5 × dis_m / 1000`, con batería de 576 Wh
(`exploracion/T16_energia_referencia.ipynb`). Un viaje de 2 km da 27 Wh. La suma por viaje coincide
con la suma por patinete, por patinete y día, por día de la flota y por celda de destino, con
diferencia 0 Wh (`tablas/exploracion/T16_comprobacion.csv`).

| Indicador (febrero) | Valor | Fuente |
|---|---|---|
| Energía por viaje: mediana, P95 y máximo | 22,1, 71,4 y 246,6 Wh (3,8 %, 12,4 % y 42,8 % de la batería) | `T16_viaje_distribucion.csv` |
| Viajes de más de 576 Wh | 0 | ídem |
| Energía por patinete y día con viajes: media, P95 y máximo | 45,9, 124,5 y 298,1 Wh | `T16_patinete_dia_resumen.csv` |
| Patinete-día por encima del 50 / 80 / 100 % de la batería | 0,01 % / 0 % / 0 % | ídem |
| Ciclos equivalentes por patinete: media y máximo | 0,494 y 1,623 | `T16_patinete_resumen.csv` |
| Patinetes que agotarían la batería sin recargar | 5,7 % | ídem |
| Autonomía (batería / Wh medios por día en servicio): P10, mediana y P90 | 23,7, 45,5 y 119 días | ídem, figura `T16_distribuciones` |
| Flota: media y máximo diarios | **23,4 y 30,1 kWh/día** (40,6 y 52,3 cargas completas) | `T16_resumen.csv`, `T16_flota_diaria.csv`, figura `T16_flota_diaria` |
| Celda de destino de resolución 8: máximo y mediana | **0,97 y 0,15 kWh/día** | `T16_resumen.csv`, `T16_energia_celdas_top20.csv`, figura `T16_energia_celdas` |
| Energía que llega de 10 a 16 h / de 16 a 24 h / el resto del día | **34,05 % / 55,24 % / 10,72 %** | `T16_resumen.csv`, `T16_perfil_horario.csv`, figura `T16_perfil_horario` |
| Modelo físico en llano y sin aceleraciones (97,5 kg; rodadura 0,010–0,020; área·Cd 0,40–0,70 m²) | 4,7–11,8 Wh/km; caso central 7,0 Wh/km a la velocidad media de cada viaje y 9,0 Wh/km a 20 km/h | `T16_modelo_fisico.csv`, figura `T16_modelo_fisico` |

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| Frecuencia de recarga | **Cada varios días** con el uso observado: ningún patinete-día pasa del 80 % de la batería y la autonomía mediana es de 45,5 días | `T16_patinete_dia_resumen.csv`, `T16_patinete_resumen.csv` | Mes completo | Supone la batería entera utilizable y llena en el primer viaje del mes. Con una flota simulada menor cada patinete hará más viajes | Recalcular con la flota de T34; el estado de carga de T35 solo limitará si la flota baja mucho |
| Energía por estación | **De décimas de kWh a 1 kWh al día**: la celda de resolución 8 que más recibe llega a 0,97 kWh/día | `T16_energia_celdas_top20.csv` | Mes completo | Supone que se recarga donde se deja el patinete; una estación cubrirá menos área que una celda de resolución 8 | Fija la escala de PVWatts y de la batería en T52–T55 |
| Energía en horas de sol | Un tercio llega de 10 a 16 h y más de la mitad de 16 a 24 h | `T16_perfil_horario.csv` | Mes completo | Hora de llegada, no de carga | Con carga inmediata, la batería de la estación debe guardar unos dos tercios de la energía; la carga inteligente de T56 es la alternativa |
| Consumo de referencia | **Se mantienen 13,5 Wh/km**, por encima de todos los casos del modelo físico en llano: es conservador | `T16_modelo_fisico.csv` | Mes completo | Parámetros supuestos; sin pendientes ni aceleraciones | El modelo completo es el de T41–T43 |

**Contraste posterior.** T41 reutiliza el cálculo en llano de T16. T42 y T43 añaden desnivel
neto, densidad horaria y una escala calibrada con febrero. T44 comprueba cómo cambia la
demanda por estación aun con totales parecidos. Los 13,5 Wh/km siguen siendo la
referencia de recarga. [Cierre de consumo](#cierre-de-consumo-t40t46)

## T17. Meteorología y días anómalos (Alejandro)

Lluvia, temperatura y viento de Roma centro según la API histórica de Open-Meteo (modelo
`best_match`: ECMWF IFS, ERA5 y ERA5-Land; licencia CC BY 4.0), guardados en
`datos/externos/meteorologia/` con sus metadatos (`exploracion/T17_meteorologia.ipynb`).

| Semana | Viajes al día | Frente a la media del mes | Lluvia | Días con más de 1 mm | Temperatura media | Viento máximo diario medio |
|---|---|---|---|---|---|---|
| 1 (1–7/02) | 762,0 | −8,7 % | 27,3 mm | 2 | 11,6 °C | 16,8 km/h |
| 2 (8–14/02) | 746,9 | −10,5 % | 48,2 mm | 4 | 9,1 °C | 24,8 km/h |
| 3 (15–21/02) | 884,9 | +6,0 % | 0,2 mm | 0 | 7,2 °C | 13,2 km/h |
| 4 (22–28/02) | 944,9 | +13,2 % | 0 mm | 0 | 10,9 °C | 13,5 km/h |

Fuente: `tablas/exploracion/T17_semanas.csv` y `T17_resumen.csv`.

| Indicador | Valor | Fuente |
|---|---|---|
| Spearman viajes diarios–lluvia (n = 28) | −0,56 (laborables −0,59 con n = 20; fin de semana −0,46 con n = 8) | `T17_correlaciones.csv`, figura `T17_dispersion` |
| Spearman viajes diarios–temperatura media (n = 28) | 0,04 | ídem |
| Viajes en horas con lluvia frente a la misma hora y tipo de día sin lluvia (± 7 días) | 0,69 (laborables 0,88; fin de semana 0,48), en 42 horas | `T17_lluvia_horaria_resumen.csv` |
| Días por debajo del 70 % de la mediana de su tipo de día | Solo el **07/02**: 403 viajes (46,6 % de la mediana), con 24,6 mm y 21 horas de lluvia | `T17_dias_anomalos.csv`, figura `T17_viajes_lluvia` |
| Pendiente de los viajes diarios en el mes | 10,1 viajes/día cada día (error típico 2,9), un 8,5 % de la media por semana | `T17_tendencia.csv` |
| Pendiente con fin de semana / añadiendo lluvia y temperatura | 10,6 (e. t. 3,0) / 7,6 (e. t. 2,5) viajes/día cada día | ídem |
| Spearman viajes–viento máximo en fin de semana (n = 8): simple / descontando la lluvia / quitando un día | −0,88 / −0,86 / de −0,82 a −0,93; viento y lluvia solo se asocian en 0,38 | `T17_viento_diario.csv`, figura `T17_viento` |
| Efecto de +10 km/h de viento en los viajes por hora, con la lluvia en el mismo modelo | Fin de semana −14 % entre días (IC 95 %: −23 a −5) y −16 % dentro del día; laborables −7 % y −4 %, sin diferencia clara con cero | `T17_viento_horario.csv` |
| Horas secas con ≥ 20 km/h frente a horas secas en calma (< 10 km/h) | Fin de semana 0,76 en 22 horas, todas del 13 y el 14/02 | `T17_viento_horas_secas.csv` |

Con 28 días, las correlaciones son orientativas. La celda del reanálisis está a 6,1 km del punto
pedido (`T17_resumen.csv`).

**Viento frente a lluvia (apartado 6 del notebook).** La asociación del viento con menos
viajes de fin de semana se mantiene al controlar la lluvia, la temperatura y la tendencia.
El resultado depende del episodio frío y ventoso del 13–14/02. El 14/02 tuvo 721 viajes
sin lluvia, frente a 889–1 048 en los fines de semana secos y en calma. El simulador
conserva la demanda observada y marca ese episodio y el 07/02 como tiempo adverso.

**Respuesta a la pregunta abierta sobre el 07/02 y el crecimiento.** La lluvia explica el 07/02 y parte del crecimiento: al
añadir lluvia y temperatura, la pendiente del mes baja de 10,6 a 7,6 viajes/día cada día, pero
no desaparece.

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| ¿Excluir algún día? | **No excluir ninguno** de la localización ni de las matrices. El 07/02 (lluvia) y el 13–14/02 (viento fuerte y frío) son demanda real de tiempo adverso: se marcan y no se usan como días de diseño ni como días tipo | `T17_dias_anomalos.csv`, `T17_viento_fines_de_semana.csv` | Mes | Solo el 07/02 baja del 70 % de la mediana; el 13 y el 14/02 se quedan en el 82–83 % | Marcarlos como días de tiempo adverso en el simulador |
| ¿Entra el viento en el simulador? | Se conserva la demanda observada. Los 10 km/h adicionales se asocian con un 14 % menos de viajes de fin de semana en el modelo que controla la lluvia. | `T17_viento_diario.csv`, `T17_viento_horario.csv`, `T17_viento_horas_secas.csv` | Mes | Un episodio. Los errores típicos suponen horas independientes. | Marcar los días adversos para elegir jornadas representativas. |
| ¿Con qué periodo se diseña? | **Con el mes completo.** Las dos últimas semanas, secas, tienen la demanda más alta (la cuarta, un 13,2 % sobre la media). Apartar una semana para validar dejaría fuera esa demanda y, con un solo mes, no da una prueba fuera de muestra fiable | `T17_semanas.csv`, `T17_tendencia.csv` | Mes | n = 28 con cuatro variables; el tiempo explica parte del crecimiento, no todo | T25–T39 y T41–T50 usan los 28 días; T30 y T32–T34 miden la variación semana a semana |
| Restricciones por COVID | Toque de queda nacional de 22 a 5 h todo el mes (DPCM de 14/01/2021, art. 1.3), igual en todas las semanas | Texto del DPCM en la Gazzetta Ufficiale; `T12_noche.csv` | Mes | Solo se ha leído el toque de queda, no el resto de medidas de la zona de Lacio | Limitación de la noche en la memoria (T12) |
| Zona horaria de los datos | **Local (Europe/Rome)**. La caída de salidas más fuerte es de 21 a 22 h, cuando empieza el toque de queda. Desplazar la lluvia ±1 h no distingue: el 78,6 % de las horas con lluvia sigue lloviendo la hora siguiente | `T12_noche.csv`, `T17_desfase_lluvia.csv`, figura `T17_desfase_lluvia` | Mes | La prueba de la lluvia no discrimina | Ninguno |

## T18. Tarifa e importe nominal

La tarifa de **1 € por desbloqueo y 0,15 €/min**, calculada sobre los segundos
registrados, reproduce los **25 186 precios** dentro de la tolerancia de T10.
Los 23 370 viajes elegibles suman **63 205,67 €** de los 76 419,57 € registrados.
El **17,3 % del importe bruto** queda en registros excluidos. Los 122 registros
de más de dos horas suman 10 335,96 €; 10 de ellos son viajes con paradas y siguen
siendo elegibles.
En febrero el importe elegible es de **2 257,35 €/día**. Para comparar escenarios, se sumará el precio nominal de los
viajes elegibles atendidos. Los cobros, descuentos y costes quedan fuera de este cálculo.
[Notebook](../exploracion/T18_tarifa_ingresos.ipynb) · [Resumen](../resultados/tablas/exploracion/T18_resumen.csv)

La [auditoría económica posterior](auditoria_limpieza.md#qué-cambia-si-el-objetivo-es-económico)
conserva los importes nominales descartados para conciliación. El escenario de 30 alquileres
largos con respaldo añade 23 atendidos netos y 503,58 € de importe nominal tras aplicar
un tope hipotético de dos horas a los alquileres incorporados. El importe cobrado no está
registrado en los datos.

## T19. Cierre de la exploración

La fase de diseño usa la limpieza principal y los 28 días de febrero. No se reserva
ninguna semana: con un solo mes, la última semana es la de más demanda y apartarla
dejaría el diseño por debajo de lo que pide el final del mes, sin dar a cambio una
prueba fuera de muestra fiable. La variación entre semanas se mide después sobre las
redes ya elegidas (T30, T32 y T34).

| Decisión para las siguientes fases | Evidencia de la exploración | Aplicación en el diseño |
|---|---|---|
| Diseñar con los **23 370** viajes elegibles de febrero | T10 deja 23 370 viajes elegibles de 25 186. La limpieza permisiva altera poco las medianas y la concentración. | Mantener la limpieza principal y repetir la sensibilidad con los indicadores de la red elegida. |
| Modelar cinco franjas y dos tipos de día | T12 muestra perfiles de salida distintos. El máximo simultáneo fue de 44 viajes. | Separar perfiles del simulador. Calcular el stock y los anclajes por estación con la secuencia de salidas y llegadas. |
| Usar H3 de resolución 9 para emplazamientos y 8 para diagnóstico espacial | T13 sitúa la arista media de resolución 9 cerca de 201 m. T15 compara radios de 200, 250 y 300 m y añade 400 m como sensibilidad. | Construir T24 con la demanda de febrero. Barrer los rangos de T13 con margen del 20 % y medir acceso en cada extremo del viaje. |
| Simular rebalanceo nocturno de 100 patinetes por día | T11 detecta recolocaciones y T14 encuentra saldos zonales persistentes. | Comparar 0, 100 y 220 movimientos con la misma red y medir rechazos, distancia y déficit residual. |
| Conservar los días de tiempo adverso | T17 identifica el 07/02 por lluvia y el 13–14/02 por viento y frío. La última semana tuvo un 18,4 % más de viajes diarios que las tres primeras. | Marcar esos días al elegir jornadas representativas y mantenerlos en los recuentos. Medir el diseño semana a semana. |
| Mantener referencias de energía e importe por viaje | T16 estima 23,4 kWh/día de tracción con la flota observada. T18 verifica el precio nominal por desbloqueo y tiempo. | Recalcular las dos magnitudes sobre los viajes atendidos y usar la energía por estación para dimensionar la recarga. |

Los radios describen acceso geométrico. La elección de red exige comprobar rutas
a pie donde haya barreras, además de simular inventario.
[Parámetros](../config.yaml) · [Plan de movilidad](PLAN.md#4-movilidad-y-flota)

### Contraste de Javier sobre T13–T17

| Tarea | Comprobación | Aplicación |
|---|---|---|
| T13 | La arista media en H3 de resolución 9 es 200,8 m. Hay demanda en 615 celdas de esa resolución. | Construir los candidatos con la demanda de febrero. [Resoluciones](../resultados/tablas/exploracion/T13_resoluciones_h3.csv) · [Concentración](../resultados/tablas/exploracion/T13_concentracion.csv) |
| T14 | Las cotas medias de recolocación son 103,1 y 228,3 patinetes/día en H3 de resoluciones 8 y 9. El saldo que compensa el operador es el 62,1 %. | Usar 100 como referencia y 220 como sensibilidad. La evidencia describe balances entre celdas. T33 mide los traslados de la red simulada. [Saldo y cotas](../resultados/tablas/exploracion/T14_resumen.csv) |
| T15 | El cociente mediano entre recorrido registrado y recta es 1,331. A 300 m, el tiempo estimado de acceso con la hipótesis de distancia media supera la duración observada del viaje en el 41,22 % de los viajes. | Comparar radios en el diseño y comprobar el acceso por calles en los sectores de T29. [Rodeo](../resultados/tablas/exploracion/T15_resumen.csv) · [Radios](../resultados/tablas/exploracion/T15_radios_acceso.csv) |
| T16 | A 13,5 Wh/km, la flota observada consume 23,4 kWh/día en febrero y 27,2 en la última semana. | Usar T44 para calcular la recarga de los viajes atendidos por la red. [Energía observada](../resultados/tablas/exploracion/T16_resumen.csv) |
| T17 | La demanda media pasa de 762,0 viajes/día en la primera semana a 944,9 en la última. El 07/02 registra 24,6 mm de lluvia y 403 viajes. | Conservar las jornadas y documentar que el mes tiene un cambio de volumen y de tiempo meteorológico entre semanas. [Semanas](../resultados/tablas/exploracion/T17_semanas.csv) · [Día anómalo](../resultados/tablas/exploracion/T17_dias_anomalos.csv) |

La comprobación de Javier queda documentada con las tablas vigentes.
Con los dos contrastes, T19 queda cerrada.

### Contraste sobre T10–T12 y T18

Las cifras se recalculan desde el CSV bruto con las reglas reescritas a partir de
`config.yaml`, sin usar el código del proyecto ([script](../exploracion/contraste_t19.py)).

| Tarea | Comprobación | Resultado |
|---|---|---|
| T10 | Elegibilidad de los 25 186 viajes con los umbrales y la excepción de los viajes con paradas | 23 370 elegibles, 78 de ellos con paradas. Coincide viaje a viaje con `viajes_limpios.parquet` |
| T11 | Salto entre viajes consecutivos de cada patinete | 22 855 encadenamientos, ningún solape, salto mediano de 16,9 m y 5 111 recolocaciones de más de 200 m |
| T12 | Medias diarias, día mínimo y viajes simultáneos | 834,6 viajes al día en febrero; la última semana, con 944,9, tiene un 18,4 % más que las tres primeras. Mínimo el 07/02 con 403. Máximo de 44 viajes a la vez, muestreando cada minuto |
| T18 | Tarifa e importes | Ningún precio fuera de la tolerancia de 0,01 €; 63 205,67 € elegibles de 76 419,57 € (17,3 % en registros excluidos) |

El aumento de la demanda en la última semana se cita en todo el proyecto como
**+18,4 %** frente a las tres primeras (944,857 / 797,905 viajes al día).

## T20. Primera matriz O-D en H3 (Alejandro)

Viajes elegibles de febrero agregados por celda de origen y de destino de resolución 8
(`movilidad/T20_matrices_od.ipynb`).

| Indicador | Valor | Fuente |
|---|---|---|
| Celdas de origen / de destino / pares con viajes | 104 / 112 / 2 457 | `tablas/movilidad/T20_resumen.csv`, `T20_od_res8.csv` |
| Viajes que empiezan y acaban en la misma celda | **21,2 %** | ídem |
| Viajes en los 20 pares más frecuentes | 14,3 % | ídem, `T20_pares_top20.csv`, `T20_pares_top20_entre_celdas.csv` |
| Viajes entre las 30 celdas con más extremos | 50,6 % | ídem, `T20_celdas_top30.csv`, figura `figuras/movilidad/T20_od_top30` |
| Asimetría de los pares entre celdas distintas (Σ\|M − Mᵀ\| / viajes entre celdas) | 0,204, frente a 0,178 esperable por azar (cociente 1,15) | ídem, `T20_asimetria_pares_top10.csv` |
| Cambio del reparto entre pares de una semana a la siguiente (TVD) | 30,4–30,8 %, frente a 25,0–26,1 % solo por azar (de +4,7 a +5,4 puntos). Entre semanas más alejadas, de +6,6 a +8,5 puntos. Entre dos semanas, el 85,6–87,9 % de los viajes va por pares ya vistos | `T20_estabilidad_pares.csv`, figura `T20_estabilidad_pares` |

| Decisión | Valor propuesto | Evidencia | Periodo | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|---|
| ¿Hay corredores asimétricos? | No: cada par es casi simétrico (1,15 veces lo esperable por azar). El saldo de T14 es la suma de muchos pares pequeños | `T20_resumen.csv` | Mes completo | Resolución 8 | El rebalanceo se plantea por zonas, no por corredores |
| Viajes intrazonales | El 21,2 % no sale de su celda de resolución 8 | ídem | Mes completo | Depende de la resolución | Con radios de 300 m o más, parte de ellos empezarían y acabarían en la misma estación |
| Estabilidad de los pares | El reparto deriva poco a poco a lo largo del mes, sin saltos entre semanas, pero cada par por separado es sobre todo ruido | `T20_estabilidad_pares.csv` | Semanas de febrero | Cuatro semanas | La red se diseña y se valida con extremos y cobertura OD; las matrices se usan agregadas (T21–T22) |

## T21. Matrices OD por municipios y zonas urbanísticas

En febrero, **23 346 de 23 370 viajes elegibles** tienen ambos extremos asignados
en las dos divisiones de Istat. Las matrices completas incluyen los otros
24 viajes en la categoría «Sin asignar».

| División | Viajes dentro de la misma unidad | Proporción sobre viajes asignados |
|---|---:|---:|
| Municipio | 17 184 | 73,6 % |
| Zona urbanística | 9 769 | 41,8 % |
| H3, resolución 8 | 4 954 | 21,2 % |

El mayor flujo entre municipios va del **VII al I (749 viajes)** y el regreso
registra 707. El porcentaje intrazonal depende de la escala, por lo que conviene
usar los municipios para resumir los intercambios y las zonas urbanísticas o H3
para describir los desplazamientos locales. La asignación usa la cartografía
de Istat del 31/12/2021. [Notebook de T21](../movilidad/T21_matrices_od_administrativas.ipynb) · [Tablas](../resultados/tablas/movilidad)

## T22. Matrices OD por franja y tipo de día

Se generaron 30 matrices al cruzar tres divisiones territoriales, cinco franjas
de salida y dos tipos de día, con los viajes de febrero. En las tres divisiones se
recuperan los mismos totales por corte, incluidos los extremos sin asignar de T21.
La franja de 7 a 10 h tiene **117,8 viajes por laborable** y **35,6
por día de fin de semana**. Se conservan perfiles separados para el simulador.
[Notebook de T22](../movilidad/T22_matrices_od_temporales.ipynb) · [Resumen por franja](../resultados/tablas/movilidad/T22_segmentos.csv)

## T23. Indicadores OD y líneas de deseo

En febrero, los diez pares de celdas con más viajes en ambos sentidos
concentran **el 10,2 %** de los viajes entre celdas H3. La asimetría agregada
es del **20,4 %** frente al **17,8 %** esperado si los dos sentidos de cada
par fueran equiprobables. El simulador podrá usar los saldos por par y franja
para estimar dónde y cuándo hace falta rebalancear. El mapa conecta los
centros de celda y ajusta el grosor al volumen total de ida y vuelta.
[Notebook de T23](../movilidad/T23_indicadores_lineas_deseo.ipynb) · [Indicadores por corte](../resultados/tablas/movilidad/T23_indicadores.csv)

## T24. Catálogo de candidatos para localización

Los **46 740 extremos** de febrero se reparten en **615 celdas H3 de resolución 9**.
Siete centros caen en agua cartografiada y se sustituyen por el extremo observado
en tierra más cercano al centro de la misma celda. Las 615 posiciones pasan al
barrido. Hay **65** con avisos cartográficos, entre cercanía al río (20) y cercanía
a vías con restricciones (47), con dos coincidencias. La separación mínima
entre posiciones es de 250 m. El catálogo conserva las coordenadas originales,
la corrección y el estado de revisión urbana.
La ficha cartográfica muestra el contorno de la celda, las coordenadas de cálculo,
la distancia al candidato vecino y la vía con nombre más próxima en la cartografía.
El mapa de detalle amplía la celda desplazada con mayor demanda y une el centro H3
con la posición propuesta. Las marcas de proximidad orientan la revisión sobre el terreno.
El estudio de ubicación añade candidatos más finos (H3 10 y 11 en puntos donde ya se
dejan patinetes) porque, con radios de 300 m, dos celdas de resolución 9 contiguas se
pisan ([estudio](estudio_ubicacion.md)).
[Catálogo](../resultados/tablas/movilidad/T24_candidatos.csv) · [Mapa de T24](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t24) · [Fuente cartográfica](../datos/externos/osm/osm_roma_2026-11-19.meta.json)

## T25. Líneas base comparables

Se calcularon **126 redes** de K-medoids y K-means ajustado a candidatos, que
dan **174** evaluaciones al cruzar tamaños y radios, todas con los viajes de febrero.
A 300 m con 143 estaciones, K-medoids cubre ambos extremos del **60,5 %** de los
viajes y K-means del **59,7 %**. Con 209 estaciones la mejor de las dos redes llega
al **75,5 %**. El objetivo del 84 % solo se alcanza a 200 m, desde 370 estaciones
con K-medoids y 380 con K-means. El número de estaciones estimado por área en
T13 sirve para acotar el barrido. La cobertura conjunta de un viaje se mide
directamente sobre sus dos extremos y será el objetivo de la comparación de T26–T28.
La superposición de los métodos muestra los emplazamientos compartidos y exclusivos
para cada radio y tamaño. Los gráficos distinguen viajes con ambos extremos cubiertos,
uno solo y ninguno. Para cada red se asigna cada extremo a su estación más cercana
y se publican los conteos por estación de los viajes con cobertura completa. La suma
de salidas y la de llegadas coinciden por separado con el total de viajes cubiertos.
[Barrido](../resultados/tablas/movilidad/T25_barrido.csv) · [Redes](../resultados/tablas/movilidad/T25_redes.csv) · [Comparación 3D](https://javiersaguar.github.io/PIDS-Proyecto3/#/mapa/localizacion)

## T26. Mínimo de estaciones para cubrir viajes completos

Se exigen **19 631 de los 23 370 viajes** de febrero (el 84 %, el objetivo que sale
de la norma de la TTC; ver [objetivo de cobertura](objetivo_cobertura.md)). Las
variables binarias abren emplazamientos de T24. Cada grupo OD cuenta en proporción
a su multiplicidad si se abre al menos un candidato de su conjunto de origen y
uno de su conjunto de destino. Se valida cada solución factible sobre los
viajes originales.

Se comparte una variable por conjunto de acceso, se relajan las aperturas a
fracciones y se verifica la cota dual con aritmética entera. Esto acota el
mínimo por abajo. La solución factible lo acota por arriba. La auditoría
aplica ambos criterios al catálogo existente y a los viajes de febrero.

| Radio | Voraz por extremos | Cota inicial | Cota auditada | Factible | Margen sobre 19 631 viajes |
|---:|---:|---:|---:|---:|---:|
| 200 m | 326 | 323 | 323 | 323 | +20 |
| 250 m | 257 | 106 | 254 | 255 | +1 |
| 300 m | 185 | 67 | 177 | 183 | +39 |
| 400 m (sensibilidad) | 98 | 35 | 87 | 97 | +80 |

El mínimo está certificado a 200 m. A 300 m, **177–183 estaciones** deja por
resolver hasta seis estaciones. [Auditoría](../resultados/tablas/movilidad/T26_certificados.csv) · [T26 en la web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t26)

## T27. Cobertura y distancias con presupuesto fijo

MCLP maximiza el recuento de viajes completos para un número fijo de estaciones.
La p-mediana minimiza la distancia media ponderada por la demanda de las
celdas. Su cota relaja las asignaciones lejanas y el coste factible usa la
distancia completa. La comparación vuelve a medir todos los métodos sobre
los mismos extremos originales. El P90 del cuadro incluye extremos de
viajes fuera de radio.

| Método a 300 m y 183 estaciones | Viajes completos en febrero | Cobertura | P90 de acceso |
|---|---:|---:|---:|
| MCLP | 19 670 | 84,17 % | 294,3 m |
| Voraz por extremos | 19 553 | 83,67 % | 294,6 m |
| P-mediana | 17 318 | 74,10 % | 358,7 m |

MCLP recupera **117 viajes completos** frente al voraz. La mejor red MCLP
conocida en ese presupuesto cubre 19 670 y la cota dual auditada limita el
máximo a 19 928, una diferencia de 258 viajes. La web permite repetir la
comparación para cada presupuesto ensayado y consultar el desglose en cero,
uno y dos extremos cubiertos. [Resultados](../resultados/tablas/movilidad/T27_resultados.csv) · [Cotas de MCLP](../resultados/tablas/movilidad/T27_certificados.csv) · [T27 en la web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t27)

## T28. Frente de Pareto y elección

La red sale del [estudio de ubicación](estudio_ubicacion.md): cobertura parcial con una
separación mínima entre estaciones de S = 1,25 R sobre candidatos H3 11, resuelta con un
MILP en la vecindad de las mejores redes conocidas, ubicación exacta de cada estación sin
perder viajes cubiertos y, al final, un ajuste de unos metros a espacio público y hacia
paradas de transporte ([ajuste accesible](estudio_ubicacion.md#5-ajuste-a-sitios-accesibles)). El objetivo es el **84 %** de los viajes con los dos extremos
cubiertos, el menor que cumple la norma de acceso de la TTC
([objetivo de cobertura](objetivo_cobertura.md)). Todo con los viajes de febrero completo.

| Finalista | Estaciones (cota) | Radio y separación | Viajes cubiertos | Extremos cubiertos | P90 | Área solapada | Vecino más cercano |
|---|---:|---|---:|---:|---:|---:|---:|
| **Elegida** | **128** (124) | 300 m, 375 m | 84,38 % | 90,67 % | 296,7 m | 6,2 % | 383 m |
| Menos estaciones | 102 | 350 m, 475 m | 84,03 % | 90,49 % | 346,9 m | 6,3 % | 477 m |
| Radio menor | 174 (171) | 250 m, 312 m | 84,01 % | 90,34 % | 248,3 m | 5,6 % | 332 m |

La red anterior del 80 % tenía 159 estaciones y un 20,7 % del área solapada. En la
comparación multicriterio (estaciones, solape, viajes atendidos y acceso a pie a 400 m,
TOPSIS con 10 000 juegos de pesos) la elegida tiene la mejor puntuación con pesos iguales
(0,83) y gana el 95,3 % de los sorteos entre las redes de 300 m. La de 350 m gana más
sorteos en total (36,8 % frente a 28,1 %) por tener menos estaciones, pero 350 m en recta
son unos 466 m andando y solo deja el 60,9 % de los viajes comparables a menos de 400 m a
pie (76,0 % la elegida): no cumple la norma.
[Finalistas](../resultados/tablas/movilidad/T28_finalistas.csv) · [Decisión](../resultados/tablas/movilidad/T28_ubicacion_decision.csv) · [T28 en la web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t28)

## T29. Cuánto acceso se pierde al caminar

En Tíber y Termini se mide la ruta peatonal por OpenStreetMap. Con el mismo límite de 300 m:

| Sector | Viajes comparables | En recta | A pie | Diferencia | Pierde solo el origen | Pierde solo el destino | Pierde los dos |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ambos | 1 400 | 90,7 % | 33,5 % | −57,2 pp | 321 | 273 | 207 |

El P90 a pie de los extremos es de **437 m**. Con el límite de la norma, 400 m andando, la
cobertura a pie sube al **75,4 %**: los 300 m en recta se corresponden con unos 400 m a pie
en el conjunto de Roma, pero en estos dos sectores, con río y vías de tren, el rodeo es mayor.
El ajuste a sitios accesibles baja el acceso a pie a 300 m (del 40,2 al 33,5 %) y apenas a
400 m (del 76,5 al 75,4 %): las estaciones salen de patios y aceras interiores a calles y
paradas, algo más lejos de algunos extremos.
[Rutas](../resultados/tablas/movilidad/T29_cobertura_peatonal.csv) · [Sensibilidad](../resultados/tablas/movilidad/T29_sensibilidad_radio.csv)

## T30. Variación de la cobertura en el mes

Sin semana apartada, la estabilidad se mide por días, semanas y franjas. La red elegida
cubre el **84,38 %** del mes:

- Por semanas: 84,46 %, 85,39 %, 84,44 % y **83,46 %** (la 4.ª, la de más demanda).
- Por días: del **80,56 %** (28/02) al 89,08 % (07/02), desviación de 1,93 puntos; 9 días
  quedan bajo el 84 %. Correlación entre viajes del día y cobertura: −0,64.
- Peor franja: madrugada de los laborables, 82,00 %.
- Orígenes cubiertos 92,09 %, destinos 89,26 %; distancia media de acceso 224 m.

**Robustez.** Si se unen los viajes encadenados de T11 (22 325 viajes), la cobertura pasa
del 84,38 % al 84,59 %. El 93,8 % de las entregas del operador queda a menos de 300 m de una
estación, frente al 92,1 % de los orígenes y al 84,2 % de las recogidas.
[Mes](../resultados/tablas/movilidad/T30_cobertura_mes.csv) · [Semanas](../resultados/tablas/movilidad/T30_cobertura_semanal.csv) · [Variación](../resultados/tablas/movilidad/T30_variacion.csv) · [Robustez](../resultados/tablas/movilidad/T30_robustez_encadenados.csv)

## T32. Stock inicial y anclajes por estación

El simulador (`movilidad/inventario.py`) procesa las solicitudes de febrero en orden
temporal: llegada antes que salida en el mismo segundo, reserva del anclaje de destino,
desvío a otra estación dentro del radio y, cada noche a las 4 h, hasta 100 recolocaciones
hacia el stock de diseño. Catorce pruebas comprueban estas reglas.

- Criterio fijado antes: el menor cuantil que atiende el 95 % de los viajes cubiertos.
  Lo cumple el **P90**: **978 anclajes** (3–16 por estación, mediana 7) y 484 patinetes de
  diseño atienden el 96,8 %; el P85 se queda en el 94,5 %.
- Con esos anclajes basta una flota de **400 patinetes** (T34): 18 861 viajes atendidos
  (**95,6 %**), 688 rechazos sin patinete y 170 sin anclaje. 117 viajes se desvían 52 m de
  media; sin desvío se atendería el 95,0 %.
- Sin rebalanceo ni el P100 llega al objetivo (87,1 %). Con 220 recolocaciones por noche el
  diseño sube al 97,3 %.
- El límite de 100 se agota en 19 de 27 noches; cada patinete hace 1,68 viajes al día.
- Por semanas, la misma red y flota atienden del 94,9 % (3.ª) al 96,6 % (1.ª).

[Catálogo](../resultados/tablas/movilidad/T32_estaciones.csv) · [Barrido](../resultados/tablas/movilidad/T32_dimensionado.csv) · [Semanas](../resultados/tablas/movilidad/T32_semanas.csv) · [T32 en la web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t32)

## T34. Curva de flota frente a nivel de servicio (Alejandro)

Con los anclajes de T32, se barre la flota de 150 a 900 de 25 en 25.

- **400 patinetes** es la menor flota que llega al 95 % (95,6 %); con 375, 94,9 %.
- El máximo es el 96,7 % con 475. Con más flota el servicio baja (88,3 % con 700) porque
  los rechazos sin anclaje pasan de 170 a 2 259: flota y anclajes se dimensionan juntos.
- Sin rebalanceo el máximo es el 84,5 % (475 patinetes): el rebalanceo vale unos 12 puntos.
- En la semana de menos servicio (la 3.ª), 400 patinetes atienden el 94,9 % y los 484 del
  diseño, el 96,2 %.

[Curva](../resultados/tablas/movilidad/T34_curva_flota.csv) · [Comparación por semanas](../resultados/tablas/movilidad/T34_comparacion.csv)

## T31. Asignación de viajes a estaciones y matriz estación → estación (Alejandro)

De 23 370 solicitudes se atienden 18 861 (80,7 %); 688 sin patinete, 170 sin anclaje y
3 651 (15,6 %) sin cobertura. La estación queda de media a 187 m en el origen y en el
destino (P90 de 273 m; unos 249 m a pie). Los viajes cubiertos usan 3 881 de los 16 384
pares posibles (23,7 %); los diez más fuertes suman el 4,2 % y el 14,1 % vuelve a su
estación. La asimetría (30,2 %) es poco mayor que la del azar (25,9 %). El saldo de la
punta de mañana y el de la tarde tienen un Spearman de −0,46 en los laborables. Los 858
rechazos están repartidos: las diez estaciones con más suman el 19,1 %.
[Conciliación](../resultados/tablas/movilidad/T31_conciliacion.csv) · [Matriz](../resultados/tablas/movilidad/T31_matriz_estaciones.csv)

## T33. Política y coste del rebalanceo nocturno

La regla por déficit mueve primero hacia la estación más alejada de su stock de diseño. La
de beneficio marginal repone primero donde es más probable que una unidad más evite un
déficit. Ambas toman el donante con excedente más cercano.

| Política y límite | Atendidos | % de los cubiertos | km equivalentes en el mes |
|---|---:|---:|---:|
| Sin rebalanceo | 16 406 | 83,2 % | 0 |
| Déficit, 100 | 18 861 | 95,6 % | 3 527,63 |
| **Beneficio marginal, 100** | **18 885** | **95,8 %** | **3 488,76** |
| Déficit, 220 | 18 920 | 95,9 % | 4 088,38 |
| Beneficio marginal, 220 | 18 920 | 95,9 % | 3 986,26 |

Con el mes completo, la regla marginal es la opción que llega al 95 % con menos kilómetros:
atiende 24 viajes más y recorre 39 km menos que la de déficit. Se propone para la operación.
T31, T32 y T34 se dimensionaron con la regla por déficit y no se rehacen: con la marginal el
servicio tiene algo más de margen.
[Políticas](../resultados/tablas/movilidad/T33_politicas.csv) · [Noches](../resultados/tablas/movilidad/T33_noches.csv)

## T35. Si la carga limita los viajes

| Caso | Atendidos | Sin batería | Primer rechazo |
|---|---:|---:|---|
| Carga en anclaje y reserva del 20 % | 18 861 | 0 | — |
| Consumo doble | 18 855 | 5 | día 13,5 |
| Sin recarga en los anclajes | 7 059 | 12 509 | día 1,8 |

Con carga en anclaje quedan 0,140 kWh por reponer al cierre. Sin recarga el servicio cae
al 35,8 % de los viajes cubiertos: **la carga en la propia estación es imprescindible**.
[Casos](../resultados/tablas/movilidad/T35_carga.csv)

## T36. Evidencia de cobertura y flujos en 3D

El mapa 3D muestra la cobertura OD y el servicio por celda de origen y los flujos de viajes
atendidos de la red elegida en febrero.
[Celdas](../resultados/tablas/movilidad/T36_cobertura_operativa.csv) · [Flujos](../resultados/tablas/movilidad/T36_flujos_operativos.csv)

## T37. Acceso de las zonas peor cubiertas

Se toman las **8 zonas urbanísticas** del cuartil peor servido entre las que tienen al
menos 100 salidas. Con el mismo presupuesto y la separación mínima, cambiar **5
estaciones** sube su cobertura media del 57,48 % al **59,79 %** (+2,31 pp), pero la red
territorial atiende 18 770 viajes, 91 menos que la elegida. Se conserva como alternativa ante
un objetivo explícito de acceso. T37 y T38 parten de las posiciones anteriores al ajuste
accesible, que no se les aplica.
[Zonas](../resultados/tablas/movilidad/T37_zonas.csv) · [Intercambios](../resultados/tablas/movilidad/T37_T38_intercambios.csv)

## T38. Cinco cierres críticos

Se cierran, uno a uno, los cinco emplazamientos con más viajes cubiertos en su franja
punta, con desvíos permitidos dentro del radio. La variante redundante conserva esos cinco
sitios, el objetivo y la separación mínima, y elige **7 intercambios** que maximizan los
viajes que siguen cubiertos al cerrar cada sitio. Pierde **81 viajes netos** en la suma de
las ventanas frente a **84** de la elegida. Con las estaciones separadas al menos 375 m
queda poco solape que aprovechar: la redundancia que daban las estaciones vecinas de la red
anterior (que reducía las pérdidas a la mitad) desaparece al exigir la separación.
[Cierres](../resultados/tablas/movilidad/T38_cierres.csv) · [Red redundante](../resultados/tablas/movilidad/T38_redundante.csv)

## T39. Redes comparables para operación y recarga

Misma flota (400), mismos 978 anclajes y mismo rebalanceo:

| Red | Estaciones | Atendidos | % de los cubiertos | kWh/día | Pico de la red (kW) | Pico de una estación (kW) | Cuota de las 10 primeras |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Elegida** | 128 | 18 861 | 95,65 % | 18,58 | 3,80 | 0,51 | 18,06 % |
| Territorial (T37) | 128 | 18 770 | 95,47 % | 18,50 | 3,86 | 0,51 | 17,87 % |
| Redundante (T38) | 128 | 18 764 | 95,41 % | 18,49 | 3,86 | 0,51 | 17,91 % |
| 350 m | 102 | 19 209 | 97,82 % | 19,09 | 3,90 | 0,63 | 22,80 % |
| 250 m | 174 | 18 006 | 91,72 % | 17,70 | 3,60 | 0,57 | 14,12 % |

Las tres redes de 128 estaciones quedan **a menos de 0,25 puntos**; la elegida, ya ajustada,
atiende algo más. La de 350 m
atiende más porque reparte la misma flota entre menos estaciones, pero no cumple la norma de
acceso a pie; la de 250 m atiende menos. La elegida se mantiene porque se fijó en T28 antes
de medir el servicio y sobre ella se dimensionaron T31–T34.
[Redes](../resultados/tablas/movilidad/T39_redes.csv) · [Estaciones](../resultados/tablas/movilidad/T39_estaciones.csv)

## Cierre de la fase 1

Se adopta la red de **128 estaciones con radio geométrico de 300 m y separación mínima de
375 m**, con **400 patinetes** y **978 anclajes**, y cada estación en espacio público y lo
más cerca posible de una parada. Cubre el 84,38 % de los viajes de febrero y deja el 90,7 %
de los extremos a menos de 300 m, como pide la norma de la TTC. Atiende el 95,6 % de los
viajes cubiertos (80,7 % de las solicitudes) y el 94,9 % en la semana de menos servicio. El
rebalanceo nocturno de 100 patinetes vale unos 12 puntos de servicio; la regla de beneficio
marginal atiende algo más con 39 km menos al mes. La carga en el anclaje es imprescindible.
La demanda equivalente de recarga es de 18,58 kWh/día, con un pico de 3,80 kW en la red.

## T80–T81. Reparto de anclajes y despliegue por etapas

Con la flota y los 978 anclajes fijos, se trasladan 10 anclajes entre estaciones:

| Estrategia | Viajes recuperados en el mes | Por anclaje |
|---|---:|---:|
| Búsqueda voraz por beneficio | 28 | 2,8 |
| A las estaciones más usadas | 5 | 0,5 |

Los traslados se eligen y se miden con el mismo mes, así que la ganancia es un máximo
optimista: el reparto de T32 ya está cerca de su óptimo y se mantiene.

El despliegue por etapas empieza con **652 anclajes** (un 33 % menos, módulos de 4) y pierde
2 694 viajes en el mes frente al despliegue completo, casi todos por devoluciones sin hueco
(3 123 rechazos sin anclaje frente a 170). Al final de cada semana se simula esa semana y se
añade un módulo a las estaciones saturadas. Tras **4 ampliaciones** (81 módulos, 976
anclajes) la diferencia baja a **115 viajes**; cada módulo recupera 31,8 viajes en el mes.
[Traslados](../resultados/tablas/movilidad/T80_anclajes.csv) · [Etapas](../resultados/tablas/movilidad/T81_etapas.csv) · [Ampliaciones](../resultados/tablas/movilidad/T81_ampliaciones.csv)

## Cierre de consumo T40–T46

### T40. Control del modelo de referencia

La distancia registrada convierte 2 km en **27 Wh** a 13,5 Wh/km. La tabla tiene los
23 370 viajes de febrero. El máximo por viaje en A es **246,62 Wh** y todos caben dentro de
576 Wh. La comparación usa exactamente los mismos IDs de la limpieza.
[Tabla por viaje](../resultados/tablas/consumo/T40_energia_viaje.csv)

### T41. Modelo físico y meteorología

Se usa la masa de 22,5 kg del patinete (enunciado), 75 kg de usuario, los
coeficientes de rodadura y aerodinámica de T16, rendimiento de tracción
0,80 con transmisión incluida y descarga de batería 0,95. Los rangos
0,010–0,020 de rodadura y 0,40–0,70 m² de CdA son hipótesis del modelo.
Se usa la velocidad media de cada viaje y la ley del gas ideal para el
aire seco con temperatura y presión horarias. La electrónica de a bordo añade **3 W**
durante el viaje, también en las bajadas (hipótesis; T46 la mueve entre 0 y 10 W). No se
modela regeneración ni arranques.

El viento de Open-Meteo se mide a 10 m y se lleva a la altura del conductor (1,2 m) con el
perfil logarítmico neutro y una rugosidad de 0,5 m (guía WMO-No. 8). Queda como escenario:
con él, B da **13,67 Wh/km** en febrero.
[Hipótesis](../consumo/config.yaml) · [Intensidades](../resultados/tablas/consumo/T41_intensidades.csv) · [Ecuaciones de fuerzas](https://doi.org/10.3390/su15118976) · [Ficha meteorológica](../datos/externos/meteorologia/open-meteo_roma_presion_viento.meta.json)

### T42. Desnivel O–D

GLO-30 Public aporta un DSM de **1 segundo de arco** referido a EGM2008. El 95 % de los
desniveles absolutos entre extremos no supera **37,0 m**. La pendiente añade **13,67 kWh**
al B físico del mes antes de la calibración. El desnivel neto omite ascensos intermedios.
[Ficha del archivo](../datos/externos/elevacion/copernicus_glo30_roma.meta.json) · [Indicadores](../resultados/tablas/consumo/T42_desnivel.csv)

### T43. Calibración y discrepancias

El B físico da 6,96 Wh/km en llano y 7,55 Wh/km en el caso central. La escala
**k = 1,8573** multiplica solo la rodadura y el aire y se resuelve con febrero para que B
dé 13,5 Wh/km. Recoge arranques, frenadas, rodeos y pérdidas omitidas. El desnivel
conserva su trabajo físico y la electrónica su potencia, así que ningún viaje queda en
0 Wh: 312 bajan sin tracción y solo gastan la electrónica, frente a los 1 131 que quedaban
en cero al escalar toda la energía. La diferencia absoluta media entre A y B es de
**5,31 Wh por viaje**. Los escenarios bajo y alto acotan la intensidad en
9,39–17,62 Wh/km.
[Calibración](../resultados/tablas/consumo/T43_calibracion.csv) · [Velocidad y desnivel](../resultados/tablas/consumo/T43_velocidad_desnivel.csv) · [Mayores diferencias](../resultados/tablas/consumo/T43_mayores_diferencias.csv)

### T44. Consumo observado y demanda de la red

La vista observada incluye todos los viajes elegibles; la simulada toma las devoluciones
atendidas por T39 y supone recarga en el destino, con perfiles en cuartos de hora.

| Indicador (febrero, red elegida) | Modelo A | Modelo B |
|---|---:|---:|
| Energía observada (kWh) | 655,21 | 655,21 |
| Tracción imputada a destinos (kWh) | 520,33 | 518,32 |
| Demanda por día natural (kWh/día) | 18,58 | 18,51 |
| Pico simultáneo de la red (kW) | 3,80 | 3,42 |
| Mayor pico individual (W) | 510,4 | 483,0 |
| Estación de mayor energía | 8b1e8050cd2bfff (11,02 kWh) | 8b1e8052a231fff (11,83 kWh) |

Se atienden 18 861 viajes y 4 509 quedan sin destino de recarga en la red (134,88 kWh con
A). Las sumas por viaje, patinete y destino concuerdan. La estación de mayor energía cambia
con el modelo por el desnivel (T46). El orden por energía tiene Spearman 0,971, con las
diez primeras estaciones en común; con B el pico local es mayor en 33 estaciones,
aunque A da el pico simultáneo de red mayor.
[Conciliación](../resultados/tablas/consumo/T44_conciliacion.csv) · [Demanda](../resultados/tablas/consumo/T44_resumen.csv) · [Ranking](../resultados/tablas/consumo/T44_ranking.csv)

### T45. Estado de carga

Con los 400 patinetes, 978 anclajes y la reserva del 20 % de T35, cada batería empieza
llena y se sigue todo febrero. Los mínimos son **41,20 % con A y 41,75 % con B**, sin
rechazos por batería ni unidades bajo la reserva.
[Mínimos y rechazos](../resultados/tablas/consumo/T45_resultados.csv) · [Traza por unidad](../resultados/tablas/consumo/T45_traza.csv.gz)

### T46. Sensibilidad

Se mueve un parámetro cada vez y se vuelve a resolver la escala para que febrero dé
13,5 Wh/km, así que cambia el reparto entre viajes y estaciones, no el total.

| Caso | Estación máxima | kWh/día de esa estación | Pico de la red (kW) |
|---|---|---:|---:|
| Central (B) | 8b1e8052a231fff | 0,423 | 3,42 |
| Rodadura, CdA, masa, rendimiento, electrónica, viento | 8b1e8052a231fff | 0,418–0,429 | 3,35–3,52 |
| Sin desnivel | 8b1e8050cd2bfff | 0,391 | 3,44 |
| Velocidad de crucero | 8b1e8052a231fff | 0,408 | 3,67 |
| Calibración sobre toda la energía | 8b1e8052a231fff | 0,460 | 3,36 |
| Coeficiente de referencia −20 % / +20 % | 8b1e8052a231fff | 0,347 / 0,499 | 2,83 / 4,02 |

Los parámetros físicos mueven la energía de la estación máxima como mucho un 7,6 % (sin
desnivel) y el pico de la red un 7,3 % (velocidad de crucero); el orden de las estaciones
apenas cambia (Spearman ≥ 0,971). Sin desnivel, B elige la misma estación que A. El
coeficiente de referencia es lo que más pesa: un ±20 % mueve todo en la misma proporción.
[Tornado](../resultados/tablas/consumo/T46_tornado.csv) · [Figura](../resultados/figuras/consumo/T46_tornado.png) · [Notebook](../consumo/T46_sensibilidad.ipynb)

### Decisiones para la fase 3

| Decisión | Valor | Evidencia | Limitaciones | Qué cambia en el plan |
|---|---|---|---|---|
| Demanda base | Modelo A, 13,5 Wh/km | Referencia del enunciado y mayor pico simultáneo (3,80 frente a 3,42 kW) | Energía en el lado batería | T50 aplica el rendimiento del cargador a las llegadas de A |
| Sensibilidad local | B calibrado con k = 1,8573 sobre rodadura y aire | La estación con más energía cambia por el desnivel; el orden general se mantiene (Spearman 0,971) | Desnivel neto, velocidad media y coeficientes de T16 | Contrastar por estación con B al escoger el emplazamiento |
| Estaciones a vigilar en T51 | 8b1e8050cd2bfff (máxima con A) y 8b1e8052a231fff (máxima con B) | T44 y T46 | — | Incluirlas entre los emplazamientos que compara T51 |
| Margen de demanda | ±20 % sobre el coeficiente de referencia | T46: la física mueve menos de un 8 % la estación máxima; la referencia, en proporción | El ±20 % es un contraste, no una medida | Probar el dimensionado de T54–T55 con ese margen |
| Imputación de recarga | Estación donde termina cada viaje atendido | Energía por destino conciliada con viajes e integración de perfiles | Carga sin limitación de suministro | T50 lee la tabla T44 por llegada |
| Margen de despacho | Reserva del 20 % de T35 | Cero rechazos por batería con carga en anclaje | Potencia de la estación pendiente de recarga | Mantener la reserva en la comparación eléctrica |

## Preguntas de la exploración ya respondidas

- ¿Coincide el saldo de T14 con las entregas netas del operador de T11? **Sí** (T14):
  Spearman de 0,89 y pendiente de 0,75; las recolocaciones compensan el 62,1 % del saldo.
  El rebalanceo nocturno es imprescindible en la simulación.
- ¿Explica la meteorología el 07/02 y el crecimiento del mes? **El 07/02 sí y el
  crecimiento solo en parte** (T17): el 07/02 tuvo 24,6 mm y 21 horas de lluvia, y la
  pendiente del mes baja de 10,6 a 7,6 viajes/día por día al añadir lluvia y temperatura.
- ¿Recorta la falta de patinetes la demanda observada? **No donde está la mayoría de los viajes** (T13): las celdas con más salidas pasan sin patinetes una mediana del 5,7 % de las horas de día, y es una cota superior.
- ¿Hay trayectos partidos en dos viajes? **Pocos** (T11): de los 1 045 pares encadenados, solo unos 90 siguen la dirección del primero más de lo esperable, y unirlos no cambia la red (T30).
- ¿Están las horas en hora local? **Sí** (T12 y T17): la mayor caída de salidas coincide con el toque de queda de las 22 h.

## Preguntas de Alejandro: respuestas de Javier

1. **Parámetros en `config.yaml`.** Sí para los que usan varias tareas o las fases siguientes:
   `movilidad.resolucion_mapas` (8), `resolucion_candidatos` (9), `radios_acceso_m`
   ([200, 250, 300, 400], con 400 m solo como sensibilidad), `velocidad_pie_ms` (1,3, con su
   referencia), `factor_rodeo` (1,329, copiado de T15) y el rebalanceo de la pregunta 3. T13,
   T14, T15 y T20 ya los leen de ahí. El mínimo de 30 extremos del saldo, el umbral de lluvia de
   0,1 mm/h y las horas de sol de 10 a 16 h se quedan en los `PARAMETROS` de su notebook: solo
   los usa esa tarea, y en la fase 3 la producción fotovoltaica sale de PVWatts hora a hora.
2. **Rango de estaciones.** Sí. T25–T28 barren k dentro del rango de
   `T13_estaciones_orden_magnitud.csv` para cada radio (cuotas del 80 al 95 %): 230–387 con
   200 m, 147–248 con 250 m, 102–172 con 300 m y 58–97 con 400 m. Se amplía un 20 % por cada lado
   para que el óptimo no quede en el borde; si queda, se amplía más.
3. **Rebalanceo.** Sí: rebalanceo nocturno de 100 patinetes/día en el escenario base
   (`movilidad.rebalanceo_base_patinetes_dia`), que es la cota inferior de T14 en resolución 8.
   T33 lo compara con 0 y con 220 (la cota en resolución 9, `rebalanceo_sensibilidad_patinetes_dia`).
4. **07/02.** De acuerdo: no se excluye y no es día de diseño. El análisis del viento añade el 13 y
   el 14/02 con el mismo trato (ver T17).
5. **Semana reservada.** Se descartó después de la revisión con los tutores: con un solo mes,
   apartar la última semana deja fuera la de más demanda y no da una prueba fuera de muestra real.
   Todo el diseño usa febrero completo y la estabilidad se mide por días, semanas y franjas
   (T30, T32 y T34).
6. **COVID en Lacio.** Ya hay fuente oficial: el DPCM de 14/01/2021 (art. 1.3) fija el toque de queda
   nacional de 22 a 5 h durante todo el mes. T12 lo muestra en la demanda nocturna. En la memoria va
   como limitación: la noche observada no se extrapola a un mes sin restricciones.
7. **Energía con la flota simulada.** Sí, pero no se rehace T16: T16 se queda como referencia
   con la flota observada. La energía con la flota y la ocupación simuladas sale de T34 y T35
   y la calculan T44–T45 (fase 2) antes de dimensionar la estación en la fase 3.
8. **Concentración.** Se unifica con la definición de T13: el 20 % de celdas es el menor número
   entero de celdas que llega al 20 %, `ceil(0,2 · n)`. T10 ya la usa: 23 de 111 celdas y
   56,9 % de los extremos (56,94 % con la limpieza permisiva).
