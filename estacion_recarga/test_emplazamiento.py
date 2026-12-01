"""Casos de control de T51 (geometría del sol, horizonte y superficie). Ejecutar tras el notebook."""

import numpy as np
import pandas as pd
from shapely.geometry import Point, box

from demanda import TABLAS, altura_solar
from emplazamiento import (directa_despejado, horizonte, mayor_rectangulo, perdida_sombra, posicion_solar,
                           soles_febrero)

ROMA = (41.89, 12.49)


def test_sol():
    t = pd.date_range("2021-02-15", periods=24 * 6, freq="10min", tz="UTC")
    alt, az = posicion_solar(t, *ROMA)
    np.testing.assert_allclose(alt, altura_solar(t, *ROMA), atol=1e-9)
    # A mediodía solar el sol está al sur y a 90 − latitud + declinación (≈ −12,6° el 15 de febrero).
    i = np.argmax(alt)
    assert abs(az[i] - 180) < 1.5
    assert abs(alt[i] - (90 - ROMA[0] - 12.6)) < 1.0
    # Sale por el este y se pone por el oeste.
    dia = alt > 0
    assert 90 < az[dia][0] < 130 and 230 < az[dia][-1] < 270


def test_directa():
    assert directa_despejado(np.array([-5.0]))[0] == 0
    d = directa_despejado(np.array([10.0, 30.0, 90.0]))
    assert np.all(np.diff(d) > 0) and 900 < d[-1] < 1353


def test_horizonte():
    # Muro de 10 m de alto a 10 m al sur de un punto a 0 m: horizonte de 45° hacia el sur.
    muro = box(-50, -10.5, 50, -10)
    h = horizonte([(muro, 10.0)], (0, 0), 0.0, paso_m=0.25)
    assert abs(h[180] - 45) < 1.0 and h[0] == 0 and h[90] < 10
    # Un muro a 1 m no deja acimuts vacíos entre 100° y 260°.
    cerca = horizonte([(box(-50, -1.2, 50, -1), 10.0)], (0, 0), 0.0)
    assert (cerca[100:260] > 10).all()
    # Visto desde 10 m de altura ya no tapa; un obstáculo que contiene el punto se ignora.
    assert horizonte([(muro, 10.0)], (0, 0), 10.0).max() == 0
    assert horizonte([(Point(0, 0).buffer(5), 30.0)], (0, 0), 0.0).max() == 0


def test_sombra():
    alt, az, peso = soles_febrero(*ROMA)
    assert perdida_sombra(np.zeros(360), alt, az, peso) == 0
    assert perdida_sombra(np.full(360, 90.0), alt, az, peso) == 1
    # En febrero el sol va de 102° a 259° de acimut y sube hasta 40,3°: un muro de 45° entre
    # 100° y 260° lo tapa siempre; uno al norte, nunca.
    sur, norte = np.zeros(360), np.zeros(360)
    sur[100:260], norte[315:360] = 45, 45
    assert perdida_sombra(sur, alt, az, peso) == 1 and perdida_sombra(norte, alt, az, peso) == 0
    assert 0 < perdida_sombra(np.where(np.arange(360) < 180, 45, 0), alt, az, peso) < 1


def test_rectangulo():
    largo, eje, r = mayor_rectangulo(box(-10, -2, 10, 2), 2.5)
    assert abs(largo - 20) <= 0.5 and eje == 90 and r.area <= 20 * 4
    largo, eje, _ = mayor_rectangulo(box(-2, -10, 2, 10), 2.5)
    assert abs(largo - 20) <= 0.5 and eje == 0
    assert mayor_rectangulo(box(-1, -1, 1, 1), 3.0)[0] == 0  # Ni en diagonal (2,83 m) cabe un fondo de 3 m.


def test_rectangulo_con_obstaculo_entre_celdas():
    zona = box(0, 0, 10, 4).difference(box(4.10, 0, 4.12, 4))
    largo, _, rect = mayor_rectangulo(zona, 2.5)
    assert 5 < largo < 6
    assert zona.buffer(1e-8).covers(rect)


def test_tablas():
    t = pd.read_csv(TABLAS / "T51_emplazamientos.csv", dtype={"station_id": str})
    c = pd.read_csv(TABLAS / "T50_candidatas.csv", dtype={"station_id": str})
    assert set(t["station_id"]) == set(c["station_id"]) and t["papel"].eq("elegida").sum() == 1
    assert t[[c for c in t if c.startswith("sombra_")]].apply(lambda s: s.between(0, 100)).all().all()
    f = pd.read_csv(TABLAS / "T51_ficha.csv", dtype={"station_id": str})
    assert len(f) == 1 and f["station_id"].iloc[0] == t.loc[t["papel"].eq("elegida"), "station_id"].iloc[0]


if __name__ == "__main__":
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in pruebas:
        f()
        print(f"[ok] {f.__name__}")
