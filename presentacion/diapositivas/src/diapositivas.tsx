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
            Un sistema de patinetes con estaciones: que encuentres uno cerca, que puedas dejarlo al llegar y que se cargue,
            en parte, con el sol.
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
    pregunta: "¿De qué partimos?",
    titulo: "Los datos",
    capitulo: "Problema",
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
    id: "radio",
    pregunta: "¿Hasta dónde camina la gente?",
    titulo: "La distancia de acceso",
    capitulo: "Red",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="*Cinco minutos* andando." />
          <Texto>
            Una estación sirve a quien la tiene a menos de 400 m andando, unos cinco minutos. Es lo que exige el transporte
            público de Toronto y lo que se suele caminar hasta una bici compartida. Como las calles dan rodeos, 400 m andando
            son unos {num(d.red.radio)} m en línea recta: esa es la distancia que usamos en el mapa.
          </Texto>
          <Cifras items={[["400 m", "andando, unos cinco minutos"], [`${num(d.red.radio)} m`, "en línea recta sobre el mapa"]]} />
        </div>
        <Escena><Radio radio={d.red.radio} /></Escena>
      </div>
    ),
  },
  {
    id: "red",
    pregunta: "¿Cuántas estaciones salen?",
    titulo: "La red",
    capitulo: "Red",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`*${num(d.red.k)}* estaciones, ninguna encima de otra.`} />
          <Texto>
            Es la red más pequeña que encontramos que deja una estación cerca al salir y otra al llegar en al menos el
            {" "}{num(d.objetivo)} % de los viajes. Dos estaciones nunca están a menos de {num(d.decisiones.separacion)} m: sin esa regla salían
            {" "}{num(d.decisiones.anterior.k)} estaciones, unas encima de otras.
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
    capitulo: "Red",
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
    capitulo: "Operación",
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
    id: "energia",
    oscura: true,
    pregunta: "¿Cuánta energía hace falta?",
    titulo: "La energía de la red",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Poca energía, y *de tarde.*" />
          <Texto>
            Un patinete gasta unos {num(d.consumo.a_wh_km, 1)} Wh por kilómetro. Toda la flota necesita unos {num(d.consumo.a_kwh_dia, 1)} kWh al día, y
            más de la mitad de la recarga ocurre con el sol por debajo de diez grados.
          </Texto>
          <Cifras items={[[`${num(d.consumo.a_kwh_dia, 1)} kWh`, "al día para toda la flota"], [pc(d.recarga.fuera_sol_pct, 1), "de la recarga con el sol bajo"]]} />
        </div>
        <Escena><DemandaRecarga r={d.recarga} /></Escena>
      </div>
    ),
  },
  {
    id: "emplazamiento",
    pregunta: "¿Dónde ponemos la estación solar?",
    titulo: "El emplazamiento",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Donde no llega *la sombra.*" />
          <Texto>
            La estación solar no va donde más energía se pide: allí los edificios tapan casi todo el sol de invierno. La
            ponemos en {d.emplazamiento.direccion}, junto al metro Colosseo, con {num(d.emplazamiento.anclajes)} anclajes. Las barras son la parte
            del sol de invierno que le tapan los edificios a cada candidata.
          </Texto>
        </div>
        <Escena><Sombra candidatas={d.candidatas} /></Escena>
      </div>
    ),
  },
  {
    id: "diseno",
    pregunta: "¿Qué lleva dentro?",
    titulo: "El diseño de la estación",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Un panel y *una batería.*" />
          <Texto>
            El panel produce a mediodía y los patinetes se cargan por la tarde: la batería guarda la energía entre medias. Así la
            estación no necesita la red en febrero, ni con un 40 % menos de sol. La luz que ahorra vale solo {num(d.diseno.red_anual)} € al año:
            compensa cuando evita llevar un cable de la red eléctrica hasta la estación. Las demás estaciones van a la red; esta
            lleva panel aunque no sea rentable, porque el enunciado pide una estación autónoma.
          </Texto>
          <Cifras items={[["445 W", "un panel solar"], [`${num(d.diseno.bateria)} kWh`, "de batería"], [`${num(d.diseno.inversion)} €`, "de inversión"]]} />
        </div>
        <Escena><DiaEstacion dia={d.dia} /></Escena>
      </div>
    ),
  },
  {
    id: "calle",
    pregunta: "¿Cabe de verdad ahí?",
    titulo: "A pie de calle",
    capitulo: "Energía",
    contenido: (d) => {
      const c = d.decisiones.calle;
      return (
        <div className="dos-columnas">
          <div>
            <Titular texto="Las estaciones, *a pie de calle*" />
            <Texto>
              Dibujamos las estaciones a escala sobre el callejero para comprobar el espacio disponible y detectar cruces
              con edificios.
            </Texto>
            <Cifras items={[
              [`De ${num(c.dentro_antes)} a ${num(c.dentro)}`, "cruces con huellas de edificios tras el ajuste"],
              [pc(c.libre_mediana, 0), "del suelo libre a su alrededor, en la estación típica"],
            ]} />
          </div>
          <Escena className="foto-calle">
            <figure>
              <img src={fotoCalle} alt="Maqueta 3D de la estación de Via del Colosseo, 10 entre los edificios del mapa" />
              <figcaption>La estación solar de {d.emplazamiento.direccion}, en el mapa 3D.</figcaption>
              <p className="nota-calle">
                {c.bajo_cubierta === 1 && <>Un cruce corresponde a la cubierta de Termini. </>}
                {c.revisar.length > 0 && <>{c.revisar.join(" y ")} {c.revisar.length === 1 ? "requiere" : "requieren"} reubicación.</>}
              </p>
            </figure>
          </Escena>
        </div>
      );
    },
  },
  {
    id: "a-pie",
    pregunta: "¿Y si miramos las calles de verdad?",
    titulo: "Andando",
    capitulo: "Alternativas",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Andando, *la red cambia.*" />
          <Texto>
            Si la distancia se mide por las calles y no en línea recta, cada estación alcanza menos. Estaciones que hacen falta
            para el {num(d.objetivo)} % de los viajes, según la distancia máxima hasta la estación:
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
                    {[300, 400, 500].map((u) => <td key={u}>{dist === "recta" && u === d.red.radio ? num(d.red.k) : celda84(d, dist, u)}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="nota">
              Nuestra red es la de {num(d.red.radio)} m en línea recta ({num(d.red.k)} estaciones).
              —: no encontramos ninguna red que llegue.
            </p>
          </Aparece>
        </div>
        <Escena><RectaPie /></Escena>
      </div>
    ),
  },
  {
    id: "cargadores",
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
              {d.cargadores && <>En el año simulado con demanda estable se atiende el {pc(d.cargadores.servicio_anual_pct, 1)}
                {" "}de los viajes cubiertos con ambas políticas. Con un 25 % más de demanda, el servicio baja al {pc(d.cargadores.servicio_estres_pct, 1)}.</>}
            </Texto>
            {r && <Cifras items={[[num(r.ajustada.cargadores), `cargadores en vez de ${num(r.anclaje.cargadores)}`], [`${num(r.ajustada.potencia_kw, 1)} kW`, `de potencia en vez de ${num(r.anclaje.potencia_kw, 1)} kW`]]} />}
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
    id: "conclusiones",
    pregunta: "¿Con qué nos quedamos?",
    titulo: "Conclusiones",
    capitulo: "Demo y cierre",
    contenido: (d) => (
      <div className="una-columna">
        <Titular texto="Tres preguntas, *tres respuestas.*" />
        <div className="tres">
          {[
            ["Movilidad", `${num(d.red.k)} estaciones`, `Con ${num(d.inventario.flota)} patinetes y ${num(d.inventario.anclajes)} anclajes se sirve el ${pc(d.inventario.pct)} de los viajes con estación cerca.`],
            ["Consumo", `${num(d.consumo.a_kwh_dia, 1)} kWh al día`, "Es poca energía: basta un cargador por estación."],
            ["Recarga", "445 W y 4 kWh", `En ${d.emplazamiento.direccion}, un panel y una batería bastan todo el año. Las demás estaciones, a la red.`],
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

