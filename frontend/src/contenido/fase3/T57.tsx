import type { Data } from "plotly.js-dist-min";
import { useState } from "react";
import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, Segmentado, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
type Serie = "red" | "estacion";
type Metrica = { serie: Serie; modelo: string; mae_kwh: number; rmse_kwh: number; mase: number; error_energia_pct: number };
type Datos = {
  estacion: string; metricas: Metrica[];
  semana: Record<Serie, { hora_roma: string[]; real: number[]; tipo_dia_hora_nivel: number[]; tipo_dia_franja: number[]; ingenua_estacional: (number | null)[] }>;
};
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const NOMBRE: Record<string, string> = {
  tipo_dia_franja: "Tipo de día × franja", tipo_dia_hora: "Tipo de día × hora", tipo_dia_franja_nivel: "Tipo de día × franja con nivel",
  tipo_dia_hora_nivel: "Tipo de día × hora con nivel", media: "Media", ingenua_estacional: "Semana anterior",
};

export function T57({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t57_prevision");
  const [serie, setSerie] = useState<Serie>("red");
  const m = (s: Serie) => (datos?.metricas ?? []).filter((x) => x.serie === s).sort((a, b) => a.mase - b.mase);
  const mejor = { red: m("red")[0], estacion: m("estacion")[0] };
  const ingenua = (s: Serie) => m(s).find((x) => x.modelo === "ingenua_estacional");
  return <>
    {datos && mejor.red && mejor.estacion && <Cifras cifras={[
      { valor: num(mejor.red.mase, 2), nombre: "MASE en la red", detalle: NOMBRE[mejor.red.modelo] + " · semana anterior " + num(ingenua("red")?.mase ?? 0, 2) },
      { valor: num(mejor.estacion.mase, 2), nombre: "MASE en la estación", detalle: NOMBRE[mejor.estacion.modelo] },
      { valor: num(mejor.red.mae_kwh, 3) + " kWh", nombre: "Error medio por hora (red)", detalle: "Semana del 22 al 28 de febrero" },
      { valor: pc(mejor.red.error_energia_pct, 0), nombre: "Error de energía semanal (red)", detalle: "La demanda crece durante el mes" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Dice qué parte de la gestión de la estación se puede planificar con antelación y con qué error.">
      {!datos ? <Cargando error={error} /> : <>
        <Bloque titulo="La semana reservada: real y prevista" queMuestra="Demanda horaria del 22 al 28 de febrero, que el modelo no ha visto, frente a las previsiones."
          porQue="Es la prueba del modelo: se entrenó solo con el 1–21 de febrero."
          comoLeer="MASE (Hyndman y Koehler, 2006): error medio dividido por el de repetir la semana anterior dentro del entrenamiento. Por debajo de 1, el modelo mejora esa referencia."
          conclusiones={[
            "Red: " + NOMBRE[mejor.red.modelo] + " da un MASE de " + num(mejor.red.mase, 2) + "; las franjas pierden la forma de la curva.",
            "Estación: con una demanda escasa y a saltos, " + NOMBRE[mejor.estacion.modelo].toLowerCase() + " da " + num(mejor.estacion.mase, 2) + ".",
            "Solo hay tres semanas de entrenamiento y una de validación; la variante con nivel se eligió viendo esa semana.",
          ]} fuente="T57_semana_reservada.csv">
          <Segmentado etiqueta="Serie" valor={serie} cambiar={setSerie} opciones={[{ valor: "red", texto: "Toda la red" }, { valor: "estacion", texto: "Estación " + datos.estacion.slice(-9, -4) }]} />
          <Grafica descripcion="Demanda real y prevista en la semana reservada" alto={340} trazas={[
            { type: "scatter", mode: "lines", name: "Real", x: datos.semana[serie].hora_roma, y: datos.semana[serie].real, fill: "tozeroy",
              line: { color: "#306eae", shape: "hv", width: 1 }, fillcolor: "rgba(48, 110, 174, 0.25)" },
            ...(["tipo_dia_hora_nivel", "tipo_dia_franja", "ingenua_estacional"] as const).map((k, i): Data => ({
              type: "scatter", mode: "lines", name: NOMBRE[k], x: datos.semana[serie].hora_roma, y: datos.semana[serie][k],
              line: { color: ["#d43", "#3a8a4f", "#999"][i], shape: "hv", width: 1.3, dash: k === "ingenua_estacional" ? "dot" : "solid" } })),
          ]} capa={{ yaxis: { title: { text: "kWh AC por hora" }, rangemode: "tozero" }, legend: { orientation: "h", y: -0.2 } }} />
        </Bloque>
        <TablaDesplegable titulo="Error de cada modelo en la semana reservada" numericas={[2, 3, 4, 5]}
          cabeceras={["Serie", "Modelo", "MAE (kWh)", "RMSE (kWh)", "MASE", "Error de energía"]}
          filas={datos.metricas.map((x) => [x.serie === "red" ? "Red" : "Estación", NOMBRE[x.modelo] ?? x.modelo, num(x.mae_kwh, 3), num(x.rmse_kwh, 3),
            num(x.mase, 2), pc(x.error_energia_pct, 1)])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T57_prevision.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
