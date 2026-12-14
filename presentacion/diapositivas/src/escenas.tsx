// Escenas en SVG con la animación del tema de cada diapositiva: los patinetes que se anclan, el
// radio de acceso que se traza, la sombra que avanza, el sol que carga la batería, el camino a pie
// que se alarga, los cargadores que se apagan, el objetivo que cumple la norma, la red que se
// optimiza, los dos modelos de consumo, el sol de toda la red y el precio de cada hora. En
// impresión se pintan en su estado final.
import { useEffect, useState, type CSSProperties } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Contador, Onda, SUAVE, azar, useEstatico } from "./animacion";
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
      <defs>
        <radialGradient id="radar" cx={c} cy={c} r={r} gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="var(--azul)" stopOpacity={0.05} />
          <stop offset="1" stopColor="var(--azul)" stopOpacity={0.35} />
        </radialGradient>
      </defs>
      {!estatico && (
        <motion.path
          d={`M${c},${c} L${c + r},${c} A${r},${r} 0 0 0 ${c + r * Math.cos(-0.7)},${c + r * Math.sin(-0.7)} Z`}
          className="radar"
          style={{ transformOrigin: `${c}px ${c}px`, transformBox: "view-box" }}
          initial={{ rotate: 0, opacity: 0 }}
          animate={{ rotate: 360, opacity: 1 }}
          transition={{ rotate: { delay: 1.6, duration: 4, repeat: Infinity, ease: "linear" }, opacity: { delay: 1.6, duration: 0.6 } }}
        />
      )}
      <Onda cx={c} cy={c} r={24} color="var(--azul)" retardo={1.2} />
      <motion.circle cx={c} cy={c} r={r} className="radio" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.3, duration: 1.4, ease: SUAVE }} />
      <motion.line x1={c} y1={c} x2={c + r} y2={c} className="radio-linea" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.2, duration: 0.6 }} />
      <motion.text x={c + r / 2} y={c - 16} textAnchor="middle" className="rotulo-fuerte con-halo" initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.8 }}>
        {radio} m
      </motion.text>
      <rect x={c - 16} y={c - 16} width={32} height={32} rx={8} className="estacion-icono" />
    </svg>
  );
}

// Sombra de invierno en las tres candidatas: una barra que se oscurece con la parte del sol que tapan
// los edificios, mientras un sol cruza por encima.
export function Sombra({ candidatas, fila = 150 }: { candidatas: Datos["candidatas"]; fila?: number }) {
  const estatico = useEstatico();
  const W = 860, izq = 0, ancho = 700, grueso = fila >= 150 ? 44 : 34;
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
            <rect x={izq} y={y + 18} width={ancho} height={grueso} rx={8} className="barra-sol" />
            <motion.rect x={izq} y={y + 18} height={grueso} rx={8} className="barra-sombra"
              initial={estatico ? false : { width: 0 }} animate={{ width: Math.max(4, (ancho * c.sombra) / 100) }}
              transition={{ delay: 0.6 + 0.3 * k, duration: 1.6, ease: SUAVE }} />
            <text x={izq + ancho + 20} y={y + 28 + grueso / 2} className={c.elegida ? "valor-escena acento" : "valor-escena"}>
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
export function DiaEstacion({ dia, compacta = false }: { dia: Datos["dia"]; compacta?: boolean }) {
  const estatico = useEstatico();
  const W = 900, H = compacta ? 440 : 560, izq = 40, der = 20, base = compacta ? 260 : 330;
  const x = (h: number) => izq + ((h + 0.5) / 24) * (W - izq - der);
  const maxE = Math.max(...dia.solar, ...dia.demanda);
  const alto = compacta ? 180 : 230;
  const yE = (v: number) => base - (v / maxE) * alto;
  const curva = dia.solar.map((v, h) => `${h ? "L" : "M"}${x(h).toFixed(1)},${yE(v).toFixed(1)}`).join("");
  const bTop = compacta ? 320 : 400, bAlto = compacta ? 76 : 110;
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
      <text x={izq + 300} y={52} className="rotulo"><tspan className="marca-patinetes">●</tspan> Lo que piden los patinetes</text>
      <text x={izq} y={bTop - 14} className="rotulo"><tspan className="marca-bateria">●</tspan> Energía guardada en la batería</text>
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
  const manzanas = [];
  for (let x = 40; x < W - 40 - 1; x += paso)
    for (let y = 40; y < H - 30 - paso + 1; y += paso)
      manzanas.push(<rect key={`m${x},${y}`} x={x + 9} y={y + 9} width={paso - 18} height={paso - 18} rx={6} className="manzana" />);
  const [ax, ay, bx, by] = [120, 360, 520, 120];
  const pie = `M${ax},${ay} L${ax},280 L280,280 L280,200 L440,200 L440,${by} L${bx},${by}`;
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="La misma distancia en línea recta y andando por las calles">
      {manzanas}
      {calles}
      <motion.line x1={ax} y1={ay} x2={bx} y2={by} className="camino-recta" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.3, duration: 0.9, ease: SUAVE }} />
      <motion.path d={pie} className="camino-pie" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 1.2, duration: 2, ease: "easeInOut" }} />
      {!estatico && (
        <motion.circle r={9} fill="var(--sol)"
          initial={{ offsetDistance: "0%" }} animate={{ offsetDistance: "100%" }}
          style={{ offsetPath: `path("${pie}")` }}
          transition={{ delay: 1.2, duration: 2, ease: "easeInOut", repeat: Infinity, repeatDelay: 1.5 }} />
      )}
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

// Junto al metro: la estación se desplaza desde donde se dejaban los patinetes hasta la boca de
// metro, y la gente que sale del metro camina hasta ella.
export function Transporte({ mediana }: { mediana: number }) {
  const estatico = useEstatico();
  const W = 760, H = 560;
  const [ox, oy] = [250, 420];
  const [ex, ey] = [470, 300];
  const [mx, my] = [580, 230];
  const calles = [
    <line key="h1" x1={20} x2={W - 20} y1={360} y2={360} className="calle" />,
    <line key="h2" x1={20} x2={W - 20} y1={140} y2={140} className="calle" />,
    <line key="v1" x1={160} x2={160} y1={20} y2={H - 20} className="calle" />,
    <line key="v2" x1={390} x2={390} y1={20} y2={H - 20} className="calle" />,
    <line key="v3" x1={660} x2={660} y1={20} y2={H - 20} className="calle" />,
  ];
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`La estación se acerca a la boca de metro; quedan a ${num(mediana)} m de mediana de la parada`}>
      {calles}
      {/* Parada de autobús y boca de metro. */}
      <g transform="translate(120 70)">
        <rect width={84} height={44} rx={10} fill="var(--naranja)" />
        <text x={42} y={30} textAnchor="middle" className="senal">BUS</text>
      </g>
      <g transform={`translate(${mx - 34} ${my - 34})`}>
        <rect width={68} height={68} rx={14} fill="var(--azul)" />
        <text x={34} y={50} textAnchor="middle" className="senal grande">M</text>
      </g>
      {/* Dónde estaba la estación: el punto donde se dejaban los patinetes. */}
      <rect x={ox - 26} y={oy - 26} width={52} height={52} rx={10} className="estacion-fantasma" />
      <motion.line x1={ox} y1={oy} x2={ex} y2={ey} className="rastro" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.6, duration: 1.4, ease: SUAVE }} />
      <motion.rect width={52} height={52} rx={10} className="estacion-icono"
        initial={estatico ? false : { x: ox - 26, y: oy - 26 }} animate={{ x: ex - 26, y: ey - 26 }} transition={{ delay: 0.6, duration: 1.4, ease: SUAVE }} />
      {/* Gente que sale del metro hacia la estación. */}
      {!estatico &&
        Array.from({ length: 9 }, (_, i) => (
          <motion.circle key={i} r={7} className="persona"
            initial={{ cx: mx - 20, cy: my + 30, opacity: 0 }}
            animate={{ cx: [mx - 20, ex + 34 + 10 * (i % 3)], cy: [my + 30, ey - 6 + 8 * Math.floor(i / 3)], opacity: [0, 1, 1, 0] }}
            transition={{ delay: 2.2 + i * 0.45, duration: 1.6, repeat: Infinity, repeatDelay: 2.5, ease: "easeOut" }} />
        ))}
      <motion.text x={ex} y={ey + 70} textAnchor="middle" className="rotulo-fuerte con-halo" initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 2 }}>
        a {num(mediana)} m de la parada
      </motion.text>
      <text x={ox} y={oy + 58} textAnchor="middle" className="rotulo con-halo">donde se dejaban los patinetes</text>
    </svg>
  );
}

// Objetivo de viajes del 82 al 86 %: qué parte de los orígenes y destinos queda a 300 m con cada
// uno. La línea de la norma (90 %) separa los que no llegan de los que sí; el 84 % se enciende
// como el menor que cumple.
export function Criterio84({ objetivos, elegido }: { objetivos: Datos["objetivos"]; elegido: number }) {
  const estatico = useEstatico();
  const W = 860, H = 620, izq = 96, der = 40, arr = 70, abj = 150;
  const [o0, o1] = [objetivos[0].objetivo - 0.5, objetivos.at(-1)!.objetivo + 0.5];
  const x = (v: number) => izq + ((v - o0) / (o1 - o0)) * (W - izq - der);
  const [e0, e1] = [88.5, 92.5];
  const y = (v: number) => H - abj - ((v - e0) / (e1 - e0)) * (H - abj - arr);
  const d = objetivos.map((o, i) => `${i ? "L" : "M"}${x(o.objetivo)},${y(o.extremos)}`).join("");
  const el = objetivos.find((o) => o.objetivo === elegido)!;
  const fin = 1 + 0.25 * objetivos.length;
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`Orígenes y destinos a 300 m según el objetivo de viajes: el ${elegido} % es el menor que llega al 90 %`}>
      {[89, 90, 91, 92].map((v) => (
        <g key={v}>
          <line x1={izq} x2={W - der} y1={y(v)} y2={y(v)} className="eje-linea" />
          <text x={izq - 16} y={y(v) + 7} textAnchor="end" className="rotulo">{v} %</text>
        </g>
      ))}
      <motion.line x1={izq} x2={W - der} y1={y(90)} y2={y(90)} className="linea-norma"
        initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.3, duration: 0.9, ease: SUAVE }} />
      <motion.text x={W - der} y={y(90) + 36} textAnchor="end" className="rotulo-fuerte norma-texto con-halo"
        initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.9 }}>
        Norma: 90 % a 400 m andando (TTC 2024)
      </motion.text>
      <motion.path d={d} className="linea-objetivo" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }}
        transition={{ delay: 1, duration: 0.25 * objetivos.length, ease: "easeInOut" }} />
      {objetivos.map((o, i) => (
        <g key={o.objetivo}>
          <motion.circle cx={x(o.objetivo)} cy={y(o.extremos)} className={o.cumple ? "punto-cumple" : "punto-no"}
            initial={estatico ? false : { r: 0 }} animate={{ r: o.objetivo === elegido ? 15 : 11 }}
            transition={{ delay: 1 + 0.25 * i, type: "spring", stiffness: 300, damping: 15 }} />
          <motion.text x={x(o.objetivo)} y={y(o.extremos) + (o.cumple ? -26 : 42)} textAnchor="middle" className={o.objetivo === elegido ? "rotulo-fuerte con-halo" : "rotulo con-halo"}
            initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1.1 + 0.25 * i }}>
            {pc(o.extremos, 1)}
          </motion.text>
          <text x={x(o.objetivo)} y={H - abj + 40} textAnchor="middle" className={o.objetivo === elegido ? "rotulo-fuerte" : "rotulo"}>{num(o.objetivo)} %</text>
          <text x={x(o.objetivo)} y={H - abj + 70} textAnchor="middle" className="rotulo">{num(o.k)} est.</text>
        </g>
      ))}
      <Onda cx={x(el.objetivo)} cy={y(el.extremos)} r={15} color="var(--azul)" retardo={fin} />
      <motion.text x={x(el.objetivo) + 28} y={y(el.extremos) + 34} className="rotulo-fuerte acento con-halo"
        initial={estatico ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: fin, duration: 0.6, ease: SUAVE }}>
        el menor que cumple
      </motion.text>
      <text x={(izq + W - der) / 2} y={H - 22} textAnchor="middle" className="rotulo">
        Objetivo: viajes con estación a 300 m al salir y al llegar
      </text>
      <text x={izq - 80} y={arr - 34} className="rotulo">Orígenes y destinos a 300 m</text>
    </svg>
  );
}

// Cómo se eligió la red: la malla de sitios candidatos, las estaciones que se pisan cuando solo
// se puede usar el centro de cada celda de resolución 9, las que salen con sitios finos y 375 m
// entre ellas y, debajo, dónde queda el mínimo de estaciones.
// Segundos de cada vuelta de la escena de la optimización: unos 5 de entrada y 5 con la imagen final.
const CICLO_OPT = 10;

export function Optimizacion({ candidatos, centros, centrosSolape, conSep, conSepSolape, cota, separacion }: {
  candidatos: string; centros: number; centrosSolape: string; conSep: number; conSepSolape: string; cota: number; separacion: number;
}) {
  const estatico = useEstatico();
  const W = 860, H = 720, lado = 15, ancho = Math.sqrt(3) * lado, alto = 1.5 * lado;
  const [x0, y0, x1, y1] = [30, 70, 830, 440];
  // Malla de hexágonos con actividad: más densa hacia el centro, como la ciudad.
  const filas: { y: number; hex: { x: number; y: number }[] }[] = [];
  for (let j = 0; y0 + j * alto <= y1; j++) {
    const y = y0 + j * alto, hex = [];
    for (let k = 0, x = x0 + (j % 2) * ancho / 2; x <= x1; k++, x += ancho) {
      const centro = Math.hypot((x - 430) / 420, (y - 255) / 200);
      if (azar(j * 61 + k) > 0.25 + 0.55 * centro) hex.push({ x, y });
    }
    filas.push({ y, hex });
  }
  const hexagono = (cx: number, cy: number) =>
    Array.from({ length: 6 }, (_, i) => {
      const a = (Math.PI / 3) * i + Math.PI / 6;
      return `${i ? "L" : "M"}${(cx + (lado - 1.5) * Math.cos(a)).toFixed(1)},${(cy + (lado - 1.5) * Math.sin(a)).toFixed(1)}`;
    }).join("") + "Z";
  const R = 62;
  // Con separación: centros a ~1,7 radios, se rozan poco. Sin ella: amontonadas donde hay más viajes.
  const separadas = Array.from({ length: 3 }, (_, j) => Array.from({ length: 6 }, (_, k) => ({
    x: 150 + 108 * k + (j % 2) * 54 + 10 * (azar(j * 7 + k) - 0.5), y: 150 + 100 * j + 10 * (azar(j * 7 + k + 30) - 0.5) })))
    .flat().filter((c) => c.x < 800);
  const juntas = Array.from({ length: 26 }, (_, i) => {
    const a = azar(i + 200) * 2 * Math.PI, r = Math.sqrt(azar(i + 260));
    return { x: 430 + Math.cos(a) * r * 330, y: 255 + Math.sin(a) * r * 150 };
  });
  // Mientras se proyecta la diapositiva la comparación se repite: la malla se queda y, tras unos
  // segundos con la imagen final, se funden círculos, rótulos y eje y vuelven a entrar.
  const [vuelta, setVuelta] = useState(0);
  useEffect(() => {
    if (estatico) return;
    const id = setTimeout(() => setVuelta((v) => v + 1), (vuelta === 0 ? CICLO_OPT + 1 : CICLO_OPT) * 1000);
    return () => clearTimeout(id);
  }, [vuelta, estatico]);
  // En las vueltas siguientes la malla ya está dibujada, así que los círculos empiezan antes.
  const t1 = vuelta === 0 ? 1.4 : 0.4, t2 = t1 + 2;
  const escala = (v: number) => 150 + ((v - 115) / (185 - 115)) * (W - 190);
  const yl = 620;
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`De ${candidatos} sitios candidatos a ${conSep} estaciones separadas al menos ${separacion} m; el mínimo está entre ${cota} y ${conSep}`}>
      {filas.map((f, j) => (
        <motion.g key={j} initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.2 + 0.05 * j, duration: 0.5 }}>
          {f.hex.map((h, k) => <path key={k} d={hexagono(h.x, h.y)} className="hex" />)}
        </motion.g>
      ))}
      <text x={x0} y={y1 + 52} className="rotulo">Cada hexágono, un sitio donde ya se dejaban patinetes ({candidatos} en total)</text>
      <AnimatePresence mode="wait">
      <motion.g key={vuelta} initial={false} animate={{ opacity: 1 }} exit={{ opacity: 0, transition: { duration: 0.5, ease: SUAVE } }}>
      {!estatico && juntas.map((c, i) => (
        <motion.circle key={`j${i}`} cx={c.x} cy={c.y} className="circulo-junto"
          initial={{ r: 0, opacity: 0 }} animate={{ r: [0, R, R, R], opacity: [0, 1, 1, 0] }}
          transition={{ duration: t2 + 0.6 - t1, times: [0, 0.18, 0.85, 1], delay: t1 + 0.02 * i, ease: "easeOut" }} />
      ))}
      {!estatico && (
        <motion.text x={W / 2} y={34} textAnchor="middle" className="rotulo-fuerte con-halo"
          initial={{ opacity: 0 }} animate={{ opacity: [0, 1, 1, 0] }} transition={{ delay: t1, duration: t2 + 0.4 - t1, times: [0, 0.15, 0.85, 1] }}>
          Solo centros de celda: {num(centros)} estaciones, {centrosSolape} % del área repetida
        </motion.text>
      )}
      {separadas.map((c, i) => (
        <motion.circle key={`s${i}`} cx={c.x} cy={c.y} className="circulo-separado"
          initial={estatico ? false : { r: 0, opacity: 0 }} animate={{ r: R, opacity: 1 }}
          transition={{ delay: t2 + 0.3 + 0.05 * i, type: "spring", stiffness: 200, damping: 18 }} />
      ))}
      {separadas.map((c, i) => (
        <motion.rect key={`e${i}`} x={c.x - 7} y={c.y - 7} width={14} height={14} rx={3} className="estacion-icono"
          initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: t2 + 0.3 + 0.05 * i }} />
      ))}
      <motion.text x={W / 2} y={34} textAnchor="middle" className="rotulo-fuerte acento con-halo"
        initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: t2 + 0.4 }}>
        Sitios finos y {num(separacion)} m de separación: {num(conSep)}, {conSepSolape} % del área repetida
      </motion.text>

      {/* Dónde está el mínimo: la cota inferior y la red encontrada. */}
      <motion.g initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: t2 + 1.4, duration: 0.6 }}>
        <line x1={escala(115)} x2={escala(185)} y1={yl} y2={yl} className="eje-numeros" />
        {[120, 130, 140, 150, 160, 170, 180].map((v) => (
          <g key={v}>
            <line x1={escala(v)} x2={escala(v)} y1={yl - 6} y2={yl + 6} className="eje-numeros" />
            <text x={escala(v)} y={yl + 36} textAnchor="middle" className="rotulo">{v}</text>
          </g>
        ))}
        <rect x={escala(cota)} y={yl - 16} width={escala(conSep) - escala(cota)} height={32} rx={6} className="franja-minimo" />
        <text x={(escala(cota) + escala(conSep)) / 2} y={yl - 30} textAnchor="middle" className="rotulo-fuerte acento">el mínimo está aquí</text>
        <circle cx={escala(centros)} cy={yl} r={9} className="punto-no" />
        <text x={escala(centros)} y={yl - 24} textAnchor="middle" className="rotulo">centros de celda</text>
        <text x={escala(115) - 16} y={yl + 7} textAnchor="end" className="rotulo">Estaciones</text>
      </motion.g>
      </motion.g>
      </AnimatePresence>
    </svg>
  );
}

// Consumo: el modelo físico (las cuatro fuerzas que vence el motor en una cuesta) y lo que da
// cada modelo con la red. Al final, A queda elegido y B se atenúa.
export function ModelosConsumo({ filas, motivo, whKm }: { filas: { nombre: string; a: string; b: string }[]; motivo: string; whKm: string }) {
  const estatico = useEstatico();
  const W = 860, H = 760;
  const ang = -14; // grados de la cuesta (exagerada para que se vea)
  const fuerzas = [
    { nombre: "rodadura", y: -6, largo: 120 },
    { nombre: "pendiente", y: -46, largo: 150 },
    { nombre: "aceleración", y: -86, largo: 95 },
    { nombre: "aire", y: -126, largo: 130 },
  ];
  const n = (s: string) => Number(s.replace(/[ \s]/g, "").replace(",", "."));
  const tB = 2.6, tElige = 4.2;
  const bloque = 150, y0 = 400, barra = 26;
  return (
    <svg className="escena" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Modelo físico de consumo y comparación de los modelos A y B. ${motivo}`}>
      {/* Cuesta con el patinete y las fuerzas que frenan; el motor las vence todas. */}
      <path d={`M20,330 L${20 + 600},${330 + 600 * Math.tan((ang * Math.PI) / 180)} L620,330 Z`} className="cuesta" />
      <g transform={`translate(330 ${330 + 310 * Math.tan((ang * Math.PI) / 180)}) rotate(${ang})`}>
        <g className="patinete-dibujo">
          <line x1={-34} y1={-14} x2={20} y2={-14} className="tablero" />
          <line x1={24} y1={-12} x2={15} y2={-96} className="manillar" />
          <line x1={6} y1={-96} x2={26} y2={-96} className="manillar" />
          <circle cx={-30} cy={-9} r={9} className="rueda" />
          <circle cx={26} cy={-9} r={9} className="rueda" />
        </g>
        <line x1={-14} y1={-70} x2={-18} y2={-20} className="silueta" />
        <line x1={-14} y1={-70} x2={-6} y2={-20} className="silueta" />
        <line x1={-10} y1={-118} x2={-14} y2={-70} className="silueta gruesa" />
        <line x1={-10} y1={-110} x2={16} y2={-96} className="silueta" />
        <circle cx={-6} cy={-134} r={13} className="silueta-cabeza" />
        {fuerzas.map((f, i) => (
          <motion.g key={f.nombre} initial={estatico ? false : { opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.5 + 0.35 * i, duration: 0.6, ease: SUAVE }}>
            <line x1={-46} y1={f.y} x2={-46 - f.largo} y2={f.y} className="fuerza" />
            <path d={`M${-46 - f.largo - 2},${f.y} l14,-8 l0,16 Z`} className="fuerza-punta" />
            <text x={-56 - f.largo} y={f.y + 7} textAnchor="end" className="rotulo con-halo" transform={`rotate(${-ang} ${-56 - f.largo} ${f.y})`}>{f.nombre}</text>
          </motion.g>
        ))}
        <motion.g initial={estatico ? false : { opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.5 + 0.35 * fuerzas.length, duration: 0.7, ease: SUAVE }}>
          <line x1={44} y1={-50} x2={190} y2={-50} className="fuerza-motor" />
          <path d={`M${194},-50 l-16,-10 l0,20 Z`} className="fuerza-motor-punta" />
          <text x={206} y={-28} className="rotulo-fuerte acento con-halo" transform={`rotate(${-ang} 206 -28)`}>motor = la suma</text>
        </motion.g>
      </g>
      <motion.g initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
        <text x={470} y={52} className="formula">Modelo B, físico</text>
        <text x={470} y={92} className="formula-pequena">
          F = F<tspan className="sub" dy={6}>rr</tspan><tspan dy={-6}> + F</tspan><tspan className="sub" dy={6}>a</tspan>
          <tspan dy={-6}> + F</tspan><tspan className="sub" dy={6}>hc</tspan><tspan dy={-6}> + F</tspan><tspan className="sub" dy={6}>la</tspan>
        </text>
        <text x={470} y={128} className="formula-pequena">E = F · v · Δt / η</text>
      </motion.g>

      {/* Resultados de cada modelo con la misma red y los mismos viajes. */}
      <motion.g initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: tB - 0.2 }}>
        <rect x={250} y={y0 - 50} width={18} height={18} rx={4} className="marca-a" />
        <text x={276} y={y0 - 34} className="rotulo-fuerte">A · {whKm} Wh/km fijos</text>
        <rect x={580} y={y0 - 50} width={18} height={18} rx={4} className="marca-b" />
        <text x={606} y={y0 - 34} className="rotulo">B · físico, viaje a viaje</text>
      </motion.g>
      {filas.map((f, i) => {
        const y = y0 + 10 + i * (bloque - 50);
        const max = Math.max(n(f.a), n(f.b)) * 1.12;
        const largo = (v: string) => (520 * n(v)) / max;
        return (
          <g key={f.nombre}>
            <text x={0} y={y + 36} className="rotulo">{f.nombre}</text>
            {(["a", "b"] as const).map((m, k) => (
              <motion.g key={m} initial={estatico ? false : { opacity: 1 }} animate={{ opacity: m === "a" ? 1 : estatico ? 0.45 : [1, 1, 0.45] }}
                transition={{ duration: tElige + 0.6, times: [0, tElige / (tElige + 0.6), 1] }}>
                <motion.rect x={250} y={y + k * (barra + 8)} height={barra} rx={5} className={m === "a" ? "barra-a" : "barra-b"}
                  initial={estatico ? false : { width: 0 }} animate={{ width: largo(f[m]) }}
                  transition={{ delay: tB + 0.2 * i + 0.1 * k, duration: 1, ease: SUAVE }} />
                <text x={250 + largo(f[m]) + 12} y={y + k * (barra + 8) + 21} className={m === "a" ? "rotulo-fuerte" : "rotulo"}>
                  <Contador texto={f[m]} retardo={tB + 0.2 * i + 0.1 * k} duracion={1} svg />
                </text>
              </motion.g>
            ))}
          </g>
        );
      })}
      <motion.g initial={estatico ? false : { opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: tElige, duration: 0.7, ease: SUAVE }}>
        <rect x={0} y={H - 64} width={W} height={60} rx={10} className="sello-elegido" />
        <text x={24} y={H - 25} className="rotulo-fuerte">
          <tspan className="acento-texto">Elegimos A.</tspan> {motivo}
        </text>
      </motion.g>
    </svg>
  );
}

// Producción solar en toda la red: cada estación según el sol de invierno que le dejan los
// edificios. Via del Colosseo, señalada.
export function PanelesRed({ estaciones, elegida, nombre }: { estaciones: Datos["estaciones"]; elegida: string; nombre: string }) {
  const estatico = useEstatico();
  const lon = estaciones.map((e) => e.lon), lat = estaciones.map((e) => e.lat);
  const kx = Math.cos((41.89 * Math.PI) / 180);
  const [x0, x1, y0, y1] = [Math.min(...lon), Math.max(...lon), Math.min(...lat), Math.max(...lat)];
  const W = 900, margen = 40;
  const esc = (W - 2 * margen) / ((x1 - x0) * kx);
  const H = (y1 - y0) * esc + 2 * margen;
  const px = (l: number) => margen + (l - x0) * kx * esc;
  const py = (l: number) => margen + (y1 - l) * esc;
  const smax = Math.max(...estaciones.map((e) => e.sombra));
  const el = estaciones.find((e) => e.id === elegida)!;
  const [cx, cy] = [px((x0 + x1) / 2), py((y0 + y1) / 2)];
  const dmax = Math.max(...estaciones.map((e) => Math.hypot(px(e.lon) - cx, py(e.lat) - cy)));
  return (
    <div className="figura">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Sol de invierno en las ${estaciones.length} estaciones`}>
        {estaciones.map((e) => {
          const d = Math.hypot(px(e.lon) - cx, py(e.lat) - cy) / dmax;
          return (
            <motion.circle key={e.id} cx={px(e.lon)} cy={py(e.lat)} r={9} className="estacion-sol"
              style={{ fillOpacity: 0.18 + 0.82 * (1 - e.sombra / smax) }}
              initial={estatico ? false : { scale: 0 }} animate={{ scale: 1 }}
              transition={{ delay: 0.2 + 0.8 * d, type: "spring", stiffness: 260, damping: 16 }} />
          );
        })}
        <Onda cx={px(el.lon)} cy={py(el.lat)} r={12} color="var(--azul)" retardo={2.8} />
        <motion.g initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 2.6 }}>
          <circle cx={px(el.lon)} cy={py(el.lat)} r={12} className="estacion-elegida" />
          <text x={px(el.lon)} y={py(el.lat) + 70} textAnchor="middle" className="rotulo-fuerte rotulo-mapa con-halo">{nombre}</text>
          <text x={px(el.lon)} y={py(el.lat) + 120} textAnchor="middle" className="rotulo rotulo-mapa con-halo">con panel y batería</text>
        </motion.g>
      </svg>
      <div className="leyenda">
        <span style={{ "--c": "var(--sol)" } as CSSProperties}>más sol en invierno</span>
        <span style={{ "--c": "rgba(217, 154, 18, .25)" } as CSSProperties}>más sombra de los edificios</span>
      </div>
    </div>
  );
}

// El precio de cada hora en 2025. Arriba se dibuja el precio medio de la luz y debajo crece lo que
// produce un panel: el sol cae en el valle del mediodía, así que el excedente se cobra por debajo de
// la media del año. Abajo, la carga de toda la red baja de la tarde, cuando la luz es cara, a las
// horas baratas; el contorno gris es la carga al llegar, la del diseño.
export function PrecioHora({ p, media, captado, compacta = false }: { p: Datos["precioHora"]; media: number; captado: number; compacta?: boolean }) {
  const estatico = useEstatico();
  // La compacta va en una columna estrecha junto a otras dos escenas: más baja y con letra mayor.
  const W = 900, H = compacta ? 540 : 660, izq = 40, der = 20, segunda = compacta ? 470 : 420;
  const x = (h: number) => izq + ((h + 0.5) / 24) * (W - izq - der);
  // Panel de precios, de 80 a 155 €/MWh.
  const pTop = compacta ? 70 : 84, pAlto = compacta ? 190 : 236, pBase = pTop + pAlto, pMin = 80, pMax = 155;
  const yP = (v: number) => pTop + ((pMax - v) / (pMax - pMin)) * pAlto;
  const precio = p.pun.map((v, h) => `${h ? "L" : "M"}${x(h).toFixed(1)},${yP(v).toFixed(1)}`).join("");
  const solMax = Math.max(...p.sol);
  const ySol = (v: number) => pBase - (v / solMax) * pAlto * 0.78;
  const sol = p.sol.map((v, h) => `${h ? "L" : "M"}${x(h).toFixed(1)},${ySol(v).toFixed(1)}`).join("");
  // Panel de carga, en kWh de red por hora para toda la red.
  const cTop = compacta ? 360 : 430, cAlto = compacta ? 130 : 170, cBase = cTop + cAlto;
  const cMax = Math.max(...p.carga_llegar, ...p.carga_baratas);
  const alto = (v: number) => (v / cMax) * cAlto;
  // Cada rótulo va donde la curva no lo cruza: la media, sobre el valle del mediodía; lo que cobra
  // el sol, bajo su línea en la madrugada, cuando el precio está por encima.
  const refs = [
    // En la compacta la letra es mayor y el rótulo largo pisaría la subida de la tarde.
    { v: media, texto: `${compacta ? "media" : "media del año"} · ${num(media)}`, clase: "linea-media", x0: x(compacta ? 10.2 : 9.9), dy: -12, retardo: 2.2 },
    { v: captado, texto: `lo que cobra el sol · ${num(captado, 2)}`, clase: "linea-captado", x0: izq + 6, dy: compacta ? 34 : 30, retardo: 2.6 },
  ];
  return (
    <svg className={`escena${compacta ? " precio-compacto" : ""}`} viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`Precio medio de la luz por hora en 2025, producción de un panel y carga de la red al llegar y en las horas más baratas. El sol se cobra a ${num(captado, 2)} €/MWh frente a ${num(media)} de media.`}>
      <text x={izq} y={34} className="rotulo"><tspan className="marca-precio">●</tspan> Precio de la luz, 2025 (€/MWh)</text>
      <text x={izq + segunda} y={34} className="rotulo"><tspan className="marca-sol">●</tspan> Lo que produce un panel</text>
      <motion.path d={`${sol}L${x(23)},${pBase}L${x(0)},${pBase}Z`} className="area-sol"
        style={{ originY: 1, transformBox: "fill-box" }}
        initial={estatico ? false : { scaleY: 0, opacity: 0 }} animate={{ scaleY: 1, opacity: 1 }}
        transition={{ delay: 1.5, duration: 1, ease: SUAVE }} />
      <line x1={izq} x2={W - der} y1={pBase} y2={pBase} className="eje-linea" />
      {refs.map((r) => (
        <motion.g key={r.clase} initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: r.retardo, duration: 0.5 }}>
          <motion.line x1={izq} x2={W - der} y1={yP(r.v)} y2={yP(r.v)} className={r.clase}
            initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: r.retardo, duration: 0.8, ease: SUAVE }} />
          <text x={r.x0} y={yP(r.v) + r.dy} className="rotulo-fuerte con-halo">{r.texto}</text>
        </motion.g>
      ))}
      <motion.path d={precio} className="linea-precio" initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }}
        transition={{ delay: 0.3, duration: 1.6, ease: "easeInOut" }} />

      <text x={izq} y={cTop - 40} className="rotulo"><tspan className="marca-llegar">●</tspan> Carga de la red al llegar</text>
      <text x={izq + segunda} y={cTop - 40} className="rotulo"><tspan className="marca-baratas">●</tspan> En las 8 horas más baratas</text>
      {p.carga_llegar.map((v, h) => (
        <motion.rect key={`l${h}`} x={x(h) - 12} width={24} rx={4} y={cBase - alto(v)} height={Math.max(alto(v), 0.5)} className="barra-llegar"
          initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 3 + h * 0.03, duration: 0.4 }} />
      ))}
      {p.carga_baratas.map((v, h) => {
        const desde = p.carga_llegar[h];
        return (
          <motion.rect key={`b${h}`} x={x(h) - 8} width={16} rx={3} className="barra-baratas"
            initial={estatico ? false : { y: cBase - alto(desde), height: alto(desde) }}
            animate={{ y: cBase - alto(v), height: alto(v) }}
            transition={{ delay: 3.7 + h * 0.04, duration: 1, ease: SUAVE }} />
        );
      })}
      <line x1={izq} x2={W - der} y1={cBase} y2={cBase} className="eje-linea" />
      {[0, 6, 12, 18, 23].map((h) => (
        <text key={h} x={x(h)} y={H - 16} textAnchor="middle" className="rotulo">{h} h</text>
      ))}
    </svg>
  );
}
