import type { RefObject } from "react";

// La escena completa mide 1920 × 1080. Durante la película se retiran los
// decorados y el vídeo ocupa el lienzo sin filtros ni escalado intermedio.
export function Sala({ fase, sencilla, hueco, portada }: {
  fase: string; sencilla: boolean; hueco: RefObject<HTMLDivElement | null>; portada: string;
}) {
  const abierta = fase === "abriendo" || fase === "viendo";
  return (
    <div className="sala" data-fase={fase} data-sencilla={sencilla || undefined} data-abierta={abierta || undefined} aria-hidden>
      <div className="palco">
        <div className="embocadura">
          <div className="marquesina">
            {Array.from({ length: 27 }, (_, i) => <i key={i} />)}
          </div>
          <div className="tablas" />
          <div className="candilejas" />
        </div>
        <div className="proyector" ref={hueco}><img className="demo-video" src={portada} alt="" /></div>
      </div>
      <svg className="butacas" viewBox="0 0 1920 210">
        {[0, 1, 2].map(f => (
          <g key={f} transform={`translate(${f % 2 ? -62 : 0} ${f * 51})`}>
            {Array.from({ length: 17 }, (_, i) => (
              <path key={i} d="M0 125V39Q0 0 57 0T114 39V125" transform={`translate(${i*123-68} ${55-0.8*(i-8)**2})`}
                stroke={["#9b5031", "#622b22", "#371b1d"][f]} strokeWidth="4" fill={["#41161b","#260f16","#100a10"][f]} />
            ))}
          </g>
        ))}
      </svg>
      {["izquierda", "derecha"].map(lado => <div key={lado} className={`cortinaje ${lado}`}>
        <div className="terciopelo">
          {Array.from({ length: 11 }, (_, i) => <i key={i} />)}
          <div className="galon" />
        </div>
      </div>)}
      <svg className="bambalina" viewBox="0 0 1920 230" preserveAspectRatio="none">
        <defs>
          <linearGradient id="pliegues" x2="0" y2="1">
            <stop stopColor="#20050e" /><stop offset=".23" stopColor="#90182a" />
            <stop offset=".6" stopColor="#4a0918" /><stop offset=".86" stopColor="#9b1e2e" />
            <stop offset="1" stopColor="#300711" />
          </linearGradient>
        </defs>
        {[-1,0,1,2,3].map(i => <g key={i} transform={`translate(${640*i} 0)`}>
          <path d="M-25 -10V55Q320 320 665 55V-10" fill="url(#pliegues)" stroke="#ce9655" strokeWidth="6"/>
          {[45,78,111].map((h,k)=><path key={k} d={`M-20 15Q320 ${h*2.35} 660 15`} stroke="#fd8660" strokeWidth="3" fill="none" opacity=".24" />)}
          <path d="M0 45Q320 287 640 45" stroke="#f3c475" fill="none" strokeWidth="2"/>
          <path d="M0 46L-13 110Q0 117 13 110Z" fill="#c09253"/><circle cy="42" r="13" fill="#f3d09a"/>
        </g>)}
      </svg>
    </div>
  );
}
