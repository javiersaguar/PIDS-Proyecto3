"""T127. Versión del sistema cerca de la rentabilidad, aunque atienda muchos menos viajes.

Parte de la red adoptada (128 estaciones de T32, radio de 300 m en recta) y del modelo de costes
de T118, y recorta por capas:

1. Estaciones. Se quitan de una en una las que menos ingresos cubiertos pierden al cerrarlas
   (un viaje deja de estar cubierto si uno de sus extremos se queda sin estación a 300 m).
2. Flota. Para cada red se simula el mes con el simulador de T32/T34 (mismos anclajes, reparto
   proporcional al stock de diseño y el rebalanceo base) y flotas de 10 en 10.
3. Costes y tarifa, en capas acumuladas y todas con fuente publicada:
   - publicado: las partidas de T118 (Abt y Krauss, 2025), patinete de un año y app propia;
   - vida: patinete de tres años, el extremo bajo de la vida comercial de tres a cuatro años que
     encuentra Movability en patinetes compartidos de 2021 (ZAG Daily, 2024);
   - plataforma: la app de una plataforma de marca blanca (Joyride, precios publicados en 2026) en
     lugar de desarrollarla; la web y la telemática se mantienen como en el modelo publicado;
   - tarifa: la tarifa actual de los patinetes compartidos de Roma, 1 € de desbloqueo y 0,25 € por
     minuto (Lime), con la misma demanda. No hay una elasticidad publicada para Roma, así que se
     da también cuánto ingreso podría perderse sin volver a pérdidas;
   - corrales: estaciones sin anclajes, un corral de aparcamiento de unos 1000 dólares de 2022
     (Arlington, ARLnow, 2022) en lugar de los 40 000 a 50 000 de una estación con anclajes
     (ITDP). Sin carga en la estación, el patinete cambia de batería en la calle, como en el
     modelo de Abt y Krauss (50 % de baterías de más, a 561,49 € cada una); se quitan los
     cargadores y la estación solar.

Para cada capa se elige la red y la flota con mayor saldo anual (ingresos menos coste anual) y
se dan la inversión y los años que tardaría ese saldo en devolverla. En la última capa se da
también la versión con más servicio que no pierde dinero. La red elegida del proyecto
no cambia: esto es una alternativa para quien quiera que el sistema se pague solo.

Uso: `python movilidad/rentabilidad.py`.
"""

import argparse
from math import ceil, sqrt

import numpy as np
import pandas as pd

from comun.config import cargar_config, carpeta_tablas
from comun.datos import cargar_viajes
from comun.figuras import guardar_figura, plt
from coste_sistema import GESTION_F, MARKETING, PASARELA, VIDA_ANIOS, datos_fijos, tabla_costes
from costes import precio_electricidad, usd_por_eur
from costes import ajustes as ajustes_costes
from demanda import cargar_ajustes
from flota_fina import preparar
from inventario import Red, Demanda, repartir_flota, simular
from redes import distancias, extremos, guardar

PASO_ESTACIONES = 8
PASO_FLOTA = 10
FLOTA_MAX = 450

# Movability (ZAG Daily, 22/10/2024): vida comercial de tres a cuatro años.
VIDA_RECORTE = (3, 4)
# Joyride, precios publicados (2026): por plan, hasta cuántos vehículos, cuota mínima al mes y
# dólares por vehículo y mes. Por encima de 300 (plan Enterprise) no hay precio publicado y se
# siguen las condiciones del plan Pro.
JOYRIDE_PLANES = ((50, 900, 10), (150, 2_500, 8), (300, 5_000, 6))
# Corral de aparcamiento de Arlington (ARLnow, 9/9/2022) y baterías de recambio de Abt y Krauss.
CORRAL_USD, CORRAL_ANIO = 1_000, 2022
BATERIAS_EXTRA, BATERIA_EUR = 0.5, 561.49
# Tarifa de Lime en Roma (Roma Capitale, 2020; Romalike, 13/07/2026).
TARIFA_ROMA = dict(desbloqueo_eur=1.0, minuto_eur=0.25)

CAPAS = {
    "publicado": dict(vida=VIDA_ANIOS, plataforma=False, tarifa="piloto"),
    "vida": dict(vida=VIDA_RECORTE, plataforma=False, tarifa="piloto"),
    "plataforma": dict(vida=VIDA_RECORTE, plataforma=True, tarifa="piloto"),
    "tarifa": dict(vida=VIDA_RECORTE, plataforma=True, tarifa="roma"),
    "corrales": dict(vida=VIDA_RECORTE, plataforma=True, tarifa="roma", corrales=True),
}


def joyride_eur_anio(flota, cambio):
    plan = next((pl for pl in JOYRIDE_PLANES if flota <= pl[0]), JOYRIDE_PLANES[-1])
    return 12 * max(plan[1], plan[2] * flota) / cambio


def a_corrales(tabla, k, flota, vida, cambio):
    """Cambia las estaciones con anclajes por corrales y la carga en la estación por baterías
    de recambio."""
    quitar = ["Estaciones con anclajes", "Cargadores", "Estación solar de Via del Colosseo",
              "Mantenimiento de la estación solar"]
    t = tabla[~tabla.partida.isin(quitar)]
    baterias = BATERIAS_EXTRA * flota * BATERIA_EUR
    nuevas = [("inversion", "Corrales de aparcamiento", k * CORRAL_USD / cambio, "ARLnow (2022)",
               f"{k} corrales de {CORRAL_USD} USD"),
              ("inversion", "Baterías de recambio", baterias, "Abt y Krauss (2025)",
               f"{BATERIAS_EXTRA * flota:.0f} baterías"),
              ("anual", "Reposición de baterías", baterias / vida, "Abt y Krauss (2025)", f"vida de {vida:g} años")]
    nuevas = pd.DataFrame([dict(tipo=a, partida=b, eur=c, eur_bajo=c, eur_alto=c, detalle=e, fuente=d)
                           for a, b, c, d, e in nuevas])
    return pd.concat([nuevas.iloc[:1], t, nuevas.iloc[1:]], ignore_index=True)


def orden_cierre(viajes, red, precio):
    """Estaciones de la red en el orden en que se cierran: primero la que menos ingreso cubierto
    pierde al quitarla (con las que siguen abiertas en ese momento)."""
    n = len(viajes)
    cerca = distancias(extremos(viajes), np.column_stack([red.lon, red.lat])) <= red.radio
    o, d = cerca[:n], cerca[n:]
    abiertas = np.ones(red.n, bool)
    orden, perdidas = [], []
    while abiertas.sum() > 1:
        co, cd = o[:, abiertas].sum(axis=1), d[:, abiertas].sum(axis=1)
        cubierto = (co > 0) & (cd > 0)
        critico = (o & (co == 1)[:, None]) | (d & (cd == 1)[:, None])
        perdida = (critico & cubierto[:, None]).T.astype(float) @ precio
        perdida[~abiertas] = np.inf
        s = int(np.argmin(perdida))
        abiertas[s] = False
        orden.append(s)
        perdidas.append(perdida[s])
    orden.append(int(np.flatnonzero(abiertas)[0]))
    perdidas.append(np.nan)
    return np.array(orden), np.array(perdidas)


def subred(red, idx):
    return Red(red.ids[idx], red.lon[idx], red.lat[idx], red.radio, red.entre[np.ix_(idx, idx)])


def simular_rejilla(viajes, red, anclajes, stock_diseno, orden, reb):
    cfg = cargar_config()
    dias = viajes.tsO.dt.normalize().nunique()
    tt_min = viajes.tt_s.to_numpy(float) / 60
    precios = {
        "piloto": cfg["limpieza"]["tarifa"]["desbloqueo_eur"] + cfg["limpieza"]["tarifa"]["minuto_eur"] * tt_min,
        "roma": TARIFA_ROMA["desbloqueo_eur"] + TARIFA_ROMA["minuto_eur"] * tt_min,
    }
    kwh = viajes.dis_m.to_numpy(float) * cfg["patinete"]["consumo_wh_km"] / 1e6
    filas = []
    for k in range(red.n, 0, -PASO_ESTACIONES):
        idx = np.sort(orden[red.n - k:])
        r_k = subred(red, idx)
        dem = Demanda.de_viajes(viajes, r_k)
        anc, sd = anclajes[idx], stock_diseno[idx]
        for flota in range(PASO_FLOTA, min(FLOTA_MAX, int(anc.sum())) + 1, PASO_FLOTA):
            r = simular(dem, r_k, repartir_flota(sd, anc, flota), anc, reb)
            ok = r.viajes.resultado.eq("atendido").to_numpy()
            filas.append({
                "estaciones": k, "flota": flota, "anclajes": int(anc.sum()),
                "cubiertas": r.resumen["cubiertas"], "atendidos_mes": r.resumen["n_atendido"],
                "viajes_por_patinete_dia": r.resumen["n_atendido"] / (flota * dias),
                "ingreso_mes_piloto_eur": precios["piloto"][ok].sum(),
                "ingreso_mes_roma_eur": precios["roma"][ok].sum(),
                "minutos_mes": tt_min[ok].sum(), "traccion_mes_kwh": kwh[ok].sum(),
            })
        print(f"T127 · {k} estaciones simuladas", flush=True)
    return pd.DataFrame(filas), dias


class Costeo:
    """Precios comunes a todas las versiones y partidas de una red y una flota en una capa."""

    def __init__(self, dias):
        self.fijos = datos_fijos()
        self.energia = precio_electricidad()[ajustes_costes()["precio_electricidad"]]["media"]
        self.eta = cargar_ajustes()["demanda"]["eta_cargador"]
        self.anio_app = max(usd_por_eur())
        self.cambio_app = usd_por_eur()[self.anio_app]
        self.cambio_corral = usd_por_eur()[CORRAL_ANIO]
        self.anualiza = 365 / dias
        self.tarifas = {"piloto": cargar_config()["limpieza"]["tarifa"], "roma": TARIFA_ROMA}

    def partidas(self, g, capa):
        p = CAPAS[capa]
        k, flota, vpd = int(g.estaciones), int(g.flota), float(g.viajes_por_patinete_dia)
        electricidad = g.traccion_mes_kwh / self.eta * self.anualiza * self.energia
        ingresos = g[f"ingreso_mes_{p['tarifa']}_eur"] * self.anualiza
        plataforma = ("Plataforma de la app (Joyride)", joyride_eur_anio(flota, self.cambio_app),
                      "Joyride (2026)") if p["plataforma"] else None
        t = tabla_costes(flota, k, vpd, ingresos, electricidad, vida_anios=p["vida"], plataforma=plataforma,
                         **self.fijos)
        if p.get("corrales"):
            t = a_corrales(t, k, flota, p["vida"][0], self.cambio_corral)
        return t, ingresos


def costear(rejilla, costeo, total_viajes):
    filas = []
    for _, g in rejilla.iterrows():
        for capa, p in CAPAS.items():
            t, ingresos = costeo.partidas(g, capa)
            inversion, anual = (t.loc[t.tipo.eq(x), "eur"].sum() for x in ("inversion", "anual"))
            saldo = ingresos - anual
            # Ingreso que iguala el coste: marketing y pasarela crecen con los ingresos.
            equilibrio = (anual - (MARKETING + PASARELA) * ingresos) / (1 - MARKETING - PASARELA)
            viajes_anio = g.atendidos_mes * costeo.anualiza
            desbloqueo = costeo.tarifas[p["tarifa"]]["desbloqueo_eur"]
            minuto_eq = (equilibrio / costeo.anualiza - desbloqueo * g.atendidos_mes) / g.minutos_mes
            filas.append({
                "capa": capa, "estaciones": int(g.estaciones), "flota": int(g.flota), "anclajes": int(g.anclajes),
                "atendidos_anio": viajes_anio, "pct_viajes_elegibles": 100 * g.atendidos_mes / total_viajes,
                "viajes_por_patinete_dia": g.viajes_por_patinete_dia, "ingresos_anio_eur": ingresos,
                "inversion_eur": inversion, "coste_anual_eur": anual, "saldo_anio_eur": saldo,
                "coste_viaje_eur": anual / viajes_anio, "ingreso_viaje_eur": ingresos / viajes_anio,
                "anios_recuperar": inversion / saldo if saldo > 0 else np.nan,
                "ingreso_equilibrio_eur": equilibrio, "minuto_equilibrio_eur": minuto_eq,
                "colchon_ingresos_pct": 100 * saldo / ingresos / (1 - MARKETING - PASARELA) if saldo > 0 else np.nan,
            })
    return pd.DataFrame(filas)


def comparar_partidas(t118, final):
    """Partidas del diseño adoptado (T118) junto a las de la versión rentable."""
    filas = []
    for tipo in ("inversion", "anual"):
        a, b = t118[t118.tipo.eq(tipo)], final[final.tipo.eq(tipo)]
        for partida in [*a.partida, *b.partida[~b.partida.isin(a.partida)]]:
            fa, fb = a[a.partida.eq(partida)], b[b.partida.eq(partida)]
            filas.append(dict(tipo=tipo, partida=partida,
                              eur_adoptado=fa.eur.sum() if len(fa) else np.nan,
                              eur_version=fb.eur.sum() if len(fb) else np.nan,
                              fuente=(fb if len(fb) else fa).fuente.iloc[0]))
    return pd.DataFrame(filas)


TITULOS = {"publicado": "Costes publicados", "vida": "+ patinete de tres años",
           "plataforma": "+ app de plataforma", "tarifa": "+ tarifa actual de Roma",
           "corrales": "+ corrales sin anclajes"}


def figura(costes, por_red, mejores):
    k_final = int(mejores.loc["corrales", "estaciones"])
    tonos = plt.cm.Blues(np.linspace(0.3, 0.95, len(CAPAS)))
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.8), layout="constrained")
    for capa, tono in zip(CAPAS, tonos):
        g = costes[costes.capa.eq(capa) & costes.estaciones.eq(k_final)]
        a.plot(g.flota, g.saldo_anio_eur / 1e3, color=tono, lw=1.8, label=TITULOS[capa])
        m = mejores.loc[capa]
        if m.estaciones == k_final:
            a.plot(m.flota, m.saldo_anio_eur / 1e3, "o", ms=6, color=tono, mec="white", mew=1.5, zorder=5)
        r = por_red[por_red.capa.eq(capa)]
        b.plot(r.estaciones, r.saldo_anio_eur / 1e3, "o-", ms=3.5, color=tono, lw=1.8, label=TITULOS[capa])
    for ax in (a, b):
        ax.axhline(0, color="#555", lw=.8)
        ax.grid(alpha=.25, lw=.5)
        ax.set_ylabel("Saldo anual (miles de €)")
    a.set(xlabel=f"Patinetes (red de {k_final} estaciones)", title="Saldo según la flota")
    b.set(xlabel="Estaciones abiertas", title="Mejor saldo de cada red")
    b.legend(fontsize=8, loc="upper left")
    guardar_figura(fig, "movilidad", "T127_rentabilidad")


def main():
    reb = cargar_config()["movilidad"]["rebalanceo_base_patinetes_dia"]
    red, anclajes, stock_diseno = preparar()
    viajes = cargar_viajes()
    tarifa = cargar_config()["limpieza"]["tarifa"]
    precio = tarifa["desbloqueo_eur"] + tarifa["minuto_eur"] * viajes.tt_s.to_numpy(float) / 60
    orden, perdidas = orden_cierre(viajes, red, precio)
    guardar(pd.DataFrame({"cierre": np.arange(1, red.n + 1), "station_id": red.ids[orden],
                          "ingreso_cubierto_perdido_mes_eur": perdidas}), "T127_orden_cierre")

    rejilla, dias = simular_rejilla(viajes, red, anclajes, stock_diseno, orden, reb)
    # La red y la flota adoptadas tienen que dar lo mismo que T34.
    t34 = pd.read_csv(carpeta_tablas("movilidad") / "T34_curva_flota.csv").query("rebalanceo_max == @reb")
    ref = rejilla.query("estaciones == @red.n and flota == 400").atendidos_mes.item()
    assert ref == t34.loc[t34.flota.eq(400), "n_atendido"].item()
    costeo = Costeo(dias)
    costes = costear(rejilla, costeo, len(viajes))
    actual = costes.query("capa == 'publicado' and estaciones == @red.n and flota == 400")
    t118 = pd.read_csv(carpeta_tablas("movilidad") / "T118_resumen.csv").iloc[0]
    assert np.isclose(actual.ingresos_anio_eur.item(), t118.ingresos_anio_eur, rtol=1e-6)
    assert np.isclose(actual.coste_anual_eur.item(), t118.anual_eur, rtol=1e-3)
    assert np.isclose(actual.inversion_eur.item(), t118.inversion_eur, rtol=1e-6)

    mejores = costes.loc[costes.groupby("capa", sort=False).saldo_anio_eur.idxmax()].set_index("capa")
    por_red = costes.loc[costes.groupby(["capa", "estaciones"]).saldo_anio_eur.idxmax()]
    ultima = costes[costes.capa.eq("corrales") & costes.saldo_anio_eur.ge(0)]
    servicio = ultima.loc[[ultima.atendidos_anio.idxmax()]].assign(capa="servicio").set_index("capa")
    escenarios = pd.concat([actual.assign(capa="actual").set_index("capa"), mejores, servicio])
    final = mejores.loc["corrales"]
    g = rejilla.query("estaciones == @final.estaciones and flota == @final.flota").iloc[0]
    partidas_final, _ = costeo.partidas(g, "corrales")
    t118_partidas = pd.read_csv(carpeta_tablas("movilidad") / "T118_coste_sistema.csv")
    guardar(comparar_partidas(t118_partidas, partidas_final), "T127_partidas")
    guardar(pd.DataFrame([dict(
        vida_min=VIDA_RECORTE[0], vida_max=VIDA_RECORTE[1], desbloqueo_roma_eur=TARIFA_ROMA["desbloqueo_eur"],
        minuto_roma_eur=TARIFA_ROMA["minuto_eur"], minuto_piloto_eur=costeo.tarifas["piloto"]["minuto_eur"],
        corral_usd=CORRAL_USD, corral_anio=CORRAL_ANIO, corral_eur=CORRAL_USD / costeo.cambio_corral,
        baterias_extra=BATERIAS_EXTRA, bateria_eur=BATERIA_EUR, anio_cambio_app=costeo.anio_app,
        plataforma_eur_anio=joyride_eur_anio(int(final.flota), costeo.cambio_app),
        paso_estaciones=PASO_ESTACIONES, paso_flota=PASO_FLOTA, flota_max=FLOTA_MAX,
        simulaciones=len(rejilla), gestion_personas=ceil(GESTION_F * sqrt(final.flota)),
        flota_tope_gestion=int((ceil(GESTION_F * sqrt(final.flota)) / GESTION_F) ** 2 + 1e-9),
    )]), "T127_parametros")
    guardar(rejilla, "T127_rejilla")
    guardar(costes, "T127_costes")
    guardar(por_red.reset_index(drop=True), "T127_mejor_por_red")
    guardar(escenarios.reset_index(), "T127_escenarios")
    figura(costes, por_red, mejores)
    cols = ["estaciones", "flota", "atendidos_anio", "pct_viajes_elegibles", "viajes_por_patinete_dia",
            "inversion_eur", "coste_anual_eur", "ingresos_anio_eur", "saldo_anio_eur", "anios_recuperar",
            "minuto_equilibrio_eur"]
    print(escenarios[cols].round(2).to_string())


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    main()
