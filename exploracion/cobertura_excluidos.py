"""Cobertura de la red fija sobre los viajes que T10 excluye, por regla de exclusión.

Solo es una comprobación: el diseño y el dimensionado siguen usando los viajes elegibles.
Cada excluido cuenta en la primera regla que incumple, en el orden del embudo de T10.
Un viaje está cubierto si su origen y su destino tienen estación a 300 m o menos en línea
recta; se marca aparte si la estación más cercana es la misma en los dos extremos, porque
entonces el viaje no saca el patinete del área de esa estación.

Uso, desde la raíz del repositorio:  python exploracion/cobertura_excluidos.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / c) for c in ("", "movilidad", "estacion_recarga", "exploracion")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from auditoria_limpieza import estaciones_referencia  # noqa: E402
from comun.config import ruta  # noqa: E402
from comun.geo import haversine_m  # noqa: E402
from comun.limpieza import leer_bruto, limpiar  # noqa: E402
from redes import distancias, extremos  # noqa: E402

RADIO_M = 300


def calcular() -> tuple[pd.DataFrame, pd.DataFrame]:
    viajes, embudo, _ = limpiar(leer_bruto(ruta("csv_bruto")))
    estaciones = estaciones_referencia()
    dist = distancias(extremos(viajes), estaciones[["lon", "lat"]])
    origen, destino = np.split(dist.min(axis=1) <= RADIO_M, 2)
    mas_cercana_o, mas_cercana_d = np.split(dist.argmin(axis=1), 2)
    viajes = viajes.assign(
        cubierto=origen & destino,
        misma_estacion=origen & destino & (mas_cercana_o == mas_cercana_d),
        recta_m=haversine_m(viajes.latO, viajes.lonO, viajes.latD, viajes.lonD),
        regla=viajes.motivo.str.split(";").str[0],
    )
    excluidos = viajes[~viajes.elegible]
    elegibles = viajes[viajes.elegible]

    orden = [r for r in embudo.regla if r in set(excluidos.regla)]
    grupos = [(r, excluidos[excluidos.regla.eq(r)]) for r in orden]
    grupos += [("excluidos", excluidos), ("elegibles", elegibles), ("todos", viajes)]
    filas = []
    for nombre, g in grupos:
        filas.append({
            "grupo": nombre,
            "viajes": len(g),
            "cubiertos": int(g.cubierto.sum()),
            "pct_cubiertos": 100 * g.cubierto.mean(),
            "cubiertos_misma_estacion": int(g.misma_estacion.sum()),
            "pct_misma_estacion_de_cubiertos": 100 * g.misma_estacion.sum() / max(g.cubierto.sum(), 1),
            "recta_mediana_m": float(g.recta_m.median()),
            "duracion_mediana_s": float(g.tt_s.median()),
        })
    detalle = pd.DataFrame(filas)
    if detalle.loc[detalle.grupo.isin(orden), "viajes"].sum() != embudo.excluidos.sum():
        raise ValueError("Los excluidos por regla no cuadran con el embudo de T10.")

    n_ele, c_ele = len(elegibles), int(elegibles.cubierto.sum())
    n_exc, c_exc = len(excluidos), int(excluidos.cubierto.sum())
    distintos = excluidos.cubierto & ~excluidos.misma_estacion
    resumen = {
        "cobertura_elegibles_pct": 100 * c_ele / n_ele,
        "cobertura_todos_pct": 100 * (c_ele + c_exc) / (n_ele + n_exc),
        "excluidos": n_exc,
        "excluidos_cubiertos": c_exc,
        "excluidos_misma_estacion": int(excluidos.misma_estacion.sum()),
        "excluidos_estaciones_distintas": int(distintos.sum()),
        "elegibles_misma_estacion_pct": 100 * elegibles.misma_estacion.sum() / c_ele,
    }
    return detalle, pd.DataFrame({"clave": list(resumen), "valor": list(resumen.values())})


def main() -> None:
    detalle, resumen = calcular()
    carpeta = RAIZ / "resultados" / "tablas" / "exploracion"
    detalle.to_csv(carpeta / "T10_cobertura_excluidos.csv", index=False, float_format="%.6f")
    resumen.to_csv(carpeta / "T10_cobertura_excluidos_resumen.csv", index=False, float_format="%.6f")
    print(detalle.to_string(index=False))
    print(resumen.to_string(index=False))


if __name__ == "__main__":
    main()
