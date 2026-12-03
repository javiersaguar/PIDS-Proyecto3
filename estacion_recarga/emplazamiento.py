"""Comparación de los emplazamientos candidatos para la estación de recarga (T51).

Para cada candidata de T50 se mide, con OpenStreetMap alrededor de su posición accesible
(T28_ubicacion_accesible):

- Acceso peatonal: si la estación queda en espacio peatonal, la distancia a la vía peatonal
  más próxima, los metros de vía peatonal a menos de 50 m y la parada de transporte más
  cercana (de T28, con sus líneas y salidas diarias del GTFS).
- Superficie útil: suelo libre de edificios y de calzada en un círculo alrededor de la
  estación, y el mayor rectángulo libre con su orientación (eje largo).
- Sombra: fracción de la irradiancia directa de febrero que tapan los edificios (y, como
  sensibilidad, los árboles), vista desde la cubierta de la marquesina.

Las hipótesis (altura por planta, altura de la marquesina, anchura de calzada, árboles)
están en config.yaml, bloque `emplazamiento`, con su fuente o marcadas como hipótesis.
Uso: `python estacion_recarga/emplazamiento.py descargar`.
"""

import gzip
import hashlib
import json
import argparse
import time
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
from pyproj import Transformer
from pyproj.enums import TransformDirection
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from comun.config import carpeta_tablas, ruta
from demanda import TABLAS, cargar_ajustes
from fuentes import leer_respuesta

OSM = ruta("externos") / "osm" / "estacion_recarga"
API_MAPA = "https://api.openstreetmap.org/api/0.6/map.json"
AGENTE = "academic-research-script/1.0 (urllib)"
TABLAS_MOV = carpeta_tablas("movilidad")
RED_REFERENCIA = "milp_r300_s375_h11_final"
A_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32633", always_xy=True)

def ajustes():
    return cargar_ajustes()["emplazamiento"]


def candidatas():
    """Candidatas de T50 con su posición accesible, parada cercana y ficha de T28."""
    c = pd.read_csv(TABLAS / "T50_candidatas.csv", dtype={"station_id": str})
    acc = pd.read_csv(TABLAS_MOV / "T28_ubicacion_accesible.csv", dtype={"station_id": str})
    fichas = pd.read_csv(TABLAS_MOV / "T28_estaciones_fichas.csv", dtype={"station_id": str, "codigo_postal": str})
    cols = ["station_id", "tipo_lugar", "clase_osm", "parada_cercana", "parada_cercana_modo", "parada_cercana_lineas",
            "parada_cercana_salidas", "parada_cercana_m"]
    c = c.merge(acc[cols], on="station_id", how="left", validate="1:1")
    return c.merge(fichas.drop(columns=["lon", "lat"]), on="station_id", how="left", validate="1:1")


def fichero(station_id):
    return OSM / f"osm_emplazamiento_{station_id}.json.gz"


def pedir(url):
    """Descarga una pequeña ventana de la API de OpenStreetMap."""
    for intento in range(3):
        try:
            req = Request(url, headers={"User-Agent": AGENTE})
            with urlopen(req, timeout=30) as r:
                return r.read()
        except (HTTPError, URLError, TimeoutError) as e:
            if getattr(e, "code", 504) not in (429, 502, 503, 504) or intento == 2:
                raise
            time.sleep(3 * (intento + 1))


def url_mapa(lon, lat, radio):
    x, y = A_UTM.transform(lon, lat)
    xs = [x - radio, x - radio, x + radio, x + radio]
    ys = [y - radio, y + radio, y - radio, y + radio]
    lons, lats = A_UTM.transform(xs, ys, direction=TransformDirection.INVERSE)
    limites = (min(lons), min(lats), max(lons), max(lats))
    return API_MAPA + "?" + urlencode({"bbox": ",".join(f"{n:.7f}" for n in limites)})


def descargar(forzar=False):
    """Archiva las respuestas originales de OSM y registra su procedencia."""
    a = ajustes()
    OSM.mkdir(parents=True, exist_ok=True)
    ficha = OSM / "osm_emplazamientos.meta.json"
    archivadas = json.loads(ficha.read_text(encoding="utf-8"))["capas"] if ficha.exists() else {}
    capas = {}
    for c in candidatas().itertuples(index=False):
        destino = fichero(c.station_id)
        if destino.exists() and not forzar:
            original = archivadas[c.station_id]
            leer_respuesta(destino, original["sha256"])
            capas[c.station_id] = original
            continue
        url = url_mapa(c.lon, c.lat, max(a["radio_sombra_m"], a["radio_suelo_m"]))
        crudo = pedir(url)
        js = json.loads(crudo)
        capas[c.station_id] = {
            "fichero": destino.name, "formato": "osm_api_map", "url": url,
            "fecha_descarga": date.today().isoformat(), "elementos": len(js["elements"]),
            "sha256": hashlib.sha256(crudo).hexdigest(),
        }
        destino.write_bytes(gzip.compress(crudo, mtime=0))
        ficha.write_text(json.dumps({
            "fuente": "OpenStreetMap", "licencia": "Open Database License (ODbL) 1.0",
            "atribucion": "© OpenStreetMap contributors",
            "uso": "Acceso, superficie libre y sombra de las candidatas a estación de recarga (T51).",
            "capas": {**archivadas, **capas},
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(c.station_id, capas[c.station_id]["elementos"], "elementos")


def con_geometria(elementos_mapa):
    """Enlaza los nodos y vías de /api/0.6/map con su geometría WGS84."""
    nodos = {e["id"]: {"lon": e["lon"], "lat": e["lat"]} for e in elementos_mapa if e["type"] == "node"}
    vias = {}
    for e in elementos_mapa:
        if e["type"] == "way" and all(n in nodos for n in e["nodes"]):
            vias[e["id"]] = [nodos[n] for n in e["nodes"]]
    for e in elementos_mapa:
        if not e.get("tags"):
            continue
        if e["type"] == "way":
            yield {**e, "geometry": vias.get(e["id"])}
        elif e["type"] == "relation":
            yield {**e, "members": [{**m, "geometry": vias.get(m["ref"])} if m["type"] == "way" else m
                                    for m in e["members"]]}
        else:
            yield e


def elementos(station_id):
    ficha = json.loads((OSM / "osm_emplazamientos.meta.json").read_text(encoding="utf-8"))
    capa = ficha["capas"][station_id]
    datos = leer_respuesta(fichero(station_id), capa["sha256"])["elements"]
    return con_geometria(datos) if capa.get("formato") == "osm_api_map" else datos


# --- Sol ---------------------------------------------------------------------------------

def posicion_solar(t_utc, lat, lon):
    """Altura y acimut del sol en grados (acimut desde el norte, en sentido horario).

    Mismo algoritmo de baja precisión que `demanda.altura_solar`.
    """
    n = np.asarray(t_utc.to_julian_date()) - 2451545.0
    g = np.radians((357.528 + 0.9856003 * n) % 360)
    lam = np.radians((280.460 + 0.9856474 * n) % 360 + 1.915 * np.sin(g) + 0.020 * np.sin(2 * g))
    eps = np.radians(23.439 - 4e-7 * n)
    ascension = np.arctan2(np.cos(eps) * np.sin(lam), np.cos(lam))
    dec = np.arcsin(np.sin(eps) * np.sin(lam))
    sidereo_h = (18.697374558 + 24.06570982441908 * n) % 24
    h = np.radians(sidereo_h * 15 + lon) - ascension
    phi = np.radians(lat)
    alt = np.arcsin(np.sin(phi) * np.sin(dec) + np.cos(phi) * np.cos(dec) * np.cos(h))
    az = np.arctan2(-np.sin(h), np.tan(dec) * np.cos(phi) - np.sin(phi) * np.cos(h))
    return np.degrees(alt), np.degrees(az) % 360


def directa_despejado(alt_grados):
    """Irradiancia directa normal de cielo despejado (W/m²), Meinel y Meinel (1976)."""
    s = np.sin(np.radians(np.clip(alt_grados, 0.5, 90)))
    return np.where(alt_grados > 0, 1353 * 0.7 ** ((1 / s) ** 0.678), 0.0)


def soles_febrero(lat, lon):
    """Posiciones del sol sobre el horizonte en febrero de 2021 y su peso en un plano horizontal."""
    paso = ajustes()["paso_sol_min"]
    t = pd.date_range("2021-02-01", "2021-03-01", freq=f"{paso}min", tz="Europe/Rome", inclusive="left").tz_convert("UTC")
    alt, az = posicion_solar(t, lat, lon)
    dia = alt > 0
    peso = directa_despejado(alt[dia]) * np.sin(np.radians(alt[dia]))
    return alt[dia], az[dia], peso


# --- Geometría de OSM ----------------------------------------------------------------------

def _num(texto):
    try:
        return float(str(texto).replace(",", ".").split()[0].rstrip("m"))
    except (ValueError, IndexError):
        return None


def _local(lon, lat, origen):
    x, y = A_UTM.transform(np.asarray(lon), np.asarray(lat))
    return np.column_stack([x - origen[0], y - origen[1]])


def _linea(e, origen):
    g = e.get("geometry") or []
    if len(g) < 2:
        return None
    return LineString(_local([p["lon"] for p in g], [p["lat"] for p in g], origen))


def _poligono(e, origen):
    """Polígono de una vía cerrada o de una relación multipolígono (exteriores menos interiores)."""
    from shapely.ops import polygonize
    if e["type"] == "way":
        linea = _linea(e, origen)
        if linea is None or not linea.is_closed or len(linea.coords) < 4:
            return None
        return Polygon(linea.coords).buffer(0)
    anillos = {"outer": [], "inner": []}
    for m in e.get("members", []):
        if m.get("type") == "way" and m.get("geometry") and len(m["geometry"]) > 1:
            anillos["inner" if m.get("role") == "inner" else "outer"].append(_linea(m, origen))
    exterior = unary_union(list(polygonize(anillos["outer"])))
    if exterior.is_empty:
        return None
    interior = unary_union(list(polygonize(anillos["inner"]))) if anillos["inner"] else None
    return exterior.difference(interior) if interior is not None else exterior


def geometrias(station_id, lon, lat, altura_planta=None, *, elementos_osm=None):
    """Capas de OSM de una candidata en metros, con la estación en el origen."""
    a = ajustes()
    hp = altura_planta or a["altura_planta_m"]
    origen = A_UTM.transform(lon, lat)
    centro = Point(0, 0)
    edificios, calles, peatonal, areas, arboles, patrimonio = [], [], [], [], [], []
    plantas = []
    for e in elementos(station_id) if elementos_osm is None else elementos_osm:
        g = e.get("tags", {})
        if "building" in g and e["type"] in ("way", "relation"):
            p = _poligono(e, origen)
            if p is not None and not p.is_empty and p.distance(centro) <= a["radio_sombra_m"]:
                edificios.append({"geom": p, "nombre": g.get("name"), "height": _num(g.get("height")),
                                  "plantas": _num(g.get("building:levels"))})
                if edificios[-1]["plantas"]:
                    plantas.append(edificios[-1]["plantas"])
        elif g.get("barrier") == "city_wall":
            linea = _linea(e, origen)
            if linea is not None and linea.distance(centro) <= a["radio_sombra_m"]:
                edificios.append({"geom": linea.buffer(2), "nombre": g.get("name", "muralla"),
                                  "height": _num(g.get("height")), "plantas": None})
        if g.get("highway") in a["carril_m"]:
            linea = _linea(e, origen)
            if linea is not None and linea.distance(centro) <= a["radio_suelo_m"]:
                ancho = _num(g.get("width")) or (_num(g.get("lanes")) or a["carriles_defecto"]) * a["carril_m"][g["highway"]]
                calles.append({"geom": linea, "highway": g["highway"], "ancho_m": ancho, "nombre": g.get("name")})
        elif g.get("highway") in ("footway", "pedestrian", "path", "living_street", "cycleway", "steps"):
            linea = _linea(e, origen)
            if linea is not None and linea.distance(centro) <= a["radio_suelo_m"]:
                peatonal.append({"geom": linea, "highway": g["highway"]})
        if "area:highway" in g or g.get("place") == "square" or (g.get("highway") == "pedestrian" and g.get("area") == "yes"):
            p = _poligono(e, origen)
            if p is not None:
                areas.append(p)
        if g.get("natural") == "tree" and e["type"] == "node":
            arboles.append(Point(_local([e["lon"]], [e["lat"]], origen)[0]))
        elif g.get("natural") == "tree_row":
            linea = _linea(e, origen)
            if linea is not None:
                arboles += [linea.interpolate(d) for d in np.arange(0, linea.length + 0.1, 8.0)]
        if ("historic" in g or "heritage" in g or e["type"] == "area"):
            if e["type"] == "node":
                geom = Point(_local([e["lon"]], [e["lat"]], origen)[0])
            elif e["type"] == "area":
                geom = Point(0, 0)  # Zona que contiene la estación.
            else:
                geom = _poligono(e, origen) or _linea(e, origen)
            if geom is not None:
                patrimonio.append({"geom": geom, "nombre": g.get("name"), "tipo": g.get("historic") or g.get("boundary"),
                                   "heritage": g.get("heritage")})
    arboles = [p for p in arboles if p.distance(centro) <= a["radio_suelo_m"]]
    mediana = float(np.median(plantas)) if plantas else 4.0
    for b in edificios:
        conocida = a["alturas_conocidas_m"].get(b["nombre"])
        if b["height"]:
            b["altura_m"], b["origen_altura"] = b["height"], "height"
        elif conocida:
            b["altura_m"], b["origen_altura"] = float(conocida), "fuente"
        elif b["plantas"]:
            b["altura_m"], b["origen_altura"] = b["plantas"] * hp, "plantas"
        else:
            b["altura_m"], b["origen_altura"] = mediana * hp, "mediana"
    return {"edificios": edificios, "calles": calles, "peatonal": peatonal, "areas": areas, "arboles": arboles,
            "patrimonio": patrimonio, "mediana_plantas": mediana}


# --- Sombra -----------------------------------------------------------------------------

def horizonte(obstaculos, punto=(0.0, 0.0), altura_obs=0.0, paso_m=1.0):
    """Altura angular del horizonte (grados) en cada grado de acimut visto desde `punto`.

    `obstaculos` es una lista de (geometría, altura en m). Se muestrea el contorno de cada
    obstáculo cada `paso_m` como mucho y, en los cercanos, a menos de medio grado visto
    desde el punto, para no dejar acimuts vacíos. Los que contienen el punto se ignoran.
    """
    h = np.zeros(360)
    px, py = punto
    pt = Point(px, py)
    for geom, alto in obstaculos:
        if alto <= altura_obs or geom.contains(pt):
            continue
        partes = getattr(geom, "geoms", [geom])
        paso = float(np.clip(geom.distance(pt) * np.radians(0.5), 0.02, paso_m))
        xy = np.vstack([np.asarray(p.exterior.segmentize(paso).coords) for p in partes if hasattr(p, "exterior")])
        dx, dy = xy[:, 0] - px, xy[:, 1] - py
        d = np.hypot(dx, dy)
        ok = d > 0.5
        az = np.degrees(np.arctan2(dx[ok], dy[ok])) % 360
        elev = np.degrees(np.arctan2(alto - altura_obs, d[ok]))
        np.maximum.at(h, np.floor(az).astype(int) % 360, elev)
    return h


def perdida_sombra(h, alt, az, peso):
    """Fracción de la directa ponderada que queda bajo el horizonte `h`."""
    tapado = alt <= h[np.floor(az).astype(int) % 360]
    return float(peso[tapado].sum() / peso.sum())


# --- Superficie ----------------------------------------------------------------------------

def suelo_libre(capas):
    """Suelo sin edificios ni calzada dentro del círculo de búsqueda, componente de la estación."""
    a = ajustes()
    circulo = Point(0, 0).buffer(a["radio_superficie_m"], quad_segs=32)
    ocupado = unary_union([b["geom"] for b in capas["edificios"]]
                          + [c["geom"].buffer(c["ancho_m"] / 2, cap_style="flat") for c in capas["calles"]])
    libre = circulo.difference(ocupado)
    partes = list(getattr(libre, "geoms", [libre]))
    return libre, min(partes, key=lambda p: p.distance(Point(0, 0)), default=Polygon())


def mayor_rectangulo(poligono, fondo, res=0.25, paso_grados=5):
    """Rectángulo de fondo fijo y longitud máxima dentro de `poligono` (búsqueda en rejilla).

    Devuelve longitud (m), acimut del eje largo (grados desde el norte, 0–180) y el rectángulo.
    """
    import shapely
    mejor = (0.0, None, None)
    if poligono.is_empty:
        return mejor
    k = int(np.ceil(fondo / res))
    for th in range(0, 180, paso_grados):
        rot = affinity.rotate(poligono, -th, origin=(0, 0))
        x0, y0, x1, y1 = rot.bounds
        xs, ys = np.arange(x0, x1, res) + res / 2, np.arange(y0, y1, res) + res / 2
        if len(xs) == 0 or len(ys) < k:
            continue
        X, Y = np.meshgrid(xs, ys)
        # Una banda de celdas completas contenidas conserva también aristas e interiores.
        # Comprobar solo centros aceptaría estrechamientos y obstáculos entre centros.
        shapely.prepare(rot)
        m = shapely.covers(rot, shapely.box(X - res / 2, Y - res / 2, X + res / 2, Y + res / 2))
        # Columnas libres en todas las filas de cada banda de k filas.
        c = np.cumsum(np.vstack([np.zeros((1, m.shape[1]), int), (~m).astype(int)]), axis=0)
        bandas = (c[k:] - c[:-k]) == 0
        for i, fila in enumerate(bandas):
            if not fila.any():
                continue
            d = np.diff(np.concatenate([[0], fila.astype(int), [0]]))
            ini, fin = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
            j = np.argmax(fin - ini)
            largo = (fin[j] - ini[j]) * res
            if largo > mejor[0]:
                y0 = ys[i] - res / 2
                r = box(xs[ini[j]] - res / 2, y0, xs[fin[j] - 1] + res / 2, y0 + fondo)
                mejor = (largo, (90 - th) % 180, affinity.rotate(r, th, origin=(0, 0)))
    return mejor


def marquesina(centro, eje_grados, largo, fondo):
    """Rectángulo de `largo` × `fondo` centrado en `centro`, con el eje largo a `eje_grados` del norte."""
    ux, uy = np.sin(np.radians(eje_grados)), np.cos(np.radians(eje_grados))
    vx, vy = uy, -ux
    cx, cy = centro
    esquinas = [(cx + s * ux * largo / 2 + r * vx * fondo / 2, cy + s * uy * largo / 2 + r * vy * fondo / 2)
                for s, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return Polygon(esquinas)


# --- Comparación ---------------------------------------------------------------------------

def medir(c):
    """Indicadores de acceso, superficie, sombra y patrimonio de una candidata (fila de `candidatas`)."""
    a = ajustes()
    capas = geometrias(c.station_id, c.lon, c.lat)
    capas4 = geometrias(c.station_id, c.lon, c.lat, a["altura_planta_sensibilidad_m"])
    alt, az, peso = soles_febrero(c.lat, c.lon)
    hc = a["altura_marquesina_m"]
    acceso = Point(0, 0).buffer(a["radio_acceso_m"])
    andar = [p for p in capas["peatonal"] if p["highway"] != "steps"]
    libre, zona = suelo_libre(capas)
    largo, eje, rect = mayor_rectangulo(zona, a["fondo_marquesina_m"])
    centro = (rect.centroid.x, rect.centroid.y) if rect is not None else (0.0, 0.0)
    arboles = [(p.buffer(a["arbol_radio_m"]), a["arbol_altura_m"]) for p in capas["arboles"]]
    obst = lambda cp: [(b["geom"], b["altura_m"]) for b in cp["edificios"]]
    sombras = {}
    for nombre, obstaculos, punto in (("base", obst(capas), centro), ("planta_4m", obst(capas4), centro),
                                      ("arboles", obst(capas) + arboles, centro), ("punto_estacion", obst(capas), (0, 0))):
        sombras[nombre] = perdida_sombra(horizonte(obstaculos, punto, hc), alt, az, peso)
    # Robustez: el punto más soleado del suelo libre (rejilla de 3 m), esté donde esté.
    import shapely
    puntos = []
    if not zona.is_empty:
        x0, y0, x1, y1 = zona.bounds
        X, Y = np.meshgrid(np.arange(x0, x1, 3.0), np.arange(y0, y1, 3.0))
        dentro = shapely.contains_xy(zona, X, Y)
        puntos = list(zip(X[dentro], Y[dentro]))
    por_punto = [perdida_sombra(horizonte(obst(capas), p, hc), alt, az, peso) for p in puntos]
    k = int(np.argmin(por_punto)) if puntos else None
    sombras["mejor_punto"] = por_punto[k] if puntos else np.nan
    cerca = [p for p in capas["patrimonio"] if p["geom"].distance(Point(0, 0)) <= a["radio_suelo_m"]]
    necesario = c.anclajes * a["paso_anclaje_m"]
    techo = None
    if rect is not None and largo >= necesario:
        candidato = marquesina(centro, eje, necesario, a["fondo_marquesina_m"])
        if zona.buffer(1e-8).covers(candidato):
            techo = candidato
    fila = {
        "station_id": c.station_id,
        "en_area_peatonal": any(p.buffer(0.5).contains(Point(0, 0)) for p in capas["areas"]),
        "tipo_lugar_t28": c.tipo_lugar, "clase_osm_t28": c.clase_osm,
        "via_peatonal_m": min((p["geom"].distance(Point(0, 0)) for p in andar), default=np.nan),
        "peatonal_50m_m": sum(p["geom"].intersection(acceso).length for p in andar),
        "escaleras_50m": sum(p["geom"].intersects(acceso) for p in capas["peatonal"] if p["highway"] == "steps"),
        "parada": c.parada_cercana, "parada_modo": c.parada_cercana_modo, "parada_lineas": c.parada_cercana_lineas,
        "parada_salidas_dia": c.parada_cercana_salidas, "parada_m": c.parada_cercana_m,
        "libre_m2": zona.area, "libre_total_m2": libre.area,
        "rectangulo_largo_m": largo, "rectangulo_eje_grados": eje,
        "marquesina_necesaria_m": necesario, "cabe_marquesina": techo is not None,
        "edificios": len(capas["edificios"]),
        "edificios_por_plantas_pct": 100 * np.mean([b["origen_altura"] == "plantas" for b in capas["edificios"]]),
        "mediana_plantas": capas["mediana_plantas"], "arboles": len(capas["arboles"]),
        **{f"sombra_{n}_pct": 100 * v for n, v in sombras.items()},
        "mejor_punto_m": float(np.hypot(*puntos[k])) if puntos else np.nan,
        "patrimonio_60m": "; ".join(sorted({f"{p['nombre'] or p['tipo']}" + (" (heritage)" if p["heritage"] else "")
                                            for p in cerca})),
        "patrimonio_m": min((p["geom"].distance(Point(0, 0)) for p in cerca), default=np.nan),
    }
    return fila, {"capas": capas, "zona": zona, "libre": libre, "rect": rect, "centro": centro, "marquesina": techo,
                  "horizonte": horizonte(obst(capas), centro, hc), "sol": (alt, az, peso)}


def comparar():
    """Tabla de T51 y geometrías para las figuras, una fila por candidata."""
    c = candidatas()
    t32 = pd.read_csv(TABLAS_MOV / "T32_estaciones.csv", dtype={"station_id": str})
    t32 = t32[t32["network_id"].eq(RED_REFERENCIA)][["station_id", "network_id", "stock_inicial", "stock_diseno"]]
    c = c.merge(t32, on="station_id", how="left", validate="1:1")
    if c["network_id"].isna().any():
        raise ValueError(f"Hay candidatas T50 sin inventario para la red {RED_REFERENCIA}")
    filas, geo = [], {}
    for _, fila in c.iterrows():
        f, g = medir(fila)
        filas.append(f)
        geo[fila.station_id] = g
    return c, pd.DataFrame(filas), geo


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("orden", choices=["descargar"])
    parser.add_argument("--actualizar", action="store_true", help="renueva las respuestas de OSM")
    args = parser.parse_args()
    descargar(forzar=args.actualizar)
