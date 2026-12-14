// La cuenta de vender el sol, partida a partida. Lo que entra sale en verde y lo que se paga en rojo,
// a la vez en la lista y en una cascada de barras, y al final queda el balance. Mientras la lámina
// está en pantalla la cuenta se rehace sola cada pocos segundos, para que se pueda señalar cada
// partida cuando se habla de ella. Al imprimir y con «reducir movimiento» se pinta el final.
import { useEffect, useState } from "react";
import { motion } from "motion/react";
import { Contador, SUAVE, useEstatico } from "./animacion";
import { num } from "./tipos";

type Partida = { nombre: string; detalle: string; eur: number };

// Momento en que entra cada partida y el balance, y cada cuánto se repite la cuenta (s).
const ENTRADAS = [0.6, 1.9, 3.2];
const BALANCE = 4.6;
const CICLO = 13;

export function CuentaSol({ partidas, balance, detalleBalance }: { partidas: Partida[]; balance: number; detalleBalance: string }) {
  const estatico = useEstatico();
  const [vuelta, setVuelta] = useState(0);
  useEffect(() => {
    if (estatico) return;
    const t = setInterval(() => setVuelta((n) => n + 1), CICLO * 1000);
    return () => clearInterval(t);
  }, [estatico]);
  // Al acabar cada vuelta la cuenta se desvanece y vuelve a empezar; la primera entra directamente.
  return (
    <motion.div key={vuelta} className="cuenta"
      initial={estatico || vuelta === 0 ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.4 }}>
      <Lista partidas={partidas} balance={balance} detalleBalance={detalleBalance} />
      <Cascada partidas={partidas} balance={balance} />
    </motion.div>
  );
}

const signo = (eur: number) => (eur >= 0 ? `+${num(eur)} €` : `${num(eur)} €`);

function Lista({ partidas, balance, detalleBalance }: { partidas: Partida[]; balance: number; detalleBalance: string }) {
  const estatico = useEstatico();
  const entra = (retardo: number) => estatico
    ? { initial: false as const }
    : { initial: { opacity: 0, x: -60, clipPath: "inset(0 100% 0 0)" }, animate: { opacity: 1, x: 0, clipPath: "inset(0 0% 0 0)" },
        transition: { delay: retardo, duration: 0.8, ease: SUAVE } };
  return (
    <div className="cuenta-lista">
      {partidas.map((p, i) => (
        <motion.div key={p.nombre} className={`cuenta-fila ${p.eur >= 0 ? "suma" : "resta"}`} {...entra(ENTRADAS[i])}>
          <div>
            <div className="cuenta-nombre">{p.nombre}</div>
            <div className="cuenta-detalle">{p.detalle}</div>
          </div>
          <div className="cuenta-eur"><Contador texto={signo(p.eur)} retardo={ENTRADAS[i] + 0.15} duracion={1} /></div>
        </motion.div>
      ))}
      <motion.div className="cuenta-raya" style={{ originX: 0 }}
        initial={estatico ? false : { scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ delay: BALANCE - 0.3, duration: 0.6, ease: SUAVE }} />
      <motion.div className="cuenta-fila total" {...entra(BALANCE)}>
        <div>
          <div className="cuenta-nombre">Balance al año</div>
          <div className="cuenta-detalle">{detalleBalance}</div>
        </div>
        <div className="cuenta-eur"><Contador texto={`${num(balance)} €`} retardo={BALANCE + 0.15} duracion={1.3} /></div>
      </motion.div>
    </div>
  );
}

// Cascada: cada partida es una barra que arranca donde acabó la anterior; las que suman crecen hacia
// arriba y la que resta cae desde lo alto. La última barra es el balance, desde cero.
function Cascada({ partidas, balance }: { partidas: Partida[]; balance: number }) {
  const estatico = useEstatico();
  const W = 860, H = 560, base = 470, techo = 70, ancho = 150, paso = 200, x0 = 60;
  const tramos = partidas.reduce<{ desde: number; hasta: number; eur: number }[]>((acc, p) => {
    const desde = acc.length ? acc[acc.length - 1].hasta : 0;
    return [...acc, { desde, hasta: desde + p.eur, eur: p.eur }];
  }, []);
  const maximo = Math.max(...tramos.map((t) => t.hasta));
  const y = (eur: number) => base - (eur / maximo) * (base - techo);
  const barras = [
    ...tramos.map((t, i) => ({ ...t, clase: t.eur >= 0 ? "suma" : "resta", retardo: ENTRADAS[i], rotulo: ["Venta", "Luz ahorrada", "Paneles"][i] })),
    { desde: 0, hasta: balance, eur: balance, clase: "total", retardo: BALANCE, rotulo: "Balance" },
  ];
  return (
    <svg className="cuenta-cascada" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`Cascada: ${partidas.map((p) => `${p.nombre} ${signo(p.eur)}`).join(", ")}; balance ${num(balance)} € al año.`}>
      <line x1={x0 - 30} x2={W - 10} y1={base} y2={base} className="eje-linea" />
      {barras.map((b, i) => {
        const x = x0 + i * paso;
        const arriba = y(Math.max(b.desde, b.hasta)), abajo = y(Math.min(b.desde, b.hasta));
        // La que resta cae desde arriba; las demás crecen desde abajo.
        const origen = b.eur < 0 ? 0 : 1;
        const etiquetaY = b.eur < 0 ? abajo + 40 : arriba - 16;
        const siguiente = barras[i + 1];
        return (
          <g key={b.rotulo}>
            <motion.rect x={x} width={ancho} y={arriba} height={Math.max(abajo - arriba, 2)} rx={4} className={`barra-${b.clase}`}
              style={{ originY: origen, transformBox: "fill-box" }}
              initial={estatico ? false : { scaleY: 0 }} animate={{ scaleY: 1 }}
              transition={{ delay: b.retardo, duration: 0.9, ease: SUAVE }} />
            <motion.text x={x + ancho / 2} y={etiquetaY} textAnchor="middle" className={`cuenta-valor ${b.clase}`}
              initial={estatico ? false : { opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
              transition={{ delay: b.retardo + 0.5, duration: 0.5, ease: SUAVE }}>
              {b.clase === "total" ? `${num(b.eur)} €` : signo(b.eur)}
            </motion.text>
            <motion.text x={x + ancho / 2} y={base + 40} textAnchor="middle" className="rotulo"
              initial={estatico ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: b.retardo, duration: 0.4 }}>
              {b.rotulo}
            </motion.text>
            {siguiente && siguiente.clase !== "total" && (
              <motion.line x1={x + ancho} x2={x + paso} y1={y(b.hasta)} y2={y(b.hasta)} className="cuenta-enlace"
                initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }}
                transition={{ delay: siguiente.retardo - 0.3, duration: 0.3 }} />
            )}
            {siguiente && siguiente.clase === "total" && (
              <motion.line x1={x + ancho} x2={x + paso + ancho} y1={y(b.hasta)} y2={y(b.hasta)} className="cuenta-enlace"
                initial={estatico ? false : { pathLength: 0 }} animate={{ pathLength: 1 }}
                transition={{ delay: siguiente.retardo - 0.3, duration: 0.5 }} />
            )}
          </g>
        );
      })}
    </svg>
  );
}
