"""Comprobaciones de los cupos simultáneos y las ventanas solares de T102."""

import numpy as np
import pandas as pd

from optimizacion_carga import muestras_inventario, simultaneos, ventanas_de_produccion


def test_una_sesion_que_termina_libera_el_cargador():
    traza = pd.DataFrame({"estacion": [0, 0, 0, 1], "inicio": [1, 2, 4, 0], "fin": [2, 5, 6, 0]})
    assert simultaneos(traza, 3).tolist() == [2, 0, 0]


def test_ventanas_solares_agrupan_horas_contiguas():
    indice = pd.date_range("2021-02-01", periods=5, freq="h", tz="Europe/Rome")
    ventanas = ventanas_de_produccion(pd.Series([0, 1, 2, 0, 1], index=indice))
    inicio = int(indice[0].tz_localize(None).timestamp())
    assert ventanas == ((inicio + 3600, inicio + 10800), (inicio + 14400, inicio + 18000))


def test_listos_incluye_la_carga_y_excluye_los_viajes():
    traza = pd.DataFrame({
        "t": [0, 3, 5], "estacion": [0, 0, 1], "unidad": [0, 0, 0],
        "evento": ["inicio", "salida", "llegada"], "energia_wh": [2, 1, 1],
    })
    sesiones = pd.DataFrame({"unidad": [0, 0], "inicio": [1, 5], "fin": [2, 8]})
    r, espera = muestras_inventario(traza, sesiones, np.arange(8), 2, 2, 4, 7)
    assert r.tolist() == [[0, 0, 1, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0, 1]]
    assert espera.tolist() == [[1, 0, 1, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0, 0]]


if __name__ == "__main__":
    test_una_sesion_que_termina_libera_el_cargador()
    test_ventanas_solares_agrupan_horas_contiguas()
    test_listos_incluye_la_carga_y_excluye_los_viajes()
    print("3 pruebas de dimensionado de cargadores correctas")
