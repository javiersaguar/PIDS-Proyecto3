"""Curva de cobertura frente a estaciones a 300 m (T26, complemento).

Para cada nivel de cobertura de viajes con ambos extremos cubiertos (50 a 95 % en pasos
de 5 %) sobre todo febrero, calcula el número de estaciones con el mismo procedimiento que T26: solución
inicial voraz, intercambios de una estación y MILP con límite de tiempo.

Los valores son soluciones factibles, no óptimos demostrados (ver la columna `cota_k`).
El codo se busca con un criterio fijado de antemano: el nivel más alejado de la recta que
une el primer y el último punto de la curva.

Uso (desde la raíz del repositorio): python movilidad/T26_curva_codo.py
"""

import time
from math import ceil

import numpy as np
import pandas as pd

from comun.config import carpeta_tablas
from redes import CoberturaOD, Problema, RADIOS

RADIO = 300
LIMITE_S = 10
NIVELES = range(50, 100, 5)


def curva(p, radio):
    modelo = CoberturaOD(p, radio)
    prefijo, cobertura_prefijo = modelo.voraz()
    n_viajes = len(p.viajes)
    filas = []
    for pct in NIVELES:
        obj = ceil(n_viajes * pct / 100)
        inicio = time.perf_counter()
        factibles = np.flatnonzero(cobertura_prefijo >= obj)
        if not len(factibles):
            filas.append({"radio_m": radio, "viajes_mes": n_viajes, "pct_objetivo": pct,
                          "objetivo_viajes": obj, "k_milp": None})
            continue
        k = int(factibles[0]) + 1
        semilla = prefijo[:k]
        for nuevo_k in range(k - 1, max(k - 9, 0), -1):
            tentativa = modelo.intercambiar(prefijo[:nuevo_k])
            if modelo.cubiertos(tentativa) >= obj:
                semilla = tentativa
        elegida, solver = modelo.resolver(semilla, LIMITE_S, objetivo=obj)
        medidas = p.medir(elegida, radio)
        filas.append({
            "radio_m": radio, "viajes_mes": n_viajes, "pct_objetivo": pct, "objetivo_viajes": obj, "k_voraz": k,
            "k_milp": len(elegida), "viajes_cubiertos": medidas["viajes_cubiertos"],
            "pct_viajes_cubiertos": 100 * medidas["viajes_cubiertos"] / n_viajes,
            "cota_k": solver.get("cota_obj"), "origen_solucion": solver.get("origen_solucion"),
            "segundos": round(time.perf_counter() - inicio, 1),
        })
    return pd.DataFrame(filas)


def codo(tabla):
    """Nivel de cobertura más alejado de la recta entre el primero y el último punto."""
    factibles = tabla.dropna(subset=["k_milp", "pct_viajes_cubiertos"])
    x = factibles["pct_viajes_cubiertos"].to_numpy()
    y = factibles["k_milp"].to_numpy(float)
    if len(x) < 3 or x[0] == x[-1]:
        return None
    recta = y[0] + (y[-1] - y[0]) * (x - x[0]) / (x[-1] - x[0])
    return int(factibles["pct_objetivo"].iloc[np.argmin(y - recta)])


if __name__ == "__main__":
    assert RADIO in RADIOS, "El radio debe estar en movilidad.radios_acceso_m"
    p = Problema.del_mes()
    tabla = curva(p, RADIO)
    destino = carpeta_tablas("movilidad") / f"T26_curva_codo_r{RADIO}.csv"
    tabla.to_csv(destino, index=False, lineterminator="\n", float_format="%.6f")
    print(tabla[["pct_objetivo", "k_milp", "pct_viajes_cubiertos", "cota_k", "segundos"]].round(2).to_string(index=False))
    nivel = codo(tabla)
    print(f"Codo (criterio fijado): {nivel} %" if nivel is not None else "Codo: datos insuficientes")
    print(f"Guardado en {destino}")
