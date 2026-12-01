import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const MESES = ["E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];
type Mes = { mes: number; produccion_kwh: number; demanda_kwh: number; importacion_kwh: number };
type Resumen = { produccion_kwh: number; demanda_kwh: number; importacion_kwh: number; excedente_kwh: number; pct_horas_autonomas: number };
type Datos = { resumen: Resumen; meses: Mes[] };

export function T58({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t58_anual");
  const r = datos?.resumen;
  const febrero = datos?.meses.find((m) => m.mes === 2);
  return <>
    {r && febrero && <Cifras cifras={[
      { valor: num(r.produccion_kwh, 0) + " kWh", nombre: "Producción del año típico", detalle: "0,445 kWp a 190°" },
      { valor: pc(100 * febrero.produccion_kwh / r.produccion_kwh, 1), nombre: "Parte de febrero", detalle: num(febrero.produccion_kwh, 1) + " kWh" },
      { valor: num(r.importacion_kwh, 0) + " kWh", nombre: "Red en el año repetido", detalle: num(r.demanda_kwh, 0) + " kWh de demanda repetida" },
      { valor: num(r.excedente_kwh, 0) + " kWh", nombre: "Vertido", detalle: pc(r.pct_horas_autonomas, 0) + " de las horas activas" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Javier Saguar" objetivo={tarea.objetivo}
      valor="Repite la demanda de febrero sobre el año típico. Febrero de 2021 tiene toque de queda y no representa un mes sin restricciones.">
      {!datos || !r ? <Cargando error={error} /> : <>
        <Bloque titulo="Producción y demanda repetida" queMuestra="kWh de cada mes del año meteorológico, con la demanda horaria de febrero colocada una detrás de otra."
          porQue="Sirve para ver si el invierno del año típico pide red, no para predecir los viajes de un año sin toque de queda."
          comoLeer="La demanda cambia de mes porque los meses no duran lo mismo y el perfil se repite en bloque. No es una estacionalidad observada."
          conclusiones={[
            "El año produce " + num(r.produccion_kwh, 0) + " kWh y no se importa nada.",
            "Se vierten " + num(r.excedente_kwh, 0) + " kWh.",
          ]} fuente="T58_meses.csv">
          <Grafica descripcion="Producción y demanda por mes" alto={300} trazas={[
            { type: "bar", name: "Producción", x: MESES, y: datos.meses.map((m) => m.produccion_kwh), marker: { color: "#e39b2b" } },
            { type: "bar", name: "Demanda repetida", x: MESES, y: datos.meses.map((m) => m.demanda_kwh), marker: { color: "#2f6fad" } },
          ]} capa={{ barmode: "group", yaxis: { title: { text: "kWh" }, rangemode: "tozero" }, legend: { orientation: "h", y: -0.2 } }} />
        </Bloque>
        <p className="fuente"><a href={BASE + "estacion_recarga/T58_anual.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
