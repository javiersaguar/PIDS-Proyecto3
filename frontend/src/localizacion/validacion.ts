import { useCallback, useEffect, useMemo, useState } from "react";
import { useDatos } from "../datos";
import type { Punto } from "../mapa/datos";
import type { Candidato, DatosT24, Marcador } from "./modelo";

// Un solo periodo: el diseño y la evaluación usan los 28 días de febrero.
export type Periodo = "mes";
export type Sector = "ambos" | "tiber" | "termini";
export type Rol = "recomendada" | "menos_estaciones" | "radio_menor";
export const PERIODOS: Record<Periodo, string> = { mes: "Febrero completo" };
export const SECTORES: Record<Sector, string> = { ambos: "Tíber y Termini", tiber: "Tíber · Trastevere", termini: "Termini · corredor ferroviario" };
export const ROLES: Record<Rol, string> = { recomendada: "Red elegida", menos_estaciones: "Menos estaciones", radio_menor: "Radio menor" };

export type RedFinal = {
  network_id: string;
  rol: Rol;
  metodo: string;
  radio_m: number;
  k: number;
  estaciones: string[];
};

export type Geometria = {
  network_id: string;
  periodo: Periodo;
  viajes: number;
  viajes_dia: number;
  viajes_cubiertos: number;
  pct_viajes_cubiertos: number;
  d_p90_m: number;
};

export type Peatonal = {
  network_id: string;
  periodo: Periodo;
  sector: Sector;
  viajes_sector: number;
  viajes_comparables: number;
  viajes_sin_par_rutas: number;
  linea_cubiertos: number;
  a_pie_cubiertos: number;
  a_pie_total_verificados: number;
  pierde_origen: number;
  pierde_destino: number;
  pierde_ambos: number;
  pct_linea: number | null;
  pct_a_pie: number | null;
  delta_pp: number | null;
  p90_linea_m: number | null;
  p90_a_pie_m: number | null;
  mediana_desvio_m: number | null;
  cambios_estacion: number;
  extremos_asignables_ambos: number;
};

export type CasoPeatonal = {
  network_id: string;
  periodo: Periodo;
  sector: Exclude<Sector, "ambos">;
  station_id: string;
  extremo: "origen" | "destino";
  camino: Punto[];
  recta: Punto[];
  d_a_pie_m: number;
  d_recta_m: number;
};

export type SectorMapa = {
  id: Exclude<Sector, "ambos">;
  nucleo: [number, number, number, number];
  fuentes: { url: string; fecha: string }[];
};

export type Barrido = {
  network_id: string;
  metodo: string;
  k: number;
  radio_m: number;
  viajes: number;
  viajes_cubiertos: number;
  viajes_un_extremo: number;
  viajes_sin_cobertura: number;
  pct_viajes_cubiertos: number;
  d_media_m: number;
  d_p90_m: number;
  d_origen_p90_m: number;
  d_destino_p90_m: number;
  pareto_radio: boolean;
  pareto_principal: boolean;
};

type ResultadoSolver = {
  network_id: string;
  obj_factible: number | null;
  cota_obj: number | null;
  brecha_pct: number | null;
  solver_s: number;
  origen_solucion: string;
  estado_solver: string;
  optimalidad_probada: boolean;
};

type AuditoriaLSCP = {
  network_id: string;
  radio_m: number;
  k_factible: number;
  k_voraz: number;
  objetivo_viajes: number;
  viajes_cubiertos: number;
  viajes_margen: number;
  cota_previa: number;
  cota_inferior: number;
  brecha_estaciones: number;
  cota_lp_verificada: number | null;
  origen_solucion: string;
};

type AuditoriaMCLP = {
  network_id: string;
  viajes_cubiertos: number;
  cota_previa: number;
  cota_superior: number;
  brecha_viajes: number;
};

type MedicionTemporal = {
  network_id: string;
  periodo: Periodo;
  viajes: number;
  viajes_cubiertos: number;
  pct_viajes_cubiertos: number | null;
};

export type EstacionRed = { network_id: string; station_id: string; lon: number; lat: number };

export type Variacion = {
  network_id: string;
  pct_mes: number;
  pct_dia_min: number;
  fecha_min: string;
  pct_dia_max: number;
  fecha_max: string;
  pct_dia_desviacion: number;
  dias_bajo_objetivo: number;
  correlacion_viajes_cobertura: number;
  pct_franja_min: number;
  franja_min: string;
  [semana: `pct_semana_${number}`]: number;
};

export type DatosValidacion = {
  seleccionada: string;
  objetivo_pct: number;
  radios_principales: number[];
  huella_redes: string;
  periodos: Record<Periodo, { inicio: string; fin: string; dias: number; viajes: number; viajes_dia: number }>;
  metodos: Record<string, string>;
  redes: RedFinal[];
  estaciones: EstacionRed[];
  geometria: Geometria[];
  peatonal: Peatonal[];
  ejemplos: CasoPeatonal[];
  sectores: SectorMapa[];
  grafos: {
    periodo: Periodo;
    sector: Exclude<Sector, "ambos">;
    nodos: number;
    tramos: number;
    margen_min_m: number;
    extremos_sin_enlace: number;
    estaciones_sector: number;
    estaciones_sin_enlace: number;
  }[];
  enlace_max_m: number;
  peatonal_radios: (Pick<Peatonal, "network_id" | "periodo" | "sector" | "viajes_comparables" |
    "pct_linea" | "pct_a_pie" | "linea_cubiertos" | "a_pie_cubiertos"> & { radio_m: number })[];
  diaria: (MedicionTemporal & { fecha: string })[];
  semanas: (MedicionTemporal & { semana: number; desde: string; hasta: string })[];
  franjas: (MedicionTemporal & { tipo_dia: string; franja: string })[];
  variacion: Variacion[];
  barrido: Barrido[];
  lscp: ResultadoSolver[];
  solver: ResultadoSolver[];
  lscp_audit: AuditoriaLSCP[];
  mclp_audit: AuditoriaMCLP[];
};

function leerRuta(ruta: string) {
  // El primer tramo era el periodo; se conserva para que los enlaces antiguos sigan funcionando.
  const [, sector, id] = ruta.split("/");
  return {
    periodo: "mes" as Periodo,
    sector: (sector === "tiber" || sector === "termini" ? sector : "ambos") as Sector,
    redId: id ?? "",
    candidatoId: null as string | null,
  };
}

export function enlaceValidacion(periodo: Periodo, sector: Sector, networkId: string) {
  return ["#", "mapa", "validacion", periodo, sector, networkId].join("/");
}

export function useValidacionRed(activa = true, ruta = "") {
  const { datos, error } = useDatos<DatosValidacion>("fase1/t30_validacion_red", activa);
  const t24 = useDatos<DatosT24>("fase1/t24_candidatos", activa);
  const [sel, cambiar] = useState(() => leerRuta(ruta));
  useEffect(() => cambiar(leerRuta(ruta)), [ruta]);
  const red = datos?.redes.find((r) => r.network_id === (sel.redId || datos.seleccionada))
    ?? datos?.redes.find((r) => r.network_id === datos.seleccionada);
  const geo = datos?.geometria.find((r) => r.network_id === red?.network_id && r.periodo === sel.periodo);
  const pie = datos?.peatonal.find((r) => r.network_id === red?.network_id && r.periodo === sel.periodo && r.sector === sel.sector);
  const caso = datos?.ejemplos.find((r) => r.network_id === red?.network_id && r.periodo === sel.periodo && r.sector === sel.sector);
  const visibles = useMemo(() => datos?.sectores.filter((s) => sel.sector === "ambos" || sel.sector === s.id) ?? [],
    [datos, sel.sector]);
  const marcadores = useMemo<Marcador[]>(() => {
    if (!activa || !red || !datos) return [];
    // Las redes del estudio de ubicación usan candidatos finos que no están en el catálogo de T24.
    const catalogo = new Map(t24.datos?.candidatos.map((c) => [c.candidate_id, c]) ?? []);
    return datos.estaciones.filter((e) => e.network_id === red.network_id)
      .map((e) => ({ candidato: catalogo.get(e.station_id) ?? candidatoDeEstacion(e), grupo: "finalista" }));
  }, [activa, red, datos, t24.datos]);
  const elegido = marcadores.find((m) => m.candidato.candidate_id === sel.candidatoId)?.candidato;
  const elegir = useCallback((id: string | null) => cambiar((s) => ({ ...s, candidatoId: id })), []);
  const cambiarSector = useCallback((sector: Sector) => cambiar((s) => ({ ...s, sector, candidatoId: null })), []);

  return {
    datos, error: error ?? t24.error, red, geo, pie, caso, visibles, marcadores, elegido,
    periodo: sel.periodo, sector: sel.sector, elegir, cambiarSector,
    cambiarPeriodo: (periodo: Periodo) => cambiar((s) => ({ ...s, periodo })),
    cambiarRed: (redId: string) => cambiar((s) => ({ ...s, redId, candidatoId: null })),
  };
}

export type EstadoValidacion = ReturnType<typeof useValidacionRed>;

function candidatoDeEstacion(e: EstacionRed): Candidato {
  return {
    candidate_id: e.station_id, lat: e.lat, lon: e.lon, lat_centro: e.lat, lon_centro: e.lon, contorno: [],
    origenes: 0, destinos: 0, extremos: 0, posicion: "extremo_en_tierra", alerta_rio: false, alerta_via: false,
    recorte_osm: false, en_rio: false, incluido_barrido: true, d_vecino_m: null, vecinos_en_solape: 0, d_rio_m: null,
    d_via_restringida_m: null, desplazamiento_m: 0, via_cercana: null, d_via_cercana_m: null,
  };
}

export function contornoSector({ nucleo: [o, s, e, n] }: SectorMapa): Punto[] {
  return [[o,s], [e,s], [e,n], [o,n], [o,s]];
}
