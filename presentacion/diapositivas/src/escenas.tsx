// Escenas en SVG con la animación del tema de cada diapositiva: los patinetes que se anclan, el
// radio de acceso que se traza, la sombra que avanza, el sol que carga la batería, el camino a pie
// que se alarga y los cargadores que se apagan. En impresión se pintan en su estado final.
import { motion } from "motion/react";
import { Contador, SUAVE, azar, useEstatico } from "./animacion";
import type { Datos } from "./tipos";
import { num, pc } from "./tipos";

// Del aparcamiento libre a la estación: patinetes repartidos por la ciudad que acaban en un anclaje.
export function Anclarse() {
  const estatico = useEstatico();
  const W = 760, H = 560;
  const estaciones = [[150, 150], [400, 110], [630, 190], [230, 390], [480, 330], [640, 450]];
  const porEstacion = 7;
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Patinetes repartidos que se agrupan en seis estaciones">
      {estaciones.map(([x, y], k) => (
        <motion.g key={k} initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.9 + 0.08 * k, duration: 0.5 }}>
          <rect x={x - 62} y={y - 26} width={124} height={52} rx={10} className="anclaje" />
        </motion.g>
      ))}
      {estaciones.flatMap(([ex, ey], k) =>
        Array.from({ length: porEstacion }, (_, j) => {
          const i = k * porEstacion + j;
          const [sx, sy] = [40 + azar(i) * (W - 80), 30 + azar(i + 50) * (H - 60)];
          const [fx, fy] = [ex - 45 + j * 15, ey];
          return (
            <motion.circle
              key={i}
              r={6}
              className="patinete-punto"
              initial={estatico ? false : { cx: sx, cy: sy }}
              animate={{ cx: fx, cy: fy }}
              transition={{ delay: 1.3 + 0.9 * azar(i + 7), duration: 1.4, ease: SUAVE }}
            />
          );
        }),
      )}
    </svg>
  );
}

// Radio de acceso: el círculo de 300 m se traza alrededor de la estación y se encienden los
// orígenes y destinos que quedan dentro.
export function Radio({ radio }: { radio: number }) {
  const estatico = useEstatico();
  const W = 640, H = 640, c = W / 2, r = 220;
  const puntos = Array.from({ length: 90 }, (_, i) => {
    const a = azar(i) * 2 * Math.PI;
    const d = Math.sqrt(azar(i + 300)) * 300;
    return { x: c + Math.cos(a) * d, y: c + Math.sin(a) * d, dentro: d <= r };
  });
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Radio de ${radio} metros alrededor de una estación`}>
      {puntos.map((p, i) => (
        <motion.circle
          key={i}
          cx={p.x}
          cy={p.y}
          r={5}
          initial={estatico ? false : { fill: "var(--gris)" }}
          animate={{ fill: p.dentro ? "var(--azul)" : "var(--gris)" }}
          transition={{ delay: 1.2 + (Math.hypot(p.x - c, p.y - c) / r) * 1.4, duration: 0.3 }}
        />
      ))}
      <motion.circle cx={c} cy={c} r={r} className="radio" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.3, duration: 1.4, ease: SUAVE }} />
      <motion.line x1={c} y1={c} x2={c + r} y2={c} className="radio-linea" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.2, duration: 0.6 }} />
      <motion.text x={c + r / 2} y={c - 16} textAnchor="middle" className="rotulo-fuerte" initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.8 }}>
        {radio} m
      </motion.text>
      <rect x={c - 16} y={c - 16} width={32} height={32} rx={8} className="estacion-icono" />
    </svg>
  );
}

// Sombra de invierno en las tres candidatas: una barra que se oscurece con la parte del sol que tapan
// los edificios, mientras un sol cruza por encima.
export function Sombra({ candidatas }: { candidatas: Datos["candidatas"] }) {
  const estatico = useEstatico();
  const W = 860, fila = 150, izq = 0, ancho = 700;
  const H = 110 + candidatas.length * fila;
  const orden = [...candidatas].sort((a, b) => a.sombra - b.sombra);
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Parte del sol de invierno que pierde cada candidata por la sombra">
      <motion.path d={`M 20 90 Q ${W / 2} -40 ${W - 20} 90`} className="arco-sol" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 2.4, ease: "easeInOut" }} />
      {(() => {
        // Puntos de la curva cuadrática del arco, para que el sol la recorra.
        const t = Array.from({ length: 25 }, (_, k) => k / 24);
        const bx = (s: number) => (1 - s) ** 2 * 20 + 2 * (1 - s) * s * (W / 2) + s * s * (W - 20);
        const by = (s: number) => (1 - s) ** 2 * 90 + 2 * (1 - s) * s * -40 + s * s * 90;
        return estatico ? (
          <circle r={18} cx={bx(0.5)} cy={by(0.5)} className="sol" />
        ) : (
          <motion.circle r={18} className="sol" initial={{ cx: bx(0), cy: by(0) }} animate={{ cx: t.map(bx), cy: t.map(by) }}
            transition={{ duration: 2.4, ease: "easeInOut" }} />
        );
      })()}
      {orden.map((c, k) => {
        const y = 120 + k * fila;
        return (
          <g key={c.direccion}>
            <text x={izq} y={y} className={c.elegida ? "rotulo-fuerte" : "rotulo"}>{c.direccion}{c.elegida ? " · elegida" : ""}</text>
            <rect x={izq} y={y + 18} width={ancho} height={44} rx={8} className="barra-sol" />
            <motion.rect x={izq} y={y + 18} height={44} rx={8} className="barra-sombra"
              initial={estatico ? false : { width: 0 }} animate={{ width: Math.max(4, (ancho * c.sombra) / 100) }}
              transition={{ delay: 0.6 + 0.3 * k, duration: 1.6, ease: SUAVE }} />
            <text x={izq + ancho + 20} y={y + 50} className={c.elegida ? "valor-escena acento" : "valor-escena"}>
              <Contador texto={pc(c.sombra, c.sombra < 10 ? 1 : 0)} retardo={0.6 + 0.3 * k} svg />
            </text>
          </g>
        );
      })}
    </svg>
  );
}

// Un día medio de febrero en la estación: el sol del mediodía, la carga de los patinetes por la
// tarde y la batería que lo une. Un sol recorre las horas.
export function DiaEstacion({ dia }: { dia: Datos["dia"] }) {
  const estatico = useEstatico();
  const W = 900, H = 560, izq = 40, der = 20, base = 330;
  const x = (h: number) => izq + ((h + 0.5) / 24) * (W - izq - der);
  const maxE = Math.max(...dia.solar, ...dia.demanda);
  const alto = 230;
  const yE = (v: number) => base - (v / maxE) * alto;
  const curva = dia.solar.map((v, h) => `${h ? "L" : "M"}${x(h).toFixed(1)},${yE(v).toFixed(1)}`).join("");
  const bTop = 400, bAlto = 110;
  const yB = (v: number) => bTop + bAlto * (1 - v / dia.util);
  const bateria = dia.bateria.map((v, h) => `${h ? "L" : "M"}${x(h).toFixed(1)},${yB(v).toFixed(1)}`).join("");
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Día medio de febrero: producción solar, carga de patinetes y batería">
      <motion.path d={`${curva}L${x(23)},${base}L${x(0)},${base}Z`} className="area-sol" initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1.6, duration: 0.8 }} />
      <motion.path d={curva} className="linea-sol" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.3, duration: 2.2, ease: "easeInOut" }} />
      {dia.demanda.map((v, h) =>
        v > 0.002 ? (
          <motion.rect key={h} x={x(h) - 11} width={22} rx={4} className="barra-patinetes" y={base}
            initial={estatico ? false : { height: 0 }} animate={{ height: (v / maxE) * alto }}
            transition={{ delay: 1.2 + h * 0.06, duration: 0.6, ease: SUAVE }} />
        ) : null,
      )}
      <line x1={izq} x2={W - der} y1={base} y2={base} className="eje-linea" />
      <motion.path d={bateria} className="linea-bateria" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 2, duration: 1.6, ease: SUAVE }} />
      <line x1={izq} x2={W - der} y1={bTop + bAlto} y2={bTop + bAlto} className="eje-linea" />
      <text x={izq} y={52} className="rotulo"><tspan className="marca-sol">●</tspan> Sol (kWh por hora)</text>
      <text x={izq + 300} y={52} className="rotulo"><tspan className="marca-patinetes">●</tspan> Carga de patinetes</text>
      <text x={izq} y={bTop - 14} className="rotulo"><tspan className="marca-bateria">●</tspan> Batería, de {num(dia.util, 1)} kWh útiles</text>
      {[0, 6, 12, 18, 23].map((h) => (
        <text key={h} x={x(h)} y={H - 12} textAnchor="middle" className="rotulo">{h} h</text>
      ))}
    </svg>
  );
}

// Coste al año de la estación solar frente a comprar la misma energía a la red.
export function Balanza({ anual, red }: { anual: number; red: number }) {
  const estatico = useEstatico();
  const W = 860, H = 300, ancho = 640;
  const filas = [
    { nombre: "Estación solar", valor: anual, clase: "barra-coste" },
    { nombre: "Energía de la red", valor: red, clase: "barra-red" },
  ];
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Coste anual de la estación solar frente a la energía de la red">
      {filas.map((f, k) => (
        <g key={f.nombre} transform={`translate(0 ${30 + k * 140})`}>
          <text x={0} y={0} className="rotulo">{f.nombre}</text>
          <motion.rect x={0} y={18} height={56} rx={8} className={f.clase}
            initial={estatico ? false : { width: 0 }} animate={{ width: Math.max(6, (ancho * f.valor) / anual) }}
            transition={{ delay: 0.5 + 0.4 * k, duration: 1.4, ease: SUAVE }} />
          <text x={Math.max(6, (ancho * f.valor) / anual) + 20} y={58} className="valor-escena">
            <Contador texto={`${num(f.valor)} €`} retardo={0.5 + 0.4 * k} svg />
          </text>
        </g>
      ))}
    </svg>
  );
}

// En recta o andando: entre los mismos dos puntos, la línea recta y el camino por las calles.
export function RectaPie() {
  const estatico = useEstatico();
  const W = 640, H = 460, paso = 80;
  const calles = [];
  for (let x = 40; x <= W - 40; x += paso) calles.push(<line key={`v${x}`} x1={x} x2={x} y1={30} y2={H - 30} className="calle" />);
  for (let y = 40; y <= H - 30; y += paso) calles.push(<line key={`h${y}`} x1={30} x2={W - 30} y1={y} y2={y} className="calle" />);
  const [ax, ay, bx, by] = [120, 360, 520, 120];
  const pie = `M${ax},${ay} L${ax},280 L280,280 L280,200 L440,200 L440,${by} L${bx},${by}`;
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="La misma distancia en línea recta y andando por las calles">
      {calles}
      <motion.line x1={ax} y1={ay} x2={bx} y2={by} className="camino-recta" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.3, duration: 0.9, ease: SUAVE }} />
      <motion.path d={pie} className="camino-pie" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 1.2, duration: 2, ease: "easeInOut" }} />
      <circle cx={ax} cy={ay} r={12} className="extremo" />
      <rect x={bx - 14} y={by - 14} width={28} height={28} rx={7} className="estacion-icono" />
    </svg>
  );
}

// De un cargador en cada anclaje a uno por estación: la rejilla de cargadores se apaga y quedan
// encendidos los que hacen falta.
export function Cargadores({ antes, despues }: { antes: number; despues: number }) {
  const estatico = useEstatico();
  const cols = 46, lado = 17;
  const filas = Math.ceil(antes / cols);
  const cada = antes / despues;
  return (
    <svg className="escena" viewBox={`0 0 ${cols * lado} ${filas * lado}`} role="img" aria-label={`${num(antes)} cargadores pasan a ${num(despues)}`}>
      {Array.from({ length: antes }, (_, i) => {
        const queda = Math.floor(i / cada) !== Math.floor((i - 1) / cada) || i === 0;
        return (
          <motion.circle key={i} cx={(i % cols) * lado + lado / 2} cy={Math.floor(i / cols) * lado + lado / 2} r={5.5}
            initial={estatico ? false : { fill: "var(--azul)", opacity: 1 }}
            animate={queda ? { fill: "var(--azul)", opacity: 1 } : { fill: "var(--gris)", opacity: 0.35 }}
            transition={{ delay: 0.8 + 1.6 * azar(i), duration: 0.4 }} />
        );
      })}
    </svg>
  );
}
