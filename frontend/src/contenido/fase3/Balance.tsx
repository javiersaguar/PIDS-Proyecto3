import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";

type Indicadores = {
  demanda_kwh: number; solar_kwh: number; red_kwh: number; sin_servir_kwh: number; pico_red_kw: number; directa_kwh: number;
  carga_kwh: number; descarga_kwh: number; vertido_kwh: number; perdidas_kwh: number; autoconsumo_pct: number | null;
  cubierta_sin_red_pct: number; horas_activas: number; horas_autonomas: number; autonomia_horas_pct: number; dias_activos: number;
  dias_con_red: number; saldo_final_kwh: number; bateria_nominal_kwh: number; bateria_util_kwh: number; bateria_kw: number;
};
type Caso = Indicadores & { caso: string; kwp: number; red_disponible: boolean; residuo_max_kwh: number };
type T54Datos = {
  estacion: string; casos: Caso[];
  pruebas: { caso: string; demanda: number; solar: number; directa: number; carga: number; descarga: number; red: number; vertido: number;
    perdidas: number; b_ini: number; b_fin: number; cierra: boolean }[];
  hora: Record<"demanda" | "solar" | "directa" | "carga" | "descarga" | "red" | "vertido" | "b_fin", number[]> & { t: string[] };
  bateria: { util_kwh: number; kw: number; eta: number };
};
const NOMBRES: Record<string, string> = {
  red: "Solo red", solar_sin_bateria: "Un módulo sin batería", solar_b4: "Un módulo y 4 kWh", solar_b4_aislada: "Un módulo y 4 kWh, aislada",
};

export function T54({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<T54Datos>("fase3/t54_balance");
  const c = Object.fromEntries((datos?.casos ?? []).map((x) => [x.caso, x]));
  const listo = datos && c.solar_b4 && c.solar_sin_bateria;
  return <>
    {listo && <Cifras cifras={[
      { valor: num(c.solar_b4.red_kwh, 2) + " kWh", nombre: "Red con 1 módulo y 4 kWh", detalle: pc(c.solar_b4.autonomia_horas_pct, 0) + " de horas activas autónomas" },
      { valor: pc(c.solar_sin_bateria.autonomia_horas_pct, 0), nombre: "Sin batería", detalle: num(c.solar_sin_bateria.red_kwh, 2) + " kWh de red" },
      { valor: num(c.solar_b4.perdidas_kwh, 2) + " kWh", nombre: "Pérdidas de la batería", detalle: "η de ida y vuelta " + pc(100 * datos.bateria.eta ** 2, 0) },
      { valor: "0 kWh", nombre: "Residuo del cierre", detalle: "672 horas, cuatro casos" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Es el modelo con el que se comparan paneles y baterías en T55.">
      {!listo ? <Cargando error={error} /> : <>
        <Bloque titulo="Un módulo y la batería de 4 kWh, hora a hora" queMuestra="Producción de un módulo de 445 W, demanda de la estación, energía de la red y estado de la batería en cada hora de febrero."
          porQue="La batería guarda el excedente del mediodía para la tarde, cuando llegan los patinetes."
          comoLeer="Amplía con el ratón un tramo de días. El área verde es la energía útil almacenada."
          conclusiones={[
            "Sin batería, el módulo solo cubre el " + pc(c.solar_sin_bateria.autonomia_horas_pct, 0) + " de las horas activas: el sol llega antes que la demanda.",
            "Con 4 kWh, la red pone " + num(c.solar_b4.red_kwh, 2) + " kWh y se vierten " + num(c.solar_b4.vertido_kwh, 1) + " kWh; la batería acaba el mes con +" + num(c.solar_b4.saldo_final_kwh, 2) + " kWh.",
          ]} fuente="T54_hora.csv">
          <Grafica descripcion="Balance horario de febrero" alto={420} trazas={[
            { type: "bar", name: "Solar", x: datos.hora.t, y: datos.hora.solar, marker: { color: "#f2c14e" } },
            { type: "scatter", mode: "lines", name: "Demanda", x: datos.hora.t, y: datos.hora.demanda, line: { color: "#306eae", shape: "hv" } },
            { type: "scatter", mode: "lines", name: "Red", x: datos.hora.t, y: datos.hora.red, line: { color: "#d43", shape: "hv" } },
            { type: "scatter", mode: "lines", name: "Batería (kWh)", x: datos.hora.t, y: datos.hora.b_fin, yaxis: "y2", fill: "tozeroy",
              line: { color: "#3a8a4f", shape: "hv", width: 1 }, fillcolor: "rgba(58, 138, 79, 0.2)" },
          ]} capa={{ xaxis: { range: ["2021-02-01", "2021-02-08"] }, yaxis: { title: { text: "kWh por hora" }, domain: [0.4, 1] },
            yaxis2: { title: { text: "Batería (kWh)" }, domain: [0, 0.3], range: [0, datos.bateria.util_kwh * 1.1] }, legend: { orientation: "h", y: -0.15 }, bargap: 0 }} />
        </Bloque>
        <TablaDesplegable titulo="Casos de referencia en febrero" numericas={[1, 2, 3, 4, 5, 6, 7, 8]}
          cabeceras={["Caso", "Red (kWh)", "Sin servir", "Directa", "Descarga", "Vertido", "Pérdidas", "Horas autónomas", "Saldo final"]}
          filas={datos.casos.map((x) => [NOMBRES[x.caso] ?? x.caso, num(x.red_kwh, 2), num(x.sin_servir_kwh, 2), num(x.directa_kwh, 2), num(x.descarga_kwh, 2),
            num(x.vertido_kwh, 1), num(x.perdidas_kwh, 2), pc(x.autonomia_horas_pct, 0), num(x.saldo_final_kwh, 2)])} />
        <TablaDesplegable titulo="Evidencia de cierre: los cuatro casos del plan" numericas={[1, 2, 3, 4, 5, 6, 7, 8, 9]}
          cabeceras={["Caso", "Demanda", "Solar", "Carga", "Descarga", "Red", "Vertido", "Pérdidas", "B inicial", "B final", "Cierra"]}
          filas={datos.pruebas.map((p) => [p.caso, num(p.demanda, 2), num(p.solar, 2), num(p.carga, 2), num(p.descarga, 2), num(p.red, 2), num(p.vertido, 2),
            num(p.perdidas, 3), num(p.b_ini, 2), num(p.b_fin, 3), p.cierra ? "Sí" : "No"])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T54_balance.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
