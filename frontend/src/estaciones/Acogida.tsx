import { useEffect, useMemo, useState } from "react";
import type { Layer, MapViewState } from "@deck.gl/core";
import { ScatterplotLayer } from "@deck.gl/layers";
import DeckGL from "@deck.gl/react";
import { Grafica } from "../componentes/Grafica";
import { num, pc } from "../formato";
import { fondoLocalizacion } from "../localizacion/capas";
import { cargarBaseRoma, type Base } from "../mapa/datos";
import { TEMAS } from "../mapa/tema";
import VistaEstaciones from "./VistaEstaciones";
import "./acogida.css";

type Criterio = { id: string; etiqueta: string };
type Resumen = {
  estaciones: number; n_atendido: number; pct_cubiertas: number; pct_atendidos_total: number;
  flota: number; anclajes: number; patinetes_movidos: number; kwh_dia_bateria: number;
  p90_pie_origen_m?: number; dimensionado_archivado?: boolean;
};
type Estacion = {
  station_id: string; lon: number; lat: number; stock_inicial: number; anclajes: number;
  salidas: number; llegadas: number; via?: string; parada?: string;
};
type Red = { id: string; resumen: Resumen; estaciones: Estacion[] };
type Comparacion = {
  criterios: Criterio[];
  disenos: (Omit<Resumen, "n_atendido" | "pct_atendidos_total" | "patinetes_movidos"> & {
    criterio: string; etiqueta: string; atendidos: number; kwh_dia_ac: number;
  })[];
  efectos: { criterio: string; desde: number; hasta: number; atendidos_mas: number }[];
};
const TEMA = TEMAS.claro;
const ROMA: MapViewState = { longitude: 12.484, latitude: 41.885, zoom: 11.6, minZoom: 10, maxZoom: 19, pitch: 0, bearing: 0 };

async function leer<T>(nombre: string, signal: AbortSignal): Promise<T> {
  const res = await fetch(`${import.meta.env.BASE_URL}datos/fase1/${nombre}.json`, { signal });
  if (!res.ok) throw new Error(`No se pudo cargar ${nombre} (${res.status}).`);
  return res.json() as Promise<T>;
}

function useDatos<T>(nombre: string) {
  const [estado, fijar] = useState<{ nombre: string; dato?: T; error?: string }>();
  useEffect(() => {
    const ctrl = new AbortController();
    leer<T>(nombre, ctrl.signal).then((dato) => fijar({ nombre, dato })).catch((e: Error) => {
      if (!ctrl.signal.aborted) fijar({ nombre, error: e.message });
    });
    return () => ctrl.abort();
  }, [nombre]);
  return estado?.nombre === nombre ? estado : undefined;
}

function MapaRed({ red }: { red: Red }) {
  const [base, setBase] = useState<Base | null>(null);
  const [id, setId] = useState("");
  useEffect(() => { cargarBaseRoma().then(setBase).catch(() => setBase(null)); }, []);
  const foco = red.estaciones.find((s) => s.station_id === id) ?? red.estaciones[0];
  const capas = useMemo((): Layer[] => [
    ...(base ? fondoLocalizacion(base, TEMA, true) : []),
    new ScatterplotLayer<Estacion>({
      id: "acogida-estaciones", data: red.estaciones,
      getPosition: (e) => [e.lon, e.lat], getRadius: (e) => e.station_id === foco.station_id ? 9 : 5,
      radiusUnits: "pixels", getFillColor: (e) => e.station_id === foco.station_id ? [156, 66, 31] : [0, 112, 161],
      pickable: true, stroked: true, getLineColor: [255, 255, 255], lineWidthUnits: "pixels", getLineWidth: 1,
      onClick: ({ object }) => { if (object) setId(object.station_id); },
      updateTriggers: { getRadius: foco.station_id, getFillColor: foco.station_id },
    }),
  ], [base, red, foco.station_id]);
  return (
    <>
      <div className="acogida-mapa">
        <DeckGL initialViewState={ROMA} controller layers={capas}
          getTooltip={({ object }) => object && `${object.station_id} · ${object.anclajes} anclajes`} />
      </div>
      <div className="est-controles">
        <label>Estación
          <select value={foco.station_id} onChange={(e) => setId(e.target.value)}>
            {red.estaciones.map((e) => <option key={e.station_id} value={e.station_id}>{e.via || e.station_id}</option>)}
          </select>
        </label>
        <div><strong>{foco.via || foco.station_id}</strong> · {num(foco.stock_inicial)} patinetes iniciales · {num(foco.anclajes)} anclajes
          <br />{num(foco.salidas)} salidas y {num(foco.llegadas)} llegadas en febrero{foco.parada ? ` · ${foco.parada}` : ""}</div>
      </div>
    </>
  );
}

export function SelectorEstaciones() {
  const comp = useDatos<Comparacion>("t92_comparacion");
  const [criterio, setCriterio] = useState("r300");
  const [escenario, setEscenario] = useState("");
  const dato = useDatos<{ redes: Red[] }>(`t92_estaciones_${criterio}`);
  const redes = dato?.dato?.redes;
  const red = redes?.find((r) => r.id === escenario) ?? redes?.find((r) => r.id === "diseno")
    ?? redes?.find((r) => r.resumen.dimensionado_archivado);
  const error = comp?.error ?? dato?.error;
  return (
    <>
      <div className="est-controles acogida-selector">
        <label>Criterio de acogida
          <select value={criterio} onChange={(e) => { setCriterio(e.target.value); setEscenario(""); }}>
            {comp?.dato?.criterios.map((c) => <option key={c.id} value={c.id}>{c.etiqueta}</option>)}
          </select>
        </label>
        <label>Número de estaciones
          <select disabled={!redes} value={red?.id ?? ""} onChange={(e) => setEscenario(e.target.value)}>
            {redes?.map((r) => (
              <option key={r.id} value={r.id}>{r.resumen.estaciones}
                {r.id === "diseno" ? " · red de diseño" : r.resumen.dimensionado_archivado ? " · referencia T86" : " · barrido"}
              </option>
            ))}
          </select>
        </label>
        <a href="#/comparacion">Comparar las curvas</a>
      </div>
      {error ? <p role="alert">{error}</p> : !red ? <p role="status">Cargando escenarios…</p>
        : red.resumen.dimensionado_archivado ? <VistaEstaciones /> : (
          <section className="acogida-red" aria-label="Red seleccionada">
            <h1>{red.resumen.estaciones} estaciones en Roma</h1>
            <p>{red.id === "diseno" ? "Red de diseño con ajuste a puntos accesibles." : "Emplazamientos comunes del barrido T91."}</p>
            <p><strong>{pc(red.resumen.pct_cubiertas, 2)}</strong> cubiertos · <strong>{num(red.resumen.n_atendido)}</strong> atendidos
              · {num(red.resumen.flota)} patinetes · {num(red.resumen.anclajes)} anclajes · {num(red.resumen.kwh_dia_bateria, 2)} kWh/día en batería</p>
            <MapaRed key={`${criterio}-${red.id}`} red={red} />
          </section>
        )}
    </>
  );
}

const METRICAS = [
  ["pct_cubiertas", "Viajes cubiertos (%)"], ["pct_atendidos_total", "Viajes atendidos (%)"],
  ["p90_pie_origen_m", "P90 a pie en origen (m)"], ["flota", "Patinetes"], ["anclajes", "Anclajes"],
  ["kwh_dia_bateria", "kWh/día en batería"],
] as const;
const COLORES = ["#0072B2", "#008663", "#BC4D00", "#7B4AAA"];
const SIMBOLOS = ["circle", "square", "triangle-up", "x"] as const;
type Serie = { criterio: string; etiqueta: string; serie: (Resumen & { p90_pie_origen_m: number })[] };

function Curvas({ criterios }: { criterios: Criterio[] }) {
  const [series, setSeries] = useState<Serie[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    const ctrl = new AbortController();
    Promise.all(criterios.map((c) => leer<Serie>(`t91_barrido_${c.id}`, ctrl.signal))).then(setSeries)
      .catch((e: Error) => { if (!ctrl.signal.aborted) setError(e.message); });
    return () => ctrl.abort();
  }, [criterios]);
  if (error) return <p role="alert">{error}</p>;
  if (!series.length) return <p role="status">Cargando curvas…</p>;
  return (
    <div className="acogida-curvas">
      {METRICAS.map(([clave, nombre]) => (
        <section key={clave}>
          <h2>{nombre}</h2>
          <Grafica descripcion={`${nombre} por tamaño de red`} alto={342}
            capa={{ xaxis: { title: { text: "Estaciones" } }, legend: { orientation: "h" } }}
            trazas={series.map((s, i) => ({
              type: "scatter", mode: "lines+markers", name: s.etiqueta,
              x: s.serie.map((f) => f.estaciones), y: s.serie.map((f) => f[clave]),
              line: { color: COLORES[i] }, marker: { symbol: SIMBOLOS[i], size: 6 },
            }))} />
        </section>
      ))}
    </div>
  );
}



type FilaPeatonal = {
  criterio: string; escenario: "T86" | "128" | "objetivo" | "ampliada";
  estaciones: number; cubiertas: number; pct_cubiertas: number;
  pct_extremos_cubiertos: number | null; p90_pie_m: number | null;
  cumple_objetivo: boolean; corte_m: number;
};
type PuntoPeatonal = {
  candidate_id: string; lon: number; lat: number; tipo: string | null; parada: string | null;
  criterio: string; escenario: FilaPeatonal["escenario"];
};
type DatosPeatonales = {
  criterios: Criterio[]; comparacion: FilaPeatonal[]; estaciones: PuntoPeatonal[];
  catalogo: { separacion_min_m: number }; objetivo_viajes: number; objetivo_extremos: number;
};
const ESCENARIOS_PIE = {
  T86: "Red actual", "128": "Rediseño con 128 estaciones",
  objetivo: "Menor red encontrada para el objetivo", ampliada: "Red ampliada",
} as const;

function MapaPeatonal({ red, referencia }: { red: PuntoPeatonal[]; referencia: PuntoPeatonal[] }) {
  const [base, setBase] = useState<Base | null>(null);
  const [superponer, setSuperponer] = useState(true);
  useEffect(() => { cargarBaseRoma().then(setBase).catch(() => setBase(null)); }, []);
  const capas = useMemo((): Layer[] => [
    ...(base ? fondoLocalizacion(base, TEMA, true) : []),
    new ScatterplotLayer<PuntoPeatonal>({
      id: "red-peatonal-referencia", data: referencia, visible: superponer,
      getPosition: (e) => [e.lon, e.lat], getRadius: 7, radiusUnits: "pixels",
      filled: false, stroked: true, getLineColor: [100, 116, 128], getLineWidth: 1.6, lineWidthUnits: "pixels",
    }),
    new ScatterplotLayer<PuntoPeatonal>({
      id: "red-peatonal-diseno", data: red,
      getPosition: (e) => [e.lon, e.lat], getRadius: 5, radiusUnits: "pixels",
      getFillColor: [0, 112, 161], stroked: true, getLineColor: [255, 255, 255],
      getLineWidth: 1, lineWidthUnits: "pixels", pickable: true,
    }),
  ], [base, red, referencia, superponer]);
  return <>
    <p className="acogida-leyenda-pie">
      <label><input type="checkbox" checked={superponer} onChange={(e) => setSuperponer(e.target.checked)} />
        Superponer red actual (círculos huecos)
      </label>
    </p>
    <div className="acogida-mapa" aria-label="Mapa del rediseño peatonal y de la red actual">
      <DeckGL initialViewState={ROMA} controller layers={capas}
        getTooltip={({ object }) => {
          const e = object as PuntoPeatonal | undefined;
          return e ? [e.candidate_id, e.tipo, e.parada,
            e.lat.toFixed(5) + ", " + e.lon.toFixed(5)].filter(Boolean).join(" · ") : null;
        }} />
    </div>
  </>;
}

function ComparacionPeatonal() {
  const estado = useDatos<DatosPeatonales>("t99_red_peatonal");
  const [criterio, setCriterio] = useState("r500");
  const [escenario, setEscenario] = useState<"128" | "variable">("128");
  const datos = estado?.dato;
  const filas = useMemo(() => datos?.comparacion.filter((f) => f.criterio === criterio) ?? [], [criterio, datos]);
  const actual = filas.find((f) => f.escenario === "T86");
  const red = filas.find((f) => escenario === "128" ? f.escenario === "128" : f.escenario === "objetivo" || f.escenario === "ampliada");
  const puntos = useMemo(() => datos?.estaciones.filter((e) => e.criterio === criterio) ?? [], [criterio, datos]);
  const diseno = useMemo(() => puntos.filter((e) => e.escenario === red?.escenario), [puntos, red]);
  const referencia = useMemo(() => puntos.filter((e) => e.escenario === "T86"), [puntos]);
  if (estado?.error) return <p role="alert">{estado.error}</p>;
  if (!datos || !actual || !red) return <p role="status">Cargando el rediseño peatonal…</p>;
  return <section className="acogida-peatonal" aria-labelledby="titulo-red-peatonal">
    <h2 id="titulo-red-peatonal">Rediseño por calles de Roma</h2>
    <p>Acceso medido andando en los dos extremos. La separación mínima entre estaciones es de {num(datos.catalogo.separacion_min_m)} m.
      El objetivo es cubrir el {datos.objetivo_viajes} % de los viajes y, para los radios, el {datos.objetivo_extremos} % de los extremos.</p>
    <div className="est-controles acogida-selector">
      <label>Criterio a pie
        <select value={criterio} onChange={(e) => setCriterio(e.target.value)}>
          {datos.criterios.map((c) => <option key={c.id} value={c.id}>{c.etiqueta}</option>)}
        </select>
      </label>
      <label>Red del mapa
        <select value={escenario} onChange={(e) => setEscenario(e.target.value === "variable" ? "variable" : "128")}>
          <option value="128">Rediseño con 128 estaciones</option>
          <option value="variable">Rediseño de tamaño variable</option>
        </select>
      </label>
    </div>
    <div className="acogida-tabla"><table>
      <caption>Comparación con el mismo criterio</caption>
      <thead><tr>{["Red", "Estaciones", "Viajes cubiertos", "Cobertura", "Extremos cubiertos", "P90 a pie", "Alcanza el objetivo"].map(
        (x) => <th key={x} scope="col">{x}</th>)}</tr></thead>
      <tbody>{filas.map((f) => <tr key={f.escenario}>
        <th scope="row">{ESCENARIOS_PIE[f.escenario]}</th><td>{num(f.estaciones)}</td><td>{num(f.cubiertas)}</td>
        <td>{pc(f.pct_cubiertas, 2)}</td><td>{f.pct_extremos_cubiertos == null ? "—" : pc(f.pct_extremos_cubiertos, 2)}</td>
        <td>{f.p90_pie_m == null ? ">" + num(f.corte_m) + " m" : num(f.p90_pie_m) + " m"}</td>
        <td>{f.cumple_objetivo ? "Sí" : "No"}</td>
      </tr>)}</tbody>
    </table></div>
    <p aria-live="polite"><strong>{ESCENARIOS_PIE[red.escenario]}</strong> · {pc(red.pct_cubiertas, 2)} de cobertura
      · {num(red.cubiertas - actual.cubiertas)} viajes de diferencia frente a la red actual.</p>
    <MapaPeatonal red={diseno} referencia={referencia} />
  </section>;
}


export function CompararAcogida() {
  const datos = useDatos<Comparacion>("t92_comparacion");
  if (datos?.error) return <p role="alert">{datos.error}</p>;
  if (!datos?.dato) return <p role="status">Cargando la comparación…</p>;
  const { criterios, disenos } = datos.dato;
  return (
    <section className="acogida-red">
      <h1>Comparación de criterios de acogida</h1>
      <p>Redes de diseño en febrero. Las curvas inferiores cambian el número de estaciones sobre emplazamientos comunes.</p>
      <div className="acogida-tabla"><table>
        <caption>Redes de diseño y referencia de 300 m</caption>
        <thead><tr>{["Criterio", "Estaciones", "Cubiertos", "Atendidos", "Patinetes", "Anclajes", "kWh/día"].map((x) => <th scope="col" key={x}>{x}</th>)}</tr></thead>
        <tbody>{disenos.map((r) => <tr key={r.criterio}>
          <th scope="row">{r.etiqueta}</th><td>{num(r.estaciones)}</td><td>{pc(r.pct_cubiertas, 2)}</td>
          <td>{num(r.atendidos)}</td><td>{num(r.flota)}</td><td>{num(r.anclajes)}</td><td>{num(r.kwh_dia_bateria, 2)}</td>
        </tr>)}</tbody>
      </table></div>
      <ComparacionPeatonal />
      <Curvas criterios={criterios} />
    </section>
  );
}
