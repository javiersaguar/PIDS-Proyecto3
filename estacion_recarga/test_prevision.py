"""Casos de control de la previsión horaria (T57)."""

import numpy as np
import pandas as pd

from demanda import TABLAS
from prevision import SEMANA, ajustar, evaluar, franja, metricas, partir, prever, tipo_dia

ROMA = "Europe/Rome"
IDX = pd.date_range("2021-02-01", periods=672, freq="h", tz=ROMA)


def test_franjas_y_dias():
    f = franja(np.arange(24))
    assert f[0] == "madrugada" and f[7] == "punta_manana" and f[12] == "mediodia" and f[17] == "punta_tarde" and f[23] == "noche"
    t = tipo_dia(pd.DatetimeIndex(["2021-02-05", "2021-02-06", "2021-02-07", "2021-02-08"]))
    assert list(t) == ["laborable", "fin_de_semana", "fin_de_semana", "laborable"]


def test_partir():
    s = pd.Series(1.0, index=IDX)
    e, p = partir(s)
    assert len(e) == 21 * 24 and len(p) == 7 * 24 and e.index.max() < p.index.min()


def test_serie_periodica_se_prevé_sin_error():
    # Una serie que solo depende del tipo de día y de la hora se prevé exacta con tipo de día × hora.
    valores = np.where(IDX.day_of_week >= 5, 2.0, 1.0) * (1 + IDX.hour / 24)
    s = pd.Series(valores, index=IDX)
    e, p = partir(s)
    np.testing.assert_allclose(prever(ajustar(e, "hora"), p.index, "hora"), p)
    m, _, escala = evaluar(s)
    fila = m.set_index("modelo")
    assert fila.loc["tipo_dia_hora", "mae_kwh"] < 1e-12 and fila.loc["ingenua_estacional", "mae_kwh"] < 1e-12
    assert escala < 1e-12


def test_metricas():
    real = pd.Series([1.0, 0.0, 2.0])
    m = metricas(real, pd.Series([0.0, 0.0, 2.0]), escala=0.5)
    assert np.isclose(m["mae_kwh"], 1 / 3) and np.isclose(m["mase"], 2 / 3) and np.isclose(m["rmse_kwh"], np.sqrt(1 / 3))
    assert np.isclose(m["error_energia_pct"], -100 / 3)


def test_tablas():
    t = pd.read_csv(TABLAS / "T57_metricas.csv")
    assert set(t["serie"]) == {"red", "estacion"} and t["mase"].gt(0).all()
    h = pd.read_csv(TABLAS / "T57_semana_reservada.csv")
    assert len(h) == 2 * 7 * 24


if __name__ == "__main__":
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in pruebas:
        f()
        print(f"[ok] {f.__name__}")
