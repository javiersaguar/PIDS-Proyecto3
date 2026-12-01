import type { Data } from "plotly.js-dist-min";
import { Grafica } from "../../componentes/Grafica";
import { fecha, FRANJAS, num, pc, TIPO_DIA } from "../../formato";
import { FiltrosValidacion, pp } from "../../localizacion/PanelValidacion";
import { enlaceValidacion, PERIODOS, SECTORES, type DatosValidacion, type EstadoValidacion, type Variacion } from "../../localizacion/validacion";
import { umbralCobertura } from "./ModelosRed";

const RECTAS = "#3e6e98";
const RUTAS = "#277d68";
const RESERVA = "#975738";

function pct(x: number | null) {
  return x == null ? "—" : pc(x);
}

export function AccesoPeatonal({ estado: e }: { estado: EstadoValidacion }) {
  if (!e.datos || !e.red || !e.pie) return null;
  const { datos, red, pie, sector, periodo } = e;
  const curva = datos.peatonal_radios.filter((r) =>
    r.network_id === red.network_id && r.periodo === periodo && r.sector === sector).sort((a, b) => a.radio_m - b.radio_m);
  const ultimoUmbral = curva.at(-1);
  const sectores = datos.peatonal.filter((r) => r.network_id === red.network_id && r.periodo === periodo &&
    (sector === "ambos" || sector === r.sector));
  const casos = datos.ejemplos.filter((c) => c.network_id === red.network_id && c.periodo === periodo &&
    (sector === "ambos" || sector === c.sector));
  const grafos = datos.grafos.filter((g) => g.periodo === periodo && (sector === "ambos" || sector === g.sector));
  const sensibilidad: Data[] = [
    { type: "scatter", mode: "lines+markers", name: "Línea recta", line: { color: RECTAS, dash: "dash" },
      x: curva.map((r) => r.radio_m), y: curva.map((r) => r.pct_linea), customdata: curva.map((r) => r.linea_cubiertos),
      hovertemplate: "%{x} m · %{y:.1f} %<br>%{customdata} viajes cubiertos<extra>%{fullData.name}</extra>" },
    { type: "scatter", mode: "lines+markers", name: "Por calles", line: { color: RUTAS },
      x: curva.map((r) => r.radio_m), y: curva.map((r) => r.pct_a_pie), customdata: curva.map((r) => r.a_pie_cubiertos),
      hovertemplate: "%{x} m · %{y:.1f} %<br>%{customdata} viajes cubiertos<extra>%{fullData.name}</extra>" },
  ];
  const perdidas = [
    { nombre: "Conservan ambos", campo: "a_pie_cubiertos", color: RUTAS },
    { nombre: "Pierden el origen", campo: "pierde_origen", color: "#a96b3d" },
    { nombre: "Pierden el destino", campo: "pierde_destino", color: "#c99058" },
    { nombre: "Pierden ambos", campo: "pierde_ambos", color: "#764b59" },
  ] as const;
  return (
    <>
      <FiltrosValidacion estado={e} />
      <div className="val-hallazgo">
        <strong>{pct(pie.pct_linea)} → {pct(pie.pct_a_pie)}</strong>
        <p>Viajes con ambos extremos cubiertos a {red.radio_m} m al pasar de recta a calles ({pp(pie.delta_pp)}).
          Se comparan {num(pie.viajes_comparables)} de {num(pie.viajes_sector)} viajes de {SECTORES[sector]}. {num(pie.viajes_sin_par_rutas)} quedaron sin un par de rutas medibles.</p>
      </div>
      <div className="val-evidencia">
        <div>
          <h3>Sensibilidad al límite de acceso</h3>
          <p className="loc-nota">Mismas estaciones y mismos viajes. La línea vertical marca el radio de diseño.</p>
          <Grafica descripcion="Cobertura en línea recta y a pie con distintos límites de acceso" alto={300} trazas={sensibilidad}
            capa={{ xaxis: { title: { text: "Límite por extremo (m)" }, tickvals: curva.map((r) => r.radio_m) },
              yaxis: { title: { text: "Viajes cubiertos (%)" }, range: [0, 100], ticksuffix: " %" },
              shapes: [{ type: "line", xref: "x", yref: "paper", x0: red.radio_m, x1: red.radio_m, y0: 0, y1: 1,
                line: { color: "#677685", dash: "dot", width: 1.3 } }] }} />
        </div>
        <div>
          <h3>En qué extremo se pierde cobertura</h3>
          <p className="loc-nota">Viajes que cumplían en recta, por resultado al recorrer las calles a {red.radio_m} m.</p>
          <Grafica descripcion="Viajes cubiertos en recta que conservan o pierden acceso por extremo" alto={300}
            trazas={perdidas.map(({ nombre, campo, color }): Data => ({ type: "bar", orientation: "h", name: nombre,
              y: sectores.map((r) => r.sector === "ambos" ? "Ambos sectores" : SECTORES[r.sector].split(" · ")[0]),
              x: sectores.map((r) => r[campo]), marker: { color }, hovertemplate: "%{x} viajes<extra>%{fullData.name}</extra>" }))}
            capa={{ barmode: "stack", margin: { t: 60 }, xaxis: { title: { text: "Viajes con cobertura en recta" } },
              yaxis: { autorange: "reversed" } }} />
        </div>
      </div>
      <div className="tabla-scroll">
        <table>
          <thead><tr><th>Sector</th><th>Comparables</th><th>En recta</th><th>A pie</th><th>Solo pierde origen</th><th>Solo pierde destino</th><th>Pierde ambos</th></tr></thead>
          <tbody>{sectores.map((r) => <tr key={r.sector}>
            <th scope="row">{SECTORES[r.sector]}</th><td>{num(r.viajes_comparables)} de {num(r.viajes_sector)}</td>
            <td>{num(r.linea_cubiertos)}</td><td>{num(r.a_pie_cubiertos)}</td>
            <td>{num(r.pierde_origen)}</td><td>{num(r.pierde_destino)}</td><td>{num(r.pierde_ambos)}</td>
          </tr>)}</tbody>
        </table>
      </div>
      {pie.p90_linea_m != null && pie.p90_a_pie_m != null && pie.mediana_desvio_m != null &&
        <p className="val-texto">El P90 de acceso pasa de <strong>{num(pie.p90_linea_m, 1)} a {num(pie.p90_a_pie_m, 1)} m</strong>.
          El sobrecoste mediano por extremo es {num(pie.mediana_desvio_m, 1)} m. En {num(pie.cambios_estacion)} de {num(pie.extremos_asignables_ambos)} extremos dentro del radio en ambas métricas cambia la estación más próxima.</p>}
      {ultimoUmbral?.pct_a_pie != null && <p className="val-texto">Con el mayor límite ensayado ({ultimoUmbral.radio_m} m), la misma red cubre a pie el <strong>{pct(ultimoUmbral.pct_a_pie)}</strong> de estos viajes comparables.</p>}
      <div className="loc-cabecera">
        <h3>Recorridos en el mapa de Roma</h3>
        <a href={enlaceValidacion(periodo, sector, red.network_id)}>Abrir la red y el sector en 3D ↗</a>
      </div>
      {casos.length > 0 && <div className="val-evidencia">
        {casos.map((c) => <div key={c.sector} className="val-recuadro">
          <h4>{SECTORES[c.sector]}</h4>
          <p>Tramo de {c.extremo} para la misma estación. <strong>{num(c.d_recta_m, 1)} m</strong> en recta y <strong>{num(c.d_a_pie_m, 1)} m</strong> por calles.</p>
          <a href={enlaceValidacion(periodo, c.sector, c.network_id)}>Ver el recorrido y acercar ↗</a>
        </div>)}
      </div>}
      <details className="tabla">
        <summary>Grafo, muestra y controles de la comparación</summary>
        <p>Entran los viajes con origen y destino dentro del núcleo. Se enlaza cada punto a una vía transitable a un máximo de {datos.enlace_max_m} m y se impide que el conector cruce los ejes de río o ferrocarril. El camino más corto respeta sentidos y restricciones a pie. Se mide origen → estación y estación → destino, incluidos los dos conectores.</p>
        <p>El grafo rebasa el núcleo más allá del mayor umbral medido y del enlace, para permitir rodeos. La cartografía OSM archivada en noviembre de 2026 se aplica a los viajes de febrero de 2021. Los resultados describen Tíber y Termini, con acceso medible en los dos extremos.</p>
        <div className="tabla-scroll">
          <table>
            <thead><tr><th>Sector</th><th>Nodos</th><th>Tramos</th><th>Margen del recorte</th><th>Extremos sin enlace</th><th>Estaciones sin enlace</th></tr></thead>
            <tbody>{grafos.map((g) => <tr key={g.sector}>
              <th scope="row">{SECTORES[g.sector]}</th><td>{num(g.nodos)}</td><td>{num(g.tramos)}</td><td>{num(g.margen_min_m)} m</td>
              <td>{num(g.extremos_sin_enlace)}</td><td>{g.estaciones_sin_enlace} de {g.estaciones_sector}</td>
            </tr>)}</tbody>
          </table>
        </div>
      </details>
    </>
  );
}

export function VariacionTemporal({ estado: e }: { estado: EstadoValidacion }) {
  if (!e.datos || !e.red || !e.pie) return null;
  const { datos, red, periodo, sector, pie } = e;
  const redActual = (r: { network_id: string }) => r.network_id === red.network_id;
  const g = datos.geometria.find(redActual)!;
  const v = datos.variacion.find(redActual)!;
  const dias = datos.diaria.filter(redActual).filter((d) => d.viajes > 0).sort((x, y) => x.fecha.localeCompare(y.fecha));
  const semanas = datos.semanas.filter(redActual).sort((x, y) => x.semana - y.semana);
  const x = dias.map((d) => d.fecha);
  const trazas: Data[] = [
    { type: "bar", name: "Viajes del día", x, y: dias.map((d) => d.viajes), yaxis: "y2", showlegend: false,
      marker: { color: RESERVA }, hovertemplate: "%{x|%d/%m} · %{y} viajes<extra></extra>" },
    { type: "scatter", mode: "lines+markers", name: "Cobertura del día", x, line: { color: RECTAS },
      y: dias.map((d) => d.pct_viajes_cubiertos), customdata: dias.map((d) => [d.viajes_cubiertos, d.viajes]),
      hovertemplate: "%{x|%d/%m} · %{y:.1f} %<br>%{customdata[0]} de %{customdata[1]} viajes<extra></extra>" },
  ];
  return (
    <>
      <FiltrosValidacion estado={e} />
      <div className="val-hallazgo">
        <strong>{pc(v.pct_mes, 2)}</strong>
        <p>Cobertura geométrica de viajes completos en Roma con la red de {red.k} estaciones y radio de {red.radio_m} m, medida con los
          {" "}{num(g.viajes)} viajes elegibles de febrero. Cada día queda entre el <strong>{pc(v.pct_dia_min, 1)}</strong> y
          el <strong>{pc(v.pct_dia_max, 1)}</strong> (desviación típica de {num(v.pct_dia_desviacion, 2)} puntos).</p>
      </div>
      <div className="tabla-scroll">
        <table>
          <thead><tr><th>Periodo</th><th>Viajes elegibles</th><th>Ambos extremos</th><th>Margen sobre objetivo</th></tr></thead>
          <tbody>
            {semanas.map((s) => <tr key={s.semana}>
              <th scope="row">Semana {s.semana} · {fecha(s.desde)}–{fecha(s.hasta)}</th><td>{num(s.viajes)}</td>
              <td>{num(s.viajes_cubiertos)} · {pct(s.pct_viajes_cubiertos)}</td>
              <td>{pp(s.pct_viajes_cubiertos == null ? null : s.pct_viajes_cubiertos - datos.objetivo_pct, 2)}</td>
            </tr>)}
            <tr className="val-fila"><th scope="row">{PERIODOS[periodo]}</th><td>{num(g.viajes)}</td>
              <td>{num(g.viajes_cubiertos)} · {pc(g.pct_viajes_cubiertos, 2)}</td><td>{pp(g.pct_viajes_cubiertos - datos.objetivo_pct, 2)}</td></tr>
          </tbody>
        </table>
      </div>
      <h3>Cobertura y viajes por día</h3>
      <p className="loc-nota">La línea punteada marca el objetivo del {datos.objetivo_pct} %. Cada punto usa los viajes elegibles del día y cada barra muestra su volumen.</p>
      <Grafica descripcion="Cobertura y número de viajes por día de febrero" alto={385} trazas={trazas}
        capa={{ xaxis: { type: "date", tickformat: "%d/%m", nticks: 8, anchor: "y2" },
          yaxis: { domain: [.36, 1], ticksuffix: " %", title: { text: "Cobertura OD" } },
          yaxis2: { domain: [0, .26], rangemode: "tozero", title: { text: "Viajes" } },
          shapes: [umbralCobertura(datos.objetivo_pct)] }} />
      <p className="val-texto"><strong>{v.dias_bajo_objetivo} de {dias.length} días</strong> quedan por debajo del {datos.objetivo_pct} %.
        La menor cobertura se da el {fecha(v.fecha_min)} y la mayor el {fecha(v.fecha_max)}. La correlación entre los viajes del día y su
        cobertura es de {num(v.correlacion_viajes_cobertura, 2)}: {Math.abs(v.correlacion_viajes_cobertura) < 0.3
          ? "la red no pierde cobertura los días con más demanda."
          : v.correlacion_viajes_cobertura < 0 ? "los días con más viajes se cubren algo peor." : "los días con más viajes se cubren algo mejor."}</p>
      <DesgloseTemporal datos={datos} id={red.network_id} v={v} />
      <div className="val-recuadro">
        <h3>Comprobación a pie en {SECTORES[sector]}</h3>
        <p>{PERIODOS[periodo]} · {num(pie.viajes_comparables)} viajes comparables. La cobertura pasa de <strong>{pct(pie.pct_linea)}</strong> en recta a <strong>{pct(pie.pct_a_pie)}</strong> a pie ({pp(pie.delta_pp)}).</p>
        <div className="loc-acciones">
          <a href={["#/fase1/t29", periodo, sector, red.network_id].join("/")}>Ver sensibilidad y pérdidas por extremo</a>
          <a href={enlaceValidacion(periodo, sector, red.network_id)}>Abrir esta validación en 3D ↗</a>
        </div>
      </div>
      <details className="tabla">
        <summary>Qué mide esta prueba</summary>
        <p>T28 elige estaciones, radio y regla de cobertura con los 28 días de febrero, y T30 reparte esa misma cobertura por días, semanas y franjas.
          No es una prueba fuera de muestra: dice si el diseño se sostiene a lo largo del mes o depende de unos pocos días. Se verifica la huella del
          archivo de estaciones antes de usar los resultados de T29. La cobertura mide proximidad y acceso, antes de simular disponibilidad de patinetes o plazas.</p>
        <p>SHA-256 del archivo de estaciones congeladas</p>
        <code className="val-huella">{datos.huella_redes}</code>
      </details>
    </>
  );
}

function DesgloseTemporal({ datos, id, v }: { datos: DatosValidacion; id: string; v: Variacion }) {
  const franjas = datos.franjas.filter((g) => g.network_id === id && g.viajes > 0);
  return (
    <>
      <h3>Cobertura por tipo de día y franja</h3>
      <p className="loc-nota">Franjas de T12 por laborable y fin de semana. La peor es {v.franja_min.split(" · ").map((t, i) => (i ? FRANJAS[t] : TIPO_DIA[t]) ?? t).join(" · ").toLowerCase()},
        con un {pc(v.pct_franja_min, 1)}. Las tasas usan los viajes de cada fila.</p>
      <div className="tabla-scroll">
        <table>
          <thead><tr><th>Tipo de día</th><th>Franja de salida</th><th>Viajes</th><th>Cubiertos</th><th>Cobertura</th><th>Margen sobre objetivo</th></tr></thead>
          <tbody>{franjas.map((f) => <tr key={f.tipo_dia + f.franja}>
            <th scope="row">{TIPO_DIA[f.tipo_dia]}</th><td>{FRANJAS[f.franja]}</td>
            <td>{num(f.viajes)}</td><td>{num(f.viajes_cubiertos)}</td><td>{pct(f.pct_viajes_cubiertos)}</td>
            <td>{pp(f.pct_viajes_cubiertos == null ? null : f.pct_viajes_cubiertos - datos.objetivo_pct)}</td>
          </tr>)}</tbody>
        </table>
      </div>
      <details className="tabla">
        <summary>Cobertura y volumen de cada día</summary>
        <div className="tabla-scroll">
          <table>
            <thead><tr><th>Salida</th><th>Viajes elegibles</th><th>Viajes cubiertos</th><th>Cobertura</th></tr></thead>
            <tbody>{datos.diaria.filter((d) => d.network_id === id).map((d) => (
              <tr key={d.fecha}><th scope="row">{fecha(d.fecha)}</th>
                <td>{num(d.viajes)}</td><td>{num(d.viajes_cubiertos)}</td>
                <td>{pct(d.pct_viajes_cubiertos)}</td></tr>
            ))}</tbody>
          </table>
        </div>
      </details>
    </>
  );
}
