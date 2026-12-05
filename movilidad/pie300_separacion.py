"""T116. Por qué no sale ninguna red a 300 m andando: la misma búsqueda voraz de T101, con y sin
la separación mínima entre estaciones.

Con 375 m entre estaciones, las zonas de 300 m andando (unos 225 m en línea recta) dejan huecos
entre estaciones vecinas y la red se satura antes de llegar a la meta. Sin la separación, la meta
del 84 % de los viajes y el 90 % de los extremos se alcanza; la red que resulta es una cota
superior del tamaño necesario (búsqueda voraz, no óptimo demostrado).
"""

import argparse
from math import ceil

import pandas as pd

from acogida import radio_efectivo
from red_peatonal import recuentos
from redes import guardar
from soluciones_red import mascara_pie, preparar, umbral_estricto
from ubicacion import CoberturaSeparada, conflictos

META = 84
PESOS = (0.0, 0.25, 0.5)  # Peso de los extremos en la ganancia de la búsqueda voraz (como T99).
TOPE = 2000  # Sin límite práctico de estaciones: la búsqueda para cuando cumple o se satura.


def evaluar():
    viajes, cat, config, pie = preparar()
    n = len(viajes)
    matriz = mascara_pie(pie, radio_efectivo(umbral_estricto(config["criterios"]["r300"])))
    min_v = ceil(META * n / 100)
    min_e = ceil(config["diseno"]["cobertura_extremos_radios_pct"] * 2 * n / 100)
    filas = []
    for separacion in (config["barrido"]["separacion_min_m"], 0):
        modelo = CoberturaSeparada(matriz, n, conflictos(cat, separacion))
        for peso in PESOS:
            red, _ = modelo.voraz(min_v, peso_extremos=peso, max_estaciones=TOPE)
            v, e = recuentos(modelo, red)
            filas.append(dict(separacion_m=separacion, peso_extremos=peso, estaciones=len(red),
                              cubiertas=v, pct_cubiertas=100 * v / n, extremos=e, pct_extremos=100 * e / (2 * n),
                              cumple=bool(v >= min_v and e >= min_e)))
            print(filas[-1], flush=True)
    guardar(pd.DataFrame(filas), "T116_pie300_separacion")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    evaluar()
