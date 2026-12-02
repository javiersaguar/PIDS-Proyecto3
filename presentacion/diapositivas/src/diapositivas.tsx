// Contenido de cada diapositiva. Todas las cifras salen de datos.json (resultados de los notebooks).
import type { CSSProperties, ReactNode } from "react";
import { motion } from "motion/react";
import { Aparece, Contador, Palabras, SUAVE, useEstatico } from "./animacion";
import { Conciliacion, CurvaFlota, DemandaRecarga, Embudo, MapaRed, Pareto, PerfilHorario } from "./graficos";
import type { Datos, Solucion } from "./tipos";
import { num, pc } from "./tipos";

export type Diapositiva = { id: string; titulo: string; contenido: (d: Datos) => ReactNode; portada?: boolean };

// Etiqueta con una raya que se estira, título palabra a palabra y entradilla.
function Cabecera({ etiqueta, titulo, entradilla }: { etiqueta: string; titulo: string; entradilla?: ReactNode }) {
  const estatico = useEstatico();
  return (
    <header>
      <div className="etiqueta">
        <motion.span className="raya" initial={estatico ? false : { scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ duration: 0.7, ease: SUAVE }} />
        <motion.span initial={estatico ? false : { opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.25, duration: 0.6, ease: SUAVE }}>
          {etiqueta}
        </motion.span>
      </div>
      <h2>
        <Palabras texto={titulo} retardo={0.15} />
      </h2>
      {entradilla && (
        <Aparece retardo={0.55}>
          <p className="entradilla">{entradilla}</p>
        </Aparece>
      )}
    </header>
  );
}

type Cifra = { valor: string; nombre: string; detalle?: string };

// Tarjetas de cifras: entran con muelle y el número cuenta hasta su valor.
function Cifras({ cifras, retardo = 0.4, columnas }: { cifras: Cifra[]; retardo?: number; columnas?: number }) {
  const estatico = useEstatico();
  return (
    <div className={`cifras${columnas === 1 ? " compactas" : ""}`} style={{ "--n": columnas ?? cifras.length } as CSSProperties}>
      {cifras.map((c, i) => {
        const r = retardo + 0.14 * i;
        return (
          <motion.div
            key={c.nombre}
            className="cifra"
            initial={estatico ? false : { opacity: 0, y: 50, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ delay: r, type: "spring", stiffness: 140, damping: 16 }}
          >
            <motion.span className="brillo" initial={estatico ? false : { scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ delay: r + 0.2, duration: 0.9, ease: SUAVE }} />
            <div className="valor">
              <Contador texto={c.valor} retardo={r + 0.1} />
            </div>
            <div className="nombre">{c.nombre}</div>
            {c.detalle && <div className="detalle">{c.detalle}</div>}
          </motion.div>
        );
      })}
    </div>
  );
}

// Lista de ideas: cada una entra desde la izquierda con su marca girando.
function Puntos({ items, retardo = 0.6 }: { items: ReactNode[]; retardo?: number }) {
  const estatico = useEstatico();
  return (
    <ul className="puntos">
      {items.map((t, i) => (
        <motion.li key={i} initial={estatico ? false : { opacity: 0, x: -40 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: retardo + 0.18 * i, duration: 0.7, ease: SUAVE }}>
          <motion.span className="marca" initial={estatico ? false : { rotate: -135, scale: 0 }} animate={{ rotate: 45, scale: 1 }} transition={{ delay: retardo + 0.18 * i + 0.1, type: "spring", stiffness: 260, damping: 14 }} />
          {t}
        </motion.li>
      ))}
    </ul>
  );
}

// Tarjetas que se abaten en 3D al entrar.
function Tarjetas({ items, retardo = 0.5 }: { items: [string, ReactNode][]; retardo?: number }) {
  const estatico = useEstatico();
  return (
    <div className="cuerpo tarjetas" style={{ alignContent: "center" }}>
      {items.map(([t, p], i) => (
        <motion.div
          key={t}
          className="tarjeta"
          style={{ transformPerspective: 1200, transformOrigin: "50% 0%" }}
          initial={estatico ? false : { opacity: 0, rotateX: -75, y: 30 }}
          animate={{ opacity: 1, rotateX: 0, y: 0 }}
          transition={{ delay: retardo + 0.14 * i, type: "spring", stiffness: 90, damping: 14 }}
        >
          <h3>{t}</h3>
          <p>{p}</p>
        </motion.div>
      ))}
    </div>
  );
}

// Cifras grandes en fila para la portada y el cierre.
function Marcador({ items, retardo }: { items: [string, string][]; retardo: number }) {
  const estatico = useEstatico();
  return (
    <div className="marcador">
      {items.map(([valor, nombre], i) => (
        <motion.div key={nombre} initial={estatico ? false : { opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: retardo + 0.15 * i, duration: 0.8, ease: SUAVE }}>
          <div className="valor">
            <Contador texto={valor} retardo={retardo + 0.15 * i} duracion={2} />
          </div>
          <div className="nombre">{nombre}</div>
        </motion.div>
      ))}
    </div>
  );
}

// Texto con **negritas** (las conclusiones de la fase 3 vienen así).
function Negritas({ texto }: { texto: string }) {
  return <>{texto.split("**").map((t, i) => (i % 2 ? <strong key={i}>{t}</strong> : t))}</>;
}

// Título en negrita y la primera frase que lo sigue.
function primeraFrase(t: string) {
  const fin = t.lastIndexOf("**") + 2;
  const resto = t.slice(fin);
  const punto = resto.search(/[.;:](\s|$)/);
  return t.slice(0, fin) + (punto >= 0 ? resto.slice(0, punto) + "." : resto);
}

// Celda de la matriz de T101: estaciones y estado de la meta.
const MARCA_ESTADO: Record<string, string> = { cumple: "✓", "inviable demostrada": "✕", "búsqueda sin solución": "—" };
function CeldaSolucion({ s }: { s?: Solucion }) {
  if (!s) return <td className="vacia">·</td>;
  return (
    <td className={`estado-${s.estado === "cumple" ? "ok" : "no"}`} title={s.estado}>
      <span className="marca-estado" aria-hidden="true">{MARCA_ESTADO[s.estado] ?? "?"}</span>{" "}
      {s.estado === "cumple" ? num(s.estaciones ?? 0) : s.pct !== null ? pc(s.pct, 0) : "—"}
      <span className="lector">{` ${s.estado}`}</span>
    </td>
  );
}

// Lista de diapositivas, en el orden en que se proyectan. Para quitar una, se borra su bloque
// { id, titulo, contenido }; para moverla, se corta y se pega en otra posición. Para añadir una,
// se copia esta plantilla donde toque (los números de página y los puntos se ajustan solos):
//
//   {
//     id: "nueva",                       // identificador único, sin espacios
//     titulo: "Título corto",            // lo leen los lectores de pantalla y los puntos de abajo
//     contenido: (d) => (                // d: cifras de datos.json (tipos.ts dice qué hay)
//       <>
//         <Cabecera etiqueta="Fase X · Tema" titulo="Frase que resume la diapositiva" entradilla="Texto opcional" />
//         <div className="cuerpo dos">    {/* dos columnas; "dos-iguales" las hace iguales */}
//           <Puntos items={[<>Idea con <strong>énfasis</strong></>, <>Otra idea: {num(d.red.k)} estaciones</>]} />
//           <Cifras columnas={1} cifras={[{ valor: pc(d.inventario.pct), nombre: "atendidos", detalle: "con 400 patinetes" }]} />
//         </div>
//       </>
//     ),
//   },
//
// Otras piezas: <Tarjetas items={[["Título", "Texto"], …]} />, <Aparece retardo={0.5}>…</Aparece>
// para que cualquier bloque entre animado, y los gráficos de graficos.tsx (MapaRed, CurvaFlota…).
export const DIAPOSITIVAS: Diapositiva[] = [
  {
    id: "portada",
    titulo: "Portada",
    portada: true,
    contenido: (d) => (
      <>
        <div className="fondo-mapa">
          <MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="fondo" retardo={0.4} />
        </div>
        <div className="portada-texto">
          <Aparece>
            <div className="etiqueta">PIDS · Proyecto 3 · Grupo 05</div>
          </Aparece>
          <h1>
            <Palabras texto="Estaciones de recarga" retardo={0.2} paso={0.09} />
            <br />
            <span className="degradado">
              <Palabras texto="para patinetes en Roma" retardo={0.45} paso={0.09} />
            </span>
          </h1>
          <Aparece retardo={1}>
            <p className="entradilla">Matrices origen-destino, red de estaciones y tamaño de la flota a partir de los viajes de Helbiz en febrero de 2021</p>
          </Aparece>
          <Marcador
            retardo={1.3}
            items={[
              [num(d.embudo.elegibles), "viajes válidos"],
              [num(d.red.k), `estaciones a ${num(d.red.radio)} m`],
              [num(d.flota.minima), "patinetes"],
            ]}
          />
          <Aparece retardo={1.9} className="autores">
            Javier Saguar · Alejandro Cuevas
          </Aparece>
        </div>
      </>
    ),
  },
  {
    id: "problema",
    titulo: "El problema",
    contenido: () => (
      <>
        <Cabecera
          etiqueta="El encargo"
          titulo="Todos los patinetes, anclados a una estación"
          entradilla="El Ayuntamiento no deja aparcar en la acera. Hay que decidir cuántas estaciones poner, dónde, con cuántos anclajes y con cuántos patinetes."
        />
        <div className="cuerpo dos-iguales">
          <Puntos
            items={[
              <><strong>Pocas estaciones</strong> y muchos patinetes en cada una</>,
              <><strong>Estación cerca</strong> del origen de cada viaje</>,
              <><strong>Estación cerca</strong> del destino de cada viaje</>,
              <><strong>Pocos patinetes</strong> en el sistema</>,
              <><strong>Mucho uso</strong> de cada patinete</>,
            ]}
          />
          <Aparece retardo={1.6} className="tarjeta destacada">
            <h3>Los objetivos chocan</h3>
            <p>
              Menos estaciones obligan a andar más, y menos patinetes dejan viajes sin atender. La solución es un compromiso: fijamos el criterio antes de mirar el resultado,
              con una norma de acceso publicada, y comprobamos la red semana a semana.
            </p>
          </Aparece>
        </div>
      </>
    ),
  },
  {
    id: "datos",
    titulo: "Datos",
    contenido: (d) => {
      const semanas = [...d.embudo.semanas].sort((a, b) => a.elegibles - b.elegibles);
      const [baja, alta] = [semanas[0], semanas[semanas.length - 1]];
      return (
        <>
          <Cabecera
            etiqueta="Fase 0 · Datos"
            titulo={`${num(d.embudo.elegibles)} viajes válidos de ${num(d.embudo.brutos)}`}
            entradilla="La limpieza solo quita lo que no es un viaje: desbloqueos sin moverse, recorridos de pocos metros y duraciones o velocidades imposibles."
          />
          <div className="cuerpo dos">
            <Embudo e={d.embudo} />
            <Cifras
              retardo={1}
              cifras={[
                { valor: "28 días", nombre: "Febrero completo", detalle: "con todo el mes se diseña y se dimensiona" },
                { valor: num(alta.elegibles), nombre: `viajes en la ${alta.semana}.ª semana`, detalle: `la de más demanda, frente a ${num(baja.elegibles)} en la ${baja.semana}.ª` },
              ]}
            />
          </div>
        </>
      );
    },
  },
  {
    id: "demanda",
    titulo: "Cuándo se viaja",
    contenido: (d) => {
      const pico = d.perfil.horas[d.perfil.laborable.indexOf(Math.max(...d.perfil.laborable))];
      return (
        <>
          <Cabecera etiqueta="Fase 0 · Exploración" titulo="Dos formas de usar el patinete" />
          <div className="cuerpo dos">
            <PerfilHorario p={d.perfil} />
            <Puntos
              retardo={1.2}
              items={[
                <>Entre semana hay una <strong>punta de mañana de 7 a 10 h</strong> y el máximo llega a las <strong>{pico} h</strong>.</>,
                <>El fin de semana no hay punta de mañana: el uso sube hasta media tarde y se mantiene hasta la noche.</>,
                <>El centro recibe patinetes por la mañana y los devuelve por la tarde, pero no del todo: hace falta rebalancear.</>,
              ]}
            />
          </div>
        </>
      );
    },
  },
  {
    id: "od",
    titulo: "Matrices origen-destino",
    contenido: (d) => (
      <>
        <Cabecera
          etiqueta="Fase 1 · Matrices O-D"
          titulo="Una demanda repartida, de viajes cortos"
          entradilla="Matrices en celdas H3, por municipios y zonas urbanísticas, por franja horaria y por tipo de día."
        />
        <div className="cuerpo" style={{ alignContent: "center" }}>
          <Cifras
            retardo={0.7}
            cifras={[
              { valor: num(d.od.pares), nombre: "pares de celdas con viajes", detalle: `${num(d.od.viajes)} viajes de febrero, H3 de resolución 8` },
              { valor: pc(d.od.pct_intrazonal), nombre: "no salen de su celda", detalle: "parte empezaría y acabaría en la misma estación" },
              { valor: pc(d.od.pct_top20), nombre: "en los 20 pares más fuertes", detalle: "no hay unos pocos corredores dominantes" },
              { valor: num(d.od.asimetria, 3), nombre: "índice de asimetría", detalle: `frente a ${num(d.od.asimetria_azar, 3)} si ida y vuelta fuesen al azar` },
            ]}
          />
        </div>
      </>
    ),
  },
  {
    id: "metodos",
    titulo: "Cómo se elige la red",
    contenido: () => (
      <>
        <Cabecera
          etiqueta="Fase 1 · Localización"
          titulo="Cuatro métodos con las mismas reglas"
          entradilla="Mismos candidatos (celdas H3 de resolución 9 con demanda), mismos viajes y misma definición: un viaje está cubierto si su origen y su destino tienen estación dentro del radio."
        />
        <Tarjetas
          retardo={0.8}
          items={[
            ["K-medoids y K-means", "Líneas base: agrupan los extremos de los viajes para cada número de estaciones."],
            ["Cobertura de conjuntos (LSCP)", "El mínimo de estaciones que cubre un porcentaje fijado de los viajes. MILP con HiGHS."],
            ["p-mediana", "Con un número fijo de estaciones, la menor distancia total de acceso."],
            ["Cobertura máxima (MCLP)", "Con un número fijo de estaciones, el máximo de viajes con los dos extremos cubiertos."],
          ]}
        />
      </>
    ),
  },
  {
    id: "pareto",
    titulo: "Frente de Pareto",
    contenido: (d) => {
      const alt = d.finalistas.find((f) => f.rol === "radio_menor");
      return (
        <>
          <Cabecera etiqueta="Fase 1 · Elección de la red" titulo={`${num(d.red.k)} estaciones a ${num(d.red.radio)} m`} />
          <div className="cuerpo dos">
            <Pareto redes={d.pareto} finalistas={d.finalistas} elegida={d.red.id} objetivo={d.objetivo} />
            <Puntos
              retardo={1.4}
              items={[
                <>Criterio fijado antes: <strong>el mínimo de estaciones que cubre el {d.objetivo} %</strong> de los viajes, con origen y destino cubiertos.</>,
                <>La norma de la TTC inspira el objetivo del 90 % de extremos a 400 m andando. Con la aproximación de <strong>300 m en línea recta</strong>, la red cubre el {pc(d.red.extremos)} de los extremos y el {pc(d.red.pct, 2)} de los viajes.</>,
                alt && <>Con {num(alt.radio)} m harían falta {num(alt.k)} estaciones ({num(alt.k - d.red.k)} más) para la misma cobertura.</>,
                <>Las estaciones quedan a 375 m como mínimo para no pisarse. La red se contrasta con rutas a pie en dos sectores con barreras y día a día.</>,
              ].filter(Boolean)}
            />
          </div>
        </>
      );
    },
  },
  {
    id: "red",
    titulo: "La red elegida",
    contenido: (d) => (
      <>
        <Cabecera etiqueta="Fase 1 · Red elegida" titulo="Dónde van las estaciones y por dónde se viaja" />
        <div className="cuerpo dos-iguales">
          <MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="lineas" retardo={0.3} />
          <Puntos
            retardo={1.4}
            items={[
              <>Las líneas son los <strong>{num(d.lineas.length)} pares de estaciones</strong> con más viajes atendidos; el tamaño del punto, las salidas de cada estación.</>,
              <>Los diez pares más fuertes solo suman el <strong>{pc(d.asignacion.pct_top10)}</strong> de los viajes: no hay líneas que tratar aparte.</>,
              <>El <strong>{pc(d.asignacion.pct_circulares)}</strong> de los viajes vuelve a la misma estación.</>,
              <>El saldo de la mañana y el de la tarde tienen un Spearman de {num(d.asignacion.spearman, 2)}: parte de lo que entra por la mañana sale por la tarde, y el resto lo corrige el rebalanceo nocturno.</>,
            ]}
          />
        </div>
      </>
    ),
  },
  {
    id: "asignacion",
    titulo: "Qué pasa con cada viaje",
    contenido: (d) => {
      const c = Object.fromEntries(d.asignacion.conciliacion.map((f) => [f.resultado, f]));
      return (
        <>
          <Cabecera
            etiqueta="Fase 1 · Asignación (T31)"
            titulo="Cada solicitud de febrero tiene un único resultado"
            entradilla="Cada viaje va a la estación más cercana de cada extremo; si falta patinete o hueco, se desvía a otra dentro del radio. Esta tabla es la entrada de la fase de consumo."
          />
          <div className="cuerpo" style={{ alignContent: "center", gap: 56 }}>
            <Conciliacion filas={d.asignacion.conciliacion} />
            <Cifras
              retardo={1.6}
              cifras={[
                { valor: pc((100 * c.atendido.viajes) / (c.atendido.viajes + c.sin_patinete.viajes + c.sin_anclaje.viajes)), nombre: "de los viajes cubiertos se atienden", detalle: "con la capacidad limitada de cada estación" },
                { valor: `${num(d.asignacion.acceso_medio)} m`, nombre: "de acceso medio en el origen", detalle: "en línea recta hasta la estación" },
                { valor: num(d.asignacion.pares), nombre: "pares de estaciones con viajes", detalle: "una red muy repartida" },
              ]}
            />
          </div>
        </>
      );
    },
  },
  {
    id: "inventario",
    titulo: "Stock y anclajes",
    contenido: (d) => (
      <>
        <Cabecera
          etiqueta="Fase 1 · Inventario (T32)"
          titulo="Cada estación, dimensionada para su día malo"
          entradilla={`Los anclajes cubren el P${Math.round(100 * d.inventario.cuantil)} de los días de cada estación y la flota de ${num(d.inventario.flota)} patinetes se reparte en proporción. Se simula el mes con reserva del anclaje de destino, desvíos y ${d.inventario.rebalanceo} recolocaciones por noche.`}
        />
        <div className="cuerpo dos-iguales">
          <MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="anclajes" retardo={0.4} />
          <Cifras
            columnas={1}
            retardo={1}
            cifras={[
              { valor: num(d.inventario.anclajes), nombre: "anclajes", detalle: `de ${Math.min(...d.estaciones.map((e) => e.anclajes))} a ${Math.max(...d.estaciones.map((e) => e.anclajes))} por estación (tamaño del punto)` },
              { valor: pc(d.inventario.pct), nombre: "atendidos en febrero", detalle: `${pc(d.inventario.sin_desvio)} sin desvíos` },
              { valor: pc(d.inventario.peor_semana.pct), nombre: `en la ${d.inventario.peor_semana.semana}.ª semana`, detalle: "la peor, con la misma red y flota" },
            ]}
          />
        </div>
      </>
    ),
  },
  {
    id: "flota",
    titulo: "Tamaño de la flota",
    contenido: (d) => {
      const peor = d.flota.semanas.filter((r) => r.flota === d.flota.minima).sort((a, b) => a.pct - b.pct)[0];
      return (
        <>
          <Cabecera etiqueta="Fase 1 · Flota (T34)" titulo={`${num(d.flota.minima)} patinetes bastan; más, empeoran`} />
          <div className="cuerpo dos">
            <CurvaFlota f={d.flota} />
            <Puntos
              retardo={2.6}
              items={[
                <>Con los {num(d.flota.anclajes)} anclajes, <strong>{num(d.flota.minima)} patinetes</strong> son la flota más pequeña que atiende el {d.flota.objetivo} % de los viajes cubiertos.</>,
                <>Por encima del máximo, las estaciones se llenan y no hay dónde dejar el patinete: <strong>flota y anclajes se dimensionan juntos</strong>.</>,
                <>El rebalanceo nocturno vale unos {num(d.cierre.reb_pct - d.cierre.sin_reb_pct)} puntos de servicio.</>,
                peor && <>En la {peor.semana}.ª semana, la de menos servicio, {num(d.flota.minima)} patinetes atienden el {pc(peor.pct)}.</>,
              ].filter(Boolean)}
            />
          </div>
        </>
      );
    },
  },
  {
    id: "operacion",
    titulo: "Operación de la red",
    contenido: (d) => (
      <>
        <Cabecera
          etiqueta="Fase 1 · Cierre de movilidad (T33–T39)"
          titulo="La red aguanta la operación"
          entradilla="Con la misma flota y anclajes se prueban el rebalanceo, la batería, el acceso de las zonas peor servidas y el cierre de estaciones críticas."
        />
        <Tarjetas
          retardo={0.5}
          items={[
            ["Rebalanceo (T33)", <>{d.cierre.limite} traslados por noche suben el servicio del {pc(d.cierre.sin_reb_pct)} al {pc(d.cierre.reb_pct)}. La regla de beneficio marginal recorre {num(d.cierre.marginal_km)} km menos en el mes y atiende {num(d.cierre.marginal_viajes)} viajes más.</>],
            ["Batería (T35)", <>Con carga en cada anclaje no limita: {num(d.cierre.doble_rechazos)} rechazos con el doble de consumo. Sin cargar en la estación, falla a los {num(d.cierre.sin_recarga_dias, 1)} días y el servicio del mes cae al {pc(d.cierre.sin_recarga_pct)}.</>],
            ["Acceso y cierres (T37–T38)", <>Cambiar {d.cierre.cambios_equidad} estaciones sube {num(d.cierre.equidad_pp, 1)} puntos las zonas peor servidas. Cerrar las cinco estaciones críticas cuesta {num(d.cierre.perdida_elegida)} viajes; cambiar {d.cierre.cambios_redundante} lo deja en {num(d.cierre.perdida_redundante)}.</>],
            ["Recarga (T39)", <>La red elegida pide {num(d.cierre.kwh_dia, 1)} kWh al día y {num(d.cierre.pico_kw, 1)} kW de pico en toda la red: demanda pequeña y repartida.</>],
          ]}
        />
      </>
    ),
  },
  {
    id: "consumo",
    titulo: "Consumo de la flota",
    contenido: (d) => (
      <>
        <Cabecera
          etiqueta="Fase 2 · Consumo"
          titulo={`${num(d.consumo.a_kwh_dia, 0)} kWh al día para toda la red`}
          entradilla="La energía de cada viaje atendido se reparte en la estación donde se deja el patinete. Dos modelos: el de referencia del enunciado (A) y uno físico con el desnivel (B)."
        />
        <div className="cuerpo" style={{ alignContent: "center" }}>
          <Cifras
            retardo={0.7}
            cifras={[
              { valor: `${num(d.consumo.a_wh_km, 1)} Wh/km`, nombre: "modelo de referencia (A)", detalle: "con el que se dimensiona la recarga" },
              { valor: `${num(d.consumo.a_kwh_dia, 1)} kWh`, nombre: "al día en toda la red con A", detalle: "febrero, viajes atendidos" },
              { valor: `${num(d.consumo.b_kwh_dia, 1)} kWh`, nombre: "al día con el modelo físico (B)", detalle: d.consumo.cambia_estacion ? "cambia la estación de mayor energía, no el orden general" : "misma estación de mayor energía" },
            ]}
          />
        </div>
      </>
    ),
  },
  {
    id: "recarga",
    titulo: "Demanda de recarga",
    contenido: (d) => {
      const r = d.recarga;
      return (
        <>
          <Cabecera etiqueta="Fase 3 · Demanda por estación (T50)" titulo="La recarga llega cuando el sol se va" />
          <div className="cuerpo dos">
            <DemandaRecarga r={r} />
            <Puntos
              retardo={2.4}
              items={[
                <>Reponer lo que gastan los viajes pide <strong>{num(r.kwh_dia, 1)} kWh al día</strong> a la red, con un pico de {num(r.pico_kw, 1)} kW para las {r.estaciones} estaciones (cargador con η = {num(r.eta, 2)}).</>,
                <>El <strong>{pc(r.fuera_sol_pct, 0)}</strong> de esa energía llega con el sol bajo: sin batería, más de la mitad no coincidiría con los paneles.</>,
                <>Con un cargador en cada anclaje nadie espera: como mucho cargan {r.simultaneas} patinetes a la vez. Con uno de cada cuatro esperarían {num(r.espera_c25)} sesiones, {num(r.espera_c25_min, 0)} min de media.</>,
                <>T50 prioriza por demanda la candidata <strong>{r.elegida.id.slice(-9, -4)}</strong>, con {num(r.elegida.kwh, 1)} kWh en febrero. T51 compara la superficie y la sombra para elegir dónde diseñar.</>,
              ]}
            />
          </div>
        </>
      );
    },
  },
  {
    id: "emplazamiento",
    titulo: "Emplazamiento y producción",
    contenido: ({ emplazamiento: e }) => (
      <>
        <Cabecera etiqueta="Fase 3 · T51–T53" titulo="La marquesina de Via del Colosseo"
          entradilla="Emplazamiento de diseño para la red de referencia de 300 m." />
        <Tarjetas items={[
          ["Demanda", <>{e.direccion} · {e.anclajes} anclajes y {num(e.demanda, 2)} kWh AC en febrero.</>],
          ["Sombra", <>{pc(e.sombra, 2)} de la directa de cielo despejado en febrero queda bajo el horizonte de edificios calculado.</>],
          ["Disposición preliminar", <>{e.modulos} módulos al sur, {num(e.kwp, 2)} kWp con márgenes y separación entre filas. Falta comprobar el espacio en obra.</>],
          ["Producción de referencia", <>{num(e.febrero_kwh_kwp, 1)} kWh AC por kWp en el febrero típico de PVWatts. T54 calculará cuánta energía coincide con la demanda.</>],
        ]} />
      </>
    ),
  },
  {
    id: "diseno",
    titulo: "Paneles y batería",
    contenido: ({ diseno: s }) => (
      <>
        <Cabecera etiqueta="Fase 3 · Balance horario y diseño (T54–T55)" titulo="Un módulo y la batería más pequeña"
          entradilla="Diseño más pequeño que sirve las horas con demanda sin red, con un 40 % menos de sol." />
        <Cifras
          columnas={4}
          cifras={[
            { valor: `${s.modulos}`, nombre: s.modulos === 1 ? "Módulo de 445 W" : "Módulos de 445 W", detalle: `${num(s.kwp, 3)} kWp · ${num(s.m2, 1)} m²` },
            { valor: `${num(s.bateria)} kWh`, nombre: "Batería", detalle: `${num(s.bateria_util, 1)} útiles · ${num(s.bateria_kw)} kW` },
            { valor: pc(s.autonomia_baja, 0), nombre: "Horas autónomas", detalle: "Febrero, con sol −40 %" },
            { valor: num(s.red_baja, 1), nombre: "kWh de red en febrero", detalle: `Vierte ${num(s.vertido, 0)} kWh` },
          ]}
        />
        <Puntos
          retardo={1.2}
          items={[
            <>Sin batería no se pasa del <strong>{pc(s.sin_bateria_max, 0)}</strong> de las horas activas aunque se llene la marquesina: la demanda es de tarde.</>,
            <>La batería decide: en febrero bastarían {num(s.util_95, 1)} kWh útiles, pero <strong>diciembre pide {num(s.util_dic, 1)}</strong>.</>,
          ]}
        />
      </>
    ),
  },
  {
    id: "robustez",
    titulo: "Robustez y coste",
    contenido: ({ diseno: s }) => (
      <>
        <Cabecera etiqueta="Fase 3 · T56–T60" titulo="Aguanta el invierno, pero no se paga con la energía" />
        <Tarjetas items={[
          ["Carga con el sol (T56)", <>Con una reserva de patinetes listos se pierden {s.rechazos_res} viajes por batería ({s.rechazos_inm} con carga inmediata). Sin batería fija, la autonomía sube del {pc(s.aut_inm, 0)} al {pc(s.aut_res, 0)}.</>],
          ["Año típico (T58)", <>{s.meses_no_autonomos === 0 ? "Ningún mes" : `${s.meses_no_autonomos} meses`} deja de ser autónomo, ni con un 40 % menos de sol.</>],
          ["Días difíciles (T60)", <>Solo con +25 % de demanda y −40 % de sol a la vez quedan {num(s.estres_kwh, 1)} kWh sin servir, el {s.estres_dia}. Un segundo módulo lo evita.</>],
          ["Coste y CO₂ (T59)", <>{num(s.inversion)} € de inversión y {num(s.anual)} €/año frente a {num(s.red_anual)} € de la red. Evita {num(s.co2, 0)} kg de CO₂ al año ({num(s.eur_kg, 0)} €/kg): compensa si evita una acometida.</>],
        ]} />
      </>
    ),
  },
  {
    id: "acogida",
    titulo: "Criterios de acogida",
    contenido: ({ acogida }) => {
      const [referencia, recomendada] = acogida.disenos;
      const { desde, hasta } = acogida.efectos[0];
      return (
        <>
          <Cabecera
            etiqueta="Movilidad · Sensibilidad T87–T93"
            titulo="¿Cuántas estaciones exige el acceso?"
            entradilla="Redes de diseño para febrero. La última columna mide la energía diaria en batería."
          />
          <div className="comparacion-acogida">
            <table aria-label="Redes de diseño y referencia de 300 metros">
              <thead>
                <tr>
                  <th scope="col">Criterio</th>
                  <th scope="col">Estaciones</th>
                  <th scope="col">Cubiertos</th>
                  <th scope="col">Atendidos</th>
                  <th scope="col">Patinetes</th>
                  <th scope="col">Anclajes</th>
                  <th scope="col">kWh/día</th>
                </tr>
              </thead>
              <tbody>
                {acogida.disenos.map((red) => (
                  <tr key={red.criterio} className={red.criterio === "r400" ? "recomendada" : undefined}>
                    <th scope="row">{red.criterio === "x25" ? "Recorrido relativo (×2,5)" : red.etiqueta}</th>
                    <td>{num(red.estaciones)}</td>
                    <td>{pc(red.pct_cubiertas, 2)}</td>
                    <td>{num(red.atendidos)}</td>
                    <td>{num(red.flota)}</td>
                    <td>{num(red.anclajes)}</td>
                    <td>{num(red.kwh_dia_bateria, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="comparacion-acogida-notas">
              <p><strong>De {desde} a {hasta} estaciones.</strong> En emplazamientos comunes se atienden
                {" "}{acogida.efectos.map((e) => "+" + num(e.atendidos_mas)).join(" / ")} viajes, en el orden de la tabla.</p>
              <p><strong>Probar 400 m sobre el terreno.</strong> Ahorra {num(referencia.estaciones - recomendada.estaciones)} estaciones
                y {num(referencia.flota - recomendada.flota)} patinetes, con {num(referencia.atendidos - recomendada.atendidos)} viajes
                atendidos menos. Limita mejor el acceso a pie que 500 m.</p>
            </div>
          </div>
        </>
      );
    },
  },
  {
    id: "peatonal",
    titulo: "Rediseño a pie",
    contenido: ({ peatonal: p }) => (
      <>
        <Cabecera
          etiqueta="Movilidad · Rutas a pie (T99)"
          titulo="Medido andando por las calles de Roma"
          entradilla="Se vuelve a elegir la red con la distancia a pie en los dos extremos, el mismo catálogo y 375 m de separación. Meta: 84 % de los viajes y 90 % de los extremos."
        />
        <div className="comparacion-acogida">
          <table aria-label="Rediseño con rutas a pie">
            <thead>
              <tr>
                <th scope="col">Acceso a pie</th>
                <th scope="col">Red actual, 128</th>
                <th scope="col">Rediseño, 128</th>
                <th scope="col">Menor red</th>
                <th scope="col">Su cobertura</th>
                <th scope="col">Meta</th>
              </tr>
            </thead>
            <tbody>
              {p.redisenos.map((r) => (
                <tr key={r.criterio} className={r.variable.estaciones < 128 && r.variable.cumple ? "recomendada" : undefined}>
                  <th scope="row">{r.radio} m</th>
                  <td>{r.radio === 500 ? pc(p.actual.pct) : "—"}</td>
                  <td>{pc(r.mismo.pct)}</td>
                  <td>{num(r.variable.estaciones)}</td>
                  <td>{pc(r.variable.pct)}</td>
                  <td>{r.variable.cumple ? "Sí" : "No"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="comparacion-acogida-notas">
            <p><strong>A 300 m andando no se llega.</strong> Ni con {num(p.redisenos[0].variable.estaciones)} estaciones pasa del {pc(p.redisenos[0].variable.pct, 0)} de los viajes.</p>
            <p><strong>A 500 m bastan {num(p.nueva.estaciones)} estaciones</strong> para la meta; con las mismas 128, el rediseño cubre el {pc(p.redisenos[2].mismo.pct, 0)} frente al {pc(p.actual.pct, 0)} de la red actual.</p>
          </div>
        </div>
      </>
    ),
  },
  {
    id: "operacion-peatonal",
    titulo: "Operación del rediseño",
    contenido: ({ peatonal: p }) => (
      <>
        <Cabecera
          etiqueta="Movilidad · Dimensionado a pie (T100 y T85)"
          titulo={`${num(p.nueva.estaciones)} estaciones, ${num(p.actual_pie.flota - p.nueva.flota)} patinetes menos`}
          entradilla="Mismas solicitudes de febrero, 500 m a pie en los dos extremos, 100 traslados por noche y el mismo protocolo: la flota más pequeña que atiende el 95 % de los viajes cubiertos."
        />
        <div className="comparacion-acogida">
          <table aria-label="Operación de la red actual y del rediseño">
            <thead>
              <tr>
                <th scope="col">Red</th>
                <th scope="col">Estaciones</th>
                <th scope="col">Patinetes</th>
                <th scope="col">Anclajes</th>
                <th scope="col">Atendidos</th>
                <th scope="col">De los cubiertos</th>
              </tr>
            </thead>
            <tbody>
              {([
                ["Actual, 300 m en recta", p.recta, false],
                ["Actual, 500 m a pie", p.actual_pie, false],
                ["Rediseño, 500 m a pie", p.nueva, true],
              ] as const).map(([nombre, o, destacada]) => (
                <tr key={nombre} className={destacada ? "recomendada" : undefined}>
                  <th scope="row">{nombre}</th>
                  <td>{num(o.estaciones)}</td>
                  <td>{num(o.flota)}</td>
                  <td>{num(o.anclajes)}</td>
                  <td>{num(o.atendidos)}</td>
                  <td>{pc(o.pct, 2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="comparacion-acogida-notas">
            <p><strong>Mismo criterio, menos recursos.</strong> Frente a la red actual medida a pie, el rediseño atiende {num(p.nueva.atendidos - p.actual_pie.atendidos)} viajes más con {num(p.actual_pie.anclajes - p.nueva.anclajes)} anclajes menos.</p>
            <p><strong>Stock por tipo de día.</strong> Un perfil laborable y otro de fin de semana ahorran {num(p.stock_fijo.anclajes - p.stock_tipo.anclajes)} anclajes a cambio de {num(p.stock_tipo.flota - p.stock_fijo.flota)} patinetes más, con el mismo servicio.</p>
          </div>
        </div>
      </>
    ),
  },
  {
    id: "soluciones",
    titulo: "Una red para cada meta",
    contenido: ({ soluciones }) => {
      const columnas = (["recta", "pie"] as const).flatMap((distancia) => [300, 400, 500].map((umbral) => ({ distancia, umbral })));
      const metas = [84, 90, 95];
      const celda = (distancia: string, umbral: number, meta: number) =>
        soluciones?.find((s) => s.distancia === distancia && s.umbral === umbral && s.meta === meta);
      return (
        <>
          <Cabecera
            etiqueta="Soluciones finales (T101)"
            titulo="Cuántas estaciones pide cada meta"
            entradilla="Menor red encontrada que cubre el porcentaje de viajes y el 90 % de los extremos, con el acceso medido en línea recta o andando."
          />
          {soluciones ? (
            <div className="comparacion-acogida matriz-soluciones">
              <table aria-label="Estaciones necesarias por meta y criterio de acceso">
                <thead>
                  <tr>
                    <th scope="col" rowSpan={2}>Viajes cubiertos</th>
                    <th scope="colgroup" colSpan={3}>En línea recta</th>
                    <th scope="colgroup" colSpan={3}>Andando</th>
                  </tr>
                  <tr>
                    {columnas.map((c) => <th scope="col" key={c.distancia + c.umbral}>{c.umbral} m</th>)}
                  </tr>
                </thead>
                <tbody>
                  {metas.map((m) => (
                    <tr key={m}>
                      <th scope="row">≥ {m} %</th>
                      {columnas.map((c) => <CeldaSolucion key={c.distancia + c.umbral} s={celda(c.distancia, c.umbral, m)} />)}
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="comparacion-acogida-notas">
                <p><strong>✓ número de estaciones</strong> cuando se cumple la meta; <strong>—</strong> con la mejor cobertura encontrada si la búsqueda no llega; <strong>✕</strong> si ni abriendo todo el catálogo se alcanza.</p>
                <p><strong>Medir andando cambia la respuesta:</strong> el mismo umbral exige más estaciones a pie que en línea recta, porque las calles alargan el acceso.</p>
              </div>
            </div>
          ) : (
            <Aparece retardo={0.6} className="tarjeta destacada">
              <h3>Resultados en preparación</h3>
              <p>La matriz de 24 casos se publica cuando se congelen los resultados.</p>
            </Aparece>
          )}
        </>
      );
    },
  },
  {
    id: "cargadores",
    titulo: "Un cargador por estación",
    contenido: ({ cargadores: c }) => (
      <>
        <Cabecera
          etiqueta="Cargadores y sol (T102)"
          titulo="Basta un cargador por estación"
          entradilla="Un cargador compartido en cada estación atiende los mismos viajes que uno en cada anclaje, con unas siete veces menos potencia instalada."
        />
        {c ? (
          <div className="cuerpo dos">
            <div className="comparacion-acogida tabla-cargadores">
              <table aria-label="Cargadores por anclaje frente a uno por estación">
                <thead>
                  <tr>
                    <th scope="col">Red (febrero)</th>
                    <th scope="col">Cargadores</th>
                    <th scope="col">Potencia instalada</th>
                    <th scope="col">Atendidos</th>
                    <th scope="col">Sin batería</th>
                  </tr>
                </thead>
                <tbody>
                  {c.redes.map((r) => (
                    <tr key={r.nombre}>
                      <th scope="row">{r.nombre}</th>
                      <td>{num(r.anclaje.cargadores)} → <strong>{num(r.ajustada.cargadores)}</strong></td>
                      <td>{num(r.anclaje.potencia_kw, 0)} → <strong>{num(r.ajustada.potencia_kw, 1)} kW</strong></td>
                      <td>{num(r.ajustada.atendidos)}</td>
                      <td>{num(r.ajustada.sin_bateria)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="comparacion-acogida-notas">
                <p><strong>Con un 25 % más de solicitudes</strong> tampoco hay rechazos por batería: lo que limita entonces son los patinetes y las plazas, también con un cargador en cada anclaje.</p>
                <p><strong>Cargar solo con sol sube el pico:</strong> en la red de {num(c.redes[1].estaciones)} estaciones, concentrar la carga en horas solares sube el pico de {num(c.sol_pico.antes, 2)} a {num(c.sol_pico.despues, 2)} kW.</p>
              </div>
            </div>
            <Aparece retardo={0.8} className="tarjeta destacada tarjeta-solar">
              <h3>Electricidad de la red en una estación solar</h3>
              <p>Red de {num(c.redes[1].estaciones)} estaciones, febrero, con el módulo de 445 W y la batería de 4 kWh de la fase 3:</p>
              <Cifras
                retardo={1}
                columnas={3}
                cifras={[
                  { valor: `${num(c.solar.red, 2)} kWh`, nombre: "solo de la red" },
                  { valor: `${num(c.solar.directa, 2)} kWh`, nombre: "con sol directo" },
                  { valor: `${num(c.solar.bateria, 2)} kWh`, nombre: "con sol y batería" },
                ]}
              />
              <p>Con más demanda y menos sol hacen falta {num(c.solar.peor, 2)} kWh de la red. La sombra del sitio está sin comprobar.</p>
            </Aparece>
          </div>
        ) : (
          <Aparece retardo={0.6} className="tarjeta destacada">
            <h3>Resultados en preparación</h3>
            <p>La comparación de cargadores se publica cuando se congelen los resultados.</p>
          </Aparece>
        )}
      </>
    ),
  },
  {
    id: "conclusiones",
    titulo: "Conclusiones",
    contenido: (d) => (
      <>
        <Cabecera etiqueta="Conclusiones" titulo="Qué respondemos" />
        <div className="cuerpo dos-iguales conclusiones-breves">
          <Puntos
            retardo={0.5}
            items={[
              <><strong>Movilidad.</strong> {num(d.red.k)} estaciones a {num(d.red.radio)} m, {num(d.inventario.anclajes)} anclajes y {num(d.inventario.flota)} patinetes atienden el {pc(d.inventario.pct)} de los viajes cubiertos; el rebalanceo nocturno es imprescindible.</>,
              <><strong>Con menos infraestructura.</strong> Medido andando, {num(d.peatonal.nueva.estaciones)} estaciones a 500 m y {num(d.peatonal.nueva.flota)} patinetes alcanzan el mismo objetivo.</>,
              <><strong>Consumo.</strong> {num(d.consumo.a_kwh_dia, 1)} kWh al día en toda la red: la energía no condiciona la red.</>,
            ]}
          />
          <Puntos retardo={1.1} items={[3, 4, 7].map((i) => d.conclusiones[i]).filter(Boolean).map((t, i) => <Negritas key={i} texto={primeraFrase(t)} />)} />
        </div>
      </>
    ),
  },
  {
    id: "cierre",
    titulo: "Cierre",
    portada: true,
    contenido: (d) => (
      <>
        <div className="fondo-mapa">
          <MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="fondo" retardo={0.2} />
        </div>
        <div className="portada-texto">
          <Aparece>
            <div className="etiqueta">La red propuesta</div>
          </Aparece>
          <Marcador
            retardo={0.3}
            items={[
              [num(d.red.k), `estaciones a ${num(d.red.radio)} m`],
              [num(d.inventario.anclajes), "anclajes"],
              [num(d.inventario.flota), "patinetes"],
              [pc(d.inventario.pct), "viajes cubiertos atendidos"],
            ]}
          />
          <h1 className="preguntas">
            <span className="degradado">
              <Palabras texto="¿Preguntas?" retardo={1.2} />
            </span>
          </h1>
          <Aparece retardo={1.6} className="autores">
            Javier Saguar · Alejandro Cuevas
          </Aparece>
        </div>
      </>
    ),
  },
];
