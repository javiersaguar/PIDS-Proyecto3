// Ayudas del presentador: el guion de la lámina en pantalla (tecla G) y un menú con todas las
// láminas en miniatura para saltar a cualquiera (tecla D). Solo se ven al pulsarlas.
import { useEffect, useRef, type ReactNode } from "react";
import { AnimatePresence, motion } from "motion/react";
import { SUAVE } from "./animacion";
import { TramosDemo } from "./demo";
import DATOS from "./datos.json";

type Parte = { quien: string; parrafos: string[] };
const GUION = DATOS.guion as Record<string, Parte>;

// Negritas del guion (**…**) sin cargar un intérprete de Markdown.
function conNegritas(texto: string): ReactNode[] {
  return texto.split(/\*\*(.+?)\*\*/g).map((trozo, k) => (k % 2 ? <strong key={k}>{trozo}</strong> : trozo));
}

const parar = (e: { stopPropagation: () => void }) => e.stopPropagation();

export function PanelGuion({ abierto, id, numero, titulo, cerrar }: {
  abierto: boolean; id: string; numero: string; titulo: string; cerrar: () => void;
}) {
  const parte = GUION[id];
  return (
    <AnimatePresence>
      {abierto && (
        <motion.aside className="panel-guion" onClick={parar} onTouchStart={parar} onTouchEnd={parar}
          initial={{ opacity: 0, transform: "translateX(40px)" }} animate={{ opacity: 1, transform: "translateX(0px)" }}
          exit={{ opacity: 0, transform: "translateX(40px)" }} transition={{ duration: 0.25, ease: SUAVE }}
          aria-label={`Guion de la lámina ${numero}`}>
          <header>
            <span>Guion · lámina {numero}</span>
            <button type="button" onClick={cerrar} aria-label="Cerrar el guion">×</button>
          </header>
          <h2>{titulo}</h2>
          {parte ? (
            <>
              <p className="panel-quien">{parte.quien}</p>
              {parte.parrafos.map((p, k) => <p key={k}>{conNegritas(p)}</p>)}
              {id === "demo" && <TramosDemo />}
            </>
          ) : (
            <p>Esta lámina no tiene guion en src/guion.json.</p>
          )}
          <footer>G cierra · las flechas siguen pasando láminas</footer>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}

const ANCHO = 300;

export function MenuLaminas({ abierto, actual, elegida, titulos, numeros, pintar, ir, cerrar }: {
  abierto: boolean; actual: number; elegida: number; titulos: string[]; numeros: string[];
  pintar: (j: number) => ReactNode; ir: (j: number) => void; cerrar: () => void;
}) {
  const marcada = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (abierto) marcada.current?.scrollIntoView({ block: "nearest" });
  }, [abierto, elegida]);
  return (
    <AnimatePresence>
      {abierto && (
        <motion.div className="menu-laminas" onClick={(e) => { parar(e); cerrar(); }} onTouchStart={parar} onTouchEnd={parar}
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.2 }}
          role="dialog" aria-label="Ir a una lámina">
          <div className="menu-cabecera" onClick={parar}>
            <span>Ir a una lámina</span>
            <small>Flechas para elegir · Intro para ir · D o Esc para cerrar</small>
          </div>
          <motion.ul initial={{ transform: "translateY(16px)" }} animate={{ transform: "translateY(0px)" }} transition={{ duration: 0.3, ease: SUAVE }}>
            {titulos.map((titulo, j) => (
              <li key={j}>
                <button type="button" ref={j === elegida ? marcada : undefined}
                  data-actual={j === actual ? "" : undefined} data-elegida={j === elegida ? "" : undefined}
                  onClick={(e) => { parar(e); ir(j); }}>
                  <span className="menu-miniatura" style={{ width: ANCHO, height: (ANCHO * 1080) / 1920 }} aria-hidden>
                    {pintar(j)}
                  </span>
                  <span className="menu-titulo"><b>{numeros[j]}</b> {titulo}</span>
                </button>
              </li>
            ))}
          </motion.ul>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export const ESCALA_MINIATURA = ANCHO / 1920;
