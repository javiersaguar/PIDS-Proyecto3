"""Coste del diseño (T59). Ejecutar tras el notebook."""

import pandas as pd

from coste import valorar
from demanda import TABLAS, cargar_ajustes


def test_separa_lo_evitado_de_la_inversion():
    c = cargar_ajustes()["coste"]
    fila = valorar(10, 4, 0.445, 4, 1)
    assert abs(fila["evitada_kwh"] - 6) < 1e-9
    assert abs(fila["inversion_pv_eur"] - 1.62 * 445) < 1e-6
    assert fila["inversion_bateria_baja_eur"] == 4 * c["bateria_eur_por_kwh_min"]
    assert fila["inversion_bateria_alta_eur"] == 4 * c["bateria_eur_por_kwh_max"]
    assert fila["inversion_alta_eur"] > fila["inversion_baja_eur"]


def test_publicado():
    tabla = pd.read_csv(TABLAS / "T59_coste.csv").set_index("caso")
    diseno = tabla.loc["febrero_diseno"]
    assert diseno.importacion_kwh == 0
    assert diseno.anios_alta > diseno.anios_baja > 30
    assert tabla.loc["ano_repetido", "co2_evitado_kg"] > diseno.co2_evitado_kg


if __name__ == "__main__":
    for f in (test_separa_lo_evitado_de_la_inversion, test_publicado):
        f()
        print(f"[ok] {f.__name__}")
