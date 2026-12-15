# Datos del proyecto

## Qué contiene

- [brutos/](brutos/README.md), con el CSV original de viajes de Helbiz en Roma tal como se recibió.
- [externos/](externos/README.md), con las respuestas de las fuentes externas y la fuente, la fecha y los parámetros de cada consulta.
- [procesados/](procesados/README.md), con los viajes validados y las tablas derivadas que usan los análisis. Todo se genera con código a partir de los viajes de partida.

El diccionario de las columnas, la procedencia y las transformaciones de cada conjunto se describen en [docs/datos.md](../docs/datos.md).

## Preparar un clon

Si vas a actualizar una copia que todavía tiene las entradas versionadas,
guárdalas fuera del repositorio antes de actualizar y restáuralas con los pasos
de abajo.

1. Copia el CSV original de la asignatura a `datos/brutos/rome_u_journeys.csv`.
2. Recupera los ficheros de `datos/externos/` que enumera
   [entradas.sha256](entradas.sha256) desde una copia de trabajo del equipo o
   desde la carpeta de código de un ZIP de entrega. Conserva sus rutas.
3. Al generar el ZIP, el script comprueba esas huellas e indica si falta algún
   fichero.

Git conserva las guías, los metadatos de las fuentes y el manifiesto de huellas.
Las entradas y los derivados se guardan en local. Cuando se incorpore una nueva
fuente necesaria para reproducir la entrega, registra la ruta y la huella SHA-256
del archivo en el manifiesto y conserva su ficha de procedencia.
