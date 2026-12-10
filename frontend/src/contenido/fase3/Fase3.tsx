import { useState } from "react";
import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";
import { useRuta } from "../../ruta";
import { T54 } from "./Balance";
import { T55 } from "./T55";
import { T56 } from "./T56";
import { T57 } from "./T57";
import { T58 } from "./T58";
import { T59 } from "./T59";
import { T60 } from "./T60";
import { T61 } from "./T61";
import { T52, T53 } from "./Solar";
import { T51 } from "./T51";

// Un solo periodo: los 28 días de febrero.
type Periodo = "mes";
type Caso = "ideal" | "cargadores_100" | "cargadores_50" | "cargadores_25";
type Resumen = {
  periodo: Periodo; modelo: "a" | "b"; caso: Caso; llegadas: number; pedida_kwh: number; servida_kwh: number;
  pendiente_kwh: number; aplazada_kwh: number; kwh_dia: number; pico_red_kw: number; p95_red_kw: number;
  fuera_sol_pct: number; estaciones_con_cola: number; horas_con_cola: number; sesiones_en_espera: number;
  espera_media_min: number; espera_max_min: number; simultaneas_max: number;
  "pedida_kwh_eta_0.85": number; "pedida_kwh_eta_0.95": number;
};
type Candidata = {
  station_id: string; criterios: string; papel: "elegida" | "alternativa" | "candidata"; anclajes: number; llegadas: number;
  pedida_kwh: number; kwh_dia_media: number; kwh_dia_p95: number; pico_w: number; fuera_sol_pct: number;
  puesto_energia: number; puesto_pico: number; puesto_fuera_sol: number;
  puesto_energia_mes_b: number;
};
type Estacion = {
  periodo: Periodo; station_id: string; anclajes: number; llegadas: number; pedida_kwh: number; kwh_dia_media: number;
  pico_w: number; simultaneas_max: number; fuera_sol_pct: number;
};
type Datos = {
  eta_cargador: number; potencia_bateria_w: number; altura_solar_min: number; minutos: number[]; sol: boolean[];
  resumen: Resumen[]; candidatas: Candidata[]; elegida: string; alternativa: string | null;
  perfil_red: Record<Periodo, number[]>; perfil_estaciones: { periodo: Periodo; station_id: string; w: number[] }[];
  estaciones: Estacion[];
};
// Febrero con el cargador compartido del diseño final y con uno por anclaje (T105-T106).
type CasoCarga = {
  politica: "compartidos" | "anclaje"; etiqueta: string; diseno: boolean; cargadores: number; potencia_instalada_kw: number;
  n_atendido: number; red_ac_kwh: number; kwh_dia: number; pico_red_kw_15min: number; fuera_sol_pct: number;
  soc_min_pct: number; espera_p95_min: number; espera_max_min: number;
};
type CargaCompartida = {
  dias: number; estaciones: number; eta_cargador: number; altura_solar_min: number; casos: CasoCarga[];
  estacion: { station_id: string; nombre: string; direccion: string };
  perfil: { minuto_central: number[]; potencia_kw: number[] };
};

const TAREAS = [
  { id: "t50", titulo: "Demanda por estación", objetivo: "Pasar de las llegadas con energía a curvas de potencia y energía de las estaciones de la red recomendada y elegir la estación que se dimensiona." },
  { id: "t51", titulo: "Emplazamiento", objetivo: "Comparar las tres candidatas de T50 por acceso a pie, suelo libre para una marquesina y sombra de los edificios en febrero, y elegir la estación que se diseña." },
  { id: "t52", titulo: "Producción FV", objetivo: "Obtener con PVWatts v8 la serie horaria de producción de la marquesina de la estación elegida, pasarla al reloj de Roma y comprobar febrero." },
  { id: "t53", titulo: "Contraste solar", objetivo: "Contrastar PVWatts con PVGIS (media, año típico y febrero de 2021) y con pvlib, separando las diferencias de clima de las de modelo." },
  { id: "t54", titulo: "Balance horario", objetivo: "Simular hora a hora la producción solar, la batería y la red de la estación en el lado AC y comprobar que cada hora cierra." },
  { id: "t55", titulo: "Diseño", objetivo: "Comparar números de paneles y las baterías de 0, 4, 8 y 12 kWh con producción de referencia y baja y elegir el diseño para el 90 % y el 95 % de horas autónomas." },
  { id: "t56", titulo: "Carga con el sol", objetivo: "Comparar la carga inmediata con la carga en horas de sol manteniendo una reserva de patinetes listos, con la simulación acoplada de baterías: red, pico, viajes perdidos por batería y carga pendiente al cierre." },
  { id: "t57", titulo: "Previsión", objetivo: "Prever la demanda horaria de recarga con un modelo sencillo por tipo de día y franja, validado con la semana reservada del 22 al 28 de febrero y un error publicado." },
  { id: "t58", titulo: "Año completo", objetivo: "Extrapolar el balance al año típico de PVWatts con escenarios de estacionalidad de la demanda y decir qué meses dejan de ser autónomos." },
  { id: "t59", titulo: "Coste y CO₂", objetivo: "Calcular la inversión y la operación de la estación con precios fechados y con fuente, y el CO₂ evitado frente a cargar con la red italiana." },
  { id: "t60", titulo: "Días difíciles", objetivo: "Probar el diseño con días completos difíciles, una demanda punta un 25 % mayor y una producción solar un 40 % menor, por separado y juntas, con semilla fija." },
  { id: "t61", titulo: "Conclusiones", objetivo: "Resumir las decisiones de la estación de recarga, sus cifras, sus límites y lo que queda por comprobar." },
];
const CASOS: Record<Caso, string> = {
  ideal: "Ideal (carga al llegar)", cargadores_100: "Un cargador por anclaje", cargadores_50: "Mitad de anclajes", cargadores_25: "Cuarta parte",
};
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const COLOR = { red: "#306eae", t50: "#8a94a3", cola: "#a45c2f", sol: "rgba(242, 193, 78, 0.18)" };

export function Fase3() {
  const [, seccion] = useRuta();
  const actual = TAREAS.find((t) => t.id === seccion) ?? TAREAS[0];
  const { datos, error } = useDatos<Datos>("fase3/t50_demanda");
  const { datos: carga } = useDatos<CargaCompartida>("fase3/t106_carga_compartida");
  const periodo: Periodo = "mes";
  const base = datos?.resumen.find((r) => r.periodo === periodo && r.modelo === "a" && r.caso === "cargadores_100");
  const diseno = carga?.casos.find((c) => c.diseno);
  const porAnclaje = carga?.casos.find((c) => c.politica === "anclaje");
  return <>
    <nav className="indice" aria-label="Secciones de la estación de recarga">
      {TAREAS.map((t) => <a href={"#/fase3/" + t.id} key={t.id} aria-current={t.id === actual.id ? "page" : undefined}>
        <span className="id">{t.id.toUpperCase()}</span>{t.titulo}</a>)}
      {actual.id === "t50" && <a href="#/fase3/decisiones">Decisiones</a>}
    </nav>
    {actual.id === "t51" ? <T51 tarea={actual} /> : actual.id === "t52" ? <T52 tarea={actual} /> : actual.id === "t53" ? <T53 tarea={actual} /> : actual.id === "t54" ? <T54 tarea={actual} /> : actual.id === "t55" ? <T55 tarea={actual} /> : actual.id === "t56" ? <T56 tarea={actual} /> : actual.id === "t57" ? <T57 tarea={actual} /> : actual.id === "t58" ? <T58 tarea={actual} /> : actual.id === "t59" ? <T59 tarea={actual} /> : actual.id === "t60" ? <T60 tarea={actual} /> : actual.id === "t61" ? <T61 tarea={actual} /> : <>
    {carga && diseno && porAnclaje && <>
      <p className="cifras-caso">
        Caso de diseño: <b>{diseno.etiqueta.toLowerCase()}</b>, por orden de llegada, en febrero de 2021 con el Modelo A
        (T105–T106). Las gráficas de T50 suponen un cargador en cada anclaje.
      </p>
      <Cifras cifras={[
        { valor: num(diseno.kwh_dia, 2) + " kWh/día", nombre: "Energía desde la red",
          detalle: num(diseno.red_ac_kwh, 0) + " kWh en febrero · " + carga.estaciones + " estaciones · η = " + num(carga.eta_cargador, 2) },
        { valor: num(diseno.pico_red_kw_15min, 2) + " kW", nombre: "Pico de la red",
          detalle: "En 15 min · " + num(diseno.potencia_instalada_kw, 1) + " kW de cargadores (" + num(porAnclaje.potencia_instalada_kw, 1) + " con uno por anclaje)" },
        { valor: pc(diseno.fuera_sol_pct, 1), nombre: "Energía sin sol", detalle: "Sol por debajo de " + carga.altura_solar_min + "°" },
        { valor: carga.estacion.nombre, nombre: "Estación con paneles", detalle: carga.estacion.direccion + " · elegida en T51" },
      ]} />
    </>}
    <Seccion id={actual.id} tarea={actual.id.toUpperCase()} titulo={actual.titulo} responsable="Alejandro Cuevas"
      objetivo={actual.objetivo} valor="Ordena las candidatas por demanda. T51 elige el emplazamiento, y T54 usa el perfil horario del cargador compartido (T106).">
      {!datos || !base ? <Cargando error={error} /> : <>
        <Red datos={datos} periodo={periodo} r={base} carga={carga} />
        <Turno />
        <Estaciones datos={datos} periodo={periodo} />
        <Cola datos={datos} periodo={periodo} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T50_demanda_estaciones.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
    <section className="seccion" id="decisiones">
      <header><div><div className="etiqueta">Estación de recarga</div><h2>Decisiones de T50</h2></div>
        <p>Supuestos con los que se pasa de la energía de los viajes a la potencia que ve la red.</p></header>
      {datos && <TablaDesplegable titulo="Evidencia y efecto en el proyecto" cabeceras={["Decisión", "Evidencia", "Efecto en el proyecto"]}
        filas={[
          ["Sesión a la potencia nominal del patinete", num(datos.potencia_bateria_w, 1) + " W en batería (576 Wh / 7 h); la duración se calcula en ese mismo lado",
            "El perfil ideal en batería coincide con T44"],
          ["Rendimiento del cargador " + num(datos.eta_cargador, 2), "Hipótesis; con 0,95 y 0,85 la energía va de un −5 % a un +6 %", "La energía y la potencia AC son las de batería / η"],
          ["Un cargador por anclaje en T50", "Ninguna sesión espera y el pico es el ideal", "Los cargadores no limitan el análisis de T50; el diseño final los comparte"],
          ...(diseno && porAnclaje ? [[
            "Diseño final: " + diseno.etiqueta.toLowerCase() + " (T105–T106)",
            "Atiende los mismos " + num(diseno.n_atendido) + " viajes de febrero que con uno por anclaje, con " + num(diseno.cargadores) + " cargadores (" +
              num(diseno.potencia_instalada_kw, 1) + " kW frente a " + num(porAnclaje.potencia_instalada_kw, 1) + " kW); espera P95 de " + num(diseno.espera_p95_min, 0) + " min",
            "Pico de la red de " + num(diseno.pico_red_kw_15min, 2) + " kW; el balance de " + carga!.estacion.direccion + " usa este perfil (T113)",
          ]] : []),
          ["Candidata de T50 " + datos.elegida, "Mejor suma de puestos en energía, pico y energía sin sol en febrero",
            "T51 compara tres emplazamientos y T54 dimensiona paneles y batería"],
          ["Alternativa " + (datos.alternativa ?? "—"), "Siguiente en la suma de puestos, con energía parecida", "T51 compara su acceso, superficie y sombra"],
        ]} />}
    </section>
    </>}
  </>;
}

function Red({ datos, periodo, r, carga }: { datos: Datos; periodo: Periodo; r: Resumen; carga: CargaCompartida | null }) {
  const horas = datos.minutos.map((m) => (m + 7.5) / 60);
  const diseno = carga?.casos.find((c) => c.diseno);
  const tramos: { x0: number; x1: number }[] = [];
  datos.sol.forEach((s, i) => {
    if (s && (i === 0 || !datos.sol[i - 1])) tramos.push({ x0: datos.minutos[i] / 60, x1: 24 });
    if (!s && i > 0 && datos.sol[i - 1]) tramos[tramos.length - 1].x1 = datos.minutos[i] / 60;
  });
  return <Bloque titulo="Día medio de la red y horas de sol" queMuestra="Potencia media que piden todas las estaciones a la red eléctrica en cada cuarto de hora, sumadas."
    porQue="La forma de la curva frente a las horas de sol decide cuánta energía tiene que guardar la batería."
    comoLeer={(diseno ? "Línea continua: el diseño final, " + diseno.etiqueta.toLowerCase() + " (T106). Discontinua: T50, un cargador por anclaje. " : "Un cargador por anclaje. ") +
      "Modelo A. La banda amarilla marca las horas con el sol a más de " + datos.altura_solar_min + "° en febrero."}
    conclusiones={[num(r.pedida_kwh, 1) + " kWh para " + num(r.llegadas) + " llegadas: " + num(r.kwh_dia, 2) + " kWh/día. Con η entre 0,85 y 0,95, de " +
      num(r["pedida_kwh_eta_0.95"], 1) + " a " + num(r["pedida_kwh_eta_0.85"], 1) + " kWh.",
      "El " + pc(r.fuera_sol_pct, 0) + " de la energía llega sin sol: la demanda crece por la tarde y alcanza su máximo después de las 17 h, cuando la producción ya cae.",
      "Pico de " + num(r.pico_red_kw, 2) + " kW para toda la red con un cargador por anclaje.",
      ...(diseno ? ["Con el cargador compartido del diseño, " + num(diseno.red_ac_kwh, 1) + " kWh en febrero y un pico de " + num(diseno.pico_red_kw_15min, 2) +
        " kW: la cola de cada estación reparte las cargas en el tiempo."] : [])]}
    fuente={"T50_resumen.csv y T50_estaciones.csv" + (diseno ? "; T105_resumen.csv y T106_perfil_red_febrero.csv" : "")}>
    <Grafica descripcion="Potencia media diaria de la red por cuarto de hora" alto={320} trazas={[
      ...(carga && diseno ? [{
        type: "scatter" as const, mode: "lines" as const, name: "Diseño: 1 cargador por estación", x: carga.perfil.minuto_central.map((m) => m / 60),
        y: carga.perfil.potencia_kw, line: { color: COLOR.red, width: 2.6 },
      }] : []), {
        type: "scatter", mode: "lines", name: "T50: 1 cargador por anclaje", x: horas, y: datos.perfil_red[periodo].map((w) => w / 1000),
        line: carga ? { color: COLOR.t50, width: 1.8, dash: "dash" } : { color: COLOR.red, width: 2.6 },
      }]} capa={{ xaxis: { title: { text: "Hora local de Roma" }, range: [0, 24], dtick: 3 }, yaxis: { title: { text: "kW AC" }, rangemode: "tozero" },
      shapes: tramos.map((t) => ({ type: "rect", xref: "x", yref: "paper", x0: t.x0, x1: t.x1, y0: 0, y1: 1, fillcolor: COLOR.sol, line: { width: 0 }, layer: "below" })) }} />
  </Bloque>;
}

function Estaciones({ datos, periodo }: { datos: Datos; periodo: Periodo }) {
  const [estacion, setEstacion] = useState(datos.elegida);
  const est = datos.estaciones.filter((e) => e.periodo === periodo);
  const perfil = datos.perfil_estaciones.find((p) => p.periodo === periodo && p.station_id === estacion);
  const candidatas = datos.candidatas;
  const el = candidatas.find((c) => c.papel === "elegida")!;
  const alt = candidatas.find((c) => c.papel === "alternativa");
  const destacadas = new Set(candidatas.map((c) => c.station_id));
  return <>
    <Bloque titulo="Energía, pico y demanda sin sol por estación" queMuestra="Cada punto es una estación: energía de febrero frente a su pico en 15 minutos; el color es la parte que llega sin sol."
      porQue="La energía fija los paneles, la parte sin sol la batería y el pico el inversor. La estación que lidera las tres cosas es la cota de diseño."
      comoLeer="Las candidatas son las primeras de febrero en cada criterio. Pulsa un punto para ver su día medio."
      conclusiones={[
        "Se elige " + el.station_id + ": puestos " + el.puesto_energia + ", " + el.puesto_pico + " y " + el.puesto_fuera_sol +
          " en energía, pico y energía sin sol en febrero, con " + pc(el.fuera_sol_pct, 0) + " sin sol.",
        alt ? "La alternativa " + alt.station_id + " pide casi lo mismo (" + num(alt.pedida_kwh, 1) + " frente a " + num(el.pedida_kwh, 1) +
          " kWh); con el Modelo B la primera candidata de T50 queda en el puesto " + el.puesto_energia_mes_b + " de energía. La elección física se documenta en T51." : "",
      ].filter(Boolean)}
      fuente="T50_estaciones.csv y T50_candidatas.csv">
      <Grafica descripcion="Energía frente a pico por estación" alto={360}
        alClic={(e) => { const id = e.points[0]?.customdata; if (typeof id === "string") setEstacion(id); }}
        trazas={[{
          type: "scatter", mode: "markers", x: est.map((e) => e.pedida_kwh), y: est.map((e) => e.pico_w),
          customdata: est.map((e) => e.station_id), text: est.map((e) => e.station_id + "<br>" + e.anclajes + " anclajes · " + num(e.fuera_sol_pct, 0) + " % sin sol"),
          hovertemplate: "%{text}<br>%{x:.2f} kWh · %{y:.0f} W<extra></extra>",
          marker: { size: est.map((e) => (destacadas.has(e.station_id) ? 15 : 8)), color: est.map((e) => e.fuera_sol_pct), colorscale: "Viridis",
            colorbar: { title: { text: "% sin sol" } }, line: { width: est.map((e) => (e.station_id === estacion ? 2.5 : 0)), color: "#d43" } },
        }]} capa={{ xaxis: { title: { text: "Energía de febrero (kWh AC)" } }, yaxis: { title: { text: "Pico en 15 min (W AC)" } } }} />
    </Bloque>
    <div className="loc-controles"><label>Estación
      <select value={estacion} onChange={(e) => setEstacion(e.target.value)}>
        {est.map((e) => <option key={e.station_id} value={e.station_id}>{e.station_id}{e.station_id === datos.elegida ? " · primera candidata T50" : e.station_id === datos.alternativa ? " · segunda candidata T50" : ""}</option>)}
      </select></label></div>
    {perfil && <Grafica descripcion="Día medio de la estación seleccionada" alto={280} trazas={[{
      type: "scatter", mode: "lines", name: estacion, x: datos.minutos.map((m) => (m + 7.5) / 60), y: perfil.w, line: { color: COLOR.red, shape: "hv" },
    }]} capa={{ xaxis: { title: { text: "Hora local de Roma" }, range: [0, 24], dtick: 3 }, yaxis: { title: { text: "W AC" }, rangemode: "tozero" } }} />}
    <TablaDesplegable titulo="Candidatas y su posición en cada criterio" numericas={[2, 3, 4, 5, 6, 7, 8]}
      cabeceras={["Estación", "Papel · criterios", "Anclajes", "kWh febrero", "kWh/día P95", "Pico (W)", "% sin sol", "Puestos E · P · S", "Puesto E con B"]}
      filas={candidatas.map((c) => [c.station_id, c.papel + " · " + c.criterios.replaceAll(";", ", ").replaceAll("_", " "), c.anclajes, num(c.pedida_kwh, 2),
        num(c.kwh_dia_p95, 2), num(c.pico_w, 0), pc(c.fuera_sol_pct, 0), c.puesto_energia + " · " + c.puesto_pico + " · " + c.puesto_fuera_sol,
        c.puesto_energia_mes_b])} />
  </>;
}

type ColaCompartida = {
  modelo: "a" | "b"; llegadas_a_cargar: number; al_momento_pct: number; esperan_pct: number; sin_turno_pct: number;
  espera_p95_min: number; espera_si_esperan_media_min: number; espera_si_esperan_p95_min: number; espera_max_min: number;
  espera_16_20_pct: number; cola_max: number; sesion_media_min: number; cortadas_por_alquiler_pct: number;
  ocupacion_media_pct: number; ocupacion_max_pct: number;
};
type ResumenCompartido = { modelo: "a" | "b"; soc_min_pct: number; rechazos_bateria: number; potencia_cargador_w: number };

// Cómo trabaja el cargador compartido del diseño (T139): turno por orden de llegada en cada estación.
function Turno() {
  const { datos, error } = useDatos<{ resumen: ResumenCompartido[]; cola: ColaCompartida[] }>("fase3/t139_cargador_compartido");
  if (!datos) return <Cargando error={error} />;
  const c = datos.cola.find((x) => x.modelo === "a")!;
  const r = datos.resumen.find((x) => x.modelo === "a")!;
  const llegadas = [
    { nombre: "Empiezan al llegar", valor: c.al_momento_pct, color: COLOR.red },
    { nombre: "Esperan su turno", valor: c.esperan_pct, color: COLOR.cola },
    { nombre: "Se alquilan antes de su turno", valor: c.sin_turno_pct, color: "#8a8f98" },
  ];
  return <Bloque titulo="Cómo funciona el cargador compartido"
    queMuestra={"Qué pasa con las " + num(c.llegadas_a_cargar) + " llegadas de febrero que necesitan carga, con un solo cargador por estación."}
    porQue="Un cargador carga un patinete cada vez. Hay que comprobar que la cola no deja patinetes sin batería para el siguiente viaje."
    comoLeer={"Al anclarse, el patinete carga si el cargador está libre y, si no, espera por orden de llegada. Carga hasta llenarse o hasta que se alquila, y entonces el turno pasa al siguiente. " +
      "Se alquila el patinete con menos batería que llega al destino con la reserva. Modelo A; cada estación pide como mucho " + num(r.potencia_cargador_w, 0) + " W."}
    conclusiones={[
      "Los que esperan lo hacen " + num(c.espera_si_esperan_media_min, 0) + " min de media (P95 de " + num(c.espera_si_esperan_p95_min, 0) + " min); contando todas las llegadas, el P95 es de " +
        num(c.espera_p95_min, 0) + " min. La cola más larga es de " + c.cola_max + " patinetes y la espera más larga, de " + num(c.espera_max_min / 60, 1) + " h.",
      "El " + pc(c.espera_16_20_pct, 0) + " del tiempo de espera es de patinetes que llegan de 16 a 20 h.",
      "Una carga dura " + num(c.sesion_media_min, 0) + " min de media y el cargador está ocupado el " + pc(c.ocupacion_media_pct, 1) + " del tiempo (" + pc(c.ocupacion_max_pct, 0) +
        " en la estación que más lo usa). El " + pc(c.cortadas_por_alquiler_pct, 0) + " de las cargas se corta por un alquiler.",
      "Batería mínima del " + pc(r.soc_min_pct, 1) + " y " + r.rechazos_bateria + " viajes perdidos por batería.",
    ]}
    fuente="T139_cola.csv y T139_resumen.csv">
    <Grafica descripcion="Reparto de las llegadas que necesitan carga" alto={220} trazas={llegadas.map((x) => ({
      type: "bar", orientation: "h", name: x.nombre, x: [x.valor], y: ["Llegadas"], marker: { color: x.color },
      text: [pc(x.valor, 1)], textposition: "inside", hovertemplate: x.nombre + ": %{x:.1f} %<extra></extra>",
    }))} capa={{ barmode: "stack", xaxis: { title: { text: "% de las llegadas que necesitan carga" }, range: [0, 100] },
      yaxis: { showticklabels: false }, legend: { orientation: "h", x: 0, y: 1.25, traceorder: "normal" } }} />
  </Bloque>;
}

function Cola({ datos, periodo }: { datos: Datos; periodo: Periodo }) {
  const t = (Object.keys(CASOS) as Caso[]).map((c) => datos.resumen.find((r) => r.periodo === periodo && r.modelo === "a" && r.caso === c)!);
  const c25 = t[3];
  return <Bloque titulo="Cuántos cargadores hacen falta" queMuestra="Pico de la red y sesiones que esperan según cuántos anclajes tienen cargador."
    porQue="Si cada anclaje carga, la potencia de la estación sale de la simultaneidad real; si se ahorran cargadores, aparecen colas y energía aplazada."
    comoLeer="Las sesiones esperan por orden de llegada y no se interrumpen. La energía pedida es la misma en todos los casos."
    conclusiones={["Con un cargador por anclaje nadie espera: como mucho cargan " + t[1].simultaneas_max + " patinetes a la vez en una estación.",
      "Con la cuarta parte esperan " + num(c25.sesiones_en_espera) + " sesiones en " + c25.estaciones_con_cola + " estaciones, " + num(c25.espera_media_min, 0) +
        " min de media y hasta " + num(c25.espera_max_min, 0) + " min; el pico solo baja de " + num(t[1].pico_red_kw, 2) + " a " + num(c25.pico_red_kw, 2) + " kW."]}
    fuente="T50_resumen.csv">
    <Grafica descripcion="Sesiones en espera según los cargadores" alto={300} trazas={[
      { type: "bar", name: "Sesiones en espera", x: t.map((r) => CASOS[r.caso]), y: t.map((r) => r.sesiones_en_espera), marker: { color: COLOR.cola } },
      { type: "scatter", mode: "lines+markers", name: "Pico de la red (kW)", x: t.map((r) => CASOS[r.caso]), y: t.map((r) => r.pico_red_kw), yaxis: "y2", line: { color: COLOR.red } },
    ]} capa={{ yaxis: { title: { text: "Sesiones" }, rangemode: "tozero" }, yaxis2: { title: { text: "kW" }, overlaying: "y", side: "right", rangemode: "tozero" },
      legend: { orientation: "h", y: -0.25 } }} />
  </Bloque>;
}
