# Guion de la demo del mapa 3D (T75)

Noventa segundos sobre `#/mapa`, en la lámina XIII de la presentación. La demo enseña lo que una tabla no
enseña: dónde está la demanda, cómo trabaja la red con los viajes reales de un día, qué energía
pide cada estación y cómo queda una en la calle. Las cifras son las de la red de referencia
(128 estaciones, radio de 300 m en línea recta, 400 patinetes y 978 anclajes), con la demanda real
de Helbiz en febrero de 2021.

## Vídeo en la lámina XIII

La lámina XIII pone el vídeo grabado de la demo ([diapositivas/public/demo.mp4](diapositivas/public/demo.mp4),
1:18, sin sonido). Al entrar se apagan las luces, el marco crece hasta llenar la pantalla, hay una
cuenta atrás de película y el vídeo se reproduce solo; al terminar, la animación inversa devuelve
la lámina. La narración va en directo con los tramos de abajo: cada capítulo se rotula sobre el
vídeo al empezar y, con G, el guion de la lámina los enseña con el tramo en pantalla resaltado.

Durante el vídeo, espacio o un clic lo pausan, ← vuelve 5 s atrás y → o Esc lo terminan. R lo
repite. Al volver a la lámina desde el cierre no arranca solo; se pone con R o con el botón del
marco. Pulsar un capítulo de la lista lo abre en pantalla grande desde su minuto, sin cuenta
atrás, por si preguntan por una parte concreta. M abre en la lámina el mapa 3D en vivo (preparación de abajo), por si preguntan por otra
estación o por otro radio, y M otra vez vuelve al vídeo. Si falta el fichero del vídeo, la lámina
carga directamente el mapa en vivo.

Si se cambia el vídeo, hay que poner en «Desde» el segundo en que empieza cada capítulo. La
presentación lee esta tabla al compilar.

| Desde | Capítulo | Qué se dice |
|---|---|---|
| 0:00 | 1 · Demanda | «Cada hexágono es una celda; su altura, los orígenes y destinos al día. Son 23 370 viajes en febrero, concentrados en el centro.» |
| 0:04 | 2 · Red | «Esta es la red: 128 estaciones. El contorno de cada columna son sus anclajes y el relleno, los patinetes al empezar el mes. Cubren el 84,4 % de los viajes.» |
| 0:20 | 3 · Jornada | «Jueves 11 de febrero, a su hora. Si hay patinete con batería en la salida y anclaje libre en la llegada, el viaje se hace; si no, se marca. Ese día atendemos 662 de 828 solicitudes; la mayoría de las perdidas no tienen estación cerca, no es falta de patinetes.» |
| 0:51 | 4 · Energía | «Altura: energía que cargan los patinetes en cada estación, 18,6 kWh al día en toda la red; con las pérdidas del cargador se piden 20,6 a la red, con un cargador por estación y 11,7 kW instalados.» |
| 1:02 | 5 · Cierre | «Si cerramos de 16 a 20 h la estación de la que más viajes dependen en la punta de tarde, de 454 solicitudes en la franja se pierden 19 y solo una se desvía; con la red redundante se pierden 17 en el mes en vez de 18.» |
| 1:14 | 6 · Calle | «Y así se vería en la calle E092, en Piazza Vescovio, a 3 m de la parada de autobús: la marquesina se alinea con la fachada más cercana.» |

## Preparación del mapa en vivo (sin conexión)

1. Compilar y servir la web en local. La demo usa la compilación: en modo desarrollo
   (`npm run dev`) React va más lento y la reproducción de la jornada se entrecorta.

   ```powershell
   npm --prefix frontend run build
   npm --prefix frontend run preview -- --host 127.0.0.1
   ```

2. Abrir `presentacion.html`, avanzar hasta la lámina XIII y pulsar M: el mapa aparece dentro, cargado
   desde ese servidor («Mapa local · sin conexión» debajo). Pulsar en el mapa para manejarlo
   (← → capítulos, espacio reloj), «Ampliar» para llevarlo a toda la lámina y «Volver a las
   láminas» (o Esc) para seguir con las flechas. Si el servidor no está arrancado, la lámina
   carga la web publicada, que necesita conexión.
   Como alternativa, abrir `http://127.0.0.1:4173/?sin-ayuda#/mapa/demanda` en Chrome a pantalla completa (F11).
   `?sin-ayuda` evita la ventana de ayuda; `&tema=claro` delante de `#` abre el tema claro, que
   se lee mejor en un proyector.
3. Comprobar antes de salir: el escenario es «300 m · en recta» (botón de escenario en el
   capítulo Red), la carga es «1 por estación» (la del diseño), el día es el jueves 11 de febrero
   y la velocidad del reloj, ×1.
4. Dejar abierto también `#/estaciones` en otra pestaña (alternativa sin WebGL).

Teclas: ← → capítulo, espacio reproduce o pausa el reloj, H oculta el panel, T cambia el tema,
P modo presentación, ? ayuda. Con el foco en el mapa, las flechas lo mueven; Tab vuelve al panel.

## Guion del mapa en vivo (1:30)

Cinco vistas; la de cierre de una estación se salta y se enseña solo si preguntan.

| Tiempo | Capítulo | Qué se hace | Qué se dice |
|---|---|---|---|
| 0:00–0:15 | 1 · Demanda | Nada; la cámara vuela sola. | «Cada hexágono es una celda; su altura, los orígenes y destinos al día. Son 23 370 viajes en febrero, concentrados en el centro.» |
| 0:15–0:30 | 2 · Red | → | «Esta es la red: 128 estaciones. El contorno de cada columna son sus anclajes y el relleno, los patinetes al empezar el mes. Cubren el 84,4 % de los viajes.» |
| 0:30–1:00 | 3 · Jornada | → y espacio (el reloj arranca solo). | «Jueves 11 de febrero, a su hora. Si hay patinete con batería en la salida y anclaje libre en la llegada, el viaje se hace; si no, se marca. Ese día atendemos 662 de 828 solicitudes; la mayoría de las perdidas no tienen estación cerca, no es falta de patinetes.» |
| 1:00–1:15 | 4 · Energía | →. Pulsar la estación de Via del Colosseo. | «Altura: energía que cargan los patinetes en cada estación, 18,6 kWh al día en toda la red; con las pérdidas del cargador se piden 20,6 a la red, con un cargador por estación y 11,7 kW instalados. Esta es la estación solar: el sol carga la batería a mediodía y la batería, los patinetes por la tarde.» |
| 1:15–1:30 | 6 · Calle | → → (se salta Cierre); girar la cámara con el botón derecho. | «Y así se vería en Via del Colosseo, 10, con los edificios de alrededor: marquesina, 13 anclajes, el panel hacia el sur y la batería.» |

Si preguntan por el cierre de una estación: capítulo 5, «Ir al cierre». Cerrando de 16 a 20 h la
estación de la que más viajes dependen en la punta de tarde, de 454 solicitudes en la franja se
pierden 19 y solo uno se desvía; con la red redundante se pierden 17 en el mes en vez de 18.

Si preguntan por los radios de 400 y 500 m o por medir la distancia a pie, se cambia el criterio
en el panel del capítulo 2 (Red): las cifras dan la diferencia con la red de referencia. La
comparación de todos los escenarios está en la web, en `#/comparacion`. Si preguntan por otra estación,
«Ver a pie de calle» en su ficha (o el selector del capítulo 6) lleva a su maqueta; la marquesina se alinea con la
fachada más cercana y los edificios de alrededor se vuelven translúcidos para no taparla. La
maqueta es ilustrativa: medidas de T51 y T55, alturas de OSM (unos tres de cada cuatro edificios
no la tienen y llevan la mediana del barrio).

La comprobación cartográfica detecta tres cruces con huellas de edificios. E098 queda bajo la
cubierta sin paredes de las paradas de autobús de Via Marsala, junto a Termini. E031 y E102
caían dentro de bloques de viviendas y se han llevado a la calle o plaza más cercana, E031 a la
Piazza di Sant'Eustachio y E102 a Via Marco Minghetti. La estación de Via del Colosseo, 10 es la que se muestra en el recorrido.

## Si algo falla

- **El mapa no se dibuja** (sin WebGL o la GPU bloqueada): el mapa avisa y enlaza a
  `#/estaciones`, que enseña las mismas estaciones, fichas y viajes sin 3D. Si no hay tiempo, se
  pasa al vídeo.
- **Va lento**: ocultar el panel (H) y bajar a ×1. Comprobar que es la versión compilada
  (puerto 4173), no la de `npm run dev`.
- **Sin proyector en 16:9**: el panel se coloca debajo del mapa por debajo de 820 px de ancho; con
  H se oculta.

## Cómo se grabó el vídeo

Grabación de 1920 × 1080 a 30 fps con la herramienta de captura de Windows (Win + Alt + R) o
cualquier grabador de pantalla, sin audio, tema claro, panel visible y modo pantalla completa.
Cada plano se graba por separado y se monta en el orden del guion; la narración se hace en directo.

| Plano | Duración | Ruta | Qué se graba |
|---|---|---|---|
| 1 | 0:15 | `#/mapa/demanda` | Vuelo de la cámara hasta la vista del capítulo, sin tocar nada. |
| 2 | 0:15 | `#/mapa/red` | Llegada al capítulo; zoom lento hacia el centro con la rueda. |
| 3 | 0:30 | `#/mapa/jornada` | 08:00 → 10:00 a ×6; pausa; clic en una estación con la ficha abierta 5 s. |
| 4 | 0:15 | `#/mapa/energia` | Vista general 5 s; clic en la estación de Via del Colosseo. |
| 5 | 0:15 | `#/mapa/calle` | Llegada a la estación de Via del Colosseo; giro lento con el botón derecho. |

Antes de grabar: abrir con `?sin-ayuda&tema=claro`, borrar la selección (Esc) y esperar a que
cargue cada capítulo.

El vídeo que se usa se grabó a 1920 × 1080 y 60 fps y se recomprimió en H.264 a 30 fps, para que pese unos
31 MB y el navegador tenga la mitad de fotogramas que decodificar (a 60 fps se congelaba en
algunos equipos). Se guarda una sola vez, en `diapositivas/public/demo.mp4`; la compilación lo copia junto a
la presentación publicada en la web y `presentacion.html` lo busca a su lado o en esa carpeta. Para
llevarlo en una memoria USB, copiar `presentacion.html` y `demo.mp4` a la misma carpeta. Para
recomprimir un vídeo nuevo:

```powershell
ffmpeg -i grabacion.mp4 -an -vf fps=30 -c:v libx264 -preset slow -crf 25 -profile:v high -level:v 4.1 -pix_fmt yuv420p -g 60 -movflags +faststart presentacion/diapositivas/public/demo.mp4
```

## Ensayos

| Fecha | Duración | Qué falló | Cambio |
|---|---|---|---|
| | | | |
