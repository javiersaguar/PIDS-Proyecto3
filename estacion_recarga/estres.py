"""Pruebas de estrés del diseño (T60): días difíciles, más demanda y menos producción solar.

- Demanda +25 %: a cada hora se le suma un 25 % de la demanda de otra hora de febrero del mismo
  tipo de día y la misma hora de reloj, elegida al azar con semilla fija (remuestreo de solicitudes
  del mismo tipo de día y franja, plan, sección 7). La misma muestra sirve para todos los casos.
- Producción −40 %: la serie de PVWatts por 0,6.
- Días difíciles: febrero completo, diciembre (el mes que dimensiona la batería en T58) y la racha
  de días seguidos con menos producción del año típico.
"""

import numpy as np
import pandas as pd

from anual import demanda_anual, solar_anual_kwp
from balance import demanda_febrero, simular
from demanda import cargar_ajustes

ROMA = "Europe/Rome"


def ajustes():
    return cargar_ajustes()["estres"]


def extra_remuestreado(serie, fraccion, semilla):
    """Demanda adicional: `fraccion` de una hora del mismo tipo de día y hora de reloj elegida al azar."""
    rng = np.random.default_rng(semilla)
    idx = serie.index.tz_convert(ROMA)
    clave = np.where(idx.day_of_week >= 5, 1, 0) * 100 + idx.hour
    valores = serie.to_numpy()
    extra = np.zeros(len(serie))
    for k in np.unique(clave):
        pos = np.flatnonzero(clave == k)
        extra[pos] = fraccion * valores[rng.choice(pos, size=len(pos), replace=True)]
    return pd.Series(extra, index=serie.index)


def casos(demanda, solar, fraccion, factor_solar, semilla):
    """Las cuatro combinaciones del plan con la misma muestra de demanda y la misma serie solar."""
    extra = extra_remuestreado(demanda, fraccion, semilla)
    return {"base": (demanda, solar), "demanda_mas": (demanda + extra, solar),
            "solar_menos": (demanda, solar * factor_solar), "ambos": (demanda + extra, solar * factor_solar)}


def por_dia(t, tol=1e-9):
    """Servicio diario: horas activas autónomas, energía de red (o sin servir) y estado de la batería."""
    dia = t.index.tz_convert(ROMA).tz_localize(None).normalize()
    activa = t["demanda"] > tol
    autonoma = activa & (t["red"] + t["sin_servir"] <= tol)
    g = t.assign(activa=activa, autonoma=autonoma, falta=t["red"] + t["sin_servir"]).groupby(dia)
    d = pd.DataFrame({"demanda_kwh": g["demanda"].sum(), "solar_kwh": g["solar"].sum(), "falta_kwh": g["falta"].sum(),
                      "horas_activas": g["activa"].sum(), "horas_autonomas": g["autonoma"].sum(), "b_min_kwh": g["b_fin"].min(),
                      "b_fin_kwh": g["b_fin"].last()})
    d["autonomia_pct"] = np.where(d.horas_activas > 0, 100 * d.horas_autonomas / d.horas_activas.clip(lower=1), 100.0)
    return d.rename_axis("dia").reset_index()


def peor_racha(solar_dia, dias):
    """Primer día de la racha de `dias` días seguidos con menos producción."""
    suma = solar_dia.rolling(dias).sum()
    fin = suma.idxmin()
    return fin - pd.Timedelta(days=dias - 1)


def anual_con_estres(kwp, bateria, fraccion, factor_solar, semilla, red=True):
    """Año típico con la demanda de febrero estresada y repetida, desde el estado periódico de la batería."""
    s = solar_anual_kwp() * kwp
    feb = demanda_febrero()
    feb_estres = feb + extra_remuestreado(feb, fraccion, semilla) if fraccion else feb
    # Se repite febrero estresado como en T58 (mismo día de la semana y hora de reloj).
    d = demanda_anual(s.index, febrero=feb_estres)
    solar = (s * factor_solar).to_numpy()
    b0 = simular(d, solar, bateria, red=red)["b_fin"].iloc[-1]
    return simular(d, solar, bateria, red=red, b0=b0)
