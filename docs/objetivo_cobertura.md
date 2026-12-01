# Objetivo de cobertura

T25–T28 y el estudio de ubicación exigen que la red cubra un porcentaje de los viajes con
los **dos extremos** a menos del radio de acceso (`OBJETIVO_PCT` en `movilidad/redes.py`).
Ese porcentaje no se fija a ojo ni con una estimación propia: sale de una norma de servicio
publicada.

[Script de la curva](../movilidad/objetivo_cobertura.py) · [Curva](../resultados/tablas/movilidad/T28_objetivo_cobertura.csv) · [Criterios](../resultados/tablas/movilidad/T28_objetivo_criterios.csv) · [Figura](../resultados/figuras/movilidad/T28_objetivo_cobertura.png) · [Objetivo con la red del estudio](../resultados/tablas/movilidad/T28_ubicacion_objetivo.csv)

## La norma

La Toronto Transit Commission fija en sus normas de servicio que el **90 % de la población
y del empleo** quede a menos de **400 m andando** (unos 5 minutos) del servicio
(TTC, *Service Standards and Decision Rules for Planning Transit Service*, mayo de 2024,
apartado 2.3.1;
[PDF](https://cdn.ttc.ca/-/media/Project/TTC/DevProto/Documents/Home/About-the-TTC/Projects-Landing-Page/Transit-Planning/Service-Standards_May-2024.pdf)).

Para llevarla a este proyecto:

- La demanda no son residentes ni empleos, sino los **orígenes y destinos** de los viajes de
  febrero (46 740 extremos de 23 370 viajes).
- Los 400 m andando se pasan a línea recta con el factor de rodeo de T15 (1,331):
  400 / 1,331 ≈ **300 m**, el radio elegido.
- La norma pide, por tanto, que el **90 % de los extremos** tenga una estación a menos de
  300 m en línea recta.

La norma habla de extremos sueltos, pero el diseño se mide con viajes completos (los dos
extremos cubiertos), que es lo que necesita un sistema con estaciones. El **objetivo** es el
menor porcentaje de viajes con los dos extremos cubiertos cuya red cumple la norma.

## Con qué red se comprueba

La red del proyecto sale del estudio de ubicación (MILP con separación mínima de 375 m sobre
candidatos H3 11, `ubicacion.py`). Para cada objetivo del 82 al 86 % se resuelve ese MILP y
se mide qué parte de los extremos queda dentro del radio (`ubicacion.py objetivo`):

| Objetivo (viajes con los dos extremos) | Estaciones (cota inferior) | Extremos dentro de 300 m | P90 de la distancia (m) | ¿Cumple la norma? |
|---:|---:|---:|---:|---|
| 82 % | 122 (118) | 89,04 % | 311,3 | No |
| 83 % | 125 (121) | 89,86 % | 301,4 | No |
| **84 %** | **128 (124)** | **90,53 %** | **296,9** | **Sí** |
| 85 % | 131 (128) | 91,08 % | 294,1 | Sí |
| 86 % | 135 (131) | 91,66 % | 291,5 | Sí |

**El 84 % es el menor objetivo que cumple la norma.** Con el 83 % quedan fuera del radio el
10,14 % de los extremos. Cada punto de objetivo cuesta unas tres o cuatro estaciones.

Con febrero completo (23 370 viajes y 8 550 candidatos H3 11), el MILP completo no encuentra
en 40 minutos redes mejores que la heurística, aunque su cota inferior es válida. Por eso
cada objetivo se resuelve con el mismo modelo sobre los candidatos H3 11 a menos de 150 m de
las mejores redes conocidas (`ubicacion.py vecindad`). La cota de la tabla es la del modelo
completo.

Todo se calcula con los 28 días de febrero. No se reserva ninguna semana: la variación por
días y semanas se mide después sobre la red fijada (T30, T32 y T34).

## Contraste con el catálogo de T24

`objetivo_cobertura.py` repite el procedimiento de T26 (voraz, intercambios y MILP con 10 s
por caso) sobre los 615 candidatos de T24, **sin separación**, para cada radio y cada
objetivo del 50 al 95 %, y audita cada red con la relajación de `certificados.py`, que da
una cota inferior del número de estaciones.

![Coste y P90 de cada objetivo](../resultados/figuras/movilidad/T28_objetivo_cobertura.png)

| Radio | Objetivo | Estaciones (cota) | Extremos dentro del radio | P90 (m) | Elasticidad del tramo siguiente |
|---:|---:|---:|---:|---:|---:|
| 200 m | 80 % | 293 (293) | 87,8 % | 220,6 | 0,52 |
| | 82 % | 307 (307) | 89,2 % | 204,0 | 0,47 |
| | **84 %** | **323 (323)** | **90,5 %** | **197,9** | 0,44 |
| 250 m | 80 % | 232 (230) | 88,4 % | 264,0 | 0,50 |
| | 82 % | 243 (241) | 89,6 % | 253,7 | 0,49 |
| | **84 %** | **255 (254)** | **90,8 %** | **243,9** | 0,45 |
| 300 m | 80 % | 165 (158) | 88,5 % | 309,6 | 0,52 |
| | 82 % | 173 (167) | 89,7 % | 301,5 | 0,44 |
| | **84 %** | **183 (177)** | **91,1 %** | **294,3** | 0,37 |
| 400 m | 80 % | 87 (79) | 88,4 % | 415,8 | 0,49 |
| | 82 % | 91 (83) | 89,4 % | 406,9 | 0,43 |
| | **84 %** | **97 (87)** | **90,9 %** | **392,7** | 0,40 |

- **En los cuatro radios, el 84 % es el primer objetivo que cumple la norma.** Con el 82 %
  quedan dentro del radio entre el 89,2 y el 89,7 % de los extremos.
- Cumplir la norma equivale a que el P90 de la distancia de los extremos a su estación quede
  por debajo del radio: al 84 % está en 197,9, 243,9, 294,3 y 392,7 m.
- La elasticidad es (Δ viajes / viajes) ÷ (Δ estaciones / estaciones) en el tramo hasta el
  objetivo siguiente. Con 0,5, un 1 % más de estaciones aporta un 0,5 % más de viajes. Cruza
  0,5 entre el 78 y el 82 % y sigue bajando: al 90 % ronda 0,25–0,30.
- A 300 m, el 84 % cuesta 18 estaciones más que el 80 % (183 frente a 165) sobre este
  catálogo. Con los candidatos finos del estudio el coste es menor (ver
  [estudio de ubicación](estudio_ubicacion.md)).

## Criterios descartados

- **Codo de la curva (Kneedle).** Sale en el 60 % a 200 y 250 m y en el 70 % a 300 y
  400 m. Depende de dónde se corte la curva y, en ese punto, el P90 pasa de 350 m (de 700 m
  a 200 y 250 m): deja fuera a muchos usuarios.
- **Rendimientos decrecientes (elasticidad 0,5).** Da el 78–82 %, según el radio. Es una
  regla de economía de la propia curva, no un nivel de servicio publicado.
- **Un porcentaje redondo (80 %).** Era la regla inicial de T25–T28. No tiene respaldo en
  ninguna norma.

## Decisión

**Objetivo del 84 % de los viajes con los dos extremos a menos de 300 m.** Es el menor que
cumple la norma de la TTC, tanto con la red del estudio como con el catálogo de T24 en los
cuatro radios.

### Preguntas previsibles

- **¿Por qué una norma de transporte público?** Es una norma publicada y en vigor sobre la
  distancia que se acepta andar hasta un servicio de movilidad, con un umbral (400 m, unos
  5 minutos) que coincide con el radio de acceso que T15 y T28 ya consideraban razonable.
- **¿Por qué no el 90 % de los viajes?** La norma pide el 90 % de los extremos, no de los
  viajes. Cubrir el 90 % de los viajes completos exige 221 estaciones a 300 m sobre T24
  (+21 % sobre el 84 %), con una elasticidad de 0,24.
- **¿Se eligió el 84 % mirando los resultados?** El criterio (menor objetivo que cumple la
  norma) se fijó antes de calcular la curva y la red; los cálculos solo dicen qué porcentaje
  lo cumple.
- **¿Y si el rodeo fuera otro?** Con 1,329 (el valor de `config.yaml`, del primer cálculo de
  T15) o 1,331, 400 m andando son 300 m en línea recta.
