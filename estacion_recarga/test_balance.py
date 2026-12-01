"""Casos de control del balance horario (T54). Ejecutar tras el notebook."""

import numpy as np
import pandas as pd

from balance import (ESTACION, TOL, comprobar_cierre, demanda_horaria, diseno_referencia, horas_febrero,
                     indicadores, paso, simular)
from demanda import TABLAS


def _hora(**k):
    base = dict(produccion=0, demanda=0, b=0, util=4, potencia_kw=4, eta_c=0.9, eta_d=0.9)
    base.update(k)
    return paso(**base)


def test_hora_sin_sol():
    # De noche, con 1 kWh útil y 2 kW: se descarga 1 kWh AC y la red pone el otro.
    r = _hora(demanda=2, b=2, eta_d=0.9, potencia_kw=2)
    assert abs(r["descarga_kwh"] - min(2, 2, 2 * 0.9)) < TOL
    assert abs(r["importacion_kwh"] - (2 - r["descarga_kwh"])) < TOL
    assert r["carga_bateria_kwh"] == 0 and r["excedente_kwh"] == 0
    assert abs(r["b_kwh"] - (2 - r["descarga_kwh"] / 0.9)) < TOL


def test_hora_con_excedente():
    r = _hora(produccion=3, demanda=1, b=0, util=4, potencia_kw=4, eta_c=0.9)
    assert r["solar_directa_kwh"] == 1 and abs(r["carga_bateria_kwh"] - 2) < TOL
    assert abs(r["b_kwh"] - 1.8) < TOL and r["importacion_kwh"] == 0 and r["excedente_kwh"] == 0


def test_bateria_llena():
    r = _hora(produccion=5, demanda=1, b=4, util=4, potencia_kw=4)
    assert r["carga_bateria_kwh"] == 0 and r["b_kwh"] == 4
    assert abs(r["excedente_kwh"] - 4) < TOL and r["importacion_kwh"] == 0


def test_descarga_limitada_por_potencia():
    # Hay energía de sobra, pero la potencia solo deja salir 1 kWh en la hora.
    r = _hora(demanda=3, b=10, util=10, potencia_kw=1, eta_d=1)
    assert abs(r["descarga_kwh"] - 1) < TOL
    assert abs(r["importacion_kwh"] - 2) < TOL and abs(r["b_kwh"] - 9) < TOL


def test_cierre_de_un_mes():
    horas = horas_febrero()
    rng = np.random.default_rng(2021)
    produccion = pd.Series(rng.uniform(0, 2, len(horas)), index=horas)
    demanda = pd.Series(rng.uniform(0, 0.4, len(horas)), index=horas)
    out = simular(produccion, demanda, util=4, potencia_kw=4, eta_c=0.9, eta_d=0.85, b0=0)
    comprobar_cierre(out)
    ind = indicadores(out, 0)
    assert abs(ind["b_inicial_kwh"]) < TOL
    # La energía que entra y sale de la batería cuadra con el saldo y las pérdidas.
    almacenada = 0.9 * out.carga_bateria_kwh.sum() - out.descarga_kwh.sum() / 0.85
    assert abs(almacenada - ind["b_final_kwh"]) < 1e-8
    assert abs((out.solar_directa_kwh + out.carga_bateria_kwh + out.excedente_kwh).sum()
               - out.produccion_kwh.sum()) < 1e-8


def test_resultados():
    horas, ind = diseno_referencia()
    assert len(horas) == 672 and ind["station_id"] == ESTACION
    ficha = pd.read_csv(TABLAS / "T51_ficha.csv", dtype={"station_id": str}).iloc[0]
    assert abs(ind["demanda_kwh"] - float(ficha.pedida_kwh)) < 1e-6
    assert ind["modulos"] == 8 and ind["b_inicial_kwh"] == 0 and ind["bateria_nominal_kwh"] == 4
    guardado = pd.read_csv(TABLAS / "T54_balance_hora.csv")
    assert len(guardado) == 672
    np.testing.assert_allclose(guardado.demanda_kwh.sum(), ind["demanda_kwh"], rtol=0, atol=1e-6)
    np.testing.assert_allclose(guardado.importacion_kwh.sum(), ind["importacion_kwh"], rtol=0, atol=1e-6)
    resumen = pd.read_csv(TABLAS / "T54_resumen.csv").iloc[0]
    assert resumen.station_id == ESTACION and int(resumen.modulos) == 8
    assert abs(resumen.demanda_kwh - ind["demanda_kwh"]) < 1e-6


if __name__ == "__main__":
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in pruebas:
        f()
        print(f"[ok] {f.__name__}")
