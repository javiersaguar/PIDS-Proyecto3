# Plan de revisión de la memoria

Revisión completa de `memoria/G05-P3.pdf` (58 páginas, 25 de cuerpo y 33 de anexos), pensada
para el tribunal, que son profesores de teleco. Manejan bien unidades, potencias, energías,
rendimientos y teoría de colas, y menos la parte de ciencia de datos. Por eso el plan va en dos
direcciones a la vez.

- Más cuentas explícitas con unidades en el cuerpo.
- Menos detalle de exploración y optimización, sobre todo en los anexos.

Objetivo orientativo. Quitar unas 8 páginas y añadir unas 1,5, para quedar en torno a 51.

Los números de línea son de `memoria/memoria.tex` en el commit 7e7a30d y pueden haberse movido.

## Cómo trabajar

- Toda cifra nueva sale de `memoria/generar_cifras.py` como `\cifra{...}`, nunca escrita a mano.
  Después se compila con `python memoria/compilar.py` y se comprueba que no hay avisos ni «??».
- Las cifras de diseño llevan fuente publicada. Si no hay fuente, se dice que es una decisión del
  estudio, sin disfrazarla.
- La prosa de la memoria no usa dos puntos (regla de T123).
- `comun/` y el `config.yaml` raíz no se tocan sin acordarlo. `estacion_recarga/config.yaml` sí.
- Si un cambio afecta a cifras que también salen en la web o en la presentación, se revisan las
  tres.

## 1. Sin justificar

| Dónde | Problema | Qué hacer |
|---|---|---|
| 2.3 Limpieza (l. 249) | Los cinco límites (2 h, 25 km/h, 60 s, 100 m, 2 km/h) están «elegidos mirando cómo se reparten los valores». | 25 km/h es el límite legal de los patinetes en Italia (Legge 160/2019, comma 75; comprobar y citar). Los 100 m, compararlos con el error típico de posición de un GPS, con fuente. El resto, presentarlos como decisión del estudio apoyada en la prueba de que con límites más amplios los indicadores no cambian. |
| 4.4 Objetivo del 95 % de viajes atendidos | No tiene fuente; el 84 % sí la tiene (Toronto y NACTO). | Buscar un contrato o una norma de bicicleta compartida sobre estaciones vacías o llenas. Si no aparece, decir que es una decisión de diseño. |
| 2.4 y 4.4 Rebalanceo de 100 patinetes por noche | No se dice de dónde sale. | Relacionarlo con el mínimo de 103,1 al día que exige el saldo (3.2) y con la capacidad de una furgoneta por noche, con fuente. |
| 6.3 «Un 40 % menos de sol» | Valor sin origen. | Sacarlo de la variación entre años de PVGIS 2005–2023, que ya se usa en 6.3 (el peor febrero frente a la media). |
| 6.3 Batería fija, 90 % útil y 90 % de rendimiento «porque no hay ficha» | El anexo F ya elige la BYD LVS 4.0, con 4 kWh útiles y 95 % de ida y vuelta. | Usar la ficha de la BYD, o decir que el 90 % queda del lado seguro frente a ella. |
| Anexo F, marquesina (l. 2227–2230) | 2,5 m de fondo y 0,8 m por anclaje, «medidas de diseño supuestas, sin norma», y no afectan al cálculo eléctrico. | Quitarlas (ver apartado 5). |

## 2. Justificado poco o de forma confusa

- **Rendimiento del cargador de 0,9 (6.1).** Se justifica con pérdidas de cargadores de coche
  eléctrico (12–36 %), que dicen lo contrario, que 0,9 es optimista. Buscar una fuente de
  cargadores pequeños de 36–48 V o traer al cuerpo la prueba con 0,85 (ahora en limitaciones).
- **Separación mínima de 375 m (1,25 R, 4.2.3).** Solo se justifica porque se probó. Para un
  teleco se explica mejor como planificación celular. Con celdas hexagonales, la cobertura
  completa exige una separación d ≤ R·√3 = 520 m, y de d sale el área solapada. Un párrafo y una
  fórmula.
- **Umbrales fijados antes de simular.** El 10 % de ahorro en horas baratas (anexo L) y los
  5 puntos de batería entre políticas (anexo G) no dicen por qué esos valores. Una frase cada uno.
- **Pico en cuartos de hora.** No se explica por qué se mide en 15 min. Además el pie de la
  tabla 9 (l. 1733) dice «de la hora más exigente», en contradicción con el cuerpo.
- **Anualización del panel (anexo D).** 49,11 €/año y retorno en 193 años. Comprobar que se dan
  la tasa y la fórmula; si no, añadirlas.

### Incoherencias que hay que corregir

- **Factor de rodeo.** El cuerpo usa 1,331 (`rodeo`, mediana de T15) y el anexo E 1,329
  (`acogida_rodeo`, `factor_rodeo` del `config.yaml` raíz, l. 2038–2039). Explicar la diferencia
  o unificarlos. Tocar el `config.yaml` raíz requiere acuerdo.
- **Pico de red en el anexo L.** Dice que la suma de la red sube «de 3,0 a 7,5 kW», pero el pico
  del diseño es 3,35 kW. Aclarar si se mide de otra forma (por horas, por mes, con otros precios)
  o corregirlo.
- **4.2.3, viajes que quedan fuera.** 1 841 + 1 158 + 312 = 3 311 no da los 3 709 hasta sumar
  los 398 de la frase siguiente. Reescribirlo para que el desglose cuadre a la primera.
- **Glosario, kWp (l. 192).** «Potencia máxima de un panel» es impreciso. Es la potencia en
  condiciones estándar de ensayo (STC), 1 000 W/m² y 25 °C de célula.

## 3. Qué añadir

1. **Tabla de parámetros en 2.4**, con valor, unidad y fuente, en lugar del párrafo actual. Incluye
   la cuenta del cargador, P = 576 Wh / 7 h = 82,3 W en batería y 82,3 / 0,9 = 91,4 W de red, y
   también 13,5 Wh/km, la reserva del 20 %, 1,3 m/s y el factor de rodeo.
2. **Ecuación del modelo B en 5.1**, que ahora solo se describe con palabras.

   P = (m·g·Crr·cos θ + ½·ρ·CdA·v² + m·g·sin θ)·v / η

   Con la tabla de parámetros (masa, Crr, CdA, ρ del aire, rendimiento) y el factor de
   calibración 1,8573 aplicado a rodadura y aire.
3. **La cadena de energía como cuenta.** 18,58 kWh/día en batería ÷ 0,9 × 28 días = 578 kWh AC
   en febrero, y × 13,04 (365/28) = 7 538 kWh al año. Las cifras ya cuadran; solo falta
   escribirlo.
4. **Potencia instalada frente a pico.** 128 × 91,4 W = 11,7 kW instalados frente a 3,35 kW de
   pico, un factor de simultaneidad de 0,29. Es el razonamiento de dimensionado de troncales que
   conocen.
5. **Contraste de la cola con teoría de colas (6.2).** Con la tasa de llegadas en hora punta de
   la estación con más cola y el tiempo de servicio medio de 21 min sale la ocupación ρ. Con
   Pollaczek-Khinchine (M/G/1) sale una espera media que se compara con la simulada (25 min de
   media entre los que esperan). Pocas líneas y una fórmula. Hay que calcularlo en
   `estacion_recarga/cargador_compartido.py` y exportarlo a `generar_cifras.py`.
6. **Dimensionado fotovoltaico como el de un repetidor aislado (6.3).**
   - Producción. 0,445 kWp × 86,4 kWh/kWp = 38,4 kWh en febrero, frente a 7,68 kWh de demanda.
   - Batería. C = días de autonomía × energía diaria / (DoD·η). Con unos 0,27 kWh/día, los
     3,6 kWh útiles son unos 13 días y los 2,0 kWh que pide diciembre, unos 7.
7. **Unidades en la ecuación de la batería (6.3).** B en kWh y el límite 0 ≤ B ≤ 0,9·C.

## 4. Qué resumir

| Parte | Qué hacer | Ahorro aprox. |
|---|---|---|
| 4.2.2–4.2.3 (HiGHS, 40 min, 3 160 sitios, cotas de 124 a 128, 1,5 h) | Un párrafo con el resultado y la cota; el proceso, al anexo E | 0,5 pág. |
| 4.2.4 TOPSIS | Dejar la idea, la nota de 0,83 y por qué se descarta 350 m; quitar la explicación paso a paso | 0,3 pág. |
| 4.2.5 Comprobación con edificios (E098 en Via Marsala, E031, E102) | Una frase | 0,2 pág. |
| 376 frente a 400 patinetes | Ahora está en 4.5, en el anexo E (l. 1981) y en 7.1. Completo en un solo sitio | 0,5 pág. |
| 4.7 frecuencia del rebalanceo y 6.3 venta y horas baratas | Dos frases cada uno y la referencia a los anexos J, K y L | 0,4 pág. |
| 7.2 «Rebalanceo y venta de energía» y «Paneles para vender energía» | Repiten el anexo K. Juntarlos en uno | 0,2 pág. |
| Anexo C (viento, viajes encadenados, oferta y demanda, estabilidad de pares) | Una tabla de «duda, qué se miró, conclusión» | 1 pág. |
| Anexo E, matrices origen-destino (figuras 24 a 27) | Dejar una o dos figuras | 1 pág. |
| Anexo G (tablas 15, 16 y 17) | Una sola tabla | 0,4 pág. |
| Anexo I (la tabla 20 repite el desglose de la tabla 18) | Dejar solo las partidas que cambian | 0,6 pág. |

## 5. Qué eliminar

- **La red de 127 estaciones** (anexo E, y sus menciones en 4.2.3 y en trabajo futuro). No forma
  parte de la comparación y confunde.
- **Las autorizaciones de flota de Roma** (anexo E, l. 2015; 2 500–3 000 vehículos, topes por
  zona y flota de Helbiz). No sostienen ninguna decisión.
- **La previsión de demanda con MASE** (anexo F, l. 2238–2260). No alimenta ninguna decisión.
- **Las medidas de la marquesina** (anexo F, l. 2227–2230).
- **«El mapa 3D de la defensa muestra…»** (l. 615). La memoria no debe depender de la
  presentación.
- **La cota sin sombra en las 128 estaciones** (anexo K, l. 2744 y última columna de la
  tabla 23). El propio texto dice que el balance con sombras no la confirma.

## Orden recomendado

1. Incoherencias del apartado 2. Son rápidas y evitan preguntas del tribunal.
2. Cuentas del apartado 3, empezando por la tabla de parámetros y la cadena de energía.
3. Contraste M/G/1 de la cola, que necesita un cálculo nuevo.
4. Recortes de los apartados 4 y 5, con una compilación al final de cada bloque para ver cuántas
   páginas se ganan.
5. Fuentes nuevas del apartado 1, en `memoria/referencias.bib`.
