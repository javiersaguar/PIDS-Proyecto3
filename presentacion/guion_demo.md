# Guion de la demo del mapa 3D (T75)

Tres minutos sobre `#/mapa`, en la lámina XIII de la presentación. La demo enseña lo que una tabla no
enseña: dónde está la demanda, cómo trabaja la red con los viajes reales de un día, qué energía
pide cada estación y qué pasa cuando una se cierra. Las cifras son las de la red de referencia
(128 estaciones, radio de 300 m en línea recta, 400 patinetes y 978 anclajes), con la demanda real
de Helbiz en febrero de 2021.

## Preparación (sin conexión)

1. Compilar y servir la web en local. La demo usa la compilación: en modo desarrollo
   (`npm run dev`) React va más lento y la reproducción de la jornada se entrecorta.

   ```powershell
   npm --prefix frontend run build
   npm --prefix frontend run preview -- --host 127.0.0.1
   ```

2. Abrir `presentacion.html` y avanzar hasta la lámina XIII: el mapa aparece dentro, cargado
   desde ese servidor («Mapa local · sin conexión» debajo). Pulsar en el mapa para manejarlo
   (← → capítulos, espacio reloj), «Ampliar» para llevarlo a toda la lámina y «Volver a las
   láminas» (o Esc) para seguir con las flechas. Si el servidor no está arrancado, la lámina
   carga la web publicada, que necesita conexión.
   Como alternativa, abrir `http://127.0.0.1:4173/?sin-ayuda#/mapa/demanda` en Chrome a pantalla completa (F11).
   `?sin-ayuda` evita la ventana de ayuda; `&tema=claro` delante de `#` abre el tema claro, que
   se lee mejor en un proyector.
3. Comprobar antes de salir: el escenario es «300 m · en recta» (botón de escenario en el
   capítulo Red), el día es el jueves 11 de febrero y la velocidad del reloj, ×1.
4. Dejar abierto también `#/estaciones` en otra pestaña (alternativa sin WebGL) y el vídeo de
   respaldo en el escritorio.

Teclas: ← → capítulo, espacio reproduce o pausa el reloj, H oculta el panel, T cambia el tema,
P modo presentación, ? ayuda. Con el foco en el mapa, las flechas lo mueven; Tab vuelve al panel.

## Guion (3:00)

| Tiempo | Capítulo | Qué se hace | Qué se dice |
|---|---|---|---|
| 0:00–0:25 | 1 · Demanda | Nada; la cámara vuela sola. | «Cada hexágono es una celda de 0,1 km²; su altura, los orígenes y destinos al día. Son 23 370 solicitudes en febrero y se concentran en el centro.» |
| 0:25–0:55 | 2 · Red | → | «Esta es la red: 128 estaciones. El contorno de cada columna son sus anclajes; el relleno, los patinetes al empezar el mes. Con una estación a menos de 300 m de origen y destino cubrimos el 84,4 % de las solicitudes.» |
| 0:55–1:40 | 3 · Jornada | → y espacio (el reloj arranca solo). Pulsar una estación roja o vacía y luego cerrar la ficha (Esc). | «Jueves 11 de febrero, a su hora. Si hay patinete con batería en la salida y anclaje libre en la llegada, el viaje se hace; si no, se marca. Ese día atendemos 662 de 828 solicitudes; la mayoría de las perdidas no tienen estación cerca, no es falta de patinetes.» |
| 1:40–2:15 | 4 · Energía | →. Bajar el panel hasta la ficha de la estación de la fase 3 y pulsar las 18 h en su gráfica. | «Altura: energía que cargan los patinetes en cada estación, unos 18,6 kWh al día para toda la red. Esta es la estación de la fase 3, en Via del Colosseo: un módulo de 445 W y una batería de 4 kWh. El sol carga la batería a mediodía y la batería carga los patinetes por la tarde, sin red.» |
| 2:15–2:40 | 5 · Cierre | → y «Ir al cierre». Cambiar a «Red redundante». | «Cerramos de 16 a 20 h la estación de la que más viajes dependen en la punta de tarde. De 454 solicitudes en la franja se pierden 19 y solo uno se desvía: casi nadie tiene otra estación a menos de 300 m. Con la red redundante se pierden 17 en el mes en vez de 18.» |
| 2:40–3:00 | 6 · Calle | →; girar la cámara con el botón derecho alrededor de la marquesina. | «Y así se vería en Via del Colosseo, 10, con los edificios de OpenStreetMap a su altura: marquesina de 10,4 m, 13 anclajes, el módulo inclinado hacia el sur y la batería. Cada anclaje tiene un piloto: verde con patinete cargando, blanco libre. Apenas tiene sombra: el 1,5 % del sol de febrero.» |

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

## Vídeo de respaldo

Grabación de 1920 × 1080 a 30 fps con la herramienta de captura de Windows (Win + Alt + R) o
cualquier grabador de pantalla, sin audio, tema claro, panel visible y modo pantalla completa.
Cada plano se graba por separado y se monta en el orden del guion; la narración se hace en directo.

| Plano | Duración | Ruta | Qué se graba |
|---|---|---|---|
| 1 | 0:20 | `#/mapa/demanda` | Vuelo de la cámara hasta la vista del capítulo, sin tocar nada. |
| 2 | 0:25 | `#/mapa/red` | Llegada al capítulo; zoom lento hacia el centro con la rueda. |
| 3 | 0:40 | `#/mapa/jornada` | 08:00 → 10:00 a ×6; pausa; clic en una estación con la ficha abierta 5 s. |
| 4 | 0:30 | `#/mapa/energia` | Vista general 5 s; bajar el panel a la ficha; clic en las 12 h y en las 18 h. |
| 5 | 0:35 | `#/mapa/cierre` | «Ir al cierre», reloj a ×3 de 15:30 a 18:00; cambio a «Red redundante». |
| 6 | 0:20 | `#/mapa/calle` | Llegada a la estación de la fase 3; giro lento con el botón derecho. |
| 7 | 0:10 | `#/mapa/calle` | Modo presentación (P) con el título del capítulo. |

Antes de grabar: abrir con `?sin-ayuda&tema=claro`, borrar la selección (Esc) y esperar a que
cargue cada capítulo. El vídeo terminado se guarda fuera del repositorio (pesa demasiado) y se
lleva en una memoria USB junto a `presentacion.html`.

## Ensayos

| Fecha | Duración | Qué falló | Cambio |
|---|---|---|---|
| | | | |
