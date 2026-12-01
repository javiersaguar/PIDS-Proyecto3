import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
type Anual = { caso: string; demanda_kwh: number; sin_servir_kwh: number; dias_no_autonomos: number; peor_dia: string; peor_dia_pct: number; b_min_kwh: number };
type Alternativa = { alternativa: string; caso: string; sin_servir_kwh: number; dias_no_autonomos: number; b_min_kwh: number };
type Serie = { t: string[]; demanda: number[]; solar: number[]; sin_servir: number[]; b_fin: number[] };
type Datos = { anual: Anual[]; alternativas: Alternativa[]; racha: string[]; peor_semana: Record<"base" | "ambos", Serie>; bateria_util_kwh: number;
  febrero: { caso: string; peor_dia_pct: number; sin_servir_kwh: number }[] };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const NOMBRE: Record<string, string> = { base: "Base", demanda_mas: "Demanda +25 %", solar_menos: "Sol −40 %", ambos: "Las dos" };
const ALT: Record<string, string> = { diseno: "Diseño (1 módulo + 4 kWh)", dos_modulos: "2 módulos + 4 kWh", bateria_8: "1 módulo + 8 kWh" };

export function T60({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t60_estres");
  const a = Object.fromEntries((datos?.anual ?? []).map((x) => [x.caso, x]));
  const listo = datos && a.ambos;
  const s = datos?.peor_semana.ambos;
  return <>
    {listo && <Cifras cifras={[
      { valor: String(a.ambos.dias_no_autonomos), nombre: "Días con horas sin servir", detalle: "En todo el año, con +25 % de demanda y −40 % de sol a la vez" },
      { valor: pc(a.ambos.peor_dia_pct, 0), nombre: "Peor día", detalle: a.ambos.peor_dia + " · horas activas servidas" },
      { valor: num(a.ambos.sin_servir_kwh, 2) + " kWh", nombre: "Sin servir en el año", detalle: pc(100 * a.ambos.sin_servir_kwh / a.ambos.demanda_kwh, 2) + " de la demanda" },
      { valor: datos.racha[0].slice(5) + " → " + datos.racha[datos.racha.length - 1].slice(5), nombre: "Racha con menos sol", detalle: "Año típico de PVWatts" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Comprueba si el diseño resiste lo que la media de un mes disimula: rachas nubladas y picos de demanda.">
      {!listo || !s ? <Cargando error={error} /> : <>
        <Bloque titulo="La peor semana del año con las dos tensiones" queMuestra="Producción con un 40 % menos de sol, demanda con un 25 % más, horas sin servir y estado de la batería en la semana del peor día."
          porQue="Una racha de días sin sol vacía la batería; es lo que dimensiona la estación."
          comoLeer="Escenario aislado de la red: lo que falta se ve como «sin servir»."
          conclusiones={[
            "Febrero completo se sirve entero en los cuatro casos; en el año típico solo falla la combinación de las dos tensiones, " + a.ambos.dias_no_autonomos + " día en diciembre.",
            "Un segundo módulo o la batería de 8 kWh lo resuelven; con conexión a la red, esas horas las cubriría la red.",
          ]} fuente="T60_anual.csv y T60_alternativas.csv">
          <Grafica descripcion="Peor semana con las dos tensiones" alto={400} trazas={[
            { type: "bar", name: "Solar", x: s.t, y: s.solar, marker: { color: "#f2c14e" } },
            { type: "scatter", mode: "lines", name: "Demanda", x: s.t, y: s.demanda, line: { color: "#306eae", shape: "hv" } },
            { type: "scatter", mode: "lines", name: "Sin servir", x: s.t, y: s.sin_servir, line: { color: "#d43", shape: "hv" } },
            { type: "scatter", mode: "lines", name: "Batería (kWh)", x: s.t, y: s.b_fin, yaxis: "y2", fill: "tozeroy", line: { color: "#3a8a4f", shape: "hv", width: 1 },
              fillcolor: "rgba(58, 138, 79, 0.2)" },
          ]} capa={{ yaxis: { title: { text: "kWh por hora" }, domain: [0.4, 1] }, yaxis2: { title: { text: "Batería" }, domain: [0, 0.3], range: [0, datos.bateria_util_kwh * 1.1] },
            bargap: 0, legend: { orientation: "h", y: -0.15 } }} />
        </Bloque>
        <TablaDesplegable titulo="Año típico por caso" numericas={[1, 2, 3, 4]} cabeceras={["Caso", "Sin servir (kWh)", "Días no autónomos", "Peor día (%)", "Batería mínima (kWh)"]}
          filas={datos.anual.map((x) => [NOMBRE[x.caso], num(x.sin_servir_kwh, 3), x.dias_no_autonomos, pc(x.peor_dia_pct, 0), num(x.b_min_kwh, 2)])} />
        <TablaDesplegable titulo="Alternativas con las dos tensiones" numericas={[1, 2, 3]} cabeceras={["Alternativa", "Sin servir (kWh)", "Días no autónomos", "Batería mínima (kWh)"]}
          filas={datos.alternativas.filter((x) => x.caso === "ambos").map((x) => [ALT[x.alternativa], num(x.sin_servir_kwh, 3), x.dias_no_autonomos, num(x.b_min_kwh, 2)])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T60_estres.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
