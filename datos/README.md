# Datos del proyecto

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

## Qué hay que hacer

- Conservar los viajes de partida tal como se recibieron y generar los datos de trabajo a partir de ellos mediante código.
- Registrar la fuente, el periodo, las unidades y las transformaciones de cada conjunto de datos.
- Cuando se incorporen fuentes externas, guardar en `datos/externos/` los archivos o respuestas necesarios para repetir el análisis, junto con la fuente, la fecha y los parámetros de consulta.

## Qué debe incluir

- [brutos/](brutos/README.md) contiene el CSV original de viajes de Helbiz en Roma.
- [procesados/](procesados/README.md) recibe los viajes validados y las tablas derivadas que usan los análisis.
- Las fuentes externas previstas y el diccionario de las columnas se describen en [docs/datos.md](../docs/datos.md).
