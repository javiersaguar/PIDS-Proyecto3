"""T105–T106. Simulación de la carga compartida de la red durante un año."""

import argparse

import numpy as np
import pandas as pd

import balance
from acogida import cargar_criterios
from bateria import Carga
from comun.config import cargar_config, ruta
from comun.datos import cargar_viajes
from demanda import TABLAS, altura_solar, cargar_ajustes, energia_por_intervalo
from inventario import DIA_S, Demanda, Red, simular
from optimizacion_carga import reforzar, simultaneos
from redes import leer

EPOCA = pd.Timestamp("1970-01-01")
ROMA = "Europe/Rome"


def repetir(dem, wh, dias, factores, semilla):
    """Repite días completos de febrero conservando día de semana y hora local."""
    dias_observados = dem.t_o // DIA_S
    indice = {d: np.flatnonzero(dias_observados == d) for d in np.unique(dias_observados)}
    primero = (pd.Timestamp("2021-02-01") - EPOCA).days
    rng = np.random.default_rng(semilla)
    indices, salidas = [], []
    for fecha in dias:
        dia = (fecha.normalize() - EPOCA).days
        plantilla = indice[primero + (dia - primero) % 28]
        replicas = int(round((factores[fecha.month - 1] - 1) * len(plantilla)))
        extra = rng.choice(plantilla, replicas, replace=True)
        inicio = np.r_[dem.t_o[plantilla] % DIA_S,
                       (dem.t_o[extra] % DIA_S) // 3600 * 3600 + rng.integers(0, 3600, replicas)]
        indices.append(np.r_[plantilla, extra])
        salidas.append(dia * DIA_S + inicio)
    ids, t_o = np.concatenate(indices), np.concatenate(salidas)
    t_d = t_o + dem.t_d[ids] - dem.t_o[ids]
    opciones = [[serie[i] for i in ids] for serie in (dem.opc_o, dem.dist_o, dem.opc_d, dem.dist_d)]
    return Demanda(np.arange(len(ids)), t_o, t_d, *opciones), wh[ids]


def cumple(servicio, rechazados, soc, criterios, reserva):
    return bool(servicio >= criterios["servicio_cubiertos_min_pct"]
                and rechazados <= criterios["rechazos_bateria_max"] and soc + 1e-8 >= reserva)


def esperas(traza, capacidad, cierre):
    """Espera desde la llegada hasta la primera carga o hasta que se abandona la cola."""
    t = traza.sort_values(["unidad", "t"], kind="stable").copy()
    llegada = t.evento.isin(["inicio", "llegada", "rebalanceo"])
    t["estancia"] = llegada.cumsum()
    entradas = t.loc[llegada & t.energia_wh.lt(capacidad - 1e-8), ["estancia", "estacion", "t"]].set_index("estancia")
    inicios = t.loc[t.evento.eq("carga")].groupby("estancia").t.min()
    finales = t.loc[t.evento.isin(["salida", "fin"])].groupby("estancia").t.min()
    # Una salida de rebalanceo se refleja solo en el inicio de la estancia siguiente.
    siguiente = t.loc[llegada].set_index("estancia").t.shift(-1)
    unidad = t.loc[llegada].set_index("estancia").unidad
    siguiente = siguiente.where(unidad.shift(-1).eq(unidad))
    termina = inicios.reindex(entradas.index).fillna(finales).fillna(siguiente).fillna(cierre)
    entradas["espera_min"] = (termina.clip(upper=cierre) - entradas.t).clip(lower=0) / 60
    return entradas.loc[entradas.t.lt(cierre)]


def perfil_ac(sesiones, n, inicio, fin, potencia_bateria_w, eta):
    """Distribuye los tramos de carga por solape exacto y los recorta al periodo."""
    a = np.maximum(0, sesiones.inicio.to_numpy() - inicio)
    b = np.minimum(fin - inicio, sesiones.fin.to_numpy() - inicio)
    ok = b > a
    perfil = np.zeros((n, (fin - inicio) // 900))
    if not ok.any():
        return perfil
    energia = energia_por_intervalo(a[ok], b[ok], potencia_bateria_w / eta,
                                    sesiones.estacion.to_numpy(int)[ok], n, 900) / 1000
    perfil[:, :energia.shape[1]] = energia
    np.testing.assert_allclose(perfil.sum(), ((b - a)[ok].sum() / 3600) * potencia_bateria_w / eta / 1000)
    return perfil


def horas_solares(reloj, estaciones, minimo):
    # La simulación opera en hora civil sin saltos. En el cambio a horario de
    # verano se evalúa la hora omitida en el límite del salto. En otoño se usa
    # la primera de las horas repetidas. La energía de esos intervalos se conserva.
    utc = (reloj + pd.Timedelta(minutes=30)).tz_localize(
        ROMA, ambiguous=True, nonexistent="shift_forward",
    ).tz_convert("UTC")
    return np.vstack([np.asarray(altura_solar(utc, e.lat, e.lon)) >= minimo for e in estaciones.itertuples()])


def resumir(nombre, politica, dem, r, equipo, estaciones, pat, energia, criterios, reserva, limites, sol):
    inicio, fin = limites
    eta = energia["demanda"]["eta_cargador"]
    potencia = pat["bateria_wh"] / pat["tiempo_recarga_h"]
    cuartos = perfil_ac(r.sesiones, len(estaciones), inicio, fin, potencia, eta)
    horas = cuartos.reshape(len(estaciones), -1, 4).sum(axis=2)
    meses_h = pd.to_datetime(np.arange(inicio, fin, 3600), unit="s").month
    q = esperas(r.traza_carga, pat["bateria_wh"], fin) if politica == "compartidos" else None
    min_soc = 100 * r.traza_carga.energia_wh.min() / pat["bateria_wh"]
    f = r.resumen
    pico = horas.sum(axis=0).max()
    resumen = {"escenario": nombre, "politica": politica, "cargadores": int(equipo.sum()),
               "potencia_instalada_kw": float(equipo.sum() * potencia / eta / 1000),
               **{k: f[k] for k in ("solicitudes", "cubiertas", "n_atendido", "pct_atendidos_cubiertos",
                                    "n_sin_anclaje", "n_sin_patinete", "n_sin_bateria", "pendiente_kwh")},
               "soc_min_pct": min_soc, "red_ac_kwh": horas.sum(), "pico_red_kw_horario": pico,
               "pico_red_kw_15min": cuartos.sum(axis=0).max() * 4,
               "red_ac_eta_085_kwh": horas.sum() * eta / .85, "red_ac_eta_095_kwh": horas.sum() * eta / .95,
               "fuera_sol_ac_kwh": horas[~sol].sum(),
               "coste_electricidad_eur": horas.sum() * criterios["tarifa_eurostat_ia_eur_kwh"],
               "espera_p95_min": 0. if q is None or q.empty else q.espera_min.quantile(.95),
               "espera_max_min": 0. if q is None or q.empty else q.espera_min.max(),
               "cumple": cumple(f["pct_atendidos_cubiertos"], f["n_sin_bateria"], min_soc, criterios, reserva)}
    meses_v = pd.to_datetime(dem.t_o, unit="s").month
    meses_t = pd.to_datetime(r.traza_carga.t, unit="s").dt.month
    mensual = []
    for mes in np.unique(meses_h):
        x = r.viajes.resultado.loc[meses_v == mes]
        cubiertas = int(x.ne("sin_cobertura").sum())
        atendidas = int(x.eq("atendido").sum())
        bateria = int(x.eq("sin_bateria").sum())
        niveles = r.traza_carga.energia_wh.loc[(meses_t == mes) & r.traza_carga.t.lt(fin)]
        soc = 100 * niveles.min() / pat["bateria_wh"]
        servicio = 100 * atendidas / cubiertas if cubiertas else 0
        h = horas[:, meses_h == mes]
        mensual.append({
            "escenario": nombre, "politica": politica, "mes": int(mes), "solicitudes": len(x),
            "cubiertas": cubiertas, "atendidas": atendidas, "servicio_pct": servicio, "sin_bateria": bateria,
            "soc_min_pct": soc, "red_ac_kwh": h.sum(), "pico_kw_horario": h.sum(axis=0).max(),
            "coste_electricidad_eur": h.sum() * criterios["tarifa_eurostat_ia_eur_kwh"],
            "cumple": cumple(servicio, bateria, soc, criterios, reserva),
        })
    resumen["meses_cumple"] = sum(fila["cumple"] for fila in mensual)
    resumen["cumple"] &= resumen["meses_cumple"] == len(mensual)
    por_estacion = pd.DataFrame({
        "station_id": estaciones.station_id, "escenario": nombre, "politica": politica, "cargadores": equipo,
        "red_ac_kwh": horas.sum(axis=1), "fuera_sol_ac_kwh": np.where(sol, 0, horas).sum(axis=1),
        "pico_kw_horario": horas.max(axis=1), "pico_kw_15min": cuartos.max(axis=1) * 4,
    })
    if q is not None:
        por_estacion["espera_media_min"] = q.groupby("estacion").espera_min.mean().reindex(range(len(estaciones)), fill_value=0)
        por_estacion["espera_max_min"] = q.groupby("estacion").espera_min.max().reindex(range(len(estaciones)), fill_value=0)
    return resumen, mensual, por_estacion, cuartos, horas


def experimento(febrero_solo=False):
    cfg, energia = cargar_config(), cargar_ajustes()
    requisitos = energia["carga_red_anual"]
    pat = cfg["patinete"]
    conf = cargar_criterios()
    reserva = conf["diseno"]["reserva_bateria_pct"]
    estaciones = leer("T39_estaciones").query("red == 'habitual' and periodo == 'mes'").sort_values("station_id").reset_index(drop=True)
    red = Red.de_tabla(estaciones, conf["criterios"]["r300"]["radio_m"])
    viajes = cargar_viajes()
    dem = Demanda.de_viajes(viajes, red)
    wh = viajes.dis_m.to_numpy() * pat["consumo_wh_km"] / 1000
    plazas = estaciones.anclajes.to_numpy(int)
    stock = estaciones.stock_inicial.to_numpy(int)
    limite = cfg["movilidad"]["rebalanceo_base_patinetes_dia"]
    extra, semilla = (energia["estres"][k] for k in ("demanda_extra", "semilla"))
    pruebas = [("febrero", dem, wh), ("febrero_alta_demanda", *reforzar(dem, wh, extra, semilla))]
    grupos = [(pd.Timestamp("2021-02-01"), pd.Timestamp("2021-03-01"), pruebas)]
    if not febrero_solo:
        a, b = pd.Timestamp("2021-01-01"), pd.Timestamp("2022-01-01")
        dias = pd.date_range(a, b, inclusive="left")
        casos = []
        for nombre, factores in energia["anual"]["escenarios"].items():
            casos += [(nombre, factores), (nombre + "_alta_demanda", np.asarray(factores) * (1 + extra))]
        grupos.append((a, b, ((nombre, *repetir(dem, wh, dias, factores, semilla)) for nombre, factores in casos)))
    resumenes, meses, por_estacion = [], [], []
    for a, b, pruebas in grupos:
        ini, fin = (int((x - EPOCA).total_seconds()) for x in (a, b))
        sol = horas_solares(pd.date_range(a, b, freq="h", inclusive="left"), estaciones,
                            energia["demanda"]["altura_solar_min_grados"])
        for nombre, demanda, consumo in pruebas:
            cercanas = np.array([o[0] if len(o) else -1 for o in demanda.opc_o])
            for politica, equipo in (("anclaje", plazas), ("compartidos", np.ones_like(plazas))):
                opciones = dict(registrar_traza=True, registrar_sesiones=True, politica=politica)
                while True:
                    carga = Carga(consumo, pat["bateria_wh"], pat["tiempo_recarga_h"], reserva,
                                  cargadores=tuple(equipo) if politica == "compartidos" else None, **opciones)
                    print(f"{nombre} · {politica} · {int(equipo.sum())} cargadores", flush=True)
                    r = simular(demanda, red, stock, plazas, limite, carga=carga)
                    if politica == "anclaje":
                        break
                    faltan = r.viajes.resultado.eq("sin_bateria").to_numpy()
                    estaciones_afectadas = np.unique(cercanas[faltan & (cercanas >= 0)])
                    subir = estaciones_afectadas[equipo[estaciones_afectadas] < plazas[estaciones_afectadas]]
                    if not len(subir):
                        break
                    equipo[subir] += 1
                assert np.all(simultaneos(r.sesiones, red.n) <= equipo)
                s, m, e, c, h = resumir(nombre, politica, demanda, r, equipo, estaciones, pat, energia,
                                        requisitos, reserva, (ini, fin), sol)
                del r
                resumenes.append(s)
                meses.extend(m)
                por_estacion.append(e)
                if politica == "compartidos" and nombre in ("febrero", requisitos["central"]):
                    np.savez_compressed(ruta("viajes_limpios").parent / f"T106_{nombre}_carga_ac.npz",
                                        station_id=red.ids.astype(str), inicio_s=ini,
                                        kwh_15min=c, kwh_hora=h, sol=sol)
    return pd.DataFrame(resumenes), pd.DataFrame(meses), pd.concat(por_estacion, ignore_index=True)


def publicar(febrero_solo=False):
    salida = experimento(febrero_solo)
    for tabla, nombre in zip(salida, ("resumen", "mensual", "estaciones")):
        sufijo = "_febrero" if febrero_solo else ""
        tabla.to_csv(TABLAS / f"T105_{nombre}{sufijo}.csv", index=False, lineterminator="\n", float_format="%.8f")
    perfil_medio_febrero().to_csv(TABLAS / "T106_perfil_red_febrero.csv", index=False,
                                 lineterminator="\n", float_format="%.8f")
    control_colosseo().to_csv(TABLAS / "T106_colosseo.csv", index=False, lineterminator="\n", float_format="%.8f")
    if not febrero_solo:
        exportar_web()
    return salida


def perfil_medio_febrero():
    """Agrega los cuartos de hora de la red para la curva diaria de la defensa."""
    with np.load(ruta("viajes_limpios").parent / "T106_febrero_carga_ac.npz", allow_pickle=False) as p:
        potencia_kw = p["kwh_15min"].sum(axis=0).reshape(-1, 96).mean(axis=0) * 4
    return pd.DataFrame({"minuto_central": np.arange(96) * 15 + 7.5, "potencia_kw": potencia_kw})


def control_colosseo():
    """Repite T55 con su producción archivada y actualiza la demanda de febrero."""
    ficha = pd.read_csv(TABLAS / "T55_ficha_diseno.csv").iloc[0]
    with np.load(ruta("viajes_limpios").parent / "T106_febrero_carga_ac.npz", allow_pickle=False) as p:
        indice, = np.flatnonzero(p["station_id"] == ficha.station_id)
        compartida = pd.Series(p["kwh_hora"][indice], index=balance.horas_febrero())
    anterior = balance.demanda_febrero(ficha.station_id, perfil="t50")
    bat = balance.Bateria.del_enunciado(f"b{int(ficha.bateria_nominal_kwh)}")
    solar = ficha.kwp * balance.solar_febrero_kwp()
    baja = cargar_ajustes()["diseno"]["produccion_baja"]
    filas = []
    for nombre, demanda in (("T55", anterior), ("compartidos", compartida)):
        for clima, f in (("normal", 1.0), ("poco_sol", baja)):
            t = balance.simular(demanda, solar * f, bat)
            assert balance.cierre(t)[0]
            i = balance.indicadores(t, bat)
            filas.append({"demanda": nombre, "clima": clima, "demanda_kwh": i["demanda_kwh"],
                          "pico_demanda_w": 1000 * demanda.max(), "red_kwh": i["red_kwh"],
                          "autonomia_horas_pct": i["autonomia_horas_pct"]})
    tabla = pd.DataFrame(filas)
    # La ficha de T55 se calcula con el perfil de `diseno.perfil_demanda`: esa fila la reproduce.
    perfil = {"t50": "T55", "compartidos": "compartidos"}[cargar_ajustes()["diseno"]["perfil_demanda"]]
    control = tabla.query("demanda == @perfil and clima == 'normal'").iloc[0]
    np.testing.assert_allclose(control.demanda_kwh, ficha.demanda_feb_kwh, atol=1e-6)
    np.testing.assert_allclose(control.autonomia_horas_pct, ficha.autonomia_ref_pct, atol=1e-6)
    return tabla


def exportar_web():
    """Cifras de febrero del diseño (cargador compartido) y de un cargador por anclaje para `#/fase3`.

    Lee las tablas ya publicadas, así que no repite la simulación. La estación de los paneles se
    nombra como en el mapa: E y su posición entre las 128 estaciones ordenadas por identificador.
    """
    from comun.web import exportar

    ajustes = cargar_ajustes()
    t105 = pd.read_csv(TABLAS / "T105_resumen.csv").query("escenario == 'febrero'").set_index("politica")
    dias = pd.Timestamp("2021-02-01").days_in_month
    etiquetas = {"compartidos": "Un cargador compartido por estación", "anclaje": "Un cargador en cada anclaje"}
    casos = [{
        "politica": politica, "etiqueta": etiquetas[politica], "diseno": politica == "compartidos",
        "cargadores": int(f.cargadores), "potencia_instalada_kw": f.potencia_instalada_kw,
        "n_atendido": int(f.n_atendido), "red_ac_kwh": f.red_ac_kwh, "kwh_dia": f.red_ac_kwh / dias,
        "pico_red_kw_15min": f.pico_red_kw_15min, "fuera_sol_pct": 100 * f.fuera_sol_ac_kwh / f.red_ac_kwh,
        "soc_min_pct": f.soc_min_pct, "espera_p95_min": f.espera_p95_min, "espera_max_min": f.espera_max_min,
    } for politica, f in t105.loc[["compartidos", "anclaje"]].iterrows()]
    ficha = pd.read_csv(TABLAS / "T55_ficha_diseno.csv").iloc[0]
    ids = leer("T39_estaciones").query("red == 'habitual' and periodo == 'mes'").station_id.sort_values().tolist()
    perfil = pd.read_csv(TABLAS / "T106_perfil_red_febrero.csv")
    np.testing.assert_allclose(perfil.potencia_kw.mean() * 24 * dias, casos[0]["red_ac_kwh"], rtol=1e-6)
    exportar("fase3", "t106_carga_compartida", {
        "dias": dias, "estaciones": len(ids), "eta_cargador": ajustes["demanda"]["eta_cargador"],
        "altura_solar_min": ajustes["demanda"]["altura_solar_min_grados"], "casos": casos,
        "estacion": {"station_id": ficha.station_id, "nombre": f"E{ids.index(ficha.station_id) + 1:03d}",
                     "direccion": ficha.direccion},
        "perfil": {"minuto_central": perfil.minuto_central, "potencia_kw": perfil.potencia_kw},
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--febrero", action="store_true", help="Ejecutar solo el control de febrero.")
    parser.add_argument("--web", action="store_true", help="Solo exportar a la web las tablas ya publicadas.")
    argumentos = parser.parse_args()
    if argumentos.web:
        exportar_web()
    else:
        print(publicar(argumentos.febrero)[0].to_string(index=False))
