import type { Data } from "plotly.js-dist-min";
import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
type Mes = { mes: number; escenario: string; produccion: string; bateria: string; demanda_kwh: number; solar_kwh: number; red_kwh: number;
  vertido_kwh: number; autonomia_horas_pct: number; dias_con_red: number };
type Resumen = { escenario: string; produccion: string; bateria: string; demanda_kwh: number; solar_kwh: number; red_kwh: number; vertido_kwh: number;
  meses_no_autonomos: number };
type Datos = { mensual: Mes[]; resumen: Resumen[]; capacidad_minima: Record<string, number | string>[]; meses: string[]; objetivo_mes_pct: number; diseno_util_kwh: number };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";

export function T58({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t58_anual");
  const r = (e: string, p: string, b: string) => datos?.resumen.find((x) => x.escenario === e && x.produccion === p && x.bateria === b);
  const base = r("plana", "referencia", "diseno");
  const baja = r("plana", "baja", "diseno");
  const sel = (e: string, p: string, b: string) => (datos?.mensual ?? []).filter((m) => m.escenario === e && m.produccion === p && m.bateria === b);
  const peor = datos ? Math.max(...datos.capacidad_minima.flatMap((f) => datos.meses.map((m) => Number(f[m]) || 0))) : 0;
  return <>
    {datos && base && baja && <Cifras cifras={[
      { valor: String(base.meses_no_autonomos), nombre: "Meses no autónomos", detalle: "Con el diseño, en los cuatro casos" },
      { valor: num(base.red_kwh, 2) + " kWh", nombre: "Red al año", detalle: num(baja.red_kwh, 2) + " kWh con un 40 % menos de sol" },
      { valor: num(base.solar_kwh, 0) + " kWh", nombre: "Producción al año", detalle: num(base.demanda_kwh, 0) + " kWh de demanda (escenario plano)" },
      { valor: num(peor, 1) + " kWh", nombre: "Batería útil que pide diciembre", detalle: "De " + num(datos.diseno_util_kwh, 1) + " kWh útiles del diseño" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Comprueba que el diseño hecho con febrero aguanta el invierno, que es cuando menos produce.">
      {!datos || !base ? <Cargando error={error} /> : <>
        <Bloque titulo="Producción y demanda de cada mes" queMuestra="Producción de un módulo con el año típico de PVWatts y demanda de la estación con dos escenarios de estacionalidad."
          porQue="El mes con menos producción para la misma demanda es el que dimensiona."
          comoLeer="No hay datos de viajes fuera de febrero: la demanda repite los días de febrero. «Verano +50 %» es un escenario sin fuente."
          conclusiones={["Ningún mes deja de ser autónomo con el diseño (1 módulo y 4 kWh), ni con un 40 % menos de sol ni con un 50 % más de demanda en verano.",
            "Sin batería no es autónomo ningún mes."]} fuente="T58_mensual.csv">
          <Grafica descripcion="Producción y demanda mensual" alto={330} trazas={[
            { type: "bar", name: "Producción", x: datos.meses, y: sel("plana", "referencia", "diseno").map((m) => m.solar_kwh), marker: { color: "#f2a01e" } },
            { type: "bar", name: "Producción −40 %", x: datos.meses, y: sel("plana", "baja", "diseno").map((m) => m.solar_kwh), marker: { color: "#c58a00" } },
            { type: "scatter", mode: "lines+markers", name: "Demanda plana", x: datos.meses, y: sel("plana", "referencia", "diseno").map((m) => m.demanda_kwh), line: { color: "#306eae" } },
            { type: "scatter", mode: "lines+markers", name: "Demanda verano +50 %", x: datos.meses, y: sel("verano_50", "referencia", "diseno").map((m) => m.demanda_kwh),
              line: { color: "#306eae", dash: "dash" } },
          ]} capa={{ yaxis: { title: { text: "kWh AC al mes" } }, barmode: "group", legend: { orientation: "h", y: -0.2 } }} />
        </Bloque>
        <Bloque titulo="Batería que necesita cada mes" queMuestra={"Menor capacidad útil probada que da al menos el " + datos.objetivo_mes_pct + " % de horas activas autónomas en cada mes."}
          porQue="Dice qué mes dimensiona la batería y cuánto margen deja el diseño."
          conclusiones={["Diciembre pide " + num(peor, 1) + " kWh útiles frente a " + num(datos.diseno_util_kwh, 1) + " del diseño: el margen baja al " +
            pc(100 * (1 - peor / datos.diseno_util_kwh), 0) + ". En primavera y verano bastan 0,5–1 kWh."]} fuente="T58_capacidad_minima_mes.csv">
          <Grafica descripcion="Capacidad mínima por mes" alto={300} trazas={datos.capacidad_minima.map((f, i): Data => ({
            type: "scatter", mode: "lines+markers", name: (f.escenario === "plana" ? "Plana" : "Verano +50 %") + " · " + f.produccion,
            x: datos.meses, y: datos.meses.map((m) => Number(f[m])), line: { color: f.escenario === "plana" ? "#306eae" : "#3a8a4f", dash: f.produccion === "baja" ? "dash" : "solid" },
            legendgroup: String(i) }))} capa={{ yaxis: { title: { text: "kWh útiles" }, range: [0, datos.diseno_util_kwh * 1.1] },
            shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: datos.diseno_util_kwh, y1: datos.diseno_util_kwh, line: { color: "#d43", dash: "dot" } }],
            legend: { orientation: "h", y: -0.2 } }} />
        </Bloque>
        <TablaDesplegable titulo="Resumen anual por caso" numericas={[3, 4, 5, 6, 7]}
          cabeceras={["Escenario", "Producción", "Batería", "Demanda (kWh)", "Solar (kWh)", "Red (kWh)", "Vertido (kWh)", "Meses no autónomos"]}
          filas={datos.resumen.map((x) => [x.escenario, x.produccion, x.bateria.replaceAll("_", " "), num(x.demanda_kwh, 0), num(x.solar_kwh, 0), num(x.red_kwh, 2),
            num(x.vertido_kwh, 0), x.meses_no_autonomos])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T58_anual.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
