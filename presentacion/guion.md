# Guion de la presentación

Para [presentacion.html](presentacion.html) (14 láminas). Flechas o espacio para avanzar,
«f» para pantalla completa. Unos 7 minutos de láminas más 3 de demo. El reparto y los tiempos
son una propuesta.

Más preguntas en [preguntas_defensa.md](preguntas_defensa.md). La demo tiene su
[propio guion](guion_demo.md).

## Lo que nos diferencia (decirlo aunque no pregunten)

1. **La distancia no es a ojo.** 300 m salen de tres apoyos: la norma de la TTC (400 m a pie
   para el 90 %), NACTO (unos 300 m, cinco minutos, hasta una bici compartida) y nuestros
   datos (a 400 m, el 55 % de los viajes tardaría más andando a las estaciones que en el viaje).
2. **Las estaciones no se pisan.** Regla de separación de 375 m (1,25 × radio): de 159
   estaciones con el 20,7 % de área solapada a 128 con el 6,2 %.
3. **Junto al transporte público.** Cada estación se movió hacia la parada de metro, tranvía o
   bus más cercana sin perder viajes: 95 junto a una parada, a 61 m de mediana.
4. **La estación solar, donde no hay sombra.** No en la de más energía, que pierde el 99 % del
   sol de invierno.
5. **Comprobación de las ubicaciones con el mapa 3D.** Tras el ajuste quedan tres cruces con
   edificios de OpenStreetMap. Uno corresponde a la cubierta de Termini y dos requieren reubicación.
6. **Un cargador por estación en el escenario central.** De 978 a 128 cargadores, con el 95,61 % de los viajes cubiertos atendidos en el año de demanda plana.

## Cifras que no hay que confundir

| Cifra | Es | No es |
|---|---|---|
| 95,6 % | Viajes atendidos **de los cubiertos** | Del total, que es el 80,7 % |
| 84,4 % | Viajes **cubiertos** (estación a 300 m en origen y destino) | Viajes atendidos |
| 90,7 % | **Extremos** (orígenes y destinos) a 300 m | Viajes cubiertos |
| 18,6 kWh/día | Energía que reciben las **baterías** de toda la red | La tomada de la red eléctrica (578 kWh en febrero) |
| 128 | Red adoptada (en el entorno de sus sitios no hay ninguna menor; el mínimo está entre 124 y 128) | El óptimo demostrado |
| 400 / 484 / 978 | Patinetes adoptados / de diseño / anclajes | |

## Láminas

Cada lámina se cuenta con las palabras que tiene en pantalla: sin siglas (la TTC es «el
transporte público de Toronto»), sin «módulo» (es un panel), sin «acometida» (es llevar la
red eléctrica) y sin «mediana» (es «la estación típica»). Los detalles técnicos se guardan
para las preguntas.

### I. Portada (Javier, 20 s)

**Decir:** Un sistema de patinetes con estaciones: que encuentres uno cerca, que puedas dejarlo
al llegar y que se cargue, en parte, con el sol. Tres preguntas: dónde van las estaciones y
cuántos patinetes hacen falta, cuánta energía piden y cómo es una estación solar.

### II. Los datos (Javier, 40 s)

**Decir:** Los viajes de Helbiz en Roma en febrero de 2021, un mes de invierno con toque de
queda. De 25 186 registros quitamos los que no eran un viaje de verdad (más de 2 horas, menos
de un minuto, menos de 100 m…) y diseñamos con 23 370.

**Si preguntan:** no se borra ninguno, cada exclusión lleva su motivo. Hay 229 cortos
plausibles entre los excluidos; recuperarlos deja la cobertura en el 84,38 %.

### III. La distancia de acceso (Javier, 45 s)

**Decir:** Una estación sirve a quien la tiene a menos de 400 m andando, unos cinco minutos.
Es lo que exige el transporte público de Toronto y lo que se suele caminar hasta una bici
compartida. Como las calles dan rodeos, 400 m andando son unos 300 m en línea recta: esa es
la distancia que usamos en el mapa.

**Si preguntan:** el rodeo medido en Roma es ×1,331. Las fuentes son la TTC (400 m para el
90 % de la población) y NACTO. Y a 400 m en recta, el 55 % de los viajes tardaría más en
llegar andando a las estaciones que en el propio viaje.

### IV. La red (Javier, 45 s)

**Decir:** 128 estaciones: la red más pequeña que encontramos que deja una estación cerca al
salir y otra al llegar en al menos el 84 % de los viajes. Dos estaciones nunca están a menos
de 375 m; sin esa regla salían 159, unas encima de otras.

**Si preguntan:** ¿es óptima? No está demostrado: la cota inferior es 124. ¿Por qué el 84 %?
Es lo que hace falta para que el 90 % de los orígenes y destinos tenga estación a 300 m.

### V. Junto al transporte público (Alejandro, 40 s)

**Decir:** Después acercamos cada estación, como mucho 150 m, a la parada de metro, tranvía o
autobús más próxima, siempre que no perdiera viajes. 95 de las 128 quedan junto a una parada,
a unos 61 m en la estación típica.

**Si preguntan:** ¿más ingresos junto al metro? No lo hemos estimado; el criterio es de acceso.

### VI. Flota y anclajes (Alejandro, 50 s)

**Decir:** 400 patinetes y 978 anclajes. Simulamos el mes viaje a viaje: si cada noche se
llevan hasta 100 patinetes de las estaciones llenas a las vacías, el 95,6 % de los viajes con
estación cerca encuentra patinete y hueco. Sin moverlos, el 83,2 %. Ningún viaje se pierde por
batería.

**Si preguntan:** del total de viajes, contando los que no tienen estación cerca, se sirve el
80,7 %.

### VII. La energía (Alejandro, 35 s)

**Decir:** Un patinete gasta unos 13,5 Wh por kilómetro; toda la flota, unos 18,6 kWh al día.
Con la carga compartida, el 54,6 % de la electricidad se consume con el sol por debajo de diez grados.

### VIII. El emplazamiento (Alejandro, 35 s)

**Decir:** La estación solar no va donde más energía se pide: allí los edificios tapan el 99 %
del sol de invierno. La ponemos en Via del Colosseo, 10, junto al metro, con 13 anclajes, y
solo pierde el 1,5 %.

### IX. El diseño de la estación (Alejandro, 50 s)

**Decir:** Un panel de 445 W y una batería de 4 kWh. El panel produce a mediodía y los
patinetes se cargan por la tarde; la batería guarda la energía entre medias. En febrero no
necesita la red, ni con un 40 % menos de sol. Cuesta 5 649 €, y la luz que ahorra vale 39 € al
año: compensa cuando evita llevar un cable de la red eléctrica hasta la estación.

**Si preguntan:** de los 4 kWh se usan 3,6; el coste anual es de 466 €.

### X. A pie de calle (Alejandro, 40 s)

**Decir:** Dibujamos cada estación a escala para comprobar el espacio alrededor. Los cruces
con edificios del mapa bajan de 20 a 3. Uno es la cubierta de Termini. E031 y E102 siguen dentro
de bloques de viviendas y requieren reubicación. En la estación típica, el 79 % del suelo de
alrededor está libre según el mapa.

**Si preguntan:** los edificios son de OpenStreetMap; unos tres de cada cuatro no tienen
altura y llevan la del barrio. E031 está en Corso del Rinascimento, 40. Para E102, en Via del
Corso, 232, la búsqueda no encontró un punto público que respetara los criterios de cobertura
y separación. La maqueta es ilustrativa y el estudio de sombras se hizo por separado.

### XI. Andando (Javier, 45 s)

**Decir:** Si medimos la distancia por las calles y no en línea recta, cada estación alcanza
menos. Para el 84 % de los viajes harían falta 155 estaciones a 400 m andando, o 102 a 500 m;
a 300 m andando no encontramos ninguna red que llegue.

**Si preguntan:** con otros sitios candidatos salió una red de 127 que cumple por muy poco (84,07 %
de viajes y 90,25 % de extremos) y, con nuestros sitios, no llega. Nos quedamos con la de 128 por
margen frente a otros meses; validar la de 127 es trabajo futuro (anexo E).

### XII. Los cargadores (Javier, 30 s)

**Decir:** Con demanda estable, un cargador compartido por estación mantiene el 95,61 % de
servicio sobre los viajes cubiertos. Pasamos de 978 a 128 cargadores y de 89,4 a 11,7 kW instalados.
Si la demanda sube un 25 %, el servicio cae al 88,58 % incluso con un cargador por anclaje.

**Si preguntan:** la demanda central suma 7 538 kWh al año antes de incorporar solar. Son unos
2 930 € de energía a la tarifa italiana de referencia. El reparto entre anclajes requiere validación física.

### XIII. Demo (los dos, 3 min)

Seguir [guion_demo.md](guion_demo.md). A la izquierda del mapa están las seis vistas con
la pregunta que responde cada una; al pasar de capítulo, decir esa pregunta antes de
explicar lo que se ve:

1. **Demanda:** dónde empiezan y acaban los viajes.
2. **Red:** qué zona cubre cada estación y cuántos anclajes tiene.
3. **Jornada:** un día real, qué viajes se pierden y por qué.
4. **Energía:** cuánta energía pide cada estación.
5. **Cierre:** a quién deja sin servicio cerrar una estación.
6. **Calle:** cómo queda una estación entre los edificios.

Si preguntan por la vista de comparación de redes que había antes: se quitó del mapa
porque repetía el mapa de la red con tablas; está en `#/comparacion` de la web.

### XIV. Conclusiones (los dos, 30 s)

**Decir:** 128 estaciones, 400 patinetes y 978 anclajes sirven el 95,6 % de los viajes con
estación cerca. La estrategia central comparte un cargador por estación. Y en Via del Colosseo, un
panel de 445 W y una batería de 4 kWh bastan en febrero. Grazie.

## Antes de la defensa

- [ ] Abrir `presentacion.html` en el portátil que se va a usar y pasar las 14 láminas.
- [ ] Acordar el reparto y ensayar con tiempo (T66, 14–16/12).
- [ ] Ensayar la demo y grabar el vídeo de respaldo (T75).
- [ ] Confirmar con los profesores si la presentación vale en HTML o la quieren en PDF.
