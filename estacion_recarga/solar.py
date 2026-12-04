"""Producción fotovoltaica de la estación elegida (T52 y T53).

- PVWatts v8 (NREL): serie horaria de año meteorológico típico, `dc` y `ac` en W. La clave se
  lee solo de la variable de entorno NREL_API_KEY y se quita de todo lo que se guarda.
- PVGIS 5.3 (Centro Común de Investigación de la Comisión Europea, sin clave): ángulo óptimo,
  serie horaria de 2021 con las componentes de la irradiancia y año típico.
- pvlib: la misma instalación modelada con la irradiancia y la temperatura de PVGIS.

Las respuestas se guardan en datos/externos/<fuente>/ con su `.meta.json`. Los parámetros
de la instalación están en config.yaml, bloque `solar`.
Uso: `python estacion_recarga/solar.py descargar`.
"""

import gzip
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd

from comun.config import ruta
from demanda import TABLAS, cargar_ajustes
from fuentes import leer_respuesta

EXTERNOS = ruta("externos")
AGENTE = "academic-research-script/1.0 (urllib)"
ROMA = "Europe/Rome"
PVGIS_URL = "https://re.jrc.ec.europa.eu/api/v5_3/"
PVGIS_LICENCIA = ("Datos de PVGIS © Unión Europea, reutilizables según la Decisión 2011/833/UE de la Comisión "
                  "(https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/pvgis-data-download_en)")


def ajustes():
    return cargar_ajustes()["solar"]


def estacion():
    """Ficha de T51: identificador y coordenadas de la estación elegida."""
    f = pd.read_csv(TABLAS / "T51_ficha.csv", dtype={"station_id": str}).iloc[0]
    return f.station_id, round(float(f.lat), 4), round(float(f.lon), 4)


def _pedir(url, intentos=4):
    for intento in range(intentos):
        try:
            with urlopen(Request(url, headers={"User-Agent": AGENTE}), timeout=300) as r:
                return r.read()
        except HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or intento == intentos - 1:
                raise
        except URLError:
            if intento == intentos - 1:
                raise
        time.sleep(20 * (intento + 1))


def _sin_clave(x):
    """Quita cualquier campo `api_key` (o su valor) de una respuesta antes de guardarla."""
    clave = os.environ.get("NREL_API_KEY")
    if isinstance(x, dict):
        return {k: _sin_clave(v) for k, v in x.items() if k.lower() not in ("api_key", "key")}
    if isinstance(x, list):
        return [_sin_clave(v) for v in x]
    if clave and isinstance(x, str) and clave in x:
        return x.replace(clave, "***")
    return x


def _guardar(carpeta, nombre, crudo, meta):
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{nombre}.json.gz").write_bytes(gzip.compress(crudo, mtime=0))
    meta = {**meta, "fichero": f"{nombre}.json.gz", "sha256": hashlib.sha256(crudo).hexdigest(),
            "fecha_descarga_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    (carpeta / f"{nombre}.meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _leer(carpeta, nombre):
    archivo = carpeta / f"{nombre}.json.gz"
    if not archivo.is_file():
        raise FileNotFoundError(f"Falta {archivo}. Consulta estacion_recarga/README.md.")
    ficha = json.loads((carpeta / f"{nombre}.meta.json").read_text(encoding="utf-8"))
    return leer_respuesta(archivo, ficha["sha256"])


# --- PVGIS ------------------------------------------------------------------------------

def _pvgis_param(extra):
    _, lat, lon = estacion()
    s = ajustes()
    return {"lat": lat, "lon": lon, "raddatabase": s["pvgis"]["base"], "outputformat": "json", **extra}


def inclinacion():
    """Inclinación de diseño en grados: la de la configuración o la óptima anual de PVGIS.

    Sin la respuesta archivada de PVGIS (no se versiona), la óptima es la que publicó T52."""
    i = ajustes()["inclinacion_grados"]
    if i != "optima":
        return float(i)
    try:
        return round(pvgis_inclinacion_optima())
    except FileNotFoundError:
        return float(pd.read_csv(TABLAS / "T52_resumen.csv").iloc[0].inclinacion)


def descargar_pvgis(forzar=False):
    s = ajustes()
    sid, lat, lon = estacion()
    carpeta = EXTERNOS / "pvgis"
    p = s["pvgis"]
    optimo = f"pvgis_optimo_{sid}"
    if forzar or not (carpeta / f"{optimo}.json.gz").exists():
        # Ángulos óptimos para todo el año (solo se usa la inclinación; la orientación es al sur).
        param = _pvgis_param({"peakpower": 1, "loss": p["perdidas_pct"], "optimalangles": 1})
        url = PVGIS_URL + "PVcalc?" + urlencode(param)
        _guardar(carpeta, optimo, _pedir(url), {
            "fuente": "PVGIS 5.3, Joint Research Centre, Comisión Europea", "url": url, "servicio": "PVcalc",
            "parametros": param, "licencia": PVGIS_LICENCIA, "estacion": sid, "uso": "Inclinación óptima anual (T52)"})
    consultas = {
        # Serie horaria de 2021 con la potencia de 1 kWp y las componentes en el plano.
        f"pvgis_2021_{sid}": ("seriescalc", _pvgis_param({
            "startyear": 2021, "endyear": 2021, "pvcalculation": 1, "peakpower": 1, "loss": p["perdidas_pct"],
            "angle": inclinacion(), "aspect": s["acimut_grados"] - 180, "pvtechchoice": "crystSi",
            "mountingplace": "free", "components": 1})),
        # Año meteorológico típico (irradiancia horizontal, temperatura y viento) para pvlib y T58.
        f"pvgis_tmy_{sid}": ("tmy", _pvgis_param({"startyear": p["tmy_desde"], "endyear": p["tmy_hasta"]})),
    }
    for nombre, (servicio, param) in consultas.items():
        if not forzar and (carpeta / f"{nombre}.json.gz").exists():
            continue
        url = PVGIS_URL + servicio + "?" + urlencode(param)
        crudo = _pedir(url)
        _guardar(carpeta, nombre, crudo, {
            "fuente": "PVGIS 5.3, Joint Research Centre, Comisión Europea", "url": url, "servicio": servicio,
            "parametros": param, "licencia": PVGIS_LICENCIA, "estacion": sid,
            "convencion_horaria": "UTC; el minuto de la marca (p. ej. 00:10) es el instante de la imagen de satélite "
                                  "que representa la hora", "uso": "T52–T53 y T58 (estacion_recarga/solar.py)"})
        print(nombre, len(crudo) // 1024, "kB")
        time.sleep(2)


def pvgis_inclinacion_optima():
    sid, _, _ = estacion()
    js = _leer(EXTERNOS / "pvgis", f"pvgis_optimo_{sid}")
    return js["inputs"]["mounting_system"]["fixed"]["slope"]["value"]


def pvgis_2021():
    """Serie horaria de PVGIS de 2021 (W por kWp e irradiancias en el plano) con índice UTC al inicio de hora."""
    sid, _, _ = estacion()
    js = _leer(EXTERNOS / "pvgis", f"pvgis_2021_{sid}")
    d = pd.DataFrame(js["outputs"]["hourly"])
    t = pd.to_datetime(d.pop("time"), format="%Y%m%d:%H%M", utc=True)
    d["minuto"] = t.dt.minute
    d.index = t.dt.floor("h")
    return d.rename(columns={"P": "ac_w", "Gb(i)": "poa_directa", "Gd(i)": "poa_difusa", "Gr(i)": "poa_reflejada",
                             "H_sun": "altura_sol", "T2m": "temp_aire", "WS10m": "viento"})


def pvgis_tmy():
    sid, _, _ = estacion()
    js = _leer(EXTERNOS / "pvgis", f"pvgis_tmy_{sid}")
    d = pd.DataFrame(js["outputs"]["tmy_hourly"])
    t = pd.to_datetime(d.pop("time(UTC)"), format="%Y%m%d:%H%M", utc=True)
    # Cada mes viene de un año distinto: se etiqueta todo con 2021 (sin bisiestos en los meses elegidos).
    d.index = pd.DatetimeIndex([x.replace(year=2021) for x in t])
    meses = pd.DataFrame(js["outputs"]["months_selected"])
    return d.rename(columns={"G(h)": "ghi", "Gb(n)": "dni", "Gd(h)": "dhi", "T2m": "temp_aire", "WS10m": "viento"}), meses


# --- PVWatts v8 -------------------------------------------------------------------------

def _pvwatts_param(capacidad_kw=None, perdidas=None):
    s, pw = ajustes(), ajustes()["pvwatts"]
    _, lat, lon = estacion()
    return {"lat": lat, "lon": lon, "system_capacity": capacidad_kw or pw["capacidad_kw"], "module_type": pw["module_type"],
            "losses": pw["perdidas_pct"] if perdidas is None else perdidas, "array_type": pw["array_type"],
            "tilt": inclinacion(), "azimuth": s["acimut_grados"], "dc_ac_ratio": pw["dc_ac_ratio"], "inv_eff": pw["inv_eff_pct"],
            "dataset": pw["dataset"], "radius": pw["radio"], "timeframe": pw["timeframe"]}


def nombre_pvwatts(capacidad_kw=None):
    sid, _, _ = estacion()
    kw = capacidad_kw or ajustes()["pvwatts"]["capacidad_kw"]
    return f"pvwatts_v8_{sid}_{kw:g}kw"


def descargar_pvwatts(capacidad_kw=None, forzar=False):
    """Pide la serie horaria a PVWatts v8. La clave solo se lee de NREL_API_KEY y no se guarda."""
    carpeta, nombre = EXTERNOS / "pvwatts", nombre_pvwatts(capacidad_kw)
    if not forzar and (carpeta / f"{nombre}.json.gz").exists():
        return
    clave = os.environ.get("NREL_API_KEY")
    if not clave:
        raise RuntimeError("Falta la variable de entorno NREL_API_KEY para consultar PVWatts.")
    param = _pvwatts_param(capacidad_kw)
    url = ajustes()["pvwatts"]["url"]
    try:
        js = json.loads(_pedir(url + "?" + urlencode({"api_key": clave, **param})))
    except HTTPError as error:
        raise RuntimeError(f"PVWatts respondió HTTP {error.code}. Revisa la clave o el servicio.") from None
    except (URLError, TimeoutError, ValueError):
        raise RuntimeError("No se pudo leer una respuesta válida de PVWatts.") from None
    if js.get("errors"):
        raise RuntimeError(f"PVWatts devolvió errores: {_sin_clave(js['errors'])}")
    crudo = json.dumps(_sin_clave(js), ensure_ascii=False).encode()
    assert clave not in crudo.decode()
    _guardar(carpeta, nombre, crudo, {
        "fuente": "PVWatts V8 API, National Laboratory of the Rockies (antes NREL)", "url": url,
        "documentacion": "https://developer.nlr.gov/docs/solar/pvwatts/v8/", "parametros": param,
        "base_meteorologica": js.get("station_info", {}).get("weather_data_source"),
        "estacion_meteorologica": {k: js.get("station_info", {}).get(k) for k in ("lat", "lon", "elev", "tz", "distance")},
        "unidades": "ac y dc en W medios de cada hora (Wh); poa, dn y df en W/m2; tamb y tcell en °C",
        "convencion_horaria": "8760 valores en hora estándar local (tz de station_info) desde el 1 de enero a las 0 h; "
                              "la documentación no la precisa y se comprueba con la alineación diaria en T52",
        "licencia": "Servicio público del Gobierno de EE. UU.; la documentación de la API no indica licencia",
        "uso": "T52, T55 y T58 (estacion_recarga/solar.py)"})
    print(nombre, len(crudo) // 1024, "kB")


def _param_como_t52(acimut):
    """Misma consulta que T52, con la inclinación ya publicada, y otro acimut.

    No llama a PVGIS: la inclinación sale de `T52_resumen.csv`.
    """
    pw = ajustes()["pvwatts"]
    resumen = pd.read_csv(TABLAS / "T52_resumen.csv").iloc[0]
    return {"lat": round(float(resumen.lat), 4), "lon": round(float(resumen.lon), 4),
            "system_capacity": pw["capacidad_kw"], "module_type": pw["module_type"], "losses": pw["perdidas_pct"],
            "array_type": pw["array_type"], "tilt": float(resumen.inclinacion), "azimuth": float(acimut),
            "dc_ac_ratio": pw["dc_ac_ratio"], "inv_eff": pw["inv_eff_pct"], "dataset": pw["dataset"],
            "radius": pw["radio"], "timeframe": pw["timeframe"]}


def nombre_pvwatts_acimut(acimut, capacidad_kw=None):
    sid, _, _ = estacion()
    kw = ajustes()["pvwatts"]["capacidad_kw"] if capacidad_kw is None else float(capacidad_kw)
    etiqueta = "1kw" if abs(kw - 1) < 1e-9 else f"{kw:g}kw".replace(".", "p")
    return f"pvwatts_v8_{sid}_{etiqueta}_az{int(round(acimut))}"


def descargar_pvwatts_acimut(acimut, forzar=False, capacidad_kw=None):
    """Pide la misma consulta que T52 con otro acimut. No sustituye el archivo de 180°.

    La clave sale de NREL_API_KEY y, si no está, de la clave pública DEMO_KEY.
    """
    carpeta, nombre = EXTERNOS / "pvwatts", nombre_pvwatts_acimut(acimut, capacidad_kw)
    if not forzar and (carpeta / f"{nombre}.json.gz").exists():
        return nombre
    clave = os.environ.get("NREL_API_KEY") or "DEMO_KEY"
    param = _param_como_t52(acimut)
    if capacidad_kw is not None:
        param["system_capacity"] = float(capacidad_kw)
    url = ajustes()["pvwatts"]["url"]
    try:
        js = json.loads(_pedir(url + "?" + urlencode({"api_key": clave, **param})))
    except HTTPError as error:
        raise RuntimeError(f"PVWatts respondió HTTP {error.code} para el acimut {acimut}.") from None
    except (URLError, TimeoutError, ValueError):
        raise RuntimeError("No se pudo leer una respuesta válida de PVWatts.") from None
    if js.get("errors"):
        raise RuntimeError(f"PVWatts devolvió errores: {_sin_clave(js['errors'])}")
    crudo = json.dumps(_sin_clave(js), ensure_ascii=False).encode().replace(b"DEMO_KEY", b"***")
    if clave != "DEMO_KEY":
        assert clave not in crudo.decode()
    _guardar(carpeta, nombre, crudo, {
        "fuente": "PVWatts V8 API, National Laboratory of the Rockies (antes NREL)", "url": url,
        "documentacion": "https://developer.nlr.gov/docs/solar/pvwatts/v8/", "parametros": param,
        "base_meteorologica": js.get("station_info", {}).get("weather_data_source"),
        "estacion_meteorologica": {k: js.get("station_info", {}).get(k) for k in ("lat", "lon", "elev", "tz", "distance")},
        "unidades": "ac y dc en W medios de cada hora (Wh); poa, dn y df en W/m2; tamb y tcell en °C",
        "convencion_horaria": "8760 valores en hora estándar local (tz de station_info) desde el 1 de enero a las 0 h",
        "licencia": "Servicio público del Gobierno de EE. UU.; la documentación de la API no indica licencia",
        "uso": "Disposición de módulos paralela a la marquesina (T54–T55). No sustituye la serie de T52.",
        "clave": "DEMO_KEY" if clave == "DEMO_KEY" else "NREL_API_KEY"})
    print(nombre, len(crudo) // 1024, "kB")
    return nombre


def _marco_pvwatts(js):
    tz = float(js["station_info"]["tz"])
    h = js["outputs"]
    inicio = pd.Timestamp("2021-01-01") - pd.Timedelta(hours=tz)
    t = pd.date_range(inicio.tz_localize("UTC"), periods=len(h["ac"]), freq="h").tz_convert(ROMA)
    cols = [k for k in ("ac", "dc", "poa", "dn", "df", "tamb", "tcell", "wspd") if k in h]
    return pd.DataFrame({k: h[k] for k in cols}, index=t)


def ano_acimut(acimut, capacidad_kw=None):
    """Año típico completo de una consulta de acimut ya archivada, en hora de Roma.

    Con 1 kWp la columna `ac` está en W por kWp. Con otra capacidad está en W del sistema.
    """
    return _marco_pvwatts(_leer(EXTERNOS / "pvwatts", nombre_pvwatts_acimut(acimut, capacidad_kw)))


def serie_acimut(acimut, capacidad_kw=None):
    """Horas de febrero de una consulta de acimut ya archivada, en hora de Roma."""
    return febrero(ano_acimut(acimut, capacidad_kw))


def pvwatts(capacidad_kw=None):
    """Serie horaria de PVWatts (W) con índice en hora de Roma. El año típico se etiqueta con 2021."""
    js = _leer(EXTERNOS / "pvwatts", nombre_pvwatts(capacidad_kw))
    tz = float(js["station_info"]["tz"])
    h = js["outputs"]
    inicio = pd.Timestamp("2021-01-01") - pd.Timedelta(hours=tz)
    t = pd.date_range(inicio.tz_localize("UTC"), periods=len(h["ac"]), freq="h").tz_convert(ROMA)
    cols = [k for k in ("ac", "dc", "poa", "dn", "df", "tamb", "tcell", "wspd") if k in h]
    return pd.DataFrame({k: h[k] for k in cols}, index=t), js


def pvwatts_publicado():
    """Reconstruye la entrada de T52 a partir de sus series horarias versionadas."""
    sid, lat, lon = estacion()
    ficha = meta("pvwatts", nombre_pvwatts())
    p = ficha["parametros"]
    resumen = pd.read_csv(TABLAS / "T52_resumen.csv").iloc[0]
    if resumen.station_id != sid or (p["lat"], p["lon"]) != (lat, lon):
        raise ValueError("La serie publicada de PVWatts corresponde a otro emplazamiento")
    if p["azimuth"] != ajustes()["acimut_grados"]:
        raise ValueError("La serie publicada de PVWatts corresponde a otro acimut")
    d = pd.read_csv(TABLAS / "T52_produccion_anual_hora.csv.gz")
    t = pd.to_datetime(d.pop("hora_roma"), format="%Y-%m-%d %H:%M %z", utc=True)
    d.index = pd.DatetimeIndex(t).tz_convert(ROMA)
    d = d.rename(columns={"ac_w_kwp": "ac", "dc_w_kwp": "dc", "poa_w_m2": "poa", "tamb_c": "tamb"})
    febrero_guardado = pd.read_csv(TABLAS / "T52_produccion_hora.csv", parse_dates=["hora_roma"])
    febrero_guardado = febrero_guardado.set_index("hora_roma").tz_localize(ROMA)
    d["tcell"] = febrero_guardado["tcell_c"]
    if len(d) != 8760 or not d.index.is_unique or not d.index.is_monotonic_increasing:
        raise ValueError("La serie anual publicada requiere 8 760 horas ordenadas")
    f = febrero(d)
    cols = {"ac": "ac_w_kwp", "dc": "dc_w_kwp", "poa": "poa_w_m2", "tamb": "tamb_c"}
    if (f.isna().any().any() or not np.allclose(f[list(cols)], febrero_guardado[list(cols.values())],
                                               rtol=0, atol=1e-8)):
        raise ValueError("Las series horarias publicadas de PVWatts no cuadran")
    info = {**ficha["estacion_meteorologica"], "weather_data_source": ficha["base_meteorologica"]}
    return d, info


# --- pvlib ------------------------------------------------------------------------------

def modelo_pvlib(poa_directa, poa_difusa, poa_reflejada, aoi, temp_aire, viento, capacidad_w=1000.0):
    """AC y DC (W) de la instalación con el modelo PVWatts de pvlib a partir de irradiancias en el plano.

    Reflexión del vidrio (Fresnel) en la directa, temperatura de célula SAPM de módulo vidrio-vidrio en
    bastidor abierto, coeficiente de potencia del módulo y pérdidas e inversor de la configuración.
    """
    import pvlib
    s, pw = ajustes(), ajustes()["pvwatts"]
    b, d, r = (np.asarray(x, dtype=float) for x in (poa_directa, poa_difusa, poa_reflejada))
    efectiva = b * np.nan_to_num(pvlib.iam.physical(aoi)) + d + r
    param = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["sapm"]["open_rack_glass_glass"]
    tcel = pvlib.temperature.sapm_cell(b + d + r, np.asarray(temp_aire, float), np.asarray(viento, float), **param)
    dc = pvlib.pvsystem.pvwatts_dc(efectiva, tcel, capacidad_w, s["modulo"]["coef_temp_pmax_pct"] / 100)
    dc = np.asarray(dc) * (1 - pw["perdidas_pct"] / 100)
    eta = pw["inv_eff_pct"] / 100
    ac = pvlib.inverter.pvwatts(dc, capacidad_w / pw["dc_ac_ratio"] / eta, eta_inv_nom=eta)
    return np.clip(np.nan_to_num(np.asarray(ac)), 0, None), dc, np.asarray(tcel)


def aoi_serie(instantes_utc, lat, lon):
    import pvlib
    sp = pvlib.solarposition.get_solarposition(instantes_utc, lat, lon)
    aoi = pvlib.irradiance.aoi(inclinacion(), ajustes()["acimut_grados"], sp["apparent_zenith"], sp["azimuth"])
    return aoi.to_numpy(), sp


def instantes_pvgis(d):
    """Instante de cada muestra de PVGIS: la marca de la hora más el minuto de la imagen de satélite."""
    return pd.DatetimeIndex(d.index + pd.to_timedelta(d["minuto"].to_numpy(), unit="min"))


def pvgis_2021_horas():
    """AC (W por kWp) de PVGIS 2021 como media de cada hora de reloj, en UTC."""
    d = pvgis_2021()
    return a_horas(d["ac_w"], instantes_pvgis(d))


def pvlib_pvgis_2021(capacidad_w=1000.0):
    """pvlib con las irradiancias en el plano, la temperatura y el viento de PVGIS de 2021 (medias horarias)."""
    _, lat, lon = estacion()
    d = pvgis_2021()
    inst = instantes_pvgis(d)
    aoi, _ = aoi_serie(inst, lat, lon)
    ac, dc, tcel = modelo_pvlib(d["poa_directa"], d["poa_difusa"], d["poa_reflejada"], aoi, d["temp_aire"], d["viento"], capacidad_w)
    return pd.DataFrame({"ac": a_horas(ac, inst), "dc": a_horas(dc, inst)})


def pvlib_tmy(capacidad_w=1000.0, desfase_min=10):
    """pvlib con el año típico de PVGIS (medias horarias): transposición de Perez y sol a `desfase_min` de la marca.

    Las marcas del año típico van a HH:00 UTC, pero la irradiancia horizontal queda centrada en el
    mediodía solar si cada valor se toma en HH:10, como en las series de PVGIS (comprobado en T53).
    """
    import pvlib
    _, lat, lon = estacion()
    d, _ = pvgis_tmy()
    instante = d.index + pd.Timedelta(minutes=desfase_min)
    aoi, sp = aoi_serie(instante, lat, lon)
    poa = pvlib.irradiance.get_total_irradiance(
        inclinacion(), ajustes()["acimut_grados"], sp["apparent_zenith"], sp["azimuth"], d["dni"].to_numpy(),
        d["ghi"].to_numpy(), d["dhi"].to_numpy(), dni_extra=pvlib.irradiance.get_extra_radiation(instante),
        airmass=pvlib.atmosphere.get_relative_airmass(sp["apparent_zenith"]), model="perez", albedo=0.2)
    ac, dc, tcel = modelo_pvlib(poa["poa_direct"].fillna(0), poa["poa_sky_diffuse"].fillna(0),
                                poa["poa_ground_diffuse"].fillna(0), aoi, d["temp_aire"], d["viento"], capacidad_w)
    return pd.DataFrame({"ac": a_horas(ac, instante), "dc": a_horas(dc, instante)})


def pvlib_clima_pvwatts(capacidad_w=1000.0):
    """pvlib con la meteorología que devuelve PVWatts (dn, df, tamb, wspd): separa modelo y clima.

    PVWatts da cada valor para la hora que empieza en su marca (comprobado en T52): el sol se
    toma a mitad de hora. La irradiancia global horizontal se recompone como dn·cos z + df.
    """
    import pvlib
    _, lat, lon = estacion()
    d, _ = pvwatts()
    instante = d.index.tz_convert("UTC") + pd.Timedelta(minutes=30)
    aoi, sp = aoi_serie(instante, lat, lon)
    cosz = np.clip(np.cos(np.radians(sp["apparent_zenith"].to_numpy())), 0, None)
    ghi = d["dn"].to_numpy() * cosz + d["df"].to_numpy()
    poa = pvlib.irradiance.get_total_irradiance(
        inclinacion(), ajustes()["acimut_grados"], sp["apparent_zenith"], sp["azimuth"], d["dn"].to_numpy(), ghi,
        d["df"].to_numpy(), dni_extra=pvlib.irradiance.get_extra_radiation(instante),
        airmass=pvlib.atmosphere.get_relative_airmass(sp["apparent_zenith"]), model="perez", albedo=0.2)
    ac, dc, _ = modelo_pvlib(poa["poa_direct"].fillna(0), poa["poa_sky_diffuse"].fillna(0), poa["poa_ground_diffuse"].fillna(0),
                             aoi, d["tamb"], d["wspd"], capacidad_w)
    return pd.DataFrame({"ac": ac, "dc": dc, "poa": poa["poa_global"].fillna(0).to_numpy()}, index=d.index)


def pvgis_mensual():
    """Medias mensuales de largo plazo de PVGIS (2005–2023) en la orientación óptima: kWh/kWp y desviación entre años."""
    sid, _, _ = estacion()
    js = _leer(EXTERNOS / "pvgis", f"pvgis_optimo_{sid}")
    return pd.DataFrame(js["outputs"]["monthly"]["fixed"]).set_index("month"), js["inputs"]


def modulos_en_cubierta(largo_m, fondo_m, eje_grados, inclinacion_grados, acimut_grados=None):
    """Disposición factible en planta con el acimut FV y las filas separadas.

    Cada fila se coloca transversal al acimut. Se prueban los dos giros del módulo
    y desfases de la primera fila. El paso evita sombra mutua con sol perpendicular
    a las filas por encima de la altura de diseño. `acimut_grados` sustituye al de la
    configuración solo en esta cuenta; T52 sigue leyendo el acimut publicado.
    """
    s = ajustes()
    m = s["modulo"]
    g = s["cubierta"]
    beta = np.radians(inclinacion_grados)
    azimut = s["acimut_grados"] if acimut_grados is None else float(acimut_grados)
    giro = np.radians(eje_grados - (azimut - 90))
    a, b = np.cos(giro), np.sin(giro)
    margen = g["margen_borde_m"]
    mejor = (0, "sin encaje")
    for nombre, ancho, inclinado in (("vertical", m["ancho_m"], m["largo_m"]),
                                     ("horizontal", m["largo_m"], m["ancho_m"])):
        fondo = inclinado * np.cos(beta)
        # Intervalos de centros cuyo módulo proyectado queda dentro de los cuatro bordes.
        limites = ((a, b, largo_m / 2 - margen - (abs(a) * ancho + abs(b) * fondo) / 2),
                   (-b, a, fondo_m / 2 - margen - (abs(b) * ancho + abs(a) * fondo) / 2))
        if min(d for _, _, d in limites) < 0:
            continue
        paso_x = ancho + g["separacion_modulos_m"]
        sombra = inclinado * np.sin(beta) / np.tan(np.radians(g["altura_sol_filas_grados"]))
        paso_y = fondo + max(g["separacion_modulos_m"], sombra)
        mitad_y = sum(abs(v) * d for _, v, d in limites)
        for desfase in np.arange(0, min(paso_y, 2 * mitad_y) + 1e-8, g["paso_busqueda_m"]):
            cuenta = 0
            for y in np.arange(-mitad_y + desfase, mitad_y + 1e-8, paso_y):
                lo, hi = -np.inf, np.inf
                for u, v, d in limites:
                    if abs(u) < 1e-10:
                        if abs(v * y) > d + 1e-10:
                            hi = -np.inf
                        continue
                    extremos = sorted(((-d - v * y) / u, (d - v * y) / u))
                    lo, hi = max(lo, extremos[0]), min(hi, extremos[1])
                if hi >= lo:
                    cuenta += 1 + int((hi - lo + 1e-8) // paso_x)
            if cuenta > mejor[0]:
                mejor = cuenta, nombre
    return mejor


def meta(fuente, nombre):
    return json.loads((EXTERNOS / fuente / f"{nombre}.meta.json").read_text(encoding="utf-8"))


# --- Reloj de Roma y comprobaciones -----------------------------------------------------

def febrero(serie):
    """Las horas de febrero de 2021 en hora de Roma (672: no hay cambio de hora)."""
    s = serie.tz_convert(ROMA)
    s = s[(s.index >= pd.Timestamp("2021-02-01", tz=ROMA)) & (s.index < pd.Timestamp("2021-03-01", tz=ROMA))]
    esperado = pd.date_range("2021-02-01", "2021-03-01", freq="h", inclusive="left", tz=ROMA)
    assert s.index.equals(esperado), "Febrero requiere 672 horas de reloj consecutivas y ordenadas"
    return s


def mediodia_solar(lon, fecha="2021-02-15"):
    """Hora de Roma (CET, UTC+1) del mediodía solar, con la ecuación del tiempo de Spencer (1971)."""
    dia = pd.Timestamp(fecha).dayofyear
    gamma = 2 * np.pi * (dia - 1) / 365
    eot = (1440 / (2 * np.pi)) * (
        0.0000075 + 0.001868 * np.cos(gamma) - 0.032077 * np.sin(gamma)
        - 0.014615 * np.cos(2 * gamma) - 0.040849 * np.sin(2 * gamma)
    )
    return 12 + (15 - lon) / 15 - float(eot) / 60


def a_horas(valores, instantes):
    """Pasa muestras instantáneas (W) a la potencia media de cada hora de reloj, interpolando al centro de la hora.

    PVGIS da cada hora con el instante de la imagen de satélite (HH:10 UTC). Para el balance, cada
    valor tiene que ser la media de la hora que empieza en su marca, así que se interpola a HH:30.
    """
    instantes = pd.DatetimeIndex(instantes)
    horas = instantes.floor("h")
    x = instantes.asi8 / 1e9
    centro = (horas + pd.Timedelta(minutes=30)).asi8 / 1e9
    return pd.Series(np.interp(centro, x, np.asarray(valores, float)), index=horas)


def centro_diario(ac, desfase_h=0.5):
    """Hora media de producción ponderada por energía, suponiendo que cada valor es de la hora que empieza en su marca."""
    h = ac.index.hour + ac.index.minute / 60 + desfase_h
    return float((h * ac).sum() / ac.sum())


if __name__ == "__main__":
    if sys.argv[1:] == ["descargar"]:
        descargar_pvgis()
        descargar_pvwatts()
    elif len(sys.argv) == 3 and sys.argv[1] == "acimut":
        descargar_pvwatts_acimut(float(sys.argv[2]))
    else:
        print(__doc__)
