"""Previsión de la demanda horaria de recarga (T57).

Modelo sencillo y explicable: la demanda prevista de una hora es la media de las horas de
entrenamiento del mismo tipo de día (laborable o fin de semana) y la misma franja horaria
(las de config.yaml, `exploracion.franjas_horarias`), repartida por igual entre sus horas.
Variante: tipo de día × hora. Referencias: la media de todas las horas y la ingenua
estacional (la misma hora de la semana anterior).

Se entrena con el periodo de ajuste (1–21 de febrero) y se valida con la semana reservada
(22–28), con el MAE, el RMSE y el MASE de Hyndman y Koehler (2006), que divide el MAE entre
el de la ingenua estacional dentro del entrenamiento.
"""

import numpy as np
import pandas as pd

from comun.config import cargar_config
from demanda import TABLAS

ROMA = "Europe/Rome"
SEMANA = 168


def periodos():
    p = cargar_config()["datos"]["periodos"]
    return p["ajuste"], p["reservada"]


def franja(horas):
    """Nombre de la franja de config.yaml de cada hora."""
    fr = cargar_config()["exploracion"]["franjas_horarias"]
    salida = np.empty(len(horas), dtype=object)
    for nombre, (a, b) in fr.items():
        salida[(horas >= a) & (horas < b)] = nombre
    return salida


def tipo_dia(indice):
    return np.where(indice.day_of_week >= 5, "fin_de_semana", "laborable")


def serie_demanda(station_id=None, modelo="a"):
    """kWh AC por hora de febrero (672 h) de una estación o de toda la red (T50, caso base)."""
    p = pd.read_csv(TABLAS / "T50_perfil_hora.csv.gz", dtype={"station_id": str}, parse_dates=["t"])
    p = p.query("periodo == 'mes' and modelo == @modelo")
    if station_id is not None:
        p = p[p["station_id"] == station_id]
    s = p.groupby("t")["kwh_ac"].sum()
    s.index = s.index.tz_localize(ROMA)
    return s.reindex(pd.date_range("2021-02-01", periods=672, freq="h", tz=ROMA), fill_value=0.0)


def partir(serie):
    (a0, a1), (r0, r1) = periodos()
    dia = serie.index.tz_localize(None).normalize()
    entreno = serie[(dia >= a0) & (dia <= a1)]
    prueba = serie[(dia >= r0) & (dia <= r1)]
    return entreno, prueba


def ajustar(entreno, por="franja"):
    """Tabla (tipo de día, clave) → kWh por hora; clave = franja u hora."""
    idx = entreno.index
    clave = franja(idx.hour) if por == "franja" else idx.hour
    return entreno.groupby([tipo_dia(idx), clave]).mean()


def prever(tabla, indice, por="franja"):
    clave = franja(indice.hour) if por == "franja" else indice.hour
    pares = list(zip(tipo_dia(indice), clave))
    return pd.Series([tabla.get(p, 0.0) for p in pares], index=indice)


def ingenua_estacional(serie, indice):
    """Previsión con el valor de la misma hora 7 días antes."""
    return serie.shift(SEMANA).reindex(indice)


def metricas(real, prevista, escala):
    e = real - prevista
    return {"mae_kwh": float(e.abs().mean()), "rmse_kwh": float(np.sqrt((e ** 2).mean())),
            "mase": float(e.abs().mean() / escala) if escala > 0 else np.nan,
            "energia_real_kwh": float(real.sum()), "energia_prevista_kwh": float(prevista.sum()),
            "error_energia_pct": float(100 * (prevista.sum() / real.sum() - 1)) if real.sum() > 0 else np.nan}


def evaluar(serie):
    """Métricas de los cuatro modelos en la semana reservada y las previsiones horarias."""
    entreno, prueba = partir(serie)
    escala = float((entreno - entreno.shift(SEMANA)).abs().dropna().mean())
    # Nivel reciente: energía de la última semana de entrenamiento frente a la media semanal.
    nivel = float(entreno.iloc[-SEMANA:].sum() / (entreno.sum() / (len(entreno) / SEMANA))) if entreno.sum() > 0 else 1.0
    previsiones = {
        "tipo_dia_franja": prever(ajustar(entreno, "franja"), prueba.index, "franja"),
        "tipo_dia_hora": prever(ajustar(entreno, "hora"), prueba.index, "hora"),
        "tipo_dia_franja_nivel": nivel * prever(ajustar(entreno, "franja"), prueba.index, "franja"),
        "tipo_dia_hora_nivel": nivel * prever(ajustar(entreno, "hora"), prueba.index, "hora"),
        "media": pd.Series(entreno.mean(), index=prueba.index),
        "ingenua_estacional": ingenua_estacional(serie, prueba.index),
    }
    filas = [{"modelo": k, **metricas(prueba, v, escala)} for k, v in previsiones.items()]
    return pd.DataFrame(filas), pd.DataFrame({"real": prueba, **previsiones}), escala
