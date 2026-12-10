// Controles de estrategia del mapa 3D (T97): criterio de acogida, objetivo de la red, forma de
// medir el acceso, política de carga y flota. Cada combinación es un escenario simulado por
// movilidad/estaciones_web.py; las que no se han simulado aparecen desactivadas.
import NumberFlow from "@number-flow/react";
import * as Dialog from "@radix-ui/react-dialog";
import * as ToggleGroup from "@radix-ui/react-toggle-group";
import * as Tooltip from "@radix-ui/react-tooltip";
import { ArrowDown, ArrowUp, Info, X } from "lucide-react";
import { useLayoutEffect, useState, type PointerEvent, type ReactNode } from "react";
import { num } from "../formato";
import type { Catalogo, Distancia, Escenario, Objetivo, Politica } from "../estaciones/simulacion";

export type Eleccion = { criterio: string; objetivo: Exclude<Objetivo, "referencia">; distancia: Distancia; carga: Politica; flota: number | null };

export const CRITERIOS = [
  { id: "r300", corto: "300 m", largo: "Estación a menos de 300 m de origen y destino (referencia)" },
  { id: "r400", corto: "400 m", largo: "Estación a menos de 400 m de origen y destino" },
  { id: "r500", corto: "500 m", largo: "Estación a menos de 500 m de origen y destino" },
  { id: "x25", corto: "×2,5", largo: "Andar + patinete + andar menor que 2,5 veces el trayecto observado" },
];
const OBJETIVOS = [
  { id: "ahorrar", corto: "Ahorrar", largo: "Red rediseñada para el mismo 84 % de viajes cubiertos con menos estaciones" },
  { id: "acoger", corto: "Acoger más", largo: "Las 128 estaciones actuales, redimensionadas para aceptar más viajes" },
] as const;
const DISTANCIAS = [
  { id: "recta", corto: "En recta", largo: "Distancia en línea recta, como en el diseño" },
  { id: "pie", corto: "A pie", largo: "Distancia andando por las calles de Roma (OpenStreetMap)" },
] as const;
// Carga del diseño final (T105-T106, T113): un cargador por estación, por orden de llegada.
export const CARGA_DISENO: Politica = "compartido";
const CARGAS: { id: Politica; corto: string; largo: string }[] = [
  { id: "compartido", corto: "1 por estación", largo: "Un cargador compartido por estación, por orden de llegada (diseño); en las redes con pocas estaciones grandes, uno más donde se perderían viajes" },
  { id: "anclaje", corto: "1 por anclaje", largo: "Un cargador en cada anclaje: carga en cuanto llega" },
  { id: "c2", corto: "1 de cada 2", largo: "Un cargador cada 2 anclajes, compartido por orden de llegada" },
  { id: "c4", corto: "1 de cada 4", largo: "Un cargador cada 4 anclajes, compartido por orden de llegada" },
  { id: "umbral", corto: "Solo < 80 %", largo: "Solo se enchufan los patinetes que llegan por debajo del 80 %" },
  { id: "sol", corto: "Solo con sol", largo: "Solo carga con el sol a más de 10° (la regla de T50)" },
];
const FLOTAS = [null, 350, 300];
// Los elementos flotantes se montan dentro del mapa para heredar sus variables de tema.
const contenedor = () => (typeof document === "undefined" ? undefined : document.querySelector<HTMLElement>(".mapa3d") ?? undefined);

export function idDe(e: Eleccion): string {
  const red = e.criterio === "r300" ? "r300" : e.objetivo === "ahorrar" ? e.criterio : `${e.criterio}-acoger`;
  return `${red}-${e.distancia}${e.carga !== "anclaje" ? `-${e.carga}` : ""}${e.flota ? `-f${e.flota}` : ""}`;
}

export function eleccionDe(x: Escenario): Eleccion {
  return {
    criterio: x.criterio, objetivo: x.objetivo === "acoger" ? "acoger" : "ahorrar", distancia: x.distancia,
    carga: x.carga, flota: x.variante_flota,
  };
}

/**
 * La elección con un cambio. Si el cambio no es de carga ni de flota, se prefiere la carga del
 * diseño; si no se ha simulado, se quitan primero la flota y la carga y luego la distancia.
 */
function ajustar(catalogo: Catalogo, base: Eleccion, cambio: Partial<Eleccion>): Eleccion | null {
  const ids = new Set(catalogo.escenarios.map((x) => x.id));
  const conDiseno: Eleccion[] = "carga" in cambio || "flota" in cambio ? [] : [{ ...base, carga: CARGA_DISENO, flota: null, ...cambio }];
  const intentos: Eleccion[] = [
    ...conDiseno,
    { ...base, ...cambio },
    { ...base, carga: CARGA_DISENO, flota: null, ...cambio },
    { ...base, carga: CARGA_DISENO, flota: null, distancia: "recta", ...cambio },
  ];
  return intentos.find((e) => ids.has(idDe(e))) ?? null;
}

export const etiquetaCriterio = (c: string) => CRITERIOS.find((x) => x.id === c)?.corto ?? c;

const NOMBRE_CARGA: Record<Politica, string> = {
  compartido: "cargador compartido", anclaje: "cargador en cada anclaje", c2: "1 cargador de 2", c4: "1 cargador de 4",
  umbral: "carga < 80 %", sol: "carga con sol",
};

export function nombreEscenario(x: Escenario): string {
  const partes = [etiquetaCriterio(x.criterio)];
  if (x.objetivo !== "referencia") partes.push(x.objetivo === "ahorrar" ? "ahorrar" : "acoger más");
  partes.push(x.distancia === "pie" ? "a pie" : "en recta");
  partes.push(NOMBRE_CARGA[x.carga] ?? x.carga);
  if (x.variante_flota) partes.push(`${x.variante_flota} patinetes`);
  return partes.join(" · ");
}

function Grupo<T extends string>({ titulo, ayuda, valor, opciones, elegir, desactivado, columnas }: {
  titulo: string; ayuda?: ReactNode; valor: T;
  opciones: { id: T; corto: string; largo?: string; posible: boolean }[];
  elegir: (v: T) => void; desactivado?: string;
  // Con muchas opciones, en filas de este número de columnas en vez de una sola fila.
  columnas?: number;
}) {
  return (
    <div className="estrategia-grupo" data-desactivado={desactivado ? "" : undefined}>
      <div className="estrategia-titulo">
        {titulo}
        {ayuda && <Pista texto={ayuda} etiqueta={`Qué significa «${titulo}»`}><Info size={12} aria-hidden /></Pista>}
      </div>
      <ToggleGroup.Root type="single" className="estrategia-opciones" value={valor} aria-label={titulo}
        style={columnas ? { gridAutoFlow: "row", gridTemplateColumns: `repeat(${columnas}, minmax(0, 1fr))` } : undefined}
        onValueChange={(v) => v && elegir(v as T)} disabled={!!desactivado}>
        {opciones.map((o) => (
          <ToggleGroup.Item key={o.id} value={o.id} disabled={!o.posible} title={o.largo} aria-label={o.corto}>{o.corto}</ToggleGroup.Item>
        ))}
      </ToggleGroup.Root>
      {desactivado?.trim() && <div className="estrategia-nota">{desactivado}</div>}
    </div>
  );
}

export function Pista({ texto, etiqueta, children }: { texto: ReactNode; etiqueta?: string; children: ReactNode }) {
  return (
    <Tooltip.Root delayDuration={250}>
      <Tooltip.Trigger asChild><button type="button" className="pista-boton" aria-label={etiqueta}>{children}</button></Tooltip.Trigger>
      <Tooltip.Portal container={contenedor()}>
        <Tooltip.Content className="pista" side="top" sideOffset={6} collisionPadding={12}>{texto}</Tooltip.Content>
      </Tooltip.Portal>
    </Tooltip.Root>
  );
}

export function PanelEstrategia({ catalogo, actual, elegir, compacto = false }: {
  catalogo: Catalogo; actual: Escenario; elegir: (id: string) => void; compacto?: boolean;
}) {
  const e = eleccionDe(actual);
  const ir = (cambio: Partial<Eleccion>) => {
    const nueva = ajustar(catalogo, e, cambio);
    if (nueva) elegir(idDe(nueva));
  };
  const posible = (cambio: Partial<Eleccion>) => ajustar(catalogo, e, cambio) !== null;
  const variantes = e.criterio === "r300" && e.distancia === "recta";
  // Todas las flotas se simulan con la carga del diseño.
  const flotaElegida = (f: number | null): Partial<Eleccion> => ({ flota: f, carga: CARGA_DISENO });
  return (
    <div className={`estrategia${compacto ? " compacto" : ""}`}>
      <Grupo titulo="Criterio de acogida" valor={e.criterio} elegir={(criterio) => ir({ criterio })}
        ayuda="Cuándo una solicitud tiene estación: a menos de 300, 400 o 500 m de sus dos extremos, o si el recorrido andando y en patinete es menor que 2,5 veces el del viaje."
        opciones={CRITERIOS.map((c) => ({ ...c, posible: posible({ criterio: c.id }) }))} />
      <Grupo titulo="Objetivo de la red" valor={e.objetivo} elegir={(objetivo) => ir({ objetivo })}
        desactivado={e.criterio === "r300" ? "La referencia de 300 m es la red de 128 estaciones." : undefined}
        ayuda="Al relajar la regla se puede ahorrar (menos estaciones para el mismo 84 % de viajes) o acoger más viajes con las 128 estaciones de ahora."
        opciones={OBJETIVOS.map((o) => ({ ...o, posible: posible({ objetivo: o.id }) }))} />
      <Grupo titulo="Distancia de acceso" valor={e.distancia} elegir={(distancia) => ir({ distancia })}
        ayuda="La red se diseñó con distancias en línea recta. «A pie» aplica la misma regla con lo que se anda de verdad por las calles."
        opciones={DISTANCIAS.map((d) => ({ ...d, posible: posible({ distancia: d.id }) }))} />
      {!compacto && (
        <>
          <Grupo titulo="Carga de los patinetes" valor={e.carga} elegir={(carga) => ir({ carga, flota: null })} columnas={3}
            desactivado={variantes ? undefined : "Las estrategias de carga y de flota se comparan sobre la referencia de 300 m en recta."}
            ayuda="Un cargador compartido por estación (diseño), uno en cada anclaje, uno cada 2 o 4 anclajes, enchufar solo por debajo del 80 % o cargar solo con el sol a más de 10°. Las otras redes y flotas se simulan con el cargador compartido del diseño, con uno más en las estaciones donde uno solo perdería viajes."
            opciones={CARGAS.map((c) => ({ ...c, posible: posible({ carga: c.id, flota: null }) }))} />
          <Grupo titulo="Patinetes" valor={String(e.flota ?? "base")} elegir={(f) => ir(flotaElegida(f === "base" ? null : Number(f)))}
            desactivado={variantes ? undefined : " "}
            opciones={FLOTAS.map((f) => ({
              id: String(f ?? "base"), corto: f ? String(f) : `Diseño (${actual.variante_flota ? catalogo.escenarios.find((x) => x.id === catalogo.por_defecto)?.flota ?? 400 : actual.flota})`,
              posible: posible(flotaElegida(f)),
            }))} />
        </>
      )}
    </div>
  );
}

type Indicador = { clave: keyof Escenario; nombre: string; decimales?: number; unidad?: string; masEsMejor: boolean };
export const INDICADORES_RED: Indicador[] = [
  { clave: "atendidos", nombre: "viajes atendidos en febrero", masEsMejor: true },
  { clave: "estaciones", nombre: "estaciones", masEsMejor: false },
  { clave: "flota", nombre: "patinetes", masEsMejor: false },
  { clave: "anclajes", nombre: "anclajes", masEsMejor: false },
];
export const INDICADORES_ENERGIA: Indicador[] = [
  { clave: "kwh_dia_ac", nombre: "kWh al día desde la red eléctrica", decimales: 1, masEsMejor: false },
  { clave: "pico_red_kw_ac", nombre: "kW de pico de toda la red", decimales: 2, masEsMejor: false },
  { clave: "potencia_instalada_kw", nombre: "kW de cargadores instalados", decimales: 1, masEsMejor: false },
  { clave: "pct_fuera_sol", nombre: "% de la energía sin sol", decimales: 0, masEsMejor: false },
];

const formatoNumero = (d = 0) => ({ maximumFractionDigits: d, minimumFractionDigits: d });

export function Indicadores({ actual, referencia, lista }: { actual: Escenario; referencia: Escenario; lista: Indicador[] }) {
  const esRef = actual.id === referencia.id;
  return (
    <div className="mapa-cifras indicadores">
      {lista.map((x) => {
        const v = Number(actual[x.clave]);
        const r = Number(referencia[x.clave]);
        const delta = v - r;
        const relativo = r ? (100 * delta) / Math.abs(r) : 0;
        const nulo = Math.abs(relativo) < 0.05;
        const mejor = delta > 0 === x.masEsMejor;
        return (
          <div key={String(x.clave)}>
            <div className="valor">
              <NumberFlow value={v} locales="es-ES" format={formatoNumero(x.decimales)} />
            </div>
            <div className="nombre">{x.nombre}</div>
            {!esRef && (
              <div className={`delta ${nulo ? "igual" : mejor ? "mejor" : "peor"}`}>
                {nulo ? "igual que la referencia" : (
                  <>
                    {delta > 0 ? <ArrowUp size={11} aria-hidden /> : <ArrowDown size={11} aria-hidden />}
                    {delta > 0 ? "+" : "−"}{num(Math.abs(delta), x.decimales ?? 0)} ({delta > 0 ? "+" : "−"}{num(Math.abs(relativo), 0)} %)
                  </>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

type Columna = { titulo: string; valor: (x: Escenario) => ReactNode };

export function TablaEscenarios({ catalogo, actual, elegir }: { catalogo: Catalogo; actual: string; elegir: (id: string) => void }) {
  const ref = catalogo.escenarios.find((x) => x.id === catalogo.por_defecto)!;
  const atendidos: Columna = {
    titulo: "Atendidos",
    valor: (x) => (
      <>
        {num(x.atendidos)}
        {x.id !== ref.id && (
          <small className={x.atendidos >= ref.atendidos ? "mejor" : "peor"}>
            {x.atendidos >= ref.atendidos ? "+" : "−"}{num(Math.abs(x.atendidos - ref.atendidos))}
          </small>
        )}
      </>
    ),
  };
  const distancia = (x: Escenario) => `${etiquetaCriterio(x.criterio)} · ${x.distancia === "pie" ? "a pie" : "recta"}`;
  // Variantes de carga y flota de la referencia (300 m en recta); la del diseño es la que se abre.
  const deReferencia = (x: Escenario) => x.red === ref.red && x.distancia === ref.distancia;
  const grupos: { titulo: string; filtro: (x: Escenario) => boolean; nombre: (x: Escenario) => string; columnas: Columna[] }[] = [
    {
      titulo: "Ahorrar: el mismo 84 % de viajes con menos estaciones",
      filtro: (x) => x.objetivo !== "acoger" && !x.variante_flota && x.carga === CARGA_DISENO, nombre: distancia,
      columnas: [atendidos, { titulo: "Estac.", valor: (x) => num(x.estaciones) }, { titulo: "Patin.", valor: (x) => num(x.flota) },
        { titulo: "Anclajes", valor: (x) => num(x.anclajes) }],
    },
    {
      titulo: "Acoger más: las 128 estaciones con la regla relajada",
      filtro: (x) => x.objetivo === "acoger", nombre: distancia,
      columnas: [atendidos, { titulo: "Patin.", valor: (x) => num(x.flota) }, { titulo: "Anclajes", valor: (x) => num(x.anclajes) },
        { titulo: "kWh/día", valor: (x) => num(x.kwh_dia_ac, 1) }],
    },
    {
      titulo: "Carga y flota sobre la referencia (300 m, en recta)",
      filtro: deReferencia,
      nombre: (x) => (x.variante_flota ? `${x.variante_flota} patinetes` : {
        compartido: "Diseño: 1 cargador por estación", anclaje: "1 cargador por anclaje", c2: "1 cargador de cada 2",
        c4: "1 cargador de cada 4", umbral: "Solo < 80 %", sol: "Solo con sol",
      }[x.carga]),
      columnas: [atendidos, { titulo: "Pico kW", valor: (x) => num(x.pico_red_kw_ac, 1) },
        { titulo: "Instal. kW", valor: (x) => num(x.potencia_instalada_kw, 1) }, { titulo: "SoC mín.", valor: (x) => `${num(x.soc_min_pct, 0)} %` }],
    },
  ];
  return (
    <div className="tabla-escenarios">
      {grupos.map((g) => (
        <table className="mapa-tabla" key={g.titulo}>
          <caption>{g.titulo}</caption>
          <thead>
            <tr><th scope="col">Escenario</th>{g.columnas.map((c) => <th scope="col" key={c.titulo}>{c.titulo}</th>)}</tr>
          </thead>
          <tbody>
            {catalogo.escenarios.filter(g.filtro).map((x) => (
              <tr key={x.id} aria-selected={x.id === actual} onClick={() => elegir(x.id)} tabIndex={0} title={nombreEscenario(x)}
                onKeyDown={(ev) => (ev.key === "Enter" || ev.key === " ") && (ev.preventDefault(), elegir(x.id))}>
                <th scope="row">{g.nombre(x)}</th>
                {g.columnas.map((c) => <td key={c.titulo}>{c.valor(x)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      ))}
    </div>
  );
}

// Curvas del barrido de T91 (en recta): viajes atendidos frente al número de estaciones.
const SERIES = ["r300", "r400", "r500", "x25"];
export function CurvasT91({ catalogo, actual }: { catalogo: Catalogo; actual: Escenario }) {
  const [sobre, setSobre] = useState<number | null>(null);
  const W = 360, H = 210, m = { i: 40, d: 12, a: 12, b: 30 };
  const filas = SERIES.flatMap((s) => catalogo.barrido[s] ?? []);
  if (!filas.length) return null;
  const xs = [...new Set(filas.map((f) => f.estaciones))].sort((a, b) => a - b);
  const x0 = xs[0], x1 = xs[xs.length - 1];
  const y1 = Math.ceil(Math.max(...filas.map((f) => f.n_atendido)) / 5000) * 5000;
  const X = (v: number) => m.i + ((v - x0) / (x1 - x0)) * (W - m.i - m.d);
  const Y = (v: number) => H - m.b - (v / y1) * (H - m.a - m.b);
  const marcas = Array.from({ length: y1 / 5000 + 1 }, (_, k) => k * 5000);
  const enRecta = actual.distancia === "recta" && actual.carga === CARGA_DISENO && !actual.variante_flota;
  const mover = (ev: PointerEvent<SVGRectElement>) => {
    const r = ev.currentTarget.getBoundingClientRect();
    const v = x0 + ((ev.clientX - r.left) / r.width) * (x1 - x0);
    setSobre(xs.reduce((a, b) => (Math.abs(b - v) < Math.abs(a - v) ? b : a)));
  };
  return (
    <figure className="grafica-mini curvas-t91">
      <figcaption>Viajes atendidos en febrero según el número de estaciones (T91, distancia en recta)</figcaption>
      <div className="leyenda-mini">
        {SERIES.map((s, k) => <span key={s}><i style={{ background: `var(--m-c${k + 1})` }} />{CRITERIOS.find((c) => c.id === s)?.corto}</span>)}
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Viajes atendidos frente al número de estaciones para cada criterio">
        {marcas.map((v) => (
          <g key={v}>
            <line className="rejilla" x1={m.i} x2={W - m.d} y1={Y(v)} y2={Y(v)} />
            <text className="eje" x={m.i - 6} y={Y(v) + 3.5} textAnchor="end">{v ? `${v / 1000} mil` : "0"}</text>
          </g>
        ))}
        {[60, 100, 128, 160, 200].filter((v) => v >= x0 && v <= x1).map((v) => (
          <text key={v} className="eje" x={X(v)} y={H - m.b + 14} textAnchor="middle">{v}</text>
        ))}
        <line className="referencia" x1={X(128)} x2={X(128)} y1={m.a} y2={H - m.b} />
        {SERIES.map((s, k) => {
          const d = (catalogo.barrido[s] ?? []).map((f, i) => `${i ? "L" : "M"}${X(f.estaciones).toFixed(1)},${Y(f.n_atendido).toFixed(1)}`).join("");
          return (
            <g key={s} className={`serie-c${k + 1}`} opacity={actual.criterio === s || !enRecta ? 1 : 0.45}>
              <path className="trazo" d={d} />
            </g>
          );
        })}
        {enRecta && (
          <circle className="actual" cx={X(actual.estaciones)} cy={Y(actual.atendidos)} r={5} />
        )}
        {sobre !== null && (
          <g className="cursor">
            <line x1={X(sobre)} x2={X(sobre)} y1={m.a} y2={H - m.b} />
          </g>
        )}
        <rect x={m.i} y={m.a} width={W - m.i - m.d} height={H - m.a - m.b} fill="transparent"
          onPointerMove={mover} onPointerLeave={() => setSobre(null)} />
      </svg>
      <div className="curvas-pie">
        {sobre !== null ? (
          <span><b>{sobre} estaciones</b>{SERIES.map((s) => {
            const f = catalogo.barrido[s]?.find((r) => r.estaciones === sobre);
            return f ? <span key={s}> · {etiquetaCriterio(s)} {num(f.n_atendido)}</span> : null;
          })}</span>
        ) : (
          <span>
            Línea vertical: las 128 estaciones de ahora.{" "}
            {enRecta ? <>El punto es el escenario elegido ({num(actual.estaciones)} estaciones, {num(actual.atendidos)} viajes).</> : "Elige un escenario en recta para marcarlo."}
          </span>
        )}
      </div>
    </figure>
  );
}

export function TablaRedActual({ catalogo }: { catalogo: Catalogo }) {
  if (!catalogo.red_actual.length) return null;
  const ref = catalogo.red_actual.find((x) => x.criterio === "r300" && x.distancia === "recta");
  return (
    <table className="mapa-tabla">
      <caption>Sin rediseñar: la red actual (128 estaciones, 400 patinetes, 978 anclajes) con cada regla</caption>
      <thead>
        <tr><th scope="col">Regla</th><th scope="col">Cubiertas recta</th><th scope="col">Atendidas recta</th><th scope="col">Atendidas a pie</th></tr>
      </thead>
      <tbody>
        {CRITERIOS.map((c) => {
          const recta = catalogo.red_actual.find((x) => x.criterio === c.id && x.distancia === "recta");
          const pie = catalogo.red_actual.find((x) => x.criterio === c.id && x.distancia === "pie");
          return (
            <tr key={c.id}>
              <th scope="row">{c.corto}</th>
              <td>{recta ? num(recta.cubiertas) : "—"}</td>
              <td>{recta ? num(recta.atendidos) : "—"}{recta && ref && c.id !== "r300" ? <small> +{num(recta.atendidos - ref.atendidos)}</small> : null}</td>
              <td>{pie ? num(pie.atendidos) : "—"}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

const PASOS = [
  {
    titulo: "Seis capítulos",
    texto: "Demanda, red, jornada, energía, cierre de una estación y la estación a pie de calle, con los edificios en 3D. Avanza con las flechas del teclado o con los botones del panel; la cámara vuela sola a cada vista y después puedes moverla con el ratón (arrastrar, rueda y botón derecho para inclinar).",
  },
  {
    titulo: "Elige la estrategia",
    texto: "En los capítulos de red, jornada y energía puedes cambiar el criterio de acogida (300, 400, 500 m o 2,5 veces el trayecto), si se quiere ahorrar o acoger más viajes, si la distancia se mide en recta o andando por las calles, cómo se cargan los patinetes y cuántos hay. Las cifras muestran la diferencia con la red de referencia.",
  },
  {
    titulo: "Un día real",
    texto: "En la jornada se reproducen las solicitudes de Helbiz de un día de febrero de 2021 con los patinetes del escenario. Pulsa una estación para ver su foto, su dirección y la batería de cada patinete, un punto en marcha para ver su viaje o un anillo para saber por qué se perdió una solicitud.",
  },
  {
    titulo: "Atajos",
    texto: "← → capítulo · espacio reproducir o pausar · H ocultar el panel · T tema claro u oscuro · P modo presentación · ? esta ayuda · Esc cerrar la ficha.",
  },
];

export function Ayuda({ abierta, cambiar }: { abierta: boolean; cambiar: (v: boolean) => void }) {
  const [paso, setPaso] = useState(0);
  // El contenedor se busca después de montar: mientras cargan los datos hay otro .mapa3d que
  // desaparece al llegar, y la ayuda que se abre en la primera visita quedaría fuera del documento.
  const [dentro, setDentro] = useState<HTMLElement | null>(null);
  useLayoutEffect(() => setDentro(contenedor() ?? null), []);
  const p = PASOS[paso];
  return (
    <Dialog.Root open={abierta && dentro !== null} onOpenChange={(v) => { cambiar(v); if (!v) setPaso(0); }}>
      <Dialog.Portal container={dentro ?? undefined}>
        <Dialog.Overlay className="ayuda-fondo" />
        <Dialog.Content className="ayuda">
          <div className="ayuda-paso">{paso + 1} / {PASOS.length}</div>
          <Dialog.Title>{p.titulo}</Dialog.Title>
          <Dialog.Description>{p.texto}</Dialog.Description>
          <div className="ayuda-puntos" aria-hidden>
            {PASOS.map((_, i) => <span key={i} data-activo={i === paso ? "" : undefined} />)}
          </div>
          <div className="ayuda-botones">
            <button type="button" onClick={() => setPaso((x) => x - 1)} disabled={paso === 0}>Anterior</button>
            {paso < PASOS.length - 1
              ? <button type="button" className="principal" onClick={() => setPaso((x) => x + 1)}>Siguiente</button>
              : <Dialog.Close asChild><button type="button" className="principal">Empezar</button></Dialog.Close>}
          </div>
          <Dialog.Close asChild>
            <button type="button" className="boton-icono ayuda-cerrar" aria-label="Cerrar la ayuda"><X size={16} /></button>
          </Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
