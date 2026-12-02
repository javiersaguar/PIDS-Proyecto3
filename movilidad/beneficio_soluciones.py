"""T101. Ingresos, coste de recarga y fronteras de equilibrio sin precios supuestos."""

import argparse
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from comun.config import carpeta_tablas
from comun.web import exportar
from costes import ajustes, precio_electricidad
from demanda import cargar_ajustes
from redes import guardar, leer

RECURSOS = ("estaciones", "anclajes", "flota", "cargadores", "traslados_anio", "km_anio")


def alternativas_optimas(recursos, margenes):
    """Un candidato puede liderar si existe un vector no negativo de precios que lo hace óptimo."""
    recursos = np.asarray(recursos, float)
    margenes = np.asarray(margenes, float)
    return [linprog(np.zeros(recursos.shape[1]), A_ub=x - recursos, b_ub=m - margenes,
                    bounds=(0, None), method="highs").success for x, m in zip(recursos, margenes)]


def comparar():
    energia = precio_electricidad()[ajustes()["precio_electricidad"]]["media"]
    eta = cargar_ajustes()["demanda"]["eta_cargador"]
    t18 = pd.read_csv(carpeta_tablas("exploracion") / "T18_resumen.csv")
    dias = t18.loc[t18.periodo.eq("mes"), "dias"].item()
    anualiza = 365 / dias
    operaciones = leer("T101_dimensionado").query("estado_operativo == 'cumple'").copy()
    operaciones["opcion"] = operaciones.escenario + ":" + operaciones.politica
    operaciones["cargadores"] = operaciones.anclajes
    operaciones["ingreso_anio_eur"] = operaciones.ingreso_feb_eur * anualiza
    operaciones["electricidad_anio_eur"] = operaciones.traccion_feb_kwh / eta * anualiza * energia
    operaciones["margen_parcial_anio_eur"] = operaciones.ingreso_anio_eur - operaciones.electricidad_anio_eur
    operaciones["traslados_anio"] = operaciones.patinetes_movidos * anualiza
    operaciones["km_anio"] = operaciones.km_rebalanceo * anualiza
    operaciones["eur_kwh"] = energia
    operaciones["anualizador"] = anualiza
    operaciones["posible_optima"] = False

    equilibrio = []
    economia = []
    for (distancia, criterio), candidatas in operaciones.groupby(["distancia", "criterio"]):
        posibles = alternativas_optimas(candidatas[list(RECURSOS)], candidatas.margen_parcial_anio_eur)
        operaciones.loc[candidatas.index, "posible_optima"] = posibles
        candidatas = candidatas[posibles]
        assert not candidatas.empty
        economia.append({
            "distancia": distancia, "criterio": criterio, "meta_viajes_pct": None,
            "objetivo": "beneficio", "estado": "condicionado a costes",
            "opciones_economicas": ";".join(candidatas.opcion), "n_opciones_economicas": len(candidatas),
        })
        for a, b in combinations(candidatas.itertuples(index=False), 2):
            diferencias = {k: getattr(b, k) - getattr(a, k) for k in RECURSOS}
            d_ing = b.ingreso_anio_eur - a.ingreso_anio_eur
            d_elec = b.electricidad_anio_eur - a.electricidad_anio_eur
            margen = d_ing - d_elec
            fila = {"distancia": distancia, "criterio": criterio, "base": a.opcion, "alternativa": b.opcion,
                    "delta_ingreso_anio_eur": d_ing, "delta_electricidad_anio_eur": d_elec,
                    "delta_margen_parcial_anio_eur": margen, **{f"delta_{k}": v for k, v in diferencias.items()}}
            # Cortes univariantes; la desigualdad multivariable conserva los términos restantes.
            fila.update({f"equilibrio_eur_por_{k}": margen / v if v else None for k, v in diferencias.items()})
            fila["factor_tarifa_corte_solo_electricidad"] = d_elec / d_ing if d_ing else None
            fila["delta_coste_fijo_admisible_por_factor_demanda"] = margen
            equilibrio.append(fila)

    geometria = leer("T101_cobertura").assign(objetivo="cobertura")
    ind = operaciones.loc[operaciones.politica.eq("fijo"),
                          ["escenario", "n_atendido", "flota", "anclajes", "pct_atendidos_total",
                           "pct_atendidos_cubiertos", "estado_operativo", "margen_parcial_anio_eur"]]
    matriz = geometria.merge(ind, how="left", left_on="red_id", right_on="escenario").drop(columns="escenario")
    matriz = pd.concat([matriz, pd.DataFrame(economia)], ignore_index=True)
    assert len(matriz) == 24 and len(economia) == 6
    guardar(matriz.convert_dtypes(), "T101_matriz")
    guardar(operaciones.convert_dtypes(), "T101_beneficio")
    guardar(pd.DataFrame(equilibrio).convert_dtypes(), "T101_equilibrio")
    campos = ["opcion", "distancia", "criterio", "clase", "estaciones", "flota", "anclajes",
              "n_atendido", "margen_parcial_anio_eur"]
    exportar("fase1", "t101_soluciones", {
        "matriz": matriz,
        "opcionales": operaciones.loc[operaciones.posible_optima, campos],
    })


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    comparar()
