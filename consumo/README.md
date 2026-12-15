# Consumo de los patinetes (10 %)

## Qué contiene

- La energía de cada viaje con el modelo base del enunciado (Modelo A), que multiplica la distancia recorrida en kilómetros por 13,5 Wh/km.
- Un modelo físico (Modelo B) contrastado con el anterior, con sus parámetros y los supuestos de velocidad, aceleración y pendiente que exige un CSV con solo el origen y el destino de cada viaje.
- La energía agregada por patinete, día, flota y estación. La de cada viaje se imputa a la estación de destino que asigna [movilidad/](../movilidad/README.md).
- Una tabla por viaje con el patinete, la hora de llegada, la estación de destino y la energía en Wh. Se genera en [datos/procesados/](../datos/procesados/README.md) y es la entrada de [estacion_recarga/](../estacion_recarga/README.md). Las tablas de consumo agregado y la comparación de los modelos están en [resultados/](../resultados/README.md).

El [Modelo A (T40)](modelo_a.py) genera [energía por viaje](../resultados/tablas/consumo/T40_energia_viaje.csv)
con 13,5 Wh por kilómetro de distancia registrada. Desde la raíz, ejecutar
`python consumo/modelo_a.py`. La tabla incluye el porcentaje de batería
nominal y marca los viajes que exceden una carga. Es la entrada de T35 y T39.

## T41–T45 y reproducción

- [T41–T43](T41_T43_modelo_b.ipynb) verifica T40, calcula la física por viaje,
  incorpora el archivo GLO-30 y calibra un único factor con los viajes de febrero.
- [T44–T45](T44_T45_agregados.ipynb) concilia observaciones y asignaciones,
  publica energía y potencia de reposición por estación y simula el estado
  de carga. Los perfiles de 15 y 60 minutos se guardan como CSV comprimidos.
  Las filas omitidas en el intervalo publicado corresponden a potencia cero.
- [Configuración de consumo](config.yaml) documenta los supuestos. La masa,
  la batería y el coeficiente de referencia proceden de la configuración común.

Ejecutar `python ejecutar_todo.py --desde consumo/T41_T43_modelo_b.ipynb`
cuando ya existan los derivados de T31 y T39. Los notebooks usan los externos
archivados. `python consumo/fuentes.py` permite actualizarlos explícitamente
a partir de GLO-30 y la consulta de Open-Meteo. El análisis verifica su huella.
La [entrada para recarga](../datos/procesados/README.md#entrega-de-consumo-a-recarga)
se regenera con T44. [Conclusiones](../docs/conclusiones_eda.md#cierre-de-consumo-t40t46)
