import { useEffect } from "react";
import { Cifras } from "../../componentes/Cifras";
import { useDatos } from "../../datos";
import { fecha, num, pc } from "../../formato";
import { useRuta } from "../../ruta";
import "./conclusiones.css";

type Red = {
  escenario: string; distancia: "recta" | "pie"; umbral_m: number;
  estaciones: number; flota: number; anclajes: number;
  solicitudes: number; cubiertas: number; n_atendido: number;
  n_sin_anclaje: number; n_sin_patinete: number; n_sin_cobertura: number;
};

type Datos = {
  redes: Red[];
  limite_pie: { umbral_m: number; estaciones: number; pct_cubiertas: number };
  equilibrio: { delta_estaciones: number; delta_margen_parcial_anio_eur: number; equilibrio_eur_por_estaciones: number };
  energia: { bateria_kwh_dia: number; red_kwh_mes: number; fuera_sol_pct: number };
  diseno: {
    direccion: string; modulos: number; kwp: number; bateria_nominal_kwh: number; autonomia_baja_pct: number;
    coste_red_eur_anio: number; coste_autonomo_eur_anio: number;
    estres: { peor_dia: string; sin_servir_kwh: number };
  };
  carga: {
    escenario: string;
    por_anclaje: { cargadores: number; n_atendido: number };
    ajustada: { cargadores: number; n_atendido: number };
    estres: { pct_atendidos_cubiertos: number; sin_bateria: number };
  }[];
  carga_anual: {
    cargadores: number; potencia_instalada_kw: number; red_ac_kwh: number; coste_electricidad_eur: number;
    pct_atendidos_cubiertos: number; soc_min_pct: number; servicio_estres_pct: number;
  };
  solar_candidato: { red: number; solar_red: number; solar_bateria_red: number; red_estres_kwh: number };
  cierre: {
    estacion: string; inicio: string; fin: string; atendidos_normal_franja: number; atendidos_cierre_franja: number;
    perdida_mes: number; atendidos_mes_cierre: number;
    redundante: { perdida_mes: number; atendidos_mes_cierre: number };
  };
};

const REPO = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const SECCIONES = [
  ["resumen", "Resumen"],
  ["redes", "Red y cobertura"],
  ["recarga", "Energía y recarga"],
  ["cierre", "Cierre de una estación"],
  ["limites", "Límites y validación"],
];
const NOMBRES_RED: Record<string, string> = {
  recta_r300_referencia: "Referencia",
  pie_r400_84: "Meta del 84 % · acceso más corto",
  pie_r500_84: "Meta del 84 %",
  pie_r500_90: "Meta del 90 %",
  pie_r500_95: "Meta del 95 %",
};

export function Fase4() {
  const [, seccion] = useRuta();
  const { datos, error } = useDatos<Datos>("fase4/conclusiones");

  // El enlace puede llegar antes que el fichero de cifras.
  useEffect(() => {
    if (datos && seccion) document.getElementById(seccion)?.scrollIntoView();
  }, [datos, seccion]);

  if (error) return <p className="aviso" role="alert">No se han podido cargar las cifras. <a href={REPO + "memoria/G05-P3.pdf"}>Consultar la memoria</a>.</p>;
  if (!datos) return <p className="aviso" role="status">Cargando las conclusiones…</p>;

  const [referencia, pie400, pie84] = datos.redes;
  const { energia, cierre } = datos;
  const cobertura = (red: Red) => 100 * red.cubiertas / red.solicitudes;
  return <div className="conclusiones">
    <nav className="indice" aria-label="Secciones de conclusiones">
      {SECCIONES.map(([id, titulo]) => <a key={id} href={`#/fase4/${id}`}
        aria-current={seccion === id ? "location" : undefined}>{titulo}</a>)}
    </nav>

    <section id="resumen" className="seccion" aria-labelledby="tit-resumen">
      <header><div><h2 id="tit-resumen">Una red de referencia para Roma</h2></div>
        <p>Simulación de {num(referencia.solicitudes)} solicitudes elegibles de Helbiz en febrero de 2021.</p></header>
      <Cifras cifras={[
        { valor: pc(cobertura(referencia), 2), nombre: "Viajes cubiertos", detalle: `Ambos extremos a menos de ${referencia.umbral_m} m en recta` },
        { valor: num(referencia.n_atendido), nombre: "Viajes atendidos", detalle: `${pc(100 * referencia.n_atendido / referencia.solicitudes, 2)} de todas las solicitudes` },
        { valor: num(referencia.estaciones), nombre: "Estaciones", detalle: `${num(referencia.flota)} patinetes · ${num(referencia.anclajes)} anclajes` },
        { valor: `${num(energia.bateria_kwh_dia, 2)} kWh/día`, nombre: "Energía repuesta en las baterías", detalle: "Media de toda la flota" },
      ]} />
      <div className="conclusiones-recomendacion">
        <h3>Para un piloto con acceso a pie</h3>
        <p>Comprobar sobre el terreno la red de <strong>{num(pie84.estaciones)} estaciones a {pie84.umbral_m} m a pie</strong>.
          En la simulación atiende {num(pie84.n_atendido)} viajes, {num(referencia.n_atendido - pie84.n_atendido)} menos que
          la referencia, y ahorra {num(referencia.flota - pie84.flota)} patinetes y {num(referencia.anclajes - pie84.anclajes)} anclajes.
          La decisión depende de si se acepta ese recorrido a pie y de los costes de los emplazamientos.</p>
      </div>
    </section>

    <section id="redes" className="seccion" aria-labelledby="tit-redes">
      <header><div><h2 id="tit-redes">Qué red elegir según el objetivo</h2></div>
        <p>Un viaje está cubierto si ambos extremos cumplen el umbral. Se atiende cuando hay un patinete al salir y un anclaje libre al llegar.</p></header>
      <div className="tabla-scroll conclusiones-tabla" role="region" aria-label="Redes comparadas" tabIndex={0}>
        <table>
          <caption>Cobertura e inventario en febrero de 2021</caption>
          <thead><tr>
            <th scope="col">Escenario</th><th scope="col">Acceso</th><th scope="col" className="num">Cubiertos</th>
            <th scope="col" className="num">Atendidos</th><th scope="col" className="num">Estaciones</th>
            <th scope="col" className="num">Patinetes</th><th scope="col" className="num">Anclajes</th>
          </tr></thead>
          <tbody>{datos.redes.map((red) => <tr key={red.escenario}>
            <th scope="row">{NOMBRES_RED[red.escenario]}</th>
            <td>{num(red.umbral_m)} m {red.distancia === "pie" ? "a pie" : "en recta"}</td>
            <td className="num">
              {pc(cobertura(red), 2)}
              <span className="conclusiones-barra" aria-hidden="true"><span style={{ width: `${cobertura(red)}%` }} /></span>
            </td>
            <td className="num">{num(red.n_atendido)}</td><td className="num">{num(red.estaciones)}</td>
            <td className="num">{num(red.flota)}</td><td className="num">{num(red.anclajes)}</td>
          </tr>)}</tbody>
        </table>
      </div>
      <div className="conclusiones-grid">
        <article>
          <h3>Acortar el acceso a pie</h3>
          <p>Al pasar de {pie84.umbral_m} a {pie400.umbral_m} m a pie, la meta del 84 % requiere
            {" "}{num(pie400.estaciones - pie84.estaciones)} estaciones más en los diseños ensayados. A
            {" "}{datos.limite_pie.umbral_m} m a pie, la mejor red encontrada cubre el
            {" "}{pc(datos.limite_pie.pct_cubiertas, 2)} con {num(datos.limite_pie.estaciones)} estaciones dentro de los límites de búsqueda.</p>
        </article>
        <article>
          <h3>Cuándo compensa ampliar al 90 %</h3>
          <p>A {pie84.umbral_m} m a pie, ampliar añade {num(datos.equilibrio.delta_estaciones)} estaciones y
            {" "}{num(datos.equilibrio.delta_margen_parcial_anio_eur)} €/año de margen entre ingresos y electricidad,
            al anualizar febrero. Compensa si los demás costes adicionales quedan por debajo de ese margen.
            Si todo el sobrecoste se atribuye a las estaciones, el umbral equivale a
            {" "}{num(datos.equilibrio.equilibrio_eur_por_estaciones)} € por estación y año.</p>
        </article>
      </div>
      <details>
        <summary>Por qué se pierden viajes en la referencia</summary>
        <p>De las {num(referencia.solicitudes)} solicitudes, {num(referencia.n_sin_cobertura)} quedan fuera de cobertura,
          {" "}{num(referencia.n_sin_patinete)} encuentran la estación de salida vacía y {num(referencia.n_sin_anclaje)} la de llegada llena.
          Se atiende el {pc(100 * referencia.n_atendido / referencia.cubiertas, 2)} de los viajes cubiertos.</p>
      </details>
      <p className="fuente"><a href="#/comparacion">Explorar los umbrales de 300, 400 y 500 m y sus costes</a>
        {" · "}<a href={REPO + "resultados/tablas/movilidad/T101_dimensionado.csv"}>Dimensionado de T101</a></p>
    </section>

    <Recarga datos={datos} />

    <section id="cierre" className="seccion" aria-labelledby="tit-cierre">
      <header><div><h2 id="tit-cierre">Qué pasa si se cierra una estación</h2></div>
        <p>Cierre simulado de {cierre.estacion} el {fecha(cierre.inicio)}, de {cierre.inicio.slice(11, 16)} a {cierre.fin.slice(11, 16)}.</p></header>
      <div className="conclusiones-grid">
        <article>
          <h3>Red habitual</h3>
          <p>En la franja del cierre, los viajes atendidos pasan de <strong>{num(cierre.atendidos_normal_franja)} a
            {" "}{num(cierre.atendidos_cierre_franja)}</strong>. El saldo del mes es de {num(cierre.perdida_mes)} viajes menos
            y quedan {num(cierre.atendidos_mes_cierre)} atendidos.</p>
        </article>
        <article>
          <h3>Red con redundancia</h3>
          <p>Con el mismo cierre, pierde {num(cierre.redundante.perdida_mes)} viajes respecto a su propia operación normal.
            Atiende {num(cierre.redundante.atendidos_mes_cierre)} en el mes, frente a los {num(cierre.atendidos_mes_cierre)} que
            conserva la habitual. En este ensayo la habitual mantiene el mayor servicio mensual.</p>
        </article>
      </div>
      <p className="fuente"><a href="#/mapa/cierre">Reproducir el cierre en el mapa 3D</a>
        {" · "}<a href={REPO + "resultados/tablas/movilidad/T73_cierre.csv"}>Resultados de T73</a></p>
    </section>

    <section id="limites" className="seccion" aria-labelledby="tit-limites">
      <header><div><h2 id="tit-limites">Qué validar antes de implantar</h2></div>
        <p>Las cifras describen escenarios simulados con la demanda y las condiciones del estudio.</p></header>
      <dl className="conclusiones-limites">
        <dt>Demanda en otros meses</dt><dd>Repetir la simulación con otro mes. Febrero de 2021 tuvo toque de queda y viajes de un servicio sin estaciones.</dd>
        <dt>Ubicaciones y acceso real</dt><dd>Recorrer los accesos a pie y comprobar barreras, espacio para los anclajes y permisos en los puntos seleccionados.</dd>
        <dt>Operación de la flota</dt><dd>Medir disponibilidad de patinetes y anclajes en punta, esfuerzo de rebalanceo y tiempo necesario para gestionar cargadores compartidos.</dd>
        <dt>Coste y energía local</dt><dd>Pedir presupuestos de instalación, operación y acometida. Medir potencia de carga y sombras del emplazamiento con datos del equipo real.</dd>
      </dl>
      <p className="fuente"><a href={REPO + "memoria/G05-P3.pdf"}>Memoria completa</a>
        {" · "}<a href="./presentacion/">Presentación del proyecto</a></p>
    </section>
  </div>;
}

function Recarga({ datos }: { datos: Datos }) {
  const { energia, diseno, carga, solar_candidato: solar } = datos;
  const estres = carga.map((r) => r.estres.pct_atendidos_cubiertos);
  const rechazosBateria = carga.reduce((total, r) => total + r.estres.sin_bateria, 0);
  const redCandidata = datos.redes.find((r) => r.escenario === "pie_r500_84")!;
  return <section id="recarga" className="seccion" aria-labelledby="tit-recarga">
    <header><div><h2 id="tit-recarga">Cuánta recarga necesita la red</h2></div>
      <p>La red de referencia demanda {num(energia.red_kwh_mes, 2)} kWh eléctricos en febrero incluyendo pérdidas de recarga.
        El {pc(energia.fuera_sol_pct, 1)} se consume con el sol por debajo de 10°.</p></header>
    <p>En el año de demanda plana, la política principal comparte {num(datos.carga_anual.cargadores)} cargadores
      con {num(datos.carga_anual.potencia_instalada_kw, 1)} kW instalados. Atiende el {pc(datos.carga_anual.pct_atendidos_cubiertos, 2)}
      {" "}de los viajes cubiertos y consume {num(datos.carga_anual.red_ac_kwh)} kWh antes de incorporar solar
      ({num(datos.carga_anual.coste_electricidad_eur)} € de electricidad con la tarifa de referencia).
      La batería más baja conserva el {pc(datos.carga_anual.soc_min_pct, 1)} de carga.
      Con un 25 % más de demanda, el servicio baja al {pc(datos.carga_anual.servicio_estres_pct, 2)}.</p>
    <div className="conclusiones-grid">
      <article>
        <h3>Compartir un cargador por estación</h3>
        <p>En febrero, las tres redes mantienen los viajes atendidos al pasar de un cargador por anclaje a uno por estación,
          gestionando la cola de carga. Con un 25 % más de demanda, se atiende entre el {pc(Math.min(...estres), 2)} y el
          {" "}{pc(Math.max(...estres), 2)} de los viajes cubiertos, con {num(rechazosBateria)} rechazos por batería
          entre las tres simulaciones. El límite es la disponibilidad de patinetes y anclajes.</p>
        <details>
          <summary>Cargadores y viajes por escenario</summary>
          <div className="tabla-scroll conclusiones-tabla" role="region" aria-label="Cargadores compartidos" tabIndex={0}>
            <table>
              <thead><tr><th scope="col">Red</th><th scope="col" className="num">Cargadores antes / después</th>
                <th scope="col" className="num">Atendidos antes / después</th></tr></thead>
              <tbody>{carga.map((r) => <tr key={r.escenario}>
                <th scope="row">{NOMBRES_RED[r.escenario]}</th>
                <td className="num">{num(r.por_anclaje.cargadores)} / {num(r.ajustada.cargadores)}</td>
                <td className="num">{num(r.por_anclaje.n_atendido)} / {num(r.ajustada.n_atendido)}</td>
              </tr>)}</tbody>
            </table>
          </div>
        </details>
      </article>
      <article>
        <h3>Dimensionar la energía solar por emplazamiento</h3>
        <p>En {diseno.direccion}, {diseno.modulos === 1 ? "un módulo" : `${num(diseno.modulos)} módulos`}
          {" "}({num(diseno.kwp * 1000)} Wp en total) y una batería de {num(diseno.bateria_nominal_kwh)} kWh cubren el
          {" "}{pc(diseno.autonomia_baja_pct, 0)} de las horas con demanda en febrero, incluso con un 40 % menos de sol.
          En el año simulado, al combinar ese descenso solar con un 25 % más de demanda quedan
          {" "}{num(diseno.estres.sin_servir_kwh, 2)} kWh sin servir el {fecha(diseno.estres.peor_dia)}.</p>
        <p>La autonomía fotovoltaica cuesta unos {num(diseno.coste_autonomo_eur_anio)} €/año frente a
          {" "}{num(diseno.coste_red_eur_anio)} €/año de electricidad de red en el modelo. Conviene contrastar la
          diferencia con el coste de acometida.</p>
      </article>
    </div>
    <div className="conclusiones-recomendacion">
      <h3>Solar con respaldo en la red de {num(redCandidata.estaciones)} estaciones</h3>
      <p>En un emplazamiento candidato, la energía tomada de la red durante febrero baja de
        {" "}<strong>{num(solar.red, 2)} kWh</strong> a <strong>{num(solar.solar_red, 2)} kWh</strong> con panel y
        a <strong>{num(solar.solar_bateria_red, 2)} kWh</strong> al añadir batería. Con más demanda y menos sol, el respaldo
        aporta {num(solar.red_estres_kwh, 2)} kWh. La simulación usa la exposición solar del emplazamiento de referencia,
        pendiente de verificar en el punto candidato.</p>
    </div>
    <p className="fuente"><a href="#/fase2">Modelo de consumo</a>{" · "}<a href="#/fase3/t61">Conclusiones del diseño solar</a>
      {" · "}<a href={REPO + "docs/comparacion_acogida.md#t102-cargadores-por-estación-y-aprovechamiento-solar"}>Ensayos de carga y aporte solar de T102</a></p>
  </section>;
}
