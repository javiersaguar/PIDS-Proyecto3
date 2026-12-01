"""Previsión de la demanda horaria de la estación (T57).

La última semana de febrero se reserva para medir el error y no cambia el diseño.
Cada hora se predice solo con días ya vistos: la misma hora de ayer, o la media
de esa hora en los días anteriores.
"""

import numpy as np
import pandas as pd

from balance import demanda_horaria
from demanda import cargar_ajustes, guardar


def _tabla(demanda):
    return pd.DataFrame({
        "kwh": demanda.to_numpy(float),
        "hora": demanda.index.hour,
        "dia": demanda.index.date,
    }, index=demanda.index)


def predecir(demanda):
    """Dos previsiones alineadas con `demanda`. La primera hora de cada día no tiene ayer."""
    t = _tabla(demanda)
    ayer = t.kwh.shift(24)
    media = pd.Series(np.nan, index=t.index, dtype=float)
    for hora, parte in t.groupby("hora"):
        media.loc[parte.index] = parte.kwh.shift(1).expanding().mean().to_numpy()
    return pd.DataFrame({"demanda_kwh": t.kwh, "persistencia_kwh": ayer, "media_kwh": media}, index=t.index)


def evaluar(demanda=None):
    if demanda is None:
        demanda = demanda_horaria()
    dias = int(cargar_ajustes()["prevision"]["dias_prueba"])
    pred = predecir(demanda)
    fechas = pd.Series(pred.index.date, index=pred.index)
    corte = (pd.Timestamp(fechas.max()) - pd.Timedelta(days=dias - 1)).date()
    prueba = fechas >= corte
    pred["prueba"] = prueba.to_numpy()
    filas = []
    for nombre, col in (("persistencia", "persistencia_kwh"), ("media", "media_kwh")):
        visto = prueba & pred[col].notna()
        error = (pred.loc[visto, col] - pred.loc[visto, "demanda_kwh"]).abs()
        activas = visto & (pred.demanda_kwh > 1e-9)
        filas.append({
            "modelo": nombre,
            "horas": int(visto.sum()),
            "mae_wh": float(error.mean() * 1000),
            "mae_activas_wh": float(error[activas].mean() * 1000) if activas.any() else None,
            "horas_activas": int(activas.sum()),
        })
    return pred, pd.DataFrame(filas), corte


def escribir():
    pred, resumen, corte = evaluar()
    pred = pred.copy()
    pred.insert(0, "hora_roma", pred.index.astype(str))
    guardar(pred.reset_index(drop=True), "T57_prevision_hora.csv")
    guardar(resumen.assign(desde=str(corte)), "T57_prevision.csv")
    return pred, resumen, corte
