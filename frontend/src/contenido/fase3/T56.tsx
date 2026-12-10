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

type Politica = {
  caso: string; politica: string; listos_min: number | null; listo_pct: number | null; espera_max_s: number | null;
  atendidos: number; rechazos_bateria: number; pendiente_kwh: number; soc_final_pct: number; red_kwh_ac: number; red_pico_kw: number;
  red_en_sol_pct: number; estacion_kwh_ac: number; diseno_red_kwh: number; diseno_autonomia_pct: number;
  sin_bateria_red_kwh: number; sin_bateria_autonomia_pct: number; deterioro_pct: number; admisible: boolean;
};
type Datos = {
  estacion: string; politicas: Politica[]; dia_medio: Record<string, number>[]; produccion_dia: number[];
  hipotesis: { listos_min: number; listo_pct: number; espera_max_h: number; deterioro_admisible_pct: number };
};
const NOMBRE: Record<string, string> = { inmediata: "Inmediata", sol: "Sol", sol_reserva: "Sol con reserva" };
const COLOR: Record<string, string> = { inmediata: "#306eae", sol: "#f2a01e", sol_reserva: "#3a8a4f" };
const HORAS = Array.from({ length: 24 }, (_, i) => i + 0.5);

export function T56({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t56_carga_solar");
  const p = Object.fromEntries((datos?.politicas ?? []).map((x) => [x.caso, x]));
  const listo = datos && p.inmediata && p.sol_reserva;
  const curva = (campo: "estacion" | "red"): Data[] => Object.keys(NOMBRE).map((k) => ({
    type: "scatter", mode: "lines", name: NOMBRE[k], x: HORAS, y: datos!.dia_medio.map((h) => h[`${k}_${campo}`]),
    line: { color: COLOR[k], shape: "hvh", width: 2.2 },
  }));
  return <>
    {listo && <Cifras cifras={[
      { valor: String(p.sol_reserva.rechazos_bateria), nombre: "Viajes perdidos por batería", detalle: "Sol con reserva · " + p.sol.rechazos_bateria + " solo con sol · " + p.inmediata.rechazos_bateria + " inmediata" },
      { valor: pc(p.sol_reserva.sin_bateria_autonomia_pct, 0), nombre: "Autonomía sin batería fija", detalle: "1 módulo · " + pc(p.inmediata.sin_bateria_autonomia_pct, 0) + " con carga inmediata" },
      { valor: num(p.sol_reserva.pendiente_kwh, 1) + " kWh", nombre: "Pendiente al cierre", detalle: "Flota al " + pc(p.sol_reserva.soc_final_pct, 1) + " · " + num(p.inmediata.pendiente_kwh, 2) + " kWh inmediata" },
      { valor: num(p.sol_reserva.red_pico_kw, 1) + " kW", nombre: "Pico de toda la red sin paneles", detalle: num(p.inmediata.red_pico_kw, 2) + " kW con carga inmediata" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Dice si mover la recarga a las horas de sol ahorra red o batería sin perder servicio.">
      {!listo ? <Cargando error={error} /> : <>
        <p className="cifras-caso">
          Esta prueba se hizo con un cargador en cada anclaje, el supuesto de partida. El diseño final comparte un cargador por
          estación (T105–T106), que carga los patinetes de uno en uno y reparte las cargas en el tiempo.
        </p>
        <Bloque titulo="Cuándo se carga en la estación" queMuestra="Energía AC que piden los cargadores de la estación elegida en cada hora del día medio de febrero, con las tres políticas, frente a la producción de un módulo."
          porQue="Si la carga cae dentro de la producción, la estación no necesita guardar energía para la tarde."
          comoLeer={"Sol con reserva: carga con el sol, pero si quedan menos de " + datos.hipotesis.listos_min + " patinetes al " + datos.hipotesis.listo_pct +
            " % carga ya, y nadie espera más de " + datos.hipotesis.espera_max_h + " h."}
          conclusiones={[
            "Con un módulo y sin batería, la carga con sol sube la autonomía del " + pc(p.inmediata.sin_bateria_autonomia_pct, 0) + " al " +
              pc(p.sol_reserva.sin_bateria_autonomia_pct, 0) + " de las horas activas y baja la red de " + num(p.inmediata.sin_bateria_red_kwh, 2) + " a " +
              num(p.sol_reserva.sin_bateria_red_kwh, 2) + " kWh en febrero.",
            "Lo que llegó de noche se carga al salir el sol, a las 8–9 h, cuando aún produce poco: la batería fija sigue haciendo falta para el 100 %. Con la de 4 kWh las tres políticas dan el " +
              pc(p.sol_reserva.diseno_autonomia_pct, 0) + ".",
          ]} fuente="T56_dia_medio.csv">
          <Grafica descripcion="Carga de la estación por hora y política" alto={320} trazas={[
            { type: "bar", name: "Producción de 1 módulo", x: HORAS, y: datos.produccion_dia, marker: { color: "rgba(242, 193, 78, 0.35)" } },
            ...curva("estacion"),
          ]} capa={{ xaxis: { title: { text: "Hora de Roma" }, range: [0, 24], dtick: 3 }, yaxis: { title: { text: "kWh AC por hora" } }, bargap: 0,
            legend: { orientation: "h", y: -0.25 } }} />
        </Bloque>
        <Bloque titulo="Toda la red sin paneles" queMuestra="La misma curva para las 128 estaciones juntas."
          porQue="Cargar con el sol sin producción propia solo mueve la demanda a la red y la concentra."
          conclusiones={["El " + pc(p.sol_reserva.red_en_sol_pct, 0) + " de la energía se carga con sol (" + pc(p.inmediata.red_en_sol_pct, 0) +
            " con carga inmediata) y el pico pasa de " + num(p.inmediata.red_pico_kw, 2) + " a " + num(p.sol_reserva.red_pico_kw, 2) + " kW."]}
          fuente="T56_politicas.csv">
          <Grafica descripcion="Carga de toda la red por hora y política" alto={300} trazas={curva("red")}
            capa={{ xaxis: { title: { text: "Hora de Roma" }, range: [0, 24], dtick: 3 }, yaxis: { title: { text: "kWh AC por hora" } }, legend: { orientation: "h", y: -0.25 } }} />
        </Bloque>
        <TablaDesplegable titulo="Políticas y sensibilidad de la reserva" numericas={[1, 2, 3, 4, 5, 6, 7]}
          cabeceras={["Caso", "Rechazos por batería", "Deterioro", "Pendiente (kWh)", "Red sin paneles (kWh)", "Pico red (kW)", "Autonomía sin batería", "Autonomía diseño"]}
          filas={datos.politicas.map((x) => [x.caso.replaceAll("_", " "), x.rechazos_bateria, pc(x.deterioro_pct, 3) + (x.admisible ? "" : " ✗"),
            num(x.pendiente_kwh, 2), num(x.red_kwh_ac, 1), num(x.red_pico_kw, 2), pc(x.sin_bateria_autonomia_pct, 0), pc(x.diseno_autonomia_pct, 0)])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T56_carga_solar.ipynb"}>Notebook ejecutado y resultados</a> · Deterioro admisible fijado antes de simular: {num(datos.hipotesis.deterioro_admisible_pct, 1)} % de los viajes atendidos</p>
      </>}
    </Seccion>
  </>;
}
