# Tareas

Lista viva de lo que hay que ir haciendo. El detalle de cada fase está en
[PLAN.md](PLAN.md). Al empezar una tarea se pone el responsable y el estado; al
terminarla, el enlace al commit o a la PR.

Estados: `pendiente`, `en curso`, `revisión`, `hecha`. Tipo: `R` requisito del
enunciado, `E` extra.

Las fases 1 a 4 coinciden con los apartados del enunciado. La fase 0 deja los datos
limpios y fija los parámetros que usan las demás. Líder del proyecto 3: Javier Saguar.

## Bloques

Cada tarea pertenece a un bloque de trabajo. La web lee esta tabla y los estados de
las tablas de cada fase para enseñar el avance en la [página de inicio](https://javiersaguar.github.io/PIDS-Proyecto3/#/inicio/seguimiento).
El reparto y la revisión cruzada de cada bloque están en [PLAN.md, sección 10](PLAN.md#10-calendario-y-reparto).

| Bloque | Tareas | Responsable |
|---|---|---|
| Puesta en marcha y organización | T01–T09 | Javier (T05, los dos) |
| Fase 0 · Limpieza, recolocaciones, patrones temporales y tarifa | T10–T12, T18 | Javier |
| Fase 0 · Exploración espacial, recorridos, energía de referencia y meteorología | T13–T17 | Alejandro |
| Fase 0 · Cierre de la exploración | T19 | Los dos |
| Fase 1 · Matrices OD y zonificaciones | T20–T23 | Alejandro (T20) y Javier (T21–T23) |
| Fase 1 · Candidatos, localización y validación de la red | T24–T30 | Javier |
| Fase 1 · Asignación, inventario, rebalanceo y flota | T31–T34 | Alejandro (T31, T34) y Javier (T32, T33) |
| Fase 1 · Operación, incidencias y comparación de redes | T35–T39 | Javier (T36 con Alejandro) |
| Fase 2 · Consumo | T40–T46 | Javier |
| Fase 3 · Estación de recarga, PVWatts y balance | T50–T59 | Alejandro |
| Fase 4 · Conclusiones, memoria y entrega | T60–T66 | Los dos (T62, T64 y T65 Javier, T63 Alejandro) |
| Demo 3D | T70–T75 | Alejandro (T70, T71); Javier termina el bloque (02/12) |
| Experimentos integrados | T80–T82 | Javier |
| Revisión con los tutores · Red al 84 % con separación mínima | T83–T86 | Javier (T84 con Alejandro) |
| Comparación de criterios de acogida y del número de estaciones | T87–T93 | Javier |
| Estrategias de acogida, distancia a pie y carga en el mapa | T94–T100 | Javier |
| Soluciones finales de red y recarga | T101–T103 | Javier (revisión de recarga con Alejandro) |
| Carga compartida y fotovoltaica anual de la red | T104–T110 | Javier |

## Fase 0. Datos: puesta en marcha, limpieza y exploración (hasta el 23/11)

Detalle en [PLAN.md, sección 3](PLAN.md#3-datos-y-exploración). Cada tarea de exploración
responde a una pregunta y deja una tabla o figura que se cita en `docs/conclusiones_eda.md`.

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T01 | Entorno Python con dependencias fijadas | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a6cc17b7d749d21379e503a619b487a25fc2da83) |
| T02 | Paquete `comun/` (carga de viajes) y `config.yaml` con todos los parámetros | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a6cc17b7d749d21379e503a619b487a25fc2da83) |
| T03 | Script maestro que regenere resultados desde el CSV | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a6cc17b7d749d21379e503a619b487a25fc2da83) |
| T04 | `.gitignore` y carpeta `datos/externos/` | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a6cc17b7d749d21379e503a619b487a25fc2da83) |
| T05 | Elegir líder del proyecto 3 | R | Los dos | hecha | Javier Saguar |
| T06 | Documentar el trabajo y el contenido de cada carpeta | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/6d3792bed4354859f778948b0baaab96a7993a2b) |
| T07 | Ampliar el plan de análisis, simulación y demo 3D | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/bb6054ed01008b6fbb8b2d6d10854c597a06d5ca) |
| T08 | Análisis en notebooks: una celda por análisis, con objetivo antes y conclusiones después | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/3fb407a73b3cbbf773290c64d3bf06e34df2b9a4) |
| T09 | Web de resultados en GitHub Pages: gráficas interactivas, explicación y conclusiones por fase | E | Javier | hecha | [Web](https://javiersaguar.github.io/PIDS-Proyecto3/) · [Conclusiones](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase4) con comparación de redes, consumo, recarga, cierre y límites · [Exportador de cifras](../frontend/scripts/conclusiones.py) · [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/0e8ecce68a0ba4d9a3288a80734ddc9a42bb26b7) |
| T10 | Limpieza: `viajes_limpios.parquet`, marcas en `motivo`, umbrales justificados, excepción de viajes con paradas y tabla de embudo | R | Javier | hecha | [Limpieza publicada](https://github.com/javiersaguar/PIDS-Proyecto3/commit/81e54e25872b346e51243c4f6962adfdf5c89c14) · [Auditoría](auditoria_limpieza.md) con 229 viajes recuperables para demanda observada · [Revisión de los viajes de menos de 2 km/h](auditoria_limpieza.md#decisión-sobre-los-viajes-de-menos-de-2-kmh) con 20 viajes añadidos a la prueba de cobertura de la red fija |
| T11 | Solapes por patinete, recolocaciones del operador, viajes encadenados y concentración de las entregas | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/81e54e25872b346e51243c4f6962adfdf5c89c14) |
| T12 | Patrones temporales, viajes simultáneos y noche con toque de queda (DPCM 14/01/2021) | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/81e54e25872b346e51243c4f6962adfdf5c89c14) |
| T13 | Densidad de orígenes y destinos en H3, concentración de la demanda y oferta frente a demanda | R | Alejandro | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/604599cbc4a0aceb28ce65dc9ccbebab1cfaf571) · [Notebook](https://github.com/javiersaguar/PIDS-Proyecto3/commit/19ffdcb1bd5233d38151985db2b5918cb5909fe5) |
| T14 | Saldo neto orígenes − destinos por celda, franja y día | R | Alejandro | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/158a9b5ef0d22a86f4d21924d2c544381111e35b) · [Notebook](https://github.com/javiersaguar/PIDS-Proyecto3/commit/19ffdcb1bd5233d38151985db2b5918cb5909fe5) |
| T15 | Recorridos: distancia, duración, velocidad, rodeo y radios de acceso | R | Alejandro | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/3b8f594b3f47a6516ec7ab12da9af5ae1a3ba174) · [Notebook](https://github.com/javiersaguar/PIDS-Proyecto3/commit/19ffdcb1bd5233d38151985db2b5918cb5909fe5) |
| T16 | Kilómetros y energía de referencia por patinete y día, con contraste en llano con el modelo físico | R | Alejandro | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/dbb1b7911b64e8a4b35a72d83bf8bbde93495cd7) · [Notebook](https://github.com/javiersaguar/PIDS-Proyecto3/commit/19ffdcb1bd5233d38151985db2b5918cb5909fe5) |
| T17 | Meteorología frente a demanda, días anómalos y comprobación de la hora local | E | Alejandro | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/aba574d0bcaf45023cb66aaa73f23ed4b0b08dec) · [Notebook](https://github.com/javiersaguar/PIDS-Proyecto3/commit/19ffdcb1bd5233d38151985db2b5918cb5909fe5) |
| T18 | Modelo de tarifa e ingresos | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/af9efdc77e0f7c3f07e3f5cdb1d7d45626d65070) · [Notebook](../exploracion/T18_tarifa_ingresos.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase0/t18) · [Auditoría de alquileres largos](auditoria_limpieza.md#qué-cambia-si-el-objetivo-es-económico) con 30 candidatos de impacto económico y contraste de ocupación |
| T19 | Conclusiones de la exploración (`docs/conclusiones_eda.md`) y seguimiento del 23/11 | R | Los dos | hecha | [Conclusiones](conclusiones_eda.md#t19-cierre-de-la-exploración) · [Cierre inicial](https://github.com/javiersaguar/PIDS-Proyecto3/commit/af9efdc77e0f7c3f07e3f5cdb1d7d45626d65070) · [Parte de Alejandro](https://github.com/javiersaguar/PIDS-Proyecto3/commit/582fcba0ad9bd11fe2898c06c4ce125d093c77e8) · [Contraste de Javier](conclusiones_eda.md#contraste-de-javier-sobre-t13t17) · [Contraste de T10–T12 y T18](conclusiones_eda.md#contraste-sobre-t10t12-y-t18) |

## Fase 1. Movilidad (60 %)

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T20 | Matrices O-D en rejilla H3 y estabilidad de los pares entre periodos | R | Alejandro | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/2086566aff82beb1c2812f94f73c90a4f43f08cc) · [Notebook](https://github.com/javiersaguar/PIDS-Proyecto3/commit/19ffdcb1bd5233d38151985db2b5918cb5909fe5) |
| T21 | Matrices O-D por zonas administrativas | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/c7b3d4065c8c24026abfe129cdc68223b95a1c39) · [Notebook](../movilidad/T21_matrices_od_administrativas.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t21) |
| T22 | Matrices por franja horaria y laborable/fin de semana | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/7a0b270582a792ba146f5bbacc253f9ea56a7a97) · [Notebook](../movilidad/T22_matrices_od_temporales.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t22) |
| T23 | Indicadores O-D y mapa de líneas de deseo | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/7a0b270582a792ba146f5bbacc253f9ea56a7a97) · [Notebook](../movilidad/T23_indicadores_lineas_deseo.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t23) |
| T24 | Candidatos a estación | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/af9efdc77e0f7c3f07e3f5cdb1d7d45626d65070) · [Notebook](../movilidad/T24_candidatos_estacion.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t24) |
| T25 | Línea base K-medoids / K-means con barrido de k | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/af9efdc77e0f7c3f07e3f5cdb1d7d45626d65070) · [Notebook](../movilidad/T25_linea_base_localizacion.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t25) |
| T26 | Cobertura de conjuntos (LSCP) con MILP | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a50f5c10973500672af81a928b8ffd495c1fd233) · [Notebook](../movilidad/T26_cobertura_parcial.ipynb) · [Resultados](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t26) · [Curva a 300 m, febrero completo](../resultados/tablas/movilidad/T26_curva_codo_r300.csv) |
| T27 | p-mediana y cobertura máxima de viajes completos con ambos extremos cubiertos | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a50f5c10973500672af81a928b8ffd495c1fd233) · [Notebook](../movilidad/T27_pmediana_mclp.ipynb) · [Resultados](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t27) |
| T28 | Frente de Pareto y elección de la red | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a50f5c10973500672af81a928b8ffd495c1fd233) · [Notebook](../movilidad/T28_pareto_eleccion.ipynb) · [Resultados](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t28) |
| T29 | Contrastar la cobertura geométrica con rutas a pie en dos sectores con barreras | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a50f5c10973500672af81a928b8ffd495c1fd233) · [Notebook](../movilidad/T29_rutas_peatonales.ipynb) · [Resultados](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t29) |
| T30 | Validación temporal (semanas 1–3 frente a 4) y robustez a viajes encadenados y entregas del operador | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/a50f5c10973500672af81a928b8ffd495c1fd233) · [Notebook](../movilidad/T30_validacion_temporal.ipynb) · [Resultados](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t30) |
| T31 | Asignación de viajes a estaciones y matriz estación → estación | R | Alejandro | hecha | [Notebook](../movilidad/T31_asignacion_estaciones.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t31) (sumas revisadas por Javier) |
| T32 | Simulación de inventario: stock inicial y anclajes por estación | R | Javier | hecha | [Notebook](../movilidad/T32_inventario.ipynb) · [Pruebas](../movilidad/test_inventario.py) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t32) |
| T33 | Rebalanceo nocturno con 0, 100 y 220 movimientos, km y déficit residual | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/bec59b007fd947783db0975e6f38db245fbbef33) · [Notebook](../movilidad/T33_T39_cierre.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t33) |
| T34 | Curva flota frente a nivel de servicio e indicadores de uso | R | Alejandro | hecha | [Notebook](../movilidad/T34_curva_flota.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t34) (flota adoptada: 400; T32 la reparte entre estaciones) |
| T35 | Simulación con estado de carga (movilidad + consumo) | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/bec59b007fd947783db0975e6f38db245fbbef33) · [Notebook](../movilidad/T33_T39_cierre.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t35) |
| T36 | Capas de cobertura y flujos OD para el mapa de la demo | E | Alejandro y Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/bec59b007fd947783db0975e6f38db245fbbef33) · [Notebook](../movilidad/T33_T39_cierre.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t36) · [Capas de referencia](../movilidad/T36_capas_mapa.ipynb) |
| T37 | Medir acceso en las zonas peor cubiertas y comparar una red alternativa | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/bec59b007fd947783db0975e6f38db245fbbef33) · [Notebook](../movilidad/T33_T39_cierre.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t37) |
| T38 | Comparar la red habitual y una redundante en cinco cierres críticos con derivación de viajes | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/bec59b007fd947783db0975e6f38db245fbbef33) · [Notebook](../movilidad/T33_T39_cierre.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t38) |
| T39 | Comparar redes finalistas con indicadores de movilidad y recarga | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/bec59b007fd947783db0975e6f38db245fbbef33) · [Notebook](../movilidad/T33_T39_cierre.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t39) |

## Fase 2. Consumo (10 %)

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T40 | Modelo A: 13,5 Wh/km por viaje | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/bec59b007fd947783db0975e6f38db245fbbef33) · [Modelo A](../consumo/modelo_a.py) · [Tabla por viaje](../resultados/tablas/consumo/T40_energia_viaje.csv) · [Control T40](../consumo/test_consumo.py) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase2/t40) |
| T41 | Modelo B físico con parámetros referenciados | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/345db580e817a67f9065f7353a40c64cc774544e) · [Notebook](../consumo/T41_T43_modelo_b.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase2/t41) |
| T42 | Desnivel origen-destino con modelo de elevaciones | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/345db580e817a67f9065f7353a40c64cc774544e) · [Notebook](../consumo/T41_T43_modelo_b.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase2/t42) |
| T43 | Calibración del modelo B frente a 13,5 Wh/km | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/345db580e817a67f9065f7353a40c64cc774544e) · [Notebook](../consumo/T41_T43_modelo_b.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase2/t43) |
| T44 | Consumo por viaje, patinete, flota y estación | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/b6087f159facf80c7d68344a515e49c3e7156ed0) · [Notebook](../consumo/T44_T45_agregados.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase2/t44) |
| T45 | Estado de carga por patinete a lo largo del mes | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/b6087f159facf80c7d68344a515e49c3e7156ed0) · [Notebook](../consumo/T44_T45_agregados.ipynb) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase2/t45) |
| T46 | Sensibilidad (tornado) | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/02ff1fcde027b98b98b5d535f22ab786c77d9b3a) · [Notebook](../consumo/T46_sensibilidad.ipynb) · [Tornado](../resultados/tablas/consumo/T46_tornado.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase2/t46) |

## Fase 3. Estación de recarga (20 %)

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T50 | Curvas de potencia y energía de todas las estaciones | R | Alejandro | hecha | [Notebook](../estacion_recarga/T50_demanda_estaciones.ipynb) · [Pruebas](../estacion_recarga/test_demanda.py) · [Por estación](../resultados/tablas/estacion_recarga/T50_estaciones.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t50) · Candidata por demanda 8b1e8050cd2bfff y candidata por pico 8b1e8052a6b4fff con la red de 128 estaciones · Revisada por Javier el 01/12: pruebas, cuadre con T44 (578,1 kWh AC = energía de T44 / 0,90) y notebook sin errores. Rendimiento del cargador contrastado con Apostolaki-Iosifidou et al. (2017): pérdidas medidas del 12–36 %, así que 0,90 es optimista y 0,85 entra en la sensibilidad. Umbral de 10° justificado con PVWatts: el 1,3 % de la producción de febrero llega con el sol más bajo (T61) · 01/12: las dos fuentes pendientes quedan en la configuración (Apostolaki-Iosifidou y otros, 2017, para el cargador; el 1,3 % de producción bajo 10° con PVWatts, T61) |
| T51 | Comparar tres emplazamientos por acceso, superficie y sombra y elegir una estación | R | Alejandro | hecha | [Notebook](../estacion_recarga/T51_emplazamientos.ipynb) · [Pruebas](../estacion_recarga/test_emplazamiento.py) · [Comparación](../resultados/tablas/estacion_recarga/T51_emplazamientos.csv) · [Ficha](../resultados/tablas/estacion_recarga/T51_ficha.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t51) · Emplazamiento de diseño 8b1e8052a6b4fff (Via del Colosseo, red de 128 estaciones). Recalculado con la API de OSM y comprobación del rectángulo íntegro. Pierde un 1,55 % de directa de cielo despejado en febrero. Pendiente de comprobación física |
| T52 | Producción FV con PVWatts (API, guardada) | R | Alejandro | hecha | [Notebook](../estacion_recarga/T52_produccion_pvwatts.ipynb) · [Pruebas](../estacion_recarga/test_solar.py) · [Serie de febrero](../resultados/tablas/estacion_recarga/T52_produccion_hora.csv) · [Resumen](../resultados/tablas/estacion_recarga/T52_resumen.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t52) · PVWatts v8 (NSRDB Meteosat TMY 2022), módulo Trina TSM-NEG9RH.25 de 445 W, sur a 37°: 86,4 kWh/kWp en febrero y 1 383 al año; 672 horas en hora de Roma, centradas a 1,7 min del mediodía solar. La disposición preliminar orientada admite 4 módulos (1,78 kWp). Serie meteorológica de referencia sin ajuste horario por edificios |
| T53 | Contraste con PVGIS de febrero de 2021 y pvlib | E | Alejandro | hecha | [Notebook](../estacion_recarga/T53_contraste_solar.ipynb) · [Contraste](../resultados/tablas/estacion_recarga/T53_contraste.csv) · [Fuentes y horarios](../resultados/tablas/estacion_recarga/T53_fuentes.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t53) · PVGIS SARAH-3: 105,3 kWh/kWp en febrero de 2021 y 100,9 de media 2005–2023; pvlib con el clima de PVWatts, +1,4 %. PVWatts queda un 14 % por debajo de la media de PVGIS en febrero. Comparación de series publicadas; pendiente de repetir con las fuentes archivadas |
| T54 | Balance horario FV + batería + red | R | Alejandro | hecha | [Notebook](../estacion_recarga/T54_balance.ipynb) · [Pruebas](../estacion_recarga/test_balance.py) · [Serie horaria](../resultados/tablas/estacion_recarga/T54_hora.csv) · [Casos](../resultados/tablas/estacion_recarga/T54_casos.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t54) · Balance AC por horas con B' = B + η·E_in − E_out/η, límites de potencia y capacidad; cierra en las 672 horas y en los cuatro casos del plan. Un módulo sin batería: 40 % de horas activas autónomas; con 4 kWh, 100 % y 0 kWh de red. Capacidad útil (90 %) y rendimiento (90 %) de la batería, hipótesis sin ficha del fabricante |
| T55 | Comparar paneles y 0, 4, 8 y 12 kWh de batería con producción de referencia y baja | R | Alejandro | hecha | [Notebook](../estacion_recarga/T55_disenos.ipynb) · [Diseños](../resultados/tablas/estacion_recarga/T55_disenos.csv) · [Elección](../resultados/tablas/estacion_recarga/T55_eleccion.csv) · [Ficha](../resultados/tablas/estacion_recarga/T55_ficha_diseno.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t55) · Un módulo de 445 W y la batería de 4 kWh (3,6 útiles, 4 kW) cumplen el 90, el 95 y el 100 % de horas activas autónomas con un 40 % menos de sol: coste marginal nulo. Sin batería no se pasa del 50 % ni con los 4 módulos que caben en la marquesina (T52). Bastan 1–1,5 kWh útiles; la serie de PVWatts del diseño confirma el escalado lineal |
| T56 | Comparar carga inmediata y solar con reserva de patinetes listos y conciliar la carga final | E | Alejandro | hecha | [Notebook](../estacion_recarga/T56_carga_solar.ipynb) · [Pruebas](../estacion_recarga/test_carga_solar.py) · [Políticas](../resultados/tablas/estacion_recarga/T56_politicas.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t56) · Nueva política `sol_reserva` en `movilidad/bateria.py` (parámetros nuevos; T45 y las demás políticas dan exactamente lo mismo). Con sol y reserva de 2 patinetes listos: 0 viajes perdidos por batería (1 solo con sol), 8,9 kWh pendientes al cierre (0,14 inmediata). En la estación, con 1 módulo y sin batería, la autonomía sube del 42 al 67 %; con 4 kWh, 100 % en las tres. Sin paneles, el pico de la red pasa de 3,5 a 9,2 kW |
| T57 | Previsión de demanda horaria | E | Alejandro | hecha | [Notebook](../estacion_recarga/T57_prevision.ipynb) · [Pruebas](../estacion_recarga/test_prevision.py) · [Métricas](../resultados/tablas/estacion_recarga/T57_metricas.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t57) · Medias por tipo de día y franja u hora, entrenadas con el 1–21 de febrero y validadas con el 22–28. Red: tipo de día × hora con nivel reciente, MASE 0,73 (semana anterior 0,94). Estación: tipo de día × franja, MASE 0,78. La semana reservada pidió más energía: las medias se quedan un 16 % cortas en la red · 01/12, Javier: añade a la memoria el párrafo de T57 (MASE de la red y de la estación), que faltaba |
| T58 | Extrapolación anual | E | Alejandro | hecha | [Notebook](../estacion_recarga/T58_anual.ipynb) · [Por mes](../resultados/tablas/estacion_recarga/T58_mensual.csv) · [Resumen](../resultados/tablas/estacion_recarga/T58_resumen.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t58) · Año típico de PVWatts y demanda que repite los días de febrero; estacionalidad como escenario (plana y verano +50 %), sin fuente publicada. Con el diseño ningún mes deja de ser autónomo, ni con un 40 % menos de sol; 0 kWh de red al año. Diciembre pide 2,5 kWh útiles de los 3,6 del diseño |
| T59 | Valoración económica y CO₂ | E | Alejandro | hecha | [Notebook](../estacion_recarga/T59_coste_co2.ipynb) · [Pruebas](../estacion_recarga/test_costes.py) · [Opciones](../resultados/tablas/estacion_recarga/T59_opciones.csv) · [Partidas](../resultados/tablas/estacion_recarga/T59_partidas.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t59) · Inversión de 5 649 € (80 % la batería) y 126 €/año de operación (NREL/NLR ATB 2024, cambio del BCE); 466 €/año en total. Cargar de la red cuesta 37 €/año (Eurostat, Italia 2021, 0,272 €/kWh sin IVA) y emite 35 kg de CO₂ (ISPRA 413/2025, 259 g/kWh): 12 € por kg evitado. La autonomía solo se justifica si evita una acometida · Revisada por Javier el 01/12: los precios del ATB 2024 están en las páginas de NREL y los ficheros de Eurostat y del BCE coinciden con los de las fichas (SHA-256) |

## Fase 4. Conclusiones y entrega (10 %)

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T60 | Probar el diseño con días difíciles, demanda punta adicional y producción solar baja | E | Alejandro | hecha | [Notebook](../estacion_recarga/T60_estres.ipynb) · [Año](../resultados/tablas/estacion_recarga/T60_anual.csv) · [Alternativas](../resultados/tablas/estacion_recarga/T60_alternativas.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t60) · Aislado de la red, el diseño sirve todo febrero y todo el año típico con +25 % de demanda o −40 % de sol. Con las dos a la vez falla el 7 de diciembre (80 % de horas, 0,1 kWh sin servir en el año) tras la racha casi sin sol del 3 al 5. Un segundo módulo o la batería de 8 kWh lo resuelven. Responsable de la parte de estación; el estrés de movilidad es de T30 |
| T61 | Conclusiones y limitaciones | R | Alejandro | hecha | [Notebook](../estacion_recarga/T61_conclusiones.ipynb) · [Cifras](../resultados/tablas/estacion_recarga/T61_cifras.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase3/t61) · Conclusiones de la fase 3 leídas de las tablas de T50–T60, limitaciones e hipótesis sin fuente y comprobaciones pendientes (visita al sitio, ficha de la batería, coste de la acometida, datos de otros meses) · 01/12, Javier: la respuesta de T61 sustituye al pendiente de la memoria en Conclusiones |
| T62 | Memoria `G05-P3.pdf` (LaTeX en `memoria/`) | R | Javier | hecha | [Memoria](../memoria/G05-P3.pdf) · Recarga, conclusiones, rediseño peatonal, stock por tipo de día y metas alternativas de cobertura integrados. PDF revisado de 30 páginas, con tres índices separados y compilación sin avisos |
| T63 | Presentación en HTML | R | Alejandro | hecha | [14 láminas en HTML](../presentacion/presentacion.html), con la vista a pie de calle en la X, la demo 3D en la XIII y las conclusiones en la XIV · [Versión en GitHub Pages](https://javiersaguar.github.io/PIDS-Proyecto3/presentacion/) · [Guion](../presentacion/guion.md) |
| T64 | Reproducción en limpio | R | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/01e28fd3a20d38fa3ee1221336b7b4d8e7c7df50) · [Instrucciones](../README.md#cómo-ejecutar) |
| T65 | Script de empaquetado `G05-P3.zip` | R | Javier | hecha | [Script](../empaquetar.py) · [Instrucciones](../README.md#paquete-de-entrega) · [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/418f97dc7dfeef60c8ef78787c158519985592ae) |
| T66 | Ensayo de la defensa | R | Javier | en curso | [Preguntas probables](../presentacion/preguntas_defensa.md) con respuesta corta y la tabla que la respalda. Faltan los ensayos con tiempo (14–16/12) |

## Demo 3D para la defensa

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T70 | Definir el esquema y exportar los escenarios y series desde Python | E | Alejandro | hecha | `manifest.json` y `networks/` del plan en `frontend/public/demo/`. Javier (02/12) cierra la tarea: los escenarios simulados salen de `movilidad/estaciones_web.py` a `frontend/public/estaciones/escenarios/` y los del cierre, de `movilidad/demo_cierre.py` |
| T71 | Integrar el mapa inclinado, el reloj y la ficha de estación con T36 y T70 | E | Alejandro | hecha | Web, `#/mapa`. Javier lo reduce a lo esencial (indicación de los profesores): cuatro capítulos (demanda, red con los criterios de T87–T93, jornada con la demanda real y energía) sobre la red de 128 estaciones, con la ficha de la vista de estaciones (foto, coordenadas y batería de cada patinete). T97 y T98 (Javier) añaden controles de escenario (criterio, objetivo, distancia, carga y flota), un quinto capítulo de comparación, estelas, histograma en la barra de tiempo, ayuda y modo presentación, y quitan la carga aparte de `t92_estaciones_*.json`: todas las redes salen ahora de `estaciones/escenarios/` · Javier (02/12) añade el sexto capítulo, el cierre (T73), y la ficha de la estación de la fase 3 (T72), y corrige el rótulo de esa estación (marcaba la de más energía de T50, no la elegida en T51) |
| T72 | Crear la maqueta 3D de la estación con anclajes, paneles, batería y balance horario | E | Javier | hecha | Ficha esquemática (SVG, sin modelo 3D) de Via del Colosseo en el capítulo Energía de `#/mapa`: módulo, batería con su nivel, anclajes y balance por horas del día elegido (T54), al compás del reloj; pulsar una hora mueve el reloj. [Código](../frontend/src/mapa/FichaFase3.tsx). Alejandro (03/12) añade la maqueta 3D: capítulo Calle de `#/mapa` con los edificios y árboles de OSM a su altura alrededor de cada estación, la marquesina, los anclajes y los patinetes a escala, y en Via del Colosseo el módulo inclinado y la batería; se llega también desde la ficha de cualquier estación. Con esos edificios se revisan las 128 estaciones: 20 caían dentro de un edificio antes del ajuste de T86 y 3 después (Termini, bajo una marquesina; Corso del Rinascimento, 40 y Via del Corso, 232, por revisar a mano). Lámina «A pie de calle» en la presentación; la lámina de la demo enumera las seis vistas del mapa y la pregunta de cada una, y la memoria recoge las vistas (Cómo leer esta memoria) y la comprobación de calle (Emplazamiento accesible). [Exportador](../movilidad/edificios_web.py) · [Revisión](../resultados/tablas/movilidad/T28_ubicacion_edificios.csv) · [Código](../frontend/src/mapa/calle.ts) |
| T73 | Mostrar operación normal, cierre y red mejorada con el mismo cierre y cotejar los indicadores | E | Javier | hecha | Capítulo Cierre de `#/mapa`: el cierre crítico de T38 (E062, 27/02, 16–20 h) en la red habitual y la redundante, abierta o cerrada. `movilidad/demo_cierre.py` reproduce las cifras de T38 (19 perdidos en la franja, 18 en el mes frente a 17 con la redundante) y la referencia r300-recta. [Tabla](../resultados/tablas/movilidad/T73_cierre.csv) |
| T74 | Probar teclado, legibilidad, rendimiento, versión sin red y vista sin WebGL en `#/estaciones` y `#/comparacion` | E | Javier | hecha | Foco visible, selectores para estaciones y viajes, tablas navegables, carga bajo demanda de gráfica, cartografía de comparación y fotos. Chrome en escritorio y móvil con las conexiones externas bloqueadas, con y sin WebGL. [Ejecución local](../README.md#web). Javier (02/12) audita `#/mapa`: ningún control sin nombre accesible, las flechas mueven el mapa con el foco en él, sin conexiones externas al cargar (fotos bajo demanda) y aviso con enlace a `#/estaciones` sin WebGL. Rendimiento: en la compilación, ~25 ms por paso del reloj; en `npm run dev`, ~200 ms, así que la demo usa `npm run build` y `preview` |
| T75 | Ensayar el guion de tres minutos y preparar el vídeo de respaldo | E | Javier | en curso | [Guion](../presentacion/guion_demo.md) por capítulos con tiempos, preparación sin conexión, plan B y planos del vídeo. Faltan el ensayo cronometrado y la grabación |

## Experimentos integrados

Las doce mejoras acordadas, sus dependencias y los criterios de cierre están en [PLAN.md, sección 7](PLAN.md#7-experimentos-integrados).

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T80 | Redistribuir diez anclajes con flota y capacidad total fijas y medir viajes recuperados | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/01e28fd3a20d38fa3ee1221336b7b4d8e7c7df50) · [Notebook](../movilidad/T80_T81_capacidad.ipynb) · [Resultados](../resultados/tablas/movilidad/T80_anclajes.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t80) |
| T81 | Simular el despliegue en dos etapas con ampliación modular por saturación | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/01e28fd3a20d38fa3ee1221336b7b4d8e7c7df50) · [Notebook](../movilidad/T80_T81_capacidad.ipynb) · [Etapas](../resultados/tablas/movilidad/T81_etapas.csv) · [Web](https://javiersaguar.github.io/PIDS-Proyecto3/#/fase1/t80) |
| T82 | Incorporar al plan las doce mejoras acordadas | E | Javier | hecha | [Commit](https://github.com/javiersaguar/PIDS-Proyecto3/commit/e394d6286eebefa7b77ce32c1e5faf5a4a4276c7) |

## Revisión con los tutores

Los tutores pidieron quitar el solape entre estaciones, fijar el objetivo de cobertura con
un criterio publicado y no apartar una semana de reserva. El objetivo del 84 % sale de la
norma de acceso de la TTC ([objetivo_cobertura.md](objetivo_cobertura.md)). El estudio, la
decisión y la migración están en [estudio_ubicacion.md](estudio_ubicacion.md).

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T83 | Ubicar la red al 84 % con menos solape: separación mínima, candidatos finos, ubicación exacta y patinetes por estación | E | Javier | hecha | [Estudio](estudio_ubicacion.md) · [Objetivo con la norma de la TTC](objetivo_cobertura.md) · [Script](../movilidad/ubicacion.py) · Red de 128 estaciones, 375 m de separación, regla `recuento` |
| T84 | Llevar la red nueva a T24–T50, la web, la memoria y la presentación, con febrero completo y sin semana reservada | E | Javier y Alejandro | revisión | [Comprobación de la migración](estudio_ubicacion.md#comprobación-de-t84) · Muestra, estaciones y traspaso a recarga conciliados. Pendiente el visto bueno de Alejandro en T13–T17, T20, T31, T34 y T50 |
| T85 | Patinetes por estación según el tipo de día (laborable y fin de semana): stock de cada tipo, anclajes únicos, una sola flota y rebalanceo al cambiar de tipo | E | Javier | hecha | [Estudio](estudio_ubicacion.md#8-t85-stock-por-tipo-de-día) · [Comparación mensual](../resultados/tablas/movilidad/T85_comparacion.csv) · [Stock por estación](../resultados/tablas/movilidad/T85_estaciones.csv) · [Transiciones](../resultados/tablas/movilidad/T85_rebalanceo.csv) |
| T86 | Mover cada estación a un sitio accesible a pie y hacia paradas de transporte (OSM y GTFS) y vista web de estaciones con dirección, foto y simulación por horas de patinetes y batería | E | Javier | hecha | [Ajuste accesible](estudio_ubicacion.md#5-ajuste-a-sitios-accesibles) · [Comparación antes y después](../resultados/tablas/movilidad/T28_ubicacion_accesible_resumen.csv) · [Vista](https://javiersaguar.github.io/PIDS-Proyecto3/#/estaciones) · Cotejadas 128 ubicaciones y paradas, 122 direcciones, 98 referencias fotográficas y 28 días de simulación. La inspección física queda como trabajo futuro |

## Comparación de criterios de acogida y del número de estaciones

Todo el trabajo hecho con el criterio de 300 m (red, ubicación accesible, dimensionado,
consumo, demanda de recarga, web y memoria) se repite con otros tres criterios para
compararlos. El de 300 m se queda como referencia. Un viaje se acoge:

- **400 m**: si hay estación a menos de 400 m de su origen y de su destino;
- **500 m**: si hay estación a menos de 500 m de su origen y de su destino;
- **2,5 veces el trayecto**: si el recorrido pasando por estaciones (a pie hasta la de
  salida, en patinete hasta la de llegada y a pie hasta el destino) mide menos de 2,5 veces
  la distancia del viaje observado.

Además se barre el número de estaciones para ver cómo cambian los viajes cubiertos y
atendidos, los patinetes y los anclajes. Los resultados de cada criterio se guardan aparte
(sufijo del criterio en tablas, figuras y datos de la web) para no pisar los de 300 m.

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T87 | Fijar los tres criterios (400 m, 500 m y 2,5 veces el trayecto) como escenarios en `movilidad/criterios.yaml` (el `config.yaml` raíz solo se toca de acuerdo con Alejandro), con una fuente publicada para cada umbral o la justificación de usarlo solo como comparación, y la misma medida a pie (`factor_rodeo`) que T29 | E | Javier | hecha | [Parámetros](../movilidad/criterios.yaml) · [Definición y criterio por pares](comparacion_acogida.md#t87-definición) |
| T88 | Repetir la red por criterio (T24–T30, T83 y T86): candidatos, cobertura, separación mínima, número de estaciones para el objetivo, ubicación exacta y ajuste a sitios accesibles | E | Javier | hecha | [Redes de diseño](comparacion_acogida.md#t88-redes-de-diseño) |
| T89 | Repetir el dimensionado por criterio (T31–T39 y T80–T81): viajes atendidos y perdidos por motivo, flota, anclajes, stock inicial y rebalanceo | E | Javier | hecha | [Capacidad y operación](comparacion_acogida.md#t89-capacidad-y-operación) |
| T90 | Repetir consumo y recarga por criterio (T44, T45 y T50): energía y pico por estación, batería mínima y estación elegida | E | Javier | hecha | [Consumo y recarga](comparacion_acogida.md#t90-consumo-y-recarga) |
| T91 | Barrer el número de estaciones (de 60 a 200, cada 10, más la red elegida) con cada criterio: viajes cubiertos y atendidos, patinetes, anclajes y kWh al día; tabla y curvas | E | Javier | hecha | [Método y resultados](comparacion_acogida.md#t91-barrido-del-número-de-estaciones) · [Curvas](../resultados/figuras/movilidad/T91_comparacion.pdf) |
| T92 | Web: elegir criterio y número de estaciones en `#/estaciones` y una página de comparación con las curvas de T91, todo exportado desde Python | E | Javier | hecha | [Estudio y vistas](comparacion_acogida.md#t92-web) |
| T93 | Memoria, presentación y conclusiones: tabla comparativa de los cuatro criterios, efecto del número de estaciones y criterio recomendado | E | Javier | hecha | [Recomendación](comparacion_acogida.md#t93-recomendación) · [Memoria](../memoria/G05-P3.pdf) · [Presentación](../presentacion/presentacion.html) |

## Estrategias de acogida, distancia a pie y carga en el mapa

Cada criterio se enseña con dos objetivos: *ahorrar* (la red de T88 con el 84 % de viajes
cubiertos) y *acoger más* (las mismas 128 estaciones que la referencia, diseñadas para el
criterio). La distancia de acceso se puede medir en recta o andando por las calles. Se añaden
estrategias de carga y flotas menores, y la interfaz del mapa se rehace. Detalle en
[PLAN.md](PLAN.md#estrategias-de-acogida-distancia-a-pie-y-carga-en-el-mapa-t94t99).

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T94 | Distancia a pie por las calles de OpenStreetMap de cada extremo de viaje a las estaciones de todas las redes, en toda Roma, validada con T29 en Tíber y Termini | E | Javier | hecha | [Distancias a pie](../movilidad/distancias_a_pie.py) · [Resumen](../resultados/tablas/movilidad/T94_resumen.csv) · [Validación con T29](../resultados/tablas/movilidad/T94_validacion_t29.csv) |
| T95 | Redes de 128 estaciones para 400 m, 500 m y 2,5 veces (ubicación accesible, dimensionado y baterías), escenarios criterio × objetivo × distancia simulados y exportados a la web, y cifra de la red actual aceptando con cada regla | E | Javier | hecha | [Exportador](../movilidad/estaciones_web.py) · [Escenarios](../resultados/tablas/movilidad/T95_escenarios.csv) · [Red actual](../resultados/tablas/movilidad/T95_red_actual.csv) · [Resultados](comparacion_acogida.md#t94t98-acceso-a-pie-carga-y-escenarios-en-el-mapa) |
| T96 | Estrategias de carga (un cargador por anclaje, cada 2 o cada 4 anclajes, por debajo del 80 % y en horas de sol) y flotas de 350 y 300 patinetes: pico, energía fuera de horas solares, batería mínima y viajes perdidos | E | Javier | hecha | [Políticas de carga](../movilidad/bateria.py) · [Pruebas](../movilidad/test_inventario.py) · [Resultados](comparacion_acogida.md#t94t98-acceso-a-pie-carga-y-escenarios-en-el-mapa) |
| T97 | Controles de criterio, objetivo, distancia, carga y flota en `#/mapa` manteniendo día y hora, con diferencias frente a la referencia y comparación con las curvas de T91 | E | Javier | hecha | Web, `#/mapa` · [Controles](../frontend/src/mapa/Estrategia.tsx) |
| T98 | Interfaz del mapa 3D: componentes accesibles, cifras animadas, barra de tiempo con el histograma del día, viajes con estela, ayuda y modo presentación | E | Javier | hecha | Web, `#/mapa` · [Mapa 3D](../frontend/src/mapa/Mapa3D.tsx) |
| T99 | Rediseñar la red midiendo el acceso andando (candidatos, cobertura, separación y ubicación con distancias a pie) en lugar de en recta | E | Javier | hecha | [Método y resultados](comparacion_acogida.md#t99-rediseño-con-rutas-a-pie) · [Comparación](../resultados/tablas/movilidad/T99_comparacion.csv) · [Coordenadas](../resultados/tablas/movilidad/T99_estaciones.csv) · [Gráfica](../resultados/figuras/movilidad/T99_cobertura_peatonal.pdf) · Vista de comparación web y memoria |
| T100 | Dimensionar y simular la red peatonal de 102 estaciones y compararla con la red actual | E | Javier | hecha | [Método y resultados](comparacion_acogida.md#t100-dimensionado-de-la-red-peatonal) · [Comparación](../resultados/tablas/movilidad/T100_comparacion.csv) · [Stock por estación](../resultados/tablas/movilidad/T100_estaciones.csv) · [Sensibilidad al rebalanceo](../resultados/tablas/movilidad/T100_rebalanceo.csv) |

## Soluciones finales de red y recarga

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T101 | Diseñar redes para maximizar beneficio o cubrir al menos el 84 %, 90 % y 95 % de los viajes, con acceso inferior a 300, 400 y 500 m en ambos extremos, en recta y a pie | E | Javier | hecha | [Método y resultados](comparacion_acogida.md#t101-soluciones-finales-de-red) · [Matriz de 24 casos](../resultados/tablas/movilidad/T101_matriz.csv) · [Puntos de equilibrio](../resultados/tablas/movilidad/T101_equilibrio.csv) · 14 metas cumplen, 4 sin solución encontrada, 6 decisiones de beneficio condicionadas a costes. Resultados en la memoria y `#/comparacion`. [Propuesta para T63](propuesta_presentacion_T101_T102.md) |
| T102 | Optimizar los cargadores por estación y ajustar con ellos la generación solar, la batería estacionaria y la política de carga | E | Javier | hecha | [Método y resultados](comparacion_acogida.md#t102-cargadores-por-estación-y-aprovechamiento-solar) · [Carga](../resultados/tablas/movilidad/T102_comparacion.csv) · [Disponibilidad por estación](../resultados/tablas/movilidad/T102_estaciones.csv) · [Solar](../resultados/tablas/movilidad/T102_solar.csv) · Un cargador compartido por estación conserva el servicio en las tres redes ensayadas. La viabilidad de repartir la carga y las sombras de las nuevas ubicaciones quedan por comprobar. [Propuesta para T63](propuesta_presentacion_T101_T102.md) |
| T103 | Reunir en la memoria las alternativas según el criterio (flota, carga y cobertura) y valorarlas con costes publicados | R | Javier | hecha | [Memoria, «Alternativas según el criterio»](../memoria/memoria.tex) · [Cifras](../memoria/generar_cifras.py) · Fuentes en `datos/externos/costes/`: Abt y Krauss (2025) por patinete, Bike Share Toronto (2018) por anclaje y CYPE IEB005 por punto de carga · Con esos costes la flota de máximo beneficio sería de 175–225 patinetes; se mantienen 400 por el criterio de servicio |

## Carga compartida y fotovoltaica anual de la red

| ID | Tarea | Tipo | Responsable | Estado | Entrega |
|---|---|---|---|---|---|
| T104 | Fijar criterios de servicio y decisión solar, y contrastar equipos y costes | E | Javier | hecha | [Configuración](../estacion_recarga/config.yaml) · Referencias comerciales y tarifa Eurostat en [fuentes](../datos/externos/costes/) · Reparto físico como hipótesis por verificar |
| T105 | Validar la carga compartida por estación durante el año, con estacionalidad y estrés | E | Javier | hecha | [Notebook](../estacion_recarga/T105_T106_carga_red_anual.ipynb) · [Resumen](../resultados/tablas/estacion_recarga/T105_resumen.csv) · Se reproduce T102, el año plano cumple y la demanda alta supera la capacidad de servicio de la red |
| T106 | Generar los perfiles de recarga compartida y llevar las cifras a la web, memoria y defensa | E | Javier | hecha | [Método y reproducción](../estacion_recarga/README.md#t104t106--carga-compartida-de-toda-la-red) · [Colosseo](../resultados/tablas/estacion_recarga/T106_colosseo.csv) · Perfiles AC a 15 minutos y por hora en el entorno local |
| T107 | Archivar las series horarias de PVWatts de las 128 estaciones y contrastar una muestra con PVGIS | E | Javier | pendiente | Requiere `NREL_API_KEY` |
| T108 | Medir sombra horaria y contrastar emplazamientos alternativos dentro de las restricciones de la red | E | Javier | pendiente | Horizonte anual y prueba de ubicación |
| T109 | Dimensionar módulos y baterías por estación y comparar coste, energía de red y CO₂ | E | Javier | pendiente | Balance anual con perfiles compartidos |
| T110 | Integrar el balance solar de toda la red en la memoria y preparar las figuras de defensa | E | Javier | pendiente | Tabla de red mensual y resultados por estación |
