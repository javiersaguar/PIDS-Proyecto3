"""T112. ¿Hay una red de menos de 128 estaciones?

La red recomendada (T28, `milp_r300_s375_h11`) tiene 128 estaciones y el modelo completo da
una cota inferior de 124. La red sale del MILP en la vecindad de 150 m, que se paró con una
tolerancia relativa del 1 %: con 128 estaciones esa tolerancia no descarta una red de 127
dentro de la propia vecindad.

Mismo problema que T28 (viajes de febrero, candidatos H3 11, radio de 300 m, separación de
375 m y 84 % de viajes con los dos extremos cubiertos) con tres cambios:

- tolerancia 0 y la restricción «como mucho 127 estaciones», para que el solver solo busque
  redes mejores y pueda demostrar que no las hay;
- vecindades más amplias, sembradas también con la red de 127 de T101 proyectada sobre los
  candidatos H3 11;
- una búsqueda local que quita una estación de la red de 128 y repara.

Uso: `python movilidad/minimo_estaciones.py [--minutos 90] [--casos local vec150 ...]`.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from math import ceil
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_array, vstack
from scipy.spatial import cKDTree

from redes import extremos, guardar, leer
from ubicacion import (OBJETIVO_PCT, RES_AFINADO, SEMILLAS, CoberturaSeparada, alcance, catalogo_fino,
                       conflictos, proyectar, viajes_mes)

RADIO, SEPARACION = 300, 375
RED = "milp_r300_s375_h11"
RED_T101 = "recta_r300_84"
CASOS = {
    # nombre: (semillas, vecindad en m); None es el catálogo completo.
    "vec150": (("origen",), 150),
    "vec150_red": (("origen", "t28", "t101"), 150),
    "vec250": (("origen", "t28", "t101"), 250),
    "completo": ((), None),
}


def preparar():
    mes = viajes_mes()
    cat = catalogo_fino(mes, RES_AFINADO)
    objetivo = ceil(len(mes) * OBJETIVO_PCT / 100)
    return mes, cat, objetivo


def semillas(cat):
    """Puntos de las semillas de la vecindad de T28 (`origen`), de la red de 128 de T28 y de la
    de 127 de T101 (esta, proyectada al candidato H3 11 más próximo), con sus índices."""
    arbol = cKDTree(cat[["x", "y"]].to_numpy())
    est = pd.concat([leer(t) for t in ("T28_ubicacion_estaciones", "T28_ubicacion_afinado_estaciones",
                                        "T28_ubicacion_exacto_estaciones")])
    pts = est.loc[est["network_id"].isin(SEMILLAS[RADIO, SEPARACION]), ["lon", "lat"]].to_numpy()
    t28 = leer("T28_ubicacion_exacto_estaciones").query("network_id == @RED")
    por_id = pd.Series(cat.index, index=cat.candidate_id)
    red = por_id.loc[t28.station_id].tolist()
    t101 = leer("T101_estaciones").query("red_id == @RED_T101")
    _, cerca = arbol.query(proyectar(t101[["lon", "lat"]].to_numpy()))
    return {"origen": proyectar(pts), "t28": cat.loc[red, ["x", "y"]].to_numpy(),
            "t101": cat.loc[list(dict.fromkeys(cerca.tolist())), ["x", "y"]].to_numpy(),
            "indices_t28": red, "indices_t101": list(dict.fromkeys(cerca.tolist()))}


def resolver(modelo, objetivo, cat, k_max, limite_s, nombre=""):
    """MILP de T28 con tolerancia 0 y como mucho `k_max` estaciones."""
    t0 = perf_counter()
    coste, a, lb, ub, ng = modelo._modelo(objetivo, cat, SEPARACION, exacto=True)
    print(f"T112 · {nombre}: modelo de {a.shape[0]} filas y {a.shape[1]} columnas en {perf_counter() - t0:.0f} s", flush=True)
    tope = csr_array(np.r_[np.ones(modelo.m), np.zeros(ng)].reshape(1, -1))
    a, lb, ub = vstack([a, tope]).tocsc(), np.r_[lb, -np.inf], np.r_[ub, k_max]
    res = milp(coste, integrality=np.r_[np.ones(modelo.m), np.zeros(ng)], bounds=Bounds(0, 1),
               constraints=LinearConstraint(a, lb, ub),
               options={"time_limit": limite_s, "mip_rel_gap": 0, "disp": True})
    red = np.flatnonzero(res.x[:modelo.m] > .5).tolist() if res.x is not None else None
    cota = getattr(res, "mip_dual_bound", None)
    return red, cota, res.status, res.message


def caso_milp(argumentos):
    nombre, limite_s = argumentos
    mes, cat, objetivo = preparar()
    origen, vecindad = CASOS[nombre]
    if vecindad is not None:
        s = semillas(cat)
        pts = np.vstack([s[o] for o in origen])
        d, _ = cKDTree(pts).query(cat[["x", "y"]].to_numpy())
        cat = cat.loc[d <= vecindad].reset_index(drop=True)
    modelo = CoberturaSeparada(alcance(extremos(mes), cat, RADIO), len(mes), conflictos(cat, SEPARACION))
    t0 = perf_counter()
    red, cota, estado, mensaje = resolver(modelo, objetivo, cat, 127, limite_s, nombre)
    valida = bool(red) and modelo.cubiertos(red) >= objetivo and not modelo.conf[red][:, red].nnz
    # Estado 0: óptimo (hay red de ≤ 127); 2: inviable, es decir, no hay red de ≤ 127 en estos candidatos.
    return {"caso": nombre, "metodo": "MILP, tolerancia 0, k ≤ 127", "vecindad_m": vecindad,
            "candidatos": len(cat), "k": len(red) if valida else None,
            "cubiertos": modelo.cubiertos(red) if valida else None, "objetivo": objetivo,
            "cota_inferior": None if cota is None or not np.isfinite(cota) else ceil(cota - 1e-6),
            "estado": estado, "mensaje": mensaje, "segundos": round(perf_counter() - t0),
            "estaciones": cat.loc[red, "candidate_id"].tolist() if valida else None}


def caso_local(_):
    """Quita cada estación de la red de 128 y repara con intercambios y voraz."""
    mes, cat, objetivo = preparar()
    modelo = CoberturaSeparada(alcance(extremos(mes), cat, RADIO), len(mes), conflictos(cat, SEPARACION))
    s = semillas(cat)
    t0 = perf_counter()
    mejor = s["indices_t28"]
    t101 = modelo.reparar(s["indices_t101"])
    print(f"T112 · red de T101 en H3 11: {len(t101)} estaciones, {modelo.cubiertos(t101)} de {objetivo}", flush=True)
    for base in (s["indices_t28"], t101):
        for k in range(len(base)):
            red, ok = modelo.minimo(objetivo, [e for j, e in enumerate(base) if j != k])
            if ok and len(red) < len(mejor) and not modelo.conf[red][:, red].nnz:
                mejor = red
                print(f"T112 · búsqueda local: {len(red)} estaciones", flush=True)
    return {"caso": "local", "metodo": "Quitar una estación y reparar", "vecindad_m": None,
            "candidatos": len(cat), "k": len(mejor), "cubiertos": modelo.cubiertos(mejor), "objetivo": objetivo,
            "cota_inferior": None, "estado": None, "mensaje": None, "segundos": round(perf_counter() - t0),
            "estaciones": cat.loc[mejor, "candidate_id"].tolist()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--minutos", type=float, default=90)
    p.add_argument("--casos", nargs="+", default=["local", *CASOS])
    args = p.parse_args()
    trabajos = [(c, args.minutos * 60) for c in args.casos]
    with ProcessPoolExecutor(max_workers=len(trabajos)) as ex:
        filas = list(ex.map(_uno, trabajos))
    tabla = pd.DataFrame(filas)
    estaciones = tabla[["caso", "estaciones"]].explode("estaciones").dropna()
    guardar(tabla.drop(columns="estaciones"), "T112_minimo_estaciones")
    guardar(estaciones.rename(columns={"estaciones": "station_id"}), "T112_minimo_estaciones_red")
    print(tabla.drop(columns="estaciones").to_string())


def _uno(trabajo):
    return caso_local(trabajo) if trabajo[0] == "local" else caso_milp(trabajo)


if __name__ == "__main__":
    main()
