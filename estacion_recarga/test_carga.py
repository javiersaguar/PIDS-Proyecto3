"""Reparto horario de las sesiones de carga (T56). Ejecutar tras el notebook."""

import numpy as np
import pandas as pd

from carga import energia_horaria
from demanda import TABLAS, cargar_ajustes


def test_reparte_la_sesion_en_horas():
    # 1800 s dentro de la primera hora, a 82.2857 W de batería y η = 0,90.
    eta = cargar_ajustes()["demanda"]["eta_cargador"]
    wh_por_s = 576 / (7 * 3600)
    out = energia_horaria([100.0], [1900.0], 0, 3, wh_por_s, eta)
    np.testing.assert_allclose(out[0], 1800 * wh_por_s / eta / 1000)
    assert out[1] == 0 and out[2] == 0


def test_sesion_partida_entre_dos_horas():
    out = energia_horaria([3500.0], [3700.0], 0, 2, 1.0, 1.0)
    np.testing.assert_allclose(out, [100 / 1000, 100 / 1000])


def test_politicas_publicadas():
    tabla = pd.read_csv(TABLAS / "T56_politicas.csv")
    assert set(tabla.politica) == {"anclaje", "umbral", "sol"}
    tope = cargar_ajustes()["carga"]["deterioro_viajes_pct"]
    assert (tabla.deterioro_viajes_pct <= tope).all()
    assert (tabla.atendidos == tabla.loc[tabla.politica.eq("anclaje"), "atendidos"].iloc[0]).all()
    assert float(tabla.deterioro_viajes_pct.max()) == 0
    assert int(tabla.loc[tabla.politica.eq("sol"), "sin_bateria"].iloc[0]) == 1
    assert (tabla.importacion_kwh == 0).all() and not tabla.elegida.any()
    eta = cargar_ajustes()["demanda"]["eta_cargador"]
    mismas = tabla.politica.isin(["anclaje", "umbral"])
    np.testing.assert_allclose(tabla.loc[mismas, "traccion_kwh"] / eta, tabla.loc[mismas, "red_t50_kwh"], atol=1e-4)
    assert 0 < float(tabla.loc[tabla.politica.eq("sol"), "red_t50_kwh"].iloc[0]
                     - tabla.loc[tabla.politica.eq("sol"), "traccion_kwh"].iloc[0] / eta) < 0.1
    assert (tabla.sesion_kwh < tabla.demanda_t50_estacion_kwh).all()
    horas = pd.read_csv(TABLAS / "T56_balance_hora.csv")
    for politica in ("anclaje", "umbral", "sol"):
        fila = tabla.loc[tabla.politica.eq(politica)].iloc[0]
        np.testing.assert_allclose(horas[f"{politica}_kwh"].sum(), fila.sesion_kwh, atol=1e-6)


def test_fuera_de_febrero_no_cuenta():
    out = energia_horaria([-100.0, 7200.0], [50.0, 9000.0], 0, 2, 1.0, 1.0)
    np.testing.assert_allclose(out[0], 50 / 1000)
    assert out[1] == 0


if __name__ == "__main__":
    for f in (test_reparte_la_sesion_en_horas, test_sesion_partida_entre_dos_horas,
              test_politicas_publicadas, test_fuera_de_febrero_no_cuenta):
        f()
        print(f"[ok] {f.__name__}")
