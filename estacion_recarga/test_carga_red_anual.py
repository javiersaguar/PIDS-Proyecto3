"""Comprobaciones del remuestreo de demanda, la cola y la energía de T105."""

import numpy as np
import pandas as pd

from carga_red_anual import EPOCA, DIA_S, cumple, esperas, perfil_ac, repetir
from inventario import Demanda


def test_repetir():
    feb = (pd.Timestamp("2021-02-01") - EPOCA).days * DIA_S + np.arange(28) * DIA_S + 17 * 3600
    dem = Demanda(np.arange(28), feb, feb + 600, [[0]] * 28, [[15]] * 28, [[1]] * 28, [[30]] * 28)
    a, wh = repetir(dem, np.arange(28), pd.date_range("2021-01-01", periods=31), np.ones(12), 2021)
    assert a.n == 31 and (a.t_d - a.t_o == 600).all()
    assert (a.t_o % DIA_S == 17 * 3600).all() and (pd.to_datetime(a.t_o, unit="s").day_of_week == wh % 7).all()
    b, _ = repetir(dem, np.arange(28), pd.date_range("2021-01-01", periods=31), [2] * 12, 2021)
    assert b.n == 62 and ((b.t_o % DIA_S) // 3600 == 17).all()


def test_esperas():
    traza = pd.DataFrame([
        (0, 0, 0, "llegada", 400),
        (0, 180, 0, "carga", 400),
        (0, 600, 0, "salida", 410),
        (1, 0, 0, "llegada", 400),
        (1, 240, 1, "rebalanceo", 400),
        (1, 420, 1, "fin", 400),
    ], columns=["unidad", "t", "estacion", "evento", "energia_wh"])
    assert esperas(traza, 576, 420).espera_min.tolist() == [3, 4, 3]


def test_perfil():
    sesiones = pd.DataFrame({"inicio": [-1, 900], "fin": [1000, 3600], "estacion": [0, 1]})
    p = perfil_ac(sesiones, 2, 0, 1800, 90, .90)
    np.testing.assert_allclose(p, np.array([[900, 100], [0, 900]]) / 3600 / 10)


def test_aceptacion():
    criterios = {"servicio_cubiertos_min_pct": 95, "rechazos_bateria_max": 0}
    assert cumple(95, 0, 20, criterios, 20)
    assert not cumple(94.99, 0, 20, criterios, 20)
    assert not cumple(95, 1, 20, criterios, 20)
    assert not cumple(95, 0, 19.99, criterios, 20)


if __name__ == "__main__":
    for prueba in (test_repetir, test_esperas, test_perfil, test_aceptacion):
        prueba()
        print(f"[ok] {prueba.__name__}")
