"""T147. Alternativa de 889 plazas, manteniendo las estaciones y la flota de T32.

Desde la raíz, con el entorno del proyecto y PYTHONPATH=.;movilidad
    python movilidad/alternativa_anclajes.py

Solo produce tablas T147. Usa el piloto, las estaciones T39 de referencia y los
resultados de T28, T52, T55 y T59. El coste sigue las partidas de T118.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

# Los módulos de estaciones y consumo tienen utilidades homónimas.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "estacion_recarga"))
import balance
from acogida import cargar_criterios
from anual import solar_anual_kwp
from bateria import Carga
from carga_red_anual import perfil_ac
from cargador_compartido import cola
from comun.config import carpeta_tablas
from comun.datos import cargar_viajes
from demanda import cargar_ajustes
from inventario import Demanda, dimensionar, referencia, repartir_flota, simular
from optimizacion_carga import reforzar
from politicas_carga import preparar, red_y_demanda
from redes import leer

SALIDA = carpeta_tablas("movilidad")
ENERGIA = cargar_ajustes()
UMBRAL = ENERGIA["carga_red_anual"]["servicio_cubiertos_min_pct"]
CUANTILES = {"base": .90, "alternativa": .86}
FLOTA = 400


def guardar(nombre, filas):
    tabla = pd.DataFrame(filas)
    tabla.to_csv(SALIDA / f"T147_{nombre}.csv", index=False, float_format="%.8f", lineterminator="\n")


def plan(ref, nombre):
    stock, plazas = dimensionar(ref, CUANTILES[nombre])
    return repartir_flota(stock, plazas, FLOTA), plazas


def ejecutar(dem, wh, red, reparto, cfg, limite, detalle=False):
    stock, plazas = reparto
    assert stock.sum() == FLOTA and np.all(stock <= plazas)
    pat = cfg["patinete"]
    carga = Carga(wh, pat["bateria_wh"], pat["tiempo_recarga_h"],
                  cargar_criterios()["diseno"]["reserva_bateria_pct"],
                  politica="compartidos", cargadores=(1,) * red.n,
                  registrar_traza=detalle, registrar_sesiones=detalle)
    r = simular(dem, red, stock.copy(), plazas.copy(), limite, carga=carga)
    f = r.resumen
    assert np.array_equal(dem.trip_id, r.viajes.trip_id)
    assert sum(f["n_" + k] for k in ("atendido", "sin_patinete", "sin_anclaje", "sin_bateria")) == f["cubiertas"]
    assert f["patinetes_movidos"] <= limite * len(r.noches)
    return r


def servicio(r):
    f = r.resumen
    datos = {k: f[k] for k in ("flota", "anclajes", "solicitudes", "cubiertas", "n_atendido",
                              "n_sin_cobertura", "n_sin_patinete", "n_sin_anclaje", "n_sin_bateria",
                              "pct_atendidos_cubiertos", "pct_atendidos_total", "patinetes_movidos",
                              "km_rebalanceo", "viajes_con_desvio", "pendiente_kwh")}
    datos["margen_viajes"] = int(f["n_atendido"] - np.ceil(f["cubiertas"] * UMBRAL / 100))
    return datos


def periodos(dem, r, escenario, nombre):
    t = r.viajes
    dia = pd.to_datetime(dem.t_o, unit="s")
    p = pd.DataFrame(dict(atendido=t.resultado.eq("atendido"), cubierto=t.resultado.ne("sin_cobertura"),
                          sin_plaza=t.resultado.eq("sin_anclaje"), sin_patinete=t.resultado.eq("sin_patinete")))
    grupos = {"mes": dia.month} if escenario != "febrero" else {"dia": dia.day, "semana": (dia.day - 1) // 7 + 1}
    for tipo, indice in grupos.items():
        for i, g in p.groupby(indice):
            yield dict(escenario=escenario, red=nombre, periodo=tipo, numero=i, **g.sum().to_dict(),
                       servicio_pct=100 * g.atendido.sum() / g.cubierto.sum())


def detalle_febrero(r, nombre, d, por_estacion, pat):
    c, _ = cola(r, pat["bateria_wh"], len(r.estaciones), 28)
    precio = d.set_index("trip_id").loc[r.viajes.trip_id, "price_eur"].to_numpy()
    a = r.viajes.resultado.eq("atendido")
    campos = ["stock_inicial", "anclajes", "salidas", "llegadas", "pct_tiempo_vacia", "pct_tiempo_llena"]
    por_estacion.append(r.estaciones.set_index("station_id")[campos].add_suffix("_" + nombre))
    return dict(ingresos_eur=precio[a].sum(), espera_p95_min=c["espera_p95_min"],
                cola_max=c["cola_max"], noches_al_limite=r.noches.patinetes_movidos.eq(100).sum())


def perfiles(r, cfg, red, inicio, fin, escenario, panel):
    p = cfg["patinete"]
    eta = ENERGIA["demanda"]["eta_cargador"]
    cuartos = perfil_ac(r.sesiones, red.n, inicio, fin, p["bateria_wh"] / p["tiempo_recarga_h"], eta)
    posicion = list(red.ids).index(panel.station_id)
    demanda = cuartos[posicion].reshape(-1, 4).sum(axis=1)
    if escenario == "febrero":
        sol = balance.solar_febrero_kwp().to_numpy()
    else:
        # La simulación conserva las 24 horas civiles. Sumar la generación de las
        # horas duplicadas y rellenar la omitida mantiene la producción anual.
        s = solar_anual_kwp()
        reloj = pd.to_datetime(np.arange(inicio, fin, 3600), unit="s")
        sol = s.groupby(s.index.tz_localize(None)).sum().reindex(reloj, fill_value=0).to_numpy()
        np.testing.assert_allclose(sol.sum(), s.sum())
    datos = dict(soc_min_pct=100 * r.traza_carga.energia_wh.min() / p["bateria_wh"],
                 demanda_ac_kwh=cuartos.sum(), pico_15min_kw=cuartos.sum(axis=0).max() * 4,
                 colosseo_kwh=demanda.sum())
    bateria = balance.Bateria.del_enunciado("b4")
    for nombre, factor in [("normal", 1.), ("baja", .60)]:
        produccion = sol * panel.kwp * factor
        # Febrero empieza al mínimo útil. En el año repetido se conserva
        # el saldo de un ciclo previo y se comprueba que el ciclo se cierra.
        b0 = 0.
        if escenario != "febrero":
            b0 = balance.simular(demanda, produccion, bateria, red=False).b_fin.iloc[-1]
        t = balance.simular(demanda, produccion, bateria, red=False, b0=b0)
        assert balance.cierre(t)[0]
        if escenario != "febrero":
            np.testing.assert_allclose(b0, t.b_fin.iloc[-1], atol=1e-8)
        datos[f"sin_servir_{nombre}_kwh"] = t.sin_servir.sum()
        datos[f"autonomia_{nombre}_pct"] = balance.indicadores(t, bateria)["autonomia_horas_pct"]
    return datos


def principales():
    cfg, estaciones, red, dem, _ = red_y_demanda()
    ref = referencia(dem, red.n)
    planes = {k: plan(ref, k) for k in CUANTILES}
    s, a = planes["base"]
    np.testing.assert_array_equal(s, estaciones.stock_inicial)
    np.testing.assert_array_equal(a, estaciones.anclajes)
    assert (red.n, red.radio, a.sum(), planes["alternativa"][1].sum()) == (128, 300, 978, 889)
    limite = cfg["movilidad"]["rebalanceo_base_patinetes_dia"]
    assert limite == 100
    panel = pd.read_csv(SALIDA.parent / "estacion_recarga/T55_ficha_diseno.csv").iloc[0]
    d = cargar_viajes()
    filas, cortes, por_estacion = [], [], []
    for escenario in ("febrero", "plana", "verano_50"):
        demanda, wh, inicio, fin = preparar(escenario)
        estados = {}
        for nombre, recursos in planes.items():
            r = ejecutar(demanda, wh, red, recursos, cfg, limite, True)
            f = dict(escenario=escenario, red=nombre, **servicio(r))
            f.update(perfiles(r, cfg, red, inicio, fin, escenario, panel))
            cortes.extend(periodos(demanda, r, escenario, nombre))
            if escenario == "febrero":
                f.update(detalle_febrero(r, nombre, d, por_estacion, cfg["patinete"]))
                estados[nombre] = r.viajes.set_index("trip_id").resultado
                assert f["n_atendido"] == {"base": 18861, "alternativa": 18762}[nombre]
            filas.append(f)
            print(escenario, nombre, f["n_atendido"], f["pct_atendidos_cubiertos"], flush=True)
            del r
        if escenario == "febrero":
            t = pd.DataFrame(estados).join(d.set_index("trip_id").price_eur)
            guardar("cruce", t.groupby(["base", "alternativa"]).price_eur.agg(viajes="size", ingresos_eur="sum").reset_index())
            e = pd.concat(por_estacion, axis=1).reset_index()
            guardar("estaciones", leer("T28_ubicacion_edificios")[["estacion", "station_id"]].merge(e, validate="1:1"))
    guardar("resultados", filas)
    guardar("periodos", cortes)


def contraste():
    """Cruzar stock y plazas, variar el rebalanceo y someter ambos diseños a los mismos viajes extra."""
    cfg, _, red, dem, wh = red_y_demanda()
    ref = referencia(dem, red.n)
    planes = {k: plan(ref, k) for k in CUANTILES}
    cruces, pruebas, semanas = [], [], []
    for origen, (st, _) in planes.items():
        for destino, (_, cap) in planes.items():
            for limite in ([0, 100, 220] if origen == destino else [100]):
                r = ejecutar(dem, wh, red, (st, cap), cfg, limite)
                cruces.append(dict(stock=origen, plazas=destino, limite=limite, **servicio(r)))
    guardar("control", cruces)

    # Ajustar solo los recursos con los otros 21 días. Se separa cada
    # semana antes de calcular los saldos para evitar fugas entre cortes.
    d = cargar_viajes()
    bloques = []
    for numero in range(4):
        parte = d.loc[((d.tsO.dt.day - 1) // 7).eq(numero)].reset_index(drop=True)
        demanda = Demanda.de_viajes(parte, red)
        consumo = parte.dis_m.to_numpy() * cfg["patinete"]["consumo_wh_km"] / 1000
        bloques.append((demanda, consumo, referencia(demanda, red.n)))
    for i, (prueba, consumo, _) in enumerate(bloques):
        ajuste = {k: np.hstack([ref[k] for j, (_, _, ref) in enumerate(bloques) if j != i])
                  for k in ("necesidad", "excedente")}
        for nombre in CUANTILES:
            r = ejecutar(prueba, consumo, red, plan(ajuste, nombre), cfg, 100)
            semanas.append(dict(semana=i + 1, red=nombre, **servicio(r)))
    guardar("validacion", semanas)

    # Las réplicas son sensibilidad al reparto de la demanda adicional, no
    # meses independientes. Cada semilla se aplica al mismo par de diseños.
    for extra in (.01, .05, .10, .25):
        for j in range(12):
            semilla = ENERGIA["estres"]["semilla"] + j
            demanda, consumo = reforzar(dem, wh, extra, semilla)
            for nombre, recursos in planes.items():
                r = ejecutar(demanda, consumo, red, recursos, cfg, 100)
                pruebas.append(dict(extra_pct=int(extra * 100), semilla=semilla, red=nombre, **servicio(r)))
        print("Demanda adicional", extra, flush=True)
    guardar("demanda", pruebas)


def economia():
    """Umbral de coste evitable por plaza. T118 presupuesta por estación completa."""
    from coste_sistema import datos_fijos, tabla_costes

    mes = pd.read_csv(SALIDA / "T147_resultados.csv").query("escenario == 'febrero'").set_index("red")
    tarifa = ENERGIA["carga_red_anual"]["tarifa_eurostat_ia_eur_kwh"]
    filas = []
    for nombre, f in mes.iterrows():
        ingresos = f.ingresos_eur * 365 / 28
        assert f.sin_servir_normal_kwh < 1e-8
        electricidad = (f.demanda_ac_kwh - f.colosseo_kwh) * tarifa * 365 / 28
        tabla = tabla_costes(FLOTA, 128, f.n_atendido / (FLOTA * 28), ingresos, electricidad, **datos_fijos())
        costes = tabla.loc[tabla.tipo == "anual", "eur"].sum()
        filas.append(dict(red=nombre, ingresos_eur=ingresos, electricidad_eur=electricidad,
                          costes_eur=costes, saldo_eur=ingresos - costes))
    ahorro_plazas = mes.at["base", "anclajes"] - mes.at["alternativa", "anclajes"]
    for f in filas:
        f["umbral_anual_por_plaza_eur"] = (filas[0]["saldo_eur"] - f["saldo_eur"]) / ahorro_plazas
    guardar("economia", filas)


if __name__ == "__main__":
    principales()
    contraste()
    economia()
