"""Casos de control de T52 y T53 (serie solar, reloj de Roma y modelo de pvlib). Ejecutar tras los notebooks."""

import json
import os

import numpy as np
import pandas as pd

from demanda import TABLAS
from solar import (EXTERNOS, ROMA, _sin_clave, a_horas, ajustes, centro_diario, estacion, febrero, mediodia_solar,
                   modelo_pvlib, pvgis_2021_horas, pvwatts)


def test_a_horas():
    # Una rampa lineal muestreada a HH:10 se convierte en su valor a HH:30 y conserva la media.
    t = pd.date_range("2021-02-01 00:10", periods=48, freq="h", tz="UTC")
    v = np.arange(48.0) * 60
    h = a_horas(v, t)
    assert (h.index.minute == 0).all()
    np.testing.assert_allclose(h.to_numpy()[:-1], v[:-1] + 20)


def test_febrero_roma():
    t = pd.date_range("2021-01-01", "2021-12-31 23:00", freq="h", tz="Etc/GMT-1")
    s = pd.Series(1.0, index=t)
    f = febrero(s)
    assert len(f) == 672 and str(f.index.tz) == ROMA and f.index[0].hour == 0
    try:
        febrero(s.iloc[:800])
    except AssertionError:
        pass
    else:
        raise AssertionError("febrero() debe fallar si faltan horas")


def test_mediodia_y_centro():
    # Roma, 15 de febrero: 12 h + 10 min por longitud + 14 min por la ecuación del tiempo.
    assert abs(mediodia_solar(12.49) - 12.40) < 0.02
    t = pd.date_range("2021-02-15", periods=24, freq="h", tz=ROMA)
    simetrica = pd.Series(np.where((t.hour >= 9) & (t.hour <= 14), 1.0, 0.0), index=t)
    assert abs(centro_diario(simetrica) - 12.0) < 1e-9


def test_sin_clave():
    os.environ["NREL_API_KEY"] = "abc123"
    try:
        x = _sin_clave({"inputs": {"api_key": "abc123", "lat": 1}, "url": "https://x?api_key=abc123", "l": ["abc123"]})
        assert "api_key" not in x["inputs"] and "abc123" not in json.dumps(x)
    finally:
        del os.environ["NREL_API_KEY"]


def test_modelo_pvlib():
    # A 1000 W/m² con incidencia normal, célula a 25 °C: 1 kWp da (1 − pérdidas) en DC y el inversor recorta a 1/1,2.
    pw = ajustes()["pvwatts"]
    ac, dc, _ = modelo_pvlib([1000.0], [0.0], [0.0], np.array([0.0]), [25.0], [0.0])
    assert dc[0] < 1000 * (1 - pw["perdidas_pct"] / 100)  # La célula se calienta por encima de 25 °C.
    assert abs(ac[0] - 1000 / pw["dc_ac_ratio"]) < 1 or ac[0] < 1000 / pw["dc_ac_ratio"]
    ac0, _, _ = modelo_pvlib([0.0], [0.0], [0.0], np.array([90.0]), [10.0], [1.0])
    assert ac0[0] == 0


def test_series_guardadas():
    d, js = pvwatts()
    assert len(d) == 8760 and d.index.is_unique and str(d.index.tz) == ROMA
    assert "Meteosat" in js["station_info"]["weather_data_source"]
    f = febrero(d)
    _, lat, lon = estacion()
    assert abs(centro_diario(f["ac"]) - mediodia_solar(lon)) < 0.25  # Menos de 15 minutos.
    assert d["ac"].max() <= 1000 / ajustes()["pvwatts"]["dc_ac_ratio"] + 1e-6
    g = febrero(pvgis_2021_horas())
    assert abs(centro_diario(g) - mediodia_solar(lon)) < 0.25
    # Ninguna respuesta guardada contiene una clave.
    for p in (EXTERNOS / "pvwatts").glob("*"):
        texto = p.read_bytes() if p.suffix == ".json" else b""
        assert b"api_key" not in texto


def test_tablas():
    h = pd.read_csv(TABLAS / "T52_produccion_hora.csv")
    assert len(h) == 672 and h["ac_w_kwp"].ge(0).all()
    c = pd.read_csv(TABLAS / "T53_contraste.csv")
    assert {"pvwatts_tmy", "pvgis_2021"} <= set(c["serie"])


if __name__ == "__main__":
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in pruebas:
        f()
        print(f"[ok] {f.__name__}")
