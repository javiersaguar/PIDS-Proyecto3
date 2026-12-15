# Datos procesados

## Qué contiene

- `viajes_limpios.parquet`, con los viajes normalizados y sus marcas de calidad. Las fechas están en la zona horaria de Roma (`Europe/Rome`) y se comprueba la coherencia de duraciones, distancias, velocidades y coordenadas. Los registros sospechosos llevan sus marcas en la columna `motivo`.
- La tabla de recuentos antes y después de cada filtro de la limpieza.
- Las tablas derivadas que comparten movilidad, consumo y recarga para trabajar con los mismos viajes y enlazar sus resultados, como la asignación de viajes a estaciones o la energía de cada viaje.

Los criterios de calidad y las unidades están en [docs/datos.md](../../docs/datos.md). Las figuras y tablas finales se publican en [resultados/](../../resultados/README.md).

## Viajes limpios

| Campo | Significado |
|---|---|
| `trip_id` | Identificador estable del viaje, derivado del CSV |
| `idS` | Patinete observado |
| `tsO`, `tsD` | Salida y llegada en `Europe/Rome` |
| `lonO`, `latO`, `lonD`, `latD` | Coordenadas de origen y destino (WGS84) |
| `dis_m`, `tt_s`, `vel_kmh` | Distancia recorrida, tiempo de recorrido y velocidad media |
| `price_eur` | Precio del viaje |
| `periodo` | `ajuste` o `reservada`, de la primera versión del análisis. El diseño usa febrero completo y no lo lee |
| `motivo` | Todas las marcas de calidad, separadas por `;` |
| `elegible` | Si el viaje entra en el análisis |

Un viaje conserva el mismo `trip_id` desde la limpieza hasta su llegada y su recarga.

## Entrega de consumo a recarga

El [notebook T41–T43](../../consumo/T41_T43_modelo_b.ipynb) genera
`T43_energia_viaje.parquet` con los dos consumos, desnivel y variables de
contraste de cada viaje elegible. El [notebook T44–T45](../../consumo/T44_T45_agregados.ipynb)
genera `T44_entrada_recarga.parquet` a partir de las devoluciones atendidas de T39.

| Campo | Significado |
|---|---|
| `trip_id`, `idS` | Identificador del viaje y del patinete observado |
| `red`, `periodo` | Red ensayada y corte del periodo por salida |
| `tsD` | Hora de devolución en `Europe/Rome` |
| `estacion_destino` | Estación de devolución asignada en la simulación |
| `energia_wh_a`, `energia_wh_b` | Energía a reponer en batería en Wh con el Modelo A y B calibrado |

La clave es `(red, trip_id)`. La fase 3 selecciona `red == "habitual"`
y mantiene ajuste y reserva separados. El caso base usa A y B se usa como
sensibilidad por estación.
