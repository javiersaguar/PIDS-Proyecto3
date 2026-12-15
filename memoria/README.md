# Memoria y conclusiones

## Qué hay que hacer

- Redactar una memoria breve sobre los datos, los métodos, los resultados de movilidad, consumo y recarga, y las conclusiones (10 %).
- Justificar las decisiones de diseño con cifras y explicar los supuestos y limitaciones, como la ausencia de trayectorias y el alcance de un solo mes de observación.
- Citar el código en el texto y en la bibliografía. Verificar que las tablas y las [figuras](../resultados/figuras/README.md) coinciden con una ejecución en limpio.

## Qué debe incluir

- Los archivos fuente de la memoria, según el plan en LaTeX, y el PDF final `G05-P3.pdf` (somos el grupo 5; el enunciado lo llama `GZZ-P3.pdf`).
- Las referencias a los datos, los métodos y los programas utilizados. El comprimido de entrega reúne la memoria y la carpeta `G05-P3_code/` con los programas reproducibles, según el [enunciado](../docs/enunciado.md#entregable).

## Cómo se compila

La memoria está en LaTeX y se compila a PDF con un solo comando, desde la raíz del
repositorio y con el `.venv` activado:

```
python memoria/compilar.py
```

El script hace dos cosas:

1. `memoria/generar_cifras.py` lee las tablas de `resultados/tablas/` y escribe
   `memoria/generado/`: `cifras.tex` (cada número del texto como `\cifra{clave}`) y las
   tablas generadas. **En la memoria no se escribe ningún número a mano**: si cambia un
   resultado, se vuelve a ejecutar `python ejecutar_todo.py` y después este script, y la
   memoria cuenta lo mismo que los notebooks.
2. `latexmk -pdf` compila `memoria.tex` con pdflatex y biber (bibliografía en
   `referencias.bib`, estilo IEEE). Los ficheros intermedios van a `memoria/build/`, que no
   se versiona, y el PDF se copia a `memoria/G<grupo>-P3.pdf`. El número de grupo está en
   `config.yaml` (`entrega.grupo: "05"`), así que el PDF es `memoria/G05-P3.pdf`.

Hace falta una distribución de LaTeX con `latexmk`, `pdflatex` y `biber` (MiKTeX o TeX Live)
y los paquetes `carlito`, `babel-spanish`, `biblatex-ieee`, `booktabs`, `makecell`,
`placeins` y `float`. Las figuras se toman en PDF de `resultados/figuras/`.

| Fichero | Contenido |
|---|---|
| `memoria.tex` | Texto de la memoria |
| `referencias.bib` | Bibliografía: código del repositorio, datos, Open-Meteo, ERA5, programas y artículos |
| `generar_cifras.py` | Cifras y tablas desde `resultados/tablas/` |
| `compilar.py` | Genera las cifras y compila el PDF |
| `generado/` | Salida de `generar_cifras.py` (versionada para poder compilar sin Python) |
| `G05-P3.pdf` | Última versión compilada |

El PDF usa papel A4, Carlito 11, interlineado 1,15 y márgenes de 15 mm. La altura
de las figuras grandes se limita conservando su proporción. En el anexo, las
gráficas de salidas por hora y pausas entre viajes comparten una fila.

Estructura, la de la plantilla de la asignatura con los apartados del cuerpo que pide el
[plan](../docs/PLAN.md#9-memoria-y-entrega):

- Portada, índice general, índice de figuras e índice de tablas en páginas
  independientes.
- Cuerpo: introducción, datos y método, exploración orientada a decisiones, movilidad, consumo,
  estación de recarga, conclusiones y limitaciones y trabajo futuro.
- Referencias y anexos. A recoge tablas y parámetros. B identifica los programas.
  C desarrolla la limpieza, la exploración y las comprobaciones de robustez.
  D documenta el estudio fotovoltaico de la red. E amplía los modelos, la validación y la
  operación de movilidad. F reúne los modelos de consumo y las sensibilidades de recarga.
  G a O estudian alternativas al diseño. G compara las políticas de carga, H presupuesta el
  sistema, I busca la versión cerca de la rentabilidad, J prueba otras frecuencias de
  rebalanceo, K la venta del excedente, L la carga en las horas más baratas, M una red con
  menos anclajes, N cómo se pagan otras redes y qué cambios podrían mejorar las cuentas,
  Ñ cuánta demanda haría falta con la red adoptada y la estacionalidad de Roma, y O la misma
  pregunta con la red redimensionada para no perder servicio.

El cuerpo conserva las cifras y figuras que justifican cada decisión. Los anexos enlazan
las matrices, las trazas y los barridos completos para consultar los resultados por estación
o por escenario.

## Material de la fase 0 para la memoria

Propuesta de figuras y tablas de la exploración que entran en la memoria. Como dice el
[plan](../docs/PLAN.md#exploración-orientada-a-decisiones), solo entran las que justifican
una decisión; el resto se queda en los notebooks y en la
[web de resultados](https://javiersaguar.github.io/PIDS-Proyecto3/). Las rutas son relativas
a `resultados/` y las cifras están en [conclusiones_eda.md](../docs/conclusiones_eda.md).

| Apartado | Figura o tabla | Decisión que justifica |
|---|---|---|
| Datos y método | `tablas/exploracion/T10_embudo.csv` | Viajes elegibles: 23 370 de 25 186 |
| Datos y método | `figuras/exploracion/T10_umbrales` | Umbrales de 60 s, 100 m, 2 km/h, 25 km/h y 2 h |
| Datos y método | `figuras/exploracion/T12_calor_dia_hora` | Franjas horarias y tipos de día |
| Datos y método | `figuras/exploracion/T17_viajes_lluvia` | Diseño con febrero completo, sin semana reservada; el 07/02 no se excluye |
| Datos y método | `figuras/exploracion/T17_viento` | El viento reduce los viajes del fin de semana por sí mismo; el 13–14/02 no son días de diseño |
| Movilidad | `figuras/exploracion/T13_densidad_res8` | Zona de candidatos y rejilla H3 de resolución 9 |
| Movilidad | `tablas/exploracion/T13_estaciones_orden_magnitud.csv` | Rango de número de estaciones del barrido |
| Movilidad | `figuras/exploracion/T15_radios_acceso` | Radios de 200, 250 y 300 m; 400 m como sensibilidad |
| Movilidad | `figuras/movilidad/T20_od_top30` | Matriz OD: 21,2 % de viajes intrazonales y pares casi simétricos |
| Movilidad (flota) | `figuras/exploracion/T11_parado` | El piloto recogía patinetes durante días, no rebalanceaba en el día |
| Movilidad (flota) | `figuras/exploracion/T14_saldo` y `T14_saldo_frente_operador` | Rebalanceo nocturno en el escenario base |
| Consumo | `tablas/exploracion/T16_resumen.csv` y `figuras/exploracion/T16_flota_diaria` | Energía de referencia de la flota: 23,4 kWh/día en febrero (27,2 en la última semana) |
| Estación | `figuras/exploracion/T16_perfil_horario` | Dos tercios de la energía llegan sin sol: carga inteligente |
| Conclusiones | `tablas/exploracion/T17_tendencia.csv` y `T17_semanas.csv` | La última semana tiene un 18,4 % más de viajes que las tres primeras: el diseño usa el mes completo y se mide semana a semana |

## Cotejo de la entrega

La memoria, la presentación y la vista de estaciones de la web comparten la
referencia de 128 estaciones, 400 patinetes, 978 anclajes y 18 861 viajes atendidos
en febrero. La memoria y las diapositivas toman el diseño y los costes de recarga
de las tablas de la fase 3. La [comparación de inventario](../docs/comparacion_acogida.md#t100-dimensionado-de-la-red-peatonal)
añade el rediseño de 102 estaciones como alternativa, con los mismos 500 m a pie
y objetivo de servicio que la red actual redimensionada.
