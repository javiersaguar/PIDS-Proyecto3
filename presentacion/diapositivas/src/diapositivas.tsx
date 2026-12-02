// Contenido de cada lámina. Todas las cifras salen de datos.json (resultados de los notebooks).
// Una idea por lámina: titular, una o dos frases, como mucho tres cifras y una escena animada.
import type { ReactNode } from "react";
import { motion } from "motion/react";
import { Aparece, Contador, useEstatico } from "./animacion";
import { Anclarse, Balanza, Cargadores, DiaEstacion, Radio, RectaPie, Sombra } from "./escenas";
import { Conciliacion, CurvaFlota, DemandaRecarga, Embudo, MapaRed } from "./graficos";
import type { Datos } from "./tipos";
import { num, pc } from "./tipos";

export const CAPITULOS = ["Problema", "Red", "Operación", "Energía", "Alternativas", "Demo y cierre"] as const;
export type Capitulo = (typeof CAPITULOS)[number];
export type Diapositiva = { id: string; titulo: string; capitulo: Capitulo; contenido: (d: Datos) => ReactNode; portada?: boolean };

// Titular grande y fino que se descubre de izquierda a derecha.
function Titular({ texto, grande }: { texto: string; grande?: boolean }) {
  const estatico = useEstatico();
  return (
    <motion.h1 className={grande ? "titular grande" : "titular"}
      initial={estatico ? false : { clipPath: "inset(-10% 100% -10% 0)" }} animate={{ clipPath: "inset(-10% -2% -10% 0)" }}
      transition={{ duration: 1, ease: [0.65, 0, 0.35, 1] }}>
      {texto}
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
    contenido: (d) => (
      <div className="dos-columnas portada">
        <div>
          <Titular texto="Patinetes con estación en Roma." grande />
          <Texto retardo={0.7}>
            Dónde poner las estaciones, cuántos patinetes y anclajes hacen falta, cuánta energía piden y cómo es una estación
            que se carga con el sol.
          </Texto>
          <Aparece retardo={1.1}>
            <p className="autores">Javier Saguar · Alejandro Cuevas · Grupo 05</p>
          </Aparece>
        </div>
        <Escena retardo={0.3}>
          <MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="lineas" retardo={0.3} />
        </Escena>
      </div>
    ),
  },
  {
    id: "reto",
    titulo: "El reto",
    capitulo: "Problema",
    contenido: () => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Del aparcamiento libre a la estación." />
          <ol className="preguntas">
            {[
              ["Movilidad", "dónde van las estaciones y cuántos patinetes y anclajes llevan."],
              ["Consumo", "cuánta energía hay que reponer cada día."],
              ["Recarga", "cómo se alimenta una estación con paneles y batería."],
            ].map(([t, x], i) => (
              <Aparece key={t} retardo={0.6 + 0.2 * i}>
                <li><b>{t}:</b> {x}</li>
              </Aparece>
            ))}
          </ol>
        </div>
        <Escena><Anclarse /></Escena>
      </div>
    ),
  },
  {
    id: "datos",
    titulo: "Los datos",
    capitulo: "Problema",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Un mes de viajes reales." />
          <Texto>
            Los viajes de Helbiz en Roma en febrero de 2021, con el toque de queda de la pandemia. Cada regla de limpieza
            deja fuera los viajes que no son un trayecto real.
          </Texto>
          <Cifras items={[[num(d.embudo.elegibles), "viajes para diseñar"], [num(d.embudo.brutos), "registros de partida"]]} />
        </div>
        <Escena><Embudo e={d.embudo} /></Escena>
      </div>
    ),
  },
  {
    id: "radio",
    titulo: "El objetivo de cobertura",
    capitulo: "Red",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`${num(d.red.radio)} metros, el ${num(d.objetivo)} %.`} />
          <Texto>
            La norma de Toronto pide tener el servicio a menos de 400 m andando para el 90 % de la población. En Roma, 400 m a
            pie son unos 300 m en línea recta. Para que el 90 % de los orígenes y destinos tenga una estación así, la red debe
            cubrir el {num(d.objetivo)} % de los viajes por los dos extremos.
          </Texto>
        </div>
        <Escena><Radio radio={d.red.radio} /></Escena>
      </div>
    ),
  },
  {
    id: "red",
    titulo: "La red",
    capitulo: "Red",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`${num(d.red.k)} estaciones.`} />
          <Texto>
            Un modelo de optimización elige la red más pequeña que cumple el objetivo, con las estaciones separadas al menos
            375 m. El tamaño de cada punto es el número de anclajes.
          </Texto>
          <Cifras items={[[pc(d.red.pct), "de los viajes, con los dos extremos cubiertos"], [pc(d.red.extremos), "de los orígenes y destinos a 300 m"]]} />
        </div>
        <Escena><MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="anclajes" retardo={0.2} /></Escena>
      </div>
    ),
  },
  {
    id: "flota",
    titulo: "Flota y anclajes",
    capitulo: "Operación",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`${num(d.inventario.flota)} patinetes y ${num(d.inventario.anclajes)} anclajes.`} />
          <Texto>
            Simulamos el mes con las solicitudes reales a su hora. Con {num(d.inventario.flota)} patinetes y {num(d.flota.rebalanceo)} traslados
            cada noche se atiende el {pc(d.inventario.pct)} de los viajes cubiertos; sin traslados, el {pc(d.cierre.sin_reb_pct)}.
          </Texto>
        </div>
        <Escena><CurvaFlota f={d.flota} /></Escena>
      </div>
    ),
  },
  {
    id: "operacion",
    titulo: "Qué se pierde",
    capitulo: "Operación",
    contenido: (d) => {
      const c = Object.fromEntries(d.asignacion.conciliacion.map((f) => [f.resultado, f]));
      return (
        <div className="una-columna">
          <Titular texto="Se pierde por cobertura, no por patinetes." />
          <Texto>
            De {num(d.embudo.elegibles)} solicitudes, {num(c.atendido.viajes)} se atienden. Casi todas las demás no tienen una estación a
            menos de 300 m; faltan patinetes o plazas en muy pocas y ninguna se pierde por batería.
          </Texto>
          <Escena className="ancha"><Conciliacion filas={d.asignacion.conciliacion} /></Escena>
        </div>
      );
    },
  },
  {
    id: "energia",
    titulo: "La energía de la red",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Poca energía, y de tarde." />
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
    titulo: "El emplazamiento",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Donde no llega la sombra." />
          <Texto>
            La estación con más energía pierde casi todo el sol de invierno tras los edificios. Elegimos {d.emplazamiento.direccion},
            junto al metro Colosseo, con {num(d.emplazamiento.anclajes)} anclajes.
          </Texto>
        </div>
        <Escena><Sombra candidatas={d.candidatas} /></Escena>
      </div>
    ),
  },
  {
    id: "diseno",
    titulo: "El diseño de la estación",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Un módulo y una batería." />
          <Texto>
            El sol del mediodía se guarda para la tarde. Con un módulo de 445 W y una batería de {num(d.diseno.bateria)} kWh la estación
            no usa la red en febrero, ni con un 40 % menos de sol; sin batería no pasaría de la mitad de las horas.
          </Texto>
          <Cifras items={[["445 W", "un módulo"], [`${num(d.diseno.bateria)} kWh`, `batería (${num(d.diseno.bateria_util, 1)} útiles)`], [pc(d.diseno.autonomia_baja, 0), "de las horas sin red"]]} />
        </div>
        <Escena><DiaEstacion dia={d.dia} /></Escena>
      </div>
    ),
  },
  {
    id: "coste",
    titulo: "El coste",
    capitulo: "Energía",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Se paga por evitar la acometida." />
          <Texto>
            {num(d.diseno.inversion)} € de inversión y {num(d.diseno.anual)} € al año, frente a {num(d.diseno.red_anual)} € de cargar de la red.
            Evita {num(d.diseno.co2)} kg de CO₂ al año, a {num(d.diseno.eur_kg, 1)} € el kilo: compensa si ahorra llevar la red eléctrica
            hasta la estación, no por la energía.
          </Texto>
        </div>
        <Escena><Balanza anual={d.diseno.anual} red={d.diseno.red_anual} /></Escena>
      </div>
    ),
  },
  {
    id: "a-pie",
    titulo: "Andando",
    capitulo: "Alternativas",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Andando, la red cambia." />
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
    titulo: "Los cargadores",
    capitulo: "Alternativas",
    contenido: (d) => {
      const r = d.cargadores?.redes[0];
      return (
        <div className="dos-columnas">
          <div>
            <Titular texto="Un cargador por estación." />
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
    titulo: "Demo",
    capitulo: "Demo y cierre",
    contenido: () => (
      <div className="una-columna centrada">
        <Titular texto="Demo." grande />
        <Texto>Un día de operación en el mapa 3D de Roma, la energía de cada estación y el cierre de una de ellas.</Texto>
      </div>
    ),
  },
  {
    id: "conclusiones",
    titulo: "Conclusiones",
    capitulo: "Demo y cierre",
    contenido: (d) => (
      <div className="una-columna">
        <Titular texto="Lo que respondemos." />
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
      </div>
    ),
  },
];

