"""T91. Compara los criterios sobre la misma familia de redes de febrero."""

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from acogida import cargar_criterios, demanda
from comun.config import cargar_config
from comun.figuras import guardar_figura, plt
from comun.geo import haversine_m
from comun.web import exportar
from inventario import Red, dimensionar, referencia, simular
from redes import distancias, extremos, guardar, leer
from ubicacion import (CUANTILES, RED_RECOMENDADA, SERVICIO_OBJETIVO, CoberturaSeparada, alcance,
                       catalogo_fino, conflictos, proyectar, viajes_mes)


def redes_comunes(viajes, base, ajustes, radio):
    """Conserva T86 en su tamaño original y genera ampliaciones y recortes anidados."""
    finos = catalogo_fino(viajes, ajustes["resolucion_candidatos"])
    iniciales = base[["station_id", "lon", "lat"]].rename(columns={"station_id": "candidate_id"})
    iniciales[["x", "y"]] = proyectar(iniciales[["lon", "lat"]].to_numpy())
    separacion = ajustes["separacion_min_m"]
    nuevos = ~finos.candidate_id.isin(iniciales.candidate_id)
    cerca = distancias(finos[["lon", "lat"]].to_numpy(), iniciales[["lon", "lat"]].to_numpy())
    cat = pd.concat([iniciales, finos.loc[nuevos & (cerca.min(axis=1) >= separacion), iniciales.columns]],
                    ignore_index=True)
    conf = conflictos(cat, separacion)
    modelo = CoberturaSeparada(alcance(extremos(viajes), cat, radio), len(viajes), conf)
    k_base = len(base)
    tamanos = set(range(ajustes["estaciones_min"], ajustes["estaciones_max"] + 1, ajustes["paso"])) | {k_base}
    original = list(range(k_base))
    seleccion = {k_base: original}

    red = original.copy()
    while len(red) > min(tamanos):
        o, d = modelo.cuentas(red)
        cubiertos = (o > 0) & (d > 0)
        uo, ud = cubiertos & (o == 1), cubiertos & (d == 1)
        perdida = modelo.Ot @ uo.astype(int) + modelo.Dt @ ud.astype(int) - modelo.At @ (uo & ud).astype(int)
        red.pop(int(np.argmin(perdida[red])))
        if len(red) in tamanos:
            seleccion[len(red)] = red.copy()

    red = original.copy()
    co, cd = modelo.cuentas(red)
    o, d = co > 0, cd > 0
    disponible = modelo.bloqueados(red) == 0
    disponible[red] = False
    while len(red) < max(tamanos):
        ganancia = modelo.ganancia(o, d) + .25 * (modelo.Ot @ (~o).astype(int) + modelo.Dt @ (~d).astype(int))
        j = int(np.argmax(np.where(disponible, ganancia, -np.inf)))
        if not disponible[j]:
            raise ValueError(f"No hay suficientes emplazamientos separados para llegar a {max(tamanos)}.")
        red.append(j)
        disponible[j] = False
        disponible[conf[[j]].indices] = False
        o |= modelo.O[:, [j]].toarray().ravel() > 0
        d |= modelo.D[:, [j]].toarray().ravel() > 0
        if len(red) in tamanos:
            seleccion[len(red)] = red.copy()

    return {k: cat.iloc[sorted(indices)].rename(columns={"candidate_id": "station_id"}).reset_index(drop=True)
            for k, indices in sorted(seleccion.items())}


def prueba(datos):
    slug, criterio, estaciones, viajes, base, radio = datos
    cfg = cargar_config()
    mov = cfg["movilidad"]
    reb, rodeo = mov["rebalanceo_base_patinetes_dia"], mov["factor_rodeo"]
    k = len(estaciones)
    red = Red.de_tabla(estaciones, radio)
    dem = demanda(viajes, red, criterio, rodeo)
    archivo = slug == "r300" and k == len(base)
    if archivo:
        resultado = simular(dem, red, base.stock_inicial, base.anclajes, reb)
        cuantil = None
    else:
        ref = referencia(dem, red.n)
        for cuantil in CUANTILES:
            stock, anclajes = dimensionar(ref, cuantil)
            resultado = simular(dem, red, stock, anclajes, reb)
            if resultado.resumen["pct_atendidos_cubiertos"] >= SERVICIO_OBJETIVO:
                break

    r = resultado.resumen
    destinos = resultado.viajes
    ok = destinos.resultado.eq("atendido").to_numpy()
    assert r["cubiertas"] == dem.cubierto.sum()
    assert r["solicitudes"] == sum(r[f"n_{c}"] for c in ("atendido", "sin_cobertura", "sin_patinete", "sin_anclaje"))
    assert np.array_equal(destinos.trip_id, viajes.trip_id)
    ix = pd.Series(np.arange(red.n), index=red.ids)
    o, d = (ix.loc[destinos.loc[ok, f"estacion_{p}"]].to_numpy() for p in ("origen", "destino"))
    origen, destino = (viajes.loc[ok, cols].to_numpy() for cols in (["lonO", "latO"], ["lonD", "latD"]))
    pie_o = rodeo * haversine_m(origen[:, 1], origen[:, 0], red.lat[o], red.lon[o])
    pie_d = rodeo * haversine_m(destino[:, 1], destino[:, 0], red.lat[d], red.lon[d])
    if "multiplicador" in criterio:
        assert np.all(pie_o + red.entre[o, d] + pie_d < criterio["multiplicador"] * viajes.loc[ok, "dis_m"])
    dias = viajes.tsO.dt.normalize().nunique()
    kwh = viajes.loc[ok, "dis_m"].sum() * cfg["patinete"]["consumo_wh_km"] / 1e6
    medidas = {nombre: r[nombre] for nombre in (
        "flota", "anclajes", "solicitudes", "cubiertas", "n_atendido", "n_sin_cobertura",
        "n_sin_patinete", "n_sin_anclaje", "pct_atendidos_cubiertos", "pct_atendidos_total",
        "patinetes_movidos", "km_rebalanceo")}
    fila = {"criterio": slug, "estaciones": k, "red_t86": k == len(base), "dimensionado_archivado": archivo,
            "cuantil": cuantil, "cumple_servicio_95": r["pct_atendidos_cubiertos"] >= SERVICIO_OBJETIVO,
            "pct_cubiertas": 100 * r["cubiertas"] / r["solicitudes"], **medidas,
            "kwh_dia_bateria": kwh / dias, "p90_pie_origen_m": np.quantile(pie_o, .9) if ok.any() else None,
            "p90_pie_destino_m": np.quantile(pie_d, .9) if ok.any() else None,
            "pct_misma_estacion": 100 * (o == d).mean() if ok.any() else None}
    print(f"{slug} · {k} estaciones · {r['cubiertas']} cubiertos · {r['n_atendido']} atendidos", flush=True)
    return fila, resultado.estaciones.assign(criterio=slug, estaciones=k, red_t86=k == len(base))


def graficas(tabla, slug, etiqueta):
    fig, matr = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
    for eje, series, unidad in zip(matr.flat, (
        [("pct_cubiertas", "Cubiertos"), ("pct_atendidos_total", "Atendidos")],
        [("flota", "Patinetes")], [("anclajes", "Anclajes")], [("kwh_dia_bateria", "Reposición")],
    ), ("% de solicitudes", "Patinetes", "Anclajes", "kWh/día en batería")):
        for (col, nombre), marcador, color in zip(series, ("o", "s"), ("#0072B2", "#D55E00")):
            regular = tabla.loc[~tabla.red_t86]
            eje.plot(regular.estaciones, regular[col], marker=marcador, color=color, label=nombre)
            oficial = tabla.loc[tabla.red_t86]
            eje.scatter(oficial.estaciones, oficial[col], marker="D", s=32,
                        color=color, edgecolor="#101820", zorder=4)
        eje.set(xlabel="Estaciones", ylabel=unidad)
        eje.grid(alpha=.22)
        eje.legend(frameon=False)
    fig.suptitle(f"{etiqueta} · febrero completo\nDiamante: 128 emplazamientos de T86")
    guardar_figura(fig, "movilidad", f"T91_barrido_{slug}")


def comparacion(tabla):
    fig, matr = plt.subplots(2, 3, figsize=(14, 7.5), layout="constrained")
    medidas = [("pct_cubiertas", "Viajes cubiertos (%)"), ("pct_atendidos_total", "Viajes atendidos (%)"),
               ("p90_pie_origen_m", "P90 a pie en origen (m)"), ("flota", "Patinetes"),
               ("anclajes", "Anclajes"), ("kwh_dia_bateria", "kWh/día en batería")]
    estilos = [("300 m", "#0072B2", "o"), ("400 m", "#009E73", "s"),
               ("500 m", "#D55E00", "^"), ("2,5 veces", "#7B4AAA", "x")]
    for eje, (col, unidad) in zip(matr.flat, medidas):
        for (_, serie), (nombre, color, marcador) in zip(tabla.groupby("criterio", sort=False), estilos):
            regular = serie.loc[~serie.red_t86]
            eje.plot(regular.estaciones, regular[col], label=nombre, color=color, marker=marcador, markersize=4)
            oficial = serie.loc[serie.red_t86]
            eje.scatter(oficial.estaciones, oficial[col], marker="D", s=28, color=color, edgecolor="#101820", zorder=4)
        eje.set(xlabel="Estaciones", ylabel=unidad)
    matr[0, 0].legend(frameon=False, loc="lower right")
    fig.suptitle("Criterios de acogida y capacidad · febrero completo\nDiamantes: 128 emplazamientos de T86")
    guardar_figura(fig, "movilidad", "T91_comparacion")


def principal():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--procesos", type=int, default=3)
    args = parser.parse_args()
    conf = cargar_criterios()
    criterios = conf["criterios"]
    radio = criterios["r300"]["radio_m"]
    viajes = viajes_mes()
    base = leer("T32_estaciones").query("network_id == @RED_RECOMENDADA").reset_index(drop=True)
    redes = redes_comunes(viajes, base, conf["barrido"], radio)
    for red in redes.values():
        puntos = red[["lon", "lat"]].to_numpy()
        separaciones = distancias(puntos, puntos)
        np.fill_diagonal(separaciones, np.inf)
        assert separaciones.min() >= conf["barrido"]["separacion_min_m"]
    trabajos = [(slug, criterio, est, viajes, base, radio) for slug, criterio in criterios.items() for est in redes.values()]
    with ProcessPoolExecutor(max_workers=args.procesos) as ex:
        salidas = list(ex.map(prueba, trabajos))
    resultados = pd.DataFrame([fila for fila, _ in salidas])
    ref = resultados.loc[resultados.dimensionado_archivado].iloc[0]
    assert (ref.estaciones, ref.cubiertas, ref.n_atendido, ref.flota, ref.anclajes) == (128, 19719, 18861, 400, 978)
    estaciones = pd.concat([est for _, est in salidas], ignore_index=True)
    for slug, criterio in criterios.items():
        tabla = resultados.loc[resultados.criterio == slug]
        guardar(tabla, f"T91_barrido_{slug}")
        guardar(estaciones.loc[estaciones.criterio == slug], f"T91_estaciones_{slug}")
        exportar("fase1", f"t91_barrido_{slug}", {"criterio": slug, "etiqueta": criterio["etiqueta"], "serie": tabla})
        graficas(tabla, slug, criterio["etiqueta"])
    comparacion(resultados)


if __name__ == "__main__":
    principal()
