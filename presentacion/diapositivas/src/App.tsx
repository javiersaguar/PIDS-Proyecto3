// Presentación: una lámina a pantalla completa con flechas, espacio, clic o deslizando.
// Con ?imprimir se dibujan todas seguidas y sin animación (para imprimir desde el navegador).
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "motion/react";
import { Estatico } from "./animacion";
import DATOS from "./datos.json";
import { CAPITULOS, DIAPOSITIVAS } from "./diapositivas";
import type { Datos } from "./tipos";

// Las cifras van dentro de la compilación (las reúne scripts/datos.mjs), así el HTML se abre sin servidor.
const { sol, ...recarga } = DATOS.recarga;
const d: Datos = { ...DATOS, recarga: { ...recarga, sol: [sol[0], sol[1]] } };

const IMPRIMIR = new URLSearchParams(location.search).has("imprimir");
const N = DIAPOSITIVAS.length;
// Número de lámina en romanos: la presentación va de Roma.
const ROMANOS: [number, string][] = [[10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
function romano(n: number): string {
  let r = "";
  for (const [v, l] of ROMANOS) while (n >= v) { r += l; n -= v; }
  return r;
}

const indiceDeRuta = () => Math.min(Math.max(Number(location.hash.replace("#/", "")) || 1, 1), N) - 1;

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

// Barra de capítulos: el activo se marca y su pista se llena según la lámina dentro del capítulo.
function BarraCapitulos({ i }: { i: number }) {
  const actual = DIAPOSITIVAS[i].capitulo;
  return (
    <nav className="capitulos" aria-label="Capítulos">
      {CAPITULOS.map((c) => {
        const laminas = DIAPOSITIVAS.map((x, j) => [x, j] as const).filter(([x]) => x.capitulo === c);
        const k = laminas.findIndex(([, j]) => j === i);
        const hecho = laminas.length && laminas[laminas.length - 1][1] < i;
        const llenado = hecho ? 1 : k >= 0 ? (k + 1) / laminas.length : 0;
        return (
          <div key={c} className={`capitulo${c === actual ? " activo" : ""}`}>
            <span>{c}</span>
            <div className="pista"><i style={{ transform: `scaleX(${llenado})` }} /></div>
          </div>
        );
      })}
    </nav>
  );
}

// Telón rojo que cruza la lámina al empezar un capítulo nuevo, con el nombre del capítulo.
function Telon({ capitulo, n }: { capitulo: string; n: number }) {
  return (
    <motion.div
      className="telon"
      aria-hidden
      initial={{ clipPath: "inset(0 100% 0 0)" }}
      animate={{ clipPath: ["inset(0 100% 0 0)", "inset(0 0% 0 0)", "inset(0 0% 0 0)", "inset(0 0% 0 100%)"] }}
      transition={{ duration: 1.5, times: [0, 0.32, 0.62, 1], ease: [0.76, 0, 0.24, 1] }}
    >
      <small>Capítulo {romano(n)}</small>
      <b>{capitulo}</b>
    </motion.div>
  );
}

function Lienzo({ i, escala, desde }: { i: number; escala: number; desde?: number }) {
  const diapo = DIAPOSITIVAS[i];
  const nuevoCapitulo = !IMPRIMIR && desde !== undefined && i > desde && DIAPOSITIVAS[desde].capitulo !== diapo.capitulo;
  const fantasma = diapo.fondo?.(d);
  return (
    <div className="lienzo" style={{ transform: `translate(-50%, -50%) scale(${escala})` }}>
      <section className={`lamina${diapo.portada ? " es-portada" : ""}${diapo.oscura ? " oscura" : ""}`} aria-label={diapo.titulo}>
        {fantasma && (
          <motion.p className="fantasma" aria-hidden initial={IMPRIMIR ? false : { opacity: 0, x: 120 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 2.4, ease: [0.22, 1, 0.36, 1] }}>
            {fantasma}
          </motion.p>
        )}
        <motion.div className="progreso" style={{ width: "100%" }} initial={IMPRIMIR ? false : { scaleX: i / N }} animate={{ scaleX: (i + 1) / N }} transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }} />
        <div className="marca">Roma · febrero de 2021 · <b>Patinetes con estación</b></div>
        <div className="numero">{romano(i + 1)}<small>/ {romano(N)}</small></div>
        {diapo.pregunta && (
          <motion.p className="pregunta" initial={IMPRIMIR ? false : { opacity: 0, x: -24 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.6 }}>
            {diapo.pregunta}
          </motion.p>
        )}
        <div className="contenido">{diapo.contenido(d)}</div>
        <BarraCapitulos i={i} />
      </section>
      {nuevoCapitulo && <Telon capitulo={diapo.capitulo} n={CAPITULOS.indexOf(diapo.capitulo) + 1} />}
    </div>
  );
}

export function App() {
  const [i, setI] = useState(indiceDeRuta());
  const anterior = useRef<number | undefined>(undefined);
  const escala = useEscala();
  const toque = useRef<number | null>(null);

  const ir = useCallback(
    (n: number) => {
      const j = Math.min(Math.max(n, 0), N - 1);
      if (j === i) return;
      history.replaceState(null, "", `#/${j + 1}`);
      anterior.current = i;
      setI(j);
    },
    [i],
  );

  useEffect(() => {
    if (IMPRIMIR) return;
    const tecla = (e: KeyboardEvent) => {
      if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(e.key)) ir(i + 1);
      else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(e.key)) ir(i - 1);
      else if (e.key === "Home") ir(0);
      else if (e.key === "End") ir(N - 1);
      else if (e.key === "f") document.documentElement.requestFullscreen?.();
    };
    const ruta = () => setI(indiceDeRuta());
    addEventListener("keydown", tecla);
    addEventListener("hashchange", ruta);
    return () => {
      removeEventListener("keydown", tecla);
      removeEventListener("hashchange", ruta);
    };
  }, [i, ir]);

  useEffect(() => {
    document.documentElement.classList.toggle("imprimir", IMPRIMIR);
  }, []);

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
        {/* Cambio de lámina: un fundido corto, sin desplazamientos; lo que se mueve es el contenido. */}
        <AnimatePresence mode="wait" initial={false}>
          <motion.div key={i} className="capa" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.3, ease: "easeOut" }}>
            <Lienzo i={i} escala={escala} desde={anterior.current} />
          </motion.div>
        </AnimatePresence>
      </div>
    </MotionConfig>
  );
}
