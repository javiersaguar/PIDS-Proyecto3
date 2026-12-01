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
eje a 100°: al sur caben 4 módulos y paralelos al eje (acimut 190°) caben 8. Girar 10°
cuesta un 0,52 % de producción por kWp en febrero (PVWatts v8, misma consulta; clave
`NREL_API_KEY` o la pública `DEMO_KEY`) y casi duplica la energía de la cubierta.
T54 y T55 usan esa disposición
(`T52_produccion_hora_az190.csv`, bloque `disposicion`).

## T54 · Balance

[T54](T54_balance.ipynb) cruza la demanda horaria de la estación de T51 con la producción
de los 8 módulos. El [módulo](balance.py) hace el paso de una hora en el lado AC: sol a
la demanda, excedente a la batería, descarga ante déficit y red para el resto. Se parte
de batería vacía. Con 4 kWh no se importa nada en febrero y se vierten unos 292 kWh.
Salidas: `T54_balance_hora.csv` y `T54_resumen.csv`. Las [pruebas](test_balance.py)
cubren una hora sin sol, una con excedente, la batería llena, la descarga limitada por
potencia y el cierre del mes.

## T55 · Diseños

[T55](T55_disenos.ipynb) barre de 0 a 8 módulos, las baterías de 0, 4, 8 y 12 kWh y la
producción de referencia junto con un 40 % menos. La regla elige el de menos módulos y,
a igualdad, el de menos batería, entre los que caben y llegan al 95 % de horas activas
autónomas. Sale 1 módulo (0,445 kWp) y 4 kWh: el 100 % de las horas, también con poca
producción. Sin batería no se llega al 90 %. Todos los diseños caben en los 26 m².
PVWatts a 0,445 kWp da un 0,66 % más que escalar la serie de 1 kWp. Las
[pruebas](test_disenos.py) comprueban la red sin solar, el tope sin batería y la elección.

## T56 · Cuándo cargar

[T56](T56_carga.ipynb) reutiliza el simulador acoplado con las políticas de carga al
llegar, solo por debajo del 80 % y solo con sol, en la red de 128 estaciones. El
criterio, escrito antes, admite perder un 1 % de los viajes atendidos. No se pierde
ninguno. En la estación, con el diseño de T55, no se importa nada: las sesiones
suman menos que los 10,44 kWh de T50 porque el patinete empieza lleno y puede irse
antes. El pico de la red pasa de 3,85 kW a 13,63 kW si solo se carga con sol, y al
cierre quedan 8,91 kWh sin cargar en la flota. Las [pruebas](test_carga.py)
comprueban el reparto horario y que la tracción, en corriente alterna, cuadra con T50.

## T57 · Previsión

[T57](T57_prevision.ipynb) compara, en la semana del 22 al 28, la misma hora de ayer
con la media de esa hora en los días ya vistos. La media se equivoca 16 Wh y ayer
25 Wh; en las horas con demanda, 33 Wh. No cambia el diseño. Las
[pruebas](test_prevision.py) comprueban que la media no usa el futuro.

## T58 · Año

[T58](T58_anual.ipynb) escala la serie archivada de 1 kWp a 190° hasta los 0,445 kWp
de T55 y repite la demanda de febrero a lo largo del año típico. Produce 615 kWh y
no importa nada. Febrero de 2021 tiene toque de queda: la repetición no es una
previsión de la demanda. Las [pruebas](test_anual.py) comprueban que febrero cuadra
con la serie versionada.

## T59 · Coste

[T59](T59_coste.ipynb) separa la inversión (1,62 €/Wp de ETIP PV y 400–1200 €/kWh de
McKinsey) de la operación (0,3111 €/kWh de Eurostat y 10 €/kWp al año). En febrero
se evitan 2,0 kg de CO₂ con el factor de consumo de ISPRA. Si febrero se repitiera,
el ahorro anual sería de 38 € y la inversión tardaría entre 61 y 146 años. Las
[pruebas](test_coste.py) separan la energía evitada de la inversión.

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
