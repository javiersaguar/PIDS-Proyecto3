import { Capacidad, TAREA_CAPACIDAD } from "./Capacidad";
import { CierreMovilidad, TAREAS_CIERRE } from "./CierreMovilidad";
import { T20 } from "./T20";
import { T21 } from "./T21";
import { T22 } from "./T22";
import { T23 } from "./T23";
import { T24 } from "./T24";
import { T25 } from "./T25";
import { T31 } from "./T31";
import { T32 } from "./T32";
import { T34 } from "./T34";
import { TAREAS_RED, ValidacionRed } from "./ValidacionRed";

const SECCIONES = [
  { id: "t20", tarea: "T20", titulo: "Primera matriz OD" },
  { id: "t21", tarea: "T21", titulo: "Matrices por zonas administrativas" },
  { id: "t22", tarea: "T22", titulo: "Matrices por franja" },
  { id: "t23", tarea: "T23", titulo: "Líneas de deseo" },
  { id: "t24", tarea: "T24", titulo: "Candidatos a estación" },
  { id: "t25", tarea: "T25", titulo: "Líneas base de localización" },
  ...TAREAS_RED,
  { id: "t31", tarea: "T31", titulo: "Asignación y matriz entre estaciones" },
  { id: "t32", tarea: "T32", titulo: "Stock y anclajes por estación" },
  TAREAS_CIERRE[0],
  { id: "t34", tarea: "T34", titulo: "Curva de flota" },
  ...TAREAS_CIERRE.slice(1),
  TAREA_CAPACIDAD,
  { id: "decisiones", tarea: "", titulo: "Conclusiones" },
];

const DECISIONES = [
  ["Viajes intrazonales", "21,2 % en resolución 8; con radios de 300 m o más, parte empezarían y acabarían en la misma estación", "T20"],
  ["Desequilibrio interzonal", "Comparar el saldo por par y franja antes de decidir el rebalanceo", "T23"],
  ["Catálogo de estaciones", "Los candidatos de T24 sirven para las líneas base; la red elegida sale de candidatos H3 más finos con separación mínima", "T24"],
  ["Líneas base", "Comparar cobertura de viajes completos y distancia en cada extremo con el mismo presupuesto y radio", "T25"],
  ["Objetivo de cobertura", "84 % de los viajes con los dos extremos a menos de 300 m: el menor objetivo que deja el 90 % de los extremos a 400 m andando, la norma de servicio de la TTC", "T28"],
  ["Selección de la red", "128 estaciones a 300 m con 375 m de separación mínima (cota inferior 124), movidas unos metros a espacio público y hacia paradas de transporte: 84,4 % de los viajes y 90,7 % de los extremos con estación a 300 m. Diseño con los 28 días de febrero, sin semana reservada", "T28"],
  ["Asignación por viaje", "Estación más cercana a 300 m en cada extremo y resultado de la simulación; las 23 370 solicitudes cuadran con T32 y la tabla alimenta consumo", "T31"],
  ["Stock y anclajes", "Anclajes = P90 diario de stock y subida de cada estación (978 en total); el stock inicial reparte la flota elegida en proporción al P90 (484 de diseño)", "T32"],
  ["Tamaño de la flota", "400 patinetes con los 978 anclajes de T32 atienden el 95,6 % (criterio del 95 %); el máximo, 96,7 %, está en 475 y queda como alternativa. La tercera semana, la de menos servicio, se queda en el 94,9 %", "T34"],
  ["Rebalanceo", "100 movimientos como tope. La regla de beneficio marginal es la opción con menos kilómetros que supera el 95 % (3 489 km y 18 885 viajes en el mes, frente a 3 528 km y 18 861 de la regla por déficit). El dimensionado usa la regla por déficit, del lado de la seguridad.", "T33"],
  ["Batería", "Con carga en cada anclaje no limita: 5 rechazos en el mes con reserva del 20 % y el doble de consumo. Sin carga en las estaciones se atienden 7 059 viajes en vez de 18 861: la carga en la estación es imprescindible.", "T35"],
  ["Acceso territorial", "Cinco cambios de emplazamiento suben 2,3 puntos la cobertura de las ocho zonas peor servidas a cambio de 91 viajes atendidos menos en el mes. Alternativa si se prioriza el acceso.", "T37"],
  ["Cierres", "Una variante con 7 cambios alrededor de las estaciones críticas apenas cambia los viajes perdidos por cierres (81 frente a 84): con 375 m de separación mínima quedan pocos huecos para una segunda opción.", "T38"],
  ["Comparación de redes", "Las redes de 128 estaciones a 300 m dan casi el mismo servicio. La de 350 m atiende más con el mismo presupuesto (19 209 viajes), pero no cumple la norma de acceso. La elegida sigue como referencia para consumo y recarga.", "T39"],
  ["Reparto de anclajes", "Trasladar diez anclajes gana como mucho 28 viajes en el mes. Se mantiene el reparto de T32.", "T80"],
  ["Despliegue por etapas", "Empezar con 652 anclajes pierde 2 694 viajes en el mes; tras cuatro ampliaciones semanales (976 anclajes) la diferencia baja a 115. Alternativa viable para repartir la inversión.", "T81"],
];

export function Fase1() {
  return (
    <>
      <nav className="indice" aria-label="Secciones de la fase 1">
        {SECCIONES.map((s) => (
          <a key={s.id} href={`#/fase1/${s.id}`}>
            {s.tarea && <span className="id">{s.tarea}</span>}
            {s.titulo}
          </a>
        ))}
      </nav>
      <T20 />
      <T21 />
      <T22 />
      <T23 />
      <T24 />
      <T25 />
      <ValidacionRed />
      <T31 />
      <T32 />
      <T34 />
      <CierreMovilidad />
      <Capacidad />
      <section id="decisiones" className="seccion">
        <header>
          <div>
            <div className="etiqueta">Resumen</div>
            <h2>Conclusiones de movilidad</h2>
          </div>
          <div>
            <p>
              La fase deja fijada la referencia de operación y cuantifica los compromisos de acceso, flota,
              rebalanceo y recarga. <a href="https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/docs/conclusiones_eda.md#cierre-de-la-fase-1">Métodos, evidencia y decisiones</a>.
            </p>
          </div>
        </header>
        <div className="tabla-scroll">
          <table>
            <thead>
              <tr>
                <th>Decisión</th>
                <th>Valor</th>
                <th>Tarea</th>
              </tr>
            </thead>
            <tbody>
              {DECISIONES.map(([d, v, t]) => (
                <tr key={d}>
                  <td>{d}</td>
                  <td>{v}</td>
                  <td>
                    <a href={`#/fase1/${t.toLowerCase()}`}>{t}</a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
