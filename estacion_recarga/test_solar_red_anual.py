"""Comprobaciones de los supuestos de sombra, calendario y rentabilidad."""

import numpy as np
import pandas as pd

from solar_red_anual import reloj_demanda, rentable, sombrear


def test_sombra_directa():
    f = pd.DataFrame({"poa": [800., 400., 0.], "ac": [700., 300., 0.]})
    sol = np.array([30., 40., -10.]), np.array([90, 180, 90]), np.array([600., 100., 0.])
    h = np.zeros(360)
    h[90] = 31
    np.testing.assert_allclose(sombrear(f, sol, h), [0.175, 0.3, 0.])


def test_calendario():
    horas = pd.date_range("2021-01-01", periods=8760, freq="h", tz="Europe/Rome")
    d = reloj_demanda(np.ones(8760), horas)
    assert len(d) == 8760 and d.sum() == 8760 and d.max() == 2 and d.min() == 0


def test_regla():
    assert rentable(60, 60)
    assert not rentable(59.99, 60)
    assert rentable(61, 60)


if __name__ == "__main__":
    for prueba in (test_sombra_directa, test_calendario, test_regla):
        prueba()
        print(f"[ok] {prueba.__name__}")
