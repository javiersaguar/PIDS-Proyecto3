"""T121. Flota mínima exacta entre los dos tamaños del barrido de T34 que rodean el objetivo.

T34 barre la flota de 25 en 25: con 375 patinetes se queda por debajo del 95 % de los viajes
cubiertos y con 400 lo supera, así que el mínimo exacto está entre 376 y 400. Aquí se simulan
todos los tamaños de ese tramo, de uno en uno, con la misma red, los mismos anclajes, el mismo
reparto entre estaciones (proporcional al stock de diseño de T32) y el rebalanceo base.

No cambia la flota adoptada: la red, el consumo y la recarga siguen con los 400 de T34. El
resultado se da como referencia en un anexo de la memoria.

Uso: `python movilidad/flota_fina.py`.
"""

import pandas as pd

from comun.config import cargar_config
from comun.datos import cargar_viajes
from comun.figuras import guardar_figura, plt
from inventario import Demanda, Red, repartir_flota, simular
from redes import guardar, leer

SERVICIO_OBJETIVO = 95  # el mismo criterio que T32 y T34
PASO_T34 = 25


def preparar():
    catalogo = leer("T32_estaciones")
    red_id = catalogo["network_id"].iloc[0]
    radio = float(leer("T28_finalistas").query("network_id == @red_id")["radio_m"].iloc[0])
    red = Red.de_tabla(catalogo, radio)
    anclajes = catalogo["anclajes"].to_numpy(int)
    stock_diseno = catalogo["stock_diseno"].to_numpy(int)
    return red, anclajes, stock_diseno


def tramo_t34(reb):
    """Los dos tamaños del barrido de T34 que rodean el objetivo, con el rebalanceo base."""
    curva = leer("T34_curva_flota")
    base = curva.loc[curva["rebalanceo_max"].eq(reb)].set_index("flota")
    adoptada = int(base.index[base["pct_atendidos_cubiertos"].ge(SERVICIO_OBJETIVO)].min())
    return adoptada - PASO_T34, adoptada, base


def main():
    reb = cargar_config()["movilidad"]["rebalanceo_base_patinetes_dia"]
    desde, hasta, base34 = tramo_t34(reb)
    red, anclajes, stock_diseno = preparar()
    viajes = cargar_viajes()
    dem = Demanda.de_viajes(viajes, red)

    filas = []
    for flota in range(desde, hasta + 1):
        r = simular(dem, red, repartir_flota(stock_diseno, anclajes, flota), anclajes, reb)
        filas.append({k: v for k, v in r.resumen.items() if k != "desvio"})
    curva = pd.DataFrame(filas)
    curva["cumple"] = curva["pct_atendidos_cubiertos"].ge(SERVICIO_OBJETIVO)
    # Los extremos del tramo tienen que dar lo mismo que T34: mismo simulador y mismas reglas.
    for flota in (desde, hasta):
        assert int(curva.loc[curva["flota"].eq(flota), "n_atendido"].iloc[0]) == int(base34.at[flota, "n_atendido"])
    guardar(curva, "T121_flota_fina")

    minima = int(curva.loc[curva["cumple"], "flota"].min())
    # Desde qué tamaño cumplen todos los mayores del tramo (el servicio no tiene por qué subir
    # en cada patinete, porque el reparto entre estaciones se redondea).
    no_cumple = curva.loc[~curva["cumple"], "flota"]
    estable = int(no_cumple.max()) + 1

    # Cada semana por separado, con la mínima exacta y con la adoptada, como en T34.
    semana = (viajes["tsO"].dt.day - 1) // 7 + 1
    semanas = []
    for flota in sorted({minima, hasta}):
        for s in sorted(semana.unique()):
            d = Demanda.de_viajes(viajes.loc[semana.eq(s)].reset_index(drop=True), red)
            r = simular(d, red, repartir_flota(stock_diseno, anclajes, flota), anclajes, reb).resumen
            semanas.append({"flota": flota, "semana": int(s), **{k: v for k, v in r.items() if k != "desvio"}})
    semanas = pd.DataFrame(semanas)
    # Las semanas de la flota adoptada tienen que coincidir con las de T34.
    t34 = leer("T34_comparacion").query("flota == @hasta and periodo.str.startswith('semana')", engine="python")
    adoptada = semanas.loc[semanas["flota"].eq(hasta)]
    assert sorted(t34["n_atendido"].astype(int)) == sorted(adoptada["n_atendido"].astype(int))
    guardar(semanas, "T121_semanas")

    fig, ax = plt.subplots(figsize=(6.4, 2.8), layout="constrained")
    ax.plot(curva["flota"], curva["pct_atendidos_cubiertos"], color="#2a6f9b", lw=1.6, marker="o", ms=3)
    ax.axhline(SERVICIO_OBJETIVO, color="#c0392b", lw=.8, ls="--")
    ax.axvline(minima, color="#c0392b", lw=.8, ls=":")
    ax.set(xlabel="Patinetes en la flota", ylabel="Viajes cubiertos atendidos (%)",
           title=f"De {desde} a {hasta} patinetes, de uno en uno ({reb} recolocaciones por noche)")
    guardar_figura(fig, "movilidad", "T121_flota_fina")

    print(curva[["flota", "n_atendido", "pct_atendidos_cubiertos", "n_sin_patinete", "n_sin_anclaje"]].to_string(index=False))
    print(f"Mínima exacta: {minima}; cumplen todas desde {estable}")
    print(semanas[["flota", "semana", "pct_atendidos_cubiertos"]].to_string(index=False))


if __name__ == "__main__":
    main()
