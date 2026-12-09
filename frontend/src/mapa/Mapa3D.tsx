// Mapa 3D de Roma para la defensa. Seis capítulos: demanda, red, jornada, energía, comparación y cierre de una estación (T73).
// Red, jornada y energía se ven con la estrategia elegida (criterio de acogida, objetivo, distancia
// de acceso, carga y flota); cada estrategia es un escenario simulado con la demanda real. Los
// datos los exportan movilidad/estaciones_web.py (escenarios, red y días) y
// movilidad/T36_capas_mapa.ipynb (mapa base y demanda). Ruta: #/mapa/<capítulo>.
import { FlyToInterpolator, type Layer, type MapViewState, type PickingInfo } from "@deck.gl/core";
import { H3HexagonLayer, TripsLayer } from "@deck.gl/geo-layers";
import { ColumnLayer, LineLayer, ScatterplotLayer, TextLayer } from "@deck.gl/layers";
import DeckGL from "@deck.gl/react";
import * as Tooltip from "@radix-ui/react-tooltip";
import {
  ArrowLeft, Building2, Crosshair, HelpCircle, Moon, PanelLeftClose, PanelLeftOpen, Pause, Play, Presentation, Sun,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useDatos } from "../datos";
import { num, pc } from "../formato";
import { useRuta } from "../ruta";
import "../estaciones/estaciones.css";
import {
  Ficha, FichaRechazo, FichaViaje, GraficoHoras, RECHAZO, lugarDe,
} from "../estaciones/VistaEstaciones";
import {
  SIN_ANCLAJE, SIN_BATERIA, SIN_COBERTURA, SIN_PATINETE, Simulacion, cargarCatalogo, cargarDia, cargarRed, hora, idPatinete,
  type Catalogo, type Demanda as DemandaDia, type DiaWeb, type EstacionWeb, type Rechazo, type RedWeb, type Unidad, type ViajeReal,
} from "../estaciones/simulacion";
import { ENCIMA, MATERIAL, capaEtiquetas, capasBase, luces } from "./capas";
import { capasCalle, cargarEdificios, cercanos, ejeDeCalle, type EstacionCalle, type Edificios, type PuntoEstacion } from "./calle";
import { FichaFase3 } from "./FichaFase3";
import { cargarBaseRoma, type Base, type CeldaDemanda, type Demanda, type Punto } from "./datos";
import {
  Ayuda, INDICADORES_ENERGIA, INDICADORES_RED, Indicadores, PanelEstrategia, nombreEscenario,
} from "./Estrategia";
import "./mapa.css";
import { conAlfa, css, rampa, TEMAS, type RGBA, type Tema } from "./tema";

type Vista = MapViewState & { padding?: { left: number; right: number; top: number; bottom: number } };

type IdCapitulo = "demanda" | "red" | "jornada" | "energia" | "cierre" | "calle";
const CAPITULOS: { id: IdCapitulo; corto: string; titulo: string; vista: Omit<MapViewState, "longitude" | "latitude"> }[] = [
  { id: "demanda", corto: "Demanda", titulo: "Dónde empiezan y acaban los viajes", vista: { zoom: 12.35, pitch: 48, bearing: 12 } },
  { id: "red", corto: "Red", titulo: "Estaciones, patinetes y anclajes", vista: { zoom: 12.3, pitch: 45, bearing: -10 } },
  { id: "jornada", corto: "Jornada", titulo: "Un día de operación con la demanda real", vista: { zoom: 12.45, pitch: 50, bearing: -16 } },
  { id: "energia", corto: "Energía", titulo: "Energía que hay que reponer en cada estación", vista: { zoom: 12.35, pitch: 52, bearing: 18 } },
  { id: "cierre", corto: "Cierre", titulo: "Una estación cerrada en la punta de tarde", vista: { zoom: 13.7, pitch: 48, bearing: -8 } },
  { id: "calle", corto: "Calle", titulo: "La estación, a pie de calle", vista: { zoom: 19.9, pitch: 62, bearing: -32 } },
];

// Cierre de T38 que exporta movilidad/demo_cierre.py (T73): misma demanda, flota y anclajes.
type RedCierre = "habitual" | "redundante";
type CasoCierre = "normal" | "cierre";
type CifrasCierre = {
  estacion: string; indice: number; solicitudes_franja: number; atendidos_normal_franja: number;
  atendidos_cierre_franja: number; perdidos: number; recuperados: number; desviados: number;
  metros_adicionales: number; sin_cobertura_franja: number; perdida_mes: number;
  atendidos_mes_normal: number; atendidos_mes_cierre: number;
};
type InfoCierre = {
  fecha: string; inicio_s: number; fin_s: number; station_id: string; exposicion: number;
  escenarios: Record<RedCierre, Record<CasoCierre, string>>;
  redes: Record<RedCierre, CifrasCierre>;
};
const NOMBRE_RED_CIERRE: Record<RedCierre, string> = { habitual: "Red habitual", redundante: "Red redundante" };
const CON_ESTRATEGIA: IdCapitulo[] = ["red", "jornada", "energia"];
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
const ESTELA_S = 15 * 60;
const COLOR_PIE: RGBA = [137, 135, 129, 220];
const ANCHO_PANEL = 430;

type Datos = { base: Base; demanda: Demanda; catalogo: Catalogo; red: RedWeb };

const BASE_URL = import.meta.env.BASE_URL;
async function pedir<T>(ruta: string): Promise<T> {
  const r = await fetch(BASE_URL + ruta);
  if (!r.ok) throw new Error(`No se pudo leer ${ruta} (${r.status})`);
  return (await r.json()) as T;
}

const radioDe = (criterio: string) => (/^r\d+$/.test(criterio) ? Number(criterio.slice(1)) : 0);
// Escenario elegido la última vez. La clave cambió al pasar el diseño al cargador compartido, para
// que un navegador que ya había abierto el mapa no vuelva al caso de un cargador por anclaje.
const CLAVE_ESCENARIO = "mapa-escenario-compartido";
const fmtFecha = (iso: string) =>
  new Date(`${iso}T12:00:00Z`).toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });

function leer(clave: string): string | null {
  try {
    return localStorage.getItem(clave);
  } catch {
    return null;
  }
}
function guardar(clave: string, valor: string) {
  try {
    localStorage.setItem(clave, valor);
  } catch {
    /* sin almacenamiento: no se recuerda */
  }
}

const leerTema = (): Tema["nombre"] => {
  const pedido = new URLSearchParams(window.location.search).get("tema");
  if (pedido === "claro" || pedido === "oscuro") return pedido;
  return leer("mapa-tema") === "oscuro" ? "oscuro" : "claro";
};
const movimientoReducido = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

export default function Mapa3D() {
  const [datos, setDatos] = useState<Datos | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tema, setTema] = useState<Tema["nombre"]>(leerTema);
  useEffect(() => {
    cargarCatalogo().then((catalogo) => {
      const pedido = new URLSearchParams(window.location.search).get("escenario") ?? leer(CLAVE_ESCENARIO);
      const inicial = catalogo.escenarios.some((x) => x.id === pedido) ? pedido! : catalogo.por_defecto;
      return Promise.all([
        cargarBaseRoma("base/roma.json"),
        pedir<Demanda>("demo/demanda/celdas_res9.json"),
        cargarRed(inicial),
      ]).then(([base, demanda, red]) => setDatos({ base, demanda, catalogo, red }));
    }).catch((e: Error) => setError(e.message));
  }, []);
  useEffect(() => guardar("mapa-tema", tema), [tema]);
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
  return (
    <Tooltip.Provider delayDuration={250} skipDelayDuration={400}>
      <Escena datos={datos} nombreTema={tema} setTema={setTema} />
    </Tooltip.Provider>
  );
}

type Seleccion = { tipo: "estacion"; i: number } | { tipo: "viaje"; k: number } | { tipo: "rechazo"; k: number } | null;

function Escena({ datos, nombreTema, setTema }: { datos: Datos; nombreTema: Tema["nombre"]; setTema: (t: Tema["nombre"]) => void }) {
  const { base, demanda, catalogo } = datos;
  const tema = TEMAS[nombreTema];
  const [, idRuta] = useRuta();
  const indice = Math.max(0, CAPITULOS.findIndex((c) => c.id === idRuta));
  const capitulo = CAPITULOS[indice];
  const reducido = useMemo(movimientoReducido, []);
  const estrecho = typeof window !== "undefined" && window.innerWidth < 820;

  // ?panel=0 abre el mapa sin panel; ?estacion=E019 (nombre o id) abre la vista de calle en esa estación.
  const [panelVisible, setPanelVisible] = useState(() => new URLSearchParams(window.location.search).get("panel") !== "0");
  const [presentacion, setPresentacion] = useState(false);
  const [ayuda, setAyuda] = useState(() => leer("mapa-ayuda-vista") !== "1" && !new URLSearchParams(window.location.search).has("sin-ayuda"));
  const [red, setRed] = useState<RedWeb>(datos.red);
  const [cargandoRed, setCargandoRed] = useState(false);
  const [fecha, setFecha] = useState(red.dias.find((d) => d.fecha === "2021-02-11")?.fecha ?? red.dias[0].fecha);
  // El día va atado a su escenario: la simulación solo combina una red con sus propios días.
  const [dia, setDia] = useState<{ escenario: string; d: DiaWeb } | null>(null);
  const [t, setT] = useState(8 * 3600);
  const [jugando, setJugando] = useState(false);
  const [velocidad, setVelocidad] = useState(VELOCIDADES[0].valor);
  const [seleccion, setSeleccion] = useState<Seleccion>(null);
  const [errorWebgl, setErrorWebgl] = useState<string | null>(null);
  // Estación definitiva de la fase 3: la de T51-T55. El papel de cada red (T50) marca la de más energía,
  // que T51 descartó por la sombra de los edificios.
  const t55 = useDatos<{ ficha: { station_id: string; modulos: number; inclinacion: number; marquesina_m2: number; kwp: number; bateria_nominal_kwh: number } }>("fase3/t55_disenos");
  const idFase3 = t55.datos?.ficha.station_id ?? null;

  // Vista de calle: edificios de OSM y maquetas de las estaciones; se cargan al entrar en el capítulo.
  const enCalle = capitulo.id === "calle";
  const t51 = useDatos<{ ficha: { station_id: string; eje_grados: number; sombra_base_pct: number } }>("fase3/t51_emplazamientos", enCalle);
  const [focoId, setFocoId] = useState<string | null>(() => {
    const pedida = new URLSearchParams(window.location.search).get("estacion");
    return datos.red.estaciones.find((s) => s.id === pedida || s.nombre === pedida)?.id ?? null;
  });
  const [edificios, setEdificios] = useState<Edificios | null>(null);
  const [errorCalle, setErrorCalle] = useState<string | null>(null);
  useEffect(() => {
    if (!enCalle || edificios) return;
    cargarEdificios().then(setEdificios).catch((e: Error) => setErrorCalle(e.message));
  }, [enCalle, edificios]);

  const escenario = catalogo.escenarios.find((x) => x.id === red.escenario.id)!;
  const referencia = catalogo.escenarios.find((x) => x.id === catalogo.por_defecto)!;

  // Cambiar de escenario conserva el día y la hora; la red anterior sigue visible hasta que llega la nueva.
  const elegirEscenario = useCallback((id: string) => {
    if (id === red.escenario.id) return;
    setCargandoRed(true);
    Promise.all([cargarRed(id), cargarDia(fecha, id).catch(() => null)]).then(([r, d]) => {
      setRed(r);
      setDia(d ? { escenario: id, d } : null);
      setSeleccion(null);
      guardar(CLAVE_ESCENARIO, id);
    }).finally(() => setCargandoRed(false));
  }, [red.escenario.id, fecha]);
  useEffect(() => {
    let activo = true;
    const id = red.escenario.id;
    cargarDia(fecha, id).then((d) => activo && setDia({ escenario: id, d })).catch(() => activo && setDia(null));
    return () => { activo = false; };
  }, [fecha, red.escenario.id]);
  useEffect(() => { if (!ayuda) guardar("mapa-ayuda-vista", "1"); }, [ayuda]);

  const simBase = useMemo(() => (dia && dia.escenario === red.escenario.id ? new Simulacion(dia.d, red) : null), [dia, red]);

  // Capítulo «Cierre»: su propia red y su propio día, sin tocar el escenario de los demás capítulos.
  const enCierre = capitulo.id === "cierre";
  const [infoCierre, setInfoCierre] = useState<InfoCierre | null>(null);
  const [errorCierre, setErrorCierre] = useState<string | null>(null);
  const [redCierre, setRedCierre] = useState<RedCierre>("habitual");
  const [casoCierre, setCasoCierre] = useState<CasoCierre>("cierre");
  const [datosCierre, setDatosCierre] = useState<{ id: string; red: RedWeb; dia: DiaWeb } | null>(null);
  useEffect(() => {
    if (!enCierre || infoCierre) return;
    pedir<InfoCierre>("estaciones/cierre.json").then(setInfoCierre).catch((e: Error) => setErrorCierre(e.message));
  }, [enCierre, infoCierre]);
  useEffect(() => {
    if (!infoCierre || !enCierre) return;
    const id = infoCierre.escenarios[redCierre][casoCierre];
    if (datosCierre?.id === id) return;
    let activo = true;
    Promise.all([cargarRed(id), cargarDia(infoCierre.fecha, id)])
      .then(([r, d]) => activo && setDatosCierre({ id, red: r, dia: d }))
      .catch((e: Error) => activo && setErrorCierre(e.message));
    return () => { activo = false; };
  }, [infoCierre, enCierre, redCierre, casoCierre, datosCierre?.id]);
  const simCierre = useMemo(() => (datosCierre ? new Simulacion(datosCierre.dia, datosCierre.red) : null), [datosCierre]);

  const sim = enCierre ? simCierre : simBase;
  const redVista = enCierre && datosCierre ? datosCierre.red : red;
  const estado = useMemo(() => sim?.estado(t) ?? null, [sim, t]);
  const demandaDia = useMemo(() => sim?.demanda(t) ?? null, [sim, t]);
  const cerrada = enCierre && infoCierre && casoCierre === "cierre" ? infoCierre.redes[redCierre].indice : -1;
  const cerradaAhora = cerrada >= 0 && infoCierre !== null && t >= infoCierre.inicio_s && t < infoCierre.fin_s;
  const focoCalle = useMemo(() => {
    const lista = redVista.estaciones;
    return lista.find((s) => s.id === (focoId ?? idFase3)) ?? lista.find((s) => s.id === idFase3) ?? lista[0];
  }, [redVista, focoId, idFase3]);

  // Cámara: cada capítulo vuela a su vista; el usuario la mueve libremente.
  const conPanel = panelVisible && !presentacion;
  const padding = { left: conPanel && !estrecho ? ANCHO_PANEL : 0, right: 0, top: 0, bottom: estrecho && conPanel ? 260 : 0 };
  const vistaCapitulo = useCallback((conTransicion: boolean): Vista => ({
    ...ROMA, ...capitulo.vista, zoom: capitulo.vista.zoom - (estrecho ? 0.9 : 0), maxPitch: 75, minZoom: 10.5, maxZoom: 22,
    ...(capitulo.id === "calle" && focoCalle ? { longitude: focoCalle.lon, latitude: focoCalle.lat } : {}),
    padding: { left: conPanel && !estrecho ? ANCHO_PANEL : 0, right: 0, top: 0, bottom: estrecho && conPanel ? 260 : 0 },
    ...(conTransicion && !reducido ? { transitionDuration: 2000, transitionInterpolator: new FlyToInterpolator({ speed: 1.3 }) } : {}),
  }), [capitulo, estrecho, conPanel, reducido, focoCalle]);
  const [vista, setVista] = useState<Vista>(() => vistaCapitulo(false));
  // ?camara=zoom,inclinacion,rumbo fija la cámara del capítulo (para capturas como la de la presentación).
  const camara = useMemo(() => new URLSearchParams(window.location.search).get("camara")?.split(",").map(Number), []);
  const conCamara = useCallback((v: Vista): Vista => (camara?.length === 3 && camara.every(Number.isFinite)
    ? { ...v, zoom: camara[0], pitch: camara[1], bearing: camara[2] } : v), [camara]);
  useEffect(() => {
    setVista(vistaCapitulo(true));
    setSeleccion(null);
    setJugando(capitulo.id === "jornada" && !reducido);
    // Solo al cambiar de capítulo.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [capitulo.id]);
  // En la vista de calle, cambiar de estación lleva la cámara a ella.
  const focoVisto = useRef<string | null>(null);
  useEffect(() => {
    if (!enCalle) { focoVisto.current = null; return; }
    if (!focoCalle || focoVisto.current === focoCalle.id) return;
    const primera = focoVisto.current === null;
    focoVisto.current = focoCalle.id;
    if (!primera) setVista((v) => (camara ? conCamara(vistaCapitulo(true)) : { ...vistaCapitulo(true), bearing: v.bearing, pitch: v.pitch, zoom: Math.max(v.zoom, 19.5) }));
    else setVista(conCamara(vistaCapitulo(true)));
  }, [enCalle, focoCalle, vistaCapitulo, camara, conCamara]);
  // Al llegar al cierre: la cámara va a la estación y el reloj, a media hora antes de cerrarla.
  const centradoCierre = useRef(false);
  useEffect(() => {
    if (!enCierre) { centradoCierre.current = false; return; }
    if (!infoCierre || !datosCierre || centradoCierre.current) return;
    centradoCierre.current = true;
    const e = datosCierre.red.estaciones[infoCierre.redes[redCierre].indice];
    setT(infoCierre.inicio_s - 1800);
    setJugando(false);
    setVista({ ...vistaCapitulo(true), longitude: e.lon, latitude: e.lat });
  }, [enCierre, infoCierre, datosCierre, redCierre, vistaCapitulo]);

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
      const objetivo = e.target instanceof HTMLElement ? e.target : document.body;
      // Con el foco en el mapa, las flechas lo mueven (deck.gl) y no cambian de capítulo.
      const enControl = ["INPUT", "SELECT", "TEXTAREA", "BUTTON"].includes(objetivo.tagName) || objetivo.getAttribute("role") === "radio"
        || objetivo.classList.contains("deck-events-root");
      if (e.altKey || e.ctrlKey || e.metaKey || ayuda) return;
      const k = e.key.toLowerCase();
      if (!enControl && (e.key === "ArrowRight" || e.key === "PageDown")) ir(indice + 1);
      else if (!enControl && (e.key === "ArrowLeft" || e.key === "PageUp")) ir(indice - 1);
      else if (e.key === "Escape") {
        if (seleccion) setSeleccion(null);
        else setPresentacion(false);
      } else if (!enControl && e.key === " " && (capitulo.id === "jornada" || capitulo.id === "cierre" || capitulo.id === "energia")) {
        e.preventDefault();
        setJugando((j) => !j);
      } else if (!enControl && k === "h") setPanelVisible((p) => !p);
      else if (!enControl && k === "t") setTema(nombreTema === "oscuro" ? "claro" : "oscuro");
      else if (!enControl && k === "p") setPresentacion((p) => !p);
      else if (!enControl && e.key === "?") setAyuda(true);
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [indice, ir, capitulo.id, nombreTema, setTema, seleccion, ayuda]);

  const est = redVista.estaciones;
  const radio = radioDe(redVista.escenario.criterio);
  const maxDemanda = useMemo(() => Math.max(...demanda.celdas.map((c) => c.extremos)) / demanda.dias_total, [demanda]);
  // Escala de energía fija en todos los escenarios para que las alturas se puedan comparar.
  const maxEnergia = useMemo(() => Math.max(0.001, ...est.map((e) => e.kwh_dia)), [est]);
  const viajeSel = seleccion?.tipo === "viaje" && sim ? sim.viajes[seleccion.k] : null;
  const rechazoSel = seleccion?.tipo === "rechazo" && sim ? sim.rechazos[seleccion.k] : null;
  const elegida = seleccion?.tipo === "estacion" ? est[seleccion.i] ?? null : null;

  const estacionesCalle = useMemo((): EstacionCalle[] => {
    if (!enCalle || !focoCalle) return [];
    const f3 = t55.datos?.ficha;
    const eje3 = t51.datos?.ficha.station_id === idFase3 ? t51.datos?.ficha.eje_grados : undefined;
    return cercanos(est, (s) => [s.lon, s.lat], [focoCalle.lon, focoCalle.lat], 900).map((s) => {
      const pos: [number, number] = [s.lon, s.lat];
      const solar = s.id === idFase3 && f3 ? { modulos: f3.modulos, inclinacion: f3.inclinacion, largo_m: f3.marquesina_m2 / 2.5 } : undefined;
      const eje = solar && eje3 !== undefined ? eje3 : edificios ? ejeDeCalle(pos, edificios.edificios) : 0;
      return { i: s.i, nombre: s.nombre, pos, anclajes: s.anclajes, patinetes: s.patinetes, eje, solar };
    });
  }, [enCalle, focoCalle, est, edificios, idFase3, t55.datos, t51.datos]);
  const focoMaqueta = estacionesCalle.find((s) => s.i === focoCalle?.i) ?? null;
  const puntosCalle = useMemo((): PuntoEstacion[] => est.map((s) => ({ i: s.i, nombre: s.nombre, pos: [s.lon, s.lat] })), [est]);

  const capasMapa = useMemo(() => {
    const lista: Layer[] = [...capasBase(base, tema)];
    const enJornada = capitulo.id === "jornada" || capitulo.id === "cierre";
    if (capitulo.id === "demanda") {
      lista.push(new H3HexagonLayer<CeldaDemanda>({
        id: "demanda", data: demanda.celdas, getHexagon: (c) => c.h3, extruded: true, coverage: 0.9,
        getElevation: (c) => (c.extremos / demanda.dias_total) * ALTURA_DEMANDA,
        getFillColor: (c) => rampa(tema.demanda, (c.extremos / demanda.dias_total / maxDemanda) ** 0.7, 235),
        material: MATERIAL, pickable: true, updateTriggers: { getFillColor: tema.nombre },
      }));
    }
    if (cerrada >= 0 && est[cerrada]) {
      // La estación cerrada: anillo de 300 m (los viajes que solo la tenían a ella se pierden) y rótulo.
      const s = est[cerrada];
      lista.push(new ScatterplotLayer<EstacionWeb>({
        id: "cierre-radio", data: [s], getPosition: (x) => [x.lon, x.lat], getRadius: radio || 300, radiusUnits: "meters",
        stroked: true, filled: true, getFillColor: conAlfa(RECHAZO[SIN_COBERTURA].color, cerradaAhora ? 40 : 12),
        getLineColor: conAlfa(RECHAZO[SIN_COBERTURA].color, cerradaAhora ? 230 : 110), lineWidthUnits: "pixels", getLineWidth: 2,
        parameters: ENCIMA, updateTriggers: { getFillColor: cerradaAhora, getLineColor: cerradaAhora },
      }));
      lista.push(new TextLayer<EstacionWeb>({
        id: "cierre-rotulo", data: [s], getPosition: (x) => [x.lon, x.lat, x.anclajes * ALTURA_ANCLAJE + 40],
        getText: () => (cerradaAhora ? "Cerrada" : `Cierra de ${hora(infoCierre!.inicio_s)} a ${hora(infoCierre!.fin_s)}`),
        getPixelOffset: [0, -14],
        getSize: 14, getColor: tema.monumento, outlineWidth: 4, outlineColor: tema.halo,
        fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif', fontWeight: 650,
        fontSettings: { sdf: true, fontSize: 64, buffer: 6 }, characterSet: "auto", billboard: true, parameters: ENCIMA,
        updateTriggers: { getText: cerradaAhora, getColor: tema.nombre },
      }));
    }
    if (capitulo.id === "red" || enJornada) {
      if (!enJornada && radio) {
        lista.push(new ScatterplotLayer<EstacionWeb>({
          id: "radios", data: est, getPosition: (s) => [s.lon, s.lat], getRadius: radio, radiusUnits: "meters",
          stroked: true, getFillColor: conAlfa(tema.estacion, 26), getLineColor: conAlfa(tema.estacion, 150),
          lineWidthUnits: "pixels", getLineWidth: 1, updateTriggers: { getFillColor: tema.nombre, getRadius: radio },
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
        enJornada ? tema.hueco : conAlfa(tema.estacion, 60), [enJornada, estado, tema.nombre, redVista.escenario.id]));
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
      // Estela de cada viaje: se dibuja hasta la posición actual y se desvanece en ESTELA_S.
      const conEstela = sim.viajes.filter((v) => v.t0 <= t && v.t1 >= t - ESTELA_S && v.o !== v.d);
      lista.push(new TripsLayer<ViajeReal>({
        id: "estelas", data: conEstela, getPath: (v) => [[est[v.o].lon, est[v.o].lat], [est[v.d].lon, est[v.d].lat]],
        getTimestamps: (v) => [v.t0, Math.max(v.t1, v.t0 + 1)], currentTime: t, trailLength: ESTELA_S, fadeTrail: true,
        getColor: conAlfa(tema.estacion, 200), widthMinPixels: 2.2, capRounded: true, jointRounded: true,
        parameters: ENCIMA, updateTriggers: { getColor: tema.nombre },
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
        material: MATERIAL, pickable: true, updateTriggers: { getFillColor: [tema.nombre, red.escenario.id], getElevation: red.escenario.id },
      }));
      const rotuladas = est.filter((s) => s.id === idFase3 || s.recarga === "elegida");
      const esFase3 = (s: EstacionWeb) => s.id === idFase3;
      lista.push(new TextLayer<EstacionWeb>({
        id: "energia-rotulos", data: rotuladas, getPosition: (s) => [s.lon, s.lat, (s.kwh_dia / maxEnergia) * ALTURA_ENERGIA + 60],
        getText: (s) => `${s.nombre} · ${esFase3(s) ? "estación de la fase 3" : "más energía, con sombra"}`,
        getTextAnchor: (s) => (esFase3(s) ? "end" : "start"),
        getPixelOffset: (s) => (esFase3(s) ? [-10, 0] : [10, 0]),
        getSize: 13, getColor: tema.monumento, outlineWidth: 4, outlineColor: tema.halo,
        fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif', fontWeight: 650,
        fontSettings: { sdf: true, fontSize: 64, buffer: 6 }, characterSet: "auto", billboard: true, parameters: ENCIMA,
        updateTriggers: { getColor: tema.nombre, getPosition: red.escenario.id, getText: idFase3 },
      }));
    }
    if (enCalle) {
      lista.push(...capasCalle({
        edificios, estaciones: estacionesCalle, todas: puntosCalle, foco: focoMaqueta, tema, radio: radio || 300,
      }));
    }
    if (elegida && !enCalle) {
      lista.push(new ScatterplotLayer<EstacionWeb>({
        id: "seleccion", data: [elegida], getPosition: (s) => [s.lon, s.lat], getRadius: 115, radiusUnits: "meters",
        radiusMinPixels: 12, filled: false, stroked: true, getLineColor: tema.monumento, lineWidthUnits: "pixels",
        getLineWidth: 2, parameters: ENCIMA, updateTriggers: { getLineColor: tema.nombre },
      }));
    }
    lista.push(capaEtiquetas(base.etiquetas, tema, vista.zoom));
    return lista;
  }, [base, tema, capitulo.id, idFase3, demanda, maxDemanda, est, radio, red.escenario.id, redVista.escenario.id, estado, sim, t,
      viajeSel, rechazoSel, maxEnergia, elegida, vista.zoom, cerrada, cerradaAhora, infoCierre, enCalle, edificios, estacionesCalle,
      focoMaqueta, puntosCalle]);

  const alPulsar = (info: PickingInfo) => {
    const id = info.layer?.id ?? "";
    const o = info.object;
    if (!o) return;
    if (id === "calle-maquetas" || id === "calle-todas") {
      const s = est[(o as { i: number }).i];
      if (s) setFocoId(s.id);
    } else if (id.startsWith("estaciones") || id === "energia") setSeleccion({ tipo: "estacion", i: (o as EstacionWeb).i });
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
    if (id.startsWith("calle-edificios")) {
      html = `<b>Edificio</b> · ${num((o as { h: number }).h, 0)} m de alto<br><span>OpenStreetMap</span>`;
    } else if (id === "calle-maquetas" || id === "calle-todas") {
      const s = est[(o as { i: number }).i];
      if (!s) return null;
      html = `<b>${s.nombre}</b> · ${lugarDe(s)}<br><span>${s.anclajes} anclajes · ${s.patinetes} patinetes al empezar el mes${s.id === focoCalle?.id ? "" : " · pulsa para ir a ella"}</span>`;
    } else if (id === "demanda") {
      const c = o as CeldaDemanda;
      html = `<b>${num(c.extremos / demanda.dias_total, 1)}</b> orígenes y destinos al día<br><span>${num(c.extremos)} en febrero</span>`;
    } else if (id.startsWith("estaciones") || id === "energia") {
      const s = o as EstacionWeb;
      const n = (capitulo.id === "jornada" || enCierre) && estado ? estado.porEstacion[s.i].length : s.patinetes;
      html = `<b>${s.nombre}</b> · ${lugarDe(s)}<br><span>${n} patinetes de ${s.anclajes} anclajes · ${num(s.kwh_dia * 1000)} Wh/día · pulsa para ver la ficha</span>`;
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
  const resumenDia = enCierre && infoCierre ? { fecha: infoCierre.fecha } : red.dias.find((d) => d.fecha === fecha);
  const solicitudesMes = red.dias.reduce((a, d) => a + d.solicitudes, 0);
  const fase3 = idFase3 ? est.find((s) => s.id === idFase3) ?? null : null;
  const regla = radio
    ? `una estación a menos de ${radio} m ${red.escenario.distancia === "pie" ? "andando por las calles" : "en línea recta"} de su origen y de su destino`
    : `un recorrido andando y en patinete menor que 2,5 veces el del viaje${red.escenario.distancia === "pie" ? " (lo andado, por las calles)" : ""}`;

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
        Columnas: el contorno son los anclajes de cada estación y el relleno, los patinetes al empezar el mes. Esta red acoge
        un viaje si tiene {regla}: cubre el {pc(escenario.pct_cubiertas, 1)} de las solicitudes y atiende el
        {" "}{pc(escenario.pct_atendidos, 1)}.
      </p>
    );
  } else if (capitulo.id === "jornada") {
    cuerpo = (
      <p>
        Las solicitudes reales del día, a su hora, con los {num(red.flota)} patinetes del escenario. Si hay patinete con
        batería en la salida y anclaje libre en la llegada, uno de los nuestros hace el viaje; si no, la solicitud se pierde y
        se marca en el mapa. Pulsa una estación para ver su foto y la batería de cada patinete, o un patinete en marcha para
        ver su viaje.
      </p>
    );
    cifras = estado && demandaDia ? [
      { valor: num(estado.unidades.length - estado.enViaje.length), nombre: "patinetes en estaciones" },
      { valor: num(estado.enViaje.length), nombre: "en viaje ahora" },
      { valor: `${num(demandaDia.atendidas)} / ${num(demandaDia.solicitudes)}`, nombre: `atendidas hasta las ${hora(t)}` },
      {
        valor: `${num(demandaDia.porTipo[SIN_PATINETE] + demandaDia.porTipo[SIN_ANCLAJE] + demandaDia.porTipo[SIN_BATERIA])} · ${num(demandaDia.porTipo[SIN_COBERTURA])}`,
        nombre: "perdidas por patinete, anclaje o batería · fuera de cobertura",
      },
    ] : [];
  } else if (capitulo.id === "energia") {
    cuerpo = (
      <p>
        Altura y color: energía que cargan al día los patinetes en cada estación (modelo de consumo A, en batería),
        {" "}{num(escenario.kwh_dia_bateria, 1)} kWh al día en toda la red, con
        {escenario.id === catalogo.por_defecto
          ? <> el diseño final: <b>{red.escenario.etiqueta_carga.toLowerCase()}</b>, por orden de llegada.</>
          : <> la política «{red.escenario.etiqueta_carga.toLowerCase()}».</>}
        {" "}La batería más baja al llegar es del
        {" "}{pc(escenario.soc_min_pct, 0)} y la reserva, del {pc(red.reserva_pct, 0)}.
        {fase3 && <> La estación de la fase 3, {fase3.nombre}, carga {num(fase3.kwh_dia, 2)} kWh al día en este escenario; abajo, su diseño y su balance hora a hora.</>}
      </p>
    );
  } else if (capitulo.id === "cierre") {
    const c = infoCierre?.redes[redCierre];
    const otra = infoCierre?.redes[redCierre === "habitual" ? "redundante" : "habitual"];
    cuerpo = infoCierre && c && otra ? (
      <>
        <p>
          <b>{fmtFecha(infoCierre.fecha)}, de {hora(infoCierre.inicio_s)} a {hora(infoCierre.fin_s)}.</b> Se cierra {c.estacion}: de las
          cinco estaciones de las que más viajes dependen en la punta de tarde, la que más viajes cuesta cerrar. Mismas solicitudes,
          patinetes y anclajes; el anillo marca sus {radio || 300} m.
        </p>
        <p>
          <b>{NOMBRE_RED_CIERRE[redCierre]}:</b> de {num(c.solicitudes_franja)} solicitudes en la franja se pierden {num(c.perdidos)}
          {c.recuperados > 0 && <> y se recuperan {num(c.recuperados)}</>}; solo {num(c.desviados)} se desvía a otra estación. En el mes
          cuesta {num(c.perdida_mes)} viajes, frente a {num(otra.perdida_mes)} en la {NOMBRE_RED_CIERRE[redCierre === "habitual" ? "redundante" : "habitual"].toLowerCase()}:
          {" "}casi nadie tiene otra estación a menos de {radio || 300} m.
        </p>
      </>
    ) : <p>{errorCierre ? `No se pudo cargar el cierre: ${errorCierre}` : "Cargando el cierre…"}</p>;
    cifras = c && estado && demandaDia ? [
      { valor: `${num(demandaDia.atendidas)} / ${num(demandaDia.solicitudes)}`, nombre: `atendidas hasta las ${hora(t)}` },
      { valor: num(demandaDia.porTipo[SIN_COBERTURA]), nombre: "sin estación al alcance hasta ahora" },
      { valor: num(casoCierre === "cierre" ? c.atendidos_mes_cierre : c.atendidos_mes_normal), nombre: "viajes atendidos en el mes" },
    ] : [];
  } else if (capitulo.id === "calle") {
    const f = focoCalle;
    const f3 = t55.datos?.ficha;
    const esFase3 = f && f.id === idFase3;
    cuerpo = (
      <>
        <p>
          Edificios de OpenStreetMap con su altura (la etiquetada, o plantas × 3 m, o la mediana del barrio) y cada estación a
          escala: marquesina de 2,5 m de alto, un anclaje cada 0,8 m y los patinetes con los que empieza el mes. El anillo marca
          los {radio || 300} m de acceso. La maqueta se dibuja en las estaciones a menos de 900 m de la elegida; las{" "}
          {num(est.length)} de la red se ven como puntos al alejar la cámara.
        </p>
        {f && (
          <p>
            <b>{f.nombre} · {f.direccion || f.via}.</b>{" "}
            {esFase3 && f3 ? (
              <>
                La estación de la fase 3: marquesina de {num(f3.marquesina_m2 / 2.5, 1)} m
                {t51.datos ? <> orientada a {num(t51.datos.ficha.eje_grados)}°</> : null}, {f3.modulos === 1 ? "un módulo" : `${f3.modulos} módulos`} de
                {" "}{num(f3.kwp * 1000)} W inclinado {f3.inclinacion}° hacia el sur y una batería de {num(f3.bateria_nominal_kwh)} kWh.
                {t51.datos && <> Los edificios le quitan el {pc(t51.datos.ficha.sombra_base_pct, 1)} del sol de febrero.</>}
              </>
            ) : (
              <>
                {f.parada?.m != null && <>A {num(f.parada.m)} m de la parada {f.parada.nombre} ({f.parada.modo}). </>}
                La marquesina se alinea con la fachada más cercana.
              </>
            )}
          </p>
        )}
        {errorCalle && <p className="mapa-nota">No se pudieron cargar los edificios: {errorCalle}</p>}
        {!edificios && !errorCalle && <p className="mapa-nota">Cargando los edificios…</p>}
      </>
    );
    cifras = f ? [
      { valor: num(f.anclajes), nombre: "anclajes" },
      { valor: num(f.patinetes), nombre: "patinetes al empezar" },
      { valor: f.parada?.m != null ? `${num(f.parada.m)} m` : "—", nombre: "a la parada más cercana" },
    ] : [];
  }

  const ficha = viajeSel ? (
    <FichaViaje v={viajeSel} red={redVista} t={t} cerrar={() => setSeleccion(null)} verEstacion={verEstacion} />
  ) : rechazoSel ? (
    <FichaRechazo r={rechazoSel} red={redVista} cerrar={() => setSeleccion(null)} verEstacion={verEstacion} />
  ) : elegida && sim && estado ? (
    <Ficha e={elegida} sim={sim} t={t} unidades={estado.porEstacion[elegida.i]}
      llegando={estado.enViaje.filter((x) => x.viaje?.destino === elegida.i)} reserva={red.reserva_pct}
      acercar={() => verEstacion(elegida.i)} verViaje={(k) => { verViaje(k); if (capitulo.id !== "jornada" && !enCierre) ir(2); }} />
  ) : null;

  const conEstrategia = CON_ESTRATEGIA.includes(capitulo.id);
  useEffect(() => {
    const superficie = document.querySelector(".mapa3d .deck-events-root");
    superficie?.setAttribute("role", "application");
    superficie?.setAttribute("aria-label", "Mapa 3D de Roma. Flechas para moverlo, + y − para acercar; Tab para seguir por el panel.");
  });
  return (
    <div className={`mapa3d tema-${nombreTema}${conPanel ? "" : " sin-panel"}${presentacion ? " presentacion" : ""}`} style={{ background: tema.fondo }}>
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
        <div className="mapa-aviso" role="alert" title={errorWebgl}>
          Este navegador no puede dibujar el mapa 3D (no tiene WebGL o lo tiene desactivado). Las mismas estaciones están en <a href="#/estaciones">la vista de estaciones</a>.
        </div>
      )}

      {!presentacion && (
        <div className="mapa-barra-superior" role="toolbar" aria-label="Mapa">
          {!conPanel && <a className="mapa-volver" href="#/" title="Volver a la web de resultados"><ArrowLeft size={14} /> Web</a>}
          <BotonBarra titulo={nombreTema === "oscuro" ? "Tema claro (T)" : "Tema oscuro (T)"} onClick={() => setTema(nombreTema === "oscuro" ? "claro" : "oscuro")}>
            {nombreTema === "oscuro" ? <Sun size={15} /> : <Moon size={15} />}
          </BotonBarra>
          <BotonBarra titulo={panelVisible ? "Ocultar el panel (H)" : "Mostrar el panel (H)"} onClick={() => setPanelVisible((p) => !p)}>
            {panelVisible ? <PanelLeftClose size={15} /> : <PanelLeftOpen size={15} />}
          </BotonBarra>
          <BotonBarra titulo="Volver a la vista del capítulo" onClick={() => setVista(vistaCapitulo(true))}><Crosshair size={15} /></BotonBarra>
          <BotonBarra titulo="Modo presentación (P)" onClick={() => setPresentacion(true)}><Presentation size={15} /></BotonBarra>
          <BotonBarra titulo="Cómo usar el mapa (?)" onClick={() => setAyuda(true)}><HelpCircle size={15} /></BotonBarra>
        </div>
      )}

      {conPanel && (
        <section className="mapa-panel" aria-label="Relato del mapa">
          <header className="mapa-marca">
            <div>
              <span>PIDS · Proyecto 3 · Roma, febrero de 2021</span>
              <b>Patinetes con estación de recarga</b>
            </div>
            <a className="mapa-marca-web" href="#/" title="Volver a la web de resultados"><ArrowLeft size={14} /> Web</a>
          </header>
          <nav className="mapa-capitulos" aria-label="Capítulos" style={{ gridTemplateColumns: `repeat(${CAPITULOS.length}, 1fr)` }}>
            {CAPITULOS.map((c, i) => (
              <a key={c.id} href={`#/mapa/${c.id}`} aria-current={i === indice ? "step" : undefined}
                data-hecho={i < indice ? "" : undefined} title={c.titulo}>
                <i aria-hidden />
                <span>{i + 1}</span>
                <small>{c.corto}</small>
              </a>
            ))}
          </nav>
          <div className="mapa-capitulo" key={capitulo.id}>
            <div className="mapa-paso">Capítulo {indice + 1} de {CAPITULOS.length} · {capitulo.corto}</div>
            <h1>{capitulo.titulo}</h1>
            {conEstrategia && (
              <div className="escenario-actual" aria-live="polite">
                <span>Escenario</span>
                <b>{nombreEscenario(escenario)}</b>
                {cargandoRed && <i className="cargando" aria-label="Cargando" />}
              </div>
            )}
            <div className="mapa-cuerpo">{cuerpo}</div>
            {capitulo.id === "red" && <Indicadores actual={escenario} referencia={referencia} lista={INDICADORES_RED} />}
            {capitulo.id === "energia" && <Indicadores actual={escenario} referencia={referencia} lista={INDICADORES_ENERGIA} />}
            {conEstrategia && (
              <PanelEstrategia catalogo={catalogo} actual={escenario} elegir={elegirEscenario} compacto={capitulo.id === "jornada"} />
            )}
            {(capitulo.id === "jornada" || capitulo.id === "energia") && (
              <div className="mapa-control">
                <label className="mapa-control-titulo" htmlFor="mapa-dia">Día de febrero de 2021</label>
                <select id="mapa-dia" className="mapa-select" value={fecha} onChange={(e) => { setFecha(e.target.value); setSeleccion(null); }}>
                  {red.dias.map((d) => (
                    <option key={d.fecha} value={d.fecha}>{fmtFecha(d.fecha)} · {num(d.viajes)} de {num(d.solicitudes)} viajes</option>
                  ))}
                </select>
              </div>
            )}
            {capitulo.id === "energia" && <FichaFase3 fecha={fecha} t={t} irA={setT} />}
            {cifras.length > 0 && (
              <div className={`mapa-cifras de-${cifras.length}`}>
                {cifras.map((c) => (
                  <div key={c.nombre}>
                    <div className="valor">{c.valor}</div>
                    <div className="nombre">{c.nombre}</div>
                  </div>
                ))}
              </div>
            )}
            {enCalle && (
              <div className="mapa-control">
                <label className="mapa-control-titulo" htmlFor="calle-estacion">Estación</label>
                <select id="calle-estacion" className="mapa-select" value={focoCalle?.id ?? ""} onChange={(e) => setFocoId(e.target.value)}>
                  {[...est].sort((a, b) => a.nombre.localeCompare(b.nombre)).map((s) => (
                    <option key={s.id} value={s.id}>{s.nombre} · {s.direccion || s.via}{s.id === idFase3 ? " · fase 3" : ""}</option>
                  ))}
                </select>
                {idFase3 && focoCalle?.id !== idFase3 && (
                  <button type="button" className="boton-texto mapa-boton-linea" onClick={() => setFocoId(idFase3)}>
                    Ir a la estación de la fase 3
                  </button>
                )}
                <p className="mapa-nota">Arrastra con el botón derecho (o Ctrl) para girar la cámara; pulsa otra estación para ir a ella.</p>
              </div>
            )}
            {enCierre && infoCierre && (
              <>
                <div className="mapa-control">
                  <div className="mapa-control-titulo" id="cierre-red">Red (mismos patinetes y anclajes)</div>
                  <div className="mapa-segmentado" role="group" aria-labelledby="cierre-red">
                    {(["habitual", "redundante"] as const).map((r) => (
                      <button key={r} type="button" aria-pressed={redCierre === r} onClick={() => { setRedCierre(r); setSeleccion(null); }}>
                        {NOMBRE_RED_CIERRE[r]}<small>pierde {num(infoCierre.redes[r].perdida_mes)} en el mes</small>
                      </button>
                    ))}
                  </div>
                </div>
                <div className="mapa-control">
                  <div className="mapa-control-titulo" id="cierre-caso">Estación</div>
                  <div className="mapa-segmentado" role="group" aria-labelledby="cierre-caso">
                    {(["normal", "cierre"] as const).map((k) => (
                      <button key={k} type="button" aria-pressed={casoCierre === k} onClick={() => { setCasoCierre(k); setSeleccion(null); }}>
                        {k === "normal" ? "Abierta" : "Cerrada"}<small>{k === "normal" ? "operación normal" : `${hora(infoCierre.inicio_s)}–${hora(infoCierre.fin_s)}`}</small>
                      </button>
                    ))}
                  </div>
                </div>
                <button type="button" className="boton-texto" onClick={() => { setT(infoCierre.inicio_s); setJugando(true); }}>
                  Ir al cierre ({hora(infoCierre.inicio_s)})
                </button>
              </>
            )}
            {(capitulo.id === "jornada" || enCierre) && demandaDia && (
              <div className="est est-en-mapa"><GraficoHoras demanda={demandaDia} t={t} irA={(h) => setT(h * 3600)} /></div>
            )}
          </div>
          <div className="mapa-navegacion">
            <button type="button" onClick={() => ir(indice - 1)} disabled={indice === 0}>← Anterior</button>
            <span className="mapa-atajos">← → para avanzar · ? ayuda</span>
            <button type="button" onClick={() => ir(indice + 1)} disabled={indice === CAPITULOS.length - 1}>Siguiente →</button>
          </div>
        </section>
      )}

      {presentacion && (
        <div className="mapa-presentacion">
          <div className="mapa-paso">{indice + 1} / {CAPITULOS.length} · {capitulo.corto}</div>
          <h1>{capitulo.titulo}</h1>
          {conEstrategia && <div className="escenario-actual"><span>Escenario</span><b>{nombreEscenario(escenario)}</b></div>}
          {capitulo.id === "red" && <Indicadores actual={escenario} referencia={referencia} lista={INDICADORES_RED} />}
          {capitulo.id === "energia" && <Indicadores actual={escenario} referencia={referencia} lista={INDICADORES_ENERGIA} />}
          <div className="mapa-atajos">← → capítulo · P o Esc para salir</div>
        </div>
      )}

      {(capitulo.id === "jornada" || capitulo.id === "energia" || enCierre) && (
        <div className="mapa-reloj">
          <button type="button" className="boton-reproducir" onClick={() => setJugando((j) => !j)}
            aria-label={jugando ? "Pausar" : "Reproducir"} title="Barra espaciadora">
            {jugando ? <Pause size={16} fill="currentColor" /> : <Play size={16} fill="currentColor" />}
          </button>
          <div className="mapa-hora">
            <b>{hora(t)}</b>
            <span>{resumenDia ? fmtFecha(resumenDia.fecha) : ""}</span>
          </div>
          <div className="reloj-pista">
            {demandaDia && <HistogramaDia demanda={demandaDia} t={t} />}
            <input type="range" min={0} max={86340} step={60} value={Math.floor(t)} onChange={(e) => setT(Number(e.target.value))}
              aria-label="Hora del día" />
          </div>
          <div className="mapa-velocidad" role="group" aria-label="Velocidad">
            {VELOCIDADES.map((v) => (
              <button key={v.valor} type="button" aria-pressed={velocidad === v.valor} title={v.detalle} onClick={() => setVelocidad(v.valor)}>
                {v.nombre}
              </button>
            ))}
          </div>
        </div>
      )}

      {!presentacion && <Leyenda capitulo={capitulo.id} tema={tema} maxDemanda={maxDemanda} maxEnergia={maxEnergia} radio={radio} />}

      {ficha && (
        <aside className="ficha ficha-estacion" aria-label="Ficha">
          <button type="button" className="boton-icono ficha-cerrar" onClick={() => setSeleccion(null)} aria-label="Cerrar ficha">×</button>
          {elegida && (
            <button type="button" className="mapa-boton-calle" onClick={() => { setFocoId(elegida.id); setSeleccion(null); ir(CAPITULOS.length - 1); }}>
              <Building2 size={15} /> Ver {elegida.nombre} a pie de calle
            </button>
          )}
          <div className="est est-en-mapa">{ficha}</div>
        </aside>
      )}

      {!presentacion && (
        <div className="mapa-atribucion">
          {base.atribucion.split(" (")[0]} · Helbiz, Roma, febrero de 2021 · Fotos: Wikimedia Commons · Calles a pie: OpenStreetMap
          {enCalle && " · Edificios y árboles: OpenStreetMap"}
        </div>
      )}
      <Ayuda abierta={ayuda} cambiar={setAyuda} />
    </div>
  );
}

function BotonBarra({ titulo, onClick, children }: { titulo: string; onClick: () => void; children: ReactNode }) {
  return (
    <Tooltip.Root>
      <Tooltip.Trigger asChild>
        <button type="button" className="boton-texto boton-icono-barra" onClick={onClick} aria-label={titulo}>{children}</button>
      </Tooltip.Trigger>
      <Tooltip.Portal container={document.querySelector<HTMLElement>(".mapa3d") ?? undefined}>
        <Tooltip.Content className="pista" side="bottom" sideOffset={6} collisionPadding={12}>{titulo}</Tooltip.Content>
      </Tooltip.Portal>
    </Tooltip.Root>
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
      parameters: { depthWriteEnabled: false }, updateTriggers: { getFillColor: disparadores, getElevation: disparadores },
    }),
  ];
}

// Solicitudes por hora detrás de la barra de tiempo: atendidas abajo y perdidas encima.
function HistogramaDia({ demanda, t }: { demanda: DemandaDia; t: number }) {
  const total = (h: DemandaDia["horas"][number]) => h.atendidas + h.porTipo.reduce((a, b) => a + b, 0);
  const max = Math.max(1, ...demanda.horas.map(total));
  const actual = Math.floor(t / 3600);
  return (
    <div className="reloj-histograma" aria-hidden>
      {demanda.horas.map((h, i) => {
        const perdidas = total(h) - h.atendidas;
        return (
          <span key={i} data-pasada={i <= actual ? "" : undefined}>
            <i className="perdidas" style={{ height: `${(100 * perdidas) / max}%` }} />
            <i className="atendidas" style={{ height: `${(100 * h.atendidas) / max}%` }} />
          </span>
        );
      })}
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
      {(capitulo === "jornada" || capitulo === "cierre") && (
        <>
          <div className="fila">{muestra(css(tema.normal), "barra")} Con patinetes y anclajes libres</div>
          <div className="fila">{muestra(css(tema.vacia), "barra")} Vacía · {muestra(css(tema.llena), "barra")} Llena</div>
          <div className="fila">{muestra(css(tema.estacion), "punto")} Patinete en viaje, con la estela de los últimos 15 min</div>
          {[SIN_PATINETE, SIN_ANCLAJE, SIN_BATERIA, SIN_COBERTURA].map((k) => (
            <div className="fila" key={k}>{muestra(css(RECHAZO[k].color), "anillo")} {RECHAZO[k].nombre} (últimos 20 min)</div>
          ))}
        </>
      )}
      {capitulo === "energia" && degradado(tema.energia, "Energía que cargan sus patinetes (kWh/día, en batería)", num(maxEnergia, 2))}
      {capitulo === "calle" && (
        <>
          <div className="fila">{muestra(css(tema.estacion), "barra")} Anclaje (uno cada 0,8 m)</div>
          <div className="fila">{muestra("#46ff8c", "punto")} Piloto: anclaje con patinete cargando</div>
          <div className="fila">{muestra("#ebf5ff", "anillo")} Piloto: anclaje libre</div>
          <div className="fila">{muestra(tema.nombre === "oscuro" ? "#ebebe6" : "#222", "linea")} Patinete aparcado</div>
          <div className="fila">{muestra("#264280", "barra")} Módulo solar (solo la estación de la fase 3)</div>
          <div className="fila">{muestra(css(tema.estacion), "anillo")} {radio || 300} m de acceso</div>
          <div className="fila">{muestra(css(tema.estacion), "punto")} Estación de la red (pulsa para ir a ella)</div>
        </>
      )}
    </div>
  );
}
