"""T155. Capacidad y equilibrio económico de la red adoptada.

Desde la raíz, con PYTHONPATH=.;movilidad, ejecutar python movilidad/demanda_equilibrio.py.
Se usan los resultados de T39 y los supuestos de T105 y T118.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import cache

import numpy as np
import pandas as pd

from alternativa_anclajes import ENERGIA, FLOTA, SALIDA, ejecutar, red_y_demanda, reforzar, servicio
from coste_sistema import datos_fijos, tabla_costes
from redes import leer

ANUAL = 365 / 28
REPLICAS = 8


@cache
def entradas():
    cfg, estaciones, red, demanda, wh = red_y_demanda()
    stock = estaciones.stock_inicial.to_numpy(int)
    plazas = estaciones.anclajes.to_numpy(int)
    assert (red.n, red.radio, stock.sum(), plazas.sum()) == (128, 300, FLOTA, 978)
    return cfg, red, demanda, wh, (stock, plazas)


@cache
def fijos():
    return datos_fijos()


def coste(viajes, ingresos, luz):
    partidas = tabla_costes(FLOTA, 128, viajes / (365 * FLOTA), ingresos, luz, **fijos())
    return partidas.loc[partidas.tipo == "anual", "eur"].sum()


def umbrales():
    """Mantener la mezcla de viajes y aumentar las partidas variables de T118."""
    base = leer("T118_resumen").iloc[0]
    costes = leer("T118_coste_sistema")
    luz = costes.loc[costes.partida == "Electricidad", "eur"].item()
    n, euros = base.viajes_anio, base.ingresos_anio_eur
    coste_base = coste(n, euros, luz)
    np.testing.assert_allclose(coste_base, base.anual_eur, atol=.01)
    margen = (euros - (coste(2 * n, 2 * euros, 2 * luz) - coste_base)) / n
    filas = []
    for plazo in (0, 20, 10):
        anualidad = base.inversion_eur / plazo if plazo else 0
        objetivo = (coste_base - euros + anualidad) / margen + n
        filas.append(dict(plazo=plazo, margen_eur=margen, atendidos=objetivo,
                          factor=objetivo / n, solicitudes=objetivo / n * entradas()[2].n * ANUAL))
    return pd.DataFrame(filas)


def ensayo(tarea):
    escenario, factor, semilla = tarea
    cfg, red, dem, wh, reparto = entradas()
    if factor > 1:
        # Evitar que 1,05 - 1 haga redondear 1 168,5 al entero distinto de T147.
        dem, wh = reforzar(dem, wh, round(factor - 1, 12), semilla)
    r = ejecutar(dem, wh, red, reparto, cfg, cfg["movilidad"]["rebalanceo_base_patinetes_dia"])
    f = servicio(r)
    tarifa = cfg["limpieza"]["tarifa"]
    minutos = (dem.t_d - dem.t_o) / 60
    precios = tarifa["desbloqueo_eur"] + minutos * tarifa["minuto_eur"]
    atendido = r.viajes.resultado.eq("atendido").to_numpy()
    ingresos = precios[atendido].sum() * ANUAL
    # T118 valora la energía necesaria para reponer toda la tracción consumida.
    kwh = wh[atendido].sum() / 1000 / ENERGIA["demanda"]["eta_cargador"]
    luz = kwh * ENERGIA["carga_red_anual"]["tarifa_eurostat_ia_eur_kwh"] * ANUAL
    n = f["n_atendido"] * ANUAL
    gastos = coste(n, ingresos, luz)
    return dict(escenario=escenario, factor=factor, semilla=semilla, **f,
                solicitudes_anio=dem.n * ANUAL, atendidos_anio=n, ingresos_eur=ingresos,
                gastos_eur=gastos, saldo_eur=ingresos - gastos)


def main():
    metas = umbrales()
    niveles = {"piloto": 1., "mas_5": 1.05, "doble": 2.}
    niveles.update({f"meta_{f.plazo}": f.factor for f in metas.itertuples()})
    niveles.update({f"x{k}": float(k) for k in (3.8, 3.9, 4, 4.1, 5, 6, 8, 10)})
    inicio = ENERGIA["estres"]["semilla"]
    tareas = [(nombre, factor, inicio + i) for nombre, factor in niveles.items()
              for i in range(1 if factor == 1 else REPLICAS)]
    with ProcessPoolExecutor(max_workers=8) as grupo:
        filas = []
        for fila in grupo.map(ensayo, tareas):
            filas.append(fila)
            if fila["semilla"] == inicio:
                print(fila["escenario"], fila["n_atendido"], round(fila["saldo_eur"]), flush=True)
    datos = pd.DataFrame(filas)
    ref = leer("T118_resumen").iloc[0]
    assert datos.iloc[0].n_atendido == 18861
    np.testing.assert_allclose(datos.iloc[0].saldo_eur, ref.saldo_anio_eur, rtol=0, atol=.01)
    prueba = leer("T147_demanda").query("red == 'base' and extra_pct == 5").set_index("semilla")
    cinco = datos.query("escenario == 'mas_5'").set_index("semilla")
    np.testing.assert_array_equal(cinco.n_atendido, prueba.loc[cinco.index, "n_atendido"])
    for nombre, tabla in (("umbrales", metas), ("demanda", datos)):
        tabla.to_csv(SALIDA / f"T155_{nombre}.csv", index=False, float_format="%.8f", lineterminator="\n")


if __name__ == "__main__":
    main()
