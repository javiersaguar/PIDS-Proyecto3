"""Ajuste fino de cada estación a un sitio accesible a pie y junto al transporte público.

La red elegida (`ubicacion.py`, RED_RECOMENDADA) sitúa cada estación en un extremo observado.
Aquí se revisa estación a estación y se mueve unos metros si así queda en espacio público y
más cerca de una parada de metro, tranvía o autobús, con tres condiciones:

- El número de viajes cubiertos no baja (regla «recuento», la del afinado de `ubicacion.py`).
- Se mantiene la separación mínima de 375 m con el resto de estaciones.
- El desplazamiento no pasa de la vecindad del afinado (VECINDAD_M = 150 m).

Criterio, de la guía de ubicación de estaciones de NACTO (*Bike Share Station Siting Guide*,
2016, p. 27): «planners should make every effort to site bike share stations near transit
stops», sin estorbar el acceso a la parada, y en la acera con al menos 6 pies (1,8 m) de paso
libre. Para cada estación se toman las paradas a menos de la vecindad, ordenadas por salidas
diarias (GTFS de Roma Mobilità; el metro cuenta en sus entradas de OpenStreetMap), y la
estación se acerca a la primera parada a la que puede acercarse sin romper las condiciones.
Sin paradas al alcance, solo se lleva a espacio público si no lo está.

Los puntos posibles son calles y espacios peatonales de OpenStreetMap (cada 5 m) y los
aparcamientos de bicis y motos existentes. Se excluyen autopistas, vías rápidas, túneles,
puentes y escaleras.

Órdenes:
- `descargar`: OpenStreetMap (Overpass) y GTFS, con su ficha `.meta.json`.
- `ajustar`: posición accesible de cada estación (T28_ubicacion_accesible) y actualización de
  T28_ubicacion_final_estaciones para la red recomendada.
- `fichas`: dirección (calle y número de OpenStreetMap) y foto de Wikimedia Commons más
  cercana de cada estación (T28_estaciones_fichas).

Uso: `python movilidad/accesibilidad.py <orden>`.
"""

import gzip
import hashlib
import json
import re
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from comun.config import ruta
from redes import extremos, guardar, leer
from ubicacion import (REGLA_AFINADO, RED_RECOMENDADA, VECINDAD_M, distancia_minima, medir, proyectar, solape,
                       viajes_mes)

RADIO_M = 300
SEPARACION_M = 375
PASO_M = 5
AGENTE = "academic-research-script/1.0 (urllib)"
OSM = ruta("externos") / "osm"
# Las capas de este estudio van aparte: peatones.py toma el último osm_roma_*.meta.json de OSM.
PROPIAS = OSM / "accesibilidad"
GTFS = ruta("externos") / "gtfs" / "rome_static_gtfs_2026-12-01.zip"
GTFS_URL = "https://romamobilita.it/wp-content/uploads/shared/rome_static_gtfs.zip"
FECHA_OSM = "2026-12-01"
# Caja de la red con un margen de unos 400 m (sur, oeste, norte, este).
CAJA = (41.826, 12.438, 41.941, 12.536)
CONSULTAS = {
    "transporte": "[out:json][timeout:180];("
                  "node[\"railway\"~\"^(subway_entrance|station|halt|tram_stop)$\"]({c});"
                  "node[\"highway\"=\"bus_stop\"]({c});"
                  "node[\"public_transport\"~\"^(platform|station)$\"]({c}););out body qt;",
    "aparcamientos": "[out:json][timeout:180];("
                     "nwr[\"amenity\"~\"^(bicycle_parking|motorcycle_parking)$\"]({c});"
                     "nwr[\"amenity\"=\"parking\"][\"small_electric_vehicle\"]({c}););out center tags qt;",
    "peatonal": "[out:json][timeout:240];("
                "way[\"highway\"~\"^(footway|pedestrian|path|cycleway|steps|living_street|corridor)$\"]({c});"
                "way[\"place\"=\"square\"]({c});"
                "way[\"area:highway\"]({c}););out geom qt;",
}
# Capas ya archivadas (osm_roma_*_2026-11-19): calles y vías principales.
CALLES = (OSM / "osm_roma_calles_2026-11-19.json.gz", OSM / "osm_roma_vias_2026-11-19.json.gz")
EXCLUIDAS = {"motorway", "motorway_link", "trunk", "trunk_link", "steps", "corridor"}
PEATONAL = {"footway", "pedestrian", "path", "cycleway", "living_street"}


def fichero_osm(capa):
    return PROPIAS / f"osm_roma_{capa}_{FECHA_OSM}.json.gz"


def pedir(url, datos=None, intentos=4):
    """Descarga con reintentos: Overpass devuelve 502 o 504 cuando está cargado."""
    for intento in range(intentos):
        try:
            req = Request(url, data=urlencode(datos).encode() if datos else None, headers={"User-Agent": AGENTE})
            with urlopen(req, timeout=600) as r:
                return r.read()
        except HTTPError as e:
            if e.code not in (429, 502, 503, 504) or intento == intentos - 1:
                raise
            time.sleep(60 * (intento + 1))
        except (URLError, TimeoutError):
            # Cortes de red o de DNS pasajeros.
            if intento == intentos - 1:
                raise
            time.sleep(30 * (intento + 1))


def descargar():
    PROPIAS.mkdir(parents=True, exist_ok=True)
    meta = {"fuente": "OpenStreetMap, servida por la Overpass API (https://overpass-api.de/)",
            "licencia": "Open Database License (ODbL) 1.0", "atribucion": "© OpenStreetMap contributors",
            "caja": dict(zip(("sur", "oeste", "norte", "este"), CAJA)),
            "uso": "Ajuste fino de las estaciones a espacio público y junto al transporte (movilidad/accesibilidad.py).",
            "capas": {}}
    caja = ",".join(map(str, CAJA))
    for capa, plantilla in CONSULTAS.items():
        destino = fichero_osm(capa)
        consulta = plantilla.replace("{c}", caja)
        if not destino.exists():
            crudo = pedir("https://overpass-api.de/api/interpreter", {"data": consulta})
            destino.write_bytes(gzip.compress(crudo, mtime=0))
            time.sleep(5)
        crudo = gzip.decompress(destino.read_bytes())
        meta["capas"][capa] = {"fichero": destino.name, "consulta": consulta,
                               "osm_base": json.loads(crudo)["osm3s"]["timestamp_osm_base"],
                               "elementos": len(json.loads(crudo)["elements"]),
                               "sha256": hashlib.sha256(crudo).hexdigest()}
        print(capa, meta["capas"][capa]["elementos"], "elementos")
    (PROPIAS / f"osm_roma_accesibilidad_{FECHA_OSM}.meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not GTFS.exists():
        GTFS.parent.mkdir(parents=True, exist_ok=True)
        GTFS.write_bytes(pedir(GTFS_URL))
    z = zipfile.ZipFile(GTFS)
    fechas = pd.read_csv(z.open("calendar_dates.txt"), dtype=str)["date"]
    (GTFS.parent / "rome_static_gtfs.meta.json").write_text(json.dumps({
        "fuente": "Roma Servizi per la Mobilità, GTFS estático de la red de transporte público de Roma",
        "url": GTFS_URL, "fichero": GTFS.name, "fecha_descarga": "2026-12-01",
        "licencia": "Open data de Roma Mobilità (ver https://romamobilita.it/it/tecnologie/open-data)",
        "sha256": hashlib.sha256(GTFS.read_bytes()).hexdigest(), "bytes": GTFS.stat().st_size,
        "servicio_desde": fechas.min(), "servicio_hasta": fechas.max(),
        "uso": "Salidas diarias por parada para ordenar las paradas cercanas a cada estación.",
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("GTFS", GTFS.stat().st_size // 2**20, "MB")


def elementos(fichero):
    return json.loads(gzip.decompress(Path(fichero).read_bytes()))["elements"]


# ---------------------------------------------------------------------------------------
# Paradas y salidas diarias
# ---------------------------------------------------------------------------------------

MODOS = {0: "tranvía", 1: "metro", 2: "tren", 3: "autobús", 7: "funicular"}


def dia_laborable():
    """Miércoles con más servicios activos en el GTFS: día laborable de referencia. Las primeras
    fechas del fichero solo traen unos pocos servicios residuales del horario anterior."""
    cal = pd.read_csv(zipfile.ZipFile(GTFS).open("calendar_dates.txt"), dtype=str)
    n = cal.groupby("date").size()
    miercoles = n[pd.to_datetime(n.index).day_of_week == 2]
    return miercoles.idxmax()


def paradas():
    """Paradas del GTFS con salidas el día de referencia, modo y líneas. Las estaciones de metro
    se sustituyen por sus entradas de OpenStreetMap (cada entrada hereda la estación más cercana)."""
    z = zipfile.ZipFile(GTFS)
    dia = dia_laborable()
    cal = pd.read_csv(z.open("calendar_dates.txt"), dtype=str)
    servicios = set(cal.loc[cal["date"].eq(dia) & cal["exception_type"].eq("1"), "service_id"])
    trips = pd.read_csv(z.open("trips.txt"), dtype=str, usecols=["trip_id", "route_id", "service_id"])
    trips = trips[trips["service_id"].isin(servicios)]
    rutas = pd.read_csv(z.open("routes.txt"), dtype=str, usecols=["route_id", "route_short_name", "route_type"])
    trips = trips.merge(rutas, on="route_id")
    partes = []
    for trozo in pd.read_csv(z.open("stop_times.txt"), dtype=str, usecols=["trip_id", "stop_id", "stop_sequence"],
                             chunksize=2_000_000):
        partes.append(trozo[trozo["trip_id"].isin(trips["trip_id"])])
    st = pd.concat(partes)
    st["stop_sequence"] = st["stop_sequence"].astype(int)
    ultima = st.groupby("trip_id")["stop_sequence"].transform("max")
    st = st[st["stop_sequence"] < ultima].merge(trips[["trip_id", "route_short_name", "route_type"]], on="trip_id")
    por_parada = st.groupby("stop_id").agg(
        salidas=("trip_id", "size"), modo=("route_type", lambda s: int(s.astype(int).mode()[0])),
        lineas=("route_short_name", lambda s: " ".join(sorted(set(s), key=lambda x: (len(x), x)))))
    stops = pd.read_csv(z.open("stops.txt"), dtype=str, usecols=["stop_id", "stop_name", "stop_lat", "stop_lon"])
    p = stops.merge(por_parada, left_on="stop_id", right_index=True)
    p[["lat", "lon"]] = p[["stop_lat", "stop_lon"]].astype(float)
    s, o, n, e = CAJA
    p = p[p["lat"].between(s, n) & p["lon"].between(o, e)].drop(columns=["stop_lat", "stop_lon"])
    p["modo"] = p["modo"].map(MODOS).fillna("otro")
    # El metro tiene una parada por andén: se agrupa por estación (mismo nombre) y se sitúa en
    # sus entradas de OpenStreetMap.
    metro = p[p["modo"].eq("metro")]
    resto = p[~p["modo"].eq("metro")]
    estaciones_m = metro.groupby("stop_name").agg(salidas=("salidas", "sum"), lineas=("lineas", lambda s: " ".join(sorted(set(" ".join(s).split())))),
                                                 lat=("lat", "mean"), lon=("lon", "mean")).reset_index()
    entradas = pd.DataFrame([{"lat": x["lat"], "lon": x["lon"], "nombre_entrada": x.get("tags", {}).get("name", "")}
                             for x in elementos(fichero_osm("transporte"))
                             if x.get("tags", {}).get("railway") == "subway_entrance"])
    filas = []
    if len(entradas) and len(estaciones_m):
        _, cual = cKDTree(proyectar(estaciones_m[["lon", "lat"]].to_numpy())).query(proyectar(entradas[["lon", "lat"]].to_numpy()))
        for (_, ent), k in zip(entradas.iterrows(), cual):
            m = estaciones_m.iloc[k]
            filas.append({"stop_id": f"metro:{m['stop_name']}:{len(filas)}", "stop_name": f"Metro {m['stop_name']}",
                          "salidas": m["salidas"], "modo": "metro", "lineas": m["lineas"], "lat": ent["lat"], "lon": ent["lon"]})
    con_entrada = {f["stop_name"] for f in filas}
    sin_entrada = estaciones_m[~("Metro " + estaciones_m["stop_name"]).isin(con_entrada)]
    filas += [{"stop_id": f"metro:{m['stop_name']}", "stop_name": f"Metro {m['stop_name']}", "salidas": m["salidas"],
               "modo": "metro", "lineas": m["lineas"], "lat": m["lat"], "lon": m["lon"]} for _, m in sin_entrada.iterrows()]
    return pd.concat([resto, pd.DataFrame(filas)], ignore_index=True), dia


# ---------------------------------------------------------------------------------------
# Puntos posibles: calles, espacios peatonales y aparcamientos
# ---------------------------------------------------------------------------------------

def muestrear(geom, paso=PASO_M):
    ll = np.array([[g["lon"], g["lat"]] for g in geom])
    xy = proyectar(ll)
    tramos = np.hypot(*np.diff(xy, axis=0).T)
    puntos = [ll[:1]]
    for a, b, d in zip(ll[:-1], ll[1:], tramos):
        k = max(1, int(d // paso))
        t = np.arange(1, k + 1)[:, None] / k
        puntos.append(a + (b - a) * t)
    return np.vstack(puntos)


def puntos_posibles():
    filas = []
    vistos = set()
    capas = [elementos(f) for f in CALLES] + [elementos(fichero_osm("peatonal"))]
    for capa in capas:
        for w in capa:
            if w["type"] != "way" or "geometry" not in w or w["id"] in vistos:
                continue
            vistos.add(w["id"])
            t = w.get("tags", {})
            hw = t.get("highway", "")
            if hw in EXCLUIDAS or t.get("tunnel", "no") != "no" or t.get("bridge", "no") != "no" \
                    or t.get("access") in ("private", "no") or t.get("covered") == "yes":
                continue
            tipo = "peatonal" if (hw in PEATONAL or "place" in t or "area:highway" in t or t.get("footway") == "sidewalk") else "calle"
            nombre = t.get("name", "")
            for lon, lat in muestrear(w["geometry"]):
                filas.append((lon, lat, tipo, nombre, hw or t.get("area:highway", "plaza")))
    for x in elementos(fichero_osm("aparcamientos")):
        c = x.get("center", x)
        if "lat" in c:
            tipo_ap = "aparcamiento de bicis" if x["tags"].get("amenity") == "bicycle_parking" else "aparcamiento de motos"
            filas.append((c["lon"], c["lat"], "aparcamiento", x["tags"].get("name", ""), tipo_ap))
    p = pd.DataFrame(filas, columns=["lon", "lat", "tipo", "via", "clase"]).drop_duplicates(["lon", "lat"])
    return p.reset_index(drop=True)


# ---------------------------------------------------------------------------------------
# Ajuste
# ---------------------------------------------------------------------------------------

ORDEN_TIPO = {"aparcamiento": 0, "peatonal": 1, "calle": 2}
NIVEL_MODO = {"metro": 0, "tren": 0, "tranvía": 1, "autobús": 2}
# Misma regla que el afinado de la red (REGLA_AFINADO en ubicacion.py): con «recuento» el número
# de viajes cubiertos no puede bajar; con «viajes», ningún viaje cubierto puede perder la cobertura.
REGLA = REGLA_AFINADO


def ajustar():
    mes = viajes_mes()
    n = len(mes)
    pts = extremos(mes)
    xy_e = proyectar(pts)
    arbol_e = cKDTree(xy_e)
    est = leer("T28_ubicacion_final_estaciones").query("network_id == @RED_RECOMENDADA").reset_index(drop=True)
    if "lon_original" in est:
        est[["lon", "lat"]] = est[["lon_original", "lat_original"]].to_numpy()
    xy_s = proyectar(est[["lon", "lat"]].to_numpy())
    cnt = np.zeros(2 * n, int)
    for p in xy_s:
        cnt[arbol_e.query_ball_point(p, RADIO_M)] += 1
    cubierto = (cnt[:n] > 0) & (cnt[n:] > 0)
    cubiertos_antes = int(cubierto.sum())

    posibles = puntos_posibles()
    xy_p = proyectar(posibles[["lon", "lat"]].to_numpy())
    arbol_p = cKDTree(xy_p)
    par, dia = paradas()
    xy_t = proyectar(par[["lon", "lat"]].to_numpy())
    arbol_t = cKDTree(xy_t)
    print(f"{len(posibles)} puntos posibles, {len(par)} paradas con servicio el {dia}")

    filas = []
    for i, s in est.iterrows():
        actual = xy_s[i].copy()
        otras = np.delete(xy_s, i, axis=0)
        cand = np.asarray(arbol_p.query_ball_point(actual, VECINDAD_M), int)
        cand = cand[np.hypot(*(otras[None] - xy_p[cand][:, None]).transpose(2, 0, 1)).min(axis=1) >= SEPARACION_M] \
            if len(cand) else cand
        propios = np.asarray(arbol_e.query_ball_point(actual, RADIO_M), int)

        def valida(c):
            nuevos = np.asarray(arbol_e.query_ball_point(xy_p[c], RADIO_M), int)
            prueba = cnt.copy()
            prueba[propios] -= 1
            prueba[nuevos] += 1
            # Solo pueden perder cobertura los viajes con algún extremo cerca de esta estación.
            v = np.unique(np.r_[propios, nuevos] % n)
            despues = (prueba[v] > 0) & (prueba[v + n] > 0)
            if REGLA == "viajes":
                return bool(np.all(~cubierto[v] | despues)), nuevos
            antes = (cnt[v] > 0) & (cnt[v + n] > 0)
            return bool(despues.sum() >= antes.sum()), nuevos

        validas = {}
        for c in cand:
            ok, nuevos = valida(c)
            if ok:
                validas[int(c)] = nuevos
        cercanas = np.asarray(arbol_t.query_ball_point(actual, VECINDAD_M), int)
        orden = sorted(cercanas, key=lambda k: (-par.iloc[k]["salidas"], np.hypot(*(xy_t[k] - actual))))
        elegido, objetivo = None, None
        # Por tipo de transporte (metro y tren, tranvía, autobús): la estación va al punto válido
        # más cercano a una parada de ese tipo, si así queda más cerca que ahora de alguna de ellas.
        for nivel in sorted({NIVEL_MODO.get(m, 3) for m in par["modo"].iloc[cercanas]}):
            if not validas:
                break
            ks = [k for k in cercanas if NIVEL_MODO.get(par.iloc[k]["modo"], 3) == nivel]
            vc = np.array(list(validas))
            d = np.hypot(*(xy_p[vc][:, None] - xy_t[ks][None]).transpose(2, 0, 1))
            sal = par["salidas"].to_numpy()[ks]
            # Cercanía a la parada, después más salidas y después el tipo de lugar.
            claves = [(round(d[a, b]), -sal[b], ORDEN_TIPO[posibles.at[vc[a], "tipo"]]) for a in range(len(vc)) for b in range(len(ks))]
            a, b = divmod(min(range(len(claves)), key=claves.__getitem__), len(ks))
            if d[a, b] < np.hypot(*(actual - xy_t[ks[b]])):
                elegido, objetivo = int(vc[a]), ks[b]
                break
        motivo = "hacia la parada" if elegido is not None else ""
        if elegido is None and validas:
            # Sin parada a la que acercarse: el punto público más próximo a la posición actual.
            c = min(validas, key=lambda c: np.hypot(*(xy_p[c] - actual)))
            elegido, motivo = c, "a espacio público"
            if len(orden):
                objetivo = orden[0]
        if elegido is None:
            motivo = "sin punto válido: se queda"
        nuevo = xy_p[elegido] if elegido is not None else actual
        if elegido is not None:
            cnt[propios] -= 1
            cnt[validas[elegido]] += 1
            xy_s[i] = nuevo
        ll = posibles.loc[elegido, ["lon", "lat"]].to_numpy(float) if elegido is not None else est.loc[i, ["lon", "lat"]].to_numpy(float)
        cerca_t = arbol_t.query(nuevo)
        t_cerca = par.iloc[cerca_t[1]]
        filas.append({
            "station_id": s["station_id"], "lon_original": s["lon"], "lat_original": s["lat"], "lon": ll[0], "lat": ll[1],
            "desplazamiento_m": float(np.hypot(*(nuevo - actual))), "motivo": motivo,
            "tipo_lugar": posibles.at[elegido, "tipo"] if elegido is not None else "original",
            "clase_osm": posibles.at[elegido, "clase"] if elegido is not None else "",
            "via_osm": posibles.at[elegido, "via"] if elegido is not None else "",
            "puntos_validos": len(validas),
            "parada_objetivo": par.iloc[objetivo]["stop_name"] if objetivo is not None else "",
            "parada_objetivo_modo": par.iloc[objetivo]["modo"] if objetivo is not None else "",
            "parada_objetivo_salidas": int(par.iloc[objetivo]["salidas"]) if objetivo is not None else 0,
            "parada_objetivo_antes_m": float(np.hypot(*(actual - xy_t[objetivo]))) if objetivo is not None else np.nan,
            "parada_objetivo_despues_m": float(np.hypot(*(nuevo - xy_t[objetivo]))) if objetivo is not None else np.nan,
            "parada_cercana": t_cerca["stop_name"], "parada_cercana_modo": t_cerca["modo"],
            "parada_cercana_lineas": t_cerca["lineas"], "parada_cercana_salidas": int(t_cerca["salidas"]),
            "parada_cercana_m": float(cerca_t[0]),
        })
    tabla = pd.DataFrame(filas)
    cubierto_despues = (cnt[:n] > 0) & (cnt[n:] > 0)
    if REGLA == "viajes":
        assert np.all(cubierto_despues[cubierto]), "Un viaje cubierto ha perdido la cobertura"
    assert cubierto_despues.sum() >= cubiertos_antes, "Baja el número de viajes cubiertos"
    d = np.hypot(*(xy_s[:, None] - xy_s[None]).transpose(2, 0, 1)) + np.eye(len(xy_s)) * 1e9
    assert d.min() >= SEPARACION_M - 1e-6, "Se ha roto la separación mínima"
    guardar(tabla.assign(network_id=RED_RECOMENDADA, dia_gtfs=dia), "T28_ubicacion_accesible")
    nueva = est.drop(columns=[c for c in ("lon_original", "lat_original") if c in est]).copy()
    nueva = nueva.merge(tabla[["station_id", "lon", "lat", "lon_original", "lat_original"]], on="station_id",
                        suffixes=("_x", ""))
    nueva = nueva[["network_id", "station_id", "lon", "lat", "extremos", "lon_original", "lat_original"]]
    final = leer("T28_ubicacion_final_estaciones")
    final = pd.concat([final[final["network_id"].ne(RED_RECOMENDADA)], nueva], ignore_index=True)
    guardar(final, "T28_ubicacion_final_estaciones")
    print(f"Viajes cubiertos: {cubiertos_antes} antes, {int(cubierto_despues.sum())} después")
    print(tabla["motivo"].value_counts().to_string())
    print(tabla["desplazamiento_m"].describe().round(1).to_string())
    print(tabla["tipo_lugar"].value_counts().to_string())
    print(tabla[["parada_cercana_m"]].describe().round(1).to_string())
    medidas()


def medidas():
    """Indicadores de la red elegida antes y después del ajuste; actualiza su fila de T28_ubicacion_final."""
    mes = viajes_mes()
    acc = leer("T28_ubicacion_accesible")
    par, _ = paradas()
    arbol = cKDTree(proyectar(par[["lon", "lat"]].to_numpy()))
    filas = []
    for momento, cols in (("antes", ["lon_original", "lat_original"]), ("despues", ["lon", "lat"])):
        ll = acc[cols].to_numpy()
        dp, _ = arbol.query(proyectar(ll))
        filas.append({"momento": momento, "d_mediana_m": float(np.median(distancia_minima(extremos(mes), ll))),
                      **medir(ll, RADIO_M, mes), **solape(ll, RADIO_M), "parada_mediana_m": float(np.median(dp)),
                      "estaciones_parada_50m": int((dp <= 50).sum()), "estaciones_parada_100m": int((dp <= 100).sum())})
    resumen = pd.DataFrame(filas)
    guardar(resumen, "T28_ubicacion_accesible_resumen")
    final = leer("T28_ubicacion_final")
    i = final.index[final["network_id"].eq(RED_RECOMENDADA)]
    for c, v in filas[1].items():
        if c in final.columns:
            final.loc[i, c] = v
    guardar(final, "T28_ubicacion_final")
    print(resumen.round(2).T.to_string())


# ---------------------------------------------------------------------------------------
# Fichas: dirección y foto
# ---------------------------------------------------------------------------------------

RADIO_DIRECCION_M = 100
COMMONS = ruta("externos") / "commons"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
WIKIPEDIA_API = "https://it.wikipedia.org/w/api.php"
RADIO_WIKIPEDIA_M = 300
# Fotos que no enseñan la calle: interiores, obras de arte, planos y detalles.
NO_CALLE = re.compile(r"interior|interno|inside|innen|fresco|affresc|dipint|painting|statu|sculpt|scultur|detail|dettagli|"
                      r"lapide|plaque|targa|map|mappa|pianta|plan\b|logo|stemma|coat of arms|altar|ceiling|soffitt|"
                      r"mosaic|organ|tomb|sarcofag|sarcophag|museo|museum|chapel|cappell|portrait|ritratto|crypt|cripta|"
                      r"inscription|iscrizion|epigraf|coin|moneta|\.svg|\.png|\.tif|\.pdf", re.I)
# Al elegir la foto, el título y las categorías de Commons tienen que hablar de un lugar
# (calle, plaza, estación, edificio, parque) y no de comida, gente, objetos o interiores.
LUGAR = re.compile(r"\b(via|viale|piazza|piazzale|largo|vicolo|lungotevere|circonvallazione|ponte|porta|stazione|"
                   r"station|stazioni|street|streets|square|quartiere|rione|q\d+|stadio|stadium|villa|parco|park|"
                   r"chiesa|church|basilica|palazzo|building|buildings|facade|facciata|exterior|esterno|fermata|"
                   r"metro|tram|scuola|school|ospedale|hospital|mercato|market|mura|walls|fontana|fountain)\b", re.I)
NO_LUGAR = re.compile(r"food|cibo|cuisine|cucina|cake|pastr|dolc|maritozz|pizza|gelato|drink|beer|wine|people|persone|"
                      r"portrait|selfie|animal|cats?\b|dogs?\b|birds?\b|insect|flower|fiori|banner|logo|interior|"
                      r"interno|museum|museo|painting|sculpture|book|manuscript|\bnave\b|navata", re.I)


def puntuacion_lugar(titulo, categorias):
    """2 si las categorías nombran un lugar, 1 si solo el título, 0 si ninguno o si habla de otra cosa."""
    if NO_LUGAR.search(titulo) or NO_LUGAR.search(categorias):
        return 0
    return 2 if LUGAR.search(categorias) else 1 if LUGAR.search(titulo) else 0


def estaciones_red():
    return leer("T28_ubicacion_final_estaciones").query("network_id == @RED_RECOMENDADA").reset_index(drop=True)


def huella(est):
    return hashlib.sha256(est[["station_id", "lon", "lat"]].round(7).to_csv(index=False).encode()).hexdigest()[:16]


def descargar_direcciones(est):
    destino = PROPIAS / f"osm_roma_direcciones_{huella(est)}.json.gz"
    if not destino.exists():
        partes = "".join(f"nwr(around:{RADIO_DIRECCION_M},{la:.7f},{lo:.7f})[\"addr:housenumber\"];"
                         for lo, la in est[["lon", "lat"]].to_numpy())
        consulta = f"[out:json][timeout:240];({partes});out center tags qt;"
        crudo = pedir("https://overpass-api.de/api/interpreter", {"data": consulta})
        destino.write_bytes(gzip.compress(crudo, mtime=0))
        meta = {"fuente": "OpenStreetMap (Overpass API)", "licencia": "ODbL 1.0", "atribucion": "© OpenStreetMap contributors",
                "consulta": f"nwr(around:{RADIO_DIRECCION_M}) con addr:housenumber alrededor de cada estación",
                "estaciones": huella(est), "osm_base": json.loads(crudo)["osm3s"]["timestamp_osm_base"],
                "sha256": hashlib.sha256(crudo).hexdigest()}
        destino.with_suffix("").with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n",
                                                                     encoding="utf-8")
    filas = []
    for x in elementos(destino):
        c, tg = x.get("center", x), x.get("tags", {})
        if "lat" in c and tg.get("addr:street"):
            filas.append({"lon": c["lon"], "lat": c["lat"], "calle": tg["addr:street"], "numero": tg["addr:housenumber"],
                          "cp": tg.get("addr:postcode", "")})
    return pd.DataFrame(filas).drop_duplicates()


def api(url, params, intentos=2):
    """Petición a la API de MediaWiki; devuelve None si sigue ocupada tras los reintentos."""
    for i in range(intentos):
        r = json.loads(pedir(url + "?" + urlencode({**params, "format": "json", "formatversion": 2})))
        if "error" not in r:
            return r
        print("API:", r["error"].get("code"), flush=True)
        time.sleep(5 * (i + 1))
    return None


def candidatos_commons(lat, lon):
    """Ficheros de Commons geolocalizados a menos de VECINDAD_M."""
    r = api(COMMONS_API, {"action": "query", "list": "geosearch", "gscoord": f"{lat:.7f}|{lon:.7f}",
                          "gsradius": VECINDAD_M, "gsnamespace": 6, "gslimit": 50})
    if r is None:
        return None
    return [{"titulo": g["title"], "dist": g["dist"]} for g in r["query"]["geosearch"]]


def candidatos_wikipedia(lat, lon):
    """Foto principal de los artículos de Wikipedia en italiano a menos de RADIO_WIKIPEDIA_M."""
    r = api(WIKIPEDIA_API, {"action": "query", "generator": "geosearch", "ggscoord": f"{lat:.7f}|{lon:.7f}",
                            "ggsradius": RADIO_WIKIPEDIA_M, "ggslimit": 20, "prop": "pageimages|coordinates",
                            "piprop": "name", "colimit": 50}, intentos=4)
    salida = []
    for p in (r or {}).get("query", {}).get("pages", []):
        if p.get("pageimage") and p.get("coordinates"):
            c = p["coordinates"][0]
            dist = float(np.hypot(*(proyectar(np.array([[c["lon"], c["lat"]]])) - proyectar(np.array([[lon, lat]])))[0]))
            salida.append({"titulo": "File:" + p["pageimage"].replace("_", " "), "dist": round(dist, 1),
                           "articulo": p["title"]})
    return sorted(salida, key=lambda x: x["dist"])


def descargar_fotos(est):
    COMMONS.mkdir(parents=True, exist_ok=True)
    destino = COMMONS / f"commons_fotos_{huella(est)}.json.gz"
    if destino.exists():
        return json.loads(gzip.decompress(destino.read_bytes()))
    # Lo descargado se guarda tras cada estación para poder seguir si una API corta la descarga.
    parcial = COMMONS / f"commons_fotos_{huella(est)}.parcial.json"
    respuestas = json.loads(parcial.read_text(encoding="utf-8")) if parcial.exists() else {}
    for n, (_, s) in enumerate(est.iterrows(), 1):
        if s["station_id"] in respuestas:
            continue
        fuente, cand = "commons", candidatos_commons(s["lat"], s["lon"])
        if not cand:
            fuente, cand = "wikipedia", candidatos_wikipedia(s["lat"], s["lon"])
        cand = [c for c in cand if not NO_CALLE.search(c["titulo"])][:10]
        info = []
        if cand:
            r = api(COMMONS_API, {"action": "query", "titles": "|".join(c["titulo"] for c in cand), "prop": "imageinfo",
                                  "iiprop": "url|mime|extmetadata|size", "iiurlwidth": 800}, intentos=4)
            info = (r or {}).get("query", {}).get("pages", [])
        respuestas[s["station_id"]] = {"fuente": fuente, "candidatos": cand, "imageinfo": info}
        parcial.write_text(json.dumps(respuestas), encoding="utf-8")
        print(f"Fotos: {n} de {len(est)} ({fuente}, {len(cand)} candidatas)", flush=True)
        time.sleep(1)
    destino.write_bytes(gzip.compress(json.dumps(respuestas).encode(), mtime=0))
    (COMMONS / f"commons_fotos_{huella(est)}.meta.json").write_text(json.dumps({
        "fuente": "Wikimedia Commons (list=geosearch y prop=imageinfo) y, cuando su búsqueda geográfica no responde, "
                  "la foto principal de los artículos de it.wikipedia cercanos (generator=geosearch, prop=pageimages)",
        "url": [COMMONS_API, WIKIPEDIA_API],
        "consulta": f"Commons: ficheros a menos de {VECINDAD_M} m; Wikipedia: artículos a menos de {RADIO_WIKIPEDIA_M} m",
        "licencia": "La de cada foto (campo LicenseShortName); se muestra con su autor y enlace",
        "fecha_descarga": datetime.now(timezone.utc).isoformat(timespec="seconds"), "estaciones": huella(est)},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    parcial.unlink()
    return respuestas


def limpiar_html(texto):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", texto or "")).strip()


def fichas(est=None, nombre="T28_estaciones_fichas"):
    """Dirección y foto de cada estación. Sin argumentos, las de la red de 300 m (T28); con
    `est` (station_id, lon, lat y opcionalmente via), las de otra red (T95)."""
    est = estaciones_red() if est is None else est.reset_index(drop=True)
    xy = proyectar(est[["lon", "lat"]].to_numpy())
    dirs = descargar_direcciones(est)
    arbol_d = cKDTree(proyectar(dirs[["lon", "lat"]].to_numpy()))
    fotos = descargar_fotos(est)
    acc = leer("T28_ubicacion_accesible").set_index("station_id")
    filas = []
    for i, s in est.iterrows():
        d, k = arbol_d.query(xy[i])
        dr = dirs.iloc[k]
        via = (acc.at[s["station_id"], "via_osm"] if s["station_id"] in acc.index
               else s.get("via", "") if isinstance(s.get("via", ""), str) else "")
        fila = {"station_id": s["station_id"], "lon": s["lon"], "lat": s["lat"],
                "direccion": f"{dr['calle']}, {dr['numero']}" if d <= RADIO_DIRECCION_M else "",
                "codigo_postal": dr["cp"] if d <= RADIO_DIRECCION_M else "",
                "direccion_m": float(d) if d <= RADIO_DIRECCION_M else np.nan,
                "via_osm": via}
        r = fotos.get(s["station_id"], {})
        cand = {c["titulo"]: c for c in r.get("candidatos", [])}
        categorias = {p["title"]: p["imageinfo"][0].get("extmetadata", {}).get("Categories", {}).get("value", "")
                      for p in r.get("imageinfo", []) if p.get("imageinfo")}
        validas = [p for p in r.get("imageinfo", []) if p.get("imageinfo")
                   and p["imageinfo"][0].get("mime") == "image/jpeg" and p["title"] in cand
                   and puntuacion_lugar(p["title"], categorias[p["title"]]) > 0]
        if validas:
            # La que mejor nombra un lugar y, a igualdad, la más cercana.
            p = min(validas, key=lambda p: (-puntuacion_lugar(p["title"], categorias[p["title"]]), cand[p["title"]]["dist"]))
            ii = p["imageinfo"][0]
            meta = ii.get("extmetadata", {})
            fila |= {"foto_url": ii.get("thumburl", ii["url"]), "foto_pagina": ii["descriptionurl"],
                     "foto_titulo": p["title"].removeprefix("File:"), "foto_m": float(cand[p["title"]]["dist"]),
                     "foto_fuente": r["fuente"], "foto_lugar": cand[p["title"]].get("articulo", ""),
                     "foto_autor": limpiar_html(meta.get("Artist", {}).get("value", ""))[:120],
                     "foto_licencia": meta.get("LicenseShortName", {}).get("value", ""),
                     "foto_fecha": limpiar_html(meta.get("DateTimeOriginal", {}).get("value", ""))[:20]}
        filas.append(fila)
    tabla = pd.DataFrame(filas)
    guardar(tabla, nombre)
    print(f"Con dirección: {tabla['direccion'].ne('').sum()} de {len(tabla)}; con foto: {tabla['foto_url'].notna().sum()}")
    print(tabla[["direccion_m", "foto_m"]].describe().round(1).to_string())


def fichas_alternativas():
    """T95: dirección y foto de las estaciones de las redes de 400 m, 500 m y 2,5 veces."""
    for slug in ("r400", "r500", "x25"):
        fichas(leer(f"T88_estaciones_{slug}")[["station_id", "lon", "lat", "via"]], f"T95_fichas_{slug}")


if __name__ == "__main__":
    {"descargar": descargar, "ajustar": ajustar, "medidas": medidas, "fichas": fichas,
     "fichas_alternativas": fichas_alternativas}[sys.argv[1]]()
