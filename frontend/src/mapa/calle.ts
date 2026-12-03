// Vista de calle del mapa 3D: edificios y árboles de OpenStreetMap alrededor de las estaciones
// (los exporta movilidad/edificios_web.py) y una maqueta a escala de cada estación.
// La maqueta sigue las hipótesis de T51 y T55: marquesina de 2,5 m de alto y 2,5 m de fondo,
// un anclaje cada 0,8 m, y en la estación de la fase 3, su módulo inclinado y su batería.
import type { Layer } from "@deck.gl/core";
import { ColumnLayer, ScatterplotLayer, SolidPolygonLayer, TextLayer } from "@deck.gl/layers";
import type { Punto } from "./datos";
import { ENCIMA, MATERIAL } from "./capas";
import { conAlfa, type RGBA, type Tema } from "./tema";

export type Edificio = { h: number; anillos: Punto[][]; c: Punto };
export type Edificios = {
  edificios: Edificio[];
  arboles: Punto[];
  arbol: { altura_m: number; radio_m: number };
  alturas: { por_planta_m: number; mediana_plantas: number; origen: Record<string, number> };
  atribucion: string;
};

type EdificiosCodificados = Omit<Edificios, "edificios" | "arboles"> & {
  origen: Punto; escala: number; edificios: [number, ...number[][]][]; arboles: number[];
};

let cache: Promise<Edificios> | null = null;

export function cargarEdificios(): Promise<Edificios> {
  cache ??= fetch(`${import.meta.env.BASE_URL}estaciones/edificios.json`)
    .then((r) => {
      if (!r.ok) throw new Error(`No se pudieron leer los edificios (${r.status})`);
      return r.json() as Promise<EdificiosCodificados>;
    })
    .then((b) => {
      const [x0, y0] = b.origen;
      const e = b.escala;
      const anillo = (plano: number[]): Punto[] => {
        const p: Punto[] = [];
        for (let i = 0; i < plano.length; i += 2) p.push([x0 + plano[i] * e, y0 + plano[i + 1] * e]);
        return p;
      };
      const edificios = b.edificios.map(([h, ...anillos]) => {
        const exterior = anillo(anillos[0]);
        const c: Punto = [0, 0];
        for (const p of exterior) { c[0] += p[0] / exterior.length; c[1] += p[1] / exterior.length; }
        return { h: h / 10, anillos: [exterior, ...anillos.slice(1).map(anillo)], c };
      });
      const arboles: Punto[] = [];
      for (let i = 0; i < b.arboles.length; i += 2) arboles.push([x0 + b.arboles[i] * e, y0 + b.arboles[i + 1] * e]);
      return { edificios, arboles, arbol: b.arbol, alturas: b.alturas, atribucion: b.atribucion };
    })
    .catch((error) => {
      cache = null;
      throw error;
    });
  return cache;
}

// Metros ↔ grados alrededor de una latitud (basta a escala de calle).
const M_LAT = 110540;
const mLon = (lat: number) => 111320 * Math.cos((lat * Math.PI) / 180);
export function distanciaRapidaM(a: Punto, b: Punto): number {
  const dx = (b[0] - a[0]) * mLon(a[1]);
  const dy = (b[1] - a[1]) * M_LAT;
  return Math.hypot(dx, dy);
}

export function cercanos<T>(lista: T[], pos: (x: T) => Punto, centro: Punto, radio: number): T[] {
  const dLon = radio / mLon(centro[1]);
  const dLat = radio / M_LAT;
  return lista.filter((x) => {
    const p = pos(x);
    return Math.abs(p[0] - centro[0]) < dLon && Math.abs(p[1] - centro[1]) < dLat;
  });
}

// Rumbo (grados desde el norte) de la fachada más cercana: la marquesina se alinea con la calle.
export function ejeDeCalle(centro: Punto, edificios: Edificio[]): number {
  const kx = mLon(centro[1]);
  let mejor = { d: Infinity, eje: 0 };
  for (const b of cercanos(edificios, (x) => x.c, centro, 90)) {
    const r = b.anillos[0];
    for (let i = 0; i < r.length; i++) {
      const a = r[i], c = r[(i + 1) % r.length];
      const ax = (a[0] - centro[0]) * kx, ay = (a[1] - centro[1]) * M_LAT;
      const bx = (c[0] - centro[0]) * kx, by = (c[1] - centro[1]) * M_LAT;
      const dx = bx - ax, dy = by - ay;
      const largo2 = dx * dx + dy * dy;
      if (largo2 < 9) continue; // Tramos de menos de 3 m: esquinas y adornos.
      const f = Math.max(0, Math.min(1, -(ax * dx + ay * dy) / largo2));
      const d = Math.hypot(ax + f * dx, ay + f * dy);
      if (d < mejor.d) mejor = { d, eje: (Math.atan2(dx, dy) * 180) / Math.PI };
    }
  }
  return mejor.eje;
}

export type EstacionCalle = {
  i: number;
  nombre: string;
  pos: Punto;
  anclajes: number;
  patinetes: number;
  eje: number;
  solar?: { modulos: number; inclinacion: number; largo_m: number };
};

type Pieza = { anillo: [number, number, number][]; alto: number; color: RGBA; i: number };

// Edificios como una maqueta de cartón: mucha luz ambiente para que las fachadas no queden negras.
const MATERIAL_MAQUETA = { ambient: 0.66, diffuse: 0.5, shininess: 8, specularColor: [20, 20, 20] as [number, number, number] };

const RADIO_TRANSPARENTE_M = 60;
const ALTO = 2.5;
const FONDO = 2.5;
const PASO = 0.8;

// Una caja: centro (u a lo largo de la marquesina, v hacia el fondo), medidas y altura de la base.
// Piloto de cada anclaje: verde si tiene un patinete cargando, blanco si está libre.
type Luz = { pos: [number, number, number]; ocupado: boolean };

function piezas(e: EstacionCalle, tema: Tema, luces: Luz[]): Pieza[] {
  const kx = mLon(e.pos[1]);
  const b = (e.eje * Math.PI) / 180;
  const ue: Punto = [Math.sin(b), Math.cos(b)]; // Eje de la marquesina en (este, norte).
  const ve: Punto = [Math.cos(b), -Math.sin(b)];
  const lonlat = (x: number, y: number, z: number): [number, number, number] => [e.pos[0] + x / kx, e.pos[1] + y / M_LAT, z];
  const local = (u: number, v: number): Punto => [u * ue[0] + v * ve[0], u * ue[1] + v * ve[1]];
  const lista: Pieza[] = [];
  const caja = (u: number, v: number, du: number, dv: number, z0: number, alto: number, color: RGBA) => {
    const esquinas = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([su, sv]) => local(u + (su * du) / 2, v + (sv * dv) / 2));
    lista.push({ anillo: esquinas.map(([x, y]) => lonlat(x, y, z0)), alto, color, i: e.i });
  };
  const oscuro = tema.nombre === "oscuro";
  const estructura: RGBA = oscuro ? [150, 150, 146, 255] : [88, 88, 84, 255];
  const techo: RGBA = oscuro ? [200, 200, 196, 235] : [236, 236, 232, 240];
  const suelo: RGBA = oscuro ? [70, 70, 66, 255] : [214, 210, 200, 255];
  const anclaje = conAlfa(tema.estacion, 255);
  const patinete: RGBA = oscuro ? [235, 235, 230, 255] : [34, 34, 34, 255];
  const largo = Math.max(e.solar?.largo_m ?? 0, e.anclajes * PASO + 0.6, 3);

  caja(0, 0, largo + 1.2, FONDO + 1.4, 0, 0.05, suelo);
  for (const su of [-1, 1]) for (const sv of [-1, 1]) caja(su * (largo / 2 - 0.15), sv * (FONDO / 2 - 0.15), 0.14, 0.14, 0, ALTO, estructura);
  caja(0, 0, largo, FONDO, ALTO, 0.12, techo);
  for (let k = 0; k < e.anclajes; k++) {
    const u = -((e.anclajes - 1) * PASO) / 2 + k * PASO;
    caja(u, FONDO / 2 - 0.35, 0.12, 0.3, 0, 0.95, anclaje);
    const [lx, ly] = local(u, FONDO / 2 - 0.35);
    luces.push({ pos: lonlat(lx, ly, 1.0), ocupado: k < e.patinetes });
    if (k < e.patinetes) {
      caja(u, 0.15, 0.17, 1.1, 0.08, 0.07, patinete); // Plataforma.
      caja(u, FONDO / 2 - 0.62, 0.05, 0.05, 0.1, 1.0, patinete); // Barra.
      caja(u, FONDO / 2 - 0.62, 0.48, 0.05, 1.05, 0.04, patinete); // Manillar.
    }
  }
  if (e.solar) {
    // Módulos de 1,0 × 2,0 m mirando al sur, inclinados sobre la cubierta.
    const t = (e.solar.inclinacion * Math.PI) / 180;
    const proyeccion = Math.cos(t);
    for (let m = 0; m < e.solar.modulos; m++) {
      const x0 = -e.solar.modulos + 1 + 2 * m;
      const z = ALTO + 0.2;
      const anillo: [number, number, number][] = [
        lonlat(x0 - 0.98, -proyeccion / 2, z), lonlat(x0 + 0.98, -proyeccion / 2, z),
        lonlat(x0 + 0.98, proyeccion / 2, z + Math.sin(t)), lonlat(x0 - 0.98, proyeccion / 2, z + Math.sin(t)),
      ];
      lista.push({ anillo, alto: 0.05, color: [38, 66, 128, 255], i: e.i });
    }
    caja(largo / 2 + 0.7, FONDO / 2 - 0.4, 0.6, 0.5, 0, 1.3, oscuro ? [120, 160, 130, 255] : [70, 130, 95, 255]); // Batería.
  }
  return lista;
}

export type PuntoEstacion = { i: number; nombre: string; pos: Punto };

export function capasCalle({ edificios, estaciones, todas, foco, tema, radio }: {
  edificios: Edificios | null; estaciones: EstacionCalle[]; todas: PuntoEstacion[]; foco: EstacionCalle | null; tema: Tema; radio: number;
}): Layer[] {
  const oscuro = tema.nombre === "oscuro";
  const lista: Layer[] = [];
  // Todas las estaciones de la red como puntos (tamaño fijo en pantalla): al alejar la cámara se
  // ven las 128, aunque la maqueta a escala solo se dibuja alrededor de la elegida.
  lista.push(new ScatterplotLayer<PuntoEstacion>({
    id: "calle-todas", data: todas, getPosition: (s) => s.pos, radiusUnits: "pixels", getRadius: (s) => (s.i === foco?.i ? 8 : 5.5),
    getFillColor: (s) => conAlfa(s.i === foco?.i ? tema.monumento : tema.estacion, 235), stroked: true,
    getLineColor: tema.halo, lineWidthUnits: "pixels", getLineWidth: 1.5, pickable: true,
    parameters: { depthWriteEnabled: false }, updateTriggers: { getFillColor: [tema.nombre, foco?.i], getRadius: foco?.i },
  }));
  if (edificios && foco) {
    // Los edificios de alrededor de la estación, translúcidos para que no la tapen.
    const cerca = cercanos(edificios.edificios, (b) => b.c, foco.pos, 750);
    const junto = (b: Edificio) => b.anillos[0].some((p) => distanciaRapidaM(foco.pos, p) < RADIO_TRANSPARENTE_M);
    const color: RGBA = oscuro ? [84, 84, 80, 255] : [242, 238, 229, 255];
    lista.push(new SolidPolygonLayer<Edificio>({
      id: `calle-edificios-${foco.i}`, data: cerca.filter((b) => !junto(b)), getPolygon: (b) => b.anillos, extruded: true,
      getElevation: (b) => b.h, getFillColor: color, material: MATERIAL_MAQUETA, pickable: true,
      updateTriggers: { getFillColor: tema.nombre },
    }));
    lista.push(new SolidPolygonLayer<Edificio>({
      id: `calle-edificios-junto-${foco.i}`, data: cerca.filter(junto), getPolygon: (b) => b.anillos, extruded: true,
      getElevation: (b) => b.h, getFillColor: conAlfa(color, 70), material: MATERIAL_MAQUETA, pickable: true,
      parameters: { depthWriteEnabled: false }, updateTriggers: { getFillColor: tema.nombre },
    }));
    const arboles = cercanos(edificios.arboles, (p) => p, foco.pos, 750);
    const { altura_m, radio_m } = edificios.arbol;
    lista.push(new ColumnLayer<Punto>({
      id: `calle-arboles-${foco.i}`, data: arboles, getPosition: (p) => [p[0], p[1], altura_m * 0.35],
      diskResolution: 10, radius: radio_m, extruded: true, getElevation: altura_m * 0.65,
      getFillColor: oscuro ? [70, 110, 80, 230] : [138, 176, 120, 235], material: MATERIAL,
      updateTriggers: { getFillColor: tema.nombre },
    }));
  }
  if (foco && radio) {
    lista.push(new ScatterplotLayer<EstacionCalle>({
      id: "calle-radio", data: [foco], getPosition: (s) => s.pos, getRadius: radio, radiusUnits: "meters",
      stroked: true, filled: true, getFillColor: conAlfa(tema.estacion, 14), getLineColor: conAlfa(tema.estacion, 170),
      lineWidthUnits: "pixels", getLineWidth: 2, parameters: { depthWriteEnabled: false },
      updateTriggers: { getFillColor: tema.nombre, getLineColor: tema.nombre },
    }));
  }
  const luces: Luz[] = [];
  const conjunto = estaciones.flatMap((s) => piezas(s, tema, luces));
  lista.push(new SolidPolygonLayer<Pieza>({
    id: "calle-maquetas", data: conjunto, getPolygon: (p) => p.anillo, extruded: true, getElevation: (p) => p.alto,
    getFillColor: (p) => p.color, material: MATERIAL, pickable: true,
    updateTriggers: { getFillColor: tema.nombre },
  }));
  // Pilotos: un halo suave y un punto brillante encima de cada anclaje, de tamaño fijo en pantalla
  // para que se vean también de lejos; se suman al color de debajo, como una luz.
  const brillo = { blend: true, blendColorSrcFactor: "src-alpha", blendColorDstFactor: "one", depthWriteEnabled: false } as const;
  const colorLuz = (l: Luz): RGBA => (l.ocupado ? [70, 255, 140, 255] : [235, 245, 255, 255]);
  lista.push(new ScatterplotLayer<Luz>({
    id: "calle-pilotos-halo", data: luces, getPosition: (l) => l.pos, radiusUnits: "pixels", getRadius: 9,
    getFillColor: (l) => conAlfa(colorLuz(l), oscuro ? 90 : 70), parameters: brillo,
  }));
  lista.push(new ScatterplotLayer<Luz>({
    id: "calle-pilotos", data: luces, getPosition: (l) => l.pos, radiusUnits: "pixels", getRadius: 3,
    getFillColor: colorLuz, stroked: !oscuro, getLineColor: [40, 40, 40, 200], lineWidthUnits: "pixels", getLineWidth: 0.8,
    parameters: { depthWriteEnabled: false }, updateTriggers: { stroked: tema.nombre },
  }));
  lista.push(new TextLayer<EstacionCalle>({
    id: "calle-rotulos", data: estaciones, getPosition: (s) => [s.pos[0], s.pos[1], ALTO + 4],
    getText: (s) => (s.solar ? `${s.nombre} · estación solar` : s.nombre),
    getSize: (s) => (s.i === foco?.i ? 15 : 12), getColor: tema.monumento, outlineWidth: 4, outlineColor: tema.halo,
    fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif', fontWeight: 650,
    fontSettings: { sdf: true, fontSize: 64, buffer: 6 }, characterSet: "auto", billboard: true, parameters: ENCIMA,
    updateTriggers: { getColor: tema.nombre, getSize: foco?.i },
  }));
  return lista;
}
