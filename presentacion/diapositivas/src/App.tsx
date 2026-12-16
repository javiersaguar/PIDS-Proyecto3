// Presentación: una lámina a pantalla completa con flechas, espacio, clic o deslizando.
// Con ?imprimir se dibujan todas seguidas y sin animación (para imprimir desde el navegador).
import { useCallback, useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore } from "react";
import { AnimatePresence, MotionConfig, motion, type Variants } from "motion/react";
import { Direccion, Estatico, IMPRIMIR, Miniatura, Repite, SIN_EFECTOS, SUAVE, useDireccion, useEstatico, type Sentido } from "./animacion";
import { Cronometro } from "./cronometro";
import DATOS from "./datos.json";
import { CAPITULOS, DIAPOSITIVAS, type Capitulo } from "./diapositivas";
import type { Datos } from "./tipos";
import "./navegacion.css";
import { Monumento, nombreMonumento } from "./telon";
import { ESCALA_MINIATURA, MenuLaminas, PanelGuion } from "./paneles";

// Las cifras van dentro de la compilación (las reúne scripts/datos.mjs), así el HTML se abre sin servidor.
const { sol, ...recarga } = DATOS.recarga;
const d: Datos = { ...DATOS, recarga: { ...recarga, sol: [sol[0], sol[1]] } };

const N = DIAPOSITIVAS.length;
let total = 0;
const FIN_PREVISTO = DIAPOSITIVAS.map(({ id }) => (total += DATOS.segundosPorLamina[id]));
const movimiento = window.matchMedia("(prefers-reduced-motion: reduce)");
const leerMovimiento = () => movimiento.matches;
function escucharMovimiento(actualizar: () => void) {
  movimiento.addEventListener("change", actualizar);
  return () => movimiento.removeEventListener("change", actualizar);
}
// Número de lámina en romanos: la presentación va de Roma.
// Pantalla completa con F, en los dos sentidos. Safari antiguo solo tiene la versión webkit.
function pantallaCompleta() {
  const doc = document as Document & { webkitFullscreenElement?: Element; webkitExitFullscreen?: () => void };
  const raiz = document.documentElement as HTMLElement & { webkitRequestFullscreen?: () => void };
  if (doc.fullscreenElement || doc.webkitFullscreenElement) {
    if (doc.exitFullscreen) doc.exitFullscreen().catch(() => {});
    else doc.webkitExitFullscreen?.();
  } else if (raiz.requestFullscreen) raiz.requestFullscreen().catch(() => {});
  else raiz.webkitRequestFullscreen?.();
}

const ROMANOS: [number, string][] = [[10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
function romano(n: number): string {
  let r = "";
  for (const [v, l] of ROMANOS) while (n >= v) { r += l; n -= v; }
  return r;
}

const indiceDeRuta = () => Math.min(Math.max(Number(location.hash.match(/^#\/?(\d+)$/)?.[1]) || 1, 1), N) - 1;

function useEscala() {
  const [escala, setEscala] = useState(1);
  useLayoutEffect(() => {
    const ajustar = () => setEscala(Math.min(innerWidth / 1920, innerHeight / 1080));
    ajustar();
    addEventListener("resize", ajustar);
    return () => removeEventListener("resize", ajustar);
  }, []);
  return escala;
}

// Telón de capítulo: barre en el sentido de la navegación y enseña un monumento de Roma con un
// patinete que llega rodando y se aparca a su lado.
function Telon({ capitulo, n }: { capitulo: Capitulo; n: number }) {
  // El sentido se fija al aparecer. Si se leyera en cada render, al volver atrás la lámina que se
  // está yendo recibiría el sentido nuevo y su telón se volvería a abrir mientras se desvanece.
  const actual = useDireccion();
  const [sentido] = useState(actual);
  const izquierda = "inset(0 100% 0 0)";
  const derecha = "inset(0 0 0 100%)";
  const entrada = sentido === 1 ? izquierda : derecha;
  const salida = sentido === 1 ? derecha : izquierda;
  return (
    <motion.div
      className="telon"
      aria-hidden
      initial={{ clipPath: entrada }}
      animate={{ clipPath: [entrada, "inset(0 0% 0 0%)", "inset(0 0% 0 0%)", salida] }}
      // Una curva por tramo: con una sola, el navegador la estira por los 2,1 s y la cortina entra
      // y sale a destiempo.
      transition={{ duration: 2.1, times: [0, 0.17, 0.82, 1], ease: [[0.76, 0, 0.24, 1], "linear", [0.76, 0, 0.24, 1]] }}
    >
      <Monumento n={n} sentido={sentido} />
      <motion.small initial={{ x: -sentido * 34, opacity: 0 }} animate={{ x: 0, opacity: 0.8 }} transition={{ duration: 0.65, ease: SUAVE }}>
        Capítulo {romano(n)} · {nombreMonumento(n)}
      </motion.small>
      <motion.b initial={{ x: sentido * 64 }} animate={{ x: 0 }} transition={{ duration: 0.8, ease: SUAVE }}>{capitulo}</motion.b>
    </motion.div>
  );
}

function Lienzo({ i, escala, desde }: { i: number; escala: number; desde?: number }) {
  const diapo = DIAPOSITIVAS[i];
  const estatico = useEstatico();
  const sentido = useDireccion();
  const nuevoCapitulo = !estatico && desde !== undefined && DIAPOSITIVAS[desde].capitulo !== diapo.capitulo;
  return (
    <div className="lienzo" data-sentido={sentido === 1 ? "avance" : "retroceso"} data-animado={estatico ? undefined : true} style={{ transform: `translate(-50%, -50%) scale(${escala})` }}>
      <section className={`lamina${diapo.portada ? " es-portada" : ""}${diapo.oscura ? " oscura" : ""}`} aria-label={diapo.titulo}>
        <motion.div className="progreso" style={{ width: "100%" }} initial={estatico ? false : { scaleX: desde === undefined ? 0 : (desde + 1) / N }} animate={{ scaleX: (i + 1) / N }} transition={{ duration: 0.7, ease: SUAVE }} />
        <div className="numero">{romano(i + 1)}<small>/ {romano(N)}</small></div>
        {diapo.pregunta && (
          <motion.p className="pregunta" initial={estatico ? false : { opacity: 0, x: -sentido * 32 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.6, ease: SUAVE }}>
            {diapo.pregunta}
          </motion.p>
        )}
        <div className="contenido"><Repite.Provider value={desde === undefined}>{diapo.contenido(d)}</Repite.Provider></div>
      </section>
      {nuevoCapitulo && <Telon capitulo={diapo.capitulo} n={CAPITULOS.indexOf(diapo.capitulo) + 1} />}
    </div>
  );
}

// Cambio de lámina según el sentido: la que sale se va hacia atrás y se encoge; la nueva entra
// por el lado al que se avanza y se descubre con una cortina. Hacia atrás, todo al revés.
// s = 0 pide el fundido simple (plan B o «reducir movimiento»).
// Se anima `transform` como texto y no x/scale: así Motion lo pasa al compositor del navegador y el
// cambio no se para mientras React monta la lámina nueva, que en las más cargadas tarda 100-200 ms.
const CAMBIO: Variants = {
  entra: (s: Sentido | 0) => (SIN_EFECTOS || !s ? { opacity: 0 } : {
    opacity: 0, transform: `translateX(${s * 140}px) scale(0.97)`,
    clipPath: s === 1 ? "inset(0% 0% 0% 35%)" : "inset(0% 35% 0% 0%)",
  }),
  quieta: (s: Sentido | 0) => (SIN_EFECTOS || !s ? { opacity: 1, transition: { duration: 0.3, ease: SUAVE } } : {
    opacity: 1, transform: "translateX(0px) scale(1)", clipPath: "inset(0% 0% 0% 0%)", transition: { duration: 0.62, ease: SUAVE },
  }),
  sale: (s: Sentido | 0) => (SIN_EFECTOS || !s ? { opacity: 0, transition: { duration: 0.3 } } : {
    opacity: 0, transform: `translateX(${-s * 110}px) scale(0.93)`, transition: { duration: 0.26, ease: [0.64, 0, 0.78, 0] as const },
  }),
};

// Franja de luz que cruza la pantalla en el sentido de la navegación: marca el paso de lámina.
function Barrido({ sentido }: { sentido: Sentido }) {
  const [desde, hasta] = sentido === 1 ? ["-40vw", "140vw"] : ["140vw", "-40vw"];
  return (
    <motion.div className="barrido" aria-hidden
      initial={{ transform: `translateX(${desde}) skewX(${-14 * sentido}deg)` }}
      animate={{ transform: `translateX(${hasta}) skewX(${-14 * sentido}deg)` }}
      transition={{ duration: 0.85, ease: [0.65, 0, 0.35, 1] }} />
  );
}

export function App() {
  const [i, setI] = useState(indiceDeRuta());
  const [sentido, setSentido] = useState<Sentido>(1);
  const [vuelta, setVuelta] = useState(0);
  const [inicio, setInicio] = useState<number>();
  // Ayudas del presentador: G abre el guion de la lámina y D el menú de láminas en miniatura.
  const [panel, setPanel] = useState<"guion" | "menu" | null>(null);
  const [elegida, setElegida] = useState(i);
  const anterior = useRef<number | undefined>(undefined);
  const escala = useEscala();
  const toque = useRef<number | null>(null);
  // Con «reducir movimiento» cada lámina se pinta ya terminada, como en ?imprimir: sin cifras
  // que cuentan ni gráficos que se dibujan. El cambio de lámina queda en un fundido.
  const menos = useSyncExternalStore(escucharMovimiento, leerMovimiento);
  const comenzar = useCallback(() => {
    const ahora = performance.now();
    setInicio((inicioActual) => inicioActual ?? ahora);
  }, []);

  const ir = useCallback(
    (n: number) => {
      const j = Math.min(Math.max(n, 0), N - 1);
      if (j === i) return;
      history.replaceState(null, "", `#/${j + 1}`);
      anterior.current = i;
      setSentido(j > i ? 1 : -1);
      setI(j);
    },
    [i],
  );

  useEffect(() => {
    if (IMPRIMIR) return;
    const tecla = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.defaultPrevented) return;
      if (e.target instanceof Element && (e.target.closest("input, textarea, select, [contenteditable=true]") ||
        (["Enter", " "].includes(e.key) && e.target.closest("button, a")))) return;
      const letra = e.key.toLowerCase();
      if (panel === "menu") {
        // Con el menú abierto las flechas eligen lámina y no la pasan.
        if (["ArrowRight", "ArrowDown"].includes(e.key)) setElegida((j) => Math.min(j + 1, N - 1));
        else if (["ArrowLeft", "ArrowUp"].includes(e.key)) setElegida((j) => Math.max(j - 1, 0));
        else if (e.key === "Home") setElegida(0);
        else if (e.key === "End") setElegida(N - 1);
        else if (e.key === "Enter" || e.key === " ") { ir(elegida); setPanel(null); }
        else if (letra === "d" || e.key === "Escape") setPanel(null);
        else if (letra === "g") setPanel("guion");
        else return;
        e.preventDefault();
        return;
      }
      if (letra === "d") { setElegida(i); setPanel("menu"); }
      else if (letra === "g") setPanel((v) => (v === "guion" ? null : "guion"));
      else if (e.key === "Escape" && panel) setPanel(null);
      else if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(e.key)) ir(i + 1);
      else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(e.key)) ir(i - 1);
      else if (e.key === "Home") ir(0);
      else if (e.key === "End") ir(N - 1);
      else if (letra === "f") { if (!e.repeat) pantallaCompleta(); }
      else if (e.key.toLowerCase() === "c") {
        if (e.repeat) return;
        if (e.shiftKey) setInicio(undefined);
        else comenzar();
      }
      else if (e.key.toLowerCase() === "r") {
        anterior.current = undefined;
        setVuelta((v) => v + 1);
      } else return;
      e.preventDefault();
    };
    const ruta = () => {
      const j = indiceDeRuta();
      if (j === i) return;
      anterior.current = i;
      setSentido(j > i ? 1 : -1);
      setI(j);
    };
    addEventListener("keydown", tecla);
    addEventListener("hashchange", ruta);
    return () => {
      removeEventListener("keydown", tecla);
      removeEventListener("hashchange", ruta);
    };
  }, [i, ir, comenzar, panel, elegida]);

  useEffect(() => {
    document.documentElement.classList.toggle("imprimir", IMPRIMIR);
  }, []);

  // Lo que pesa (el vídeo de la demo) empieza a cargarse una lámina antes de hacer falta.
  useEffect(() => {
    if (IMPRIMIR) return;
    DIAPOSITIVAS[i].precarga?.();
    DIAPOSITIVAS[i + 1]?.precarga?.();
  }, [i]);

  if (IMPRIMIR)
    return (
      <Estatico.Provider value>
        <div className="escenario">
          {DIAPOSITIVAS.map((_, j) => (
            <Lienzo key={j} i={j} escala={1} />
          ))}
        </div>
      </Estatico.Provider>
    );

  return (
    <MotionConfig reducedMotion="user">
      <Estatico.Provider value={menos}>
      <Direccion.Provider value={sentido}>
      <div
        className="escenario"
        onClick={(e) => ir(e.clientX > innerWidth / 3 ? i + 1 : i - 1)}
        onTouchStart={(e) => (toque.current = e.touches[0].clientX)}
        onTouchEnd={(e) => {
          if (toque.current === null) return;
          const dx = e.changedTouches[0].clientX - toque.current;
          toque.current = null;
          if (Math.abs(dx) > 50) ir(dx < 0 ? i + 1 : i - 1);
        }}
      >
        {/* Sin initial={false}: bloquearía la entrada y los bucles de la primera lámina al cargar.
            custom lleva el sentido nuevo a la lámina que sale, que se renderizó con el anterior. */}
        <AnimatePresence key={menos ? "quieto" : "animado"} mode="wait" initial={!menos} custom={menos ? 0 : sentido}>
          <motion.div key={`${i}-${vuelta}`} className="capa" custom={menos ? 0 : sentido} variants={CAMBIO} initial="entra" animate="quieta" exit="sale">
            <Lienzo i={i} escala={escala} desde={anterior.current} />
          </motion.div>
        </AnimatePresence>
        {!menos && !SIN_EFECTOS && anterior.current !== undefined && <Barrido key={`b${i}-${vuelta}`} sentido={sentido} />}
        <PanelGuion abierto={panel === "guion"} id={DIAPOSITIVAS[i].id} numero={romano(i + 1)} titulo={DIAPOSITIVAS[i].titulo}
          cerrar={() => setPanel(null)} />
        <MenuLaminas abierto={panel === "menu"} actual={i} elegida={elegida}
          titulos={DIAPOSITIVAS.map((x) => x.titulo)} numeros={DIAPOSITIVAS.map((_, j) => romano(j + 1))}
          pintar={(j) => <Miniatura.Provider value><Estatico.Provider value><Lienzo i={j} escala={ESCALA_MINIATURA} /></Estatico.Provider></Miniatura.Provider>}
          ir={(j) => { ir(j); setPanel(null); }} cerrar={() => setPanel(null)} />
        <Cronometro inicio={inicio} limite={FIN_PREVISTO[i]} escala={escala} oscuro={!!DIAPOSITIVAS[i].oscura} comenzar={comenzar} />
      </div>
      </Direccion.Provider>
      </Estatico.Provider>
    </MotionConfig>
  );
}
