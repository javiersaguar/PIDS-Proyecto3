# Estudio de ubicación: solape, objetivo del 84 % y patinetes por estación

En la revisión con los tutores salieron tres cambios para la red de T26–T28:

1. **Las estaciones se solapan demasiado.** Hay que corregirlo.
2. **El objetivo de cobertura pasa del 80 al 84 %** de los viajes con los dos extremos
   cubiertos. Sale de la norma de acceso de la TTC: el 84 % es el primer objetivo cuya red
   deja el 90 % de los orígenes y destinos a menos de 300 m en línea recta, unos 400 m
   andando ([estudio del objetivo](objetivo_cobertura.md)).
3. **No se aparta una semana de reserva.** Todo se calcula con los 23 370 viajes de febrero
   completo, y la estabilidad se mide por días, semanas y franjas (T30, T32 y T34).

Este estudio rehace la ubicación con esas condiciones. Fija el número de estaciones, la
posición exacta de cada una y los patinetes y anclajes que lleva, y clasifica cada viaje que
queda sin cubrir.

[Script](../movilidad/ubicacion.py) · [Tablas `T28_ubicacion_*`](../resultados/tablas/movilidad/) · [Figuras `T28_ubicacion_*`](../resultados/figuras/movilidad/)

## Resumen

| | Red anterior (80 %) | **Red elegida (84 %)** |
|---|---:|---:|
| Estaciones | 159 | **128** (cota inferior 124) |
| Radio y separación mínima | 300 m, sin separación | 300 m, **375 m** |
| Viajes con los dos extremos cubiertos | 80,0 % | **84,13 %** |
| Extremos a menos de 300 m | — | **90,55 %** |
| P90 de la distancia de acceso | 309,8 m | 296,6 m |
| Área cubierta solapada | 20,7 % | **6,4 %** |
| Extremos con dos estaciones al alcance | — | 10,8 % |
| Estación vecina más cercana (mínimo / mediana) | — | 390 m / 509 m |
| Acceso a pie a 400 m (sectores de T29) | 78,2 % | 76,5 % |
| Patinetes y anclajes (T32 y T34) | 400 y 966 | **400 y 973** |
| Viajes cubiertos atendidos | — | 95,4 % |

## 1. De dónde viene el solape

Los candidatos de T24 son centros de celdas H3 de resolución 9, a unos 350 m entre
vecinos. Con 300 m de radio, dos celdas contiguas ya se pisan. Con esos candidatos, el MILP
exacto al 84 % pide **179 estaciones** (cota 178), con el **21,3 %** del área solapada y el
34,8 % de los extremos dentro de dos o más radios. Prohibir celdas a menos de 375 m tampoco
sirve: la mejor red que lo respeta sobre ese catálogo se queda en el **57,8 %** de los
viajes. El problema es la rejilla, no el modelo.

## 2. Método

### 2.1 Candidatos finos

Cada celda H3 de resolución 10 (barrido) u 11 (red final) con demanda aporta un
candidato, situado en el extremo observado más próximo al centro de gravedad de los
extremos de su celda: un punto donde ya se dejan patinetes. En H3 11 hay **8 550**
candidatos. Un catálogo aún más fino (H3 12, 18 215 candidatos) sembrado con la red
elegida no baja de 128 estaciones.

### 2.2 Modelo

Es el LSCP parcial de T26 (mínimo de estaciones que cubren el 84 % de los viajes con los
dos extremos dentro del radio) con una restricción más: dos estaciones no pueden quedar a
menos de una separación S. La relajación lineal se refuerza con cliques (todas las
estaciones dentro de un círculo de diámetro S son incompatibles) y da la cota inferior.

### 2.3 Cómo se resuelve

- **Barrido** (H3 10): radio × separación con una cadena heurística (voraz que respeta S,
  intercambios de una estación y eliminación sucesiva) para encontrar el codo de cada
  radio: 1,25 R a 300 m (375 m), 475 m a 350 m y 312 m a 250 m.
- **MILP en la vecindad** (H3 11): el modelo completo no termina en 40 minutos (su mejor red
  tiene 239 estaciones). Se resuelve con HiGHS sobre los **3 160** candidatos a menos de
  150 m de las mejores redes conocidas y se conserva la cota del modelo completo. Sale una
  red de **128 estaciones** con cota **124**.
- **Ubicación exacta**: cada estación se mueve dentro de su vecindad. La regla elegida
  (`recuento`) no pierde ningún viaje cubierto y acerca la estación a sus extremos: mueve
  16 estaciones y la distancia mediana de acceso pasa de 209,1 a 206,0 m. La alternativa
  (`viajes`), que maximiza los viajes cubiertos, solo mueve 6 y se queda en 208,1 m con el
  84,09 %. Se elige `recuento` porque conserva todos los viajes y acerca más las estaciones.

### 2.4 Dimensionado

Patinetes y anclajes salen de T32 (cuantil P90 del stock diario y de la subida de
inventario) y de T34 (menor flota que atiende el 95 % de los viajes cubiertos), con el
rebalanceo nocturno de 100 patinetes. Las cifras de la tabla resumen son las de esos
notebooks con la red final.

## 3. Resultados

### 3.1 Barrido de radio y separación

Separar más las estaciones reduce el solape y apenas cuesta estaciones hasta el codo; a
partir de ahí el número de estaciones sube deprisa. A 300 m: 134 estaciones con 375 m en
H3 10 y 136 con 425 m. En H3 11, 128 con 375 m y 130 con 450 m.
[Barrido](../resultados/tablas/movilidad/T28_ubicacion_barrido.csv) · [Exacto](../resultados/tablas/movilidad/T28_ubicacion_exacto.csv) · [Figura](../resultados/figuras/movilidad/T28_ubicacion_barrido.png)

### 3.2 Objetivo de cobertura

| Objetivo | Estaciones (cota) | Extremos a menos de 300 m | ¿Cumple la norma? |
|---:|---:|---:|---|
| 82 % | 122 (118) | 89,04 % | No |
| 83 % | 125 (121) | 89,86 % | No |
| **84 %** | **128 (124)** | **90,53 %** | **Sí** |
| 85 % | 131 (128) | 91,08 % | Sí |
| 86 % | 135 (131) | 91,66 % | Sí |

[Tabla](../resultados/tablas/movilidad/T28_ubicacion_objetivo.csv)

### 3.3 Finalistas

| Finalista | Estaciones | Radio y separación | Viajes cubiertos | Extremos cubiertos | P90 | Solape | A pie a 400 m |
|---|---:|---|---:|---:|---:|---:|---:|
| **Elegida** | **128** | 300 m, 375 m | 84,13 % | 90,55 % | 296,6 m | 6,4 % | 76,5 % |
| Menos estaciones | 102 | 350 m, 475 m | 84,03 % | 90,49 % | 346,9 m | 6,3 % | 60,9 % |
| Radio menor | 174 | 250 m, 312 m | 84,01 % | 90,34 % | 248,3 m | 5,6 % | 90,9 % |

La de 350 m no cumple la norma: 350 m en recta son unos 466 m andando con el rodeo de T15.
[Final](../resultados/tablas/movilidad/T28_ubicacion_final.csv) · [Mapa](../resultados/figuras/movilidad/T28_ubicacion_mapa.png)

### 3.4 Decisión multicriterio

TOPSIS con cuatro criterios (estaciones, área solapada, viajes atendidos con la flota
dimensionada y acceso a pie a 400 m), con pesos iguales y con 10 000 juegos de pesos al azar:

| Alternativa | Estaciones | Solape | A pie a 400 m | TOPSIS (pesos iguales) | Primera en los sorteos | Primera entre las de 300 m |
|---|---:|---:|---:|---:|---:|---:|
| Red anterior (80 %) | 159 | 20,7 % | 78,2 % | 0,16 | 0,0 % | 0,0 % |
| Fusión y relleno, ajustada | 147 | 12,9 % | 81,0 % | 0,52 | 0,0 % | 4,3 % |
| Heurística, ajustada | 143 | 10,5 % | 74,0 % | 0,63 | 0,0 % | 0,0 % |
| **MILP, ajustada (elegida)** | **128** | **6,4 %** | **76,5 %** | **0,83** | **24,5 %** | **95,7 %** |
| 350 m, S = 475 m | 102 | 6,3 % | 60,9 % | 0,77 | 39,6 % | — |
| 250 m, S = 312 m | 174 | 5,6 % | 90,9 % | 0,73 | 36,0 % | — |

La red anterior queda dominada por la fusión ajustada, y la heurística por el MILP. La de
350 m gana más sorteos por tener menos estaciones, pero no cumple la norma de acceso.
[Decisión](../resultados/tablas/movilidad/T28_ubicacion_decision.csv)

### 3.5 Viajes que no se cubren y por qué

| Motivo | Qué falta | Viajes | % del total |
|---|---|---:|---:|
| La estación que lo cubriría rinde menos que la menos productiva | El destino | 1 841 | 7,9 % |
| | El origen | 1 158 | 5,0 % |
| | Los dos extremos | 312 | 1,3 % |
| Necesita dos estaciones nuevas | Los dos extremos | 398 | 1,7 % |

[Resumen](../resultados/tablas/movilidad/T28_ubicacion_no_cubiertos_resumen.csv) · [Por viaje](../resultados/tablas/movilidad/T28_ubicacion_no_cubiertos.csv)

### 3.6 Patinetes por encima de la flota mínima

En el dimensionado propio del estudio (378 patinetes y 973 anclajes, que atienden el
95,0 %), cada patinete de más recupera unos dos viajes en el mes: 10 patinetes más atienden
16 viajes más y 100 más, 204. Los rendimientos caen deprisa, por
eso se adopta la flota mínima de T34.
[Coste de los rechazos](../resultados/tablas/movilidad/T28_ubicacion_coste_rechazos.csv)

## 4. Decisión

Se adopta la red de **128 estaciones a 300 m con separación mínima de 375 m**, ubicación
exacta con la regla `recuento`, **400 patinetes y 973 anclajes**. Cumple la norma de acceso
(90,55 % de los extremos a menos de 300 m), reduce el área solapada del 20,7 % al 6,4 % y
usa 31 estaciones menos que la red anterior.

## 5. Migración

La red nueva se ha llevado a T28–T50, la web, la memoria y la presentación, todo con
febrero completo:

- T28 lee las tablas `T28_ubicacion_*`; T29–T39, T80–T81 y T40–T46 se han vuelto a ejecutar.
- T30 pasa de «transferencia a la semana reservada» a variación por días, semanas y franjas.
- T32 y T34 comparan las semanas del mes en lugar de la semana reservada.
- T37 y T38 respetan la separación mínima en sus intercambios.
- T33: con el mes completo, la regla de beneficio marginal llega al 95 % con 65 km menos que
  la de déficit; se propone para la operación. El dimensionado de T31–T34 se mantiene con
  la de déficit.
- T38: con estaciones separadas, la variante redundante ya no reduce a la mitad las pérdidas
  por cierres (83 viajes netos frente a 84).

## 6. Limitaciones

- Diseño y medida usan el mismo mes; sin otro mes no hay prueba fuera de muestra.
- La cota inferior (124) es del modelo completo; la red de 128 sale de la vecindad de las
  mejores redes conocidas, así que puede haber redes de 125–127 estaciones.
- Las posiciones son extremos observados; falta comprobar sobre el terreno el espacio y los
  avisos cartográficos de cada emplazamiento.
- El acceso a pie solo se ha medido en dos sectores con barreras.

## 7. Pendiente

- **T85.** Patinetes por estación según el tipo de día (laborable y fin de semana), con
  anclajes únicos, una sola flota y rebalanceo al cambiar de tipo.
- Acordar con Alejandro el `factor_rodeo` de `config.yaml` (1,329 frente al 1,331 de T15) y
  los periodos que aún describe.
