"""Carga inmediata frente a carga con el sol y una reserva de patinetes listos (T56).

Usa la simulación acoplada de movilidad y baterías de T45 (`movilidad/inventario.py` y
`movilidad/bateria.py`) con la misma red, stock, anclajes, reserva de batería y energía por
viaje. Solo cambia la política de carga:

- `anclaje` (inmediata, la de T45): el patinete carga desde que llega hasta llenarse.
- `sol`: solo carga con el sol por encima de la altura de T50.
- `sol_reserva`: carga con el sol, pero si la estación se queda con menos de `listos_min`
  patinetes listos (carga ≥ `listo_pct`) o el patinete lleva más de `espera_max_h` esperando,
  carga ya, con o sin sol, hasta llenarse o salir.

De cada simulación salen los viajes rechazados por batería, la energía pendiente al cierre y
los tramos de carga, que se convierten en kWh AC por hora para el balance de T54.
"""

import hashlib
import sys
from functools import cache

import numpy as np
import pandas as pd

from comun.config import RAIZ, cargar_config, carpeta_tablas, ruta
from demanda import altura_solar, cargar_ajustes

sys.path.append(str(RAIZ / "movilidad"))
sys.path.append(str(RAIZ / "consumo"))
from bateria import Carga  # noqa: E402
from inventario import Demanda, Red, simular  # noqa: E402

TABLAS_MOV = carpeta_tablas("movilidad")
TABLAS_CON = carpeta_tablas("consumo")
PROCESADOS = ruta("viajes_limpios").parent
ROMA = "Europe/Rome"


def ajustes():
    return cargar_ajustes()["carga_solar"]


@cache
def entradas(modelo="a"):
    """Red de referencia, viajes de febrero y energía por viaje, como en T45."""
    from ajustes import viajes_del_mes
    est = pd.read_csv(TABLAS_MOV / "T32_estaciones.csv", dtype={"station_id": str}).sort_values("station_id")
    finalistas = pd.read_csv(TABLAS_MOV / "T28_finalistas.csv")
    elegida = finalistas.loc[finalistas["rol"].eq("recomendada")].iloc[0]
    assert est["network_id"].eq(elegida["network_id"]).all()
    red = Red.de_tabla(est, elegida["radio_m"])
    v = viajes_del_mes()
    energia = pd.read_parquet(PROCESADOS / "T43_energia_viaje.parquet", columns=["trip_id", f"energia_wh_{modelo}"])
    wh = energia.set_index("trip_id").loc[v["trip_id"], f"energia_wh_{modelo}"].to_numpy(float)
    import ajustes as ajustes_consumo
    caso = ajustes_consumo.cargar_ajustes()["analisis"]["reserva_t35"]
    reserva, = pd.read_csv(TABLAS_MOV / "T35_carga.csv").query("caso == @caso")["reserva_pct"].unique()
    return est, red, Demanda.de_viajes(v, red), wh, float(reserva)


@cache
def ventanas_sol():
    """Intervalos (s de reloj local) con el sol por encima de la altura de T50, de febrero al 2 de marzo."""
    minima = cargar_ajustes()["demanda"]["altura_solar_min_grados"]
    est = entradas()[0]
    local = pd.date_range("2021-02-01", "2021-03-03", freq="1min", inclusive="left")
    utc = local.tz_localize(ROMA).tz_convert("UTC")
    sol = np.asarray(altura_solar(utc, float(est.lat.mean()), float(est.lon.mean()))) >= minima
    s = ((local - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")).to_numpy()
    cambio = np.diff(np.r_[0, sol.astype(int), 0])
    ini, fin = np.flatnonzero(cambio == 1), np.flatnonzero(cambio == -1)
    return tuple((int(s[a]), int(s[b - 1]) + 60) for a, b in zip(ini, fin))


def simular_politica(politica="anclaje", modelo="a", sesiones=True, **extra):
    """Simulación acoplada de febrero con la política de carga dada."""
    est, red, dem, wh, reserva = entradas(modelo)
    cfg = cargar_config()
    pat = cfg["patinete"]
    stock, anclajes = est["stock_inicial"].to_numpy(int), est["anclajes"].to_numpy(int)
    ventanas = ventanas_sol() if politica in ("sol", "sol_reserva") else ()
    carga = Carga(wh, pat["bateria_wh"], pat["tiempo_recarga_h"], reserva, politica=politica, ventanas=ventanas,
                  registrar_sesiones=sesiones, **extra)
    return simular(dem, red, stock, anclajes, cfg["movilidad"]["rebalanceo_base_patinetes_dia"], carga=carga)


def energia_horaria(sesiones, wh_por_s, eta):
    """kWh AC por hora de reloj de febrero de unos tramos de carga (segundos locales), por solape.

    Devuelve una serie de 672 horas con índice en hora de Roma. Lo que cae fuera de febrero no entra.
    """
    t0 = int((pd.Timestamp("2021-02-01") - pd.Timestamp("1970-01-01")).total_seconds())
    n = 672
    segundos = np.zeros(n)
    for a, b in zip(sesiones["inicio"].to_numpy(float) - t0, sesiones["fin"].to_numpy(float) - t0):
        a, b = max(a, 0.), min(b, n * 3600.)
        if b <= a:
            continue
        i, j = int(a // 3600), int((b - 1e-9) // 3600)
        if i == j:
            segundos[i] += b - a
            continue
        segundos[i] += (i + 1) * 3600 - a
        segundos[i + 1:j] += 3600
        segundos[j] += b - j * 3600
    indice = pd.date_range("2021-02-01", periods=n, freq="h", tz=ROMA)
    return pd.Series(segundos * wh_por_s / eta / 1000, index=indice)


def huella(res):
    """Resumen y SHA-256 de los viajes y tramos de carga, para comprobar que una simulación no cambia."""
    h = hashlib.sha256()
    h.update(pd.util.hash_pandas_object(res.viajes, index=True).values.tobytes())
    if res.sesiones is not None:
        h.update(pd.util.hash_pandas_object(res.sesiones.round(6), index=True).values.tobytes())
    claves = ("n_atendido", "n_sin_bateria", "traccion_kwh", "recargada_kwh", "pendiente_kwh", "soc_final_pct")
    return {**{k: res.resumen.get(k) for k in claves}, "sha256": h.hexdigest()}
