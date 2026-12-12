// Ilustraciones del telón de capítulo: un monumento de Roma por capítulo y un patinete que llega
// rodando en el sentido de la navegación y se queda aparcado a su lado.
import { useId } from "react";
import { motion } from "motion/react";
import { SUAVE, azar, type Sentido } from "./animacion";

// Tonos de piedra sobre el rojo del telón.
const C = { luz: "#fff4e6", piedra: "#f5dcc2", medio: "#e9c3a0", sombra: "#c99474", hueco: "#5c180d", oscuro: "#3a120a", agua: "#bfe2dc" };
const SUELO = 500;

// Vano con arco de medio punto: de x a x + w, del suelo (abajo) a la clave (arriba).
const arco = (x: number, abajo: number, w: number, arriba: number) =>
  `M${x},${abajo} V${arriba + w / 2} A${w / 2},${w / 2} 0 0 1 ${x + w},${arriba + w / 2} V${abajo} Z`;

// Estatua de pie sobre su peana, con la base en (x, y).
function Estatua({ x, y, h, alas = false }: { x: number; y: number; h: number; alas?: boolean }) {
  const s = h / 40;
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} fill={C.luz} stroke={C.sombra} strokeWidth={0.8 / s}>
      {alas && <path d="M-2,-30 Q-14,-36 -15,-48 Q-6,-42 1,-33 Z M2,-30 Q14,-36 15,-48 Q6,-42 -1,-33 Z" />}
      <path d="M-4.2,-32 Q0,-33.5 4.2,-32 L5.5,-10 L6.5,-6 H-6.5 L-5.5,-10 Z M4,-30 L8.5,-20 L6.8,-19 L3,-27 Z" />
      <circle cx={0} cy={-36} r={3.6} />
      <rect x={-7} y={-6} width={14} height={6} />
    </g>
  );
}

// Degradado horizontal que da volumen a un cilindro (el Coliseo, el Panteón, el castillo).
function Curva({ id, x0, x1 }: { id: string; x0: number; x1: number }) {
  return (
    <linearGradient id={id} x1={x0} x2={x1} y1="0" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0" stopColor={C.sombra} />
      <stop offset="0.28" stopColor={C.piedra} />
      <stop offset="0.55" stopColor={C.luz} />
      <stop offset="0.8" stopColor={C.piedra} />
      <stop offset="1" stopColor={C.sombra} />
    </linearGradient>
  );
}

function Coliseo({ id }: { id: string }) {
  const X0 = 250, bw = 700 / 9;
  const pisos = [[500, 412], [412, 324], [324, 236]];
  const roto = "M250,500 V352 L282,346 L290,306 L336,298 L346,262 L398,254 L408,218 L456,210 L466,164 H950 V500 Z";
  const interior = "M250,500 V392 L296,384 L304,344 L374,336 L382,300 L436,292 L444,258 L520,252 V500 Z";
  return (
    <g>
      <defs>
        <clipPath id={`${id}-roto`}><path d={roto} /></clipPath>
        <clipPath id={`${id}-int`}><path d={interior} /></clipPath>
        <Curva id={`${id}-curva`} x0={250} x1={950} />
      </defs>
      {/* El anillo interior asoma por donde se cayó el exterior. */}
      <g clipPath={`url(#${id}-int)`}>
        <rect x={250} y={250} width={280} height={250} fill={C.medio} />
        {[[500, 430], [430, 362], [362, 296]].flatMap(([ab, ar], p) =>
          Array.from({ length: 6 }, (_, k) => <path key={`${p}-${k}`} d={arco(258 + k * 44, ab - 4, 26, ar + 8)} fill={C.hueco} opacity={0.75} />))}
      </g>
      <g clipPath={`url(#${id}-roto)`}>
        <rect x={250} y={160} width={700} height={340} fill={`url(#${id}-curva)`} />
        {pisos.flatMap(([ab, ar], p) => Array.from({ length: 9 }, (_, k) => {
          const w = 46, x = X0 + k * bw + (bw - w) / 2;
          return (
            <g key={`${p}-${k}`}>
              <path d={arco(x, ab - 2, w, ar + 16)} fill={C.hueco} />
              <path d={arco(x + w * 0.58, ab - 2, w * 0.42, ar + 22)} fill={C.oscuro} opacity={0.55} />
            </g>
          );
        }))}
        {pisos.flatMap(([ab, ar], p) => Array.from({ length: 8 }, (_, k) => {
          const x = X0 + (k + 1) * bw;
          return (
            <g key={`c${p}-${k}`}>
              <rect x={x - 5} y={ar + 6} width={10} height={ab - ar - 8} fill={C.luz} opacity={0.85} />
              <rect x={x - 8} y={ar + 5} width={16} height={6} fill={C.luz} />
            </g>
          );
        }))}
        {[412, 324, 236].map((y) => (
          <g key={y}>
            <rect x={250} y={y - 5} width={700} height={9} fill={C.luz} />
            <rect x={250} y={y + 4} width={700} height={3} fill={C.sombra} opacity={0.7} />
          </g>
        ))}
        <rect x={250} y={164} width={700} height={8} fill={C.luz} />
        {Array.from({ length: 27 }, (_, j) => <rect key={`m${j}`} x={254 + j * 26.5} y={175} width={6} height={6} fill={C.sombra} />)}
        {Array.from({ length: 9 }, (_, k) => k % 2 === 1 && <rect key={`v${k}`} x={X0 + k * bw + bw / 2 - 12} y={190} width={24} height={26} fill={C.hueco} />)}
        {Array.from({ length: 40 }, (_, i) => (
          <ellipse key={`h${i}`} cx={260 + azar(i + 31) * 680} cy={176 + azar(i + 61) * 320} rx={1.6 + azar(i) * 1.6} ry={1.3} fill={C.sombra} opacity={0.7} />
        ))}
      </g>
    </g>
  );
}

function Trevi() {
  const pilastras = [224, 278, 332, 386, 440];
  const ventanas = [256, 310, 364, 418];
  return (
    <g>
      {/* Palazzo Poli, con la fuente adosada en el centro. */}
      <rect x={220} y={188} width={760} height={262} fill={C.piedra} />
      <rect x={220} y={152} width={760} height={36} fill={C.medio} />
      {Array.from({ length: 75 }, (_, j) => <rect key={j} x={225 + j * 10} y={160} width={4} height={20} fill={C.sombra} opacity={0.45} />)}
      <rect x={214} y={184} width={772} height={8} fill={C.luz} />
      <rect x={214} y={192} width={772} height={3} fill={C.sombra} opacity={0.7} />
      {[...pilastras, ...pilastras.map((x) => 1190 - x)].map((x) => <rect key={x} x={x} y={195} width={10} height={255} fill={C.medio} />)}
      {[...ventanas, ...ventanas.map((x) => 1200 - x)].map((x) => (
        <g key={x}>
          <path d={`M${x - 15},${210} L${x},${200} L${x + 15},${210} Z`} fill={C.luz} />
          <rect x={x - 11} y={212} width={22} height={36} fill={C.hueco} />
          <rect x={x - 11} y={292} width={22} height={36} fill={C.hueco} />
          <rect x={x - 13} y={288} width={26} height={4} fill={C.luz} />
          <rect x={x - 10} y={372} width={20} height={30} fill={C.hueco} />
        </g>
      ))}
      {/* Cuerpo central: arco triunfal con cuatro columnas, ático y escudo. */}
      <rect x={476} y={118} width={248} height={332} fill={C.luz} />
      <rect x={486} y={78} width={228} height={42} fill={C.piedra} />
      <rect x={540} y={86} width={120} height={24} fill={C.medio} />
      <path d="M552,94 H648 M560,102 H640" stroke={C.sombra} strokeWidth={2} />
      <path d="M572,80 Q574,54 600,42 Q626,54 628,80 Z" fill={C.piedra} stroke={C.sombra} strokeWidth={1.2} />
      <path d="M588,46 L592,34 L600,40 L608,34 L612,46 Z" fill={C.luz} stroke={C.sombra} strokeWidth={1} />
      <rect x={470} y={138} width={260} height={8} fill={C.piedra} />
      {[506, 662].map((x) => <rect key={x} x={x} y={196} width={32} height={40} fill={C.medio} />)}
      {[512, 668].map((x) => <path key={x} d={arco(x, 400, 20, 290)} fill={C.hueco} />)}
      <Estatua x={522} y={398} h={56} />
      <Estatua x={678} y={398} h={56} />
      {[490, 538, 646, 694].map((x) => (
        <g key={x}>
          <rect x={x} y={150} width={16} height={276} fill={C.piedra} />
          <rect x={x + 3} y={150} width={4} height={276} fill={C.luz} />
          <rect x={x - 4} y={146} width={24} height={10} fill={C.luz} />
          <rect x={x - 3} y={424} width={22} height={8} fill={C.luz} />
        </g>
      ))}
      {[498, 546, 654, 702].map((x) => <Estatua key={x} x={x} y={118} h={34} />)}
      <path d={arco(562, 432, 76, 226)} fill={C.hueco} />
      <path d="M570,268 A30,30 0 0 1 630,268" fill="none" stroke={C.oscuro} strokeWidth={3} />
      {/* Océano sobre su carro de concha. */}
      <g fill={C.luz}>
        <circle cx={600} cy={300} r={9} />
        <path d="M588,312 Q600,306 612,312 L618,360 L608,372 V410 H592 V372 L582,360 Z" />
        <path d="M612,318 L632,296 L636,300 L616,326 Z" />
        <ellipse cx={600} cy={420} rx={32} ry={10} />
      </g>
      {/* Escollera, tritones y caballos. */}
      <path d="M330,470 C340,440 380,436 400,446 C420,420 460,424 476,438 C500,414 540,420 560,432 C580,416 620,416 640,432 C660,420 700,414 724,438 C740,424 780,420 800,446 C820,436 860,440 870,470 Z" fill={C.medio} />
      {[[392, 446], [452, 436], [512, 430], [688, 430], [748, 436], [808, 446]].map(([x, y]) => <ellipse key={x} cx={x} cy={y} rx={16} ry={6} fill={C.luz} opacity={0.8} />)}
      <path d="M446,452 Q452,420 474,412 Q490,410 492,422 Q480,426 478,440 Z" fill={C.luz} />
      <path d="M754,452 Q748,420 726,412 Q710,410 708,422 Q720,426 722,440 Z" fill={C.luz} />
      {/* Pila con el agua cayendo y ondas que se abren. */}
      <rect x={290} y={466} width={620} height={34} fill={C.agua} />
      <rect x={284} y={462} width={632} height={7} rx={3} fill={C.luz} />
      <rect x={284} y={496} width={632} height={6} rx={3} fill={C.luz} />
      {[528, 556, 584, 600, 616, 644, 672].map((x, i) => (
        <path key={x} d={`M${x},${i === 3 ? 430 : 440} V466`} stroke="#effaf7" strokeWidth={i === 3 ? 6 : 3} strokeDasharray="6 5" className="corriente" />
      ))}
      {[0, 0.45, 0.9].map((d) => (
        <motion.ellipse key={d} cx={600} cy={482} fill="none" stroke="#effaf7" strokeWidth={2}
          initial={{ rx: 18, ry: 4, opacity: 0.9 }} animate={{ rx: 150, ry: 12, opacity: 0 }}
          transition={{ duration: 1.35, delay: d, repeat: Infinity, ease: "easeOut" }} />
      ))}
    </g>
  );
}

function Panteon({ id }: { id: string }) {
  const columnas = Array.from({ length: 8 }, (_, k) => 392 + k * (416 / 7));
  return (
    <g>
      <defs><Curva id={`${id}-curva`} x0={300} x1={900} /></defs>
      {/* Cúpula con sus anillos escalonados y la rotonda. */}
      <path d="M318,252 C328,168 440,140 600,140 C760,140 872,168 882,252 Z" fill={C.piedra} />
      {[0, 1, 2].map((i) => <path key={i} d={`M${334 + i * 22},${246 - i * 13} H${866 - i * 22}`} stroke={C.medio} strokeWidth={7} />)}
      <rect x={576} y={136} width={48} height={7} rx={2} fill={C.medio} />
      <rect x={300} y={250} width={600} height={250} fill={`url(#${id}-curva)`} />
      {[332, 414].map((y) => <rect key={y} x={300} y={y} width={600} height={5} fill={C.sombra} opacity={0.6} />)}
      {/* Cuerpo intermedio con su frontón fantasma, como en el edificio real. */}
      <rect x={380} y={198} width={440} height={70} fill={C.medio} />
      <path d="M380,200 L600,152 L820,200 Z" fill={C.sombra} opacity={0.55} />
      {/* Pórtico: frontón, arquitrabe con la inscripción y ocho columnas. */}
      <path d="M356,258 L600,186 L844,258 Z" fill={C.luz} />
      <path d="M386,251 L600,199 L814,251 Z" fill={C.medio} />
      <rect x={352} y={254} width={496} height={10} fill={C.luz} />
      <rect x={366} y={264} width={468} height={30} fill={C.piedra} />
      <text x={600} y={285} textAnchor="middle" fontSize={17} letterSpacing={2.5} fill={C.hueco} fontFamily="var(--titulos)">M·AGRIPPA·L·F·COS·TERTIVM·FECIT</text>
      <rect x={376} y={294} width={448} height={196} fill={C.hueco} opacity={0.88} />
      <rect x={566} y={354} width={68} height={136} fill={C.oscuro} />
      {columnas.map((x) => <rect key={`f${x}`} x={x - 6} y={300} width={12} height={190} fill={C.sombra} opacity={0.3} />)}
      {columnas.map((x) => (
        <g key={x}>
          <rect x={x - 13} y={304} width={26} height={180} fill={C.piedra} />
          <rect x={x - 9} y={304} width={7} height={180} fill={C.luz} />
          <rect x={x - 19} y={294} width={38} height={12} fill={C.luz} />
          <circle cx={x - 15} cy={300} r={3} fill={C.medio} />
          <circle cx={x + 15} cy={300} r={3} fill={C.medio} />
          <rect x={x - 17} y={482} width={34} height={8} fill={C.luz} />
        </g>
      ))}
      <rect x={350} y={490} width={500} height={5} fill={C.luz} />
      <rect x={340} y={495} width={520} height={5} fill={C.medio} />
    </g>
  );
}

function SanPedro() {
  const columnas = [290, 372, 454, 528, 672, 746, 828, 910];
  const vanos = [331, 413, 491, 709, 787, 869];
  return (
    <g>
      {/* Cúpula de Miguel Ángel: tambor con columnas pareadas, nervios, linterna y cruz. */}
      <rect x={478} y={150} width={244} height={100} fill={C.piedra} />
      <rect x={472} y={144} width={256} height={9} fill={C.luz} />
      {Array.from({ length: 8 }, (_, j) => (
        <g key={j}>
          <rect x={486 + j * 30} y={156} width={4} height={90} fill={C.luz} />
          <rect x={492 + j * 30} y={156} width={4} height={90} fill={C.luz} />
          {j < 7 && <rect x={502 + j * 30} y={180} width={11} height={30} rx={5} fill={C.hueco} />}
        </g>
      ))}
      <path d="M486,146 C486,88 540,46 600,40 C660,46 714,88 714,146 Z" fill={C.medio} />
      {[-3, -2, -1, 0, 1, 2, 3].map((r) => (
        <path key={r} d={`M${600 + r * 33},146 Q${600 + r * 27},72 ${600 + r * 3},42`} fill="none" stroke={C.luz} strokeWidth={2.4} opacity={0.8} />
      ))}
      <rect x={586} y={12} width={28} height={30} fill={C.luz} />
      {[590, 598, 606].map((x) => <rect key={x} x={x} y={18} width={3} height={22} fill={C.sombra} />)}
      <path d="M582,14 Q600,-2 618,14 Z" fill={C.medio} />
      <circle cx={600} cy={-4} r={4} fill={C.luz} />
      <path d="M600,-8 V-30 M592,-22 H608" stroke={C.luz} strokeWidth={4} strokeLinecap="round" />
      {/* Cúpulas menores. */}
      {[338, 862].map((cx) => (
        <g key={cx}>
          <rect x={cx - 24} y={226} width={48} height={34} fill={C.piedra} />
          <path d={`M${cx - 26},228 C${cx - 26},204 ${cx - 10},194 ${cx},192 C${cx + 10},194 ${cx + 26},204 ${cx + 26},228 Z`} fill={C.medio} />
          <rect x={cx - 4} y={180} width={8} height={14} fill={C.luz} />
        </g>
      ))}
      {/* Fachada de Maderno: ático, estatuas, frontón central y la logia de las bendiciones. */}
      <rect x={256} y={262} width={688} height={238} fill={C.piedra} />
      <rect x={256} y={262} width={688} height={30} fill={C.medio} />
      {Array.from({ length: 17 }, (_, j) => <rect key={j} x={286 + j * 38} y={272} width={14} height={12} fill={C.hueco} opacity={0.7} />)}
      <rect x={250} y={258} width={700} height={7} fill={C.luz} />
      <rect x={250} y={292} width={700} height={8} fill={C.luz} />
      {Array.from({ length: 13 }, (_, j) => <Estatua key={j} x={300 + j * 50} y={258} h={30} />)}
      {[252, 900].map((x) => (
        <g key={x}>
          <rect x={x} y={222} width={48} height={40} fill={C.piedra} />
          <circle cx={x + 24} cy={242} r={11} fill={C.luz} stroke={C.sombra} strokeWidth={2} />
          <path d={`M${x + 24},242 V235 M${x + 24},242 H${x + 30}`} stroke={C.hueco} strokeWidth={2} />
        </g>
      ))}
      <path d="M526,318 L600,294 L674,318 Z" fill={C.luz} />
      {columnas.map((x) => (
        <g key={x}>
          <rect x={x - 11} y={318} width={22} height={174} fill={C.luz} />
          <rect x={x - 15} y={312} width={30} height={10} fill={C.luz} />
          <rect x={x + 4} y={322} width={4} height={170} fill={C.sombra} opacity={0.35} />
        </g>
      ))}
      <path d={arco(570, 384, 60, 326)} fill={C.hueco} />
      <rect x={562} y={380} width={76} height={8} fill={C.luz} />
      <path d={arco(574, 492, 52, 410)} fill={C.hueco} />
      {vanos.map((x) => (
        <g key={x}>
          <path d={`M${x - 20},${334} L${x},${324} L${x + 20},${334} Z`} fill={C.luz} />
          <rect x={x - 16} y={336} width={32} height={42} fill={C.hueco} />
          <path d={arco(x - 18, 492, 36, 414)} fill={C.hueco} />
        </g>
      ))}
      <rect x={240} y={492} width={720} height={4} fill={C.luz} />
      <rect x={226} y={496} width={748} height={4} fill={C.medio} />
    </g>
  );
}

function Castillo({ id }: { id: string }) {
  const angeles = [236, 316, 396, 476, 724, 804, 884, 964];
  return (
    <g>
      <defs><Curva id={`${id}-curva`} x0={380} x1={820} /></defs>
      {/* Bastiones, tambor de Adriano, estancias papales y el ángel de bronce. */}
      <rect x={300} y={330} width={600} height={120} fill={C.medio} />
      {[292, 848].map((x) => (
        <g key={x}>
          <rect x={x} y={318} width={60} height={132} fill={C.piedra} />
          {[0, 1, 2, 3].map((j) => <rect key={j} x={x + 2 + j * 16} y={308} width={9} height={11} fill={C.piedra} />)}
        </g>
      ))}
      <rect x={380} y={196} width={440} height={150} fill={`url(#${id}-curva)`} />
      {Array.from({ length: 28 }, (_, j) => <rect key={j} x={382 + j * 15.8} y={186} width={9} height={11} fill={C.piedra} />)}
      <rect x={380} y={226} width={440} height={4} fill={C.sombra} opacity={0.5} />
      {Array.from({ length: 8 }, (_, j) => <rect key={j} x={412 + j * 52} y={262} width={11} height={18} fill={C.hueco} />)}
      <rect x={476} y={120} width={248} height={78} fill={C.piedra} />
      <rect x={470} y={114} width={260} height={8} fill={C.luz} />
      {[0, 1].flatMap((f) => Array.from({ length: 7 }, (_, j) => <rect key={`${f}-${j}`} x={492 + j * 32} y={134 + f * 30} width={12} height={18} fill={C.hueco} />))}
      {[650, 674, 698].map((x) => <path key={x} d={arco(x, 196, 18, 172)} fill={C.oscuro} />)}
      <rect x={560} y={98} width={80} height={18} fill={C.medio} />
      <rect x={590} y={82} width={20} height={16} fill={C.luz} />
      <g fill={C.luz} stroke={C.sombra} strokeWidth={1}>
        <path d="M597,60 Q570,46 562,18 Q584,30 600,50 Z M603,60 Q630,46 638,18 Q616,30 600,50 Z" />
        <path d="M594,82 L596,54 Q600,50 604,54 L606,82 Z" />
        <circle cx={600} cy={46} r={6} />
        <path d="M604,60 L618,48 L620,50 L607,64 Z" />
      </g>
      {/* Puente de Sant'Angelo con sus ángeles, sobre el Tíber. */}
      <rect x={200} y={470} width={800} height={40} fill={C.agua} />
      {[480, 491, 502].map((y, i) => (
        <path key={y} d={`M${210 + i * 14},${y} H${990 - i * 10}`} stroke="#effaf7" strokeWidth={2} strokeDasharray="18 14" className="corriente" opacity={0.8} />
      ))}
      <rect x={170} y={436} width={860} height={34} fill={C.medio} />
      {[234, 530, 826].map((x) => <path key={x} d={`M${x},470 A70,28 0 0 1 ${x + 140},470 Z`} fill={C.hueco} opacity={0.8} />)}
      <rect x={170} y={420} width={860} height={18} fill={C.piedra} />
      <rect x={166} y={408} width={868} height={13} fill={C.luz} />
      {angeles.map((x) => <Estatua key={x} x={x} y={408} h={34} alas />)}
      {[190, 1002].map((x) => <rect key={x} x={x} y={470} width={8} height={40} fill={C.luz} />)}
    </g>
  );
}

function Arco() {
  const columnas = [372, 496, 704, 828];
  return (
    <g>
      <rect x={340} y={160} width={520} height={92} fill={C.medio} />
      <rect x={334} y={154} width={532} height={9} fill={C.luz} />
      <rect x={362} y={172} width={92} height={64} fill={C.sombra} opacity={0.45} />
      <rect x={746} y={172} width={92} height={64} fill={C.sombra} opacity={0.45} />
      <rect x={470} y={170} width={260} height={68} fill={C.piedra} stroke={C.sombra} strokeWidth={1.5} />
      <g fontSize={11.5} fill={C.hueco} textAnchor="middle" fontFamily="var(--titulos)" letterSpacing={1}>
        <text x={600} y={190}>IMP·CAES·FL·CONSTANTINO·MAXIMO</text>
        <text x={600} y={208}>P·F·AVGVSTO·S·P·Q·R</text>
        <text x={600} y={226}>QVOD·INSTINCTV·DIVINITATIS</text>
      </g>
      <rect x={330} y={250} width={540} height={250} fill={C.piedra} />
      <rect x={326} y={244} width={548} height={10} fill={C.luz} />
      {[340, 690].map((x) => <rect key={x} x={x} y={350} width={170} height={14} fill={C.medio} />)}
      {[404, 448, 752, 796].map((x) => <circle key={x} cx={x} cy={318} r={19} fill={C.medio} stroke={C.sombra} strokeWidth={1.5} />)}
      <path d={arco(398, 500, 56, 374)} fill={C.hueco} />
      <path d={arco(746, 500, 56, 374)} fill={C.hueco} />
      <path d={arco(545, 500, 110, 286)} fill={C.hueco} />
      <path d="M553,341 A47,47 0 0 1 647,341" fill="none" stroke={C.oscuro} strokeWidth={4} />
      <rect x={592} y={278} width={16} height={18} fill={C.luz} />
      {columnas.map((x) => (
        <g key={x}>
          <rect x={x - 20} y={238} width={40} height={18} fill={C.luz} />
          <rect x={x - 11} y={270} width={22} height={160} fill={C.luz} />
          {[-5, 0, 5].map((d) => <rect key={d} x={x + d - 0.8} y={272} width={1.6} height={156} fill={C.sombra} opacity={0.45} />)}
          <rect x={x - 16} y={258} width={32} height={14} fill={C.luz} />
          <rect x={x - 20} y={430} width={40} height={70} fill={C.luz} />
          <rect x={x - 14} y={442} width={28} height={46} fill={C.sombra} opacity={0.35} />
          <Estatua x={x} y={240} h={78} />
        </g>
      ))}
    </g>
  );
}

const MONUMENTOS = [
  { nombre: "Coliseo", Dibujo: Coliseo },
  { nombre: "Fontana de Trevi", Dibujo: Trevi },
  { nombre: "Panteón", Dibujo: Panteon },
  { nombre: "San Pedro", Dibujo: SanPedro },
  { nombre: "Castillo de Sant'Angelo", Dibujo: Castillo },
  { nombre: "Arco de Constantino", Dibujo: Arco },
];
export const nombreMonumento = (n: number) => MONUMENTOS[(n - 1) % MONUMENTOS.length].nombre;

// Patinete de lado, mirando a la derecha, con las ruedas apoyadas en y = 0.
function Patinete({ id, giro, duracion, retardo }: { id: string; giro: number; duracion: number; retardo: number }) {
  const rueda = (cx: number) => (
    <g transform={`translate(${cx} -22)`}>
      <circle r={22} fill={C.oscuro} />
      <motion.g initial={{ rotate: 0 }} animate={{ rotate: giro }} transition={{ duration: duracion, delay: retardo, ease: [0.16, 1, 0.3, 1] }}>
        <circle r={14} fill="none" stroke={C.luz} strokeWidth={3} />
        {[0, 72, 144, 216, 288].map((a) => <path key={a} d="M0,0 L0,-13" stroke={C.luz} strokeWidth={2} transform={`rotate(${a})`} />)}
      </motion.g>
      <circle r={4} fill={C.luz} />
    </g>
  );
  return (
    <g>
      <ellipse cx={0} cy={3} rx={112} ry={7} fill={C.oscuro} opacity={0.25} />
      <motion.path d="M58,-126 L360,-62 L360,6 L58,-112 Z" fill={`url(#${id}-haz)`}
        initial={{ opacity: 0.9 }} animate={{ opacity: [0.9, 0.9, 0] }} transition={{ duration: duracion + 0.2, delay: retardo, times: [0, 0.75, 1] }} />
      <motion.path d="M-20,-36 L-36,0" stroke={C.luz} strokeWidth={4} strokeLinecap="round" style={{ originX: 0, originY: 0 }}
        initial={{ rotate: -62 }} animate={{ rotate: 0 }} transition={{ delay: retardo + duracion - 0.15, duration: 0.3, ease: SUAVE }} />
      {rueda(-72)}
      {rueda(70)}
      <path d="M-100,-24 A30,30 0 0 1 -48,-46" fill="none" stroke={C.luz} strokeWidth={6} strokeLinecap="round" />
      <rect x={-96} y={-46} width={136} height={13} rx={6} fill={C.luz} />
      <rect x={-90} y={-50} width={120} height={5} rx={2.5} fill={C.oscuro} />
      <path d="M32,-42 L58,-54 L70,-22" fill="none" stroke={C.luz} strokeWidth={8} strokeLinejoin="round" strokeLinecap="round" />
      <path d="M62,-58 L40,-214" stroke={C.luz} strokeWidth={10} strokeLinecap="round" />
      <path d="M57,-92 L53,-120" stroke="#ffcf6b" strokeWidth={10.5} />
      <rect x={36} y={-210} width={16} height={9} rx={2} fill="#9fe0d6" transform="rotate(-8 44 -206)" />
      <path d="M20,-216 H68" stroke={C.luz} strokeWidth={7} strokeLinecap="round" />
      <path d="M16,-216 H28 M60,-216 H72" stroke={C.oscuro} strokeWidth={9} strokeLinecap="round" />
      <circle cx={56} cy={-120} r={7} fill="#fff2b8" />
      <circle cx={56} cy={-120} r={14} fill="#fff2b8" opacity={0.3} />
      <rect x={-101} y={-44} width={6} height={8} rx={1.5} fill="#ff5a4a" />
    </g>
  );
}

// Monumento del capítulo n con su patinete. Dura lo que el telón está cerrado (≈2,1 s).
// El monumento se dibuja primero a línea, como un boceto, y después se llena de color. Los dos
// barridos van en el sentido de la navegación, cada uno con su recorte, mientras llega el patinete.
const BOCETO = { retardo: 0.2, duracion: 0.6 }, COLOR = { retardo: 0.75, duracion: 0.6 };
const BARRIDO = [0.65, 0, 0.35, 1] as const;

function Barrido({ id, sentido, retardo, duracion }: { id: string; sentido: Sentido; retardo: number; duracion: number }) {
  // El recorte cubre todo el ancho del dibujo y crece desde el lado por el que se avanza.
  const [x0, x1] = sentido === 1 ? [0, 0] : [1200, 0];
  return (
    <clipPath id={id}>
      <motion.rect y={-40} height={600} initial={{ x: x0, width: 0 }} animate={{ x: x1, width: 1200 }}
        transition={{ delay: retardo, duration: duracion, ease: BARRIDO }} />
    </clipPath>
  );
}

export function Monumento({ n, sentido }: { n: number; sentido: Sentido }) {
  const id = `telon${useId().replace(/:/g, "")}`;
  const { Dibujo } = MONUMENTOS[(n - 1) % MONUMENTOS.length];
  const [desde, hasta] = sentido === 1 ? [-260, 1095] : [1460, 105];
  const duracion = 1.05, retardo = 0.22;
  // Vueltas de rueda que corresponden a la distancia recorrida (radio 22 a escala 0,9).
  const giro = (Math.abs(hasta - desde) / 0.9 / (2 * Math.PI * 22)) * 360;
  return (
    <svg className="telon-monumento" viewBox="0 -40 1200 600" aria-hidden>
      <defs>
        <linearGradient id={`${id}-haz`} x1="0" x2="1">
          <stop offset="0" stopColor="#fff6d6" stopOpacity={0.55} />
          <stop offset="1" stopColor="#fff6d6" stopOpacity={0} />
        </linearGradient>
        <Barrido id={`${id}-boceto`} sentido={sentido} {...BOCETO} />
        <Barrido id={`${id}-color`} sentido={sentido} {...COLOR} />
      </defs>
      <path d={`M0,${SUELO + 1} H1200`} stroke={C.luz} strokeWidth={3} opacity={0.55} />
      {Array.from({ length: 40 }, (_, j) => <rect key={j} x={j * 30 + 6} y={SUELO + 10} width={16} height={3} rx={1.5} fill={C.luz} opacity={0.18} />)}
      <motion.g initial={{ x: -sentido * 46 }} animate={{ x: sentido * 14 }} transition={{ duration: 2.1, ease: SUAVE }}>
        <ellipse cx={600} cy={SUELO + 4} rx={400} ry={10} fill={C.oscuro} opacity={0.2} />
        {/* Copia a línea: sus propios identificadores, para no repetir los degradados del color. */}
        <g className="telon-boceto" clipPath={`url(#${id}-boceto)`}><Dibujo id={`${id}l`} /></g>
        <g clipPath={`url(#${id}-color)`}><Dibujo id={id} /></g>
      </motion.g>
      <motion.g initial={{ x: desde }} animate={{ x: hasta }} transition={{ duration: duracion, delay: retardo, ease: [0.16, 1, 0.3, 1] }}>
        <g transform={`translate(0 ${SUELO}) scale(${0.9 * sentido} 0.9)`}>
          <Patinete id={id} giro={giro} duracion={duracion} retardo={retardo} />
        </g>
      </motion.g>
    </svg>
  );
}
