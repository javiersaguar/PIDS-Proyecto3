"""Datos de la vista de estaciones de la web (`#/estaciones`).

Escribe en `frontend/public/estaciones/`:

- `red.json`: las estaciones de la red elegida con su posición ajustada (T28_ubicacion_accesible),
  dirección y foto (T28_estaciones_fichas), parada cercana, patinetes al empezar el mes y
  anclajes (T32), y los parámetros de batería de la simulación.
- `dias/AAAA-MM-DD.json`: la operación de ese día del diseño (128 estaciones y 400 patinetes)
  con la demanda real del dataset y el modelo de consumo A (traza de T45). Lleva el estado de
  cada patinete a las 00:00 (estación, energía y desde cuándo está anclado), los eventos del día
  en orden (salidas, llegadas y rebalanceos), los viajes observados que atiende cada patinete
  (con su origen y destino reales y el patinete de Helbiz que lo hizo) y las solicitudes que no
  se atienden y por qué. Con esto la web reconstruye qué patinetes hay en cada estación a
  cualquier hora y la batería de cada uno, que se recarga de forma lineal mientras está
  anclado (movilidad/bateria.py).

Los tiempos de la traza son la hora local de Roma contada como si fuera UTC (igual que en T45).
Uso: `python movilidad/estaciones_web.py`.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from comun.config import cargar_config  # noqa: E402

MOV = RAIZ / "resultados" / "tablas" / "movilidad"
CONSUMO = RAIZ / "resultados" / "tablas" / "consumo"
RECARGA = RAIZ / "resultados" / "tablas" / "estacion_recarga"
SALIDA = RAIZ / "frontend" / "public" / "estaciones"
PROCESADOS = RAIZ / "datos" / "procesados"
MODELO = "a"
EVENTOS = {"salida": 0, "llegada": 1, "rebalanceo": 2}
RECHAZOS = {"sin_patinete": 0, "sin_anclaje": 1, "sin_cobertura": 2, "sin_bateria": 3}


def texto(x):
    return "" if pd.isna(x) else str(x)


def redondear(x, d=1):
    return None if pd.isna(x) else round(float(x), d)


def estaciones():
    t32 = pd.read_csv(MOV / "T32_estaciones.csv").sort_values("station_id").reset_index(drop=True)
    red_id, = t32["network_id"].unique()
    acc = pd.read_csv(MOV / "T28_ubicacion_accesible.csv").set_index("station_id")
    fichas = pd.read_csv(MOV / "T28_estaciones_fichas.csv", dtype={"codigo_postal": str}).set_index("station_id")
    # Energía que llega a cada estación (T44, red habitual, modelo A) y su papel en la fase 3 (T50).
    energia = pd.read_csv(CONSUMO / "T44_estaciones.csv").query("red == 'habitual' and modelo == @MODELO")
    energia = energia.set_index("station_id")["media_wh_dia"]
    papel = pd.read_csv(RECARGA / "T50_candidatas.csv").set_index("station_id")["papel"]
    assert acc["network_id"].eq(red_id).all() and set(acc.index) == set(t32["station_id"])
    # T32 usa las posiciones ajustadas: la web enseña las mismas.
    assert np.allclose(acc.loc[t32["station_id"], ["lon", "lat"]].to_numpy(), t32[["lon", "lat"]].to_numpy(), atol=1e-7)
    filas = []
    for i, s in t32.iterrows():
        a, f = acc.loc[s["station_id"]], fichas.loc[s["station_id"]]
        foto = None
        if texto(f.get("foto_url")):
            foto = {"url": f["foto_url"], "pagina": f["foto_pagina"], "titulo": texto(f["foto_titulo"]),
                    "autor": texto(f["foto_autor"]), "licencia": texto(f["foto_licencia"]),
                    "fecha": texto(f["foto_fecha"]), "m": redondear(f["foto_m"], 0)}
        filas.append({
            "i": i, "id": s["station_id"], "nombre": f"E{i + 1:03d}",
            "lon": round(float(s["lon"]), 7), "lat": round(float(s["lat"]), 7),
            "lon_original": round(float(a["lon_original"]), 7), "lat_original": round(float(a["lat_original"]), 7),
            "desplazamiento_m": redondear(a["desplazamiento_m"]), "motivo": a["motivo"],
            "lugar": texto(a["tipo_lugar"]), "via": texto(a["via_osm"]),
            "direccion": texto(f["direccion"]), "codigo_postal": texto(f["codigo_postal"]).removesuffix(".0"),
            "direccion_m": redondear(f["direccion_m"], 0),
            "parada": {"nombre": texto(a["parada_cercana"]).title(), "modo": a["parada_cercana_modo"],
                       "lineas": texto(a["parada_cercana_lineas"]).split(), "m": redondear(a["parada_cercana_m"], 0)},
            "patinetes": int(s["stock_inicial"]), "anclajes": int(s["anclajes"]),
            "salidas_mes": int(s["salidas"]), "llegadas_mes": int(s["llegadas"]),
            "foto": foto,
            "kwh_dia": round(float(energia.get(s["station_id"], 0.0)) / 1000, 4),
            "recarga": texto(papel.get(s["station_id"])),
        })
    return red_id, filas


def segundos(ts):
    """Hora local de Roma contada como si fuera UTC, en segundos (la escala de la traza)."""
    return (ts.dt.tz_localize(None) - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")


def viajes_reales(traza, indice):
    """Une cada salida de la traza con el viaje observado que atiende y separa los no atendidos.

    La simulación atiende las solicitudes reales del dataset en orden; cada salida de un
    patinete del diseño es un viaje observado, con su hora de salida y llegada y sus estaciones.
    Se casan por esas cuatro claves (los viajes en grupo, que las repiten, se casan en orden).
    """
    asig = pd.read_parquet(PROCESADOS / "T31_asignacion.parquet")
    limpios = pd.read_parquet(PROCESADOS / "viajes_limpios.parquet",
                              columns=["trip_id", "lonO", "latO", "lonD", "latD"]).set_index("trip_id")
    energia = pd.read_parquet(PROCESADOS / "T43_energia_viaje.parquet",
                              columns=["trip_id", f"energia_wh_{MODELO}"]).set_index("trip_id")
    asig = asig.join(limpios, on="trip_id", validate="one_to_one").join(energia, on="trip_id")
    asig["t0"], asig["t1"] = segundos(asig["tsO"]), segundos(asig["tsD"])
    claves = ["t0", "estacion_origen", "t1", "estacion_destino"]

    ev = traza[traza["evento"].isin(["salida", "llegada"])].sort_values(["unidad", "t"], kind="stable")
    siguiente = ev.groupby("unidad")
    ev = ev.assign(t1=siguiente["t"].shift(-1), estacion_destino=siguiente["estacion_id"].shift(-1),
                   evento_siguiente=siguiente["evento"].shift(-1))
    sal = ev[ev["evento"].eq("salida")].rename(columns={"t": "t0", "estacion_id": "estacion_origen"})
    assert sal["evento_siguiente"].eq("llegada").all()
    sal = sal.astype({"t1": "int64"})
    atendidos = asig[asig["resultado"].eq("atendido")]
    sal["n"] = sal.groupby(claves).cumcount()
    atendidos = atendidos.assign(n=atendidos.groupby(claves).cumcount())
    viajes = sal[["unidad", "n", *claves]].merge(atendidos, on=[*claves, "n"], how="left", validate="one_to_one")
    assert viajes["trip_id"].notna().all() and len(viajes) == len(atendidos)
    viajes["o"] = viajes["estacion_origen"].map(indice)
    viajes["d"] = viajes["estacion_destino"].map(indice)

    rechazos = asig[~asig["resultado"].eq("atendido")].copy()
    rechazos["tipo"] = rechazos["resultado"].map(RECHAZOS)
    assert rechazos["tipo"].notna().all(), rechazos["resultado"].unique()
    # T31 deja vacía la estación cercana cuando está fuera del radio: -1 en la web.
    rechazos["o"] = rechazos["estacion_cercana_origen"].map(indice).fillna(-1)
    rechazos["d"] = rechazos["estacion_cercana_destino"].map(indice).fillna(-1)
    con_estaciones = rechazos["resultado"].isin(["sin_patinete", "sin_anclaje"])
    assert rechazos.loc[con_estaciones, ["o", "d"]].ge(0).all().all()
    return viajes.sort_values("t0", kind="stable"), rechazos.sort_values("t0", kind="stable")


def fila_viaje(r, inicio):
    return [int(r.t0 - inicio), int(r.t1 - inicio), int(r.unidad), int(r.o), int(r.d), int(r.trip_id), str(r.idS),
            round(float(r.lonO), 6), round(float(r.latO), 6), round(float(r.lonD), 6), round(float(r.latD), 6),
            round(float(r.dis_m)), int(r.tt_s), round(float(r.acceso_pie_origen_m)),
            round(float(r.acceso_pie_destino_m)), round(float(getattr(r, f"energia_wh_{MODELO}")), 2)]


def fila_rechazo(r, inicio):
    return [int(r.t0 - inicio), int(r.tipo), int(r.o), int(r.d), int(r.trip_id), str(r.idS),
            round(float(r.lonO), 6), round(float(r.latO), 6), round(float(r.lonD), 6), round(float(r.latD), 6),
            round(float(r.dis_m)), round(float(r.dist_cercana_origen_m)), round(float(r.dist_cercana_destino_m))]


def dias(traza, salida, viajes, rechazos):
    traza = traza.sort_values(["t", "unidad"], kind="stable")
    t0, t1 = traza["t"].min(), traza["t"].max()
    unidades = np.sort(traza["unidad"].unique())
    fechas = []
    for inicio in range(int(t0), int(t1), 86400):
        fin = inicio + 86400
        fecha = pd.Timestamp(inicio, unit="s").date().isoformat()
        antes = traza[traza["t"] <= inicio].groupby("unidad").tail(1).set_index("unidad")
        estado = []
        for u in unidades:
            e = antes.loc[u]
            # Si su último evento es una salida, el patinete está en un viaje que acaba ese día.
            anclada = e["evento"] != "salida"
            estado.append([int(u), int(e["estacion"]) if anclada else -1, round(float(e["energia_wh"]), 2),
                           int(e["t"] - inicio) if anclada else 0])
        dia = traza[(traza["t"] > inicio) & (traza["t"] < fin) & traza["evento"].isin(EVENTOS)]
        if inicio == t0:
            dia = pd.concat([traza[(traza["t"] == inicio) & traza["evento"].isin(EVENTOS)], dia])
        eventos = [[int(r.t - inicio), int(r.unidad), EVENTOS[r.evento], int(r.estacion), round(float(r.energia_wh), 2)]
                   for r in dia.itertuples()]
        # Viajes que salen ese día y los que salieron antes y aún no han llegado a las 00:00.
        v = viajes[(viajes["t1"] > inicio) & (viajes["t0"] < fin)]
        r = rechazos[(rechazos["t0"] >= inicio) & (rechazos["t0"] < fin)]
        de_hoy = v["t0"].ge(inicio)
        assert de_hoy.sum() == int((dia["evento"] == "salida").sum())
        (salida / f"{fecha}.json").write_text(json.dumps({
            "fecha": fecha, "estado": estado, "eventos": eventos,
            "viajes": [fila_viaje(x, inicio) for x in v.itertuples()],
            "rechazos": [fila_rechazo(x, inicio) for x in r.itertuples()],
        }, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        fechas.append({"fecha": fecha, "viajes": int(de_hoy.sum()),
                       "rebalanceos": int((dia["evento"] == "rebalanceo").sum()),
                       "solicitudes": int(de_hoy.sum()) + len(r),
                       **{f"sin_{k}": int(r["tipo"].eq(n).sum()) for k, n in
                          (("patinete", 0), ("anclaje", 1), ("cobertura", 2))}})
    return fechas


def main():
    cfg = cargar_config()["patinete"]
    red_id, est = estaciones()
    traza = pd.read_csv(CONSUMO / "T45_traza.csv.gz").query("modelo == @MODELO")
    ids = traza.drop_duplicates("estacion").set_index("estacion")["estacion_id"]
    assert all(ids[e["i"]] == e["id"] for e in est if e["i"] in ids.index)
    resultados = pd.read_csv(CONSUMO / "T45_resultados.csv").query("modelo == @MODELO")
    reserva, = resultados["reserva_pct"].unique()
    (SALIDA / "dias").mkdir(parents=True, exist_ok=True)
    viajes, rechazos = viajes_reales(traza, {e["id"]: e["i"] for e in est})
    fechas = dias(traza, SALIDA / "dias", viajes, rechazos)
    red = {
        "red": red_id, "modelo_consumo": MODELO, "flota": int(traza["unidad"].nunique()),
        "anclajes": sum(e["anclajes"] for e in est),
        "bateria_wh": float(cfg["bateria_wh"]), "horas_recarga": float(cfg["tiempo_recarga_h"]),
        "reserva_pct": float(reserva), "dias": fechas, "estaciones": est,
        "fuentes": {
            "direcciones": "OpenStreetMap (© OpenStreetMap contributors, ODbL)",
            "fotos": "Wikimedia Commons (autor y licencia en cada foto)",
            "paradas": "GTFS de Roma Mobilità",
        },
    }
    (SALIDA / "red.json").write_text(json.dumps(red, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(est)} estaciones, {len(fechas)} días, {sum(f['viajes'] for f in fechas)} viajes")


if __name__ == "__main__":
    main()
