# PIDS · Proyecto 3: micro-movilidad eléctrica

<img src="docs/capturas/stack.svg" alt="Stack: Python 3.12, pandas, NumPy, SciPy con HiGHS, GeoPandas, Shapely, H3, pvlib, Matplotlib, Jupyter, React, TypeScript, Vite, Plotly, deck.gl, Motion, Radix UI, LaTeX, OpenStreetMap, GitHub Actions y GitHub Pages" width="100%">

Planificación y optimización de un sistema de patinetes eléctricos compartidos con
estaciones de recarga fotovoltaicas, a partir de los viajes de Helbiz en Roma
(febrero de 2021).

Grupo 05: Javier Saguar (líder del proyecto 3) y Alejandro Cuevas.

**[Web de resultados](https://javiersaguar.github.io/PIDS-Proyecto3/)** · **[Mapa 3D](https://javiersaguar.github.io/PIDS-Proyecto3/#/mapa)** ·
**[Presentación](https://javiersaguar.github.io/PIDS-Proyecto3/presentacion/)** · **[Memoria (PDF)](memoria/G05-P3.pdf)**

[![Mapa 3D de la web: orígenes y destinos al día en cada celda de 0,1 km² de Roma](docs/capturas/mapa_demanda.jpg)](https://javiersaguar.github.io/PIDS-Proyecto3/#/mapa)

La web tiene las gráficas interactivas de cada fase, con su explicación y las conclusiones
que sacamos, y un mapa 3D que cuenta el sistema en seis capítulos. Todas las cifras salen
de las tablas que generan los notebooks del repositorio.

## El sistema en cifras

| Cifra | Qué es |
|---|---|
| **128** estaciones | Elegidas entre 8 550 sitios donde ya se dejaban patinetes, con programación lineal entera. El 84,4 % de los viajes tiene una a menos de 300 m en línea recta al salir y al llegar. |
| **978** anclajes y **400** patinetes | Con 100 traslados por noche atienden el 95,6 % de los viajes con estación cerca: 18 861 en febrero. |
| **18,6 kWh** al día | Lo que carga toda la flota en batería, con 13,5 Wh/km (28 Wh por viaje, el 4,9 % de la batería). |
| **1** cargador por estación | 11,7 kW instalados en vez de 89,4, con el mismo servicio que uno por anclaje. |
| **1** estación solar | Via del Colosseo, 10: un panel de 445 W y una batería de 4 kWh, sin red en todo el año. |
| **5,5 M€** y **1,3 M€** al año | Inversión y operación con partidas publicadas. Cada viaje cuesta 5,46 € e ingresa 2,69 €. |

## Fases

```mermaid
flowchart LR
  F0["<b>Fase 0 · Datos</b><br/>25 186 registros<br/>23 370 viajes válidos"]
  F1["<b>Fase 1 · Movilidad</b> (60 %)<br/>matrices origen-destino<br/>128 estaciones, 978 anclajes<br/>y 400 patinetes"]
  F2["<b>Fase 2 · Consumo</b> (10 %)<br/>13,5 Wh/km frente a un modelo físico<br/>18,6 kWh al día"]
  F3["<b>Fase 3 · Estación</b> (20 %)<br/>un cargador por estación<br/>Via del Colosseo con panel y batería"]
  F4["<b>Fase 4 · Conclusiones</b> (10 %)<br/>coste, alternativas, rebalanceo<br/>y venta de energía"]
  F0 --> F1 --> F2 --> F3 --> F4
```

## Capturas

| | |
|---|---|
| [![Mapa 3D, capítulo Jornada](docs/capturas/mapa_jornada.jpg)](https://javiersaguar.github.io/PIDS-Proyecto3/#/mapa/jornada) | [![Página de estaciones de la web](docs/capturas/estaciones.jpg)](https://javiersaguar.github.io/PIDS-Proyecto3/#/estaciones) |
| **Mapa 3D, jornada.** Las solicitudes reales del jueves 11 de febrero, a su hora, con los 400 patinetes del diseño. | **Estaciones de la red.** El mismo día en 2D, con la ficha de cada estación y de cada viaje. |
| [![Lámina I, portada](docs/capturas/lamina_01.jpg)](https://javiersaguar.github.io/PIDS-Proyecto3/presentacion/#/1) | [![Lámina V, optimización de las estaciones](docs/capturas/lamina_05.jpg)](https://javiersaguar.github.io/PIDS-Proyecto3/presentacion/#/5) |
| **Presentación, portada.** Un único HTML que se abre sin conexión. | **De 8 550 sitios a 128 estaciones.** Optimización y ajuste a las paradas de transporte público. |
| [![Lámina X, la estación solar](docs/capturas/lamina_10.jpg)](https://javiersaguar.github.io/PIDS-Proyecto3/presentacion/#/10) | [![Lámina XI, cifras finales](docs/capturas/lamina_11.jpg)](https://javiersaguar.github.io/PIDS-Proyecto3/presentacion/#/11) |
| **Paneles en una, no en todas.** El sol de las 128 estaciones y el día de la estación autónoma. | **Lo que proponemos.** Movilidad, consumo, estaciones y lo que cuesta. |

Las capturas se regeneran con `.venv\Scripts\python docs\capturas\capturar.py`
(Chrome sin ventana; `--local` usa la web compilada en el puerto 4173).

## Resultados

![Red anterior de 159 estaciones frente a la recomendada de 128](resultados/figuras/movilidad/T28_ubicacion_mapa.png)

**La red.** Con los sitios finos y 375 m entre estaciones, 128 estaciones cubren el 84,4 % de
los viajes, más que las 159 de la primera versión (80 %), con el 6,2 % del área solapada en vez
del 20,7 %.

![Servicio según la flota con los 978 anclajes del diseño](resultados/figuras/movilidad/T34_curva_flota.png)

**La flota.** Con 400 patinetes y 100 traslados por noche se pasa del 95 % de los viajes
cubiertos; sin traslados no se llega al 85 % con ninguna flota.

![Producción y demanda mensual de la estación solar y batería mínima](resultados/figuras/estacion_recarga/T58_anual.png)

**La estación solar.** El panel produce cada mes más de lo que piden los patinetes, también
con un 40 % menos de sol; diciembre fija la batería (2 kWh útiles de los 3,6 del diseño).

## Documentación

| Documento | Contenido |
|---|---|
| [docs/datos.md](docs/datos.md) | Diccionario de datos y primer análisis de calidad |
| [docs/TAREAS.md](docs/TAREAS.md) | Lista de tareas con responsable y estado |
| [docs/conclusiones_eda.md](docs/conclusiones_eda.md) | Conclusiones de la exploración |
| [docs/auditoria_limpieza.md](docs/auditoria_limpieza.md) | Revisión de los viajes excluidos en la limpieza |
| [docs/estudio_ubicacion.md](docs/estudio_ubicacion.md) | Elección de la red de estaciones |
| [docs/comparacion_acogida.md](docs/comparacion_acogida.md) | Redes alternativas, dimensionado y cargadores |
| [memoria/](memoria/README.md) | Memoria y cómo compilarla |
| [presentacion/](presentacion/README.md) | Diapositivas, guion y demo |

## Cómo ejecutar

En un clon nuevo, prepara las entradas locales según
[datos/README.md](datos/README.md). Usa Python 3.12 desde la raíz del repositorio.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python ejecutar_todo.py
```

`ejecutar_todo.py` ejecuta los notebooks de análisis en orden, los guarda con sus
salidas y regenera las tablas, las figuras y los datos de la web. Para trabajar en un
notebook, ábrelo en VS Code o Jupyter con el kernel de `.venv`.

Si T21 indica que no encuentra la DLL de GDAL en Windows, añade la carpeta de
bibliotecas que incluye Pyogrio al `PATH` de esa terminal para retomar el análisis.

```powershell
$gdal = (Resolve-Path -LiteralPath .venv/Lib/site-packages/pyogrio.libs).Path
$env:Path = "$gdal;$env:Path"
.venv\Scripts\python ejecutar_todo.py --desde movilidad/T21_matrices_od_administrativas.ipynb
```

Todos los parámetros están en `config.yaml`. Los viajes limpios se cargan con
`from comun.datos import cargar_viajes`, que regenera
`datos/procesados/viajes_limpios.parquet` si falta o si cambian los parámetros de limpieza.

### Notebooks

Cada análisis es un notebook (`exploracion/T10_limpieza.ipynb`, …) con la misma estructura:

1. Título, objetivo y valor para el proyecto.
2. Por cada análisis: una celda de texto con el título, **qué queremos ver** y **por qué
   importa**; la celda de código; y una celda de texto con las **conclusiones**.
3. Una tabla final con las decisiones que salen del notebook.

Las tablas van a `resultados/tablas/`, las figuras a `resultados/figuras/` y los datos de
cada gráfica de la web a `frontend/public/datos/<fase>/` con `comun.web.exportar`.

### Web

La web está en `frontend/` (React, TypeScript, Vite y Plotly). Para verla en local:

```powershell
cd frontend
npm ci
npm run dev
```

Al hacer push a `main`, el flujo `.github/workflows/pages.yml` la compila y la publica
en GitHub Pages.

Con las dependencias disponibles, prepara la versión local para consultar
`#/estaciones` y `#/comparacion` sin acceso a Internet:

```powershell
npm --prefix frontend run build
npm --prefix frontend run preview -- --host 127.0.0.1
```

Abre la dirección local que muestra Vite. El build incluye los datos de febrero,
el inventario por tipo de día y la cartografía. Sin WebGL se pueden consultar
las coordenadas, las fichas y los viajes con los selectores y las tablas. Las
fotos externas se cargan al abrirlas.

El mapa 3D de la defensa está en `#/mapa` (deck.gl). Es un relato en seis capítulos
(demanda, red, jornada, energía, cierre de una estación y la estación a pie de calle) con el mapa base de `movilidad/T36_capas_mapa.ipynb` y los escenarios simulados de
`movilidad/estaciones_web.py` y `movilidad/demo_cierre.py` (`frontend/public/estaciones/`).
La vista de calle dibuja los edificios y árboles de OpenStreetMap a menos de 320 m de las
estaciones (`movilidad/edificios_web.py`, que guarda la descarga en `datos/externos/osm/` y
revisa si alguna estación cae dentro de un edificio, en
`resultados/tablas/movilidad/T28_ubicacion_edificios.csv`) y
una maqueta a escala de cada estación; cada anclaje lleva un piloto (verde con
patinete, blanco libre). Se llega desde el capítulo 6 o desde «Ver a pie de calle»
en la ficha de cualquier estación. Funciona sin conexión; para la
defensa se usa la compilación, que va más fluida que `npm run dev`. Teclas: ← → capítulos,
espacio reloj, H oculta el panel, T cambia de tema, P modo presentación y ? ayuda; `?tema=claro`
y `?sin-ayuda` en la URL. Guion: [presentacion/guion_demo.md](presentacion/guion_demo.md).

## Paquete de entrega

La entrega es este repositorio, con todo su historial. El documento
[entrega/enlaces.pdf](entrega/enlaces.pdf) reúne los enlaces al repositorio, la memoria, la
presentación y la web, y va como `G05-P3.pdf` en el ZIP que se sube a Moodle. Se compila desde `entrega/` con
`latexmk -pdf -auxdir=build enlaces.tex`.

Con la memoria, la presentación y el documento de enlaces compilados y guardados en la misma
revisión, ejecutar desde una copia Git del proyecto:

```powershell
.venv\Scripts\python empaquetar.py
```

El script lee una instantánea de `HEAD` y genera
`build/entrega/G05-P3.zip` con

| Fichero | Contenido |
|---|---|
| `G05-P3.pdf` | Documento de enlaces |
| `G05-P3_memoria.pdf` | Memoria |
| `G05-P3_presentacion.html` | Presentación, que se abre con doble clic y sin conexión |
| `G05-P3_code/` | Código, notebooks, documentación y fuentes de la memoria, la web y la presentación |

La carpeta de código no lleva las entradas locales, las tablas, las figuras ni los datos de la
web que generan los notebooks (`resultados/tablas/`, `resultados/figuras/` y `frontend/public/`),
ni el vídeo de la demo. Todo ello se consulta en el repositorio. Con ello el ZIP pasaría de los
20 MB por fichero que admite Moodle, y el script avisa si se supera ese límite. La copia de la presentación no lleva el vídeo de la demo
(31 MB): la lámina de la demo enseña entonces el mapa en vivo o, sin conexión, el plano de la
red. La presentación publicada sí lo lleva.

El número de grupo se lee de la configuración archivada.
`--destino <directorio>` permite guardar el ZIP en otra carpeta.

Ejecutar el comando sobre la revisión final cuando estén incorporados la memoria
y los resultados de recarga. Los PDF y la presentación de la revisión se copian tal como están.

Al repetir T26–T27, los límites de tiempo del optimizador pueden cambiar las
cotas y algunos emplazamientos de las redes alternativas. Para cotejar las
cifras publicadas, el repositorio conserva las tablas y las ubicaciones de la
revisión que produjo la memoria.

## Estructura

| Carpeta | Contenido |
|---|---|
| `datos/brutos/` | Datos de partida sin modificar |
| `datos/externos/` | Respuestas guardadas de fuentes externas |
| `datos/procesados/` | Datos limpios y derivados (generados por código) |
| `exploracion/` | Limpieza y exploración de los datos (fase 0) |
| `comun/` | Configuración, carga de viajes, distancias, estilo de figuras y exportación para la web |
| `movilidad/` | Matrices origen-destino, estaciones y flota (60 %) |
| `consumo/` | Consumo de la flota, por patinete y por estación (10 %) |
| `estacion_recarga/` | Demanda, paneles fotovoltaicos y baterías (20 %) |
| `resultados/` | Tablas y figuras generadas |
| `frontend/` | Web de resultados con gráficas interactivas (GitHub Pages) |
| `memoria/` | Memoria y conclusiones (10 %) |
| `presentacion/` | Presentación final |
| `docs/` | Documentación de trabajo |
| `entrega/` | Documento de enlaces de la entrega (`G05-P3.pdf` del ZIP) |
