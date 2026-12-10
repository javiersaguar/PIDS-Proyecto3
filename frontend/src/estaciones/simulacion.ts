// Datos de movilidad/estaciones_web.py y reconstrucción del estado de cada patinete a una hora.

export type Foto = {
  url: string;
  pagina: string;
  titulo: string;
  autor: string;
  licencia: string;
  fecha: string;
  m: number | null;
};

export type EstacionWeb = {
  i: number;
  id: string;
  nombre: string;
  lon: number;
  lat: number;
  lon_original: number;
  lat_original: number;
  desplazamiento_m: number | null;
  motivo: string;
  lugar: string;
  via: string;
  direccion: string;
  codigo_postal: string;
  direccion_m: number | null;
  parada: { nombre: string; modo: string; lineas: string[]; m: number | null };
  patinetes: number;
  anclajes: number;
  salidas_mes: number;
  llegadas_mes: number;
  foto: Foto | null;
  // Energía que cargan al día sus patinetes (kWh en batería), papel en la fase 3 (T50: elegida,
  // alternativa o candidata) y puntos de carga.
  kwh_dia: number;
  recarga: string;
  cargadores: number;
};

/** Cifras de un escenario en el mes (T95 y T96). */
export type Medidas = {
  solicitudes: number; cubiertas: number; atendidos: number;
  sin_patinete: number; sin_anclaje: number; sin_cobertura: number; sin_bateria: number;
  pct_cubiertas: number; pct_atendidos: number;
  estaciones: number; flota: number; anclajes: number; cargadores: number; potencia_instalada_kw: number;
  kwh_dia_bateria: number; kwh_dia_ac: number; pico_red_kw_ac: number; pct_fuera_sol: number;
  soc_min_pct: number; soc_p05_pct: number; acceso_p50_m: number; acceso_p90_m: number;
  patinetes_movidos: number; km_rebalanceo: number;
  fase3: { estacion: string; kwh_dia_ac: number; kwh_dia_fuera_sol_ac: number } | null;
};

export type Objetivo = "referencia" | "ahorrar" | "acoger";
export type Distancia = "recta" | "pie";
export type Politica = "anclaje" | "compartido" | "c2" | "c4" | "umbral" | "sol";

export type InfoEscenario = {
  id: string; red: string; criterio: string; etiqueta_criterio: string; objetivo: Objetivo;
  distancia: Distancia; carga: Politica; etiqueta_carga: string; variante_flota: number | null;
};
export type Escenario = InfoEscenario & Medidas;

export type Catalogo = {
  por_defecto: string;
  escenarios: Escenario[];
  // Las 128 estaciones de la referencia, con su stock y anclajes, aceptando con cada regla.
  red_actual: { criterio: string; distancia: Distancia; cubiertas: number; atendidos: number;
    sin_patinete: number; sin_anclaje: number; sin_cobertura: number }[];
  // Barrido de T91 (en recta): viajes y recursos frente al número de estaciones.
  barrido: Record<string, { estaciones: number; pct_cubiertas: number; n_atendido: number; flota: number;
    anclajes: number; kwh_dia_bateria: number; p90_pie_origen_m: number }[]>;
  politicas: Record<Politica, string>;
};

export type RedWeb = {
  escenario: InfoEscenario;
  red: string;
  modelo_consumo: string;
  flota: number;
  anclajes: number;
  bateria_wh: number;
  horas_recarga: number;
  reserva_pct: number;
  // anclaje: cada patinete carga en cuanto llega; el resto, solo entre eventos de carga y corte.
  politica: "anclaje" | "compartidos" | "umbral" | "sol";
  dias: {
    fecha: string; viajes: number; rebalanceos: number; solicitudes: number;
    sin_patinete: number; sin_anclaje: number; sin_cobertura: number; sin_bateria: number;
  }[];
  estaciones: EstacionWeb[];
  medidas: Medidas;
  fuentes: Record<string, string>;
};

// estado: [unidad, estación (-1 si va en un viaje), energía Wh, desde (s respecto a las 00:00), cargando]
// eventos: [segundo del día, unidad, tipo, estación, energía Wh después del evento]
export const SALIDA = 0;
export const LLEGADA = 1;
export const REBALANCEO = 2;
export const CARGA = 3;
export const CORTE = 4;
// viajes: [salida, llegada, unidad, estación origen, estación destino, trip_id, patinete de Helbiz,
//          lonO, latO, lonD, latD, distancia m, duración s, acceso a la estación m,
//          acceso desde la estación m, energía Wh]
// rechazos: [hora, tipo, estación más cercana al origen, ídem al destino (-1 sin ruta), trip_id,
//            patinete de Helbiz, lonO, latO, lonD, latD, distancia m, a la estación origen m,
//            a la estación destino m]
// El acceso se mide como el escenario: en recta o a pie por las calles (T94).
type FilaViaje = [number, number, number, number, number, number, string, number, number, number, number,
  number, number, number, number, number];
type FilaRechazo = [number, number, number, number, number, string, number, number, number, number,
  number, number, number];
export type DiaWeb = {
  fecha: string;
  estado: [number, number, number, number, number][];
  eventos: [number, number, number, number, number][];
  viajes: FilaViaje[];
  rechazos: FilaRechazo[];
};

// Ficheros: viajes [t0, t1, unidad, o, d, trip_id, acceso_o, acceso_d] y rechazos
// [t, tipo, o, d, trip_id, acceso_o, acceso_d]; lo observado de cada solicitud es común a todos
// los escenarios: trip_id → [patinete de Helbiz, lonO, latO, lonD, latD, distancia, duración, Wh].
type DiaFichero = Omit<DiaWeb, "viajes" | "rechazos"> & {
  viajes: [number, number, number, number, number, number, number, number][];
  rechazos: [number, number, number, number, number, number, number][];
};
type Solicitud = [string, number, number, number, number, number, number, number];

/** Un viaje observado del dataset que atiende un patinete del diseño. */
export type ViajeReal = {
  k: number;
  t0: number;
  t1: number;
  u: number;
  o: number;
  d: number;
  trip: number;
  helbiz: string;
  desde: [number, number];
  hasta: [number, number];
  metros: number;
  segundos: number;
  pieOrigen: number;
  pieDestino: number;
  wh: number;
  // Energía al salir y al llegar (Wh); al llegar es la que deja la salida en la traza.
  e0: number;
  e1: number;
};

export const SIN_PATINETE = 0;
export const SIN_ANCLAJE = 1;
export const SIN_COBERTURA = 2;
export const SIN_BATERIA = 3;

/** Una solicitud del dataset que la red no puede atender. */
export type Rechazo = {
  k: number;
  t: number;
  tipo: number;
  o: number;
  d: number;
  trip: number;
  helbiz: string;
  desde: [number, number];
  hasta: [number, number];
  metros: number;
  aOrigen: number;
  aDestino: number;
};

export type Demanda = {
  solicitudes: number;
  atendidas: number;
  porTipo: number[];
  // Por hora del día entero: atendidas y no atendidas por tipo.
  horas: { atendidas: number; porTipo: number[] }[];
};

export type Viaje = { origen: number; destino: number; t0: number; t1: number; energia0: number; energia1: number; k: number };

export type Unidad = {
  u: number;
  estacion: number;
  energia: number;
  desde: number;
  // Enchufado y cargando desde `desde` (con la política «anclaje», siempre que está anclado).
  cargando: boolean;
  viaje: Viaje | null;
};

export type Estado = {
  unidades: Unidad[];
  porEstacion: Unidad[][];
  enViaje: Unidad[];
  ultimos: number[];
};

const RAIZ = `${import.meta.env.BASE_URL}estaciones/`;

async function json<T>(ruta: string): Promise<T> {
  const r = await fetch(RAIZ + ruta, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${ruta}: ${r.status}`);
  return r.json() as Promise<T>;
}

export const ESCENARIO_BASE = "r300-recta-compartido";

function memo<T>(cache: Map<string, Promise<T>>, clave: string, crear: () => Promise<T>): Promise<T> {
  if (!cache.has(clave)) {
    const p = crear();
    cache.set(clave, p);
    p.catch(() => cache.delete(clave));
  }
  return cache.get(clave)!;
}

let catalogo: Promise<Catalogo> | null = null;
export function cargarCatalogo(): Promise<Catalogo> {
  catalogo ??= json<Catalogo>("escenarios.json");
  return catalogo;
}

const redes = new Map<string, Promise<RedWeb>>();
export const cargarRed = (escenario = ESCENARIO_BASE) =>
  memo(redes, escenario, () => json<RedWeb>(`escenarios/${escenario}/red.json`));

const solicitudes = new Map<string, Promise<Record<string, Solicitud>>>();
const dias = new Map<string, Promise<DiaWeb>>();
export function cargarDia(fecha: string, escenario = ESCENARIO_BASE): Promise<DiaWeb> {
  return memo(dias, `${escenario}/${fecha}`, async () => {
    const [d, s] = await Promise.all([
      json<DiaFichero>(`escenarios/${escenario}/dias/${fecha}.json`),
      memo(solicitudes, fecha, () => json<Record<string, Solicitud>>(`solicitudes/${fecha}.json`)),
    ]);
    const obs = (trip: number) => {
      const x = s[trip];
      if (!x) throw new Error(`Falta la solicitud ${trip} del ${fecha}`);
      return x;
    };
    return {
      ...d,
      viajes: d.viajes.map(([t0, t1, u, o, de, trip, ao, ad]) => {
        const [helbiz, lonO, latO, lonD, latD, dis, tt, wh] = obs(trip);
        return [t0, t1, u, o, de, trip, helbiz, lonO, latO, lonD, latD, dis, tt, ao, ad, wh] as FilaViaje;
      }),
      rechazos: d.rechazos.map(([t, tipo, o, de, trip, ao, ad]) => {
        const [helbiz, lonO, latO, lonD, latD, dis] = obs(trip);
        return [t, tipo, o, de, trip, helbiz, lonO, latO, lonD, latD, dis, ao, ad] as FilaRechazo;
      }),
    };
  });
}

export const idPatinete = (u: number) => `P-${String(u + 1).padStart(3, "0")}`;

export function hora(s: number, segundos = false): string {
  const x = Math.max(0, Math.min(86399, Math.floor(s)));
  const hh = String(Math.floor(x / 3600)).padStart(2, "0");
  const mm = String(Math.floor((x % 3600) / 60)).padStart(2, "0");
  return segundos ? `${hh}:${mm}:${String(x % 60).padStart(2, "0")}` : `${hh}:${mm}`;
}

export class Simulacion {
  readonly whPorS: number;
  // Para cada salida, el índice de su llegada (o -1 si el viaje acaba al día siguiente).
  private readonly llegadaDe: Int32Array;
  // Viajes en curso a las 00:00: destino y hora de llegada.
  private readonly pendientes = new Map<number, { destino: number; t1: number; energia: number; k: number }>();
  // Viaje observado de cada evento de salida o llegada (-1 en los rebalanceos).
  readonly viajeDeEvento: Int32Array;
  readonly viajes: ViajeReal[];
  readonly rechazos: Rechazo[];

  constructor(readonly dia: DiaWeb, readonly red: RedWeb) {
    this.whPorS = red.bateria_wh / (3600 * red.horas_recarga);
    this.viajes = dia.viajes.map((f, k) => ({
      k, t0: f[0], t1: f[1], u: f[2], o: f[3], d: f[4], trip: f[5], helbiz: f[6],
      desde: [f[7], f[8]], hasta: [f[9], f[10]], metros: f[11], segundos: f[12],
      pieOrigen: f[13], pieDestino: f[14], wh: f[15], e0: NaN, e1: NaN,
    }));
    this.rechazos = dia.rechazos.map((f, k) => ({
      k, t: f[0], tipo: f[1], o: f[2], d: f[3], trip: f[4], helbiz: f[5],
      desde: [f[6], f[7]], hasta: [f[8], f[9]], metros: f[10], aOrigen: f[11], aDestino: f[12],
    }));
    const porSalida = new Map(this.viajes.map((v) => [`${v.u}:${v.t0}`, v]));
    const porLlegada = new Map(this.viajes.map((v) => [`${v.u}:${v.t1}`, v]));
    const ev = dia.eventos;
    this.llegadaDe = new Int32Array(ev.length).fill(-1);
    this.viajeDeEvento = new Int32Array(ev.length).fill(-1);
    const abiertas = new Map<number, number>();
    const enCurso = new Set(dia.estado.filter(([, e]) => e < 0).map(([u]) => u));
    ev.forEach(([t, u, tipo, est, e], k) => {
      if (tipo === SALIDA) {
        abiertas.set(u, k);
        const v = porSalida.get(`${u}:${t}`);
        if (v) {
          this.viajeDeEvento[k] = v.k;
          v.e1 = e;
          v.e0 = Math.min(red.bateria_wh, e + v.wh);
        }
      } else if (tipo === LLEGADA) {
        const v = porLlegada.get(`${u}:${t}`);
        if (v) {
          this.viajeDeEvento[k] = v.k;
          if (Number.isNaN(v.e1)) {
            v.e1 = e;
            v.e0 = Math.min(red.bateria_wh, e + v.wh);
          }
        }
        const s = abiertas.get(u);
        if (s !== undefined) {
          this.llegadaDe[s] = k;
          abiertas.delete(u);
        } else if (enCurso.has(u) && !this.pendientes.has(u)) {
          this.pendientes.set(u, { destino: est, t1: t, energia: e, k: v?.k ?? -1 });
        }
      }
    });
  }

  /** Solicitudes del día hasta la hora t y reparto por horas del día entero. */
  demanda(t: number): Demanda {
    const horas = Array.from({ length: 24 }, () => ({ atendidas: 0, porTipo: [0, 0, 0, 0] }));
    const porTipo = [0, 0, 0, 0];
    let atendidas = 0;
    for (const v of this.viajes) {
      if (v.t0 < 0) continue;
      horas[Math.min(23, Math.floor(v.t0 / 3600))].atendidas++;
      if (v.t0 <= t) atendidas++;
    }
    for (const r of this.rechazos) {
      horas[Math.min(23, Math.floor(r.t / 3600))].porTipo[r.tipo]++;
      if (r.t <= t) porTipo[r.tipo]++;
    }
    return { solicitudes: atendidas + porTipo.reduce((a, b) => a + b, 0), atendidas, porTipo, horas };
  }

  /** Lo que ha pasado en una estación desde las 00:00 hasta t. */
  resumenEstacion(i: number, t: number) {
    let salidas = 0, llegadas = 0, sinPatinete = 0, sinAnclaje = 0;
    for (const v of this.viajes) {
      if (v.o === i && v.t0 >= 0 && v.t0 <= t) salidas++;
      if (v.d === i && v.t1 >= 0 && v.t1 <= t) llegadas++;
    }
    for (const r of this.rechazos) {
      if (r.t > t) break;
      if (r.tipo === SIN_PATINETE && r.o === i) sinPatinete++;
      if (r.tipo === SIN_ANCLAJE && r.d === i) sinAnclaje++;
    }
    return { salidas, llegadas, sinPatinete, sinAnclaje };
  }

  nivel(x: Unidad, t: number): number {
    if (x.viaje) {
      const { t0, t1, energia0, energia1 } = x.viaje;
      const f = t1 > t0 ? Math.min(1, Math.max(0, (t - t0) / (t1 - t0))) : 1;
      return energia0 + (energia1 - energia0) * f;
    }
    if (x.estacion < 0 || !x.cargando) return x.energia;
    return Math.min(this.red.bateria_wh, x.energia + Math.max(0, t - x.desde) * this.whPorS);
  }

  pct(x: Unidad, t: number): number {
    return (100 * this.nivel(x, t)) / this.red.bateria_wh;
  }

  estado(t: number): Estado {
    const implicita = this.red.politica === "anclaje";
    const unidades: Unidad[] = this.dia.estado.map(([u, estacion, energia, desde, cargando]) => {
      const p = estacion < 0 ? this.pendientes.get(u) : undefined;
      return {
        u, estacion, energia, desde, cargando: estacion >= 0 && (implicita || cargando === 1),
        viaje: p ? pendiente(p, energia, this.viajes) : null,
      };
    });
    const porU = new Map(unidades.map((x) => [x.u, x]));
    const ultimos = new Array<number>(this.red.estaciones.length).fill(-1);
    const ev = this.dia.eventos;
    for (let k = 0; k < ev.length && ev[k][0] <= t; k++) {
      const [te, u, tipo, est, e] = ev[k];
      const x = porU.get(u)!;
      if (tipo === SALIDA) {
        const l = this.llegadaDe[k];
        const energia0 = this.nivel(x, te);
        const kv = this.viajeDeEvento[k];
        const v = kv >= 0 ? this.viajes[kv] : null;
        x.viaje = l >= 0
          ? { origen: est, destino: ev[l][3], t0: te, t1: ev[l][0], energia0, energia1: e, k: kv }
          : v // Llega al día siguiente: destino y hora del viaje observado.
            ? { origen: est, destino: v.d, t0: te, t1: v.t1, energia0, energia1: e, k: kv }
            : { origen: est, destino: -1, t0: te, t1: te, energia0: e, energia1: e, k: kv };
        x.estacion = -1;
        x.energia = e;
        x.desde = te;
        x.cargando = false;
      } else if (tipo === CARGA || tipo === CORTE) {
        x.energia = e;
        x.desde = te;
        x.cargando = tipo === CARGA;
        continue;
      } else {
        x.estacion = est;
        x.energia = e;
        x.desde = te;
        x.cargando = implicita;
        x.viaje = null;
      }
      ultimos[est] = k;
    }
    const porEstacion: Unidad[][] = this.red.estaciones.map(() => []);
    const enViaje: Unidad[] = [];
    for (const x of unidades) {
      if (x.estacion >= 0) porEstacion[x.estacion].push(x);
      else enViaje.push(x);
    }
    return { unidades, porEstacion, enViaje, ultimos };
  }

  // Últimos eventos de una estación hasta la hora t, del más reciente al más antiguo.
  historial(estacion: number, t: number, n = 6) {
    const salida: { t: number; u: number; tipo: number; viaje: number }[] = [];
    const ev = this.dia.eventos;
    let k = 0;
    while (k < ev.length && ev[k][0] <= t) k++;
    for (k -= 1; k >= 0 && salida.length < n; k--) {
      if (ev[k][3] === estacion && ev[k][2] <= REBALANCEO) salida.push({ t: ev[k][0], u: ev[k][1], tipo: ev[k][2], viaje: this.viajeDeEvento[k] });
    }
    return salida;
  }
}

function pendiente(p: { destino: number; t1: number; energia: number; k: number }, energia: number, viajes: ViajeReal[]): Viaje {
  const v = p.k >= 0 ? viajes[p.k] : null;
  return {
    origen: v ? v.o : -1, destino: p.destino, t0: v ? v.t0 : 0, t1: p.t1,
    energia0: v && !Number.isNaN(v.e0) ? v.e0 : energia, energia1: p.energia, k: p.k,
  };
}
