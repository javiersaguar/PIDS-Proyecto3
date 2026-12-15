// La proyección de la XIII usa un único vídeo a tamaño de lienzo. La cuenta
// precede a la apertura del telón y la retirada deja el último fotograma a la vista.
import { Sala } from "./teatro";
import { Barra } from "./barra";
import { useContext, useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore, type MouseEvent, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { IMPRIMIR, Miniatura, Repite, SIN_EFECTOS, SUAVE, useDireccion, useEstatico } from "./animacion";
import DATOS from "./datos.json";
import portada from "./imagenes/demo-portada.jpg";
import SondaLocal from "./sonda-local.ts?worker&inline";

export const TRAMOS = DATOS.demo.tramos;
const DURACION = DATOS.demo.duracion;
export const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
// «3 · Jornada» → ["3", "Jornada"]
const partes = (capitulo: string) => capitulo.split(" · ");

// ——— Estado compartido con el guion del presentador (tecla G) ———
// El segundo del vídeo que está en pantalla (−1 si no se está viendo) y si falta el fichero.
let estado = { tiempo: -1, sinVideo: false };
const oyentes = new Set<() => void>();
function cambiar(nuevo: Partial<typeof estado>) {
  estado = { ...estado, ...nuevo };
  oyentes.forEach((avisar) => avisar());
}
function suscribir(avisar: () => void) {
  oyentes.add(avisar);
  return () => void oyentes.delete(avisar);
}
export const useTiempoDemo = () => useSyncExternalStore(suscribir, () => estado.tiempo);
const useSinVideo = () => useSyncExternalStore(suscribir, () => estado.sinVideo);

// Si hay tiempo antes de la demo, guardamos el MP4 entero en la página.
// Así el navegador puede buscar cualquier capítulo incluso si se corta la red.
let copia: string | undefined;
let descarga: AbortController | undefined;
export function prepararDemo() {
  if (video || descarga || !/^https?:$/.test(location.protocol)) return;
  descarga = new AbortController();
  void fetch("demo.mp4", { signal: descarga.signal }).then(async respuesta => {
    if (respuesta.status !== 200 || !respuesta.headers.get("content-type")?.startsWith("video/mp4")) return;
    const archivo = await respuesta.blob();
    if (!video && archivo.size) copia = URL.createObjectURL(archivo);
  }).catch(() => {
    // Si se salta directamente a la demo, se usa la carga nativa por tramos.
  });
}

// Un único vídeo, también al repetir la lámina con R. La copia local dura
// lo mismo que la presentación y se libera al cerrar la página.
let video: HTMLVideoElement | undefined;
function elVideo() {
  if (video) return video;
  descarga?.abort();
  const v = document.createElement("video");
  v.className = "demo-video";
  v.muted = v.defaultMuted = true;
  v.playsInline = true;
  v.preload = "auto";
  // El fichero se guarda una sola vez, en public/. La compilación lo deja junto al HTML (en la web
  // publicada, o en una memoria USB con los dos ficheros) y presentacion/presentacion.html lo
  // encuentra en las fuentes. El navegador prueba las rutas en orden.
  const rutas = ["demo.mp4", "diapositivas/public/demo.mp4"];
  if (location.protocol === "file:" && location.pathname.endsWith("/presentacion/presentacion.html")) rutas.reverse();
  if (copia) rutas.unshift(copia);
  rutas.forEach((ruta, k) => {
    const fuente = document.createElement("source");
    fuente.src = ruta;
    fuente.type = "video/mp4";
    if (k === rutas.length - 1) fuente.addEventListener("error", () => cambiar({ sinVideo: true }));
    v.append(fuente);
  });
  return (video = v);
}
export const precargarDemo = () => void elVideo();

// ——— Lámina ———
// `reserva` es lo que enseña el mapa en vivo si no hay mapa que cargar (sin red): el plano de la red.
export function DemoCine({ reserva }: { reserva?: ReactNode }) {
  const quieto = IMPRIMIR || useContext(Miniatura);
  const sinVideo = useSinVideo();
  const [enVivo, setEnVivo] = useState(false);

  useEffect(() => {
    if (quieto) return;
    const tecla = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() !== "m" || e.altKey || e.ctrlKey || e.metaKey || e.defaultPrevented) return;
      e.preventDefault();
      setEnVivo((v) => !v);
    };
    addEventListener("keydown", tecla);
    return () => removeEventListener("keydown", tecla);
  }, [quieto]);

  if (!quieto && (sinVideo || enVivo))
    return <DemoEnVivo reserva={reserva} volver={sinVideo ? undefined : () => setEnVivo(false)} />;
  return <Cine quieto={quieto} />;
}

type Fase = "reposo" | "abriendo" | "cuenta" | "viendo" | "fundiendo" | "cerrando";
const APAGADA: Fase[] = ["abriendo", "cuenta", "viendo", "fundiendo"];

function Cine({ quieto }: { quieto: boolean }) {
  const estatico = useEstatico();
  const sentido = useDireccion();
  const repite = useContext(Repite);
  // El modo ligero y la preferencia del sistema conservan solo el fundido.
  const fundido = SIN_EFECTOS || !!useReducedMotion();
  const marco = useRef<HTMLDivElement>(null);
  const hueco = useRef<HTMLDivElement>(null);
  const [lamina, setLamina] = useState<HTMLElement | null>(null);
  const [fase, setFaseEstado] = useState<Fase>("reposo");
  const faseActual = useRef<Fase>("reposo");
  const auto = useRef<number | undefined>(undefined);
  const [pausa, setPausa] = useState(false);
  const [visto, setVisto] = useState(false);
  const relojes = useRef<number[]>([]);

  const setFase = (f: Fase) => {
    faseActual.current = f;
    setFaseEstado(f);
  };
  const programar = (ms: number, accion: () => void) => void relojes.current.push(window.setTimeout(accion, ms));
  const cancelar = () => {
    relojes.current.forEach(clearTimeout);
    relojes.current = [];
  };

  const acciones = useRef({ abrir: (_desde?: number) => {}, terminar: () => {}, alternar: () => {} });
  acciones.current = {
    abrir(desde = 0) {
      if (faseActual.current !== "reposo") return;
      clearTimeout(auto.current);
      cancelar();
      const v = elVideo();
      v.pause();
      v.currentTime = desde;
      setPausa(false);
      const entrar = () => {
        setFase("abriendo");
        programar(fundido ? 310 : 1780, () => {
          setFase("viendo");
          v.play().catch(() => { if (v.paused) setPausa(true); });
        });
      };
      if (fundido || desde > 0) return entrar();
      setFase("cuenta");
      programar(1550, entrar);
    },
    terminar() {
      if (!APAGADA.includes(faseActual.current) || faseActual.current === "fundiendo") return;
      cancelar();
      const v = elVideo();
      v.pause();
      const viaje = !fundido && faseActual.current !== "cuenta";
      setFase("fundiendo");
      programar(viaje ? 1570 : 0, () => {
        setFase("cerrando");
        programar(340, () => {
          v.currentTime = 0;
          setFase("reposo");
          setVisto(true);
        });
      });
    },
    alternar() {
      const v = elVideo();
      if (v.paused) v.play().catch(() => {});
      else v.pause();
      setPausa(v.paused);
    },
  };

  useLayoutEffect(() => {
    if (!quieto && marco.current) setLamina(marco.current.closest<HTMLElement>(".lamina"));
  }, [quieto]);

  useLayoutEffect(() => {
    if (!lamina || !hueco.current || quieto) return;
    const v = elVideo();
    hueco.current.append(v);
    const alAcabar = () => acciones.current.terminar();
    const estadoPausa = () => setPausa(v.paused && !v.ended);
    v.addEventListener("ended", alAcabar);
    v.addEventListener("pause", estadoPausa);
    v.addEventListener("playing", estadoPausa);
    return () => {
      cancelar();
      v.removeEventListener("ended", alAcabar);
      v.removeEventListener("pause", estadoPausa);
      v.removeEventListener("playing", estadoPausa);
      v.pause();
      v.currentTime = 0;
      v.remove();
      cambiar({ tiempo: -1 });
    };
  }, [quieto, lamina]);

  // Arranca solo al llegar avanzando o con R; al volver desde el cierre se queda quieta.
  // Antes deja leer el titular y, si se abre capítulo, espera a que se retire el telón.
  useEffect(() => {
    if (quieto || !lamina || (sentido !== 1 && !repite)) return;
    const telon = lamina.parentElement?.querySelector(".telon");
    auto.current = window.setTimeout(() => acciones.current.abrir(), telon ? 3500 : 1900);
    return () => clearTimeout(auto.current);
    // Solo al montarse la lámina.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lamina]);

  // Mientras se ve, el guion del presentador sigue al vídeo.
  useEffect(() => {
    if (fase !== "viendo") return;
    const v = elVideo();
    const avisar = () => cambiar({ tiempo: v.currentTime });
    avisar();
    v.addEventListener("timeupdate", avisar);
    v.addEventListener("seeked", avisar);
    return () => {
      v.removeEventListener("timeupdate", avisar);
      v.removeEventListener("seeked", avisar);
      cambiar({ tiempo: -1 });
    };
  }, [fase]);

  // Separar espera de datos, pausa deliberada y atasco del decodificador.
  // Se comprueban tanto el reloj como los fotogramas que llegan al compositor.
  useEffect(() => {
    if (fase !== "viendo") return;
    const v = elVideo();
    let avance = performance.now(), imagen = avance, posicion = v.currentTime;
    let id = 0, intentos = 0;
    const nuevo = () => {
      imagen = performance.now();
      id = v.requestVideoFrameCallback(nuevo);
    };
    const medir = typeof v.requestVideoFrameCallback === "function";
    if (medir) id = v.requestVideoFrameCallback(nuevo);
    const hayDatos = () => {
      if (v.readyState < 3 || v.seeking) imagen = avance = performance.now();
    };
    v.addEventListener("progress", hayDatos);
    const vigilar = window.setInterval(() => {
      const ahora = performance.now();
      if (v.paused || v.ended || document.hidden) {
        imagen = avance = ahora;
        intentos = 0;
        return;
      }
      if (Math.abs(v.currentTime - posicion) > .01) {
        if (!medir || ahora - imagen < 550) intentos = 0;
        posicion = v.currentTime;
        avance = ahora;
      }
      // Durante una búsqueda o una descarga lenta esperamos mientras sigan
      // llegando datos. Evitamos encadenar nuevas peticiones al servidor.
      const limite = v.seeking || v.readyState < 3 ? 8000 : 1250;
      if (ahora - avance < limite && (!medir || ahora - imagen < limite)) return;
      // Una búsqueda precisa vuelve a pedir la misma imagen sin omitir segundos.
      // Solo si se repite el atasco se recarga la fuente en el mismo instante.
      imagen = avance = ahora;
      const t = v.currentTime;
      if (++intentos === 2) v.load();
      if (intentos > 2) {
        v.pause();
        return;
      }
      v.currentTime = t;
      void v.play().catch(() => { if (v.paused) setPausa(true); });
    }, 350);
    return () => {
      clearInterval(vigilar);
      v.removeEventListener("progress", hayDatos);
      if (medir) v.cancelVideoFrameCallback(id);
    };
  }, [fase]);

  // Con las luces apagadas el teclado y los clics son del vídeo: no pasan de lámina. Siguen
  // funcionando las ayudas del presentador (guion, menú, reloj, pantalla completa y repetir).
  useEffect(() => {
    if (quieto || fase === "reposo") return;
    const enPanel = (e: Event) => e.target instanceof Element && !!e.target.closest(".panel-guion, .menu-laminas");
    const tecla = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey || ["g", "d", "c", "f", "r"].includes(e.key.toLowerCase())) return;
      if (document.querySelector(".menu-laminas") || (e.key === "Escape" && document.querySelector(".panel-guion"))) return;
      if (e.target instanceof HTMLInputElement && e.target.type === "range" &&
        ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End", "PageUp", "PageDown"].includes(e.key)) return;
      if (e.key === "Tab") return;
      e.preventDefault();
      if (e.repeat) return;
      const f = faseActual.current;
      const adelante = ["ArrowRight", "ArrowDown", "PageDown", "Enter", "Escape"].includes(e.key);
      if (f === "viendo") {
        const v = elVideo();
        if (e.key === " " || e.key.toLowerCase() === "k") acciones.current.alternar();
        else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(e.key)) v.currentTime = Math.max(0, v.currentTime - 5);
        else if (adelante) acciones.current.terminar();
      } else if (adelante) acciones.current.terminar();
    };
    const clic = (e: Event) => {
      if (enPanel(e) || (e.target instanceof Element && e.target.closest(".cine-progreso"))) return;
      e.stopPropagation();
      if (faseActual.current === "viendo") acciones.current.alternar();
    };
    const toque = (e: Event) => void (enPanel(e) || e.stopPropagation());
    addEventListener("keydown", tecla, true);
    addEventListener("click", clic, true);
    addEventListener("touchstart", toque, true);
    addEventListener("touchend", toque, true);
    return () => {
      removeEventListener("keydown", tecla, true);
      removeEventListener("click", clic, true);
      removeEventListener("touchstart", toque, true);
      removeEventListener("touchend", toque, true);
    };
  }, [quieto, fase]);

  const botonPlay = (
    <>
      <span className="demo-play-boton" aria-hidden>
        <svg viewBox="0 0 24 24"><path d="M8.5 5.5v13l10-6.5z" /></svg>
      </span>
      <span>{visto ? "Ver otra vez" : "Ver la demo"}</span>
    </>
  );
  const entrada = (retardo: number) => (estatico ? { initial: false as const } : {
    initial: { opacity: 0, x: sentido * 60 },
    transition: { duration: 0.8, delay: retardo, ease: SUAVE },
  });

  return (
    <div className="demo-cuerpo">
      <div className="demo-programa">
        <motion.p className="demo-programa-titulo" {...entrada(0.5)} animate={{ opacity: 1, x: 0 }}>
          Recorrido por el mapa 3D · {mmss(DURACION)}
        </motion.p>
        <ol>
          {TRAMOS.map((t, k) => {
            const [n, nombre] = partes(t.capitulo);
            const fila = (
              <>
                <span className="demo-programa-n">{n}</span>
                <b>{nombre}</b>
                <time>
                  <svg viewBox="0 0 24 24" aria-hidden><path d="M8.5 5.5v13l10-6.5z" /></svg>
                  {mmss(t.desde)}
                </time>
              </>
            );
            return (
              <motion.li key={k} {...entrada(0.6 + 0.07 * k)} animate={{ opacity: 1, x: 0 }}>
                {/* En las miniaturas la lámina ya es un botón: ahí la fila es solo texto. */}
                {quieto ? <span className="demo-programa-ir">{fila}</span> : (
                  <button type="button" className="demo-programa-ir" aria-label={`Ver la demo desde ${nombre}, ${mmss(t.desde)}`}
                    onClick={(e: MouseEvent<HTMLButtonElement>) => {
                      // Que no cuente como clic para cambiar de lámina y, si fue con el ratón, que Intro
                      // y Espacio vuelvan a ser del presentador al acabar.
                      e.stopPropagation();
                      if (e.detail) e.currentTarget.blur();
                      acciones.current.abrir(t.desde);
                    }}>
                    {fila}
                  </button>
                )}
              </motion.li>
            );
          })}
        </ol>
      </div>

      <motion.div ref={marco} className="demo-pantalla" initial={estatico ? false : { opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }} transition={{ duration: .7, ease: SUAVE }}>
        <img className="demo-video" src={portada} alt="" />
        {quieto ? (
          // En las miniaturas la lámina ya está dentro de un botón: el de reproducir es solo dibujo.
          <div className="demo-play" aria-hidden>{botonPlay}</div>
        ) : (
          <motion.button type="button" className="demo-play" initial={false}
            animate={{ opacity: fase === "reposo" ? 1 : 0 }} transition={{ duration: 0.25 }}
            style={{ pointerEvents: fase === "reposo" ? "auto" : "none" }}
            onClick={(e: MouseEvent) => {
              e.stopPropagation();
              acciones.current.abrir();
            }}>
            {botonPlay}
          </motion.button>
        )}
      </motion.div>

      {lamina && !quieto && createPortal(
        <>
          <Sala fase={fase} sencilla={fundido} hueco={hueco} portada={portada} />
          <AnimatePresence>{fase === "cuenta" && <CuentaAtras key="cuenta" />}</AnimatePresence>
          <AnimatePresence>{fase === "viendo" && <Mandos key="mandos" pausa={pausa} />}</AnimatePresence>
        </>,
        lamina,
      )}
    </div>
  );
}

// Cuenta atrás de las colas de película: 3, 2, 1, con la aguja que barre cada número.
function CuentaAtras() {
  const [n, setN] = useState(3);
  useEffect(() => {
    const relojes = [setTimeout(() => setN(2), 500), setTimeout(() => setN(1), 1000)];
    return () => relojes.forEach(clearTimeout);
  }, []);
  const r = 190;
  const vuelta = 2 * Math.PI * r;
  return (
    <motion.div className="cine-cuenta" aria-hidden initial={{ opacity: 0 }} animate={{ opacity: 1 }}
      exit={{ opacity: 0, transition: { duration: 0.05 } }} transition={{ duration: 0.12 }}>
      <svg viewBox="-960 -540 1920 1080">
        {/* Círculo con un trazo tan ancho como su diámetro: al recorrerse, dibuja un sector. */}
        <motion.circle key={n} className="cuenta-sector" r={r} strokeWidth={2 * r} transform="rotate(-90)"
          strokeDasharray={vuelta} initial={{ strokeDashoffset: vuelta }} animate={{ strokeDashoffset: 0 }}
          transition={{ duration: 0.5, ease: "linear" }} />
        <line className="cuenta-cruz" x1={-960} x2={960} />
        <line className="cuenta-cruz" y1={-540} y2={540} />
        <circle className="cuenta-aro" r={330} />
        <circle className="cuenta-aro" r={390} />
        <text className="cuenta-numero" dy="0.35em">{n}</text>
      </svg>
    </motion.div>
  );
}

// Sobre el vídeo: el capítulo que empieza, la barra de progreso con sus marcas y el aviso de pausa.
function Mandos({ pausa }: { pausa: boolean }) {
  const t = useTiempoDemo();

  let actual = 0;
  TRAMOS.forEach((x, k) => void (t >= x.desde && (actual = k)));
  const rotulo = t >= 0 && t - TRAMOS[actual].desde < 3.2 ? actual : -1;

  return (
    <motion.div className="cine-mandos" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
      transition={{ duration: 0.3 }}>
      <AnimatePresence>
        {rotulo >= 0 && (
          <motion.div key={rotulo} className="cine-rotulo"
            initial={{ opacity: 0, clipPath: "inset(0% 100% 0% 0%)" }} animate={{ opacity: 1, clipPath: "inset(0% 0% 0% 0%)" }}
            exit={{ opacity: 0, transition: { duration: 0.35 } }} transition={{ duration: 0.6, delay: 0.3, ease: SUAVE }}>
            <small>Capítulo {partes(TRAMOS[rotulo].capitulo)[0]} de {TRAMOS.length}</small>
            <b>{partes(TRAMOS[rotulo].capitulo)[1]}</b>
          </motion.div>
        )}
      </AnimatePresence>
      <AnimatePresence>
        {pausa && (
          <motion.div className="cine-pausa" initial={{ opacity: 0, scale: 0.94 }} animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.94 }} transition={{ duration: 0.2, ease: SUAVE }}>
            <svg viewBox="0 0 24 24"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z" /></svg>
            En pausa
          </motion.div>
        )}
      </AnimatePresence>
      <Barra video={elVideo()} tramos={TRAMOS} segundos={DURACION} reloj={mmss} />
    </motion.div>
  );
}

// Para el guion del presentador (tecla G): los tramos del vídeo, con el que está en pantalla resaltado.
export function TramosDemo() {
  const t = useTiempoDemo();
  const marcado = useRef<HTMLLIElement>(null);
  let actual = -1;
  if (t >= 0) TRAMOS.forEach((x, k) => void (t >= x.desde && (actual = k)));
  // Entre llaves: el navegador devuelve una promesa al desplazar y un efecto solo puede devolver su limpieza.
  useEffect(() => {
    marcado.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [actual]);
  return (
    <>
      <ol className="panel-tramos">
        {TRAMOS.map((x, k) => (
          <li key={k} ref={k === actual ? marcado : undefined} data-actual={k === actual ? "" : undefined}>
            <span>{mmss(x.desde)} · {x.capitulo}</span>
            <p>{x.dice}</p>
          </li>
        ))}
      </ol>
      <p className="panel-teclas">Espacio pausa · ← 5 s atrás · → o Esc termina · R otra vez · M mapa en vivo</p>
    </>
  );
}

// ——— Mapa en vivo (tecla M) ———
// Usa la compilación local de la web si está servida (npm --prefix frontend run preview -- --host
// 127.0.0.1), que va más fluida y no necesita conexión; si no responde, la web publicada.
// Dentro del marco, el teclado y el ratón controlan el mapa (← → capítulos, espacio reloj);
// «Volver a las láminas» devuelve el teclado a la presentación.
const RUTA = "?sin-ayuda#/mapa/demanda";
const LOCAL = "http://127.0.0.1:4173/";
const WEB = "https://javiersaguar.github.io/PIDS-Proyecto3/";

// undefined mientras se busca el mapa, null si tampoco hay una copia disponible sin red.
function useOrigen(activo: boolean): string | null | undefined {
  const [origen, setOrigen] = useState<string | null>();
  useEffect(() => {
    if (!activo) return;
    let cancelar: () => void;
    const buscar = () => {
      cancelar?.();
      setOrigen(undefined);
      // El servidor del aula puede responder por bucle local incluso con el wifi apagado.
      const sonda = new SondaLocal();
      const terminar = (local: boolean) => {
        cancelar();
        setOrigen(local ? LOCAL + RUTA : navigator.onLine ? WEB + RUTA : null);
      };
      const espera = window.setTimeout(() => terminar(false), 1200);
      cancelar = () => {
        clearTimeout(espera);
        sonda.onmessage = null;
        sonda.onerror = null;
        sonda.terminate();
      };
      sonda.onmessage = ({ data }: MessageEvent<boolean>) => terminar(data);
      sonda.onerror = () => terminar(false);
      sonda.postMessage(LOCAL);
    };
    buscar();
    addEventListener("online", buscar);
    addEventListener("offline", buscar);
    return () => {
      cancelar();
      removeEventListener("online", buscar);
      removeEventListener("offline", buscar);
    };
  }, [activo]);
  return origen;
}

// Los clics en los controles de la demo no deben pasar de lámina.
const sinPasar = (f?: () => void) => (e: MouseEvent) => {
  e.stopPropagation();
  f?.();
};

// `volver` (si hay vídeo) añade el botón para cambiar del mapa al vídeo, igual que la tecla M.
function DemoEnVivo({ reserva, volver }: { reserva?: ReactNode; volver?: () => void }) {
  const estatico = useEstatico();
  const origen = useOrigen(!estatico);
  const [ampliada, setAmpliada] = useState(false);

  useEffect(() => {
    if (!ampliada) return;
    const salir = (e: KeyboardEvent) => e.key === "Escape" && setAmpliada(false);
    addEventListener("keydown", salir);
    return () => removeEventListener("keydown", salir);
  }, [ampliada]);

  const alVideo = volver && <button type="button" onClick={sinPasar(volver)}>Volver al vídeo</button>;

  if (estatico || origen === null)
    return (
      <div className="demo-caja" onClick={sinPasar()}>
        <div className="demo-marco vacio con-reserva">
          <span>Mapa 3D en vivo (#/mapa)</span>
          {reserva && <div className="reserva-mapa" aria-hidden>{reserva}</div>}
        </div>
        {alVideo && <div className="demo-barra"><span />{alVideo}</div>}
      </div>
    );

  const soltar = () => {
    setAmpliada(false);
    (document.activeElement as HTMLElement | null)?.blur();
    window.focus();
  };

  return (
    <div className={`demo-caja${ampliada ? " ampliada" : ""}`} onClick={sinPasar()}>
      {origen ? (
        <iframe className="demo-marco" src={origen} title="Mapa 3D de la demo" allow="fullscreen" />
      ) : (
        <div className="demo-marco vacio">Buscando el mapa…</div>
      )}
      <div className="demo-barra">
        <span />
        {alVideo}
        <button type="button" onClick={sinPasar(() => setAmpliada(!ampliada))}>{ampliada ? "Reducir" : "Ampliar"}</button>
        <button type="button" onClick={sinPasar(soltar)}>Volver a las láminas</button>
      </div>
    </div>
  );
}
