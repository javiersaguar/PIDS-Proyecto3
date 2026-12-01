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
};

export type RedWeb = {
  red: string;
  modelo_consumo: string;
  flota: number;
  anclajes: number;
  bateria_wh: number;
  horas_recarga: number;
  reserva_pct: number;
  dias: { fecha: string; viajes: number; rebalanceos: number }[];
  estaciones: EstacionWeb[];
  fuentes: Record<string, string>;
};

// estado: [unidad, estación (-1 si va en un viaje), energía Wh, anclada desde (s respecto a las 00:00)]
// eventos: [segundo del día, unidad, tipo, estación, energía Wh después del evento]
export const SALIDA = 0;
export const LLEGADA = 1;
export const REBALANCEO = 2;
export type DiaWeb = {
  fecha: string;
  estado: [number, number, number, number][];
  eventos: [number, number, number, number, number][];
};

export type Viaje = { origen: number; destino: number; t0: number; t1: number; energia0: number; energia1: number };

export type Unidad = {
  u: number;
  estacion: number;
  energia: number;
  desde: number;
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

export const cargarRed = () => json<RedWeb>("red.json");
const dias = new Map<string, Promise<DiaWeb>>();
export function cargarDia(fecha: string): Promise<DiaWeb> {
  if (!dias.has(fecha)) dias.set(fecha, json<DiaWeb>(`dias/${fecha}.json`));
  return dias.get(fecha)!;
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
  private readonly pendientes = new Map<number, { destino: number; t1: number; energia: number }>();

  constructor(readonly dia: DiaWeb, readonly red: RedWeb) {
    this.whPorS = red.bateria_wh / (3600 * red.horas_recarga);
    const ev = dia.eventos;
    this.llegadaDe = new Int32Array(ev.length).fill(-1);
    const abiertas = new Map<number, number>();
    const enCurso = new Set(dia.estado.filter(([, e]) => e < 0).map(([u]) => u));
    ev.forEach(([t, u, tipo, est, e], k) => {
      if (tipo === SALIDA) abiertas.set(u, k);
      else if (tipo === LLEGADA) {
        const s = abiertas.get(u);
        if (s !== undefined) {
          this.llegadaDe[s] = k;
          abiertas.delete(u);
        } else if (enCurso.has(u) && !this.pendientes.has(u)) {
          this.pendientes.set(u, { destino: est, t1: t, energia: e });
        }
      }
    });
  }

  nivel(x: Unidad, t: number): number {
    if (x.viaje) {
      const { t0, t1, energia0, energia1 } = x.viaje;
      const f = t1 > t0 ? Math.min(1, Math.max(0, (t - t0) / (t1 - t0))) : 1;
      return energia0 + (energia1 - energia0) * f;
    }
    if (x.estacion < 0) return x.energia;
    return Math.min(this.red.bateria_wh, x.energia + Math.max(0, t - x.desde) * this.whPorS);
  }

  pct(x: Unidad, t: number): number {
    return (100 * this.nivel(x, t)) / this.red.bateria_wh;
  }

  estado(t: number): Estado {
    const unidades: Unidad[] = this.dia.estado.map(([u, estacion, energia, desde]) => {
      const p = estacion < 0 ? this.pendientes.get(u) : undefined;
      return {
        u, estacion, energia, desde,
        viaje: p ? { origen: -1, destino: p.destino, t0: 0, t1: p.t1, energia0: energia, energia1: p.energia } : null,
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
        x.viaje = l >= 0
          ? { origen: est, destino: ev[l][3], t0: te, t1: ev[l][0], energia0, energia1: e }
          : { origen: est, destino: -1, t0: te, t1: te, energia0: e, energia1: e };
        x.estacion = -1;
        x.energia = e;
        x.desde = te;
      } else {
        x.estacion = est;
        x.energia = e;
        x.desde = te;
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
    const salida: { t: number; u: number; tipo: number }[] = [];
    const ev = this.dia.eventos;
    let k = 0;
    while (k < ev.length && ev[k][0] <= t) k++;
    for (k -= 1; k >= 0 && salida.length < n; k--) {
      if (ev[k][3] === estacion) salida.push({ t: ev[k][0], u: ev[k][1], tipo: ev[k][2] });
    }
    return salida;
  }
}
