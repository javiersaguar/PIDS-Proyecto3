"""Revisa uno a uno los viajes que T10 excluye solo por ir a menos de 2 km/h.

Los viajes con desplazamiento confirmado por el historial del patinete cuentan para saber
dónde hace falta estación (cobertura). No entran en el inventario, la flota ni el consumo,
porque no se sabe cuánto tiempo estuvieron en marcha.

Uso, desde la raíz del repositorio:  python exploracion/rescate_lentos.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / c) for c in ("", "movilidad", "estacion_recarga", "exploracion")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from auditoria_limpieza import RESCATE, contextualizar, dictamen, estaciones_referencia  # noqa: E402
from comun.config import ruta  # noqa: E402
from comun.limpieza import leer_bruto, limpiar  # noqa: E402
from redes import distancias, extremos  # noqa: E402

RADIO_M = 300
# Mismo mínimo que usa la limpieza para hablar de desplazamiento (dis_min_m).
RECTA_MIN_M = 100

GRUPOS = {
    "A": "Acaba a menos de 100 m de donde empezó: no se puede saber si fue un viaje",
    "B": "Desplazamiento confirmado por el viaje anterior y el siguiente: cuenta para ubicación",
    "C": "Desplazamiento confirmado solo por un viaje vecino: se mantiene excluido",
    "D": "Desplazamiento sin confirmar: se mantiene excluido",
}


def revisar() -> tuple[pd.DataFrame, pd.DataFrame]:
    viajes = contextualizar(limpiar(leer_bruto(ruta("csv_bruto")))[0])
    estaciones = estaciones_referencia()
    dist = distancias(extremos(viajes), estaciones[["lon", "lat"]])
    origen, destino = np.split(dist.min(axis=1) <= RADIO_M, 2)
    cubierto = pd.Series(origen & destino, index=viajes.index)

    lentos = viajes[viajes.motivo.eq("vel_baja")].copy()
    apoyos = lentos.anterior_apoya.astype(int) + lentos.siguiente_apoya.astype(int)
    lentos["grupo"] = np.select(
        [lentos.recta_m < RECTA_MIN_M, apoyos == 2, apoyos == 1], ["A", "B", "C"], default="D",
    )
    lentos["decision"] = lentos.grupo.map(GRUPOS)
    lentos["duracion_min"] = lentos.tt_s / 60
    lentos["cubierto_300m"] = cubierto[lentos.index]

    elegibles = viajes.elegible
    rescatados = lentos.index[lentos.grupo.eq("B")]
    antes, n_antes = int(cubierto[elegibles].sum()), int(elegibles.sum())
    despues = antes + int(cubierto[rescatados].sum())
    n_despues = n_antes + len(rescatados)
    # Cortos plausibles de la auditoría (duración o distancia): se cuentan, no se añaden.
    excluidos = viajes[~viajes.elegible]
    cortos = excluidos.index[[dictamen(f, 75) in RESCATE for f in excluidos.itertuples()]]
    cob_cortos = 100 * (antes + int(cubierto[cortos].sum())) / (n_antes + len(cortos))
    resumen = {
        "cortos_plausibles": len(cortos),
        "cobertura_con_cortos_pct": cob_cortos,
        "lentos": len(lentos),
        **{f"grupo_{g.lower()}": int(lentos.grupo.eq(g).sum()) for g in GRUPOS},
        "rescatados_cubiertos": int(cubierto[rescatados].sum()),
        "rescatados_duracion_min": float(lentos.loc[rescatados, "duracion_min"].median()),
        "viajes_ubicacion": n_despues,
        "cobertura_antes_pct": 100 * antes / n_antes,
        "cobertura_despues_pct": 100 * despues / n_despues,
    }
    columnas = ["trip_id", "grupo", "decision", "tsO", "tsD", "duracion_min", "dis_m", "recta_m",
                "vel_kmh", "anterior_apoya", "siguiente_apoya", "cubierto_300m"]
    detalle = lentos.reset_index()[columnas].sort_values(["grupo", "trip_id"])
    return detalle, pd.DataFrame({"clave": list(resumen), "valor": list(resumen.values())})


def main() -> None:
    detalle, resumen = revisar()
    carpeta = RAIZ / "resultados" / "tablas" / "exploracion"
    detalle.to_csv(carpeta / "T10_lentos_revisados.csv", index=False, float_format="%.2f")
    resumen.to_csv(carpeta / "T10_lentos_resumen.csv", index=False, float_format="%.6f")
    print(resumen.to_string(index=False))


if __name__ == "__main__":
    main()
