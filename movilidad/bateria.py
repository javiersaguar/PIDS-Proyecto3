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
- `sol_reserva` (T56): como `sol`, pero si al llegar o salir un patinete la estación se queda
  con menos de `listos_min` unidades listas (carga ≥ `listo_pct`), empiezan a cargar ya, con
  o sin sol, las que faltan (primero las más cargadas). También carga ya la que lleva más de
  `espera_max_s` anclada. Una carga forzada sigue hasta llenar o salir. Con los valores por
  defecto de estos parámetros no cambia ninguna de las otras políticas.

Variantes de la cola compartida (T111), con los mismos puntos de carga y la misma potencia:

- `prioridad`: al quedar libre un cargador entra la unidad en espera con menos batería.
- `prioridad_interrumpe`: además, una llegada con menos batería que alguna de las que cargan
  le quita el cargador; la desplazada vuelve a la cola.
- `reparto`: cargan a la vez hasta `simultaneas` unidades por cargador (todas si es None) y se
  reparten por igual la potencia de la estación, sin superar la nominal de cada patinete.
  El resto espera por orden de llegada. En `sesiones` cada tramo vale una potencia nominal
  tomada por la estación (unidad -1), para que las curvas de potencia sigan cuadrando.

Carga en las horas baratas (T137):

- `compartidos_ventanas`: la cola de `compartidos`, pero los cargadores solo dan potencia dentro
  de `ventanas` (por ejemplo, las horas más baratas de cada día, que se conocen la víspera). Si
  al llegar o salir un patinete la estación se queda con menos de `listos_min` unidades listas
  (carga ≥ `listo_pct`), las que están en un cargador siguen cargando fuera de las ventanas
  hasta llenarse o salir. Con todas las horas en las ventanas es igual que `compartidos`.

Con `registrar_sesiones` se guardan los tramos en que cada unidad carga (para la curva de
potencia) y, salvo en `anclaje`, la traza lleva los eventos `carga` y `corte` (empieza o deja
de cargar sin moverse), para que la web reconstruya la batería de cada patinete.
"""

from collections import deque
from dataclasses import dataclass

import numpy as np

COLAS = ("compartidos", "prioridad", "prioridad_interrumpe", "reparto", "compartidos_ventanas")  # Cargadores limitados.
POLITICAS = ("anclaje", "umbral", "sol", "sol_reserva") + COLAS
SOLARES = ("sol", "sol_reserva")
CON_VENTANAS = SOLARES + ("compartidos_ventanas",)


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
    # Solo para `sol_reserva` (T56).
    listos_min: int = 0
    listo_pct: float = 50.0
    espera_max_s: float = float("inf")
    # Solo para `reparto`: unidades a la vez por cargador (None, todas las ancladas).
    simultaneas: int | None = None


class FlotaElectrica:
    def __init__(self, carga, stock, inicio, viajes):
        consumo = np.asarray(carga.consumo_wh, dtype=float)
        if (consumo.shape != (viajes,) or not np.isfinite(consumo).all() or np.any(consumo < 0)
                or not np.isfinite([carga.capacidad_wh, carga.horas_recarga, carga.reserva_pct]).all()
                or carga.capacidad_wh <= 0 or carga.horas_recarga <= 0 or not 0 <= carga.reserva_pct < 100):
            raise ValueError("Parámetros de batería o consumos por viaje inválidos.")
        if carga.politica not in POLITICAS:
            raise ValueError(f"Política de carga desconocida: {carga.politica}")
        if carga.politica in CON_VENTANAS and not len(carga.ventanas):
            raise ValueError(f"La política «{carga.politica}» necesita las ventanas de sol.")
        if carga.listos_min < 0 or not 0 <= carga.listo_pct <= 100 or not carga.espera_max_s > 0:
            raise ValueError("Reserva de patinetes listos inválida.")
        if carga.simultaneas is not None and carga.simultaneas < 1:
            raise ValueError("`simultaneas` debe ser al menos 1.")
        if carga.politica in COLAS and (carga.cargadores is None or len(carga.cargadores) != len(stock)
                                                or min(carga.cargadores) < 1):
            raise ValueError(f"La política «{carga.politica}» necesita al menos un cargador por estación.")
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
        # `sol_reserva`: desde cuándo carga sin esperar al sol (inf si no se ha forzado).
        self.listos_min, self.listo = carga.listos_min, self.capacidad * carga.listo_pct / 100
        self.espera_max = carga.espera_max_s
        self.forzada = np.full(n, np.inf)
        # `compartidos_ventanas`: unidades que cargan también fuera de las ventanas.
        self.continua = np.zeros(n, dtype=bool)
        # `compartidos`: unidades cargando (y desde cuándo) y en cola, por estación.
        self.cargadores = None if carga.cargadores is None else np.asarray(carga.cargadores, int)
        self.activos = [dict() for _ in stock]
        self.cola = [deque() for _ in stock]
        self.simultaneas = carga.simultaneas
        self.reloj = np.full(len(stock), float(inicio))  # `reparto`: hasta dónde se ha cargado.
        self.llenas = []  # Colas: (unidad, instante en que completa la carga).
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
        if self.sesiones is None or b <= a:
            return
        if self.politica != "compartidos_ventanas" or self.continua[unidad]:
            self.sesiones.append((unidad, estacion, a, b))
            return
        # Solo cuentan los tramos dentro de las ventanas, que es cuando el cargador da potencia.
        k = np.searchsorted(self.v_fin, a, side="right")
        while k < len(self.v_ini) and self.v_ini[k] < b:
            x, y = max(a, self.v_ini[k]), min(b, self.v_fin[k])
            if y > x:
                self.sesiones.append((unidad, estacion, x, y))
            k += 1

    def carga_entre(self, unidad, a, b):
        """Segundos con potencia entre a y b de una unidad que ocupa un cargador."""
        if self.politica != "compartidos_ventanas" or self.continua[unidad]:
            return b - a
        return self.sol_hasta(b) - self.sol_hasta(a)

    def fin_carga(self, unidad, a, segundos):
        """Instante en que una unidad que ocupa un cargador desde a acumula `segundos` de carga."""
        if self.politica != "compartidos_ventanas" or self.continua[unidad]:
            return a + segundos
        return self.instante_sol(self.sol_hasta(a), segundos)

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
        """Colas: carga hasta t y libera los cargadores de las unidades que se llenan."""
        if self.politica == "reparto":
            self.repartir_potencia(estacion, t)
            return
        if self.politica not in COLAS:
            return
        activos, cola = self.activos[estacion], self.cola[estacion]
        while activos:
            u, inicio = min(activos.items(), key=lambda x: (
                self.fin_carga(x[0], x[1], (self.capacidad - self.energia[x[0]]) / self.wh_por_s), x[0]))
            fin = self.fin_carga(u, inicio, (self.capacidad - self.energia[u]) / self.wh_por_s)
            if fin > t:
                return
            self.sesion(u, estacion, inicio, fin)
            self.continua[u] = False
            self.recargada += self.capacidad - self.energia[u]
            self.energia[u] = self.capacidad
            self.desde[u] = int(np.ceil(fin))
            del activos[u]
            self.llenas.append((u, fin))
            if cola:
                self.empezar(self.siguiente(estacion), estacion, fin)

    def empezar(self, unidad, estacion, t):
        self.activos[estacion][unidad] = t
        self.registrar(unidad, estacion, t, "carga", self.energia[unidad])

    def siguiente(self, estacion):
        """Saca de la cola la unidad que ocupa el cargador libre."""
        cola = self.cola[estacion]
        if self.politica not in ("prioridad", "prioridad_interrumpe"):
            return cola.popleft()
        unidad = min(cola, key=lambda u: self.energia[u])  # A igualdad, la que llegó antes.
        cola.remove(unidad)
        return unidad

    def interrumpir(self, unidad, estacion, t):
        """`prioridad_interrumpe`: cede el cargador si `unidad` llega con menos batería."""
        activos = self.activos[estacion]
        niveles = {u: self.energia[u] + (t - a) * self.wh_por_s for u, a in activos.items()}
        otra = max(niveles, key=lambda u: (niveles[u], u))
        if self.energia[unidad] >= niveles[otra] - 1e-8:
            return False
        self.sesion(otra, estacion, activos.pop(otra), t)
        self.recargada += niveles[otra] - self.energia[otra]
        self.energia[otra] = niveles[otra]
        self.registrar(otra, estacion, t, "corte", niveles[otra])
        self.cola[estacion].appendleft(otra)
        self.empezar(unidad, estacion, t)
        return True

    # --- Reparto de potencia -----------------------------------------------------------------
    def plazas_de_carga(self, estacion):
        return np.inf if self.simultaneas is None else self.simultaneas * self.cargadores[estacion]

    def repartir_potencia(self, estacion, t):
        """Avanza la estación hasta t; la potencia por unidad cambia cuando una se llena."""
        activos, cola = self.activos[estacion], self.cola[estacion]
        reloj = self.reloj[estacion]
        while activos and reloj < t:
            n = len(activos)
            potencia = min(n, self.cargadores[estacion])  # En potencias nominales.
            ritmo = self.wh_por_s * potencia / n
            falta = min(self.capacidad - self.energia[u] for u in activos)
            fin = reloj + falta / ritmo
            hasta = min(fin, t)
            for _ in range(potencia):
                self.sesion(-1, estacion, reloj, hasta)
            ganado = ritmo * (hasta - reloj)
            for u in list(activos):
                suma = min(ganado, self.capacidad - self.energia[u])
                self.energia[u] += suma
                self.recargada += suma
                if self.energia[u] >= self.capacidad - 1e-7:
                    self.recargada += self.capacidad - self.energia[u]
                    self.energia[u] = self.capacidad
                    del activos[u]
                    self.llenas.append((u, hasta))
            reloj = hasta
            while cola and len(activos) < self.plazas_de_carga(estacion):
                u = cola.popleft()
                activos[u] = reloj
                self.registrar(u, estacion, reloj, "carga", self.energia[u])
        self.reloj[estacion] = max(self.reloj[estacion], t)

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
        if self.politica == "sol_reserva":
            a, f = self.desde[unidad], self.inicio_forzado(unidad)
            sol = self.sol_hasta(min(t, f)) - self.sol_hasta(a) if t > a else 0.
            return min(self.capacidad, e + (sol + max(0., t - f)) * self.wh_por_s)
        s = self.estacion_de[unidad]
        self.actualizar(s, t)
        if self.politica == "reparto":
            return self.energia[unidad]
        inicio = self.activos[s].get(unidad)
        return e if inicio is None else min(self.capacidad, self.energia[unidad] + self.carga_entre(unidad, inicio, t) * self.wh_por_s)

    def cerrar_estancia(self, unidad, estacion, t):
        """Tramos de carga de la estancia que acaba en t (salvo `compartidos`, que los apunta al vuelo)."""
        e, a = self.energia[unidad], self.desde[unidad]
        if self.wh_por_s == 0 or e >= self.capacidad or self.politica in COLAS:
            return
        falta = (self.capacidad - e) / self.wh_por_s
        if self.politica == "anclaje" or (self.politica == "umbral" and self.activa[unidad]):
            self.sesion(unidad, estacion, a, min(t, a + falta))
            return
        if self.politica == "sol_reserva":
            self.cerrar_estancia_reserva(unidad, estacion, t, e, a, falta)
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

    # --- Reserva de patinetes listos (`sol_reserva`) -------------------------------------------
    def inicio_forzado(self, unidad):
        """Instante desde el que la unidad carga sin esperar al sol."""
        return min(self.forzada[unidad], self.desde[unidad] + self.espera_max)

    def revisar(self, estacion, t):
        """Si quedan menos de `listos_min` unidades listas, fuerza la carga de las que faltan."""
        if self.politica != "sol_reserva" or self.listos_min == 0 or self.wh_por_s == 0:
            return
        niveles = sorted(((self.nivel(u, t), u) for u in self.unidades[estacion]), key=lambda x: (-x[0], x[1]))
        faltan = self.listos_min - sum(n + 1e-9 >= self.listo for n, _ in niveles)
        for n, u in niveles:
            if faltan <= 0:
                break
            if n + 1e-9 < self.listo and self.inicio_forzado(u) > t:
                self.forzada[u] = t
                faltan -= 1

    def revisar_cola(self, estacion, t):
        """`compartidos_ventanas`: con menos de `listos_min` unidades listas, los cargadores no esperan a la ventana."""
        if self.politica != "compartidos_ventanas" or self.listos_min == 0 or self.wh_por_s == 0:
            return
        listas = sum(self.nivel(u, t) + 1e-9 >= self.listo for u in self.unidades[estacion])
        if listas >= self.listos_min:
            return
        for u, inicio in list(self.activos[estacion].items()):
            if self.continua[u]:
                continue
            nivel = self.nivel(u, t)
            if u not in self.activos[estacion]:
                continue
            self.sesion(u, estacion, inicio, t)
            self.recargada += nivel - self.energia[u]
            self.energia[u] = nivel
            self.activos[estacion][u] = t
            self.continua[u] = True

    def cerrar_estancia_reserva(self, unidad, estacion, t, e, a, falta):
        """Tramos de carga de `sol_reserva`: ventanas de sol hasta el forzado y continuo después."""
        f = self.inicio_forzado(unidad)
        tramos = []
        k = max(0, np.searchsorted(self.v_fin, a, side="right"))
        limite = min(t, f)
        while k < len(self.v_ini) and self.v_ini[k] < limite:
            ini, fin = max(a, self.v_ini[k]), min(limite, self.v_fin[k])
            if fin > ini:
                tramos.append([ini, fin])
            k += 1
        if f < t:
            ini = max(a, f)
            if tramos and tramos[-1][1] >= ini:
                tramos[-1][1] = t
            else:
                tramos.append([ini, t])
        nivel, resto = e, falta
        for ini, fin in tramos:
            fin = min(fin, ini + resto)
            if fin <= ini:
                break
            self.registrar(unidad, estacion, ini, "carga", nivel)
            nivel = min(self.capacidad, nivel + (fin - ini) * self.wh_por_s)
            resto -= fin - ini
            self.sesion(unidad, estacion, ini, fin)
            if fin < t and nivel < self.capacidad - 1e-9:
                self.registrar(unidad, estacion, fin, "corte", nivel)
            if resto <= 1e-9:
                break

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
        if self.politica == "reparto":
            if self.activos[estacion].pop(unidad, None) is not None:
                if self.cola[estacion]:
                    u = self.cola[estacion].popleft()
                    self.activos[estacion][u] = t
                    self.registrar(u, estacion, t, "carga", self.energia[u])
            elif unidad in self.cola[estacion]:
                self.cola[estacion].remove(unidad)
        elif self.politica in COLAS:
            inicio = self.activos[estacion].pop(unidad, None)
            if inicio is not None:
                self.sesion(unidad, estacion, inicio, t)
                self.continua[unidad] = False
                if self.cola[estacion]:
                    self.empezar(self.siguiente(estacion), estacion, t)
            elif unidad in self.cola[estacion]:
                self.cola[estacion].remove(unidad)
        self.recargada += nivel - self.energia[unidad]
        self.energia[unidad] = nivel
        self.unidades[estacion].remove(unidad)
        self.revisar_cola(estacion, t)
        if self.politica == "sol_reserva":
            self.forzada[unidad] = np.inf
            self.revisar(estacion, t)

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
        if self.politica == "sol_reserva":
            self.forzada[unidad] = np.inf
            self.revisar(estacion, t)
        if self.energia[unidad] >= self.capacidad or self.wh_por_s == 0:
            return
        if self.politica == "umbral":
            self.activa[unidad] = self.energia[unidad] < self.umbral
            if self.activa[unidad]:
                self.registrar(unidad, estacion, t, "carga", self.energia[unidad])
        elif self.politica == "reparto":
            if len(self.activos[estacion]) < self.plazas_de_carga(estacion):
                self.activos[estacion][unidad] = t
                self.registrar(unidad, estacion, t, "carga", self.energia[unidad])
            else:
                self.cola[estacion].append(unidad)
        elif self.politica in COLAS:
            if len(self.activos[estacion]) < self.cargadores[estacion]:
                self.empezar(unidad, estacion, t)
            elif self.politica != "prioridad_interrumpe" or not self.interrumpir(unidad, estacion, t):
                self.cola[estacion].append(unidad)
            self.revisar_cola(estacion, t)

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
                if self.politica in COLAS and self.politica != "reparto" and unidad in self.activos[estacion]:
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
