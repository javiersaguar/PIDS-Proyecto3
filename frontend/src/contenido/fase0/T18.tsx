import type { Data } from "plotly.js-dist-min";
import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Totales = {
  periodo: "mes";
  importe_elegible_eur: number;
  importe_elegible_dia_eur: number;
  pct_importe_excluido: number;
  precios_fuera_tolerancia: number;
};
type Dia = {
  fecha: string;
  importe_desbloqueo_eur: number;
  importe_tiempo_eur: number;
};
type Datos = {
  tarifa: { desbloqueo_eur: number; minuto_eur: number };
  resumen: Totales[];
  diario: Dia[];
};

export function T18() {
  const { datos, error } = useDatos<Datos>("fase0/t18_tarifa");
  return (
    <Seccion id="t18" tarea="T18" responsable="Javier Saguar" titulo="Tarifa e importe de los viajes"
      notebook="exploracion/T18_tarifa_ingresos.ipynb"
      objetivo="Comprobar la tarifa por desbloqueo y tiempo. Calcular el importe nominal de los viajes elegibles."
      valor="Mide cuánto cambia la referencia económica al excluir registros con incidencias.">
      {datos ? <Importes datos={datos} /> : <Cargando error={error} />}
    </Seccion>
  );
}

function Importes({ datos }: { datos: Datos }) {
  const resumen = datos.resumen[0];
  const dias = datos.diario;

  const traza = (nombre: string, color: string, clave: "importe_desbloqueo_eur" | "importe_tiempo_eur"): Data => ({
    type: "bar", name: nombre, x: dias.map((d) => d.fecha), y: dias.map((d) => d[clave]),
    marker: { color }, hovertemplate: "%{x|%d/%m}<br>%{y:.2f} €<extra>%{fullData.name}</extra>",
  });
  const { desbloqueo_eur: fijo, minuto_eur: minuto } = datos.tarifa;
  return (
    <Bloque titulo="Importe diario por componente"
      queMuestra={`La tarifa de ${num(fijo, 2)} € por desbloqueo y ${num(minuto, 2)} € por minuto, aplicada a los viajes elegibles.`}
      porQue="Las duraciones anómalas concentran parte del importe bruto del fichero."
      comoLeer="Cada barra suma desbloqueo y tiempo para las salidas de un día. Las cifras proceden de los precios registrados."
      conclusiones={[`${num(resumen.precios_fuera_tolerancia)} precios superan la tolerancia de la comprobación en febrero.`]}
      fuente="tablas/exploracion/T18_resumen.csv y T18_ingresos_diarios.csv">
      <Cifras cifras={[
        { valor: `${num(resumen.importe_elegible_eur, 2)} €`, nombre: "importe nominal elegible" },
        { valor: `${num(resumen.importe_elegible_dia_eur, 2)} €`, nombre: "importe nominal diario" },
        { valor: pc(resumen.pct_importe_excluido), nombre: "del importe bruto en registros excluidos" },
      ]} />
      <Grafica descripcion="Desbloqueo y tiempo de los viajes elegibles, por fecha"
        trazas={[traza("Desbloqueo", "#286db0", "importe_desbloqueo_eur"), traza("Tiempo", "#1b9189", "importe_tiempo_eur")]}
        capa={{
          barmode: "stack", xaxis: { type: "date", tickformat: "%d/%m", showgrid: false },
          yaxis: { title: { text: "Importe nominal (€)" }, rangemode: "tozero" },
        }} />
    </Bloque>
  );
}
