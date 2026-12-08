"""Balance horario de la estación en el lado AC: solar, batería y red (T54).

En cada hora, la producción solar cubre primero la demanda. El excedente carga la batería y el
déficit la descarga. Lo que falta lo pone la red si está disponible y, en un escenario aislado,
queda sin servir. El estado de la batería B (kWh almacenados) sigue

    B_siguiente = B + η_carga · E_in − E_out / η_descarga

con E_in (AC que entra) limitado por el excedente, la potencia × 1 h y el hueco libre, y E_out
(AC que sale) limitado por el déficit, la potencia × 1 h y la energía por encima del mínimo útil.
Cada hora cierra: solar + red + descarga = demanda servida + carga + vertido.
"""

from dataclasses import dataclass
from functools import cache

import numpy as np
import pandas as pd

from demanda import PROCESADOS, TABLAS, cargar_ajustes

ROMA = "Europe/Rome"


def ajustes():
    return cargar_ajustes()["balance"]


@dataclass(frozen=True)
class Bateria:
    """Batería en el lado AC: capacidad útil (kWh), potencia (kW) y rendimientos de carga y descarga."""
    util_kwh: float = 0.0
    potencia_kw: float = 0.0
    eta_carga: float = 1.0
    eta_descarga: float = 1.0
    nominal_kwh: float = 0.0

    @classmethod
    def del_enunciado(cls, clave, fraccion_util=None, ida_vuelta=None, unidades=1):
        """Una de las baterías del enunciado (o `unidades` iguales en paralelo: suman capacidad y potencia)."""
        a = ajustes()
        b = a["baterias"][clave]
        f = a["fraccion_util"] if fraccion_util is None else fraccion_util
        eta = np.sqrt(a["rendimiento_ida_vuelta"] if ida_vuelta is None else ida_vuelta)
        return cls(util_kwh=unidades * b["kwh"] * f, potencia_kw=unidades * b["kw"], eta_carga=eta, eta_descarga=eta,
                   nominal_kwh=unidades * b["kwh"])


SIN_BATERIA = Bateria()


def simular(demanda_kwh, solar_kwh, bateria=SIN_BATERIA, red=True, b0=0.0, paso_h=1.0):
    """Balance hora a hora. Devuelve un DataFrame con los flujos (kWh) y el estado de la batería.

    `b0` es la energía útil almacenada al empezar (0 = mínimo útil).
    """
    d = np.asarray(demanda_kwh, float)
    s = np.asarray(solar_kwh, float)
    n = len(d)
    cols = {k: np.zeros(n) for k in ("directa", "carga", "descarga", "red", "sin_servir", "vertido", "perdidas", "b_ini", "b_fin")}
    b = float(b0)
    pmax = bateria.potencia_kw * paso_h
    for i in range(n):
        directa = min(s[i], d[i])
        excedente, deficit = s[i] - directa, d[i] - directa
        e_in = min(excedente, pmax, (bateria.util_kwh - b) / bateria.eta_carga) if bateria.util_kwh > 0 else 0.0
        e_in = max(e_in, 0.0)
        b_tras_carga = b + bateria.eta_carga * e_in
        e_out = min(deficit, pmax, b_tras_carga * bateria.eta_descarga) if bateria.util_kwh > 0 else 0.0
        e_out = max(e_out, 0.0)
        # En una hora no se carga y descarga a la vez: excedente y déficit son excluyentes.
        b_fin = b_tras_carga - e_out / bateria.eta_descarga if e_out > 0 else b_tras_carga
        falta = deficit - e_out
        cols["directa"][i], cols["carga"][i], cols["descarga"][i] = directa, e_in, e_out
        cols["red"][i] = falta if red else 0.0
        cols["sin_servir"][i] = 0.0 if red else falta
        cols["vertido"][i] = excedente - e_in
        cols["perdidas"][i] = e_in * (1 - bateria.eta_carga) + (e_out / bateria.eta_descarga - e_out if e_out > 0 else 0.0)
        cols["b_ini"][i], cols["b_fin"][i] = b, max(b_fin, 0.0)
        b = cols["b_fin"][i]
    t = pd.DataFrame(cols, index=demanda_kwh.index if isinstance(demanda_kwh, pd.Series) else None)
    t.insert(0, "solar", s)
    t.insert(0, "demanda", d)
    t["servida"] = t["demanda"] - t["sin_servir"]
    return t


def cierre(t, tol=1e-9):
    """Residuos del cierre de cada hora y de la batería; deben ser cero."""
    fuentes = t["solar"] + t["red"] + t["descarga"]
    usos = t["servida"] + t["carga"] + t["vertido"]
    pasos = t["b_fin"] - t["b_ini"]
    bat = t["carga"] - t["descarga"] - t["perdidas"] - pasos
    return pd.DataFrame({"energia": fuentes - usos, "bateria": bat}).abs().max().le(tol).all(), (fuentes - usos).abs().max()


def indicadores(t, bateria=SIN_BATERIA, tol=None):
    """kWh de red, pico de importación, autoconsumo, excedentes y autonomía de las horas activas."""
    tol = ajustes()["tolerancia_kwh"] if tol is None else tol
    activa = t["demanda"] > tol
    autonoma = activa & (t["red"] <= tol) & (t["sin_servir"] <= tol)
    dias = t.groupby(t.index.date if isinstance(t.index, pd.DatetimeIndex) else np.zeros(len(t)))
    dias_activos = dias["demanda"].sum().gt(tol)
    dias_con_red = (dias["red"].sum() + dias["sin_servir"].sum()).gt(tol) & dias_activos
    solar = t["solar"].sum()
    return {
        "demanda_kwh": t["demanda"].sum(), "solar_kwh": solar, "red_kwh": t["red"].sum(), "sin_servir_kwh": t["sin_servir"].sum(),
        "pico_red_kw": t["red"].max(), "directa_kwh": t["directa"].sum(), "carga_kwh": t["carga"].sum(),
        "descarga_kwh": t["descarga"].sum(), "vertido_kwh": t["vertido"].sum(), "perdidas_kwh": t["perdidas"].sum(),
        "autoconsumo_pct": 100 * (solar - t["vertido"].sum()) / solar if solar > 0 else np.nan,
        "cubierta_sin_red_pct": 100 * (1 - (t["red"].sum() + t["sin_servir"].sum()) / t["demanda"].sum()),
        "horas_activas": int(activa.sum()), "horas_autonomas": int(autonoma.sum()),
        "autonomia_horas_pct": 100 * autonoma.sum() / activa.sum(),
        "dias_activos": int(dias_activos.sum()), "dias_con_red": int(dias_con_red.sum()),
        "saldo_final_kwh": t["b_fin"].iloc[-1] - t["b_ini"].iloc[0],
        "bateria_nominal_kwh": bateria.nominal_kwh, "bateria_util_kwh": bateria.util_kwh, "bateria_kw": bateria.potencia_kw,
    }


def barrido(demanda, solar_kwp, modulos, baterias, factores, kw_modulo, red=True):
    """Indicadores de cada combinación de módulos, batería y factor de producción.

    `baterias` es un dict {nombre: Bateria}; `factores` un dict {escenario: multiplicador de la producción}.
    """
    filas = []
    for escenario, f in factores.items():
        for nombre, b in baterias.items():
            for n in modulos:
                t = simular(demanda, solar_kwp * (n * kw_modulo * f), b, red=red)
                ok, residuo = cierre(t)
                assert ok, (escenario, nombre, n, residuo)
                filas.append({"produccion": escenario, "bateria": nombre, "modulos": n, "kwp": n * kw_modulo, **indicadores(t, b)})
    return pd.DataFrame(filas)


def elegir(tabla, objetivo_pct, produccion="baja"):
    """Diseño más pequeño que alcanza el objetivo: menor batería nominal y, después, menos módulos."""
    ok = tabla[(tabla["produccion"] == produccion) & (tabla["autonomia_horas_pct"] >= objetivo_pct - 1e-9)]
    if ok.empty:
        return None
    return ok.sort_values(["bateria_nominal_kwh", "modulos"]).iloc[0]


# --- Entradas de la estación elegida ------------------------------------------------------

@cache
def estacion():
    return pd.read_csv(TABLAS / "T51_ficha.csv", dtype={"station_id": str}).iloc[0].station_id


def horas_febrero():
    return pd.date_range("2021-02-01", periods=672, freq="h", tz=ROMA)


def demanda_febrero(station_id=None, modelo="a", perfil=None):
    """kWh AC por hora de la estación en las 672 horas de febrero, con ceros en las horas sin demanda.

    `perfil` (por defecto, `diseno.perfil_demanda` de la configuración): `compartidos` toma la carga
    con un cargador por estación y cola por orden de llegada (T106); `t50`, un cargador por anclaje (T50).
    """
    sid = station_id or estacion()
    perfil = perfil or cargar_ajustes()["diseno"]["perfil_demanda"]
    if perfil == "compartidos":
        if modelo != "a":
            raise ValueError("El perfil compartido solo existe con el modelo de consumo A.")
        with np.load(PROCESADOS / "T106_febrero_carga_ac.npz", allow_pickle=False) as p:
            fila, = np.flatnonzero(p["station_id"] == sid)
            return pd.Series(p["kwh_hora"][fila], index=horas_febrero())
    if perfil != "t50":
        raise ValueError(f"Perfil de demanda desconocido: {perfil}")
    p = pd.read_csv(TABLAS / "T50_perfil_hora.csv.gz", dtype={"station_id": str}, parse_dates=["t"])
    p = p.query("station_id == @sid and periodo == 'mes' and modelo == @modelo")
    s = p.set_index(p["t"].dt.tz_localize(ROMA))["kwh_ac"]
    h = horas_febrero()
    assert s.index.isin(h).all(), "Demanda fuera de febrero"
    return s.reindex(h, fill_value=0.0)


def solar_febrero_kwp():
    """kWh AC por hora y por kWp de PVWatts (T52) en las 672 horas de febrero."""
    s = pd.read_csv(TABLAS / "T52_produccion_hora.csv")
    h = horas_febrero()
    assert (s["hora_roma"].to_numpy() == h.strftime("%Y-%m-%d %H:%M")).all(), "La serie solar no está en las horas de febrero"
    return pd.Series(s["ac_w_kwp"].to_numpy() / 1000, index=h)
