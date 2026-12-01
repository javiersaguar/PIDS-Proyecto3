import { WebMercatorViewport, type Layer, type MapViewState } from "@deck.gl/core";
import { LineLayer, ScatterplotLayer } from "@deck.gl/layers";
import DeckGL from "@deck.gl/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { num } from "../formato";
import { fondoLocalizacion, rotulosLocalizacion } from "../localizacion/capas";
import { cargarBaseRoma, type Base } from "../mapa/datos";
import { TEMAS, conAlfa, css, type RGBA } from "../mapa/tema";
import "./estaciones.css";
import {
  LLEGADA, REBALANCEO, SALIDA, Simulacion, cargarDia, cargarRed, hora, idPatinete,
  type DiaWeb, type EstacionWeb, type RedWeb, type Unidad,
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
function lugarDe(x: EstacionWeb): string {
  return x.direccion || x.via || (x.parada?.nombre ? `junto a la parada ${x.parada.nombre}` : `${x.lat.toFixed(5)}, ${x.lon.toFixed(5)}`);
}

export default function VistaEstaciones() {
  const [red, setRed] = useState<RedWeb | null>(null);
  const [base, setBase] = useState<Base | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fecha, setFecha] = useState<string>("");
  const [dia, setDia] = useState<DiaWeb | null>(null);
  const [t, setT] = useState(8 * 3600);
  const [jugando, setJugando] = useState(false);
  const [velocidad, setVelocidad] = useState(300);
  const [elegida, setElegida] = useState<number | null>(null);
  const [vista, setVista] = useState(ROMA);
  const contenedor = useRef<HTMLDivElement>(null);

  useEffect(() => {
    cargarRed().then((r) => {
      setRed(r);
      setFecha(r.dias.find((d) => d.fecha === "2021-02-11")?.fecha ?? r.dias[0].fecha);
    }).catch((e) => setError(String(e)));
    cargarBaseRoma().then(setBase).catch(() => setBase(null));
  }, []);

  useEffect(() => {
    if (!fecha) return;
    let activo = true;
    setDia(null);
    cargarDia(fecha).then((d) => activo && setDia(d)).catch((e) => setError(String(e)));
    return () => { activo = false; };
  }, [fecha]);

  // Reloj de la simulación: avanza `velocidad` segundos simulados por segundo real.
  useEffect(() => {
    if (!jugando) return;
    let previo = performance.now();
    let id = 0;
    const paso = (ahora: number) => {
      const dt = (ahora - previo) / 1000;
      previo = ahora;
      setT((x) => {
        const y = x + dt * velocidad;
        if (y >= 86399) {
          setJugando(false);
          return 86399;
        }
        return y;
      });
      id = requestAnimationFrame(paso);
    };
    id = requestAnimationFrame(paso);
    return () => cancelAnimationFrame(id);
  }, [jugando, velocidad]);

  const sim = useMemo(() => (dia && red ? new Simulacion(dia, red) : null), [dia, red]);
  const estado = useMemo(() => sim?.estado(t) ?? null, [sim, t]);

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
  useEffect(encuadrar, [red, base]);

  const elegir = (i: number | null, acercar = false) => {
    setElegida(i);
    if (i !== null && acercar && red) {
      const e = red.estaciones[i];
      setVista((v) => ({ ...v, longitude: e.lon, latitude: e.lat, zoom: Math.max(v.zoom, 16) }));
    }
  };

  const capas = useMemo(() => {
    if (!red || !base) return [];
    const detalle = vista.zoom >= 14;
    const lista: Layer[] = [...fondoLocalizacion(base, TEMA, detalle)];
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
      const moviles = estado.enViaje.filter((x) => x.viaje && x.viaje.origen >= 0 && x.viaje.destino >= 0);
      lista.push(new ScatterplotLayer<Unidad>({
        id: "est-viajes", data: moviles, radiusUnits: "pixels", getRadius: 3.2,
        getPosition: (x) => {
          const v = x.viaje!;
          const a = est[v.origen], b = est[v.destino];
          const f = v.t1 > v.t0 ? Math.min(1, Math.max(0, (t - v.t0) / (v.t1 - v.t0))) : 1;
          return [a.lon + (b.lon - a.lon) * f, a.lat + (b.lat - a.lat) * f];
        },
        getFillColor: COLOR_VIAJE, stroked: true, getLineColor: [255, 255, 255, 220], lineWidthUnits: "pixels", getLineWidth: 1,
        updateTriggers: { getPosition: [t] },
      }));
    }
    lista.push(rotulosLocalizacion(base, TEMA, vista.zoom >= 12.9));
    return lista;
  }, [red, base, vista.zoom, elegida, estado, sim, t]);

  if (error) return <p className="est-aviso">No se han podido cargar los datos de las estaciones ({error}).</p>;
  if (!red) return <p className="est-aviso">Cargando estaciones…</p>;

  const resumenDia = red.dias.find((d) => d.fecha === fecha);
  const e = elegida !== null ? red.estaciones[elegida] : null;
  const anclados = estado ? estado.unidades.length - estado.enViaje.length : red.flota;
  const enCurso = estado?.enViaje.length ?? 0;
  const zoom = (d: number) => setVista((v) => ({ ...v, zoom: Math.max(10, Math.min(19, v.zoom + d)) }));

  return (
    <div className="est">
      <header className="est-cabecera">
        <h1>Estaciones de la red</h1>
        <p>
          Las {red.estaciones.length} estaciones de la red elegida, ya movidas a espacio público y acercadas a
          paradas de transporte. Pulsa una para ver su dirección, una foto de la zona y los patinetes que tiene.
          La simulación reproduce cada día de febrero de 2021 con los {num(red.flota)} patinetes: qué unidad
          está en cada estación, cuánta batería le queda y cómo cambia con cada viaje.
        </p>
      </header>

      <section className="est-controles" aria-label="Simulación">
        <label>
          Día
          <select value={fecha} onChange={(ev) => setFecha(ev.target.value)}>
            {red.dias.map((d) => (
              <option key={d.fecha} value={d.fecha}>{fmtFecha(d.fecha)} · {num(d.viajes)} viajes</option>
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
            onChange={(ev) => setT(Number(ev.target.value))} />
          <div className="est-marcas" aria-hidden="true">
            {[0, 3, 6, 9, 12, 15, 18, 21, 24].map((h) => <span key={h}>{String(h).padStart(2, "0")}</span>)}
          </div>
        </div>
      </section>

      <div className="est-cifras">
        <div><strong>{num(anclados)}</strong> patinetes en estaciones</div>
        <div><strong>{num(enCurso)}</strong> en viaje ahora</div>
        <div><strong>{num(resumenDia?.viajes ?? 0)}</strong> viajes atendidos ese día</div>
        <div><strong>{num(resumenDia?.rebalanceos ?? 0)}</strong> rebalanceados a las 04:00</div>
      </div>

      <div className="est-explorador">
        <div>
          <div ref={contenedor} className="est-mapa" role="region" aria-label="Mapa de estaciones">
            {base ? (
              <DeckGL
                viewState={vista}
                controller={{ scrollZoom: false, dragRotate: false, touchRotate: false, keyboard: false }}
                onViewStateChange={({ viewState }) => setVista(viewState as MapViewState)}
                layers={capas}
                onClick={(i) => {
                  if (i.layer?.id === "est-puntos" && i.object) elegir((i.object as EstacionWeb).i);
                }}
                getTooltip={(i) => {
                  if (i.layer?.id !== "est-puntos" || !i.object) return null;
                  const x = i.object as EstacionWeb;
                  const n = estado?.porEstacion[x.i].length ?? x.patinetes;
                  return { text: `${x.nombre} · ${lugarDe(x)}\n${n} de ${x.anclajes} anclajes ocupados` };
                }}
                getCursor={({ isDragging, isHovering }) => (isDragging ? "grabbing" : isHovering ? "pointer" : "grab")}
              />
            ) : (
              <p className="est-aviso">Cargando cartografía de Roma…</p>
            )}
            <div className="est-zoom">
              <button type="button" aria-label="Ampliar mapa" onClick={() => zoom(1)}>+</button>
              <button type="button" aria-label="Reducir mapa" onClick={() => zoom(-1)}>−</button>
              <button type="button" onClick={encuadrar}>Vista general</button>
            </div>
            <a className="est-atribucion" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">
              © OpenStreetMap contributors
            </a>
          </div>
          <ul className="est-leyenda">
            <li><i style={{ background: css(TEMA.normal) }} /> Con patinetes y anclajes libres</li>
            <li><i style={{ background: css(TEMA.vacia) }} /> Vacía</li>
            <li><i style={{ background: css(TEMA.llena) }} /> Llena</li>
            <li><i style={{ background: css(COLOR_VIAJE) }} className="est-leyenda-viaje" /> Patinete en viaje (en línea recta)</li>
            <li><i className="est-leyenda-original" /> Posición antes del ajuste</li>
          </ul>
        </div>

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
          {e && sim && estado ? (
            <Ficha e={e} sim={sim} t={t} unidades={estado.porEstacion[e.i]} llegando={estado.enViaje.filter((x) => x.viaje?.destino === e.i)}
              reserva={red.reserva_pct} acercar={() => elegir(e.i, true)} />
          ) : (
            <p className="est-nota">Pulsa una estación del mapa o elígela en la lista.</p>
          )}
        </aside>
      </div>

      <p className="est-fuentes">
        Direcciones: {red.fuentes.direcciones}. Fotos: {red.fuentes.fotos}; son fotos geolocalizadas cerca del
        punto, no del emplazamiento exacto. Paradas: {red.fuentes.paradas}. Simulación: inventario de T32 con la
        flota de T34 y el modelo de consumo {red.modelo_consumo.toUpperCase()} (T45); la batería se recarga de forma
        lineal en el anclaje ({num(red.bateria_wh)} Wh en {num(red.horas_recarga)} h).
      </p>
    </div>
  );
}

type FichaProps = {
  e: EstacionWeb;
  sim: Simulacion;
  t: number;
  unidades: Unidad[];
  llegando: Unidad[];
  reserva: number;
  acercar: () => void;
};

function Ficha({ e, sim, t, unidades, llegando, reserva, acercar }: FichaProps) {
  const lista = [...unidades].sort((a, b) => sim.nivel(b, t) - sim.nivel(a, t) || a.u - b.u);
  const historial = sim.historial(e.i, t);
  const libres = e.anclajes - unidades.length;
  const streetView = `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${e.lat},${e.lon}`;
  const osm = `https://www.openstreetmap.org/?mlat=${e.lat}&mlon=${e.lon}#map=19/${e.lat}/${e.lon}`;
  return (
    <div className="est-ficha">
      <h2>{e.nombre}</h2>
      <p className="est-direccion">
        {e.direccion ? <>{e.direccion}{e.codigo_postal ? `, ${e.codigo_postal}` : ""} Roma</> : <>{lugarDe(e)}, Roma</>}
        {e.direccion && e.direccion_m !== null && e.direccion_m > 25 && <span> (portal a {num(e.direccion_m)} m)</span>}
      </p>
      <p className="est-coordenadas">
        {e.lat.toFixed(6)}, {e.lon.toFixed(6)}
        <button type="button" onClick={acercar}>Acercar</button>
      </p>

      {e.foto ? (
        <figure className="est-foto">
          <a href={e.foto.pagina} target="_blank" rel="noopener noreferrer">
            <img src={e.foto.url} alt={`Foto de la zona: ${e.foto.titulo}`} loading="lazy" />
          </a>
          <figcaption>
            {e.foto.autor || "Autor en Commons"} · {e.foto.licencia || "ver licencia"} · a {num(e.foto.m ?? 0)} m del punto
          </figcaption>
        </figure>
      ) : (
        <p className="est-nota">No hay fotos geolocalizadas en Commons a menos de 150 m.</p>
      )}
      <p className="est-enlaces">
        <a href={streetView} target="_blank" rel="noopener noreferrer">Ver en Street View</a>
        <a href={osm} target="_blank" rel="noopener noreferrer">Ver en OpenStreetMap</a>
      </p>

      <dl className="est-datos">
        <dt>Patinetes ahora</dt><dd><strong>{unidades.length}</strong> de {e.anclajes} anclajes ({libres} libres)</dd>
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
                  <td>{pct >= 99.95 ? "Cargada" : `Cargando desde ${x.desde < 0 ? "el día anterior" : hora(x.desde)}`}</td>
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
              <li key={x.u}>{idPatinete(x.u)} llega a las {hora(x.viaje!.t1)} con {sim.pct({ ...x }, x.viaje!.t1).toFixed(0)} %</li>
            ))}
          </ul>
        </>
      )}

      <h3>Últimos movimientos</h3>
      {historial.length ? (
        <ul className="est-lista">
          {historial.map((h, k) => (
            <li key={k}><span>{hora(h.t)}</span> {TIPOS[h.tipo]} {idPatinete(h.u)}</li>
          ))}
        </ul>
      ) : (
        <p className="est-nota">Sin movimientos todavía este día.</p>
      )}
    </div>
  );
}
