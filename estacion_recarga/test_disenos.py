"""Barrido de paneles y baterías (T55). Ejecutar tras el notebook."""

import numpy as np
import pandas as pd

from balance import barrido, elegir
from demanda import TABLAS


def test_referencias_y_eleccion():
    tabla = barrido()
    assert set(tabla.bateria_nominal_kwh) == {0, 4, 8, 12}
    assert set(tabla.clima) == {"referencia", "baja"}
    assert bool(tabla.factible.all())
    red = tabla[(tabla.modulos == 0) & (tabla.clima == "referencia")]
    np.testing.assert_allclose(red.importacion_kwh, red.demanda_kwh, atol=1e-6)
    sin_bateria = tabla[(tabla.bateria_nominal_kwh == 0) & (tabla.clima == "referencia")]
    assert sin_bateria.pct_horas_autonomas.max() < 90
    elegido, regla, pasos = elegir(tabla)
    assert regla == "objetivo_95"
    assert int(elegido.modulos) == 1 and float(elegido.bateria_nominal_kwh) == 4
    assert float(elegido.pct_horas_autonomas) >= 95
    baja = tabla[(tabla.modulos == 1) & (tabla.bateria_nominal_kwh == 4) & (tabla.clima == "baja")].iloc[0]
    assert float(baja.pct_horas_autonomas) >= 95
    extra = pasos.loc[pasos.objetivo_pct == 95, "modulos_extra"].iloc[0]
    assert int(extra) == 0
    ficha = pd.read_csv(TABLAS / "T55_ficha.csv").iloc[0]
    assert int(ficha.modulos) == 1 and float(ficha.bateria_nominal_kwh) == 4 and bool(ficha.factible)
    assert float(ficha.superficie_modulos_m2) < float(ficha.marquesina_m2)
    escala = pd.read_csv(TABLAS / "T55_escala.csv").iloc[0]
    assert abs(float(escala.diferencia_pct)) < 2


if __name__ == "__main__":
    test_referencias_y_eleccion()
    print("[ok] test_referencias_y_eleccion")
