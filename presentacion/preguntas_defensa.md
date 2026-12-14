# Preguntas probables en la defensa (T66)

Respuestas cortas (dos o tres frases) para ensayar, con la tabla o el documento que las
respalda. Las cifras son las de la memoria y la presentación: febrero de 2021, red de referencia
de 128 estaciones con radio de 300 m en línea recta.

## Datos

**¿Por qué fiarse de un solo mes, y además en pandemia?**
Es el único mes del dataset. Lo decimos como limitación: rigió el toque de queda de 22 a 5 h y
las dos últimas semanas tienen más demanda. La variación entre días y semanas acota la
estabilidad del diseño, pero no hay prueba fuera de muestra.
*Respaldo:* memoria, «Limitaciones y trabajo futuro»; `docs/conclusiones_eda.md`.

**¿Qué viajes se quitaron en la limpieza?**
De 25 186 registros quedan 23 370 viajes elegibles; cada regla de exclusión está contada por
separado en el embudo de limpieza.
*Respaldo:* T10, `memoria/generado/tabla_embudo.tex`; diapositiva «Los datos».

**¿No habéis tirado viajes reales con esos umbrales?**
Algunos sí. Al revisar una a una las 1 816 exclusiones aparecen 229 viajes cortos plausibles;
al recuperarlos la cobertura de la red sigue en el 84,38 % y se atienden 190 viajes más en el
mes. El diseño conserva la limpieza publicada; no hemos reoptimizado la red con ellos.
*Respaldo:* `docs/auditoria_limpieza.md`, «Efecto en la red publicada».

**¿Por qué fuera los de menos de 2 km/h?**
Porque la duración es muy grande para lo recorrido y no sabemos cuánto tiempo se circuló; eso
afecta al cálculo de patinetes y consumo. Revisamos los 157 y añadimos los 20 con desplazamiento
confirmado a una prueba de cobertura. Con la red fija, pasa del 84,38 % al 84,39 %. La red se
diseñó con los 23 370 viajes elegibles.
*Respaldo:* `docs/auditoria_limpieza.md`, «Decisión sobre los viajes de menos de 2 km/h».

**¿Y quien lleva el patinete a mano?**
También se desplaza, y no excluimos a nadie por eso: con estos datos no se puede saber si fue
conducido o empujado. Lo que pesa es si se conoce de dónde a dónde fue y cuánto tiempo tardó.
*Respaldo:* memoria, «Limpieza».

**¿Y los ingresos de los viajes excluidos?**
Los excluidos suman 13 213,90 € nominales (el 17,29 % del total), sobre todo por alquileres de
más de dos horas. Es importe calculado con la tarifa, no cobro confirmado, así que limpiar para
diseñar la red y contar ingresos son cosas distintas.
*Respaldo:* `docs/auditoria_limpieza.md`, «Qué cambia si el objetivo es económico».

**La demanda es la de un servicio sin estaciones. ¿Vale para diseñar uno con estaciones?**
En parte no, y lo cuantificamos: hay viajes circulares y, con 300 m, en cuatro de cada diez
andar hasta las estaciones cuesta más que el propio viaje. Por eso el objetivo es de cobertura y
no del 100 %.
*Respaldo:* memoria, «Limitaciones y trabajo futuro».

## Red y cobertura

**¿De dónde sale el 84 %?**
De una norma publicada: la TTC (Toronto) pide el 90 % de la población a menos de 400 m andando.
Pasamos 400 m a pie a 300 m en recta con el factor de rodeo medido en Roma (1,331) y aplicamos
el 90 % a los orígenes y destinos. El 84 % de viajes con los dos extremos cubiertos es el menor
objetivo cuya red deja el 90,5 % de los extremos dentro de 300 m.
*Respaldo:* `docs/objetivo_cobertura.md`; `resultados/tablas/movilidad/T28_ubicacion_objetivo.csv`.

**¿Por qué 300 m y no más?**
Tres apoyos. La TTC pide servicio a 400 m andando para el 90 % de la población; NACTO sitúa en
unos 300 m (cinco minutos) lo que se camina hasta una bici compartida; y en nuestros datos, a
400 m el 55 % de los viajes tardaría más en llegar andando a las estaciones que en hacer el
viaje (41 % a 300 m). Con el rodeo de Roma (×1,331), 400 m a pie son 300 m en recta.
*Respaldo:* `docs/objetivo_cobertura.md`; T15, `resultados/tablas/exploracion/T15_radios_acceso.csv`; diapositiva «Criterios de partida».

**¿Cómo evitáis estaciones que se pisan?**
Con sitios candidatos finos y una regla de separación: dos estaciones nunca a menos de 375 m
(1,25 veces el radio). Con solo los 615 centros de celda de resolución 9 harían falta 179
estaciones y el 21,3 % del área cubierta quedaría solapada; con los 8 550 sitios finos y la regla,
128 y el 6,2 %. Casi todo lo hacen los sitios finos (sin la regla también salen 128, con el 6,8 %
solapado); la regla garantiza además que ninguna quede a menos de 375 m de otra (sin ella, las
dos más cercanas quedaban a 338 m).
*Respaldo:* `docs/estudio_ubicacion.md`, «De dónde viene el solape»; `resultados/tablas/movilidad/T28_ubicacion_resolucion.csv` y `T28_ubicacion_exacto.csv`; diapositivas «Optimización de las estaciones» y «La red».

**¿Por qué junto a paradas de metro y autobús?**
Porque es donde la gente ya llega o se va en transporte público, y NACTO recomienda situar las
estaciones junto a las paradas. Cada estación se movió como mucho 150 m hacia la parada más
cercana (metro o tren, luego tranvía, luego bus) solo si no perdía viajes ni separación: 95
quedan junto a una parada (9 de metro, 9 de tranvía y 77 de bus), a 61 m de mediana. No hemos
estimado ingresos por parada; el criterio es de acceso, no económico.
*Respaldo:* `docs/estudio_ubicacion.md`, «Ajuste a sitios accesibles»; T86; diapositiva «Optimización de las estaciones» (paso IV).

**¿Cómo sabéis que la estación cabe donde la ponéis? ¿No cae dentro de un edificio?**
La comprobación con OpenStreetMap detecta 20 cruces con huellas de edificios antes del ajuste
y 3 después. E098 corresponde a la cubierta de autobuses de Termini. E031 (Corso del
Rinascimento, 40) y E102 (Via del Corso, 232) caían en bloques de viviendas, así que se instalan
en el punto de calle o plaza más cercano fuera de los edificios y a 4,3 m o más de la fachada
(fondo de la marquesina más el paso libre de NACTO): E031 a 6,8 m, en la Piazza di Sant'Eustachio,
y E102 a 12,7 m, en Via Marco Minghetti. Las cifras se dan con la posición del diseño; con los dos
sitios, febrero atendería 18 846 viajes (95,63 %), 15 menos, y se sigue cumpliendo el 95 %.
Revisado a mano en OpenStreetMap, la marquesina cabría en todas las estaciones.
*Respaldo:* T122, `movilidad/sitio_viviendas.py`, `resultados/tablas/movilidad/T122_sitios.csv` y
`T122_efecto.csv`; `resultados/tablas/movilidad/T28_ubicacion_edificios.csv`; capítulo 6 de la demo (Calle).

**¿Las alturas de los edificios son reales?**
Las de OpenStreetMap: la etiqueta `height` si existe, si no plantas × 3 m (como en T51) y, si no,
la mediana de plantas del barrio, que llevan unos tres de cada cuatro edificios. Solo sirven para
dibujar; la revisión de arriba usa la planta, no la altura.

**¿Cómo se colocan las estaciones?**
Con un modelo de optimización entera (MILP) sobre candidatos hexagonales H3 de nivel 11, con una
separación mínima de 375 m, que busca el menor número de estaciones que cubre el objetivo. Salen
128 estaciones.
*Respaldo:* `docs/estudio_ubicacion.md`; T27–T28.

**¿No bastarían menos de 128?**
Entre los 3 160 sitios cercanos a la red elegida no hay ninguna de 127 o menos que llegue al
objetivo sin tolerancia; con el resto no se ha podido descartar y el mínimo queda entre 124 y 128.
Con otros sitios candidatos salió una de 127 que cumple por muy poco (84,07 % de viajes y 90,25 %
de extremos, con metas de 84 y 90) y que, llevada a nuestros sitios, no llega. Ahorraría una
estación, 7 anclajes y 27 patinetes a cambio de 195 viajes atendidos menos en febrero, y podría
salir algo más barata. Nos quedamos con la de 128 porque cubre el 84,4 % y atiende el 95,6 % de
los cubiertos: ese margen protege el servicio si otros meses se comportan distinto, y es la única
probada con la operación, la carga y la estación solar. Validar la de 127 queda como trabajo futuro.
*Respaldo:* T112, `resultados/tablas/movilidad/T112_minimo_estaciones.csv`; T101,
`resultados/tablas/movilidad/T101_beneficio.csv`; anexo E de la memoria.

**¿Y si la distancia se mide andando por las calles?**
Con la red actual, el 90,5 % de los extremos queda a menos de 400 m a pie. Si se exige el
objetivo con distancias a pie, a 400 m bastan 155 y a 500 m, 102. A 300 m no sale ninguna red por
la separación de 375 m: andando 300 m cada estación alcanza unos 225 m en línea recta y entre
vecinas quedan huecos, así que la búsqueda no pasa del 75,1 % de los viajes aunque añada
estaciones. Sin la separación cumple con unas 255 (búsqueda voraz, cota superior).
*Respaldo:* T99, T101 y T116, `resultados/tablas/movilidad/T116_pie300_separacion.csv`; diapositiva «Alternativas».

**¿Por qué no más estaciones?**
Cada estación más acoge menos viajes que la anterior: de 160 a 200 estaciones con 300 m se ganan
903 viajes atendidos en el mes, y la ganancia cae con radios mayores. Como no hay costes con
fuente, T101 da el punto de equilibrio: cuánto puede costar al año cada estación, anclaje o
patinete de más para que compense.
*Respaldo:* T87–T93 y T101, `docs/comparacion_acogida.md`.

## Flota y operación

**¿Cuántos patinetes y anclajes, y por qué?**
400 patinetes y 978 anclajes. Atienden 18 861 de las 23 370 solicitudes (80,7 %), que es el
95,6 % de las cubiertas por la red. Los anclajes de cada estación salen de su ocupación en el
mes (percentil 90).
*Respaldo:* T31–T34; diapositiva «Flota y anclajes».

**¿Por qué el percentil 90 (q = 0,9)? ¿Y el día de cada diez que no llega?**
No lo elegimos a ojo. Antes de simular fijamos el objetivo, atender el 95 % de los viajes
cubiertos, y la regla de quedarnos con el nivel más bajo que lo cumpla. Con 0,85 se atiende el
94,5 %, que no llega; con 0,9, el 96,8 %, y es el primero que cumple. Preparar cada estación
para su peor día (q = 1) pediría 1 390 anclajes en vez de 978 (un 42 % más) y 690 patinetes,
para atender solo 516 viajes más en todo febrero. El décimo día no queda sin resolver. El viaje
puede salir de otra estación cercana y esa noche el rebalanceo repone la estación. El simulador
reproduce todo eso con los viajes reales del mes, así que el
96,8 % ya incluye esos días. Lo que sostiene el servicio es el rebalanceo. Sin él, ni con q = 1
se pasa del 87,1 %.
*Respaldo:* T32; apartado «Stock inicial y anclajes» de la memoria; figura del dimensionado.

**El barrido va de 25 en 25. ¿Cuál es el mínimo exacto?**
Probando de uno en uno entre 375 y 400, bastan 376 patinetes: atienden 18 736 viajes, 2 más de
los 18 734 que pide el 95 % (95,01 %). Con el reparto reajustado, 375 (95,00 %). Mantenemos 400
porque 376 cumple por dos viajes en un solo mes: por semanas, 376 se queda por debajo del 95 %
en dos de las cuatro (peor, 94,2 %) y 400 en una (94,9 %). Los 24 patinetes de diferencia
atienden 125 viajes más en febrero, y la red, el consumo y la recarga están calculados con 400.
Para que las cuatro semanas lleguen al 95 % harían falta 404 (la peor, 95,03 %); con 400, a la
tercera semana le faltan 5 viajes. Nos quedamos en 400 porque cumple el criterio que fijamos
(el mes completo) y es una cifra redonda, como las que se usan al autorizar y comprar flotas:
Roma autorizó entre 2 500 y 3 000 vehículos por operador, con topes de 30, 300, 70 y 800 por
zona en las nuevas líneas guía, y Helbiz anunció una flota inicial de 2 500 de un proveedor.
*Respaldo:* T121; anexo E de la memoria.

**¿Y si el criterio fuera ganar dinero? ¿No bastarían 300 patinetes?**
Con 300 se atienden 774 viajes menos al mes (91,7 % de los cubiertos). Cada patinete de 300 a
400 aporta unos 270 € al año de margen con la tarifa de febrero, y los últimos, de 375 a 400,
unos 181 €. Con los costes publicados de un patinete compartido (736,81 € de compra, seguro de
25 € al año, 25 € al mes de piezas y un 1 % del precio al mes de vandalismo; Abt y Krauss,
2025), cuesta 782 € al año si dura dos años y 1 150 € si dura uno: con criterio de beneficio la
flota bajaría a 175–225 patinetes (79–86 % de los cubiertos). Mantenemos 400 porque el criterio
del proyecto es el servicio, y lo decimos.
*Respaldo:* memoria, «Alternativas según el criterio»; T34, T96, T101.

**¿Por qué se pierden solicitudes?**
Sobre todo por cobertura: 3 651 no tienen estación cerca (15,6 %). Faltan patinetes en 688
(2,9 %) y anclaje libre en 170 (0,7 %). Ninguna se pierde por batería.
*Respaldo:* diapositiva «Flota y anclajes»; capítulo Jornada del mapa.

**¿Hace falta el rebalanceo?**
Sí. Con 100 traslados por noche el servicio sobre las cubiertas es del 95,6 %; sin rebalanceo
baja al 83,2 %.
*Respaldo:* T33; diapositiva «Flota y anclajes».

**¿Hace falta rebalancear todas las noches? ¿Y una vez por semana?**
Hace falta cada noche. Simulando febrero con rebalanceo cada 2, 3, 4 y 7 noches y todas las
noches de inicio, cada dos noches ya se baja al 92,4 % y una vez por semana al 86,8 % en la
mejor noche (el jueves), aunque esa noche se muevan hasta 700 patinetes: 1 747 viajes menos al
mes, sobre todo por estaciones vacías. Mover más ese día apenas ayuda, porque en una semana las
estaciones descompensadas se vacían o se llenan y pierden viajes igual.
*Respaldo:* T128, `resultados/tablas/movilidad/T128_frecuencias.csv`; anexo J de la memoria.

**¿Cuántos anclajes y patinetes harían falta para rebalancear una vez por semana? ¿Y las baterías?**
Dimensionando igual que la red elegida pero con periodos de una semana, 2 099 anclajes en vez de
978 (hasta 38 en una estación) y 650 patinetes para volver al 95 %. Las baterías no son el
problema: ningún viaje se pierde por batería y los patinetes salen con la misma carga, porque se
cargan en el anclaje; la estación solar de Via del Colosseo sigue sin necesitar la red.
*Respaldo:* T128, `T128_rediseno_curva.csv` y `T128_baterias.csv`; anexo J.

**¿Sería viable económicamente rebalancear una vez por semana?**
No compensa. Con la red actual, las furgonetas y sus operarios ahorrarían como mucho 88 000 € al
año, pero se pierden unos 22 800 viajes y 64 000 € de ingresos: el saldo mejora como mucho
36 000 € y el sistema sigue con pérdidas. El rediseño semanal cuesta 426 000 € al año más que el
actual aunque los anclajes nuevos fueran gratis, sobre todo por los 250 patinetes de más.
*Respaldo:* T128, `resultados/tablas/movilidad/T128_costes.csv`; modelo de costes de T118.

**¿Qué pasa si se cierra una estación?**
Cerrando de 16 a 20 h la estación de la que más viajes dependen en la punta de tarde, de 454
solicitudes en la franja se pierden 19 y solo una se desvía a otra estación. En el mes son 18
viajes; con la red redundante, 17. La red apenas tiene solape: casi nadie tiene otra estación a
menos de 300 m.
*Respaldo:* T38 y T73, `resultados/tablas/movilidad/T73_cierre.csv`; capítulo Cierre del mapa.

## Consumo

**¿Cuánta energía pide la red?**
Con el modelo de referencia (13,5 Wh/km), unos 18,6 kWh al día en batería; 578 kWh en febrero
desde la red con un cargador compartido por estación, con un pico de cuarto de hora de 3,35 kW.
Más de la mitad (54,6 %) se consume con el sol por debajo de 10°.
*Respaldo:* T40, T50; diapositivas «Cómo calculamos el consumo» y «La energía de toda la red».

**¿Por qué dos modelos de consumo?**
El de referencia es el del enunciado; el físico añade el desnivel y la velocidad. Cambia cuál es
la estación de más energía, pero no el orden de las demás, así que la estación se dimensiona con
el de referencia.
*Respaldo:* fase 2, memoria «Consumo».

**¿El rendimiento del cargador del 90 % no es optimista?**
Sí, y lo decimos: las pérdidas medidas en cargadores de vehículo eléctrico van del 12 al 36 %.
Con 0,85 la demanda sube un 6 %, dentro del margen que se prueba en el análisis de estrés.
*Respaldo:* memoria, «Limitaciones»; T60.

**¿Hace falta un cargador en cada anclaje?**
Con demanda plana, la red de referencia atiende el 95,61 % de los viajes cubiertos durante el
año simulado con un cargador compartido por estación. La potencia instalada pasa de 89,4 a
11,7 kW. Con un 25 % más de solicitudes, ambas políticas atienden el 88,58 %. La limitación
es el inventario de patinetes y plazas. El reparto de carga requiere validar el equipo físico.
*Respaldo:* T105, `resultados/tablas/estacion_recarga/T105_resumen.csv` y diapositiva «La energía de toda la red».

## Estación de recarga

**¿Por qué Via del Colosseo y no la estación de más energía?**
Por la sombra. La de más energía pierde casi todo el sol de invierno por los edificios; la
elegida, junto al metro Colosseo, pierde un 1,5 % frente al 52 % o más de las otras candidatas.
*Respaldo:* T51, `frontend/public/datos/fase3/t51_emplazamientos.json`; diapositiva «La estación solar».

**¿Por qué un solo módulo?**
Con un módulo de 445 W y la batería de 4 kWh (3,6 útiles) se sirven sin red el 100 % de las
horas con demanda de febrero con el cargador compartido, también con un 40 % menos de sol. Con
un cargador por anclaje el mismo diseño también llega al 100 %. Más módulos solo aumentan el
vertido.
*Respaldo:* T54–T55; diapositiva «La estación solar».

**¿Para qué la batería si el sol sobra?**
Porque la demanda es de tarde. Sin batería no se pasa de la mitad de las horas sin red; la
batería guarda el sol del mediodía para la tarde. Diciembre pide 2,0 kWh útiles y fija su tamaño.
*Respaldo:* T54, T58; ficha de la estación en el capítulo Energía del mapa.

**¿Falla alguna vez?**
No en los casos probados: con un 25 % más de demanda, un 40 % menos de sol o las dos cosas a la
vez no queda energía sin servir en el año típico.
*Respaldo:* T60, `resultados/tablas/estacion_recarga/T60_dias.csv` (análisis de estrés).

**¿Por qué solo una estación con paneles?**
Porque en ninguna estación los paneles recuperan su coste con la luz que ahorran: el estudio de
toda la red elige la red eléctrica. Via del Colosseo lleva panel y batería aunque no sea rentable,
porque el enunciado pide dimensionar una estación autónoma. La batería solo entra cuando el panel
no cubre la demanda, sobre todo por la tarde. La marquesina cabría en todas (revisado a mano
en OpenStreetMap), pero no compensa en ninguna: la mejor opción tardaría unos 193 años en
recuperar los 1 103 € del panel, que dura 30, y aunque toda la energía pedida con sol saliera
gratis el ahorro máximo serían 36 € al año frente a 49 € de coste anual del panel.
*Respaldo:* T109 y T117, `resultados/tablas/estacion_recarga/T117_resumen.csv`; T55.

**¿Compensa económicamente?**
No por la energía: 5 649 € de inversión y 466 € al año, frente a 39 € al año cargando de la red
a 0,3887 €/kWh (Eurostat, Italia, 2026-S1). Evita 26 kg de CO₂ al año, a 16,5 € por kg. Se justifica si evita una acometida eléctrica en el
centro histórico.
*Respaldo:* T59, precios del ATB de NREL 2024; diapositiva «Cifras finales».

**¿Y si se vende a la red la energía que sobra de los paneles?**
Sigue sin compensar con el precio que se puede asegurar. En Italia el GSE compra la energía de
instalaciones pequeñas con un mínimo garantizado de 47,5 €/MWh en 2026 (Ritiro Dedicato); con él
no se paga ningún panel en ninguna de las 40 estaciones con sitio, porque harían falta de 65 a
230 €/MWh. Al precio medio del mercado de 2025, 115,94 €/MWh, se pagarían 82 paneles en 33
estaciones, pero ganarían 1 255 € al año entre todas, y esa media es una cota alta porque en las
horas de sol el precio suele ser más bajo. Comprar la luz cuesta 0,39 €/kWh, así que gastar la
energía en la estación vale mucho más que venderla. Solo es el excedente de los paneles; los
patinetes no devuelven energía a la red.
*Respaldo:* T129, `resultados/tablas/estacion_recarga/T129_resumen.csv`; anexo K de la memoria;
GSE, «Prezzi minimi garantiti 2026», y GME, «Relazione annuale 2025».

**¿Y la estación solar, si vendiera lo que le sobra?**
Vierte unos 510 kWh al año, el 83 % de lo que produce. Venderlos daría 24 € al año al precio
garantizado y 59 € al precio medio del mercado, pero para venderlos habría que conectarla a la
red, que es justo lo que su diseño evita. Solo tendría sentido si la conexión ya existiera.
*Respaldo:* T129, `resultados/tablas/estacion_recarga/T129_colosseo.csv`; T58.

**¿Cuánto cuesta todo el sistema?**
Unos 5,5 millones de euros de inversión (de 5,0 a 6,1), el 88 % en las 128 estaciones con
anclajes, y 1,3 millones al año: gestión, operarios y mecánicos, reposición de patinetes (vida de
un año; con dos, 1,2 millones), piezas, robos y vandalismo, app y web, telemática, marketing,
atención al cliente, furgonetas, pasarela de pago, local, seguro, canon y electricidad. El
personal es el 43 %. Cada viaje cuesta 5,46 € e ingresa 2,69 €: sin financiación pública o
patrocinio no se sostiene. Las partidas de operación son de Abt y Krauss (2025), con precios de
Alemania; las estaciones, de 40 000 a 50 000 dólares cada una (ITDP, 2018). No incluye el
mantenimiento de las estaciones ni el canon por ocupar suelo.
*Respaldo:* T118, `resultados/tablas/movilidad/T118_coste_sistema.csv`; anexo H de la memoria.

**¿Podría pagarse solo?**
La red elegida no: con las partidas publicadas ninguna de las 627 combinaciones de red y flota
simuladas cubre el coste anual. Se acerca con 100 patinetes que duren tres años, una app de
plataforma, la tarifa que ya cobra Lime en Roma (1 € y 0,25 € por minuto) y corrales sin anclajes
en los 128 sitios: 0,24 millones de inversión, 85 000 € al año de saldo y la inversión devuelta en
2,9 años. A cambio sirve el 51 % de los viajes en vez del 81 %, y supone que subir la tarifa no
reduce la demanda. Además incumple el enunciado, que pide que los patinetes queden anclados a una
estación, así que solo valdría si cambiara esa condición. Con anclajes y los mismos supuestos
también gana unos 94 000 € al año, pero tardaría 52,7 años en devolver la inversión. Sin
pérdidas, la flota puede llegar a 170 patinetes (66 %).
*Respaldo:* T127, `resultados/tablas/movilidad/T127_escenarios.csv`; anexo I de la memoria;
diapositiva «Alternativas».

**¿Por qué no cargar primero el que menos batería tiene, o repartir la potencia?**
Se ha simulado con los mismos cargadores. Casi no cambia los viajes atendidos y, sin estrés de
consumo o potencia, la batería de salida del 5 % peor sube como mucho 2,1 puntos, por debajo de los
5 fijados de antemano. Solo se cumple la regla con demanda alta y doble consumo.
*Respaldo:* T111, `resultados/tablas/estacion_recarga/T111_politicas.csv`.

**¿Cómo se prevé la demanda?**
Con medias por tipo de día y hora, que mejoran a repetir la semana anterior (MASE de 0,73 en la
red). Solo hay tres semanas para ajustar.
*Respaldo:* T57.

## Método y herramientas

**¿Cómo se reproduce todo?**
`ejecutar_todo.py` ejecuta los notebooks en orden y regenera tablas, figuras y los datos de la
web; los parámetros están en `config.yaml`. La memoria toma sus cifras de las tablas generadas.
*Respaldo:* `README.md`, «Cómo ejecutar».

**¿Qué limitaciones reconocéis?**
Un mes de invierno en pandemia, con toque de queda; una demanda que viene de un servicio sin
estaciones; una instantánea de OpenStreetMap para las rutas a pie; hipótesis de batería sin ficha
del fabricante; sombras con alturas estimadas; costes de otros mercados (Alemania y EE. UU.), sin
presupuesto local; y la carga compartida, que necesita un prototipo.
*Respaldo:* memoria, «Limitaciones y trabajo futuro».
