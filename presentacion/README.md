# Presentación y defensa

## Qué hay que hacer

- Preparar la defensa desde los resultados verificados de la [memoria](../memoria/README.md). Explicar el problema, qué datos hay y cómo se diseñaron la red de estaciones, la flota y la recarga.
- Seleccionar los mapas, gráficas y cifras que ayuden a justificar las decisiones y a explicar las principales limitaciones.
- Ensayar la [demo 3D](../docs/PLAN.md#8-demo-3d-para-la-defensa) con un día de operación. Comparar las redes, mostrar qué ocurre cuando una estación queda indisponible y abrir la maqueta para explicar el balance de recarga.
- Ensayar la defensa en equipo para que ambos miembros puedan explicar el proyecto completo y responder preguntas.

## Qué debe incluir

- La presentación en HTML ([presentacion.html](presentacion.html), se abre con doble clic) y sus archivos fuente en [diapositivas/](diapositivas/). No se entrega en PDF.
- Las diapositivas deben mostrar la red propuesta, los anclajes y la flota, el consumo estimado y el diseño fotovoltaico y de batería de la estación elegida. Usar las [figuras generadas](../resultados/figuras/README.md).
- El guion, las instrucciones para abrir la compilación local de la demo y un vídeo breve de respaldo. Usar el mismo escenario y los mismos resultados en las diapositivas y en la demo.

## Defensa

- [guion_demo.md](guion_demo.md): los tres minutos del mapa 3D, cómo abrirlo sin conexión, qué hacer si falla y los planos del vídeo de respaldo (T75).
- [preguntas_defensa.md](preguntas_defensa.md): preguntas probables con respuesta corta y la tabla que la respalda (T66).

## Diapositivas

Las diapositivas están en [diapositivas/](diapositivas/): una aplicación React + Vite con animaciones de Motion (antes Framer Motion) que lee las mismas tablas y datos que exportan los notebooks, así que sus cifras cambian con ellos. Se publica con la web en https://javiersaguar.github.io/PIDS-Proyecto3/presentacion/ (enlace «Presentación» de la cabecera).

Estilo: la identidad sale de Roma. Papel de travertino con grano, rojo pompeyano para la red y los patinetes, ocre para el sol y verde del Tíber como contraste; titulares en serif (Fraunces) con la palabra clave en cursiva y texto en Inter. La portada, la energía de tarde y la demo van en «Roma de noche», sobre fondo oscuro y con los trazos que brillan. Cada lámina abre con una pregunta, lleva su número en romanos, una barra de progreso arriba y, de fondo, la cifra que la resume en grande y casi transparente. Al empezar capítulo cruza un telón rojo con su nombre (Problema, Red, Operación, Energía, Alternativas, Demo y cierre). Son 14 láminas. La 10 («A pie de calle») enseña la estación de Via del Colosseo en la vista de calle del mapa 3D (captura en `diapositivas/src/calle.jpg`, hecha con `?sin-ayuda&tema=claro&panel=0&camara=20.6,60,-40#/mapa/calle`) y la revisión de las 128 estaciones frente a los edificios de OpenStreetMap (`movilidad/edificios_web.py`). La 13, con el sello «en directo», lleva dentro el mapa 3D de la web: si se ha arrancado antes `npm --prefix frontend run preview -- --host 127.0.0.1` lo carga de ahí, sin conexión; si no, carga la web publicada. Se maneja pulsando en él, «Ampliar» lo lleva a toda la lámina y «Volver a las láminas» (o Esc) devuelve las flechas a la presentación. Detalle en [guion_demo.md](guion_demo.md). Cada animación representa el tema de su lámina: los viajes que recorren la red en la portada, el radar que barre el círculo de 300 m, la red que aparece estación a estación, la estación que se acerca a la boca de metro mientras sale la gente, la barra del sol que cruza las candidatas, el día de la estación con el sol, la carga y la batería, el peatón que rodea las manzanas frente a la línea recta y los cargadores por anclaje que se reducen a uno por estación. Los títulos se descubren con un barrido y las cifras cuentan hasta su valor. Con «reducir movimiento» activado en el sistema, las animaciones se simplifican. También se avanza deslizando en pantallas táctiles.

[presentacion.html](presentacion.html) es la presentación completa en un solo fichero (código, estilos, fuentes y cifras dentro): se abre con doble clic en cualquier navegador, sin servidor ni conexión. Flechas, espacio o clic para avanzar; «f», pantalla completa.

```
cd presentacion/diapositivas
npm install
npm run dev     # presentación en el navegador; se actualiza al guardar cada cambio
npm run html    # compila y guarda presentacion/presentacion.html
```

### Cómo quitar, añadir o cambiar diapositivas

1. `npm run dev` y abrir la dirección que indica (http://localhost:5173). Cada cambio guardado se ve al momento.
2. Todo el contenido está en [src/diapositivas.tsx](diapositivas/src/diapositivas.tsx), en la lista `DIAPOSITIVAS`, una entrada `{ id, titulo, capitulo, contenido }` por diapositiva y en el orden en que se proyectan:
   - **Quitar:** borrar su bloque `{ … },`.
   - **Mover:** cortar el bloque y pegarlo en otra posición.
   - **Añadir:** copiar el bloque de una lámina parecida y cambiar su `id`, `titulo`, `capitulo` y `contenido`. Los números de página y la barra de capítulos se ajustan solos.
   - **Destacar:** en el `texto` de `Titular`, lo que va entre asteriscos (`"*128* estaciones."`) sale en cursiva y en rojo. `fondo` es la cifra grande de fondo y `oscura: true` pone la lámina en el tema de noche.
   - **Cambiar textos:** editar las frases directamente. Las cifras se escriben como `{num(d.red.k)}` o `{pc(d.inventario.pct)}` para que salgan de los resultados y no queden desfasadas; [src/tipos.ts](diapositivas/src/tipos.ts) dice qué cifras hay.
3. Piezas disponibles: `Titular` (título con barrido), `Texto`, `Cifras` (números que cuentan), `Escena` (bloque con entrada animada), las escenas de [src/escenas.tsx](diapositivas/src/escenas.tsx) (`Anclarse`, `Radio`, `Sombra`, `DiaEstacion`, `Balanza`, `RectaPie`, `Cargadores`) y los gráficos de [src/graficos.tsx](diapositivas/src/graficos.tsx) (`MapaRed`, `CurvaFlota`, `Embudo`, `Conciliacion`, `DemandaRecarga`). Los capítulos de la barra inferior están en `CAPITULOS`. Colores y tamaños, en [src/estilos.css](diapositivas/src/estilos.css).
4. Para una cifra nueva: añadirla en [scripts/datos.mjs](diapositivas/scripts/datos.mjs) (lee `resultados/tablas/` y `frontend/public/datos/`) y su tipo en `src/tipos.ts`.
5. `npm run html` al terminar, y subir `presentacion.html` junto con los fuentes. La versión de la web se actualiza sola al llegar a `main`.

`scripts/datos.mjs` reúne las cifras en `src/datos.json` (no se versiona; se regenera en cada `dev` y `html`). Si alguna vez hiciera falta imprimirla, abriendo la presentación con `?imprimir` al final de la dirección salen todas las diapositivas seguidas, sin animación, listas para imprimir desde el navegador.
