import { useState } from "react";
import type { Data } from "plotly.js-dist-min";
import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, Segmentado, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type XY = [(number | null)[], (number | null)[]];
type Emplazamiento = {
  station_id: string; papel_t50: string; papel: "elegida" | "valida" | "descartada"; direccion: string; anclajes: number;
  stock_inicial: number; stock_diseno: number; pedida_kwh: number; pico_w: number; fuera_sol_pct: number;
  parada: string; parada_modo: string; parada_lineas: string; parada_salidas_dia: number; parada_m: number;
  peatonal_50m_m: number; escaleras_50m: number; libre_m2: number; marquesina_necesaria_m: number; rectangulo_eje_grados: number;
  sombra_base_pct: number; sombra_planta_4m_pct: number; sombra_arboles_pct: number; sombra_mejor_punto_pct: number;
  edificios: number; edificios_por_plantas_pct: number; patrimonio_60m: string | null; patrimonio_m: number | null;
};
type Ficha = {
  station_id: string; network_id: string; direccion: string; lon: number; lat: number; anclajes: number; patinetes_inicio: number; patinetes_diseno: number;
  llegadas: number; pedida_kwh: number; kwh_dia_media: number; kwh_dia_p95: number; pico_w: number; fuera_sol_pct: number;
  parada: string; parada_modo: string; parada_m: number; marquesina_m: number; marquesina_m2: number; sombra_base_pct: number;
  foto_url: string | null; foto_pagina: string | null; foto_autor: string | null; foto_licencia: string | null;
};
type Datos = {
  elegida: string; emplazamientos: Emplazamiento[]; ficha: Ficha;
  planta: Record<string, { edificios: { altura_m: number; xy: XY }[]; libre: XY; marquesina: XY | null }>;
  horizontes: Record<string, number[]>; sol: { acimut: number[]; altura: number[] };
  hipotesis: Record<string, number>;
};

const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const COLORES = ["#306eae", "#d43", "#3a8a4f"];
const corto = (s: string) => s.slice(-9, -4);
// Edificios agrupados por altura para dibujarlos con pocas trazas.
const TRAMOS = [{ hasta: 10, color: "#d9d9d9" }, { hasta: 16, color: "#b0b0b0" }, { hasta: 22, color: "#858585" }, { hasta: 999, color: "#555" }];

export function T51({ tarea }: { tarea: { id: string; titulo: string; objetivo: string } }) {
  const { datos, error } = useDatos<Datos>("fase3/t51_emplazamientos");
  const f = datos?.ficha;
  return <>
    {datos && f && <Cifras cifras={[
      { valor: corto(f.station_id), nombre: "Estación elegida", detalle: f.direccion + " · " + f.station_id },
      { valor: pc(f.sombra_base_pct, 1), nombre: "Sol directo perdido", detalle: "Febrero, por edificios" },
      { valor: f.anclajes + " · " + f.patinetes_inicio, nombre: "Anclajes · patinetes", detalle: f.patinetes_diseno + " patinetes de diseño (T32)" },
      { valor: num(f.pedida_kwh, 1) + " kWh", nombre: "Demanda de febrero", detalle: "Pico de " + num(f.pico_w, 0) + " W AC (T50)" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Compara tres ubicaciones para la red de referencia de 300 m. La instalación queda pendiente de comprobar el paso peatonal y los condicionantes del sitio.">
      {!datos || !f ? <Cargando error={error} /> : <>
        <Planta datos={datos} />
        <Horizonte datos={datos} />
        <FichaEstacion f={f} />
        <TablaDesplegable titulo="Comparación de las tres candidatas" numericas={[2, 3, 4, 5, 6, 7, 8, 9]}
          cabeceras={["Estación", "Papel T50 → T51", "Anclajes", "kWh febrero", "Parada (m)", "Suelo libre (m²)", "Sombra base", "4 m/planta", "Mejor punto", "Patrimonio (m)"]}
          filas={datos.emplazamientos.map((e) => [e.station_id, e.papel_t50 + " → " + e.papel, e.anclajes, num(e.pedida_kwh, 2), num(e.parada_m, 0),
            num(e.libre_m2, 0), pc(e.sombra_base_pct, 1), pc(e.sombra_planta_4m_pct, 1), pc(e.sombra_mejor_punto_pct, 1),
            e.patrimonio_m == null ? "—" : num(e.patrimonio_m, 0) + " · " + e.patrimonio_60m])} />
        <TablaDesplegable titulo="Hipótesis" cabeceras={["Hipótesis", "Valor", "Fuente"]} filas={[
          ["Altura por planta", num(datos.hipotesis.altura_planta_m, 1) + " m (" + num(datos.hipotesis.altura_planta_sensibilidad_m, 1) + " m en sensibilidad)",
            "2,70 m libres del D.M. Sanità 5/7/1975 más forjado; 4 m, hipótesis para edificios históricos"],
          ["Edificios sin plantas en OSM", "Mediana de plantas del entorno; Coliseo 48,5 m", "Hipótesis; Coliseo, 48,50 m (Platner y Ashby, 1929)"],
          ["Calzada", "Ancho de OSM o 2 carriles de 2,75–3,25 m", "D.M. 5/11/2001, ap. 3.4.2 (sin comprobar en el original); 3,25 m y número de carriles, hipótesis"],
          ["Marquesina", num(datos.hipotesis.fondo_marquesina_m, 1) + " m de fondo, " + num(datos.hipotesis.paso_anclaje_m, 1) + " m por anclaje, cubierta a " +
            num(datos.hipotesis.altura_marquesina_m, 1) + " m", "Hipótesis de diseño"],
          ["Peso del sol", "Directa de cielo despejado sobre plano horizontal, cada 10 min", "Meinel y Meinel (1976)"],
          ["Regla de elección", "Menor sombra entre las que cumplen acceso y superficie; empate a menos de " + datos.hipotesis.margen_sombra_pp + " puntos → más energía",
            "Fijada antes de comparar"],
        ]} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T51_emplazamientos.ipynb"}>Notebook ejecutado y resultados</a> · Datos © OpenStreetMap contributors (ODbL)</p>
      </>}
    </Seccion>
  </>;
}

function Planta({ datos }: { datos: Datos }) {
  const [estacion, setEstacion] = useState(datos.elegida);
  const p = datos.planta[estacion];
  const e = datos.emplazamientos.find((x) => x.station_id === estacion)!;
  const trazas: Data[] = [{ type: "scatter", mode: "lines", x: p.libre[0], y: p.libre[1], fill: "toself", fillcolor: "rgba(120, 190, 100, 0.3)",
    line: { width: 0 }, name: "Suelo libre", hoverinfo: "skip" }];
  let previo = 0;
  for (const t of TRAMOS) {
    const ed = p.edificios.filter((b) => b.altura_m > previo && b.altura_m <= t.hasta);
    if (ed.length) trazas.push({ type: "scatter", mode: "lines", x: ed.flatMap((b) => b.xy[0]), y: ed.flatMap((b) => b.xy[1]), fill: "toself",
      fillcolor: t.color, line: { color: "#444", width: 0.5 }, name: t.hasta < 999 ? "Edificios ≤ " + t.hasta + " m" : "Edificios > " + previo + " m", hoverinfo: "skip" });
    previo = t.hasta;
  }
  if (p.marquesina) trazas.push({ type: "scatter", mode: "lines", x: p.marquesina[0], y: p.marquesina[1], fill: "toself", fillcolor: "#d43",
    line: { color: "#d43" }, name: "Marquesina mínima" });
  trazas.push({ type: "scatter", mode: "markers", x: [0], y: [0], marker: { color: "#306eae", size: 11 }, name: "Estación" });
  return <Bloque titulo="Planta de cada candidata" queMuestra="Edificios de OpenStreetMap en un cuadrado de 120 m con la estación en el centro, el suelo libre de edificios y calzada a menos de 25 m y la marquesina mínima."
    porQue="La marquesina tiene que caber en la acera y quedar lejos de las fachadas que dan sombra hacia el sur."
    comoLeer="Coordenadas en metros con el norte arriba. Los grises más oscuros son edificios más altos."
    conclusiones={[e.station_id + ": " + pc(e.sombra_base_pct, 1) + " del sol directo de febrero perdido; marquesina de " + num(e.marquesina_necesaria_m, 1) +
      " m para " + e.anclajes + " anclajes en " + num(e.libre_m2, 0) + " m² libres.",
      "El suelo libre cartográfico excluye edificios y calzada. Queda por comprobar el paso peatonal libre y la ocupación real de la acera."]}
    fuente="T51_emplazamientos.csv · osm_emplazamiento_*.json.gz">
    <Segmentado etiqueta="Candidata" valor={estacion} cambiar={setEstacion}
      opciones={datos.emplazamientos.map((x) => ({ valor: x.station_id, texto: corto(x.station_id) + (x.papel === "elegida" ? " · elegida" : "") }))} />
    <Grafica descripcion="Planta de la candidata con edificios, suelo libre y marquesina" alto={420} trazas={trazas}
      capa={{ xaxis: { range: [-60, 60], title: { text: "m al este" }, zeroline: false }, yaxis: { range: [-60, 60], scaleanchor: "x", title: { text: "m al norte" }, zeroline: false },
        legend: { orientation: "h", y: -0.2 } }} />
  </Bloque>;
}

function Horizonte({ datos }: { datos: Datos }) {
  const az = Array.from({ length: 360 }, (_, i) => i + 0.5);
  const trazas: Data[] = datos.emplazamientos.map((e, i) => ({
    type: "scatter", mode: "lines", x: az, y: datos.horizontes[e.station_id], line: { color: COLORES[i % 3], shape: "hvh", width: e.papel === "elegida" ? 2.6 : 1.4 },
    name: corto(e.station_id) + " · " + pc(e.sombra_base_pct, 0) + (e.papel === "elegida" ? " · elegida" : ""),
  }));
  trazas.push({ type: "scatter", mode: "markers", x: datos.sol.acimut, y: datos.sol.altura, marker: { color: "rgba(242, 160, 30, 0.25)", size: 3 },
    name: "Sol en febrero", hoverinfo: "skip" });
  const el = datos.emplazamientos.find((e) => e.papel === "elegida")!;
  const otras = datos.emplazamientos.filter((e) => e.papel !== "elegida");
  return <Bloque titulo="Horizonte de edificios y trayectoria del sol" queMuestra="Altura angular de los edificios vista desde la cubierta de la marquesina en cada dirección, frente a las posiciones del sol en febrero."
    porQue="El sol de febrero no sube de 40°: una fachada de cinco plantas al sur, a pocos metros, lo tapa casi todo el día."
    comoLeer="Los puntos naranjas por debajo de la línea de una candidata son sol que no llega a su marquesina."
    conclusiones={["La elegida pierde " + pc(el.sombra_base_pct, 1) + " (" + pc(el.sombra_planta_4m_pct, 1) + " con 4 m por planta); " +
      otras.map((o) => corto(o.station_id) + " pierde " + pc(o.sombra_base_pct, 0) + " (" + pc(o.sombra_planta_4m_pct, 0) + ")").join(" y ") + ".",
      "En los puntos más soleados muestreados, las otras candidatas pierden " + otras.map((o) => pc(o.sombra_mejor_punto_pct, 0)).join(" y ") + ". El ensayo evalúa puntos de la cubierta y radiación directa de cielo despejado."]}
    fuente="T51_horizonte.csv">
    <Grafica descripcion="Horizonte de edificios y posiciones del sol" alto={340} trazas={trazas}
      capa={{ xaxis: { range: [60, 300], dtick: 30, title: { text: "Acimut (grados desde el norte)" } }, yaxis: { range: [0, 70], title: { text: "Altura (grados)" } },
        legend: { orientation: "h", y: -0.25 } }} />
  </Bloque>;
}

function FichaEstacion({ f }: { f: Ficha }) {
  return <article className="bloque">
    <h3>Ficha de la estación {f.station_id}</h3>
    <div className="bloque-cuerpo">
      <div className="bloque-grafica">
        {f.foto_url && <figure><img src={f.foto_url} alt={"Entorno de la estación " + f.station_id} style={{ maxWidth: "100%" }} loading="lazy" />
          <figcaption>{f.foto_autor} · {f.foto_licencia} · <a href={f.foto_pagina ?? undefined}>Wikimedia Commons</a></figcaption></figure>}
      </div>
      <aside className="bloque-explicacion">
        <ul>
          <li>{f.direccion} · {num(f.lat, 5)}, {num(f.lon, 5)}</li>
          <li>Red de referencia de 300 m · {f.network_id}</li>
          <li>{f.anclajes} anclajes · {f.patinetes_inicio} patinetes al inicio ({f.patinetes_diseno} de diseño)</li>
          <li>{num(f.llegadas)} llegadas y {num(f.pedida_kwh, 2)} kWh AC en febrero ({num(f.kwh_dia_media, 2)} kWh/día, P95 {num(f.kwh_dia_p95, 2)})</li>
          <li>Pico de {num(f.pico_w, 0)} W AC · {pc(f.fuera_sol_pct, 0)} de la energía sin sol</li>
          <li>Marquesina mínima de {num(f.marquesina_m, 1)} m ({num(f.marquesina_m2, 0)} m²) · {pc(f.sombra_base_pct, 1)} de sol directo perdido</li>
          <li>{f.parada_modo} {f.parada} a {num(f.parada_m, 0)} m</li>
        </ul>
      </aside>
    </div>
  </article>;
}
