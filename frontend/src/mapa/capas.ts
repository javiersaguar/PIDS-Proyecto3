// Capas comunes de deck.gl: luces, mapa base de Roma y rótulos. Las usan el mapa 3D y los
// mapas de localización.
import { AmbientLight, DirectionalLight, LightingEffect, type Layer } from "@deck.gl/core";
import { PathLayer, SolidPolygonLayer, TextLayer } from "@deck.gl/layers";
import type { Base, Etiqueta, Punto } from "./datos";
import type { RGBA, Tema } from "./tema";

export const MATERIAL = { ambient: 0.5, diffuse: 0.65, shininess: 28, specularColor: [40, 40, 40] as [number, number, number] };
export const ENCIMA = { depthCompare: "always" as const, depthWriteEnabled: false };

export function luces(tema: Tema) {
  return new LightingEffect({
    ambiente: new AmbientLight({ color: [255, 255, 255], intensity: tema.luz }),
    sol: new DirectionalLight({ color: [255, 255, 255], intensity: 1.4, direction: [-2, -6, -3] }),
  });
}

export function capasBase(base: Base, tema: Tema): Layer[] {
  const linea = (id: string, data: Punto[][], color: RGBA, ancho: number) =>
    new PathLayer<Punto[]>({
      id: `base-${id}-${tema.nombre}`,
      data,
      getPath: (p) => p,
      getColor: color,
      getWidth: ancho,
      widthUnits: "pixels",
      widthMinPixels: ancho,
      capRounded: true,
      jointRounded: true,
    });
  return [
    new SolidPolygonLayer<Punto[][]>({
      id: `base-verde-${tema.nombre}`,
      data: base.verde,
      getPolygon: (p) => p,
      getFillColor: tema.verde,
    }),
    new SolidPolygonLayer<Punto[][]>({
      id: `base-agua-${tema.nombre}`,
      data: base.agua,
      getPolygon: (p) => p,
      getFillColor: tema.agua,
    }),
    linea("calles", base.calles, tema.calles, 0.6),
    linea("secundarias", base.secundarias, tema.secundarias, 0.9),
    linea("tren", base.tren, tema.tren, 1),
    linea("principales", base.principales, tema.principales, 1.4),
    linea("rapidas", base.vias_rapidas, tema.viasRapidas, 1.8),
    linea("murallas", base.murallas, tema.murallas, 1.4),
    linea("rios", base.rios, tema.rio, 3),
  ];
}

export function capaEtiquetas(etiquetas: Etiqueta[], tema: Tema, zoom: number): Layer {
  // Los barrios solo a partir de cierto zoom para no tapar los datos en la vista general.
  const visibles = etiquetas.filter((e) => e.tipo === "monumento" || zoom >= 12.9);
  return new TextLayer<Etiqueta>({
    id: `etiquetas-${tema.nombre}`,
    data: visibles,
    getText: (e) => e.nombre,
    getPosition: (e) => [e.lon, e.lat],
    getSize: (e) => (e.tipo === "monumento" ? 13 : 11.5),
    getColor: (e) => (e.tipo === "monumento" ? tema.monumento : tema.barrio),
    fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif',
    fontWeight: 600,
    characterSet: "auto",
    fontSettings: { sdf: true, fontSize: 64, buffer: 6 },
    outlineWidth: 4,
    outlineColor: tema.halo,
    billboard: true,
    sizeUnits: "pixels",
    getPixelOffset: [0, -2],
    parameters: ENCIMA,
    updateTriggers: { getColor: tema.nombre },
  });
}
