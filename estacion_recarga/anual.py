"""Año típico de la cubierta elegida (T58).

La producción es la de PVWatts a 190°, escalada a los kWp de T55. La demanda
horaria de febrero se repite hasta cubrir el año. Febrero de 2021 tiene toque
de queda y el año así construido es una sensibilidad, no una previsión.
"""

import numpy as np
import pandas as pd

from balance import (demanda_horaria, ficha_estacion, indicadores, parametros_bateria, recorrer)
from demanda import TABLAS, cargar_ajustes, guardar
from solar import ano_acimut


def produccion_anual(kwp):
    s = cargar_ajustes()
    ano = ano_acimut(s["disposicion"]["acimut_grados"])
    return ano["ac"] / 1000 * float(kwp)


def demanda_repetida(indice):
    base = demanda_horaria().to_numpy(float)
    return pd.Series(np.resize(base, len(indice)), index=indice)


def extrapolar():
    ficha = pd.read_csv(TABLAS / "T55_ficha.csv").iloc[0]
    prod = produccion_anual(ficha.kwp)
    dem = demanda_repetida(prod.index)
    util, potencia, eta_c, eta_d, _ = parametros_bateria(ficha.bateria_nominal_kwh, ficha.potencia_kw)
    horas = recorrer(prod, dem, util, potencia, eta_c, eta_d, 0.0)
    ind = indicadores(horas, 0.0)
    ind.update({"modulos": int(ficha.modulos), "kwp": float(ficha.kwp),
                "bateria_nominal_kwh": float(ficha.bateria_nominal_kwh),
                "estacion": ficha_estacion().station_id})
    mes = horas.groupby(horas.index.month)[["produccion_kwh", "demanda_kwh", "importacion_kwh", "excedente_kwh"]].sum()
    mes.index.name = "mes"
    return horas, ind, mes.reset_index()


def escribir():
    horas, ind, mes = extrapolar()
    guardar(pd.DataFrame([ind]), "T58_anual.csv")
    guardar(mes, "T58_meses.csv")
    return horas, ind, mes
