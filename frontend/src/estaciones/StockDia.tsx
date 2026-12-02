import { useState } from "react";
import { num, pc, TIPO_DIA } from "../formato";

const ESCENARIOS = {
  actual_300_recta: "Red actual · 300 m en recta",
  actual_500_dimensionada: "Red actual · 500 m a pie",
  t99_102_500_dimensionada: "Rediseño de 102 estaciones · 500 m a pie",
} as const;
type Escenario = keyof typeof ESCENARIOS;
const POLITICAS = { unico_archivado: "Stock archivado", unico: "Stock fijo", por_tipo: "Stock por tipo de día" };
const TRANSICIONES = { viernes_sabado: "Viernes a sábado", domingo_lunes: "Domingo a lunes", mismo_tipo: "Mismo tipo de día" };

type Fila = { escenario: Escenario };
export type DatosStockDia = {
  objetivo_servicio: number;
  max_traslados: number;
  comparacion: (Fila & {
    politica: keyof typeof POLITICAS; n_atendido: number; flota: number; anclajes: number;
    pct_atendidos_cubiertos: number; patinetes_movidos: number; km_rebalanceo: number;
  })[];
  tipo_dia: (Fila & { tipo: string; cubiertas: number; atendidos: number; pct_atendidos_cubiertos: number })[];
  rebalanceo: (Fila & { transicion: keyof typeof TRANSICIONES; noches: number; patinetes_movidos: number; km: number })[];
  estaciones: (Fila & { station_id: string; stock_laborable: number; stock_fin_de_semana: number; anclajes: number })[];
};

const METRICAS = [
  ["n_atendido", "Viajes atendidos"], ["pct_atendidos_cubiertos", "Servicio"], ["flota", "Patinetes"],
  ["anclajes", "Anclajes"], ["patinetes_movidos", "Traslados"], ["km_rebalanceo", "km estimados"],
] as const;

export default function StockDia({ datos }: { datos: DatosStockDia }) {
  const [escenario, setEscenario] = useState<Escenario>("t99_102_500_dimensionada");
  const [estacion, setEstacion] = useState("");
  const filas = datos.comparacion.filter((f) => f.escenario === escenario);
  const dias = datos.tipo_dia.filter((f) => f.escenario === escenario);
  const noches = datos.rebalanceo.filter((f) => f.escenario === escenario);
  const estaciones = datos.estaciones.filter((f) => f.escenario === escenario);
  const foco = estaciones.find((f) => f.station_id === estacion) ?? estaciones[0];
  return (
    <section className="acogida-peatonal" id="stock-por-dia" aria-labelledby="stock-dia-titulo">
      <h2 id="stock-dia-titulo">Stock por tipo de día</h2>
      <p>En febrero, ambas políticas se dimensionan para atender al menos el {pc(datos.objetivo_servicio, 0)} de los viajes cubiertos.
        El stock por tipo de día reparte la misma flota de dos formas con anclajes comunes y hasta {num(datos.max_traslados)} traslados por noche.</p>
      <div className="est-controles">
        <label>Red y acceso
          <select value={escenario} onChange={(e) => { setEscenario(e.target.value as Escenario); setEstacion(""); }}>
            {Object.entries(ESCENARIOS).map(([k, etiqueta]) => <option key={k} value={k}>{etiqueta}</option>)}
          </select>
        </label>
      </div>
      <div className="acogida-tabla acogida-stock-mensual" role="region" aria-label="Comparación mensual de inventario" tabIndex={0}>
        <table>
          <caption>Resultados mensuales · {ESCENARIOS[escenario]}</caption>
          <thead><tr><th scope="col">Indicador</th>{filas.map((f) => <th scope="col" key={f.politica}>{POLITICAS[f.politica]}</th>)}</tr></thead>
          <tbody>{METRICAS.map(([clave, etiqueta]) => <tr key={clave}>
            <th scope="row">{etiqueta}</th>
            {filas.map((f) => <td key={f.politica}>
              {clave === "pct_atendidos_cubiertos" ? pc(f[clave], 2) : num(f[clave], clave === "km_rebalanceo" ? 1 : 0)}
            </td>)}
          </tr>)}</tbody>
        </table>
      </div>
      <details className="acogida-desglose">
        <summary>Desglose del stock por tipo de día</summary>
        <div className="acogida-desglose-tablas">
          <div className="acogida-tabla" role="region" aria-label="Servicio por tipo de día" tabIndex={0}>
            <table>
              <caption>Servicio por tipo de día</caption>
              <thead><tr>{["Día", "Cubiertos", "Atendidos", "Servicio"].map((x) => <th scope="col" key={x}>{x}</th>)}</tr></thead>
              <tbody>{dias.map((f) => <tr key={f.tipo}>
                <th scope="row">{TIPO_DIA[f.tipo]}</th><td>{num(f.cubiertas)}</td>
                <td>{num(f.atendidos)}</td><td>{pc(f.pct_atendidos_cubiertos, 2)}</td>
              </tr>)}</tbody>
            </table>
          </div>
          <div className="acogida-tabla" role="region" aria-label="Traslados por transición" tabIndex={0}>
            <table>
              <caption>Rebalanceo a las 04:00</caption>
              <thead><tr>{["Transición", "Noches", "Traslados", "km estimados"].map((x) => <th scope="col" key={x}>{x}</th>)}</tr></thead>
              <tbody>{noches.map((f) => <tr key={f.transicion}>
                <th scope="row">{TRANSICIONES[f.transicion]}</th><td>{num(f.noches)}</td>
                <td>{num(f.patinetes_movidos)}</td><td>{num(f.km, 1)}</td>
              </tr>)}</tbody>
            </table>
          </div>
        </div>
        {foco && <div className="est-controles">
          <label>Estación y stock de diseño
            <select value={foco.station_id} onChange={(e) => setEstacion(e.target.value)}>
              {estaciones.map((f) => <option key={f.station_id}>{f.station_id}</option>)}
            </select>
          </label>
          <p aria-live="polite">
            {num(foco.stock_laborable)} patinetes en laborables · {num(foco.stock_fin_de_semana)} en fin de semana · {num(foco.anclajes)} anclajes
          </p>
        </div>}
      </details>
    </section>
  );
}
