"""Estudio del objetivo de cobertura: mínimo de estaciones para cada porcentaje de viajes cubiertos.

Repite el procedimiento de T26 (voraz, intercambios y MILP con límite de tiempo) para una
serie de objetivos sobre el catálogo de T24 y audita cada solución con la relajación de
`certificados.py`. Todo se calcula con los viajes de febrero completo.
Escribe `T28_objetivo_cobertura.csv`; `criterios()` añade, sin volver a optimizar, el
rendimiento marginal y la elasticidad entre objetivos consecutivos y si cada red cumple la
norma de la TTC (90 % de los orígenes y destinos a menos del radio, ver `redes.py`)
(`T28_objetivo_criterios.csv`), y la figura `T28_objetivo_cobertura`. El objetivo del
proyecto se fija con la red con separación mínima (`ubicacion.py objetivo`); esta curva da el
contexto sin separación.
Uso: `python movilidad/objetivo_cobertura.py [criterios]`.
"""
import sys
from math import ceil

import numpy as np
import pandas as pd

from certificados import RelajacionOD
from redes import EXTREMOS_NORMA_PCT, OBJETIVO_PCT, RADIOS, CoberturaOD, Problema, guardar, leer

OBJETIVOS = (50, 60, 70, 72, 74, 76, 78, 80, 82, 84, 86, 88, 90, 95)
LIMITE_S = 10


def minimo(modelo, prefijo, cobertura, objetivo):
    """Procedimiento de T26 para un objetivo en viajes."""
    k = int(np.flatnonzero(cobertura >= objetivo)[0]) + 1
    semilla = prefijo[:k]
    for nuevo_k in range(k - 1, max(k - 9, 0), -1):
        tentativa = modelo.intercambiar(prefijo[:nuevo_k])
        if modelo.cubiertos(tentativa) >= objetivo:
            semilla = tentativa
    elegida, solver = modelo.resolver(semilla, LIMITE_S, objetivo=objetivo)
    return k, elegida, solver


def estudio():
    p = Problema.del_mes()
    filas = []
    for radio in RADIOS:
        modelo = CoberturaOD(p, radio)
        lp = RelajacionOD.desde(modelo)
        prefijo, cobertura = modelo.voraz()
        techo = int(cobertura[-1])
        for pct in OBJETIVOS:
            objetivo = ceil(len(p.viajes) * pct / 100)
            if objetivo > techo:
                continue
            k_voraz, elegida, solver = minimo(modelo, prefijo, cobertura, objetivo)
            cert = lp.resolver(objetivo=objetivo)
            inferior = max(int(solver["cota_obj"]), cert["cota_entera_lp"] or 0)
            medidas = p.medir(elegida, radio)
            filas.append({
                "radio_m": radio, "objetivo_pct": pct, "objetivo_viajes": objetivo, "k": len(elegida),
                "k_voraz": k_voraz, "cota_inferior": inferior, "brecha_estaciones": len(elegida) - inferior,
                "viajes_cubiertos": medidas["viajes_cubiertos"], "pct_viajes_cubiertos": medidas["pct_viajes_cubiertos"],
                "pct_extremos_cubiertos": (medidas["pct_origenes_cubiertos"] + medidas["pct_destinos_cubiertos"]) / 2,
                "d_p90_m": medidas["d_p90_m"],
                "techo_viajes": techo, "origen_solucion": solver["origen_solucion"],
            })
            print(f"{radio} m · {pct} % · {len(elegida)} estaciones (cota {inferior})", flush=True)
    tabla = pd.DataFrame(filas)
    guardar(tabla, "T28_objetivo_cobertura")
    return tabla


def criterios():
    """Rendimiento marginal y elasticidad del tramo que empieza en cada objetivo, y norma de la TTC."""
    tabla = leer("T28_objetivo_cobertura").sort_values(["radio_m", "objetivo_pct"])
    partes = []
    for _, g in tabla.groupby("radio_m"):
        g = g.copy()
        dv = g.viajes_cubiertos.shift(-1) - g.viajes_cubiertos
        dk = g.k.shift(-1) - g.k
        g["viajes_por_estacion_siguiente"] = dv / dk
        g["elasticidad_siguiente"] = (dv / g.viajes_cubiertos) / (dk / g.k)
        g["cumple_norma"] = g.pct_extremos_cubiertos >= EXTREMOS_NORMA_PCT
        partes.append(g)
    salida = pd.concat(partes)[["radio_m", "objetivo_pct", "k", "cota_inferior", "pct_viajes_cubiertos",
                                "viajes_por_estacion_siguiente", "elasticidad_siguiente",
                                "pct_extremos_cubiertos", "d_p90_m", "cumple_norma"]]
    guardar(salida, "T28_objetivo_criterios")
    figura(salida)
    return salida


def figura(t):
    from comun.figuras import guardar_figura, plt

    colores = dict(zip(RADIOS, ("#0072B2", "#E69F00", "#009E73", "#CC79A7")))
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.5, 3.8))
    for radio, g in t.groupby("radio_m"):
        c = colores[radio]
        a.plot(g.objetivo_pct, g.k, color=c, lw=2, marker="o", ms=3, label=f"{radio} m")
        a.fill_between(g.objetivo_pct, g.cota_inferior, g.k, color=c, alpha=0.2, lw=0)
        b.plot(g.objetivo_pct, g.d_p90_m, color=c, lw=2, marker="o", ms=3, label=f"{radio} m")
        b.axhline(radio, color=c, lw=1, ls=":")
    for eje in (a, b):
        eje.axvline(OBJETIVO_PCT, color="0.3", lw=1, ls="--")
        eje.set_xlabel("Objetivo de viajes con los dos extremos cubiertos (%)")
    a.text(OBJETIVO_PCT - 0.5, 440, f"{OBJETIVO_PCT} %", ha="right", fontsize=8, color="0.3")
    a.set_ylabel("Estaciones (banda hasta la cota inferior)")
    a.set_title("Coste de cada objetivo")
    b.set_ylim(150, 600)
    b.set_ylabel("P90 de distancia a la estación (m)")
    b.set_title("P90 frente al radio (punteado): la norma pide P90 ≤ R")
    a.legend(title="Radio", loc="upper left")
    guardar_figura(fig, "movilidad", "T28_objetivo_cobertura")


if __name__ == "__main__":
    criterios() if sys.argv[1:] == ["criterios"] else estudio()
