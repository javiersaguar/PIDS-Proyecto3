import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";
import { COLOR } from "../../graficas";

type Estrategia = "actual" | "uso" | "beneficio";
// Un solo periodo de diseño (febrero); T81 añade cada semana simulada por separado.
type FilaT80 = {
  periodo: "mes"; estrategia: Estrategia; anclajes_movidos: number; atendidos: number; sin_anclaje: number;
  sin_patinete: number; pct_atendidos_cubiertos: number; recuperados: number; por_anclaje: number | null;
  perdida_en_las_que_ceden: number;
};
type Traslado = { paso: number; sale: string; entra: string; estrategia: Exclude<Estrategia, "actual">; ganancia: number | null };
type FilaT81 = {
  etapa: string; periodo: "semana" | "mes"; anclajes: number; atendidos: number; sin_anclaje: number; solicitudes: number;
  atendidos_completo: number | null; saturadas: number | null; modulos_nuevos: number | null;
};
type Datos = {
  t80: FilaT80[]; traslados: Traslado[]; t81: FilaT81[]; modulo: number; modulos: number;
  umbral_rechazos: number; umbral_llena_pct: number; recuperados_por_modulo: number;
};

const ESTRATEGIA: Record<Exclude<Estrategia, "actual">, string> = {
  uso: "Hacia las más usadas", beneficio: "Búsqueda del mayor beneficio",
};
const CSV = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/resultados/tablas/movilidad/";
const signo = (x: number) => (x > 0 ? "+" : "") + num(x);

export const TAREA_CAPACIDAD = { id: "t80", tarea: "T80–T81", titulo: "Reparto de anclajes y despliegue por etapas" };

export function Capacidad() {
  const { datos, error } = useDatos<Datos>("fase1/capacidad");
  return <Seccion id="t80" tarea="T80–T81" titulo={TAREA_CAPACIDAD.titulo} responsable="Javier Saguar"
    objetivo="Comprobar si el reparto de anclajes de T32 mejora al trasladar diez anclajes y cuánto servicio cuesta desplegar la red por etapas con el mismo total."
    valor="Confirma la capacidad que pasa a la estación de recarga y da una alternativa para repartir la inversión en el tiempo."
    notebook="movilidad/T80_T81_capacidad.ipynb">
    {datos ? <Contenido d={datos} /> : <Cargando error={error} />}
  </Seccion>;
}

function Contenido({ d }: { d: Datos }) {
  const f = (e: Estrategia) => d.t80.find((r) => r.estrategia === e)!;
  const mejor = f("beneficio"), uso = f("uso");
  const mes = d.t81.filter((r) => r.periodo === "mes");
  const etapa = (n: string) => mes.find((r) => r.etapa === n)!;
  const primera = etapa("primera etapa"), final = etapa("tras las ampliaciones"), completo = etapa("despliegue completo");
  const semanas = d.t81.filter((r) => r.periodo === "semana");
  const otras = d.t80.filter((r) => r.estrategia !== "actual");
  const pctSem = semanas.flatMap((r) => [r.atendidos / r.solicitudes * 100, (r.atendidos_completo ?? 0) / r.solicitudes * 100]);
  const pctMes = mes.map((r) => r.atendidos / r.solicitudes * 100);
  const rango = (v: number[]): [number, number] => [5 * Math.floor(Math.min(...v) / 5) - 5, Math.min(100, 5 * Math.ceil(Math.max(...v) / 5) + 2)];
  return <>
    <Cifras cifras={[
      { valor: signo(mejor.recuperados), nombre: "viajes con el mejor traslado", detalle: "cota superior: elige y mide con febrero" },
      { valor: num(primera.anclajes), nombre: "anclajes en la primera etapa", detalle: `frente a ${num(completo.anclajes)} del despliegue completo` },
      { valor: num(completo.atendidos - primera.atendidos), nombre: "viajes menos en febrero con la primera etapa", detalle: `${num(primera.sin_anclaje)} devoluciones sin hueco` },
      { valor: num(completo.atendidos - final.atendidos), nombre: `viajes menos tras ${semanas.length} ampliaciones`, detalle: `${num(d.modulos)} módulos de ${d.modulo}, ${num(final.anclajes)} anclajes` },
    ]} />
    <Bloque titulo="1. Traslado de diez anclajes (T80)"
      queMuestra="Viajes atendidos en febrero frente a la asignación de T32 al trasladar diez anclajes con la misma flota y el mismo total. Hacia las más usadas: uno a cada una de las diez estaciones con más salidas y llegadas. Mayor beneficio: en cada paso, el traslado que más viajes añade en el mes."
      porQue="Si unos pocos anclajes mal colocados limitaran el servicio, moverlos sería la mejora más barata de la red."
      comoLeer="Cada barra es una estrategia. La búsqueda del mayor beneficio elige y mide con los mismos viajes, así que su ganancia es la mayor que cabe esperar de diez traslados."
      conclusiones={[
        <>La búsqueda del mayor beneficio recupera <strong>{signo(mejor.recuperados)}</strong> viajes en febrero ({num(mejor.por_anclaje ?? 0, 1)} por anclaje), y es una cota superior.</>,
        <>Llevar anclajes a las estaciones más usadas da {signo(uso.recuperados)} viajes. Las más usadas no son las que rechazan devoluciones.</>,
        <><strong>Se mantiene el reparto de T32</strong>: con diez traslados ya está cerca de su óptimo.</>,
      ]}
      fuente="tablas/movilidad/T80_anclajes.csv y T80_traslados.csv">
      <Grafica descripcion="Viajes atendidos frente a T32 con cada estrategia de traslado" alto={300}
        trazas={[{ type: "bar", name: "Febrero", x: otras.map((r) => ESTRATEGIA[r.estrategia as keyof typeof ESTRATEGIA]),
          y: otras.map((r) => r.recuperados), marker: { color: COLOR.serie1 },
          hovertemplate: "%{x}: %{y:+d} viajes<extra></extra>" }]}
        capa={{ yaxis: { title: { text: "Viajes atendidos frente a T32" }, zeroline: true } }} />
    </Bloque>
    <TablaDesplegable titulo="Ver los traslados"
      cabeceras={["Estrategia", "Paso", "Sale de", "Entra en", "Viajes ganados en febrero"]} numericas={[1, 4]}
      filas={d.traslados.map((t) => [ESTRATEGIA[t.estrategia], t.paso, t.sale, t.entra, t.ganancia == null ? "—" : num(t.ganancia)])} />
    <Bloque titulo="2. Despliegue por etapas (T81)"
      queMuestra={`La primera etapa da a cada estación los módulos de ${d.modulo} anclajes justos para su stock inicial más un hueco. Al final de cada semana de febrero se amplía un módulo en las estaciones saturadas (al menos ${d.umbral_rechazos} devoluciones rechazadas o llena el ${d.umbral_llena_pct} % del tiempo), sin pasar de los ${num(completo.anclajes)} anclajes de T32.`}
      porQue="Instalar por etapas reparte la inversión y deja que la demanda real decida dónde crecer. Hay que saber cuánto servicio se pierde mientras tanto."
      comoLeer="Izquierda: cada semana de febrero con las capacidades de esa etapa (azul) y con el despliegue completo (gris). Derecha: el mes completo con las tres configuraciones."
      conclusiones={[
        <>La primera etapa instala un {pc((1 - primera.anclajes / completo.anclajes) * 100, 0)} menos de anclajes y pierde {num(completo.atendidos - primera.atendidos)} viajes en febrero, casi todos por devoluciones sin hueco.</>,
        <>Tras {semanas.length} ampliaciones semanales ({num(final.anclajes)} anclajes) la diferencia baja a <strong>{num(completo.atendidos - final.atendidos)} viajes</strong>. Cada módulo recupera {num(d.recuperados_por_modulo, 1)} viajes en el mes.</>,
        "El despliegue por etapas es viable para repartir la inversión; el reparto de T32, que usa el mes entero de una vez, sigue siendo la referencia.",
      ]}
      fuente="tablas/movilidad/T81_etapas.csv, T81_ampliaciones.csv y T81_estaciones.csv">
      <div className="capacidad-graficas">
        <Grafica descripcion="Servicio por semana de febrero con el despliegue por etapas y el completo" alto={300}
          trazas={[
            { type: "bar", name: "Por etapas", x: semanas.map((r) => r.etapa), y: semanas.map((r) => r.atendidos / r.solicitudes * 100),
              marker: { color: COLOR.serie1 }, customdata: semanas.map((r) => r.anclajes),
              hovertemplate: "%{x}: %{y:.1f} % con %{customdata} anclajes<extra></extra>" },
            { type: "bar", name: "Completo", x: semanas.map((r) => r.etapa), y: semanas.map((r) => (r.atendidos_completo ?? 0) / r.solicitudes * 100),
              marker: { color: COLOR.eje }, hovertemplate: "%{x}: %{y:.1f} % con el despliegue completo<extra></extra>" },
          ]}
          capa={{ barmode: "group", yaxis: { title: { text: "Solicitudes atendidas (%)" }, ticksuffix: " %", range: rango(pctSem) },
            legend: { orientation: "h", y: 1.12 } }} />
        <Grafica descripcion="Servicio en febrero según la etapa del despliegue" alto={300}
          trazas={[{ type: "bar", x: mes.map((r) => r.etapa), y: pctMes,
            marker: { color: [COLOR.eje, COLOR.serie1, COLOR.texto] }, text: mes.map((r) => num(r.anclajes) + " anclajes"),
            textposition: "outside", hovertemplate: "%{x}: %{y:.1f} %<extra></extra>" }]}
          capa={{ yaxis: { title: { text: "Solicitudes atendidas (%)" }, ticksuffix: " %", range: rango(pctMes) } }} />
      </div>
    </Bloque>
    <TablaDesplegable titulo="Ver las etapas"
      cabeceras={["Etapa", "Periodo", "Anclajes", "Atendidos", "Sin anclaje", "Estaciones saturadas", "Módulos nuevos"]}
      numericas={[2, 3, 4, 5, 6]}
      filas={d.t81.map((r) => [r.etapa, r.periodo === "mes" ? "Febrero completo" : "Una semana", num(r.anclajes), num(r.atendidos), num(r.sin_anclaje),
        r.saturadas == null ? "—" : num(r.saturadas), r.modulos_nuevos == null ? "—" : num(r.modulos_nuevos)])} />
    <p className="loc-nota">Cada semana de febrero se simula sola, con el stock inicial de T32 y el rebalanceo de 100 patinetes por noche.
      El módulo de {d.modulo} anclajes es una hipótesis de diseño. Ficheros: <a href={CSV + "T80_anclajes.csv"}>T80 anclajes</a> ·{" "}
      <a href={CSV + "T81_etapas.csv"}>T81 etapas</a> · <a href={CSV + "T81_estaciones.csv"}>T81 estaciones</a>.</p>
  </>;
}
