# Guion de la presentación

Para [presentacion.html](presentacion.html) (21 láminas). Flechas o espacio para avanzar,
«f» para pantalla completa. Unos 12 minutos y medio de láminas más 3 de demo. El reparto y
los tiempos son una propuesta.

Las láminas siguen los criterios de evaluación: la barra inferior marca el capítulo y su peso
en la nota (Movilidad 60 %, Consumo 10 %, Estaciones 20 %, Conclusiones 10 %). En cada
capítulo va primero cómo lo hemos hecho y después las cifras, que es donde más puntos se
pueden ganar: contar el método con calma y pasar rápido por las cifras.

Más preguntas en [preguntas_defensa.md](preguntas_defensa.md). La demo tiene su
[propio guion](guion_demo.md).

## Lo que nos diferencia (decirlo aunque no pregunten)

1. **Los criterios se fijaron antes de calcular y tienen fuente.** 400 m andando (TTC y
   NACTO), 300 m en recta con el rodeo medido en Roma, y el 90 % de orígenes y destinos de la
   TTC, que da el 84 % de los viajes. Solo el 95 % de servicio y los 375 m son decisión nuestra.
2. **La red sale de una optimización exacta.** Programación lineal entera con cota inferior: ninguna
   red baja de 124 y la nuestra tiene 128. Con la regla de separación de 375 m (1,25 × radio)
   pasamos de 159 estaciones con el 20,7 % de área pisada dos veces a 128 con el 6,2 %.
3. **Junto al transporte público.** Cada estación se movió hacia la parada de metro, tranvía o
   bus más cercana sin perder viajes: 95 junto a una parada, a 61 m de mediana.
4. **Dos modelos de consumo.** El del enunciado y uno físico con el desnivel de cada viaje;
   ordenan las estaciones casi igual (Spearman 0,971) y diseñamos con el que más exige.
5. **La estación solar, donde no hay sombra.** No en la de más energía, que pierde el 99 % del
   sol de invierno. Y paneles en el resto, no: en ninguna de las 416 configuraciones compensan.
6. **Un cargador por estación en el escenario central.** De 978 a 128 cargadores, con el 95,61 %
   de los viajes cubiertos atendidos en el año de demanda plana.

## Cifras que no hay que confundir

| Cifra | Es | No es |
|---|---|---|
| 95,6 % | Viajes atendidos **de los cubiertos** | Del total, que es el 80,7 % |
| 84,4 % | Viajes **cubiertos** (estación a 300 m en origen y destino) | Viajes atendidos |
| 90,7 % | **Extremos** (orígenes y destinos) a 300 m | Viajes cubiertos |
| 18,6 kWh/día | Energía que reciben las **baterías** de toda la red | La tomada de la red eléctrica (578 kWh en febrero) |
| 3,80 kW | Pico de reposición en batería con el modelo A, sin cola de carga | El pico de la red con un cargador por estación (3,35 kW) |
| 13,5 Wh/km | Consumo del modelo A | El de un viaje medio (28 Wh, el 4,9 % de la batería) |
| 25,9 kg de CO₂ al año | Lo que evita **la estación solar** | Lo que evita toda la red |
| 128 | Red adoptada (en el entorno de sus sitios no hay ninguna menor; el mínimo está entre 124 y 128) | El óptimo demostrado |
| 400 / 484 / 978 | Patinetes adoptados / de diseño / anclajes | |

## Láminas

Cada lámina se cuenta con las palabras que tiene en pantalla: sin siglas (la TTC es «el
transporte público de Toronto»), sin «módulo» (es un panel), sin «acometida» (es llevar la
red eléctrica) y sin «mediana» (es «la estación típica»). Los detalles técnicos se guardan
para las preguntas.

### Introducción

#### I. Portada (Javier, 20 s)

**Decir:** Un sistema de patinetes con estaciones: que encuentres uno cerca, que puedas dejarlo
al llegar y que se cargue en la propia estación; en una de ellas, solo con el sol. Lo
contamos en el orden de la evaluación: movilidad, consumo, estaciones y conclusiones.

#### II. Los datos (Javier, 40 s)

**Decir:** Los viajes de Helbiz en Roma en febrero de 2021, un mes de invierno con toque de
queda. De 25 186 registros quitamos los que no eran un viaje de verdad (más de 2 horas, menos
de un minuto, menos de 100 m…) y diseñamos con 23 370.

**Si preguntan:** no se borra ninguno, cada exclusión lleva su motivo. Hay 229 cortos
plausibles entre los excluidos; recuperarlos deja la cobertura en el 84,38 %.

#### III. Criterios de partida (Javier, 60 s)

**Decir:** Antes de calcular nada fijamos las reglas, y cada una dice de dónde sale. Una
estación sirve a quien la tiene a 400 m andando, unos cinco minutos: lo exige el transporte
público de Toronto y es lo que se suele caminar hasta una bici compartida. Como las calles dan
rodeos, 400 m andando son 300 m en línea recta, con el rodeo que medimos en Roma. La norma pide
que el 90 % de orígenes y destinos tenga estación a esa distancia; a la derecha se ve que el
objetivo más bajo que lo cumple es cubrir el 84 % de los viajes. Las dos últimas, el 95 % de
servicio y los 375 m entre estaciones, son decisión nuestra, y lo decimos.

**Si preguntan:** el rodeo medido es ×1,331. Las referencias están al pie de la lámina:
TTC (2024), apartado 2.3.1, y NACTO (2015). A 400 m en recta, el 55 % de los viajes tardaría
más en llegar andando a las estaciones que en el propio viaje.

### Movilidad (60 %)

#### IV. Matrices origen-destino (Javier, 40 s)

**Decir:** Contamos los viajes entre celdas hexagonales por franja horaria y tipo de día: 30
matrices. Ningún par domina: los 20 pares más frecuentes no llegan al 15 % de los viajes, y la
ida y la vuelta casi se equilibran. La red tiene que cubrir mucha ciudad, no unos pocos ejes.

**Si preguntan:** hay 2 457 pares con viajes; el desequilibrio es del 20,4 %, frente al 17,8 %
que daría el azar.

#### V. Optimización de las estaciones (Javier, 60 s)

**Decir:** Partimos de 8 550 sitios reales donde ya se dejaban patinetes. Buscamos el menor
número de estaciones que cubre el 84 % de los viajes sin que dos queden a menos de 375 m, con
programación lineal entera. Sin esa regla salían 159, unas encima de otras; con ella, 128. Y
comprobamos que ninguna red baja de 124. Al final comparamos redes de 250, 300 y 350 m con
varios criterios a la vez y la nuestra queda primera.

**Si preguntan:** ¿es óptima? No está demostrado: el mínimo está entre 124 y 128. Con otros
sitios candidatos salió una red de 127 que cumple por muy poco (84,07 % de viajes y 90,25 % de
extremos) y, con nuestros sitios, no llega. Nos quedamos con la de 128 por margen frente a otros
meses; validar la de 127 es trabajo futuro (anexo E). El método multicriterio es TOPSIS; entre
las redes de 300 m, la nuestra gana el 95,3 % de 10 000 sorteos de pesos.

#### VI. La red (Javier, 30 s)

**Decir:** 128 estaciones: deja una estación cerca al salir y otra al llegar en el 84,4 % de los
viajes, y ninguna está a menos de 375 m de otra. Cada círculo tiene el tamaño de sus anclajes.

#### VII. Junto al transporte público (Alejandro, 35 s)

**Decir:** Después acercamos cada estación, como mucho 150 m, a la parada de metro, tranvía o
autobús más próxima, siempre que no perdiera viajes. 95 de las 128 quedan junto a una parada,
a unos 61 m en la estación típica.

**Si preguntan:** ¿más ingresos junto al metro? No lo hemos estimado; el criterio es de acceso.

#### VIII. Flota y anclajes (Alejandro, 45 s)

**Decir:** 400 patinetes y 978 anclajes. Simulamos el mes viaje a viaje: si cada noche se
llevan hasta 100 patinetes de las estaciones llenas a las vacías, el 95,6 % de los viajes con
estación cerca encuentra patinete y hueco. Sin moverlos, el 83,2 %. Ningún viaje se pierde por
batería.

**Si preguntan:** del total de viajes, contando los que no tienen estación cerca, se sirve el
80,7 %.

#### IX. Movilidad en cifras (Alejandro, 25 s)

**Decir:** El resumen del capítulo: 128 estaciones, 978 anclajes, 400 patinetes, 95 junto al
transporte público; el 90,7 % de orígenes y destinos a 300 m, por encima del 90 % de la norma, y
18 861 viajes servidos en febrero.

### Consumo (10 %)

#### X. Cómo calculamos el consumo (Alejandro, 50 s)

**Decir:** Los datos no dicen cuánta batería gasta un viaje, así que lo calculamos de dos formas.
A, la del enunciado: 13,5 Wh por kilómetro. B, física: rodadura, aire, pendiente y aceleración,
con el desnivel de cada viaje, calibrada para que la media del mes coincida con A. Los dos
ordenan las estaciones casi igual. Elegimos A porque es la referencia del enunciado y la que más
exige a la red: su pico es mayor.

**Si preguntan:** el pico de 3,80 kW es la reposición en batería sin cola; con un cargador por
estación, la red ve 3,35 kW. Con B baja el pico de toda la red, pero sube el de algunas estaciones.

#### XI. Consumo: resultados (Alejandro, 30 s)

**Decir:** Un viaje gasta de media 28 Wh, el 4,9 % de la batería; toda la flota, 18,6 kWh al
día. Y más de la mitad de la recarga, el 54,6 %, ocurre con el sol por debajo de diez grados:
la energía se pide por la tarde.

### Estaciones (20 %)

#### XII. La energía de toda la red (Javier, 40 s)

**Decir:** Cada estación tiene un solo cargador que va cargando los patinetes por orden de
llegada. En el año simulado sirve el 95,61 % de los viajes cubiertos, igual que un cargador por
anclaje. Pasamos de 978 a 128 cargadores y de 89,4 a 11,7 kW instalados. Toda la red pide 7 538
kWh al año, unos 2 930 € de luz.

**Si preguntan:** si la demanda sube un 25 %, el servicio cae al 88,58 % incluso con un
cargador por anclaje. El reparto entre anclajes requiere validación física.

#### XIII. Fotovoltaica en toda la red (Alejandro, 40 s)

**Decir:** ¿Y paneles en todas? Simulamos hora a hora el sol de las 128 con la sombra de los
edificios. La marquesina solo cabe en 40, y en ninguna de las 416 configuraciones la luz
ahorrada paga la instalación. Así que todas van a la red eléctrica, salvo la estación autónoma
que pide el enunciado, en Via del Colosseo.

**Si preguntan:** en la estación típica la sombra quita el 23,6 % de la producción.

#### XIV. La estación solar (Alejandro, 50 s)

**Decir:** Va en Via del Colosseo, 10, junto al metro: los edificios le tapan el 1,5 % del sol
de febrero, frente al 52 % o más de las otras candidatas. Probamos todas las combinaciones de
paneles y baterías del enunciado: con un panel de 445 W y una batería de 4 kWh no necesita la
red en todo el año, ni con un 40 % menos de sol. El panel produce a mediodía y los patinetes se
cargan por la tarde; la batería guarda la energía entre medias.

**Si preguntan:** de los 4 kWh se usan 3,6; diciembre es el mes que más batería pide. Tiene 13
anclajes.

#### XV. Estaciones en cifras (Alejandro, 25 s)

**Decir:** Toda la red: 11,7 kW, 7 538 kWh y unos 2 930 € de luz al año. La estación solar: cero
kWh de la red, 5 649 € de inversión y 25,9 kg de CO₂ evitados al año.

**Si preguntan:** cada kg de CO₂ evitado cuesta 16,5 €; no compensa por la energía (39 € al año
de luz), sino si evita llevar la red eléctrica hasta la estación. La inversión no incluye la
marquesina.

### Conclusiones (10 %)

#### XVI. Cifras finales (Javier, 30 s)

**Decir:** Lo que proponemos, por capítulos. Movilidad: 128 estaciones, 400 patinetes y 978
anclajes que sirven el 95,6 % de los viajes con estación cerca. Consumo: 18,6 kWh al día.
Estaciones: 11,7 kW con un cargador en cada una, y Via del Colosseo autónoma todo el año.

#### XVII. Alternativas según el acceso (Javier, 40 s)

**Decir:** Si la distancia se mide por las calles y no en línea recta, cada estación alcanza
menos. Para el 84 % de los viajes harían falta 155 estaciones a 400 m andando, o 102 a 500 m;
a 300 m andando no encontramos ninguna red que llegue.

#### XVIII. Alternativas según el objetivo (Javier, 45 s)

**Decir:** Nuestro objetivo es el servicio, pero cada objetivo da otra respuesta. Si se busca
beneficio, añadir patinetes solo compensa hasta 175–225. Si se quieren más viajes, subir la meta
al 90 o al 95 % pide 155 o 194 estaciones. Y si se carga con uno por anclaje, son 978 cargadores
y 89,4 kW para servir los mismos viajes.

#### XIX. Limitaciones (Alejandro, 35 s)

**Decir:** Lo que queda abierto: un solo mes de invierno con toque de queda; una demanda que
viene de un servicio sin estaciones; costes de otros mercados, sin presupuesto local; y la
carga compartida, que necesita un prototipo.

### Demo y cierre

#### XX. Demo (los dos, 3 min)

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
porque repetía el mapa de la red con tablas; está en `#/comparacion` de la web. Si preguntan
por los edificios en la vista Calle: ver [preguntas_defensa.md](preguntas_defensa.md) (E031 y
E102).

#### XXI. Cierre (los dos, 10 s)

**Decir:** Grazie. La web y el código están en los enlaces de la lámina. ¿Preguntas?

## Antes de la defensa

- [ ] Abrir `presentacion.html` en el portátil que se va a usar y pasar las 21 láminas.
- [ ] Acordar el reparto y ensayar con tiempo (T66, 14–16/12); si el turno es más corto,
      acortar las láminas de cifras (IX, XV y XVI), no las de método.
- [ ] Ensayar la demo y grabar el vídeo de respaldo (T75).
- [ ] Confirmar con los profesores si la presentación vale en HTML o la quieren en PDF.
