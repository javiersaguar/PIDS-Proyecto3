# PIDS · Proyecto 3: micro-movilidad eléctrica

Planificación y optimización de un sistema de patinetes eléctricos compartidos con
estaciones de recarga fotovoltaicas, a partir de los viajes de Helbiz en Roma
(febrero de 2021).

Grupo: Javier Saguar (líder del proyecto 3) y Alejandro Cuevas.

**Web de resultados:** https://javiersaguar.github.io/PIDS-Proyecto3/ — gráficas
interactivas de cada fase, con su explicación y las conclusiones que sacamos.

## Documentación

| Documento | Contenido |
|---|---|
| [docs/enunciado.md](docs/enunciado.md) | Resumen del enunciado, requisitos, especificaciones y entrega |
| [docs/datos.md](docs/datos.md) | Diccionario de datos y primer análisis de calidad |
| [docs/PLAN.md](docs/PLAN.md) | Plan del proyecto por fases, extras y calendario |
| [docs/TAREAS.md](docs/TAREAS.md) | Lista de tareas con responsable y estado |
| [docs/conclusiones_eda.md](docs/conclusiones_eda.md) | Conclusiones de la exploración |
| [docs/auditoria_limpieza.md](docs/auditoria_limpieza.md) | Revisión de los viajes excluidos en la limpieza |
| [docs/estudio_ubicacion.md](docs/estudio_ubicacion.md) | Elección de la red de estaciones |
| [docs/comparacion_acogida.md](docs/comparacion_acogida.md) | Redes alternativas, dimensionado y cargadores |
| [memoria/](memoria/README.md) | Memoria y cómo compilarla |
| [presentacion/](presentacion/README.md) | Diapositivas, guion de la demo y preguntas de la defensa |
| [AGENTS.md](AGENTS.md) | Normas del repositorio |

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

Con la memoria compilada y guardada en la misma revisión que el código, ejecutar
desde una copia Git del proyecto:

```powershell
.venv\Scripts\python empaquetar.py
```

El script lee una instantánea de `HEAD` y genera
`build/entrega/G05-P3.zip` con `G05-P3.pdf` y `G05-P3_code/` en la raíz.
El número de grupo se lee de la configuración archivada. El ZIP incluye el código,
las instrucciones y los resultados de esa revisión. Añade las entradas locales
tras validar sus huellas contra el manifiesto de esa revisión.
`--destino <directorio>` permite guardar el ZIP en otra carpeta.

Ejecutar el comando sobre la revisión final cuando estén incorporados la memoria
y los resultados de recarga. El PDF de la revisión se copia tal como está.
[Formato de entrega](docs/enunciado.md#entregable)

Al repetir T26–T27, los límites de tiempo del optimizador pueden cambiar las
cotas y algunos emplazamientos de las redes alternativas. Para cotejar las
cifras publicadas, el ZIP conserva las tablas y las ubicaciones de la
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
