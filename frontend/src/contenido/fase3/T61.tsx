import { Cargando } from "../../componentes/Controles";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";

type Tarea = { id: string; titulo: string; objetivo: string };
type Datos = { conclusiones: string[]; limitaciones: string[]; pendiente: string[] };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";

// Las frases vienen del notebook con **negritas** de Markdown: se convierten a <strong>.
function Frase({ texto }: { texto: string }) {
  const partes = texto.split("**");
  return <>{partes.map((p, i) => (i % 2 ? <strong key={i}>{p}</strong> : <span key={i}>{p}</span>))}</>;
}

export function T61({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t61_conclusiones");
  return <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
    valor="Recoge qué se ha decidido en la estación de recarga, con qué cifras y con qué límites.">
    {!datos ? <Cargando error={error} /> : <>
      {([["Conclusiones", datos.conclusiones], ["Limitaciones", datos.limitaciones], ["Por comprobar", datos.pendiente]] as const).map(([titulo, lista]) => (
        <article className="bloque" key={titulo}>
          <h3>{titulo}</h3>
          <ul>{lista.map((c, i) => <li key={i}><Frase texto={c} /></li>)}</ul>
        </article>
      ))}
      <p className="fuente"><a href={BASE + "estacion_recarga/T61_conclusiones.ipynb"}>Notebook ejecutado</a> · Cifras leídas de las tablas de T50–T60</p>
    </>}
  </Seccion>;
}
