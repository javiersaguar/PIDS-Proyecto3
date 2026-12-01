import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
type Opcion = {
  opcion: string; demanda_kwh: number; red_kwh: number; autonomia_horas_pct: number; inversion_eur: number; amortizacion_eur_anio: number;
  operacion_eur_anio: number; electricidad_eur_anio: number; coste_total_eur_anio: number; sobrecoste_eur_anio: number;
  eur_por_kg_co2_evitado: number | null; [k: string]: number | string | null;
};
type Partida = { partida: string; tipo: string; eur: number; vida_anios: number; eur_anio: number };
type Datos = { partidas: Partida[]; opciones: Opcion[]; precio_eur_kwh: number; factor_co2: number };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const NOMBRE: Record<string, string> = { red: "Solo red", un_modulo_sin_bateria: "1 módulo sin batería", diseno: "Diseño (1 módulo + 4 kWh)" };

export function T59({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t59_coste");
  const o = Object.fromEntries((datos?.opciones ?? []).map((x) => [x.opcion, x]));
  const f = datos ? String(datos.factor_co2).replace(/\.0$/, "") : "";
  const evitado = (x: Opcion) => Number(x[`co2_evitado_kg_anio_${f}`] ?? 0);
  const listo = datos && o.diseno && o.red;
  return <>
    {listo && <Cifras cifras={[
      { valor: num(o.diseno.inversion_eur, 0) + " €", nombre: "Inversión", detalle: "Módulo, batería y conexión (NREL/NLR ATB 2024)" },
      { valor: num(o.diseno.operacion_eur_anio, 0) + " €/año", nombre: "Operación", detalle: "Coste total " + num(o.diseno.coste_total_eur_anio, 0) + " €/año" },
      { valor: num(o.red.electricidad_eur_anio, 0) + " €/año", nombre: "Cargar de la red", detalle: num(o.red.red_kwh, 0) + " kWh a " + num(datos.precio_eur_kwh, 3) + " €/kWh (Eurostat 2021)" },
      { valor: num(evitado(o.diseno), 1) + " kg", nombre: "CO₂ evitado al año", detalle: num(o.diseno.eur_por_kg_co2_evitado ?? 0, 1) + " € por kg (ISPRA, " + num(datos.factor_co2, 1) + " g/kWh)" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Dice qué cuesta la autonomía y si se justifica por la energía, por el CO₂ o por otra razón.">
      {!listo ? <Cargando error={error} /> : <>
        <Bloque titulo="Coste anual de las tres opciones" queMuestra="Inversión repartida en la vida de cada equipo, operación y electricidad de la red, con la demanda anual de T58."
          porQue="Compara el diseño autónomo con cargar de la red y con un módulo sin batería."
          comoLeer="Precios de EE. UU. en euros (cambio del BCE), sin descontar y sin la marquesina, que la estación necesita igual."
          conclusiones={[
            "La batería es el " + pc(100 * datos.partidas.filter((p) => p.tipo === "inversion" && p.partida.includes("atería")).reduce((s, p) => s + p.eur, 0) / o.diseno.inversion_eur, 0) + " de la inversión.",
            "El diseño cuesta " + num(o.diseno.coste_total_eur_anio, 0) + " € al año frente a " + num(o.red.coste_total_eur_anio, 0) + " € de cargar de la red: la autonomía no se paga con la energía ni con el CO₂ (" +
              num(o.diseno.eur_por_kg_co2_evitado ?? 0, 1) + " € por kg evitado). Solo se justifica si evita una acometida eléctrica, que aquí no se ha cuantificado.",
          ]} fuente="T59_opciones.csv">
          <Grafica descripcion="Coste anual por opción" alto={320} trazas={[
            { type: "bar", name: "Inversión repartida", x: datos.opciones.map((x) => NOMBRE[x.opcion]), y: datos.opciones.map((x) => x.amortizacion_eur_anio), marker: { color: "#306eae" } },
            { type: "bar", name: "Operación", x: datos.opciones.map((x) => NOMBRE[x.opcion]), y: datos.opciones.map((x) => x.operacion_eur_anio), marker: { color: "#3a8a4f" } },
            { type: "bar", name: "Electricidad", x: datos.opciones.map((x) => NOMBRE[x.opcion]), y: datos.opciones.map((x) => x.electricidad_eur_anio), marker: { color: "#d43" } },
          ]} capa={{ barmode: "stack", yaxis: { title: { text: "€ al año" } }, legend: { orientation: "h", y: -0.2 } }} />
        </Bloque>
        <TablaDesplegable titulo="Partidas del diseño" numericas={[2, 3, 4]} cabeceras={["Partida", "Tipo", "€", "Vida (años)", "€/año"]}
          filas={datos.partidas.map((p) => [p.partida, p.tipo, num(p.eur, 0), p.vida_anios, num(p.eur_anio, 1)])} />
        <TablaDesplegable titulo="Opciones" numericas={[1, 2, 3, 4, 5, 6]}
          cabeceras={["Opción", "Red (kWh/año)", "Autonomía", "Inversión (€)", "Coste (€/año)", "CO₂ evitado (kg/año)", "€ por kg evitado"]}
          filas={datos.opciones.map((x) => [NOMBRE[x.opcion], num(x.red_kwh, 1), pc(x.autonomia_horas_pct, 0), num(x.inversion_eur, 0), num(x.coste_total_eur_anio, 0),
            num(evitado(x), 1), x.eur_por_kg_co2_evitado == null ? "—" : num(x.eur_por_kg_co2_evitado, 1)])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T59_coste_co2.ipynb"}>Notebook ejecutado y resultados</a> · Eurostat nrg_pc_205 · BCE · NREL/NLR ATB 2024 · ISPRA 413/2025</p>
      </>}
    </Seccion>
  </>;
}
