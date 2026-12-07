"""T122. Sitio de instalación de las estaciones que caen dentro de un bloque de viviendas.

La revisión de T28 (`edificios_web.py`, `T28_ubicacion_edificios`) deja dos estaciones de la red
adoptada dentro de la planta de un bloque de viviendas de OpenStreetMap. Cada una se lleva al
punto más cercano que cumpla tres condiciones:

- es uno de los puntos de calle, plaza o acera del ajuste de accesibilidad
  (`accesibilidad.puntos_posibles`);
- queda fuera de los edificios y a `FACHADA_MIN_M` o más de la fachada;
- queda a 375 m o más del resto de estaciones.

`FACHADA_MIN_M` es el fondo de la marquesina (`estacion_recarga/config.yaml`) más los 1,8 m de
paso libre de la guía de NACTO (2016, p. 27), el mismo criterio que el ajuste de accesibilidad.

La red de cálculo no cambia: las tablas de T28 a T121 siguen con la posición del diseño. Se mide
cuánto cambiaría el resultado de febrero con los dos sitios: viajes cubiertos y viajes atendidos
con la flota adoptada y el rebalanceo base. Los sitios se llevan además a la web, a los
escenarios de la red adoptada.

Los edificios son los de la vista de calle de la web (`frontend/public/estaciones/edificios.json`).
Salen de la descarga archivada de OpenStreetMap, simplificados a 0,3 m.

Salidas:
- `T122_sitios.csv`: posición del diseño y sitio de cada estación.
- `T122_efecto.csv`: febrero con la posición del diseño y con los sitios.
- lon y lat de esas estaciones en `frontend/public/estaciones/escenarios/*/red.json`.

Uso: `python movilidad/sitio_viviendas.py`.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

from accesibilidad import puntos_posibles
from comun.config import cargar_config
from comun.datos import cargar_viajes
from edificios_web import A_UTM
from inventario import Demanda, Red, repartir_flota, simular
from redes import distancias, guardar, leer
from ubicacion import VECINDAD_M

RAIZ = Path(__file__).resolve().parents[1]
EDIFICIOS = RAIZ / "frontend" / "public" / "estaciones" / "edificios.json"
ESCENARIOS = RAIZ / "frontend" / "public" / "estaciones" / "escenarios"
PASO_LIBRE_M = 1.8  # NACTO (2016), p. 27: 6 pies de paso libre en la acera
SEPARACION_M = 375
SERVICIO_OBJETIVO = 95
MOTIVO = "fuera de un bloque de viviendas"
FONDO_MARQUESINA_M = yaml.safe_load((RAIZ / "estacion_recarga" / "config.yaml").read_text(encoding="utf-8"))[
    "emplazamiento"]["fondo_marquesina_m"]
FACHADA_MIN_M = FONDO_MARQUESINA_M + PASO_LIBRE_M


def plantas():
    """Plantas de los edificios de la web, en UTM 33N."""
    js = json.loads(EDIFICIOS.read_text(encoding="utf-8"))
    origen, escala = js["origen"], js["escala"]

    def anillo(r):
        a = np.asarray(r, float).reshape(-1, 2)
        return list(zip(*A_UTM.transform(origen[0] + a[:, 0] * escala, origen[1] + a[:, 1] * escala)))

    return [Polygon(anillo(b[1]), [anillo(r) for r in b[2:]]).buffer(0) for b in js["edificios"]]


def buscar_sitios():
    revision = leer("T28_ubicacion_edificios")
    viviendas = revision[revision["dentro_edificio"] & revision["edificio_tipo"].eq("apartments")]
    acc = leer("T28_ubicacion_accesible").set_index("station_id")
    edificios = plantas()
    arbol = STRtree(edificios)
    posibles = puntos_posibles()
    ll_p = posibles[["lon", "lat"]].to_numpy(float)
    actuales = acc[["lon", "lat"]].copy()
    filas = []
    for s in viviendas.itertuples():
        diseno = acc.loc[s.station_id, ["lon", "lat"]].to_numpy(float)
        d = distancias(ll_p, diseno[None])[:, 0]
        otras = actuales.drop(index=s.station_id).to_numpy(float)
        elegido = None
        for k in np.flatnonzero(d <= VECINDAD_M)[np.argsort(d[d <= VECINDAD_M], kind="stable")]:
            p = Point(A_UTM.transform(*ll_p[k]))
            if len(arbol.query(p, predicate="within")):
                continue
            fachada = edificios[arbol.nearest(p)].distance(p)
            if fachada < FACHADA_MIN_M or distancias(ll_p[k][None], otras).min() < SEPARACION_M:
                continue
            elegido = k
            break
        assert elegido is not None, f"{s.estacion}: sin sitio fuera de los edificios a menos de {VECINDAD_M} m"
        actuales.loc[s.station_id] = ll_p[elegido]
        filas.append({
            "estacion": s.estacion, "station_id": s.station_id, "direccion": s.direccion,
            "lon_diseno": diseno[0], "lat_diseno": diseno[1],
            "lon": ll_p[elegido, 0], "lat": ll_p[elegido, 1], "desplazamiento_m": float(d[elegido]),
            "fachada_m": float(fachada), "tipo_lugar": posibles.at[elegido, "tipo"],
            "clase_osm": posibles.at[elegido, "clase"], "via_osm": posibles.at[elegido, "via"],
        })
    return pd.DataFrame(filas)


def efecto(sitios):
    """Febrero con la posición del diseño y con los sitios, con la flota adoptada (T34)."""
    reb = cargar_config()["movilidad"]["rebalanceo_base_patinetes_dia"]
    catalogo = leer("T32_estaciones")
    red_id = catalogo["network_id"].iloc[0]
    radio = float(leer("T28_finalistas").query("network_id == @red_id")["radio_m"].iloc[0])
    curva = leer("T34_curva_flota").query("rebalanceo_max == @reb").set_index("flota")
    flota = int(curva.index[curva["pct_atendidos_cubiertos"].ge(SERVICIO_OBJETIVO)].min())
    anclajes = catalogo["anclajes"].to_numpy(int)
    stock = repartir_flota(catalogo["stock_diseno"].to_numpy(int), anclajes, flota)
    viajes = cargar_viajes()
    filas = []
    for caso, tabla in (("diseno", catalogo), ("sitios", catalogo.copy())):
        if caso == "sitios":
            nuevos = sitios.set_index("station_id")
            mover = tabla["station_id"].isin(nuevos.index)
            tabla.loc[mover, ["lon", "lat"]] = nuevos.loc[tabla.loc[mover, "station_id"], ["lon", "lat"]].to_numpy()
        red = Red.de_tabla(tabla, radio)
        dem = Demanda.de_viajes(viajes, red)
        r = simular(dem, red, stock, anclajes, reb).resumen
        filas.append({"caso": caso, "flota": flota, "viajes": dem.n, "cubiertos": int(dem.cubierto.sum()),
                      **{k: v for k, v in r.items() if k != "desvio"}})
    t = pd.DataFrame(filas)
    # Con la posición del diseño sale lo mismo que en T34.
    assert int(t.at[0, "n_atendido"]) == int(curva.at[flota, "n_atendido"])
    return t


def llevar_a_la_web(sitios):
    """Los escenarios de la red adoptada dibujan esas estaciones en su sitio."""
    nuevos = sitios.set_index("station_id")
    cambiados = 0
    for ruta in sorted(ESCENARIOS.glob("*/red.json")):
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        tocado = False
        for e in datos["estaciones"]:
            if e["id"] not in nuevos.index:
                continue
            s = nuevos.loc[e["id"]]
            if not (np.isclose(e["lon"], s.lon_diseno, atol=1e-7) and np.isclose(e["lat"], s.lat_diseno, atol=1e-7)) \
                    and not (np.isclose(e["lon"], s.lon, atol=1e-7) and np.isclose(e["lat"], s.lat, atol=1e-7)):
                continue  # Otra red con una estación en la misma celda, en otra posición.
            e |= sitio_web(e, s)
            tocado = True
        if tocado:
            ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                            encoding="utf-8")
            cambiados += 1
    return cambiados


def sitio_web(e, s):
    """Campos de la ficha de la web para una estación llevada a su sitio."""
    desde = distancias(np.array([[e["lon_original"], e["lat_original"]]]), np.array([[s.lon, s.lat]]))[0, 0]
    return {"lon": round(float(s.lon), 7), "lat": round(float(s.lat), 7), "desplazamiento_m": round(float(desde), 1),
            "motivo": MOTIVO, "lugar": s.tipo_lugar, "via": s.via_osm if isinstance(s.via_osm, str) else ""}


def main():
    sitios = buscar_sitios()
    guardar(sitios, "T122_sitios")
    t = efecto(sitios)
    guardar(t, "T122_efecto")
    n = llevar_a_la_web(sitios)
    print(sitios[["estacion", "direccion", "desplazamiento_m", "fachada_m", "tipo_lugar", "via_osm"]].round(1).to_string(index=False))
    print(t[["caso", "flota", "cubiertos", "n_atendido", "pct_atendidos_cubiertos"]].to_string(index=False))
    print(f"Escenarios de la web actualizados: {n}")


if __name__ == "__main__":
    main()
