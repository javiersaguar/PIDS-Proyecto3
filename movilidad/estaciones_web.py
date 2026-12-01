"""Datos de la vista de estaciones de la web (`#/estaciones`).

Escribe en `frontend/public/estaciones/`:

- `red.json`: las estaciones de la red elegida con su posición ajustada (T28_ubicacion_accesible),
  dirección y foto (T28_estaciones_fichas), parada cercana, patinetes al empezar el mes y
  anclajes (T32), y los parámetros de batería de la simulación.
- `dias/AAAA-MM-DD.json`: la simulación de ese día con el modelo de consumo A (traza de T45).
  Lleva el estado de cada patinete a las 00:00 (estación, energía y desde cuándo está anclado)
  y los eventos del día en orden: salidas, llegadas y rebalanceos. Con esto la web reconstruye
  qué patinetes hay en cada estación a cualquier hora y la batería de cada uno, que se recarga
  de forma lineal mientras está anclado (movilidad/bateria.py).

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
SALIDA = RAIZ / "frontend" / "public" / "estaciones"
MODELO = "a"
EVENTOS = {"salida": 0, "llegada": 1, "rebalanceo": 2}


def texto(x):
    return "" if pd.isna(x) else str(x)


def redondear(x, d=1):
    return None if pd.isna(x) else round(float(x), d)


def estaciones():
    t32 = pd.read_csv(MOV / "T32_estaciones.csv").sort_values("station_id").reset_index(drop=True)
    red_id, = t32["network_id"].unique()
    acc = pd.read_csv(MOV / "T28_ubicacion_accesible.csv").set_index("station_id")
    fichas = pd.read_csv(MOV / "T28_estaciones_fichas.csv", dtype={"codigo_postal": str}).set_index("station_id")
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
        })
    return red_id, filas


def dias(traza, salida):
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
        (salida / f"{fecha}.json").write_text(
            json.dumps({"fecha": fecha, "estado": estado, "eventos": eventos}, separators=(",", ":")), encoding="utf-8")
        fechas.append({"fecha": fecha, "viajes": int((dia["evento"] == "salida").sum()),
                       "rebalanceos": int((dia["evento"] == "rebalanceo").sum())})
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
    fechas = dias(traza, SALIDA / "dias")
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
