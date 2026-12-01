"""Previsión horaria (T57). Ejecutar tras el notebook."""

import numpy as np
import pandas as pd

from balance import horas_febrero
from prevision import evaluar, predecir
from demanda import TABLAS


def test_la_media_acierta_un_patron_fijo():
    horas = horas_febrero()
    demanda = pd.Series(horas.hour.to_numpy(float), index=horas)
    pred, resumen, _ = evaluar(demanda)
    media = resumen.loc[resumen.modelo.eq("media")].iloc[0]
    assert media.mae_wh == 0
    assert pred.prueba.sum() == 7 * 24


def test_no_usa_el_futuro():
    horas = horas_febrero()
    demanda = pd.Series(np.arange(len(horas)), index=horas, dtype=float)
    pred = predecir(demanda)
    # La media de la hora 0 del segundo día es solo el valor del primer día.
    segunda = pred.index[pred.index.hour == 0][1]
    assert pred.loc[segunda, "media_kwh"] == pred.iloc[0].demanda_kwh


def test_publicada():
    tabla = pd.read_csv(TABLAS / "T57_prevision.csv").set_index("modelo")
    assert tabla.loc["media", "mae_wh"] < tabla.loc["persistencia", "mae_wh"]
    assert int(tabla.loc["media", "horas"]) == 168
    assert str(tabla.loc["media", "desde"]).startswith("2021-02-22")


if __name__ == "__main__":
    for f in (test_la_media_acierta_un_patron_fijo, test_no_usa_el_futuro, test_publicada):
        f()
        print(f"[ok] {f.__name__}")
