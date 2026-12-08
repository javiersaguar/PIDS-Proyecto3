"""T117. ¿Compensaría un panel en alguna estación si la marquesina cupiera en todas?

Cota superior del ahorro de un panel sin batería en cada una de las 128 estaciones: se supone que
toda la energía que pide la estación en las horas con sol (producción sin sombra mayor que cero)
pasa a ser gratis. Si ni así el ahorro paga el coste anual del panel (amortización y O&M de T59),
no compensa en ninguna, quepa o no la marquesina. Con baterías el coste anual es mucho mayor.

Además, años para recuperar la inversión del panel en la mejor opción estudiada en T109 (el
ahorro neto es el ahorro menos su O&M) y en la cota de la mejor estación.
"""

import argparse

import numpy as np
import pandas as pd
import yaml

import solar
from comun.config import ruta
from fuentes_solar_red import PV, RAIZ, estaciones, valida_pv
from solar_red_anual import reloj_demanda

TABLAS = RAIZ / "resultados/tablas/estacion_recarga"
MODULO, OM = "Módulos FV (sistema instalado)", "O&M FV"


def evaluar():
    energia = yaml.safe_load((RAIZ / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))
    tarifa = energia["carga_red_anual"]["tarifa_eurostat_ia_eur_kwh"]
    partidas = pd.read_csv(TABLAS / "T59_partidas.csv").set_index("partida")
    inversion, vida = partidas.at[MODULO, "eur"], partidas.at[MODULO, "vida_anios"]
    om = partidas.at[OM, "eur_anio"]
    coste_anual = partidas.loc[[MODULO, OM], "eur_anio"].sum()

    red = estaciones()
    with np.load(ruta("viajes_limpios").parent / "T106_plana_carga_ac.npz", allow_pickle=False) as p:
        np.testing.assert_array_equal(p["station_id"], red.station_id)
        demanda = p["kwh_hora"]
    filas = []
    for i, e in enumerate(red.itertuples()):
        f = solar._marco_pvwatts(valida_pv(solar._leer(PV, e.station_id)))
        d = reloj_demanda(demanda[i], f.index)
        con_sol = float(d[f.ac.to_numpy() > 0].sum())
        filas.append(dict(station_id=e.station_id, demanda_kwh=float(d.sum()), demanda_con_sol_kwh=con_sol,
                          ahorro_max_eur=con_sol * tarifa, coste_anual_panel_eur=coste_anual,
                          compensa=bool(con_sol * tarifa >= coste_anual)))
    cota = pd.DataFrame(filas)

    mejor = pd.read_csv(TABLAS / "T109_mejor_fv.csv").iloc[0]
    assert mejor.modulos == 1 and mejor.bateria_kwh == 0
    np.testing.assert_allclose(mejor.coste_fv_anual_eur, coste_anual)
    neto = lambda ahorro: ahorro - om
    resumen = pd.DataFrame([dict(
        estaciones=len(cota), compensan=int(cota.compensa.sum()), tarifa_eur_kwh=tarifa,
        inversion_panel_eur=inversion, vida_anios=vida, om_eur_anio=om, coste_anual_panel_eur=coste_anual,
        cota_ahorro_max_eur=cota.ahorro_max_eur.max(),
        cota_amortizacion_anios=inversion / neto(cota.ahorro_max_eur.max()),
        mejor_station_id=mejor.station_id, mejor_ahorro_eur=mejor.ahorro_eur,
        mejor_amortizacion_anios=inversion / neto(mejor.ahorro_eur),
        mejor_tarifa_equilibrio_eur_kwh=mejor.tarifa_equilibrio_eur_kwh,
    )])
    for nombre, tabla in dict(T117_cota_paneles=cota, T117_resumen=resumen).items():
        tabla.to_csv(TABLAS / f"{nombre}.csv", index=False, lineterminator="\n", float_format="%.8f")
    print(resumen.T)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    evaluar()
