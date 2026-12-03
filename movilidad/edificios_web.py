"""Edificios y árboles alrededor de las estaciones para la vista de calle del mapa 3D (`#/mapa`).

Descarga una vez de OpenStreetMap (Overpass) los edificios y árboles de la caja que contiene
todas las estaciones de todos los escenarios de la web, archiva la respuesta original en
`datos/externos/osm/` con su procedencia y escribe en `frontend/public/estaciones/edificios.json`
los que quedan a menos de `RADIO_M` de alguna estación, con su altura:

- `height` de OSM si lo tiene;
- si no, una altura conocida (`emplazamiento.alturas_conocidas_m` de estacion_recarga/config.yaml);
- si no, `building:levels` × altura por planta (3,0 m, la misma hipótesis que T51);
- si no, la mediana de plantas de los edificios de la caja × altura por planta.

Además revisa con esos edificios dónde quedan las estaciones de la red adoptada (escenario
r300-recta, posiciones de T28 tras el ajuste a espacio público y al transporte) y escribe
`resultados/tablas/movilidad/T28_ubicacion_edificios.csv`: si la estación cae dentro de la
planta de un edificio de OSM, antes y después del ajuste, a cuántos metros queda la fachada más
cercana y qué parte de un círculo de `RADIO_LIBRE_M` alrededor está libre de edificios.

El dibujo no entra en ningún cálculo (la sombra de T51 usa sus propias descargas); la revisión
solo señala estaciones que mirar a mano. Uso: `python movilidad/edificios_web.py` (añade
`--descargar` para volver a pedirlos).
"""

import argparse
import gzip
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import yaml
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, transform, unary_union
from shapely.strtree import STRtree

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from comun.config import ruta  # noqa: E402

OSM = ruta("externos") / "osm"
CRUDO = OSM / "osm_edificios_estaciones.json.gz"
FICHA = OSM / "osm_edificios_estaciones.meta.json"
ESCENARIOS = RAIZ / "frontend" / "public" / "estaciones" / "escenarios"
SALIDA = RAIZ / "frontend" / "public" / "estaciones" / "edificios.json"
REVISION = RAIZ / "resultados" / "tablas" / "movilidad" / "T28_ubicacion_edificios.csv"
RED_ADOPTADA = ESCENARIOS / "r300-recta" / "red.json"
RADIO_LIBRE_M = 15  # Unas seis veces el fondo de la marquesina (2,5 m): el entorno inmediato.
OVERPASS = "https://overpass-api.de/api/interpreter"
AGENTE = "academic-research-script/1.0 (urllib)"
RADIO_M = 320  # Algo más que los 300 m de acceso: el anillo de cada estación se ve entero.
MARGEN_GRADOS = 0.004
SIMPLIFICAR_M = 0.3
AREA_MIN_M2 = 4.0
ESCALA = 5e-6  # Coordenadas en enteros de 5e-6 grados (unos 0,4 m) desde la esquina suroeste.
A_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32633", always_xy=True)
A_WGS = Transformer.from_crs("EPSG:32633", "EPSG:4326", always_xy=True)


def ajustes():
    with open(RAIZ / "estacion_recarga" / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["emplazamiento"]


def estaciones():
    """Posiciones de las estaciones de todos los escenarios de la web, sin repetir."""
    puntos = set()
    for red in sorted(ESCENARIOS.glob("*/red.json")):
        for e in json.loads(red.read_text(encoding="utf-8"))["estaciones"]:
            puntos.add((round(e["lon"], 6), round(e["lat"], 6)))
    return sorted(puntos)


def caja(puntos):
    lon = [p[0] for p in puntos]
    lat = [p[1] for p in puntos]
    return (round(min(lat) - MARGEN_GRADOS, 4), round(min(lon) - MARGEN_GRADOS, 4),
            round(max(lat) + MARGEN_GRADOS, 4), round(max(lon) + MARGEN_GRADOS, 4))


def consulta(c):
    b = ",".join(f"{x:.4f}" for x in c)
    return (f'[out:json][timeout:300];(way["building"]({b});relation["building"]({b});'
            f'node["natural"="tree"]({b}););out geom qt;')


def descargar(c):
    q = consulta(c)
    for intento in range(4):
        try:
            req = Request(OVERPASS, data=urlencode({"data": q}).encode(), headers={"User-Agent": AGENTE})
            with urlopen(req, timeout=360) as r:
                crudo = r.read()
            break
        except (HTTPError, URLError, TimeoutError) as e:
            if getattr(e, "code", 504) not in (429, 502, 503, 504) or intento == 3:
                raise
            time.sleep(20 * (intento + 1))
    js = json.loads(crudo)
    OSM.mkdir(parents=True, exist_ok=True)
    CRUDO.write_bytes(gzip.compress(crudo, mtime=0))
    FICHA.write_text(json.dumps({
        "url": OVERPASS, "metodo": "POST, campo data con la consulta Overpass QL",
        "fuente": "OpenStreetMap, servida por la Overpass API (https://overpass-api.de/)",
        "licencia": "Open Database License (ODbL) 1.0 (https://opendatacommons.org/licenses/odbl/1-0/)",
        "atribucion": "© OpenStreetMap contributors (https://www.openstreetmap.org/copyright)",
        "caja": dict(zip(["sur", "oeste", "norte", "este"], c)),
        "uso": "Solo para dibujar la vista de calle del mapa 3D de la web; no entra en ningún cálculo.",
        "formato": "Respuesta JSON de Overpass tal como llegó, comprimida con gzip (mtime 0). sha256 de la respuesta sin comprimir.",
        "fichero": CRUDO.name, "consulta": q,
        "fecha_descarga_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "osm_base": js.get("osm3s", {}).get("timestamp_osm_base"),
        "elementos": len(js["elements"]), "sha256": hashlib.sha256(crudo).hexdigest(),
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return js


def leer():
    ficha = json.loads(FICHA.read_text(encoding="utf-8"))
    crudo = gzip.decompress(CRUDO.read_bytes())
    if hashlib.sha256(crudo).hexdigest() != ficha["sha256"]:
        raise ValueError(f"{CRUDO.name} no coincide con su sha256")
    return json.loads(crudo)


def _num(texto):
    try:
        return float(str(texto).replace(",", ".").split()[0].rstrip("m"))
    except (ValueError, IndexError):
        return None


def _utm(geometria):
    return [A_UTM.transform(p["lon"], p["lat"]) for p in geometria]


def poligono(e):
    if e["type"] == "way":
        g = e.get("geometry") or []
        if len(g) < 4 or g[0] != g[-1]:
            return None
        return Polygon(_utm(g)).buffer(0)
    anillos = {"outer": [], "inner": []}
    for m in e.get("members", []):
        if m.get("type") == "way" and m.get("geometry") and len(m["geometry"]) > 1:
            anillos["inner" if m.get("role") == "inner" else "outer"].append(LineString(_utm(m["geometry"])))
    exterior = unary_union(list(polygonize(anillos["outer"])))
    if exterior.is_empty:
        return None
    interior = unary_union(list(polygonize(anillos["inner"]))) if anillos["inner"] else None
    return exterior.difference(interior) if interior is not None else exterior


def plano(anillo, origen):
    lon, lat = A_WGS.transform(*np.asarray(anillo.coords).T)
    x = np.round((lon - origen[0]) / ESCALA).astype(int)
    y = np.round((lat - origen[1]) / ESCALA).astype(int)
    return np.column_stack([x, y])[:-1].ravel().tolist()  # Sin repetir el primer punto.


def main(forzar):
    a = ajustes()
    puntos = estaciones()
    c = caja(puntos)
    js = descargar(c) if forzar or not CRUDO.exists() else leer()
    centros = [Point(A_UTM.transform(*p)) for p in puntos]
    arbol = STRtree(centros)
    cerca = lambda g: len(arbol.query(g, predicate="dwithin", distance=RADIO_M)) > 0

    edificios, arboles, plantas = [], [], []
    for e in js["elements"]:
        t = e.get("tags", {})
        if e["type"] == "node":
            p = Point(A_UTM.transform(e["lon"], e["lat"]))
            if cerca(p):
                arboles.append(p)
            continue
        p = poligono(e)
        if p is None or p.is_empty or p.area < AREA_MIN_M2 or not cerca(p):
            continue
        b = {"geom": p.simplify(SIMPLIFICAR_M), "planta": p, "height": _num(t.get("height")),
             "plantas": _num(t.get("building:levels")), "nombre": t.get("name"), "tipo": t.get("building")}
        if b["plantas"]:
            plantas.append(b["plantas"])
        edificios.append(b)
    hp = a["altura_planta_m"]
    mediana = float(np.median(plantas)) if plantas else 4.0
    origen = (round(c[1], 4), round(c[0], 4))
    salida, origenes = [], {"height": 0, "fuente": 0, "plantas": 0, "mediana": 0}
    for b in edificios:
        conocida = a["alturas_conocidas_m"].get(b["nombre"])
        if b["height"]:
            h, k = b["height"], "height"
        elif conocida:
            h, k = float(conocida), "fuente"
        elif b["plantas"]:
            h, k = b["plantas"] * hp, "plantas"
        else:
            h, k = mediana * hp, "mediana"
        origenes[k] += 1
        partes = getattr(b["geom"], "geoms", [b["geom"]])
        for parte in partes:
            if parte.geom_type != "Polygon" or parte.area < AREA_MIN_M2:
                continue
            anillos = [plano(parte.exterior, origen)] + [plano(i, origen) for i in parte.interiors]
            salida.append([round(h * 10)] + anillos)
    arboles_xy = []
    for p in arboles:
        lon, lat = A_WGS.transform(p.x, p.y)
        arboles_xy += [round((lon - origen[0]) / ESCALA), round((lat - origen[1]) / ESCALA)]
    SALIDA.write_text(json.dumps({
        "origen": origen, "escala": ESCALA, "radio_m": RADIO_M,
        "alturas": {"por_planta_m": hp, "mediana_plantas": mediana, "origen": origenes},
        "arbol": {"altura_m": a["arbol_altura_m"], "radio_m": a["arbol_radio_m"]},
        "edificios": salida, "arboles": arboles_xy,
        "atribucion": "Edificios y árboles: © OpenStreetMap contributors (ODbL)",
    }, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"{len(salida)} edificios, {len(arboles)} árboles; alturas: {origenes}; "
          f"{SALIDA.stat().st_size / 1e6:.1f} MB")
    revisar(edificios)


def revisar(edificios):
    """Estaciones de la red adoptada frente a las plantas de los edificios de OSM."""
    plantas = [b["planta"] for b in edificios]
    arbol = STRtree(plantas)

    def mide(lon, lat):
        p = Point(A_UTM.transform(lon, lat))
        dentro = [i for i in arbol.query(p, predicate="within")]
        cerca = arbol.nearest(p)
        circulo = p.buffer(RADIO_LIBRE_M)
        ocupado = unary_union([plantas[i] for i in arbol.query(circulo)]).intersection(circulo).area
        return dentro, plantas[cerca].distance(p), 1 - ocupado / circulo.area

    filas = []
    for s in json.loads(RED_ADOPTADA.read_text(encoding="utf-8"))["estaciones"]:
        dentro, fachada, libre = mide(s["lon"], s["lat"])
        antes, _, _ = mide(s["lon_original"], s["lat_original"])
        filas.append({
            "estacion": s["nombre"], "station_id": s["id"], "direccion": s["direccion"], "lugar": s["lugar"],
            "motivo": s["motivo"], "dentro_edificio": bool(dentro), "dentro_edificio_antes": bool(antes),
            "edificio_tipo": edificios[dentro[0]]["tipo"] if dentro else "",
            "fachada_m": round(fachada, 1), f"libre_{RADIO_LIBRE_M}m_pct": round(100 * libre, 1),
        })
    import pandas as pd
    t = pd.DataFrame(filas)
    REVISION.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(REVISION, index=False, lineterminator="\n")
    print(f"Revisión: {int(t.dentro_edificio_antes.sum())} estaciones dentro de un edificio antes del ajuste, "
          f"{int(t.dentro_edificio.sum())} después ({', '.join(t.loc[t.dentro_edificio, 'estacion'])}); "
          f"suelo libre a {RADIO_LIBRE_M} m: mediana {t[f'libre_{RADIO_LIBRE_M}m_pct'].median():.0f} %")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--descargar", action="store_true", help="vuelve a pedir los edificios a Overpass")
    main(p.parse_args().descargar)
