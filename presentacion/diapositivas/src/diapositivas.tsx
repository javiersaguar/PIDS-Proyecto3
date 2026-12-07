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
import fotoAlejandro from "./imagenes/alejandro.jpg";
import fotoJavier from "./imagenes/javier.jpg";
import qrCodigo from "./imagenes/qr-codigo.svg";
import qrWeb from "./imagenes/qr-web.svg";

export const CAPITULOS = ["Introducción", "Movilidad", "Consumo", "Estaciones", "Conclusiones", "Demo y cierre"] as const;
export type Capitulo = (typeof CAPITULOS)[number];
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

// Autor en la portada y en el cierre: su foto recortada en círculo y su nombre.
function Autor({ foto, nombre }: { foto: string; nombre: string }) {
  return (
    <figure className="autor">
      <img src={foto} alt={nombre} />
      <figcaption>{nombre}</figcaption>
    </figure>
  );
}

// Código QR con su rótulo, sobre una tarjeta clara para que se lea bien desde el móvil.
function Qr({ src, rotulo, url }: { src: string; rotulo: string; url: string }) {
  return (
    <figure className="qr">
      <img src={src} alt={`Código QR de ${url}`} />
      <figcaption>{rotulo}</figcaption>
    </figure>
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

// Criterios de partida, con la fuente de los que salen de una norma publicada.
function Criterios({ d }: { d: Datos }) {
  const filas: { valor: string; texto: ReactNode }[] = [
    { valor: "400 m", texto: <>andando hasta la estación <cite>[1, 2]</cite></> },
    { valor: `${c(d, "red_radio")} m`, texto: <>en línea recta, con el rodeo medido en Roma</> },
    { valor: `${c(d, "norma_extremos_pct")} %`, texto: <>de orígenes y destinos cerca <cite>[1]</cite>: se logra cubriendo el {c(d, "objetivo_pct")}&nbsp;% de los viajes</> },
    { valor: `${c(d, "inv_objetivo")} %`, texto: <>de los viajes cubiertos, servidos</> },
    { valor: `${c(d, "red_separacion")} m`, texto: <>como mínimo entre estaciones</> },
  ];
  return (
    <>
      <div className="criterios">
        {filas.map((f, i) => (
          <Aparece key={f.valor} retardo={0.5 + 0.15 * i}>
            <div className="criterio">
              <div className="criterio-valor"><Contador texto={f.valor} retardo={0.5 + 0.15 * i} /></div>
              <div className="criterio-texto">{f.texto}</div>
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
          <Aparece retardo={0.9}>
            <div className="autores-fotos">
              <Autor foto={fotoAlejandro} nombre="Alejandro Cuevas" />
              <Autor foto={fotoJavier} nombre="Javier Saguar" />
            </div>
            <p className="autores grupo">Grupo 05</p>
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
            {c(d, "od_matrices_temporales")} matrices por franja y tipo de día. Ningún par domina e ida y vuelta casi se
            equilibran: hay que cubrir mucha ciudad, no unos pocos ejes.
          </Texto>
          <Cifras items={[[c(d, "od_pares"), "pares origen-destino con viajes"], [`${c(d, "od_top20_pct")} %`, "de los viajes en los 20 pares más frecuentes"]]} />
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
              <li><b>Candidatos.</b> Sitios donde ya se dejaban patinetes.</li>
              <li><b>Optimización exacta.</b> El menor número de estaciones que cubre el {c(d, "objetivo_pct")}&nbsp;% de los viajes (MILP con HiGHS).</li>
              <li><b>Decisión.</b> TOPSIS entre redes de 250, 300 y 350&nbsp;m: la nuestra, primera con pesos iguales.</li>
            </ol>
          </Aparece>
          <Cifras retardo={1} items={[[pc(v(d, "red_pct")), "de los viajes con estación cerca al salir y al llegar"], [`${c(d, "red_separacion")} m`, "como mínimo entre dos estaciones"]]} />
        </div>
        <Escena>
          <Optimizacion candidatos={c(d, "ubic_candidatos_h11")} sinSep={v(d, "ubic_anterior_k")} sinSepSolape={c(d, "ubic_anterior_solape_pct")}
            conSep={v(d, "red_estaciones")} conSepSolape={c(d, "red_solape_pct")} cota={v(d, "ubic_cota")} separacion={v(d, "red_separacion")} />
        </Escena>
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
              Cada estación se acerca, como mucho 150&nbsp;m, a la parada de metro, tranvía o autobús más próxima, sin perder viajes.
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
            Simulamos el mes viaje a viaje. Moviendo de noche hasta {num(d.flota.rebalanceo)} patinetes, casi todos los viajes
            cubiertos encuentran patinete al salir y hueco al llegar.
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
          <Aparece retardo={0.5}>
            <dl className="comparar">
              <div className="comparar-a">
                <dt>A</dt>
                <dd><b>Enunciado.</b> {c(d, "consumo_wh_km")}&nbsp;Wh por km, igual en todos los viajes.</dd>
              </div>
              <div className="comparar-b">
                <dt>B</dt>
                <dd><b>Física.</b> Rodadura, aire, pendiente y aceleración de cada viaje, con la misma media que A.</dd>
              </div>
            </dl>
          </Aparece>
          <Cifras retardo={1} items={[[c(d, "consumo_spearman"), "parecido de A y B al ordenar las estaciones (Spearman)"]]} />
        </div>
        <Escena>
          <ModelosConsumo whKm={c(d, "consumo_wh_km")}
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
    pregunta: "¿Cuánta energía hace falta?",
    titulo: "Consumo: resultados",
    capitulo: "Consumo",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Poca energía, y *de tarde.*" />
          <Texto>
            Un viaje gasta el {c(d, "consumo_viaje_bateria_pct")}&nbsp;% de la batería. El {c(d, "carga_feb_sombra_pct")}&nbsp;% de la recarga llega
            con el sol ya bajo, y ningún viaje se pierde por falta de batería.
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
            Un cargador por estación, por orden de llegada, sirve lo mismo que uno por anclaje: el {c(d, "carga_ano_servicio")}&nbsp;% de
            los viajes cubiertos en el año simulado.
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
            Sol hora a hora en las {c(d, "fv_red_red")} estaciones, con la sombra de los edificios. Revisada a mano en OpenStreetMap, la marquesina cabría en todas, pero
            ningún panel se paga con la luz que ahorra: van a la red, salvo la estación autónoma.
          </Texto>
          <Cifras items={[
            [`${c(d, "paneles_amort")} años`, `para recuperar el panel en la mejor estación; dura ${c(d, "paneles_vida")}`],
            [`${c(d, "fv_red_mejor_tarifa")} €/kWh`, `tendría que costar la luz para que compense (hoy, ${c(d, "paneles_tarifa")})`],
          ]} />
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
            En {d.emplazamiento.direccion}, junto al metro: la candidata con menos sombra. Con un panel y una batería no necesita
            la red en todo el año, ni con un 40&nbsp;% menos de sol.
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
            rotulo: "Movilidad", cifra: `${c(d, "red_estaciones")} estaciones`,
            texto: <>{c(d, "inv_flota")} patinetes y {c(d, "inv_anclajes")} anclajes sirven el {c(d, "inv_pct")}&nbsp;% de los viajes con estación cerca: {c(d, "cierre_atendidos")} en febrero.</>,
          },
          {
            rotulo: "Consumo", cifra: `${num(v(d, "consumo_sim_a"), 1)} kWh al día`,
            texto: <>{num(d.consumo.wh_viaje)}&nbsp;Wh por viaje, el {c(d, "consumo_viaje_bateria_pct")}&nbsp;% de la batería. Ningún viaje se pierde por falta de batería.</>,
          },
          {
            rotulo: "Estaciones", cifra: `${c(d, "alt_pot_estacion")} kW`,
            texto: <>Un cargador en cada estación, conectada a la red. {d.emplazamiento.direccion}, autónoma todo el año con un panel de {num(v(d, "rec_t55_kwp") * 1000)}&nbsp;W y {c(d, "rec_t55_bat")}&nbsp;kWh de batería.</>,
          },
        ]} />
        <Aparece retardo={1.2}>
          <p className="grupo-titulo">Lo que cuesta <span>· con partidas publicadas: patinetes, robos y averías, personal, app, carga y estaciones</span></p>
        </Aparece>
        <Rejilla retardo={1.3} items={[
          [`${c(d, "coste_inversion_m")} M€`, `de inversión, el ${c(d, "coste_estaciones_pct")} % en estaciones`],
          [`${c(d, "coste_anual_m")} M€`, "al año de operación y mantenimiento"],
          [`${c(d, "coste_viaje")} €`, "de coste por viaje"],
          [`${c(d, "coste_ingreso_viaje")} €`, "de ingreso por viaje"],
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
            Por las calles cada estación alcanza menos. Estaciones para el {num(d.objetivo)}&nbsp;% de los viajes:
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
            <p className="nota">La nuestra: {num(d.red.radio)}&nbsp;m en línea recta. Andando {num(d.red.radio)}&nbsp;m (—), con {c(d, "pie300_sep_m")}&nbsp;m entre estaciones quedan huecos sin cubrir.</p>
          </Aparece>
          <Cifras retardo={1.1} items={[
            [`${c(d, "pie300_sep_max_pct")} %`, `de los viajes como mucho, andando ${num(d.red.radio)} m con la separación`],
            [`${c(d, "pie300_sin_sep_k")}`, `estaciones harían falta sin la separación mínima`],
          ]} />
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
          ]} />
          <Aparece retardo={1.3}>
            <p className="nota">
              Nuestro objetivo es el servicio: atender el {c(d, "inv_objetivo")}&nbsp;% de los viajes con estación cerca. Si cambia el objetivo,
              cambian la red y la flota.
            </p>
          </Aparece>
        </div>
      );
    },
  },

  // ——— Demo y cierre ———
  {
    id: "demo",
    oscura: true,
    titulo: "Demo",
    capitulo: "Demo y cierre",
    contenido: () => (
      <div className="demo-columnas">
        <Titular texto="Vamos a verlo *funcionar.*" />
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
            <div className="autores-fotos">
              <Autor foto={fotoAlejandro} nombre="Alejandro Cuevas" />
              <Autor foto={fotoJavier} nombre="Javier Saguar" />
            </div>
          </Aparece>
          <Aparece retardo={1.1}>
            <div className="qrs">
              <Qr src={qrWeb} rotulo="Web" url="javiersaguar.github.io/PIDS-Proyecto3" />
              <Qr src={qrCodigo} rotulo="Código" url="github.com/javiersaguar/PIDS-Proyecto3" />
              <p className="autores">Grupo 05</p>
            </div>
          </Aparece>
        </div>
        <Escena retardo={0.3}><EstacionColiseo empieza="devolver" /></Escena>
      </div>
    ),
  },
];
