import { motion } from "motion/react";
import { SUAVE, useDireccion, useEstatico } from "./animacion";
import "./escenas-detalle.css";

// Alzado del patinete para las ilustraciones esquemáticas de inventario y recarga.
export function PatineteEsquema() {
  return (
    <g fill="none" strokeLinecap="round" strokeLinejoin="round">
      <g fill="var(--papel)" stroke="var(--tinta)" strokeWidth="3.6">
        <circle cx="-24" cy="-7" r="7" />
        <circle cx="23" cy="-7" r="7" />
      </g>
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

// La propuesta en pequeño: una estación con su marquesina solar, el cargador y los patinetes que
// van llegando. El sol sale, la energía baja del panel al cargador y la batería se llena.
function Estacion({ sentido, estatico }: { sentido: 1 | -1; estatico: boolean }) {
  const huecos = [152, 208, 264];
  const orden = sentido > 0 ? huecos : [...huecos].reverse();
  return (
    <>
      <path d="M15 92 H327" stroke="var(--linea)" strokeWidth="3" />
      <motion.g initial={estatico ? false : { y: 34, opacity: 0 }} animate={{ y: 0, opacity: 1 }}
        transition={{ delay: 0.3, duration: 1.1, ease: SUAVE }}>
        <circle cx="40" cy="30" r="10" fill="var(--sol)" />
        {Array.from({ length: 8 }, (_, k) => {
          const a = (k * Math.PI) / 4;
          return <path key={k} d={`M${40 + 14 * Math.cos(a)} ${30 + 14 * Math.sin(a)} L${40 + 19 * Math.cos(a)} ${30 + 19 * Math.sin(a)}`}
            stroke="var(--sol)" strokeWidth="2.4" strokeLinecap="round" />;
        })}
      </motion.g>
      {/* Marquesina con el panel solar encima. */}
      <path d="M84 24 V92 M296 24 V92" stroke="var(--pizarra)" strokeWidth="3.4" />
      <path d="M74 25 L306 19" stroke="var(--tinta)" strokeWidth="4" strokeLinecap="round" />
      <path d="M80 18 L300 12 L298 6 L82 12 Z" fill="var(--niebla)" stroke="var(--pizarra)" strokeWidth="1.4" />
      {Array.from({ length: 10 }, (_, k) => <path key={k} d={`M${102 + k * 20} ${17.4 - k * 0.55} L${103 + k * 20} ${11.4 - k * 0.55}`} stroke="var(--pizarra)" strokeWidth="1" />)}
      {/* Cargador con la batería que se llena. */}
      <rect x="100" y="48" width="26" height="44" rx="4" fill="var(--papel)" stroke="var(--tinta)" strokeWidth="2.6" />
      <rect x="107" y="56" width="12" height="22" rx="2" fill="none" stroke="var(--pizarra)" strokeWidth="1.6" />
      <rect x="110" y="53" width="6" height="3" rx="1" fill="var(--pizarra)" />
      <motion.rect x="109" y="58" width="8" height="18" rx="1" fill="var(--naranja)" style={{ originY: 1, transformBox: "fill-box" }}
        initial={estatico ? false : { scaleY: 0.1 }} animate={{ scaleY: 1 }} transition={{ delay: 1, duration: 1.6, ease: SUAVE }} />
      <motion.path d="M113 20 V48" stroke="var(--sol)" strokeWidth="2.4" strokeDasharray="3 5" fill="none"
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
export function VinetaResumen({ tipo }: { tipo: "movilidad" | "acceso" | "estacion" }) {
  const estatico = useEstatico();
  const sentido = useDireccion();
  const inicio = sentido > 0 ? 50 : 294;
  const fin = sentido > 0 ? 294 : 50;
  const calle = "M33 87 H117 V55 H188 V27 H301";
  return (
    <svg viewBox="0 0 344 108" className="vineta-resumen" aria-hidden="true">
      {tipo === "estacion" ? <Estacion sentido={sentido} estatico={estatico} /> : tipo === "movilidad" ? (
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
      ) : (
        <>
          {[0, 1, 2, 3].map((col) => [0, 1, 2].map((fila) => (
            <rect key={`${col}-${fila}`} x={43 + col * 71} y={5 + fila * 28} width={63} height={17}
              rx="3" fill="var(--niebla)" stroke="var(--linea)" />
          )))}
          <path d="M33 87 L301 27" stroke="var(--pizarra)" strokeWidth="1.8" strokeDasharray="5 6" />
          <motion.path d={sentido > 0 ? calle : "M301 27 H188 V55 H117 V87 H33"} fill="none" stroke="var(--azul)"
            strokeLinecap="round" strokeLinejoin="round" strokeWidth="4" initial={estatico ? false : { pathLength: 0 }}
            animate={{ pathLength: 1 }} transition={{ delay: 0.4, duration: 1.4, ease: SUAVE }} />
          <circle cx="33" cy="87" r="6" fill="var(--papel)" stroke="var(--tinta)" strokeWidth="2.5" />
          <rect x="295" y="21" width="12" height="12" rx="3" fill="var(--azul)" />
        </>
      )}
    </svg>
  );
}
