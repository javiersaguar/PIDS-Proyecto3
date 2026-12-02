"""Dimensiona la red de 102 estaciones de T99 y compara operación con la red actual.

Uso desde la raíz: python movilidad/dimensionado_peatonal.py.
"""

import numpy as np
import pandas as pd

from acogida import cargar_criterios, demanda
from comun.config import cargar_config
from dimensionado_acogida import ajustar_inventario
from distancias_a_pie import denso
from inventario import Red, repartir_flota, simular
from red_peatonal import CACHE, RADIOS, candidatos, cargar_matriz
from redes import guardar, leer
from ubicacion import RED_RECOMENDADA, viajes_mes


def escenarios(criterios, factor):
    """Redes y demandas comparables, con las mismas distancias de T99."""
    viajes = viajes_mes()
    cat = candidatos()
    corte = max(criterios[c]["radio_m"] for c in RADIOS)
    m, _ = cargar_matriz(viajes, cat, corte, CACHE)
    pos = pd.Series(cat.index, index=cat.candidate_id)

    actual = (leer("T32_estaciones").query("network_id == @RED_RECOMENDADA")
              .sort_values("station_id").reset_index(drop=True))
    nueva = (leer("T99_estaciones").query("criterio == 'r500' and escenario == 'objetivo'")
             .sort_values("station_id").reset_index(drop=True))
    columnas_actual = pos.loc["t86_" + actual.station_id].to_numpy()
    columnas_nueva = pos.loc[nueva.candidate_id].to_numpy()
    for est, columnas in ((actual, columnas_actual), (nueva, columnas_nueva)):
        np.testing.assert_array_equal(est[["lon", "lat"]], cat.iloc[columnas][["lon", "lat"]])

    actual_red = Red.de_tabla(actual, 300)
    dem_recta = demanda(viajes, actual_red, criterios["r300"], factor)
    dem_actual = demanda(viajes, actual_red, criterios["r500"], factor, pie=denso(m, columnas_actual))
    red_nueva = Red.de_tabla(nueva, 500)
    dem_nueva = demanda(viajes, red_nueva, criterios["r500"], factor, pie=denso(m, columnas_nueva))
    return {
        "actual_300_recta": (actual, actual_red, dem_recta, "recta", 300),
        "actual_500_dimensionada": (actual, actual_red, dem_actual, "a pie", 500),
        "t99_102_500_dimensionada": (nueva, red_nueva, dem_nueva, "a pie", 500),
    }


def comparar():
    conf = cargar_criterios()
    mov = cargar_config()["movilidad"]
    limite = mov["rebalanceo_base_patinetes_dia"]
    diseno = conf["diseno"]
    casos = escenarios(conf["criterios"], mov["factor_rodeo"])
    actual, actual_red, dem_recta, _, _ = casos["actual_300_recta"]
    _, _, dem_actual, _, _ = casos["actual_500_dimensionada"]
    stock_actual = actual.stock_inicial.to_numpy(int)
    anclajes_actual = actual.anclajes.to_numpy(int)
    r_recta = simular(dem_recta, actual_red, stock_actual, anclajes_actual, limite)
    r_actual = simular(dem_actual, actual_red, stock_actual, anclajes_actual, limite)

    t95 = leer("T95_red_actual").set_index(["criterio", "distancia"])
    for r, k in ((r_recta, ("r300", "recta")), (r_actual, ("r500", "pie"))):
        for origen, destino in (("cubiertas", "cubiertas"), ("n_atendido", "atendidos"),
                                ("n_sin_anclaje", "sin_anclaje"), ("n_sin_patinete", "sin_patinete"),
                                ("n_sin_cobertura", "sin_cobertura")):
            assert r.resumen[origen] == t95.at[k, destino], (k, origen)

    comparacion = [resumir("actual_300_recta", r_recta, "recta", 300),
                   resumir("actual_500_pie", r_actual, "a pie", 500)]
    etapas, traslados, rebalanceo = [], [], []
    for nombre in ("actual_500_dimensionada", "t99_102_500_dimensionada"):
        est, red, dem, distancia, metros = casos[nombre]
        print(f"Dimensionando {nombre} ({red.n} estaciones)", flush=True)
        r, stock, anclajes, cambios, proceso = ajustar_inventario(dem, red, diseno, limite)
        comparacion.append(resumir(nombre, r, distancia, metros))
        etapas.extend({"escenario": nombre, **f} for f in proceso)
        traslados.append(cambios.reindex(columns=["paso", "tipo", "sale", "entra", "atendidos"])
                         .assign(escenario=nombre))
        ant = simular(dem, red, repartir_flota(stock, anclajes, int(stock.sum()) - 1), anclajes, limite)
        assert ant.resumen["pct_atendidos_cubiertos"] < diseno["servicio_cubiertos_pct"], nombre
        etapas.append({"escenario": nombre, "etapa": "un patinete menos", **ant.resumen})
        for tope in sorted({limite, *mov["rebalanceo_sensibilidad_patinetes_dia"]}):
            resultado = r if tope == limite else simular(dem, red, stock, anclajes, tope)
            rebalanceo.append(resumir(nombre, resultado, distancia, metros))
        if nombre.startswith("t99_"):
            t99 = leer("T99_comparacion").query("criterio == 'r500' and escenario == 'objetivo'").iloc[0]
            assert red.n == t99.estaciones and r.resumen["cubiertas"] == t99.cubiertas
            datos = est[["station_id", "tipo", "parada", "parada_m", "procedencia"]]
            guardar(r.estaciones.merge(datos, on="station_id", validate="one_to_one"), "T100_estaciones")
            guardar(r.noches, "T100_noches")
        print(comparacion[-1], flush=True)

    tabla = pd.DataFrame(comparacion)
    guardar(tabla, "T100_comparacion")
    guardar(pd.DataFrame(etapas), "T100_dimensionado")
    guardar(pd.concat(traslados, ignore_index=True), "T100_traslados")
    guardar(pd.DataFrame(rebalanceo), "T100_rebalanceo")
    print(tabla.to_string(index=False), flush=True)


def resumir(nombre, r, distancia, metros):
    f = r.resumen
    assert f["n_atendido"] + f["n_sin_cobertura"] + f["n_sin_patinete"] + f["n_sin_anclaje"] == f["solicitudes"]
    assert r.estaciones.salidas.sum() == r.estaciones.llegadas.sum() == f["n_atendido"]
    return {"escenario": nombre, "distancia": distancia, "umbral_m": metros, "estaciones": len(r.estaciones),
            **{k: f[k] for k in ("solicitudes", "cubiertas", "n_atendido", "flota", "anclajes", "n_sin_cobertura",
                                 "n_sin_patinete", "n_sin_anclaje", "pct_atendidos_cubiertos", "pct_atendidos_total",
                                 "rebalanceo_max", "patinetes_movidos", "km_rebalanceo", "viajes_por_patinete_dia")}}


if __name__ == "__main__":
    comparar()
