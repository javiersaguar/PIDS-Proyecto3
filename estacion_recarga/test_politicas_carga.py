"""Comprobaciones de las políticas de la cola de carga (T111) en casos calculables a mano."""

import numpy as np

from bateria import Carga, FlotaElectrica

CAP, HORAS = 100.0, 1.0  # 100 Wh en una hora: 36 s por Wh.


def flota(politica, niveles, **extra):
    """Una estación con un cargador a la que llegan en t = 0, en orden, unidades con esos Wh."""
    carga = Carga(np.zeros(1), CAP, HORAS, politica=politica, cargadores=(1,),
                  registrar_traza=True, registrar_sesiones=True, **extra)
    f = FlotaElectrica(carga, np.array([len(niveles)]), 0, 1)
    unidades = sorted(f.unidades[0])
    f.unidades[0].clear()
    for u, e in zip(unidades, niveles):
        f.energia[u] = e
        f.gastada += CAP - e
        f.llegar(u, 0, 0)
    return f


def llenado(f, t=100_000):
    f.actualizar(0, t)
    return {u: round(float(a)) for u, a in f.llenas}


def test_orden_de_carga():
    niveles = [50, 80, 20]  # Faltan 50, 20 y 80 Wh.
    assert llenado(flota("compartidos", niveles)) == {0: 1800, 1: 2520, 2: 5400}
    # La primera ya ocupa el cargador; después entra la de menos batería.
    assert llenado(flota("prioridad", niveles)) == {0: 1800, 2: 4680, 1: 5400}
    # La de 20 Wh llega con menos que las demás y se queda el cargador.
    assert llenado(flota("prioridad_interrumpe", niveles)) == {2: 2880, 0: 4680, 1: 5400}


def test_reparto():
    # Tres a un tercio de potencia; al llenarse una, las otras dos a la mitad.
    assert llenado(flota("reparto", [50, 80, 20])) == {1: 2160, 0: 4320, 2: 5400}
    # Dos a la vez: la tercera espera a que quede un hueco.
    assert llenado(flota("reparto", [50, 80, 20], simultaneas=2)) == {1: 1440, 0: 3600, 2: 5400}
    # De una en una es la cola por orden de llegada.
    niveles = [50, 80, 20]
    assert llenado(flota("reparto", niveles, simultaneas=1)) == llenado(flota("compartidos", niveles))


def test_energia_y_potencia():
    for politica in ("compartidos", "prioridad", "prioridad_interrumpe", "reparto"):
        f = flota(politica, [50, 80, 20])
        r = f.balance(3000, np.array([3]))
        # Con el cargador siempre ocupado, en 3000 s entran 3000/36 Wh sea cual sea el orden.
        assert np.isclose(r["recargada_kwh"], 3000 / 36 / 1000), politica
        assert np.isclose(sum(b - a for _, _, a, b in f.sesiones), 3000), politica


if __name__ == "__main__":
    for nombre, prueba in list(globals().items()):
        if nombre.startswith("test_"):
            prueba()
            print("bien", nombre)
