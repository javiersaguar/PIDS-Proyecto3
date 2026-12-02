"""Casos pequeños del simulador de inventario (T32). Se ejecuta desde la raíz:

    python movilidad/test_inventario.py
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from inventario import Demanda, Red, dimensionar, referencia, repartir, repartir_flota, simular  # noqa: E402
from bateria import Carga  # noqa: E402

DIA = 86_400
T0 = 10 * DIA + 8 * 3600   # un día cualquiera a las 8 h


def red(n, entre=None):
    entre = np.ones((n, n)) * 100 - np.eye(n) * 100 if entre is None else np.asarray(entre, float)
    return Red(np.array([f"E{i}" for i in range(n)]), np.zeros(n), np.zeros(n), 300.0, entre)


def demanda(viajes):
    """viajes: (t_o, t_d, opciones de origen, opciones de destino); distancias 0, 10, 20…"""
    t_o = np.array([v[0] for v in viajes], np.int64)
    t_d = np.array([v[1] for v in viajes], np.int64)
    opc_o = [np.array(v[2], int) for v in viajes]
    opc_d = [np.array(v[3], int) for v in viajes]
    return Demanda(np.arange(len(viajes)), t_o, t_d, opc_o, [10.0 * np.arange(len(x)) for x in opc_o],
                   opc_d, [10.0 * np.arange(len(x)) for x in opc_d])


def sim(dem, r, stock, anclajes, rebalanceo=0, **kw):
    return simular(dem, r, stock, anclajes, rebalanceo, factor_rodeo=1.0, **kw)


def test_llegada_antes_que_salida():
    # E0 empieza vacía; un patinete llega a E0 en el mismo segundo en que otro viaje sale de allí.
    dem = demanda([(T0, T0 + 600, [1], [0]), (T0 + 600, T0 + 900, [0], [1])])
    r = sim(dem, red(2), [0, 1], [2, 2])
    assert list(r.viajes["resultado"]) == ["atendido", "atendido"]


def test_reserva_de_anclaje():
    # E1 tiene un solo anclaje. El primer viaje lo reserva; el segundo, que sale antes de que
    # llegue el primero, no encuentra hueco.
    dem = demanda([(T0, T0 + 600, [0], [1]), (T0 + 60, T0 + 300, [2], [1])])
    r = sim(dem, red(3), [1, 0, 1], [2, 1, 2])
    assert list(r.viajes["resultado"]) == ["atendido", "sin_anclaje"]
    # El patinete del viaje rechazado no se ha movido.
    assert list(r.estaciones["stock_final"]) == [0, 1, 1]


def test_viaje_circular_usa_su_hueco():
    # Estación llena (1 de 1): el viaje que vuelve a ella cabe en el hueco que deja al salir.
    dem = demanda([(T0, T0 + 600, [0], [0])])
    r = sim(dem, red(1), [1], [1])
    assert r.viajes.loc[0, "resultado"] == "atendido"


def test_desvio_dentro_del_radio():
    # La más cercana del origen está vacía: con desvío se toma la segunda.
    dem = demanda([(T0, T0 + 600, [0, 1], [2])])
    con = sim(dem, red(3), [0, 1, 0], [2, 2, 2])
    sin = sim(dem, red(3), [0, 1, 0], [2, 2, 2], desvio=False)
    assert con.viajes.loc[0, "resultado"] == "atendido"
    assert con.viajes.loc[0, "estacion_origen"] == "E1" and con.viajes.loc[0, "desvio_origen_m"] == 10
    assert sin.viajes.loc[0, "resultado"] == "sin_patinete"


def test_desvio_respeta_pareja_acogida():
    # E0 dispone de patinete, pero su único destino compatible, E2, está lleno.
    # E1 permite llegar a E3. Cruzar E0 y E3 incumpliría el criterio del viaje.
    dem = demanda([(T0, T0 + 600, [0, 1], [2, 3])])
    dem.destinos_compatibles = lambda i, origen, destinos: [k for k in destinos if k == origen]
    con = sim(dem, red(4), [1, 1, 1, 0], [1, 1, 1, 1])
    sin = sim(dem, red(4), [1, 1, 1, 0], [1, 1, 1, 1], desvio=False)
    assert tuple(con.viajes.loc[0, ["estacion_origen", "estacion_destino"]]) == ("E1", "E3")
    assert sin.viajes.loc[0, "resultado"] == "sin_anclaje"


def test_sin_cobertura_no_toca_el_inventario():
    dem = demanda([(T0, T0 + 600, [], [0]), (T0, T0 + 600, [0], [])])
    r = sim(dem, red(1), [1], [2])
    assert list(r.viajes["resultado"]) == ["sin_cobertura", "sin_cobertura"]
    assert r.estaciones.loc[0, "stock_final"] == 1


def test_carga_fraccionaria_y_recuperacion_en_anclaje():
    dem = demanda([(T0, T0 + 60, [0], [0]), (T0 + 60, T0 + 120, [0], [0]),
                   (T0 + 420, T0 + 480, [0], [0])])
    r = sim(dem, red(1), [1], [1], carga=Carga(np.array([70.25, 30.5, 30.5]), 100, 1))
    assert r.viajes["resultado"].tolist() == ["atendido", "sin_bateria", "atendido"]
    assert np.isclose(r.resumen["traccion_kwh"], 0.10075)
    assert np.isclose(r.resumen["traccion_kwh"], r.resumen["recargada_kwh"] + r.resumen["pendiente_kwh"])


def test_sin_recarga_en_anclaje_agota_la_bateria():
    # Sin recarga, la segunda salida ya no tiene energía aunque pasen horas en el anclaje.
    dem = demanda([(T0, T0 + 60, [0], [0]), (T0 + 7200, T0 + 7260, [0], [0])])
    r = sim(dem, red(1), [1], [1], carga=Carga(np.array([70., 40.]), 100, 1, recarga_en_anclaje=False))
    assert r.viajes["resultado"].tolist() == ["atendido", "sin_bateria"]
    assert r.resumen["n_sin_bateria"] == 1
    assert np.isclose(r.resumen["recargada_kwh"], 0)
    assert np.isclose(r.resumen["pendiente_kwh"], 0.07)


def test_cierre_conserva_reserva_y_desvia_nuevas_asignaciones():
    dem = demanda([(T0, T0 + 600, [0], [1]), (T0 + 100, T0 + 200, [0], [1, 2]),
                   (T0 + 100, T0 + 200, [1], [0])])
    r = sim(dem, red(3), [2, 0, 0], [2, 1, 2], cierre=(1, T0 + 60, T0 + 700))
    assert r.viajes["resultado"].tolist() == ["atendido", "atendido", "sin_estacion"]
    assert r.resumen["n_sin_estacion"] == 1
    assert r.viajes["estacion_destino"].tolist() == ["E1", "E2", ""]
    assert r.estaciones["stock_final"].tolist() == [0, 1, 1]
    assert r.estaciones.loc[1, "pct_llena_ventana"] == 100


def test_rebalanceo_limitado_y_conservacion():
    # Tres viajes de E0 a E1 el día 1. A las 4 h se devuelven como mucho 2.
    viajes = [(T0 + k * 60, T0 + k * 60 + 300, [0], [1]) for k in range(3)]
    viajes.append((T0 + DIA, T0 + DIA + 300, [0], [1]))     # al día siguiente
    dem = demanda(viajes)
    r = sim(dem, red(2), [3, 0], [3, 3], rebalanceo=2)
    assert r.noches["patinetes_movidos"].tolist() == [2]
    assert r.noches["km"].tolist() == [0.2]
    assert r.noches["deficit_despues"].tolist() == [1]
    assert list(r.viajes["resultado"]) == ["atendido"] * 4
    assert r.estaciones["stock_final"].sum() == 3


def test_cada_solicitud_un_resultado_y_capacidad():
    rng = np.random.default_rng(1)
    viajes = []
    for _ in range(300):
        t = T0 + int(rng.integers(0, 3 * DIA))
        viajes.append((t, t + int(rng.integers(60, 1800)),
                       list(rng.permutation(4)[: rng.integers(0, 3)]), list(rng.permutation(4)[: rng.integers(0, 3)])))
    dem = demanda(viajes)
    r = sim(dem, red(4), [2, 1, 0, 3], [3, 2, 2, 4], rebalanceo=3)
    assert r.viajes["resultado"].ne("").all()
    assert sum(r.resumen[f"n_{c}"] for c in ("atendido", "sin_cobertura", "sin_patinete", "sin_anclaje")) == 300
    assert r.estaciones["stock_final"].sum() == 6
    assert (r.estaciones["ocupacion_media_pct"] <= 100).all()


def test_referencia_y_dimensionado():
    # E0: salen 2 y luego llega 1 → stock 2, pico 2. E1: llegan 2 y sale 1 → stock 0, pico 2.
    dem = demanda([(T0, T0 + 100, [0], [1]), (T0 + 10, T0 + 200, [0], [1]), (T0 + 300, T0 + 400, [1], [0])])
    ref = referencia(dem, 2)
    assert ref["stock_mes"].tolist() == [2, 0]
    assert ref["anclajes_mes"].tolist() == [2, 2]
    stock, anclajes = dimensionar(ref, 1.0)
    assert stock.tolist() == [2, 1] and anclajes.tolist() == [2, 3]
    r = sim(dem, red(2), stock, anclajes)
    assert r.resumen["n_atendido"] == 3


def test_stock_se_ajusta_a_ambos_cambios_de_tipo():
    # 2 de enero de 1970 es viernes. El corte del sábado y del lunes cambia el objetivo.
    viernes = DIA + 8 * 3600
    dem = demanda([(viernes, viernes + 60, [0], [0]),
                   (viernes + DIA, viernes + DIA + 60, [1], [1]),
                   (viernes + 3 * DIA, viernes + 3 * DIA + 60, [0], [0])])
    r = sim(dem, red(2), [[1, 0], [0, 1]], [1, 1], rebalanceo=1)
    assert r.viajes.resultado.tolist() == ["atendido"] * 3
    assert list(zip(r.noches.tipo_saliente, r.noches.tipo_entrante)) == [(0, 1), (1, 1), (1, 0)]
    assert r.noches.patinetes_movidos.tolist() == [1, 0, 1]
    np.testing.assert_allclose(r.noches.km, [.1, 0, .1])
    assert r.estaciones.stock_final.sum() == r.resumen["flota"] == 1


def test_stock_fin_de_semana_respeta_reserva_y_limite():
    sabado = 2 * DIA + 8 * 3600
    corte_lunes = 4 * DIA + 4 * 3600
    dem = demanda([(sabado, sabado + 60, [1], [1]),
                   (corte_lunes - 60, corte_lunes + 60, [1], [0]),
                   (corte_lunes, corte_lunes + 30, [0], [0])])
    stock = [[2, 0], [0, 2]]
    r = sim(dem, red(2), stock, [2, 2], rebalanceo=1)
    assert r.estaciones.stock_inicial.tolist() == [0, 2]
    assert r.noches.en_viaje.tolist() == [0, 1]
    assert r.noches.patinetes_movidos.tolist() == [0, 1]
    assert r.viajes.resultado.tolist() == ["atendido"] * 3
    assert r.estaciones.stock_final.tolist() == [2, 0]
    sin = sim(dem, red(2), stock, [2, 2])
    assert sin.viajes.resultado.iloc[-1] == "sin_patinete"


def test_perfiles_incompatibles_no_se_simulan():
    dem = demanda([(T0, T0 + 60, [0], [0])])
    for stock in ([[1, 0], [0, 2]], [[1, 1], [0, 2]]):
        np.testing.assert_raises(ValueError, sim, dem, red(2), stock, [1, 1])


def test_repartir():
    assert repartir([1, 1, 2], 7).tolist() == [2, 2, 3]
    assert repartir([5, 0, 5], 3).sum() == 3


def test_repartir_flota():
    # Con la flota de diseño devuelve el diseño; si una estación se llena, el resto va a las demás.
    assert repartir_flota([2, 4, 2], [3, 5, 3], 8).tolist() == [2, 4, 2]
    assert repartir_flota([2, 4, 2], [3, 5, 3], 4).tolist() == [1, 2, 1]
    assert repartir_flota([1, 6, 1], [3, 6, 3], 10).tolist() == [2, 6, 2]
    assert repartir_flota([2, 4, 2], [3, 5, 3], 11).tolist() == [3, 5, 3]


def test_traza_carga_opcional_no_cambia_resultado():
    dem = demanda([(T0, T0 + 60, [0], [0]), (T0 + 420, T0 + 480, [0], [0])])
    wh = np.array([70.25, 30.5])
    base = sim(dem, red(1), [1], [1], carga=Carga(wh, 100, 1))
    r = sim(dem, red(1), [1], [1], carga=Carga(wh, 100, 1, registrar_traza=True))
    assert base.traza_carga is None and r.resumen == base.resumen
    assert r.viajes.equals(base.viajes)
    assert r.traza_carga["evento"].tolist() == ["inicio", "salida", "llegada", "salida", "llegada", "fin"]
    assert np.allclose(r.traza_carga["energia_wh"], [100, 29.75, 29.75, 9.25, 9.25, 100])


def test_politica_umbral_no_carga_por_encima():
    # Capacidad 100 Wh, carga completa en 1 h. Tras gastar 10 Wh queda al 90 %: con umbral del
    # 80 % no carga, y el segundo viaje (95 Wh + 0 de reserva) ya no tiene energía.
    dem = demanda([(T0, T0 + 60, [0], [0]), (T0 + 3600, T0 + 3660, [0], [0])])
    wh = np.array([10., 95.])
    base = sim(dem, red(1), [1], [1], carga=Carga(wh, 100, 1))
    umbral = sim(dem, red(1), [1], [1], carga=Carga(wh, 100, 1, politica="umbral", umbral_pct=80,
                                                     registrar_sesiones=True))
    assert base.viajes["resultado"].tolist() == ["atendido", "atendido"]
    assert umbral.viajes["resultado"].tolist() == ["atendido", "sin_bateria"]
    assert umbral.sesiones.empty
    assert np.isclose(umbral.resumen["traccion_kwh"], umbral.resumen["recargada_kwh"] + umbral.resumen["pendiente_kwh"])


def test_politica_sol_solo_carga_en_ventana():
    # Llega a las 8:01 con 30 Wh; la ventana de sol es de 10 a 11 h: a las 9:30 no ha cargado
    # nada y a las 12 h ha cargado una hora (100 Wh/h), hasta llenarse.
    dem = demanda([(T0, T0 + 60, [0], [0]), (T0 + 5400, T0 + 5460, [0], [0]),
                   (T0 + 4 * 3600, T0 + 4 * 3600 + 60, [0], [0])])
    wh = np.array([70., 50., 90.])
    ventanas = ((T0 + 2 * 3600, T0 + 3 * 3600),)
    r = sim(dem, red(1), [1], [1], carga=Carga(wh, 100, 1, politica="sol", ventanas=ventanas,
                                                registrar_traza=True, registrar_sesiones=True))
    assert r.viajes["resultado"].tolist() == ["atendido", "sin_bateria", "atendido"]
    assert r.sesiones[["inicio", "fin"]].values.tolist() == [[T0 + 7200, T0 + 7200 + 2520]]
    assert "carga" in r.traza_carga["evento"].tolist()


def test_politica_compartidos_hace_cola():
    # Dos patinetes llegan a la vez a una estación con un solo cargador: el segundo espera.
    dem = demanda([(T0, T0 + 60, [0], [1]), (T0, T0 + 60, [0], [1])])
    wh = np.array([50., 50.])
    r = sim(dem, red(2), [2, 0], [2, 2], carga=Carga(wh, 100, 1, politica="compartidos", cargadores=(1, 1),
                                                      registrar_sesiones=True))
    s = r.sesiones.sort_values("inicio")[["inicio", "fin"]].to_numpy()
    assert np.allclose(s, [[T0 + 60, T0 + 60 + 1800], [T0 + 60 + 1800, T0 + 60 + 3600]])
    assert np.isclose(r.resumen["traccion_kwh"], r.resumen["recargada_kwh"] + r.resumen["pendiente_kwh"])
    assert r.unidad_viaje.tolist() == [0, 1] or sorted(r.unidad_viaje.tolist()) == [0, 1]


def test_politica_anclaje_igual_que_antes():
    dem = demanda([(T0, T0 + 60, [0], [0]), (T0 + 420, T0 + 480, [0], [0])])
    wh = np.array([70.25, 30.5])
    a = sim(dem, red(1), [1], [1], carga=Carga(wh, 100, 1, registrar_traza=True))
    b = sim(dem, red(1), [1], [1], carga=Carga(wh, 100, 1, registrar_traza=True, registrar_sesiones=True))
    assert a.resumen == b.resumen and a.traza_carga.equals(b.traza_carga)
    assert len(b.sesiones) == 2


if __name__ == "__main__":
    pruebas = [f for nombre, f in sorted(globals().items()) if nombre.startswith("test_")]
    for f in pruebas:
        f()
        print(f"[ok] {f.__name__}")
    print(f"{len(pruebas)} pruebas del simulador correctas")
