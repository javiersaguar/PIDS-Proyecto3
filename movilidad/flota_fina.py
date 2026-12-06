"""T121. Flota mínima exacta entre los dos tamaños del barrido de T34 que rodean el objetivo.

T34 barre la flota de 25 en 25: con 375 patinetes se queda por debajo del 95 % de los viajes
cubiertos y con 400 lo supera, así que el mínimo exacto está entre 376 y 400. Aquí se simulan
todos los tamaños de ese tramo, de uno en uno, con la misma red, los mismos anclajes, el mismo
reparto entre estaciones (proporcional al stock de diseño de T32) y el rebalanceo base.

Además, cada semana de febrero se simula por separado, como en T34, de uno en uno desde 375
hasta el máximo de servicio de T34, para dar la menor flota con la que las cuatro semanas
llegan al objetivo.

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

    # Cada semana por separado, como en T34, de uno en uno hasta el máximo de servicio de T34:
    # la menor flota con la que las cuatro semanas llegan al objetivo.
    tope = int(base34["pct_atendidos_cubiertos"].idxmax())
    semana = (viajes["tsO"].dt.day - 1) // 7 + 1
    dem_sem = {int(s): Demanda.de_viajes(viajes.loc[semana.eq(s)].reset_index(drop=True), red)
               for s in sorted(semana.unique())}
    semanas = []
    for flota in range(desde, tope + 1):
        stock = repartir_flota(stock_diseno, anclajes, flota)
        for s, d in dem_sem.items():
            r = simular(d, red, stock, anclajes, reb).resumen
            semanas.append({"flota": flota, "semana": s, **{k: v for k, v in r.items() if k != "desvio"}})
    semanas = pd.DataFrame(semanas)
    # Las semanas de la flota adoptada tienen que coincidir con las de T34.
    t34 = leer("T34_comparacion").query("flota == @hasta and periodo.str.startswith('semana')", engine="python")
    adoptada = semanas.loc[semanas["flota"].eq(hasta)]
    assert sorted(t34["n_atendido"].astype(int)) == sorted(adoptada["n_atendido"].astype(int))
    guardar(semanas, "T121_semanas")

    peor = semanas.groupby("flota")["pct_atendidos_cubiertos"].min()
    todas = peor.ge(SERVICIO_OBJETIVO)
    minima_semanas = int(todas.idxmax()) if todas.any() else None
    # La del mes completo de esa flota, para compararla con la adoptada.
    if minima_semanas is not None:
        r = simular(dem, red, repartir_flota(stock_diseno, anclajes, minima_semanas), anclajes, reb).resumen
        guardar(pd.DataFrame([{k: v for k, v in r.items() if k != "desvio"}]), "T121_mes_semanas")

    fig, axes = plt.subplots(1, 2, figsize=(11.4, 3.2), layout="constrained")
    ax = axes[0]
    ax.plot(curva["flota"], curva["pct_atendidos_cubiertos"], color="#2a6f9b", lw=1.6, marker="o", ms=3)
    ax.axhline(SERVICIO_OBJETIVO, color="#c0392b", lw=.8, ls="--")
    ax.axvline(minima, color="#c0392b", lw=.8, ls=":")
    ax.set(xlabel="Patinetes en la flota", ylabel="Viajes cubiertos atendidos (%)",
           title=f"Mes completo, de {desde} a {hasta} patinetes")
    ax = axes[1]
    colores = {1: "#9aa9b3", 2: "#226c5b", 3: "#eb6834", 4: "#1d3b53"}
    for s, g in semanas.groupby("semana"):
        ax.plot(g["flota"], g["pct_atendidos_cubiertos"], lw=1.4, color=colores.get(s, "#444"), label=f"Semana {s}")
    ax.axhline(SERVICIO_OBJETIVO, color="#c0392b", lw=.8, ls="--")
    if minima_semanas is not None:
        ax.axvline(minima_semanas, color="#c0392b", lw=.8, ls=":")
    ax.axvline(hasta, color="#555", lw=.8, ls="-.")
    ax.set(xlabel="Patinetes en la flota", ylabel="Viajes cubiertos atendidos (%)",
           title=f"Cada semana, de {desde} a {tope} patinetes")
    ax.legend(fontsize=8, loc="lower right")
    guardar_figura(fig, "movilidad", "T121_flota_fina")

    print(curva[["flota", "n_atendido", "pct_atendidos_cubiertos", "n_sin_patinete", "n_sin_anclaje"]].to_string(index=False))
    print(f"Mínima exacta: {minima}; cumplen todas desde {estable}")
    print(peor.loc[hasta - 2:].to_string())
    print(f"Menor flota con las cuatro semanas en el objetivo: {minima_semanas}")
    ancho = semanas.pivot(index="flota", columns="semana", values="pct_atendidos_cubiertos")
    print(ancho.loc[hasta:].round(2).to_string())


if __name__ == "__main__":
    main()
