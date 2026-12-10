"""T129. ¿Compensan los paneles si se vende a la red la energía que sobra?

T109 y T117 valoran la fotovoltaica de las estaciones conectadas solo por la electricidad que
dejan de comprar; la que vierten a la red no cuenta. Aquí se le da precio con tres
referencias publicadas del mercado italiano:

- Precio mínimo garantizado del GSE para 2026 en el Ritiro Dedicato (fotovoltaica hasta
  1 MW y hasta 1 500 000 kWh al año). Es lo mínimo que se cobra.
- Media de 2025 del PUN Index GME. Si al cabo del año la energía pagada a los precios zonales
  horarios vale más que con el mínimo, el GSE abona la diferencia al año siguiente. La
  fotovoltaica vende en las horas de sol, que suelen ser las más baratas, así que la media del
  año es una cota superior.
- Precio captado en 2025 (T140). Es el precio horario de la zona Centro-Sur del mercado del día
  antes (MGP), la de Roma, ponderado con la producción de cada hora de un panel sin sombra en la
  estación de Via del Colosseo. Es lo que pagaría de verdad el GSE, porque en el año supera el mínimo. Las
  estaciones conectadas venden casi toda su producción (el 94 % en la cota), así que el perfil del
  panel sirve como perfil del vertido.

Con cada precio se repite la elección de T109 en las 40 estaciones con sitio para paneles
(balance horario con sombras) y la cota de T117 en las 128 (un panel sin sombra; la energía
gastada con sol se valora a la tarifa y el resto de la producción al precio de venta). También
se da lo que ingresaría la estación solar de Via del Colosseo si estuviera conectada a la red.

Uso: `python estacion_recarga/venta_excedentes.py`.
"""

import argparse

import numpy as np
import pandas as pd
import yaml

import horas_baratas
import solar
from comun.config import ruta
from comun.figuras import guardar_figura, plt
from fuentes_solar_red import PV, RAIZ, estaciones, valida_pv
from solar_red_anual import reloj_demanda

TABLAS = RAIZ / "resultados/tablas/estacion_recarga"
# GSE, «Prezzi minimi garantiti 2026» (comunicado de ARERA de 29/01/2026): solar fotovoltaica.
PRECIO_MINIMO_EUR_MWH = 47.5
# GME, Relazione annuale 2025: media anual del PUN Index GME.
PUN_2025_EUR_MWH = 115.94
# Precios horarios de 2025 del GME que archiva T135 (horas_baratas.py). Roma está en la zona Centro-Sur.
ZONA = "CSUD"


def precios_horarios():
    """PUN Index GME y precio de la zona Centro-Sur de cada hora de 2025 (€/MWh), en reloj civil de Roma."""
    if not (horas_baratas.GME / "gme_mgp_anno2025.zip").is_file():
        horas_baratas.descargar((2025,))
    return pd.DataFrame({"pun": horas_baratas.precios(2025, "PUN"), "zona": horas_baratas.precios(2025, ZONA)})


def precio_captado(precios):
    """Precio de cada mes y del año ponderado con la producción horaria de un panel sin sombra.

    El año típico de PVWatts (etiquetado con 2021) se lleva a 2025 por mes, día y hora solar
    (UTC+1) y se pasa al reloj civil de 2025, el de la serie del GME. Los cambios de hora caen en
    días distintos en 2021 y 2025 (28 de marzo y 31 de octubre frente a 30 de marzo y 26 de
    octubre); cruzar por la hora civil de cada año desplazaría una hora el sol de esos siete días.
    Ninguno de los dos años tiene 29 de febrero.
    """
    try:
        pv = solar.pvwatts(1.0)[0].ac
    except FileNotFoundError:
        # Sin la consulta archivada, la misma serie de 1 kWp que publica T52.
        pv = solar.pvwatts_publicado()[0].ac
    pv = pv.clip(lower=0) / 1000
    fija = pv.index.tz_convert("Etc/GMT-1").tz_localize(None)
    civil_2025 = (fija + pd.DateOffset(years=2025 - fija.year[0])).tz_localize("Etc/GMT-1").tz_convert(
        "Europe/Rome").tz_localize(None)
    pv = pd.Series(pv.to_numpy(), index=civil_2025)
    clave = lambda t: t.month * 10000 + t.day * 100 + t.hour
    produccion = pv.groupby(clave(pv.index)).sum()
    # La hora repetida de octubre es de noche: solo cuentan las horas con sol.
    produccion = produccion[produccion > 0]
    cruce = precios.groupby(clave(precios.index)).mean().reindex(produccion.index)
    if cruce.isna().any().any():
        raise ValueError("Hay horas de sol sin precio.")
    mes = produccion.index // 10000
    filas = []
    for m in range(1, 13):
        k, en_mes = mes == m, precios.index.month == m
        filas.append(dict(mes=m, produccion_kwh_kwp=produccion[k].sum(),
                          zona_media_eur_mwh=precios.zona[en_mes].mean(), pun_media_eur_mwh=precios.pun[en_mes].mean(),
                          zona_captado_eur_mwh=np.average(cruce.zona[k], weights=produccion[k]),
                          pun_captado_eur_mwh=np.average(cruce.pun[k], weights=produccion[k])))
    filas.append(dict(mes=0, produccion_kwh_kwp=produccion.sum(),
                      zona_media_eur_mwh=precios.zona.mean(), pun_media_eur_mwh=precios.pun.mean(),
                      zona_captado_eur_mwh=np.average(cruce.zona, weights=produccion),
                      pun_captado_eur_mwh=np.average(cruce.pun, weights=produccion)))
    meses = pd.DataFrame(filas)
    horas = precios.groupby(precios.index.hour).mean().rename_axis("hora_local").add_suffix("_eur_mwh")
    horas["produccion_kwh_kwp"] = pv.groupby(pv.index.hour).sum()
    return meses, horas.reset_index()


def opciones_con_venta(opciones, precio):
    """Mejor opción de T109 por estación cuando el vertido se cobra a `precio` (€/MWh)."""
    o = opciones.assign(venta_eur=opciones.vertido_kwh * precio / 1000)
    o["saldo_venta_eur"] = o.saldo_eur + o.venta_eur
    # Como en T109: entre las opciones que se pagan, la de menor coste total, que es la de mayor
    # saldo; la opción sin paneles tiene saldo cero. A igualdad, menos módulos.
    o = o.sort_values(["station_id", "saldo_venta_eur", "modulos"], ascending=[True, False, True])
    return o.groupby("station_id", sort=False).head(1).set_index("station_id")


def precio_equilibrio(opciones):
    """Precio de venta (€/MWh) a partir del cual alguna opción con paneles se paga en cada estación."""
    o = opciones[opciones.modulos.gt(0) & opciones.vertido_kwh.gt(0)]
    p = 1000 * (o.coste_fv_anual_eur - o.ahorro_eur) / o.vertido_kwh
    return p.clip(lower=0).groupby(o.station_id).min()


def cota(tarifa, coste_anual, kw_modulo, precios):
    """Cota de T117 con venta: un panel sin sombra en cada una de las 128 estaciones.

    Necesita la serie de PVWatts de cada estación y la demanda horaria de T106. Si faltan en esta
    copia, reutiliza la producción y la demanda con sol de la última T129_cota publicada.
    """
    try:
        base = cota_base(kw_modulo)
    except FileNotFoundError as error:
        print(f"Cota con la producción ya publicada ({error}).")
        base = pd.read_csv(TABLAS / "T129_cota.csv", dtype={"station_id": str})[
            ["station_id", "produccion_kwh", "demanda_con_sol_kwh"]]
    filas = []
    for e in base.itertuples():
        propia = min(e.produccion_kwh, e.demanda_con_sol_kwh)
        vendible = e.produccion_kwh - propia
        fila = dict(station_id=e.station_id, produccion_kwh=e.produccion_kwh, demanda_con_sol_kwh=e.demanda_con_sol_kwh,
                    ahorro_max_eur=propia * tarifa, vendible_kwh=vendible,
                    precio_equilibrio_eur_mwh=max(0., 1000 * (coste_anual - propia * tarifa) / vendible))
        for nombre, precio in precios.items():
            beneficio = propia * tarifa + vendible * precio / 1000
            fila |= {f"beneficio_max_{nombre}_eur": beneficio, f"compensa_{nombre}": bool(beneficio >= coste_anual)}
        filas.append(fila)
    return pd.DataFrame(filas)


def cota_base(kw_modulo):
    """Producción de un panel sin sombra y demanda en horas de sol de cada estación."""
    red = estaciones()
    with np.load(ruta("viajes_limpios").parent / "T106_plana_carga_ac.npz", allow_pickle=False) as p:
        np.testing.assert_array_equal(p["station_id"], red.station_id)
        demanda = p["kwh_hora"]
    filas = []
    for i, e in enumerate(red.itertuples()):
        f = solar._marco_pvwatts(valida_pv(solar._leer(PV, e.station_id)))
        d = reloj_demanda(demanda[i], f.index)
        filas.append(dict(station_id=e.station_id, produccion_kwh=f.ac.sum() / 1000 * kw_modulo,
                          demanda_con_sol_kwh=float(d[f.ac.to_numpy() > 0].sum())))
    return pd.DataFrame(filas)


def colosseo(precios):
    """Ingreso anual por el excedente de la estación solar si tuviera conexión a la red (T58)."""
    t = pd.read_csv(TABLAS / "T58_resumen.csv").query("escenario == 'plana' and bateria == 'diseno'")
    return pd.DataFrame([{"produccion": r.produccion, "solar_kwh": r.solar_kwh, "vertido_kwh": r.vertido_kwh,
                          "vertido_pct": 100 * r.vertido_kwh / r.solar_kwh,
                          **{f"ingreso_{n}_eur": r.vertido_kwh * p / 1000 for n, p in precios.items()}}
                         for r in t.itertuples()])


def figura(equilibrio, cota_128, captado):
    fig, ax = plt.subplots(figsize=(7.2, 3.4), layout="constrained")
    for serie, color, etiqueta in ((np.sort(cota_128.precio_equilibrio_eur_mwh), "#9ecae1",
                                    "Cota con un panel sin sombra (128 estaciones)"),
                                   (np.sort(equilibrio), "#2171b5", "Balance horario por estación (40 con sitio)")):
        ax.plot(100 * (np.arange(len(serie)) + 1) / len(serie), serie, "o-", ms=3, lw=1.6, color=color, label=etiqueta)
    for precio, texto, x, ha, dy, va in ((PRECIO_MINIMO_EUR_MWH, "mínimo garantizado GSE 2026", 99, "right", -3, "top"),
                                         (captado, "precio con sol, Centro-Sur 2025", 1, "left", -3, "top"),
                                         (PUN_2025_EUR_MWH, "PUN medio 2025", 1, "left", 4, "bottom")):
        ax.axhline(precio, color="#555", ls="--", lw=.8)
        ax.text(x, precio + dy, f"{texto} ({precio:g} €/MWh)".replace(".", ","), fontsize=8, color="#333",
                ha=ha, va=va)
    ax.set(xlabel="Estaciones con precio de equilibrio menor o igual (%)", ylabel="Precio de venta de equilibrio (€/MWh)",
           xlim=(0, 101))
    ax.grid(alpha=.25, lw=.5)
    ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(0, .86))
    guardar_figura(fig, "estacion_recarga", "T129_venta_excedentes")


def main():
    energia = yaml.safe_load((RAIZ / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))
    tarifa = energia["carga_red_anual"]["tarifa_eurostat_ia_eur_kwh"]
    kw_modulo = solar.ajustes()["modulo"]["potencia_w"] / 1000
    opciones = pd.read_csv(TABLAS / "T109_opciones.csv", dtype={"station_id": str})
    t117 = pd.read_csv(TABLAS / "T117_resumen.csv").iloc[0]
    coste_anual = t117.coste_anual_panel_eur

    # Sin venta se reproduce la elección de T109.
    t109 = pd.read_csv(TABLAS / "T109_estaciones.csv", dtype={"station_id": str}).set_index("station_id")
    sin_venta = opciones_con_venta(opciones, 0.)
    assert (sin_venta.modulos.reindex(t109.index) == t109.modulos).all()

    meses, horas = precio_captado(precios_horarios())
    captado = round(float(meses.query("mes == 0").zona_captado_eur_mwh.iloc[0]), 2)
    precios_venta = {"minimo_gse": PRECIO_MINIMO_EUR_MWH, "captado_2025": captado, "pun_2025": PUN_2025_EUR_MWH}

    con_sitio = opciones.loc[opciones.modulos.gt(0), "station_id"].unique()
    equilibrio = precio_equilibrio(opciones)
    estaciones_t = pd.DataFrame({"precio_equilibrio_eur_mwh": equilibrio})
    resumen = []
    for nombre, precio in {"sin_venta": 0., **precios_venta}.items():
        m = opciones_con_venta(opciones, precio).loc[con_sitio]
        if nombre != "sin_venta":
            estaciones_t = estaciones_t.join(m[["modulos", "bateria_kwh", "vertido_kwh", "venta_eur", "saldo_venta_eur"]]
                                             .add_suffix(f"_{nombre}"))
        paneles = m.modulos.gt(0)
        resumen.append(dict(precio=nombre, eur_mwh=precio, estaciones_con_sitio=len(con_sitio),
                            estaciones_con_paneles=int(paneles.sum()), modulos=int(m.modulos.sum()),
                            con_bateria=int((paneles & m.bateria_kwh.gt(0)).sum()),
                            vendido_kwh=m.loc[paneles, "vertido_kwh"].sum(), venta_eur=m.loc[paneles, "venta_eur"].sum(),
                            saldo_eur=m.loc[paneles, "saldo_venta_eur"].sum()))
    resumen = pd.DataFrame(resumen)
    assert resumen.estaciones_con_paneles.iloc[0] == 0

    cota_128 = cota(tarifa, coste_anual, kw_modulo, precios_venta)
    t117_cota = pd.read_csv(TABLAS / "T117_cota_paneles.csv", dtype={"station_id": str})
    assert (cota_128.station_id == t117_cota.station_id).all()
    np.testing.assert_allclose(cota_128.demanda_con_sol_kwh, t117_cota.demanda_con_sol_kwh)
    for nombre in precios_venta:
        resumen.loc[resumen.precio.eq(nombre), "cota_compensan_de_128"] = int(cota_128[f"compensa_{nombre}"].sum())
    resumen["cota_compensan_de_128"] = resumen.cota_compensan_de_128.fillna(0).astype(int)

    sol = colosseo(precios_venta)
    precios = pd.DataFrame([
        dict(precio="minimo_gse", eur_mwh=PRECIO_MINIMO_EUR_MWH,
             fuente="GSE, Prezzi minimi garantiti 2026 (ARERA, 29/01/2026), solare fotovoltaica fino a 1.500.000 kWh"),
        dict(precio="captado_2025", eur_mwh=captado,
             fuente="GME, Esiti MGP 2025, precio horario de la zona Centro-Sur ponderado con la producción de un panel en Roma"),
        dict(precio="pun_2025", eur_mwh=PUN_2025_EUR_MWH, fuente="GME, Relazione annuale 2025, PUN Index GME medio"),
        dict(precio="tarifa_compra", eur_mwh=1000 * tarifa, fuente="Tarifa de compra de T105 (Eurostat)"),
    ])
    for nombre, tabla in dict(T129_precios=precios, T129_resumen=resumen, T129_cota=cota_128,
                              T129_colosseo=sol, T140_precio_sol=meses, T140_precio_hora=horas).items():
        tabla.to_csv(TABLAS / f"{nombre}.csv", index=False, lineterminator="\n", float_format="%.8f")
    estaciones_t.reset_index().to_csv(TABLAS / "T129_estaciones.csv", index=False, lineterminator="\n",
                                      float_format="%.8f")
    figura(equilibrio, cota_128, captado)
    print(resumen.round(2).T.to_string())
    print(equilibrio.describe().round(1).to_string())
    print(cota_128.precio_equilibrio_eur_mwh.describe().round(1).to_string())
    print(sol.round(2).T.to_string())
    print(meses.round(1).to_string(index=False))


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    main()
