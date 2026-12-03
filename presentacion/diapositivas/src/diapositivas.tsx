// Contenido de cada lámina. Todas las cifras salen de datos.json (resultados de los notebooks).
// Una idea por lámina: titular, una o dos frases, como mucho tres cifras y una escena animada.
import type { ReactNode } from "react";
import { motion } from "motion/react";
import { Aparece, Contador, useEstatico } from "./animacion";
import { Cargadores, DiaEstacion, Radio, RectaPie, Sombra, Transporte } from "./escenas";
import { CurvaFlota, DemandaRecarga, Embudo, MapaRed } from "./graficos";
import { DemoEnVivo } from "./demo";
import fotoCalle from "./calle.jpg";
import type { Datos } from "./tipos";
import { num, pc } from "./tipos";

export const CAPITULOS = ["Problema", "Red", "Operación", "Energía", "Alternativas", "Demo y cierre"] as const;
export type Capitulo = (typeof CAPITULOS)[number];
export type Diapositiva = { id: string; titulo: string; capitulo: Capitulo; contenido: (d: Datos) => ReactNode; portada?: boolean; pregunta?: string; oscura?: boolean; fondo?: (d: Datos) => string };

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

// Lista de láminas en el orden en que se proyectan. Para quitar una, se borra su bloque; para
// moverla, se corta y se pega. Cada una dice a qué capítulo de la barra inferior pertenece.
export const DIAPOSITIVAS: Diapositiva[] = [
  {
    id: "portada",
    titulo: "Portada",
    capitulo: "Problema",
    portada: true,
    oscura: true,
    contenido: (d) => (
      <div className="dos-columnas portada">
        <div>
          <Titular texto="Roma, *a golpe de patinete.*" grande />
          <Texto retardo={0.7}>
            Queremos que encuentres un patinete cerca, que puedas dejarlo al llegar y que se cargue, en parte, con el sol.
            Os contamos cómo lo hemos diseñado.
          </Texto>
          <Aparece retardo={1.1}>
            <p className="autores">Javier Saguar · Alejandro Cuevas · Grupo 05</p>
          </Aparece>
        </div>
        <Escena retardo={0.3}>
          <MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="fondo" retardo={0.3} />
        </Escena>
      </div>
    ),
  },
  {
    id: "datos",
    fondo: () => "2021",
    pregunta: "¿De qué partimos?",
    titulo: "Los datos",
    capitulo: "Problema",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Un mes de viajes *reales.*" />
          <Texto>
            Los viajes de Helbiz en Roma en febrero de 2021, con toque de queda. Apartamos los registros que no parecen un
            trayecto, sin borrar ninguno: si nos equivocamos con alguno, se puede revisar.
          </Texto>
          <Cifras items={[[num(d.embudo.elegibles), "viajes para diseñar"], [num(d.embudo.brutos), "registros de partida"]]} />
        </div>
        <Escena><Embudo e={d.embudo} /></Escena>
      </div>
    ),
  },
  {
    id: "radio",
    fondo: () => "5 min",
    pregunta: "¿Hasta dónde camina la gente?",
    titulo: "La distancia de acceso",
    capitulo: "Red",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`*${num(d.red.radio)} metros*, y no más.`} />
          <Texto>
            No lo elegimos a ojo. La TTC de Toronto pide servicio a menos de 400 m andando para el 90 % de la población, y NACTO
            sitúa en unos 300 m, cinco minutos, lo que se camina hasta una bici compartida. Con el rodeo de las calles de Roma
            (×{num(d.decisiones.rodeo, 2)}), 400 m a pie son 300 m en recta.
          </Texto>
          <Cifras items={[["400 m", "a pie, norma de la TTC"], ["5 min", "lo que se anda por una bici (NACTO)"], [pc(d.decisiones.pie["400"], 0), "a 400 m tardaría más en llegar andando que en el viaje"]]} />
        </div>
        <Escena><Radio radio={d.red.radio} /></Escena>
      </div>
    ),
  },
  {
    id: "red",
    fondo: (d) => num(d.red.k),
    pregunta: "¿Cuántas estaciones salen?",
    titulo: "La red",
    capitulo: "Red",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`*${num(d.red.k)}* estaciones, ninguna encima de otra.`} />
          <Texto>
            La red más pequeña que cubre el {num(d.objetivo)} % de los viajes, lo justo para que el 90 % de los orígenes y destinos tenga
            estación a {num(d.red.radio)} m. Nuestra regla de solape: dos estaciones nunca a menos de {num(d.decisiones.separacion)} m (1,25 veces
            el radio). Sin ella salían {num(d.decisiones.anterior.k)} estaciones pisándose.
          </Texto>
          <Cifras items={[[pc(d.red.pct), "de los viajes, con los dos extremos cubiertos"], [pc(d.decisiones.solape), `del área solapada, antes ${pc(d.decisiones.anterior.solape)}`]]} />
        </div>
        <Escena><MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="anclajes" retardo={0.2} /></Escena>
      </div>
    ),
  },
  {
    id: "transporte",
    fondo: () => "M",
    pregunta: "¿Dónde exactamente?",
    titulo: "Junto al transporte público",
    capitulo: "Red",
    contenido: (d) => {
      const t = d.decisiones.transporte;
      return (
        <div className="dos-columnas">
          <div>
            <Titular texto="Donde la gente *sale del metro.*" />
            <Texto>
              Cada estación se movió, como mucho 150 m, hacia la parada más cercana: primero metro o tren, luego tranvía y luego
              autobús, como recomienda la guía de NACTO. Solo si no perdía viajes ni rompía la separación. El resto, a la acera o
              zona peatonal más cercana.
            </Texto>
            <Cifras items={[[num(t.junto), `junto a una parada: ${num(t.metro)} de metro, ${num(t.tranvia)} de tranvía y ${num(t.bus)} de bus`], [`${num(t.mediana_m)} m`, "de la parada, distancia mediana"], [num(t.peatonal), "en zona peatonal"]]} />
          </div>
          <Escena><Transporte mediana={t.mediana_m} /></Escena>
        </div>
      );
    },
  },
  {
    id: "flota",
    fondo: (d) => num(d.inventario.flota),
    pregunta: "¿Habrá patinete cuando lo busques?",
    titulo: "Flota y anclajes",
    capitulo: "Operación",
    contenido: (d) => {
      const c = Object.fromEntries(d.asignacion.conciliacion.map((f) => [f.resultado, f]));
      return (
        <div className="dos-columnas">
          <div>
            <Titular texto={`*${num(d.inventario.flota)} patinetes* y ${num(d.inventario.anclajes)} anclajes.`} />
            <Texto>
              Repetimos el mes entero, viaje a viaje y a su hora. Con {num(d.flota.rebalanceo)} traslados cada noche se atiende el {pc(d.inventario.pct)} de
              los viajes cubiertos; sin traslados, el {pc(d.cierre.sin_reb_pct)}. Lo que se pierde es por cobertura, no por patinetes, y
              ninguno por batería.
            </Texto>
            <Cifras items={[[pc(c.sin_cobertura.pct), "sin estación cerca"], [pc(c.sin_patinete.pct), "sin patinete"], [pc(c.sin_anclaje.pct), "sin anclaje libre"]]} />
          </div>
          <Escena><CurvaFlota f={d.flota} /></Escena>
        </div>
      );
    },
  },
  {
    id: "energia",
    oscura: true,
    fondo: (d) => `${num(d.consumo.a_kwh_dia, 1)}`,
    pregunta: "¿Cuánta energía hace falta?",
    titulo: "La energía de la red",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Poca energía, y *de tarde.*" />
          <Texto>
            Con {num(d.consumo.a_wh_km, 1)} Wh por kilómetro, toda la red repone unos {num(d.consumo.a_kwh_dia, 1)} kWh al día. Más de la mitad se
            pide cuando el sol está bajo.
          </Texto>
          <Cifras items={[[`${num(d.consumo.a_kwh_dia, 1)} kWh`, "al día, en las baterías"], [pc(d.recarga.fuera_sol_pct, 0), "sin sol"]]} />
        </div>
        <Escena><DemandaRecarga r={d.recarga} /></Escena>
      </div>
    ),
  },
  {
    id: "emplazamiento",
    fondo: (d) => pc(d.emplazamiento.sombra, 1),
    pregunta: "¿Dónde ponemos la estación solar?",
    titulo: "El emplazamiento",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Donde no llega *la sombra.*" />
          <Texto>
            La candidata obvia era la de más energía, pero los edificios le tapan casi todo el sol de invierno. Elegimos {d.emplazamiento.direccion},
            junto al metro Colosseo, con {num(d.emplazamiento.anclajes)} anclajes.
          </Texto>
        </div>
        <Escena><Sombra candidatas={d.candidatas} /></Escena>
      </div>
    ),
  },
  {
    id: "diseno",
    fondo: (d) => `${num(d.diseno.kwp * 1000)} W`,
    pregunta: "¿Qué lleva dentro?",
    titulo: "El diseño de la estación",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Un módulo y *una batería.*" />
          <Texto>
            El sol del mediodía se guarda para la tarde. Con un módulo de 445 W y una batería de {num(d.diseno.bateria)} kWh la estación
            no usa la red en febrero, ni con un 40 % menos de sol. Cargar de la red costaría {num(d.diseno.red_anual)} € al año: la estación no se
            paga con energía, sino si evita llevar la red eléctrica hasta allí.
          </Texto>
          <Cifras items={[["445 W", "un módulo"], [`${num(d.diseno.bateria)} kWh`, `batería (${num(d.diseno.bateria_util, 1)} útiles)`], [`${num(d.diseno.inversion)} €`, `y ${num(d.diseno.anual)} €/año: compensa si evita la acometida`]]} />
        </div>
        <Escena><DiaEstacion dia={d.dia} /></Escena>
      </div>
    ),
  },
  {
    id: "calle",
    fondo: () => "3D",
    pregunta: "¿Cabe de verdad ahí?",
    titulo: "A pie de calle",
    capitulo: "Energía",
    contenido: (d) => {
      const c = d.decisiones.calle;
      return (
        <div className="dos-columnas">
          <div>
            <Titular texto="Cada estación, *en su sitio.*" />
            <Texto>
              Para ver cómo y dónde quedaría cada estación en los puntos de interés, la pusimos a escala entre los edificios de
              OpenStreetMap: marquesina, anclajes con su piloto y patinetes. Así se comprueba con datos que no cae dentro de un
              edificio y que tiene sitio alrededor, en una plaza o una acera ancha.
            </Texto>
            <Cifras items={[
              [num(c.dentro), `dentro de un edificio; ${num(c.dentro_antes)} antes de moverlas`],
              [pc(c.libre_mediana, 0), "de suelo libre a 15 m (mediana)"],
              [num(d.decisiones.transporte.peatonal), "en espacio peatonal"],
            ]} />
          </div>
          <Escena className="foto-calle">
            <figure>
              <img src={fotoCalle} alt="Maqueta 3D de la estación de Via del Colosseo, 10 entre los edificios de OpenStreetMap" />
              <figcaption>{d.emplazamiento.direccion} en la vista de calle del mapa 3D (capítulo 6 de la demo).</figcaption>
              <p className="nota-calle">
                Por revisar a mano: {c.bajo_cubierta === 1 ? "una bajo la marquesina de autobuses de Termini" : `${c.bajo_cubierta} bajo una cubierta`}
                {c.revisar.length > 0 && <> y {c.revisar.length === 1 ? "una" : c.revisar.length} dentro de un bloque ({c.revisar.join(" y ")})</>}.
              </p>
            </figure>
          </Escena>
        </div>
      );
    },
  },
  {
    id: "a-pie",
    fondo: () => "a pie",
    pregunta: "¿Y si miramos las calles de verdad?",
    titulo: "Andando",
    capitulo: "Alternativas",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Andando, *la red cambia.*" />
          <Texto>
            Medida por las calles, la misma distancia cubre menos. Estaciones necesarias para el {num(d.objetivo)} % de los viajes:
          </Texto>
          <Aparece retardo={0.8}>
            <table className="tabla-simple" aria-label={`Estaciones necesarias para el ${d.objetivo} % de los viajes`}>
              <thead>
                <tr><th scope="col" />{[300, 400, 500].map((u) => <th scope="col" key={u}>{u} m</th>)}</tr>
              </thead>
              <tbody>
                {(["recta", "pie"] as const).map((dist) => (
                  <tr key={dist}>
                    <th scope="row">{dist === "recta" ? "En línea recta" : "Andando"}</th>
                    {[300, 400, 500].map((u) => <td key={u}>{celda84(d, dist, u)}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="nota">— : ninguna red encontrada llega a la meta.</p>
          </Aparece>
        </div>
        <Escena><RectaPie /></Escena>
      </div>
    ),
  },
  {
    id: "cargadores",
    fondo: () => "1",
    pregunta: "¿Un enchufe por patinete?",
    titulo: "Los cargadores",
    capitulo: "Alternativas",
    contenido: (d) => {
      const r = d.cargadores?.redes[0];
      return (
        <div className="dos-columnas">
          <div>
            <Titular texto="*Un* cargador por estación." />
            <Texto>
              Un cargador compartido por estación atiende los mismos viajes que uno en cada
              anclaje, sin rechazos por batería.
            </Texto>
            {r && <Cifras items={[[num(r.ajustada.cargadores), `cargadores, antes ${num(r.anclaje.cargadores)}`], [`${num(r.ajustada.potencia_kw, 1)} kW`, `instalados, antes ${num(r.anclaje.potencia_kw)}`]]} />}
          </div>
          {r && <Escena><Cargadores antes={r.anclaje.cargadores} despues={r.ajustada.cargadores} /></Escena>}
        </div>
      );
    },
  },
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
              ["Demanda", "dónde empiezan y acaban los viajes: de ahí salen las estaciones."],
              ["Red", "qué cubre cada estación y con cuántos anclajes."],
              ["Jornada", "un día real: qué viajes se pierden y por qué."],
              ["Energía", "los kWh de cada estación y la estación solar."],
              ["Cierre", "si cierra una estación, a quién deja sin servicio."],
              ["Calle", "si cabe de verdad: fuera de edificios y en espacio abierto."],
            ].map(([t, x], i) => (
              <Aparece key={t} retardo={0.4 + 0.12 * i}>
                <p><b>{t}</b> {x}</p>
              </Aparece>
            ))}
          </div>
          <p className="nota">Pulsa en el mapa para manejarlo: ← → capítulos, espacio, el reloj.</p>
        </div>
        <DemoEnVivo />
      </div>
    ),
  },
  {
    id: "conclusiones",
    fondo: () => "Fine",
    pregunta: "¿Con qué nos quedamos?",
    titulo: "Conclusiones",
    capitulo: "Demo y cierre",
    contenido: (d) => (
      <div className="una-columna">
        <Titular texto="Tres preguntas, *tres respuestas.*" />
        <div className="tres">
          {[
            ["Movilidad", `${num(d.red.k)} estaciones`, `${num(d.inventario.flota)} patinetes y ${num(d.inventario.anclajes)} anclajes atienden el ${pc(d.inventario.pct)} de los viajes cubiertos.`],
            ["Consumo", `${num(d.consumo.a_kwh_dia, 1)} kWh al día`, "La energía no condiciona la red; un cargador por estación basta."],
            ["Recarga", "445 W y 4 kWh", `${d.emplazamiento.direccion} funciona sin red en febrero; se justifica si evita la acometida.`],
          ].map(([t, c, x], i) => (
            <Aparece key={t} retardo={0.5 + 0.2 * i}>
              <div className="cifra-nombre">{t}</div>
              <div className="cifra">{c}</div>
              <p className="texto">{x}</p>
            </Aparece>
          ))}
        </div>
        <Aparece retardo={1.4}>
          <p className="grazie">Grazie. <span>¿Preguntas?</span></p>
        </Aparece>
      </div>
    ),
  },
];

