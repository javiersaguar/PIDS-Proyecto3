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
