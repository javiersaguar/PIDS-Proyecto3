// Contenido de cada lámina. Todas las cifras salen de datos.json: las tablas de los notebooks y
// las cifras de la memoria (d.m), con el mismo redondeo que el texto de la memoria.
// Una idea por lámina: titular, una o dos frases, unas pocas cifras y una escena animada. El orden
// sigue los apartados de la nota del enunciado: movilidad, consumo, estaciones y conclusiones.
import type { ReactNode } from "react";
import type DATOS from "./datos.json";
import { motion } from "motion/react";
import { Aparece, Contador, useDireccion, useEstatico } from "./animacion";
import { EstacionColiseo } from "./coliseo";
import { CuentaSol } from "./cuenta";
import { Cargadores, Criterio84, DiaEstacion, ModelosConsumo, Optimizacion, PanelesRed, PrecioHora, Transporte } from "./escenas";
import { VinetaAcceso, VinetaCarga, VinetaResumen } from "./vinetas";
import { CurvaFlota, Embudo, MapaRed } from "./graficos";
import { DemoCine, precargarDemo, prepararDemo } from "./demo";
import type { Datos } from "./tipos";
import { cifra as c, num, pc, valor as v } from "./tipos";
import fotoAlejandro from "./imagenes/alejandro.jpg";
import fotoJavier from "./imagenes/javier.jpg";
import qrCodigo from "./imagenes/qr-codigo.svg";
import qrWeb from "./imagenes/qr-web.svg";

export const CAPITULOS = ["Introducción", "Movilidad", "Consumo", "Estaciones", "Conclusiones", "Demo y cierre"] as const;
export type Capitulo = (typeof CAPITULOS)[number];
export type Diapositiva = { id: keyof typeof DATOS.segundosPorLamina; titulo: string; capitulo: Capitulo; contenido: (d: Datos) => ReactNode; portada?: boolean; pregunta?: string; oscura?: boolean;
  // Se llama al llegar a la lámina anterior, para que lo que pesa esté listo al entrar.
  precarga?: () => void };

// Titular: un bloque de color barre la línea en el sentido de la navegación y, al retirarse, deja
// el texto descubierto. La palabra clave («a 128 estaciones») sale en cursiva y en rojo.
function Titular({ texto, grande }: { texto: string; grande?: boolean }) {
  // Con «reducir movimiento» el titular aparece sin el barrido de color.
  const estatico = useEstatico();
  const s = useDireccion();
  const cerrado = s === 1 ? "inset(-10% 100% -10% 0%)" : "inset(-10% 0% -10% 100%)";
  const [desde, lleno, hasta] = s === 1
    ? ["inset(0% 100% 0% 0%)", "inset(0% 0% 0% 0%)", "inset(0% 0% 0% 100%)"]
    : ["inset(0% 0% 0% 100%)", "inset(0% 0% 0% 0%)", "inset(0% 100% 0% 0%)"];
  return (
    <div className="titular-caja">
      <motion.h1 className={grande ? "titular grande" : "titular"}
        initial={estatico ? false : { clipPath: cerrado }} animate={{ clipPath: "inset(-10% -2% -10% 0%)" }}
        transition={{ duration: 0.01, delay: 0.42 }}>
        {texto.split("*").map((trozo, i) => (i % 2 ? <em key={i}>{trozo}</em> : trozo))}
      </motion.h1>
      {!estatico && (
        <motion.span className="titular-bloque" aria-hidden initial={{ clipPath: desde }}
          animate={{ clipPath: [desde, lleno, lleno, hasta] }}
          transition={{ duration: 0.95, times: [0, 0.42, 0.5, 1], ease: [0.76, 0, 0.24, 1] }} />
      )}
    </div>
  );
}

function Texto({ children, retardo = 0.5 }: { children: ReactNode; retardo?: number }) {
  return (
    <Aparece retardo={retardo}>
      <p className="texto">{children}</p>
    </Aparece>
  );
}

// Cifras grandes y finas con su descripción debajo; el número cuenta hasta su valor.
function useCascada(total: number, inicio: number, intervalo: number) {
  const direccion = useDireccion();
  return (i: number) => inicio + intervalo * (direccion === 1 ? i : total - 1 - i);
}

function Cifras({ items, retardo = 0.8 }: { items: [string, string][]; retardo?: number }) {
  const entrada = useCascada(items.length, retardo, 0.15);
  return (
    <div className="cifras">
      {items.map(([valor, nombre], i) => (
        <Aparece key={nombre} retardo={entrada(i)}>
          <div className="cifra">
            <Contador texto={valor} retardo={entrada(i)} />
          </div>
          <div className="cifra-nombre">{nombre}</div>
        </Aparece>
      ))}
    </div>
  );
}

// Las mismas tarjetas en rejilla de cuatro, para las láminas de cifras finales.
function Rejilla({ items, retardo = 0.5 }: { items: [string, string][]; retardo?: number }) {
  const entrada = useCascada(items.length, retardo, 0.08);
  return (
    <div className="rejilla-cifras">
      {items.map(([valor, nombre], i) => (
        <Aparece key={nombre} retardo={entrada(i)}>
          <div className="cifra">
            <Contador texto={valor} retardo={entrada(i)} />
          </div>
          <div className="cifra-nombre">{nombre}</div>
        </Aparece>
      ))}
    </div>
  );
}

// Tres tarjetas con un rótulo, una cifra grande y su explicación.
function Tres({ items, retardo = 0.5 }: { items: { rotulo: string; cifra: string; unidad?: string; texto: ReactNode }[]; retardo?: number }) {
  const entrada = useCascada(items.length, retardo, 0.2);
  return (
    <div className="tres">
      {items.map((x, i) => (
        <Aparece key={x.rotulo} retardo={entrada(i)}>
          <div className="cifra-nombre">{x.rotulo}</div>
          <div className="cifra">
            <Contador texto={x.cifra} retardo={entrada(i)} />
            {x.unidad && <small> {x.unidad}</small>}
          </div>
          <p className="ganas">{x.texto}</p>
        </Aparece>
      ))}
    </div>
  );
}

// El reverso lleva un arco de travertino entre dos ramas de laurel.
function Autor({ foto, nombre }: { foto: string; nombre: string }) {
  const estatico = useEstatico();
  const direccion = useDireccion();
  return (
    <figure className="autor">
      <span className="medalla" aria-hidden="true">
        <span className="medalla-disco" data-giro={estatico ? undefined : direccion}>
          {!estatico && <span className="medalla-canto">{Array.from({ length: 32 }, (_, i) =>
            <i key={i} style={{ transform: `rotateZ(${i * 11.25}deg) translateY(-55.5px) rotateX(90deg)` }} />
          )}</span>}
          <span className="medalla-cara"><img src={foto} alt="" /></span>
          <span className="medalla-cruz">
            <svg viewBox="0 0 80 80" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="40" cy="40" r="36" strokeDasharray="1 3.6" />
              <path d="M25 51h30M28 49V33h24v16M26 32h28l-14-7-14 7Zm8 16v-7a6 6 0 0 1 12 0v7" />
              {[false, true].map((espejo) => (
                <g key={String(espejo)} transform={espejo ? "translate(80 0) scale(-1 1)" : undefined}>
                  <path d="M39 61Q18 57 17 38" />
                  <path fill="currentColor" stroke="none" d="M18 45q-6-3-5-9 5 1 5 9Zm3 6q-7 0-9-6 7 0 9 6Zm5 5q-7 2-11-3 6-2 11 3Zm7 3q-5 5-11 1 4-4 11-1ZM20 49q-1-8 3-10 2 6-3 10Zm7 7q-4-7-2-10 5 4 2 10Z" />
                </g>
              ))}
            </svg>
          </span>
        </span>
      </span>
      <figcaption>{nombre}</figcaption>
    </figure>
  );
}

// Código QR con su rótulo, sobre una tarjeta clara para que se lea bien desde el móvil.
function Qr({ src, rotulo, url }: { src: string; rotulo: string; url: string }) {
  return (
    <figure className="qr">
      <img src={src} alt={`Código QR de ${url}`} />
      <figcaption>{rotulo}</figcaption>
    </figure>
  );
}

function Escena({ children, retardo = 0.2, className = "" }: { children: ReactNode; retardo?: number; className?: string }) {
  return <Aparece retardo={retardo} className={`escena-caja ${className}`}>{children}</Aparece>;
}

const a84 = (d: Datos, distancia: string, umbral: number) =>
  d.soluciones?.find((s) => s.distancia === distancia && s.umbral === umbral && s.meta === 84);
const celda84 = (d: Datos, distancia: string, umbral: number) => {
  const s = a84(d, distancia, umbral);
  return s && s.estado === "cumple" && s.estaciones !== null ? num(s.estaciones) : "—";
};

// Criterios de partida, con la fuente de los que salen de una norma publicada.
function Criterios({ d }: { d: Datos }) {
  const filas: { valor: string; texto: ReactNode }[] = [
    { valor: "400 m", texto: <>andando hasta la estación <cite>[1, 2]</cite></> },
    { valor: `${c(d, "red_radio")} m`, texto: <>en línea recta, con el rodeo medido en Roma</> },
    { valor: `${c(d, "norma_extremos_pct")} %`, texto: <>de orígenes y destinos cerca <cite>[1]</cite>: se logra cubriendo el {c(d, "objetivo_pct")}&nbsp;% de los viajes</> },
    { valor: `${c(d, "inv_objetivo")} %`, texto: <>de los viajes cubiertos, servidos</> },
    { valor: `${c(d, "red_separacion")} m`, texto: <>como mínimo entre estaciones</> },
  ];
  const entrada = useCascada(filas.length, 0.5, 0.15);
  return (
    <>
      <div className="criterios">
        {filas.map((f, i) => (
          <Aparece key={f.valor} retardo={entrada(i)}>
            <div className="criterio">
              <div className="criterio-valor"><Contador texto={f.valor} retardo={entrada(i)} /></div>
              <div className="criterio-texto">{f.texto}</div>
            </div>
          </Aparece>
        ))}
      </div>
      <Aparece retardo={1.2}>
        <ol className="referencias">
          <li><b>[1]</b> Toronto Transit Commission (2024). <i>Service Standards and Decision Rules for Planning Transit Service</i>, apartado 2.3.1.</li>
          <li><b>[2]</b> NACTO (2015). <i>Walkable Station Spacing Is Key to Successful, Equitable Bike Share</i>. Practitioners' Paper 1.</li>
        </ol>
      </Aparece>
    </>
  );
}

// Lista de láminas en el orden en que se proyectan. Para quitar una, se borra su bloque; para
// moverla, se corta y se pega. Cada una dice a qué capítulo de la barra inferior pertenece.
export const DIAPOSITIVAS: Diapositiva[] = [
  // ——— Introducción ———
  {
    id: "portada",
    titulo: "Portada",
    capitulo: "Introducción",
    portada: true,
    oscura: true,
    contenido: () => (
      <div className="dos-columnas portada">
        <div>
          <Titular texto="Roma, *a golpe de patinete.*" grande />
          <Aparece retardo={0.9}>
            <div className="autores-fotos">
              <Autor foto={fotoAlejandro} nombre="Alejandro Cuevas" />
              <Autor foto={fotoJavier} nombre="Javier Saguar" />
            </div>
            <p className="autores grupo">Grupo 05</p>
          </Aparece>
        </div>
        <Escena retardo={0.3}><EstacionColiseo /></Escena>
      </div>
    ),
  },
  {
    id: "datos",
    pregunta: "¿De qué partimos?",
    titulo: "Los datos",
    capitulo: "Introducción",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Un mes de viajes *reales.*" />
          <Texto>
            Los viajes en patinete de Helbiz en Roma durante febrero de 2021, un mes de invierno con toque de queda. Quitamos
            los registros que no eran un viaje de verdad: desbloqueos de segundos, trayectos de pocos metros o patinetes que
            no se cerraron.
          </Texto>
          <Cifras items={[[num(d.embudo.elegibles), "viajes con los que diseñamos"], [num(d.embudo.brutos), "registros en los datos"]]} />
        </div>
        <Escena><Embudo e={d.embudo} /></Escena>
      </div>
    ),
  },
  {
    id: "criterios",
    pregunta: "¿Qué exigimos antes de calcular?",
    titulo: "Criterios de partida",
    capitulo: "Introducción",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Reglas fijadas *antes de calcular.*" />
          <Criterios d={d} />
        </div>
        <Escena><Criterio84 objetivos={d.objetivos} elegido={v(d, "objetivo_pct")} /></Escena>
      </div>
    ),
  },

  // ——— Movilidad (60 %) ———
  {
    id: "od",
    pregunta: "¿De dónde a dónde va la gente?",
    titulo: "Matrices origen-destino",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Viajes repartidos, *sin grandes ejes.*" />
          <Texto>
            {c(d, "od_matrices_temporales")} matrices por franja y tipo de día. Ningún par domina e ida y vuelta casi se
            equilibran: hay que cubrir mucha ciudad, no unos pocos ejes.
          </Texto>
          <Cifras items={[[c(d, "od_pares"), "pares origen-destino con viajes"], [`${c(d, "od_top20_pct")} %`, "de los viajes en los 20 pares más frecuentes"]]} />
        </div>
        <Escena><MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="lineas" retardo={0.2} fondo={d.fondo} /></Escena>
      </div>
    ),
  },
  {
    id: "optimizacion",
    pregunta: "¿Cómo elegimos dónde van?",
    titulo: "Optimización de las estaciones",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`De *${c(d, "ubic_candidatos_h11")} sitios* a ${c(d, "red_estaciones")} estaciones.`} />
          <Aparece retardo={0.5}>
            <ol className="pasos">
              <li><b>Candidatos.</b> Sitios donde ya se dejaban patinetes.</li>
              <li><b>Optimización exacta.</b> El menor número de estaciones que cubre el {c(d, "objetivo_pct")}&nbsp;% de los viajes (MILP con HiGHS).</li>
              <li><b>Decisión.</b> TOPSIS entre redes de 250, 300 y 350&nbsp;m: la nuestra, primera con pesos iguales.</li>
              <li><b>Junto al transporte.</b> Cada estación se acerca, como mucho 150&nbsp;m, a la parada de metro, tranvía o autobús más próxima, sin que bajen los viajes cubiertos.</li>
            </ol>
          </Aparece>
          <Cifras retardo={1} items={[
            [pc(v(d, "red_pct")), "de los viajes con estación cerca al salir y al llegar"],
            [num(d.decisiones.transporte.junto), `de las ${num(d.red.k)} estaciones, junto a una parada`],
          ]} />
        </div>
        <Escena>
          <div className="pila">
            <Optimizacion candidatos={c(d, "ubic_candidatos_h11")} centros={v(d, "ubic_t24_k")} centrosSolape={c(d, "ubic_t24_solape_pct")}
              conSep={v(d, "red_estaciones")} conSepSolape={c(d, "red_solape_pct")} cota={v(d, "ubic_cota")} separacion={v(d, "red_separacion")} />
            <Transporte mediana={d.decisiones.transporte.mediana_m} />
          </div>
        </Escena>
      </div>
    ),
  },
  {
    id: "flota",
    pregunta: "¿Habrá patinete cuando lo busques?",
    titulo: "Flota y anclajes",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto={`*${num(d.inventario.flota)} patinetes* y ${num(d.inventario.anclajes)} anclajes.`} />
          <Texto>
            Simulamos el mes viaje a viaje. Moviendo cada noche hasta {num(d.flota.rebalanceo)} patinetes, casi todos los viajes
            cubiertos encuentran patinete al salir y hueco al llegar. Hacerlo una vez por semana pierde {c(d, "frec_sem_perdidos")} viajes al mes.
          </Texto>
          <Cifras items={[
            [pc(d.inventario.pct), "de los viajes con estación cerca, servidos"],
            [`${c(d, "frec_sem_pct")} %`, "si se mueven una vez por semana"],
            [pc(d.cierre.sin_reb_pct), "si no se mueven nunca"],
          ]} />
        </div>
        <Escena><CurvaFlota f={d.flota} /></Escena>
      </div>
    ),
  },
  {
    id: "movilidad-cifras",
    pregunta: "¿Cómo queda la movilidad?",
    titulo: "Movilidad en cifras",
    capitulo: "Movilidad",
    contenido: (d) => (
      <div className="una-columna">
        <div className="cabecera-con-vineta"><Titular texto="La movilidad, *en cifras.*" /><VinetaResumen tipo="movilidad" /></div>
        <Rejilla items={[
          [c(d, "red_estaciones"), `estaciones, a ${c(d, "red_separacion")} m o más unas de otras`],
          [c(d, "inv_anclajes"), "anclajes"],
          [c(d, "inv_flota"), "patinetes"],
          [c(d, "acc_junto"), "estaciones junto a una parada de transporte público"],
          [pc(v(d, "red_pct")), "de los viajes, con estación a 300 m al salir y al llegar"],
          [`${c(d, "red_extremos_pct")} %`, `de los orígenes y destinos a menos de 300 m (norma: ${c(d, "norma_extremos_pct")} %)`],
          [c(d, "cierre_atendidos"), `viajes servidos en febrero: el ${c(d, "inv_pct")} % de los que tienen estación cerca`],
          [c(d, "inv_vpd"), "viajes por patinete y día"],
        ]} />
      </div>
    ),
  },

  // ——— Consumo (10 %) ———
  {
    id: "consumo-metodo",
    pregunta: "¿Cuánta batería gasta cada viaje?",
    titulo: "Cómo calculamos el consumo",
    capitulo: "Consumo",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Dos modelos, *elegimos A.*" />
          <Aparece retardo={0.5}>
            <dl className="comparar">
              <div className="comparar-a">
                <dt>A</dt>
                <dd><b>Enunciado.</b> {c(d, "consumo_wh_km")}&nbsp;Wh por km, igual en todos los viajes.</dd>
              </div>
              <div className="comparar-b">
                <dt>B</dt>
                <dd><b>Física.</b> Rodadura, aire, pendiente y aceleración de cada viaje, con la misma media que A.</dd>
              </div>
            </dl>
          </Aparece>
          <Cifras retardo={1} items={[
            [`${num(d.consumo.wh_viaje)} Wh`, `por viaje, el ${c(d, "consumo_viaje_bateria_pct")} % de la batería`],
            [`${num(v(d, "consumo_sim_a"), 1)} kWh`, "al día para toda la flota"],
            [c(d, "consumo_spearman"), "parecido de A y B al ordenar las estaciones"],
          ]} />
        </div>
        <Escena>
          <ModelosConsumo whKm={c(d, "consumo_wh_km")}
            filas={[
              { nombre: "Reposición al día (kWh)", a: c(d, "consumo_sim_a"), b: c(d, "consumo_sim_b") },
              { nombre: "Pico de la red (kW)", a: c(d, "cc_pico_a"), b: c(d, "cc_pico_b") },
              { nombre: "Batería mínima (%)", a: c(d, "cc_soc_a"), b: c(d, "cc_soc_b") },
            ]}
            motivo="Es la referencia del enunciado y la que más exige a la red." />
        </Escena>
      </div>
    ),
  },

  // ——— Estaciones de recarga (20 %) ———
  {
    id: "energia-red",
    pregunta: "¿Cómo se carga toda la red?",
    titulo: "La energía de toda la red",
    capitulo: "Estaciones",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="*Un* cargador por estación." />
          <Texto>
            Cada estación tiene un cargador que pasa de un anclaje a otro y carga los patinetes de uno en uno, por orden de llegada.
            El {c(d, "cc_esperan_pct")}&nbsp;% espera su turno, {c(d, "cc_espera_si_media")}&nbsp;min de media, y ninguno baja
            del {c(d, "cc_soc_a")}&nbsp;% de batería: se sirven los mismos viajes que con un cargador en cada anclaje.
          </Texto>
          <Cifras items={[[c(d, "carga_compartida_k"), `cargadores en vez de ${c(d, "inv_anclajes")}`], [`${c(d, "alt_pot_estacion")} kW`, `instalados en vez de ${c(d, "alt_pot_anclaje")} kW`]]} />
        </div>
        <Escena className="escena-carga">
          <Cargadores antes={v(d, "inv_anclajes")} despues={v(d, "carga_compartida_k")} />
          <VinetaCarga />
        </Escena>
      </div>
    ),
  },
  {
    id: "estacion-solar",
    pregunta: "¿Paneles en las estaciones?",
    titulo: "La estación solar",
    capitulo: "Estaciones",
    precarga: prepararDemo,
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="Paneles en una, *no en todas.*" />
          <Texto>
            Con la sombra de los edificios de cada estación, ningún panel se paga con la luz que ahorra, así que van a la red.
            La autónoma, en {d.emplazamiento.direccion}, es la candidata con menos sombra: con un panel y una batería no necesita la
            red en todo el año, ni con un 40&nbsp;% menos de sol. Solo compensa donde llevar la red sea caro.
          </Texto>
          <Cifras items={[
            [`${num(v(d, "rec_t55_kwp") * 1000)} W`, "un panel solar en la autónoma"],
            [`${c(d, "rec_t55_bat")} kWh`, "de batería"],
            [`${c(d, "rec_t59_anual")} €`, `al año, frente a ${c(d, "rec_t59_red")} € de luz de la red`],
          ]} />
        </div>
        <Escena>
          <div className="pila">
            <PanelesRed estaciones={d.estaciones} elegida={d.emplazamiento.id} nombre={d.emplazamiento.direccion} />
            <DiaEstacion dia={d.dia} compacta />
          </div>
        </Escena>
      </div>
    ),
  },

  {
    id: "precio-hora",
    pregunta: "¿Y vender el sol o cargar cuando la luz es barata?",
    titulo: "El precio de cada hora",
    capitulo: "Estaciones",
    contenido: (d) => (
      <div className="dos-columnas">
        <div>
          <Titular texto="La hora cambia el precio, *no la decisión.*" />
          <Texto>
            A mediodía sobra sol y la luz se abarata. El excedente de los paneles se cobra a {c(d, "venta_cap")}&nbsp;€/MWh y no a
            los {c(d, "venta_pun")} de media, y al mínimo que garantiza el GSE, {c(d, "venta_minimo")}&nbsp;€/MWh, no se paga ningún
            panel. Cargar en las horas baratas apenas ahorra.
          </Texto>
          <Cifras items={[
            [`${c(d, "venta_cap_saldo")} €`, `de beneficio al año vendiendo el sol, ya pagados los paneles`],
            [`${c(d, "hb_ahorro_pct")} %`, `menos de luz cargando en las 8 horas más baratas; pedíamos un ${c(d, "hb_criterio")} %`],
            [`${c(d, "coste_anual_m")} M€`, "al año cuesta el sistema"],
          ]} />
          <Aparece retardo={1.3}>
            <p className="referencias">Precios horarios de 2025 del GME. Fonte: Gestore dei Mercati Energetici S.p.A.</p>
          </Aparece>
        </div>
        <Escena><PrecioHora p={d.precioHora} media={v(d, "venta_pun")} captado={v(d, "venta_cap")} /></Escena>
      </div>
    ),
  },

  {
    id: "cuenta-sol",
    pregunta: "¿Cuánto deja vender lo que sobra?",
    titulo: "La cuenta del sol",
    capitulo: "Estaciones",
    contenido: (d) => (
      <div className="una-columna">
        <Titular texto={`Vender el sol deja *${c(d, "venta_cap_saldo")} € al año.*`} />
        <Texto>
          Se ingresan {c(d, "venta_cap_ingreso")}&nbsp;€, pero casi todo se va en pagar los paneles: la energía se vende a{" "}
          {c(d, "venta_cap")}&nbsp;€/MWh y comprarla cuesta unas cuatro veces más.
        </Texto>
        <CuentaSol
          partidas={[
            { nombre: "Venta de lo que sobra", detalle: `${c(d, "venta_cap_mwh")} MWh a ${c(d, "venta_cap")} €/MWh`, eur: v(d, "venta_cap_ingreso") },
            { nombre: "Luz que no se compra a la red", detalle: "lo que se gasta en la propia estación", eur: v(d, "venta_cap_ahorro") },
            { nombre: "Coste anual de los paneles", detalle: `${c(d, "venta_cap_modulos")} paneles en ${c(d, "venta_cap_estaciones")} estaciones`, eur: -v(d, "venta_cap_coste") },
          ]}
          balance={v(d, "venta_cap_saldo")}
          detalleBalance={`en las ${c(d, "venta_cap_estaciones")} estaciones que ponen paneles`} />
      </div>
    ),
  },

  // ——— Conclusiones (10 %) ———
  {
    id: "cifras-finales",
    pregunta: "¿Con qué nos quedamos?",
    titulo: "Cifras finales",
    capitulo: "Conclusiones",
    contenido: (d) => (
      <div className="una-columna">
        <div className="cabecera-con-vineta"><Titular texto="Lo que *proponemos.*" /><VinetaResumen tipo="estacion" /></div>
        <Tres items={[
          {
            rotulo: "Movilidad", cifra: `${c(d, "red_estaciones")} estaciones`,
            texto: <>{c(d, "inv_flota")} patinetes y {c(d, "inv_anclajes")} anclajes sirven el {c(d, "inv_pct")}&nbsp;% de los viajes con estación cerca: {c(d, "cierre_atendidos")} en febrero.</>,
          },
          {
            rotulo: "Consumo", cifra: `${num(v(d, "consumo_sim_a"), 1)} kWh al día`,
            texto: <>{num(d.consumo.wh_viaje)}&nbsp;Wh por viaje, el {c(d, "consumo_viaje_bateria_pct")}&nbsp;% de la batería. Ningún viaje se pierde por falta de batería.</>,
          },
          {
            rotulo: "Estaciones", cifra: `${c(d, "alt_pot_estacion")} kW`,
            texto: <>Un cargador en cada estación: {c(d, "carga_ano_kwh")}&nbsp;kWh y {c(d, "carga_ano_coste")}&nbsp;€ de luz al año. {d.emplazamiento.direccion}, sin red todo
              el año, cuesta {c(d, "rec_t59_anual")}&nbsp;€ al año frente a {c(d, "rec_t59_red")}&nbsp;€ de luz.</>,
          },
        ]} />
        <Aparece retardo={1.2}>
          <p className="grupo-titulo">Lo que cuesta <span>· con partidas publicadas: patinetes, robos y averías, personal, app, carga y estaciones</span></p>
        </Aparece>
        <Rejilla retardo={1.3} items={[
          [`${c(d, "coste_inversion_m")} M€`, `de inversión, el ${c(d, "coste_estaciones_pct")} % en estaciones`],
          [`${c(d, "coste_anual_m")} M€`, "al año de operación y mantenimiento"],
          [`${c(d, "coste_viaje")} €`, "de coste por viaje"],
          [`${c(d, "coste_ingreso_viaje")} €`, "de ingreso por viaje"],
        ]} />
      </div>
    ),
  },
  {
    id: "alternativas",
    pregunta: "¿Y con otro criterio u otro objetivo?",
    titulo: "Alternativas",
    capitulo: "Conclusiones",
    contenido: (d) => {
      const { actual, m90, m95 } = d.metas;
      const mas = (k: "atendidos" | "flota" | "anclajes" | "estaciones") => [num(m90[k] - actual[k]), num(m95[k] - actual[k])];
      return (
        <div className="una-columna">
          <div className="cabecera-con-vineta grande"><Titular texto="Otro criterio, *otra red.*" /><VinetaAcceso /></div>
          <Tres items={[
            {
              rotulo: "Andando", cifra: `${celda84(d, "pie", 400)} o ${celda84(d, "pie", 500)}`, unidad: "estaciones",
              texto: <>Midiendo por las calles, el {c(d, "objetivo_pct")}&nbsp;% de los viajes pide {celda84(d, "pie", 400)} estaciones a 400&nbsp;m andando
                o {celda84(d, "pie", 500)} a 500&nbsp;m. A {num(d.red.radio)}&nbsp;m andando y {c(d, "pie300_sep_m")}&nbsp;m entre estaciones no sale ninguna red.</>,
            },
            {
              rotulo: "Más viajes", cifra: `${num(m90.estaciones)} o ${num(m95.estaciones)}`, unidad: "estaciones",
              texto: <>Subir la meta del {c(d, "objetivo_pct")}&nbsp;% al 90 o al 95&nbsp;% sirve {mas("atendidos").join(" o ")} viajes más en febrero, con
                {" "}{mas("flota").join(" o ")} patinetes y {mas("anclajes").join(" o ")} anclajes más.</>,
            },
            {
              rotulo: "Que se pague sola", cifra: `${c(d, "rent_corrales_anios")} años`, unidad: "de retorno",
              texto: <>Con {c(d, "rent_corrales_flota")} patinetes que duren {c(d, "rent_vida_min")} años, corrales sin anclajes, app de plataforma y la tarifa de Lime
                en Roma gana {num(v(d, "rent_corrales_saldo_k") * 1000)}&nbsp;€ al año, pero sirve el {c(d, "rent_corrales_pct")}&nbsp;% de los viajes en vez del {c(d, "rent_actual_pct")}&nbsp;% y deja los
                patinetes sin anclar, algo que el enunciado no permite.</>,
            },
          ]} />
          <Aparece retardo={1.3}>
            <p className="nota">
              Nuestro objetivo es el servicio: atender el {c(d, "inv_objetivo")}&nbsp;% de los viajes con estación cerca. Si cambia el objetivo,
              cambian la red y la flota.
            </p>
          </Aparece>
          <Aparece retardo={1.5}>
            <p className="nota">
              Rebalancear una vez por semana mejoraría el saldo como mucho {num(v(d, "frec_cos_sem_mejora_k") * 1000)}&nbsp;€ al año, pero sirve
              el {c(d, "frec_sem_pct")}&nbsp;% de los viajes con estación cerca; rediseñar la red para volver al {c(d, "inv_objetivo")}&nbsp;% perdería
              {" "}{num(v(d, "frec_cos_red_peor_k") * 1000)}&nbsp;€ más al año.
            </p>
          </Aparece>
        </div>
      );
    },
  },

  // ——— Demo y cierre ———
  {
    id: "demo",
    oscura: true,
    titulo: "Demo",
    capitulo: "Demo y cierre",
    precarga: precargarDemo,
    contenido: (d) => (
      <div className="demo-columnas">
        <Titular texto="Vamos a verlo *funcionar.*" />
        <DemoCine reserva={<MapaRed estaciones={d.estaciones} lineas={d.lineas} modo="fondo" />} />
      </div>
    ),
  },
  {
    id: "cierre",
    oscura: true,
    portada: true,
    titulo: "Cierre",
    capitulo: "Demo y cierre",
    contenido: () => (
      <div className="dos-columnas portada">
        <div>
          <Titular texto="Grazie. *¿Preguntas?*" grande />
          <Aparece retardo={0.8}>
            <div className="autores-fotos">
              <Autor foto={fotoAlejandro} nombre="Alejandro Cuevas" />
              <Autor foto={fotoJavier} nombre="Javier Saguar" />
            </div>
          </Aparece>
          <Aparece retardo={1.1}>
            <div className="qrs">
              <Qr src={qrWeb} rotulo="Web" url="javiersaguar.github.io/PIDS-Proyecto3" />
              <Qr src={qrCodigo} rotulo="Código" url="github.com/javiersaguar/PIDS-Proyecto3" />
              <p className="autores">Grupo 05</p>
            </div>
          </Aparece>
        </div>
        <Escena retardo={0.3}><EstacionColiseo empieza="devolver" /></Escena>
      </div>
    ),
  },
];
