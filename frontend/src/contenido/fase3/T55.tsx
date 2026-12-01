import type { Data } from "plotly.js-dist-min";
import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";

type Diseno = {
  produccion: "referencia" | "baja"; bateria: string; modulos: number; kwp: number; autonomia_horas_pct: number; red_kwh: number;
  bateria_util_kwh: number;
};
type Datos = {
  estacion: string; modulos_max: number; disenos: Diseno[]; capacidad: Diseno[];
  eleccion: { objetivo_pct: number; baja_modulos: number; baja_bateria_kwh: number; marginal_modulos: number | null; marginal_bateria_kwh: number | null;
    autonomia_baja_pct: number; autonomia_ref_pct: number; red_baja_kwh: number }[];
  capacidad_minima: { produccion: string; modulos: number; objetivo_pct: number; util_min_kwh: number | null }[];
  comprobacion: { kwp: number; feb_propia_kwh: number; feb_escalada_kwh: number };
  ficha: { station_id: string; direccion: string; lat: number; lon: number; anclajes: number; patinetes: number; modulos: number; modulo: string;
    kwp: number; m2_modulos: number; marquesina_m2: number; inclinacion: number; bateria_nominal_kwh: number; bateria_util_kwh: number;
    bateria_kw: number; inversor_kw_ac: number; pico_demanda_w: number; autonomia_ref_pct: number; autonomia_baja_pct: number;
    red_ref_kwh: number; red_baja_kwh: number; vertido_ref_kwh: number; autoconsumo_ref_pct: number };
};
const COLOR_BAT: Record<string, string> = { "0": "#999", "4": "#306eae", "8": "#3a8a4f", "12": "#d43" };

export function T55({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t55_disenos");
  const f = datos?.ficha;
  const sinBat = datos ? Math.max(...datos.disenos.filter((d) => d.bateria === "0" && d.produccion === "referencia").map((d) => d.autonomia_horas_pct)) : 0;
  const minimo = (p: string, n: number, o: number) =>
    datos?.capacidad_minima.find((m) => m.produccion === p && m.modulos === n && m.objetivo_pct === o)?.util_min_kwh ?? 0;
  return <>
    {f && <Cifras cifras={[
      { valor: f.modulos + " × 445 W", nombre: "Paneles", detalle: num(f.kwp, 3) + " kWp · " + num(f.m2_modulos, 1) + " m² de " + num(f.marquesina_m2, 0) + " m²" },
      { valor: num(f.bateria_nominal_kwh, 0) + " kWh", nombre: "Batería", detalle: num(f.bateria_util_kwh, 1) + " kWh útiles · " + num(f.bateria_kw, 0) + " kW" },
      { valor: pc(f.autonomia_baja_pct, 0), nombre: "Horas activas autónomas", detalle: "Con un 40 % menos de sol · " + pc(f.autonomia_ref_pct, 0) + " con el de referencia" },
      { valor: num(f.red_baja_kwh, 2) + " kWh", nombre: "Red en febrero", detalle: "Vierte " + num(f.vertido_ref_kwh, 1) + " kWh con el sol de referencia" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Es el dimensionado de la estación concreta que pide el enunciado.">
      {!datos || !f ? <Cargando error={error} /> : <>
        <Bloque titulo="Frente de módulos y batería" queMuestra="Horas activas autónomas en febrero según el número de módulos, para cada batería del enunciado y sin batería."
          porQue="Muestra qué parte del objetivo compran los paneles y qué parte la batería."
          comoLeer="Línea continua: producción de referencia (PVWatts). Discontinua: un 40 % menos. Las tres baterías se superponen en el 100 %."
          conclusiones={[
            "Sin batería no se pasa del " + pc(sinBat, 0) + " de las horas activas ni con los " + datos.modulos_max + " módulos que caben: la demanda es de tarde.",
            "Con cualquier batería del enunciado, un solo módulo da el 100 % de las horas activas incluso con producción baja: el 90, el 95 y el 100 % se cumplen con el mismo diseño y el coste marginal de pasar al siguiente objetivo es nulo.",
          ]} fuente="T55_disenos.csv y T55_eleccion.csv">
          <Grafica descripcion="Autonomía según módulos y batería" alto={360} trazas={["0", "4", "8", "12"].flatMap((b) => (["referencia", "baja"] as const).map((p): Data => {
            const x = datos.disenos.filter((d) => d.bateria === b && d.produccion === p);
            return { type: "scatter", mode: "lines+markers", name: (b === "0" ? "Sin batería" : b + " kWh") + (p === "baja" ? " · −40 %" : ""),
              x: x.map((d) => d.modulos), y: x.map((d) => d.autonomia_horas_pct), line: { color: COLOR_BAT[b], dash: p === "baja" ? "dash" : "solid" } };
          }))} capa={{ xaxis: { title: { text: "Módulos de 445 W" }, dtick: 1 }, yaxis: { title: { text: "Horas activas autónomas (%)" }, range: [0, 103] },
            shapes: [90, 95].map((y) => ({ type: "line", xref: "paper", x0: 0, x1: 1, y0: y, y1: y, line: { dash: "dot", width: 1, color: "#777" } })),
            legend: { orientation: "h", y: -0.25 } }} />
        </Bloque>
        <Bloque titulo="¿Cuánta batería hace falta de verdad?" queMuestra="Horas activas autónomas con capacidades útiles menores que la más pequeña del enunciado (misma potencia y rendimiento)."
          porQue="La batería de 4 kWh es la menor que se puede elegir; esto dice cuánto margen deja."
          conclusiones={["Con un módulo bastan " + num(minimo("baja", 1, 95), 2) + " kWh útiles para el 95 % con producción baja y " + num(minimo("referencia", 1, 100), 2) +
            " kWh para el 100 % con la de referencia, frente a " + num(f.bateria_util_kwh, 1) + " kWh útiles de la de 4 kWh: el resto es margen para varios días seguidos sin sol."]}
          fuente="T55_capacidad_continua.csv">
          <Grafica descripcion="Autonomía según la capacidad útil" alto={320} trazas={[1, 2, 3].flatMap((n) => (["referencia", "baja"] as const).map((p): Data => {
            const x = datos.capacidad.filter((d) => d.modulos === n && d.produccion === p);
            return { type: "scatter", mode: "lines+markers", name: n + " módulo" + (n > 1 ? "s" : "") + (p === "baja" ? " · −40 %" : ""),
              x: x.map((d) => d.bateria_util_kwh), y: x.map((d) => d.autonomia_horas_pct),
              line: { color: ["#306eae", "#3a8a4f", "#d43"][n - 1], dash: p === "baja" ? "dash" : "solid" } };
          }))} capa={{ xaxis: { title: { text: "Capacidad útil (kWh)" } }, yaxis: { title: { text: "Horas activas autónomas (%)" }, range: [0, 103] },
            legend: { orientation: "h", y: -0.25 } }} />
        </Bloque>
        <TablaDesplegable titulo="Ficha del diseño" cabeceras={["Dato", "Valor"]} filas={[
          ["Estación", f.station_id + " · " + f.direccion + " (" + num(f.lat, 5) + ", " + num(f.lon, 5) + ")"],
          ["Anclajes y patinetes", f.anclajes + " anclajes · " + f.patinetes + " patinetes"],
          ["Paneles", f.modulos + " × " + f.modulo + " · " + num(f.kwp, 3) + " kWp · sur, " + f.inclinacion + "°"],
          ["Superficie", num(f.m2_modulos, 1) + " m² de módulos en una marquesina de " + num(f.marquesina_m2, 0) + " m²"],
          ["Batería", num(f.bateria_nominal_kwh, 0) + " kWh nominales · " + num(f.bateria_util_kwh, 1) + " kWh útiles · " + num(f.bateria_kw, 0) + " kW"],
          ["Inversor FV y pico de demanda", num(f.inversor_kw_ac * 1000, 0) + " W AC · pico de " + num(f.pico_demanda_w, 0) + " W (lo cubre la batería)"],
          ["Autonomía en febrero", pc(f.autonomia_ref_pct, 0) + " con producción de referencia · " + pc(f.autonomia_baja_pct, 0) + " con un 40 % menos"],
          ["Red y vertido", num(f.red_ref_kwh, 2) + " kWh de red · " + num(f.vertido_ref_kwh, 1) + " kWh vertidos · autoconsumo del " + pc(f.autoconsumo_ref_pct, 0)],
          ["Escalado de PVWatts", num(datos.comprobacion.feb_propia_kwh, 2) + " kWh con la serie propia frente a " + num(datos.comprobacion.feb_escalada_kwh, 2) + " escalada"],
        ]} />
        <TablaDesplegable titulo="Elección por objetivo de autonomía" numericas={[1, 2, 3, 4, 5]}
          cabeceras={["Objetivo", "Módulos", "Batería (kWh)", "Autonomía baja", "Autonomía ref.", "Red baja (kWh)", "Marginal"]}
          filas={datos.eleccion.map((e) => [e.objetivo_pct + " %", e.baja_modulos, e.baja_bateria_kwh, pc(e.autonomia_baja_pct, 0), pc(e.autonomia_ref_pct, 0),
            num(e.red_baja_kwh, 2), e.marginal_modulos == null ? "—" : "+" + e.marginal_modulos + " módulos · +" + e.marginal_bateria_kwh + " kWh"])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T55_disenos.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
