"""Descarga y verifica las entradas de T107 y T108."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.parse import urlencode

import solar
from redes import leer


RAIZ = Path(__file__).resolve().parents[1]
PV = RAIZ / "datos/externos/pvwatts/red"
OSM = RAIZ / "datos/externos/osm/solar_red"
GIS = RAIZ / "datos/externos/pvgis/red"
OVERPASS = "https://overpass-api.de/api/interpreter"
PVGIS = "https://re.jrc.ec.europa.eu/api/v5_3/PVcalc"


def parametros_t52():
    ficha = PV.parent / "pvwatts_v8_8b1e8052a6b4fff_1kw.meta.json"
    return json.loads(ficha.read_text(encoding="utf-8"))["parametros"]


def estaciones():
    return leer("T39_estaciones").query("red == 'habitual' and periodo == 'mes'").sort_values("station_id")


def pedir(url, parametros, *, clave=None, espera=1, post=False):
    """Usa configuración por entrada estándar para excluir la clave de la línea de comandos."""
    consulta = url if post else url + "?" + urlencode(parametros)
    if clave:
        consulta += "&" + urlencode({"api_key": clave})
    for pausa in (0, 5, 15, 30):
        time.sleep(pausa + espera)
        config = f'url = "{consulta}"\n'
        if post:
            config += f'data = "{urlencode(parametros)}"\n'
        p = subprocess.run(
            ["C:/Windows/System32/curl.exe", "--disable", "--silent", "--max-time", "120",
             "--user-agent", "PIDS-micromovilidad/1.0", "--write-out", "\n%{http_code}", "--config", "-"],
            input=config.encode(), capture_output=True,
        )
        cuerpo, _, estado = p.stdout.rpartition(b"\n")
        if not p.returncode and estado == b"200":
            try:
                return json.loads(cuerpo)
            except json.JSONDecodeError:
                continue
        if estado in (b"400", b"401", b"403", b"404"):
            break
    raise RuntimeError(f"No se pudo consultar {url} (HTTP {estado.decode(errors='replace')}).")


def guardar(carpeta, nombre, js, url, parametros, fuente, licencia, uso):
    limpio = json.dumps(solar._sin_clave(js), ensure_ascii=False).encode()
    clave = os.environ.get("NREL_API_KEY")
    if clave and clave.encode() in limpio:
        raise RuntimeError("Respuesta con credencial.")
    solar._guardar(carpeta, nombre, limpio, dict(
        fuente=fuente, url=url, parametros=parametros, licencia=licencia, uso=uso,
    ))


def valida_pv(js):
    if js.get("errors") or any(len(js.get("outputs", {}).get(k, [])) != 8760
                               for k in ("ac", "poa", "dn", "df")):
        raise ValueError("Respuesta de PVWatts sin las cuatro series horarias requeridas.")
    return js


def descargar_pv():
    configuracion = solar.ajustes()["pvwatts"]
    url = configuracion["url"]
    clave = os.environ.get("NREL_API_KEY")
    for i, e in enumerate(estaciones().itertuples(), 1):
        nombre = str(e.station_id)
        param = dict(parametros_t52(), lat=e.lat, lon=e.lon)
        if (PV / f"{nombre}.json.gz").exists():
            js = valida_pv(solar._leer(PV, nombre))
            meta = json.loads((PV / f"{nombre}.meta.json").read_text(encoding="utf-8"))
            if meta["parametros"] != param:
                raise ValueError(f"Parámetros de caché distintos en {nombre}.")
            continue
        if not clave:
            raise RuntimeError("Falta NREL_API_KEY.")
        js = valida_pv(pedir(url, param, clave=clave))
        guardar(PV, nombre, js, url, param, "NLR PVWatts v8",
                "Servicio público de NLR", "T107: producción e irradiancia horarias de una estación por kWp.")
        print(f"PVWatts {i}/128 · {nombre}", flush=True)


def descargar_osm(mapa=False):
    red = estaciones()
    # Cajas con margen para cubrir el radio de 150 m, incluso cerca de bordes.
    for fila in range(3):
        for col in range(3):
            nombre = f"sector_{fila}_{col}"
            if (OSM / f"{nombre}.json.gz").exists():
                solar._leer(OSM, nombre)
                continue
            dy, dx = (red.lat.max() - red.lat.min()) / 3, (red.lon.max() - red.lon.min()) / 3
            s, w = red.lat.min() + fila * dy, red.lon.min() + col * dx
            caja = f"{s-.003:.6f},{w-.004:.6f},{s+dy+.003:.6f},{w+dx+.004:.6f}"
            categorias = ('way[building]', 'relation[building]', 'node[natural=tree]',
                          'way[highway]', 'way[leisure=park]', 'way[landuse=grass]')
            cuerpo = "".join(f"{c}({caja});" for c in categorias)
            param = {"data": f"[out:json][timeout:60];({cuerpo});out geom qt;"}
            url = OVERPASS
            if mapa:
                url = "https://api.openstreetmap.org/api/0.6/map.json"
                sur, oeste, norte, este = caja.split(",")
                param = {"bbox": ",".join((oeste, sur, este, norte))}
            if mapa:
                js = mapa_por_cuadrantes(nombre, url, param)
            else:
                js = pedir(url, param, espera=3, post=True)
            if not js.get("elements") or js.get("remark"):
                raise ValueError(f"Respuesta de Overpass incompleta en {nombre}.")
            guardar(OSM, nombre, js, url, param, "© OpenStreetMap contributors",
                    "ODbL 1.0", "T108: obstáculos, calles y candidatas peatonales.")
            print(f"OSM · {nombre}", flush=True)


def mapa_por_cuadrantes(nombre, url, param):
    """Reduce los recuentos de nodos de la API OSM y archiva los fragmentos originales."""
    oeste, sur, este, norte = map(float, param["bbox"].split(","))
    lon = (oeste + este) / 2
    lat = (sur + norte) / 2
    piezas = (
        (oeste, sur, lon, lat), (lon, sur, este, lat),
        (oeste, lat, lon, norte), (lon, lat, este, norte),
    )
    elementos = {}
    carpeta = OSM / "mapa"
    for i, limites in enumerate(piezas):
        id_pieza = f"{nombre}_{i}"
        parametros = {"bbox": ",".join(f"{n:.7f}" for n in limites)}
        if (carpeta / f"{id_pieza}.json.gz").exists():
            js = solar._leer(carpeta, id_pieza)
        else:
            js = pedir(url, parametros, espera=2)
            guardar(carpeta, id_pieza, js, url, parametros, "© OpenStreetMap contributors",
                    "ODbL 1.0", "Fragmento de la geometría del sector solar.")
        elementos.update({(x["type"], x["id"]): x for x in js["elements"]})
    return {"elements": list(elementos.values()), "fragmentos": [f"{nombre}_{i}" for i in range(len(piezas))]}


def descargar_pvgis():
    red = estaciones()
    for e in red.iloc[[0, len(red)//2, -1]].itertuples():
        nombre = str(e.station_id)
        if (GIS / f"{nombre}.json.gz").exists():
            solar._leer(GIS, nombre)
            continue
        param = {"lat": e.lat, "lon": e.lon, "peakpower": 1, "loss": solar.ajustes()["pvwatts"]["perdidas_pct"],
                 "angle": parametros_t52()["tilt"], "aspect": 0, "usehorizon": 0,
                 "raddatabase": solar.ajustes()["pvgis"]["base"], "outputformat": "json"}
        js = pedir(PVGIS, param)
        guardar(GIS, nombre, js, PVGIS, param, "JRC PVGIS", "Reutilización de datos de la Comisión Europea",
                "T107: contraste de la producción anual sin horizonte urbano.")
        print(f"PVGIS · {nombre}", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fuente", choices=("pv", "osm", "osm_mapa", "pvgis"))
    {"pv": descargar_pv, "osm": descargar_osm, "osm_mapa": lambda: descargar_osm(mapa=True),
     "pvgis": descargar_pvgis}[p.parse_args().fuente]()
