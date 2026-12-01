import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
type Fila = { modelo: string; mae_wh: number; mae_activas_wh: number; horas: number; horas_activas: number };
type Datos = { resumen: Fila[]; desde: string; hora: number[]; observada: number[]; persistencia: number[]; media: number[] };

export function T57({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t57_prevision");
  const media = datos?.resumen.find((r) => r.modelo === "media");
  const ayer = datos?.resumen.find((r) => r.modelo === "persistencia");
  return <>
    {datos && media && ayer && <Cifras cifras={[
      { valor: num(media.mae_wh, 0) + " Wh", nombre: "Error de la media", detalle: "Todas las horas de la semana de prueba" },
      { valor: num(ayer.mae_wh, 0) + " Wh", nombre: "Error de ayer", detalle: "La misma hora del día anterior" },
      { valor: num(media.mae_activas_wh, 0) + " Wh", nombre: "Error con demanda", detalle: media.horas_activas + " horas de la semana" },
      { valor: String(media.horas), nombre: "Horas de prueba", detalle: "Desde el " + datos.desde.slice(8) + "/02" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Javier Saguar" objetivo={tarea.objetivo}
      valor="Mide el error de dos previsiones hechas solo con días ya vistos. No cambia el diseño.">
      {!datos || !media || !ayer ? <Cargando error={error} /> : <>
        <Bloque titulo="Semana del 22 al 28, por hora" queMuestra="Demanda media de cada hora en la semana de prueba, y las dos previsiones."
          porQue="Con 28 días, la media de la hora es el punto de partida que un modelo más fino tendría que mejorar."
          comoLeer="Wh medios. La semana de prueba no entra en el cálculo de la media ni en el diseño de T55."
          conclusiones={[
            "La media de la hora se equivoca " + num(media.mae_wh, 0) + " Wh; la misma hora de ayer, " + num(ayer.mae_wh, 0) + " Wh.",
            "En las horas con demanda el error de la media es " + num(media.mae_activas_wh, 0) + " Wh, del orden de la propia demanda.",
          ]} fuente="T57_prevision.csv">
          <Grafica descripcion="Demanda observada y prevista en la semana de prueba" alto={300} trazas={[
            { type: "scatter", mode: "lines", name: "Observada", x: datos.hora, y: datos.observada, line: { color: "#2f6fad", shape: "hvh", width: 2.2 } },
            { type: "scatter", mode: "lines", name: "Ayer", x: datos.hora, y: datos.persistencia, line: { color: "#7a4ea3", shape: "hvh", width: 2.2 } },
            { type: "scatter", mode: "lines", name: "Media de la hora", x: datos.hora, y: datos.media, line: { color: "#e39b2b", shape: "hvh", width: 2.2 } },
          ]} capa={{ xaxis: { title: { text: "Hora de Roma" }, dtick: 3, range: [0, 23] }, yaxis: { title: { text: "Wh" }, rangemode: "tozero" },
            legend: { orientation: "h", y: -0.25 } }} />
        </Bloque>
        <p className="fuente"><a href={BASE + "estacion_recarga/T57_prevision.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
