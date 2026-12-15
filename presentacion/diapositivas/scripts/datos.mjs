// Reúne en src/datos.json las cifras de las diapositivas (van dentro del HTML). Para las cifras, lee lo
// que generan los notebooks (resultados/tablas y frontend/public/datos) y las cifras que
// memoria/generar_cifras.py saca de esas tablas (memoria/generado/cifras.tex), así que se
// regenera con ellos y cada cifra sale con el mismo redondeo que en la memoria.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
const TABLAS = join(RAIZ, "resultados", "tablas");
const WEB = join(RAIZ, "frontend", "public", "datos");

// CSV con comillas opcionales; convierte a número lo que lo es.
function csv(ruta) {
  const filas = [];
  let campo = "", fila = [], comillas = false;
  const texto = readFileSync(ruta, "utf8").replace(/^﻿/, "");
  for (let i = 0; i < texto.length; i++) {
    const c = texto[i];
    if (comillas) {
      if (c === '"' && texto[i + 1] === '"') { campo += '"'; i++; }
      else if (c === '"') comillas = false;
      else campo += c;
    } else if (c === '"') comillas = true;
    else if (c === ",") { fila.push(campo); campo = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && texto[i + 1] === "\n") i++;
      fila.push(campo); filas.push(fila); fila = []; campo = "";
    } else campo += c;
  }
  if (campo || fila.length) { fila.push(campo); filas.push(fila); }
  const [cab, ...resto] = filas.filter((f) => f.length > 1 || f[0] !== "");
  const valor = (v) => (v === "True" ? true : v === "False" ? false : v !== "" && !Number.isNaN(Number(v)) ? Number(v) : v);
  return resto.map((f) => Object.fromEntries(cab.map((k, j) => [k, valor(f[j] ?? "")])));
}
const json = (ruta) => JSON.parse(readFileSync(join(WEB, ruta), "utf8"));

// Cifras de la memoria: \defcifra{clave}{valor}, con llaves anidadas (\textminus{}). Los miles
// llevan el mismo espacio fino que num() en tipos.ts.
function cifrasMemoria() {
  const texto = readFileSync(join(RAIZ, "memoria", "generado", "cifras.tex"), "utf8");
  const salida = {};
  const clave = /\\defcifra\{([^}]+)\}\{/g;
  let m;
  while ((m = clave.exec(texto))) {
    let nivel = 1, v = "";
    for (let i = clave.lastIndex; i < texto.length; i++) {
      if (texto[i] === "{") nivel++;
      else if (texto[i] === "}" && --nivel === 0) break;
      v += texto[i];
    }
    salida[m[1]] = v.replace(/\\,/g, " ").replace(/\\textminus\{\}/g, "−").replace(/~/g, " ");
  }
  const raras = Object.entries(salida).filter(([, v]) => v.includes("\\"));
  if (raras.length) throw new Error(`Cifras con LaTeX sin traducir: ${raras.map(([k]) => k).join(", ")}`);
  return salida;
}
const m = cifrasMemoria();
const cifra = (clave) => {
  if (!(clave in m)) throw new Error(`Falta la cifra ${clave} en memoria/generado/cifras.tex`);
  return Number(m[clave].replace(/[ \s]/g, "").replace("−", "-").replace(",", "."));
};
const indicadores = (filas) => Object.fromEntries(filas.map((f) => [f.indicador, f.valor]));

const embudo = csv(join(TABLAS, "exploracion", "T10_embudo.csv"));
const pareto = csv(join(TABLAS, "movilidad", "T28_comparacion.csv"));
const estaciones = csv(join(TABLAS, "movilidad", "T32_estaciones.csv"));
const t20 = indicadores(json("fase1/t20_resumen.json"));
const t31 = json("fase1/t31_asignacion.json");
const t32 = json("fase1/t32_inventario.json");
const t34 = json("fase1/t34_flota.json");
const t30 = json("fase1/t30_validacion_red.json");
const perfil = json("fase0/t12_perfil_horario.json");
const cierre = json("fase1/cierre_movilidad.json");
const consumo = json("fase2/consumo.json");
const t50 = json("fase3/t50_demanda.json");
const t51 = json("fase3/t51_emplazamientos.json").ficha;
const t52 = json("fase3/t52_produccion.json").resumen;
const t55 = json("fase3/t55_disenos.json");
const t56 = json("fase3/t56_carga_solar.json").politicas;
const t58 = json("fase3/t58_anual.json");
const t59 = json("fase3/t59_coste.json");
const t60 = json("fase3/t60_estres.json");
if (t51.station_id !== t52.station_id || t51.network_id !== t52.network_id) {
  throw new Error("T51 y T52 deben usar el mismo emplazamiento y la misma red");
}

const finalistas = pareto.filter((f) => f.rol);
const recomendada = finalistas.find((f) => f.rol === "recomendada");
const busca = (filas, filtro) => filas.find((f) => Object.entries(filtro).every(([k, v]) => f[k] === v));
const perdida = (red) => cierre.cierres.filter((f) => f.periodo === "mes" && f.red === red).reduce((s, f) => s + f.perdidos - f.recuperados, 0);
const zonas = (red) => {
  const z = cierre.zonas.filter((f) => f.periodo === "mes" && f.prioritaria && f.red === red);
  return z.reduce((s, f) => s + f.pct, 0) / z.length;
};
const ind31 = Object.fromEntries(t31.indicadores.map((f) => [f.indicador, f.atendidos]));
const consumoA = busca(consumo.resumen, { periodo: "mes", modelo: "a" });
const consumoB = busca(consumo.resumen, { periodo: "mes", modelo: "b" });
const recargaBase = busca(t50.resumen, { periodo: "mes", modelo: "a", caso: "cargadores_100" });
const recargaC25 = busca(t50.resumen, { periodo: "mes", modelo: "a", caso: "cargadores_25" });
const candidata = (papel) => {
  const c = t50.candidatas.find((f) => f.papel === papel);
  return { id: c.station_id, kwh: c.pedida_kwh, fuera_sol_pct: c.fuera_sol_pct, puesto_b: c.puesto_energia_mes_b };
};
// Semanas de febrero (1–7, 8–14, 15–21 y 22–28) con el rebalanceo base de T32.
const semanas32 = t32.semanas.filter((f) => f.rebalanceo_max === t32.rebalanceo_base);
const peor32 = semanas32.reduce((a, b) => (b.pct_atendidos_cubiertos < a.pct_atendidos_cubiertos ? b : a));
const reb = (politica, limite) => busca(cierre.rebalanceo, { periodo: "mes", politica, limite });
// Tramo de horas de sol del día medio (inicio y fin en horas).
const conSol = t50.minutos.filter((_, i) => t50.sol[i]);

// Rediseño con rutas a pie (T99), su operación (T100) y el stock por tipo de día (T85).
const t99 = csv(join(TABLAS, "movilidad", "T99_comparacion.csv"));
const t100 = Object.fromEntries(csv(join(TABLAS, "movilidad", "T100_comparacion.csv")).map((f) => [f.escenario, f]));
const t85 = csv(join(TABLAS, "movilidad", "T85_comparacion.csv"));
const operacion = (f) => ({ estaciones: f.estaciones, flota: f.flota, anclajes: f.anclajes, cubiertas: f.cubiertas,
  atendidos: f.n_atendido, pct: f.pct_atendidos_cubiertos, sin_patinete: f.n_sin_patinete, sin_anclaje: f.n_sin_anclaje,
  traslados: f.patinetes_movidos, km: f.km_rebalanceo });
const red99 = (criterio, escenario) => {
  const f = busca(t99, { criterio, escenario });
  return { estaciones: f.estaciones, pct: f.pct_cubiertas, extremos: f.pct_extremos_cubiertos, cumple: f.cumple_objetivo };
};
const stock85 = (politica) => operacion(busca(t85, { politica, escenario: "t99_102_500_dimensionada" }));
// Matriz de T101 si ya existe (los resultados se congelan el 10/12); si no, la diapositiva lo indica.
const ruta101 = ["T101_matriz", "T101_cobertura"].map((n) => join(TABLAS, "movilidad", `${n}.csv`)).find(existsSync);
const t101 = ruta101 ? csv(ruta101).filter((f) => f.meta_viajes_pct !== "" && f.meta_viajes_pct !== undefined).map((f) => ({
  distancia: f.distancia, umbral: f.umbral_m, meta: f.meta_viajes_pct, estado: f.estado,
  estaciones: f.estaciones === "" ? null : f.estaciones, pct: f.pct_cubiertas === "" ? null : f.pct_cubiertas,
  flota: f.flota === "" || f.flota === undefined ? null : f.flota, anclajes: f.anclajes === "" || f.anclajes === undefined ? null : f.anclajes,
})) : null;
// T102: cargadores compartidos por estación y aporte solar en la red de 102 estaciones.
const ruta102 = join(TABLAS, "movilidad", "T102_comparacion.csv");
const t102c = existsSync(ruta102) ? csv(ruta102) : null;
const t102s = existsSync(join(TABLAS, "movilidad", "T102_solar.csv")) ? csv(join(TABLAS, "movilidad", "T102_solar.csv")) : null;
const t105 = csv(join(TABLAS, "estacion_recarga", "T105_resumen.csv"));
const cargaFebrero = busca(t105, { escenario: "febrero", politica: "compartidos" });
const curvaCompartida = csv(join(TABLAS, "estacion_recarga", "T106_perfil_red_febrero.csv"));
const fila102 = (escenario, politica, periodo = "febrero") => {
  const f = busca(t102c, { escenario, politica, periodo });
  return { cargadores: f.cargadores, potencia_kw: f.potencia_instalada_kw, pico_kw: f.pico_carga_kw_horario,
    atendidos: f.n_atendido, sin_bateria: f.sin_bateria };
};
const red102 = (escenario, nombre) => ({
  nombre, estaciones: busca(t102c, { escenario, politica: "ajustada", periodo: "febrero" }).estaciones,
  anclaje: fila102(escenario, "por_anclaje"), ajustada: fila102(escenario, "ajustada"),
  alta: fila102(escenario, "ajustada", "alta_demanda"),
});
const solar102 = (clima, suministro, periodo = "febrero") =>
  busca(t102s, { escenario: "pie_r500_84", politica: "ajustada", periodo, clima, suministro }).red_sitio_kwh;
const cargadores = t102c && t102s ? {
  servicio_anual_pct: busca(t105, { escenario: "plana", politica: "compartidos" }).pct_atendidos_cubiertos,
  servicio_estres_pct: busca(t105, { escenario: "plana_alta_demanda", politica: "compartidos" }).pct_atendidos_cubiertos,
  redes: [red102("recta_r300_referencia", "Oficial, 300 m en recta"), red102("pie_r500_84", "84 % a 500 m a pie"),
    red102("pie_r500_95", "95 % a 500 m a pie")],
  sol_pico: { antes: fila102("pie_r500_84", "ajustada").pico_kw, despues: fila102("pie_r500_84", "sol_reserva").pico_kw },
  solar: { red: solar102("normal", "red"), directa: solar102("normal", "solar_red"), bateria: solar102("normal", "solar_bateria_red"),
    peor: solar102("poco_sol", "solar_bateria_red", "alta_demanda") },
} : null;

// Sombra de invierno de las tres candidatas (T51) y día medio de la estación elegida (T54).
const candidatas = json("fase3/t51_emplazamientos.json").emplazamientos.map((e) => ({
  direccion: e.direccion, sombra: e.sombra_base_pct, elegida: e.papel === "elegida" }));
const t54h = json("fase3/t54_balance.json").hora;
const diasT54 = t54h.t.length / 24;
const mediaHora = (k) => Array.from({ length: 24 }, (_, h) => {
  let s = 0;
  for (let d = 0; d < diasT54; d++) s += t54h[k][d * 24 + h];
  return s / diasT54;
});
const dia = { solar: mediaHora("solar"), demanda: mediaHora("demanda"), bateria: mediaHora("b_fin"),
  util: json("fase3/t54_balance.json").bateria.util_kwh };

// Precio de cada hora en 2025 (T140 y T137): el PUN medio por hora del día, lo que produce un panel
// sin sombra a esa hora y la carga de toda la red al llegar y en las 8 horas más baratas.
const t140h = csv(join(TABLAS, "estacion_recarga", "T140_precio_hora.csv"));
const t137h = csv(join(TABLAS, "estacion_recarga", "T137_perfil_hora.csv"));
if (t140h.length !== 24 || t137h.length !== 24) throw new Error("T140 y T137 deben tener las 24 horas");
if (t137h.some((f, h) => Math.abs(f.precio_eur_mwh - t140h[h].pun_eur_mwh) > 0.01)) throw new Error("T137 y T140 usan precios distintos");
const precioHora = {
  pun: t140h.map((f) => f.pun_eur_mwh),
  sol: t140h.map((f) => f.produccion_kwh_kwp),
  carga_llegar: t137h.map((f) => f.actual),
  carga_baratas: t137h.map((f) => f["8h_1c"]),
};
// La media de la carga de un día tiene que ser la de febrero de la memoria (578 kWh en 28 días).
if (Math.abs(precioHora.carga_llegar.reduce((a, b) => a + b, 0) * 28 - cifra("carga_feb_kwh")) > 2) throw new Error("Carga diaria de T137 distinta de la de febrero");

// Decisiones de ubicación: separación mínima, acercamiento al transporte público y tiempo a pie.
const decision = csv(join(TABLAS, "movilidad", "T28_ubicacion_decision.csv"));
const acc = csv(join(TABLAS, "movilidad", "T28_ubicacion_accesible.csv"));
const accRes = Object.fromEntries(csv(join(TABLAS, "movilidad", "T28_ubicacion_accesible_resumen.csv")).map((f) => [f.momento, f]));
const radios15 = csv(join(TABLAS, "exploracion", "T15_radios_acceso.csv"));
const junto = acc.filter((f) => f.motivo === "hacia la parada");
const mediana = (xs) => { const o = [...xs].sort((a, b) => a - b); const m = o.length / 2; return o.length % 2 ? o[Math.floor(m)] : (o[m - 1] + o[m]) / 2; };
const decisiones = {
  separacion: recomendada.separacion_m,
  solape: recomendada.pct_area_solapada,
  anterior: { k: busca(decision, { network_id: "lscp_r300_k159" }).estaciones, solape: busca(decision, { network_id: "lscp_r300_k159" }).pct_area_solapada },
  transporte: {
    junto: junto.length,
    metro: junto.filter((f) => ["metro", "tren"].includes(f.parada_objetivo_modo)).length,
    tranvia: junto.filter((f) => f.parada_objetivo_modo === "tranvía").length,
    bus: junto.filter((f) => f.parada_objetivo_modo === "autobús").length,
    mediana_m: mediana(junto.map((f) => f.parada_objetivo_despues_m)),
    peatonal: acc.filter((f) => f.tipo_lugar === "peatonal").length,
    a100: accRes.despues.estaciones_parada_100m,
    a100_antes: accRes.antes.estaciones_parada_100m,
  },
  pie: Object.fromEntries(radios15.map((f) => [f.radio_m, f.pct_t_pie_supera_viaje_medio])),
  rodeo: indicadores(csv(join(TABLAS, "exploracion", "T15_resumen.csv"))).rodeo_mediana,
  // Revisión a pie de calle con los edificios de OSM (movilidad/edificios_web.py).
  calle: (() => {
    const t = csv(join(TABLAS, "movilidad", "T28_ubicacion_edificios.csv"));
    const dentro = t.filter((f) => f.dentro_edificio);
    return {
      estaciones: t.length,
      dentro_antes: t.filter((f) => f.dentro_edificio_antes).length,
      dentro: dentro.length,
      bajo_cubierta: dentro.filter((f) => f.edificio_tipo === "roof").length,
      revisar: dentro.filter((f) => f.edificio_tipo !== "roof").map((f) => f.estacion),
      libre_mediana: mediana(t.map((f) => f.libre_15m_pct)),
    };
  })(),
};

// Objetivo de viajes del 82 al 86 %: estaciones y orígenes y destinos a 300 m (norma: 90 %).
const objetivos = csv(join(TABLAS, "movilidad", "T28_ubicacion_objetivo.csv")).map((f) => ({
  objetivo: f.objetivo_pct, k: f.k, cota: f.cota_inferior, viajes: f.pct_viajes_cubiertos, extremos: f.pct_extremos_cubiertos, cumple: f.cumple_norma,
}));
// Subir la meta de viajes con el mismo criterio (300 m en recta), dimensionando cada red al 95 %.
const t101b = csv(join(TABLAS, "movilidad", "T101_beneficio.csv"));
const meta101 = (opcion) => {
  const f = busca(t101b, { opcion });
  return { estaciones: f.estaciones, atendidos: f.n_atendido, flota: f.flota, anclajes: f.anclajes };
};
const metas = { actual: meta101("recta_r300_referencia:archivado"), m90: meta101("recta_r300_90:fijo"), m95: meta101("recta_r300_95:fijo") };
if (metas.actual.estaciones !== cifra("red_estaciones")) throw new Error("T101 y la memoria no usan la misma red");
// Sombra de invierno en cada estación (T109).
const fv = new Map(csv(join(TABLAS, "estacion_recarga", "T109_estaciones.csv")).map((f) => [f.station_id, f]));
if (estaciones.some((e) => !fv.has(e.station_id))) throw new Error("T109 no tiene todas las estaciones de T32");
// Energía media de un viaje: la del mes entre los viajes elegibles; cuadra con el % de batería de la memoria.
const whViaje = (1000 * cifra("consumo_obs_a")) / embudo.at(-1).quedan;
if (Math.abs((100 * whViaje) / 576 - cifra("consumo_viaje_bateria_pct")) > 0.05) throw new Error("Energía por viaje distinta de la memoria");

const datos = {
  m,
  objetivos,
  metas,
  decisiones,
  candidatas,
  dia,
  precioHora,
  cargadores,
  acogida: json("fase1/t92_comparacion.json"),
  peatonal: {
    actual: red99("r500", "T86"),
    redisenos: ["r300", "r400", "r500"].map((c) => ({ criterio: c, radio: Number(c.slice(1)), mismo: red99(c, 128),
      variable: red99(c, t99.some((f) => f.criterio === c && f.escenario === "objetivo") ? "objetivo" : "ampliada") })),
    recta: operacion(t100.actual_300_recta),
    actual_pie: operacion(t100.actual_500_dimensionada),
    nueva: operacion(t100.t99_102_500_dimensionada),
    stock_fijo: stock85("unico"),
    stock_tipo: stock85("por_tipo"),
  },
  soluciones: t101,
  conclusiones: json("fase3/t61_conclusiones.json").conclusiones.map((t) => t.replace(/\s*\(T\d+(–T\d+)?\)/g, "")),
  consumo: {
    a_wh_km: busca(consumo.fisico, { periodo: "mes" }).a_wh_km,
    wh_viaje: whViaje,
    a_kwh_dia: consumoA.kwh_dia,
    b_kwh_dia: consumoB.kwh_dia,
    cambia_estacion: consumoA.estacion_energia_max !== consumoB.estacion_energia_max,
  },
  recarga: {
    horas: curvaCompartida.map((f) => f.minuto_central / 60),
    mes: curvaCompartida.map((f) => f.potencia_kw),
    estaciones: estaciones.length,
    sol: [conSol[0] / 60, (conSol.at(-1) + 15) / 60],
    altura_sol: t50.altura_solar_min,
    eta: t50.eta_cargador,
    kwh_dia: recargaBase.kwh_dia,
    pico_kw: recargaBase.pico_red_kw,
    fuera_sol_pct: 100 * cargaFebrero.fuera_sol_ac_kwh / cargaFebrero.red_ac_kwh,
    simultaneas: recargaBase.simultaneas_max,
    espera_c25: recargaC25.sesiones_en_espera,
    espera_c25_min: recargaC25.espera_media_min,
    elegida: candidata("elegida"),
    alternativa: candidata("alternativa"),
  },
  emplazamiento: {
    id: t51.station_id, direccion: t51.direccion, sombra: t51.sombra_base_pct, demanda: t51.pedida_kwh,
    anclajes: t51.anclajes, modulos: t52.modulos_marquesina_minima, kwp: t52.kwp_marquesina_minima,
    febrero_kwh_kwp: t52.feb_ac_kwh_kwp,
  },
  diseno: {
    modulos: t55.ficha.modulos, kwp: t55.ficha.kwp, m2: t55.ficha.m2_modulos, bateria: t55.ficha.bateria_nominal_kwh,
    bateria_util: t55.ficha.bateria_util_kwh, bateria_kw: t55.ficha.bateria_kw, autonomia_baja: t55.ficha.autonomia_baja_pct,
    red_baja: t55.ficha.red_baja_kwh, vertido: t55.ficha.vertido_ref_kwh,
    sin_bateria_max: Math.max(...t55.disenos.filter((f) => String(f.bateria) === "0" && f.produccion === "referencia").map((f) => f.autonomia_horas_pct)),
    util_95: busca(t55.capacidad_minima, { produccion: "baja", modulos: 1, objetivo_pct: 95 }).util_min_kwh,
    util_dic: Math.max(...t58.capacidad_minima.flatMap((f) => t58.meses.map((m) => f[m]))),
    meses_no_autonomos: busca(t58.resumen, { escenario: "plana", produccion: "baja", bateria: "diseno" }).meses_no_autonomos,
    rechazos_inm: busca(t56, { caso: "inmediata" }).rechazos_bateria, rechazos_res: busca(t56, { caso: "sol_reserva" }).rechazos_bateria,
    aut_inm: busca(t56, { caso: "inmediata" }).sin_bateria_autonomia_pct, aut_res: busca(t56, { caso: "sol_reserva" }).sin_bateria_autonomia_pct,
    inversion: busca(t59.opciones, { opcion: "diseno" }).inversion_eur, anual: busca(t59.opciones, { opcion: "diseno" }).coste_total_eur_anio,
    red_anual: busca(t59.opciones, { opcion: "red" }).coste_total_eur_anio,
    co2: busca(t59.opciones, { opcion: "diseno" })[`co2_evitado_kg_anio_${t59.factor_co2}`],
    eur_kg: busca(t59.opciones, { opcion: "diseno" }).eur_por_kg_co2_evitado,
    estres_kwh: busca(t60.anual, { caso: "ambos" }).sin_servir_kwh, estres_dia: (([, m, dd]) => `${Number(dd)} de ${["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"][Number(m) - 1]}`)(busca(t60.anual, { caso: "ambos" }).peor_dia.split("-")),
  },
  embudo: {
    brutos: embudo[0].quedan,
    elegibles: embudo.at(-1).quedan,
    pasos: embudo.filter((f) => f.excluidos > 0).map((f) => ({ regla: f.regla, descripcion: f.descripcion, excluidos: f.excluidos, quedan: f.quedan })),
    semanas: semanas32.map((f) => ({ semana: f.semana, elegibles: f.solicitudes })),
  },
  perfil: { horas: perfil.horas, laborable: perfil.laborable, fin_de_semana: perfil.fin_de_semana },
  od: {
    viajes: t20.viajes,
    pares: t20.pares_con_viajes,
    pct_intrazonal: t20.pct_viajes_intrazonales,
    pct_top20: t20.pct_viajes_top20_pares,
    asimetria: t20.indice_asimetria,
    asimetria_azar: t20.indice_asimetria_esperado_azar,
  },
  pareto: pareto
    .filter((f) => f.pareto_radio && f.radio_m <= 300)
    .map((f) => ({ id: f.network_id, metodo: f.metodo, radio: f.radio_m, k: f.k, pct: f.pct_viajes_cubiertos })),
  finalistas: finalistas.map((f) => ({ id: f.network_id, rol: f.rol, radio: f.radio_m, k: f.k, pct: f.pct_viajes_cubiertos, p90: f.d_p90_m })),
  red: { id: recomendada.network_id, radio: recomendada.radio_m, k: recomendada.k, pct: recomendada.pct_viajes_cubiertos, p90: recomendada.d_p90_m,
    extremos: recomendada.pct_extremos_cubiertos },
  objetivo: t30.objetivo_pct,
  estaciones: estaciones.map((e) => ({ id: e.station_id, lon: e.lon, lat: e.lat, anclajes: e.anclajes, stock: e.stock_inicial, salidas: e.salidas,
    sombra: fv.get(e.station_id).sombra_base_pct })),
  lineas: t31.pares_top.map((p) => ({ o: p.origen, d: p.destino, n: p.atendidos })),
  asignacion: {
    conciliacion: t31.conciliacion.map((f) => ({ resultado: f.resultado, viajes: f.viajes, pct: f.pct_solicitudes })),
    pct_circulares: ind31.pct_mismo_origen_destino,
    pct_top10: ind31.pct_top10_pares,
    pares: ind31.pares_con_viajes,
    spearman: t31.correlacion_saldo_puntas,
    acceso_medio: t31.acceso.find((f) => f.extremo === "origen" && f.medida === "linea_recta").media_m,
  },
  inventario: {
    flota: t32.resumen.flota,
    anclajes: t32.resumen.anclajes,
    pct: t32.resumen.pct_atendidos_cubiertos,
    cuantil: t32.cuantil,
    rebalanceo: t32.rebalanceo_base,
    sin_desvio: t32.resumen.pct_atendidos_sin_desvio,
    peor_semana: { semana: peor32.semana, pct: peor32.pct_atendidos_cubiertos },
  },
  flota: {
    objetivo: t34.servicio_objetivo,
    minima: t34.flota_minima,
    diseno: t34.flota_diseno,
    anclajes: t34.anclajes,
    rebalanceo: t34.rebalanceo_base,
    curvas: [0, t34.rebalanceo_base].map((reb) => ({
      rebalanceo: reb,
      puntos: t34.curva.filter((f) => f.rebalanceo_max === reb).map((f) => ({ flota: f.flota, pct: f.pct_atendidos_cubiertos, uso: f.viajes_por_patinete_dia })),
    })),
    semanas: t34.comparacion.filter((f) => f.periodo.startsWith("semana"))
      .map((f) => ({ flota: f.flota, semana: Number(f.periodo.split(" ")[1]), pct: f.pct_atendidos_cubiertos })),
  },
  cierre: {
    limite: cierre.limite,
    reb_pct: reb("deficit", cierre.limite).pct_atendidos_cubiertos,
    sin_reb_pct: reb("deficit", 0).pct_atendidos_cubiertos,
    marginal_viajes: reb("beneficio", cierre.limite).n_atendido - reb("deficit", cierre.limite).n_atendido,
    marginal_km: reb("deficit", cierre.limite).km_rebalanceo - reb("beneficio", cierre.limite).km_rebalanceo,
    doble_rechazos: busca(cierre.bateria, { periodo: "mes", caso: "consumo_doble" }).n_sin_bateria,
    sin_recarga_pct: busca(cierre.bateria, { periodo: "mes", caso: "sin_recarga" }).pct_atendidos_cubiertos,
    sin_recarga_dias: busca(cierre.bateria, { periodo: "mes", caso: "sin_recarga" }).dias_hasta_primer_rechazo,
    cambios_equidad: cierre.cambios.filter((c) => c.red === "equidad").length,
    cambios_redundante: cierre.cambios.filter((c) => c.red === "redundante").length,
    equidad_pp: zonas("equidad") - zonas("habitual"),
    perdida_elegida: perdida("habitual"),
    perdida_redundante: perdida("redundante"),
    kwh_dia: busca(cierre.redes, { periodo: "mes", red: "habitual" }).kwh_dia,
    pico_kw: busca(cierre.redes, { periodo: "mes", red: "habitual" }).pico_red_kw,
  },
};

// Fondo del mapa de la lámina de matrices: el Tíber, las murallas Aurelianas, las calles
// principales y los parques de la base de OpenStreetMap que ya usa la web (frontend/public/demo),
// recortados a la zona de las estaciones (con margen a los lados, que la lámina enseña más ancha)
// y simplificados a algo menos de un píxel, para que el HTML no crezca de más.
function fondoRoma() {
  const base = JSON.parse(readFileSync(join(RAIZ, "frontend", "public", "demo", "base", "roma.json"), "utf8"));
  const [ox, oy] = base.origen, e = base.escala;
  const lon = datos.estaciones.map((s) => s.lon), lat = datos.estaciones.map((s) => s.lat);
  const caja = [(Math.min(...lon) - 0.045 - ox) / e, (Math.min(...lat) - 0.006 - oy) / e,
    (Math.max(...lon) + 0.045 - ox) / e, (Math.max(...lat) + 0.006 - oy) / e];
  const dentro = (x, y) => x >= caja[0] && x <= caja[2] && y >= caja[1] && y <= caja[3];
  // Douglas-Peucker sobre una lista plana [x, y, x, y, ...].
  const simplifica = (pts, tol = 15) => {
    const n = pts.length / 2;
    if (n <= 2) return pts;
    const guarda = new Uint8Array(n); guarda[0] = guarda[n - 1] = 1;
    const pila = [[0, n - 1]];
    while (pila.length) {
      const [i, j] = pila.pop();
      const [ax, ay, bx, by] = [pts[2 * i], pts[2 * i + 1], pts[2 * j], pts[2 * j + 1]];
      const largo = Math.hypot(bx - ax, by - ay) || 1;
      let peor = -1, dmax = 0;
      for (let k = i + 1; k < j; k++) {
        const d = Math.abs((bx - ax) * (ay - pts[2 * k + 1]) - (ax - pts[2 * k]) * (by - ay)) / largo;
        if (d > dmax) { dmax = d; peor = k; }
      }
      if (dmax > tol) { guarda[peor] = 1; pila.push([i, peor], [peor, j]); }
    }
    return pts.filter((_, q) => guarda[q >> 1]);
  };
  // Trozos de cada línea que caen dentro de la caja.
  const recorta = (lineas) => lineas.flatMap((l) => {
    const trozos = []; let actual = [];
    for (let k = 0; k < l.length; k += 2) {
      if (dentro(l[k], l[k + 1])) actual.push(l[k], l[k + 1]);
      else { if (actual.length >= 4) trozos.push(actual); actual = []; }
    }
    if (actual.length >= 4) trozos.push(actual);
    return trozos.map((tr) => simplifica(tr));
  });
  const cajaDe = (anillo) => {
    const xs = anillo.filter((_, k) => k % 2 === 0), ys = anillo.filter((_, k) => k % 2 === 1);
    return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
  };
  const toca = ([a, b, c, d]) => a <= caja[2] && c >= caja[0] && b <= caja[3] && d >= caja[1];
  const poligonos = (lista, minimo) => lista
    .filter((pol) => { const k = cajaDe(pol[0]); return toca(k) && (k[2] - k[0]) * (k[3] - k[1]) >= minimo; })
    .map((pol) => pol.map((anillo) => simplifica(anillo)));
  const etiquetas = base.etiquetas.filter((x) => x.tipo === "monumento" && dentro((x.lon - ox) / e, (x.lat - oy) / e))
    .map((x) => ({ nombre: x.nombre, lon: x.lon, lat: x.lat }));
  return {
    origen: base.origen, escala: e, atribucion: base.atribucion,
    rios: recorta(base.rios), murallas: recorta(base.murallas), principales: recorta(base.principales),
    agua: poligonos(base.agua, 0), verde: poligonos(base.verde, 220 * 220), etiquetas,
  };
}
datos.fondo = fondoRoma();

// El reloj toma la duración de cada lámina del guion, enlazada por su identificador.
const guion = readFileSync(join(RAIZ, "presentacion", "guion.md"), "utf8");
const encabezados = [...guion.matchAll(/^#### [IVX]+\. .+$/gm)].map(([linea]) => linea);
const duraciones = encabezados.map((linea) => {
  const entrada = linea.match(/, ([1-9]\d*) s\) <!-- ([a-z0-9-]+) -->$/);
  if (!entrada) throw new Error(`Falta la duración o el identificador de lámina en el guion: ${linea}`);
  return [entrada[2], Number(entrada[1])];
});
if (!duraciones.length || new Set(duraciones.map(([id]) => id)).size !== duraciones.length) {
  throw new Error("El guion necesita un identificador distinto por cada lámina");
}
datos.segundosPorLamina = Object.fromEntries(duraciones);

// Lo que hay que decir en cada lámina (tecla G): el texto de su apartado del guion, hasta el
// siguiente encabezado. Así el guion se escribe una sola vez, en guion.md.
const lineas = guion.replace(/\r\n/g, "\n").split("\n");
datos.guion = {};
lineas.forEach((linea, n) => {
  const cabecera = linea.match(/^#### [IVX]+\. (.+) \((.+), [1-9]\d* s\) <!-- ([a-z0-9-]+) -->$/);
  if (!cabecera) return;
  let fin = n + 1;
  while (fin < lineas.length && !/^#{1,4} /.test(lineas[fin])) fin++;
  // Párrafos separados por líneas en blanco; los enlaces quedan como texto.
  const parrafos = lineas.slice(n + 1, fin).join("\n").split(/\n\s*\n/)
    .map((p) => p.replace(/\s*\n\s*/g, " ").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").trim()).filter(Boolean);
  datos.guion[cabecera[3]] = { quien: cabecera[2], parrafos };
});

// Vídeo de la lámina XIII: los capítulos y lo que se dice en cada uno salen de la tabla de
// guion_demo.md, y la duración, de la cabecera del propio vídeo (caja «mvhd» del MP4).
const guionDemo = readFileSync(join(RAIZ, "presentacion", "guion_demo.md"), "utf8").replace(/\r\n/g, "\n");
const seccionVideo = guionDemo.split(/^## /m).find((s) => s.startsWith("Vídeo en la lámina XIII"));
if (!seccionVideo) throw new Error("Falta el apartado «Vídeo en la lámina XIII» en guion_demo.md");
const tramos = [...seccionVideo.matchAll(/^\| (\d+):(\d\d) \| (.+?) \| (.+?) \|$/gm)].map(
  ([, min, seg, capitulo, dice]) => ({ desde: Number(min) * 60 + Number(seg), capitulo, dice }));
if (!tramos.length || tramos.some((t, k) => k && t.desde <= tramos[k - 1].desde)) {
  throw new Error("La tabla de tramos del vídeo en guion_demo.md está vacía o desordenada");
}
const mp4 = readFileSync(join(RAIZ, "presentacion", "diapositivas", "public", "demo.mp4"));
const mvhd = mp4.indexOf("mvhd");
if (mvhd < 0) throw new Error("demo.mp4 no tiene cabecera mvhd");
const v1 = mp4[mvhd + 4] === 1;
const escalaTiempo = mp4.readUInt32BE(mvhd + (v1 ? 24 : 16));
const unidades = v1 ? Number(mp4.readBigUInt64BE(mvhd + 28)) : mp4.readUInt32BE(mvhd + 20);
datos.demo = { duracion: Math.round((unidades / escalaTiempo) * 10) / 10, tramos };

const salida = join(dirname(fileURLToPath(import.meta.url)), "..", "src", "datos.json");
mkdirSync(dirname(salida), { recursive: true });
writeFileSync(salida, JSON.stringify(datos));
console.log(`datos.json: ${datos.estaciones.length} estaciones, ${datos.pareto.length} redes del frente, ${datos.lineas.length} líneas`);
