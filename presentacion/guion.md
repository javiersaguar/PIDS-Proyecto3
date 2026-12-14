# Guion de la presentación

Para [presentacion.html](presentacion.html) (16 láminas). Flechas o espacio para avanzar,
«f» para pantalla completa, «g» para ver el guion de la lámina en pantalla y «d» para
saltar a cualquier lámina desde sus miniaturas. Unos 8 minutos de láminas, 1 minuto y medio de demo y el cierre:
9 minutos y 55 segundos, con 5 segundos de margen sobre los 10 del turno.

Al empezar a hablar, pulsa **C** o haz clic en el reloj de la esquina inferior derecha.
Muestra el tiempo total y se pone rojo al superar el tiempo previsto para acabar esa lámina.
Si terminas una lámina antes, ganas tiempo para las siguientes. **Mayús+C** lo deja a cero.

| Quién | Láminas | Tiempo |
|---|---|---|
| Javier | I a V, XIII y XIV | 4 min 50 s |
| Alejandro | VI a XII y la demo (XV) | 4 min 55 s |
| Los dos | XVI, cierre | 10 s |

Las láminas siguen los criterios de evaluación. Un telón abre cada capítulo
(Introducción, Movilidad, Consumo, Estaciones, Conclusiones y Demo y cierre). En cada capítulo
va primero cómo lo hemos hecho y después las cifras, que es donde más puntos se pueden ganar:
contar el método con calma y pasar rápido por las cifras. Las láminas llevan poco texto; lo
que falta se dice de palabra. Lo que se ha quitado para llegar a 10 minutos (el detalle del
transporte público, los resultados de consumo, la fotovoltaica de toda la red y las cifras de
las estaciones) sigue en las láminas que lo absorben y en las respuestas preparadas.

Más preguntas en [preguntas_defensa.md](preguntas_defensa.md). La demo tiene su
[propio guion](guion_demo.md).

## Lo que nos diferencia (decirlo aunque no pregunten)

1. **Los criterios se fijaron antes de calcular y tienen fuente.** 400 m andando (TTC y
   NACTO), 300 m en recta con el rodeo medido en Roma, y el 90 % de orígenes y destinos de la
   TTC, que da el 84 % de los viajes. Solo el 95 % de servicio y los 375 m son decisión nuestra.
2. **La red sale de una optimización exacta.** Programación lineal entera con cota inferior: el
   mínimo está entre 124 y 128. Con sitios candidatos más finos (8 550 en vez de los 615 centros
   de celda) y la regla de separación de 375 m (1,25 × radio) pasamos de 179 estaciones con el
   21,3 % de área pisada dos veces a 128 con el 6,2 %.
3. **Junto al transporte público.** Cada estación se movió hacia la parada de metro, tranvía o
   bus más cercana sin que bajen los viajes cubiertos: 95 junto a una parada, a 61 m de mediana.
4. **Dos modelos de consumo.** El del enunciado y uno físico con el desnivel de cada viaje;
   ordenan las estaciones casi igual (Spearman 0,971) y diseñamos con el que más exige.
5. **La estación solar, donde no hay sombra.** No en la de más energía, que pierde el 99 % del
   sol de invierno. Y paneles en el resto, no: la marquesina cabe en todas, pero el mejor panel
   tardaría unos 193 años en recuperarse y dura 30.
6. **Un cargador por estación en el escenario central.** De 978 a 128 cargadores, con el 95,61 %
   de los viajes cubiertos atendidos en el año de demanda plana.
7. **Sabemos lo que cuesta.** Con partidas publicadas, unos 5,5 millones de inversión (el 88 % en
   estaciones) y 1,3 millones al año: 5,46 € por viaje frente a 2,69 € de ingreso.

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
| 5,5 M€ / 1,3 M€ | Inversión de todo el sistema / coste de cada año | La inversión de la estación solar (5 649 €) |
| 193 años | Lo que tardaría en recuperarse el panel de la mejor estación de la red | La vida del panel (30 años) |

## Láminas

Cada lámina se cuenta con las palabras que tiene en pantalla: sin siglas (la TTC es «el
transporte público de Toronto»), sin «módulo» (es un panel), sin «acometida» (es llevar la
red eléctrica) y sin «mediana» (es «la estación típica»). Los detalles técnicos se guardan
para las preguntas.

### Introducción

#### I. Portada (Javier, 15 s) <!-- portada -->

**Decir:** Un sistema de patinetes con estaciones: que encuentres uno cerca, que puedas dejarlo
al llegar y que se cargue en la propia estación; en una de ellas, solo con el sol.

#### II. Los datos (Javier, 30 s) <!-- datos -->

**Decir:** Los viajes de Helbiz en Roma en febrero de 2021, un mes de invierno con toque de
queda. De 25 186 registros quitamos los que no eran un viaje de verdad y diseñamos con 23 370.

**Si preguntan:** no se borra ninguno, cada exclusión lleva su motivo (más de 2 horas, menos de
un minuto, menos de 100 m…). Hay 229 cortos plausibles entre los excluidos; recuperarlos deja
la cobertura en el 84,38 %.

#### III. Criterios de partida (Javier, 45 s) <!-- criterios -->

**Decir:** Antes de calcular fijamos las reglas. Una estación sirve a quien la tiene a 400 m
andando, como pide el transporte público de Toronto; por los rodeos de las calles, son 300 m en
línea recta. La norma pide que el 90 % de orígenes y destinos tenga estación a esa distancia, y
el objetivo más bajo que lo cumple es cubrir el 84 % de los viajes. El 95 % de servicio y los
375 m entre estaciones son decisión nuestra.

**Si preguntan:** el rodeo medido es ×1,331. Las referencias están al pie de la lámina:
TTC (2024), apartado 2.3.1, y NACTO (2015). A 400 m en recta, el 55 % de los viajes tardaría
más en llegar andando a las estaciones que en el propio viaje.

### Movilidad

#### IV. Matrices origen-destino (Javier, 30 s) <!-- od -->

**Decir:** Contamos los viajes entre celdas por franja horaria y tipo de día: 30 matrices.
Ningún par domina y la ida y la vuelta casi se equilibran: hay que cubrir mucha ciudad, no unos
pocos ejes.

**Si preguntan:** hay 2 457 pares con viajes; los 20 más frecuentes no llegan al 15 %. El
desequilibrio es del 20,4 %, frente al 17,8 % que daría el azar.

#### V. Optimización de las estaciones (Javier, 70 s) <!-- optimizacion -->

**Decir:** Partimos de 8 550 sitios reales donde ya se dejaban patinetes. Buscamos el menor
número de estaciones que cubre el 84 % de los viajes sin que dos queden a menos de 375 m, con
programación lineal entera: con solo el centro de cada celda salían 179, unas encima de otras;
con los sitios finos y esa regla, 128. Comparamos redes de 250, 300 y 350 m con varios criterios
y la nuestra queda primera. Y al final acercamos cada estación, como mucho 150 m, a la parada de
metro, tranvía o autobús más próxima sin que bajen los viajes cubiertos: 95 de las 128 quedan junto a una parada,
a unos 61 m en la estación típica. Resultado: el 84,4 % de los viajes tiene estación cerca al
salir y al llegar.

**Si preguntan:** ¿es óptima? No está demostrado: el mínimo está entre 124 y 128, porque
ninguna red baja de 124. El método multicriterio es TOPSIS; entre las redes de 300 m, la nuestra
gana el 95,3 % de 10 000 sorteos de pesos. Las estaciones que no quedan junto a una parada van a
la acera o la zona peatonal más cercana. ¿Más ingresos junto al metro? No lo hemos estimado; el
criterio es de acceso.

#### VI. Flota y anclajes (Alejandro, 40 s) <!-- flota -->

**Decir:** 400 patinetes y 978 anclajes. Simulamos el mes viaje a viaje: si cada noche se
llevan hasta 100 patinetes de las estaciones llenas a las vacías, el 95,6 % de los viajes con
estación cerca encuentra patinete y hueco. Sin moverlos, el 83,2 %.

**Si preguntan:** del total de viajes, contando los que no tienen estación cerca, se sirve el
80,7 %. ¿Hace falta mover patinetes cada noche? Sí: una vez por semana se baja al 86,8 % (ver
preguntas_defensa.md, «Flota y operación»).

#### VII. Movilidad en cifras (Alejandro, 10 s) <!-- movilidad-cifras -->

**Decir:** En resumen: 128 estaciones, 978 anclajes y 400 patinetes, que sirven 18 861 viajes
en febrero.

### Consumo

#### VIII. Cómo calculamos el consumo (Alejandro, 50 s) <!-- consumo-metodo -->

**Decir:** Los datos no dicen cuánta batería gasta un viaje, así que lo calculamos de dos formas.
A, la del enunciado: 13,5 Wh por kilómetro, igual en todos los viajes. B, física: rodadura,
aire, pendiente y aceleración de cada viaje, con la misma media que A. Ordenan las estaciones
casi igual, y elegimos A porque es la referencia del enunciado y la que más exige a la red. Un
viaje gasta de media 28 Wh, el 4,9 % de la batería, y toda la flota, 18,6 kWh al día, sobre todo
por la tarde.

**Si preguntan:** el pico de 3,80 kW es la reposición en batería sin cola; con un cargador por
estación, la red ve 3,35 kW. El 54,6 % de la recarga llega con el sol por debajo de diez
grados. Ningún viaje se pierde por falta de batería.

### Estaciones

#### IX. La energía de toda la red (Alejandro, 35 s) <!-- energia-red -->

**Decir:** Cada estación tiene un solo cargador que carga los patinetes por orden de llegada.
En el año simulado sirve el 95,61 % de los viajes cubiertos, igual que uno por anclaje: de 978 a
128 cargadores y de 89,4 a 11,7 kW instalados.

**Si preguntan:** toda la red pide 7 538 kWh al año, unos 2 930 € de luz. Si la demanda sube un
25 %, el servicio cae al 88,58 % incluso con un cargador por anclaje. El reparto entre anclajes
requiere validación física. El cargador compartido ahorra entre 25 500 y 51 000 € en equipos.

#### X. La estación solar (Alejandro, 40 s) <!-- estacion-solar -->

**Decir:** Simulamos hora a hora el sol de las 128 estaciones con la sombra de los edificios.
En ninguna se paga un panel con la luz que ahorra: en la mejor tardaría unos 193 años en
recuperarse y dura 30. Así que todas van a la red eléctrica, salvo la autónoma, en Via del
Colosseo, 10, junto al metro, que es la candidata con menos sombra: el 1,5 % del sol de febrero.
Con un panel de 445 W y una batería de 4 kWh no necesita la red en todo el año, ni con un 40 %
menos de sol. El panel produce a mediodía, los patinetes se cargan por la tarde y la batería
guarda la energía entre medias.

**Si preguntan:** para que los paneles compensaran, la luz tendría que costar 1,06 €/kWh en vez
de 0,39. Ni vendiendo lo que sobra: al precio mínimo que garantiza el GSE (47,5 €/MWh) no se
paga ninguno (ver preguntas_defensa.md, «Estación de recarga»). De los 4 kWh de batería se usan
3,6; diciembre es el mes que más pide. La estación tiene 13 anclajes, 5 649 € de inversión y
evita 25,9 kg de CO₂ al año.

#### XI. El precio de cada hora (Alejandro, 15 s) <!-- precio-hora -->

**Decir:** Al mediodía sobra sol y se vende a un precio más bajo. Al mínimo garantizado, ningún
panel se amortiza. Concentrar la carga en las horas baratas ahorra un 5,3 % de luz.

#### XII. La cuenta del sol (Alejandro, 15 s) <!-- cuenta-sol -->

**Decir:** Vendiendo lo que sobra se ingresan 3 133 € al año y se dejan de comprar 270 € de luz,
pero los 58 paneles cuestan 2 849 € al año. Quedan 554 €: la energía se vende a 97,53 €/MWh y
comprarla cuesta unas cuatro veces más.

### Conclusiones

#### XIII. Cifras finales (Javier, 50 s) <!-- cifras-finales -->

**Decir:** Lo que proponemos. Movilidad: 128 estaciones, 400 patinetes y 978 anclajes que sirven
el 95,6 % de los viajes con estación cerca. Consumo: 18,6 kWh al día. Estaciones: un cargador
en cada una, 11,7 kW, 7 538 kWh y unos 2 930 € de luz al año; Via del Colosseo, sin red, con
5 649 € de inversión. Y lo que cuesta, con partidas publicadas: unos 5,5 millones de inversión,
casi todo en estaciones, y 1,3 millones al año. Cada viaje cuesta 5,46 € e ingresa 2,69 €: como
los sistemas públicos de bici, necesita financiación pública o patrocinio.

**Si preguntan:** el detalle está en el anexo H de la memoria. Las partidas de operación son de
Abt y Krauss (2025), precios de Alemania; las estaciones, de 40 000 a 50 000 dólares cada una
según el ITDP. No incluye el mantenimiento de las estaciones ni el canon por ocupar la acera.
Cada kg de CO₂ que evita la estación solar cuesta 16,5 €.

#### XIV. Alternativas (Javier, 50 s) <!-- alternativas -->

**Decir:** Con otro criterio u otro objetivo sale otra red. Si la distancia se mide por las
calles, el 84 % de los viajes pide 155 estaciones a 400 m andando o 102 a 500 m; a 300 m
andando, con 375 m de separación, no sale ninguna red. Si se quieren más viajes, subir la meta al
90 o al 95 % pide 155 o 194 estaciones. Y si el sistema tuviera que pagarse solo: 100 patinetes
que duren tres años, corrales sin anclajes, una app de plataforma y la tarifa que ya cobra Lime
en Roma ganan 85 000 € al año y devuelven la inversión en 2,9 años, pero sirven el 51 % de los
viajes en vez del 81 %, y deja los patinetes sin anclar, algo que el enunciado no permite. Con
anclajes y lo demás igual también gana dinero, pero tardaría 52,7 años en devolver la
inversión. Nuestro objetivo es el servicio.

**Si preguntan:** a 300 m andando cada estación llega a unos 225 m en línea recta y entre
vecinas quedan huecos (como mucho, el 75,1 %); sin la separación harían falta unas 255, una cota
superior de una búsqueda voraz. Con la red elegida, añadir patinetes solo compensa hasta 175–225.
La versión rentable supone que subir la tarifa no reduce la demanda (anexo I de la memoria). Lo
que queda abierto está en «Limitaciones y trabajo futuro».

### Demo y cierre

#### XV. Demo (Alejandro, 90 s) <!-- demo -->

El vídeo de la demo (1:18) arranca solo a pantalla completa y vuelve a la lámina al acabar. Se
narra en directo con los tramos de abajo, de [guion_demo.md](guion_demo.md); el que está en pantalla
sale resaltado. Si preguntan por otra estación o por otro radio, M abre el mapa 3D en vivo.

#### XVI. Cierre (los dos, 10 s) <!-- cierre -->

**Decir:** Grazie. Con los códigos QR se abren la web y el código. ¿Preguntas?

## Antes de la defensa

- [ ] Abrir `presentacion.html` en el portátil que se va a usar y pasar las 16 láminas.
- [ ] Ensayar con cronómetro (T66, 14–16/12); si se pasa de 10 minutos, acortar VII y XIII, no
      las de método.
- [ ] Ensayar la narración del vídeo de la demo (lámina XV) y, por si preguntan, el mapa en vivo
      con M.
- [ ] Probar los dos QR del cierre con un móvil.
- [ ] Confirmar con los profesores si la presentación vale en HTML o la quieren en PDF.
