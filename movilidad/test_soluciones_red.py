"""Comprobaciones pequeñas del catálogo, el umbral y los estados de la meta."""

import numpy as np
from scipy.sparse import csr_array

from beneficio_soluciones import alternativas_optimas
from soluciones_red import CUMPLE, INVIABLE, SIN_SOLUCION, cota_catalogo, estado_meta, mascara_pie, umbral_estricto
from acogida import radio_efectivo


def test_cota_solo_cuenta_viajes_con_ambos_extremos():
    mascara = csr_array([[1, 0], [1, 0], [0, 0], [0, 1], [0, 0], [0, 1]])
    assert cota_catalogo(mascara, 3) == (1, 4)


def test_umbral_peatonal_estricto():
    datos = csr_array(([0., 300., 299.5], ([0, 1, 2], [0, 0, 0])), shape=(4, 1))
    radio = radio_efectivo(umbral_estricto({"radio_m": 300, "incluye_limite": True}))
    assert np.diff(mascara_pie(datos, radio).indptr).tolist() == [1, 0, 1, 0]


def test_estados_separan_las_dos_cotas_y_la_busqueda():
    assert estado_meta((89, 190), (90, 180)) == INVIABLE
    assert estado_meta((95, 179), (90, 180)) == INVIABLE
    assert estado_meta((95, 190), (90, 180)) == SIN_SOLUCION
    assert estado_meta((95, 190), (90, 180), (90, 179)) == SIN_SOLUCION
    assert estado_meta((95, 190), (90, 180), (90, 180)) == CUMPLE


def test_equilibrio_excluye_red_dominada():
    assert alternativas_optimas([[1], [2], [3]], [10, 11, 9]) == [True, True, False]


if __name__ == "__main__":
    for nombre, prueba in sorted(globals().copy().items()):
        if nombre.startswith("test_"):
            prueba()
            print(f"[ok] {nombre}")
