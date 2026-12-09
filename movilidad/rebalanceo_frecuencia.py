"""T128. ¿Hace falta rebalancear cada noche? Rebalanceo cada varios días o una vez por semana.

El diseño mueve cada noche hasta 100 patinetes de las estaciones con más stock que el de diseño a
las que tienen menos (T32, T34). Aquí se repite febrero con el mismo simulador rebalanceando
cada 1, 2, 3, 4 y 7 noches, y sin rebalanceo, en tres pasos:

1. Red adoptada (128 estaciones, 978 anclajes, 400 patinetes). Para cada frecuencia, todas las
   noches de arranque posibles y dos esfuerzos: el mismo camión (100 patinetes la noche que se
   rebalancea) y el mismo esfuerzo semanal (100 por cada noche del periodo).
2. Rediseño para el rebalanceo semanal. Stock y anclajes por estación con el mismo método que T32
   (cuantil 0,9 de los periodos con rebalanceo perfecto), pero con periodos de una semana en vez
   de un día, sin quitar anclajes a ninguna estación; después, la menor flota que vuelve al 95 %
   de los viajes cubiertos con el rebalanceo semanal.
3. Baterías. Simulación con carga (un cargador por estación y cola por orden de llegada, T106 y
   T111) del diseño diario, del semanal con la red adoptada y del rediseño, para ver con cuánta
   batería salen los patinetes y si la estación solar de Via del Colosseo sigue sin red.

El coste se valora con el modelo de T118. Lo que ahorra rebalancear menos se acota por arriba
con las furgonetas y su personal del modelo publicado, en proporción a los patinetes que dejan de
moverse; los anclajes de más no tienen precio publicado por anclaje y entran a coste cero, así
que el saldo del rediseño también es una cota superior.

Uso: `python movilidad/rebalanceo_frecuencia.py`.
"""

import argparse

import numpy as np
import pandas as pd

from bateria import Carga
from carga_red_anual import EPOCA, perfil_ac
from comun.config import cargar_config, carpeta_tablas
from comun.datos import cargar_viajes
from comun.figuras import guardar_figura, plt
from coste_sistema import (AGENTES_POR_VIAJE, FURGONETA_EUR_MES, PATINETES_POR_FURGONETA, SALARIO_CAMPO_EUR,
                           datos_fijos, tabla_costes)
from costes import ajustes as ajustes_costes
from costes import precio_electricidad
from demanda import cargar_ajustes
from flota_fina import preparar
from inventario import (DIA_S, Demanda, dias, dias_naturales, dimensionar, eventos_referencia, referencia,
                        repartir_flota, simular)
from politicas_carga import estancias, niveles_salida
import balance
from acogida import cargar_criterios
from redes import guardar, leer

FRECUENCIAS = (1, 2, 3, 4, 7)
SEMANA = 7
SERVICIO_OBJETIVO = 95
PASO_FLOTA = 25
DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def noche(dem, primera):
    """Día de la semana de la noche del primer rebalanceo (el corte es de madrugada del día siguiente)."""
    d0, _ = dias_naturales(dem)
    return DIAS_SEMANA[int((d0 + primera + 3) % 7)]  # día 0 de 1970: jueves


def semanas(dem, r):
    """Porcentaje de los viajes cubiertos que se atienden en cada semana natural de febrero."""
    d0, _ = dias_naturales(dem)
    semana = (dem.t_o // DIA_S - d0) // SEMANA
    cubierto = r.viajes.resultado.ne("sin_cobertura").to_numpy()
    atendido = r.viajes.resultado.eq("atendido").to_numpy()
    return pd.Series(atendido[cubierto]).groupby(semana[cubierto]).mean() * 100


def fila(dem, r, **claves):
    f = r.resumen
    return {**claves, **{k: f[k] for k in ("flota", "anclajes", "rebalanceo_max", "n_atendido", "n_sin_patinete",
                                           "n_sin_anclaje", "pct_atendidos_cubiertos", "patinetes_movidos",
                                           "km_rebalanceo", "viajes_por_patinete_dia")},
            "peor_semana_pct": semanas(dem, r).min()}


def frecuencias(dem, red, stock, anclajes, reb):
    filas = [fila(dem, simular(dem, red, stock, anclajes, 0), cada=0, esfuerzo="nunca", primera=0, noche="")]
    for cada in FRECUENCIAS:
        for esfuerzo, maximo in (("camion", reb), ("semanal", reb * cada)):
            if cada == 1 and esfuerzo == "semanal":
                continue
            for primera in range(cada):
                r = simular(dem, red, stock, anclajes, maximo, cada_noches=cada, primera_noche=primera)
                filas.append(fila(dem, r, cada=cada, esfuerzo=esfuerzo, primera=primera,
                                  noche=noche(dem, primera) if cada == SEMANA else ""))
    return pd.DataFrame(filas)


def referencia_periodo(dem, n_est, cada, primera):
    """Como `inventario.referencia`, pero con el inventario repuesto cada `cada` noches."""
    ev = eventos_referencia(dem, n_est)
    d0, _ = dias_naturales(dem)
    ev["periodo"] = (dias(ev["t"], dem) - (d0 + 1 + primera)) // cada
    ev["acum"] = ev.groupby(["estacion", "periodo"])["delta"].cumsum()
    g = ev.groupby(["estacion", "periodo"])["acum"]
    columnas = pd.MultiIndex.from_product([range(n_est), sorted(ev["periodo"].unique())])
    return {"necesidad": (-g.min()).clip(lower=0).reindex(columnas, fill_value=0).unstack().to_numpy(int),
            "excedente": g.max().clip(lower=0).reindex(columnas, fill_value=0).unstack().to_numpy(int)}


def redisenar(dem, red, anclajes, cuantil, primera, maximo):
    """Stock y anclajes para rebalancear una vez por semana y la menor flota que llega al objetivo."""
    stock_s, anc_s = dimensionar(referencia_periodo(dem, red.n, SEMANA, primera), cuantil)
    anc_s = np.maximum(anc_s, anclajes)
    curva = []
    for flota in range(400, int(anc_s.sum()) + 1, PASO_FLOTA):
        r = simular(dem, red, repartir_flota(stock_s, anc_s, flota), anc_s, maximo,
                    cada_noches=SEMANA, primera_noche=primera)
        curva.append(fila(dem, r, cada=SEMANA, esfuerzo="semanal", primera=primera, noche=noche(dem, primera)))
        if curva[-1]["pct_atendidos_cubiertos"] >= SERVICIO_OBJETIVO:
            break
    return stock_s, anc_s, pd.DataFrame(curva)


def con_carga(dem, red, stock, anclajes, maximo, wh, cada=1, primera=0):
    """Simulación con baterías (T111, cola compartida) y perfil de carga de febrero por estación."""
    cfg = cargar_config()
    pat = cfg["patinete"]
    capacidad, horas = pat["bateria_wh"], pat["tiempo_recarga_h"]
    carga = Carga(wh, capacidad, horas, cargar_criterios()["diseno"]["reserva_bateria_pct"],
                  cargadores=tuple(np.ones(red.n, int)), registrar_traza=True, registrar_sesiones=True,
                  politica="compartidos")
    r = simular(dem, red, stock, anclajes, maximo, carga=carga, cada_noches=cada, primera_noche=primera)
    inicio = int((pd.Timestamp("2021-02-01") - EPOCA).total_seconds())
    fin = int((pd.Timestamp("2021-03-01") - EPOCA).total_seconds())
    eta = cargar_ajustes()["demanda"]["eta_cargador"]
    cuartos = perfil_ac(r.sesiones, red.n, inicio, fin, capacidad / horas, eta)
    salida = 100 * niveles_salida(r, dem, wh) / capacidad
    e = estancias(r.traza_carga, r.llenas, capacidad, fin)
    p = cargar_ajustes()["politicas_carga"]["percentil_salida"]
    resumen = {"n_atendido": r.resumen["n_atendido"], "n_sin_bateria": r.resumen["n_sin_bateria"],
               "pct_atendidos_cubiertos": r.resumen["pct_atendidos_cubiertos"],
               "salida_media_pct": salida.mean(), "salida_p_baja_pct": np.percentile(salida, p),
               "salidas_bajo_50_pct": 100 * np.mean(salida < 50), "completan_pct": 100 * e.completa.mean(),
               "red_ac_kwh": cuartos.sum(), "pico_15min_kw": cuartos.sum(axis=0).max() * 4}
    return resumen, cuartos.reshape(red.n, -1, 4).sum(axis=2)


def colosseo(red, horas_kwh):
    """Balance de febrero de la estación solar con la demanda de un escenario (como T106)."""
    ficha = pd.read_csv(carpeta_tablas("estacion_recarga") / "T55_ficha_diseno.csv", dtype={"station_id": str}).iloc[0]
    i, = np.flatnonzero(red.ids == ficha.station_id)
    demanda = pd.Series(horas_kwh[i], index=balance.horas_febrero())
    bat = balance.Bateria.del_enunciado(f"b{int(ficha.bateria_nominal_kwh)}")
    solar = ficha.kwp * balance.solar_febrero_kwp()
    salida = {}
    for clima, f in (("normal", 1.0), ("poco_sol", cargar_ajustes()["diseno"]["produccion_baja"])):
        t = balance.simular(demanda, solar * f, bat)
        assert balance.cierre(t)[0]
        q = balance.indicadores(t, bat)
        salida |= {f"colosseo_{clima}_red_kwh": q["red_kwh"], f"colosseo_{clima}_autonomia_pct": q["autonomia_horas_pct"]}
    return {"colosseo_demanda_kwh": demanda.sum(), "colosseo_pico_w": 1000 * demanda.max(), **salida}


def ingresos_y_energia(viajes, r_viajes):
    cfg = cargar_config()
    tarifa = cfg["limpieza"]["tarifa"]
    ok = r_viajes.resultado.eq("atendido").to_numpy()
    tt = viajes.tt_s.to_numpy(float)[ok] / 60
    kwh = viajes.dis_m.to_numpy(float)[ok] * cfg["patinete"]["consumo_wh_km"] / 1e6
    energia = precio_electricidad()[ajustes_costes()["precio_electricidad"]]["media"]
    return (tarifa["desbloqueo_eur"] * ok.sum() + tarifa["minuto_eur"] * tt.sum(),
            kwh.sum() / cargar_ajustes()["demanda"]["eta_cargador"] * energia)


def valorar(nombre, viajes, dem, r, movidos_dia, k, anualiza, anclajes_extra=0):
    """Coste anual con el modelo de T118 y ahorro máximo por mover menos patinetes."""
    flota, vpd = r.resumen["flota"], r.resumen["viajes_por_patinete_dia"]
    ingreso_mes, luz_mes = ingresos_y_energia(viajes, r.viajes)
    ingresos = ingreso_mes * anualiza
    t = tabla_costes(flota, k, vpd, ingresos, luz_mes * anualiza, **datos_fijos())
    inversion, anual = (t.loc[t.tipo.eq(x), "eur"].sum() for x in ("inversion", "anual"))
    furgonetas = flota / PATINETES_POR_FURGONETA
    reparto = furgonetas * (FURGONETA_EUR_MES * 12 + (1 + AGENTES_POR_VIAJE * max(vpd - 1, 0)) * SALARIO_CAMPO_EUR)
    ahorro = max(0.0, 1 - r.resumen["patinetes_movidos"] / movidos_dia) * reparto
    return {"version": nombre, "flota": flota, "anclajes": r.resumen["anclajes"], "anclajes_extra": anclajes_extra,
            "n_atendido": r.resumen["n_atendido"], "pct_atendidos_cubiertos": r.resumen["pct_atendidos_cubiertos"],
            "viajes_anio": r.resumen["n_atendido"] * anualiza, "patinetes_movidos": r.resumen["patinetes_movidos"],
            "km_rebalanceo": r.resumen["km_rebalanceo"], "ingresos_anio_eur": ingresos, "inversion_eur": inversion,
            "coste_anual_eur": anual, "furgonetas_y_personal_eur": reparto, "ahorro_max_eur": ahorro,
            "saldo_anio_eur": ingresos - anual + ahorro}


def figura(tabla, curva, objetivo):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.6), layout="constrained")
    for esfuerzo, color, etiqueta in (("camion", "#9ecae1", "Mismo camión (100 la noche que toca)"),
                                      ("semanal", "#2171b5", "Mismo esfuerzo semanal (100 por noche)")):
        g = tabla[tabla.esfuerzo.eq(esfuerzo) | tabla.cada.eq(1)].groupby("cada").pct_atendidos_cubiertos
        x = sorted(g.groups)
        a.plot(x, g.mean().loc[x], "o-", color=color, lw=1.8, label=etiqueta)
        a.fill_between(x, g.min().loc[x], g.max().loc[x], color=color, alpha=.2, lw=0)
    nunca = tabla.loc[tabla.esfuerzo.eq("nunca"), "pct_atendidos_cubiertos"].item()
    a.axhline(nunca, color="#888", ls=":", lw=1)
    a.text(7, nunca + .4, "sin rebalanceo", ha="right", va="bottom", fontsize=8, color="#555")
    a.axhline(objetivo, color="#555", ls="--", lw=.8)
    a.set(xlabel="Rebalanceo cada … noches", ylabel="Viajes cubiertos atendidos (%)", xticks=FRECUENCIAS,
          title="Red adoptada (978 anclajes, 400 patinetes)")
    a.legend(fontsize=7.5, loc="upper right")
    b.plot(curva.flota, curva.pct_atendidos_cubiertos, "o-", color="#2171b5", lw=1.8)
    b.axhline(objetivo, color="#555", ls="--", lw=.8)
    b.set(xlabel="Patinetes", ylabel="Viajes cubiertos atendidos (%)",
          title=f"Rediseño semanal ({int(curva.anclajes.iloc[0])} anclajes)")
    for ax in (a, b):
        ax.grid(alpha=.25, lw=.5)
    guardar_figura(fig, "movilidad", "T128_rebalanceo")


def main():
    cfg = cargar_config()
    reb = cfg["movilidad"]["rebalanceo_base_patinetes_dia"]
    cuantil = float(leer("T32_resumen").query("indicador == 'cuantil'")["valor"].item())
    flota = int(float(leer("T32_resumen").query("indicador == 'flota'")["valor"].item()))
    red, anclajes, stock_diseno = preparar()
    viajes = cargar_viajes()
    dem = Demanda.de_viajes(viajes, red)
    stock = repartir_flota(stock_diseno, anclajes, flota)
    # El dimensionado diario de T32 sale con el mismo método.
    s_dia, a_dia = dimensionar(referencia(dem, red.n), cuantil)
    assert np.array_equal(s_dia, stock_diseno) and np.array_equal(a_dia, anclajes)
    s_per, a_per = dimensionar(referencia_periodo(dem, red.n, 1, 0), cuantil)
    assert np.array_equal(s_per, stock_diseno) and np.array_equal(a_per, anclajes)

    tabla = frecuencias(dem, red, stock, anclajes, reb)
    t34 = leer("T34_curva_flota").query("rebalanceo_max == @reb and flota == @flota")
    diario = tabla.query("cada == 1").iloc[0]
    assert diario.n_atendido == t34.n_atendido.item()
    semanal = tabla.query("cada == @SEMANA and esfuerzo == 'semanal'")
    primera = int(semanal.loc[semanal.n_atendido.idxmax(), "primera"])
    stock_s, anc_s, curva = redisenar(dem, red, anclajes, cuantil, primera, reb * SEMANA)

    # Baterías: diario (reproduce T111), semanal con la red adoptada y rediseño semanal.
    wh = viajes.dis_m.to_numpy() * cfg["patinete"]["consumo_wh_km"] / 1000
    flota_s = int(curva.flota.iloc[-1])
    casos = {"diario": (stock, anclajes, reb, 1, 0),
             "semanal_red_adoptada": (stock, anclajes, reb * SEMANA, SEMANA, primera),
             "semanal_rediseno": (repartir_flota(stock_s, anc_s, flota_s), anc_s, reb * SEMANA, SEMANA, primera)}
    baterias = []
    for nombre, (st, an, mx, cada, pr) in casos.items():
        res, horas = con_carga(dem, red, st, an, mx, wh, cada, pr)
        baterias.append({"caso": nombre, "flota": int(st.sum()), "anclajes": int(an.sum()), **res, **colosseo(red, horas)})
    baterias = pd.DataFrame(baterias)
    t111 = pd.read_csv(carpeta_tablas("estacion_recarga") / "T111_politicas.csv").query(
        "escenario == 'febrero' and politica == 'compartidos'")
    assert baterias.n_atendido.iloc[0] == t111.n_atendido.item()
    t106 = pd.read_csv(carpeta_tablas("estacion_recarga") / "T106_colosseo.csv").query(
        "demanda == 'compartidos' and clima == 'normal'")
    assert np.isclose(baterias.colosseo_demanda_kwh.iloc[0], t106.demanda_kwh.item(), rtol=1e-6)

    # Coste: diario, semanal con la red adoptada y rediseño semanal.
    d0, d1 = dias_naturales(dem)
    anualiza = 365 / (d1 - d0 + 1)
    movidos_dia = diario.patinetes_movidos
    r_dia = simular(dem, red, stock, anclajes, reb)
    r_sem = simular(dem, red, stock, anclajes, reb * SEMANA, cada_noches=SEMANA, primera_noche=primera)
    r_red = simular(dem, red, repartir_flota(stock_s, anc_s, flota_s), anc_s, reb * SEMANA,
                    cada_noches=SEMANA, primera_noche=primera)
    costes = pd.DataFrame([
        valorar("diario", viajes, dem, r_dia, movidos_dia, red.n, anualiza),
        valorar("semanal_red_adoptada", viajes, dem, r_sem, movidos_dia, red.n, anualiza),
        valorar("semanal_rediseno", viajes, dem, r_red, movidos_dia, red.n, anualiza,
                anclajes_extra=int(anc_s.sum() - anclajes.sum())),
    ])
    base = costes.saldo_anio_eur.iloc[0]
    costes["saldo_frente_diario_eur"] = costes.saldo_anio_eur - base
    # Los anclajes de más van a coste cero (no hay precio publicado por anclaje): el saldo del
    # rediseño es, por tanto, una cota superior.

    guardar(tabla, "T128_frecuencias")
    guardar(curva, "T128_rediseno_curva")
    guardar(pd.DataFrame({"station_id": red.ids, "anclajes_diario": anclajes, "anclajes_semanal": anc_s,
                          "stock_diseno_diario": stock_diseno, "stock_diseno_semanal": stock_s}),
            "T128_rediseno_estaciones")
    guardar(baterias, "T128_baterias")
    guardar(costes, "T128_costes")
    guardar(pd.DataFrame([dict(primera_semanal=primera, noche_semanal=noche(dem, primera), cuantil=cuantil,
                               rebalanceo_dia=reb, flota_rediseno=flota_s, anualizador=anualiza)]),
            "T128_parametros")
    figura(tabla, curva, SERVICIO_OBJETIVO)
    resumen = tabla.groupby(["cada", "esfuerzo"]).agg(
        atendidos=("n_atendido", "mean"), pct=("pct_atendidos_cubiertos", "mean"),
        pct_min=("pct_atendidos_cubiertos", "min"), pct_max=("pct_atendidos_cubiertos", "max"),
        peor_semana=("peor_semana_pct", "min"), movidos=("patinetes_movidos", "mean"), km=("km_rebalanceo", "mean"))
    print(resumen.round(1).to_string())
    print(curva[["flota", "anclajes", "pct_atendidos_cubiertos"]].to_string(index=False))
    print(baterias.round(2).T.to_string())
    print(costes.round(0).T.to_string())


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    main()
