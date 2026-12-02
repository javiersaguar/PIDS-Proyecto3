"""Revisa las exclusiones de T10 y ensaya su efecto en la red fija de T39.

Ejecutar desde la raíz con PYTHONPATH=".;movilidad;estacion_recarga".
Las filas con coordenadas se guardan en datos/procesados, fuera de Git.
"""

import numpy as np
import pandas as pd

from acogida import cargar_criterios, demanda
from comun.config import cargar_config, ruta
from comun.encadenados import pares_consecutivos
from comun.geo import haversine_m
from comun.limpieza import leer_bruto, limpiar
from inventario import Demanda, Red, simular
from redes import distancias, extremos


INTEGRIDAD = (
    "nulos", "duplicado", "tiempos_incoherentes", "velocidad_incoherente",
    "precio_incoherente", "fuera_de_zona", "solape",
)

MOTIVOS = {
    "integridad": "Revisar el campo incoherente antes de usarlo",
    "velocidad_extrema": "Tiempo y distancia incompatibles con un trayecto ordinario en patinete",
    "velocidad_limite": "Desplazamiento probable; velocidad próxima al límite de diseño",
    "multidia": "Cierre de al menos un día; hora de devolución no interpretable",
    "largo_od": "Desplazamiento corroborado; cierre largo de duración incierta",
    "largo_dudoso": "Cierre largo con evidencia insuficiente para reconstruir el viaje",
    "lento_od": "Extremos compatibles con un desplazamiento; modo o tiempo activo inciertos",
    "lento_dudoso": "Velocidad lenta y evidencia insuficiente de un viaje de usuario",
    "casi_inmovil": "Ambas distancias muy pequeñas; conservar como sesión o intento",
    "reintento": "Casi inmóvil y seguido de un viaje elegible del mismo equipo en 5 min",
    "corto_autonomo": "Distancia y velocidad compatibles con un viaje corto",
    "corto_corroborado": "Desplazamiento corto corroborado por el historial del mismo patinete",
    "corto_dudoso": "Desplazamiento pequeño o recorrido circular sin corroboración suficiente",
}


def contextualizar(viajes):
    """Compara extremos con los vecinos inmediatos en la secuencia completa."""
    revisados = viajes.set_index("trip_id")
    pares = pares_consecutivos(viajes)
    revisados["recta_m"] = haversine_m(revisados.latO, revisados.lonO, revisados.latD, revisados.lonD)
    for lado, clave, extremo in (
        ("anterior", "b", "D"), ("siguiente", "a", "O"),
    ):
        par = pares.set_index(f"trip_id_{clave}").reindex(revisados.index)
        ids = par["trip_id_a" if clave == "b" else "trip_id_b"]
        lat = ids.map(revisados[f"lat{extremo}"])
        lon = ids.map(revisados[f"lon{extremo}"])
        salto = par["salto_m"]
        otro_extremo = haversine_m(lat, lon, revisados[f"lat{extremo}"], revisados[f"lon{extremo}"])
        elegible = ids.map(revisados.elegible).eq(True)
        revisados[f"{lado}_id"] = ids.astype("Int64")
        revisados[f"{lado}_salto_m"] = salto
        revisados[f"{lado}_pausa_s"] = par["pausa_s"]
        revisados[f"{lado}_otro_extremo_m"] = otro_extremo
        revisados[f"{lado}_elegible"] = elegible
        revisados[f"{lado}_apoya"] = (
            elegible & par["pausa_s"].between(0, 86400) & salto.le(50) & (otro_extremo - salto >= 25)
        )
    return revisados


def dictamen(r, umbral_corto_m=75):
    """Decisión por fila con el corte principal y cortes vecinos para sensibilidad."""
    if set(r.motivo.split(";")).intersection(INTEGRIDAD):
        return "integridad"
    apoyo = r.anterior_apoya or r.siguiente_apoya
    doble = r.anterior_apoya and r.siguiente_apoya
    minimo = r.recta_m < 15 and r.dis_m < 25
    if r.vel_kmh > 25:
        # Tolerancia solo para OD en sensibilidad. La velocidad geodésica
        # es una cota inferior de la velocidad media en movimiento.
        if r.vel_kmh <= 26 and 3.6 * r.recta_m / r.tt_s <= 25 and r.recta_m >= 100 and apoyo:
            return "velocidad_limite"
        return "velocidad_extrema"
    if r.tt_s >= 86400:
        return "multidia"
    if r.tt_s > 7200:
        if (doble and r.recta_m >= 150) or (apoyo and r.recta_m >= 500):
            return "largo_od"
        return "largo_dudoso"
    if minimo:
        if r.siguiente_elegible and 0 <= r.siguiente_pausa_s <= 300 and r.siguiente_salto_m <= 30:
            return "reintento"
        return "casi_inmovil"
    if r.vel_kmh < 2:
        if (doble and r.recta_m >= 100) or (apoyo and r.recta_m >= 150):
            return "lento_od"
        return "lento_dudoso"
    if r.tt_s >= 20 and r.recta_m >= umbral_corto_m and r.dis_m >= 100:
        return "corto_autonomo"
    if r.tt_s >= 20 and ((apoyo and r.recta_m >= umbral_corto_m - 15)
                        or (doble and r.recta_m >= umbral_corto_m - 30)):
        return "corto_corroborado"
    return "corto_dudoso"


RESCATE = {"corto_autonomo", "corto_corroborado"}
SOLO_OD = {"velocidad_limite", "lento_od", "largo_od"}


def sensibilidad(viajes, excluidos, permisivos):
    cfg = cargar_config()
    estaciones = pd.read_csv(ruta("tablas") / "movilidad" / "T39_estaciones.csv")
    estaciones = estaciones.loc[estaciones.red.eq("habitual") & estaciones.periodo.eq("mes")]
    estaciones = estaciones.sort_values("station_id")
    red = Red.de_tabla(estaciones, 300)
    dist = distancias(extremos(viajes), estaciones[["lon", "lat"]])
    o, d = np.split(dist.min(axis=1) <= red.radio, 2)
    cercana_o, cercana_d = np.split(dist.argmin(axis=1), 2)
    base = viajes.elegible
    rescate = excluidos.dictamen.isin(RESCATE).reindex(viajes.index, fill_value=False)
    solo_od = excluidos.dictamen.isin(SOLO_OD).reindex(viajes.index, fill_value=False)
    casos = [
        ("T10 publicada", base, True),
        ("Rescate estricto", base | excluidos.dictamen_estricto.isin(RESCATE).reindex(viajes.index, fill_value=False), True),
        ("Rescate propuesto", base | rescate, True),
        ("Rescate amplio", base | excluidos.dictamen_amplio.isin(RESCATE).reindex(viajes.index, fill_value=False), True),
        ("Rescate con casos solo OD", base | rescate | solo_od, False),
        ("Permisiva de T10", permisivos, True),
    ]
    filas = []
    for nombre, mascara, simular_inventario in casos:
        muestra = viajes.loc[mascara].reset_index()
        cubiertos = (o & d & mascara.to_numpy()).sum()
        altas = (mascara & ~base).to_numpy()
        n = len(muestra)
        fila = {
            "escenario": nombre, "solicitudes": n, "viajes_anadidos": int(altas.sum()),
            "viajes_retirados": int((base & ~mascara).sum()), "cubiertos": cubiertos,
            "anadidos_cubiertos": int((o & d & altas).sum()),
            "anadidos_cubiertos_misma_mas_cercana": int((o & d & altas & (cercana_o == cercana_d)).sum()),
            "cobertura_viajes_pct": 100 * cubiertos / n,
            "cobertura_extremos_pct": 50 * (o[mascara].sum() + d[mascara].sum()) / n,
        }
        if simular_inventario:
            res = simular(
                Demanda.de_viajes(muestra, red), red,
                estaciones.stock_inicial.to_numpy(int), estaciones.anclajes.to_numpy(int),
                cfg["movilidad"]["rebalanceo_base_patinetes_dia"],
            )
            resumen = res.resumen
            if resumen["cubiertas"] != cubiertos:
                raise ValueError(f"No coincide la cobertura del simulador en {nombre}.")
            atendidos = muestra.trip_id.isin(res.viajes.loc[res.viajes.resultado.eq("atendido"), "trip_id"])
            atendidos_nuevos = atendidos & ~muestra.elegible
            fila.update(
                atendidos=resumen["n_atendido"],
                anadidos_atendidos=int(atendidos_nuevos.sum()),
                atendidos_pct_cubiertos=100 * resumen["n_atendido"] / cubiertos,
                sin_patinete=resumen["n_sin_patinete"], sin_anclaje=resumen["n_sin_anclaje"],
                energia_bateria_atendidos_kwh=muestra.loc[atendidos, "dis_m"].sum()
                * cfg["patinete"]["consumo_wh_km"] / 1e6,
                importe_atendidos_eur=muestra.loc[atendidos, "price_eur"].sum(),
            )
        filas.append(fila)
    datos = pd.DataFrame(filas)
    excluidos["origen_cubierto_300m"] = o[~base]
    excluidos["destino_cubierto_300m"] = d[~base]
    excluidos["misma_estacion_mas_cercana"] = (o & d & (cercana_o == cercana_d))[~base]
    recuperados = viajes.loc[rescate].reset_index()
    relativo = demanda(recuperados, red, cargar_criterios()["criterios"]["x25"], cfg["movilidad"]["factor_rodeo"])
    pares_distintos = [
        any(
            origen != destinos[k]
            for j, origen in enumerate(origenes)
            for k in relativo.destinos_compatibles(i, j, range(len(destinos)))
        )
        for i, (origenes, destinos) in enumerate(zip(relativo.opc_o, relativo.opc_d))
    ]
    for campo, valores in (("entra_x25", relativo.cubierto), ("entra_x25_estaciones_distintas", pares_distintos)):
        excluidos[campo] = pd.Series(valores, index=recuperados.trip_id, dtype="boolean")
    return datos


def main():
    bruto = leer_bruto(ruta("csv_bruto"))
    viajes, embudo, _ = limpiar(bruto)
    permisivos = limpiar(bruto, "permisiva")[0].set_index("trip_id").elegible
    viajes = contextualizar(viajes)
    excluidos = viajes.loc[~viajes.elegible].copy()
    excluidos["linea_csv"] = excluidos.index + 2
    excluidos["entra_permisiva"] = permisivos.loc[excluidos.index]
    for columna, umbral in (("dictamen", 75), ("dictamen_estricto", 90), ("dictamen_amplio", 60)):
        excluidos[columna] = [dictamen(fila, umbral) for fila in excluidos.itertuples()]
    excluidos["evidencia"] = excluidos.dictamen.map(MOTIVOS)
    excluidos["uso_propuesto"] = np.select(
        [excluidos.dictamen.isin(RESCATE), excluidos.dictamen.isin(SOLO_OD)],
        ["rescate", "sensibilidad OD"], default="fuera de la demanda principal",
    )
    excluidos["vel_recta_kmh"] = 3.6 * excluidos.recta_m / excluidos.tt_s
    if len(excluidos) != embudo.excluidos.sum() or not excluidos.index.is_unique:
        raise ValueError("El detalle de exclusiones no cuadra con el embudo de T10.")
    impacto = sensibilidad(viajes, excluidos, permisivos)
    columnas = [
        "linea_csv", "motivo", "uso_propuesto", "dictamen", "evidencia", "idS", "tsO", "tsD",
        "tt_s", "dis_m", "recta_m", "vel_kmh", "vel_recta_kmh", "price_eur",
        "lonO", "latO", "lonD", "latD",
        "anterior_id", "anterior_pausa_s", "anterior_salto_m", "anterior_otro_extremo_m",
        "anterior_elegible", "anterior_apoya",
        "siguiente_id", "siguiente_pausa_s", "siguiente_salto_m", "siguiente_otro_extremo_m",
        "siguiente_elegible", "siguiente_apoya", "origen_cubierto_300m", "destino_cubierto_300m",
        "misma_estacion_mas_cercana",
        "entra_x25", "entra_x25_estaciones_distintas", "entra_permisiva", "dictamen_estricto", "dictamen_amplio",
    ]
    destino = ruta("viajes_limpios").parent
    destino.mkdir(parents=True, exist_ok=True)
    excluidos[columnas].to_csv(destino / "T10_auditoria_excluidos.csv", encoding="utf-8-sig",
                             sep=";", decimal=",", float_format="%.6f", lineterminator="\n")
    impacto.to_csv(destino / "T10_auditoria_impacto.csv", index=False, encoding="utf-8-sig",
                   sep=";", decimal=",", float_format="%.6f", lineterminator="\n")
    print(pd.crosstab(excluidos.motivo, excluidos.dictamen).to_string())
    print("\n" + impacto.round(4).to_string(index=False))
    print("\nAcogida relativa de los rescatados:", excluidos[["entra_x25", "entra_x25_estaciones_distintas"]].sum().to_dict())


if __name__ == "__main__":
    main()
