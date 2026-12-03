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
5. **Cada estación, comprobada a pie de calle.** Con los edificios de OpenStreetMap en 3D: de
   20 estaciones que caían dentro de un edificio a 3, revisadas a mano.
6. **Un cargador por estación basta.** De 978 a 128 cargadores, con los mismos viajes.

## Cifras que no hay que confundir

| Cifra | Es | No es |
|---|---|---|
| 95,6 % | Viajes atendidos **de los cubiertos** | Del total, que es el 80,7 % |
| 84,4 % | Viajes **cubiertos** (estación a 300 m en origen y destino) | Viajes atendidos |
| 90,7 % | **Extremos** (orígenes y destinos) a 300 m | Viajes cubiertos |
| 18,6 kWh/día | Energía que reciben las **baterías** de toda la red | La tomada de la red eléctrica (578 kWh en febrero) |
| 128 / 127 | Red adoptada / mínimo de la búsqueda en recta de la matriz T101 | La misma red |
| 400 / 484 / 978 | Patinetes adoptados / de diseño / anclajes | |

## Láminas

### I. Portada (Javier, 20 s)

**Decir:** Queremos que encuentres un patinete cerca, que puedas dejarlo al llegar y que se
cargue, en parte, con el sol. Tres preguntas: dónde van las estaciones y cuántos patinetes,
cuánta energía piden y cómo es una estación solar.

### II. Los datos (Javier, 40 s)

**Decir:** Helbiz, Roma, febrero de 2021, con toque de queda. De 25 186 registros quedan 23 370
viajes para diseñar. No se borra ninguno: cada exclusión lleva su motivo.

**Si preguntan:** hay 229 cortos plausibles entre los excluidos; recuperarlos deja la cobertura
en el 84,38 %.

### III. La distancia de acceso (Javier, 50 s)

**Decir:** 300 metros, y no más. La TTC pide 400 m a pie; NACTO, unos 300 m o cinco minutos
hasta una bici; con el rodeo de Roma, 400 m a pie son 300 m en recta. Y a 400 m, más de la
mitad de los viajes no compensaría: se tardaría más en llegar andando que en el viaje.

### IV. La red (Javier, 50 s)

**Decir:** 128 estaciones, la red más pequeña que cubre el 84 % de los viajes, lo justo para
que el 90 % de orígenes y destinos tenga estación a 300 m. Ninguna a menos de 375 m de otra:
sin esa regla salían 159 y se solapaba el 20,7 % del área; ahora el 6,2 %.

**Si preguntan:** ¿es óptima? La cota inferior es 124.

### V. Junto al transporte público (Alejandro, 45 s)

**Decir:** Cada estación se acercó, hasta 150 m, a la parada más cercana: metro o tren, luego
tranvía, luego bus, siempre que no perdiera viajes ni separación. 95 quedan junto a una parada,
a 61 m de mediana, y 76 en zona peatonal.

**Si preguntan:** ¿más ingresos junto al metro? No lo hemos estimado; el criterio es de acceso.

### VI. Flota y anclajes (Alejandro, 50 s)

**Decir:** 400 patinetes y 978 anclajes, simulados viaje a viaje. Con 100 traslados por noche
se atiende el 95,6 % de los cubiertos; sin ellos, el 83,2 %. Lo que se pierde es por cobertura
(15,6 %), no por patinetes (2,9 %), y ninguno por batería.

### VII. La energía de la red (Alejandro, 40 s)

**Decir:** Con 13,5 Wh/km, unos 18,6 kWh al día en baterías; el 53 % se pide sin sol.

### VIII. El emplazamiento (Alejandro, 40 s)

**Decir:** La candidata obvia era la de más energía, pero pierde casi todo el sol de invierno.
Elegimos Via del Colosseo, 10: 1,5 % de sombra y 13 anclajes.

### IX. El diseño de la estación (Alejandro, 60 s)

**Decir:** Un módulo de 445 W y una batería de 4 kWh. En febrero no usa la red, ni con un 40 %
menos de sol. Cuesta 5 649 € y 466 € al año, frente a 37 € de cargar de la red: compensa si
evita la acometida, no por la energía.

### X. A pie de calle (Alejandro, 45 s)

**Decir:** Para ver cómo y dónde quedaría cada estación en los puntos de interés, la pusimos a
escala entre los edificios de OpenStreetMap: marquesina, anclajes con su piloto y patinetes. Así
se comprueba con datos que no cae dentro de un edificio y que tiene sitio alrededor. Antes de
moverlas a espacio público, 20 caían dentro de un edificio; ahora 3, y las revisamos a mano: una
bajo la marquesina de autobuses de Termini y dos dentro de un bloque, en Corso del Rinascimento,
40 y Via del Corso, 232. La mediana de suelo libre en 15 m es el 79 %, y 76 están en espacio
peatonal.

**Si preguntan:** las alturas son las de OSM; unos tres de cada cuatro edificios no la tienen y
llevan la mediana de plantas del barrio. La maqueta es ilustrativa; la sombra de la fase 3 se
calculó aparte (T51). La de Via del Corso, 232 no tenía ningún punto público válido sin perder
viajes y se quedó donde estaba: habría que moverla a mano.

### XI. Andando (Javier, 50 s)

**Decir:** Medida por las calles, la misma distancia cubre menos. Para el 84 %: andando no se
llega a 300 m y hacen falta 155 y 102 estaciones a 400 y 500 m.

### XII. Los cargadores (Javier, 40 s)

**Decir:** Un cargador compartido por estación atiende los mismos viajes: de 978 a 128
cargadores y de 89 a 11,7 kW instalados.

### XIII. Demo (los dos, 3 min)

Seguir [guion_demo.md](guion_demo.md). A la izquierda del mapa están las seis vistas con
la pregunta que responde cada una; al pasar de capítulo, decir esa pregunta antes de
explicar lo que se ve:

1. **Demanda:** dónde empiezan y acaban los viajes; de ahí salen las estaciones.
2. **Red:** qué cubre cada estación y con cuántos anclajes.
3. **Jornada:** un día real, qué viajes se pierden y por qué.
4. **Energía:** los kWh de cada estación y la estación solar.
5. **Cierre:** a quién deja sin servicio cerrar una estación.
6. **Calle:** si la estación cabe de verdad, fuera de edificios y en espacio abierto.

Si preguntan por la vista de comparación de redes que había antes: se quitó del mapa
porque repetía el mapa de la red con tablas; está en `#/comparacion` de la web.

### XIV. Conclusiones (los dos, 30 s)

**Decir:** 128 estaciones, 400 patinetes y 978 anclajes atienden el 95,6 % de los viajes
cubiertos; 18,6 kWh al día; en Via del Colosseo, 445 W y 4 kWh sin red en febrero. Grazie.

## Antes de la defensa

- [ ] Abrir `presentacion.html` en el portátil que se va a usar y pasar las 14 láminas.
- [ ] Acordar el reparto y ensayar con tiempo (T66, 14–16/12).
- [ ] Ensayar la demo y grabar el vídeo de respaldo (T75).
- [ ] Confirmar con los profesores si la presentación vale en HTML o la quieren en PDF.
