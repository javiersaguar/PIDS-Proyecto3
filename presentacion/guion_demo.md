# Guion de la demo del mapa 3D (T75)

Tres minutos sobre `#/mapa`, después de las diapositivas. La demo enseña lo que una tabla no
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

2. Abrir `http://127.0.0.1:4173/?sin-ayuda#/mapa/demanda` en Chrome a pantalla completa (F11).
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
| 2:15–2:50 | 6 · Cierre | Pulsar «6 Cierre» en la barra de capítulos y «Ir al cierre». Cambiar a «Red redundante». | «Cerramos de 16 a 20 h la estación de la que más viajes dependen en la punta de tarde. De 454 solicitudes en la franja se pierden 19 y solo uno se desvía: casi nadie tiene otra estación a menos de 300 m. Con la red redundante se pierden 17 en el mes en vez de 18.» |
| 2:50–3:00 | — | P (modo presentación) o volver a las diapositivas. | «La red es robusta en servicio y en energía; su punto débil es la cobertura de cada estación.» |

El capítulo 5 (Comparar) se salta en la demo; queda para preguntas sobre los radios de 400 y
500 m o sobre recorrer la distancia a pie.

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
| 6 | 0:10 | `#/mapa/cierre` | Modo presentación (P) con el título del capítulo. |

Antes de grabar: abrir con `?sin-ayuda&tema=claro`, borrar la selección (Esc) y esperar a que
cargue cada capítulo. El vídeo terminado se guarda fuera del repositorio (pesa demasiado) y se
lleva en una memoria USB junto a `presentacion.html`.

## Ensayos

| Fecha | Duración | Qué falló | Cambio |
|---|---|---|---|
| | | | |
