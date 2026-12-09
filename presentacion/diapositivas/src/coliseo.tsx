// El Coliseo de noche y, delante, una estación de patinetes con su marquesina. En bucle: alguien
// llega andando, desancla un patinete y se va; después otra persona llega en patinete, lo ancla y
// se marcha a pie. La portada empieza cogiendo y el cierre devolviendo. En impresión, o si el
// sistema pide menos movimiento, se pinta quieto con la estación llena.
//
// El anfiteatro se dibuja como un cilindro visto desde la calle: los vanos se estrechan hacia los
// lados y las cornisas bajan hacia los extremos, como en una foto. El anillo exterior está
// derruido a la izquierda y deja ver el interior, como el Coliseo real desde la Via dei Fori Imperiali.
import { useId, type ReactNode } from "react";
import { motion } from "motion/react";
import { SUAVE, azar, useDireccion, useEstatico } from "./animacion";

const W = 900, H = 760;
const T = 11; // segundos que dura el bucle entero (coger y devolver)
const ENTRADA = 1.2; // el bucle arranca cuando la lámina ya ha entrado
const ANCLAJES = [520, 592, 664, 736, 808]; // x de cada patinete anclado
const X0 = ANCLAJES[0]; // el anclaje que se usa
const SUELO = 677; // donde apoyan las ruedas y los pies en la estación
const CARRIL = 44; // cuánto baja el patinete para salir por la calzada
const PARADO = 470; // dónde se para la persona, junto al patinete
const FUERA_IZQ = -70, FUERA_DER = 560; // fuera del dibujo (la persona y el patinete)
const LLEGA = -640; // el patinete que vuelve entra por la izquierda, mirando hacia donde va
const E = 0.002; // un instante, en fracción del bucle

type Punto = [t: number, v: number];
type Pista = { valores: number[]; times: number[] };

// Ordena los puntos de las dos fases y quita los instantes repetidos (se queda con el primero).
function pista(puntos: Punto[]): Pista {
  const o = [...puntos].sort((a, b) => a[0] - b[0]).filter((p, i, todos) => i === 0 || p[0] > todos[i - 1][0]);
  return { valores: o.map((p) => p[1]), times: o.map((p) => p[0]) };
}
// Opacidad dentro de una fase que empieza en s y dura medio bucle: 1 en las ventanas [a, b].
function ventanas(s: number, vs: [number, number][]): Punto[] {
  const dentro = (u: number) => vs.some(([a, b]) => u >= a && u <= b);
  const p: Punto[] = [[s, dentro(0) ? 1 : 0]];
  for (const [a, b] of vs) {
    if (a > 0) p.push([s + a - E, 0], [s + a, 1]);
    if (b < 0.5) p.push([s + b, 1], [s + b + E, 0]);
  }
  p.push([s + 0.5, dentro(0.5) ? 1 : 0]);
  return p;
}
// Balanceo de ±amplitud mientras se camina entre a y b de la fase; quieto el resto.
function pasos(s: number, a: number, b: number, signo: 1 | -1, amplitud = 22): Punto[] {
  const p: Punto[] = [[s, 0]];
  if (a > 0) p.push([s + a - E, 0]);
  for (let k = 0, u = a; u <= b + 1e-9; k++, u += 0.02) p.push([s + u, (k % 2 ? amplitud : -amplitud) * signo]);
  p.push([s + b + E, 0], [s + 0.5, 0]);
  return p;
}

function bucle(p: Pista) {
  return { duration: T, times: p.times, repeat: Infinity, ease: "linear" as const, delay: ENTRADA };
}

// ── Personas ────────────────────────────────────────────────────────────────────────────────
type Ropa = { abrigo: string; sombra: string; pantalon: string; piel: string; pelo: string; bufanda?: string; mochila?: string };
const ROPA_A: Ropa = { abrigo: "#3f8a80", sombra: "#2c635c", pantalon: "#2b3040", piel: "#e0b08a", pelo: "#2a1b14", bufanda: "#e2553a" };
const ROPA_B: Ropa = { abrigo: "#c88a2e", sombra: "#93641f", pantalon: "#363245", piel: "#9b6847", pelo: "#14100e", mochila: "#5a4a63" };

// Miembro que gira desde su extremo superior. El rectángulo invisible centra la caja en el eje,
// así el giro (originX 0,5 y originY 0) pivota justo en la cadera o el hombro.
function Miembro({ pista, children, arriba }: { pista?: Pista; children: ReactNode; arriba: number }) {
  const ancla = <rect x={-14} y={arriba} width={28} height={1} fill="none" />;
  if (!pista) return <g>{ancla}{children}</g>;
  return (
    <motion.g style={{ originX: 0.5, originY: 0 }} initial={{ rotate: pista.valores[0] }} animate={{ rotate: pista.valores }} transition={{ rotate: bucle(pista) }}>
      {ancla}
      {children}
    </motion.g>
  );
}

function Pierna({ ropa, detras }: { ropa: Ropa; detras?: boolean }) {
  return (
    <g opacity={detras ? 0.78 : 1}>
      <path d="M-5.5,-55 C-5.5,-32 -4.5,-16 -4,-4 L4,-4 C4.5,-16 5.5,-32 5.5,-55 Z" fill={ropa.pantalon} stroke="rgba(255,230,200,.18)" strokeWidth={1} />
      <path d="M-5,-5 H7 Q11,-5 11,-1.5 V0.5 H-5 Z" fill="#120e0c" />
    </g>
  );
}

function Brazo({ ropa, detras }: { ropa: Ropa; detras?: boolean }) {
  return (
    <g opacity={detras ? 0.8 : 1}>
      <path d="M-4.2,-94 C-4.6,-80 -4,-70 -3.2,-61 L3.2,-61 C4,-70 4.6,-80 4.2,-94 Z" fill={detras ? ropa.sombra : ropa.abrigo} />
      <circle cx={0} cy={-58} r={3.4} fill={ropa.piel} />
    </g>
  );
}

// Torso, cuello y cabeza mirando a la derecha, con los pies en (0, 0).
// cola: el extremo de la bufanda; en marcha lo dibuja el ciclista para que ondee.
function Cuerpo({ ropa, cola = true }: { ropa: Ropa; cola?: boolean }) {
  return (
    <g>
      {ropa.mochila && <rect x={-19} y={-96} width={10} height={30} rx={4} fill={ropa.mochila} />}
      <path d="M-10,-98 Q0,-103 10,-98 L12,-62 Q13,-46 11,-42 L-11,-42 Q-13,-46 -12,-62 Z" fill={ropa.abrigo} />
      <path d="M2,-97 L4,-44" stroke={ropa.sombra} strokeWidth={1.4} />
      <path d="M10,-96 L12,-62" stroke="rgba(255,226,180,.35)" strokeWidth={1.6} />
      {ropa.mochila && <path d="M-8,-96 Q-2,-84 -9,-70" stroke={ropa.mochila} strokeWidth={2.4} fill="none" />}
      <rect x={-3} y={-105} width={6} height={9} fill={ropa.piel} />
      {ropa.bufanda && <path d="M-7,-101 H8 V-95 H-7 Z" fill={ropa.bufanda} />}
      {ropa.bufanda && cola && <path d="M-6,-97 L-11,-82 L-6.5,-81 L-2,-96 Z" fill={ropa.bufanda} />}
      <circle cx={1.5} cy={-113} r={10.5} fill={ropa.piel} />
      <path d="M-9.5,-113 Q-9,-126 2,-125 Q12,-124 12,-115 Q7,-119 -1,-117 Q-5,-113 -6.5,-106 Q-9,-108 -9.5,-113 Z" fill={ropa.pelo} />
      <circle cx={7.5} cy={-114} r={1.1} fill="#1a1210" />
    </g>
  );
}

// Persona andando, con los pies en (0, 0). Mira a la derecha (1) o a la izquierda (−1).
function Persona({ mira, ropa, piernas }: { mira: 1 | -1; ropa: Ropa; piernas?: { a: Pista; b: Pista } }) {
  return (
    <g transform={`scale(${mira} 1)`}>
      <Miembro pista={piernas?.a} arriba={-94}><Brazo ropa={ropa} detras /></Miembro>
      <Miembro pista={piernas?.b} arriba={-55}><Pierna ropa={ropa} detras /></Miembro>
      <Miembro pista={piernas?.a} arriba={-55}><Pierna ropa={ropa} /></Miembro>
      <Cuerpo ropa={ropa} />
      <Miembro pista={piernas?.b} arriba={-94}><Brazo ropa={ropa} /></Miembro>
    </g>
  );
}

// ── Patinete ─────────────────────────────────────────────────────────────────────────────────
// Patinete de lado, mirando a la derecha, con el centro del tablero en x. En marcha lleva el faro
// encendido y las ruedas girando.
function Patinete({ x, y = SUELO, marcha, id }: { x: number; y?: number; marcha?: boolean; id: string }) {
  const rueda = (cx: number) => (
    <g transform={`translate(${cx} ${y - 10})`}>
      <circle r={10} fill="#0f0c0a" stroke="#3d332c" strokeWidth={1.2} />
      <circle r={6.2} fill="#8d8279" />
      {marcha ? (
        <motion.g animate={{ rotate: 360 }} transition={{ duration: 0.45, repeat: Infinity, ease: "linear" }}>
          <path d="M-6,0 H6 M-3,-5.2 L3,5.2 M3,-5.2 L-3,5.2" stroke="#4f4640" strokeWidth={1.3} />
        </motion.g>
      ) : (
        <path d="M-6,0 H6 M-3,-5.2 L3,5.2 M3,-5.2 L-3,5.2" stroke="#4f4640" strokeWidth={1.3} />
      )}
      <circle r={2} fill="#efe7dc" />
    </g>
  );
  return (
    <g>
      {marcha && <path d={`M${x + 22},${y - 32} L${x + 175},${y - 4} L${x + 175},${y + 10} Z`} fill={`url(#${id}-haz)`} />}
      {rueda(x - 22)}
      {rueda(x + 21)}
      <path d={`M${x - 35},${y - 12} A13,13 0 0 1 ${x - 12},${y - 19}`} fill="none" stroke="var(--azul)" strokeWidth={3.4} strokeLinecap="round" />
      <rect x={x - 34} y={y - 24} width={47} height={7} rx={3.5} fill="var(--azul)" />
      <path d={`M${x - 30},${y - 24.5} H${x + 9}`} stroke="#1a1411" strokeWidth={2} strokeLinecap="round" />
      <path d={`M${x - 33},${y - 17} H${x + 11}`} stroke="rgba(0,0,0,.35)" strokeWidth={1.6} />
      <path d={`M${x + 9},${y - 20} L${x + 21},${y - 11}`} stroke="#cfc7bd" strokeWidth={4} strokeLinecap="round" />
      <path d={`M${x + 21},${y - 11} L${x + 11},${y - 87}`} stroke="#ddd5ca" strokeWidth={5.2} strokeLinecap="round" />
      <path d={`M${x + 18},${y - 34} L${x + 15.8},${y - 51}`} stroke="var(--azul)" strokeWidth={5.4} />
      <path d={`M${x + 1},${y - 87} H${x + 22}`} stroke="#ddd5ca" strokeWidth={4.4} strokeLinecap="round" />
      <path d={`M${x - 1},${y - 87} H${x + 5} M${x + 18},${y - 87} H${x + 24}`} stroke="#15110f" strokeWidth={5.6} strokeLinecap="round" />
      <rect x={x + 8} y={y - 93} width={7} height={4} rx={1} fill="#15110f" />
      <circle cx={x + 19.4} cy={y - 29} r={3.4} fill={marcha ? "#fff6dc" : "#b9ad9e"} />
      {marcha && <circle cx={x + 19.4} cy={y - 29} r={9} fill="#ffe7a8" opacity={0.35} />}
      <rect x={x - 37} y={y - 23} width={4} height={4} rx={1} fill="#ff4a3d" opacity={marcha ? 1 : 0.55} />
    </g>
  );
}

// La persona subida al patinete, con las manos en el manillar y la bufanda al viento.
function Ciclista({ ropa, id, quieto }: { ropa: Ropa; id: string; quieto: boolean }) {
  const pie = SUELO - 24, cadera = pie - 50, hx = X0 - 9;
  return (
    <g>
      <Patinete x={X0} marcha id={id} />
      <path d={`M${hx},${cadera} L${hx - 3},${cadera + 26} L${X0 - 18},${pie}`} stroke={ropa.pantalon} strokeWidth={9} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={0.8} />
      <path d={`M${hx},${cadera} L${hx + 6},${cadera + 25} L${X0 + 1},${pie}`} stroke={ropa.pantalon} strokeWidth={9.5} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d={`M${X0 - 24},${pie + 1} H${X0 - 11} M${X0 - 5},${pie + 1} H${X0 + 8}`} stroke="#120e0c" strokeWidth={4.5} strokeLinecap="round" />
      <g transform={`translate(${hx} ${cadera + 42}) rotate(9)`}>
        {ropa.bufanda && !quieto && (
          <motion.path d="M-5,-97 L-17,-90 L-15,-86 L-3,-93 Z" fill={ropa.bufanda} style={{ originX: 1, originY: 0 }}
            animate={{ rotate: [0, -16, 4, -10, 0] }} transition={{ duration: 0.9, repeat: Infinity, ease: "easeInOut" }} />
        )}
        <Cuerpo ropa={ropa} cola={quieto} />
      </g>
      <path d={`M${hx + 9},${cadera - 46} L${hx + 19},${cadera - 25} L${X0 + 13},${SUELO - 87}`} stroke={ropa.abrigo} strokeWidth={7} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx={X0 + 14} cy={SUELO - 87} r={3.6} fill={ropa.piel} />
    </g>
  );
}

// ── El Coliseo ───────────────────────────────────────────────────────────────────────────────
const BASE = 600, PISOS = [512, 424, 336], ATICO = 270;
const CX = 450, R = 410, R_INT = 352, OJO = 640;
const ABRE = (78 * Math.PI) / 180, VANOS = 22;
const ang = (k: number) => -ABRE + (2 * ABRE * k) / VANOS;
const X = (k: number, r = R) => CX + r * Math.sin(ang(k));
// Las líneas horizontales caen hacia los lados: son la parte del anillo que queda más lejos.
const Y = (y0: number, k: number) => y0 + (OJO - y0) * 0.11 * (1 - Math.cos(ang(k)));
const pt = (k: number, y0: number, r = R) => `${X(k, r).toFixed(1)},${Y(y0, k).toFixed(1)}`;
const curva = (y0: number, k0: number, k1: number, r = R) => {
  const p: string[] = [];
  for (let k = k0; k <= k1 + 1e-9; k += 0.25) p.push(pt(k, y0, r));
  return p;
};

// Borde roto del anillo exterior a la izquierda: escalones irregulares de piso en piso.
const ROTO: [number, number][] = [
  [0, 566], [0.5, 546], [1.1, 540], [1.4, 504], [2.2, 494], [2.55, 458], [3.4, 450], [3.75, 414],
  [4.6, 404], [4.95, 370], [5.8, 360], [6.15, 326], [7.0, 316], [7.35, 292], [8.2, 284], [8.55, ATICO],
];
const K_ROTO = ROTO[ROTO.length - 1][0];
const SILUETA = `M${pt(0, BASE)} ` + ROTO.map(([k, y]) => `L${pt(k, y)}`).join(" ") + " L" +
  curva(ATICO, K_ROTO, VANOS).join(" L") + ` L${pt(VANOS, BASE)} L` + curva(BASE, 0, VANOS).reverse().join(" L") + " Z";
const BORDE_ALTO = `M${pt(0, BASE)} ` + ROTO.map(([k, y]) => `L${pt(k, y)}`).join(" ") + " L" + curva(ATICO, K_ROTO, VANOS).join(" L");
const INTERIOR = `M${pt(0, BASE, R_INT)} L${pt(0, 440, R_INT)} L${pt(0.5, 432, R_INT)} L${pt(0.9, 398, R_INT)} L${pt(1.6, 388, R_INT)} L${pt(2.0, 352, R_INT)} L${pt(2.7, 344, R_INT)} L${pt(3.0, 326, R_INT)} L` +
  curva(326, 3.25, 13, R_INT).join(" L") + ` L${pt(13, BASE, R_INT)} L` + curva(BASE, 0, 13, R_INT).reverse().join(" L") + " Z";

// Vano en arco de un piso: abertura con medio punto, desde el suelo del piso hasta su techo.
function arco(k: number, abajo: number, arriba: number, r = R, ancho = 0.31) {
  const xa = X(k, r), xb = X(k + 1, r), xc = (xa + xb) / 2, w = (xb - xa) * ancho;
  const yb = Y(abajo, k + 0.5) - 5, yt = Y(arriba, k + 0.5) + 15;
  return { d: `M${xc - w},${yb} L${xc - w},${yt + w} A${w},${w} 0 0 1 ${xc + w},${yt + w} L${xc + w},${yb} Z`, xc, w, yb, yt };
}

function Coliseo({ id, quieto }: { id: string; quieto: boolean }) {
  const sentido = useDireccion();
  const vanos = Array.from({ length: VANOS }, (_, k) => k);
  const pisos = [0, 1, 2].map((p) => ({ abajo: [BASE, ...PISOS][p], arriba: PISOS[p] }));
  // Lado del vano que se ve por dentro: el que mira al centro del dibujo.
  const intrados = (k: number, a: ReturnType<typeof arco>) => {
    const s = Math.sin(ang(k + 0.5)), g = Math.abs(s) * a.w * 0.55;
    const x = s < 0 ? a.xc + a.w : a.xc - a.w;
    const x2 = s < 0 ? x - g : x + g;
    return `M${x},${a.yb} L${x},${a.yt + a.w} L${x2},${a.yt + a.w + 4} L${x2},${a.yb} Z`;
  };
  return (
    <g>
      <ellipse cx={450} cy={470} rx={500} ry={260} fill={`url(#${id}-halo)`} />

      {/* Anillo interior: solo asoma donde el exterior se ha caído. */}
      <g clipPath={`url(#${id}-interior)`}>
        <rect x={0} y={250} width={W} height={BASE - 250} fill={`url(#${id}-piedra-int)`} />
        <rect x={0} y={250} width={W} height={BASE - 250} fill={`url(#${id}-focos)`} />
        {[506, 412].map((y0) => (
          <g key={y0}>
            <polyline points={curva(y0 + 4, 0, 13, R_INT).join(" ")} fill="none" stroke="#24190f" strokeWidth={5} opacity={0.8} />
            <polyline points={curva(y0, 0, 13, R_INT).join(" ")} fill="none" stroke="#d3ac7f" strokeWidth={2} opacity={0.5} />
          </g>
        ))}
        {vanos.slice(0, 13).flatMap((k) => [[BASE, 506], [506, 412], [412, 326]].map(([ab, ar], p) => {
          const a = arco(k, ab, ar, R_INT, 0.3);
          return <path key={`${k}-${p}`} d={a.d} fill={azar(k * 7 + p) > 0.35 ? `url(#${id}-vano)` : "#120c09"} opacity={0.75} />;
        }))}
      </g>

      {/* Anillo exterior: travertino iluminado desde abajo, tres pisos de arcos y el ático. */}
      <g clipPath={`url(#${id}-silueta)`}>
        <rect x={0} y={250} width={W} height={BASE - 250} fill={`url(#${id}-piedra)`} />
        <rect x={0} y={250} width={W} height={BASE - 250} fill={`url(#${id}-travertino)`} />
        <rect x={0} y={250} width={W} height={BASE - 250} fill={`url(#${id}-focos)`} />
        {/* Hiladas de sillares. */}
        {Array.from({ length: 30 }, (_, f) => {
          const y0 = ATICO + 6 + f * 11.3;
          return <polyline key={`h${f}`} points={curva(y0, 0, VANOS).join(" ")} fill="none" stroke="#3b2c20" strokeWidth={0.8} opacity={0.35} />;
        })}
        {pisos.map(({ abajo, arriba }, p) =>
          vanos.map((k) => {
            const a = arco(k, abajo, arriba);
            const luz = azar(k * 3 + p * 41) > 0.42;
            return (
              <g key={`${p}-${k}`}>
                <path d={a.d} fill={luz ? `url(#${id}-vano)` : "#140d09"} />
                <path d={a.d} fill={`url(#${id}-boveda)`} />
                <path d={intrados(k, a)} fill="#5c4532" opacity={0.85} />
                <use href={`#${id}-dovelas`} transform={`translate(${a.xc} ${a.yt + a.w}) scale(${a.w})`} />
              </g>
            );
          }),
        )}
        {/* Arcos que se encienden en ola de izquierda a derecha al entrar la lámina. */}
        {pisos.flatMap(({ abajo, arriba }, p) => vanos.filter((k) => azar(k * 5 + p * 13 + 11) > 0.62).map((k) => {
          const a = arco(k, abajo, arriba);
          return (
            <motion.path key={`l${p}-${k}`} d={a.d} fill="#ffc66e"
              initial={quieto ? false : { opacity: 0 }} animate={{ opacity: 0.08 + 0.15 * azar(k + p * 7) }}
              transition={{ delay: 0.4 + (sentido > 0 ? a.xc / W : 1 - a.xc / W) * 1.2 + p * 0.08, duration: 0.6, ease: SUAVE }} />
          );
        }))}
        {/* Semicolumnas adosadas con capitel, entre vano y vano. */}
        {pisos.flatMap(({ abajo, arriba }, p) => vanos.slice(1).map((k) => {
          const x = X(k), w = (X(k + 0.5) - X(k - 0.5)) * 0.15, yb = Y(abajo, k), yt = Y(arriba, k) + 9;
          const luz = 0.55 + 0.45 * Math.cos(ang(k));
          return (
            <g key={`c${p}-${k}`}>
              <rect x={x - w / 2} y={yt} width={w} height={yb - yt} fill="#b89068" opacity={0.42 * luz} />
              <rect x={x + (ang(k) < 0 ? w / 2 - 1.5 : -w / 2)} y={yt} width={1.5} height={yb - yt} fill="#2a1d14" opacity={0.6} />
              <rect x={x - w * 0.8} y={yt - 3} width={w * 1.6} height={5} fill="#d4ad82" opacity={0.6 * luz} />
            </g>
          );
        }))}
        {/* Cornisas: una línea de luz encima y su sombra debajo. */}
        {[...PISOS, ATICO + 3].map((y0) => (
          <g key={y0}>
            <polyline points={curva(y0 + 4, 0, VANOS).join(" ")} fill="none" stroke="#2a1d14" strokeWidth={5} opacity={0.75} />
            <polyline points={curva(y0, 0, VANOS).join(" ")} fill="none" stroke="#e2bd8f" strokeWidth={2.4} opacity={0.75} />
          </g>
        ))}
        {/* Ático: ventanas cada dos vanos, pilastras planas y ménsulas arriba. */}
        {vanos.map((k) => {
          const xa = X(k), xb = X(k + 1), xc = (xa + xb) / 2, w = (xb - xa) * 0.17;
          const y = Y(PISOS[2], k + 0.5);
          return (
            <g key={`a${k}`}>
              {k % 2 === 1 && <rect x={xc - w} y={y - 46} width={2 * w} height={22} rx={1.5} fill="#170f0b" />}
              <rect x={xa - 1.2} y={Y(ATICO, k) + 8} width={2.4} height={y - Y(ATICO, k) - 12} fill="#3b2b1f" opacity={0.6} />
              {[0.2, 0.5, 0.8].map((f) => <rect key={f} x={xa + (xb - xa) * f - 1.6} y={Y(ATICO, k + f) + 6} width={3.2} height={4} fill="#2a1d14" opacity={0.8} />)}
            </g>
          );
        })}
        {/* Mechinales y desgaste de la piedra. */}
        {Array.from({ length: 150 }, (_, i) => (
          <ellipse key={`m${i}`} cx={40 + azar(i + 200) * 820} cy={ATICO + 10 + azar(i + 500) * 320} rx={1.4 + azar(i) * 1.4} ry={1.1}
            fill="#24180f" opacity={0.35} />
        ))}
      </g>
      <path d={BORDE_ALTO} fill="none" stroke="#f0cf9e" strokeWidth={2} opacity={0.55} strokeLinejoin="round" />
      {/* Bruma a ras de suelo, que se mueve despacio delante de la base. */}
      <motion.ellipse cx={450} cy={598} rx={500} ry={26} fill="#f4dcc0" opacity={0.08} filter={`url(#${id}-difumina)`}
        animate={quieto ? undefined : { x: [-30, 30, -30] }} transition={{ duration: 18, repeat: Infinity, ease: "easeInOut" }} />
    </g>
  );
}

// Pino piñonero: copa plana y ancha sobre un tronco curvo, la silueta de Roma.
function Pino({ x, y, escala = 1, espejo = false }: { x: number; y: number; escala?: number; espejo?: boolean }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${espejo ? -escala : escala} ${escala})`}>
      <path d="M0,0 C-2,-60 6,-120 -4,-190 M-3,-150 C-20,-170 -40,-178 -58,-186 M-2,-168 C14,-180 34,-188 56,-192"
        stroke="#0d0a09" strokeWidth={9} fill="none" strokeLinecap="round" />
      {[[-70, -200, 62, 22], [-20, -214, 70, 26], [40, -206, 62, 22], [-40, -190, 54, 16], [18, -194, 58, 16], [80, -196, 40, 15]].map(([cx, cy, rx, ry], i) => (
        <ellipse key={i} cx={cx} cy={cy} rx={rx} ry={ry} fill="#0f0c0b" />
      ))}
      {/* Mechones de la copa con el reflejo de la ciudad por arriba. */}
      {Array.from({ length: 22 }, (_, i) => {
        const x = -118 + azar(i + 300) * 230, y = -232 + azar(i + 330) * 30;
        return <ellipse key={`m${i}`} cx={x} cy={y} rx={10 + azar(i) * 14} ry={4 + azar(i + 7) * 4} fill={i % 3 ? "#1c1611" : "#2b2118"} />;
      })}
    </g>
  );
}

// Farola romana de hierro con su farol encendido.
function Farola({ x, id, quieto, retardo }: { x: number; id: string; quieto: boolean; retardo: number }) {
  const base = SUELO + 14;
  return (
    <g>
      <ellipse cx={x} cy={base} rx={120} ry={20} fill={`url(#${id}-charco)`} />
      <g transform={`translate(${x} ${base})`} fill="#efb87a">
        <path d="M-9 5q9-2 17 0l-3 1h-17Zm-6 7 28-1 4 1.5-30 1ZM-17 19l11-1 6 1-13 1Zm16 1 11-2 7 1-13 2ZM-8 26l17-1 3 1-17 1Z" opacity=".34" />
      </g>
      <motion.circle cx={x} cy={base - 222} r={95} fill={`url(#${id}-farol)`}
        animate={quieto ? undefined : { opacity: [0.85, 1, 0.9, 1, 0.85] }} transition={{ duration: 5, repeat: Infinity, delay: retardo }} />
      <path d={`M${x - 9},${base} H${x + 9} L${x + 5},${base - 26} H${x - 5} Z`} fill="#16110e" />
      <rect x={x - 2.6} y={base - 205} width={5.2} height={182} fill="#16110e" />
      <path d={`M${x - 14},${base - 206} H${x + 14} L${x + 10},${base - 214} H${x - 10} Z`} fill="#16110e" />
      <path d={`M${x - 11},${base - 214} L${x - 14},${base - 240} H${x + 14} L${x + 11},${base - 214} Z`} fill="#ffd98e" />
      <path d={`M${x},${base - 214} V${base - 240} M${x - 12},${base - 227} H${x + 12}`} stroke="#16110e" strokeWidth={1.6} />
      <path d={`M${x - 17},${base - 240} H${x + 17} L${x},${base - 256} Z`} fill="#16110e" />
      <circle cx={x} cy={base - 259} r={3} fill="#16110e" />
    </g>
  );
}

export function EstacionColiseo({ empieza = "coger" }: { empieza?: "coger" | "devolver" }) {
  const quieto = useEstatico();
  const id = `coliseo${useId().replace(/:/g, "")}`;
  const C = empieza === "coger" ? 0 : 0.5; // inicio de la fase de coger
  const D = 0.5 - C; // inicio de la fase de devolver
  // Fase de coger: llega andando (0–0,16), desancla (0,16–0,2) y se va en patinete (0,2–0,42).
  // Fase de devolver: llega en patinete desde la izquierda (0–0,19), ancla (0,19–0,21) y se va andando (0,24–0,42).
  const andaA = pista([[C, FUERA_IZQ], [C + 0.16, PARADO], [C + 0.5, PARADO], [D, FUERA_IZQ], [D + 0.5, FUERA_IZQ]]);
  const verA = pista([...ventanas(C, [[0, 0.2 - E]]), ...ventanas(D, [])]);
  const ciclA = {
    x: pista([[C, 0], [C + 0.24, 0], [C + 0.42, FUERA_DER], [C + 0.5, FUERA_DER], [D, FUERA_DER], [D + 0.5, 0]]),
    y: pista([[C, 0], [C + 0.2, 0], [C + 0.235, CARRIL], [C + 0.5, CARRIL], [D, CARRIL], [D + 0.5, 0]]),
    ver: pista([...ventanas(C, [[0.2, 0.42]]), ...ventanas(D, [])]),
  };
  const ciclB = {
    x: pista([[D, LLEGA], [D + 0.15, 0], [D + 0.5, 0], [C, LLEGA], [C + 0.5, LLEGA]]),
    y: pista([[D, CARRIL], [D + 0.155, CARRIL], [D + 0.19, 0], [D + 0.5, 0], [C, CARRIL], [C + 0.5, CARRIL]]),
    ver: pista([...ventanas(D, [[0, 0.2 - E]]), ...ventanas(C, [])]),
  };
  const andaB = pista([[D, PARADO], [D + 0.24, PARADO], [D + 0.42, FUERA_IZQ], [D + 0.5, FUERA_IZQ], [C, PARADO], [C + 0.5, PARADO]]);
  const verB = pista([...ventanas(D, [[0.2, 0.42]]), ...ventanas(C, [])]);
  const anclado = pista([...ventanas(C, [[0, 0.2 - E]]), ...ventanas(D, [[0.2, 0.5]])]);
  const verde = pista([...ventanas(C, [[0, 0.16]]), ...ventanas(D, [[0.21, 0.5]])]);
  const ambar = pista([...ventanas(C, [[0.16, 0.172], [0.18, 0.192]]), ...ventanas(D, [[0.18, 0.192], [0.198, 0.21]])]);
  const apagado = pista([...ventanas(C, [[0.2, 0.5]]), ...ventanas(D, [[0, 0.18]])]);
  // Onda del piloto al desanclar (coger, 0,16) y al anclar (devolver, 0,19).
  const radio = (s: number, u: number): Punto[] => [[s, 8], [s + u, 8], [s + u + 0.06, 48], [s + u + 0.06 + E, 8], [s + 0.5, 8]];
  const brillo = (s: number, u: number): Punto[] => [[s, 0], [s + u - E, 0], [s + u, 0.9], [s + u + 0.06, 0], [s + 0.5, 0]];
  const ondaR = pista([...radio(C, 0.16), ...radio(D, 0.19)]);
  const ondaO = pista([...brillo(C, 0.16), ...brillo(D, 0.19)]);
  const piernasA = { a: pista([...pasos(C, 0, 0.16, 1), ...pasos(D, 0.5, 0.4, 1)]), b: pista([...pasos(C, 0, 0.16, -1), ...pasos(D, 0.5, 0.4, -1)]) };
  const piernasB = { a: pista([...pasos(D, 0.24, 0.42, 1), ...pasos(C, 0.5, 0.4, 1)]), b: pista([...pasos(D, 0.24, 0.42, -1), ...pasos(C, 0.5, 0.4, -1)]) };
  const luz = (x: number) => [x + 33, SUELO - 44] as const;
  const [lx, ly] = luz(X0);
  // El bucle arranca desde su primer fotograma (con initial={false}, motion no anima al montar).
  const op = (p: Pista) => ({ initial: { opacity: p.valores[0] }, animate: { opacity: p.valores }, transition: { opacity: bucle(p) } });
  const techo = (x: number) => 548 - ((x - 386) / 492) * 8; // la marquesina cae un poco hacia la izquierda

  return (
    <svg className="escena coliseo" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label="El Coliseo de noche con una estación de patinetes delante: una persona coge un patinete y se va; otra llega y lo deja anclado">
      <defs>
        <clipPath id={`${id}-marco`}><rect width={W} height={H} /></clipPath>
        <clipPath id={`${id}-silueta`}><path d={SILUETA} /></clipPath>
        <clipPath id={`${id}-interior`}><path d={INTERIOR} /></clipPath>
        <pattern id={`${id}-travertino`} width="51" height="23" patternUnits="userSpaceOnUse">
          <path d="M4 3h7m18 2h12M16 13h8m11 5h4M0 21h7" stroke="#f4d0a6" strokeWidth="1.2" opacity=".21" />
          <path d="m8 7 7-1m12 9 5-1m7-5h6M5 18h3" stroke="#322421" strokeWidth="1.3" opacity=".36" />
        </pattern>
        <linearGradient id={`${id}-boveda`} x1="0" x2=".24" y1="0" y2="1">
          <stop stopColor="#0d0e17" stopOpacity=".87" />
          <stop offset=".58" stopColor="#201a24" stopOpacity=".36" />
          <stop offset="1" stopColor="#7b492b" stopOpacity=".06" />
        </linearGradient>
        <g id={`${id}-dovelas`} fill="none">
          <path d="M-1.1 0a1.1 1.1 0 0 1 2.2 0" stroke="#ecc49a" strokeOpacity=".64" strokeWidth=".15" />
          <path d="M-1.01 0a1.01 1.01 0 0 1 2.02 0" stroke="#44301f" strokeWidth=".07" />
          {Array.from({ length: 11 }, (_, i) => <path key={i} d="M0 -1.02v-.17"
            transform={`rotate(${(i - 5) * 15})`} stroke="#503c2f" strokeWidth=".054" />)}
        </g>
        <linearGradient id={`${id}-cielo`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#0a0d1f" />
          <stop offset="0.55" stopColor="#1c1830" />
          <stop offset="1" stopColor="#4a2b26" />
        </linearGradient>
        <radialGradient id={`${id}-halo`}>
          <stop offset="0" stopColor="#ffb760" stopOpacity={0.28} />
          <stop offset="1" stopColor="#ffb760" stopOpacity={0} />
        </radialGradient>
        <linearGradient id={`${id}-piedra`} x1="40" x2="860" y1="0" y2="0" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#3a2b20" />
          <stop offset="0.3" stopColor="#8d6a48" />
          <stop offset="0.52" stopColor="#a8825a" />
          <stop offset="0.72" stopColor="#8a6746" />
          <stop offset="1" stopColor="#2f241b" />
        </linearGradient>
        <linearGradient id={`${id}-piedra-int`} x1="40" x2="860" y1="0" y2="0" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#3a2b20" />
          <stop offset="0.35" stopColor="#7a5b3e" />
          <stop offset="1" stopColor="#4a382a" />
        </linearGradient>
        <linearGradient id={`${id}-focos`} x1="0" y1="250" x2="0" y2="600" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#0a0605" stopOpacity={0.5} />
          <stop offset="0.6" stopColor="#0a0605" stopOpacity={0} />
          <stop offset="1" stopColor="#ffb45c" stopOpacity={0.3} />
        </linearGradient>
        <radialGradient id={`${id}-vano`} cx="0.5" cy="0.7" r="0.7">
          <stop offset="0" stopColor="#ffcf7a" />
          <stop offset="0.55" stopColor="#c9732e" />
          <stop offset="1" stopColor="#3c1d0d" />
        </radialGradient>
        <radialGradient id={`${id}-farol`}>
          <stop offset="0" stopColor="#ffd88a" stopOpacity={0.55} />
          <stop offset="1" stopColor="#ffd88a" stopOpacity={0} />
        </radialGradient>
        <radialGradient id={`${id}-charco`}>
          <stop offset="0" stopColor="#ffcf80" stopOpacity={0.3} />
          <stop offset="1" stopColor="#ffcf80" stopOpacity={0} />
        </radialGradient>
        <linearGradient id={`${id}-haz`} x1="0" x2="1">
          <stop offset="0" stopColor="#fff1c4" stopOpacity={0.5} />
          <stop offset="1" stopColor="#fff1c4" stopOpacity={0} />
        </linearGradient>
        <linearGradient id={`${id}-led`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffe9b8" stopOpacity={0.22} />
          <stop offset="1" stopColor="#ffe9b8" stopOpacity={0} />
        </linearGradient>
        <linearGradient id={`${id}-suelo`} x1="0" y1="600" x2="0" y2="760" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#2e231b" />
          <stop offset="1" stopColor="#140f0c" />
        </linearGradient>
        <filter id={`${id}-difumina`} x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="9" /></filter>
        <filter id={`${id}-nube`} x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="12" /></filter>
        {/* Bordes fundidos con el fondo de la lámina: la escena no tiene marco. */}
        <linearGradient id={`${id}-fh`} x1="0" x2="1">
          <stop offset="0" stopColor="#000" /><stop offset="0.07" stopColor="#fff" />
          <stop offset="0.93" stopColor="#fff" /><stop offset="1" stopColor="#000" />
        </linearGradient>
        <linearGradient id={`${id}-fv`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#000" /><stop offset="0.12" stopColor="#fff" />
          <stop offset="0.95" stopColor="#fff" /><stop offset="1" stopColor="#000" />
        </linearGradient>
        <mask id={`${id}-mh`}><rect width={W} height={H} fill={`url(#${id}-fh)`} /></mask>
        <mask id={`${id}-mv`}><rect width={W} height={H} fill={`url(#${id}-fv)`} /></mask>
      </defs>
      <g clipPath={`url(#${id}-marco)`} mask={`url(#${id}-mh)`}>
        <g mask={`url(#${id}-mv)`}>
          <rect width={W} height={BASE + 4} fill={`url(#${id}-cielo)`} />
          {/* Luna con su halo y nubes que pasan despacio por delante. */}
          <circle cx={780} cy={104} r={120} fill="#ffe3b0" opacity={0.05} />
          <circle cx={780} cy={104} r={62} fill="#ffe3b0" opacity={0.1} />
          <circle cx={780} cy={104} r={31} fill="#ffeccb" />
          {[[770, 96, 6], [790, 112, 4.5], [784, 92, 3], [772, 114, 3.5]].map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r} fill="#e7cf9f" opacity={0.6} />)}
          {Array.from({ length: 26 }, (_, i) => {
            const [x, y] = [20 + azar(i + 40) * 860, 20 + azar(i + 70) * 250];
            return (
              <motion.circle key={i} cx={x} cy={y} r={0.9 + azar(i) * 1.5} fill="#fff3dc"
                initial={{ opacity: 0.6 }} animate={quieto ? undefined : { opacity: [0.2, 1, 0.2] }}
                transition={{ duration: 2 + 3 * azar(i + 9), repeat: Infinity, delay: 2 * azar(i + 5) }} />
            );
          })}
          {[[640, 140, 150, 16, 0], [180, 90, 190, 18, 6], [470, 60, 120, 12, 3]].map(([x, y, rx, ry, k]) => (
            <motion.ellipse key={k} cx={x} cy={y} rx={rx} ry={ry} fill="#9aa3c7" opacity={0.13} filter={`url(#${id}-nube)`}
              animate={quieto ? undefined : { x: [-40, 60, -40] }} transition={{ duration: 40 + k * 4, repeat: Infinity, ease: "easeInOut" }} />
          ))}

          <Coliseo id={id} quieto={quieto} />
          <Pino x={872} y={604} escala={1.05} />
          <Pino x={8} y={604} escala={0.82} espejo />

          {/* Plaza de sampietrini, la acera de la estación y la calzada. */}
          <rect x={0} y={BASE} width={W} height={H - BASE} fill={`url(#${id}-suelo)`} />
          {Array.from({ length: 12 }, (_, f) => {
            const y = BASE + 4 + 96 * Math.pow((f + 1) / 12, 1.25), paso = 10 + f * 2.4, alto = 3 + f * 0.9;
            return (
              <g key={`s${f}`} stroke="#4a392c" opacity={0.28}>
                <line x1={0} x2={W} y1={y} y2={y} strokeWidth={0.8} />
                {Array.from({ length: Math.ceil(W / paso) }, (_, j) => (
                  <line key={j} x1={j * paso + (f % 2) * paso / 2} x2={j * paso + (f % 2) * paso / 2} y1={y - alto} y2={y} strokeWidth={0.7} />
                ))}
              </g>
            );
          })}
          <rect x={0} y={BASE} width={W} height={30} fill="#ffb45c" opacity={0.07} />
          <line x1={0} x2={W} y1={BASE} y2={BASE} stroke="#5e4837" strokeWidth={3} />
          {!quieto && <motion.g aria-hidden="true" initial={{ x: -110 }} animate={{ x: W + 30 }}
            transition={{ delay: 2.6, duration: 5.2, ease: "linear" }}>
            <g transform={`translate(0 ${BASE + 9}) scale(.72)`}>
              <ellipse cx="46" cy="0" rx="47" ry="3" fill="#171414" opacity=".7" />
              <path d="M0-6v-8l9-5 9-12q5-6 21-6h10q13 1 20 17l16 5 5 6-1 6H2Z" fill="#9f937f" stroke="#392e2a" strokeWidth="1.4" />
              <path d="m16-20 8-11q2-3 12-3h4v14Zm28-14h7q7 1 14 14H44Z" fill="#343a46" />
              <path d="M2-11h85M42-18l1 11" fill="none" stroke="#635a50" />
              <path d="m69-18 12 4" stroke="#efce99" strokeWidth="1.5" />
              {[17, 69].map(x => <g key={x}><circle cx={x} cy="-5" r="7" fill="#1e1b1b" /><circle cx={x} cy="-5" r="3" fill="#8d8880" /></g>)}
              <path d="m86-14 40 8-40-3Z" fill="#f3d9a1" opacity=".18" />
              <path d="m85-14 4 1v3h-5Z" fill="#ffdfaa" /><path d="M2-15h4l-1 5H1Z" fill="#c35a43" />
            </g>
          </motion.g>}
          <rect x={0} y={SUELO + 20} width={W} height={H - SUELO - 20} fill="#120e0c" />
          <line x1={0} x2={W} y1={SUELO + 20} y2={SUELO + 20} stroke="#6b5444" strokeWidth={3} />
          <line x1={0} x2={W} y1={SUELO + CARRIL + 26} y2={SUELO + CARRIL + 26} stroke="#4a3a2e" strokeWidth={3} strokeDasharray="26 18" />

          <Farola x={70} id={id} quieto={quieto} retardo={0} />
          <Farola x={300} id={id} quieto={quieto} retardo={1.7} />

          {/* Estación: marquesina con el panel solar, luz bajo el techo, tótem y anclajes. */}
          <rect x={384} y={SUELO - 6} width={496} height={14} rx={3} fill="#3a2f27" />
          {ANCLAJES.map((x) => <line key={`b${x}`} x1={x + 44} x2={x + 44} y1={SUELO - 4} y2={SUELO + 6} stroke="#d9cbb8" strokeWidth={1.2} opacity={0.35} />)}
          <path d={`M392,${techo(392) - 2} L872,${techo(872) - 2} L880,${SUELO} L384,${SUELO} Z`} fill={`url(#${id}-led)`} />
          <rect x={395} y={techo(395)} width={6} height={SUELO - techo(395)} fill="#2a221c" />
          <rect x={862} y={techo(862)} width={6} height={SUELO - techo(862)} fill="#2a221c" />
          <path d={`M384,${techo(384)} L880,${techo(880)} L880,${techo(880) - 9} L384,${techo(384) - 9} Z`} fill="#2d2520" />
          <path d={`M388,${techo(388) - 9} L876,${techo(876) - 9} L872,${techo(872) - 15} L392,${techo(392) - 15} Z`} fill="#1b2740" />
          {Array.from({ length: 20 }, (_, j) => {
            const x = 400 + j * 24;
            return <line key={`p${j}`} x1={x} x2={x + 2} y1={techo(x) - 9} y2={techo(x) - 15} stroke="#41598a" strokeWidth={1} />;
          })}
          <path d={`M392,${techo(392) - 15} L872,${techo(872) - 15}`} stroke="#8fb0e8" strokeWidth={1} opacity={0.6} />
          <path d={`M390,${techo(390) + 1} L874,${techo(874) + 1}`} stroke="#ffeec6" strokeWidth={2.4} opacity={0.9} />
          <rect x={406} y={590} width={36} height={SUELO - 590} rx={5} fill="#352b24" />
          <rect x={411} y={597} width={26} height={30} rx={2} fill="var(--azul)" />
          <g stroke="#fff8ee" strokeWidth={2} strokeLinecap="round" fill="none">
            <line x1={416} y1={619} x2={429} y2={619} /><line x1={431} y1={619} x2={428} y2={605} /><line x1={426} y1={605} x2={433} y2={605} />
            <circle cx={418} cy={621} r={2.2} /><circle cx={431} cy={621} r={2.2} />
          </g>
          <rect x={412} y={634} width={24} height={4} rx={2} fill="#6fc7bd" opacity={0.8} />
          {ANCLAJES.map((x) => (
            <g key={x}>
              <rect x={x + 29} y={SUELO - 56} width={9} height={56} rx={4} fill="#4b3d33" />
              <rect x={x + 29} y={SUELO - 56} width={9} height={6} rx={3} fill="#7a6656" />
              <path d={`M${x + 30},${SUELO - 34} L${x + 22},${SUELO - 33}`} stroke="#1e1814" strokeWidth={2.4} strokeLinecap="round" />
              {x !== X0 && <circle cx={luz(x)[0]} cy={luz(x)[1]} r={4.5} className="piloto-verde" />}
              {x !== X0 && <Patinete x={x} id={id} />}
            </g>
          ))}

          {quieto ? (
            <>
              <circle cx={lx} cy={ly} r={4.5} className="piloto-verde" />
              <Patinete x={X0} id={id} />
              <g transform={`translate(${PARADO} ${SUELO})`}><Persona mira={1} ropa={ROPA_A} /></g>
            </>
          ) : (
            <>
              <motion.circle cx={lx} cy={ly} r={4.5} className="piloto-apagado" {...op(apagado)} />
              <motion.circle cx={lx} cy={ly} r={4.5} className="piloto-verde" {...op(verde)} />
              <motion.circle cx={lx} cy={ly} r={5.5} className="piloto-ambar" {...op(ambar)} />
              <motion.circle cx={lx} cy={ly} fill="none" className="piloto-onda" initial={{ r: ondaR.valores[0], opacity: ondaO.valores[0] }}
                animate={{ r: ondaR.valores, opacity: ondaO.valores }} transition={{ r: bucle(ondaR), opacity: bucle(ondaO) }} />
              <motion.g {...op(anclado)}><Patinete x={X0} id={id} /></motion.g>
              {/* Quien coge el patinete y quien lo devuelve. */}
              <motion.g initial={{ x: andaA.valores[0], opacity: verA.valores[0] }} animate={{ x: andaA.valores, opacity: verA.valores }} transition={{ x: bucle(andaA), opacity: bucle(verA) }}>
                <g transform={`translate(0 ${SUELO})`}><Persona mira={1} ropa={ROPA_A} piernas={piernasA} /></g>
              </motion.g>
              <motion.g initial={{ x: ciclA.x.valores[0], y: ciclA.y.valores[0], opacity: ciclA.ver.valores[0] }} animate={{ x: ciclA.x.valores, y: ciclA.y.valores, opacity: ciclA.ver.valores }}
                transition={{ x: { ...bucle(ciclA.x), ease: "easeIn" }, y: bucle(ciclA.y), opacity: bucle(ciclA.ver) }}>
                <Ciclista ropa={ROPA_A} id={id} quieto={quieto} />
              </motion.g>
              <motion.g initial={{ x: ciclB.x.valores[0], y: ciclB.y.valores[0], opacity: ciclB.ver.valores[0] }} animate={{ x: ciclB.x.valores, y: ciclB.y.valores, opacity: ciclB.ver.valores }}
                transition={{ x: { ...bucle(ciclB.x), ease: "easeOut" }, y: bucle(ciclB.y), opacity: bucle(ciclB.ver) }}>
                <Ciclista ropa={ROPA_B} id={id} quieto={quieto} />
              </motion.g>
              <motion.g initial={{ x: andaB.valores[0], opacity: verB.valores[0] }} animate={{ x: andaB.valores, opacity: verB.valores }} transition={{ x: bucle(andaB), opacity: bucle(verB) }}>
                <g transform={`translate(0 ${SUELO})`}><Persona mira={-1} ropa={ROPA_B} piernas={piernasB} /></g>
              </motion.g>
            </>
          )}
        </g>
      </g>
    </svg>
  );
}
