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

function Lienzo({ i, escala }: { i: number; escala: number }) {
  const diapo = DIAPOSITIVAS[i];
  return (
    <div className="lienzo" style={{ transform: `translate(-50%, -50%) scale(${escala})` }}>
      <section className={`lamina${diapo.portada ? " es-portada" : ""}`} aria-label={diapo.titulo}>
        <div className="marca">PIDS · Proyecto 3 · <b>Patinetes en Roma</b></div>
        <div className="numero">{String(i + 1).padStart(2, "0")} / {String(N).padStart(2, "0")}</div>
        <div className="contenido">{diapo.contenido(d)}</div>
        <BarraCapitulos i={i} />
      </section>
    </div>
  );
}

export function App() {
  const [i, setI] = useState(indiceDeRuta());
  const escala = useEscala();
  const toque = useRef<number | null>(null);

  const ir = useCallback(
    (n: number) => {
      const j = Math.min(Math.max(n, 0), N - 1);
      if (j === i) return;
      history.replaceState(null, "", `#/${j + 1}`);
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
            <Lienzo i={i} escala={escala} />
          </motion.div>
        </AnimatePresence>
      </div>
    </MotionConfig>
  );
}
