import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const HORAS = Array.from({ length: 24 }, (_, i) => i + 0.5);
type Serie = { produccion_kwh: number[]; demanda_kwh: number[]; importacion_kwh: number[]; b_kwh: number[] };
type Resumen = {
  modulos: number; kwp: number; bateria_nominal_kwh: number; produccion_kwh: number; demanda_kwh: number;
  importacion_kwh: number; pico_importacion_kw: number; excedente_kwh: number; autoconsumo_kwh: number;
  solar_directa_kwh: number; descarga_kwh: number; pct_demanda_sin_red: number; pct_horas_autonomas: number;
  horas_activas: number; horas_autonomas: number; dias_sin_autonomia: number; b_final_kwh: number;
  bateria_util_kwh: number; eta_carga: number; eta_descarga: number; direccion: string;
};
type Datos = { resumen: Resumen; dia_medio: Serie; peor: { fecha: string; criterio: string } & Serie };

export function T54({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t54_balance");
  const r = datos?.resumen;
  return <>
    {r && <Cifras cifras={[
      { valor: num(r.importacion_kwh, 2) + " kWh", nombre: "Importado de la red", detalle: "Pico de " + num(r.pico_importacion_kw, 2) + " kW" },
      { valor: num(r.excedente_kwh, 0) + " kWh", nombre: "Excedente vertido", detalle: num(r.produccion_kwh, 0) + " kWh producidos" },
      { valor: pc(r.pct_horas_autonomas, 0), nombre: "Horas activas autónomas", detalle: r.horas_autonomas + " de " + r.horas_activas },
      { valor: num(r.b_final_kwh, 2) + " kWh", nombre: "Batería al cierre", detalle: "De " + num(r.bateria_util_kwh, 0) + " kWh útiles, partida vacía" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Javier Saguar" objetivo={tarea.objetivo}
      valor="Cruza la demanda horaria de T50 con la producción de la disposición de ocho módulos.">
      {!datos || !r ? <Cargando error={error} /> : <>
        <Jornada titulo="Día medio de febrero" serie={datos.dia_medio}
          queMuestra="Media de las 24 horas: producción de los ocho módulos, demanda de la estación, energía tomada de la red y energía guardada en la batería."
          porQue="La demanda es de décimas de kWh y llega en parte de noche. La batería es lo que puede mover el excedente del mediodía a esas horas."
          conclusiones={[
            "En el mes se producen " + num(r.produccion_kwh, 1) + " kWh y se piden " + num(r.demanda_kwh, 2) + " kWh. Se vierten " + num(r.excedente_kwh, 1) + " kWh.",
            "La batería entrega " + num(r.descarga_kwh, 2) + " kWh y el sol cubre en el momento " + num(r.solar_directa_kwh, 2) + " kWh. No se importa nada.",
            r.dias_sin_autonomia + " días pierden autonomía. Al cierre quedan " + num(r.b_final_kwh, 2) + " kWh de los " + num(r.bateria_util_kwh, 0) + " útiles.",
          ]} />
        <Jornada titulo={"Día de menos sol (" + datos.peor.fecha + ")"} serie={datos.peor}
          queMuestra="El día de febrero con menos producción, porque ningún día importa energía de la red."
          porQue="Un día nublado es la prueba de si la batería, cargada los días anteriores, aguanta la demanda."
          conclusiones={["La red sigue en cero. La curva de la batería baja cuando hay demanda y no hay sol."]} />
        <p className="fuente">Rendimientos de batería η<sub>c</sub> = {num(r.eta_carga, 2)} y η<sub>d</sub> = {num(r.eta_descarga, 2)}: hipótesis, BeePlanet no publica la ficha.
          {" "}<a href={BASE + "estacion_recarga/T54_balance.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}

function Jornada({ titulo, serie, queMuestra, porQue, conclusiones }: {
  titulo: string; serie: Serie; queMuestra: string; porQue: string; conclusiones: string[];
}) {
  return <Bloque titulo={titulo} queMuestra={queMuestra} porQue={porQue} comoLeer="Hora de Roma. La batería es el estado al final de cada hora."
    conclusiones={conclusiones} fuente="T54_balance_hora.csv">
    <Grafica descripcion={titulo} alto={320} trazas={[
      { type: "scatter", mode: "lines", name: "Producción", x: HORAS, y: serie.produccion_kwh, line: { color: "#f2a01e", shape: "hvh", width: 2.2 } },
      { type: "scatter", mode: "lines", name: "Demanda", x: HORAS, y: serie.demanda_kwh, line: { color: "#306eae", shape: "hvh", width: 2.2 } },
      { type: "scatter", mode: "lines", name: "Red", x: HORAS, y: serie.importacion_kwh, line: { color: "#6b3fa0", shape: "hvh", width: 2.2 } },
      { type: "scatter", mode: "lines", name: "Batería", x: HORAS, y: serie.b_kwh, yaxis: "y2", line: { color: "#3a8a4f", width: 2.2 } },
    ]} capa={{ xaxis: { title: { text: "Hora de Roma" }, range: [0, 24], dtick: 3 },
      yaxis: { title: { text: "kWh en la hora" }, rangemode: "tozero" },
      yaxis2: { title: { text: "kWh en la batería" }, overlaying: "y", side: "right", rangemode: "tozero" },
      legend: { orientation: "h", y: -0.25 } }} />
  </Bloque>;
}
