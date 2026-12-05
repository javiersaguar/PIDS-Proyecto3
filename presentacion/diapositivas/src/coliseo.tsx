// El Coliseo de noche y, delante, una estación de patinetes. En bucle: alguien llega andando,
// desancla un patinete y se va; después otra persona llega en patinete, lo ancla y se marcha a
// pie. La portada empieza cogiendo y el cierre devolviendo. En impresión, o si el sistema pide
// menos movimiento, se pinta quieto con la estación llena.
import { useId } from "react";
import { motion, useReducedMotion } from "motion/react";
import { azar, useEstatico } from "./animacion";

const W = 900, H = 760;
const T = 11; // segundos que dura el bucle entero (coger y devolver)
const ENTRADA = 1.2; // el bucle arranca cuando la lámina ya ha entrado
const ANCLAJES = [520, 592, 664, 736, 808]; // x de cada patinete anclado
const X0 = ANCLAJES[0]; // el anclaje que se usa
const SUELO = 677; // donde apoyan las ruedas y los pies en la estación
const CARRIL = 44; // cuánto baja el patinete para salir por delante de la estación
const PARADO = 470; // dónde se para la persona, junto al patinete
const FUERA_IZQ = -70, FUERA_DER = 560; // fuera del dibujo (la persona y el patinete)
const LLEGA = -640; // el patinete que vuelve entra por la izquierda, mirando hacia donde va
const E = 0.002; // un instante, en fracción del bucle

type Punto = [t: number, v: number];

// Ordena los puntos de las dos fases y quita los instantes repetidos (se queda con el primero).
function pista(puntos: Punto[]) {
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
// Piernas: balanceo de ±20° mientras se camina entre a y b de la fase; quietas el resto.
function pasos(s: number, a: number, b: number, signo: 1 | -1): Punto[] {
  const p: Punto[] = [[s, 0]];
  if (a > 0) p.push([s + a - E, 0]);
  for (let k = 0, u = a; u <= b + 1e-9; k++, u += 0.02) p.push([s + u, (k % 2 ? 20 : -20) * signo]);
  p.push([s + b + E, 0], [s + 0.5, 0]);
  return p;
}

function bucle(p: ReturnType<typeof pista>) {
  return { duration: T, times: p.times, repeat: Infinity, ease: "linear" as const, delay: ENTRADA };
}

// Persona andando, con los pies en (0, 0). Mira a la derecha (1) o a la izquierda (−1).
function Persona({ mira, piernas }: { mira: 1 | -1; piernas?: { a: ReturnType<typeof pista>; b: ReturnType<typeof pista> } }) {
  const pierna = (p: ReturnType<typeof pista> | undefined, quieta: number) =>
    p ? (
      <motion.g style={{ originX: 0.5, originY: 0 }} initial={{ rotate: p.valores[0] }} animate={{ rotate: p.valores }} transition={{ rotate: bucle(p) }}>
        <line x1={0} y1={-50} x2={0} y2={0} className="silueta" />
      </motion.g>
    ) : (
      <line x1={0} y1={-50} x2={quieta} y2={0} className="silueta" />
    );
  return (
    <g>
      {pierna(piernas?.a, -9)}
      {pierna(piernas?.b, 9)}
      <line x1={0} y1={-94} x2={0} y2={-50} className="silueta gruesa" />
      <line x1={0} y1={-88} x2={14 * mira} y2={-62} className="silueta" />
      <circle cx={2 * mira} cy={-110} r={13} className="silueta-cabeza" />
    </g>
  );
}

// Patinete de lado, mirando a la derecha, con el centro del tablero en x.
function Patinete({ x, y = SUELO }: { x: number; y?: number }) {
  const r = 9;
  return (
    <g className="patinete-dibujo">
      <line x1={x - 24} y1={y - r - 6} x2={x + 12} y2={y - r - 6} className="tablero" />
      <line x1={x + 16} y1={y - r - 4} x2={x + 9} y2={y - 83} className="manillar" />
      <line x1={x + 2} y1={y - 83} x2={x + 18} y2={y - 83} className="manillar" />
      <circle cx={x - 20} cy={y - r} r={r} className="rueda" />
      <circle cx={x + 18} cy={y - r} r={r} className="rueda" />
    </g>
  );
}

// La misma persona subida al patinete, con las manos en el manillar.
function Ciclista() {
  const fx = X0 - 8, pie = SUELO - 15;
  return (
    <g>
      <Patinete x={X0} />
      <line x1={fx} y1={pie - 50} x2={fx - 5} y2={pie} className="silueta" />
      <line x1={fx} y1={pie - 50} x2={fx + 7} y2={pie} className="silueta" />
      <line x1={fx + 3} y1={pie - 94} x2={fx} y2={pie - 50} className="silueta gruesa" />
      <line x1={fx + 3} y1={pie - 86} x2={X0 + 10} y2={SUELO - 83} className="silueta" />
      <circle cx={fx + 7} cy={pie - 110} r={13} className="silueta-cabeza" />
    </g>
  );
}

// Silueta del Coliseo: tres pisos de arcos y el ático, con el lado izquierdo derruido.
const BASE = 600, PISOS = [512, 424, 336], ATICO = 270;
const BORDE = [[40, 470], [70, 462], [95, 440], [120, 446], [150, 418], [175, 424], [205, 392], [232, 398], [262, 362], [290, 368], [318, 330], [345, 336], [372, 300], [400, ATICO]];
const SILUETA = `M40,${BASE} ${BORDE.map(([x, y]) => `L${x},${y}`).join(" ")} L860,${ATICO} L860,${BASE} Z`;

function Coliseo({ id }: { id: string }) {
  const estatico = useEstatico();
  const paso = 34, n = 24;
  const arcos: { x: number; arriba: number; abajo: number; i: number }[] = [];
  [BASE, ...PISOS].slice(0, 3).forEach((abajo, piso) => {
    const arriba = PISOS[piso];
    for (let k = 0; k < n; k++) arcos.push({ x: 44 + paso / 2 + k * paso, arriba: arriba + 18, abajo: abajo - 6, i: piso * n + k });
  });
  const arco = ({ x, arriba, abajo }: (typeof arcos)[number]) =>
    `M${x - 10},${abajo} L${x - 10},${arriba + 10} A10,10 0 0 1 ${x + 10},${arriba + 10} L${x + 10},${abajo} Z`;
  return (
    <g>
      <ellipse cx={450} cy={470} rx={470} ry={240} fill={`url(#${id}-halo)`} />
      <g clipPath={`url(#${id}-silueta)`}>
        <rect x={40} y={ATICO} width={820} height={BASE - ATICO} className="coliseo-muro" />
        {[...PISOS, ATICO].map((y) => <line key={y} x1={40} x2={860} y1={y} y2={y} className="coliseo-cornisa" />)}
        {Array.from({ length: n + 1 }, (_, k) => (
          <line key={k} x1={44 + k * paso} x2={44 + k * paso} y1={ATICO} y2={BASE} className="coliseo-pilastra" />
        ))}
        {arcos.map((a) => <path key={a.i} d={arco(a)} className="coliseo-arco" />)}
        {/* Arcos iluminados: se encienden en ola de izquierda a derecha al entrar. */}
        {arcos.filter((a) => azar(a.i + 11) > 0.58).map((a) => (
          <motion.path key={`l${a.i}`} d={arco(a)} className="coliseo-luz"
            initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 0.35 + 0.4 * azar(a.i + 3) }}
            transition={{ delay: 0.4 + (a.x / W) * 1.2, duration: 0.6 }} />
        ))}
        {Array.from({ length: n / 2 }, (_, k) => (
          <rect key={`v${k}`} x={44 + paso + k * 2 * paso - 7} y={ATICO + 20} width={14} height={22} rx={2} className="coliseo-arco" />
        ))}
      </g>
      <path d={SILUETA} className="coliseo-contorno" />
    </g>
  );
}

export function EstacionColiseo({ empieza = "coger" }: { empieza?: "coger" | "devolver" }) {
  const estatico = useEstatico();
  const menos = useReducedMotion();
  const quieto = estatico || !!menos;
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
  const op = (p: ReturnType<typeof pista>) => ({ initial: { opacity: p.valores[0] }, animate: { opacity: p.valores }, transition: { opacity: bucle(p) } });
  return (
    <svg className="escena coliseo" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label="El Coliseo de noche con una estación de patinetes delante: una persona coge un patinete y se va; otra llega y lo deja anclado">
      <defs>
        <clipPath id={`${id}-marco`}><rect width={W} height={H} /></clipPath>
        <clipPath id={`${id}-silueta`}><path d={SILUETA} /></clipPath>
        <radialGradient id={`${id}-halo`}>
          <stop offset="0" stopColor="var(--sol)" stopOpacity={0.2} />
          <stop offset="1" stopColor="var(--sol)" stopOpacity={0} />
        </radialGradient>
      </defs>
      <g clipPath={`url(#${id}-marco)`}>
        <circle cx={800} cy={96} r={30} className="luna" />
        {Array.from({ length: 16 }, (_, i) => {
          const [x, y] = [40 + azar(i + 40) * 820, 30 + azar(i + 70) * (i % 3 ? 190 : 330)];
          return y < 250 || x < 330 ? (
            <motion.circle key={i} cx={x} cy={y} r={1.6 + azar(i) * 1.6} className="estrella"
              animate={quieto ? undefined : { opacity: [0.25, 1, 0.25] }}
              transition={{ duration: 2 + 3 * azar(i + 9), repeat: Infinity, delay: 2 * azar(i + 5) }} />
          ) : null;
        })}
        <Coliseo id={id} />
        <rect x={0} y={BASE} width={W} height={H - BASE} className="acera" />
        <line x1={0} x2={W} y1={BASE} y2={BASE} className="bordillo" />
        <line x1={0} x2={W} y1={SUELO + CARRIL + 24} y2={SUELO + CARRIL + 24} className="carril" />

        {/* Tótem de la estación y los anclajes, cada uno con su piloto. */}
        <rect x={436} y={560} width={8} height={SUELO - 560} rx={3} className="poste" />
        <rect x={410} y={512} width={60} height={50} rx={9} className="cartel" />
        <g className="cartel-icono">
          <line x1={424} y1={549} x2={448} y2={549} /><line x1={451} y1={549} x2={447} y2={526} /><line x1={443} y1={526} x2={455} y2={526} />
          <circle cx={427} cy={552} r={4} /><circle cx={453} cy={552} r={4} />
        </g>
        {ANCLAJES.map((x) => (
          <g key={x}>
            <rect x={x + 30} y={SUELO - 50} width={7} height={50} rx={3} className="poste" />
            {x !== X0 && <circle cx={luz(x)[0]} cy={luz(x)[1]} r={5} className="piloto-verde" />}
            {x !== X0 && <Patinete x={x} />}
          </g>
        ))}

        {quieto ? (
          <>
            <circle cx={lx} cy={ly} r={5} className="piloto-verde" />
            <Patinete x={X0} />
            <g transform={`translate(${PARADO} ${SUELO})`}><Persona mira={1} /></g>
          </>
        ) : (
          <>
            <motion.circle cx={lx} cy={ly} r={5} className="piloto-apagado" {...op(apagado)} />
            <motion.circle cx={lx} cy={ly} r={5} className="piloto-verde" {...op(verde)} />
            <motion.circle cx={lx} cy={ly} r={6} className="piloto-ambar" {...op(ambar)} />
            <motion.circle cx={lx} cy={ly} fill="none" className="piloto-onda" initial={{ r: ondaR.valores[0], opacity: ondaO.valores[0] }}
              animate={{ r: ondaR.valores, opacity: ondaO.valores }} transition={{ r: bucle(ondaR), opacity: bucle(ondaO) }} />
            <motion.g {...op(anclado)}><Patinete x={X0} /></motion.g>
            {/* Quien coge el patinete y quien lo devuelve. */}
            <motion.g initial={{ x: andaA.valores[0], opacity: verA.valores[0] }} animate={{ x: andaA.valores, opacity: verA.valores }} transition={{ x: bucle(andaA), opacity: bucle(verA) }}>
              <g transform={`translate(0 ${SUELO})`}><Persona mira={1} piernas={piernasA} /></g>
            </motion.g>
            <motion.g initial={{ x: ciclA.x.valores[0], y: ciclA.y.valores[0], opacity: ciclA.ver.valores[0] }} animate={{ x: ciclA.x.valores, y: ciclA.y.valores, opacity: ciclA.ver.valores }}
              transition={{ x: { ...bucle(ciclA.x), ease: "easeIn" }, y: bucle(ciclA.y), opacity: bucle(ciclA.ver) }}>
              <Ciclista />
            </motion.g>
            <motion.g initial={{ x: ciclB.x.valores[0], y: ciclB.y.valores[0], opacity: ciclB.ver.valores[0] }} animate={{ x: ciclB.x.valores, y: ciclB.y.valores, opacity: ciclB.ver.valores }}
              transition={{ x: { ...bucle(ciclB.x), ease: "easeOut" }, y: bucle(ciclB.y), opacity: bucle(ciclB.ver) }}>
              <Ciclista />
            </motion.g>
            <motion.g initial={{ x: andaB.valores[0], opacity: verB.valores[0] }} animate={{ x: andaB.valores, opacity: verB.valores }} transition={{ x: bucle(andaB), opacity: bucle(verB) }}>
              <g transform={`translate(0 ${SUELO})`}><Persona mira={-1} piernas={piernasB} /></g>
            </motion.g>
          </>
        )}
      </g>
    </svg>
  );
}
