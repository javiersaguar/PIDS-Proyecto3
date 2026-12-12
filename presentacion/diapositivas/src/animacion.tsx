// Piezas de animación comunes. En modo impresión (PDF) todo se pinta ya en su estado final.
import { createContext, useContext, useEffect, useRef, type CSSProperties, type ReactNode } from "react";
import { animate, motion } from "motion/react";
import { num } from "./tipos";

export const Estatico = createContext(false);
export const useEstatico = () => useContext(Estatico);
export const IMPRIMIR = new URLSearchParams(location.search).has("imprimir");
export type Sentido = 1 | -1;
export const Direccion = createContext<Sentido>(1);
export const useDireccion = () => useContext(Direccion);
// ?fx=0 es el plan B si el proyector va lento: el cambio de lámina vuelve a ser un fundido corto.
export const SIN_EFECTOS = new URLSearchParams(location.search).get("fx") === "0";
// Lámina pintada en el menú de miniaturas: quieta y sin reproducir nada.
export const Miniatura = createContext(false);
// Lámina que se ha vuelto a poner con R (o al cargar la página), no a la que se ha llegado
// avanzando o retrocediendo.
export const Repite = createContext(false);

// Curva de salida rápida y frenada larga: el movimiento llega con fuerza y se posa suave.
export const SUAVE = [0.22, 1, 0.36, 1] as const;

// Props de animación: en impresión, sin estado inicial (se pinta el final).
export function useEntrada(retardo = 0, duracion = 0.8) {
  const estatico = useEstatico();
  return (desde: Record<string, number | string>, hasta: Record<string, number | string>) =>
    estatico
      ? { initial: false as const, animate: hasta }
      : { initial: desde, animate: hasta, transition: { duration: duracion, delay: retardo, ease: SUAVE } };
}

// Las tarjetas llegan por el lado al que se navega, algo giradas y pequeñas, y se posan con un
// rebote corto: hacia delante entran por la derecha y hacia atrás por la izquierda.
export function Aparece({ children, retardo = 0, className, style }: { children: ReactNode; retardo?: number; className?: string; style?: CSSProperties }) {
  const estatico = useEstatico();
  const sentido = useDireccion();
  return (
    <motion.div className={className} style={style}
      initial={estatico ? false : { opacity: 0, x: sentido * 96, y: 26, scale: 0.9, rotate: sentido * 2.2 }}
      animate={{ opacity: 1, x: 0, y: 0, scale: 1, rotate: 0 }}
      transition={{
        default: { type: "spring", bounce: 0.32, duration: 0.95, delay: retardo },
        opacity: { duration: 0.35, delay: retardo, ease: "easeOut" },
      }}>
      {children}
    </motion.div>
  );
}

// Texto que entra palabra a palabra desde debajo de una máscara.
export function Palabras({ texto, retardo = 0, paso = 0.055 }: { texto: string; retardo?: number; paso?: number }) {
  const estatico = useEstatico();
  const sentido = useDireccion();
  return (
    <span aria-label={texto}>
      {texto.split(" ").map((p, i, todas) => (
        <span key={i} aria-hidden>
          <span className="mascara">
            <motion.span
              style={{ display: "inline-block", transformOrigin: "0 100%" }}
              initial={estatico ? false : { y: sentido === 1 ? "115%" : "-115%", rotate: 7 * sentido }}
              animate={{ y: "0%", rotate: 0 }}
              transition={{ delay: retardo + paso * (sentido === 1 ? i : todas.length - 1 - i), duration: 0.9, ease: SUAVE }}
            >
              {p}
            </motion.span>
          </span>
          {i < todas.length - 1 ? " " : ""}
        </span>
      ))}
    </span>
  );
}

// Cifra que cuenta desde cero hasta su valor. Recibe el texto ya formateado («12 750», «95,1 %»,
// «−0,40») y conserva sus decimales, prefijo y sufijo. Los miles van separados por el espacio fino
// de num() (U+202F) o por un espacio normal.
const CIFRA = /^(.*?)(−?\d(?:[\d  ]*\d)?)(,\d+)?(.*)$/s;

export function Contador({ texto, retardo = 0, duracion = 1.6, svg = false }: { texto: string; retardo?: number; duracion?: number; svg?: boolean }) {
  const estatico = useEstatico();
  const ref = useRef<HTMLSpanElement & SVGTSpanElement>(null);
  const m = texto.match(CIFRA);
  useEffect(() => {
    if (!m || !ref.current) return;
    if (estatico) {
      ref.current.textContent = texto;
      return;
    }
    const [, antes, entero, decimales = "", despues] = m;
    const n = decimales.length ? decimales.length - 1 : 0;
    const valor = Number(entero.replace(/[  ]/g, "").replace("−", "-") + (n ? "." + decimales.slice(1) : ""));
    const el = ref.current;
    const pintar = (v: number) => (el.textContent = antes + num(v, n) + despues);
    pintar(0);
    const control = animate(0, valor, { duration: duracion, delay: retardo, ease: SUAVE, onUpdate: pintar });
    return () => control.stop();
    // El texto define la animación; si cambia, se vuelve a contar.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [texto, estatico]);
  if (svg) return <tspan ref={ref}>{texto}</tspan>;
  // El valor final ocupa su hueco desde el principio (invisible) y la cuenta se pinta encima: así la
  // cifra no cambia de ancho mientras cuenta y no mueve el resto de la lámina.
  return (
    <span className="contador">
      <span className="reserva" aria-hidden>{texto}</span>
      <span ref={ref}>{texto}</span>
    </span>
  );
}

// Ondas que se expanden alrededor de un punto para señalarlo.
export function Onda({ cx, cy, r, color, retardo = 0 }: { cx: number; cy: number; r: number; color: string; retardo?: number }) {
  if (useEstatico()) return null;
  return (
    <>
      {[0, 1].map((k) => (
        <motion.circle
          key={k}
          cx={cx}
          cy={cy}
          fill="none"
          stroke={color}
          strokeWidth={3}
          initial={{ r, opacity: 0 }}
          animate={{ r: [r, r * 3.6], opacity: [0.8, 0] }}
          transition={{ duration: 2.2, delay: retardo + 1.1 * k, repeat: Infinity, ease: "easeOut" }}
        />
      ))}
    </>
  );
}

// Número pseudoaleatorio estable a partir de un índice (para que cada recarga dibuje lo mismo).
export const azar = (i: number) => {
  const x = Math.sin(i * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};
