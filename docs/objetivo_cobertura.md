# Estudio del objetivo de cobertura

T25–T28 exigen que la red cubra al menos el **80 %** de los viajes del ajuste con los
dos extremos a menos del radio de acceso (`OBJETIVO_PCT` en `movilidad/redes.py`).
Este estudio comprueba si, con los mismos datos y el mismo método, hay un porcentaje
que se justifique mejor y qué costaría cambiarlo.

[Script](../movilidad/objetivo_cobertura.py) · [Curva](../resultados/tablas/movilidad/T28_objetivo_cobertura.csv) · [Criterios](../resultados/tablas/movilidad/T28_objetivo_criterios.csv) · [Figura](../resultados/figuras/movilidad/T28_objetivo_cobertura.png)

## Método

- Para cada radio (200, 250, 300 y 400 m) y cada objetivo entre el 50 y el 95 % se
  repite el procedimiento de T26: voraz, intercambios para quitar estaciones y MILP con
  10 s de límite. Cada red se audita con la relajación lineal de `certificados.py`, que
  da una cota inferior del número de estaciones.
- Todo se elige con la semana de **ajuste** (1–21/02, 16 756 viajes). La semana
  **reservada** (22–28/02, 6 614 viajes) solo mide las redes ya elegidas; no se usa
  para escoger el porcentaje.
- La fila del 80 % a 300 m reproduce T26: **159 estaciones**, cota 154.

Indicadores de cada objetivo:

| Indicador | Definición |
|---|---|
| Viajes por estación | Viajes nuevos cubiertos por cada estación añadida hasta el objetivo siguiente |
| Elasticidad | (Δ viajes / viajes) ÷ (Δ estaciones / estaciones). Con 0,5, un 1 % más de estaciones solo aporta un 0,5 % más de viajes |
| P90 | Distancia por debajo de la cual queda el 90 % de los **extremos** (orígenes y destinos) a su estación más cercana. Si P90 ≤ R, nueve de cada diez extremos tienen estación dentro del radio |

## Resultados

![Coste y P90 de cada objetivo](../resultados/figuras/movilidad/T28_objetivo_cobertura.png)

La banda bajo cada curva va hasta la cota inferior certificada. A 200 m las redes son
óptimas (salvo una estación al 76 %); a 300 m el hueco es de 5 a 8 estaciones.

Tramo central de la curva (tabla completa en el CSV de criterios):

| Radio | Objetivo | Estaciones (cota) | Viajes por estación | Elasticidad | P90 (m) | Cobertura en reserva |
|---:|---:|---:|---:|---:|---:|---:|
| 200 m | 78 % | 276 (276) | 25,2 | 0,53 | 244,8 | 74,7 % |
| | **80 %** | **289 (289)** | 23,3 | **0,50** | 218,7 | 76,8 % |
| | 82 % | 303 (303) | 21,1 | 0,47 | 204,5 | 79,1 % |
| | 84 % | 319 (319) | 19,1 | 0,43 | **198,2** | 81,6 % |
| 250 m | 78 % | 215 (213) | 31,1 | 0,51 | 278,5 | 72,8 % |
| | **80 %** | **225 (224)** | 29,4 | **0,49** | 265,1 | 74,9 % |
| | 82 % | 237 (235) | 26,2 | 0,45 | 252,8 | 77,5 % |
| | 84 % | 249 (248) | 26,7 | 0,47 | **244,4** | 79,2 % |
| 300 m | 78 % | 152 (146) | 42,4 | 0,49 | 318,3 | 73,8 % |
| | **80 %** | **159 (154)** | 38,1 | **0,45** | 309,8 | 75,6 % |
| | 82 % | 168 (163) | 31,6 | 0,39 | 301,7 | 78,4 % |
| | 84 % | 179 (173) | 30,5 | 0,39 | **295,5** | 80,7 % |
| 400 m | 80 % | 86 (78) | 108,7 | 0,69 | 415,1 | 78,4 % |
| | 84 % | 94 (86) | 55,5 | 0,37 | **391,1** | 82,5 % |

Viajes por estación y elasticidad se refieren al tramo que empieza en ese objetivo.

## Criterios evaluados

### 1. Codo de la curva (Kneedle): descartado

Normalizando la curva desde 0 estaciones hasta el 95 %, el codo sale en el **60 %**
para los cuatro radios. Es un artefacto de los extremos elegidos: al 60 % el P90 aún
pasa de 500 m (más de 900 m a 200 m), así que esa red deja fuera a muchos usuarios.
Mover el último punto mueve el codo, por lo que no sirve para fijar el objetivo.

### 2. Rendimientos decrecientes: apoya el 80 %

La elasticidad baja de forma continua. Cruza **0,5**, el punto en que cada estación
añadida rinde la mitad que la media de las ya instaladas, entre el **78 y el 82 %** en
los tres radios principales:

- 200 m: 0,50 justo en el 80 %.
- 250 m: 0,51 en el 78 % y 0,49 en el 80 %.
- 300 m: 0,49 en el 78 % y 0,45 en el 80 %. Por debajo la curva tiene ruido (0,49 en
  el 72 % y 0,62 en el 74 %) porque la red de cada objetivo se optimiza por separado.

A partir del 86–88 % la elasticidad cae por debajo de 0,4 y al 90 % ronda 0,25–0,30:
a 300 m, pasar del 85 al 95 % exige unas 78 estaciones, más que las 59 del tramo del 70 al 85 %.

A 400 m los valores oscilan (0,69 a 0,37 en tramos vecinos) porque cada estación
cubre muchos viajes y el número de estaciones es pequeño; no se usa para decidir.

### 3. Nueve de cada diez extremos dentro del radio: da el 84 %

Pedir P90 ≤ R se cumple por primera vez en el **84 %** en los cuatro radios (198,2,
244,4, 295,5 y 391,1 m). Es el único criterio que da la misma cifra para todos los
radios, y tiene una lectura directa para el usuario. Al 80 % el P90 está un 3–9 % por
encima del radio (218,7 m a 200 m y 309,8 m a 300 m).

### 4. Semana reservada: solo como control

En los radios principales la cobertura cae entre 2,3 y 5,4 puntos (3,2 de media en todo el estudio) en la semana
reservada (75,6 % frente a 80,0 % en la red de 300 m). La red con más cobertura en el ajuste
lo es también en la reserva, de modo que el orden entre objetivos se conserva. Elegir el 84 % porque en la reserva da el
80,7 % sería usar la semana de prueba para decidir, y deja de ser una validación.

## Coste de cambiar el objetivo

| Objetivo | Estaciones a 300 m | Diferencia | P90 | Reserva | Qué habría que repetir |
|---:|---:|---:|---:|---:|---|
| 80 % (actual) | 159 | — | 309,8 m | 75,6 % | Nada |
| 82 % | 168 | +9 (+5,7 %) | 301,7 m | 78,4 % | T26–T50, web, memoria y presentación |
| 84 % | 179 | +20 (+12,6 %) | 295,5 m | 80,7 % | T26–T50, web, memoria y presentación |

Pasar al 84 % cubre 691 viajes más del ajuste (4,1 puntos) con 20 estaciones más y
obliga a rehacer la elección de T28 y todo lo que depende de la red: transferencia,
flota, rebalanceo, consumo por estación y dimensionado de la recarga.

## Decisión

**Se mantiene el 80 %.** Se fijó antes de optimizar, coincide con el punto de
rendimientos decrecientes de los radios principales (elasticidad ≈ 0,5) y cambiarlo
no mejora la red lo bastante para compensar rehacer la cadena.

Con lo calculado no hay un porcentaje «más exacto» en sentido estricto: cada criterio
objetivo da una cifra distinta. Los dos que se sostienen dan el 80 % (rendimiento) y el
84 % (P90 dentro del radio). El **84 %** queda documentado como alternativa si se quiere
garantizar que nueve de cada diez orígenes y destinos tengan estación dentro del
radio, con un coste de 20 estaciones más a 300 m.

### Preguntas previsibles

- **¿Por qué no el 90 %?** Exige 214 estaciones a 300 m (+35 %) y la elasticidad ya
  está en 0,24: cada estación nueva cubre menos de una cuarta parte de lo que aporta
  una media.
- **¿Por qué no el 70 %?** Ahorra 33 estaciones, pero el P90 sube a 359 m y la
  elasticidad todavía es 0,59: las estaciones siguientes siguen rindiendo bien.
- **¿Se eligió el 80 % mirando los resultados?** No. Se fijó como regla de T25–T28 antes de
  resolver la optimización; este estudio lo contrasta después con criterios explícitos.
- **¿Por qué no dar el objetivo sobre la reserva?** Porque esa semana se guarda para
  medir la transferencia (T30). Su único papel aquí es confirmar que la caída es
  parecida en todos los objetivos.
