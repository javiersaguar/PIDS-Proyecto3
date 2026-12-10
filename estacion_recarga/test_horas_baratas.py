"""Comprobaciones de las ventanas de horas baratas y del calendario de precios (T137)."""

import numpy as np
import pandas as pd

from horas_baratas import DIAS_SIM, H, precio_mes, ventanas


def test_ventanas():
    # Precio que sube con la hora: las k más baratas son las primeras de cada día, unidas en un tramo.
    precio = np.tile(np.arange(24.), DIAS_SIM)
    v = np.asarray(ventanas(precio, 3, 1000)).reshape(-1, 2)
    assert len(v) == DIAS_SIM
    assert np.array_equal(v[0], [1000, 1000 + 3 * 3600])
    assert np.array_equal(v[1], [1000 + 86400, 1000 + 86400 + 3 * 3600])
    # Dos horas baratas separadas dan dos tramos.
    precio = np.tile(np.r_[0., np.full(10, 9.), 0., np.full(12, 9.)], DIAS_SIM)
    v = np.asarray(ventanas(precio, 2, 0)).reshape(-1, 2)
    assert np.array_equal(v[:2], [[0, 3600], [11 * 3600, 12 * 3600]])


def test_precio_mes():
    serie = pd.Series(np.arange(8760.), index=pd.date_range("2025-01-01", periods=8760, freq="h"))
    lunes, p = precio_mes(serie, 2025, 9)
    assert lunes == pd.Timestamp("2025-09-01") and len(p) == H
    # Diciembre de 2025 empieza en lunes y cabe; si no cupiera se retrocede una semana.
    lunes, _ = precio_mes(serie, 2025, 12)
    assert lunes == pd.Timestamp("2025-12-01")
    lunes, _ = precio_mes(serie.loc[:"2025-12-27"], 2025, 12)
    assert lunes == pd.Timestamp("2025-11-24")


if __name__ == "__main__":
    for nombre, prueba in list(globals().items()):
        if nombre.startswith("test_"):
            prueba()
            print("bien", nombre)
