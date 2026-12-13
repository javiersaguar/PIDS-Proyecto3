import { useEffect, useRef } from "react";

type Tramo = { desde: number; capitulo: string };

export function Barra({ video, tramos, segundos, reloj }: {
  video: HTMLVideoElement; tramos: Tramo[]; segundos: number; reloj: (s: number) => string;
}) {
  const contenedor = useRef<HTMLDivElement>(null);
  const control = useRef<HTMLInputElement>(null);
  const etiqueta = useRef<HTMLOutputElement>(null);
  const relleno = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const pista = contenedor.current!, barra = control.current!, texto = etiqueta.current!;
    const duracion = () => Number.isFinite(video.duration) ? video.duration : segundos;
    let arrastrando = false, continuar = false, siguiente = 0, solicitud = 0;
    let ultimo = -1;
    const describir = (t: number) => {
      const cap = tramos.findLast(c => c.desde <= t) ?? tramos[0];
      return `${reloj(t)} / ${reloj(duracion())} · ${cap.capitulo}`;
    };
    const marcar = (t: number) => {
      pista.style.setProperty("--marca", `${100 * t / duracion()}%`);
      texto.textContent = describir(t);
    };
    const dibujar = (t: number) => {
      const fraccion = t / duracion();
      pista.style.setProperty("--punto", `${fraccion * 100}%`);
      relleno.current!.style.transform = `scaleX(${fraccion})`;
      if (Math.floor(t) !== ultimo) {
        ultimo = Math.floor(t);
        barra.setAttribute("aria-valuetext", describir(t));
      }
    };
    const actualizar = () => {
      if (arrastrando) return;
      if (barra.max !== String(duracion())) barra.max = String(duracion());
      barra.value = String(video.currentTime);
      dibujar(video.currentTime);
    };
    const conFotogramas = typeof video.requestVideoFrameCallback === "function";
    const seguir = () => {
      actualizar();
      solicitud = video.requestVideoFrameCallback(seguir);
    };
    const apuntar = (e: PointerEvent) => {
      if (arrastrando) return;
      const r = pista.getBoundingClientRect();
      marcar(Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * duracion());
    };
    const empezar = (e: PointerEvent) => {
      if (e.button !== 0 || !e.isPrimary) return;
      barra.setPointerCapture(e.pointerId);
      continuar = !video.paused;
      arrastrando = true;
      pista.dataset.arrastre = "";
      video.pause();
      marcar(barra.valueAsNumber);
    };
    const cambiar = () => {
      const t = barra.valueAsNumber;
      dibujar(t);
      marcar(t);
      // Mientras se arrastra solo se pide otra imagen si terminó la anterior.
      // Al soltar siempre se busca la posición exacta.
      if (!arrastrando || (!video.seeking && performance.now() >= siguiente)) {
        // Al pasar por el borde derecho durante un arrastre, no disparar
        // el cierre hasta soltar la barra.
        video.currentTime = arrastrando ? Math.min(t, duracion() - 1 / 30) : t;
        siguiente = performance.now() + 90;
      }
    };
    const soltar = () => {
      if (!arrastrando) return;
      arrastrando = false;
      delete pista.dataset.arrastre;
      video.currentTime = barra.valueAsNumber;
      if (continuar && video.currentTime < duracion()) void video.play().catch(() => {});
      barra.blur();
    };
    const foco = () => marcar(barra.valueAsNumber);
    actualizar();
    if (conFotogramas) solicitud = video.requestVideoFrameCallback(seguir);
    video.addEventListener("timeupdate", actualizar);
    video.addEventListener("seeked", actualizar);
    barra.addEventListener("pointerdown", empezar);
    barra.addEventListener("pointermove", apuntar);
    barra.addEventListener("input", cambiar);
    barra.addEventListener("focus", foco);
    barra.addEventListener("lostpointercapture", soltar);
    barra.addEventListener("pointerup", soltar);
    barra.addEventListener("pointercancel", soltar);
    return () => {
      if (conFotogramas) video.cancelVideoFrameCallback(solicitud);
      video.removeEventListener("timeupdate", actualizar);
      video.removeEventListener("seeked", actualizar);
      barra.removeEventListener("pointerdown", empezar);
      barra.removeEventListener("pointermove", apuntar);
      barra.removeEventListener("input", cambiar);
      barra.removeEventListener("focus", foco);
      barra.removeEventListener("lostpointercapture", soltar);
      barra.removeEventListener("pointerup", soltar);
      barra.removeEventListener("pointercancel", soltar);
    };
  }, [video, tramos, segundos, reloj]);

  return <div ref={contenedor} className="cine-progreso" onClick={e => e.stopPropagation()}>
    <div ref={relleno} className="cine-progreso-relleno" />
    {tramos.slice(1).map(t => <span key={t.desde} style={{ left: `${100 * t.desde / segundos}%` }} />)}
    <i />
    <output ref={etiqueta} aria-hidden />
    <input ref={control} type="range" min="0" max={segundos} step="0.1" aria-label="Posición en la demo" />
  </div>;
}
