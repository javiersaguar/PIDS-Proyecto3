"""T101. Simula las redes válidas, la referencia y una alternativa reducida por criterio."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np
import pandas as pd

from acogida import demanda
from comun.config import cargar_config, carpeta_tablas
from dimensionado_acogida import ajustar_inventario
from dimensionado_peatonal import resumir
from distancias_a_pie import denso
from inventario import Red, simular
from redes import guardar, leer
from soluciones_red import CUMPLE, RADIOS, preparar, umbral_estricto
from ubicacion import RED_RECOMENDADA


def ejecutar(par, por_tipo, dimensionar_recta):
    distancia, slug = par
    viajes, cat, cfg, pie = preparar()
    ajustes = cargar_config()
    mov = ajustes["movilidad"]
    limite = mov["rebalanceo_base_patinetes_dia"]
    criterio = umbral_estricto(cfg["criterios"][slug])
    objetivo = cfg["diseno"]["servicio_cubiertos_pct"]
    geo = leer("T101_estaciones").query("distancia == @distancia and criterio == @slug")
    cobertura = leer("T101_cobertura").query("distancia == @distancia and criterio == @slug")
    candidatas = cobertura.set_index("red_id")["cubiertas"]
    factibles = set(cobertura.loc[cobertura.estado.eq(CUMPLE), "red_id"])
    pos = pd.Series(cat.index, index=cat.candidate_id)
    archivo = leer("T32_estaciones").query("network_id == @RED_RECOMENDADA").set_index("station_id")
    t95 = leer("T95_red_actual").set_index(["distancia", "criterio"]).loc[par]
    tarifa = ajustes["limpieza"]["tarifa"]
    precio = tarifa["desbloqueo_eur"] + tarifa["minuto_eur"] * viajes.tt_s.to_numpy(float) / 60
    tarifa_t18 = pd.read_csv(carpeta_tablas("exploracion") / "T18_resumen.csv")
    assert np.isclose(precio.sum(), tarifa_t18.loc[tarifa_t18.periodo.eq("mes"), "importe_elegible_eur"].item())
    wh = viajes.dis_m.to_numpy(float) * ajustes["patinete"]["consumo_wh_km"] / 1000
    filas, recursos, hechos = [], [], {}
    for nombre, sub in geo.groupby("red_id", sort=False):
        clase = sub.clase.iloc[0]
        if clase == "meta" and (nombre not in factibles or distancia == "recta" and not dimensionar_recta):
            continue
        ids = sub.candidate_id.tolist()
        columnas = pos.loc[ids].to_numpy()
        red = Red.de_tabla(sub.assign(station_id=ids), criterio["radio_m"])
        matriz_pie = denso(pie, columnas) if distancia == "pie" else None
        dem = demanda(viajes, red, criterio, mov["factor_rodeo"], pie=matriz_pie)
        politicas = ["fijo"]
        if clase == "referencia":
            politicas = ["archivado"] + (["fijo"] if par == ("recta", "r300") else [])
        if nombre in por_tipo:
            politicas.append("por_tipo")
        for politica in politicas:
            print(f"T101 · {nombre} · {politica}", flush=True)
            clave = (tuple(ids), politica)
            if clave not in hechos:
                if politica == "archivado":
                    base = archivo.loc[sub.estacion_t86]
                    stock, plazas = (base[c].to_numpy(int) for c in ("stock_inicial", "anclajes"))
                    r = simular(dem, red, stock, plazas, limite)
                    for x, y in (("cubiertas", "cubiertas"), ("n_atendido", "atendidos"),
                                 ("n_sin_anclaje", "sin_anclaje"), ("n_sin_patinete", "sin_patinete"),
                                 ("n_sin_cobertura", "sin_cobertura")):
                        assert r.resumen[x] == t95[y], (par, x)
                else:
                    try:
                        r, stock, plazas, _, _ = ajustar_inventario(
                            dem, red, cfg["diseno"], limite, por_tipo=politica == "por_tipo")
                    except ValueError as exc:
                        if not str(exc).startswith("No se alcanza el "):
                            raise
                        filas.append({"escenario": nombre, "politica": politica, "clase": clase,
                                      "distancia": distancia, "criterio": slug,
                                      "estaciones": red.n, "estado_operativo": "ajuste sin solución"})
                        continue
                hechos[clave] = r, stock, plazas
            r, stock, plazas = hechos[clave]
            assert r.resumen["cubiertas"] == dem.cubierto.sum()
            if clase == "meta":
                assert r.resumen["cubiertas"] == candidatas.at[nombre]
            assert np.all(stock.sum(axis=-1) == r.resumen["flota"])
            assert np.all(stock <= plazas) and r.estaciones.stock_final.sum() == r.resumen["flota"]
            ok = r.viajes.resultado.eq("atendido").to_numpy()
            assert np.array_equal(r.viajes.trip_id, viajes.trip_id)
            filas.append({
                **resumir(nombre, r, distancia, criterio["radio_m"]),
                "criterio": slug, "clase": clase, "politica": politica,
                "estado_operativo": "cumple" if r.resumen["pct_atendidos_cubiertos"] >= objetivo else "bajo objetivo",
                "ingreso_feb_eur": precio[ok].sum(), "traccion_feb_kwh": wh[ok].sum() / 1000,
            })
            s = r.estaciones.assign(red_id=nombre, politica=politica)
            if stock.ndim == 2:
                s = s.assign(stock_laborable=stock[0], stock_fin_de_semana=stock[1])
            recursos.append(s)
    return filas, recursos


def comparar(dimensionar_recta=True, procesos=4):
    seleccion = leer("T101_cobertura").query("distancia == 'pie' and estado == @CUMPLE")
    finalistas = set(seleccion.sort_values("meta_viajes_pct").groupby("criterio").tail(1).red_id)
    if "pie_r500_84" in set(seleccion.red_id):
        finalistas.add("pie_r500_84")
    correr = partial(ejecutar, por_tipo=finalistas, dimensionar_recta=dimensionar_recta)
    filas, recursos = [], []
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        for distancia in ("pie", "recta"):
            for f, r in pool.map(correr, [(distancia, slug) for slug in RADIOS]):
                filas.extend(f)
                recursos.extend(r)
    guardar(pd.DataFrame(filas).convert_dtypes(), "T101_dimensionado")
    guardar(pd.concat(recursos, ignore_index=True), "T101_operacion_estaciones")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sin-metas-recta", action="store_true", help="omite las metas en recta; conserva la referencia")
    ap.add_argument("--procesos", type=int, default=4)
    args = ap.parse_args()
    comparar(not args.sin_metas_recta, args.procesos)
