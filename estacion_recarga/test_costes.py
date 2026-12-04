"""Casos de control del coste y el CO₂ (T59). Ejecutar tras el notebook."""

import numpy as np
import pandas as pd

from costes import ajustes, inversion, precio_electricidad, usd_por_eur
from demanda import TABLAS


def test_precio():
    p = precio_electricidad()
    # Eurostat nrg_pc_205, Italia, banda IA, 2021: sin IVA 0,2777 y 0,2661 €/kWh.
    assert p["X_VAT"]["semestres"] == {"2021-S1": 0.2777, "2021-S2": 0.2661}
    assert p["X_TAX"]["media"] < p["X_VAT"]["media"] < p["I_TAX"]["media"]
    # La tarifa central es la de 2026-S1, la misma con la que se valora la red en T105–T110.
    assert p["X_VAT_2026S1"]["media"] == 0.3887 and ajustes()["precio_electricidad"] == "X_VAT_2026S1"


def test_cambio():
    c = usd_por_eur()
    assert np.isclose(c[2022], 1.0530486381323) and np.isclose(c[2023], 1.081268627451)


def test_inversion_escala():
    a, b = inversion(0.445, 4, 4), inversion(0.89, 4, 4)
    fv = lambda t: t.loc[t.partida.str.startswith("Módulos"), "eur"].iloc[0]
    assert np.isclose(fv(b), 2 * fv(a))
    # Módulos: 445 W × 2,68 $/W ÷ 1,0813 $/€.
    assert np.isclose(fv(a), 445 * 2.68 / usd_por_eur()[2023])
    c = ajustes()["bateria"]
    hw = (4 * c["pack_usd_kwh"] + 4 * c["inversor_usd_kwh"] * c["ref_kwh"] / c["ref_kw"]) * (1 + c["cadena_suministro"]) / usd_por_eur()[2022]
    assert np.isclose(a.loc[a.partida.str.contains("celdas"), "eur"].iloc[0], hw)


def test_tablas():
    t = pd.read_csv(TABLAS / "T59_opciones.csv").set_index("opcion")
    assert t.loc["red", "inversion_eur"] == 0 and t.loc["red", "autonomia_horas_pct"] == 0
    assert np.isclose(t.loc["red", "co2_kg_anio_259"], t.loc["red", "red_kwh"] * 0.259)
    assert t.loc["diseno", "co2_evitado_kg_anio_259"] >= t.loc["un_modulo_sin_bateria", "co2_evitado_kg_anio_259"] >= 0


if __name__ == "__main__":
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in pruebas:
        f()
        print(f"[ok] {f.__name__}")
