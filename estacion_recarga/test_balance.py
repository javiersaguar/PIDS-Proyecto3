"""Casos de control del balance horario (T54): los cuatro del plan y el cierre de cada hora."""

import numpy as np
import pandas as pd

from balance import Bateria, SIN_BATERIA, cierre, demanda_febrero, indicadores, simular, solar_febrero_kwp
from demanda import TABLAS

BAT = Bateria(util_kwh=2.0, potencia_kw=1.0, eta_carga=0.9, eta_descarga=0.9, nominal_kwh=2.0)


def test_hora_sin_sol():
    # Sin sol y batería vacía, todo viene de la red; con batería cargada, de la batería.
    t = simular([0.5], [0.0], BAT, b0=0.0)
    assert t.red.iloc[0] == 0.5 and t.descarga.iloc[0] == 0
    t = simular([0.5], [0.0], BAT, b0=1.0)
    assert np.isclose(t.descarga.iloc[0], 0.5) and np.isclose(t.b_fin.iloc[0], 1.0 - 0.5 / 0.9) and t.red.iloc[0] == 0
    assert cierre(t)[0]


def test_hora_con_excedente():
    # 1,5 kWh de sol y 0,3 de demanda: 0,3 directa, carga limitada a 1 kW y el resto se vierte.
    t = simular([0.3], [1.5], BAT)
    assert np.isclose(t.directa.iloc[0], 0.3) and np.isclose(t.carga.iloc[0], 1.0)
    assert np.isclose(t.vertido.iloc[0], 0.2) and np.isclose(t.b_fin.iloc[0], 0.9) and t.red.iloc[0] == 0
    assert cierre(t)[0]


def test_bateria_llena():
    # Llena, todo el excedente se vierte y el estado no pasa de la capacidad útil.
    t = simular([0.0], [0.8], BAT, b0=2.0)
    assert t.carga.iloc[0] == 0 and np.isclose(t.vertido.iloc[0], 0.8) and t.b_fin.iloc[0] == 2.0
    # Casi llena: solo entra el hueco dividido por el rendimiento de carga.
    t = simular([0.0], [0.8], BAT, b0=1.82)
    assert np.isclose(t.carga.iloc[0], 0.18 / 0.9) and np.isclose(t.b_fin.iloc[0], 2.0)
    assert cierre(t)[0]


def test_descarga_limitada_por_potencia():
    # Déficit de 1,6 kWh con 1 kW de batería llena: descarga 1 kWh y la red pone 0,6.
    t = simular([1.6], [0.0], BAT, b0=2.0)
    assert np.isclose(t.descarga.iloc[0], 1.0) and np.isclose(t.red.iloc[0], 0.6)
    # Aislado: lo que falta queda sin servir.
    t = simular([1.6], [0.0], BAT, b0=2.0, red=False)
    assert np.isclose(t.sin_servir.iloc[0], 0.6) and t.red.iloc[0] == 0
    assert cierre(t)[0]


def test_referencias():
    d, s = np.array([0.2, 0.0, 0.4]), np.array([0.0, 0.5, 0.1])
    red_sola = simular(d, np.zeros(3))
    assert np.isclose(red_sola.red.sum(), d.sum())
    sin_bat = simular(d, s, SIN_BATERIA)
    assert np.isclose(sin_bat.red.sum(), 0.2 + 0.3) and np.isclose(sin_bat.vertido.sum(), 0.5) and cierre(sin_bat)[0]


def test_mes_cierra():
    d, s = demanda_febrero(), solar_febrero_kwp()
    # Carga compartida (T106) en el diseño; un cargador por anclaje (T50) como sensibilidad.
    assert len(d) == len(s) == 672 and np.isclose(d.sum(), 7.680320, atol=1e-4)
    assert np.isclose(demanda_febrero(perfil="t50").sum(), 10.444877, atol=1e-4)
    b = Bateria.del_enunciado("b4")
    t = simular(d, s * 1.0, b)
    ok, residuo = cierre(t)
    assert ok, residuo
    assert (t.b_fin <= b.util_kwh + 1e-12).all() and (t.b_fin >= -1e-12).all()
    assert (t.carga <= b.potencia_kw + 1e-12).all() and (t.descarga <= b.potencia_kw + 1e-12).all()
    i = indicadores(t, b)
    assert np.isclose(i["demanda_kwh"], i["directa_kwh"] + i["descarga_kwh"] + i["red_kwh"])


def test_elegir():
    from balance import elegir
    t = pd.DataFrame([
        {"produccion": "baja", "bateria": "8", "modulos": 1, "bateria_nominal_kwh": 8, "autonomia_horas_pct": 99},
        {"produccion": "baja", "bateria": "4", "modulos": 3, "bateria_nominal_kwh": 4, "autonomia_horas_pct": 96},
        {"produccion": "baja", "bateria": "4", "modulos": 2, "bateria_nominal_kwh": 4, "autonomia_horas_pct": 91},
        {"produccion": "referencia", "bateria": "4", "modulos": 1, "bateria_nominal_kwh": 4, "autonomia_horas_pct": 99},
    ])
    assert elegir(t, 90).modulos == 2 and elegir(t, 95).modulos == 3 and elegir(t, 98).bateria == "8"
    assert elegir(t, 100) is None and elegir(t, 95, "referencia").modulos == 1


def test_anual():
    from anual import demanda_anual, simular_anual, solar_anual_kwp
    s = solar_anual_kwp()
    assert len(s) == 8760 and s.index.is_unique
    d = demanda_anual(s.index)
    feb = demanda_febrero()
    f = d[(d.index.month == 2)]
    np.testing.assert_allclose(f.to_numpy(), feb.to_numpy())
    # Cada día repite uno de febrero con el mismo día de la semana: el 1 de marzo (lunes) es el 1 de febrero (lunes).
    np.testing.assert_allclose(d.loc["2021-03-01"].to_numpy(), feb.loc["2021-02-01"].to_numpy())
    b = Bateria.del_enunciado("b4")
    frio, caliente = simular_anual(0.445, b, calentar=False), simular_anual(0.445, b)
    assert caliente.red.sum() <= frio.red.sum() + 1e-12 and caliente.b_ini.iloc[0] > 0 and cierre(caliente)[0]


def test_tablas():
    t = pd.read_csv(TABLAS / "T54_hora.csv")
    assert len(t) == 672 and t["residuo_kwh"].abs().max() < 1e-9
    d = pd.read_csv(TABLAS / "T55_disenos.csv", dtype={"bateria": str})
    n = int(pd.read_csv(TABLAS / "T52_resumen.csv").iloc[0].modulos_marquesina_minima)
    assert len(d) == 2 * 4 * (n + 1) and d["autonomia_horas_pct"].between(0, 100).all()
    # Más módulos nunca aumentan la energía de red.
    assert d.sort_values("modulos").groupby(["produccion", "bateria"])["red_kwh"].apply(lambda x: x.is_monotonic_decreasing).all()


if __name__ == "__main__":
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in pruebas:
        f()
        print(f"[ok] {f.__name__}")
