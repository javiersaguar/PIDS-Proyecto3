"""T152. ¿Y si la energía que sobra se comparte en una comunidad energética?

T129 vende el vertido de las estaciones conectadas al precio del mercado. En Italia, una comunidad
de energía renovable (CER) cobra además, durante 20 años, una tarifa premio por la energía que sus
miembros producen y gastan en la misma hora dentro de la misma cabina primaria, y una
valorización fijada por ARERA. Aquí se suma todo eso al precio captado de T129 y se repite la
elección de T109 en las 40 estaciones con sitio para paneles.

Es una cota alta:
- toda la energía vertida se comparte, es decir, otros miembros de la comunidad la gastan a la
  misma hora;
- la comunidad cobra todo el premio, aunque la parte que pasa del 55 % debe ir a consumidores
  que no son empresas o a fines sociales;
- no se cuentan las pérdidas de red de la valorización ni el suplemento de las regiones del
  centro y el norte, que es de unos pocos €/MWh.

Fuentes:
- Tarifa premio de las plantas de hasta 200 kW, 80 + max(0; 180 − Pz) €/MWh y como mucho 120,
  con Pz el precio zonal de cada hora (Assolombarda, actualización de julio de 2025, y Regione
  Emilia-Romagna).
- Valorización, la tarifa de transmisión en baja tensión, 10,57 €/MWh, más el máximo de la
  componente variable de distribución BTAU, 0,65 €/MWh, valores de 2024 (GSE, «Corrispettivi e
  tariffa»).

Uso, después de venta_excedentes.py y desde la raíz:

    $env:PYTHONPATH = ".;movilidad;estacion_recarga"
    python estacion_recarga/venta_comunidad.py
"""

import argparse

import numpy as np
import pandas as pd

import venta_excedentes as ve

TABLAS = ve.TABLAS
# Tarifa premio de las plantas de hasta 200 kW (€/MWh).
TIP_FIJA, TIP_REFERENCIA, TIP_MAXIMA = 80., 180., 120.
# Valorización de ARERA de 2024, transmisión en baja tensión más la componente BTAU máxima (€/MWh).
VALORIZACION_EUR_MWH = 10.57 + 0.65


def tarifa_premio(pz):
    """Tarifa premio de cada hora (€/MWh) con el precio zonal `pz` de esa hora."""
    return np.minimum(TIP_FIJA + np.maximum(0., TIP_REFERENCIA - pz), TIP_MAXIMA)


def main():
    precios = ve.precios_horarios()
    tip = tarifa_premio(precios.zona)
    # Media de la tarifa premio ponderada con la producción de cada hora, igual que el precio captado.
    meses, _ = ve.precio_captado(pd.DataFrame({"pun": tip, "zona": tip}, index=precios.index))
    tip_media = float(meses.query("mes == 0").zona_captado_eur_mwh.iloc[0])

    t129 = pd.read_csv(TABLAS / "T129_precios.csv").set_index("precio").eur_mwh
    venta = float(t129["captado_2025"])
    precios_t = {"solo_venta": venta, "comunidad": venta + tip_media + VALORIZACION_EUR_MWH}

    opciones = pd.read_csv(TABLAS / "T109_opciones.csv", dtype={"station_id": str})
    con_sitio = opciones.loc[opciones.modulos.gt(0), "station_id"].unique()
    resumen, estaciones = [], {}
    for nombre, precio in precios_t.items():
        m = ve.opciones_con_venta(opciones, precio).loc[con_sitio]
        paneles = m.modulos.gt(0)
        resumen.append(dict(caso=nombre, venta_eur_mwh=venta,
                            premio_eur_mwh=tip_media if nombre == "comunidad" else 0.,
                            valorizacion_eur_mwh=VALORIZACION_EUR_MWH if nombre == "comunidad" else 0.,
                            eur_mwh=precio, estaciones_con_sitio=len(con_sitio),
                            estaciones_con_paneles=int(paneles.sum()), modulos=int(m.modulos.sum()),
                            con_bateria=int((paneles & m.bateria_kwh.gt(0)).sum()),
                            vertido_kwh=m.loc[paneles, "vertido_kwh"].sum(),
                            ingreso_vertido_eur=m.loc[paneles, "venta_eur"].sum(),
                            saldo_eur=m.loc[paneles, "saldo_venta_eur"].sum()))
        estaciones[nombre] = m[["modulos", "bateria_kwh", "vertido_kwh", "saldo_venta_eur"]].add_suffix(f"_{nombre}")
    resumen = pd.DataFrame(resumen)

    # Con el precio de T129 se reproduce su elección.
    r129 = pd.read_csv(TABLAS / "T129_resumen.csv").set_index("precio").loc["captado_2025"]
    base = resumen.set_index("caso").loc["solo_venta"]
    assert base.modulos == r129.modulos and base.estaciones_con_paneles == r129.estaciones_con_paneles
    np.testing.assert_allclose(base.saldo_eur, r129.saldo_eur)

    resumen.to_csv(TABLAS / "T152_comunidad.csv", index=False, lineterminator="\n", float_format="%.8f")
    pd.concat(estaciones.values(), axis=1).rename_axis("station_id").reset_index().to_csv(
        TABLAS / "T152_estaciones.csv", index=False, lineterminator="\n", float_format="%.8f")
    print(resumen.round(2).T.to_string())


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    main()
