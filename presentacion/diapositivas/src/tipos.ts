// Forma de public/datos.json (lo genera scripts/datos.mjs).
export type Operacion = {
  estaciones: number; flota: number; anclajes: number; cubiertas: number; atendidos: number; pct: number;
  sin_patinete: number; sin_anclaje: number; traslados: number; km: number;
};
export type Red99 = { estaciones: number; pct: number; extremos: number; cumple: boolean };
export type Solucion = {
  distancia: string; umbral: number; meta: number; estado: string; estaciones: number | null; pct: number | null;
  flota: number | null; anclajes: number | null;
};

export type Carga102 = { cargadores: number; potencia_kw: number; pico_kw: number; atendidos: number; sin_bateria: number };
export type Cargadores = {
  servicio_anual_pct: number;
  servicio_estres_pct: number;
  redes: { nombre: string; estaciones: number; anclaje: Carga102; ajustada: Carga102; alta: Carga102 }[];
  sol_pico: { antes: number; despues: number };
  solar: { red: number; directa: number; bateria: number; peor: number };
};

export type Meta = { estaciones: number; atendidos: number; flota: number; anclajes: number };

export type Datos = {
  // Cifras de la memoria (memoria/generado/cifras.tex), ya con su redondeo y sus espacios.
  m: Record<string, string>;
  objetivos: { objetivo: number; k: number; cota: number; viajes: number; extremos: number; cumple: boolean }[];
  metas: { actual: Meta; m90: Meta; m95: Meta };
  decisiones: {
    separacion: number;
    solape: number;
    anterior: { k: number; solape: number };
    transporte: { junto: number; metro: number; tranvia: number; bus: number; mediana_m: number; peatonal: number; a100: number; a100_antes: number };
    pie: Record<string, number>;
    rodeo: number;
    calle: { estaciones: number; dentro_antes: number; dentro: number; bajo_cubierta: number; revisar: string[]; libre_mediana: number };
  };
  candidatas: { direccion: string; sombra: number; elegida: boolean }[];
  dia: { solar: number[]; demanda: number[]; bateria: number[]; util: number };
  precioHora: { pun: number[]; sol: number[]; carga_llegar: number[]; carga_baratas: number[] };
  cargadores: Cargadores | null;
  peatonal: {
    actual: Red99;
    redisenos: { criterio: string; radio: number; mismo: Red99; variable: Red99 }[];
    recta: Operacion;
    actual_pie: Operacion;
    nueva: Operacion;
    stock_fijo: Operacion;
    stock_tipo: Operacion;
  };
  soluciones: Solucion[] | null;
  conclusiones: string[];
  consumo: { a_wh_km: number; wh_viaje: number; a_kwh_dia: number; b_kwh_dia: number; cambia_estacion: boolean };
  recarga: {
    horas: number[];
    mes: number[];
    estaciones: number;
    sol: [number, number];
    altura_sol: number;
    eta: number;
    kwh_dia: number;
    pico_kw: number;
    fuera_sol_pct: number;
    simultaneas: number;
    espera_c25: number;
    espera_c25_min: number;
    elegida: { id: string; kwh: number; fuera_sol_pct: number; puesto_b: number };
    alternativa: { id: string; kwh: number; fuera_sol_pct: number; puesto_b: number };
  };
  emplazamiento: {
    id: string; direccion: string; sombra: number; demanda: number; anclajes: number;
    modulos: number; kwp: number; febrero_kwh_kwp: number;
  };
  diseno: {
    modulos: number; kwp: number; m2: number; bateria: number; bateria_util: number; bateria_kw: number; autonomia_baja: number;
    red_baja: number; vertido: number; sin_bateria_max: number; util_95: number; util_dic: number; meses_no_autonomos: number;
    rechazos_inm: number; rechazos_res: number; aut_inm: number; aut_res: number; inversion: number; anual: number; red_anual: number;
    co2: number; eur_kg: number; estres_kwh: number; estres_dia: string;
  };
  embudo: {
    brutos: number;
    elegibles: number;
    pasos: { regla: string; descripcion: string; excluidos: number; quedan: number }[];
    semanas: { semana: number; elegibles: number }[];
  };
  perfil: { horas: number[]; laborable: number[]; fin_de_semana: number[] };
  od: { viajes: number; pares: number; pct_intrazonal: number; pct_top20: number; asimetria: number; asimetria_azar: number };
  pareto: { id: string; metodo: string; radio: number; k: number; pct: number }[];
  finalistas: { id: string; rol: string; radio: number; k: number; pct: number; p90: number }[];
  red: { id: string; radio: number; k: number; pct: number; p90: number; extremos: number };
  objetivo: number;
  estaciones: { id: string; lon: number; lat: number; anclajes: number; stock: number; salidas: number; sombra: number }[];
  lineas: { o: string; d: string; n: number }[];
  // Base de OpenStreetMap recortada: coordenadas enteras, lon = origen[0] + x · escala.
  fondo: {
    origen: number[]; escala: number; atribucion: string;
    rios: number[][]; murallas: number[][]; principales: number[][]; agua: number[][][]; verde: number[][][];
    etiquetas: { nombre: string; lon: number; lat: number }[];
  };
  asignacion: {
    conciliacion: { resultado: string; viajes: number; pct: number }[];
    pct_circulares: number;
    pct_top10: number;
    pares: number;
    spearman: number;
    acceso_medio: number;
  };
  inventario: { flota: number; anclajes: number; pct: number; cuantil: number; rebalanceo: number; sin_desvio: number; peor_semana: { semana: number; pct: number } };
  flota: {
    objetivo: number;
    minima: number;
    diseno: number;
    anclajes: number;
    rebalanceo: number;
    curvas: { rebalanceo: number; puntos: { flota: number; pct: number; uso: number }[] }[];
    semanas: { flota: number; semana: number; pct: number }[];
  };
  acogida: {
    disenos: {
      criterio: string;
      etiqueta: string;
      estaciones: number;
      pct_cubiertas: number;
      atendidos: number;
      flota: number;
      anclajes: number;
      kwh_dia_bateria: number;
    }[];
    efectos: { criterio: string; desde: number; hasta: number; atendidos_mas: number }[];
  };
  cierre: {
    limite: number;
    reb_pct: number;
    sin_reb_pct: number;
    marginal_viajes: number;
    marginal_km: number;
    doble_rechazos: number;
    sin_recarga_pct: number;
    sin_recarga_dias: number;
    equidad_pp: number;
    cambios_equidad: number;
    cambios_redundante: number;
    perdida_elegida: number;
    perdida_redundante: number;
    kwh_dia: number;
    pico_kw: number;
  };
};

// Miles con espacio fino también en números de cuatro cifras (12 865), como en la memoria.
export function num(x: number, decimales = 0): string {
  return x
    .toLocaleString("es-ES", { minimumFractionDigits: decimales, maximumFractionDigits: decimales, useGrouping: "always" })
    .replace(/^-/, "−")
    .replaceAll(".", " ");
}
export const pc = (x: number, decimales = 1) => `${num(x, decimales)} %`;

// Cifra de la memoria por su clave; si falta, la lámina falla en vez de enseñar «undefined».
export function cifra(d: Datos, clave: string): string {
  const v = d.m[clave];
  if (v === undefined) throw new Error(`Falta la cifra ${clave} en memoria/generado/cifras.tex`);
  return v;
}
// La misma cifra como número, para dibujar con ella.
export const valor = (d: Datos, clave: string) =>
  Number(cifra(d, clave).replace(/[ \s]/g, "").replace("−", "-").replace(",", "."));
