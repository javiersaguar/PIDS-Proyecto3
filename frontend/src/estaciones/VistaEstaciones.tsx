import { WebMercatorViewport, type Layer, type MapViewState } from "@deck.gl/core";
import { LineLayer, ScatterplotLayer } from "@deck.gl/layers";
import DeckGL from "@deck.gl/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { num } from "../formato";
import { fondoLocalizacion, rotulosLocalizacion } from "../localizacion/capas";
import { cargarBaseRoma, type Base } from "../mapa/datos";
import { TEMAS, conAlfa, css, type RGBA } from "../mapa/tema";
import { admiteMapa } from "./webgl";
import "./estaciones.css";
import {
  LLEGADA, REBALANCEO, SALIDA, SIN_ANCLAJE, SIN_BATERIA, SIN_COBERTURA, SIN_PATINETE, Simulacion, cargarDia,
  cargarRed, hora, idPatinete,
  type Demanda, type DiaWeb, type EstacionWeb, type Rechazo, type RedWeb, type Unidad, type ViajeReal,
} from "./simulacion";

const TEMA = TEMAS.claro;
const ROMA: MapViewState = { longitude: 12.484, latitude: 41.885, zoom: 11.6, minZoom: 10, maxZoom: 19, pitch: 0, bearing: 0 };
const VELOCIDADES = [
  { x: 1, texto: "Tiempo real" },
  { x: 60, texto: "1 min/s" },
  { x: 300, texto: "5 min/s" },
  { x: 900, texto: "15 min/s" },
  { x: 3600, texto: "1 h/s" },
];
const COLOR_VIAJE: RGBA = [36, 94, 155, 235];
const MODOS: Record<string, string> = { metro: "Metro", tren: "Tren", "tranvía": "Tranvía", "autobús": "Autobús" };
const TIPOS = { [SALIDA]: "Sale", [LLEGADA]: "Llega", [REBALANCEO]: "Rebalanceo" } as Record<number, string>;
// Las solicitudes sin patinete o sin anclaje usan el color de estación vacía o llena.
export const RECHAZO: Record<number, { nombre: string; color: RGBA }> = {
  [SIN_PATINETE]: { nombre: "Sin patinete", color: [...TEMA.vacia, 255] },
  [SIN_ANCLAJE]: { nombre: "Sin anclaje libre", color: [...TEMA.llena, 255] },
  [SIN_COBERTURA]: { nombre: "Fuera de cobertura", color: [128, 127, 122, 255] },
  [SIN_BATERIA]: { nombre: "Sin batería", color: [92, 60, 140, 255] },
};
// Ventana en la que una solicitud no atendida sigue marcada en el mapa.
const VENTANA_RECHAZO_S = 20 * 60;
const COLOR_PIE: RGBA = [82, 81, 78, 200];

type Seleccion = { tipo: "viaje"; k: number } | { tipo: "rechazo"; k: number } | null;

function colorOcupacion(n: number, anclajes: number): RGBA {
  if (n === 0) return [...TEMA.vacia, 255];
  if (n >= anclajes) return [...TEMA.llena, 255];
  return [...TEMA.normal, 255];
}

function colorBateria(pct: number, reserva: number): string {
  if (pct < Math.max(reserva, 15)) return "var(--est-baja)";
  if (pct < 50) return "var(--est-media)";
  return "var(--est-alta)";
}

const fmtFecha = (iso: string) =>
  new Date(`${iso}T12:00:00Z`).toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });

/** Calle de la estación; si OSM no tiene calle a mano, la parada que tiene al lado. */
export function lugarDe(x: EstacionWeb): string {
  return x.direccion || x.via || (x.parada?.nombre ? `junto a la parada ${x.parada.nombre}` : `${x.lat.toFixed(5)}, ${x.lon.toFixed(5)}`);
}

export default function VistaEstaciones() {
  const [red, setRed] = useState<RedWeb | null>(null);
  const [base, setBase] = useState<Base | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [mapaError, setMapaError] = useState(false);
  const [mostrarMapa, setMostrarMapa] = useState(admiteMapa);
  const [errorDia, setErrorDia] = useState<string | null>(null);
  const [fecha, setFecha] = useState<string>("");
  const [dia, setDia] = useState<DiaWeb | null>(null);
  const [t, setT] = useState(8 * 3600);
  const [jugando, setJugando] = useState(false);
  const [velocidad, setVelocidad] = useState(300);
  const [elegida, setElegida] = useState<number | null>(null);
  const [seleccion, setSeleccion] = useState<Seleccion>(null);
  const [vista, setVista] = useState(ROMA);
  const contenedor = useRef<HTMLDivElement>(null);

  useEffect(() => {
    cargarRed().then((r) => {
      setRed(r);
      setFecha(r.dias.find((d) => d.fecha === "2021-02-11")?.fecha ?? r.dias[0].fecha);
    }).catch((e) => setError(String(e)));
  }, []);

  useEffect(() => {
    if (!mostrarMapa) return;
    let activo = true;
    cargarBaseRoma().then((b) => { if (activo) setBase(b); }).catch(() => { if (activo) setMapaError(true); });
    return () => { activo = false; };
  }, [mostrarMapa]);

  useEffect(() => {
    if (!fecha) return;
    let activo = true;
    setDia(null);
    setErrorDia(null);
    setSeleccion(null);
    cargarDia(fecha).then((d) => activo && setDia(d)).catch((e) => { if (activo) setErrorDia(String(e)); });
    return () => { activo = false; };
  }, [fecha]);

  // Reloj de la simulación: avanza `velocidad` segundos simulados por segundo real.
  useEffect(() => {
    if (!jugando) return;
    let previo = performance.now();
    let id = 0;
    const paso = (ahora: number) => {
      const dt = (ahora - previo) / 1000;
      id = requestAnimationFrame(paso);
      if (dt < 0.1) return;
      previo = ahora;
      setT((x) => {
        const y = x + dt * velocidad;
        if (y >= 86399) {
          setJugando(false);
          return 86399;
        }
        return y;
      });
    };
    id = requestAnimationFrame(paso);
    return () => cancelAnimationFrame(id);
  }, [jugando, velocidad]);

  const sim = useMemo(() => (dia && red ? new Simulacion(dia, red) : null), [dia, red]);
  const estado = useMemo(() => sim?.estado(t) ?? null, [sim, t]);
  const demanda = useMemo(() => sim?.demanda(t) ?? null, [sim, t]);
  const viajeSel = seleccion?.tipo === "viaje" && sim ? sim.viajes[seleccion.k] : null;
  const rechazoSel = seleccion?.tipo === "rechazo" && sim ? sim.rechazos[seleccion.k] : null;

  const encuadrar = () => {
    const caja = contenedor.current?.getBoundingClientRect();
    if (!red || !caja || caja.width < 100) return;
    const lon = red.estaciones.map((e) => e.lon);
    const lat = red.estaciones.map((e) => e.lat);
    const v = new WebMercatorViewport({ ...ROMA, width: caja.width, height: caja.height })
      .fitBounds([[Math.min(...lon), Math.min(...lat)], [Math.max(...lon), Math.max(...lat)]], { padding: 30 });
    setVista({ ...ROMA, longitude: v.longitude, latitude: v.latitude, zoom: v.zoom });
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(encuadrar, [red, base, mostrarMapa]);

  const elegir = (i: number | null, acercar = false) => {
    setElegida(i);
    setSeleccion(null);
    if (i !== null && acercar && red) {
      const e = red.estaciones[i];
      setVista((v) => ({ ...v, longitude: e.lon, latitude: e.lat, zoom: Math.max(v.zoom, 16) }));
    }
  };

  const detalle = vista.zoom >= 14;
  const barrios = vista.zoom >= 12.9;
  const fondo = useMemo(() => base ? fondoLocalizacion(base, TEMA, detalle) : [], [base, detalle]);
  const rotulos = useMemo(() => base ? rotulosLocalizacion(base, TEMA, barrios) : null, [base, barrios]);
  const recientes = useMemo(() => sim?.rechazos.filter((r) => r.t <= t && t - r.t < VENTANA_RECHAZO_S) ?? [], [sim, t]);
  const capas = useMemo(() => {
    if (!red || !base || !mostrarMapa || mapaError) return [];
    const lista: (Layer | null)[] = [...fondo];
    const est = red.estaciones;
    const e = elegida !== null ? est[elegida] : null;
    if (e) {
      lista.push(new ScatterplotLayer<EstacionWeb>({
        id: "est-radio", data: [e], getPosition: (x) => [x.lon, x.lat], getRadius: 300, radiusUnits: "meters",
        getFillColor: conAlfa(TEMA.estacion, 18), getLineColor: conAlfa(TEMA.estacion, 140), stroked: true,
        lineWidthUnits: "pixels", getLineWidth: 1,
      }));
      lista.push(new LineLayer<EstacionWeb>({
        id: "est-desplazamiento", data: [e], getSourcePosition: (x) => [x.lon_original, x.lat_original],
        getTargetPosition: (x) => [x.lon, x.lat], getColor: [82, 81, 78, 200], getWidth: 2, widthUnits: "pixels",
      }));
      lista.push(new ScatterplotLayer<EstacionWeb>({
        id: "est-original", data: [e], getPosition: (x) => [x.lon_original, x.lat_original], radiusUnits: "pixels",
        getRadius: 4, filled: false, stroked: true, getLineColor: [82, 81, 78, 230], lineWidthUnits: "pixels", getLineWidth: 1.5,
      }));
    }
    const cuenta = (i: number) => estado?.porEstacion[i].length ?? est[i].patinetes;
    lista.push(new ScatterplotLayer<EstacionWeb>({
      id: "est-puntos", data: est, pickable: true, radiusUnits: "pixels",
      getPosition: (x) => [x.lon, x.lat],
      getRadius: (x) => 4 + Math.sqrt(x.anclajes) * 1.4 + (x.i === elegida ? 2 : 0),
      getFillColor: (x) => colorOcupacion(cuenta(x.i), x.anclajes),
      stroked: true, lineWidthUnits: "pixels",
      getLineColor: (x) => (x.i === elegida ? [11, 11, 11, 255] : [255, 255, 255, 255]),
      getLineWidth: (x) => (x.i === elegida ? 2.5 : 1.5),
      updateTriggers: { getFillColor: [estado], getLineColor: [elegida], getLineWidth: [elegida], getRadius: [elegida] },
    }));
    if (estado && sim) {
      // Solicitudes no atendidas de los últimos minutos, en su origen real.
      lista.push(new ScatterplotLayer<Rechazo>({
        id: "est-rechazos", data: recientes, pickable: true, radiusUnits: "pixels",
        getPosition: (r) => r.desde, getRadius: (r) => (rechazoSel?.k === r.k ? 7 : 5),
        filled: false, stroked: true, lineWidthUnits: "pixels", getLineWidth: 2,
        getLineColor: (r) => conAlfa(RECHAZO[r.tipo].color, Math.round(255 * (1 - 0.7 * (t - r.t) / VENTANA_RECHAZO_S))),
        updateTriggers: { getLineColor: [t], getRadius: [rechazoSel] },
      }));
      if (rechazoSel) {
        const r = rechazoSel;
        lista.push(new LineLayer<Rechazo>({
          id: "est-rechazo-linea", data: [r], getSourcePosition: (x) => x.desde, getTargetPosition: (x) => x.hasta,
          getColor: conAlfa(RECHAZO[r.tipo].color, 170), getWidth: 2, widthUnits: "pixels",
        }));
        lista.push(new ScatterplotLayer<[number, number]>({
          id: "est-rechazo-puntos", data: [r.desde, r.hasta], getPosition: (p) => p, radiusUnits: "pixels", getRadius: 5,
          getFillColor: [255, 255, 255, 255], stroked: true, getLineColor: RECHAZO[r.tipo].color, lineWidthUnits: "pixels", getLineWidth: 2,
        }));
      }
      if (viajeSel) {
        // Recorrido del viaje elegido: a pie hasta la estación, en patinete y a pie hasta el destino real.
        const v = viajeSel, a = est[v.o], b = est[v.d];
        const tramos = [
          { de: v.desde, a: [a.lon, a.lat] as [number, number], pie: true },
          { de: [a.lon, a.lat] as [number, number], a: [b.lon, b.lat] as [number, number], pie: false },
          { de: [b.lon, b.lat] as [number, number], a: v.hasta, pie: true },
        ];
        lista.push(new LineLayer<(typeof tramos)[number]>({
          id: "est-viaje-recorrido", data: tramos, getSourcePosition: (x) => x.de, getTargetPosition: (x) => x.a,
          getColor: (x) => (x.pie ? COLOR_PIE : COLOR_VIAJE), getWidth: (x) => (x.pie ? 1.5 : 3), widthUnits: "pixels",
        }));
        lista.push(new ScatterplotLayer<[number, number]>({
          id: "est-viaje-extremos", data: [v.desde, v.hasta], getPosition: (p) => p, radiusUnits: "pixels", getRadius: 4,
          getFillColor: [255, 255, 255, 255], stroked: true, getLineColor: COLOR_PIE, lineWidthUnits: "pixels", getLineWidth: 2,
        }));
      }
      const moviles = estado.enViaje.filter((x) => x.viaje && x.viaje.origen >= 0 && x.viaje.destino >= 0);
      lista.push(new ScatterplotLayer<Unidad>({
        id: "est-viajes", data: moviles, pickable: true, radiusUnits: "pixels",
        getRadius: (x) => (x.viaje!.k === viajeSel?.k ? 6 : 3.6),
        getPosition: (x) => {
          const v = x.viaje!;
          const a = est[v.origen], b = est[v.destino];
          const f = v.t1 > v.t0 ? Math.min(1, Math.max(0, (t - v.t0) / (v.t1 - v.t0))) : 1;
          return [a.lon + (b.lon - a.lon) * f, a.lat + (b.lat - a.lat) * f];
        },
        getFillColor: COLOR_VIAJE, stroked: true, lineWidthUnits: "pixels",
        getLineColor: (x) => (x.viaje!.k === viajeSel?.k ? [11, 11, 11, 255] : [255, 255, 255, 220]),
        getLineWidth: (x) => (x.viaje!.k === viajeSel?.k ? 2 : 1),
        updateTriggers: { getPosition: [t], getRadius: [viajeSel], getLineColor: [viajeSel], getLineWidth: [viajeSel] },
      }));
    }
    lista.push(rotulos);
    return lista;
  }, [red, base, mostrarMapa, mapaError, fondo, rotulos, elegida, estado, sim, t, recientes, viajeSel, rechazoSel]);

  const verViaje = (k: number) => setSeleccion({ tipo: "viaje", k });
  const verEstacion = (i: number) => elegir(i, true);

  if (error) return <p className="est-aviso" role="alert">No se han podido cargar los datos de las estaciones ({error}).</p>;
  if (!red) return <p className="est-aviso" role="status">Cargando estaciones…</p>;

  const resumenDia = red.dias.find((d) => d.fecha === fecha);
  const e = elegida !== null ? red.estaciones[elegida] : null;
  const anclados = estado ? estado.unidades.length - estado.enViaje.length : red.flota;
  const enCurso = estado?.enViaje.length ?? 0;
  const mapaVisible = mostrarMapa && !mapaError;
  const zoom = (d: number) => setVista((v) => ({ ...v, zoom: Math.max(10, Math.min(19, v.zoom + d)) }));

  return (
    <div className="est est-estaciones">
      <header className="est-cabecera">
        <h1>Estaciones de la red</h1>
        <p>
          Nuestro diseño, {red.estaciones.length} estaciones con {num(red.anclajes)} anclajes y {num(red.flota)} patinetes,
          frente a la demanda real del dataset: cada día de febrero de 2021 se reproducen, a su hora, todas las
          solicitudes que hicieron los usuarios de Helbiz. Si en la estación de salida hay un patinete con batería
          y en la de llegada un anclaje libre, uno de los nuestros hace el viaje; si no, la solicitud se pierde y se
          marca en el mapa. Pulsa una estación para ver su dirección, una foto de la zona y sus patinetes con la
          batería, o un viaje para ver de dónde a dónde va y qué patinete lo hace.
        </p>
      </header>

      <section className="est-controles" aria-label="Simulación">
        <label>
          Día
          <select value={fecha} onChange={(ev) => setFecha(ev.target.value)}>
            {red.dias.map((d) => (
              <option key={d.fecha} value={d.fecha}>{fmtFecha(d.fecha)} · {num(d.viajes)} de {num(d.solicitudes)} viajes</option>
            ))}
          </select>
        </label>
        <div className="est-reloj" aria-live="off">
          <strong>{hora(t, velocidad < 60)}</strong>
          <span>{resumenDia ? fmtFecha(resumenDia.fecha) : ""}</span>
        </div>
        <div className="est-botones">
          <button type="button" onClick={() => setT((x) => Math.max(0, Math.ceil(x / 3600) * 3600 - 3600))} aria-label="Hora anterior">−1 h</button>
          <button type="button" className="est-play" onClick={() => {
            if (t >= 86399) setT(0);
            setJugando((j) => !j);
          }}>{jugando ? "Pausa" : "Reproducir"}</button>
          <button type="button" onClick={() => setT((x) => Math.min(86399, Math.floor(x / 3600) * 3600 + 3600))} aria-label="Hora siguiente">+1 h</button>
        </div>
        <label>
          Velocidad
          <select value={velocidad} onChange={(ev) => setVelocidad(Number(ev.target.value))}>
            {VELOCIDADES.map((v) => <option key={v.x} value={v.x}>{v.texto}</option>)}
          </select>
        </label>
        <div className="est-barra">
          <input type="range" min={0} max={86399} step={60} value={Math.floor(t)} aria-label="Hora del día"
            aria-valuetext={hora(t)}
            onChange={(ev) => setT(Number(ev.target.value))} />
          <div className="est-marcas" aria-hidden="true">
            {[0, 3, 6, 9, 12, 15, 18, 21, 24].map((h) => <span key={h}>{String(h).padStart(2, "0")}</span>)}
          </div>
        </div>
      </section>

      {errorDia && <p role="alert">No se pudo cargar ese día. Puedes seguir consultando la red o elegir otra fecha. ({errorDia})</p>}
      {!dia && !errorDia && <p role="status">Cargando datos del día…</p>}
      <div className="est-cifras">
        <div><strong>{num(anclados)}</strong> patinetes en estaciones</div>
        <div><strong>{num(enCurso)}</strong> en viaje ahora</div>
        <div>
          <strong>{num(demanda?.atendidas ?? 0)}</strong> de {num(demanda?.solicitudes ?? 0)} solicitudes atendidas
          hasta las {hora(t)}
          {demanda && demanda.solicitudes > 0 && <span> ({num((100 * demanda.atendidas) / demanda.solicitudes)} %)</span>}
        </div>
        <div>
          <strong>{num((demanda?.porTipo[SIN_PATINETE] ?? 0) + (demanda?.porTipo[SIN_ANCLAJE] ?? 0))}</strong> perdidas
          por falta de patinete o anclaje y {num(demanda?.porTipo[SIN_COBERTURA] ?? 0)} fuera de cobertura
        </div>
      </div>

      {demanda && <GraficoHoras demanda={demanda} t={t} irA={(h) => setT(h * 3600)} />}

      {admiteMapa() && !mapaError && <p>
        <button type="button" onClick={() => setMostrarMapa((v) => !v)}>{mostrarMapa ? "Ocultar mapa" : "Mostrar mapa"}</button>
      </p>}
      {(!admiteMapa() || mapaError) && <p role="status">Mapa no disponible. Puedes explorar las estaciones y los viajes con los selectores.</p>}
      <div className={mapaVisible ? "est-explorador" : "est-explorador est-explorador-sin-mapa"}>
        {mapaVisible && <div>
          <div ref={contenedor} className="est-mapa" role="region" aria-label="Mapa de estaciones">
            {base ? (
              <DeckGL
                viewState={vista}
                controller={{ scrollZoom: false, dragRotate: false, touchRotate: false, keyboard: false }}
                onViewStateChange={({ viewState }) => setVista(viewState as MapViewState)}
                onError={() => setMapaError(true)}
                layers={capas}
                pickingRadius={6}
                onClick={(i) => {
                  if (!i.object) return;
                  if (i.layer?.id === "est-puntos") elegir((i.object as EstacionWeb).i);
                  else if (i.layer?.id === "est-viajes") {
                    const k = (i.object as Unidad).viaje?.k ?? -1;
                    if (k >= 0) verViaje(k);
                  } else if (i.layer?.id === "est-rechazos") setSeleccion({ tipo: "rechazo", k: (i.object as Rechazo).k });
                }}
                getTooltip={(i) => {
                  if (!i.object) return null;
                  if (i.layer?.id === "est-puntos") {
                    const x = i.object as EstacionWeb;
                    const n = estado?.porEstacion[x.i].length ?? x.patinetes;
                    return { text: `${x.nombre} · ${lugarDe(x)}\n${n} de ${x.anclajes} anclajes ocupados` };
                  }
                  if (i.layer?.id === "est-viajes" && sim) {
                    const k = (i.object as Unidad).viaje?.k ?? -1;
                    const v = k >= 0 ? sim.viajes[k] : null;
                    if (!v) return null;
                    return { text: `${idPatinete(v.u)} · ${red.estaciones[v.o].nombre} → ${red.estaciones[v.d].nombre}\nLlega a las ${hora(v.t1)} · pulsa para ver el viaje` };
                  }
                  if (i.layer?.id === "est-rechazos") {
                    const r = i.object as Rechazo;
                    return { text: `${hora(r.t)} · ${RECHAZO[r.tipo].nombre}\nPulsa para ver la solicitud` };
                  }
                  return null;
                }}
                getCursor={({ isDragging, isHovering }) => (isDragging ? "grabbing" : isHovering ? "pointer" : "grab")}
              />
            ) : (
              <p className="est-aviso">Cargando cartografía de Roma…</p>
            )}
            {base && <div className="est-zoom">
              <button type="button" aria-label="Ampliar mapa" onClick={() => zoom(1)}>+</button>
              <button type="button" aria-label="Reducir mapa" onClick={() => zoom(-1)}>−</button>
              <button type="button" onClick={encuadrar}>Vista general</button>
            </div>}
            <a className="est-atribucion" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">
              © OpenStreetMap contributors
            </a>
          </div>
          <ul className="est-leyenda">
            <li><i style={{ background: css(TEMA.normal) }} /> Con patinetes y anclajes libres</li>
            <li><i style={{ background: css(TEMA.vacia) }} /> Vacía</li>
            <li><i style={{ background: css(TEMA.llena) }} /> Llena</li>
            <li><i style={{ background: css(COLOR_VIAJE) }} className="est-leyenda-viaje" /> Patinete en viaje (en línea recta; púlsalo)</li>
            {[SIN_PATINETE, SIN_ANCLAJE, SIN_COBERTURA].map((k) => (
              <li key={k}><i className="est-leyenda-rechazo" style={{ borderColor: css(RECHAZO[k].color) }} /> {RECHAZO[k].nombre} (últimos 20 min)</li>
            ))}
            <li><i className="est-leyenda-original" /> Posición antes del ajuste</li>
          </ul>
        </div>}

        <aside className="est-inspector" aria-label="Ficha de la estación">
          <label className="est-buscar">
            Estación
            <select value={elegida ?? ""} onChange={(ev) => elegir(ev.target.value === "" ? null : Number(ev.target.value), true)}>
              <option value="">Elige una estación…</option>
              {red.estaciones.map((x) => (
                <option key={x.id} value={x.i}>{x.nombre} · {lugarDe(x)}</option>
              ))}
            </select>
          </label>
          <div className="est-inspector-listas">
            <label className="est-buscar">Viaje en curso
              <select value={viajeSel?.k ?? ""} onChange={(ev) => ev.target.value === "" ? setSeleccion(null) : verViaje(Number(ev.target.value))}>
                <option value=""> {enCurso ? "Elige un viaje…" : "Sin viajes en curso"}</option>
                {viajeSel && !estado?.enViaje.some((x) => x.viaje?.k === viajeSel.k) && <option value={viajeSel.k}>Viaje seleccionado</option>}
                {estado?.enViaje.map((x) => {
                  const viaje = x.viaje && sim?.viajes[x.viaje.k];
                  return viaje && <option key={viaje.k} value={viaje.k}>
                    {idPatinete(x.u)} · {red.estaciones[viaje.o].nombre} → {red.estaciones[viaje.d].nombre}
                  </option>;
                })}
              </select>
            </label>
            <label className="est-buscar">Solicitud perdida reciente
              <select value={rechazoSel?.k ?? ""} onChange={(ev) => setSeleccion(ev.target.value === "" ? null : { tipo: "rechazo", k: Number(ev.target.value) })}>
                <option value="">{recientes.length ? "Elige una solicitud…" : "Sin solicitudes perdidas recientes"}</option>
                {rechazoSel && !recientes.some((x) => x.k === rechazoSel.k) && <option value={rechazoSel.k}>Solicitud seleccionada</option>}
                {recientes.map((r) => <option key={r.k} value={r.k}>{hora(r.t)} · {RECHAZO[r.tipo].nombre}</option>)}
              </select>
            </label>
          </div>
          {viajeSel ? (
            <FichaViaje v={viajeSel} red={red} t={t} cerrar={() => setSeleccion(null)} verEstacion={verEstacion} />
          ) : rechazoSel ? (
            <FichaRechazo r={rechazoSel} red={red} cerrar={() => setSeleccion(null)} verEstacion={verEstacion} />
          ) : e && sim && estado ? (
            <Ficha key={e.id} e={e} sim={sim} t={t} unidades={estado.porEstacion[e.i]} llegando={estado.enViaje.filter((x) => x.viaje?.destino === e.i)}
              reserva={red.reserva_pct} acercar={mapaVisible ? () => elegir(e.i, true) : undefined} fotoBajoDemanda verViaje={verViaje} />
          ) : (
            <p className="est-nota">Pulsa una estación, un patinete en viaje o una solicitud perdida en el mapa, o elige una estación en la lista.</p>
          )}
        </aside>
      </div>

      <p className="est-fuentes">
        Direcciones: {red.fuentes.direcciones}. Fotos: {red.fuentes.fotos}; son fotos geolocalizadas cerca del
        punto, no del emplazamiento exacto. Paradas: {red.fuentes.paradas}. Demanda: los viajes de Helbiz de
        febrero de 2021 del dataset, con su hora, origen y destino reales. Operación: inventario de T32 con la
        flota de T34, rebalanceo nocturno y el modelo de consumo {red.modelo_consumo.toUpperCase()} (T45); la
        batería se recarga de forma lineal en el anclaje ({num(red.bateria_wh)} Wh en {num(red.horas_recarga)} h).
        Los patinetes P-001 a P-{String(red.flota).padStart(3, "0")} son los del diseño; el identificador de Helbiz
        es el del patinete que hizo ese viaje en 2021.
      </p>
    </div>
  );
}

const duracion = (s: number) => (s >= 3600 ? `${Math.floor(s / 3600)} h ${Math.round((s % 3600) / 60)} min` : `${Math.max(1, Math.round(s / 60))} min`);
const km = (m: number) => (m >= 1000 ? `${num(m / 1000, 2)} km` : `${num(m)} m`);

/** Regla de acogida del escenario, para los textos de las fichas. */
export function regla(red: RedWeb) {
  const { criterio, distancia } = red.escenario;
  const radio = /^r\d+$/.test(criterio) ? Number(criterio.slice(1)) : 0;
  const pie = distancia === "pie";
  const medida = pie ? "a pie por las calles" : "en línea recta";
  return {
    radio, pie,
    acceso: (m: number) => (m < 0 ? "sin ruta a pie" : pie ? `${km(m)} a pie` : `${km(m)} en línea recta`),
    cerca: radio ? `a menos de ${radio} m (${medida})` : "dentro del recorrido permitido",
    texto: radio
      ? `con estación a menos de ${radio} m ${medida} de los dos extremos`
      : `si ir andando a una estación, cruzar en patinete y andar hasta el destino (${medida}) suma menos de 2,5 veces el trayecto observado`,
  };
}

const SIN_CARGAR: Record<RedWeb["politica"], string> = {
  anclaje: "Cargada",
  compartidos: "En cola para un cargador",
  umbral: "Por encima del 80 %: no se enchufa",
  sol: "Esperando a que haya sol",
};

type FichaProps = {
  e: EstacionWeb;
  sim: Simulacion;
  t: number;
  unidades: Unidad[];
  llegando: Unidad[];
  reserva: number;
  acercar?: () => void;
  fotoBajoDemanda?: boolean;
  verViaje: (k: number) => void;
};

export function Ficha({ e, sim, t, unidades, llegando, reserva, acercar, fotoBajoDemanda = false, verViaje }: FichaProps) {
  const [mostrarFoto, setMostrarFoto] = useState(false);
  const [fotoFallida, setFotoFallida] = useState(false);
  const lista = [...unidades].sort((a, b) => sim.nivel(b, t) - sim.nivel(a, t) || a.u - b.u);
  const historial = sim.historial(e.i, t);
  const hoy = sim.resumenEstacion(e.i, t);
  const libres = e.anclajes - unidades.length;
  const streetView = `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${e.lat},${e.lon}`;
  const osm = `https://www.openstreetmap.org/?mlat=${e.lat}&mlon=${e.lon}#map=19/${e.lat}/${e.lon}`;
  const foto = e.foto && <figure className="est-foto">
    <a href={e.foto.pagina} target="_blank" rel="noopener noreferrer">
      {fotoBajoDemanda && fotoFallida ? "Abrir foto en Commons o Wikipedia" :
        <img src={e.foto.url} alt={`Foto de la zona: ${e.foto.titulo}`} loading="lazy"
          onError={fotoBajoDemanda ? () => setFotoFallida(true) : undefined} />}
    </a>
    <figcaption>{e.foto.autor || "Autor en Commons"} · {e.foto.licencia || "ver licencia"} · a {num(e.foto.m ?? 0)} m del punto</figcaption>
  </figure>;
  return (
    <div className="est-ficha">
      <h2>{e.nombre}</h2>
      <p className="est-direccion">
        {e.direccion ? <>{e.direccion}{e.codigo_postal ? `, ${e.codigo_postal}` : ""} Roma</> : <>{lugarDe(e)}, Roma</>}
        {e.direccion && e.direccion_m !== null && e.direccion_m > 25 && <span> (portal a {num(e.direccion_m)} m)</span>}
      </p>
      <p className="est-coordenadas">
        {e.lat.toFixed(6)}, {e.lon.toFixed(6)}
        {acercar && <button type="button" onClick={acercar}>Acercar</button>}
      </p>

      {foto ? (fotoBajoDemanda ? <details className="est-foto-opcional" onToggle={(ev) => setMostrarFoto(ev.currentTarget.open)}>
        <summary>Foto de la zona (requiere conexión)</summary>
        {mostrarFoto && foto}
      </details> : foto) : (
        <p className="est-nota">No hay fotos geolocalizadas en Commons ni en la Wikipedia a menos de 300 m.</p>
      )}
      <p className="est-enlaces">
        <a href={streetView} target="_blank" rel="noopener noreferrer">Ver en Street View</a>
        <a href={osm} target="_blank" rel="noopener noreferrer">Ver en OpenStreetMap</a>
      </p>

      <dl className="est-datos">
        <dt>Patinetes ahora</dt><dd><strong>{unidades.length}</strong> de {e.anclajes} anclajes ({libres} libres)</dd>
        <dt>Hoy hasta las {hora(t)}</dt>
        <dd>
          {num(hoy.salidas)} salidas y {num(hoy.llegadas)} llegadas
          {(hoy.sinPatinete > 0 || hoy.sinAnclaje > 0) && (
            <>; se pierden {hoy.sinPatinete > 0 && `${num(hoy.sinPatinete)} por falta de patinete`}
              {hoy.sinPatinete > 0 && hoy.sinAnclaje > 0 && " y "}
              {hoy.sinAnclaje > 0 && `${num(hoy.sinAnclaje)} por falta de anclaje`}</>
          )}
        </dd>
        <dt>Al empezar el mes</dt><dd>{e.patinetes} patinetes</dd>
        <dt>Parada cercana</dt>
        <dd>{e.parada.nombre} · {MODOS[e.parada.modo] ?? e.parada.modo} {e.parada.lineas.slice(0, 6).join(", ")}{e.parada.lineas.length > 6 ? "…" : ""} · {num(e.parada.m ?? 0)} m</dd>
        <dt>Ajuste</dt><dd>{e.desplazamiento_m ? `${num(e.desplazamiento_m)} m, ${e.motivo}` : e.motivo}</dd>
        <dt>Febrero</dt><dd>{num(e.salidas_mes)} salidas y {num(e.llegadas_mes)} llegadas</dd>
      </dl>

      <h3>Patinetes a las {hora(t)}</h3>
      {lista.length ? (
        <table className="est-tabla">
          <thead><tr><th>Patinete</th><th>Batería</th><th>Estado</th></tr></thead>
          <tbody>
            {lista.map((x) => {
              const pct = sim.pct(x, t);
              return (
                <tr key={x.u}>
                  <td>{idPatinete(x.u)}</td>
                  <td>
                    <span className="est-bateria" role="img" aria-label={`${pct.toFixed(0)} %`}>
                      <span style={{ width: `${pct}%`, background: colorBateria(pct, reserva) }} />
                    </span>
                    {pct.toFixed(0)} %
                  </td>
                  <td>{pct >= 99.95 ? "Cargada" : x.cargando
                    ? `Cargando desde ${x.desde < 0 ? "el día anterior" : hora(x.desde)}`
                    : SIN_CARGAR[sim.red.politica]}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      ) : (
        <p className="est-nota">La estación está vacía a esta hora.</p>
      )}

      {llegando.length > 0 && (
        <>
          <h3>De camino</h3>
          <ul className="est-lista">
            {llegando.map((x) => (
              <li key={x.u}>
                <BotonViaje k={x.viaje!.k} verViaje={verViaje}>{idPatinete(x.u)}</BotonViaje> llega a las {hora(x.viaje!.t1)} con {sim.pct({ ...x }, x.viaje!.t1).toFixed(0)} %
              </li>
            ))}
          </ul>
        </>
      )}

      <h3>Últimos movimientos</h3>
      {historial.length ? (
        <ul className="est-lista">
          {historial.map((h, k) => (
            <li key={k}>
              <span>{hora(h.t)}</span> {TIPOS[h.tipo]} <BotonViaje k={h.viaje} verViaje={verViaje}>{idPatinete(h.u)}</BotonViaje>
            </li>
          ))}
        </ul>
      ) : (
        <p className="est-nota">Sin movimientos todavía este día.</p>
      )}
    </div>
  );
}

function BotonViaje({ k, verViaje, children }: { k: number; verViaje: (k: number) => void; children: React.ReactNode }) {
  if (k < 0) return <>{children}</>;
  return <button type="button" className="est-enlace" onClick={() => verViaje(k)} title="Ver el viaje">{children}</button>;
}

function NombreEstacion({ e, ver }: { e: EstacionWeb; ver: (i: number) => void }) {
  return (
    <button type="button" className="est-enlace" onClick={() => ver(e.i)} title="Ver la estación">
      {e.nombre}
    </button>
  );
}

type FichaViajeProps = {
  v: ViajeReal;
  red: RedWeb;
  t: number;
  cerrar: () => void;
  verEstacion: (i: number) => void;
};

export function FichaViaje({ v, red, t, cerrar, verEstacion }: FichaViajeProps) {
  const a = red.estaciones[v.o], b = red.estaciones[v.d];
  const pct = (wh: number) => (Number.isNaN(wh) ? "—" : `${((100 * wh) / red.bateria_wh).toFixed(0)} %`);
  const ahora = t < v.t0 ? `Sale dentro de ${duracion(v.t0 - t)}`
    : t < v.t1 ? `En marcha: llega en ${duracion(v.t1 - t)}`
      : "Terminado";
  const enOtroDia = (s: number) => (s < 0 ? " (día anterior)" : s >= 86400 ? " (día siguiente)" : "");
  const { acceso } = regla(red);
  return (
    <div className="est-ficha">
      <p className="est-volver"><button type="button" className="est-enlace" onClick={cerrar}>← Volver</button></p>
      <h2>Viaje de {idPatinete(v.u)}</h2>
      <p className="est-direccion">{ahora}</p>
      <ol className="est-recorrido">
        <li>
          <strong>{hora(Math.max(0, v.t0))}{enOtroDia(v.t0)}</strong> · sale de <NombreEstacion e={a} ver={verEstacion} />, {lugarDe(a)}
          <span>El usuario está a {acceso(v.pieOrigen)} de su origen real ({v.desde[1].toFixed(5)}, {v.desde[0].toFixed(5)}).</span>
        </li>
        <li>
          <strong>{hora(Math.min(86399, v.t1))}{enOtroDia(v.t1)}</strong> · llega a <NombreEstacion e={b} ver={verEstacion} />, {lugarDe(b)}
          <span>Le quedan {acceso(v.pieDestino)} hasta su destino real ({v.hasta[1].toFixed(5)}, {v.hasta[0].toFixed(5)}).</span>
        </li>
      </ol>
      <dl className="est-datos">
        <dt>Patinete</dt><dd><strong>{idPatinete(v.u)}</strong>, de los {num(red.flota)} del diseño</dd>
        <dt>Viaje real</dt><dd>n.º {v.trip} del dataset, hecho por el patinete <strong>{v.helbiz}</strong> de Helbiz</dd>
        <dt>Recorrido</dt><dd>{km(v.metros)} en {duracion(v.segundos)}</dd>
        <dt>Energía</dt><dd>{num(v.wh, 1)} Wh (modelo {red.modelo_consumo.toUpperCase()})</dd>
        <dt>Batería</dt><dd>{pct(v.e0)} al salir y {pct(v.e1)} al llegar</dd>
      </dl>
      <p className="est-nota">
        La línea gruesa del mapa es el tramo en patinete (en línea recta) y las finas, los tramos a pie desde el
        origen y hasta el destino del viaje real.
      </p>
    </div>
  );
}

type FichaRechazoProps = {
  r: Rechazo;
  red: RedWeb;
  cerrar: () => void;
  verEstacion: (i: number) => void;
};

export function FichaRechazo({ r, red, cerrar, verEstacion }: FichaRechazoProps) {
  const o = r.o >= 0 ? red.estaciones[r.o] : null;
  const d = r.d >= 0 ? red.estaciones[r.d] : null;
  const rg = regla(red);
  let motivo: React.ReactNode;
  if (r.tipo === SIN_PATINETE && o) {
    motivo = <>No queda ningún patinete en <NombreEstacion e={o} ver={verEstacion} /> ni en otra estación {rg.cerca} del origen.</>;
  } else if (r.tipo === SIN_ANCLAJE && d) {
    motivo = <>Hay patinete en la salida, pero no queda anclaje libre en <NombreEstacion e={d} ver={verEstacion} /> ni en otra estación {rg.cerca} del destino.</>;
  } else if (r.tipo === SIN_BATERIA) {
    motivo = <>Los patinetes de la estación no tienen batería suficiente para el viaje.</>;
  } else {
    const extremo = (nombre: string, m: number) =>
      m < 0 ? `el ${nombre} no tiene ruta a pie hasta ninguna estación` : `la estación más cercana al ${nombre} está a ${rg.acceso(m)}`;
    motivo = (
      <>
        La red solo cubre los viajes {rg.texto}: {extremo("origen", r.aOrigen)} y {extremo("destino", r.aDestino)}.
      </>
    );
  }
  return (
    <div className="est-ficha">
      <p className="est-volver"><button type="button" className="est-enlace" onClick={cerrar}>← Volver</button></p>
      <h2>Solicitud perdida · {hora(r.t)}</h2>
      <p className="est-direccion" style={{ color: css(RECHAZO[r.tipo].color) }}>{RECHAZO[r.tipo].nombre}</p>
      <p>{motivo}</p>
      <dl className="est-datos">
        <dt>Viaje real</dt><dd>n.º {r.trip} del dataset, patinete <strong>{r.helbiz}</strong> de Helbiz</dd>
        <dt>Recorrido</dt><dd>{km(r.metros)} de ({r.desde[1].toFixed(5)}, {r.desde[0].toFixed(5)}) a ({r.hasta[1].toFixed(5)}, {r.hasta[0].toFixed(5)})</dd>
        {o && <><dt>Estación de salida</dt><dd><NombreEstacion e={o} ver={verEstacion} /> a {rg.acceso(r.aOrigen)}</dd></>}
        {d && <><dt>Estación de llegada</dt><dd><NombreEstacion e={d} ver={verEstacion} /> a {rg.acceso(r.aDestino)}</dd></>}
      </dl>
    </div>
  );
}

// Solicitudes por hora del día: atendidas y perdidas por motivo, apiladas.
export function GraficoHoras({ demanda, t, irA }: { demanda: Demanda; t: number; irA: (h: number) => void }) {
  const [sobre, setSobre] = useState<number | null>(null);
  const series = [
    { clave: -1, nombre: "Atendidas", color: css(COLOR_VIAJE), valor: (h: Demanda["horas"][number]) => h.atendidas },
    ...[SIN_PATINETE, SIN_ANCLAJE, SIN_COBERTURA].map((k) => ({
      clave: k, nombre: RECHAZO[k].nombre, color: css(RECHAZO[k].color), valor: (h: Demanda["horas"][number]) => h.porTipo[k],
    })),
  ];
  const total = (h: Demanda["horas"][number]) => h.atendidas + h.porTipo.reduce((a, b) => a + b, 0);
  const maximo = Math.max(1, ...demanda.horas.map(total));
  const alto = 110, ancho = 24 * 22;
  const actual = Math.min(23, Math.floor(t / 3600));
  const h = sobre ?? actual;
  const fila = demanda.horas[h];
  return (
    <figure className="est-grafico">
      <figcaption>
        <strong>Solicitudes por hora</strong>
        <span>
          {String(h).padStart(2, "0")}:00–{String(h + 1).padStart(2, "0")}:00 · {num(total(fila))} solicitudes:{" "}
          {series.map((s, k) => <span key={s.clave}>{k > 0 && " · "}{num(s.valor(fila))} {s.nombre.toLowerCase()}</span>)}
        </span>
      </figcaption>
      <svg viewBox={`0 0 ${ancho} ${alto + 16}`} role="img" aria-label="Solicitudes por hora del día, atendidas y perdidas"
        onMouseLeave={() => setSobre(null)}>
        <line x1={0} x2={ancho} y1={alto} y2={alto} className="est-grafico-base" />
        {demanda.horas.map((x, k) => {
          let y = alto;
          return (
            <g key={k} onMouseEnter={() => setSobre(k)} onClick={() => irA(k)} className={k === actual ? "est-grafico-actual" : ""}>
              <rect x={k * 22} y={0} width={22} height={alto + 16} fill="transparent" />
              {series.map((s) => {
                const v = s.valor(x);
                if (!v) return null;
                const hgt = Math.max(1, (v / maximo) * (alto - 6));
                y -= hgt;
                return <rect key={s.clave} x={k * 22 + 3} y={y} width={16} height={Math.max(0, hgt - 1)} fill={s.color} rx={2} />;
              })}
              {k % 3 === 0 && <text x={k * 22 + 11} y={alto + 12} textAnchor="middle">{String(k).padStart(2, "0")}</text>}
            </g>
          );
        })}
      </svg>
      <ul className="est-leyenda est-leyenda-grafico">
        {series.map((s) => <li key={s.clave}><i style={{ background: s.color }} /> {s.nombre}</li>)}
        <li>Pulsa una barra para ir a esa hora</li>
      </ul>
    </figure>
  );
}
