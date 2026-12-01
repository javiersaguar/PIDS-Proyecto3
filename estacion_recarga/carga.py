"""Carga inmediata, por umbral y solo con sol, en la red de 128 estaciones (T56).

Reutiliza el simulador acoplado de `movilidad/bateria.py`. La demanda de viajes es la
misma en las tres políticas; lo que cambia es cuándo carga cada patinete. La batería
de la estación parte vacía y la producción es la del diseño de T55.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "movilidad"))

from balance import ESTACION, horas_febrero, indicadores, parametros_bateria, produccion_por_kwp, simular
from demanda import TABLAS, cargar_ajustes, guardar

POLITICAS = ("anclaje", "umbral", "sol")


def energia_horaria(inicio, fin, t0, n, wh_por_s, eta):
    """kWh AC de unos tramos [inicio, fin] repartidos en n horas que empiezan en t0 (s)."""
    out = np.zeros(n)
    fin_mes = t0 + n * 3600
    for a, b in zip(np.asarray(inicio, float), np.asarray(fin, float)):
        a, b = max(a, t0), min(b, fin_mes)
        if b <= a:
            continue
        i = int((a - t0) // 3600)
        j = int((b - t0 - 1e-9) // 3600)
        if i == j:
            out[i] += b - a
            continue
        out[i] += (i + 1) * 3600 - (a - t0)
        if j > i + 1:
            out[i + 1:j] += 3600
        out[j] += (b - t0) - j * 3600
    return out * wh_por_s / eta / 1000


def _entradas():
    import estaciones_web as web

    viajes = web.viajes_mes().reset_index(drop=True)
    wh = web.preparar(viajes)
    t32, _ = web.fichas_t86()
    ventanas = web.ventanas_sol(float(t32.lat.mean()), float(t32.lon.mean()))
    return web, viajes, wh, ventanas


def _fila(web, politica, est, res, wh_por_s, eta, cap, horas, t0, prod, util, potencia, eta_c, eta_d):
    idx = est.station_id.astype(str).tolist().index(ESTACION)
    ses = res.sesiones
    aqui = ses[ses.estacion.eq(idx)]
    demanda = pd.Series(energia_horaria(aqui.inicio, aqui.fin, t0, len(horas), wh_por_s, eta), index=horas)
    out = simular(prod, demanda, util, potencia, eta_c, eta_d, 0.0)
    ind = indicadores(out, 0.0)
    llegadas = res.traza_carga.loc[res.traza_carga.evento.eq("llegada"), "energia_wh"]
    r = res.resumen
    t_a, t_b = float(res.traza_carga.t.min()), float(res.traza_carga.t.max())
    pico = lambda s: float(web.curva_potencia(s, wh_por_s, eta, t_a, t_b).max() * 3600 / web.PASO_S / 1000)
    return out, {
        "politica": politica, "etiqueta": web.POLITICAS[politica][0],
        "atendidos": int(r["n_atendido"]), "sin_bateria": int(r["n_sin_bateria"]),
        "sin_patinete": int(r["n_sin_patinete"]), "sin_anclaje": int(r["n_sin_anclaje"]),
        "sin_cobertura": int(r["n_sin_cobertura"]), "solicitudes": int(r["solicitudes"]),
        "soc_min_pct": float(100 * res.traza_carga.energia_wh.min() / cap),
        "soc_min_llegada_pct": float(100 * llegadas.min() / cap),
        "pendiente_kwh": float(r["pendiente_kwh"]), "recargada_kwh": float(r["recargada_kwh"]),
        "traccion_kwh": float(r["traccion_kwh"]),
        "sesion_kwh": float(demanda.sum()), "pico_sesion_kw": float(demanda.max()),
        "pico_estacion_kw": pico(aqui), "pico_red_kw": pico(ses),
        "importacion_kwh": ind["importacion_kwh"], "pico_importacion_kw": ind["pico_importacion_kw"],
        "excedente_kwh": ind["excedente_kwh"], "pct_horas_autonomas": ind["pct_horas_autonomas"],
        "demanda_kwh": ind["demanda_kwh"],
    }


def comparar():
    """Tres políticas, misma demanda de viajes, y el balance de T55 en la estación."""
    web, viajes, wh, ventanas = _entradas()
    cfg = web.cargar_config()["patinete"]
    eta = float(cargar_ajustes()["demanda"]["eta_cargador"])
    tope = float(cargar_ajustes()["carga"]["deterioro_viajes_pct"])
    wh_por_s = cfg["bateria_wh"] / (3600 * cfg["tiempo_recarga_h"])
    cap = float(cfg["bateria_wh"])
    ficha = pd.read_csv(TABLAS / "T55_ficha.csv").iloc[0]
    util, potencia, eta_c, eta_d, _ = parametros_bateria(ficha.bateria_nominal_kwh, ficha.potencia_kw)
    horas = horas_febrero()
    t0 = int((pd.Timestamp(horas[0]).tz_localize(None) - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s"))
    prod = produccion_por_kwp() * float(ficha.kwp)
    filas, cuadros = [], {}
    for politica in POLITICAS:
        est, *_, res = web.simular_escenario("r300", "recta", politica, None, viajes, wh, ventanas)
        out, fila = _fila(web, politica, est, res, wh_por_s, eta, cap, horas, t0, prod, util, potencia, eta_c, eta_d)
        filas.append(fila)
        cuadros[politica] = out
        print(politica, fila["atendidos"], "atendidos,", round(fila["sesion_kwh"], 2), "kWh en la estación", flush=True)
    tabla = pd.DataFrame(filas)
    base = float(tabla.loc[tabla.politica.eq("anclaje"), "atendidos"].iloc[0])
    tabla["deterioro_viajes_pct"] = 100 * (base - tabla.atendidos) / base
    tabla["admisible"] = tabla.deterioro_viajes_pct <= tope + 1e-9
    admisibles = tabla[tabla.admisible]
    mejor = admisibles.importacion_kwh.min()
    pico = admisibles.loc[admisibles.importacion_kwh.eq(mejor), "pico_importacion_kw"].min()
    empatadas = admisibles[admisibles.importacion_kwh.eq(mejor) & np.isclose(admisibles.pico_importacion_kw, pico)]
    elegida = str(empatadas.iloc[0].politica) if len(empatadas) == 1 else ""
    t50 = pd.read_csv(TABLAS / "T50_resumen.csv")
    t50 = t50[(t50.periodo == "mes") & (t50.modelo == "a") & (t50.caso == "cargadores_100")].iloc[0]
    t51 = float(pd.read_csv(TABLAS / "T51_ficha.csv").iloc[0].pedida_kwh)
    tabla["demanda_t50_estacion_kwh"] = t51
    tabla["red_t50_kwh"] = float(t50.servida_kwh)
    tabla["diseno_modulos"] = int(ficha.modulos)
    tabla["diseno_kwh"] = float(ficha.bateria_nominal_kwh)
    tabla["elegida"] = tabla.politica.eq(elegida) if elegida else False
    guardar(tabla, "T56_politicas.csv")
    ref = cuadros["anclaje"][["demanda_kwh", "importacion_kwh"]].rename(
        columns={"demanda_kwh": "anclaje_kwh", "importacion_kwh": "anclaje_red_kwh"})
    for politica in ("umbral", "sol"):
        ref[f"{politica}_kwh"] = cuadros[politica].demanda_kwh.to_numpy()
        ref[f"{politica}_red_kwh"] = cuadros[politica].importacion_kwh.to_numpy()
    ref.insert(0, "hora_roma", horas.astype(str))
    guardar(ref, "T56_balance_hora.csv")
    return tabla, ref
