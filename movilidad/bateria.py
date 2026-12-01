"""Baterías por vehículo con carga lineal mientras la unidad ocupa un anclaje.

Con `recarga_en_anclaje=False` las baterías no se recargan en todo el periodo
(prueba de estrés: cuánto aguanta la flota sin cargar en las estaciones).

Políticas de carga (T96). La de referencia es `anclaje`: cada anclaje tiene cargador y el
patinete carga desde que llega hasta llenarse. Las demás recortan infraestructura o energía:

- `umbral`: solo carga el patinete que llega por debajo de `umbral_pct`; los demás esperan
  anclados sin cargar hasta su próximo viaje.
- `sol`: solo se carga dentro de `ventanas` (intervalos en segundos locales con el sol a
  suficiente altura, el mismo criterio que T50), para casar la recarga con los paneles.
- `compartidos`: cada estación tiene `cargadores[s]` puntos de carga; los patinetes que no
  caben esperan en cola por orden de llegada.

Con `registrar_sesiones` se guardan los tramos en que cada unidad carga (para la curva de
potencia) y, salvo en `anclaje`, la traza lleva los eventos `carga` y `corte` (empieza o deja
de cargar sin moverse), para que la web reconstruya la batería de cada patinete.
"""

from collections import deque
from dataclasses import dataclass

import numpy as np

POLITICAS = ("anclaje", "umbral", "sol", "compartidos")


@dataclass(frozen=True)
class Carga:
    consumo_wh: np.ndarray
    capacidad_wh: float
    horas_recarga: float
    reserva_pct: float = 0
    recarga_en_anclaje: bool = True
    registrar_traza: bool = False
    politica: str = "anclaje"
    umbral_pct: float = 80.0
    ventanas: tuple = ()
    cargadores: tuple | None = None
    registrar_sesiones: bool = False


class FlotaElectrica:
    def __init__(self, carga, stock, inicio, viajes):
        consumo = np.asarray(carga.consumo_wh, dtype=float)
        if (consumo.shape != (viajes,) or not np.isfinite(consumo).all() or np.any(consumo < 0)
                or not np.isfinite([carga.capacidad_wh, carga.horas_recarga, carga.reserva_pct]).all()
                or carga.capacidad_wh <= 0 or carga.horas_recarga <= 0 or not 0 <= carga.reserva_pct < 100):
            raise ValueError("Parámetros de batería o consumos por viaje inválidos.")
        if carga.politica not in POLITICAS:
            raise ValueError(f"Política de carga desconocida: {carga.politica}")
        if carga.politica == "sol" and not len(carga.ventanas):
            raise ValueError("La política «sol» necesita las ventanas de sol.")
        if carga.politica == "compartidos" and (carga.cargadores is None or len(carga.cargadores) != len(stock)
                                                or min(carga.cargadores) < 1):
            raise ValueError("La política «compartidos» necesita al menos un cargador por estación.")
        self.consumo = consumo
        self.capacidad = carga.capacidad_wh
        self.reserva = self.capacidad * carga.reserva_pct / 100
        self.wh_por_s = self.capacidad / (3600 * carga.horas_recarga) if carga.recarga_en_anclaje else 0.
        self.politica = carga.politica
        self.umbral = self.capacidad * carga.umbral_pct / 100
        v = np.asarray(carga.ventanas, dtype=float).reshape(-1, 2)
        self.v_ini, self.v_fin = v[:, 0], v[:, 1]
        self.v_acum = np.r_[0, np.cumsum(self.v_fin - self.v_ini)]
        n = int(stock.sum())
        self.energia = np.full(n, self.capacidad, dtype=float)
        self.desde = np.full(n, inicio, dtype=np.int64)
        cortes = np.r_[0, stock.cumsum()]
        self.unidades = [set(range(a, b)) for a, b in zip(cortes[:-1], cortes[1:])]
        self.estacion_de = np.repeat(np.arange(len(stock)), stock)
        # `umbral`: si la unidad carga en esta estancia. Todas empiezan llenas.
        self.activa = np.zeros(n, dtype=bool)
        # `compartidos`: unidades cargando (y desde cuándo) y en cola, por estación.
        self.cargadores = None if carga.cargadores is None else np.asarray(carga.cargadores, int)
        self.activos = [dict() for _ in stock]
        self.cola = [deque() for _ in stock]
        self.recargada = 0.
        self.gastada = 0.
        self.unidad_viaje = np.full(viajes, -1, dtype=np.int32)
        self.sesiones = [] if carga.registrar_sesiones else None
        self.traza = [] if carga.registrar_traza else None
        if self.traza is not None:
            for estacion, unidades in enumerate(self.unidades):
                for unidad in sorted(unidades):
                    self.registrar(unidad, estacion, inicio, "inicio", self.capacidad)

    def registrar(self, unidad, estacion, t, evento, energia):
        if self.traza is not None:
            self.traza.append((unidad, t, estacion, evento, energia))

    def sesion(self, unidad, estacion, a, b):
        if self.sesiones is not None and b > a:
            self.sesiones.append((unidad, estacion, a, b))

    # --- Ventanas de sol -------------------------------------------------------------------
    def sol_hasta(self, t):
        """Segundos de sol acumulados desde el principio de las ventanas hasta t."""
        k = np.searchsorted(self.v_ini, t, side="right")
        if k == 0:
            return 0.
        return self.v_acum[k - 1] + min(t, self.v_fin[k - 1]) - self.v_ini[k - 1]

    def instante_sol(self, base, segundos):
        """Instante en que se completan `segundos` de sol contados desde el acumulado `base`."""
        objetivo = base + segundos
        k = np.searchsorted(self.v_acum, objetivo, side="left")
        if k == 0:
            return float(self.v_ini[0])
        if k >= len(self.v_acum):
            return np.inf
        return float(self.v_ini[k - 1] + objetivo - self.v_acum[k - 1])

    # --- Nivel de batería --------------------------------------------------------------------
    def actualizar(self, estacion, t):
        """`compartidos`: libera los cargadores de las unidades que se llenan antes de t."""
        if self.politica != "compartidos":
            return
        activos, cola = self.activos[estacion], self.cola[estacion]
        while activos:
            u, inicio = min(activos.items(), key=lambda x: (x[1] + (self.capacidad - self.energia[x[0]]) / self.wh_por_s, x[0]))
            fin = inicio + (self.capacidad - self.energia[u]) / self.wh_por_s
            if fin > t:
                return
            self.sesion(u, estacion, inicio, fin)
            self.recargada += self.capacidad - self.energia[u]
            self.energia[u] = self.capacidad
            self.desde[u] = int(np.ceil(fin))
            del activos[u]
            if cola:
                self.empezar(cola.popleft(), estacion, fin)

    def empezar(self, unidad, estacion, t):
        self.activos[estacion][unidad] = t
        self.registrar(unidad, estacion, t, "carga", self.energia[unidad])

    def nivel(self, unidad, t):
        e = self.energia[unidad]
        if self.wh_por_s == 0 or e >= self.capacidad:
            return min(self.capacidad, e)
        if self.politica == "anclaje":
            return min(self.capacidad, e + (t - self.desde[unidad]) * self.wh_por_s)
        if self.politica == "umbral":
            return min(self.capacidad, e + (t - self.desde[unidad]) * self.wh_por_s) if self.activa[unidad] else e
        if self.politica == "sol":
            sol = self.sol_hasta(t) - self.sol_hasta(self.desde[unidad])
            return min(self.capacidad, e + sol * self.wh_por_s)
        s = self.estacion_de[unidad]
        self.actualizar(s, t)
        inicio = self.activos[s].get(unidad)
        return e if inicio is None else min(self.capacidad, self.energia[unidad] + (t - inicio) * self.wh_por_s)

    def cerrar_estancia(self, unidad, estacion, t):
        """Tramos de carga de la estancia que acaba en t (salvo `compartidos`, que los apunta al vuelo)."""
        e, a = self.energia[unidad], self.desde[unidad]
        if self.wh_por_s == 0 or e >= self.capacidad or self.politica == "compartidos":
            return
        falta = (self.capacidad - e) / self.wh_por_s
        if self.politica == "anclaje" or (self.politica == "umbral" and self.activa[unidad]):
            self.sesion(unidad, estacion, a, min(t, a + falta))
            return
        if self.politica != "sol":
            return
        base = self.sol_hasta(a)
        fin_carga = min(t, self.instante_sol(base, falta))
        k = max(0, np.searchsorted(self.v_fin, a, side="right"))
        nivel = e
        while k < len(self.v_ini) and self.v_ini[k] < fin_carga:
            ini, fin = max(a, self.v_ini[k]), min(fin_carga, self.v_fin[k])
            if fin > ini:
                self.registrar(unidad, estacion, ini, "carga", nivel)
                nivel = min(self.capacidad, nivel + (fin - ini) * self.wh_por_s)
                self.sesion(unidad, estacion, ini, fin)
                if fin < t and nivel < self.capacidad - 1e-9:
                    self.registrar(unidad, estacion, fin, "corte", nivel)
            k += 1

    # --- Movimientos -------------------------------------------------------------------------
    def elegir(self, estacion, viaje, t):
        minimo = self.consumo[viaje] + self.reserva
        self.actualizar(estacion, t)
        niveles = ((self.nivel(u, t), u) for u in self.unidades[estacion])
        # Primero la unidad suficiente de menor carga, reservando las más cargadas.
        return min(((nivel, u) for nivel, u in niveles if nivel + 1e-9 >= minimo),
                   default=(0., None))[1]

    def salir(self, unidad, estacion, t):
        self.actualizar(estacion, t)
        nivel = self.nivel(unidad, t)
        self.cerrar_estancia(unidad, estacion, t)
        if self.politica == "compartidos":
            inicio = self.activos[estacion].pop(unidad, None)
            if inicio is not None:
                self.sesion(unidad, estacion, inicio, t)
                if self.cola[estacion]:
                    self.empezar(self.cola[estacion].popleft(), estacion, t)
            elif unidad in self.cola[estacion]:
                self.cola[estacion].remove(unidad)
        self.recargada += nivel - self.energia[unidad]
        self.energia[unidad] = nivel
        self.unidades[estacion].remove(unidad)

    def viajar(self, unidad, estacion, t, viaje):
        self.salir(unidad, estacion, t)
        self.energia[unidad] -= self.consumo[viaje]
        self.gastada += self.consumo[viaje]
        self.unidad_viaje[viaje] = unidad
        assert self.energia[unidad] >= -1e-8
        self.registrar(unidad, estacion, t, "salida", self.energia[unidad])

    def llegar(self, unidad, estacion, t, evento="llegada"):
        self.actualizar(estacion, t)
        self.desde[unidad] = t
        self.estacion_de[unidad] = estacion
        self.unidades[estacion].add(unidad)
        self.registrar(unidad, estacion, t, evento, self.energia[unidad])
        self.activa[unidad] = False
        if self.energia[unidad] >= self.capacidad or self.wh_por_s == 0:
            return
        if self.politica == "umbral":
            self.activa[unidad] = self.energia[unidad] < self.umbral
            if self.activa[unidad]:
                self.registrar(unidad, estacion, t, "carga", self.energia[unidad])
        elif self.politica == "compartidos":
            if len(self.activos[estacion]) < self.cargadores[estacion]:
                self.empezar(unidad, estacion, t)
            else:
                self.cola[estacion].append(unidad)

    def mover(self, origen, destino, t):
        self.actualizar(origen, t)
        unidad = min(self.unidades[origen], key=lambda u: (-self.nivel(u, t), u))
        self.salir(unidad, origen, t)
        self.llegar(unidad, destino, t, "rebalanceo")

    def balance(self, t, inventario):
        assert np.array_equal(inventario, [len(s) for s in self.unidades])
        for s in range(len(self.unidades)):
            self.actualizar(s, t)
        niveles = {u: self.nivel(u, t) for s in self.unidades for u in s}
        final = sum(niveles.values())
        for estacion, unidades in enumerate(self.unidades):
            for unidad in sorted(unidades):
                self.cerrar_estancia(unidad, estacion, t)
                if self.politica == "compartidos" and unidad in self.activos[estacion]:
                    self.sesion(unidad, estacion, self.activos[estacion][unidad], t)
        if self.traza is not None:
            for estacion, unidades in enumerate(self.unidades):
                for unidad in sorted(unidades):
                    self.registrar(unidad, estacion, t, "fin", niveles[unidad])
        recarga = self.recargada + final - self.energia.sum()
        pendiente = self.capacidad * len(self.energia) - final
        assert np.isclose(self.gastada, recarga + pendiente)
        return {"traccion_kwh": self.gastada / 1000, "recargada_kwh": recarga / 1000,
                "pendiente_kwh": pendiente / 1000,
                "soc_final_pct": 100 * final / (self.capacidad * len(self.energia)) if len(self.energia) else None}
