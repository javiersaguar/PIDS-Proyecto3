// Demo en vivo dentro de la presentación: el mapa 3D de la web (frontend/, ruta #/mapa) en un marco.
// Usa la compilación local si está servida (npm --prefix frontend run preview -- --host 127.0.0.1),
// que va más fluida y no necesita conexión; si no responde, la web publicada.
// Dentro del marco, el teclado y el ratón controlan el mapa (← → capítulos, espacio reloj);
// «Volver a las láminas» devuelve el teclado a la presentación.
import { useEffect, useState, type MouseEvent } from "react";
import { useEstatico } from "./animacion";

const RUTA = "?sin-ayuda#/mapa/demanda";
const LOCAL = "http://127.0.0.1:4173/";
const WEB = "https://javiersaguar.github.io/PIDS-Proyecto3/";

type Origen = { url: string; local: boolean } | null;

function useOrigen(): Origen {
  const [origen, setOrigen] = useState<Origen>(null);
  useEffect(() => {
    const control = new AbortController();
    const espera = setTimeout(() => control.abort(), 1200);
    fetch(LOCAL, { mode: "no-cors", signal: control.signal })
      .then(() => setOrigen({ url: LOCAL + RUTA, local: true }))
      .catch(() => setOrigen({ url: WEB + RUTA, local: false }))
      .finally(() => clearTimeout(espera));
    return () => control.abort();
  }, []);
  return origen;
}

// Los clics en los controles de la demo no deben pasar de lámina.
const sinPasar = (f?: () => void) => (e: MouseEvent) => {
  e.stopPropagation();
  f?.();
};

export function DemoEnVivo() {
  const estatico = useEstatico();
  const origen = useOrigen();
  const [ampliada, setAmpliada] = useState(false);

  useEffect(() => {
    if (!ampliada) return;
    const salir = (e: KeyboardEvent) => e.key === "Escape" && setAmpliada(false);
    addEventListener("keydown", salir);
    return () => removeEventListener("keydown", salir);
  }, [ampliada]);

  if (estatico) return <div className="demo-marco vacio">Mapa 3D en vivo (#/mapa)</div>;

  const volver = () => {
    setAmpliada(false);
    (document.activeElement as HTMLElement | null)?.blur();
    window.focus();
  };

  return (
    <div className={`demo-caja${ampliada ? " ampliada" : ""}`} onClick={sinPasar()}>
      {origen ? (
        <iframe className="demo-marco" src={origen.url} title="Mapa 3D de la demo" allow="fullscreen" />
      ) : (
        <div className="demo-marco vacio">Buscando el mapa…</div>
      )}
      <div className="demo-barra">
        <span>{origen ? (origen.local ? "Mapa local · sin conexión" : "Web publicada · necesita conexión") : ""}</span>
        <button type="button" onClick={sinPasar(() => setAmpliada(!ampliada))}>{ampliada ? "Reducir" : "Ampliar"}</button>
        <button type="button" onClick={sinPasar(volver)}>Volver a las láminas</button>
      </div>
    </div>
  );
}
