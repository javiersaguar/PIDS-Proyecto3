// Contenido de cada lámina. Todas las cifras salen de datos.json: las tablas de los notebooks y
// las cifras de la memoria (d.m), con el mismo redondeo que el texto de la memoria.
// Una idea por lámina: titular, una o dos frases, unas pocas cifras y una escena animada. El orden
// sigue los apartados de la nota del enunciado: movilidad, consumo, estaciones y conclusiones.
import type { ReactNode } from "react";
import { motion } from "motion/react";
import { Aparece, Contador, useEstatico } from "./animacion";
import { EstacionColiseo } from "./coliseo";
import { Cargadores, Criterio84, DiaEstacion, ModelosConsumo, Optimizacion, PanelesRed, RectaPie, Sombra, Transporte } from "./escenas";
import { CurvaFlota, DemandaRecarga, Embudo, MapaRed } from "./graficos";
import { DemoEnVivo } from "./demo";
import type { Datos } from "./tipos";
import { cifra as c, num, pc, valor as v } from "./tipos";

export const CAPITULOS = ["Introducción", "Movilidad", "Consumo", "Estaciones", "Conclusiones", "Demo y cierre"] as const;
export type Capitulo = (typeof CAPITULOS)[number];
// Peso de cada apartado en la nota del enunciado; sale en la barra y en el telón del capítulo.
export const PESOS: Partial<Record<Capitulo, string>> = { Movilidad: "60 %", Consumo: "10 %", Estaciones: "20 %", Conclusiones: "10 %" };
export type Diapositiva = { id: string; titulo: string; capitulo: Capitulo; contenido: (d: Datos) => ReactNode; portada?: boolean; pregunta?: string; oscura?: boolean };

// Titular serif que se descubre de izquierda a derecha. Lo que va entre asteriscos («*128*
// estaciones») sale en cursiva y en rojo: es la palabra que hay que recordar.
function Titular({ texto, grande }: { texto: string; grande?: boolean }) {
  const estatico = useEstatico();
  return (
    <motion.h1 className={grande ? "titular grande" : "titular"}
      initial={estatico ? false : { clipPath: "inset(-10% 100% -10% 0)" }} animate={{ clipPath: "inset(-10% -2% -10% 0)" }}
      transition={{ duration: 1, ease: [0.65, 0, 0.35, 1] }}>
      {texto.split("*").map((trozo, i) => (i % 2 ? <em key={i}>{trozo}</em> : trozo))}
    </motion.h1>
  );
}

function Texto({ children, retardo = 0.5 }: { children: ReactNode; retardo?: number }) {
  return (
    <Aparece retardo={retardo}>
      <p className="texto">{children}</p>
    </Aparece>
  );
}

// Cifras grandes y finas con su descripción debajo; el número cuenta hasta su valor.
function Cifras({ items, retardo = 0.8 }: { items: [string, string][]; retardo?: number }) {
  return (
    <div className="cifras">
      {items.map(([valor, nombre], i) => (
        <Aparece key={nombre} retardo={retardo + 0.15 * i}>
          <div className="cifra">
            <Contador texto={valor} retardo={retardo + 0.15 * i} />
          </div>
          <div className="cifra-nombre">{nombre}</div>
        </Aparece>
      ))}
    </div>
  );
}

// Las mismas tarjetas en rejilla de cuatro, para las láminas de cifras finales.
function Rejilla({ items, retardo = 0.5 }: { items: [string, string][]; retardo?: number }) {
  return (
    <div className="rejilla-cifras">
      {items.map(([valor, nombre], i) => (
        <Aparece key={nombre} retardo={retardo + 0.08 * i}>
          <div className="cifra">
            <Contador texto={valor} retardo={retardo + 0.08 * i} />
          </div>
          <div className="cifra-nombre">{nombre}</div>
        </Aparece>
      ))}
    </div>
  );
}

// Tres tarjetas con un rótulo, una cifra grande y su explicación.
function Tres({ items, retardo = 0.5 }: { items: { rotulo: string; cifra: string; unidad?: string; texto: ReactNode }[]; retardo?: number }) {
  return (
    <div className="tres">
      {items.map((x, i) => (
        <Aparece key={x.rotulo} retardo={retardo + 0.2 * i}>
          <div className="cifra-nombre">{x.rotulo}</div>
          <div className="cifra">
            <Contador texto={x.cifra} retardo={retardo + 0.2 * i} />
            {x.unidad && <small> {x.unidad}</small>}
          </div>
          <p className="ganas">{x.texto}</p>
        </Aparece>
      ))}
    </div>
  );
}

// Sello de «en directo» con el punto que late.
function Directo() {
  const estatico = useEstatico();
  return (
    <Aparece retardo={0.1}>
      <span className="directo">
        <motion.i animate={estatico ? undefined : { opacity: [1, 0.15, 1] }} transition={{ duration: 1.2, repeat: Infinity }} />
        En directo
      </span>
    </Aparece>
  );
}

function Escena({ children, retardo = 0.2, className = "" }: { children: ReactNode; retardo?: number; className?: string }) {
  return <Aparece retardo={retardo} className={`escena-caja ${className}`}>{children}</Aparece>;
}

const a84 = (d: Datos, distancia: string, umbral: number) =>
  d.soluciones?.find((s) => s.distancia === distancia && s.umbral === umbral && s.meta === 84);
const celda84 = (d: Datos, distancia: string, umbral: number) => {
  const s = a84(d, distancia, umbral);
  return s && s.estado === "cumple" && s.estaciones !== null ? num(s.estaciones) : "—";
};

// Criterios de partida: cada uno con la fuente de la que sale o marcado como decisión nuestra.
function Criterios({ d }: { d: Datos }) {
  const filas: { valor: string; texto: ReactNode; clase: string; sello: string }[] = [
    { valor: "400 m", texto: <>andando hasta la estación, unos cinco minutos <cite>[1, 2]</cite></>, clase: "norma", sello: "Norma publicada" },
    { valor: `${c(d, "red_radio")} m`, texto: <>en línea recta: esos 400 m con el rodeo mediano de {c(d, "rodeo")} que medimos en las calles de Roma</>, clase: "medido", sello: "Medido" },
    { valor: `${c(d, "norma_extremos_pct")} %`, texto: <>de orígenes y destinos a esa distancia <cite>[1]</cite>; lo consigue, como mínimo, cubrir el {c(d, "objetivo_pct")}&nbsp;% de los viajes</>, clase: "norma", sello: "Norma publicada" },
    { valor: `${c(d, "inv_objetivo")} %`, texto: <>de servicio a los viajes cubiertos</>, clase: "grupo", sello: "Decisión del grupo" },
    { valor: `${c(d, "red_separacion")} m`, texto: <>de distancia mínima entre estaciones</>, clase: "grupo", sello: "Decisión del grupo" },
  ];
  return (
    <>
      <div className="criterios">
        {filas.map((f, i) => (
          <Aparece key={f.sello + i} retardo={0.5 + 0.15 * i}>
            <div className="criterio">
              <div className="criterio-valor"><Contador texto={f.valor} retardo={0.5 + 0.15 * i} /></div>
              <div className="criterio-texto">{f.texto} <span className={`sello ${f.clase}`}>{f.sello}</span></div>
            </div>
          </Aparece>
        ))}
      </div>
      <Aparece retardo={1.2}>
        <ol className="referencias">
          <li><b>[1]</b> Toronto Transit Commission (2024). <i>Service Standards and Decision Rules for Planning Transit Service</i>, apartado 2.3.1.</li>
          <li><b>[2]</b> NACTO (2015). <i>Walkable Station Spacing Is Key to Successful, Equitable Bike Share</i>. Practitioners' Paper 1.</li>
        </ol>
      </Aparece>
    </>
  );
}

// Lista de láminas en el orden en que se proyectan. Para quitar una, se borra su bloque; para
// moverla, se corta y se pega. Cada una dice a qué capítulo de la barra inferior pertenece.
export const DIAPOSITIVAS: Diapositiva[] = [
  // ——— Introducción ———
  {
    id: "portada",
    titulo: "Portada",
    capitulo: "Introducción",
    portada: true,
    oscura: true,
    contenido: () => (
      <div className="dos-columnas portada">
        <div>
          <Titular texto="Roma, *a golpe de patinete.*" grande />
          <Texto retardo={0.7}>
            Un sistema de patinetes con estaciones: que encuentres uno cerca, que puedas dejarlo al llegar y que se cargue en
            la propia estación; en una de ellas, solo con el sol.
          </Texto>
          <Aparece retardo={1.1}>
            <p className="autores">Javier Saguar · Alejandro Cuevas · Grupo 05</p>
          </Aparece>
        </div>
        <Escena retardo={0.3}><EstacionColiseo /></Escena>
      </div>
    ),
  },
  {
    id: "datos",
    pregunta: "¿De qué partimos?",
    titulo: "Los datos",
    capitulo: "Introducción",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Un mes de viajes *reales.*" />
          <Texto>
            Los viajes en patinete de Helbiz en Roma durante febrero de 2021, un mes de invierno con toque de queda. Quitamos
            los registros que no eran un viaje de verdad: desbloqueos de segundos, trayectos de pocos metros o patinetes que
            no se cerraron.
          </Texto>
          <Cifras items={[[num(d.embudo.elegibles), "viajes con los que diseñamos"], [num(d.embudo.brutos), "registros en los datos"]]} />
        </div>
        <Escena><Embudo e={d.embudo} /></Escena>
      </div>
    ),
  },
  {
    id: "criterios",
    pregunta: "¿Qué exigimos antes de calcular?",
    titulo: "Criterios de partida",
    capitulo: "Introducción",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Reglas fijadas *antes de calcular.*" />
          <Criterios d={d} />
        </div>
        <Escena><Criterio84 objetivos={d.objetivos} elegido={v(d, "objetivo_pct")} /></Escena>
      </div>
    ),
  },

  // ——— Movilidad (60 %) ———
  {
    id: "od",
    pregunta: "¿De dónde a dónde va la gente?",
    titulo: "Matrices origen-destino",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Viajes repartidos, *sin grandes ejes.*" />
          <Texto>
            Contamos los viajes entre celdas hexagonales por franja horaria y tipo de día: {c(d, "od_matrices_temporales")} matrices.
            Ningún par domina y la ida y la vuelta casi se equilibran ({c(d, "od_asimetria_obs_pct")}&nbsp;% de desequilibrio, frente al
            {" "}{c(d, "od_asimetria_azar_pct")}&nbsp;% que daría el azar). La red tiene que cubrir mucha ciudad, no unos pocos ejes.
          </Texto>
          <Cifras items={[[c(d, "od_pares"), "pares origen-destino con viajes"], [`${c(d, "od_top20_pct")} %`, "de los viajes en los 20 pares más frecuentes"]]} />
          <Aparece retardo={1.2}>
            <p className="nota">En el mapa, los {num(d.lineas.length)} pares de estaciones con más viajes; el grosor es el número de viajes.</p>
          </Aparece>
        </div>
        <Escena><MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="lineas" retardo={0.2} /></Escena>
      </div>
    ),
  },
  {
    id: "optimizacion",
    pregunta: "¿Cómo elegimos dónde van?",
    titulo: "Optimización de las estaciones",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`De *${c(d, "ubic_candidatos_h11")} sitios* a ${c(d, "red_estaciones")} estaciones.`} />
          <Aparece retardo={0.5}>
            <ol className="pasos">
              <li><b>Candidatos.</b> {c(d, "ubic_candidatos_h11")} sitios reales donde ya se dejaban patinetes, uno por hexágono pequeño con actividad.</li>
              <li>
                <b>Optimización exacta.</b> El menor número de estaciones que cubre el {c(d, "objetivo_pct")}&nbsp;% de los viajes sin que dos
                queden a menos de {c(d, "red_separacion")}&nbsp;m (programación lineal entera mixta, con HiGHS).
              </li>
              <li>
                <b>Cota inferior.</b> Ninguna red baja de {c(d, "ubic_cota")}; entre los {c(d, "ubic_candidatos_vecindad")} sitios más
                cercanos a la solución no hay ninguna con menos de {c(d, "red_estaciones")}.
              </li>
              <li>
                <b>Decisión.</b> Comparamos redes de 250, 300 y 350 m y las puntuamos con TOPSIS: la nuestra queda primera con pesos
                iguales y, entre las de {c(d, "red_radio")}&nbsp;m, gana el {c(d, "ubic_topsis_r300_primera")}&nbsp;% de 10 000 sorteos de pesos.
              </li>
            </ol>
          </Aparece>
        </div>
        <Escena>
          <Optimizacion candidatos={c(d, "ubic_candidatos_h11")} sinSep={v(d, "ubic_anterior_k")} sinSepSolape={c(d, "ubic_anterior_solape_pct")}
            conSep={v(d, "red_estaciones")} conSepSolape={c(d, "red_solape_pct")} cota={v(d, "ubic_cota")} separacion={v(d, "red_separacion")} />
        </Escena>
      </div>
    ),
  },
  {
    id: "red",
    pregunta: "¿Cuántas estaciones salen?",
    titulo: "La red",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`*${num(d.red.k)}* estaciones, ninguna encima de otra.`} />
          <Texto>
            Es la red más pequeña que encontramos que deja una estación cerca al salir y otra al llegar en al menos el
            {" "}{num(d.objetivo)}&nbsp;% de los viajes, sin dos estaciones a menos de {num(d.decisiones.separacion)}&nbsp;m. Cada círculo tiene el
            tamaño de sus anclajes.
          </Texto>
          <Cifras items={[[pc(d.red.pct), "de los viajes con estación cerca al salir y al llegar"], [`${num(d.decisiones.separacion)} m`, "como mínimo entre dos estaciones"]]} />
        </div>
        <Escena><MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="anclajes" retardo={0.2} /></Escena>
      </div>
    ),
  },
  {
    id: "transporte",
    pregunta: "¿Dónde exactamente?",
    titulo: "Junto al transporte público",
    capitulo: "Movilidad",
    contenido: (d) => {
      const t = d.decisiones.transporte;
      return (
        <div className="dos-columnas">
          <div>
            <Titular texto="Donde la gente *sale del metro.*" />
            <Texto>
              Después acercamos cada estación, como mucho 150 m, a la parada más próxima de metro, tranvía o autobús, siempre
              que no perdiera viajes. Así se puede combinar el patinete con el transporte público. Las demás van a la acera o
              la zona peatonal más cercana.
            </Texto>
            <Cifras items={[[num(t.junto), `de las ${num(d.red.k)} estaciones, junto a una parada`], [`${num(t.mediana_m)} m`, "hasta la parada, en la estación típica"]]} />
          </div>
          <Escena><Transporte mediana={t.mediana_m} /></Escena>
        </div>
      );
    },
  },
  {
    id: "flota",
    pregunta: "¿Habrá patinete cuando lo busques?",
    titulo: "Flota y anclajes",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`*${num(d.inventario.flota)} patinetes* y ${num(d.inventario.anclajes)} anclajes.`} />
          <Texto>
            Simulamos el mes entero, viaje a viaje y a su hora. Si cada noche se llevan hasta {num(d.flota.rebalanceo)} patinetes de las
            estaciones llenas a las vacías, casi todos los viajes con estación cerca encuentran patinete al salir y hueco al
            llegar. Ningún viaje se pierde por falta de batería.
          </Texto>
          <Cifras items={[[pc(d.inventario.pct), "de los viajes con estación cerca, servidos"], [pc(d.cierre.sin_reb_pct), "si no se mueven patinetes de noche"]]} />
        </div>
        <Escena><CurvaFlota f={d.flota} /></Escena>
      </div>
    ),
  },
  {
    id: "movilidad-cifras",
    pregunta: "¿Cómo queda la movilidad?",
    titulo: "Movilidad en cifras",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="una-columna">
        <Titular texto="La movilidad, *en cifras.*" />
        <Rejilla items={[
          [c(d, "red_estaciones"), `estaciones, a ${c(d, "red_separacion")} m o más unas de otras`],
          [c(d, "inv_anclajes"), "anclajes"],
          [c(d, "inv_flota"), "patinetes"],
          [c(d, "acc_junto"), "estaciones junto a una parada de transporte público"],
          [pc(v(d, "red_pct")), "de los viajes, con estación a 300 m al salir y al llegar"],
          [`${c(d, "red_extremos_pct")} %`, `de los orígenes y destinos a menos de 300 m (norma: ${c(d, "norma_extremos_pct")} %)`],
          [c(d, "cierre_atendidos"), `viajes servidos en febrero: el ${c(d, "inv_pct")} % de los que tienen estación cerca`],
          [c(d, "inv_vpd"), "viajes por patinete y día"],
        ]} />
      </div>
    ),
  },

  // ——— Consumo (10 %) ———
  {
    id: "consumo-metodo",
    pregunta: "¿Cuánta batería gasta cada viaje?",
    titulo: "Cómo calculamos el consumo",
    capitulo: "Consumo",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Dos modelos, *elegimos A.*" />
          <Texto>
            Los datos no dicen cuánta batería gasta un viaje, así que lo calculamos de dos formas. <b>A</b>, la del enunciado:
            {" "}{c(d, "consumo_wh_km")}&nbsp;Wh por kilómetro. <b>B</b>, física: rodadura, aire, pendiente y aceleración, con el desnivel de cada
            viaje y la electrónica de a bordo, calibrada para que la media del mes coincida con A.
          </Texto>
          <Cifras items={[[`${c(d, "consumo_wh_km")} Wh/km`, "modelo A, el del enunciado"], [c(d, "consumo_spearman"), "parecido de A y B al ordenar las estaciones (Spearman)"]]} />
        </div>
        <Escena>
          <ModelosConsumo
            filas={[
              { nombre: "Reposición al día (kWh)", a: c(d, "consumo_sim_a"), b: c(d, "consumo_sim_b") },
              { nombre: "Pico de reposición (kW)", a: c(d, "consumo_pico_a"), b: c(d, "consumo_pico_b") },
              { nombre: "Batería mínima (%)", a: c(d, "consumo_soc_a"), b: c(d, "consumo_soc_b") },
            ]}
            motivo="Es la referencia del enunciado y la que más exige a la red." />
        </Escena>
      </div>
    ),
  },
  {
    id: "consumo",
    oscura: true,
    pregunta: "¿Cuánta energía hace falta?",
    titulo: "Consumo: resultados",
    capitulo: "Consumo",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Poca energía, y *de tarde.*" />
          <Texto>
            Un viaje gasta de media {num(d.consumo.wh_viaje)}&nbsp;Wh, el {c(d, "consumo_viaje_bateria_pct")}&nbsp;% de la batería. Más de la mitad de la
            recarga ({c(d, "carga_feb_sombra_pct")}&nbsp;%) ocurre con el sol por debajo de diez grados. Con una reserva del {c(d, "consumo_reserva")}&nbsp;%,
            ningún viaje se pierde por falta de batería.
          </Texto>
          <Cifras items={[[`${num(d.consumo.wh_viaje)} Wh`, "por viaje, de media"], [`${num(v(d, "consumo_sim_a"), 1)} kWh`, "al día para toda la flota"]]} />
        </div>
        <Escena><DemandaRecarga r={d.recarga} /></Escena>
      </div>
    ),
  },

  // ——— Estaciones de recarga (20 %) ———
  {
    id: "energia-red",
    pregunta: "¿Cómo se carga toda la red?",
    titulo: "La energía de toda la red",
    capitulo: "Estaciones",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="*Un* cargador por estación." />
          <Texto>
            Cada estación tiene un cargador que va cargando los patinetes por orden de llegada. En el año simulado sirve el
            {" "}{c(d, "carga_ano_servicio")}&nbsp;% de los viajes cubiertos, igual que un cargador por anclaje. Toda la red pide
            {" "}{num(v(d, "carga_feb_kwh"))}&nbsp;kWh en febrero, con un pico de {c(d, "carga_feb_pico")}&nbsp;kW, y {c(d, "carga_ano_kwh")}&nbsp;kWh al año:
            unos {c(d, "carga_ano_coste")}&nbsp;€ de luz.
          </Texto>
          <Cifras items={[[c(d, "carga_compartida_k"), `cargadores en vez de ${c(d, "inv_anclajes")}`], [`${c(d, "alt_pot_estacion")} kW`, `instalados en vez de ${c(d, "alt_pot_anclaje")} kW`]]} />
        </div>
        <Escena><Cargadores antes={v(d, "inv_anclajes")} despues={v(d, "carga_compartida_k")} /></Escena>
      </div>
    ),
  },
  {
    id: "paneles-red",
    pregunta: "¿Paneles en todas las estaciones?",
    titulo: "Fotovoltaica en toda la red",
    capitulo: "Estaciones",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Paneles en todas: *no compensa.*" />
          <Texto>
            Simulamos hora a hora el sol de las {c(d, "fv_red_red")} estaciones con la sombra de los edificios. La marquesina solo cabe en
            {" "}{c(d, "fv_red_encaje")}, y en ninguna de las {c(d, "fv_red_opciones")} configuraciones con paneles la luz ahorrada paga la
            instalación. Por eso todas van a la red eléctrica, salvo la estación autónoma que pide el enunciado.
          </Texto>
          <Cifras items={[[`${c(d, "fv_red_encaje")} de ${c(d, "fv_red_red")}`, "estaciones donde cabe la marquesina"], [`${c(d, "fv_red_sombra")} %`, "de la producción que quita la sombra, en la estación típica"]]} />
        </div>
        <Escena><PanelesRed estaciones={d.estaciones} elegida={d.emplazamiento.id} nombre={d.emplazamiento.direccion} /></Escena>
      </div>
    ),
  },
  {
    id: "estacion-solar",
    pregunta: "¿Cómo es la estación solar?",
    titulo: "La estación solar",
    capitulo: "Estaciones",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Un panel, una batería, *nada de red.*" />
          <Texto>
            Va en {d.emplazamiento.direccion}, junto al metro Colosseo: los edificios le tapan el {pc(d.emplazamiento.sombra, 1)} del sol de
            febrero, frente al {c(d, "rec_t51_otras_sombra")}&nbsp;% o más de las otras candidatas. Probamos todas las combinaciones de paneles y
            baterías del enunciado: con un panel y una batería no necesita la red en todo el año, ni con un 40&nbsp;% menos de sol.
            Diciembre es el mes que más batería pide.
          </Texto>
          <Cifras items={[[`${num(v(d, "rec_t55_kwp") * 1000)} W`, "un panel solar"], [`${c(d, "rec_t55_bat")} kWh`, "de batería"], [`${c(d, "rec_t59_inversion")} €`, "de inversión"]]} />
        </div>
        <Escena>
          <div className="pila">
            <Sombra candidatas={d.candidatas} fila={100} />
            <DiaEstacion dia={d.dia} compacta />
          </div>
        </Escena>
      </div>
    ),
  },
  {
    id: "estaciones-cifras",
    pregunta: "¿Cómo quedan las estaciones?",
    titulo: "Estaciones en cifras",
    capitulo: "Estaciones",
    contenido: (d) => (
      <div className="una-columna">
        <Titular texto="Las estaciones, *en cifras.*" />
        <Aparece retardo={0.4}>
          <p className="grupo-titulo">Toda la red <span>· {c(d, "fv_red_red")} estaciones con un cargador y conectadas a la red eléctrica</span></p>
        </Aparece>
        <Rejilla retardo={0.5} items={[
          [`${c(d, "alt_pot_estacion")} kW`, "de potencia instalada en toda la red"],
          [`${c(d, "carga_ano_kwh")} kWh`, "al año para cargar toda la flota"],
          [`${c(d, "carga_ano_coste")} €`, `de luz al año, a ${c(d, "carga_precio_kwh")} €/kWh`],
          [`${c(d, "carga_ano_servicio")} %`, "de los viajes cubiertos, servidos en el año simulado"],
        ]} />
        <Aparece retardo={0.9}>
          <p className="grupo-titulo">Estación solar <span>· {d.emplazamiento.direccion}</span></p>
        </Aparece>
        <Rejilla retardo={1} items={[
          [`${num(v(d, "rec_t58_red"))} kWh`, "de la red eléctrica en todo el año"],
          [`${c(d, "rec_t59_inversion")} €`, "de inversión, sin contar la marquesina"],
          [`${c(d, "rec_t59_co2")} kg`, "de CO₂ evitados al año"],
          [`${c(d, "rec_t61_eur_kg")} €`, "por cada kg de CO₂ evitado"],
        ]} />
      </div>
    ),
  },

  // ——— Conclusiones (10 %) ———
  {
    id: "cifras-finales",
    pregunta: "¿Con qué nos quedamos?",
    titulo: "Cifras finales",
    capitulo: "Conclusiones",
    contenido: (d) => (
      <div className="una-columna">
        <Titular texto="Lo que *proponemos.*" />
        <Tres items={[
          {
            rotulo: "Movilidad · 60 %", cifra: `${c(d, "red_estaciones")} estaciones`,
            texto: <>{c(d, "inv_flota")} patinetes y {c(d, "inv_anclajes")} anclajes sirven el {c(d, "inv_pct")}&nbsp;% de los viajes con estación cerca: {c(d, "cierre_atendidos")} en febrero.</>,
          },
          {
            rotulo: "Consumo · 10 %", cifra: `${num(v(d, "consumo_sim_a"), 1)} kWh al día`,
            texto: <>{num(d.consumo.wh_viaje)}&nbsp;Wh por viaje, el {c(d, "consumo_viaje_bateria_pct")}&nbsp;% de la batería. Ningún viaje se pierde por falta de batería.</>,
          },
          {
            rotulo: "Estaciones · 20 %", cifra: `${c(d, "alt_pot_estacion")} kW`,
            texto: <>Un cargador en cada estación, conectada a la red. {d.emplazamiento.direccion}, autónoma todo el año con un panel de {num(v(d, "rec_t55_kwp") * 1000)}&nbsp;W y {c(d, "rec_t55_bat")}&nbsp;kWh de batería.</>,
          },
        ]} />
      </div>
    ),
  },
  {
    id: "a-pie",
    pregunta: "¿Y si se mide el acceso de otra forma?",
    titulo: "Alternativas según el acceso",
    capitulo: "Conclusiones",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Otro criterio, *otra red.*" />
          <Texto>
            Si la distancia se mide por las calles y no en línea recta, cada estación alcanza menos. Estaciones que hacen falta
            para el {num(d.objetivo)}&nbsp;% de los viajes, según la distancia máxima hasta la estación:
          </Texto>
          <Aparece retardo={0.8}>
            <table className="tabla-simple" aria-label={`Estaciones necesarias para el ${d.objetivo} % de los viajes`}>
              <thead>
                <tr><th scope="col" />{[300, 400, 500].map((u) => <th scope="col" key={u}>{u}&nbsp;m</th>)}</tr>
              </thead>
              <tbody>
                {(["recta", "pie"] as const).map((dist) => (
                  <tr key={dist}>
                    <th scope="row">{dist === "recta" ? "En línea recta" : "Andando"}</th>
                    {[300, 400, 500].map((u) => <td key={u}>{dist === "recta" && u === d.red.radio ? num(d.red.k) : celda84(d, dist, u)}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="nota">
              Nuestra red es la de {num(d.red.radio)}&nbsp;m en línea recta ({num(d.red.k)} estaciones).
              —: no encontramos ninguna red que llegue.
            </p>
          </Aparece>
        </div>
        <Escena><RectaPie /></Escena>
      </div>
    ),
  },
  {
    id: "alternativas",
    pregunta: "¿Servicio, beneficio o más viajes?",
    titulo: "Alternativas según el objetivo",
    capitulo: "Conclusiones",
    contenido: (d) => {
      const { actual, m90, m95 } = d.metas;
      const mas = (k: "atendidos" | "flota" | "anclajes" | "estaciones") => [num(m90[k] - actual[k]), num(m95[k] - actual[k])];
      return (
        <div className="una-columna">
          <Titular texto="Cada objetivo, *otra respuesta.*" />
          <Tres items={[
            {
              rotulo: "Más beneficio", cifra: `${c(d, "alt_flota_eco_1")}–${c(d, "alt_flota_eco_2")}`, unidad: "patinetes",
              texto: <>Un patinete cuesta entre {c(d, "alt_coste_patinete_2")} y {c(d, "alt_coste_patinete_1")}&nbsp;€ al año. Con eso, añadir más solo compensa
                hasta ahí, que sirve el {c(d, "alt_flota_eco_1_pct")}–{c(d, "alt_flota_eco_2_pct")}&nbsp;% de los viajes cubiertos (con {c(d, "inv_flota")}, el {c(d, "inv_pct")}&nbsp;%).</>,
            },
            {
              rotulo: "Más viajes", cifra: `${num(m90.estaciones)} o ${num(m95.estaciones)}`, unidad: "estaciones",
              texto: <>Subir la meta del {c(d, "objetivo_pct")}&nbsp;% al 90 o al 95&nbsp;% sirve {mas("atendidos").join(" o ")} viajes más en febrero, con
                {" "}{mas("flota").join(" o ")} patinetes y {mas("anclajes").join(" o ")} anclajes más.</>,
            },
            {
              rotulo: "Otra carga", cifra: c(d, "inv_anclajes"), unidad: "cargadores",
              texto: <>Uno por anclaje sirve los mismos viajes que uno por estación, pero sube la potencia de {c(d, "alt_pot_estacion")} a
                {" "}{c(d, "alt_pot_anclaje")}&nbsp;kW. El compartido ahorra entre {c(d, "carga_ahorro_componentes_bajo")} y {c(d, "carga_ahorro_componentes_alto")}&nbsp;€ en equipos.</>,
            },
          ]} />
          <Aparece retardo={1.3}>
            <p className="nota">
              Nuestro objetivo es el servicio: atender el {c(d, "inv_objetivo")}&nbsp;% de los viajes con estación cerca. Si cambia el objetivo,
              cambian la red, la flota y la carga.
            </p>
          </Aparece>
        </div>
      );
    },
  },
  {
    id: "limitaciones",
    pregunta: "¿Qué queda por resolver?",
    titulo: "Limitaciones",
    capitulo: "Conclusiones",
    contenido: (d) => (
      <div className="una-columna">
        <Titular texto="Lo que *queda abierto.*" />
        <Aparece retardo={0.5}>
          <ol className="preguntas">
            <li><b>Un solo mes de invierno</b>, con toque de queda de 22 a 5 h: la estacionalidad del año es un escenario, no un dato.</li>
            <li>
              <b>La demanda viene de un servicio sin estaciones:</b> el {c(d, "circulares_pct")}&nbsp;% son viajes circulares y en el
              {" "}{c(d, "andar_supera_300_pct")}&nbsp;% andar a la estación tarda más que el propio viaje.
            </li>
            <li><b>Costes de otros mercados</b> y sin presupuesto local: ordenan las alternativas, pero no sustituyen al presupuesto de un operador.</li>
            <li><b>La carga compartida está sin probar:</b> falta un prototipo que confirme que los anclajes pueden turnarse el cargador.</li>
          </ol>
        </Aparece>
      </div>
    ),
  },

  // ——— Demo y cierre ———
  {
    id: "demo",
    oscura: true,
    titulo: "Demo",
    capitulo: "Demo y cierre",
    contenido: () => (
      <div className="demo-columnas">
        <div>
          <Directo />
          <Titular texto="Vamos a verlo *funcionar.*" />
          <div className="vistas">
            {[
              ["Demanda", "dónde empiezan y acaban los viajes."],
              ["Red", "qué zona cubre cada estación y cuántos anclajes tiene."],
              ["Jornada", "un día real: qué viajes se pierden y por qué."],
              ["Energía", "cuánta energía pide cada estación."],
              ["Cierre", "a quién deja sin servicio cerrar una estación."],
              ["Calle", "cómo queda una estación entre los edificios."],
            ].map(([t, x], i) => (
              <Aparece key={t} retardo={0.4 + 0.12 * i}>
                <p><b>{t}</b> {x}</p>
              </Aparece>
            ))}
          </div>
        </div>
        <DemoEnVivo />
      </div>
    ),
  },
  {
    id: "cierre",
    oscura: true,
    portada: true,
    titulo: "Cierre",
    capitulo: "Demo y cierre",
    contenido: () => (
      <div className="dos-columnas portada">
        <div>
          <Titular texto="Grazie. *¿Preguntas?*" grande />
          <Aparece retardo={0.8}>
            <div className="enlaces">
              <p><b>Web</b>javiersaguar.github.io/PIDS-Proyecto3</p>
              <p><b>Código</b>github.com/javiersaguar/PIDS-Proyecto3</p>
            </div>
          </Aparece>
          <Aparece retardo={1.1}>
            <p className="autores">Javier Saguar · Alejandro Cuevas · Grupo 05</p>
          </Aparece>
        </div>
        <Escena retardo={0.3}><EstacionColiseo empieza="devolver" /></Escena>
      </div>
    ),
  },
];
