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

- [guion_demo.md](guion_demo.md): el vídeo de la demo y lo que se dice en cada tramo, el mapa 3D en vivo para las preguntas, cómo abrirlo sin conexión, qué hacer si falla y cómo se grabó el vídeo (T75, T144).
- [preguntas_defensa.md](preguntas_defensa.md): preguntas probables con respuesta corta y la tabla que la respalda (T66).

## Diapositivas

Las diapositivas están en [diapositivas/](diapositivas/): una aplicación React + Vite con animaciones de Motion (antes Framer Motion) que lee las mismas tablas y datos que exportan los notebooks, así que sus cifras cambian con ellos. Se publica con la web en https://javiersaguar.github.io/PIDS-Proyecto3/presentacion/ (enlace «Presentación» de la cabecera).

Estilo: la identidad sale de Roma. Papel de travertino con grano, rojo pompeyano para la red y los patinetes, ocre para el sol y verde del Tíber como contraste; titulares en serif (Fraunces) con la palabra clave en cursiva y texto en Inter. La portada, la demo y el cierre van en «Roma de noche», sobre fondo oscuro y con los trazos que brillan. Cada lámina abre con una pregunta, lleva su número en romanos, una barra de progreso arriba y, de fondo, la cifra que la resume en grande y casi transparente. Son 15 láminas, para unos 10 minutos, ordenadas por los criterios de evaluación: el telón rojo que cruza al empezar capítulo lleva su nombre (Introducción, Movilidad, Consumo, Estaciones, Conclusiones y Demo y cierre). En cada capítulo van primero las láminas de método y al final una de cifras. La portada y el cierre llevan una animación en bucle del Coliseo de noche con una estación: en la portada alguien coge un patinete y se va, y en el cierre otro llega y lo deja ([src/coliseo.tsx](diapositivas/src/coliseo.tsx)). El cierre lleva la foto de cada autor y un QR a la web y otro al código ([src/imagenes/](diapositivas/src/imagenes/)). La de criterios lleva las referencias de las normas al pie. La de cifras finales añade las cifras de las estaciones y lo que cuesta todo el sistema (anexo H de la memoria), y la de alternativas junta el acceso a pie, más viajes y la versión que se paga sola (anexo I). La lámina XIV pone el vídeo grabado de la demo ([diapositivas/public/demo.mp4](diapositivas/public/demo.mp4), 1:18): se apagan las luces, el marco crece hasta llenar la pantalla con bandas de cine y una cuenta atrás, el vídeo se reproduce solo con el capítulo rotulado y, al acabar, la animación inversa devuelve la lámina. Pulsando un capítulo de la lista se abre en pantalla grande desde su minuto. Espacio lo pausa, ← vuelve 5 s, → o Esc lo terminan y R lo repite; con G, el guion de cada tramo sigue al vídeo. El vídeo va aparte del HTML: para llevar la presentación en una memoria USB se copian `presentacion.html` y `demo.mp4` a la misma carpeta. La tecla M cambia el vídeo por el mapa 3D de la web: si se ha arrancado antes `npm --prefix frontend run preview -- --host 127.0.0.1` lo carga de ahí, sin conexión; si no, carga la web publicada. Se maneja pulsando en él, «Ampliar» lo lleva a toda la lámina y «Volver a las láminas» (o Esc) devuelve las flechas a la presentación. Detalle en [guion_demo.md](guion_demo.md). Cada animación representa el tema de su lámina: el objetivo más bajo que cumple la norma del 90 %, los círculos que dejan de pisarse al separar las estaciones, la red que aparece estación a estación, la estación que se acerca a la boca de metro mientras sale la gente (en la misma lámina que la optimización), las fuerzas que frenan el patinete en la cuesta y los dos modelos de consumo, el sol que recibe cada estación de la red junto al día de la estación solar con el sol, la carga y la batería y al precio de cada hora con la carga en las horas baratas, los cargadores por anclaje que se reducen a uno por estación, y la cuenta de vender el sol, con lo que entra en verde, lo que se paga en rojo y el balance, en lista y en cascada, que se rehace sola mientras la lámina está en pantalla. Los títulos se descubren con un barrido y las cifras cuentan hasta su valor. Con «reducir movimiento» activado en el sistema, las animaciones se simplifican. También se avanza deslizando en pantallas táctiles.

[presentacion.html](presentacion.html) es la presentación completa en un solo fichero (código, estilos, fuentes y cifras dentro): se abre con doble clic en cualquier navegador, sin servidor ni conexión. Flechas, espacio o clic para avanzar; «f», pantalla completa.

Pulsa **C** o haz clic en el reloj de la esquina inferior derecha para empezar a contar. Se pone
rojo al superar el tiempo acumulado previsto para la lámina según el [guion](guion.md).
**Mayús+C** lo deja a cero.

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
   - **Añadir:** copiar el bloque de una lámina parecida y cambiar su `id`, `titulo`, `capitulo` y `contenido`. Añadir la duración al guion con el mismo identificador en el comentario HTML del encabezado.
   - **Destacar:** en el `texto` de `Titular`, lo que va entre asteriscos (`"*128* estaciones."`) sale en cursiva y en rojo. `oscura: true` pone la lámina en el tema de noche.
   - **Cambiar textos:** editar las frases directamente. Las cifras se escriben como `{c(d, "red_estaciones")}`, que toma la misma cifra que `\cifra{red_estaciones}` en la memoria ([memoria/generado/cifras.tex](../memoria/generado/cifras.tex)), o como `{num(d.red.k)}` y `{pc(d.inventario.pct)}`, para que salgan de los resultados y no queden desfasadas; [src/tipos.ts](diapositivas/src/tipos.ts) dice qué cifras hay. Si falta una clave, la compilación se detiene.
3. Piezas disponibles: `Titular` (título con barrido), `Texto`, `Cifras` (números que cuentan), `Escena` (bloque con entrada animada), las escenas de [src/escenas.tsx](diapositivas/src/escenas.tsx) (`Anclarse`, `Radio`, `Sombra`, `DiaEstacion`, `Balanza`, `RectaPie`, `Cargadores`, `Transporte`, `Criterio84`, `Optimizacion`, `ModelosConsumo`, `PanelesRed`), `EstacionColiseo` de [src/coliseo.tsx](diapositivas/src/coliseo.tsx) y los gráficos de [src/graficos.tsx](diapositivas/src/graficos.tsx) (`MapaRed`, `CurvaFlota`, `Embudo`, `Conciliacion`, `DemandaRecarga`). Los capítulos del telón están en `CAPITULOS`. Colores y tamaños, en [src/estilos.css](diapositivas/src/estilos.css).
4. Para una cifra nueva: si ya está en la memoria, basta con `c(d, "clave")`; si no, añadirla en [scripts/datos.mjs](diapositivas/scripts/datos.mjs) (lee `resultados/tablas/`, `frontend/public/datos/` y `memoria/generado/cifras.tex`) y su tipo en `src/tipos.ts`.
5. `npm run html` al terminar, y subir `presentacion.html` junto con los fuentes. La versión de la web se actualiza sola al llegar a `main`.

`scripts/datos.mjs` reúne las cifras en `src/datos.json` (no se versiona; se regenera en cada `dev` y `html`). Si alguna vez hiciera falta imprimirla, abriendo la presentación con `?imprimir` al final de la dirección salen todas las diapositivas seguidas, sin animación, listas para imprimir desde el navegador.
