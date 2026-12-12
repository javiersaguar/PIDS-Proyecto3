// Demo en vivo dentro de la presentación: el mapa 3D de la web (frontend/, ruta #/mapa) en un marco.
// Usa la compilación local si está servida (npm --prefix frontend run preview -- --host 127.0.0.1),
// que va más fluida y no necesita conexión; si no responde, la web publicada.
// Dentro del marco, el teclado y el ratón controlan el mapa (← → capítulos, espacio reloj);
// «Volver a las láminas» devuelve el teclado a la presentación.
import { useEffect, useState, type MouseEvent, type ReactNode } from "react";
import { useEstatico } from "./animacion";
import SondaLocal from "./sonda-local.ts?worker&inline";

const RUTA = "?sin-ayuda#/mapa/demanda";
const LOCAL = "http://127.0.0.1:4173/";
const WEB = "https://javiersaguar.github.io/PIDS-Proyecto3/";

// undefined mientras se busca el mapa, null si tampoco hay una copia disponible sin red.
function useOrigen(activo: boolean): string | null | undefined {
  const [origen, setOrigen] = useState<string | null>();
  useEffect(() => {
    if (!activo) return;
    let cancelar: () => void;
    const buscar = () => {
      cancelar?.();
      setOrigen(undefined);
      // El servidor del aula puede responder por bucle local incluso con el wifi apagado.
      const sonda = new SondaLocal();
      const terminar = (local: boolean) => {
        cancelar();
        setOrigen(local ? LOCAL + RUTA : navigator.onLine ? WEB + RUTA : null);
      };
      const espera = window.setTimeout(() => terminar(false), 1200);
      cancelar = () => {
        clearTimeout(espera);
        sonda.onmessage = null;
        sonda.onerror = null;
        sonda.terminate();
      };
      sonda.onmessage = ({ data }: MessageEvent<boolean>) => terminar(data);
      sonda.onerror = () => terminar(false);
      sonda.postMessage(LOCAL);
    };
    buscar();
    addEventListener("online", buscar);
    addEventListener("offline", buscar);
    return () => {
      cancelar();
      removeEventListener("online", buscar);
      removeEventListener("offline", buscar);
    };
  }, [activo]);
  return origen;
}

// Los clics en los controles de la demo no deben pasar de lámina.
const sinPasar = (f?: () => void) => (e: MouseEvent) => {
  e.stopPropagation();
  f?.();
};

// `reserva` es lo que se ve si no hay mapa que cargar (sin red, al imprimir y en las miniaturas):
// el plano de la red, en vez de una caja vacía.
export function DemoEnVivo({ reserva }: { reserva?: ReactNode }) {
  const estatico = useEstatico();
  const origen = useOrigen(!estatico);
  const [ampliada, setAmpliada] = useState(false);

  useEffect(() => {
    if (!ampliada) return;
    const salir = (e: KeyboardEvent) => e.key === "Escape" && setAmpliada(false);
    addEventListener("keydown", salir);
    return () => removeEventListener("keydown", salir);
  }, [ampliada]);

  if (estatico || origen === null)
    return (
      <div className="demo-marco vacio con-reserva">
        <span>Mapa 3D en vivo (#/mapa)</span>
        {reserva && <div className="reserva-mapa" aria-hidden>{reserva}</div>}
      </div>
    );

  const volver = () => {
    setAmpliada(false);
    (document.activeElement as HTMLElement | null)?.blur();
    window.focus();
  };

  return (
    <div className={`demo-caja${ampliada ? " ampliada" : ""}`} onClick={sinPasar()}>
      {origen ? (
        <iframe className="demo-marco" src={origen} title="Mapa 3D de la demo" allow="fullscreen" />
      ) : (
        <div className="demo-marco vacio">Buscando el mapa…</div>
      )}
      <div className="demo-barra">
        <span />
        <button type="button" onClick={sinPasar(() => setAmpliada(!ampliada))}>{ampliada ? "Reducir" : "Ampliar"}</button>
        <button type="button" onClick={sinPasar(volver)}>Volver a las láminas</button>
      </div>
    </div>
  );
}
