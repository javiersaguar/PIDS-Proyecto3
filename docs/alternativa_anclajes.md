# T147 · ¿Se pueden retirar 89 anclajes?

Resumido en el anexo «Alternativa con menos anclajes» de la [memoria](../memoria/G05-P3.pdf).

**Sí, si se acepta un margen menor.** En febrero se mantiene el objetivo del 95 % con 889 plazas, siempre que se ajuste el reparto de los 400 patinetes. Se ahorra un 9,1 % de plazas a cambio de 99 viajes menos. Para la propuesta principal se mantienen 978.

## Dos repartos sobre los mismos 128 sitios

Se simulan cronológicamente las 23 370 solicitudes elegibles de febrero de 2021. Se mantienen los emplazamientos de T32 que usa T39, el radio de 300 m en recta, las mismas 19 719 solicitudes cubiertas, los desvíos y la reserva de plaza en destino. Cada noche a las 4 se pueden mover hasta 100 patinetes. Cada estación tiene un cargador compartido por orden de llegada. El modelo A consume 13,5 Wh/km y el alquiler exige poder acabar el viaje con el 20 % de batería.

El cuantil determina la necesidad diaria de patinetes y plazas libres por estación. Se compara el 0,90 adoptado con el 0,86, un valor entre los dos niveles del barrido original que rodeaban el objetivo. Después se redistribuye la flota de 400 en proporción a la necesidad calculada. El 0,86 se eligió al explorar el mismo mes. No se ha demostrado que 889 sea el mínimo.

| Febrero completo | Referencia | Alternativa |
|---|---:|---:|
| Anclajes | 978 | 889 |
| Atendidos | 18 861 | 18 762 |
| Servicio sobre cubiertos | 95,65 % | 95,15 % |
| Servicio sobre elegibles | 80,71 % | 80,28 % |
| Margen sobre los 18 734 exigidos | 127 | 28 |
| Sin patinete | 688 | 640 |
| Sin plaza al llegar | 170 | 317 |
| Sin batería | 0 | 0 |
| Traslados nocturnos en todo el mes | 2 630 | 2 604 |
| Suma estimada de km de traslado | 3 528 | 3 725 |
| Días con servicio ≥ 95 % | 21 de 28 | 19 de 28 |
| Semanas con servicio ≥ 95 % | 3 de 4 | 2 de 4 |

La comparación [viaje a viaje](../resultados/tablas/movilidad/T147_cruce.csv) encuentra 18 589 servicios comunes. La alternativa pierde 272 y recupera otros 173. Los rechazos por falta de patinete bajan en 48 y los de plaza suben en 147. Los 3 651 fuera de cobertura son idénticos.

Se retira una plaza en 60 estaciones, dos en 13 y tres en una. Las otras 54 conservan su capacidad. En promedio, las estaciones pasan del 1,75 % al 3,30 % del tiempo llenas. El mayor cambio se da en E065, que pasa de cinco a tres plazas y del 1,58 % al 18,13 % del tiempo llena. El [detalle de las 128 estaciones](../resultados/tablas/movilidad/T147_estaciones.csv) permite localizar el coste del recorte.

## Qué aporta repartir de nuevo los patinetes

El cambio de stock equivale a colocar inicialmente 20 patinetes en otras estaciones. Los dos repartos son físicamente posibles con ambas capacidades. Se cruzan para medir su efecto con la misma operación nocturna.

| Stock inicial y objetivo nocturno | 978 plazas | 889 plazas |
|---|---:|---:|
| Reparto de referencia | 18 861 | 18 727 |
| Reparto de la alternativa | 18 870 | 18 762 |

Si solo se quitan las plazas se queda en el 94,97 %, siete viajes por debajo del umbral. Reajustar el reparto recupera 35 servicios. El beneficio del reajuste también depende de la capacidad. Con 978 plazas recupera nueve. En el [control de rebalanceo](../resultados/tablas/movilidad/T147_control.csv), sin traslados nocturnos el servicio cae al 83,20 % y el 83,12 %, respectivamente. Con tope de 220 llega al 95,95 % y el 95,36 %.

## Robustez

Las cuatro semanas de febrero se miden sin reiniciar el inventario. La referencia alcanza el 96,65 %, 96,35 %, 94,88 % y 95,00 %. La alternativa logra el 96,18 %, 95,74 %, 94,40 % y 94,53 %. El objetivo del proyecto es mensual.

En otra prueba se [reserva cada semana por turno](../resultados/tablas/movilidad/T147_validacion.csv) y se recalculan los cuantiles, el stock y las plazas con las tres restantes. Cada bloque se separa antes de formar los saldos diarios. Los emplazamientos permanecen fijos. Por tanto se contrasta el método de reparto, con capacidades variables, y no la ubicación elegida con febrero entero. Ambos métodos alcanzan el 95 % en las dos primeras semanas reservadas y fallan en las dos últimas.

### Aumento de solicitudes

Se replican solicitudes completas y se mueve la salida dentro de su hora observada. Cada nivel usa las mismas doce realizaciones para los dos diseños, con semillas de 2021 a 2032. Son pruebas de sensibilidad. Las frecuencias no estiman probabilidades de demanda futura.

| Solicitudes extra | Media con 978 | Media con 889 | Pruebas que alcanzan el 95 %, 978 / 889 |
|---|---:|---:|---:|
| 1 % | 95,32 % | 94,82 % | 12 de 12 / 0 de 12 |
| 5 % | 94,16 % | 93,53 % | 0 de 12 / 0 de 12 |
| 10 % | 92,72 % | 92,03 % | 0 de 12 / 0 de 12 |
| 25 % | 88,66 % | 87,78 % | 0 de 12 / 0 de 12 |

Con solo 234 solicitudes añadidas, la referencia se mueve entre el 95,19 % y el 95,42 % y la alternativa entre el 94,72 % y el 94,95 %. Con un 5 % más de solicitudes habría que revisar ambas configuraciones.

### Año simulado y energía

Con demanda plana se encadenan días de febrero por día de la semana. El servicio anual es del 95,61 % con 978 plazas y del 95,13 % con 889. La alternativa baja del 95 % en enero y octubre, mientras que la referencia cumple los doce meses. Con un 25 % más de solicitudes en marzo y octubre y un 50 % más de abril a septiembre, el servicio baja al 87,18 % y 86,26 %. Hay un rechazo por batería en cada opción. En ambos escenarios se conservan los 128 cargadores.

En febrero la demanda de los cargadores pasa de 577,98 a 575,39 kWh, con 3,35 kW de pico de cuarto de hora en ambas redes. La batería mínima pasa del 35,25 % al 37,24 %. Via del Colosseo conserva 13 plazas y pasa de 7,68 a 7,70 kWh. Se vuelve a calcular su balance horario con un panel de 445 W y 3,6 kWh útiles de batería. La demanda queda cubierta en febrero y en los dos años simulados, también con un 40 % menos de producción. Febrero arranca al mínimo útil y el año repite un ciclo hasta comprobar que el saldo de la batería cierra.

## Condición económica

Las tarifas observadas de los viajes atendidos suman 50 684,57 € y 50 424,16 € en febrero. Para comparar con T118 se anualiza febrero por 365/28, sin mezclarlo con la simulación del calendario. La alternativa ingresa 3 394,60 € menos al año. Los costes estimados bajan 649,29 € por personal de campo, marketing, pasarela de pago y electricidad. La electricidad se calcula sobre la demanda de las 127 estaciones conectadas, descontando la estación autónoma en ambas opciones.

Queda una diferencia de **2 745,31 € al año**. Como T118 presupuesta las estaciones completas, no acredita un ahorro por quitar una plaza. Para igualar el saldo de la referencia, la inversión anualizada y el mantenimiento evitados tendrían que sumar al menos **30,85 € por plaza retirada y año**. Si toda la diferencia fuera inversión inicial, diez años sin descuento ni reposición equivaldrían a unos 308 € por anclaje. No son precios de proveedor. Tampoco se conoce el coste marginal de recorrer las rutas reales de las furgonetas. Los kilómetros del simulador suman desplazamientos de patinetes.

## Reproducción

Desde la raíz, con el entorno del proyecto, los viajes locales y las tablas previas de T28, T39, T52, T55 y T59 disponibles, ejecutar en PowerShell.

```powershell
$env:PYTHONPATH=".;movilidad"
$env:PYTHONIOENCODING="utf-8"
.venv/Scripts/python.exe movilidad/alternativa_anclajes.py
```

[Programa](../movilidad/alternativa_anclajes.py) · [Resultados](../resultados/tablas/movilidad/T147_resultados.csv) · [Días, semanas y meses](../resultados/tablas/movilidad/T147_periodos.csv) · [Aumento de demanda](../resultados/tablas/movilidad/T147_demanda.csv) · [Costes](../resultados/tablas/movilidad/T147_economia.csv)
