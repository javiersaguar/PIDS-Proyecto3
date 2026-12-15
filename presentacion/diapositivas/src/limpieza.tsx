// Limpieza de los datos, en bucle mientras la lámina está en pantalla. Los registros en bruto
// salen sucios y pasan cinco útiles, uno por regla y en el orden en que se aplican: el plumero,
// el pulverizador, la escoba, el cepillo y la rasqueta. Cada uno quita su suciedad, la cifra baja
// lo que excluye su regla y la regla se enciende debajo, hasta quedar los viajes con los que se
// diseña. Todo sale de un único reloj, así que cada vuelta es idéntica. Sin animación (impresión,
// miniaturas o «reducir movimiento») se pinta el fotograma del final: la cifra limpia y las cinco
// reglas con lo que quita cada una.
import { useState } from "react";
import { useAnimationFrame } from "motion/react";
import { azar, useEstatico } from "./animacion";
import type { Datos } from "./tipos";
import { num } from "./tipos";

const W = 860, H = 700;
const CX = 430, BASE = 250, SUELO = 306;

// Reloj de una vuelta, en segundos.
const ARRANQUE = 0.9; // la escena se posa antes de que empiece la limpieza
const QUIETO = 1.1; // la cifra sucia, sola, antes de la primera pasada
const DURA = [1.5, 1.4, 2.1, 2.0, 1.6]; // plumero, pulverizador, escoba, cepillo y rasqueta
const ENTRE = 0.2;
const INICIO = DURA.map((_, k) => QUIETO + DURA.slice(0, k).reduce((a, d) => a + d + ENTRE, 0));
const LIMPIO = INICIO[4] + DURA[4];
const BRILLO = 1.3, MANTENER = 2.2, VUELTA = 0.9;
const RESET = LIMPIO + BRILLO + MANTENER;
const CICLO = RESET + VUELTA;
// Fotograma que se pinta sin animación: la cifra ya limpia, con sus destellos.
const T_FINAL = LIMPIO + BRILLO + 0.6;

const lim = (v: number) => Math.min(1, Math.max(0, v));
const tramo = (t: number, a: number, d: number) => lim((t - a) / d);
const salida = (p: number) => 1 - (1 - p) ** 3;
const vaiven = (p: number) => (p < 0.5 ? 4 * p ** 3 : 1 - (-2 * p + 2) ** 3 / 2);
// Un útil entra al principio de su pasada y se va al final.
const presente = (p: number, borde = 0.12) => (p <= 0 || p >= 1 ? 0 : Math.min(1, p / borde, (1 - p) / borde));
// La suciedad vuelve en la segunda mitad del reinicio, mota a mota.
const vuelve = (t: number, i: number) => tramo(t, RESET + VUELTA * 0.45 + 0.025 * (i % 8), VUELTA * 0.3);
// Cuánto se ha ido una mota (0 entera, 1 quitada) y si se está yendo, con su gesto, o vuelve a su sitio.
const quita = (t: number, tr: number, dr: number, i: number) =>
  t >= RESET ? { q: 1 - vuelve(t, i), va: 0 } : { q: tramo(t, tr, dr), va: 1 };

// Recorrido en x de los útiles que cruzan la cifra y momento en que pasan por un punto.
const PLUMERO = [30, 860], ESCOBA = [40, 742], CEPILLO = [70, 800], RASQUETA = [100, 790];
const pasa = (k: number, [x0, x1]: number[], x: number) => INICIO[k] + DURA[k] * lim((x - x0) / (x1 - x0));

// La suciedad de cada regla: polvo encima de la cifra, dos manchas (solo hay dos viajes a más de
// 25 km/h), migas en el suelo, borrones sobre los dígitos y regueros de agua.
const POLVO = Array.from({ length: 7 }, (_, i) => ({ x: 180 + i * 84 + 24 * (azar(i + 3) - 0.5), y: 118 + 16 * azar(i + 13) }));
const MANCHAS = [{ x: 318, y: 176 }, { x: 594, y: 212 }];
const MIGAS = Array.from({ length: 24 }, (_, i) => ({
  x: 74 + i * 28 + 12 * azar(i + 31), y: SUELO - 4 - 7 * azar(i + 47), r: 3 + 3.5 * azar(i + 59),
  giro: 360 * azar(i + 71), color: ["#8a6a4a", "#6d533c", "#a58868"][i % 3], hueco: 2 + 12 * azar(i + 89),
}));
const BORRONES = Array.from({ length: 9 }, (_, i) => ({
  x: 184 + i * 62 + 18 * (azar(i + 83) - 0.5), y: 150 + 76 * azar(i + 97),
  rx: 22 + 16 * azar(i + 101), ry: 10 + 6 * azar(i + 113), giro: 50 * (azar(i + 127) - 0.5),
}));
const BURBUJAS = [[-14, -10, 7], [10, -18, 5], [16, 6, 8]];
const GOTAS = Array.from({ length: 7 }, (_, i) => ({ x: 196 + i * 78 + 20 * (azar(i + 139) - 0.5), y: 130 + 44 * azar(i + 151), largo: 24 + 30 * azar(i + 163) }));
const GOTITAS = Array.from({ length: 12 }, (_, j) => ({ a: (j / 11 - 0.5) * 0.8, d: 6 + 18 * azar(j + 200) }));
const DESTELLOS = [[150, 108, 18], [716, 98, 22], [772, 222, 14], [108, 236, 13], [440, 72, 15], [618, 292, 12]];
const ESTRELLA = "M0 -1 Q.12 -.12 1 0 Q.12 .12 0 1 Q-.12 .12 -1 0 Q-.12 -.12 0 -1 Z";

// Cada regla, dicha como se entiende al oírla.
const CLARO: Record<string, string> = {
  "Duración > 7200 s": "Más de 2 horas",
  "Velocidad > 25 km/h": "Más de 25 km/h",
  "Duración < 60 s": "Menos de 1 minuto",
  "Distancia < 100 m": "Menos de 100 m",
  "Velocidad < 2 km/h": "Menos de 2 km/h",
};

// La cifra pasa del gris de lo sucio al rojo a medida que se limpia.
const GRIS = "#8c7d70", ROJO = "#b13e28";
const rgb = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const mezcla = (a: string, b: string, p: number) => {
  const [x, y] = [rgb(a), rgb(b)];
  return `rgb(${x.map((v, i) => Math.round(v + (y[i] - v) * p)).join(",")})`;
};

const MADERA = "#9a6534", MADERA_OSCURA = "#6e4523";

// Plumero: las plumas se abren en abanico sobre (0, 0) y el mango baja hacia atrás.
function Plumero() {
  const colores = ["var(--azul)", "var(--sol)", "var(--naranja)"];
  return (
    <g>
      <path d="M-6 12 L-62 120" stroke={MADERA} strokeWidth="8" strokeLinecap="round" />
      {[-72, -44, -16, 12, 40, 68].map((a, i) => (
        <g key={a} transform={`rotate(${a})`}>
          <ellipse cx="0" cy="-30" rx="11" ry="32" fill={colores[i % 3]} opacity=".92" />
          <path d="M0 -6 V-56" stroke="#fff8ee" strokeOpacity=".45" strokeWidth="2" />
        </g>
      ))}
      <circle r="13" fill={MADERA_OSCURA} />
    </g>
  );
}

// Pulverizador con la boquilla en (0, 0) apuntando a la derecha; el gatillo se aprieta.
function Pulverizador({ aprieta }: { aprieta: number }) {
  return (
    <g strokeLinejoin="round">
      <path d="M-84 20 H-40 Q-30 56 -30 84 V132 Q-30 142 -40 142 H-84 Q-94 142 -94 132 V84 Q-94 56 -84 20 Z" fill="#d8e8e4" stroke="var(--naranja)" strokeWidth="3" />
      <path d="M-92 92 H-32 V132 Q-32 140 -40 140 H-84 Q-92 140 -92 132 Z" fill="var(--naranja)" opacity=".35" />
      <rect x="-80" y="98" width="36" height="24" rx="4" fill="var(--papel)" opacity=".9" />
      <rect x="-76" y="4" width="28" height="18" rx="2" fill="var(--pizarra)" />
      <path d="M-34 2 Q-26 22 -34 40" fill="none" stroke="var(--pizarra)" strokeWidth="7" strokeLinecap="round" transform={`rotate(${14 * aprieta} -34 2)`} />
      <path d="M-80 -14 H-8 L0 -6 L-8 2 H-80 Z" fill="var(--pizarra)" />
    </g>
  );
}

// Escoba con las cerdas apoyadas en (0, 0) y el palo hacia atrás.
function Escoba() {
  return (
    <g strokeLinecap="round" strokeLinejoin="round">
      <path d="M-6 -44 L-96 -236" stroke={MADERA} strokeWidth="9" />
      <path d="M-26 -50 H16 L20 -36 H-30 Z" fill="var(--azul)" />
      <path d="M-30 -36 H20 L38 0 H-44 Z" fill="#e0b04f" />
      {[-36, -24, -12, 0, 12, 24].map((x) => <path key={x} d={`M${x * 0.62 - 3} -34 L${x - 1} -2`} stroke="#b9862a" strokeWidth="2.2" />)}
    </g>
  );
}

function Recogedor() {
  return (
    <g strokeLinejoin="round" strokeLinecap="round">
      <path d="M842 270 L858 214" stroke={MADERA} strokeWidth="8" />
      <path d="M766 306 H842 L850 266 Q812 262 790 282 Z" fill="var(--naranja)" />
      <path d="M766 306 H842" stroke="var(--tinta)" strokeOpacity=".35" strokeWidth="3" />
    </g>
  );
}

// Cepillo de fregar con las cerdas en (0, 0).
function Cepillo() {
  return (
    <g strokeLinecap="round">
      {Array.from({ length: 13 }, (_, i) => -48 + i * 8).map((x) => <path key={x} d={`M${x} -22 V-1`} stroke="var(--azul)" strokeWidth="4" />)}
      <path d="M-30 -52 Q0 -90 30 -52" fill="none" stroke={MADERA_OSCURA} strokeWidth="11" />
      <rect x="-58" y="-54" width="116" height="32" rx="12" fill={MADERA} />
      <path d="M-48 -44 H48" stroke="#c48a52" strokeWidth="3" />
    </g>
  );
}

// Rasqueta con la goma vertical centrada en (0, 0) y el mango hacia atrás.
function Rasqueta() {
  return (
    <g strokeLinecap="round">
      <path d="M-14 0 L-150 -52" stroke={MADERA} strokeWidth="10" />
      <rect x="-18" y="-104" width="16" height="208" rx="5" fill="var(--azul)" />
      <rect x="-3" y="-100" width="8" height="200" rx="3" fill="var(--tinta)" />
    </g>
  );
}

// A este tamaño el espacio fino de los miles casi no se ve entre las cifras: se abre un poco más.
function Miles({ texto }: { texto: string }) {
  const [miles, resto] = texto.split("\u202f");
  return resto === undefined ? <>{texto}</> : <>{miles}<tspan dx={20}>{"\u202f" + resto}</tspan></>;
}

// Los mismos útiles en pequeño, centrados, para la lista de reglas.
const ICONOS = [
  { dibujo: <Plumero />, ajuste: "scale(.19) translate(3 -31)" },
  { dibujo: <Pulverizador aprieta={0} />, ajuste: "scale(.23) translate(47 -64)" },
  { dibujo: <Escoba />, ajuste: "scale(.17) translate(3 120) rotate(25)" },
  { dibujo: <Cepillo />, ajuste: "scale(.3) translate(0 45)" },
  { dibujo: <Rasqueta />, ajuste: "scale(.19) translate(0 72) rotate(71)" },
];

export function Limpieza({ e }: { e: Datos["embudo"] }) {
  const estatico = useEstatico();
  const [t, setT] = useState(estatico ? T_FINAL : 0);
  useAnimationFrame((ms) => {
    if (estatico) return;
    const s = ms / 1000 - ARRANQUE;
    setT(s <= 0 ? 0 : s % CICLO);
  });

  const reglas = e.pasos.map((p) => {
    const regla = p.descripcion.split(" (")[0];
    return { texto: CLARO[regla] ?? regla, menos: p.excluidos };
  });

  // La cifra baja con cada pasada y, en el reinicio, se funde y vuelve a salir en bruto.
  const restante = t >= RESET + VUELTA / 2
    ? e.brutos
    : Math.round(e.brutos - e.pasos.reduce((a, p, k) => a + p.excluidos * tramo(t, INICIO[k] + 0.1 * DURA[k], 0.8 * DURA[k]), 0));
  const avance = (e.brutos - restante) / (e.brutos - e.elegibles);
  const cambio = tramo(t, RESET, VUELTA);
  const cifraOp = t < RESET ? 1 : Math.abs(1 - 2 * cambio);
  const cifraY = t < RESET ? 0 : cambio < 0.5 ? -18 * cambio : 18 * (1 - cambio);
  // Un rótulo se va antes de que llegue el otro, para que no se lean los dos a la vez.
  const limpioOp = t < RESET ? tramo(t, LIMPIO + 0.25, 0.3) : 1 - tramo(t, RESET, VUELTA / 2);
  const brutoOp = t < RESET ? 1 - tramo(t, LIMPIO, 0.25) : tramo(t, RESET + VUELTA / 2, VUELTA / 2);

  // Plumero.
  const p0 = tramo(t, INICIO[0], DURA[0]);
  const plumero = { x: PLUMERO[0] + (PLUMERO[1] - PLUMERO[0]) * p0, y: 96 + 12 * Math.sin(p0 * Math.PI * 6), giro: 16 * Math.sin(p0 * Math.PI * 8) };

  // Pulverizador: entra, aprieta dos veces (una por mancha) y sale.
  const [s1, d1] = [INICIO[1], DURA[1]];
  const BOQUILLA = { x: 116, y: 168 };
  const boquilla = 40 + 76 * salida(tramo(t, s1, 0.3)) - 76 * vaiven(tramo(t, s1 + d1 - 0.3, 0.3));
  const bombeos = [0, 1].map((k) => s1 + d1 * (0.26 + 0.34 * k));
  const aprieta = Math.max(...bombeos.map((b) => {
    const u = tramo(t, b, 0.22);
    return u > 0 && u < 1 ? Math.sin(Math.PI * u) : 0;
  }));

  // Escoba: barre a lo largo del suelo y empuja las migas hasta el recogedor.
  const [s2, d2] = [INICIO[2], DURA[2]];
  const p2 = tramo(t, s2, d2);
  const escobaX = ESCOBA[0] + (ESCOBA[1] - ESCOBA[0]) * (0.6 * p2 + 0.4 * vaiven(p2));
  const frente = escobaX + 38;

  // Cepillo: avanza frotando arriba y abajo por los dígitos.
  const p3 = tramo(t, INICIO[3], DURA[3]);
  const cepillo = {
    x: CEPILLO[0] + (CEPILLO[1] - CEPILLO[0]) * p3 + 24 * Math.sin(p3 * Math.PI * 14),
    y: 204 + 30 * Math.sin(p3 * Math.PI * 4 + 0.6),
    giro: -8 + 7 * Math.sin(p3 * Math.PI * 14),
  };

  // Rasqueta: una pasada de izquierda a derecha y, al acabar, un brillo recorre la cifra limpia.
  const p4 = tramo(t, INICIO[4], DURA[4]);
  const rasquetaX = RASQUETA[0] + (RASQUETA[1] - RASQUETA[0]) * p4;
  const brillo = tramo(t, LIMPIO + 0.05, 0.85);
  const brilloX = 40 + 800 * vaiven(brillo);

  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`${num(e.brutos)} registros; al quitar los que no eran viajes quedan ${num(e.elegibles)}`}>
      <defs>
        <clipPath id="limpieza-cifra">
          <text x={CX} y={BASE} textAnchor="middle" className="limpieza-cifra"><Miles texto={num(e.elegibles)} /></text>
        </clipPath>
      </defs>

      <line x1={24} x2={W - 24} y1={SUELO + 2} y2={SUELO + 2} stroke="var(--linea)" strokeWidth="3" strokeLinecap="round" />
      <text x={CX} y={58} textAnchor="middle" className="limpieza-rotulo" opacity={brutoOp}>registros en bruto</text>
      <text x={CX} y={58} textAnchor="middle" className="limpieza-rotulo limpio" opacity={limpioOp}>viajes limpios</text>
      <text x={CX} y={BASE} textAnchor="middle" className="limpieza-cifra" fill={mezcla(GRIS, ROJO, avance)} opacity={cifraOp}
        transform={`translate(0 ${cifraY})`}>
        <Miles texto={num(restante)} />
      </text>
      <g clipPath="url(#limpieza-cifra)" opacity={t < RESET ? presente(brillo, 0.2) : 0}>
        <path d={`M${brilloX - 18} 90 H${brilloX + 14} L${brilloX - 30} 270 H${brilloX - 62} Z`} fill="#fff" opacity=".85" />
        <path d={`M${brilloX + 28} 90 H${brilloX + 38} L${brilloX - 6} 270 H${brilloX - 16} Z`} fill="#fff" opacity=".85" />
      </g>

      {/* Suciedad: borrones y regueros sobre los dígitos, polvo encima, dos manchas y migas en el suelo. */}
      {BORRONES.map((b, i) => {
        const { q } = quita(t, pasa(3, CEPILLO, b.x - 20), 0.45, i);
        return <ellipse key={`b${i}`} cx={b.x} cy={b.y} rx={b.rx} ry={b.ry} fill="#7a5c40" opacity={0.3 * (1 - q)} transform={`rotate(${b.giro} ${b.x} ${b.y})`} />;
      })}
      {GOTAS.map((g, i) => {
        const { q } = quita(t, pasa(4, RASQUETA, g.x), 0.18, i);
        return (
          <g key={`g${i}`} opacity={1 - q} transform={`translate(${g.x} ${g.y})`}>
            <path d={`M0 0 V${g.largo}`} stroke="rgba(70, 104, 112, .26)" strokeWidth="3" strokeLinecap="round" />
            <path d={`M0 ${g.largo - 4} C2 ${g.largo + 2} 6 ${g.largo + 6} 6 ${g.largo + 10} A6 6 0 1 1 -6 ${g.largo + 10} C-6 ${g.largo + 6} -2 ${g.largo + 2} 0 ${g.largo - 4} Z`}
              fill="rgba(70, 104, 112, .45)" />
            <circle cx={-2} cy={g.largo + 9} r={1.6} fill="#fff" opacity=".7" />
          </g>
        );
      })}
      {POLVO.map((p, i) => {
        const { q, va } = quita(t, pasa(0, PLUMERO, p.x - 30), 0.6, i);
        return (
          <g key={`p${i}`} opacity={0.75 * (1 - q)} transform={`translate(${p.x} ${p.y - 36 * q * va}) scale(${1 + q * va})`}>
            <circle r="7" fill="#a3917e" />
            <circle cx="-8" cy="3" r="5" fill="#b3a28f" />
            <circle cx="8" cy="2" r="5.5" fill="#9a8875" />
          </g>
        );
      })}
      {MANCHAS.map((m, k) => {
        const { q, va } = quita(t, bombeos[k] + 0.36, 0.3, k);
        return (
          <g key={`m${k}`} opacity={1 - q} transform={`translate(${m.x} ${m.y}) scale(${1 - 0.5 * q * va})`} fill="#5a4636">
            <circle r="13" opacity=".85" />
            <circle cx="15" cy="-8" r="4" opacity=".8" />
            <circle cx="-12" cy="11" r="3.2" opacity=".8" />
          </g>
        );
      })}
      {MIGAS.map((m, i) => {
        const empuje = t >= RESET || t < s2 ? 0 : Math.max(0, Math.min(frente + m.hueco, 806) - m.x);
        const op = t >= RESET ? vuelve(t, i) : (1 - tramo(m.x + empuje, 752, 30)) * (1 - tramo(t, s2 + d2, 0.3));
        return (
          <rect key={`c${i}`} x={-m.r} y={-m.r * 0.7} width={2 * m.r} height={1.4 * m.r} rx={m.r * 0.45} fill={m.color} opacity={op}
            transform={`translate(${m.x + empuje} ${m.y - 3 * Math.abs(Math.sin(empuje / 9))}) rotate(${m.giro + empuje * 3})`} />
        );
      })}

      {/* Espuma del cepillo: tres burbujas por borrón que salen al frotar y revientan. */}
      {t < RESET && BORRONES.map((b, i) => {
        const tr = pasa(3, CEPILLO, b.x - 20);
        return BURBUJAS.map(([dx, dy, r], j) => {
          const u = tramo(t, tr + 0.05 * j, 0.9);
          if (u <= 0 || u >= 1) return null;
          const s = u < 0.25 ? 0.4 + 0.6 * salida(u / 0.25) : 1 + 0.3 * tramo(u, 0.8, 0.2);
          return (
            <g key={`e${i}-${j}`} opacity={1 - tramo(u, 0.8, 0.2)} transform={`translate(${b.x + dx} ${b.y + dy - 10 * u}) scale(${s})`}>
              <circle r={r} fill="rgba(255, 255, 255, .6)" stroke="#c9b8a6" strokeWidth="1.5" />
              <circle cx={-r * 0.35} cy={-r * 0.35} r={r * 0.25} fill="#fff" />
            </g>
          );
        });
      })}

      <g opacity={presente(tramo(t, s2 - 0.15, d2 + 0.75), 0.15)}><Recogedor /></g>

      {/* Los útiles, cada uno en su pasada. */}
      <g opacity={presente(p0)} transform={`translate(${plumero.x} ${plumero.y}) rotate(${plumero.giro})`}><Plumero /></g>
      {bombeos.map((b, k) => {
        const u = tramo(t, b + 0.06, 0.34);
        if (u <= 0 || u >= 1 || t >= RESET) return null;
        const v = salida(u);
        const cx = BOQUILLA.x + (MANCHAS[k].x - BOQUILLA.x) * v;
        const cy = BOQUILLA.y + (MANCHAS[k].y - BOQUILLA.y) * v;
        const abre = 0.4 + 1.4 * u;
        return (
          <g key={`n${k}`} opacity={0.85 * Math.sin(Math.PI * u)} fill="var(--naranja)">
            <path d={`M${BOQUILLA.x} ${BOQUILLA.y} L${cx} ${cy - 16 * abre} L${cx} ${cy + 16 * abre} Z`} opacity=".14" />
            {GOTITAS.map((g, j) => <circle key={j} cx={cx + Math.cos(g.a) * g.d * abre} cy={cy + Math.sin(g.a) * g.d * abre} r={3.4} opacity=".75" />)}
          </g>
        );
      })}
      <g opacity={presente(tramo(t, s1, d1), 0.15)} transform={`translate(${boquilla} ${BOQUILLA.y})`}><Pulverizador aprieta={aprieta} /></g>
      {[0, 1, 2].map((k) => {
        const f = (t * 2.6 + k / 3) % 1;
        return <circle key={`v${k}`} cx={escobaX - 34 - 26 * f} cy={SUELO - 10 - 22 * f} r={6 + 10 * f} fill="#a58868" opacity={0.28 * (1 - f) * presente(p2)} />;
      })}
      <g opacity={presente(p2)} transform={`translate(${escobaX} ${SUELO - 2 * Math.abs(Math.sin(t * 15))}) rotate(${-5 + 6 * Math.sin(t * 15)})`}><Escoba /></g>
      <g opacity={presente(p3)} transform={`translate(${cepillo.x} ${cepillo.y}) rotate(${cepillo.giro})`}><Cepillo /></g>
      <g opacity={presente(p4)} transform={`translate(${rasquetaX} 196) rotate(3)`}><Rasqueta /></g>

      {/* Destellos cuando la cifra queda limpia. */}
      {DESTELLOS.map(([x, y, r], k) => {
        const u = tramo(t, LIMPIO + 0.25 + 0.12 * k, 0.4);
        const op = t < RESET ? (u > 0 ? 1 : 0) : 1 - tramo(t, RESET, 0.4);
        const s = r * salida(u) * (1 + 0.3 * Math.sin(Math.PI * u)) * (1 + 0.12 * Math.sin(t * 5 + k));
        return <path key={`d${k}`} d={ESTRELLA} fill="var(--sol)" opacity={op} transform={`translate(${x} ${y}) rotate(${45 * salida(u)}) scale(${Math.max(s, 0.01)})`} />;
      })}

      {/* Las cinco reglas: se encienden con su útil y dicen cuántos registros quitan. */}
      {reglas.map((r, k) => {
        const enciende = t < RESET ? tramo(t, INICIO[k] - 0.15, 0.3) : 1 - tramo(t, RESET, VUELTA / 2);
        const activa = t < RESET ? presente(tramo(t, INICIO[k] - 0.15, DURA[k] + 0.3), 0.15) : 0;
        const cuenta = t < RESET ? tramo(t, INICIO[k] + 0.45 * DURA[k], 0.3) : enciende;
        return (
          <g key={r.texto} transform={`translate(0 ${384 + k * 62})`}>
            <rect x={0} y={0} width={W} height={52} rx={12} fill="var(--azul)" opacity={0.1 * activa} />
            <g opacity={0.3 + 0.7 * enciende}>
              <circle cx={36} cy={26} r={23} fill="var(--niebla)" />
              <g transform={`translate(36 26) ${ICONOS[k].ajuste}`}>{ICONOS[k].dibujo}</g>
              <text x={78} y={35} className="limpieza-regla">{r.texto}</text>
            </g>
            <text x={W - 10} y={37} textAnchor="end" className="limpieza-menos" opacity={cuenta} transform={`translate(${12 * (1 - cuenta)} 0)`}>
              −{num(r.menos)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
