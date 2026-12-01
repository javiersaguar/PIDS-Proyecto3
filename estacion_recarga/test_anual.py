"""Año típico (T58). Ejecutar tras el notebook."""

import numpy as np
import pandas as pd

from anual import demanda_repetida, produccion_anual
from balance import demanda_horaria
from demanda import TABLAS


def test_febrero_cuadra_con_la_serie_versionada():
    ficha = pd.read_csv(TABLAS / "T55_ficha.csv").iloc[0]
    prod = produccion_anual(ficha.kwp)
    feb = prod[(prod.index.month == 2)]
    publicada = pd.read_csv(TABLAS / "T52_produccion_hora_az190.csv")
    np.testing.assert_allclose(feb.sum(), publicada.ac_w_kwp.sum() / 1000 * ficha.kwp, atol=1e-6)


def test_la_demanda_es_febrero_repetido():
    prod = produccion_anual(0.445)
    dem = demanda_repetida(prod.index)
    base = demanda_horaria().to_numpy(float)
    np.testing.assert_allclose(dem.iloc[:672].to_numpy(), base)
    np.testing.assert_allclose(dem.sum(), np.resize(base, len(dem)).sum())


def test_publicado():
    anual = pd.read_csv(TABLAS / "T58_anual.csv").iloc[0]
    meses = pd.read_csv(TABLAS / "T58_meses.csv")
    assert len(meses) == 12
    np.testing.assert_allclose(meses.produccion_kwh.sum(), anual.produccion_kwh, atol=1e-6)
    assert anual.importacion_kwh == 0


if __name__ == "__main__":
    for f in (test_febrero_cuadra_con_la_serie_versionada, test_la_demanda_es_febrero_repetido, test_publicado):
        f()
        print(f"[ok] {f.__name__}")
