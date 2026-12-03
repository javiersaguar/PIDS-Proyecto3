"""T111. Compara la cola por orden de llegada con la prioridad al nivel más bajo y el reparto de potencia."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
import pandas as pd

from acogida import cargar_criterios
from bateria import Carga
from carga_red_anual import EPOCA, perfil_ac, repetir
from comun.config import cargar_config
from comun.datos import cargar_viajes
from demanda import TABLAS, cargar_ajustes
from inventario import Demanda, Red, simular
from optimizacion_carga import reforzar, simultaneos
from redes import leer

BASE = "compartidos"
LLEGADAS = ("inicio", "llegada", "rebalanceo")


def politicas(ajustes):
    """Nombre de cada variante y sus argumentos para `Carga`."""
    salida = {BASE: {"politica": BASE}, "prioridad": {"politica": "prioridad"},
              "prioridad_interrumpe": {"politica": "prioridad_interrumpe"}}
    for n in ajustes["simultaneas"]:
        salida[f"reparto_{n or 'todos'}"] = {"politica": "reparto", "simultaneas": n}
    return salida


@lru_cache(maxsize=1)
def red_y_demanda():
    cfg = cargar_config()
    estaciones = leer("T39_estaciones").query("red == 'habitual' and periodo == 'mes'")
    estaciones = estaciones.sort_values("station_id").reset_index(drop=True)
    red = Red.de_tabla(estaciones, cargar_criterios()["criterios"]["r300"]["radio_m"])
    viajes = cargar_viajes()
    wh = viajes.dis_m.to_numpy() * cfg["patinete"]["consumo_wh_km"] / 1000
    return cfg, estaciones, red, Demanda.de_viajes(viajes, red), wh


def escenarios(solo_febrero=False):
    """(nombre, base de demanda, factor de consumo, factor de potencia)."""
    ajustes, energia = cargar_ajustes()["politicas_carga"], cargar_ajustes()
    bases = ["febrero", "febrero_alta_demanda"]
    salida = [(b, b, 1., 1.) for b in bases]
    salida += [(b + "_doble_consumo", b, ajustes["factor_consumo"], 1.) for b in bases]
    salida += [(b + "_media_potencia", b, 1., ajustes["factor_potencia"]) for b in bases]
    if not solo_febrero:
        for nombre in energia["anual"]["escenarios"]:
            salida += [(n, n, 1., 1.) for n in (nombre, nombre + "_alta_demanda")]
    return salida


def preparar(base):
    """Demanda, consumo por viaje y ventana de simulación de un escenario."""
    _, _, _, dem, wh = red_y_demanda()
    energia = cargar_ajustes()
    extra, semilla = (energia["estres"][k] for k in ("demanda_extra", "semilla"))
    if base.startswith("febrero"):
        a, b = pd.Timestamp("2021-02-01"), pd.Timestamp("2021-03-01")
        if base.endswith("alta_demanda"):
            dem, wh = reforzar(dem, wh, extra, semilla)
    else:
        a, b = pd.Timestamp("2021-01-01"), pd.Timestamp("2022-01-01")
        factores = np.asarray(energia["anual"]["escenarios"][base.removesuffix("_alta_demanda")], float)
        if base.endswith("alta_demanda"):
            factores = factores * (1 + extra)
        dem, wh = repetir(dem, wh, pd.date_range(a, b, inclusive="left"), factores, semilla)
    return dem, wh, int((a - EPOCA).total_seconds()), int((b - EPOCA).total_seconds())


def niveles_salida(r, dem, consumo):
    """Batería (Wh) con la que sale cada viaje atendido."""
    salidas = r.traza_carga.loc[r.traza_carga.evento.eq("salida")]
    salidas = salidas.sort_values("unidad", kind="stable")
    viajes = np.flatnonzero(r.unidad_viaje >= 0)
    viajes = viajes[np.lexsort((dem.t_o[viajes], r.unidad_viaje[viajes]))]
    assert np.array_equal(salidas.unidad.to_numpy(), r.unidad_viaje[viajes])
    assert np.array_equal(salidas.t.to_numpy(), dem.t_o[viajes])
    return salidas.energia_wh.to_numpy() + consumo[viajes]


def estancias(traza, llenas, capacidad, cierre):
    """Estancias que llegan sin la batería llena: cuándo se llenan, si lo hacen antes de salir."""
    t = traza.loc[traza.evento.isin(LLEGADAS + ("salida", "fin"))].sort_values("unidad", kind="stable")
    llega = t.evento.isin(LLEGADAS)
    # La estancia acaba en el siguiente suceso de la unidad: salida, rebalanceo o cierre.
    hasta = t.t.shift(-1).where(t.unidad.shift(-1).eq(t.unidad), cierre)
    e = t.loc[llega].assign(hasta=hasta[llega].clip(upper=cierre))
    e = e.loc[e.energia_wh.lt(capacidad - 1e-8) & e.t.lt(cierre)]
    e = e.assign(t=e.t.astype(float)).sort_values("t", kind="stable")
    fin = llenas.rename(columns={"t": "llena"}).assign(llena=lambda x: x.llena.astype(float))
    e = pd.merge_asof(e, fin.sort_values("llena"), left_on="t", right_on="llena",
                      by="unidad", direction="forward")
    completa = e.llena.le(e.hasta + 1e-6)
    return e.assign(completa=completa, horas=np.where(completa, (e.llena - e.t) / 3600, np.nan))


def ejecutar(tarea):
    (escenario, base, f_consumo, f_potencia), nombre, argumentos = tarea
    cfg, estaciones, red, _, _ = red_y_demanda()
    energia, pat = cargar_ajustes(), cfg["patinete"]
    dem, wh, inicio, fin = preparar(base)
    consumo = wh * f_consumo
    capacidad, horas = pat["bateria_wh"], pat["tiempo_recarga_h"] / f_potencia
    equipo = np.ones(red.n, int)
    carga = Carga(consumo, capacidad, horas, cargar_criterios()["diseno"]["reserva_bateria_pct"],
                  cargadores=tuple(equipo), registrar_traza=True, registrar_sesiones=True, **argumentos)
    r = simular(dem, red, estaciones.stock_inicial.to_numpy(int), estaciones.anclajes.to_numpy(int),
                cfg["movilidad"]["rebalanceo_base_patinetes_dia"], carga=carga)
    assert np.all(simultaneos(r.sesiones, red.n) <= equipo)
    eta = energia["demanda"]["eta_cargador"]
    cuartos = perfil_ac(r.sesiones, red.n, inicio, fin, capacidad / horas, eta)
    salida = 100 * niveles_salida(r, dem, consumo) / capacidad
    e = estancias(r.traza_carga, r.llenas, capacidad, fin)
    p = energia["politicas_carga"]["percentil_salida"]
    f = r.resumen
    return {
        "escenario": escenario, "politica": nombre,
        **{k: f[k] for k in ("solicitudes", "cubiertas", "n_atendido", "pct_atendidos_cubiertos",
                             "n_sin_patinete", "n_sin_bateria", "pendiente_kwh")},
        "salida_media_pct": salida.mean(), "salida_p_baja_pct": np.percentile(salida, p),
        "salida_min_pct": salida.min(), "salidas_bajo_50_pct": 100 * np.mean(salida < 50),
        "completan_pct": 100 * e.completa.mean(), "llenado_mediana_h": e.horas.median(),
        "llenado_p95_h": e.horas.quantile(.95), "red_ac_kwh": cuartos.sum(),
        "pico_15min_kw": cuartos.sum(axis=0).max() * 4,
    }


def decidir(tabla, mejora_min_pp):
    """Aplica la regla fijada en la configuración, escenario a escenario."""
    base = tabla.loc[tabla.politica.eq(BASE)].set_index("escenario")
    ref = base.loc[tabla.escenario]
    mas_viajes = tabla.n_atendido.to_numpy() - ref.n_atendido.to_numpy()
    subida = tabla.salida_p_baja_pct.to_numpy() - ref.salida_p_baja_pct.to_numpy()
    evita = (ref.n_sin_bateria.to_numpy() > 0) & (tabla.n_sin_bateria.to_numpy() == 0)
    return tabla.assign(viajes_vs_cola=mas_viajes, salida_p_baja_vs_cola_pp=subida,
                        cambia=tabla.politica.ne(BASE).to_numpy() & (mas_viajes >= 0)
                        & (evita | (subida >= mejora_min_pp)))


def experimento(solo_febrero=False, procesos=4):
    ajustes = cargar_ajustes()["politicas_carga"]
    tareas = [(e, n, a) for e in escenarios(solo_febrero) for n, a in politicas(ajustes).items()]
    with ProcessPoolExecutor(procesos) as grupo:
        filas = []
        for fila in grupo.map(ejecutar, tareas):
            print(f"{fila['escenario']} · {fila['politica']}", flush=True)
            filas.append(fila)
    return decidir(pd.DataFrame(filas), ajustes["mejora_min_pp"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--febrero", action="store_true", help="Solo los escenarios de febrero.")
    parser.add_argument("--procesos", type=int, default=4)
    args = parser.parse_args()
    tabla = experimento(args.febrero, args.procesos)
    sufijo = "_febrero" if args.febrero else ""
    tabla.to_csv(TABLAS / f"T111_politicas{sufijo}.csv", index=False, lineterminator="\n", float_format="%.8f")
    print(tabla.to_string(index=False))
