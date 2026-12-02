# Propuesta para la defensa de la red y la recarga

## Diapositiva 1. Cuántas estaciones exige la meta de cobertura

| Meta de viajes | Recta 300 m | Recta 400 m | Recta 500 m | A pie 300 m | A pie 400 m | A pie 500 m |
|---|---:|---:|---:|---:|---:|---:|
| 84 % | 127 | 85 | 56 | — | 155 | 102 |
| 90 % | 155 | 100 | 68 | — | 200 | 124 |
| 95 % | 194 | 125 | 83 | — | — | 158 |

Cada número indica el menor tamaño encontrado que supera también el 90 %
de extremos. A 300 m a pie y hasta 256 estaciones se llega al 74,38 %;
a 400 m a pie se llega al 93,17 % con ese mismo tope. Abrir todo el catálogo
sin separación supera las metas, por lo que las celdas vacías indican
«búsqueda sin solución». La fila del 84 % en recta permite explicar por
qué 127 es una nueva alternativa y la explotación archivada sigue
comparándose con la red conocida de 128.

Guion breve. «Medir por calles cambia la pregunta. A 500 m, pasar del 84 %
al 90 % añade 22 emplazamientos. Llegar al 95 % añade otros 34. Después
simulamos cuántos de esos viajes cubiertos se pueden atender».

[Cobertura y cotas](../resultados/tablas/movilidad/T101_cobertura.csv)

## Diapositiva 2. Qué añade mayor cobertura y cuándo compensa

Comparar la red oficial de 128 estaciones con las redes de 102, 124 y 158
estaciones a 500 m a pie. Poner juntos cobertura de ambos extremos, viajes
atendidos sobre el total, flota y anclajes. El 95 % de servicio usa como
denominador los viajes cubiertos. Mostrar el resultado de febrero y separar
el efecto del perfil de stock por tipo de día del efecto de cambiar la red.

| Red | Estaciones | Patinetes | Anclajes | Viajes atendidos |
|---|---:|---:|---:|---:|
| Oficial, 300 m en recta | 128 | 400 | 978 | 18 861 |
| 84 % a 500 m a pie | 102 | 292 | 724 | 18 675 |
| 90 % a 500 m a pie | 124 | 338 | 805 | 20 007 |
| 95 % a 500 m a pie | 158 | 381 | 918 | 21 099 |

Para máximo beneficio, explicar la decisión con un punto de equilibrio
entre dos redes bajo el mismo criterio de acceso. El margen parcial
descuenta electricidad y deja explícitos los precios de equipo, instalación,
mantenimiento y rebalanceo que aún faltan. Así se puede decir qué coste
hace cambiar la elección sin presentar un beneficio neto sin respaldo.
Pasar de 102 a 124 estaciones deja 47 320 €/año adicionales para cubrir
equipo y operación si se anualiza febrero. Si solo se cobra por
emplazamiento, el punto de equilibrio es 2 151 €/estación·año.

La presentación ya lee `T101_matriz.csv` para las metas de cobertura.
Los casos económicos se pueden ilustrar con la tabla de equilibrios.
[Matriz](../resultados/tablas/movilidad/T101_matriz.csv) ·
[Equilibrios](../resultados/tablas/movilidad/T101_equilibrio.csv)

## Diapositiva 3. Cargadores por estación y aprovechamiento solar

Mostrar el punto de partida con un cargador por anclaje, los repartos fijos
de uno cada dos y uno cada cuatro, y la asignación por estación. Comparar
viajes atendidos, rechazos por batería, potencia instalada y pico horario.
Presentar el contraste con demanda reforzada y producción solar reducida.

| Red | Cargadores por anclaje | Uno cada dos | Uno cada cuatro | Ajustados | Atendidos en febrero |
|---|---:|---:|---:|---:|---:|
| Oficial, 128 estaciones | 978 | 518 | 287 | 128 | 18 861 |
| 102 estaciones | 724 | 389 | 211 | 102 | 18 675 |
| 158 estaciones | 918 | 503 | 284 | 158 | 21 099 |

Guion breve. «En las tres redes, compartir un cargador por estación
conserva los atendidos y deja cero rechazos por batería. Con un 25 %
más de solicitudes, la falta de patinetes y plazas reduce el servicio
incluso con un cargador por anclaje. En la de 102, concentrar la carga
en horas de sol con reserva sube el pico de 3,01 a 8,82 kW».

En un segundo gráfico, comparar electricidad de red, solar directa y solar
con batería estacionaria para un emplazamiento por red. El perfil publicado
se refiere a Via del Colosseo. Para otros puntos es un escenario de exposición
equivalente que debe contrastarse sobre el terreno.
En el punto candidato de la red de 102 estaciones, la compra de energía
en febrero pasa de 13,61 a 6,36 kWh con solar directa y a 0,00 kWh con
batería. Con un 25 % más de solicitudes y un 40 % menos de sol, la batería
necesita 0,83 kWh de respaldo. Mostrar que el ahorro eléctrico por sí solo
marca un coste máximo de unos 48 €/año para el equipo si se repite febrero.

[Comparación](../resultados/tablas/movilidad/T102_comparacion.csv) ·
[Balance solar](../resultados/tablas/movilidad/T102_solar.csv)
