// Mapa 3D de Roma para la defensa. Cuatro capítulos con la red de referencia (128 estaciones,
// 300 m) y las redes de 400 m, 500 m y 2,5 veces el trayecto para comparar. Los datos los
// exportan movilidad/estaciones_web.py (red y días), movilidad/web_acogida.py (criterios) y
// movilidad/T36_capas_mapa.ipynb (mapa base y demanda). Ruta: #/mapa/<capítulo>.
import { FlyToInterpolator, type Layer, type MapViewState, type PickingInfo } from "@deck.gl/core";
import { H3HexagonLayer } from "@deck.gl/geo-layers";
import { ColumnLayer, LineLayer, ScatterplotLayer, TextLayer } from "@deck.gl/layers";
import DeckGL from "@deck.gl/react";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { num, pc } from "../formato";
import { useRuta } from "../ruta";
import "../estaciones/estaciones.css";
import {
  Ficha, FichaRechazo, FichaViaje, GraficoHoras, RECHAZO, lugarDe,
} from "../estaciones/VistaEstaciones";
import {
  SIN_ANCLAJE, SIN_COBERTURA, SIN_PATINETE, Simulacion, cargarDia, cargarRed, hora, idPatinete,
  type DiaWeb, type EstacionWeb, type Rechazo, type RedWeb, type Unidad,
} from "../estaciones/simulacion";
import { ENCIMA, MATERIAL, capaEtiquetas, capasBase, luces } from "./capas";
import { cargarBaseRoma, type Base, type CeldaDemanda, type Demanda, type Punto } from "./datos";
import "./mapa.css";
import { conAlfa, css, rampa, TEMAS, type RGBA, type Tema } from "./tema";

type Vista = MapViewState & { padding?: { left: number; right: number; top: number; bottom: number } };

type IdCapitulo = "demanda" | "red" | "jornada" | "energia";
const CAPITULOS: { id: IdCapitulo; corto: string; titulo: string; vista: Omit<MapViewState, "longitude" | "latitude"> }[] = [
  { id: "demanda", corto: "Demanda", titulo: "Dónde empiezan y acaban los viajes", vista: { zoom: 12.35, pitch: 48, bearing: 12 } },
  { id: "red", corto: "Red", titulo: "Estaciones, patinetes y anclajes", vista: { zoom: 12.3, pitch: 45, bearing: -10 } },
  { id: "jornada", corto: "Jornada", titulo: "Un día de operación con la demanda real", vista: { zoom: 12.45, pitch: 50, bearing: -16 } },
  { id: "energia", corto: "Energía", titulo: "Energía que hay que reponer en cada estación", vista: { zoom: 12.35, pitch: 52, bearing: 18 } },
];
const ROMA = { longitude: 12.4905, latitude: 41.8885 };
const VELOCIDADES = [
  { valor: 300, nombre: "×1", detalle: "5 minutos por segundo" },
  { valor: 900, nombre: "×3", detalle: "15 minutos por segundo" },
  { valor: 1800, nombre: "×6", detalle: "30 minutos por segundo" },
];
const ALTURA_ANCLAJE = 44; // m por anclaje
const ALTURA_ENERGIA = 1100; // m para la estación con más kWh/día
const ALTURA_DEMANDA = 40; // m por origen o destino al día
const VENTANA_RECHAZO_S = 20 * 60;
const COLOR_PIE: RGBA = [137, 135, 129, 220];

type Criterio = { id: string; etiqueta: string };
type Diseno = {
  criterio: string; etiqueta: string; estaciones: number; pct_cubiertas: number; atendidos: number; flota: number;
  anclajes: number; kwh_dia_bateria: number; kwh_dia_ac: number; pico_red_kw_ac: number; estacion_recarga: string;
};
type Comparacion = { criterios: Criterio[]; disenos: Diseno[] };
type EstacionCriterio = {
  station_id: string; lon: number; lat: number; stock_inicial: number; anclajes: number; salidas: number; llegadas: number;
  via?: string | null; parada?: string | null; parada_m?: number | null;
};
type Datos = { base: Base; demanda: Demanda; red: RedWeb; comparacion: Comparacion };

const BASE_URL = import.meta.env.BASE_URL;
async function pedir<T>(ruta: string): Promise<T> {
  const r = await fetch(BASE_URL + ruta);
  if (!r.ok) throw new Error(`No se pudo leer ${ruta} (${r.status})`);
  return (await r.json()) as T;
}

const redesCriterio = new Map<string, Promise<EstacionCriterio[]>>();
function cargarCriterio(id: string): Promise<EstacionCriterio[]> {
  if (!redesCriterio.has(id)) {
    redesCriterio.set(id, pedir<{ redes: { id: string; estaciones: EstacionCriterio[] }[] }>(`datos/fase1/t92_estaciones_${id}.json`)
      .then((d) => d.redes.find((r) => r.id === "diseno")?.estaciones ?? []));
  }
  return redesCriterio.get(id)!;
}

const radioDe = (criterio: string) => (/^r\d+$/.test(criterio) ? Number(criterio.slice(1)) : 0);
const fmtFecha = (iso: string) =>
  new Date(`${iso}T12:00:00Z`).toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });

const leerTema = (): Tema["nombre"] => {
  const pedido = new URLSearchParams(window.location.search).get("tema");
  if (pedido === "claro" || pedido === "oscuro") return pedido;
  try {
    return localStorage.getItem("mapa-tema") === "oscuro" ? "oscuro" : "claro";
  } catch {
    return "claro";
  }
};
const movimientoReducido = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

export default function Mapa3D() {
  const [datos, setDatos] = useState<Datos | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tema, setTema] = useState<Tema["nombre"]>(leerTema);
  useEffect(() => {
    Promise.all([
      cargarBaseRoma("base/roma.json"),
      pedir<Demanda>("demo/demanda/celdas_res9.json"),
      cargarRed(),
      pedir<Comparacion>("datos/fase1/t92_comparacion.json"),
    ]).then(([base, demanda, red, comparacion]) => setDatos({ base, demanda, red, comparacion }))
      .catch((e: Error) => setError(e.message));
  }, []);
  useEffect(() => {
    try {
      localStorage.setItem("mapa-tema", tema);
    } catch {
      /* sin almacenamiento: el tema no se recuerda */
    }
  }, [tema]);
  if (!datos) {
    return (
      <div className={`mapa3d tema-${tema}`}>
        <div className="mapa-carga">
          {error ? (
            <>
              <p>No se pudieron cargar los datos del mapa: {error}</p>
              <a href="#/">Volver a la web de resultados</a>
            </>
          ) : (
            <div className="mapa-carga-titulo">Roma · estaciones de recarga</div>
          )}
        </div>
      </div>
    );
  }
  return <Escena datos={datos} nombreTema={tema} setTema={setTema} />;
}

type Seleccion = { tipo: "estacion"; i: number } | { tipo: "otra"; id: string } | { tipo: "viaje"; k: number } | { tipo: "rechazo"; k: number } | null;

function Escena({ datos, nombreTema, setTema }: { datos: Datos; nombreTema: Tema["nombre"]; setTema: (t: Tema["nombre"]) => void }) {
  const { base, demanda, red, comparacion } = datos;
  const tema = TEMAS[nombreTema];
  const [, idRuta] = useRuta();
  const indice = Math.max(0, CAPITULOS.findIndex((c) => c.id === idRuta));
  const capitulo = CAPITULOS[indice];
  const reducido = useMemo(movimientoReducido, []);
  const estrecho = typeof window !== "undefined" && window.innerWidth < 820;

  const [panelVisible, setPanelVisible] = useState(true);
  const [criterio, setCriterio] = useState("r300");
  const [otras, setOtras] = useState<EstacionCriterio[] | null>(null);
  const [fecha, setFecha] = useState(red.dias.find((d) => d.fecha === "2021-02-11")?.fecha ?? red.dias[0].fecha);
  const [dia, setDia] = useState<DiaWeb | null>(null);
  const [t, setT] = useState(8 * 3600);
  const [jugando, setJugando] = useState(false);
  const [velocidad, setVelocidad] = useState(VELOCIDADES[0].valor);
  const [seleccion, setSeleccion] = useState<Seleccion>(null);
  const [errorWebgl, setErrorWebgl] = useState<string | null>(null);

  useEffect(() => {
    let activo = true;
    cargarDia(fecha).then((d) => activo && setDia(d)).catch(() => activo && setDia(null));
    return () => { activo = false; };
  }, [fecha]);
  useEffect(() => {
    if (criterio === "r300") {
      setOtras(null);
      return;
    }
    let activo = true;
    cargarCriterio(criterio).then((e) => activo && setOtras(e));
    return () => { activo = false; };
  }, [criterio]);

  const sim = useMemo(() => (dia ? new Simulacion(dia, red) : null), [dia, red]);
  const estado = useMemo(() => sim?.estado(t) ?? null, [sim, t]);
  const demandaDia = useMemo(() => sim?.demanda(t) ?? null, [sim, t]);

  // Cámara: cada capítulo vuela a su vista; el usuario la mueve libremente.
  const padding = { left: panelVisible && !estrecho ? 430 : 0, right: 0, top: 0, bottom: estrecho ? 220 : 0 };
  const vistaCapitulo = useCallback((conTransicion: boolean): Vista => ({
    ...ROMA, ...capitulo.vista, zoom: capitulo.vista.zoom - (estrecho ? 0.9 : 0), maxPitch: 75, minZoom: 10.5, maxZoom: 18,
    padding: { left: panelVisible && !estrecho ? 430 : 0, right: 0, top: 0, bottom: estrecho ? 220 : 0 },
    ...(conTransicion && !reducido ? { transitionDuration: 2000, transitionInterpolator: new FlyToInterpolator({ speed: 1.3 }) } : {}),
  }), [capitulo, estrecho, panelVisible, reducido]);
  const [vista, setVista] = useState<Vista>(() => vistaCapitulo(false));
  useEffect(() => {
    setVista(vistaCapitulo(true));
    setSeleccion(null);
    setJugando(capitulo.id === "jornada" && !reducido);
    if (capitulo.id !== "red") setCriterio("r300");
    // Solo al cambiar de capítulo.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [capitulo.id]);

  // Reloj de la jornada.
  const refs = useRef({ jugando, velocidad });
  refs.current = { jugando, velocidad };
  useEffect(() => {
    let marco = 0;
    let antes = performance.now();
    const latido = (ahora: number) => {
      const dt = Math.min(0.1, (ahora - antes) / 1000);
      antes = ahora;
      if (refs.current.jugando) setT((x) => (x + dt * refs.current.velocidad) % 86400);
      marco = requestAnimationFrame(latido);
    };
    marco = requestAnimationFrame(latido);
    return () => cancelAnimationFrame(marco);
  }, []);

  const ir = useCallback((i: number) => {
    window.location.hash = `#/mapa/${CAPITULOS[Math.min(CAPITULOS.length - 1, Math.max(0, i))].id}`;
  }, []);
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const objetivo = e.target as HTMLElement;
      const enControl = ["INPUT", "SELECT", "TEXTAREA", "BUTTON"].includes(objetivo.tagName);
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      if (!enControl && (e.key === "ArrowRight" || e.key === "PageDown")) ir(indice + 1);
      else if (!enControl && (e.key === "ArrowLeft" || e.key === "PageUp")) ir(indice - 1);
      else if (e.key === "Escape") setSeleccion(null);
      else if (!enControl && e.key === " " && capitulo.id === "jornada") {
        e.preventDefault();
        setJugando((j) => !j);
      } else if (!enControl && e.key.toLowerCase() === "h") setPanelVisible((p) => !p);
      else if (!enControl && e.key.toLowerCase() === "t") setTema(nombreTema === "oscuro" ? "claro" : "oscuro");
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [indice, ir, capitulo.id, nombreTema, setTema]);

  const est = red.estaciones;
  const maxDemanda = useMemo(() => Math.max(...demanda.celdas.map((c) => c.extremos)) / demanda.dias_total, [demanda]);
  const maxEnergia = useMemo(() => Math.max(...est.map((e) => e.kwh_dia)), [est]);
  const viajeSel = seleccion?.tipo === "viaje" && sim ? sim.viajes[seleccion.k] : null;
  const rechazoSel = seleccion?.tipo === "rechazo" && sim ? sim.rechazos[seleccion.k] : null;
  const elegida = seleccion?.tipo === "estacion" ? est[seleccion.i] : null;
  const otraSel = seleccion?.tipo === "otra" && otras ? otras.find((s) => s.station_id === seleccion.id) ?? null : null;
  const diseno = comparacion.disenos.find((d) => d.criterio === criterio)!;
  const referencia = comparacion.disenos.find((d) => d.criterio === "r300")!;

  const capasMapa = useMemo(() => {
    const lista: Layer[] = [...capasBase(base, tema)];
    const enJornada = capitulo.id === "jornada";
    if (capitulo.id === "demanda") {
      lista.push(new H3HexagonLayer<CeldaDemanda>({
        id: "demanda", data: demanda.celdas, getHexagon: (c) => c.h3, extruded: true, coverage: 0.9,
        getElevation: (c) => (c.extremos / demanda.dias_total) * ALTURA_DEMANDA,
        getFillColor: (c) => rampa(tema.demanda, (c.extremos / demanda.dias_total / maxDemanda) ** 0.7, 235),
        material: MATERIAL, pickable: true, updateTriggers: { getFillColor: tema.nombre },
      }));
    }
    if (capitulo.id === "red" && criterio !== "r300") {
      const radio = radioDe(criterio);
      const datosRed = otras ?? [];
      if (radio) {
        lista.push(new ScatterplotLayer<EstacionCriterio>({
          id: "radios", data: datosRed, getPosition: (s) => [s.lon, s.lat], getRadius: radio, radiusUnits: "meters",
          stroked: true, getFillColor: conAlfa(tema.estacion, 26), getLineColor: conAlfa(tema.estacion, 150),
          lineWidthUnits: "pixels", getLineWidth: 1, updateTriggers: { getFillColor: tema.nombre },
        }));
      }
      lista.push(...columnas<EstacionCriterio>("otras", datosRed, (s) => [s.lon, s.lat], (s) => s.anclajes,
        (s) => s.stock_inicial, () => conAlfa(tema.estacion, 255), conAlfa(tema.estacion, 60), [criterio, tema.nombre]));
    }
    if ((capitulo.id === "red" && criterio === "r300") || enJornada) {
      if (capitulo.id === "red") {
        lista.push(new ScatterplotLayer<EstacionWeb>({
          id: "radios", data: est, getPosition: (s) => [s.lon, s.lat], getRadius: 300, radiusUnits: "meters",
          stroked: true, getFillColor: conAlfa(tema.estacion, 26), getLineColor: conAlfa(tema.estacion, 150),
          lineWidthUnits: "pixels", getLineWidth: 1, updateTriggers: { getFillColor: tema.nombre },
        }));
      }
      const ahora = (s: EstacionWeb) => (enJornada && estado ? estado.porEstacion[s.i].length : s.patinetes);
      const color = (s: EstacionWeb): RGBA => {
        if (!enJornada) return conAlfa(tema.estacion, 255);
        const n = ahora(s);
        if (n === 0) return conAlfa(tema.vacia, 255);
        if (n >= s.anclajes) return conAlfa(tema.llena, 255);
        return conAlfa(tema.normal, 235);
      };
      lista.push(...columnas<EstacionWeb>("estaciones", est, (s) => [s.lon, s.lat], (s) => s.anclajes, ahora, color,
        enJornada ? tema.hueco : conAlfa(tema.estacion, 60), [enJornada, estado, tema.nombre]));
    }
    if (enJornada && sim && estado) {
      const recientes = sim.rechazos.filter((r) => r.t <= t && t - r.t < VENTANA_RECHAZO_S);
      lista.push(new ScatterplotLayer<Rechazo>({
        id: "rechazos", data: recientes, pickable: true, radiusUnits: "pixels", getPosition: (r) => r.desde,
        getRadius: (r) => (rechazoSel?.k === r.k ? 8 : 6), filled: false, stroked: true, lineWidthUnits: "pixels", getLineWidth: 2,
        getLineColor: (r) => conAlfa(RECHAZO[r.tipo].color, Math.round(255 * (1 - 0.7 * (t - r.t) / VENTANA_RECHAZO_S))),
        parameters: ENCIMA, updateTriggers: { getLineColor: [t], getRadius: [rechazoSel] },
      }));
      const moviles = estado.enViaje.filter((x) => x.viaje && x.viaje.origen >= 0 && x.viaje.destino >= 0);
      const posicion = (x: Unidad): Punto => {
        const v = x.viaje!;
        const a = est[v.origen], b = est[v.destino];
        const f = v.t1 > v.t0 ? Math.min(1, Math.max(0, (t - v.t0) / (v.t1 - v.t0))) : 1;
        return [a.lon + (b.lon - a.lon) * f, a.lat + (b.lat - a.lat) * f];
      };
      lista.push(new LineLayer<Unidad>({
        id: "estelas", data: moviles, getSourcePosition: (x) => [est[x.viaje!.origen].lon, est[x.viaje!.origen].lat],
        getTargetPosition: posicion, getColor: conAlfa(tema.estacion, 150), getWidth: 2, widthUnits: "pixels",
        parameters: ENCIMA, updateTriggers: { getTargetPosition: [t], getColor: tema.nombre },
      }));
      if (viajeSel) {
        const v = viajeSel, a = est[v.o], b = est[v.d];
        const tramos: { de: Punto; a: Punto; pie: boolean }[] = [
          { de: v.desde, a: [a.lon, a.lat], pie: true },
          { de: [a.lon, a.lat], a: [b.lon, b.lat], pie: false },
          { de: [b.lon, b.lat], a: v.hasta, pie: true },
        ];
        lista.push(new LineLayer<(typeof tramos)[number]>({
          id: "recorrido", data: tramos, getSourcePosition: (x) => x.de, getTargetPosition: (x) => x.a,
          getColor: (x) => (x.pie ? COLOR_PIE : conAlfa(tema.monumento, 255)), getWidth: (x) => (x.pie ? 2 : 4),
          widthUnits: "pixels", parameters: ENCIMA, updateTriggers: { getColor: tema.nombre },
        }));
      }
      lista.push(new ScatterplotLayer<Unidad>({
        id: "viajes", data: moviles, pickable: true, radiusUnits: "pixels", getPosition: posicion,
        getRadius: (x) => (x.viaje!.k === viajeSel?.k ? 7 : 4.5), getFillColor: conAlfa(tema.estacion, 255),
        stroked: true, getLineColor: (x) => (x.viaje!.k === viajeSel?.k ? tema.monumento : tema.halo),
        lineWidthUnits: "pixels", getLineWidth: (x) => (x.viaje!.k === viajeSel?.k ? 2.5 : 1.2), parameters: ENCIMA,
        updateTriggers: { getPosition: [t], getRadius: [viajeSel], getLineColor: [viajeSel, tema.nombre], getLineWidth: [viajeSel] },
      }));
    }
    if (capitulo.id === "energia") {
      lista.push(new ColumnLayer<EstacionWeb>({
        id: "energia", data: est, getPosition: (s) => [s.lon, s.lat], diskResolution: 20, radius: 55, extruded: true,
        getElevation: (s) => (s.kwh_dia / maxEnergia) * ALTURA_ENERGIA,
        getFillColor: (s) => rampa(tema.energia, 0.15 + (0.85 * s.kwh_dia) / maxEnergia, 250),
        material: MATERIAL, pickable: true, updateTriggers: { getFillColor: tema.nombre },
      }));
      const fase3 = est.filter((s) => s.recarga === "elegida" || s.recarga === "alternativa");
      lista.push(new TextLayer<EstacionWeb>({
        id: "energia-rotulos", data: fase3, getPosition: (s) => [s.lon, s.lat, (s.kwh_dia / maxEnergia) * ALTURA_ENERGIA + 60],
        getText: (s) => `${s.nombre} · ${s.recarga === "elegida" ? "estación de la fase 3" : "alternativa"}`,
        getTextAnchor: (s) => (s.recarga === "elegida" ? "start" : "end"),
        getPixelOffset: (s) => (s.recarga === "elegida" ? [10, 0] : [-10, 0]),
        getSize: 13, getColor: tema.monumento, outlineWidth: 4, outlineColor: tema.halo,
        fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif', fontWeight: 650,
        fontSettings: { sdf: true, fontSize: 64, buffer: 6 }, characterSet: "auto", billboard: true, parameters: ENCIMA,
        updateTriggers: { getColor: tema.nombre },
      }));
    }
    const sel = elegida ?? (otraSel ? { lon: otraSel.lon, lat: otraSel.lat } : null);
    if (sel) {
      lista.push(new ScatterplotLayer<{ lon: number; lat: number }>({
        id: "seleccion", data: [sel], getPosition: (s) => [s.lon, s.lat], getRadius: 115, radiusUnits: "meters",
        radiusMinPixels: 12, filled: false, stroked: true, getLineColor: tema.monumento, lineWidthUnits: "pixels",
        getLineWidth: 2, parameters: ENCIMA, updateTriggers: { getLineColor: tema.nombre },
      }));
    }
    lista.push(capaEtiquetas(base.etiquetas, tema, vista.zoom));
    return lista;
  }, [base, tema, capitulo.id, demanda, maxDemanda, criterio, otras, est, estado, sim, t, viajeSel, rechazoSel,
      maxEnergia, elegida, otraSel, vista.zoom]);

  const alPulsar = (info: PickingInfo) => {
    const id = info.layer?.id ?? "";
    const o = info.object;
    if (!o) return;
    if (id.startsWith("estaciones") || id === "energia") setSeleccion({ tipo: "estacion", i: (o as EstacionWeb).i });
    else if (id.startsWith("otras")) setSeleccion({ tipo: "otra", id: (o as EstacionCriterio).station_id });
    else if (id === "viajes") {
      const k = (o as Unidad).viaje?.k ?? -1;
      if (k >= 0) setSeleccion({ tipo: "viaje", k });
    } else if (id === "rechazos") setSeleccion({ tipo: "rechazo", k: (o as Rechazo).k });
  };

  const tooltip = (info: PickingInfo) => {
    const id = info.layer?.id ?? "";
    const o = info.object;
    if (!o) return null;
    let html = "";
    if (id === "demanda") {
      const c = o as CeldaDemanda;
      html = `<b>${num(c.extremos / demanda.dias_total, 1)}</b> orígenes y destinos al día<br><span>${num(c.extremos)} en febrero</span>`;
    } else if (id.startsWith("estaciones") || id === "energia") {
      const s = o as EstacionWeb;
      const n = capitulo.id === "jornada" && estado ? estado.porEstacion[s.i].length : s.patinetes;
      html = `<b>${s.nombre}</b> · ${lugarDe(s)}<br><span>${n} patinetes de ${s.anclajes} anclajes · ${num(s.kwh_dia * 1000)} Wh/día · pulsa para ver la ficha</span>`;
    } else if (id.startsWith("otras")) {
      const s = o as EstacionCriterio;
      html = `<b>${s.via || s.parada || s.station_id}</b><br><span>${s.stock_inicial} patinetes al empezar · ${s.anclajes} anclajes</span>`;
    } else if (id === "viajes" && sim) {
      const v = sim.viajes[(o as Unidad).viaje?.k ?? -1];
      if (!v) return null;
      html = `<b>${idPatinete(v.u)}</b> · ${est[v.o].nombre} → ${est[v.d].nombre}<br><span>llega a las ${hora(v.t1)} · pulsa para ver el viaje</span>`;
    } else if (id === "rechazos") {
      const r = o as Rechazo;
      html = `<b>${hora(r.t)}</b> · ${RECHAZO[r.tipo].nombre}<br><span>pulsa para ver la solicitud</span>`;
    } else return null;
    const oscuro = tema.nombre === "oscuro";
    return {
      html,
      style: {
        background: oscuro ? "rgba(26,26,25,0.94)" : "rgba(255,255,255,0.96)", color: oscuro ? "#f0efec" : "#0b0b0b",
        font: '12.5px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif', padding: "8px 10px", borderRadius: "8px",
        boxShadow: "0 4px 18px rgba(0,0,0,0.25)", maxWidth: "300px",
      },
    };
  };

  const verEstacion = (i: number) => {
    setSeleccion({ tipo: "estacion", i });
    const e = est[i];
    setVista((v) => ({ ...v, longitude: e.lon, latitude: e.lat, zoom: Math.max(v.zoom, 15), padding, transitionDuration: 0 } as Vista));
  };
  const verViaje = (k: number) => setSeleccion({ tipo: "viaje", k });
  const resumenDia = red.dias.find((d) => d.fecha === fecha);
  const solicitudesMes = red.dias.reduce((a, d) => a + d.solicitudes, 0);
  const fase3 = est.find((s) => s.recarga === "elegida");

  let cuerpo: ReactNode = null;
  let cifras: { valor: string; nombre: string }[] = [];
  if (capitulo.id === "demanda") {
    cuerpo = (
      <p>
        Cada hexágono es una celda de 0,1 km² y su altura, los orígenes y destinos al día de febrero de 2021. Son las
        {" "}{num(solicitudesMes)} solicitudes de Helbiz del dataset: la red tiene que ponerles una estación cerca.
      </p>
    );
    cifras = [
      { valor: num(solicitudesMes), nombre: "solicitudes en febrero" },
      { valor: num(solicitudesMes / red.dias.length), nombre: "solicitudes al día" },
      { valor: num(demanda.celdas.length), nombre: "celdas con demanda" },
    ];
  } else if (capitulo.id === "red") {
    cuerpo = (
      <p>
        Columnas: el contorno son los anclajes de cada estación y el relleno, los patinetes al empezar el mes. La red de
        referencia acoge un viaje si tiene estación a menos de 300 m de su origen y de su destino; las otras redes usan
        400 m, 500 m o un recorrido por estaciones menor que 2,5 veces el del viaje. Todas buscan el mismo objetivo del
        84 % de viajes cubiertos.
      </p>
    );
    cifras = [
      { valor: num(diseno.estaciones), nombre: "estaciones" },
      { valor: pc(diseno.pct_cubiertas, 1), nombre: "viajes cubiertos" },
      { valor: num(diseno.atendidos), nombre: "viajes atendidos en febrero" },
      { valor: `${num(diseno.flota)} · ${num(diseno.anclajes)}`, nombre: "patinetes · anclajes" },
    ];
  } else if (capitulo.id === "jornada") {
    cuerpo = (
      <p>
        Las solicitudes reales del día, a su hora, con los {num(red.flota)} patinetes de la red de referencia. Si hay
        patinete en la salida y anclaje libre en la llegada, uno de los nuestros hace el viaje; si no, la solicitud se pierde
        y se marca en el mapa. Pulsa una estación para ver su foto, su dirección y la batería de cada patinete, o un
        patinete en marcha para ver su viaje.
      </p>
    );
    cifras = estado && demandaDia ? [
      { valor: num(estado.unidades.length - estado.enViaje.length), nombre: "patinetes en estaciones" },
      { valor: num(estado.enViaje.length), nombre: "en viaje ahora" },
      { valor: `${num(demandaDia.atendidas)} / ${num(demandaDia.solicitudes)}`, nombre: `atendidas hasta las ${hora(t)}` },
      {
        valor: `${num(demandaDia.porTipo[SIN_PATINETE] + demandaDia.porTipo[SIN_ANCLAJE])} · ${num(demandaDia.porTipo[SIN_COBERTURA])}`,
        nombre: "perdidas por patinete o anclaje · fuera de cobertura",
      },
    ] : [];
  } else {
    cuerpo = (
      <p>
        Altura y color: energía que hay que reponer al día en cada estación por los viajes que acaban en ella (modelo de
        consumo A, en batería). La estación que se dimensiona con paneles y batería en la fase 3 es la que pide más energía.
      </p>
    );
    cifras = [
      { valor: `${num(referencia.kwh_dia_bateria, 1)} kWh`, nombre: "al día en batería, toda la red" },
      { valor: `${num(referencia.kwh_dia_ac, 1)} kWh`, nombre: "al día desde la red eléctrica" },
      { valor: `${num(referencia.pico_red_kw_ac, 1)} kW`, nombre: "pico de toda la red" },
      { valor: fase3 ? `${fase3.nombre} · ${num(fase3.kwh_dia * 1000)} Wh` : "—", nombre: "estación de la fase 3, al día" },
    ];
  }

  const ficha = viajeSel ? (
    <FichaViaje v={viajeSel} red={red} t={t} cerrar={() => setSeleccion(null)} verEstacion={verEstacion} />
  ) : rechazoSel ? (
    <FichaRechazo r={rechazoSel} red={red} cerrar={() => setSeleccion(null)} verEstacion={verEstacion} />
  ) : elegida && sim && estado ? (
    <Ficha e={elegida} sim={sim} t={t} unidades={estado.porEstacion[elegida.i]}
      llegando={estado.enViaje.filter((x) => x.viaje?.destino === elegida.i)} reserva={red.reserva_pct}
      acercar={() => verEstacion(elegida.i)} verViaje={(k) => { verViaje(k); if (capitulo.id !== "jornada") ir(2); }} />
  ) : otraSel ? <FichaOtra s={otraSel} criterio={comparacion.criterios.find((c) => c.id === criterio)?.etiqueta ?? criterio} /> : null;

  return (
    <div className={`mapa3d tema-${nombreTema}${panelVisible ? "" : " sin-panel"}`} style={{ background: tema.fondo }}>
      <DeckGL
        viewState={vista}
        onViewStateChange={({ viewState }) => setVista(viewState as Vista)}
        controller={{ inertia: true, touchRotate: true }}
        layers={capasMapa}
        effects={[luces(tema)]}
        pickingRadius={6}
        getTooltip={tooltip}
        onClick={alPulsar}
        onError={(e) => setErrorWebgl(e.message)}
        getCursor={({ isHovering, isDragging }) => (isDragging ? "grabbing" : isHovering ? "pointer" : "grab")}
      />
      {errorWebgl && (
        <div className="mapa-aviso" role="alert">
          El navegador no pudo dibujar el mapa 3D ({errorWebgl}). Las mismas estaciones están en <a href="#/estaciones">la vista de estaciones</a>.
        </div>
      )}

      <div className="mapa-barra-superior">
        <a className="mapa-volver" href="#/" title="Volver a la web de resultados">← Web</a>
        <button type="button" className="boton-texto" onClick={() => setTema(nombreTema === "oscuro" ? "claro" : "oscuro")}>
          {nombreTema === "oscuro" ? "Tema claro" : "Tema oscuro"}
        </button>
        <button type="button" className="boton-texto" onClick={() => setPanelVisible((p) => !p)} title="Tecla H">
          {panelVisible ? "Ocultar panel" : "Mostrar panel"}
        </button>
        <button type="button" className="boton-texto" onClick={() => setVista(vistaCapitulo(true))}>Centrar</button>
      </div>

      {panelVisible && (
        <section className="mapa-panel" aria-label="Relato del mapa">
          <div className="mapa-marca">
            <span>PIDS · Proyecto 3</span>
            <b>Estaciones de recarga en Roma</b>
          </div>
          <nav className="mapa-capitulos" aria-label="Capítulos">
            {CAPITULOS.map((c, i) => (
              <a key={c.id} href={`#/mapa/${c.id}`} aria-current={i === indice ? "step" : undefined}>
                <span>{i + 1}</span>{c.corto}
              </a>
            ))}
          </nav>
          <div className="mapa-capitulo" key={capitulo.id}>
            <div className="mapa-paso">{indice + 1} / {CAPITULOS.length}</div>
            <h1>{capitulo.titulo}</h1>
            <div className="mapa-cuerpo">{cuerpo}</div>
            {capitulo.id === "red" && (
              <div className="mapa-control">
                <div className="mapa-control-titulo">Criterio de acogida</div>
                <div className="mapa-segmentado envolver" role="group" aria-label="Criterio de acogida">
                  {comparacion.disenos.map((d) => (
                    <button key={d.criterio} type="button" aria-pressed={criterio === d.criterio}
                      onClick={() => { setCriterio(d.criterio); setSeleccion(null); }}>
                      {d.criterio.startsWith("r") ? `${d.criterio.slice(1)} m` : "×2,5"}<small>{d.estaciones} est.</small>
                    </button>
                  ))}
                </div>
              </div>
            )}
            {capitulo.id === "jornada" && (
              <div className="mapa-control">
                <label className="mapa-control-titulo" htmlFor="mapa-dia">Día de febrero de 2021</label>
                <select id="mapa-dia" className="mapa-select" value={fecha} onChange={(e) => { setFecha(e.target.value); setSeleccion(null); }}>
                  {red.dias.map((d) => (
                    <option key={d.fecha} value={d.fecha}>{fmtFecha(d.fecha)} · {num(d.viajes)} de {num(d.solicitudes)} viajes</option>
                  ))}
                </select>
              </div>
            )}
            {cifras.length > 0 && (
              <div className="mapa-cifras">
                {cifras.map((c) => (
                  <div key={c.nombre}>
                    <div className="valor">{c.valor}</div>
                    <div className="nombre">{c.nombre}</div>
                  </div>
                ))}
              </div>
            )}
            {capitulo.id === "red" && (
              <table className="mapa-tabla">
                <caption>Redes diseñadas para cada criterio (febrero de 2021)</caption>
                <thead>
                  <tr><th scope="col">Criterio</th><th scope="col">Estac.</th><th scope="col">Atendidos</th><th scope="col">Patinetes</th><th scope="col">Anclajes</th></tr>
                </thead>
                <tbody>
                  {comparacion.disenos.map((d) => (
                    <tr key={d.criterio} aria-selected={d.criterio === criterio} onClick={() => setCriterio(d.criterio)}>
                      <th scope="row">{d.criterio.startsWith("r") ? `${d.criterio.slice(1)} m` : "×2,5"}</th>
                      <td>{num(d.estaciones)}</td><td>{num(d.atendidos)}</td><td>{num(d.flota)}</td><td>{num(d.anclajes)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            {capitulo.id === "jornada" && demandaDia && (
              <div className="est est-en-mapa"><GraficoHoras demanda={demandaDia} t={t} irA={(h) => setT(h * 3600)} /></div>
            )}
            {capitulo.id === "red" && criterio !== "r300" && (
              <p className="mapa-nota">
                Las fotos, la dirección y la simulación por horas con baterías son de la red de referencia de 300 m. Vuelve a
                «300 m» para pulsar sus estaciones.
              </p>
            )}
          </div>
          <div className="mapa-navegacion">
            <button type="button" onClick={() => ir(indice - 1)} disabled={indice === 0}>← Anterior</button>
            <span className="mapa-atajos">← → para avanzar</span>
            <button type="button" onClick={() => ir(indice + 1)} disabled={indice === CAPITULOS.length - 1}>Siguiente →</button>
          </div>
        </section>
      )}

      {capitulo.id === "jornada" && (
        <div className="mapa-reloj">
          <button type="button" className="boton-reproducir" onClick={() => setJugando((j) => !j)}
            aria-label={jugando ? "Pausar" : "Reproducir"} title="Barra espaciadora">
            {jugando ? "❚❚" : "▶"}
          </button>
          <div className="mapa-hora">
            <b>{hora(t)}</b>
            <span>{resumenDia ? fmtFecha(resumenDia.fecha) : ""}</span>
          </div>
          <input type="range" min={0} max={86340} step={60} value={Math.floor(t)} onChange={(e) => setT(Number(e.target.value))}
            aria-label="Hora del día" />
          <div className="mapa-velocidad" role="group" aria-label="Velocidad">
            {VELOCIDADES.map((v) => (
              <button key={v.valor} type="button" aria-pressed={velocidad === v.valor} title={v.detalle} onClick={() => setVelocidad(v.valor)}>
                {v.nombre}
              </button>
            ))}
          </div>
        </div>
      )}

      <Leyenda capitulo={capitulo.id} tema={tema} maxDemanda={maxDemanda} maxEnergia={maxEnergia} radio={radioDe(criterio)} />

      {ficha && (
        <aside className="ficha ficha-estacion" aria-label="Ficha">
          <button type="button" className="boton-icono ficha-cerrar" onClick={() => setSeleccion(null)} aria-label="Cerrar ficha">×</button>
          <div className="est est-en-mapa">{ficha}</div>
        </aside>
      )}

      <div className="mapa-atribucion">
        {base.atribucion.split(" (")[0]} · Helbiz, Roma, febrero de 2021 · Red {red.red} · Fotos: Wikimedia Commons
      </div>
    </div>
  );
}

// Dos columnas por estación: anclajes (contorno translúcido) y patinetes (relleno).
function columnas<T>(id: string, data: T[], pos: (s: T) => Punto, anclajes: (s: T) => number, ocupados: (s: T) => number,
  color: (s: T) => RGBA, colorHueco: RGBA, disparadores: unknown[]): Layer[] {
  return [
    new ColumnLayer<T>({
      id: `${id}-relleno`, data, getPosition: pos, diskResolution: 20, radius: 40, extruded: true,
      getElevation: (s) => Math.max(ocupados(s), 0.15) * ALTURA_ANCLAJE, getFillColor: color, material: MATERIAL, pickable: true,
      updateTriggers: { getElevation: disparadores, getFillColor: disparadores },
    }),
    new ColumnLayer<T>({
      id: `${id}-anclajes`, data, getPosition: pos, diskResolution: 20, radius: 62, extruded: true,
      getElevation: (s) => anclajes(s) * ALTURA_ANCLAJE, getFillColor: colorHueco, material: MATERIAL, pickable: true,
      parameters: { depthWriteEnabled: false }, updateTriggers: { getFillColor: disparadores },
    }),
  ];
}

function FichaOtra({ s, criterio }: { s: EstacionCriterio; criterio: string }) {
  return (
    <div className="est-ficha">
      <h2>{s.via || s.parada || "Estación"}</h2>
      <p className="est-direccion">{criterio}</p>
      <p className="est-coordenadas">{s.lat.toFixed(6)}, {s.lon.toFixed(6)}</p>
      <dl className="est-datos">
        <dt>Anclajes</dt><dd>{s.anclajes}</dd>
        <dt>Al empezar el mes</dt><dd>{s.stock_inicial} patinetes</dd>
        <dt>Febrero</dt><dd>{num(s.salidas)} salidas y {num(s.llegadas)} llegadas</dd>
        {s.parada && <><dt>Parada cercana</dt><dd>{s.parada}{s.parada_m != null ? ` · ${num(s.parada_m)} m` : ""}</dd></>}
      </dl>
    </div>
  );
}

function Leyenda({ capitulo, tema, maxDemanda, maxEnergia, radio }: {
  capitulo: IdCapitulo; tema: Tema; maxDemanda: number; maxEnergia: number; radio: number;
}) {
  const muestra = (color: string, forma: "linea" | "punto" | "barra" | "anillo" = "punto") => (
    <i className={`muestra ${forma}`} style={{ color }} />
  );
  const degradado = (paradas: Tema["demanda"], titulo: string, hasta: string) => (
    <div className="leyenda-degradado">
      <div className="leyenda-titulo">{titulo}</div>
      <div className="barra" style={{ background: `linear-gradient(90deg, ${paradas.map((c) => css(c)).join(", ")})` }} />
      <div className="extremos"><span>0</span><span>{hasta}</span></div>
    </div>
  );
  return (
    <div className="mapa-leyenda" aria-label="Leyenda">
      {capitulo === "demanda" && degradado(tema.demanda, "Orígenes y destinos al día (celda de 0,1 km²)", num(maxDemanda, 1))}
      {capitulo === "red" && (
        <>
          <div className="fila">{muestra(`rgb(${tema.estacion.join(" ")} / 0.35)`, "barra")} Anclajes (1 anclaje = {ALTURA_ANCLAJE} m de altura)</div>
          <div className="fila">{muestra(css(tema.estacion), "barra")} Patinetes al empezar el mes</div>
          {radio > 0 && <div className="fila">{muestra(css(tema.estacion), "anillo")} {radio} m alrededor de cada estación</div>}
        </>
      )}
      {capitulo === "jornada" && (
        <>
          <div className="fila">{muestra(css(tema.normal), "barra")} Con patinetes y anclajes libres</div>
          <div className="fila">{muestra(css(tema.vacia), "barra")} Vacía · {muestra(css(tema.llena), "barra")} Llena</div>
          <div className="fila">{muestra(css(tema.estacion), "punto")} Patinete en viaje (recta desde su estación)</div>
          {[SIN_PATINETE, SIN_ANCLAJE, SIN_COBERTURA].map((k) => (
            <div className="fila" key={k}>{muestra(css(RECHAZO[k].color), "anillo")} {RECHAZO[k].nombre} (últimos 20 min)</div>
          ))}
        </>
      )}
      {capitulo === "energia" && degradado(tema.energia, "Energía que llega a la estación (kWh/día, en batería)", num(maxEnergia, 2))}
    </div>
  );
}
