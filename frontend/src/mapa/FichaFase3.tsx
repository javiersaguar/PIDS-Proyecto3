// Ficha esquemática de la estación de la fase 3 (T72): marquesina con su módulo, batería y anclajes,
// y el balance hora a hora del día elegido (T54, febrero de 2021), al compás del reloj del mapa.
import { useDatos } from "../datos";
import { num } from "../formato";
import { hora } from "../estaciones/simulacion";

type Balance = {
  hora: { t: string[]; demanda: number[]; solar: number[]; directa: number[]; carga: number[]; descarga: number[]; red: number[]; vertido: number[]; b_fin: number[] };
  bateria: { util_kwh: number; kw: number };
};
type Disenos = {
  ficha: {
    direccion: string; anclajes: number; patinetes: number; modulos: number; modulo: string; kwp: number; inclinacion: number;
    marquesina_m2: number; bateria_nominal_kwh: number; bateria_util_kwh: number; bateria_kw: number; demanda_feb_kwh: number;
    autonomia_ref_pct: number; vertido_ref_kwh: number;
  };
};

const ANCHO = 380;

export function FichaFase3({ fecha, t, irA }: { fecha: string; t: number; irA: (segundos: number) => void }) {
  const balance = useDatos<Balance>("fase3/t54_balance");
  const disenos = useDatos<Disenos>("fase3/t55_disenos");
  if (balance.error || disenos.error) return <p className="mapa-nota">No se pudo cargar la estación de la fase 3.</p>;
  if (!balance.datos || !disenos.datos) return null;
  const h = balance.datos.hora;
  const f = disenos.datos.ficha;
  const util = balance.datos.bateria.util_kwh;
  const inicio = h.t.indexOf(`${fecha}T00:00`);
  if (inicio < 0) return null;
  const dia = Array.from({ length: 24 }, (_, k) => inicio + k);
  const k = Math.min(23, Math.floor(t / 3600));
  const i = inicio + k;
  const bIni = i > 0 ? h.b_fin[i - 1] : 0;
  const fraccion = t / 3600 - k;
  const bateria = bIni + (h.b_fin[i] - bIni) * fraccion;
  const solarDia = dia.reduce((a, j) => a + h.solar[j], 0);
  const demandaDia = dia.reduce((a, j) => a + h.demanda[j], 0);
  const redDia = dia.reduce((a, j) => a + h.red[j], 0);
  const maxSolar = Math.max(...h.solar);

  return (
    <div className="fase3-ficha">
      <div className="fase3-cabecera">
        <span>Estación de la fase 3</span>
        <b>{f.direccion}</b>
      </div>
      <Esquema f={f} util={util} bateria={bateria} sol={maxSolar > 0 ? h.solar[i] / maxSolar : 0} cargando={h.demanda[i] > 0} />
      <dl className="fase3-datos">
        <div><dt>Módulo</dt><dd>{f.modulos} × {num(f.kwp * 1000)} W, {f.inclinacion}°</dd></div>
        <div><dt>Batería</dt><dd>{num(f.bateria_nominal_kwh)} kWh ({num(f.bateria_util_kwh, 1)} útiles, {num(f.bateria_kw)} kW)</dd></div>
        <div><dt>Anclajes</dt><dd>{f.anclajes}, con {f.patinetes} patinetes al empezar el mes</dd></div>
        <div><dt>Ahora ({hora(t)})</dt><dd>batería con {num(bateria, 2)} kWh; sol {num(h.solar[i], 2)} y carga {num(h.demanda[i], 2)} kWh en esta hora</dd></div>
      </dl>
      <Balance24 h={h} dia={dia} util={util} t={t} irA={irA} />
      <p className="mapa-nota">
        Este día: {num(solarDia, 2)} kWh de sol, {num(demandaDia, 2)} kWh cargados en patinetes y {num(redDia, 2)} kWh de la red.
        En febrero, la batería cubre el {num(f.autonomia_ref_pct)} % de las horas sin red (T54–T55). Pulsa una hora para llevar el reloj.
      </p>
    </div>
  );
}

function Esquema({ f, util, bateria, sol, cargando }: { f: Disenos["ficha"]; util: number; bateria: number; sol: number; cargando: boolean }) {
  const suelo = 118;
  const nivel = Math.max(0, Math.min(1, bateria / util));
  const anclajes = Array.from({ length: f.anclajes }, (_, j) => j);
  return (
    <svg className="fase3-esquema" viewBox={`0 0 ${ANCHO} 130`} role="img"
      aria-label={`Esquema: marquesina con ${f.modulos} módulo solar, batería con ${num(bateria, 2)} de ${num(util, 1)} kWh útiles y ${f.anclajes} anclajes.`}>
      {/* Sol: su opacidad sigue a la producción de esta hora. */}
      <circle cx={34} cy={22} r={11} className="fase3-sol" style={{ opacity: 0.15 + 0.85 * sol }} />
      {/* Marquesina y módulo inclinado. */}
      <line x1={70} y1={suelo} x2={70} y2={52} className="fase3-poste" />
      <line x1={250} y1={suelo} x2={250} y2={52} className="fase3-poste" />
      <rect x={60} y={48} width={200} height={5} rx={2} className="fase3-techo" />
      <polygon points="120,47 200,47 190,24 130,24" className="fase3-modulo" style={{ opacity: 0.45 + 0.55 * sol }} />
      <text x={160} y={18} textAnchor="middle" className="fase3-rotulo">{f.modulos} módulo · {num(f.kwp * 1000)} W</text>
      {/* Anclajes: los primeros, con patinete al empezar el mes. */}
      {anclajes.map((j) => {
        const x = 82 + j * 12.8;
        return (
          <g key={j}>
            <rect x={x} y={suelo - 22} width={4} height={22} rx={2} className={j < f.patinetes ? "fase3-anclaje lleno" : "fase3-anclaje"} />
          </g>
        );
      })}
      <text x={160} y={suelo + 11} textAnchor="middle" className="fase3-rotulo">{f.anclajes} anclajes</text>
      {/* Batería. */}
      <rect x={292} y={58} width={48} height={60} rx={5} className="fase3-bateria" />
      <rect x={309} y={53} width={14} height={5} rx={1.5} className="fase3-bateria" />
      <rect x={296} y={62 + 52 * (1 - nivel)} width={40} height={Math.max(0, 52 * nivel)} rx={3} className="fase3-carga" />
      <text x={316} y={48} textAnchor="middle" className="fase3-rotulo">{num(bateria, 2)} kWh</text>
      {/* Flujo hacia los anclajes cuando hay patinetes cargando. */}
      <path d="M 292 100 L 262 100" className={cargando ? "fase3-flujo activo" : "fase3-flujo"} />
      <line x1={50} y1={suelo} x2={360} y2={suelo} className="fase3-suelo" />
    </svg>
  );
}

function Balance24({ h, dia, util, t, irA }: { h: Balance["hora"]; dia: number[]; util: number; t: number; irA: (s: number) => void }) {
  const izq = 26, der = ANCHO - 6, ancho = (der - izq) / 24;
  const alto = 44; // por mitad del gráfico de barras
  const cero = 14 + alto;
  const maxBarra = Math.max(0.05, ...dia.map((j) => Math.max(h.solar[j], h.demanda[j])));
  const escB = (kwh: number) => (kwh / maxBarra) * alto;
  const bTop = cero + alto + 20, bAlto = 34;
  const linea = dia.map((j, k) => `${k ? "L" : "M"} ${izq + (k + 1) * ancho} ${bTop + bAlto * (1 - h.b_fin[j] / util)}`).join(" ");
  const inicioB = dia[0] > 0 ? h.b_fin[dia[0] - 1] : 0;
  const cursor = izq + (t / 86400) * (der - izq);
  return (
    <div className="fase3-balance">
      <div className="fase3-leyenda">
        <span><i className="m-sol" />Sol (kWh por hora)</span>
        <span><i className="m-demanda" />Carga de patinetes</span>
        <span><i className="m-bateria" />Batería (de {num(util, 1)} kWh útiles)</span>
      </div>
      <svg viewBox={`0 0 ${ANCHO} ${bTop + bAlto + 16}`} role="img"
        aria-label="Balance por horas del día: producción solar hacia arriba, carga de patinetes hacia abajo y nivel de la batería debajo.">
        <text x={izq - 4} y={14 + 4} textAnchor="end" className="fase3-eje">{num(maxBarra, 2)}</text>
        <text x={izq - 4} y={cero + alto} textAnchor="end" className="fase3-eje">{num(maxBarra, 2)}</text>
        <line x1={izq} x2={der} y1={cero} y2={cero} className="fase3-base" />
        {dia.map((j, k) => {
          const x = izq + k * ancho;
          return (
            <g key={k} className="fase3-hora" onClick={() => irA(k * 3600)}>
              <title>{`${String(k).padStart(2, "0")}:00 · sol ${num(h.solar[j], 3)} kWh · carga ${num(h.demanda[j], 3)} kWh · batería ${num(h.b_fin[j], 2)} kWh`}</title>
              <rect x={x} y={14} width={ancho} height={bTop + bAlto - 14} className="fase3-zona" />
              {h.solar[j] > 0 && <rect x={x + 1} y={cero - escB(h.solar[j]) - 1} width={ancho - 2} height={escB(h.solar[j])} rx={2} className="fase3-b-sol" />}
              {h.demanda[j] > 0 && <rect x={x + 1} y={cero + 1} width={ancho - 2} height={escB(h.demanda[j])} rx={2} className="fase3-b-demanda" />}
            </g>
          );
        })}
        <line x1={izq} x2={der} y1={bTop + bAlto} y2={bTop + bAlto} className="fase3-base" />
        <path d={`M ${izq} ${bTop + bAlto * (1 - inicioB / util)} ${linea.replace(/^M/, "L")}`} className="fase3-linea" />
        <text x={izq - 4} y={bTop + 4} textAnchor="end" className="fase3-eje">{num(util, 1)}</text>
        <text x={izq - 4} y={bTop + bAlto} textAnchor="end" className="fase3-eje">0</text>
        {[0, 6, 12, 18, 24].map((x) => (
          <text key={x} x={izq + x * ancho} y={bTop + bAlto + 12} textAnchor="middle" className="fase3-eje">{x === 24 ? "24 h" : `${x}`}</text>
        ))}
        <line x1={cursor} x2={cursor} y1={10} y2={bTop + bAlto} className="fase3-cursor" />
      </svg>
    </div>
  );
}
