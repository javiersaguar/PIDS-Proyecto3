# Estudio de ubicación: solape, objetivo del 84 % y patinetes por estación

En la revisión con los tutores salieron dos cambios para la red de T26–T28:

1. **Las estaciones se solapan demasiado.** Hay que corregirlo.
2. **El objetivo de cobertura pasa del 80 al 84 %** de los viajes con los dos extremos
   cubiertos. Es el primer porcentaje en el que nueve de cada diez orígenes y destinos
   quedan dentro del radio ([estudio del objetivo](objetivo_cobertura.md)).

Este estudio rehace la ubicación con las dos condiciones. Fija tres cosas: el número de
estaciones, la posición exacta de cada una, y los patinetes y anclajes que lleva. Cada
viaje que se deja sin cubrir o sin atender queda clasificado con su motivo. Al final está
el plan para llevar la nueva red a todo el proyecto.

[Script](../movilidad/ubicacion.py) · [Tablas `T28_ubicacion_*`](../resultados/tablas/movilidad/) · [Figuras `T28_ubicacion_*`](../resultados/figuras/movilidad/)

## Revisión de la red archivada

El recálculo independiente confirma la cobertura y la separación de las dos redes
archivadas. En la de 126 estaciones, el afinado anterior perdió 49 viajes cubiertos
y ganó 64 en el ajuste. Se ha corregido el script para conservar cada viaje cubierto.
Con esa regla, a partir de la misma solución MILP, se obtienen 14 079 viajes cubiertos
en ajuste (84,02 %) y 5 197 en reserva (78,58 %), con un mínimo entre estaciones de
395,39 m. El dimensionado de esta variante da 366 patinetes y 894 anclajes.
En los sectores de T29, cubre a pie a 400 m el 81,6 % de los viajes comparables de
ajuste y el 81,0 % de reserva.
La red de 96 estaciones conserva sus viajes de ajuste y llega al 84,05 % en
ajuste y al 80,09 % en reserva con el afinado corregido.

Las tablas de red y dimensionado de las secciones siguientes describen las
**posiciones archivadas**. Antes de migrarlas hay que confirmar qué afinado se usará
y revisar los avisos cartográficos. La comprobación de T24 en las 126 posiciones no
detecta ninguna en agua. Señala 2 próximas a la orilla y 12 próximas a vías
restringidas. La proximidad es un aviso para verificar el acceso y el espacio disponible.
Para Via Portuense se localizó un candidato a 59,49 m que conserva los 14 093 viajes
cubiertos y la separación. Los demás avisos requieren verificación o una búsqueda
conjunta de posiciones para conservar todos los viajes.

## Resumen de las posiciones archivadas

| | Red actual (80 %) | **Red recomendada (84 %)** |
|---|---:|---:|
| Estaciones | 159 | **126** (el óptimo está entre 123 y 126) |
| Viajes con los dos extremos cubiertos, ajuste / reserva | 80,0 % / 75,6 % | **84,1 % / 78,7 %** |
| Área de los círculos que se pisa | 20,7 % | **6,4 %** |
| Extremos cubiertos con dos o más estaciones a menos del radio | 35,5 % | **10,0 %** |
| Distancia a la estación vecina: mínima / mediana | 322 m / 364 m | **382 m / 513 m** |
| Viajes con estación a pie (≤ 400 m por la calle) en los dos extremos, ajuste / reserva | 78,2 % / 78,2 % | **82,8 % / 81,7 %** |
| Patinetes / anclajes | 400 / 966 | **363 / 892** |
| Viajes atendidos sobre el total, ajuste / reserva | 76,1 % / 70,6 % | **79,9 % / 74,15 %** |

- **Radio:** 300 m, el mismo que la red actual (unos 5 minutos andando).
- **Separación mínima entre estaciones:** 375 m (1,25 R).
- **Candidatos:** puntos reales de aparcamiento en celdas H3 de resolución 11, en lugar de
  los 600 centros de T24.
- **Método:** programación lineal entera (MILP) resuelta con HiGHS desde SciPy. Después,
  ubicación exacta de cada estación y dimensionado de T32 y T34 con ajuste fino por
  estación.

Con el 84 % la red tiene 33 estaciones menos que la actual con el 80 % y un tercio de su
solape. La mejora no sale de cambiar el objetivo, sino de dos cosas: candidatos más finos
que los de T24 y un método que se acerca al óptimo y dice cuánto le falta.

## 1. Diagnóstico: de dónde viene el solape

| Indicador | Qué mide |
|---|---|
| Área solapada | 1 − área de la unión de los círculos / (k · πR²). Con 0 % ningún círculo pisa a otro |
| Extremos redundantes | Porcentaje de los orígenes y destinos cubiertos que tienen dos o más estaciones a menos de R |
| Vecino más próximo | Distancia de cada estación a la más cercana. Por debajo de 2R los dos círculos se cortan |

El solape no lo provoca el modelo de T26: viene del **catálogo de candidatos de T24**.
Sus 600 candidatos proceden de centros H3 de resolución 9, con vecinos a unos 353 m
en la malla regular y siete posiciones corregidas por agua. Con R = 300 m, dos
círculos se cortan siempre que sus centros estén a menos de
600 m. Por eso, en cualquier zona con demanda continua, las estaciones elegidas acaban en
celdas contiguas: 322 m de mínimo y 364 m de mediana entre vecinas en la red actual.

Con ese catálogo, **quitar el solape no es compatible con el 84 %**:

- Con 375 m de separación, la revisión del MILP de cobertura máxima obtuvo una
  cota superior de **12 599 de 16 756 viajes** (75,2 %, redondeado al alza).
  Incluso la cota superior queda por debajo del 84 %.
- Sin separación, el óptimo demostrado son **174 estaciones**, con el 20,7 % del área
  solapada.

Para corregir el solape hay que cambiar de dónde salen los candidatos.

## 2. Método

### 2.1 Datos

Igual que en T25–T28. Todo se elige con el periodo de **ajuste** (1–21/02, 16 756 viajes).
La **reserva** (22–28/02, 6 614 viajes) solo mide las redes ya elegidas y no interviene
en ninguna decisión.

### 2.2 Candidatos finos

Se usan celdas H3 de resolución 10 (unos 76 m de lado, 2 684 celdas con extremos) para el
barrido, de resolución 11 (unos 29 m, 7 264 celdas) para la red final y de resolución 12
(unos 11 m, 14 407 celdas) como control. El candidato de cada celda no es su centro
geométrico. Es el **extremo de viaje observado más cercano al centroide de los extremos de
la celda**, una posición registrada en el GPS. La revisión urbana comprueba el agua,
el acceso y la referencia vial antes de adoptar las ubicaciones.

### 2.3 Modelo: cobertura parcial con separación mínima

Es el LSCP parcial de T26 con una restricción más:

```
minimizar    Σ_i x_i                                   (número de estaciones)
sujeto a     y_t ≤ Σ_{i ∈ O(t)} x_i                    para cada viaje t (origen cubierto)
             y_t ≤ Σ_{i ∈ D(t)} x_i                    para cada viaje t (destino cubierto)
             Σ_t y_t ≥ ⌈0,84 · N⌉                      (objetivo del 84 %)
             x_i + x_j ≤ 1   si d(i, j) < S             (separación mínima S)
             x_i ∈ {0, 1},  0 ≤ y_t ≤ 1
```

- O(t) y D(t) son los candidatos a menos de R del origen y del destino del viaje t.
- Las distancias son de haversine.
- y_t puede ser continua: con x entera, el máximo de Σ y_t es el número de viajes
  cubiertos, que es entero.
- Los viajes con los mismos conjuntos O(t) y D(t) se agrupan en una sola variable con su
  peso.
- Las restricciones se refuerzan con **cliques**. Los círculos de diámetro S en la
  proyección local proponen grupos. Se comprueba que cada par del grupo sea
  incompatible por haversine antes de añadir la fila Σ x ≤ 1.

### 2.4 Cómo se resuelve

Hay dos vías, y se usa la mejor de las dos:

1. **Cadena heurística.** Voraz que respeta S, intercambios de una estación, eliminación
   sucesiva, continuación desde la separación anterior, ubicación exacta y alternancia.
   Es rápida (minutos) y sirve para barrer muchos radios y separaciones.
2. **MILP completo con HiGHS** (`scipy.optimize.milp`), con 40 minutos de límite por caso
   y un hueco relativo del 1 %. Si no termina, devuelve la mejor red encontrada y una
   **cota inferior demostrada** del número de estaciones. Así se sabe a qué distancia
   queda cada red del óptimo.

A la red del MILP se le aplican después dos pasos:

- **Ubicación exacta** (`acercar`). Mueve cada estación dentro de un radio de 150 m al
  punto que minimiza Σ min(d, R) de los extremos que atiende, sin perder ningún viaje
  cubierto ni romper S. Es una p-mediana truncada con la cobertura fija: acerca la estación
  a sus usuarios sin cambiar qué viajes cubre.
- **Alternancia.** Intenta quitar estaciones después de moverlas, por si se libera algún
  hueco.

### 2.5 Dimensionado por estación

A cada red se le aplica la cadena de T32 y T34 más un ajuste fino:

1. **Regla de T32:** el cuantil más pequeño de la demanda acumulada que atiende al menos el
   95 % de los viajes cubiertos con 100 movimientos de rebalanceo por noche.
2. **Regla de T34:** la flota mínima que mantiene ese 95 %, repartida con `repartir_flota`.
3. **Traslados marginales:** se mueve de una estación a otra un patinete o un anclaje. En
   cada paso cede la que menos lo necesita y lo recibe la que más viajes rechaza. Se acepta
   el traslado solo si atiende más viajes del ajuste.
4. **Flota mínima otra vez** con el reparto ya corregido.

## 3. Resultados

### 3.1 La heurística se queda lejos del óptimo

| Red (300 m, 84 %) | Candidatos | Heurística | MILP | Cota inferior |
|---|---:|---:|---:|---:|
| T24, S = 0 | 600 | 179 | 174 | 174 (óptimo) |
| H3 10, S = 0 | 2 684 | 151 | 132 | 129 |
| H3 10, S = 375 m | 2 684 | 156 | 132 | 129 |
| H3 11, S = 375 m | 7 264 | 145 (tras ubicación exacta y alternancia) | **126** | **123** |

Con los candidatos finos, la cadena heurística se queda 19 estaciones por encima de la
mejor red del MILP (145 frente a 126). El MILP no cierra del todo, pero su cota inferior
dice que **ninguna red sobre esos candidatos baja de 123 estaciones**: la recomendada está
como mucho a 3 del óptimo.

La heurística no es inútil: sirvió para barrer radios y separaciones en minutos (apartado
3.2), y sus redes se conservan como comparación. Pero dos rutas heurísticas distintas
llegaron a 145 y 146, y eso se interpretó primero como señal de que se estaba cerca del
óptimo. El MILP demuestra que no. **Que dos heurísticas coincidan no prueba nada: hace
falta la cota.**

### 3.2 Barrido de radio y separación

Resolución 10, objetivo del 84 % en el ajuste. Cada fila es una separación mínima.

| Radio | S | Heurística | Área solapada (heurística) | MILP | Área solapada (MILP) |
|---:|---:|---:|---:|---:|---:|
| 300 m | 0 | 151 | 14,6 % | 132 | 7,3 % |
| | 375 m (1,25 R) | 156 | 12,0 % | 132 | 8,2 % |
| | 425 m | 179 | 9,3 % | 132 | 6,8 % |
| | 450 m (1,5 R) | no llega (81,7 % con 200) | | 133 | 6,2 % |
| | 475 m | no llega (75,0 %) | | sin red en 40 min | |
| 350 m | 0 | 111 | 13,3 % | | |
| | 475 m | 117 | 9,4 % | 96 (H3 11, antes del afinado) | 6,3 % |
| 400 m | 0 | 86 | 12,0 % | | |
| | 550 m | 94 | 8,2 % | | |

![Estaciones frente a solape: heurística por separación y MILP](../resultados/figuras/movilidad/T28_ubicacion_barrido.png)

- **Con el MILP, la separación sale prácticamente gratis hasta 450 m:** 132 estaciones con
  0, 375 y 425 m y 133 con 450 m. La heurística, en cambio, se disparaba a partir de 375 m
  y no llegaba al 84 % con 450 m.
- **La red óptima apenas se solapa por sí sola.** Sin ninguna separación, el MILP en H3 11
  da 126 estaciones con el 7,4 % del área solapada. Lo que quita el solape es optimizar
  bien con candidatos finos.
- **La separación mínima es una garantía.** Asegura que ninguna pareja de estaciones queda
  a menos de 375 m. En H3 11 baja el solape del 7,4 al 6,3 % con las mismas 126
  estaciones. El área solapada no baja siempre con S, porque con el mismo número de
  estaciones hay muchas redes posibles y el MILP devuelve una cualquiera de ellas.
- Se mantiene **S = 375 m**. Con 450 m el solape bajaría unas décimas más (6,2 % en H3 10),
  pero en H3 11 todavía no está calculado. Queda como comprobación pendiente (sección 7).

### 3.3 ¿Sirve un radio mayor? (opción A)

Con un radio mayor hacen falta menos estaciones: 96 a 350 m (MILP, cota 93), frente a 126.
El tiempo orientativo se calcula con el factor de rodeo 1,329 de T15, obtenido de
los viajes registrados, y una velocidad a pie de 1,3 m/s. La cobertura peatonal se mide
por separado en los dos sectores de T29, con la red de calles de
OpenStreetMap:

| Red | Minutos andando a R | ≤ 400 m a pie en los dos extremos, ajuste | Reserva |
|---|---:|---:|---:|
| Red actual (300 m) | 5,1 | 78,2 % | 78,2 % |
| **Recomendada (300 m, S = 375 m, MILP)** | 5,1 | **82,8 %** | **81,7 %** |
| Heurística ajustada (300 m, 145 estaciones) | 5,1 | 81,9 % | 79,6 % |
| 350 m, S = 475 m (MILP, 96 estaciones) | 6,0 | 58,9 % | 50,8 % |
| 400 m, S = 550 m (heurística, 94 estaciones) | 6,8 | 38,6 % | 36,4 % |

![Viajes con estación a pie en los dos extremos](../resultados/figuras/movilidad/T28_ubicacion_a_pie.png)

A 350 m, con un umbral peatonal común de 400 m, el 41,1 % de los viajes comparables de
ajuste y el 49,2 % de los de reserva carecen de estación a pie en algún extremo.
**El radio se queda en 300 m.** Ahorrar 30 estaciones a costa de que el usuario ande seis
o siete minutos contradice el criterio de acceso con el que se eligió el radio en T28.

### 3.4 ¿Fusionar las estaciones que más se solapan? (opción B)

Se probó la propuesta tal cual. Se toma la red actual y se une, una y otra vez, el par de
estaciones más cercano por debajo de un umbral. La nueva estación va al candidato fino
más próximo al centroide de la demanda de las dos y recibe la suma de sus patinetes y
anclajes.

| Umbral | Estaciones fusionadas | Estaciones | Cobertura | Área solapada | Tras rellenar hasta el 84 % |
|---:|---:|---:|---:|---:|---|
| 350 m | 2 | 157 | 79,6 % | 20,0 % | 159 estaciones, 14,3 % de solape |
| 375 m | 47 | 103 | **52,7 %** | 3,2 % | 169 estaciones, 13,7 % |
| 400 m | 48 | 101 | 50,6 % | 2,7 % | 177 estaciones, 11,0 % |
| 450 m | 48 | 94 | 45,8 % | 1,2 % | 211 estaciones, no llega (80,4 %) |

- **Fusionar sin más hunde la cobertura.** Como los candidatos de T24 forman una malla
  regular a 353 m, por encima de ese umbral las fusiones se encadenan: la estación nueva
  queda cerca de otra, se vuelve a fusionar, y así sucesivamente. A 375 m se pierde un
  tercio de los viajes cubiertos.
- **Sumar los patinetes sobredimensiona.** La red fusionada a 375 m conserva 400 patinetes
  y 966 anclajes. Al repetir el dimensionado y los traslados marginales, el caso llega al
  umbral de servicio con **278 patinetes y 610 anclajes**. La nueva ubicación cambia la cobertura
  y la asignación. Una recogida y una devolución pueden acabar en la misma estación
  y los picos pueden caer en horas distintas.
- **Fusionar y luego rellenar funciona, pero no basta.** Si después de fusionar se añaden
  estaciones hasta volver al 84 %, sale una red de 169 estaciones con el 13,7 % de solape.
  Con la ubicación exacta y la alternancia baja a 146. El MILP llega a 126.

La idea de fondo era buena, porque juntar estaciones que se pisan es lo que hace el
óptimo. Pero hacerlo a mano sobre la malla de T24 no llega tan lejos como reoptimizar
sobre candidatos finos. **La fusión no se usa para la red final.** Sus redes se conservan
como comparación.

### 3.5 Red recomendada

![Red actual y red recomendada en el centro](../resultados/figuras/movilidad/T28_ubicacion_mapa.png)

| Indicador | Ajuste | Reserva |
|---|---:|---:|
| Estaciones | 126 | |
| Viajes con los dos extremos cubiertos | 84,1 % | 78,7 % |
| P90 de distancia extremo → estación | 296,8 m | 334,7 m |
| Distancia mediana extremo → estación | 204,5 m | |
| Extremos redundantes | 10,0 % | 9,8 % |
| Área solapada | 6,4 % | |
| Vecino más próximo: mínimo / mediana | 382 m / 513 m | |
| Estaciones movidas por la ubicación exacta | 14 de 126 | |
| Estaciones quitadas por la alternancia | 0 | |

- **El afinado archivado** mueve 14 estaciones y la cobertura pasa del 84,0 al 84,1 %.
  El saldo es de 15 viajes a favor, con 49 pérdidas y 64 incorporaciones. La alternancia
  no quita ninguna estación. El ajuste reproducido con la regla corregida está al inicio
  del estudio.
- **En la reserva cubre el 78,7 %:** 3,1 puntos más que la red actual y 1,4 menos que la
  heurística de 145. Su caída entre ajuste y reserva (5,4 puntos) es algo mayor que la de
  la red actual (4,4). Es lo esperable cuando se busca el mínimo de estaciones para el
  ajuste: no sobra ninguna. La sección 6 lo discute.

### 3.6 Patinetes y anclajes por estación

| Etapa (red recomendada) | Patinetes | Anclajes | Atendidos de los cubiertos, ajuste | Reserva |
|---|---:|---:|---:|---:|
| Regla de T32 (cuantil 0,9) | 445 | 892 | 96,1 % | 95,1 % |
| Flota mínima (T34) | 375 | 892 | 95,1 % | 94,4 % |
| 22 traslados marginales (7 de patinete, 15 de anclaje) | 375 | 892 | 95,5 % | 94,5 % |
| **Flota mínima tras los traslados** | **363** | **892** | **95,0 %** | **94,3 %** |

![Anclajes por estación](../resultados/figuras/movilidad/T28_ubicacion_anclajes.png)

- **Patinetes por estación** (stock al empezar el día): de 1 a 7, con mediana de 3. Hay 15
  estaciones con 1, 44 con 2, 25 con 3, 31 con 4 y 11 con entre 5 y 7.
- **Anclajes por estación:** de 3 a 14, con mediana de 7.
- **Uso:** mediana de 93 salidas por estación en tres semanas. Una estación pasa vacía el
  5,7 % del tiempo y llena el 1,5 % (medianas).
- La tabla completa, estación por estación, está en
  [`T28_ubicacion_patinetes.csv`](../resultados/tablas/movilidad/T28_ubicacion_patinetes.csv)
  (`network_id = milp_r300_s375_h11_final`).

Cada patinete hace 1,76 viajes al día en el ajuste, frente a 1,52 en la red actual con 400
patinetes. Con menos estaciones, cada una concentra más demanda y los patinetes se usan
más.

La búsqueda descendente se detiene al primer incumplimiento. La revisión comprobó
por separado todas las flotas de 1 a 363 y de 1 a 298 con el reparto y los anclajes
archivados. En las redes de 300 y 350 m, respectivamente, 363 y 298 son las primeras
flotas que alcanzan el 95 % de servicio sobre los cubiertos con ese reparto.

Este dimensionado es un único stock por estación para todos los días. Separar laborables
y fines de semana queda para la migración (sección 7, paso 7).

### 3.7 ¿Sigue sirviendo T24?

Para ubicar, no. El mismo modelo con catálogos cada vez más finos:

| Catálogo | Candidatos | S | Estaciones | Método | Área solapada |
|---|---:|---:|---:|---|---:|
| T24 (H3 9, centros revisados) | 600 | 0 | **174** | MILP, óptimo demostrado | 20,7 % |
| T24 | 600 | 375 m | — | no llega: cota superior del 75,2 % en la revisión | — |
| H3 10 | 2 684 | 375 m | 132 | MILP (cota 129) | 8,2 % |
| **H3 11 (recomendada)** | 7 264 | 375 m | **126** | MILP (cota 123) | 6,4 % |
| H3 12 | 14 407 | 375 m | 126 | heurística sembrada con la recomendada | 6,6 % |

- **El catálogo de T24 cuesta al menos 48 estaciones**: 174 con el óptimo demostrado,
  frente a 126 con H3 11 (+38 %).
- Las estaciones recomendadas están a una **mediana de 139 m** del centro de T24 más
  próximo (P90: 183 m). Solo 12 de las 126 caen a menos de 50 m de uno.
- Pasar de H3 11 a H3 12 duplica los candidatos y no ahorra ninguna estación (con la
  heurística sembrada; el MILP en H3 12 no se ha lanzado por tamaño). Con celdas de unos
  29 m la posición ya se fija al nivel de una plaza de aparcamiento.

**Una estación casi nunca está mejor en el centro de una celda de T24.** T24 se mantiene
para dos usos:

- La **revisión urbana**: excluir el río, las zonas de acceso restringido y los puntos sin
  calle con nombre. Ahora se aplica a las 126 posiciones finales en lugar de a los 600
  centros.
- La **línea base de T25–T27**, que muestra cuánto mejora la red al refinar el catálogo.

### 3.8 Viajes que no se cubren y por qué

Con la red recomendada quedan sin cubrir 2 663 viajes del ajuste (15,9 %). Para cada uno
se busca la mejor estación nueva que lo cubriría y se compara con la estación menos
productiva de la red, que recoge **55 viajes** en tres semanas (los que se perderían si se
quitara):

| Motivo | Viajes | % del total | Por qué no se cubre |
|---|---:|---:|---|
| La estación que los cubriría rinde menos que la menos productiva | 2 373 | 14,2 % | La mejor estación nueva recogería una mediana de 25 viajes en tres semanas (como mucho 53), poco más de uno al día. Todas las de la red recogen 55 o más. Les falta el destino a 1 321, el origen a 829 y los dos a 223 |
| Necesitan dos estaciones nuevas | 290 | 1,7 % | Los dos extremos están lejos de cualquier estación (mediana de 844 m). Cubrir un solo viaje exige dos estaciones |

No queda **ningún** viaje que una estación nueva pudiera cubrir rindiendo tanto como las
que ya hay, ni ninguno que solo se cubra saltándose la separación mínima. Con la red
heurística de 145 sí quedaban 664 viajes que cubriría una estación tan productiva como las
de la red y 79 que solo se cubrían volviendo a solapar. Es otra forma de ver que la red del
MILP aprovecha mejor cada estación.

Distancia del extremo sin cubrir a la estación más cercana:

| Distancia | Viajes |
|---|---:|
| 300–400 m (justo fuera del radio) | 1 125 |
| 400–600 m | 767 |
| 600 m – 1 km | 406 |
| Más de 1 km | 365 |

El extremo sin cubrir de 1 125 de los 2 663 viajes queda a 300–400 m en recta.
Medir el camino real o cambiar el radio permitiría comprobar cuánto acceso se recupera.

**Cubiertos pero no atendidos.** De los 14 093 viajes cubiertos, 704 (5,0 %) no se atienden:
565 porque no hay patinete en la estación de origen y 139 porque no queda anclaje libre en
la de destino. Para ver si compensa recuperarlos se añadieron patinetes con los anclajes
fijos:

| Patinetes añadidos | Viajes atendidos de más (3 semanas) | Viajes por patinete añadido y día |
|---:|---:|---:|
| +10 | +45 | 0,21 |
| +25 | +65 | 0,12 |
| +50 | +106 | 0,10 |
| +100 | +57 | 0,03 (los anclajes se llenan) |

La flota media hace 1,76 viajes por patinete y día. Un patinete añadido rinde entre el 2 y
el 12 % de eso, así que se mantiene el criterio de T32 y T34: el 95 % de servicio sobre
los viajes cubiertos.

### 3.9 Decisión multicriterio

Para comprobar que la elección no depende de cómo se pesan los criterios, se compararon
las seis redes candidatas con **TOPSIS**. Hay un criterio por dimensión:

- infraestructura: estaciones;
- solape: área solapada;
- servicio: viajes atendidos sobre el total en el ajuste;
- acceso a pie: ≤ 400 m por la calle en el ajuste.

Patinetes y anclajes no entran como criterios aparte. Salen del dimensionado y van casi a
la par que las estaciones y el servicio, así que incluirlos haría que el coste pesara tres
veces.

| Red archivada | Estaciones | Patinetes / anclajes | Área solapada | Atendidos (ajuste) | A pie (ajuste) | TOPSIS, pesos iguales | Primera con pesos al azar | Primera, solo 300 m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Red actual (80 %) | 159 | 400 / 966 | 20,7 % | 76,09 % | 78,22 % | 0,18 | 0 % | 0 % |
| Fusión y relleno | 169 | 479 / 989 | 13,7 % | 79,97 % | 82,97 % | 0,45 | 0,01 % | 0,01 % |
| Fusión y relleno, ajustada | 146 | 410 / 956 | 11,6 % | 80,01 % | 79,98 % | 0,59 | 0 % | 0 % |
| Heurística, ajustada | 145 | 387 / 934 | 11,5 % | 79,96 % | 81,94 % | 0,61 | 0 % | 0 % |
| **MILP, ajustada** | **126** | **363 / 892** | **6,4 %** | **79,91 %** | **82,77 %** | **0,85** | **57,57 %** | **99,99 %** |
| 350 m, S = 475 m (MILP) | 96 | 298 / 761 | 6,7 % | 79,93 % | 58,93 % | 0,80 | 42,42 % | — |

La sensibilidad se hizo con 10 000 juegos de pesos al azar (Dirichlet uniforme).

- La red de 126 es la mejor con pesos iguales y gana el 57,57 % de las simulaciones.
  La de 350 m gana el 42,42 % y la fusión con relleno el 0,01 %.
- Entre las redes que respetan el radio de 300 m elegido en T28, la recomendada gana en el
  **99,99 %** de los juegos.
- La red del 80 % queda dominada. Hay otras redes con menos estaciones, menos solape,
  más servicio y más cobertura a pie en el ajuste.
- La [tabla de decisión](../resultados/tablas/movilidad/T28_ubicacion_decision.csv)
  conserva las columnas de reserva para verificar la transferencia.

## 4. Decisión

**Red de 126 estaciones a 300 m, con separación mínima de 375 m, candidatos H3 11 en
puntos reales de aparcamiento, ubicación por MILP con ajuste exacto, y 363 patinetes y 892
anclajes.**

1. **Resuelve el solape** que señalaron los tutores: el área solapada baja del 20,7 al
   6,4 % y los extremos redundantes del 35,5 al 10,0 %. Ninguna pareja de estaciones queda
   a menos de 375 m.
2. **Cumple el 84 %** (84,1 % en el ajuste), y en la reserva cubre el 78,7 %, 3,1 puntos
   más que la red actual.
3. **Está demostrado que está cerca del óptimo:** ninguna red sobre los mismos candidatos
   baja de 123 estaciones.
4. **Cuesta menos**: 33 estaciones, 37 patinetes y 74 anclajes menos que la red actual.
5. **Mejora el acceso a pie**: 82,8 % frente a 78,2 % en el ajuste y 81,7 % frente a 78,2 %
   en la reserva.
6. **Cada viaje que se deja fuera tiene un motivo**: la estación que lo cubriría rendiría
   menos que la menos productiva de la red (una mediana de 25 viajes frente a 55), o haría
   falta poner dos estaciones para un solo viaje.

## 5. Limitaciones

- **El MILP no cierra del todo.** Con 40 minutos queda un hueco de 3 estaciones (126 frente
  a la cota de 123). Con más tiempo podría bajar alguna estación. Además, al cortar por
  tiempo, la red concreta puede variar entre ordenadores; por eso la solución se guarda en
  `T28_ubicacion_exacto_estaciones.csv` y la cadena la lee de ahí.
- **La reserva cae algo más que con la red actual** (5,4 puntos frente a 4,4), como se
  explica en la sección 6.
- **S = 450 m en H3 11 no está calculado.** En H3 10 costaba una estación.
- **El acceso a pie solo se mide en dos sectores** (Trastevere–Tíber y Termini; 969 viajes
  del ajuste y 431 de la reserva), los mismos de T29. Extenderlo a toda la ciudad exige
  descargar la red peatonal completa de OpenStreetMap.
- **La proyección es local** (equirectangular a 41,9° N) para los índices espaciales. Las
  distancias que deciden la cobertura y la separación se calculan con haversine, así que
  el error no afecta a ninguna decisión.
- **Los traslados marginales mejoran el reparto paso a paso** y pueden no llegar al óptimo
  global del reparto de patinetes.
- **El dimensionado es único para todos los días.** No distingue laborables de fines de
  semana.

## 6. Preguntas previsibles

- **¿Por qué la heurística dio 145 y el MILP 126?** La heurística añade y quita estaciones
  de una en una, y con 7 264 candidatos se queda atascada en soluciones locales. El MILP
  considera todas las combinaciones a la vez y además da una cota que dice cuánto se puede
  mejorar. Por eso se usa el MILP para la red final y la heurística solo para barrer
  muchos casos deprisa.
- **¿Por qué la red del MILP cubre menos en la reserva que la de 145?** Porque tiene 19
  estaciones menos y ninguna de sobra: está ajustada al 84 % del ajuste. Aun así cubre el
  78,7 %, más que la red actual (75,6 %), y atiende 3,54 puntos más de viajes que ella. Si
  se quisiera asegurar más cobertura en semanas como la de la reserva, la vía coherente
  sería fijar el objetivo del ajuste con un margen y repetir el MILP, no añadir estaciones
  a mano. No está calculado.
- **¿Por qué no S = 0?** Con el MILP la separación no cuesta estaciones (126 con y sin
  ella) y garantiza que no queden dos estaciones a menos de 375 m.
- **¿Por qué 375 m y no 450?** En H3 10 con 450 m sale una estación más (133) y el solape
  baja del 8,2 al 6,2 %. En H3 11 no está calculado; es la primera comprobación de la
  sección 7.
- **¿Sigue habiendo solape?** Un 6,4 % del área. Con R = 300 m solo desaparecería del todo
  con estaciones a 600 m o más, y con 475 m el MILP no encontró en 40 minutos ninguna red
  que llegue al 84 %.
- **¿Por qué no fusionar y sumar los patinetes, como era la idea inicial?** Fusionar sin
  más cubre solo el 52,7 % de los viajes, y sumar los patinetes deja 122 de más. Fusionar
  y rellenar llega a 146 estaciones, 20 más que el MILP.
- **¿Cómo se ha usado la semana reservada?** La construcción de las redes, el
  dimensionado y la puntuación multicriterio se calculan con ajuste. La reserva
  mide la transferencia de las redes archivadas.
- **¿Por qué SciPy y no PuLP, Pyomo o CVXPY?** El modelo es lineal entero con variables
  0/1. `scipy.optimize.milp` llama a HiGHS, uno de los mejores solvers libres para MILP, y
  ya está instalado. PuLP y Pyomo son capas para escribir el modelo y usarían por debajo
  CBC o GLPK, que en problemas de cobertura de este tamaño no son más rápidos que HiGHS.
  CVXPY está pensado para optimización convexa y no encaja con la ubicación 0/1.

## 7. Plan de migración

El paso a la nueva red sigue el orden de `ejecutar_todo.py`, porque cada notebook lee lo
que escribe el anterior. La interfaz entre etapas no cambia: T28 escribe
`T28_finalistas` (la red con `rol = "recomendada"`) y `T28_estaciones`, y todo lo que viene
después lee de ahí o de `T32_estaciones`.

| Paso | Qué | Ficheros | Responsable | Justificación | Comprobación |
|---:|---|---|---|---|---|
| 0 | Revisar este estudio: comprobar con haversine que la red recomendada cumple la cobertura y la separación, y lanzar el MILP con S = 450 m en H3 11 | `ubicacion.py` | Javier | La red tiene que estar fijada antes de propagarla | Si S = 450 m da 126 estaciones o menos, se valora adoptarla y se actualiza este estudio |
| 1 | Acordar con Alejandro el objetivo (84 %), la separación, el catálogo fino y la red recomendada. Avisarle de que T31, T34 y T50 se rehacen | — | Javier y Alejandro | `comun/` y `config.yaml` son compartidos; T31, T34 y T50 son suyos | Acuerdo por escrito en el grupo |
| 2 | Llevar a `config.yaml` el objetivo (`objetivo_cobertura_pct: 84`), la separación (`separacion_min_m: 375`) y la resolución de candidatos (`resolucion_candidatos: 11`). `redes.py` y `ubicacion.py` los leen de ahí y desaparece el 80 fijo de `redes.py` y T25 | `config.yaml`, `movilidad/redes.py`, `movilidad/ubicacion.py`, T25 | Javier (tras el paso 1) | Un solo sitio para el parámetro | Ningún script ni notebook fija el objetivo a mano |
| 3 | T24: añadir el catálogo fino (H3 10, 11 y 12 en puntos de aparcamiento) y aplicar la revisión urbana (río, zonas restringidas, calle con nombre) a las 126 posiciones finales | `T24_candidatos_estacion.ipynb` | Javier | Apartado 3.7 | Ninguna estación final en el río ni en zona restringida |
| 4 | T25–T27 con el 84 %. Quedan como líneas base sobre el catálogo de T24 (K-medoids, LSCP, p-mediana y MCLP) | T25, T26, T27, `certificados.py` | Javier | Muestran de dónde se parte | T26 al 84 % y 300 m da 174 estaciones (óptimo demostrado). Si da 179, como en el estudio del objetivo, revisar su límite de tiempo |
| 5 | Añadir `movilidad/ubicacion.py` a `ejecutar_todo.py` después de `certificados.py`. El MILP tarda 40 minutos por caso, así que la cadena lee la solución guardada y solo vuelve a resolver con una opción explícita. T28 incorpora las redes nuevas al frente de Pareto, añade los indicadores de solape y elige `milp_r300_s375_h11_final` como recomendada. Los roles alternativos que usan T30, T33–T39 y la memoria se rehacen: `menos_estaciones`, la de 350 m con S = 475 m (96), y `radio_menor`, una de 250 m con S = 1,25 R (por calcular con la misma cadena) | `ejecutar_todo.py`, `ubicacion.py`, `T28_pareto_eleccion.ipynb` | Javier | Sección 4 y apartado 3.9 | `T28_finalistas` tiene la red de 126 con `rol = "recomendada"` |
| 6 | T29 (rutas a pie) y T30 (validación temporal y robustez) sobre la red nueva. `peatones.py` ya tiene la proyección de reserva por si pyproj no carga | T29, T30, `peatones.py` | Javier | Hay que volver a medir acceso y transferencia | T29 reproduce el 82,8 % a 400 m; T30 da el 78,7 % en la reserva |
| 7 | T32: añadir los traslados marginales y la flota mínima posterior. Añadir el **stock por estación según el tipo de día** (laborable y fin de semana, T85). T34: rehacer la curva de flota (la adoptada pasa de 400 a 363) | T32, `inventario.py`, T34 | Javier (T32 y T85) y Alejandro (T34) | Apartado 3.6; T12 mostró perfiles horarios distintos por tipo de día | T32 da 363 patinetes y 892 anclajes con un 95 % de servicio |
| 8 | T31: asignación y matriz estación → estación con la red nueva | T31 | Alejandro | Lee `T32_estaciones` | La conciliación cuadra con los viajes cubiertos |
| 9 | T36 (capas del mapa), `consumo/modelo_a.py`, `cierre.py` (T33, T35–T39) y T80–T81 (capacidad) | T36, `cierre.py`, T33_T39, T80_T81 | Javier (T36 con Alejandro) | Dependen de la red | T39 compara las finalistas nuevas |
| 10 | Fase 2: T41–T46 | `consumo/` | Javier | El consumo por estación cambia con la red | `test_consumo.py` pasa |
| 11 | Fase 3: T50 | `estacion_recarga/` | Alejandro | Cambian las estaciones y su demanda | `test_demanda.py` pasa |
| 12 | Documentación: reescribir `objetivo_cobertura.md` (la decisión pasa a ser el 84 %), enlazar este estudio y actualizar `TAREAS.md` | `docs/` | Javier | La documentación tiene que contar la decisión vigente | Ningún documento dice que se mantiene el 80 % |
| 13 | Web, memoria, presentación y fichas PDF: regenerar los datos de la web desde los notebooks, las cifras de la memoria con `generar_cifras.py` y los textos que citan 159 estaciones, 80 %, 400 patinetes o 966 anclajes | `frontend/`, `memoria/`, `presentacion/` | Javier y Alejandro (mapa, T71) | Mismas cifras en todos los entregables | No quedan cifras antiguas |
| 14 | Regenerar todo con `python ejecutar_todo.py --desde movilidad/T24_candidatos_estacion.ipynb` y pasar las pruebas | — | Javier | Coherencia de la cadena | Termina sin errores y las tablas coinciden con este estudio |
| 15 | Opcional: red peatonal de toda Roma | `peatones.py` | Javier | Limitación de la sección 5 | Hay que descargarla de OpenStreetMap |
| 16 | Correcciones menores pendientes: leyenda de T41, escala de T21, aviso de T22 y numeración de T20 | — | Javier | Detectadas en la revisión anterior | — |

Cada paso va en un commit propio en `javier-saguar`. A `main` solo pasa la cadena
completa, cuando el paso 14 termina sin errores y Alejandro ha rehecho T31, T34 y T50.
