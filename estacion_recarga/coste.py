"""Inversión y operación del diseño de T55 (T59).

La electricidad que no se compra a la red es la demanda menos la importación.
El excedente vertido no se valora: no hay una tarifa de vertido citada.
La batería entra como un rango publicado, no como la ficha de BeePlanet.
"""

import pandas as pd

from demanda import TABLAS, cargar_ajustes, guardar


def valorar(demanda_kwh, importacion_kwh, kwp, bateria_kwh, meses=1):
    c = cargar_ajustes()["coste"]
    evitada = float(demanda_kwh) - float(importacion_kwh)
    precio = float(c["electricidad_eur_por_kwh"])
    opex = float(c["opex_eur_por_kwp_ano"]) * float(kwp) * meses / 12
    pv = float(c["pv_eur_por_wp"]) * float(kwp) * 1000
    bajo = float(c["bateria_eur_por_kwh_min"]) * float(bateria_kwh)
    alto = float(c["bateria_eur_por_kwh_max"]) * float(bateria_kwh)
    ahorro = evitada * precio - opex
    return {
        "demanda_kwh": float(demanda_kwh), "importacion_kwh": float(importacion_kwh),
        "evitada_kwh": evitada, "ahorro_eur": ahorro, "opex_eur": opex,
        "inversion_pv_eur": pv, "inversion_bateria_baja_eur": bajo, "inversion_bateria_alta_eur": alto,
        "inversion_baja_eur": pv + bajo, "inversion_alta_eur": pv + alto,
        "co2_evitado_kg": evitada * float(c["co2_g_por_kwh"]) / 1000,
        "kwp": float(kwp), "bateria_kwh": float(bateria_kwh),
    }


def escribir():
    ficha = pd.read_csv(TABLAS / "T55_ficha.csv").iloc[0]
    anual = pd.read_csv(TABLAS / "T58_anual.csv").iloc[0]
    barrido = pd.read_csv(TABLAS / "T55_barrido.csv")
    sin = barrido[(barrido.modulos == ficha.modulos) & (barrido.bateria_nominal_kwh == 0)
                  & (barrido.clima == "referencia")].iloc[0]
    febrero_dem = float(pd.read_csv(TABLAS / "T54_resumen.csv").iloc[0].demanda_kwh)
    filas = []
    casos = [
        ("febrero_diseno", febrero_dem, float(ficha.importacion_kwh), ficha.bateria_nominal_kwh, 1),
        ("febrero_sin_bateria", febrero_dem, float(sin.importacion_kwh), 0, 1),
        ("ano_repetido", float(anual.demanda_kwh), float(anual.importacion_kwh), ficha.bateria_nominal_kwh, 12),
    ]
    for nombre, dem, imp, bat, meses in casos:
        fila = valorar(dem, imp, ficha.kwp, bat, meses)
        fila["caso"] = nombre
        if fila["ahorro_eur"] > 0:
            fila["anios_baja"] = fila["inversion_baja_eur"] / fila["ahorro_eur"] / (12 if meses == 1 else 1)
            fila["anios_alta"] = fila["inversion_alta_eur"] / fila["ahorro_eur"] / (12 if meses == 1 else 1)
        else:
            fila["anios_baja"] = None
            fila["anios_alta"] = None
        filas.append(fila)
    tabla = pd.DataFrame(filas)
    guardar(tabla, "T59_coste.csv")
    return tabla
