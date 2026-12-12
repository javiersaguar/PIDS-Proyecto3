import { motion, type Easing } from "motion/react";
import { SUAVE, azar, useDireccion, useEstatico } from "./animacion";
import "./escenas-detalle.css";

// Alzado del patinete para las ilustraciones esquemáticas de inventario y recarga.
export function PatineteEsquema() {
  return (
    <g fill="none" strokeLinecap="round" strokeLinejoin="round">
      <path d="M-25 0 H26 L34 3 H-32 Z" fill="var(--tinta)" opacity=".34" />
      <g fill="var(--papel)" stroke="var(--tinta)" strokeWidth="3.6">
        <circle cx="-24" cy="-7" r="7" />
        <circle cx="23" cy="-7" r="7" />
      </g>
      {[-24, 23].map((x) => (
        <g key={x} transform={`translate(${x} -7)`}>
          <path stroke="var(--pizarra)" strokeWidth="1.2" d="M-4 0 H4 M0 -4 V4 M-3 -3 L3 3" />
          <circle r="2" fill="var(--azul)" />
        </g>
      ))}
      <path d="M-25 -8 L-21 -12 L9 -12 Q13 -12 15 -17 L19 -24 L23 -7" stroke="var(--tinta)" strokeWidth="3.4" />
      <path d="M-20 -13 H9 M18 -21 L10 -61" stroke="var(--azul)" strokeWidth="4.3" />
      <path d="M5 -62 H17 M-31 -13 Q-25 -20 -18 -14" stroke="var(--tinta)" strokeWidth="3" />
      <path d="M13 -59 Q21 -46 15 -43" stroke="var(--pizarra)" strokeWidth="1.2" />
      <path d="M-8 -10 H4" stroke="var(--sol)" strokeWidth="2" />
    </g>
  );
}

function Acople() {
  return (
    <g>
      <path d="M-15 0 H15 L19 4 H-18 Z" fill="var(--gris)" />
      <rect x="-7" y="-28" width="13" height="28" rx="3" fill="var(--pizarra)" />
      <path d="M-5 -19 L2 -20 L3 -11 L-4 -9 Z" fill="var(--papel)" />
      <circle cx="-1" cy="-24" r="1.8" fill="var(--naranja)" />
    </g>
  );
}

// Un mismo punto de carga alimenta los tres anclajes por turnos, en bucle mientras la lámina
// está en pantalla. Sin animación se ve la estación con los tres anclajes y sin turno activo.
const TURNO = 1.1, RAMAL = 1.05, CICLO = 3 * TURNO;
// Cada ramal recorre el ciclo entero y solo se enciende en su hueco: con repeatDelay los turnos
// se desfasan después de la primera vuelta.
function cicloRamal(turno: number): { pathLength: number[]; opacity: number[]; times: number[]; ease: Easing[] } {
  const a = (turno * TURNO) / CICLO, r = RAMAL / CICLO;
  const marcas = [a, a + 0.6 * r, a + r, 1];
  return a === 0
    ? { pathLength: [0, 1, 1, 0], opacity: [0, 1, 0, 0], times: marcas, ease: [SUAVE, SUAVE, "linear"] }
    : { pathLength: [0, 0, 1, 1, 0], opacity: [0, 0, 1, 0, 0], times: [0, ...marcas], ease: ["linear", SUAVE, SUAVE, "linear"] };
}
export function VinetaCarga() {
  const sentido = useDireccion();
  const estatico = useEstatico();
  return (
    <motion.svg className="vineta-carga" viewBox="0 0 360 96" aria-hidden="true"
      initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }}
      transition={{ delay: 1.2, duration: 0.6, ease: SUAVE }}>
      <rect x="7" y="46" width="31" height="43" rx="5" fill="var(--pizarra)" />
      <path d="m25 52-9 16h7l-4 12 13-21h-9z" fill="var(--papel)" />
      {[103, 207, 311].map((x, i) => {
        const ramal = `M38 81 H${x - 37} V64 H${x - 19}`;
        const turno = sentido === 1 ? i : 2 - i;
        const { pathLength, opacity, times, ease } = cicloRamal(turno);
        return <g key={x}>
          <path d={ramal} fill="none" stroke="var(--gris)" strokeWidth="2" />
          <g transform={`translate(${x} 71) scale(.8)`}><PatineteEsquema /></g>
          {!estatico && <motion.path d={ramal} stroke="var(--naranja)" strokeWidth="3" strokeLinecap="round" fill="none"
            initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength, opacity }}
            // Una curva por tramo: con una sola, el navegador la estira por toda la animación.
            transition={{ delay: 1.6, duration: CICLO, times, ease, repeat: Infinity }} />}
        </g>;
      })}
    </motion.svg>
  );
}

// La propuesta en pequeño: una estación conectada a la red eléctrica, con su cargador y los
// patinetes que van llegando. La torre aparece, la energía llega por el cable y la batería se llena.
// Es la red, no el sol, porque solo la estación de Via del Colosseo lleva panel.
function Estacion({ sentido, estatico }: { sentido: 1 | -1; estatico: boolean }) {
  const huecos = [152, 208, 264];
  const orden = sentido > 0 ? huecos : [...huecos].reverse();
  return (
    <>
      {/* Al atardecer, con la ciudad y los pinos detrás: es la lámina de conclusiones. */}
      <circle cx="257" cy="47" r="44" fill="#ec8146" opacity=".58" />
      <path d="M0 85 Q80 48 144 64 T344 47 V88 H0" fill="#b05639" opacity=".14" />
      <path d="M5 92 V72 H58 V63 H92 V74 H128 V62 H152 V72 H210 V66 H233 V74 H318 V58 H337 V92" fill="var(--azul)" opacity=".14" />
      <path d="M84 92 h212 l-47 10 H36 Z" fill="var(--tinta)" opacity=".24" />
      <g fill="var(--naranja)">
        {[68, 313, 328].map((x, i) => (
          <g key={x} transform={`translate(${x} 91) scale(${1 - 0.15 * i})`}>
            <path d="M-1 0 L-2 -26 Q-21 -26 -16 -34 Q-12 -43 1 -41 Q22 -42 17 -28 Q13 -25 4 -26 L1 0 Z" />
            <path d="M-14 -34 Q-7 -43 6 -39" stroke="#f6c580" strokeWidth="2" fill="none" />
          </g>
        ))}
      </g>
      <path d="M15 92 H327" stroke="var(--linea)" strokeWidth="3" />
      <motion.g initial={estatico ? false : { y: 34, opacity: 0 }} animate={{ y: 0, opacity: 1 }}
        transition={{ delay: 0.3, duration: 1.1, ease: SUAVE }}>
        {/* Torre de la red eléctrica. */}
        <path d="M30 92 L40 22 L50 92 M33 70 L47 70 M35 52 L45 52 M31 34 H49 M33 70 L45 52 M47 70 L35 52 M44 92 L33 70 M36 92 L47 70"
          stroke="var(--pizarra)" strokeWidth="2" strokeLinejoin="round" fill="none" />
      </motion.g>
      {/* Marquesina sobre los anclajes. */}
      <path d="M84 24 V92 M296 24 V92" stroke="var(--pizarra)" strokeWidth="3.4" />
      <path d="M74 25 L306 19" stroke="var(--tinta)" strokeWidth="4" strokeLinecap="round" />
      <path d="M72 22 L306 16 L289 8 L90 13 Z" fill="#884431" />
      <path d="M84 24 L103 41 M295 22 L278 38" stroke="var(--tinta)" strokeWidth="2" />
      {[145, 210, 275].map((x) => (
        <g key={x}>
          <path d={`M${x - 10} 24 h21 l23 67 h-61 Z`} fill="#fff3bd" opacity=".45" />
          <path d={`M${x - 6} 24 h14`} stroke="#fff4cc" strokeWidth="3" />
          <rect x={x + 10} y={71} width="6" height="21" rx="1" fill="var(--tinta)" />
          <circle cx={x + 13} cy="74" r="1.7" fill="#a2ffe4" />
        </g>
      ))}
      {/* Cargador con la batería que se llena. */}
      <rect x="100" y="48" width="26" height="44" rx="4" fill="var(--papel)" stroke="var(--tinta)" strokeWidth="2.6" />
      <rect x="107" y="56" width="12" height="22" rx="2" fill="none" stroke="var(--pizarra)" strokeWidth="1.6" />
      <rect x="110" y="53" width="6" height="3" rx="1" fill="var(--pizarra)" />
      <motion.rect x="109" y="58" width="8" height="18" rx="1" fill="var(--naranja)" style={{ originY: 1, transformBox: "fill-box" }}
        initial={estatico ? false : { scaleY: 0.1 }} animate={{ scaleY: 1 }} transition={{ delay: 1, duration: 1.6, ease: SUAVE }} />
      <motion.path d="M49 34 Q76 40 100 62" stroke="var(--naranja)" strokeWidth="2.4" strokeDasharray="3 5" fill="none"
        initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.8, duration: 0.6, ease: SUAVE }} />
      {/* Los patinetes llegan de uno en uno, desde el lado hacia el que se avanza. */}
      {orden.map((x, i) => (
        <motion.g key={x} initial={estatico ? false : { x: sentido * 70, opacity: 0 }} animate={{ x: 0, opacity: 1 }}
          transition={{ delay: 0.55 + i * 0.22, type: "spring", bounce: 0.3, duration: 0.9 }}>
          <g transform={`translate(${x} 92) scale(.78)`}><PatineteEsquema /></g>
        </motion.g>
      ))}
    </>
  );
}

// Un dibujo junto al titular enlaza cada resumen con una decisión de movilidad.
export function VinetaResumen({ tipo }: { tipo: "movilidad" | "estacion" }) {
  const estatico = useEstatico();
  const sentido = useDireccion();
  const inicio = sentido > 0 ? 50 : 294;
  const fin = sentido > 0 ? 294 : 50;
  return (
    <svg viewBox="0 0 344 108" className="vineta-resumen" aria-hidden="true">
      {tipo === "estacion" ? <Estacion sentido={sentido} estatico={estatico} /> : (
        <>
          <path d="M15 88 H327" stroke="var(--linea)" strokeWidth="3" />
          <path d="M22 94 H320" stroke="var(--linea)" strokeDasharray="2 7" />
          <g transform="translate(40 86)"><Acople /></g>
          <g transform="translate(303 86)"><Acople /></g>
          <motion.g initial={estatico ? false : { x: inicio }} animate={{ x: fin }}
            transition={{ delay: 0.45, duration: 1.7, ease: [0.65, 0, 0.35, 1] }}>
            <g transform={`translate(0 85) scale(${sentido > 0 ? 1 : -1} 1)`}><PatineteEsquema /></g>
          </motion.g>
        </>
      )}
    </svg>
  );
}

// Andar por las calles frente a la línea recta: unas manzanas, una persona que va de su origen a
// la estación por la calle y una paloma que hace el mismo viaje en línea recta. Salen a la vez y a
// la misma velocidad, así que la paloma llega antes: esa diferencia es la que mide el criterio a pie.
const BLOQUES = [30, 166, 302, 438, 574].flatMap((x, c) => [14, 82, 150].map((y, f) => ({ x, y, c, f })));
const ORIGEN = [40, 207] as const, ESTACION = [697, 71] as const;
const RUTA: [number, number][] = [[40, 207], [289, 207], [289, 139], [561, 139], [561, 71], [697, 71]];
const RUTA_D = "M" + RUTA.map(([x, y]) => `${x} ${y}`).join(" L");
const RUTA_INV = "M" + [...RUTA].reverse().map(([x, y]) => `${x} ${y}`).join(" L");
const TRAMOS = RUTA.slice(1).map(([x, y], i) => Math.hypot(x - RUTA[i][0], y - RUTA[i][1]));
const LARGO = TRAMOS.reduce((a, b) => a + b, 0);
const RECTA = Math.hypot(ESTACION[0] - ORIGEN[0], ESTACION[1] - ORIGEN[1]);
const TIEMPOS = TRAMOS.reduce<number[]>((acc, l) => [...acc, acc[acc.length - 1] + l / LARGO], [0]);
const ANDAR = 6.2, PAUSA = 1.4, ARRANQUE = 1.5;
const VUELO = (ANDAR * RECTA) / LARGO;

function Caminante() {
  const pierna = (signo: 1 | -1) => (
    <motion.path d="M0 -9 L0 0" stroke="var(--tinta)" strokeWidth="3.2" strokeLinecap="round" style={{ originX: 0.5, originY: 0 }}
      animate={{ rotate: [22 * signo, -22 * signo, 22 * signo] }} transition={{ duration: 0.5, repeat: Infinity, ease: "easeInOut" }} />
  );
  return (
    <g transform="scale(1.4)">
      <ellipse cx="0" cy="1" rx="7" ry="2" fill="var(--tinta)" opacity=".15" />
      {pierna(1)}
      {pierna(-1)}
      <path d="M0 -20 L0 -9" stroke="var(--azul)" strokeWidth="5" strokeLinecap="round" />
      <path d="M-4 -17 L4 -12" stroke="var(--tinta)" strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="0" cy="-25" r="4.2" fill="var(--tinta)" />
    </g>
  );
}

function Paloma() {
  return (
    <g transform="scale(1.7)">
      <motion.path d="M-10 0 Q-5 -7 0 0 Q5 -7 10 0" fill="none" stroke="var(--tinta)" strokeWidth="2.2" strokeLinecap="round"
        animate={{ scaleY: [1, -0.7, 1] }} transition={{ duration: 0.32, repeat: Infinity, ease: "easeInOut" }} />
      <ellipse cx="0" cy="0.5" rx="3.2" ry="2" fill="var(--tinta)" />
    </g>
  );
}

export function VinetaAcceso() {
  const estatico = useEstatico();
  const sentido = useDireccion();
  const bucle = { repeat: Infinity, ease: "linear" as const, delay: ARRANQUE };
  const angulo = (Math.atan2(ESTACION[1] - ORIGEN[1], ESTACION[0] - ORIGEN[0]) * 180) / Math.PI;
  return (
    <svg viewBox="0 0 720 232" className="vineta-acceso" aria-hidden="true">
      {BLOQUES.map(({ x, y, c, f }, i) => {
        const parque = c === 1 && f === 0;
        return (
          <motion.g key={i} initial={estatico ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 + 0.035 * (sentido > 0 ? i : BLOQUES.length - 1 - i), duration: 0.5, ease: SUAVE }}>
            <rect x={x} y={y} width={110} height={46} rx="5" fill={parque ? "rgba(46,110,104,.12)" : "var(--niebla)"} stroke="var(--linea)" />
            {parque
              ? [[20, 14], [46, 30], [70, 16], [92, 32], [34, 34]].map(([dx, dy]) => <circle key={dx} cx={x + dx} cy={y + dy} r="7" fill="var(--naranja)" opacity=".35" />)
              : [[8, 7, 38, 15], [52, 7, 50, 13], [8, 26, 26, 13], [40, 24, 62, 15]].map(([dx, dy, w, h], j) => (
                <rect key={j} x={x + dx} y={y + dy} width={w} height={h} rx="2" fill="var(--rejilla)" opacity={0.6 + 0.4 * azar(i * 4 + j)} />
              ))}
          </motion.g>
        );
      })}
      {/* Pasos de cebra en los cruces de la ruta. */}
      {[[289, 196], [561, 128]].map(([x, y]) => [0, 1, 2, 3].map((k) => (
        <rect key={`${x}-${k}`} x={x - 10 + k * 6} y={y + 1} width="3" height="9" fill="var(--papel)" opacity=".9" />
      )))}
      {/* La línea recta, con sus hormigas en marcha, y la ruta por las calles. */}
      <motion.path d={`M${ORIGEN[0]} ${ORIGEN[1]} L${ESTACION[0]} ${ESTACION[1]}`} stroke="var(--pizarra)" strokeWidth="2" strokeDasharray="6 7"
        initial={estatico ? false : { opacity: 0 }} animate={estatico ? { opacity: 1 } : { opacity: 1, strokeDashoffset: [0, -26] }}
        transition={{ opacity: { delay: 0.5, duration: 0.5 }, strokeDashoffset: { duration: 1, repeat: Infinity, ease: "linear" } }} />
      <motion.path d={sentido > 0 ? RUTA_D : RUTA_INV} fill="none" stroke="var(--azul)" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round"
        initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.5, duration: 1.1, ease: SUAVE }} />
      <text x={ORIGEN[0] + 0.22 * (ESTACION[0] - ORIGEN[0])} y={ORIGEN[1] + 0.22 * (ESTACION[1] - ORIGEN[1]) - 10} fontSize="16" fill="var(--pizarra)" textAnchor="middle"
        transform={`rotate(${angulo} ${ORIGEN[0] + 0.22 * (ESTACION[0] - ORIGEN[0])} ${ORIGEN[1] + 0.22 * (ESTACION[1] - ORIGEN[1])})`} className="vineta-rotulo">en línea recta</text>
      <text x={300} y={228} fontSize="16" fill="var(--azul)" className="vineta-rotulo">andando por las calles</text>
      {/* Origen y estación, con una onda cada vez que alguien llega. */}
      <circle cx={ORIGEN[0]} cy={ORIGEN[1]} r="7" fill="var(--papel)" stroke="var(--tinta)" strokeWidth="2.6" />
      {!estatico && (
        <motion.circle cx={ESTACION[0]} cy={ESTACION[1]} fill="none" stroke="var(--azul)" strokeWidth="2"
          initial={{ r: 12, opacity: 0 }} animate={{ r: [12, 12, 30], opacity: [0, 0.8, 0] }}
          transition={{ duration: ANDAR + PAUSA, times: [0, (ANDAR - 0.05) / (ANDAR + PAUSA), (ANDAR + 0.9) / (ANDAR + PAUSA)], repeat: Infinity, delay: ARRANQUE }} />
      )}
      <rect x={ESTACION[0] - 12} y={ESTACION[1] - 12} width="24" height="24" rx="5" fill="var(--azul)" />
      <g stroke="#fff8ee" strokeWidth="2" strokeLinecap="round" fill="none">
        <path d={`M${ESTACION[0] - 7} ${ESTACION[1] + 4} H${ESTACION[0] + 5} L${ESTACION[0] + 2} ${ESTACION[1] - 7} M${ESTACION[0]} ${ESTACION[1] - 7} H${ESTACION[0] + 6}`} />
        <circle cx={ESTACION[0] - 6} cy={ESTACION[1] + 6} r="2" /><circle cx={ESTACION[0] + 5} cy={ESTACION[1] + 6} r="2" />
      </g>
      {estatico ? (
        <g transform={`translate(${ESTACION[0] - 32} ${ESTACION[1] + 1})`}><Caminante /></g>
      ) : (
        <>
          <motion.g initial={{ x: ORIGEN[0], y: ORIGEN[1], opacity: 0 }}
            animate={{ x: RUTA.map((p) => p[0]), y: RUTA.map((p) => p[1]), opacity: [0, 1, 1, 1, 1, 1] }}
            transition={{ duration: ANDAR, times: TIEMPOS, repeatDelay: PAUSA, ...bucle }}>
            <Caminante />
          </motion.g>
          <motion.g initial={{ x: ORIGEN[0], y: ORIGEN[1] - 14, opacity: 0 }}
            animate={{ x: [ORIGEN[0], ESTACION[0]], y: [ORIGEN[1] - 14, ESTACION[1] - 16], opacity: [0, 1] }}
            transition={{ duration: VUELO, repeatDelay: ANDAR + PAUSA - VUELO, ...bucle, opacity: { duration: 0.3, delay: ARRANQUE, repeat: Infinity, repeatDelay: ANDAR + PAUSA - 0.3 } }}>
            <Paloma />
          </motion.g>
        </>
      )}
    </svg>
  );
}
