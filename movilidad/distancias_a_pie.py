"""T94. Distancia a pie por las calles de Roma de cada extremo de viaje a las estaciones.

Hasta ahora el acceso a las estaciones se medía en línea recta (por un factor de rodeo) y la
ruta peatonal solo se había medido en Tíber y Termini (T29). Aquí se mide en toda Roma y para
las estaciones de las cuatro redes de diseño (300 m, 400 m, 500 m y 2,5 veces el trayecto).

Grafo peatonal: calles y vías del mapa base de OpenStreetMap (descarga del 19/11) más las sendas,
aceras y escaleras de la descarga de accesibilidad (01/12) y una capa con callejones, vías de
servicio, caminos y enlaces (`descargar_extra`), con las reglas de paso de T29
(`peatones.transitable`) y sin cruzar el río ni las vías del tren al enlazar un punto. Cada
punto se engancha al tramo más cercano a menos de `ENLACE_MAX_M`.

Salida:
- `datos/procesados/T94_distancias_pie.npz`: matriz dispersa extremo × estación con las
  distancias a pie de hasta `CORTE_M` (los extremos van en el orden de `viajes_mes()`, primero
  los orígenes y luego los destinos) y la lista de estaciones.
- `resultados/tablas/movilidad/T94_resumen.csv`: por red, acceso en recta y a pie.
- `resultados/tablas/movilidad/T94_validacion_t29.csv`: comparación con T29 en sus sectores.

Uso: `python movilidad/distancias_a_pie.py`.
"""

import gzip
import hashlib
import json
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy.sparse import coo_array
from scipy.sparse.csgraph import dijkstra

from acogida import cargar_criterios
from comun.config import ruta
from peatones import META, OSM, Grafo, cargar_barreras, dentro
from redes import distancias, extremos, guardar, leer
from ubicacion import RED_RECOMENDADA, viajes_mes

CORTE_M = 1_500     # el ×2,5 acepta accesos largos; más allá nadie va andando a coger un patinete
SALIDA = ruta("viajes_limpios").parent / "T94_distancias_pie.npz"
REDES = {"r300": None, "r400": "T88_estaciones_r400", "r500": "T88_estaciones_r500", "x25": "T88_estaciones_x25"}


# Lo que el mapa base no descargó y T29 sí usa: callejones (`service=alley`, muy comunes en el
# centro), pasillos de aparcamiento y demás vías de servicio con etiqueta, caminos y enlaces.
EXTRA = OSM / "accesibilidad" / "osm_roma_peatonal_extra_2026-12-01.json.gz"
CAJA_BASE = (41.79, 12.40, 41.97, 12.58)
CONSULTA_EXTRA = ("[out:json][timeout:240];("
                  'way["highway"~"^(service|residential|unclassified)$"]["service"]({c});'
                  'way["highway"~"^(track|primary_link|secondary_link|tertiary_link)$"]({c});'
                  ");out geom qt;")


def descargar_extra():
    """Descarga (una sola vez) la capa de vías que faltan y guarda su ficha `.meta.json`."""
    meta = EXTRA.with_suffix("").with_suffix(".meta.json")
    if not EXTRA.exists():
        from accesibilidad import pedir
        consulta = CONSULTA_EXTRA.format(c=",".join(f"{x:.2f}" for x in CAJA_BASE))
        crudo = pedir("https://overpass-api.de/api/interpreter", {"data": consulta})
        EXTRA.write_bytes(gzip.compress(crudo, mtime=0))
        meta.write_text(json.dumps({
            "fuente": "OpenStreetMap, servida por la Overpass API (https://overpass-api.de/)",
            "licencia": "Open Database License (ODbL) 1.0", "atribucion": "© OpenStreetMap contributors",
            "uso": "Grafo peatonal de toda Roma de T94 (movilidad/distancias_a_pie.py)", "consulta": consulta,
            "osm_base": json.loads(crudo)["osm3s"]["timestamp_osm_base"],
            "fecha_descarga_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "elementos": len(json.loads(crudo)["elements"]), "sha256": hashlib.sha256(crudo).hexdigest()},
            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return json.loads(meta.read_text(encoding="utf-8"))


def capas():
    """Ficheros OSM del grafo con su huella, en el formato que espera `Grafo.desde_sector`."""
    base = json.loads((OSM / "osm_roma_2026-11-19.meta.json").read_text(encoding="utf-8"))["capas"]
    acc = json.loads((OSM / "accesibilidad" / "osm_roma_accesibilidad_2026-12-01.meta.json")
                     .read_text(encoding="utf-8"))["capas"]["peatonal"]
    extra = descargar_extra()
    return {"ficheros": [{"fichero": base[c]["fichero"], "sha256": base[c]["sha256"]} for c in ("calles", "vias")]
            + [{"fichero": f"accesibilidad/{acc['fichero']}", "sha256": acc["sha256"]},
               {"fichero": f"accesibilidad/{EXTRA.name}", "sha256": extra["sha256"]}]}


def estaciones():
    """Estaciones de las cuatro redes, sin repetir: id, posición y redes a las que pertenecen."""
    tablas = []
    for slug, nombre in REDES.items():
        if nombre is None:
            t = leer("T32_estaciones").query("network_id == @RED_RECOMENDADA")
        else:
            t = leer(nombre)
        tablas.append(t[["station_id", "lon", "lat"]].assign(red=slug))
    todas = pd.concat(tablas, ignore_index=True)
    unicas = todas.drop_duplicates("station_id").sort_values("station_id").reset_index(drop=True)
    return unicas[["station_id", "lon", "lat"]], todas


def medir(grafo_enlazado, n_extremos, n_viajes, *, corte_m=CORTE_M):
    """Distancias a pie de hasta corte_m entre cada estación y cada extremo (formato COO).

    Origen → estación se mide en el grafo traspuesto (el peatón va hacia la estación) y
    estación → destino en el original; casi todo el grafo es de doble sentido.
    """
    g = grafo_enlazado.grafo
    nodos = grafo_enlazado.nodo
    enlace = grafo_enlazado.enlace
    est_nodo = nodos[n_extremos:]
    filas, cols, valores = [], [], []
    lados = ((g.T.tocsr(), np.arange(n_viajes)), (g, np.arange(n_viajes, n_extremos)))
    validas = np.flatnonzero(est_nodo >= 0)
    for grafo, extremos_lado in lados:
        con_nodo = extremos_lado[nodos[extremos_lado] >= 0]
        nodo_ext = nodos[con_nodo]
        for inicio in range(0, len(validas), 24):
            bloque = validas[inicio:inicio + 24]
            d = dijkstra(grafo, indices=est_nodo[bloque], limit=corte_m)
            dist = d[:, nodo_ext] + enlace[con_nodo][None, :] + enlace[n_extremos + bloque][:, None]
            b, e = np.nonzero(dist <= corte_m)
            filas.append(con_nodo[e])
            cols.append(bloque[b])
            valores.append(dist[b, e].astype(np.float32))
    if not filas:
        return np.empty(0, dtype=int), np.empty(0, dtype=int), np.empty(0, dtype=np.float32)
    return np.concatenate(filas), np.concatenate(cols), np.concatenate(valores)


# Desplazamiento para que una distancia de 0 m no se confunda con «sin ruta» en la matriz dispersa.
EPS = 1e-3


def matriz(n_extremos, n_estaciones, filas, cols, valores):
    return coo_array((np.asarray(valores, float) + EPS, (filas, cols)), shape=(n_extremos, n_estaciones)).tocsc()


def denso(m, columnas):
    """Distancias a pie de las estaciones dadas (inf si no hay ruta de hasta CORTE_M)."""
    sub = m[:, np.asarray(columnas)].tocoo()
    salida = np.full(sub.shape, np.inf)
    salida[sub.row, sub.col] = sub.data - EPS
    return salida


def resumen(viajes, est, por_red, m):
    radios = cargar_criterios()["criterios"]
    filas = []
    puntos = extremos(viajes)
    for slug, grupo in por_red.groupby("red", sort=False):
        cols = est.index[est.station_id.isin(grupo.station_id)].to_numpy()
        # Sin ruta de hasta CORTE_M cuenta como CORTE_M + 1 para los percentiles.
        pie = np.minimum(denso(m, cols).min(axis=1), CORTE_M + 1)
        recta = distancias(puntos, est.loc[cols, ["lon", "lat"]].to_numpy()).min(axis=1)
        fila = {"red": slug, "estaciones": len(cols), "extremos": len(pie),
                "p50_recta_m": np.median(recta), "p90_recta_m": np.quantile(recta, .9),
                "p50_pie_m": np.median(pie), "p90_pie_m": np.quantile(pie, .9),
                "pct_sin_ruta_corte": 100 * (pie > CORTE_M).mean()}
        for r in (300, 400, 500):
            fila[f"pct_recta_{r}"] = 100 * (recta <= r).mean()
            fila[f"pct_pie_{r}"] = 100 * (pie <= r).mean()
        fila["radio_criterio_m"] = radios[slug].get("radio_m")
        filas.append(fila)
    return pd.DataFrame(filas)


def validar(viajes, est, m):
    """Repite la medida de T29 (300 m, red recomendada) en los núcleos de Tíber y Termini."""
    meta = json.loads(META.read_text(encoding="utf-8"))
    t29 = leer("T29_cobertura_peatonal").query("network_id == @RED_RECOMENDADA").set_index("sector")
    base = leer("T32_estaciones").query("network_id == @RED_RECOMENDADA")
    cols = est.index[est.station_id.isin(base.station_id)].to_numpy()
    n = len(viajes)
    pie = denso(m, cols).min(axis=1)
    po, pd_ = pie[:n], pie[n:]
    filas = []
    for clave, sector in meta["sectores"].items():
        dentro_s = dentro(viajes[["lonO", "latO"]], sector["nucleo"]) & dentro(viajes[["lonD", "latD"]], sector["nucleo"])
        ok = dentro_s & np.isfinite(po) & np.isfinite(pd_)
        cub = (po <= 300) & (pd_ <= 300)
        filas.append({"sector": clave, "viajes_sector": int(dentro_s.sum()), "viajes_comparables": int(ok.sum()),
                      "pct_a_pie_t94": 100 * (cub & ok).sum() / ok.sum(),
                      "pct_a_pie_t29": float(t29.at[clave, "pct_a_pie"]),
                      "viajes_sector_t29": int(t29.at[clave, "viajes_sector"])})
    tabla = pd.DataFrame(filas)
    tabla["diferencia_pp"] = tabla.pct_a_pie_t94 - tabla.pct_a_pie_t29
    return tabla


def principal():
    t = time.time()
    viajes = viajes_mes().reset_index(drop=True)
    est, por_red = estaciones()
    puntos = np.vstack([extremos(viajes), est[["lon", "lat"]].to_numpy()])
    grafo = Grafo.desde_sector(capas())
    print(f"Grafo: {len(grafo.coords)} nodos, {len(grafo.extremos)} tramos ({time.time() - t:.0f} s)", flush=True)
    enlazado = grafo.conectar(puntos, cargar_barreras())
    n_ext = 2 * len(viajes)
    sin_enlace = int((enlazado.nodo[:n_ext] < 0).sum())
    est_sin = est.station_id[enlazado.nodo[n_ext:] < 0].tolist()
    print(f"Extremos sin enlace: {sin_enlace} de {n_ext}; estaciones sin enlace: {est_sin}", flush=True)
    filas, cols, valores = medir(enlazado, n_ext, len(viajes))
    print(f"Pares extremo-estación a menos de {CORTE_M} m: {len(valores)} ({time.time() - t:.0f} s)", flush=True)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(SALIDA, filas=filas.astype(np.int32), cols=cols.astype(np.int32), metros=valores,
                        trip_id=viajes.trip_id.to_numpy(), station_id=est.station_id.to_numpy(str),
                        lon=est.lon.to_numpy(), lat=est.lat.to_numpy(), corte_m=CORTE_M)
    m = matriz(n_ext, len(est), filas, cols, valores)
    tabla = resumen(viajes, est, por_red, m)
    tabla.insert(1, "extremos_sin_enlace", sin_enlace)
    guardar(tabla, "T94_resumen")
    print(tabla.round(1).to_string(index=False))
    val = validar(viajes, est, m)
    guardar(val, "T94_validacion_t29")
    print(val.round(1).to_string(index=False))


def cargar(trip_ids, station_ids):
    """Matriz densa (2n × estaciones) de distancias a pie para los viajes y estaciones dados.

    Los viajes tienen que ir en el orden con que se midió (el de `viajes_mes()`).
    """
    z = np.load(SALIDA, allow_pickle=False)
    if not np.array_equal(z["trip_id"], np.asarray(trip_ids)):
        raise ValueError("Los viajes no coinciden con los de T94: vuelve a ejecutar distancias_a_pie.py.")
    pos = pd.Series(np.arange(len(z["station_id"])), index=z["station_id"])
    faltan = set(station_ids) - set(pos.index)
    if faltan:
        raise ValueError(f"Estaciones sin medir en T94: {sorted(faltan)[:5]}")
    m = matriz(2 * len(trip_ids), len(pos), z["filas"], z["cols"], z["metros"])
    return denso(m, pos.loc[list(station_ids)].to_numpy())


if __name__ == "__main__":
    principal()
