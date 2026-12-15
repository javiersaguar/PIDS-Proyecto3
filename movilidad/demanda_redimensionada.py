"""T156. ¿Con cuánta demanda se paga la red si se redimensiona para no perder servicio?

Desde la raíz, con PYTHONPATH=.;movilidad, ejecutar python movilidad/demanda_redimensionada.py.

T155 multiplica la demanda con la red adoptada tal cual y el servicio cae. Aquí se mantienen
las 128 estaciones, sus sitios y un cargador por estación, y para cada nivel de demanda se
redimensiona el resto:
- anclajes y reparto inicial, con la regla del diseño (cuantil 0,9 de los días con rebalanceo
  perfecto) aplicada a la demanda aumentada;
- rebalanceo nocturno, con tres capacidades en proporción a la flota: la mitad de la del
  diseño, la del diseño (100 patinetes por noche por cada 400) y el doble;
- flota, la menor de 10 en 10 que atiende el 95 % de los viajes cubiertos.

La demanda aumentada se obtiene como en T147 y T155, copiando viajes de febrero y sorteando su
salida dentro de la misma hora. Se dimensiona con una réplica y el servicio y las cuentas se
miden en otras cuatro, para no ajustar el diseño a los mismos viajes con los que se evalúa.

Las cuentas siguen T118 y T155. Las furgonetas y sus operarios crecen o bajan en proporción a la
capacidad de rebalanceo, como en T128. Los anclajes no tienen precio propio en las partidas
publicadas (el ITDP da el precio por estación), así que como sensibilidad se calcula también la
inversión con el precio de cada estación en proporción a sus anclajes. Hay tres juegos de
cuentas, todos con las estaciones con anclajes: los costes publicados de T118 con la tarifa del
piloto, los de T127 con el patinete de tres años y la app de plataforma con la misma tarifa, y
estos últimos con la tarifa de Lime en Roma (T127), suponiendo como allí la misma demanda.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import cache

import numpy as np
import pandas as pd

from alternativa_anclajes import (CUANTILES, ENERGIA, SALIDA, UMBRAL, Carga, cargar_criterios,
                                  red_y_demanda, reforzar, servicio, simular)
from comun.figuras import guardar_figura, plt
from coste_sistema import (AGENTES_POR_VIAJE, FURGONETA_EUR_MES, MARKETING, PASARELA, PATINETES_POR_FURGONETA,
                           SALARIO_CAMPO_EUR, datos_fijos, tabla_costes)
from costes import usd_por_eur
from inventario import dimensionar, referencia, repartir_flota
from redes import leer
from rentabilidad import TARIFA_ROMA, VIDA_RECORTE, joyride_eur_anio

ANUAL = 365 / 28
FACTORES = (1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8, 10)
# Patinetes que se pueden mover cada noche por patinete de la flota. El diseño mueve 100 con 400.
REBALANCEO = {"mitad": 1 / 8, "diseno": 1 / 4, "doble": 1 / 2}
PASO = 10
SEMILLA = ENERGIA["estres"]["semilla"]
PRUEBAS = tuple(SEMILLA + i for i in range(1, 5))
# Juegos de costes e ingresos. Los recortes son los de T127 (patinete de tres años y app de
# plataforma); el tercero les suma la tarifa que cobra Lime en Roma, también de T127.
COSTES = ("publicado", "recortes", "roma")


@cache
def entradas():
    cfg, _, red, demanda, wh = red_y_demanda()
    return cfg, red, demanda, wh


@cache
def demanda(factor, semilla):
    _, _, dem, wh = entradas()
    if factor == 1:
        return dem, wh
    # Mismo redondeo que T155 para que 1,05 − 1 no cambie el número de viajes copiados.
    return reforzar(dem, wh, round(factor - 1, 12), semilla)


@cache
def fijos():
    return datos_fijos()


@cache
def cambio_app():
    cambios = usd_por_eur()
    return cambios[max(cambios)]


def simular_red(factor, semilla, plan, flota, ratio):
    cfg, red, _, _ = entradas()
    dem, wh = demanda(factor, semilla)
    stock_diseno, plazas = plan
    stock = repartir_flota(stock_diseno, plazas, flota)
    pat = cfg["patinete"]
    carga = Carga(wh, pat["bateria_wh"], pat["tiempo_recarga_h"],
                  cargar_criterios()["diseno"]["reserva_bateria_pct"],
                  politica="compartidos", cargadores=(1,) * red.n)
    r = simular(dem, red, stock.copy(), plazas.copy(), round(ratio * flota), carga=carga)
    assert np.array_equal(dem.trip_id, r.viajes.trip_id)
    return r, dem, wh


def equipo_reparto(flota, vpd):
    """Furgonetas y sus operarios de T118, que son los que rebalancean."""
    furgonetas = flota / PATINETES_POR_FURGONETA
    return furgonetas * 12 * FURGONETA_EUR_MES + furgonetas * (1 + AGENTES_POR_VIAJE * max(vpd - 1, 0)) * SALARIO_CAMPO_EUR


def cuentas(r, dem, wh, flota, ratio, anclajes):
    cfg = entradas()[0]
    atendido = r.viajes.resultado.eq("atendido").to_numpy()
    minutos = (dem.t_d - dem.t_o)[atendido].sum() / 60
    cobro = {nombre: (t["desbloqueo_eur"] * atendido.sum() + t["minuto_eur"] * minutos) * ANUAL
             for nombre, t in (("piloto", cfg["limpieza"]["tarifa"]), ("roma", TARIFA_ROMA))}
    ingresos = cobro["piloto"]
    # Como T118 y T155, la luz repone toda la tracción de los viajes atendidos.
    kwh = wh[atendido].sum() / 1000 / ENERGIA["demanda"]["eta_cargador"]
    luz = kwh * ENERGIA["carga_red_anual"]["tarifa_eurostat_ia_eur_kwh"] * ANUAL
    viajes = atendido.sum() * ANUAL
    vpd = viajes / (365 * flota)
    datos = dict(atendidos_anio=viajes, viajes_patinete_dia=vpd, ingresos_eur=ingresos,
                 ingresos_roma_eur=cobro["roma"], luz_eur=luz)
    # Más o menos rebalanceo que el diseño cambia las furgonetas y sus operarios en proporción.
    reparto = equipo_reparto(flota, vpd) * (ratio / REBALANCEO["diseno"] - 1)
    for caso in COSTES:
        ingresos = cobro["roma" if caso == "roma" else "piloto"]
        extra = {} if caso == "publicado" else dict(
            vida_anios=VIDA_RECORTE,
            plataforma=("Plataforma de la app (Joyride)", joyride_eur_anio(flota, cambio_app()), "Joyride (2026)"))
        t = tabla_costes(flota, 128, vpd, ingresos, luz, **fijos(), **extra)
        anual = t.loc[t.tipo.eq("anual"), "eur"].sum() + reparto
        inversion = t.loc[t.tipo.eq("inversion"), "eur"].sum()
        estaciones = t.loc[t.partida.eq("Estaciones con anclajes"), "eur"].item()
        # Ingreso que iguala los gastos, como en T127: marketing y cobro crecen con los ingresos.
        equilibrio = (anual - (MARKETING + PASARELA) * ingresos) / (1 - MARKETING - PASARELA)
        datos |= {f"gastos_{caso}_eur": anual, f"saldo_{caso}_eur": ingresos - anual,
                  f"tarifa_equilibrio_{caso}": equilibrio / ingresos,
                  f"inversion_{caso}_eur": inversion,
                  # Sensibilidad: cada estación cuesta en proporción a sus anclajes frente al diseño.
                  f"inversion_prop_{caso}_eur": inversion + estaciones * (anclajes / 978 - 1)}
    datos["reparto_extra_eur"] = reparto
    return datos


def medir(factor, semilla, plan, flota, ratio):
    r, dem, wh = simular_red(factor, semilla, plan, flota, ratio)
    return dict(**servicio(r), **cuentas(r, dem, wh, flota, ratio, int(plan[1].sum())))


def disenar(tarea):
    factor, nombre = tarea
    ratio = REBALANCEO[nombre]
    red = entradas()[1]
    plan = dimensionar(referencia(demanda(factor, SEMILLA)[0], red.n), CUANTILES["base"])
    pruebas = (SEMILLA,) if factor == 1 else PRUEBAS
    # El servicio sube con la flota hasta que los anclajes se llenan y no queda sitio para devolver
    # patinetes; después baja. Por eso la búsqueda sube desde la mitad del stock de diseño en
    # pasos del 8 % hasta el primer valor que llega al objetivo y luego afina por bisección entre
    # ese valor y el anterior. Nunca pasa del 85 % de los anclajes.
    techo = int(0.85 * plan[1].sum()) // PASO
    intentos = 0

    def cumple(pasos):
        nonlocal intentos
        intentos += 1
        r, _, _ = simular_red(factor, SEMILLA, plan, pasos * PASO, ratio)
        return r.resumen["pct_atendidos_cubiertos"] >= UMBRAL

    bajo, alto = 0, max(1, round(0.5 * plan[0].sum() / PASO))
    while not cumple(alto):
        bajo, alto = alto, int(np.ceil(1.08 * alto))
        if alto > techo:
            print(factor, nombre, "sin flota que llegue al objetivo", flush=True)
            return [dict(factor=factor, rebalanceo=nombre, ratio=ratio, viable=False, intentos=intentos)]
    while alto - bajo > 1:
        medio = (bajo + alto) // 2
        bajo, alto = (bajo, medio) if cumple(medio) else (medio, alto)
    flota = alto * PASO
    # En las réplicas de prueba la media tiene que llegar al objetivo; si no, se suma flota.
    while True:
        filas = [dict(semilla=s, **medir(factor, s, plan, flota, ratio)) for s in pruebas]
        intentos += len(pruebas)
        if np.mean([f["pct_atendidos_cubiertos"] for f in filas]) >= UMBRAL or flota + PASO > techo * PASO:
            break
        flota += PASO
    comun = dict(factor=factor, rebalanceo=nombre, ratio=ratio, viable=True, intentos=intentos,
                 flota_diseno=flota, anclajes_diseno=int(plan[1].sum()), stock_diseno=int(plan[0].sum()),
                 limite_noche=round(ratio * flota))
    print(factor, nombre, flota, int(plan[1].sum()), round(np.mean([f["saldo_publicado_eur"] for f in filas])),
          flush=True)
    return [comun | f for f in filas]


def mejores(ensayos):
    """Para cada nivel y juego de costes, el rebalanceo con mayor saldo medio."""
    medias = ensayos.groupby(["factor", "rebalanceo"]).mean(numeric_only=True).reset_index()
    extremos = ensayos.groupby(["factor", "rebalanceo"]).agg(
        **{f"{q}_{c}": (f"saldo_{c}_eur", q) for q in ("min", "max") for c in COSTES},
        servicio_min=("pct_atendidos_cubiertos", "min")).reset_index()
    medias = medias.merge(extremos, on=["factor", "rebalanceo"])
    filas = []
    for caso in COSTES:
        g = medias.loc[medias.groupby("factor")[f"saldo_{caso}_eur"].idxmax()]
        filas.append(g.assign(costes=caso))
    return pd.concat(filas, ignore_index=True)


def umbral(x, y, meta):
    """Primer factor en que `y` alcanza `meta`, interpolando entre los niveles probados."""
    y = np.asarray(y) - meta
    i = np.flatnonzero(y >= 0)
    if not len(i) or i[0] == 0:
        return np.nan
    j = i[0]
    return x[j - 1] + (x[j] - x[j - 1]) * (-y[j - 1]) / (y[j] - y[j - 1])


def umbrales(mejor):
    filas = []
    for caso in COSTES:
        g = mejor.query("costes == @caso").sort_values("factor")
        x = g.factor.to_numpy()
        saldo = g[f"saldo_{caso}_eur"].to_numpy()
        for meta, inversion in (("equilibrio", None), ("veinte_anios", "inversion"), ("veinte_anios_prop", "inversion_prop")):
            y = saldo if inversion is None else saldo - g[f"{inversion}_{caso}_eur"].to_numpy() / 20
            filas.append(dict(costes=caso, meta=meta, factor=umbral(x, y, 0)))
    return pd.DataFrame(filas)


def figura(mejor, fija, ensayos):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.8), layout="constrained")
    medias = fija.groupby("factor").agg(saldo=("saldo_eur", "mean"), servicio=("pct_atendidos_cubiertos", "mean"))
    medias = medias[medias.index <= max(FACTORES)]
    a.plot(medias.index, medias.saldo / 1e3, "o--", color="#8c8c8c", ms=4, lw=1.4,
           label="Red sin cambios, publicado")
    for caso, tono, nombre in (("publicado", "#b13e28", "Red al 95 %, publicado"),
                               ("recortes", "#d99a12", "Red al 95 %, recortes"),
                               ("roma", "#2f7a45", "Red al 95 %, recortes y tarifa de Roma")):
        g = mejor.query("costes == @caso").sort_values("factor")
        a.plot(g.factor, g[f"saldo_{caso}_eur"] / 1e3, "o-", color=tono, ms=4, lw=1.8, label=nombre)
    a.axhline(0, color="#555", lw=.8)
    a.set(xlabel="Demanda (veces la de febrero de 2021)", ylabel="Saldo anual (miles de €)",
          title=f"Saldo con el {UMBRAL:g} % de servicio")
    a.legend(fontsize=7.5, loc="upper left")
    # Uso de cada patinete. Abt y Krauss (2025) solo encuentran negocio viable con unos 3,7 viajes
    # por patinete y día (anexo de rentabilidad).
    uso_fija = fija.groupby("factor").atendidos_anio.mean() / (365 * 400)
    uso_fija = uso_fija[uso_fija.index <= max(FACTORES)]
    b.plot(uso_fija.index, uso_fija, "o--", color="#8c8c8c", ms=4, lw=1.4, label="Red adoptada sin cambios")
    g = mejor.query("costes == 'publicado'").sort_values("factor")
    b.plot(g.factor, g.viajes_patinete_dia, "o-", color="#b13e28", ms=4, lw=1.8,
           label=f"Redimensionada al {UMBRAL:g} %")
    b.axhline(3.7, color="#2f7a45", lw=1, ls=":")
    b.text(max(FACTORES), 3.6, "3,7 viajes, negocio viable según Abt y Krauss", fontsize=8, color="#2f7a45",
           ha="right", va="top")
    b.set(xlabel="Demanda (veces la de febrero de 2021)", ylabel="Viajes por patinete y día",
          title="Uso de cada patinete")
    b.legend(fontsize=8, loc="upper left")
    for ax in (a, b):
        ax.grid(alpha=.25, lw=.5)
    guardar_figura(fig, "movilidad", "T156_demanda_redimensionada")


def main():
    tareas = [(f, n) for f in FACTORES for n in REBALANCEO]
    with ProcessPoolExecutor(max_workers=8) as grupo:
        filas = [fila for lote in grupo.map(disenar, tareas) for fila in lote]
    ensayos = pd.DataFrame(filas)
    print(ensayos.query("not viable")[["factor", "rebalanceo"]].to_string())
    # Con la demanda de febrero la regla de dimensionado da los anclajes del diseño, y con su flota
    # y su rebalanceo se recuperan los viajes del diseño y el saldo de T118. La búsqueda de 10 en 10
    # da una flota algo menor, entre el mínimo exacto (376) y los 400 adoptados.
    red = entradas()[1]
    plan = dimensionar(referencia(demanda(1, SEMILLA)[0], red.n), CUANTILES["base"])
    assert plan[1].sum() == 978
    control = medir(1, SEMILLA, plan, 400, REBALANCEO["diseno"])
    assert control["n_atendido"] == 18861
    np.testing.assert_allclose(control["saldo_publicado_eur"], leer("T118_resumen").iloc[0].saldo_anio_eur, atol=.01)
    base = ensayos.query("factor == 1 and rebalanceo == 'diseno'").iloc[0]
    assert 376 <= base.flota_diseno <= 400
    mejor = mejores(ensayos.query("viable"))
    limites = umbrales(mejor)
    for nombre, tabla in (("ensayos", ensayos), ("mejor", mejor), ("umbrales", limites)):
        tabla.to_csv(SALIDA / f"T156_{nombre}.csv", index=False, float_format="%.8f", lineterminator="\n")
    figura(mejor, leer("T155_demanda"), ensayos.query("viable"))
    print(mejor[["costes", "factor", "rebalanceo", "flota_diseno", "anclajes_diseno", "pct_atendidos_cubiertos",
                 "saldo_publicado_eur", "saldo_recortes_eur"]].round(1).to_string())
    print(limites.round(2).to_string())


if __name__ == "__main__":
    main()
