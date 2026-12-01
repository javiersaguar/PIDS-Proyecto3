import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const COLOR: Record<string, string> = { "0": "#7a4ea3", "4": "#2f6fad", "8": "#2e7d4f", "12": "#e39b2b" };
type Ficha = {
  direccion: string; modulos: number; kwp: number; superficie_modulos_m2: number; marquesina_m2: number;
  bateria_nominal_kwh: number; bateria_util_kwh: number; potencia_kw: number; pct_horas_autonomas: number;
  importacion_kwh: number; factible: boolean; acimut: number;
};
type Paso = { objetivo_pct: number; alcanzado: boolean; modulos: number; bateria_nominal_kwh: number; modulos_extra: number | null; bateria_extra_kwh: number | null };
type Fila = {
  modulos: number; kwp: number; bateria_nominal_kwh: number; clima: string; pct_horas_autonomas: number;
  importacion_kwh: number; excedente_kwh: number; superficie_modulos_m2: number; factible: boolean;
};
type Escala = { febrero_kwh: number; febrero_escalado_kwh: number; diferencia_pct: number };
type Datos = {
  ficha: Ficha; pasos: Paso[]; escala: Escala; sin_bateria_pct: number; modulos: number[];
  series: Record<string, Record<string, number[]>>; barrido: Fila[];
};

export function T55({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t55_disenos");
  const f = datos?.ficha;
  const fuera = datos?.barrido.filter((r) => !r.factible).length ?? 0;
  return <>
    {f && <Cifras cifras={[
      { valor: f.modulos + " × " + num(f.kwp, 3) + " kWp", nombre: "Diseño elegido", detalle: f.direccion + " · acimut " + f.acimut + "°" },
      { valor: num(f.bateria_nominal_kwh, 0) + " kWh", nombre: "Batería", detalle: num(f.potencia_kw, 0) + " kW · " + num(f.bateria_util_kwh, 0) + " kWh útiles" },
      { valor: pc(f.pct_horas_autonomas, 0), nombre: "Horas activas autónomas", detalle: num(f.importacion_kwh, 2) + " kWh de la red" },
      { valor: num(f.superficie_modulos_m2, 2) + " m²", nombre: "Superficie de módulos", detalle: "Marquesina de " + num(f.marquesina_m2, 0) + " m²" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Javier Saguar" objetivo={tarea.objetivo}
      valor="Elige el diseño con menos módulos y, a igualdad, menos batería, entre los que caben y llegan al 95 % de horas activas autónomas.">
      {!datos || !f ? <Cargando error={error} /> : <>
        <Frente datos={datos} clima="referencia" titulo="Producción de referencia" />
        <Frente datos={datos} clima="baja" titulo="Producción un 40 % menor" />
        <Tabla datos={datos} />
        <p className="fuente">
          Sin batería, el máximo del barrido es el {pc(datos.sin_bateria_pct, 0)} de las horas activas: no llega al 90 %.
          Pasar del 90 % al 95 % pide {datos.pasos[1].modulos_extra ?? 0} módulos y {num(datos.pasos[1].bateria_extra_kwh ?? 0, 0)} kWh más.
          {" "}{fuera === 0 ? "Todos los diseños caben en la marquesina." : fuera + " diseños superan la marquesina y no son factibles en esta ubicación."}
          {" "}PVWatts con {num(f.kwp, 3)} kWp da {num(datos.escala.febrero_kwh, 2)} kWh en febrero, un {num(datos.escala.diferencia_pct, 2)} %
          por encima de escalar la serie de 1 kWp ({num(datos.escala.febrero_escalado_kwh, 2)} kWh).
          {" "}<a href={BASE + "estacion_recarga/T55_disenos.ipynb"}>Notebook ejecutado y resultados</a>
        </p>
      </>}
    </Seccion>
  </>;
}

function Frente({ datos, clima, titulo }: { datos: Datos; clima: string; titulo: string }) {
  const serie = datos.series[clima];
  return <Bloque titulo={titulo} queMuestra="Porcentaje de horas con demanda que se sirven sin importar, según el número de módulos y la batería."
    porQue="El 90 % y el 95 % son sensibilidades. La curva dice cuánto hay que añadir para pasar de una a la otra."
    comoLeer="Las líneas de 4, 8 y 12 kWh se solapan cuando la importación ya es cero. La de 0 kWh es la referencia sin almacenamiento."
    conclusiones={clima === "referencia" ? [
      "Un módulo y 4 kWh llegan al 100 %. Cero módulos se quedan en cero: la batería empieza vacía y no se carga.",
      "Cero kWh de batería se queda en el " + pc(datos.sin_bateria_pct, 0) + " con los ocho módulos que caben.",
    ] : ["Con un 40 % menos de producción, un módulo y 4 kWh siguen en el 100 %."]}
    fuente="T55_barrido.csv">
    <Grafica descripcion={titulo} alto={300} trazas={Object.keys(serie).map((k) => ({
      type: "scatter", mode: "lines+markers", name: k + " kWh", x: datos.modulos, y: serie[k],
      line: { color: COLOR[k], width: 2.2 }, marker: { size: 6 },
    }))} capa={{ xaxis: { title: { text: "Módulos" }, dtick: 1 }, yaxis: { title: { text: "% de horas activas autónomas" }, range: [0, 105] },
      legend: { orientation: "h", y: -0.25 },
      shapes: [90, 95].map((y) => ({ type: "line", xref: "paper", x0: 0, x1: 1, y0: y, y1: y, line: { color: "#888", width: 1, dash: "dot" } })) }} />
  </Bloque>;
}

function Tabla({ datos }: { datos: Datos }) {
  const filas = datos.barrido.filter((r) => r.clima === "referencia").map((r) => [
    String(r.modulos), num(r.kwp, 3), num(r.bateria_nominal_kwh, 0), pc(r.pct_horas_autonomas, 0),
    num(r.importacion_kwh, 2), num(r.excedente_kwh, 1), r.factible ? "sí" : "no",
  ]);
  return <TablaDesplegable titulo="Barrido con la producción de referencia" cabeceras={["Módulos", "kWp", "Batería (kWh)", "Horas autónomas", "Red (kWh)", "Excedente (kWh)", "Cabe"]} filas={filas} />;
}
