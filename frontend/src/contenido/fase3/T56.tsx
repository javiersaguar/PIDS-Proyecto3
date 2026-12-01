import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const NOMBRE: Record<string, string> = { anclaje: "Inmediata", umbral: "Por debajo del 80 %", sol: "Solo con sol" };
type Politica = {
  politica: string; atendidos: number; sin_bateria: number; soc_min_pct: number; pendiente_kwh: number;
  sesion_kwh: number; pico_red_kw: number; pico_estacion_kw: number; importacion_kwh: number;
  deterioro_viajes_pct: number; admisible: boolean; recargada_kwh: number; demanda_t50_estacion_kwh: number;
  red_t50_kwh: number;
};
type Datos = { politicas: Politica[]; hora: number[]; anclaje: number[]; umbral: number[]; sol: number[] };

export function T56({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t56_carga");
  const base = datos?.politicas.find((p) => p.politica === "anclaje");
  const sol = datos?.politicas.find((p) => p.politica === "sol");
  return <>
    {base && sol && <Cifras cifras={[
      { valor: num(base.importacion_kwh, 0) + " kWh", nombre: "Red en la estación", detalle: "Las tres políticas, con un módulo y 4 kWh" },
      { valor: num(sol.pico_red_kw, 2) + " kW", nombre: "Pico si solo hay sol", detalle: "Frente a " + num(base.pico_red_kw, 2) + " kW cargando al llegar" },
      { valor: String(sol.sin_bateria), nombre: "Rechazos por batería", detalle: num(base.atendidos) + " viajes atendidos en las tres" },
      { valor: pc(sol.soc_min_pct, 1), nombre: "SoC mínimo con sol", detalle: pc(base.soc_min_pct, 1) + " con la carga inmediata" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Javier Saguar" objetivo={tarea.objetivo}
      valor="Admite perder hasta un 1 % de los viajes atendidos respecto de la carga inmediata. Es una hipótesis fijada antes de simular.">
      {!datos || !base || !sol ? <Cargando error={error} /> : <>
        <Bloque titulo="Día medio de la energía cargada en la estación" queMuestra="Energía AC de las sesiones de carga en Via del Colosseo, promediada por hora de febrero."
          porQue="La carga con sol solo ocurre de día. La inmediata y la del umbral siguen a las llegadas."
          comoLeer="Wh medios de cada hora. La red de la estación, tras el diseño de T55, queda en cero en las tres."
          conclusiones={[
            "En el mes se cargan " + num(base.sesion_kwh, 2) + " kWh al llegar, " + num(datos.politicas[1].sesion_kwh, 2) + " kWh por debajo del 80 % y " + num(sol.sesion_kwh, 2) + " kWh solo con sol.",
            "T50 asigna " + num(base.demanda_t50_estacion_kwh, 2) + " kWh a esta estación. El simulador carga el déficit del patinete, que empieza lleno y puede irse antes.",
            "Al cierre quedan " + num(base.pendiente_kwh, 2) + " kWh sin cargar en la flota con la carga inmediata y " + num(sol.pendiente_kwh, 2) + " kWh si se espera al sol.",
          ]} fuente="T56_balance_hora.csv">
          <Grafica descripcion="Energía horaria media cargada en la estación" alto={300} trazas={[
            { type: "scatter", mode: "lines", name: "Inmediata", x: datos.hora, y: datos.anclaje, line: { color: "#2f6fad", shape: "hvh", width: 2.2 } },
            { type: "scatter", mode: "lines", name: "Por debajo del 80 %", x: datos.hora, y: datos.umbral, line: { color: "#2e7d4f", shape: "hvh", width: 2.2 } },
            { type: "scatter", mode: "lines", name: "Solo con sol", x: datos.hora, y: datos.sol, line: { color: "#e39b2b", shape: "hvh", width: 2.2 } },
          ]} capa={{ xaxis: { title: { text: "Hora de Roma" }, dtick: 3, range: [0, 23] }, yaxis: { title: { text: "Wh en la hora" }, rangemode: "tozero" },
            legend: { orientation: "h", y: -0.25 } }} />
        </Bloque>
        <TablaDesplegable titulo="Las tres políticas en la red de 128 estaciones" cabeceras={["Política", "Atendidos", "Rechazos por batería", "SoC mínimo", "Pendiente (kWh)", "Estación (kWh)", "Pico de la red (kW)", "Red de la estación (kWh)"]}
          filas={datos.politicas.map((p) => [NOMBRE[p.politica], num(p.atendidos), String(p.sin_bateria), pc(p.soc_min_pct, 1),
            num(p.pendiente_kwh, 2), num(p.sesion_kwh, 2), num(p.pico_red_kw, 2), num(p.importacion_kwh, 2)])} />
        <p className="fuente">Con la carga inmediata y con el umbral, la energía de tracción pasada a corriente alterna cuadra con los {num(base.red_t50_kwh, 2)} kWh de T50. Con sol quedan unas centésimas por debajo, porque no se atienden los mismos viajes. En la estación el reparto tampoco es el de T50: allí se carga el viaje entero en el destino y aquí el déficit real.
          {" "}<a href={BASE + "estacion_recarga/T56_carga.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
