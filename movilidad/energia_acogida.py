"""T90. Consumo, baterías y demanda eléctrica sin alterar las salidas de 300 m."""

import sys

import numpy as np
import pandas as pd

from acogida import cargar_criterios, demanda
from bateria import Carga
from comun.config import RAIZ, cargar_config, ruta
from comun.figuras import guardar_figura, plt
from estacion_recarga import demanda as recarga
from inventario import Red, simular
from redes import guardar, leer
from ubicacion import viajes_mes

sys.path.insert(0, str(RAIZ / "consumo"))
from agregados import ENERGIA, perfiles  # noqa: E402
from estado_carga import estado_diario  # noqa: E402


def guardar_consumo(tabla, nombre):
    destino = RAIZ / "resultados/tablas/consumo" / nombre
    compresion = {"method": "gzip", "mtime": 0} if destino.suffix == ".gz" else None
    tabla.to_csv(destino, index=False, lineterminator="\n", float_format="%.9f", compression=compresion)


def demanda_electrica(llegadas, est, slug):
    cfg = recarga.cargar_ajustes()["demanda"]
    eta, paso = cfg["eta_cargador"], cfg["paso_min"]
    base = "cargadores_100"
    casos = {"ideal": cfg["cargadores_por_anclaje"], base: cfg["cargadores_por_anclaje"],
             **{f"cargadores_{round(100*f)}": f for f in cfg["cargadores_sensibilidad"]}}
    tabla, resumen, horas = [], [], []
    perfiles_red = {}
    candidatas = None
    for modelo in ("a", "b"):
        for caso, f in casos.items():
            s, num, origen, cierre, p = recarga.simular(llegadas, est, "mes", modelo, f, eta)
            e, w, _, _ = recarga.indicadores(s, est, num, origen, cierre, p, ideal=caso == "ideal")
            dias = int(cierre / 86400)
            t = int(cierre / (paso * 60))
            total = w.sum(axis=0)
            tabla.append(e.assign(modelo=modelo, caso=caso))
            resumen.append({"modelo": modelo, "caso": caso, "llegadas": len(s),
                            **{k: e[k].sum() for k in ("pedida_kwh", "servida_kwh", "pendiente_kwh", "aplazada_kwh",
                                                       "horas_con_cola")},
                            "kwh_dia": e.servida_kwh.sum() / dias, "pico_red_kw": total.max() / 1000,
                            "p95_red_kw": np.quantile(total[:t], cfg["cuantil"]) / 1000,
                            "fuera_sol_pct": 100 * e.fuera_sol_kwh.sum() / e.pedida_kwh.sum()})
            if caso != base:
                continue
            perfiles_red[modelo] = total[:t].reshape(dias, -1).mean(axis=0) / 1000
            por_h = 60 // paso
            w_h = np.pad(w, ((0, 0), (0, -w.shape[1] % por_h))).reshape(len(est), -1, por_h).sum(axis=2)
            i, h = np.where(w_h > 0)
            kwh_h = w_h[i, h] * paso / (60 * 1000)
            assert np.isclose(kwh_h.sum(), e.pedida_kwh.sum())
            horas.append(pd.DataFrame({"station_id": est.station_id.to_numpy()[i], "modelo": modelo,
                                        "t": origen + pd.to_timedelta(h, unit="h"), "kwh_ac": kwh_h}))
            if modelo == cfg["modelo_base"]:
                indicadores = ["pedida_kwh", "pico_w", "fuera_sol_kwh"]
                indices = sorted({i for k in indicadores for i in e[k].nlargest(cfg["candidatas_por_criterio"]).index})
                puestos = e[indicadores].rank(ascending=False, method="min").sum(axis=1)
                candidatas = (e.assign(suma_puestos=puestos).loc[indices]
                              .sort_values(["suma_puestos", "pedida_kwh", "station_id"], ascending=[True, False, True])
                              .reset_index(drop=True))
                candidatas["papel"] = ["elegida" if i == 0 else "alternativa" for i in range(len(candidatas))]
    assert candidatas is not None
    r = pd.DataFrame(resumen)
    recarga.guardar(pd.concat(tabla, ignore_index=True), f"T50_estaciones_{slug}.csv")
    recarga.guardar(r, f"T50_resumen_{slug}.csv")
    recarga.guardar(pd.concat(horas, ignore_index=True), f"T50_perfil_hora_{slug}.csv.gz")
    recarga.guardar(candidatas, f"T50_candidatas_{slug}.csv")
    fig, eje = plt.subplots(figsize=(8, 4), layout="constrained")
    for modelo, serie in perfiles_red.items():
        eje.plot((np.arange(len(serie)) + .5) * paso / 60, serie, label=f"Modelo {modelo.upper()}",
                 linestyle="-" if modelo == "a" else "--")
    eje.set(title=f"Demanda AC diaria media · {slug}", xlabel="Hora local", ylabel="kW AC")
    eje.legend(frameon=False)
    guardar_figura(fig, "estacion_recarga", f"T50_demanda_{slug}")
    return r.loc[(r.modelo == cfg["modelo_base"]) & (r.caso == base)].iloc[0], candidatas.iloc[0]


def alternativa(slug, via, energias, fechas, cfg):
    c = cargar_criterios()
    crit, diseno = c["criterios"][slug], c["diseno"]
    est = leer(f"T89_estaciones_{slug}")
    asignacion = leer(f"T89_viajes_{slug}").query("resultado == 'atendido'")
    llegadas = energias.merge(asignacion[["trip_id", "estacion_destino"]], on="trip_id", validate="one_to_one")
    assert len(llegadas) == len(asignacion)
    llegadas["periodo"] = "mes"
    llegadas.to_parquet(ruta("viajes_limpios").parent / f"T44_entrada_recarga_{slug}.parquet", index=False)
    cap, h = (cfg["patinete"][k] for k in ("bateria_wh", "tiempo_recarga_h"))
    dias = len(fechas)
    ix = pd.Index(est.station_id)
    desgloses = []
    estaciones = []
    for m, tabla, intervalos, horas, _, pico, _ in perfiles(llegadas, ix, (fechas[0], fechas[-1]), 900, cap / h):
        tot = llegadas[f"energia_wh_{m}"].sum()
        assert np.isclose(tot, tabla.energia_wh.sum())
        estaciones.append(tabla)
        guardar_consumo(intervalos, f"T44_perfil_15min_{m}_{slug}.csv.gz")
        guardar_consumo(horas, f"T44_perfil_hora_{m}_{slug}.csv.gz")
        desgloses.append({"modelo": m, "atendidos": len(llegadas), "kwh_bateria": tot / 1000,
                          "kwh_dia_bateria": tot / (1000 * dias), "pico_red_w": pico})
    guardar_consumo(pd.concat(estaciones, ignore_index=True), f"T44_estaciones_{slug}.csv")
    guardar_consumo(pd.DataFrame(desgloses), f"T44_resumen_{slug}.csv")

    mov = cfg["movilidad"]
    red = Red.de_tabla(est, crit.get("radio_m", 300))
    dem = demanda(via, red, crit, mov["factor_rodeo"])
    resumen, diarias, trazas = [], [], []
    for modelo in ("a", "b"):
        wh = energias[f"energia_wh_{modelo}"].to_numpy()
        res = simular(dem, red, est.stock_inicial, est.anclajes, mov["rebalanceo_base_patinetes_dia"],
                      carga=Carga(wh, cap, h, diseno["reserva_bateria_pct"], registrar_traza=True))
        diario = estado_diario(res.traza_carga, fechas, ["mes"] * dias, cap, h)
        assert np.isclose(res.resumen["traccion_kwh"] * 1000, wh[res.viajes.resultado.eq("atendido")].sum())
        resumen.append({"modelo": modelo, "min_soc_pct": diario.min_pct.min(),
                        "atendidos": res.resumen["n_atendido"], "sin_bateria": res.resumen["n_sin_bateria"]})
        diarias.append(diario.assign(modelo=modelo))
        trazas.append(res.traza_carga.assign(modelo=modelo))
    guardar_consumo(pd.DataFrame(resumen), f"T45_resultados_{slug}.csv")
    guardar_consumo(pd.concat(diarias, ignore_index=True), f"T45_soc_unidad_dia_{slug}.csv.gz")
    guardar_consumo(pd.concat(trazas, ignore_index=True), f"T45_traza_{slug}.csv.gz")
    ac, elegida = demanda_electrica(llegadas, est, slug)
    red_resumen = leer(f"T88_red_{slug}").iloc[0]
    inv = leer(f"T89_dimensionado_{slug}").iloc[-1]
    return {"criterio": slug, "etiqueta": crit["etiqueta"], "estaciones": len(est),
            "pct_cubiertas": red_resumen.pct_cubiertas, "atendidos": inv.n_atendido, "flota": inv.flota,
            "anclajes": inv.anclajes, "kwh_dia_bateria": desgloses[0]["kwh_dia_bateria"],
            "kwh_dia_ac": ac.kwh_dia, "pico_red_kw_ac": ac.pico_red_kw,
            "min_soc_pct_a": resumen[0]["min_soc_pct"], "estacion_recarga": elegida.station_id}


def principal():
    via = viajes_mes()
    energias = pd.read_parquet(ruta("viajes_limpios").parent / "T43_energia_viaje.parquet",
                              columns=["trip_id", "tsD", *ENERGIA])
    energias = energias.set_index("trip_id").loc[via.trip_id].reset_index()
    fechas = pd.DatetimeIndex(via.tsO.dt.tz_localize(None).dt.normalize().unique()).sort_values()
    base = leer("T91_barrido_r300").query("dimensionado_archivado").iloc[0]
    ruta_t50 = RAIZ / "resultados/tablas/estacion_recarga"
    ac = pd.read_csv(ruta_t50 / "T50_resumen.csv").query("modelo == 'a' and caso == 'cargadores_100'").iloc[0]
    eleccion = pd.read_csv(ruta_t50 / "T50_candidatas.csv").loc[0, "station_id"]
    soc = pd.read_csv(RAIZ / "resultados/tablas/consumo/T45_resultados.csv").query("modelo == 'a'").min_soc_pct.min()
    comparacion = [{"criterio": "r300", "etiqueta": "Radio de 300 m", "estaciones": base.estaciones,
                    "pct_cubiertas": base.pct_cubiertas, "atendidos": base.n_atendido, "flota": base.flota,
                    "anclajes": base.anclajes, "kwh_dia_bateria": base.kwh_dia_bateria, "kwh_dia_ac": ac.kwh_dia,
                    "pico_red_kw_ac": ac.pico_red_kw, "min_soc_pct_a": soc, "estacion_recarga": eleccion}]
    cfg = cargar_config()
    for slug in ("r400", "r500", "x25"):
        fila = alternativa(slug, via, energias, fechas, cfg)
        comparacion.append(fila)
        print(fila, flush=True)
    guardar(pd.DataFrame(comparacion), "T90_comparacion")


if __name__ == "__main__":
    principal()
