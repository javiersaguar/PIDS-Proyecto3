"""T102. Dimensiona cargadores y contrasta el balance solar de las redes finalistas."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

import balance
from acogida import demanda
from bateria import Carga
from carga_solar import energia_horaria
from comun.config import cargar_config
from costes import ajustes as ajustes_costes, precio_electricidad
from demanda import TABLAS, cargar_ajustes
from distancias_a_pie import denso
from inventario import Demanda, Red, simular
from redes import guardar, leer
from soluciones_red import preparar, umbral_estricto

CASOS = ("recta_r300_referencia", "pie_r500_84", "pie_r500_95")


def simultaneos(sesiones, n):
    """Máximo exacto de cargas simultáneas; una sesión que termina libera su plaza."""
    pico = np.zeros(n, int)
    for estacion, s in sesiones.loc[sesiones.fin.gt(sesiones.inicio)].groupby("estacion"):
        t = np.r_[s.inicio, s.fin]
        delta = np.r_[np.ones(len(s), int), -np.ones(len(s), int)]
        orden = np.lexsort((delta, t))
        acumulado = delta[orden].cumsum()
        assert acumulado.min(initial=0) == 0 and acumulado[-1] == 0
        pico[estacion] = acumulado.max(initial=0)
    return pico


def reforzar(dem, wh, fraccion, semilla):
    """Clona solicitudes completas y reparte sus nuevos inicios dentro de su hora observada."""
    rng = np.random.default_rng(semilla)
    extra = rng.choice(dem.n, int(round(fraccion * dem.n)), replace=True)
    segundos = (dem.t_o[extra] // 3600) * 3600 + rng.integers(0, 3600, len(extra))
    cola = segundos + dem.t_d[extra] - dem.t_o[extra]
    opciones = [a + [a[i] for i in extra] for a in (dem.opc_o, dem.dist_o, dem.opc_d, dem.dist_d)]
    reforzada = Demanda(np.arange(dem.n + len(extra)), np.r_[dem.t_o, segundos],
                        np.r_[dem.t_d, cola], *opciones)
    return reforzada, np.r_[wh, wh[extra]]


def ventanas_de_produccion(solar):
    """Ventanas comunes de horas con PVWatts positivo, tomadas de las tablas de T52."""
    hora = solar.index.tz_localize(None).to_numpy(dtype="datetime64[s]").astype(np.int64)
    bordes = np.diff(np.r_[False, solar.to_numpy() > 0, False].astype(int))
    return tuple(zip(hora[bordes[:-1] == 1], hora[bordes[1:] == -1] + 3600))


def energia_por_estacion(sesiones, n, wh_por_s, eta):
    h = balance.horas_febrero()
    tabla = np.zeros((n, len(h)))
    for i, s in sesiones.groupby("estacion"):
        tabla[i] = energia_horaria(s, wh_por_s, eta).to_numpy()
    return tabla


def muestras_inventario(traza, sesiones, horas, n, wh_por_s, umbral_wh, capacidad_wh):
    """Cuenta patinetes listos y pendientes de cargar al comienzo de cada hora."""
    listos = np.zeros((n, len(horas)), int)
    esperando = np.zeros_like(listos)
    cargando_por_unidad = {u: s for u, s in sesiones.groupby("unidad")}
    inventario = traza.loc[traza.evento.isin(["inicio", "llegada", "rebalanceo", "salida"])]
    for unidad, movimientos in inventario.groupby("unidad"):
        movimientos = movimientos.sort_values("t", kind="stable")
        t = movimientos.t.to_numpy()
        posiciones = np.searchsorted(t, horas, side="right") - 1
        vigente = movimientos.iloc[np.maximum(0, posiciones)]
        energia = vigente.energia_wh.to_numpy()
        cargando = np.zeros(len(horas), bool)
        sesiones_u = cargando_por_unidad.get(unidad)
        if sesiones_u is not None:
            sesiones_u = sesiones_u.loc[sesiones_u.fin.gt(sesiones_u.inicio)].sort_values("inicio")
            ini, fin = sesiones_u.inicio.to_numpy(), sesiones_u.fin.to_numpy()
            acumulado = np.r_[0., (fin - ini).cumsum()]

            def segundos(instantes):
                p = np.searchsorted(fin, instantes, side="right")
                seguro = np.minimum(p, len(fin) - 1)
                parcial = np.clip(instantes - ini[seguro], 0, fin[seguro] - ini[seguro])
                return acumulado[p] + np.where(p < len(fin), parcial, 0)

            if len(fin):
                energia = energia + wh_por_s * (segundos(horas) - segundos(vigente.t.to_numpy()))
                p = np.searchsorted(fin, horas, side="right")
                cargando = (p < len(fin)) & (horas >= ini[np.minimum(p, len(fin) - 1)])
        anclado = (posiciones >= 0) & vigente.evento.ne("salida").to_numpy()
        activos = anclado & (energia + 1e-8 >= umbral_wh)
        en_espera = anclado & ~cargando & (energia + 1e-8 < capacidad_wh)
        estaciones = vigente.estacion.to_numpy(int)
        listos[estaciones[activos], np.flatnonzero(activos)] += 1
        esperando[estaciones[en_espera], np.flatnonzero(en_espera)] += 1
    return listos, esperando


def simular_caso(nombre):
    viajes, cat, criterios, pie = preparar()
    cfg = cargar_config()
    pat, mov = cfg["patinete"], cfg["movilidad"]
    est = leer("T101_estaciones").query("red_id == @nombre")
    if est.empty:
        raise ValueError(f"No hay emplazamientos para {nombre}.")
    distancia, slug = est.iloc[0][["distancia", "criterio"]]
    politica_stock = "archivado" if est.clase.iloc[0] == "referencia" else "fijo"
    ids = est.candidate_id.tolist()
    stock = (leer("T101_operacion_estaciones").query("red_id == @nombre and politica == @politica_stock")
             .set_index("station_id").loc[ids])
    inv, plazas = (stock[k].to_numpy(int) for k in ("stock_inicial", "anclajes"))
    columnas = pd.Series(cat.index, index=cat.candidate_id).loc[ids].to_numpy()
    regla = umbral_estricto(criterios["criterios"][slug])
    red = Red.de_tabla(est.assign(station_id=ids), regla["radio_m"])
    dem = demanda(viajes, red, regla, mov["factor_rodeo"], pie=denso(pie, columnas) if distancia == "pie" else None)
    wh = viajes.dis_m.to_numpy(float) * pat["consumo_wh_km"] / 1000
    energia = cargar_ajustes()
    estres = energia["estres"]
    reforzada, wh_estres = reforzar(dem, wh, estres["demanda_extra"], estres["semilla"])
    demandas = {"febrero": (dem, wh), "alta_demanda": (reforzada, wh_estres)}
    eta = energia["demanda"]["eta_cargador"]
    coste_kwh = precio_electricidad()[ajustes_costes()["precio_electricidad"]]["media"]
    ficha = pd.read_csv(TABLAS / "T55_ficha_diseno.csv").iloc[0]
    solar_kwp = balance.solar_febrero_kwp()
    solar = solar_kwp * ficha.kwp
    bateria = balance.Bateria.del_enunciado(f"b{int(ficha.bateria_nominal_kwh)}")
    assert np.isclose(bateria.potencia_kw, ficha.bateria_kw) and np.isclose(bateria.util_kwh, ficha.bateria_util_kwh)
    reserva = energia["carga_solar"]
    objetivo = criterios["diseno"]["servicio_cubiertos_pct"]
    ventana = ventanas_de_produccion(solar_kwp)
    wh_por_s = pat["bateria_wh"] / (3600 * pat["tiempo_recarga_h"])
    horas_feb = solar.index.tz_localize(None).to_numpy(dtype="datetime64[s]").astype(np.int64)
    franjas = cfg["exploracion"]["franjas_horarias"]
    cache = {}

    def ejecutar(periodo, politica, cargadores=None):
        dm, consumo = demandas[periodo]
        copia = Carga(consumo, pat["bateria_wh"], pat["tiempo_recarga_h"],
                      criterios["diseno"]["reserva_bateria_pct"], registrar_traza=True,
                      registrar_sesiones=True)
        parametros = {"politica": politica}
        if cargadores is not None:
            parametros["cargadores"] = tuple(cargadores)
        if politica in ("sol", "sol_reserva"):
            parametros["ventanas"] = ventana
        if politica == "sol_reserva":
            parametros.update(listos_min=reserva["listos_min"], listo_pct=reserva["listo_pct"],
                              espera_max_s=reserva["espera_max_h"] * 3600)
        key = (periodo, politica, parametros.get("cargadores"))
        if key in cache:
            return cache[key]
        r = simular(dm, red, inv, plazas, mov["rebalanceo_base_patinetes_dia"],
                    carga=replace(copia, **parametros))
        f = r.resumen
        assert sum(f[f"n_{c}"] for c in ("atendido", "sin_cobertura", "sin_patinete", "sin_anclaje",
                                       "sin_bateria")) == f["solicitudes"]
        assert r.estaciones.salidas.sum() == r.estaciones.llegadas.sum() == f["n_atendido"]
        assert r.estaciones.stock_final.sum() == f["flota"]
        picos = simultaneos(r.sesiones, red.n)
        if cargadores is not None:
            assert np.all(picos <= cargadores)
        h = energia_por_estacion(r.sesiones, red.n, wh_por_s, eta)
        assert h.sum() <= f["recargada_kwh"] / eta + 1e-8
        cache[key] = r, picos, h
        return cache[key]

    def preserva(periodo, r):
        base = ejecutar(periodo, "anclaje")[0].resumen
        return (r.resumen["n_atendido"] >= base["n_atendido"]
                and r.resumen["n_sin_bateria"] <= base["n_sin_bateria"])

    ratios = {f"uno_cada_{n}": np.maximum(1, (plazas + n - 1) // n) for n in (2, 4)}
    tamano = ratios["uno_cada_4"]
    for periodo in demandas:
        r, _, _ = ejecutar(periodo, "compartidos", tamano)
        # Si compartir 1:4 pierde más viajes que el diseño inmediato, probar la razón 1:2.
        if not preserva(periodo, r):
            tamano = ratios["uno_cada_2"]
    for periodo in demandas:
        if not preserva(periodo, ejecutar(periodo, "compartidos", tamano)[0]):
            tamano = plazas
            break
    ajuste = np.maximum(1, np.maximum.reduce([ejecutar(p, "compartidos", tamano)[1] for p in demandas]))
    for periodo in demandas:
        r, _, _ = ejecutar(periodo, "compartidos", ajuste)
        anterior, _, _ = ejecutar(periodo, "compartidos", tamano)
        assert r.viajes.equals(anterior.viajes) and np.isclose(r.resumen["recargada_kwh"], anterior.resumen["recargada_kwh"])
    # Reducir primero al mínimo físico. Donde cambia el servicio, ensayar un
    # cargador adicional en las estaciones de salida de los viajes afectados.
    minima = np.ones_like(plazas)
    cercanas = {p: d.mas_cercana()[0] for p, (d, _) in demandas.items()}
    for _ in range(int(ajuste.max())):
        pendientes = np.zeros(red.n, bool)
        cumple = True
        for periodo in demandas:
            r, _, _ = ejecutar(periodo, "compartidos", minima)
            if not preserva(periodo, r):
                cumple = False
                base, _, _ = ejecutar(periodo, "anclaje")
                afectados = base.viajes.resultado.eq("atendido") & r.viajes.resultado.ne("atendido")
                pendientes[cercanas[periodo][afectados & (cercanas[periodo] >= 0)]] = True
        if cumple:
            ajuste = minima.copy()
            break
        subir = pendientes & (minima < ajuste)
        if not subir.any():
            break
        minima[subir] += 1
    _, _, h_base = ejecutar("febrero", "compartidos", ajuste)
    sitio_conocido = ficha.station_id
    actual = f"t86_{sitio_conocido}"
    sitio = ids.index(actual) if actual in ids else int(np.minimum(h_base, solar.to_numpy()).sum(axis=1).argmax())
    filas, recursos, balances = [], [], []

    variantes = [("por_anclaje", "anclaje", plazas), *[(k, "compartidos", v) for k, v in ratios.items()],
                 ("ajustada", "compartidos", ajuste)]
    if np.any(ajuste > 1):
        variantes.insert(3, ("uno_por_estacion", "compartidos", np.ones_like(plazas)))
    for politica in ("umbral", "sol", "sol_reserva"):
        necesario = np.maximum(1, np.maximum.reduce([ejecutar(p, politica)[1] for p in demandas]))
        variantes.append((politica, politica, necesario))

    for etiqueta, politica, hardware in variantes:
        assert np.all(hardware <= plazas)
        print(f"T102 · {nombre} · {etiqueta} · {hardware.sum()} cargadores", flush=True)
        for periodo in demandas:
            r, picos, h = ejecutar(periodo, politica, hardware if politica == "compartidos" else None)
            assert np.all(picos <= hardware)
            f = r.resumen
            medidas = {k: f[k] for k in ("solicitudes", "cubiertas", "n_atendido", "pct_atendidos_cubiertos",
                                          "n_sin_anclaje", "n_sin_patinete", "n_sin_cobertura")}
            filas.append({**medidas, "escenario": nombre, "estaciones": red.n, "flota": f["flota"],
                          "anclajes": f["anclajes"], "periodo": periodo, "politica": etiqueta,
                          "cargadores": int(hardware.sum()),
                          "potencia_instalada_kw": hardware.sum() * wh_por_s * 3600 / eta / 1000,
                          "pico_carga_kw_horario": h.sum(axis=0).max(),
                          "sin_bateria": f["n_sin_bateria"], "pendiente_kwh": f["pendiente_kwh"],
                          "soc_min_pct": 100 * r.traza_carga.energia_wh.min() / pat["bateria_wh"],
                          "cumple_servicio": f["pct_atendidos_cubiertos"] >= objetivo,
                          "consumo_ac_feb_kwh": h.sum()})
            e = pd.DataFrame({"escenario": nombre, "politica": etiqueta, "periodo": periodo,
                              "station_id": ids, "anclajes": plazas, "cargadores": hardware,
                              "pico_simultaneo": picos, "demanda_feb_kwh": h.sum(axis=1)})
            cap = pat["bateria_wh"]
            listos, espera = muestras_inventario(r.traza_carga, r.sesiones, horas_feb, red.n, wh_por_s,
                                                cap * reserva["listo_pct"] / 100, cap)
            assert np.all(listos.max(axis=1) <= plazas) and np.all(espera.max(axis=1) <= plazas)
            e["espera_carga_pico_muestreo"] = espera.max(axis=1)
            e["horas_con_espera_carga_pct"] = 100 * (espera > 0).mean(axis=1)
            for franja, (a, b) in franjas.items():
                grupo = listos[:, (solar.index.hour >= a) & (solar.index.hour < b)]
                e[f"listos_media_{franja}"] = grupo.mean(axis=1)
                e[f"horas_sin_listos_pct_{franja}"] = 100 * (grupo == 0).mean(axis=1)
            recursos.append(e)
            factores = {"normal": 1.0, "poco_sol": estres["factor_solar"]}
            for clima, factor in factores.items():
                for suministro, generacion, bat in (
                    ("red", np.zeros(len(solar)), balance.SIN_BATERIA),
                    ("solar_red", solar.to_numpy() * factor, balance.SIN_BATERIA),
                    ("solar_bateria_red", solar.to_numpy() * factor, bateria),
                ):
                    if suministro == "red" and clima != "normal":
                        continue
                    t = balance.simular(h[sitio], generacion, bat)
                    assert balance.cierre(t)[0]
                    red_sitio = t.red.sum()
                    ahorro = (h[sitio].sum() - red_sitio) * coste_kwh
                    balances.append({
                        "escenario": nombre, "politica": etiqueta, "periodo": periodo, "clima": clima,
                        "suministro": suministro, "station_id": ids[sitio],
                        "emplazamiento": "T52" if ids[sitio] == actual else "potencial con exposición T52",
                        "kwp": float(ficha.kwp) if suministro != "red" else 0,
                        "bateria_kwh": bat.nominal_kwh,
                        "red_sitio_kwh": red_sitio, "red_total_kwh": h.sum() - h[sitio].sum() + red_sitio,
                        "pico_red_total_horario_kw": (h.sum(axis=0) - h[sitio] + t.red.to_numpy()).max(),
                        "solar_util_kwh": t.directa.sum() + t.descarga.sum(),
                        "energia_almacenada_final_kwh": t.b_fin.iloc[-1],
                        "solar_vertido_kwh": t.vertido.sum(),
                        "ahorro_electricidad_eur_feb": ahorro,
                    })
    return filas, recursos, balances


def principal():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--redes", nargs="+", default=CASOS)
    args = ap.parse_args()
    filas, recursos, balances = [], [], []
    with ProcessPoolExecutor(max_workers=min(3, len(args.redes))) as pool:
        for f, r, b in pool.map(simular_caso, args.redes):
            filas.extend(f)
            recursos.extend(r)
            balances.extend(b)
    guardar(pd.DataFrame(filas).convert_dtypes(), "T102_comparacion")
    guardar(pd.concat(recursos, ignore_index=True), "T102_estaciones")
    guardar(pd.DataFrame(balances).convert_dtypes(), "T102_solar")


if __name__ == "__main__":
    principal()
