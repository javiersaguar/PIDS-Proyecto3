"""Balance horario de la estación elegida (T54) y barrido de diseños (T55).

Todo el flujo está en el lado AC y en pasos de una hora. En cada hora la producción
cubre primero la demanda, el excedente carga la batería y la descarga cubre el
déficit que queda. La red pone el resto. La batería solo se carga con solar, así
que lo importado es la demanda que quedaría sin servir si la estación estuviera
aislada. El estado se actualiza con

    B_siguiente = B + η_carga · E_in − E_out / η_descarga

y cada flujo queda limitado por la capacidad útil, por la potencia durante una
hora y por el excedente o el déficit de esa hora.
"""

import numpy as np
import pandas as pd

from demanda import TABLAS, cargar_ajustes, guardar
from solar import ROMA, estacion, modulos_en_cubierta

TOL = 1e-9
ESTACION = "8b1e8052a6b4fff"


def horas_febrero():
    return pd.date_range("2021-02-01", "2021-03-01", freq="h", inclusive="left", tz=ROMA)


def _indice(serie):
    horas = horas_febrero()
    if len(serie) != len(horas) or not serie.index.equals(horas):
        raise ValueError("El balance usa las 672 horas de febrero en hora de Roma.")
    return serie


def demanda_horaria(station_id=ESTACION):
    """kWh AC de cada hora. Las horas sin fila del perfil de T50 valen cero."""
    perfil = pd.read_csv(TABLAS / "T50_perfil_hora.csv.gz", dtype={"station_id": str})
    sel = perfil[perfil.station_id.eq(station_id) & perfil.periodo.eq("mes") & perfil.modelo.eq("a")]
    t = pd.to_datetime(sel["t"]).dt.tz_localize(ROMA)
    serie = pd.Series(sel["kwh_ac"].to_numpy(float), index=t).groupby(level=0).sum()
    serie = serie.reindex(horas_febrero(), fill_value=0.0)
    return _indice(serie.rename("demanda_kwh"))


def produccion_por_kwp(nombre=None):
    """kWh AC por kWp y hora de la serie elegida (acimut de la disposición)."""
    nombre = nombre or cargar_ajustes()["disposicion"]["serie"]
    d = pd.read_csv(TABLAS / nombre)
    t = pd.to_datetime(d["hora_roma"]).dt.tz_localize(ROMA)
    serie = pd.Series(d["ac_w_kwp"].to_numpy(float) / 1000, index=t)
    return _indice(serie.rename("kwh_por_kwp"))


def ficha_estacion():
    f = pd.read_csv(TABLAS / "T51_ficha.csv", dtype={"station_id": str}).iloc[0]
    if f.station_id != ESTACION:
        raise ValueError(f"T51 eligió {f.station_id}, no la estación del balance.")
    return f


def modulos_disponibles():
    """Módulos que caben con el acimut de la disposición, y su kWp."""
    f = ficha_estacion()
    s = cargar_ajustes()
    n, orientacion = modulos_en_cubierta(
        float(f.marquesina_m), s["emplazamiento"]["fondo_marquesina_m"], float(f.eje_grados),
        float(pd.read_csv(TABLAS / "T52_resumen.csv").iloc[0].inclinacion),
        acimut_grados=s["disposicion"]["acimut_grados"])
    w = s["solar"]["modulo"]["potencia_w"]
    return int(n), orientacion, n * w / 1000, w


def paso(produccion, demanda, b, util, potencia_kw, eta_c, eta_d):
    """Una hora. Energías en kWh, potencia en kW y estado de la batería en kWh útiles."""
    p, d, b = float(produccion), float(demanda), float(b)
    if min(p, d, b, util, potencia_kw) < -TOL or eta_c <= 0 or eta_d <= 0:
        raise ValueError("Producción, demanda, batería o rendimientos no válidos.")
    solar = min(p, d)
    excedente, deficit = p - solar, d - solar
    espacio = max(util - b, 0.0)
    e_in = min(excedente, potencia_kw, espacio / eta_c)
    e_out = min(deficit, potencia_kw, b * eta_d)
    b_sig = b + eta_c * e_in - e_out / eta_d
    if -1e-12 < b_sig < 0:
        b_sig = 0.0
    if util < b_sig < util + 1e-12:
        b_sig = util
    importada = deficit - e_out
    vertido = excedente - e_in
    return {
        "solar_directa_kwh": solar, "carga_bateria_kwh": e_in, "descarga_kwh": e_out,
        "importacion_kwh": importada, "excedente_kwh": vertido, "servida_kwh": solar + e_out + importada,
        "b_kwh": b_sig, "perdida_kwh": e_in * (1 - eta_c) + e_out * (1 / eta_d - 1),
    }


def recorrer(produccion, demanda, util, potencia_kw, eta_c, eta_d, b0=0.0):
    """Balance hora a hora de dos series ya alineadas. No exige que sean las de febrero."""
    if len(produccion) != len(demanda) or not produccion.index.equals(demanda.index):
        raise ValueError("Producción y demanda tienen que compartir el índice horario.")
    if not 0 <= b0 <= util + TOL:
        raise ValueError("El estado inicial tiene que estar dentro de la capacidad útil.")
    filas, b = [], float(b0)
    for p, d in zip(produccion.to_numpy(), demanda.to_numpy()):
        r = paso(p, d, b, util, potencia_kw, eta_c, eta_d)
        b = r["b_kwh"]
        filas.append({"produccion_kwh": p, "demanda_kwh": d, **r})
    out = pd.DataFrame(filas, index=produccion.index)
    out.index.name = "hora_roma"
    comprobar_cierre(out)
    return out


def simular(produccion, demanda, util, potencia_kw, eta_c, eta_d, b0=0.0):
    """Recorre febrero desde `b0` (kWh útiles). La referencia usa el mínimo útil, b0 = 0."""
    return recorrer(_indice(produccion), _indice(demanda), util, potencia_kw, eta_c, eta_d, b0)


def comprobar_cierre(horas, tol=1e-8):
    """Producción + importación + descarga = demanda servida + carga de la batería + excedente."""
    izquierda = horas.produccion_kwh + horas.importacion_kwh + horas.descarga_kwh
    derecha = horas.servida_kwh + horas.carga_bateria_kwh + horas.excedente_kwh
    if not np.allclose(izquierda, derecha, rtol=0, atol=tol):
        raise AssertionError("El balance de alguna hora no cierra.")
    if not np.allclose(horas.servida_kwh, horas.demanda_kwh, rtol=0, atol=tol):
        raise AssertionError("Con red, la demanda de cada hora queda servida.")
    return True


def indicadores(horas, b0):
    """Indicadores del mes. Una hora activa tiene demanda; es autónoma si no importa."""
    activa = horas.demanda_kwh > 1e-9
    autonoma = activa & (horas.importacion_kwh <= 1e-9)
    dia = pd.Series(horas.index.date, index=horas.index)
    dias_rotos = (activa & ~autonoma).groupby(dia).any()
    demanda = float(horas.demanda_kwh.sum())
    n_activas = int(activa.sum())
    if n_activas == 0 or demanda <= 0:
        raise ValueError("El mes no tiene demanda con la que medir la autonomía.")
    return {
        "produccion_kwh": float(horas.produccion_kwh.sum()),
        "demanda_kwh": demanda,
        "importacion_kwh": float(horas.importacion_kwh.sum()),
        "pico_importacion_kw": float(horas.importacion_kwh.max()),
        "solar_directa_kwh": float(horas.solar_directa_kwh.sum()),
        "autoconsumo_kwh": float((horas.solar_directa_kwh + horas.carga_bateria_kwh).sum()),
        "excedente_kwh": float(horas.excedente_kwh.sum()),
        "pct_demanda_sin_red": 100 * float((horas.solar_directa_kwh + horas.descarga_kwh).sum()) / demanda,
        "horas_activas": n_activas,
        "horas_autonomas": int(autonoma.sum()),
        "pct_horas_autonomas": 100 * int(autonoma.sum()) / n_activas,
        "dias_sin_autonomia": int(dias_rotos.sum()),
        "b_inicial_kwh": float(b0),
        "b_final_kwh": float(horas.b_kwh.iloc[-1]),
        "perdidas_kwh": float(horas.perdida_kwh.sum()),
        "descarga_kwh": float(horas.descarga_kwh.sum()),
        "carga_bateria_kwh": float(horas.carga_bateria_kwh.sum()),
    }


def parametros_bateria(nominal_kwh, potencia_kw, sensibilidad=False):
    b = cargar_ajustes()["bateria"]
    if sensibilidad:
        eta_c, eta_d, dod = b["sensibilidad_eta_carga"], b["sensibilidad_eta_descarga"], b["sensibilidad_dod"]
    else:
        eta_c, eta_d, dod = b["eta_carga"], b["eta_descarga"], b["dod"]
    return nominal_kwh * dod, potencia_kw, eta_c, eta_d, dod


def diseno_referencia():
    """Ocho módulos de la disposición elegida y la BeeBattery de 4 kWh, desde batería vacía."""
    n, orientacion, kwp_max, w = modulos_disponibles()
    s = cargar_ajustes()
    if s["disposicion"]["acimut_grados"] != 190 or n != 8:
        raise ValueError("La disposición de referencia ya no es la de 8 módulos a 190°.")
    kwp = n * w / 1000
    produccion = produccion_por_kwp() * kwp
    demanda = demanda_horaria()
    util, potencia, eta_c, eta_d, dod = parametros_bateria(4, 4)
    horas = simular(produccion, demanda, util, potencia, eta_c, eta_d, b0=0.0)
    f = ficha_estacion()
    ind = indicadores(horas, 0.0)
    ind.update({
        "station_id": f.station_id, "network_id": f.network_id, "direccion": f.direccion,
        "lat": float(f.lat), "lon": float(f.lon), "acimut": s["disposicion"]["acimut_grados"],
        "modulos": n, "orientacion": orientacion, "kwp": kwp, "modulo_w": w,
        "superficie_modulos_m2": n * s["solar"]["modulo"]["largo_m"] * s["solar"]["modulo"]["ancho_m"],
        "marquesina_m2": float(f.marquesina_m2), "bateria_nominal_kwh": 4, "bateria_util_kwh": util,
        "potencia_kw": potencia, "eta_carga": eta_c, "eta_descarga": eta_d, "dod": dod,
        "estado_inicial": "minimo_util", "factible": True,
    })
    return horas, ind


def escribir_referencia():
    horas, ind = diseno_referencia()
    cuadro = horas.reset_index()
    cuadro["hora_roma"] = cuadro["hora_roma"].dt.strftime("%Y-%m-%d %H:%M")
    guardar(cuadro, "T54_balance_hora.csv")
    guardar(pd.DataFrame([ind]), "T54_resumen.csv")
    return horas, ind


def barrido():
    """Módulos que caben × baterías del enunciado × producción de referencia y un 40 % menor."""
    n_max, orientacion, _, w = modulos_disponibles()
    s = cargar_ajustes()
    base, demanda = produccion_por_kwp(), demanda_horaria()
    area = s["solar"]["modulo"]["largo_m"] * s["solar"]["modulo"]["ancho_m"]
    marquesina = float(ficha_estacion().marquesina_m2)
    filas = []
    for factor, clima in ((1.0, "referencia"), (float(s["balance"]["produccion_baja"]), "baja")):
        for n in range(n_max + 1):
            for modelo in s["bateria"]["modelos"]:
                util, potencia, eta_c, eta_d, dod = parametros_bateria(modelo["nominal_kwh"], modelo["potencia_kw"])
                horas = simular(base * (n * w / 1000) * factor, demanda, util, potencia, eta_c, eta_d, 0.0)
                ind = indicadores(horas, 0.0)
                ind.update({
                    "modulos": n, "kwp": n * w / 1000, "orientacion": orientacion, "clima": clima,
                    "factor_produccion": factor, "bateria_nominal_kwh": modelo["nominal_kwh"],
                    "bateria_util_kwh": util, "potencia_kw": potencia, "eta_carga": eta_c,
                    "eta_descarga": eta_d, "dod": dod, "superficie_modulos_m2": n * area,
                    "marquesina_m2": marquesina,
                    "factible": n <= n_max and n * area <= marquesina + TOL,
                })
                filas.append(ind)
    return pd.DataFrame(filas)


def _cumple(tabla, objetivo):
    return tabla[tabla.pct_horas_autonomas + 1e-9 >= objetivo].sort_values(
        ["modulos", "bateria_nominal_kwh", "kwp"])


def elegir(tabla):
    """Menos módulos y, a igualdad, menos batería, con la producción de referencia.

    Primero entre los que llegan al 95 % de horas activas autónomas; si no hay,
    entre los del 90 %; si tampoco, el de más horas autónomas.
    """
    ref = tabla[tabla.clima.eq("referencia") & tabla.factible].copy()
    objetivos = list(cargar_ajustes()["balance"]["objetivos_autonomia_pct"])
    elegido, regla = None, None
    for objetivo in sorted(objetivos, reverse=True):
        cumple = _cumple(ref, objetivo)
        if len(cumple):
            elegido, regla = cumple.iloc[0], f"objetivo_{objetivo:g}"
            break
    if elegido is None:
        elegido = ref.sort_values(["pct_horas_autonomas", "modulos", "bateria_nominal_kwh"],
                                  ascending=[False, True, True]).iloc[0]
        regla = "maxima_autonomia"
    pasos = []
    previo = None
    for objetivo in sorted(objetivos):
        cumple = _cumple(ref, objetivo)
        if not len(cumple):
            pasos.append({"objetivo_pct": objetivo, "alcanzado": False, "modulos": None,
                          "bateria_nominal_kwh": None, "modulos_extra": None, "bateria_extra_kwh": None})
            continue
        fila = cumple.iloc[0]
        pasos.append({
            "objetivo_pct": objetivo, "alcanzado": True, "modulos": int(fila.modulos),
            "bateria_nominal_kwh": float(fila.bateria_nominal_kwh), "kwp": float(fila.kwp),
            "pct_horas_autonomas": float(fila.pct_horas_autonomas),
            "modulos_extra": None if previo is None else int(fila.modulos - previo.modulos),
            "bateria_extra_kwh": None if previo is None else float(fila.bateria_nominal_kwh - previo.bateria_nominal_kwh),
            "factible": bool(fila.factible),
        })
        previo = fila
    return elegido, regla, pd.DataFrame(pasos)


def comprobar_escala(kwp):
    """Vuelve a pedir PVWatts con los kWp del diseño y lo compara con escalar la serie de 1 kWp."""
    import solar

    acimut = float(cargar_ajustes()["disposicion"]["acimut_grados"])
    solar.descargar_pvwatts_acimut(acimut, capacidad_kw=float(kwp))
    directa = float(solar.serie_acimut(acimut, kwp)["ac"].sum()) / 1000
    escalada = float(solar.serie_acimut(acimut)["ac"].sum()) / 1000 * float(kwp)
    return {"acimut": acimut, "kwp": float(kwp), "febrero_kwh": directa,
            "febrero_escalado_kwh": escalada,
            "diferencia_pct": 100 * (directa - escalada) / escalada}


def escribir_barrido():
    tabla = barrido()
    elegido, regla, pasos = elegir(tabla)
    ficha = ficha_diseno(elegido)
    ficha["regla"] = regla
    escala = comprobar_escala(ficha["kwp"])
    from demanda import guardar
    guardar(tabla, "T55_barrido.csv")
    guardar(pasos, "T55_objetivos.csv")
    guardar(pd.DataFrame([ficha]), "T55_ficha.csv")
    guardar(pd.DataFrame([escala]), "T55_escala.csv")
    return tabla, ficha, pasos, escala


def ficha_diseno(fila):
    f = ficha_estacion()
    s = cargar_ajustes()
    return {
        "station_id": f.station_id, "direccion": f.direccion, "lat": float(f.lat), "lon": float(f.lon),
        "acimut": s["disposicion"]["acimut_grados"], "modulos": int(fila.modulos), "kwp": float(fila.kwp),
        "superficie_modulos_m2": float(fila.superficie_modulos_m2), "marquesina_m2": float(fila.marquesina_m2),
        "bateria_nominal_kwh": float(fila.bateria_nominal_kwh), "bateria_util_kwh": float(fila.bateria_util_kwh),
        "potencia_kw": float(fila.potencia_kw), "pct_horas_autonomas": float(fila.pct_horas_autonomas),
        "importacion_kwh": float(fila.importacion_kwh), "factible": bool(fila.factible),
        "clima": fila.clima,
    }


def jornadas(horas):
    """Día medio y día de más importación (o de menos sol, si no se importa nada)."""
    d = horas.copy()
    d["hora"] = d.index.hour
    d["dia"] = d.index.date
    cols = ["produccion_kwh", "demanda_kwh", "importacion_kwh", "b_kwh", "descarga_kwh"]
    media = d.groupby("hora")[cols].mean()
    por_dia = d.groupby("dia")[["importacion_kwh", "produccion_kwh"]].sum()
    if por_dia.importacion_kwh.max() > 1e-9:
        peor = por_dia.importacion_kwh.idxmax()
        criterio = "importacion"
    else:
        peor = por_dia.produccion_kwh.idxmin()
        criterio = "menos_sol"
    return media, d[d.dia == peor], peor, criterio
