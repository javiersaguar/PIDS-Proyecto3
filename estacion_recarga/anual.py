"""Extrapolación del balance al año (T58).

Producción: el año meteorológico típico de PVWatts (T52), hora a hora, en hora de Roma.
Demanda: no hay datos fuera de febrero. Cada día del año repite un día real de febrero de 2021
con el mismo día de la semana (los 28 días se recorren en ciclo, y como 28 es múltiplo de 7 se
conserva el día de la semana), a la misma hora de reloj (con horario de verano). Se multiplica
por un factor mensual de estacionalidad: la hipótesis plana (todos los meses como febrero) y los
escenarios de `config.yaml` (bloque `anual`), sin fuente publicada.
"""

import numpy as np
import pandas as pd

from balance import demanda_febrero, simular
from demanda import TABLAS, cargar_ajustes

ROMA = "Europe/Rome"


def ajustes():
    return cargar_ajustes()["anual"]


def solar_anual_kwp():
    """kWh AC por hora y kWp del año típico de PVWatts (8760 h) con índice en hora de Roma."""
    s = pd.read_csv(TABLAS / "T52_produccion_anual_hora.csv.gz")
    t = pd.to_datetime(s["hora_roma"], format="%Y-%m-%d %H:%M %z", utc=True).dt.tz_convert(ROMA)
    serie = pd.Series(s["ac_w_kwp"].to_numpy() / 1000, index=pd.DatetimeIndex(t))
    assert len(serie) == 8760 and serie.index.is_unique and serie.index.is_monotonic_increasing
    return serie


def demanda_anual(indice, factores=None, station_id=None, febrero=None):
    """kWh AC por hora para cada instante de `indice` repitiendo los días de febrero de 2021.

    `febrero` permite pasar otra serie de las 672 horas de febrero (por ejemplo, estresada).
    """
    feb = demanda_febrero(station_id) if febrero is None else febrero
    tabla = feb.groupby([feb.index.day, feb.index.hour]).sum()
    local = indice.tz_convert(ROMA)
    dias = (local.tz_localize(None).normalize() - pd.Timestamp("2021-02-01")).days
    dia_feb = 1 + np.mod(dias, 28)
    valores = tabla.reindex(list(zip(dia_feb, local.hour)), fill_value=0.0).to_numpy()
    if factores is not None:
        valores = valores * np.asarray([factores[m] for m in local.month], float)
    return pd.Series(valores, index=indice)


def mensual(t, tol=1e-9):
    """Indicadores del balance por mes: energía, red, autonomía de horas activas y días con red."""
    mes = t.index.month
    activa = t["demanda"] > tol
    autonoma = activa & (t["red"] <= tol) & (t["sin_servir"] <= tol)
    dia = t.index.tz_localize(None).normalize()
    red_dia = (t["red"] + t["sin_servir"]).groupby(dia).sum()
    dem_dia = t["demanda"].groupby(dia).sum()
    dias_con_red = ((red_dia > tol) & (dem_dia > tol)).groupby(red_dia.index.month).sum()
    g = t.assign(activa=activa, autonoma=autonoma).groupby(mes)
    out = pd.DataFrame({
        "demanda_kwh": g["demanda"].sum(), "solar_kwh": g["solar"].sum(), "red_kwh": g["red"].sum(),
        "vertido_kwh": g["vertido"].sum(), "perdidas_kwh": g["perdidas"].sum(), "pico_red_kw": g["red"].max(),
        "horas_activas": g["activa"].sum(), "horas_autonomas": g["autonoma"].sum(), "dias_con_red": dias_con_red,
    })
    out["autonomia_horas_pct"] = 100 * out["horas_autonomas"] / out["horas_activas"]
    out["cubierta_sin_red_pct"] = 100 * (1 - out["red_kwh"] / out["demanda_kwh"])
    return out.rename_axis("mes").reset_index()


def simular_anual(kwp, bateria, factores=None, factor_solar=1.0, calentar=True):
    """Balance horario del año. Con `calentar`, el 1 de enero empieza con el estado de la batería
    al acabar una primera vuelta del año (estado periódico), no vacía."""
    s = solar_anual_kwp()
    d = demanda_anual(s.index, factores)
    solar = (s * kwp * factor_solar).to_numpy()
    b0 = simular(d, solar, bateria)["b_fin"].iloc[-1] if calentar else 0.0
    return simular(d, solar, bateria, b0=b0)
