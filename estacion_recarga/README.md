# Estaciones de recarga (20 %)

## Qué hay que hacer

- Convertir la energía estimada por viaje y su hora de llegada en perfiles de potencia y energía para todas las estaciones. Documentar la política de carga y el rendimiento del cargador.
- Elegir una estación concreta y justificar la elección. Estimar su perfil de generación fotovoltaica con PVWatts a partir de su ubicación y los parámetros de la instalación.
- Simular el balance horario entre demanda, generación solar, batería de apoyo y red. Comparar números de paneles y capacidades de batería, incluidas las opciones de 4, 8 y 12 kWh del enunciado y sus límites de potencia.
- Justificar el diseño propuesto con el porcentaje de horas en autonomía, la energía de recarga cubierta y la energía tomada de la red.

## Qué debe incluir

- Código para obtener los perfiles de carga, procesar la salida de PVWatts, simular la batería y comparar los diseños. Usar los datos de llegada y energía de [consumo/](../consumo/README.md).
- Parámetros de la estación y del dimensionado, referenciados desde la configuración del proyecto. Conservar la respuesta solar empleada en la carpeta prevista para datos externos.
- Series de demanda y generación, curvas de batería y tabla comparativa de diseños en [resultados/](../resultados/README.md).

## T50 · Demanda por estación

[T50](T50_demanda_estaciones.ipynb) parte de `T44_entrada_recarga.parquet` (red habitual)
y convierte cada llegada atendida en una sesión que repone la energía del viaje a
576 Wh / 7 h en batería. La energía y la potencia vistas desde la red se dividen por el
rendimiento del cargador. El [módulo de demanda](demanda.py) calcula:

- el perfil ideal (carga al llegar) y el viable con un cargador por anclaje, o con la
  mitad o la cuarta parte, atendiendo las sesiones por orden de llegada;
- la energía pedida, servida, aplazada y pendiente al cierre de febrero;
- el pico y el P95 de potencia en 15 minutos, la carga simultánea, las horas con cola y
  la energía que llega con el sol por debajo de 10°;
- las candidatas del mes por energía, pico y energía sin sol, la estación elegida y
  una alternativa.

Las hipótesis están en la [configuración de la fase](config.yaml). Salidas en
[resultados/tablas/estacion_recarga/](../resultados/tablas/estacion_recarga/):
`T50_estaciones.csv` (por estación, periodo, modelo y caso), `T50_resumen.csv`,
`T50_candidatas.csv` y `T50_perfil_hora.csv.gz`, que es la serie horaria en kWh AC del caso
base para el balance de T54 (solo horas con demanda; las que faltan valen cero).

Ejecutar `python ejecutar_todo.py --desde estacion_recarga/T50_demanda_estaciones.ipynb`
cuando ya existan los derivados de consumo. Las [pruebas](test_demanda.py) comprueban la
cola, el reparto por solape, la altura solar y que el perfil ideal en batería coincide
con T44.

## T51 · Emplazamiento

[T51](T51_emplazamientos.ipynb) compara las tres candidatas de T50 en su posición accesible
de T28 con capas de la API de OpenStreetMap descargadas alrededor de cada una (`python
estacion_recarga/emplazamiento.py descargar`; respuestas y ficha de procedencia en
`datos/externos/osm/estacion_recarga/`). El [módulo de emplazamiento](emplazamiento.py) mide:

- el acceso a pie (espacio peatonal, vías peatonales a menos de 50 m, escaleras y la parada
  más cercana de T28);
- el suelo libre de edificios y calzada a menos de 25 m y el rectángulo más largo de 2,5 m
  de fondo que cabe, para una marquesina de 0,8 m por anclaje. Se verifica todo el
  polígono contra el suelo libre antes de aceptar una candidata;
- la fracción de la irradiancia directa de febrero (cielo despejado, Meinel y Meinel) que
  tapan los edificios vistos desde la cubierta, con sensibilidad a la altura por planta, a los
  árboles y al punto más soleado del suelo libre.

La regla de elección y las hipótesis están en el bloque `emplazamiento` de la
[configuración](config.yaml). Salidas: `T51_emplazamientos.csv`, `T51_horizonte.csv` y
`T51_ficha.csv` (posición, anclajes, patinetes, demanda y foto de la estación elegida).
Las [pruebas](test_emplazamiento.py) comprueban la posición del sol, el horizonte de un muro,
la pérdida por sombra y la búsqueda del rectángulo.

## T52 y T53 · Producción solar

El [módulo solar](solar.py) pide y archiva las series (`python estacion_recarga/solar.py
descargar`): PVWatts v8 en `datos/externos/pvwatts/` y PVGIS 5.3 en `datos/externos/pvgis/`,
cada respuesta con su `.meta.json`. La clave de PVWatts se lee solo de la variable de entorno
`NREL_API_KEY` y se quita de todo lo que se guarda. La instalación (módulo de referencia,
orientación, pérdidas, relación DC/AC e inversor) está en el bloque `solar` de la
[configuración](config.yaml).

- [T52](T52_produccion_pvwatts.ipynb) pasa la serie de 1 kWp de PVWatts al reloj de Roma
  y comprueba las 672 horas consecutivas de febrero y la alineación con el mediodía solar.
  La búsqueda geométrica encaja las filas con el acimut de los módulos, el eje de la
  marquesina de T51, márgenes y una altura solar de diseño para la separación. Es una
  disposición preliminar con sol perpendicular a las filas. El balance T54 debe tratar
  la sombra de edificios como un efecto adicional a la serie meteorológica. Salidas: `T52_produccion_hora.csv` (febrero),
  `T52_produccion_anual_hora.csv.gz` (año típico), `T52_mensual.csv` y `T52_resumen.csv`.
- [T53](T53_contraste_solar.ipynb) contrasta PVWatts con PVGIS (media 2005–2023, año típico y
  febrero de 2021) y con pvlib sobre tres climas, y documenta la base de radiación y la
  convención horaria de cada fuente (`T53_contraste.csv`, `T53_mensual.csv`, `T53_fuentes.csv`).

La serie publicada de T52, con acimut 180°, no se modifica. La marquesina de T51 tiene el
eje a 100°: al sur caben 4 módulos y paralelos al eje (acimut 190°) caben 8, a cambio de un
0,52 % menos de producción por kWp en febrero (PVWatts v8, misma consulta; clave
`NREL_API_KEY` o la pública `DEMO_KEY`; `T52_produccion_hora_az190.csv`). Es solo un
estudio: el diseño de T55 necesita un módulo y se queda al sur.

Las [pruebas](test_solar.py) comprueban el paso a medias horarias, las 672 horas de febrero,
el mediodía solar, que no se guarda ninguna clave y el modelo de pvlib en condiciones estándar.

### Regeneración con respuestas externas

Las fichas de procedencia se versionan y las respuestas comprimidas siguen excluidas
por Git. Restaura los ficheros que indica cada ficha en su carpeta original. Los
lectores comprueban el SHA-256 del contenido descomprimido. Desde la raíz:

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
$env:PYTHONIOENCODING = "utf-8"
.venv/Scripts/python.exe ejecutar_todo.py --desde estacion_recarga/T51_emplazamientos.ipynb
```

La cadena completa conserva las salidas archivadas de T51–T53 cuando faltan entradas
y continúa con las comprobaciones locales. Para regenerar T51 de forma independiente,
limita el tramo con el argumento `--hasta estacion_recarga/T51_emplazamientos.ipynb`.
T52 puede regenerar el resumen y las figuras a partir de sus series horarias
versionadas si se mantiene el emplazamiento. Para repetir T53 hacen falta las respuestas solares y pvlib.
`python estacion_recarga/test_solar.py --con-fuentes` activa las pruebas de la API
archivada y pvlib.

Para actualizar deliberadamente las fuentes, ejecuta `estacion_recarga/emplazamiento.py
descargar --actualizar` y `estacion_recarga/solar.py descargar` con el Python del
proyecto. Las fichas registran la procedencia de las nuevas respuestas.

## T54 · Balance horario

El [módulo de balance](balance.py) simula cada hora en el lado AC: la producción cubre primero
la demanda, el excedente carga la batería y el déficit la descarga, con límites de potencia ×
1 h, de capacidad útil y de energía disponible, y `B' = B + η_carga·E_in − E_out/η_descarga`.
Lo que falta lo pone la red o, en un escenario aislado, queda sin servir. [T54](T54_balance.ipynb)
lo aplica a la estación elegida (producción de T52 en las 672 horas de febrero) y entrega los cuatro casos de cierre del plan (`T54_pruebas_cierre.csv`), los casos de
referencia (`T54_casos.csv`) y la serie horaria de un módulo con 4 kWh (`T54_hora.csv`). Las
hipótesis de la batería están en el bloque `balance` de la [configuración](config.yaml) y las
[pruebas](test_balance.py) repiten los cuatro casos y el cierre del mes.

La demanda del balance es la del cargador compartido por estación (fila de la estación en
`datos/procesados/T106_febrero_carga_ac.npz`), elegida con `diseno.perfil_demanda: compartidos`
en la [configuración](config.yaml). Con `t50` se usa la de un cargador por anclaje
(`T50_perfil_hora.csv.gz`), que queda como sensibilidad: `balance.demanda_febrero(perfil="t50")`.
T54–T61 se ejecutan después de T105–T106.

## T55 · Diseño

[T55](T55_disenos.ipynb) barre desde 0 módulos hasta los que caben en la marquesina (T52) con las
baterías de 0, 4, 8 y 12 kWh y con la producción de referencia y un 40 % menor, y elige para
el 90 % y el 95 % de horas activas autónomas el diseño más pequeño que los cumple con
producción baja (bloque `diseno` de la [configuración](config.yaml)). Añade capacidades
útiles menores que las del enunciado, la sensibilidad a las hipótesis de la batería y la
serie de PVWatts pedida con la potencia del diseño. Esa respuesta no se versiona: si falta,
se conserva la comparación de producción de `T55_comprobacion_pvwatts.csv` (no depende de la
demanda) y la autonomía se calcula con la serie escalada. Salidas: `T55_disenos.csv`,
`T55_eleccion.csv`, `T55_capacidad_continua.csv`, `T55_capacidad_minima.csv`,
`T55_sensibilidad.csv`, `T55_comprobacion_pvwatts.csv` y `T55_ficha_diseno.csv`.

## T56 · Carga con el sol y reserva de patinetes listos

[T56](T56_carga_solar.ipynb) repite la simulación acoplada de movilidad y baterías de T45 con
tres políticas de carga ([módulo](carga_solar.py)): inmediata (la de T45), solo con sol y con
sol manteniendo una reserva de patinetes listos (`sol_reserva`). Esta última es una política
nueva de `movilidad/bateria.py`, con parámetros propios que por defecto no cambian las demás;
el notebook comprueba que la carga inmediata reproduce T45. Los tramos de carga se pasan a kWh
AC por hora y la estación elegida se lleva al balance de T54 con su diseño y sin batería.
Hipótesis de la reserva y deterioro admisible en el bloque `carga_solar` de la
[configuración](config.yaml). Salidas: `T56_politicas.csv`, `T56_dia_medio.csv` y
`T56_control_t45.csv`. Las [pruebas](test_carga_solar.py) comprueban que sin reserva la política
es la de sol, que la reserva y la espera máxima fuerzan la carga y el reparto horario.

## T57 · Previsión de la demanda

[T57](T57_prevision.ipynb) prevé la demanda horaria de la estación elegida y de toda la red
(T50) con medias por tipo de día y franja u hora ([módulo](prevision.py)), con y sin el nivel
de la última semana. Entrena con el periodo de ajuste (1–21 de febrero), valida con la semana
reservada (22–28) y mide MAE, RMSE y el MASE de Hyndman y Koehler (2006) frente a repetir la
semana anterior. Salidas: `T57_metricas.csv`, `T57_semana_reservada.csv` y `T57_perfiles.csv`.

## T58 · Año completo

[T58](T58_anual.ipynb) lleva el balance a las 8760 horas del año típico de PVWatts
([módulo](anual.py)). La demanda repite los días reales de febrero con su día de la semana y su
hora de reloj; la estacionalidad son escenarios sin fuente (bloque `anual` de la
[configuración](config.yaml)). La batería empieza el año en su estado periódico. Salidas:
`T58_mensual.csv`, `T58_resumen.csv` y `T58_capacidad_minima_mes.csv`.

## T59 · Coste y CO₂

[T59](T59_coste_co2.ipynb) valora el diseño con precios fechados y con fuente ([módulo](costes.py),
respuestas en `datos/externos/eurostat/`, `bce/` y `nrel_atb/`; `python estacion_recarga/costes.py
descargar`): inversión y operación de NREL/NLR ATB 2024, precio de la electricidad de Eurostat
(Italia, no doméstico banda IA, 2026-S1, sin IVA, 0,3887 €/kWh; el de 2021 queda como sensibilidad), cambio del BCE y factor de emisión de los consumos eléctricos de ISPRA
(Rapporti 413/2025, tabla 1.3). Los parámetros están en el bloque `costes` de la
[configuración](config.yaml). Salidas: `T59_partidas.csv` y `T59_opciones.csv`.

## T60 · Días difíciles

[T60](T60_estres.ipynb) prueba el diseño aislado de la red ([módulo](estres.py)) con la demanda
un 25 % mayor (remuestreo de horas del mismo tipo de día y hora con semilla fija), la producción
un 40 % menor y las dos juntas, en febrero, en el año típico (con diciembre y la peor racha de
días sin sol) y con dos alternativas (un segundo módulo y la batería de 8 kWh). Parámetros en el
bloque `estres` de la [configuración](config.yaml). Salidas: `T60_febrero.csv`, `T60_anual.csv`,
`T60_dias.csv` y `T60_alternativas.csv`.

## T61 · Conclusiones

[T61](T61_conclusiones.ipynb) resume la fase con las cifras leídas de las tablas de T50–T60,
las limitaciones y lo que queda por comprobar, y mide la parte de la producción de febrero que
llega con el sol por debajo del umbral de 10° de T50 (`T61_cifras.csv`).

## T104–T106 · Carga compartida de toda la red

Se fija antes de simular un servicio de al menos el 95 % de los viajes cubiertos, cero
rechazos por batería y un nivel mínimo de al menos el 20 % de reserva. Se comprueba cada mes
y el total anual. Con demanda plana, la carga compartida por estación es el diseño
central. Se conserva la carga por anclaje como referencia de capacidad.

La [estación de SharingOS](https://www.sharingos.com/chargingstation) ofrece gestión
automatizada de corriente y anclaje para micromovilidad. La ficha no especifica una
topología secuencial con un convertidor. La cola de T102 y T105 representa un convertidor
por estación que atiende por orden de llegada. La alimentación y la conmutación seguras
requieren un diseño del proveedor. El [catálogo de Green Cell](https://greencell.global/en/596-e-bike-chargers)
publica 35,95 y 49,95 € para cargadores comparables de 84 W de salida. Se usa una
sensibilidad de 30 a 60 € por unidad para un coste preliminar de componentes. La compatibilidad
eléctrica con el patinete y el coste de conmutación e instalación quedan por comprobar.

El [notebook T105–T106](T105_T106_carga_red_anual.ipynb) repite días completos de febrero
manteniendo el día de la semana. Parte del patrón plano y del escenario `verano_50` de
T58. Para el estrés aumenta las solicitudes un 25 % mediante remuestreo de viajes completos
en su hora. La reducción de sol se aplica al suministro solar, pues la simulación de carga
dispone de respaldo eléctrico. Los escenarios anuales se simulan de forma continua, con
patinetes cargados al iniciar enero y hasta 100 traslados por noche. Preservan el reloj civil
del simulador en las transiciones de horario de verano. Las series son extrapolaciones de la
demanda de febrero.

| Escenario | Cargadores | Viajes cubiertos que se atienden | Rechazos por batería | Meses que cumplen |
|---|---:|---:|---:|---:|
| Febrero observado | 128 | 95,65 % | 0 | 1 de 1 |
| Año plano | 128 | 95,61 % | 0 | 12 de 12 |
| Año plano con aumento de demanda | 128 | 88,58 % | 0 | 0 de 12 |
| Verano con más demanda | 133 | 87,18 % | 1 | 4 de 12 |
| Verano con más demanda y estrés | 128 | 80,44 % | 0 | 0 de 12 |

En el escenario central, ambas políticas atienden 245 969 solicitudes y comparten el mismo
inventario. Con carga compartida el mínimo de batería es 35,25 %, el P95 de espera hasta
cargar o salir de la cola es 29,9 min y el pico de red de cuarto de hora
es 3,35 kW. El aumento de potencia de carga a 978 puntos conserva un servicio semejante
en los escenarios de máxima demanda, en los que predominan la falta de patinetes y de
anclajes. Los cinco puntos de refuerzo del escenario de verano se identifican en
`T105_estaciones.csv`. La espera extrema y el rechazo restante son parte de la
sensibilidad de ese escenario.

Se publican `T105_resumen.csv`, `T105_mensual.csv` y `T105_estaciones.csv`. Las curvas
completas de febrero y del año central se generan como `T106_*_carga_ac.npz` en
`datos/procesados/`. Contienen `station_id`, `inicio_s`, `kwh_15min`, `kwh_hora` y
la máscara de sol. Los kWh se integran por solape de los tramos efectivamente cargados
y se distinguen de la energía pendiente. El rendimiento central es 0,90 y se contrasta
con 0,85 y 0,95. La curva del día medio de febrero se archiva como
`T106_perfil_red_febrero.csv` para la presentación. La comparación emplea la tarifa italiana no doméstica de menos de 20 MWh
anuales, 0,3887 €/kWh sin IVA en 2026-S1. La ficha de Eurostat se guarda con las fuentes
de coste. Con esta tarifa, el año central exige 7 538 kWh y unos 2 930 € de energía antes de
incorporar solar. La contratación, la electrónica de reparto y la acometida se valoran aparte.

`T106_colosseo.csv` reproduce la referencia de T55 con su producción archivada y repite
el balance de febrero con la curva compartida. El consumo AC del sitio baja de 10,44 a
7,68 kWh durante el mes y la configuración original mantiene la autonomía de todas las
horas con demanda también en el escenario de menos sol.

Al terminar, el script lleva a la web (`frontend/public/datos/fase3/t106_carga_compartida.json`)
el febrero de las dos cargas de `T105_resumen.csv`, el día medio de T106 y la estación de
T55 con su nombre del mapa: son las cifras de encima de `#/fase3`. Con `--web` solo hace
esta exportación, sin repetir la simulación (T132).

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
.venv/Scripts/python.exe -X utf8 estacion_recarga/carga_red_anual.py
.venv/Scripts/python.exe -X utf8 estacion_recarga/carga_red_anual.py --web
.venv/Scripts/python.exe -X utf8 estacion_recarga/test_carga_red_anual.py
```

## T111 · Orden de la cola y reparto de potencia

`politicas_carga.py` repite la simulación de viajes con los mismos 128 cargadores de unos 82 W y
cambia solo cómo se usan: por orden de llegada (`compartidos`), a la menor batería sin interrumpir
(`prioridad`) o interrumpiendo (`prioridad_interrumpe`) y a potencia repartida entre 2, 4 o todos
los anclados (`reparto_*`). La regla de qué patinete se entrega no cambia.

Casos: febrero y febrero con demanda alta, ambos también con el doble de consumo y con la mitad de
potencia, y los cuatro escenarios anuales. La regla de decisión se fijó en `config.yaml` antes de
simular: se cambia la cola si otra política no atiende menos viajes y además evita rechazos por
batería o sube al menos 5 puntos el percentil 5 de la batería de salida.

- Los viajes atendidos casi no cambian (entre 1 menos y 5 más que con la cola).
- Sin estrés de consumo o potencia, el percentil 5 de salida sube como mucho 2,1 puntos.
- La prioridad que interrumpe es la que más lo sube, y alarga el tiempo hasta llenarse.
- La regla solo se cumple con demanda alta y doble consumo (`prioridad_interrumpe`, +5,3 puntos).
- Repartir la potencia queda entre la cola y la prioridad; limitarlo a 2 o 4 apenas cambia nada.

Se mantiene la cola por orden de llegada. Interrumpir y repartir presuponen una electrónica que
conmute o regule los anclajes, sin verificar ni presupuestar. Detalle en
`resultados/tablas/estacion_recarga/T111_politicas.csv`.

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
.venv/Scripts/python.exe -X utf8 estacion_recarga/politicas_carga.py
.venv/Scripts/python.exe -X utf8 estacion_recarga/test_politicas_carga.py
```

## T107–T110 · Fotovoltaica en los emplazamientos de la red

Para obtener las series de toda la red se necesita una clave `NREL_API_KEY` configurada
en el entorno. De cada consulta se guarda únicamente la ficha de procedencia en Git.
La caché local conserva las series horarias y se comprueba por SHA-256. Las consultas
usan el clima típico NSRDB y la orientación sur a 37° de T52 para comparar estaciones
en igualdad de condiciones. PVGIS-SARAH3 contrasta tres estaciones sin horizonte urbano.

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
.venv/Scripts/python.exe -X utf8 estacion_recarga/fuentes_solar_red.py pv
.venv/Scripts/python.exe -X utf8 estacion_recarga/fuentes_solar_red.py pvgis
.venv/Scripts/python.exe -X utf8 estacion_recarga/fuentes_solar_red.py osm
.venv/Scripts/python.exe -X utf8 ejecutar_todo.py --desde estacion_recarga/T107_T110_solar_red_anual.ipynb --hasta estacion_recarga/T107_T110_solar_red_anual.ipynb
```

Los sectores OSM tienen solape para cubrir la búsqueda de sombras. Si falta algún sector,
el cálculo usa para toda la red la capa archivada de edificios y árboles de la web y las
capas peatonales y viarias del proyecto. En ese caso, la sensibilidad de altura escala
todos los obstáculos a (4/3) como cota superior. La tabla indica la procedencia mediante
`osm_original`. Con los sectores completos se cambian solo las alturas inferidas por
plantas. Los árboles se modelan aparte con la altura y radio de copa de T51.
Se puede completar un sector que Overpass no sirva con el modo `osm_mapa`, que obtiene
cuatro cajas de la API de OpenStreetMap y guarda las cuatro fichas de procedencia.

Se proyecta la irradiancia directa normal sobre el plano del módulo. En cada hora,
debajo del horizonte se retira esa componente y se conserva la irradiancia difusa y
reflejada implícita de PVWatts. La producción AC se escala por la pérdida de irradiancia
en el plano. Esta aproximación no vuelve a calcular temperatura ni recorte del inversor.
Las horas solares se alinean en tiempo real con el perfil civil de T106. El cambio
primaveral acumula la hora omitida en la siguiente y el otoñal asigna la carga a la primera
hora repetida. Se comprueba que la energía total se conserva.

La búsqueda usa una rejilla de 4 m hasta 25 m del punto oficial. Cada marquesina debe
caber fuera de edificios y calzadas e íntegramente dentro de una zona o corredor
peatonal. El corredor alrededor de una acera cartografiada es una aproximación de
anchura. Hay que medir la anchura real y el paso libre in situ. Se preservan los
extremos ya cubiertos tanto a 300 m en recta como con la aproximación a pie de T29,
y los desplazamientos cumplen la separación de 375 m. Se verifica la red candidata
en el simulador de febrero. El balance conserva los perfiles de la red oficial como
comparación controlada entre emplazamientos. Para ejecutar un traslado haría falta
revalidar el perfil anual y obtener permiso para cambiar la red.

El diseño central emplea el año de demanda plana de T105 y mantiene respaldo de red.
Se cruzan los módulos que caben con baterías de 0, 4, 8 y 12 kWh, con las potencias del
enunciado. Se instala fotovoltaica si el ahorro de electricidad cubre el coste
incremental anualizado de T59. Los excedentes se valoran a cero. La salida incluye
la mejor opción con placas aunque quede por debajo del umbral, los escenarios de carga
eléctrica de T105, resultados mensuales, mapa de sombras y comparación coste–autonomía.

## T135–T137 · Carga en las horas más baratas

El [módulo de horas baratas](horas_baratas.py) prueba la política `compartidos_ventanas` de
`movilidad/bateria.py`: la cola de T105, pero los cargadores solo dan potencia en las k horas
más baratas de cada día. Si la estación se queda con menos de `listos_min` patinetes listos, el
que ocupa el cargador sigue cargando fuera de ellas. El criterio de adopción y los parámetros se
fijaron antes de simular en el bloque `horas_baratas` de la [configuración](config.yaml): mismo
servicio cada mes y al menos un 10 % menos de coste anual de la luz.

Los precios son el PUN Index GME horario de 2025, con 2021 y la zona Centro-Sur como
sensibilidad, de los ficheros anuales del Mercato del Giorno Prima
(`python estacion_recarga/horas_baratas.py descargar`). Fonte: Gestore dei Mercati Energetici
S.p.A. Sus condiciones solo permiten un uso no comercial y no se redistribuyen; en
`datos/externos/gme/` se versionan las fichas con la URL y la huella. Solo la parte de energía
cambia con la hora, así que el ahorro se mide con ella. Cada mes se aplica a los 28 días de
febrero simulados, empezando en lunes.

| Caso (PUN 2025) | Cargadores | En horas baratas | €/MWh | Ahorro al año | Rechazos (peor mes) | Batería mínima |
|---|---:|---:|---:|---:|---:|---:|
| Al llegar (diseño) | 128 | — | 121,3 | — | 0 | 35,2 % |
| 8 h baratas, 1 por estación | 128 | 87,9 % | 100,2 | 156 € (5,3 %) | 0 | 20,0 % |
| 6 h baratas, 1 por estación | 128 | 85,1 % | 96,6 | 182 € (6,2 %) | 1 | 20,0 % |
| 8 h baratas, reserva de 1 | 128 | 99,3 % | 95,9 | 187 € (6,4 %) | 0 | 20,0 % |

El techo con los mismos cargadores y las estancias de la simulación base (T136, optimización
lineal por estación) es de 161 € al año, un 5,5 %. Ningún caso llega al 10 %, así que se mantiene
la carga al llegar. Salidas: `T136_cota.csv`, `T137_casos.csv`, `T137_mensual.csv`,
`T137_perfil_hora.csv`, `T137_resumen.csv` y la figura `T137_horas_baratas`. Las
[pruebas](test_horas_baratas.py) comprueban las ventanas y el calendario, y las de
[políticas de carga](test_politicas_carga.py), la nueva cola con ventanas y reserva.

## T152 · Comunidad energética

El [programa de la comunidad energética](venta_comunidad.py) parte del precio captado de T129
(`venta_excedentes.py`) y le suma lo que cobra en Italia una comunidad de energía renovable por la
energía que sus miembros producen y gastan en la misma hora dentro de la misma cabina primaria.
Es la tarifa premio de las plantas de hasta 200 kW, 80 + max(0; 180 − Pz) €/MWh con un máximo de
120, durante 20 años, ponderada con la producción de cada hora de 2025, y la valorización de ARERA
de 2024 (10,57 + 0,65 €/MWh). Con ese precio repite la elección de T109 en las 40 estaciones con
sitio para paneles.

| Caso | €/MWh | Estaciones con paneles | Módulos | Saldo al año |
|---|---:|---:|---:|---:|
| Solo venta (T129) | 97,53 | 26 | 58 | 554 € |
| Comunidad energética | 227,74 | 39 | 100 | 6 422 € |

Es una cota alta. Supone que otros miembros gastan a la misma hora toda la energía vertida y que la
comunidad se queda todo el premio, aunque la parte que pasa del 55 % debe ir a consumidores que no
son empresas o a fines sociales. No cuenta el suplemento de las regiones del centro ni las pérdidas
de red de la valorización. Fuentes: [GSE](https://www.gse.it/servizi-per-te/autoconsumo/gruppi-di-autoconsumatori-e-comunita-di-energia-rinnovabile/corrispettivi-e-tariffa),
[Assolombarda](https://www.assolombarda.it/servizi/energia/informazioni/decreto-cer-pubblicati-i-criteri-di-incentivazione-per-lenergia-condivisa),
[Regione Emilia-Romagna](https://energia.regione.emilia-romagna.it/comunita-energetiche/old/i-contributi-economici)
y [MyGreenBuildings](https://www.mygreenbuildings.org/2025/07/18/nuove-regole-operative-gse-comunita-energetiche-rinnovabili.html).
Salidas: `T152_comunidad.csv` y `T152_estaciones.csv`.

```powershell
$env:PYTHONPATH = ".;movilidad;estacion_recarga"
python estacion_recarga/venta_comunidad.py
```

## T139 · Cómo funciona el cargador compartido

El [script](cargador_compartido.py) repite el febrero del diseño (un cargador de 91 W por
estación, por orden de llegada) con los modelos de consumo A y B y sigue cada llegada: si empieza
a cargar al momento, cuánto espera su turno y si se alquila antes. El patinete que carga sigue
hasta llenarse o hasta que se alquila; entonces el turno pasa al siguiente de la cola. Se alquila
el patinete con menos batería que llega al destino con la reserva. Con A reproduce T105 y lo
comprueba.

| Modelo A, febrero | Valor |
|---|---:|
| Llegadas que necesitan carga | 18 861 |
| Empiezan al llegar · esperan · se alquilan antes de su turno | 80,6 % · 15,2 % · 4,2 % |
| Espera de los que esperan, media y P95 | 24,7 y 77,3 min |
| Tiempo de espera de llegadas de 16 a 20 h | 52,7 % |
| Cola más larga | 7 patinetes |
| Ocupación del cargador, media y máxima | 7,4 % y 18,7 % |
| Batería mínima A · B | 35,25 % · 35,75 % |
| Pico de la red A · B | 3,35 · 3,30 kW |

Salidas: `T139_resumen.csv`, `T139_cola.csv`, la figura `T139_cola_estacion` (un día de la
estación con más cola) y `frontend/public/datos/fase3/t139_cargador_compartido.json`.
