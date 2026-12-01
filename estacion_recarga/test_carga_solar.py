"""Casos de control de la política `sol_reserva` (T56) y del paso de tramos de carga a energía horaria."""

import sys

import numpy as np
import pandas as pd

from comun.config import RAIZ

sys.path.insert(0, str(RAIZ / "movilidad"))
from bateria import Carga  # noqa: E402
from inventario import Demanda, Red, simular  # noqa: E402

from carga_solar import energia_horaria  # noqa: E402

DIA = 86_400
T0 = 10 * DIA + 8 * 3600  # un día cualquiera a las 8 h
VENTANA = ((T0 + 2 * 3600, T0 + 3 * 3600),)  # sol de 10 a 11 h
# Sale a las 8:00 (gasta 70 Wh), vuelve a las 8:01, sale otra vez a las 9:30 (necesita 50 Wh) y a las 12 h.
VIAJES = [(T0, T0 + 60, [0], [0]), (T0 + 5400, T0 + 5460, [0], [0]), (T0 + 4 * 3600, T0 + 4 * 3600 + 60, [0], [0])]
WH = np.array([70., 50., 90.])


def red1():
    return Red(np.array(["E0"]), np.zeros(1), np.zeros(1), 300.0, np.zeros((1, 1)))


def demanda(viajes):
    t_o = np.array([v[0] for v in viajes], np.int64)
    t_d = np.array([v[1] for v in viajes], np.int64)
    opc_o = [np.array(v[2], int) for v in viajes]
    opc_d = [np.array(v[3], int) for v in viajes]
    return Demanda(np.arange(len(viajes)), t_o, t_d, opc_o, [10.0 * np.arange(len(x)) for x in opc_o],
                   opc_d, [10.0 * np.arange(len(x)) for x in opc_d])


def sim(**carga):
    return simular(demanda(VIAJES), red1(), [1], [1], 0, factor_rodeo=1.0,
                   carga=Carga(WH, 100, 1, ventanas=VENTANA, registrar_traza=True, registrar_sesiones=True, **carga))


def test_sin_reserva_igual_que_sol():
    a, b = sim(politica="sol"), sim(politica="sol_reserva")
    assert a.viajes["resultado"].tolist() == b.viajes["resultado"].tolist() == ["atendido", "sin_bateria", "atendido"]
    np.testing.assert_allclose(a.sesiones[["inicio", "fin"]].to_numpy(float), b.sesiones[["inicio", "fin"]].to_numpy(float))
    assert a.resumen["recargada_kwh"] == b.resumen["recargada_kwh"]


def test_reserva_fuerza_la_carga():
    # Con un patinete listo como mínimo (50 %), al volver con 30 Wh carga ya: a las 8:43 está lleno
    # y el viaje de las 9:30 se atiende; con solo sol se pierde por batería.
    r = sim(politica="sol_reserva", listos_min=1, listo_pct=50)
    assert r.viajes["resultado"].tolist() == ["atendido", "atendido", "atendido"]
    ini, fin = r.sesiones[["inicio", "fin"]].to_numpy(float)[0]
    assert ini == T0 + 60 and np.isclose(fin - ini, 70 / 100 * 3600)
    assert r.resumen["n_sin_bateria"] == 0


def test_espera_maxima():
    # Sin reserva, pero con 30 min de espera máxima: empieza a cargar a las 8:31 y llena a las 9:13.
    r = sim(politica="sol_reserva", espera_max_s=1800)
    assert r.viajes["resultado"].tolist()[1] == "atendido"
    ini, fin = r.sesiones[["inicio", "fin"]].to_numpy(float)[0]
    assert ini == T0 + 60 + 1800 and np.isclose(fin, ini + 70 / 100 * 3600)


def test_forzada_que_empieza_con_sol():
    # Si el forzado llega dentro de la ventana, el tramo de sol y el continuo se unen.
    r = simular(demanda([(T0 + 2 * 3600, T0 + 2 * 3600 + 60, [0], [0]), (T0 + 6 * 3600, T0 + 6 * 3600 + 60, [0], [0])]),
                red1(), [1], [1], 0, factor_rodeo=1.0,
                carga=Carga(np.array([90., 50.]), 100, 1, ventanas=VENTANA, registrar_sesiones=True, politica="sol_reserva",
                            listos_min=1, listo_pct=50))
    s = r.sesiones[["inicio", "fin"]].to_numpy(float)
    assert len(s) == 1 and s[0, 0] == T0 + 2 * 3600 + 60 and np.isclose(s[0, 1] - s[0, 0], 90 / 100 * 3600)


def test_energia_horaria():
    # Un tramo de 1,5 h a 100 W que empieza a las 0:30 del 1 de febrero: 50, 100 y 0 Wh por hora (rendimiento 1).
    t0 = int((pd.Timestamp("2021-02-01") - pd.Timestamp("1970-01-01")).total_seconds())
    ses = pd.DataFrame({"unidad": [0], "estacion": [0], "inicio": [t0 + 1800], "fin": [t0 + 1800 + 5400]})
    e = energia_horaria(ses, 100 / 3600, 1.0)
    np.testing.assert_allclose(e.iloc[:3].to_numpy(), [0.05, 0.1, 0.0])
    assert len(e) == 672 and np.isclose(e.sum(), 0.15)


if __name__ == "__main__":
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in pruebas:
        f()
        print(f"[ok] {f.__name__}")
