import { useState } from "react";
import { num, pc } from "../formato";

type Indicador = number | null;
type Caso = {
  distancia: string; criterio: string; objetivo: string; estado: string;
  meta_viajes_pct: Indicador; meta_extremos_pct: Indicador; estaciones: Indicador;
  pct_cubiertas: Indicador; pct_extremos: Indicador; pct_atendidos_total: Indicador;
  flota: Indicador; anclajes: Indicador; n_opciones_economicas: Indicador;
  cota_viajes_pct: Indicador; cota_extremos_pct: Indicador;
};
type Alternativa = {
  distancia: string; criterio: string; opcion: string; estaciones: number;
  flota: number; anclajes: number; n_atendido: number; margen_parcial_anio_eur: number;
};
export type DatosSolucionesRed = { matriz: Caso[]; opcionales: Alternativa[] };

const casos = [
  ["pie:r300", "300 m a pie"], ["pie:r400", "400 m a pie"], ["pie:r500", "500 m a pie"],
  ["recta:r300", "300 m en recta"], ["recta:r400", "400 m en recta"], ["recta:r500", "500 m en recta"],
];
const estados: Record<string, string> = {
  cumple: "Cumple", "búsqueda sin solución": "Búsqueda sin solución",
  "inviable demostrada": "Inviable demostrada", "condicionado a costes": "Condicionado a costes",
};
const valor = (v: Indicador, porcentaje = false) => v == null ? "—" : porcentaje ? pc(v, 2) : num(v);

function nombreOpcion(codigo: string) {
  const [diseno, politica] = codigo.split(":");
  const variante = diseno.split("_").at(-1);
  const red = variante === "referencia" ? "Red actual" : variante === "reducida" ? "Red reducida" : `Meta del ${variante} %`;
  return politica === "por_tipo" ? `${red}, por tipo de día` : politica === "archivado" ? `${red}, stock archivado` : red;
}

export default function SolucionesRed({ datos }: { datos: DatosSolucionesRed }) {
  const [acceso, setAcceso] = useState("pie:r500");
  const coincide = (r: { distancia: string; criterio: string }) => `${r.distancia}:${r.criterio}` === acceso;
  const filas = datos.matriz.filter((r) => coincide(r) && r.objetivo === "cobertura");
  const resultadoEconomico = datos.matriz.find((r) => coincide(r) && r.objetivo === "beneficio");
  const opciones = datos.opcionales.filter(coincide);
  const cota = filas[0];
  const medidas = [
    ["Estado", (r: Caso) => estados[r.estado] ?? r.estado],
    ["Estaciones", (r: Caso) => valor(r.estaciones)],
    ["Viajes cubiertos", (r: Caso) => valor(r.pct_cubiertas, true)],
    ["Atendidos del total", (r: Caso) => valor(r.pct_atendidos_total, true)],
    ["Patinetes", (r: Caso) => valor(r.flota)],
    ["Anclajes", (r: Caso) => valor(r.anclajes)],
  ] as const;
  return <section className="acogida-peatonal" aria-labelledby="soluciones-titulo" id="soluciones-red">
    <h2 id="soluciones-titulo">Soluciones de red por objetivo</h2>
    <div className="est-controles">
      <label>Acceso en ambos extremos
        <select value={acceso} onChange={(e) => setAcceso(e.target.value)}>
          {casos.map(([id, etiqueta]) => <option key={id} value={id}>{etiqueta}</option>)}
        </select>
      </label>
      {cota && <p aria-live="polite">
        Con todo el catálogo abierto caben hasta {valor(cota.cota_viajes_pct, true)} de los viajes y {valor(cota.cota_extremos_pct, true)} de los extremos.
        La búsqueda exige {valor(cota.meta_extremos_pct)} % de extremos y 375 m de separación.
      </p>}
    </div>
    <div className="acogida-tabla acogida-metas" role="region" aria-label="Metas y recursos por criterio" tabIndex={0}>
      <table>
        <caption>Metas sobre los viajes de febrero</caption>
        <thead><tr><th scope="col">Indicador</th>{filas.map((r) => <th scope="col" key={r.meta_viajes_pct}>
          {r.meta_viajes_pct == null ? "—" : pc(r.meta_viajes_pct, 0)}
        </th>)}</tr></thead>
        <tbody>{medidas.map(([etiqueta, medir]) => <tr key={etiqueta}>
          <th scope="row">{etiqueta}</th>
          {filas.map((r) => <td key={r.meta_viajes_pct}>{medir(r)}</td>)}
        </tr>)}</tbody>
      </table>
    </div>
    <details className="acogida-desglose">
      <summary>Alternativas económicas</summary>
      {resultadoEconomico && <p><strong>Máximo beneficio:</strong> {resultadoEconomico.n_opciones_economicas} opciones condicionadas a costes.</p>}
      <p>Estas redes pueden liderar según el precio de los recursos. El margen parcial anualiza febrero y descuenta la electricidad. El beneficio depende también del equipo y de la operación.</p>
      <div className="acogida-tabla" role="region" aria-label="Alternativas económicas por criterio" tabIndex={0}>
        <table>
          <caption>Alternativas según costes de implantación y operación</caption>
          <thead><tr>{["Red", "Estaciones", "Patinetes", "Anclajes", "Viajes atendidos", "Margen parcial anual"].map(
            (x) => <th scope="col" key={x}>{x}</th>)}</tr></thead>
          <tbody>{opciones.map((r) => <tr key={r.opcion}>
            <th scope="row">{nombreOpcion(r.opcion)}</th><td>{num(r.estaciones)}</td><td>{num(r.flota)}</td>
            <td>{num(r.anclajes)}</td><td>{num(r.n_atendido)}</td><td>{num(r.margen_parcial_anio_eur)} €</td>
          </tr>)}</tbody>
        </table>
      </div>
    </details>
  </section>;
}
