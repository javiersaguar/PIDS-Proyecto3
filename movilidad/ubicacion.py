"""Ubicación de estaciones con separación mínima sobre candidatos finos.

Los candidatos de T24 son centros de celdas H3 de resolución 9, a unos 353 m entre
vecinos. Con radios de 300 m los círculos de dos celdas contiguas se pisan, y prohibir
celdas contiguas deja la cobertura por debajo del 75 %. Aquí cada celda H3 de
resolución 10 (barrido) u 11 (afinado) con demanda aporta un candidato, situado en el
extremo observado más próximo al centro de gravedad de los extremos de su celda: un
punto donde ya se dejan patinetes.

El problema es el LSCP parcial de T26 (mínimo de estaciones que cubren un porcentaje
de viajes con los dos extremos dentro del radio) con una restricción más: dos
estaciones no pueden estar a menos de una separación S. Se resuelve con un voraz que
respeta S, intercambios de una estación y eliminación sucesiva, y se acota con la
relajación lineal reforzada con cliques (todas las estaciones dentro de un círculo de
diámetro S son incompatibles entre sí).

La red recomendada sale del MILP completo resuelto con HiGHS (`exacto`), que además da
una cota inferior del número de estaciones. La cadena heurística sirve para barrer radios
y separaciones deprisa y como comparación.

Cadena completa, en este orden (cada orden lee las tablas de la anterior):

- `barrido`, `continuacion`: radio × separación en H3 10.
- `afinado`: los codos de cada radio en H3 11.
- `fusion`: fusiona la red del 80 % por umbrales y rellena hasta el objetivo.
- `exacto`, `exacto_separacion`: MILP completo (unos 40 minutos por caso), con el barrido
  del objetivo de cobertura.
- `vecindad`: en H3 11, el mismo MILP con los candidatos cercanos a las mejores redes
  conocidas; se queda la mejor red y la cota del modelo completo.
- `objetivo`: menor objetivo cuya red cumple la norma de la TTC.
- `exacta`, `alternar`: ubicación exacta de cada estación y alternancia con la eliminación.
- `dimensionado`: patinetes y anclajes por estación (T32, T34 y traslados marginales).
- `a_pie`: acceso a pie en los sectores de T29.
- `resolucion_t24`, `resolucion`: catálogo de T24 y candidatos más finos.
- `rechazados`, `decision`: viajes no cubiertos y comparación multicriterio.
- `figuras`.

La red del 80 % con su dimensionado se copia una vez a `T28_ubicacion_red_80`, para que
el estudio se pueda repetir cuando T28 y T32 ya usen la red nueva.

Todo se calcula con los viajes de febrero completo.
Uso: `python movilidad/ubicacion.py <orden>`.
"""

import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import ceil, pi, sqrt
from time import perf_counter

import numpy as np
import pandas as pd
import shapely
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import coo_array, csr_array, vstack
from scipy.spatial import cKDTree

from comun.config import cargar_config
from comun.datos import cargar_viajes
from comun.geo import RADIO_TIERRA_M, haversine_m
from redes import EXTREMOS_NORMA_PCT, OBJETIVO_PCT, extremos, guardar, leer

# Proyección equirectangular local (m). A escala de Roma el error de escala es menor del 0,4 %;
# solo sirve para buscar vecinos y medir áreas, las distancias se recalculan por círculo máximo.
LAT_REF = 41.9
# Objetivos probados para la norma de la TTC (EXTREMOS_NORMA_PCT y OBJETIVO_PCT, en redes.py):
# el objetivo es el menor porcentaje de viajes con los dos extremos cubiertos cuya red deja el
# 90 % de los orígenes y destinos a menos de R (orden `objetivo`).
OBJETIVOS_PROBADOS = (82, 83, 84, 85, 86)
RADIOS = (300, 350, 400)
FACTORES_SEPARACION = {"0": 0.0, "0,75 R": 0.75, "R": 1.0, "1,25 R": 1.25, "1,5 R": 1.5, "√3 R": sqrt(3)}
RES_BARRIDO, RES_AFINADO = 10, 11
LIMITE_MILP_S = 120
# Red elegida por el estudio (docs/estudio_ubicacion.md).
RED_RECOMENDADA = "milp_r300_s375_h11_final"
RED_HEURISTICA = "r300_s375_h11_final"


# ---------------------------------------------------------------------------------------
# Candidatos y alcance
# ---------------------------------------------------------------------------------------

def radio_de(red_id):
    return int(re.search(r"(?:^|_)r(\d+)_", red_id).group(1))


def guardar_union(tabla, nombre, clave="network_id"):
    """Guarda `tabla` sustituyendo en `nombre` solo las filas de las redes que trae."""
    try:
        previa = leer(nombre)
        previa = previa.loc[~previa[clave].isin(tabla[clave].unique())]
        tabla = pd.concat([previa, tabla], ignore_index=True)
    except FileNotFoundError:
        pass
    guardar(tabla, nombre)
    return tabla


def catalogo_fino(viajes, res):
    """Un candidato por celda H3 con demanda, en el extremo observado más central."""
    import h3

    lonlat = extremos(viajes)
    x, y = proyectar(lonlat).T
    celdas = np.array([h3.latlng_to_cell(lat, lon, res) for lon, lat in lonlat])
    df = pd.DataFrame({"celda": celdas, "x": x, "y": y, "i": np.arange(len(celdas))})
    g = df.groupby("celda")
    df["d"] = np.hypot(df["x"] - g["x"].transform("mean"), df["y"] - g["y"].transform("mean"))
    centro = df.loc[df.groupby("celda")["d"].idxmin()].set_index("celda")
    n = len(viajes)
    cuenta = df.assign(origen=df["i"] < n).groupby("celda")["origen"].agg(["sum", "size"])
    cat = pd.DataFrame({
        "candidate_id": centro.index,
        "lon": lonlat[centro["i"], 0], "lat": lonlat[centro["i"], 1],
        "x": centro["x"].to_numpy(), "y": centro["y"].to_numpy(),
        "origenes": cuenta.loc[centro.index, "sum"].to_numpy(int),
        "extremos": cuenta.loc[centro.index, "size"].to_numpy(int),
    })
    cat["destinos"] = cat["extremos"] - cat["origenes"]
    return cat.sort_values("candidate_id").reset_index(drop=True)


def proyectar(lonlat):
    lonlat = np.radians(np.asarray(lonlat, float))
    return np.column_stack((RADIO_TIERRA_M * np.cos(np.radians(LAT_REF)) * lonlat[:, 0], RADIO_TIERRA_M * lonlat[:, 1]))


def alcance(puntos, cat, radio):
    """Matriz dispersa puntos × candidatos con 1 si la distancia de círculo máximo ≤ radio."""
    arbol = cKDTree(cat[["x", "y"]].to_numpy())
    vecinos = arbol.query_ball_point(proyectar(puntos), r=radio + 5)
    filas = np.repeat(np.arange(len(vecinos)), [len(v) for v in vecinos])
    cols = np.concatenate([np.asarray(v, int) for v in vecinos])
    d = haversine_m(puntos[filas, 1], puntos[filas, 0], cat["lat"].to_numpy()[cols], cat["lon"].to_numpy()[cols])
    ok = d <= radio
    return csr_array((np.ones(ok.sum(), np.int32), (filas[ok], cols[ok])), shape=(len(puntos), len(cat)))


def conflictos(cat, separacion):
    """Pares de candidatos a menos de `separacion` metros (matriz simétrica sin diagonal)."""
    m = len(cat)
    if separacion <= 0:
        return csr_array((m, m), dtype=np.int32)
    pares = cKDTree(cat[["x", "y"]].to_numpy()).query_pairs(separacion + 5, output_type="ndarray")
    i, j = pares.T
    lat, lon = cat["lat"].to_numpy(), cat["lon"].to_numpy()
    cerca = haversine_m(lat[i], lon[i], lat[j], lon[j]) < separacion
    i, j = i[cerca], j[cerca]
    return csr_array((np.ones(2 * len(i), np.int32), (np.r_[i, j], np.r_[j, i])), shape=(m, m))


def distancia_minima(puntos, red_lonlat):
    """Distancia de cada punto a la estación más cercana (círculo máximo)."""
    _, k = cKDTree(proyectar(red_lonlat)).query(proyectar(puntos))
    return haversine_m(puntos[:, 1], puntos[:, 0], red_lonlat[k, 1], red_lonlat[k, 0])


def viajes_mes():
    """Viajes elegibles de todo febrero: el diseño no reserva ninguna semana."""
    return cargar_viajes()


# ---------------------------------------------------------------------------------------
# Cobertura OD con separación
# ---------------------------------------------------------------------------------------

class CoberturaSeparada:
    def __init__(self, a, n_viajes, conf):
        self.m = a.shape[1]
        self.n_viajes = n_viajes
        self.O = a[:n_viajes].tocsr()
        self.D = a[n_viajes:].tocsr()
        self.ambos = self.O.multiply(self.D).tocsr()
        self.Ot, self.Dt, self.At = self.O.T.tocsr(), self.D.T.tocsr(), self.ambos.T.tocsr()
        self.conf = conf.tocsr()

    def cuentas(self, red):
        x = np.zeros(self.m)
        x[list(red)] = 1
        return self.O @ x, self.D @ x

    def cubiertos(self, red):
        co, cd = self.cuentas(red)
        return int(((co > 0) & (cd > 0)).sum())

    def bloqueados(self, red):
        x = np.zeros(self.m)
        x[list(red)] = 1
        return self.conf @ x

    def ganancia(self, o, d):
        """Viajes nuevos que cubriría cada candidato con la cobertura actual (o, d)."""
        return (self.Ot @ (~o & d).astype(float) + self.Dt @ (o & ~d).astype(float)
                + self.At @ (~o & ~d).astype(float))

    def voraz(self, objetivo, inicial=(), peso_extremos=0.25, *, max_estaciones=None):
        """Añade el candidato con más viajes nuevos (más un peso por extremos) que respete S."""
        red = list(inicial)
        co, cd = self.cuentas(red)
        o, d = co > 0, cd > 0
        libre = (self.bloqueados(red) == 0) if red else np.ones(self.m, bool)
        libre[red] = False
        limite = self.m if max_estaciones is None else max_estaciones
        while len(red) < limite and (o & d).sum() < objetivo:
            g = self.ganancia(o, d) + peso_extremos * (self.Ot @ (~o).astype(float) + self.Dt @ (~d).astype(float))
            g[~libre] = -1
            j = int(np.argmax(g))
            if g[j] <= 0:
                return red, False
            red.append(j)
            libre[j] = False
            libre[self.conf[[j]].indices] = False
            o |= self.O[:, [j]].toarray().ravel() > 0
            d |= self.D[:, [j]].toarray().ravel() > 0
        return red, int((o & d).sum()) >= objetivo

    def intercambiar(self, red, candidatas=25, max_pasos=400):
        """Intercambios de una estación que suben los viajes cubiertos sin romper S."""
        red = list(red)
        for _ in range(max_pasos):
            co, cd = self.cuentas(red)
            cub = (co > 0) & (cd > 0)
            actual = int(cub.sum())
            uo, ud = cub & (co == 1), cub & (cd == 1)
            perdida = (self.Ot @ uo.astype(float) + self.Dt @ ud.astype(float)
                       - self.At @ (uo & ud).astype(float))
            bloq = self.bloqueados(red)
            en_red = np.zeros(self.m, bool)
            en_red[red] = True
            mejor, cambio = actual, None
            for idx in np.argsort(perdida[red], kind="stable")[:candidatas]:
                sale = red[idx]
                o = (co - self.O[:, [sale]].toarray().ravel()) > 0
                d = (cd - self.D[:, [sale]].toarray().ravel()) > 0
                g = self.ganancia(o, d)
                fila = np.zeros(self.m)
                fila[self.conf[[sale]].indices] = 1
                permitido = ~en_red & (bloq - fila <= 0)
                permitido[sale] = False
                g[~permitido] = -1
                entra = int(np.argmax(g))
                total = actual - perdida[sale] + g[entra]
                if g[entra] >= 0 and total > mejor:
                    mejor, cambio = total, (idx, entra)
            if cambio is None:
                break
            red[cambio[0]] = cambio[1]
        return red

    def reparar(self, red):
        """Quita estaciones en conflicto: primero la que más conflictos tiene y, a igualdad, la que menos aporta."""
        red = list(red)
        while True:
            conf = self.bloqueados(red)[red]
            if conf.max(initial=0) <= 0:
                return red
            co, cd = self.cuentas(red)
            cub = (co > 0) & (cd > 0)
            uo, ud = cub & (co == 1), cub & (cd == 1)
            perdida = (self.Ot @ uo.astype(float) + self.Dt @ ud.astype(float) - self.At @ (uo & ud).astype(float))[red]
            red.pop(int(np.lexsort((perdida, -conf))[0]))

    def minimo(self, objetivo, semilla=None):
        """Menor red que llega al objetivo: voraz (desde cero o desde una semilla reparada),
        intercambios y eliminación sucesiva."""
        red, ok = self.voraz(objetivo, self.reparar(semilla) if semilla is not None else ())
        if not ok:
            red = self.intercambiar(red)
            if self.cubiertos(red) < objetivo:
                red, ok = self.voraz(objetivo, red)
                if not ok:
                    return red, False
        red = self.intercambiar(red)
        while True:
            co, cd = self.cuentas(red)
            cub = (co > 0) & (cd > 0)
            uo, ud = cub & (co == 1), cub & (cd == 1)
            perdida = (self.Ot @ uo.astype(float) + self.Dt @ ud.astype(float)
                       - self.At @ (uo & ud).astype(float))
            mejor = None
            for idx in np.argsort(perdida[red], kind="stable")[:3]:
                tentativa = self.intercambiar([s for k, s in enumerate(red) if k != idx])
                if self.cubiertos(tentativa) >= objetivo:
                    mejor = tentativa
                    break
            if mejor is None:
                return red, self.cubiertos(red) >= objetivo
            red = mejor

    # -- cotas -----------------------------------------------------------------------------

    def _modelo(self, objetivo, cat, separacion, exacto):
        conjuntos_o = [tuple(self.O.indices[a:b]) for a, b in zip(self.O.indptr[:-1], self.O.indptr[1:])]
        conjuntos_d = [tuple(self.D.indices[a:b]) for a, b in zip(self.D.indptr[:-1], self.D.indptr[1:])]
        grupos = Counter((o, d) for o, d in zip(conjuntos_o, conjuntos_d) if o and d)
        pesos = np.array(list(grupos.values()), float)
        ng = len(grupos)
        filas, cols, coef = [], [], []
        f = 0
        for j, (o, d) in enumerate(grupos):
            for lado in (o, d):
                filas += [f] * (len(lado) + 1)
                cols += [*lado, self.m + j]
                coef += [-1] * len(lado) + [1]
                f += 1
        a = [coo_array((coef, (filas, cols)), shape=(f, self.m + ng))]
        lb, ub = [np.full(f, -np.inf)], [np.zeros(f)]
        a.append(csr_array(np.r_[np.zeros(self.m), pesos].reshape(1, -1)))
        lb.append([objetivo])
        ub.append([np.inf])
        if separacion > 0:
            # La proyección genera propuestas de cliques. Solo usamos las que
            # también son incompatibles por parejas según haversine.
            arbol = cKDTree(cat[["x", "y"]].to_numpy())
            bolas = arbol.query_ball_point(cat[["x", "y"]].to_numpy(), r=separacion / 2 - 1e-6)
            cliques = [b for b in bolas if self.conf[b][:, b].nnz == len(b) * (len(b) - 1)]
            fi = np.repeat(np.arange(len(cliques)), [len(b) for b in cliques])
            ci = np.concatenate([np.asarray(b, int) for b in cliques])
            a.append(coo_array((np.ones(len(fi)), (fi, ci)), shape=(len(cliques), self.m + ng)))
            lb.append(np.full(len(cliques), -np.inf))
            ub.append(np.ones(len(cliques)))
            if exacto:
                c = coo_array(self.conf)
                arriba = c.row < c.col
                k = int(arriba.sum())
                filas_c = np.r_[np.arange(k), np.arange(k)]
                a.append(coo_array((np.ones(2 * k), (filas_c, np.r_[c.row[arriba], c.col[arriba]])),
                                   shape=(k, self.m + ng)))
                lb.append(np.full(k, -np.inf))
                ub.append(np.ones(k))
        coste = np.r_[np.ones(self.m), np.zeros(ng)]
        return coste, vstack(a).tocsc(), np.concatenate(lb), np.concatenate(ub), ng

    def cota_lineal(self, objetivo, cat, separacion):
        coste, a, lb, ub, _ = self._modelo(objetivo, cat, separacion, exacto=False)
        finito = np.isfinite(lb)
        a = a.tocsr()
        a_ub = vstack([a[~finito], -a[finito]]) if finito.any() else a
        b_ub = np.r_[ub[~finito], -lb[finito]]
        # Las filas con lb finito son las de igualdad o mínimo (objetivo de viajes).
        res = linprog(coste, A_ub=a_ub, b_ub=b_ub, bounds=(0, 1), method="highs")
        return ceil(res.fun - 1e-6) if res.status == 0 else None

    def resolver_milp(self, objetivo, cat, separacion, limite=LIMITE_MILP_S):
        coste, a, lb, ub, ng = self._modelo(objetivo, cat, separacion, exacto=True)
        res = milp(coste, integrality=np.r_[np.ones(self.m), np.zeros(ng)], bounds=Bounds(0, 1),
                   constraints=LinearConstraint(a, lb, ub), options={"time_limit": limite, "mip_rel_gap": 0.01})
        red = np.flatnonzero(res.x[:self.m] > .5).tolist() if res.x is not None else None
        cota = getattr(res, "mip_dual_bound", None)
        return red, (ceil(cota - 1e-6) if cota is not None and np.isfinite(cota) else None)


# ---------------------------------------------------------------------------------------
# Indicadores de una red
# ---------------------------------------------------------------------------------------

def medir(red_lonlat, radio, viajes, prefijo=""):
    pts = extremos(viajes)
    n = len(viajes)
    dmin = distancia_minima(pts, red_lonlat)
    o, d = dmin[:n] <= radio, dmin[n:] <= radio
    xy = proyectar(red_lonlat)
    cuenta = (cKDTree(xy).query_ball_point(proyectar(pts), r=radio, return_length=True))
    cubiertos = dmin <= radio
    return {
        f"{prefijo}pct_viajes_cubiertos": 100 * (o & d).mean(),
        f"{prefijo}pct_extremos_cubiertos": 100 * cubiertos.mean(),
        f"{prefijo}d_p90_m": float(np.quantile(dmin, .9)),
        f"{prefijo}pct_extremos_redundantes": 100 * float((cuenta[cubiertos] >= 2).mean()),
    }


def solape(red_lonlat, radio):
    """Vecino más cercano y parte del área de los círculos que se pisa."""
    xy = proyectar(red_lonlat)
    dd, _ = cKDTree(xy).query(xy, k=2)
    vecino = dd[:, 1]
    union = shapely.union_all(shapely.buffer(shapely.points(xy), radio, quad_segs=32)).area
    return {
        "vecino_min_m": float(vecino.min()), "vecino_mediana_m": float(np.median(vecino)),
        "pct_vecino_menor_2r": 100 * float((vecino < 2 * radio).mean()),
        "pct_area_solapada": 100 * (1 - union / (len(xy) * pi * radio ** 2)),
    }


def minutos_a_pie(radio):
    cfg = cargar_config()["movilidad"]
    return radio * cfg["factor_rodeo"] / cfg["velocidad_pie_ms"] / 60


# ---------------------------------------------------------------------------------------
# Barrido
# ---------------------------------------------------------------------------------------

def preparar(res):
    mes = viajes_mes()
    return mes, catalogo_fino(mes, res)


def caso(argumentos):
    radio, nombre_sep, separacion, res, semilla_ids = argumentos
    t0 = perf_counter()
    mes, cat = preparar(res)
    modelo = CoberturaSeparada(alcance(extremos(mes), cat, radio), len(mes), conflictos(cat, separacion))
    objetivo = ceil(len(mes) * OBJETIVO_PCT / 100)
    semilla = None
    if semilla_ids is not None:
        # Cada estación de la red gruesa pasa al candidato fino más cercano.
        base = leer_red_barrido(semilla_ids)
        _, k = cKDTree(cat[["x", "y"]].to_numpy()).query(proyectar(base[["lon", "lat"]].to_numpy()))
        semilla = list(dict.fromkeys(k.tolist()))
    red, ok = modelo.minimo(objetivo, semilla)
    origen = "heurística" if semilla is None else f"continuación de {semilla_ids}"
    cota_lp = modelo.cota_lineal(objetivo, cat, separacion)
    red_milp, cota_milp = modelo.resolver_milp(objetivo, cat, separacion) if semilla is None else (None, None)
    if red_milp is not None and modelo.cubiertos(red_milp) >= objetivo and (not ok or len(red_milp) < len(red)):
        red, ok, origen = red_milp, True, "MILP"
    cota = max(c for c in (cota_lp, cota_milp, 0) if c is not None)
    red = sorted(red)
    lonlat = cat.loc[red, ["lon", "lat"]].to_numpy()
    red_id = f"r{radio}_s{separacion}_h{res}"
    fila = {
        "network_id": red_id, "resolucion": res, "radio_m": radio, "separacion": nombre_sep,
        "separacion_m": separacion, "candidatos": len(cat), "alcanza_objetivo": ok, "k": len(red),
        "cota_inferior": cota, "origen_solucion": origen, "minutos_a_pie": minutos_a_pie(radio),
        **medir(lonlat, radio, mes), **solape(lonlat, radio),
        "segundos": perf_counter() - t0,
    }
    estaciones = cat.loc[red, ["candidate_id", "lon", "lat", "extremos"]].rename(
        columns={"candidate_id": "station_id"}).assign(network_id=red_id)
    return fila, estaciones


def leer_red_barrido(red_id):
    return leer("T28_ubicacion_estaciones").query("network_id == @red_id")


def barrido():
    casos = [(r, nombre, round(f * r), RES_BARRIDO, None) for r in RADIOS for nombre, f in FACTORES_SEPARACION.items()]
    with ProcessPoolExecutor(max_workers=len(casos)) as ex:
        salidas = list(ex.map(caso, casos))
    tabla = pd.DataFrame([f for f, _ in salidas])
    estaciones = pd.concat([e for _, e in salidas], ignore_index=True)
    guardar(tabla, "T28_ubicacion_barrido")
    guardar(estaciones[["network_id", "station_id", "lon", "lat", "extremos"]], "T28_ubicacion_estaciones")
    print(tabla.drop(columns=["candidatos"]).round(1).to_string())


def mejor(a, b):
    """La red con menos estaciones si las dos llegan al objetivo; si no, la que más cubre."""
    if a["alcanza_objetivo"] != b["alcanza_objetivo"]:
        return a if a["alcanza_objetivo"] else b
    if a["alcanza_objetivo"]:
        return a if (a["k"], -a["pct_viajes_cubiertos"]) <= (b["k"], -b["pct_viajes_cubiertos"]) else b
    return a if a["pct_viajes_cubiertos"] >= b["pct_viajes_cubiertos"] else b


def continuacion(separaciones):
    """Repite cada separación desde la mejor red factible con la separación inmediatamente menor
    del mismo radio y se queda con la mejor de las dos."""
    tabla = leer("T28_ubicacion_barrido")
    estaciones = leer("T28_ubicacion_estaciones")
    casos = []
    for radio, lista in separaciones.items():
        for s in lista:
            previas = tabla.query("radio_m == @radio and separacion_m < @s and alcanza_objetivo")
            if not len(previas):
                continue
            semilla = previas.sort_values("separacion_m").iloc[-1]["network_id"]
            nombre = f"{s / radio:.2f} R".replace(".", ",")
            casos.append((radio, nombre, s, RES_BARRIDO, semilla))
    with ProcessPoolExecutor(max_workers=len(casos)) as ex:
        salidas = list(ex.map(caso, casos))
    filas = {(f["radio_m"], f["separacion_m"]): f for f in tabla.to_dict("records")}
    redes = {i: g for i, g in estaciones.groupby("network_id")}
    for f, e in salidas:
        clave = (f["radio_m"], f["separacion_m"])
        f["cota_inferior"] = filas.get(clave, f)["cota_inferior"] or f["cota_inferior"]
        elegida = mejor(filas[clave], f) if clave in filas else f
        filas[clave] = elegida
        if elegida is f:
            redes[f["network_id"]] = e
    tabla = pd.DataFrame(sorted(filas.values(), key=lambda f: (f["radio_m"], f["separacion_m"])))
    guardar(tabla, "T28_ubicacion_barrido")
    estaciones = pd.concat([redes[i] for i in tabla["network_id"]], ignore_index=True)
    guardar(estaciones[["network_id", "station_id", "lon", "lat", "extremos"]], "T28_ubicacion_estaciones")
    print(tabla[["network_id", "separacion", "alcanza_objetivo", "k", "pct_viajes_cubiertos", "d_p90_m",
                 "pct_extremos_redundantes", "pct_area_solapada", "origen_solucion"]].round(1).to_string())


# Codo de cada radio: la separación a partir de la cual quitar un punto más de área
# solapada cuesta varias estaciones (ver el estudio). La de 350 m es la recomendada.
CODOS = {300: 375, 350: 475, 400: 550}


def afinado(codos=CODOS):
    """Repite el LSCP con separación sobre H3 11, sembrado con la red del barrido."""
    tabla = leer("T28_ubicacion_barrido")
    casos = []
    for radio, s in codos.items():
        fila = tabla.query("radio_m == @radio and separacion_m == @s").iloc[0]
        casos.append((radio, fila["separacion"], s, RES_AFINADO, fila["network_id"]))
    with ProcessPoolExecutor(max_workers=len(casos)) as ex:
        salidas = list(ex.map(caso, casos))
    guardar(pd.DataFrame([f for f, _ in salidas]), "T28_ubicacion_afinado")
    estaciones = pd.concat([e for _, e in salidas], ignore_index=True)
    guardar(estaciones[["network_id", "station_id", "lon", "lat", "extremos"]], "T28_ubicacion_afinado_estaciones")
    print(pd.DataFrame([f for f, _ in salidas]).round(1).T.to_string())


# ---------------------------------------------------------------------------------------
# Fusión de estaciones solapadas (alternativa)
# ---------------------------------------------------------------------------------------

def solape_par(d, radio):
    """Parte del círculo de una estación que pisa el de otra a distancia d."""
    if d >= 2 * radio:
        return 0.0
    lente = 2 * radio ** 2 * np.arccos(d / (2 * radio)) - d / 2 * sqrt(4 * radio ** 2 - d ** 2)
    return float(lente / (pi * radio ** 2))


def fusionar(tabla, umbral_m, cat):
    """Une una y otra vez el par de estaciones más próximo mientras esté a menos de `umbral_m`.

    La estación resultante va al candidato fino más cercano al centro de su demanda (salidas
    más llegadas) y suma los patinetes y anclajes de las dos.
    """
    t = tabla[["station_id", "lon", "lat", "stock_inicial", "anclajes"]].copy()
    t["peso"] = (tabla["salidas"] + tabla["llegadas"]).clip(lower=1).to_numpy(float)
    t["miembros"] = 1
    arbol = cKDTree(cat[["x", "y"]].to_numpy())
    while len(t) > 1:
        xy = proyectar(t[["lon", "lat"]].to_numpy())
        d, j = cKDTree(xy).query(xy, k=2)
        i = int(np.argmin(d[:, 1]))
        if d[i, 1] >= umbral_m:
            break
        a, b = t.iloc[i], t.iloc[int(j[i, 1])]
        centro = (xy[i] * a["peso"] + xy[int(j[i, 1])] * b["peso"]) / (a["peso"] + b["peso"])
        k = int(arbol.query(centro)[1])
        nueva = {"station_id": f"{a['station_id']}+{b['station_id']}", "lon": cat["lon"][k], "lat": cat["lat"][k],
                 "stock_inicial": a["stock_inicial"] + b["stock_inicial"], "anclajes": a["anclajes"] + b["anclajes"],
                 "peso": a["peso"] + b["peso"], "miembros": a["miembros"] + b["miembros"]}
        t = pd.concat([t.drop(index=t.index[[i, int(j[i, 1])]]), pd.DataFrame([nueva])], ignore_index=True)
    return t.reset_index(drop=True)


def red_80():
    """Red elegida con el objetivo del 80 % (T28 y T32 antes de la migración) con su dimensionado.

    La primera vez se copia a `T28_ubicacion_red_80`; a partir de ahí se lee de esa copia,
    para que el estudio se pueda repetir cuando T28 y T32 ya usen la red nueva."""
    try:
        e = leer("T28_ubicacion_red_80")
    except FileNotFoundError:
        actual = leer("T28_finalistas").query("rol == 'recomendada'").iloc[0]
        e = leer("T32_estaciones")[["station_id", "lon", "lat", "stock_inicial", "anclajes"]].assign(
            network_id=actual.network_id, radio_m=int(actual.radio_m))
        guardar(e, "T28_ubicacion_red_80")
    return e.sort_values("station_id").reset_index(drop=True)


def fusion(radio=300, umbrales=(350, 375, 400, 450)):
    """Fusiona la red actual (T32) y, para cada umbral, rellena los huecos hasta el objetivo con la
    separación igual al umbral."""
    from inventario import Demanda, Red, simular
    mes = viajes_mes()
    cat = catalogo_fino(mes, RES_AFINADO)
    base = red_80()
    reb = cargar_config()["movilidad"]["rebalanceo_base_patinetes_dia"]
    red_base = Red.de_tabla(base, int(base.radio_m.iloc[0]))
    uso = simular(Demanda.de_viajes(mes, red_base), red_base, base["stock_inicial"].to_numpy(int),
                  base["anclajes"].to_numpy(int), reb).estaciones
    base = base.merge(uso[["station_id", "salidas", "llegadas"]], on="station_id", validate="one_to_one")
    objetivo = ceil(len(mes) * OBJETIVO_PCT / 100)
    filas, redes = [], []
    for umbral in umbrales:
        t = fusionar(base, umbral, cat)
        lonlat = t[["lon", "lat"]].to_numpy()
        red = Red.de_tabla(t, radio)
        r = simular(Demanda.de_viajes(mes, red), red, t["stock_inicial"].to_numpy(int),
                    t["anclajes"].to_numpy(int), reb).resumen
        filas.append({"network_id": f"fusion_r{radio}_u{umbral}", "etapa": "fusión", "umbral_m": umbral,
                      "solape_par_max_pct": 100 * solape_par(umbral, radio), "k": len(t),
                      "fusionadas": int((t["miembros"] > 1).sum()), **medir(lonlat, radio, mes),
                      **solape(lonlat, radio),
                      "flota": int(t["stock_inicial"].sum()), "anclajes": int(t["anclajes"].sum()),
                      "pct_atendidos_cubiertos": r["pct_atendidos_cubiertos"], "pct_atendidos_total": r["pct_atendidos_total"]})
        modelo = CoberturaSeparada(alcance(extremos(mes), cat, radio), len(mes), conflictos(cat, umbral))
        semilla = list(dict.fromkeys(cKDTree(cat[["x", "y"]].to_numpy()).query(proyectar(lonlat))[1].tolist()))
        elegida, ok = modelo.minimo(objetivo, semilla)
        elegida = sorted(elegida)
        ll = cat.loc[elegida, ["lon", "lat"]].to_numpy()
        red_id = f"fusion_relleno_r{radio}_u{umbral}"
        filas.append({"network_id": red_id, "etapa": "fusión y relleno", "umbral_m": umbral,
                      "solape_par_max_pct": 100 * solape_par(umbral, radio), "k": len(elegida),
                      "alcanza_objetivo": ok, "conservadas_de_la_fusion": len(set(semilla) & set(elegida)),
                      **medir(ll, radio, mes), **solape(ll, radio)})
        redes.append(cat.loc[elegida, ["candidate_id", "lon", "lat", "extremos"]]
                     .rename(columns={"candidate_id": "station_id"}).assign(network_id=red_id))
    tabla = pd.DataFrame(filas)
    guardar(tabla, "T28_ubicacion_fusion")
    guardar(pd.concat(redes, ignore_index=True)[["network_id", "station_id", "lon", "lat", "extremos"]],
            "T28_ubicacion_fusion_estaciones")
    print(tabla.round(1).T.to_string())


# ---------------------------------------------------------------------------------------
# Ubicación exacta: acercar cada estación a su demanda sin perder cobertura
# ---------------------------------------------------------------------------------------

VECINDAD_M = 150
RONDAS = 4
# El objetivo cuenta viajes cubiertos, no fija cuáles: con «recuento» el número no puede bajar
# y pueden cambiar los viajes concretos; con «viajes» cada viaje cubierto tiene que seguir
# cubierto. El estudio compara las dos (orden `exacta`).
REGLA_AFINADO = "recuento"


def acercar(red, cat, viajes, radio, separacion, vecindad=VECINDAD_M, rondas=RONDAS, regla=REGLA_AFINADO):
    """Desplaza cada estación a un candidato fino a menos de `vecindad` si baja la suma de las
    distancias truncadas en el radio (min(d, R)) de los extremos, respetando la separación.
    Es una p-mediana truncada con la cobertura fija según `regla` (ver REGLA_AFINADO)."""
    pts = extremos(viajes)
    n = len(viajes)
    a = alcance(pts, cat, radio).tocsc()
    conf = conflictos(cat, separacion).tocsr()
    xy_c, xy_p = cat[["x", "y"]].to_numpy(), proyectar(pts)
    lat_c, lon_c = cat["lat"].to_numpy(), cat["lon"].to_numpy()
    arbol_c, arbol_p = cKDTree(xy_c), cKDTree(xy_p)
    red = list(red)
    cnt = np.asarray(a[:, red].sum(axis=1)).ravel()
    movimientos = 0
    for _ in range(rondas):
        cambios = 0
        en_red = np.zeros(len(cat), bool)
        en_red[red] = True
        for pos in range(len(red)):
            s = red[pos]
            idx = np.asarray(arbol_p.query_ball_point(xy_c[s], 2 * radio + vecindad), int)
            if not len(idx):
                continue
            cerca = [j for j in red if j != s and np.hypot(*(xy_c[j] - xy_c[s])) < 3 * radio + 2 * vecindad]
            def truncada(columnas):
                d = haversine_m(pts[idx, 1][:, None], pts[idx, 0][:, None], lat_c[columnas][None], lon_c[columnas][None])
                return np.minimum(d.min(axis=1), radio).sum()
            actual = truncada(cerca + [s])
            bloq = np.asarray(conf[:, red].sum(axis=1)).ravel() - conf[:, [s]].toarray().ravel()
            mejor = None
            for c in arbol_c.query_ball_point(xy_c[s], vecindad):
                if en_red[c] or bloq[c] > 0:
                    continue
                filas = np.union1d(a[:, [s]].indices, a[:, [c]].indices)
                nuevo = cnt.copy()
                nuevo[a[:, [s]].indices] -= 1
                nuevo[a[:, [c]].indices] += 1
                viajes_f = np.unique(filas % n)
                antes = (cnt[viajes_f] > 0) & (cnt[viajes_f + n] > 0)
                despues = (nuevo[viajes_f] > 0) & (nuevo[viajes_f + n] > 0)
                pierde = np.any(antes & ~despues) if regla == "viajes" else despues.sum() < antes.sum()
                if pierde:
                    continue
                valor = truncada(cerca + [c])
                if valor < actual - 1e-6 and (mejor is None or valor < mejor[0]):
                    mejor = (valor, c, nuevo)
            if mejor is not None:
                red[pos] = mejor[1]
                en_red[s], en_red[mejor[1]] = False, True
                cnt = mejor[2]
                cambios += 1
        movimientos += cambios
        if not cambios:
            break
    return sorted(red), movimientos


def sufijo(regla):
    return "" if regla == REGLA_AFINADO else f"_{regla}"


def ubicacion_exacta(redes):
    """Aplica `acercar` a las finalistas (en H3 11) y guarda las redes resultantes."""
    mes = viajes_mes()
    cat = catalogo_fino(mes, RES_AFINADO)
    origen = pd.concat([leer(t) for t in ("T28_ubicacion_afinado_estaciones", "T28_ubicacion_fusion_estaciones",
                                          "T28_ubicacion_exacto_estaciones")])
    por_id = pd.Series(cat.index, index=cat["candidate_id"])
    filas, estaciones = [], []
    for red_id, radio, separacion, regla in redes:
        base = por_id.loc[origen.query("network_id == @red_id")["station_id"]].to_numpy().tolist()
        red, movimientos = acercar(base, cat, mes, radio, separacion, regla=regla)
        nuevo_id = f"{red_id}_exacta{sufijo(regla)}"
        ll = cat.loc[red, ["lon", "lat"]].to_numpy()
        d_antes = distancia_minima(extremos(mes), cat.loc[base, ["lon", "lat"]].to_numpy())
        d_despues = distancia_minima(extremos(mes), ll)
        filas.append({"network_id": nuevo_id, "base": red_id, "regla": regla, "radio_m": radio,
                      "separacion_m": separacion, "k": len(red), "estaciones_movidas": int(len(set(red) - set(base))), "movimientos": movimientos,
                      "d_mediana_antes_m": float(np.median(d_antes)), "d_mediana_despues_m": float(np.median(d_despues)),
                      **medir(ll, radio, mes), **solape(ll, radio)})
        estaciones.append(cat.loc[red, ["candidate_id", "lon", "lat", "extremos"]]
                          .rename(columns={"candidate_id": "station_id"}).assign(network_id=nuevo_id))
    tabla = pd.DataFrame(filas)
    guardar_union(tabla, "T28_ubicacion_exacta")
    guardar_union(pd.concat(estaciones, ignore_index=True)[["network_id", "station_id", "lon", "lat", "extremos"]],
                  "T28_ubicacion_exacta_estaciones")
    print(tabla.round(1).T.to_string())


CICLOS = 4


def _alternar(argumentos):
    """Alterna eliminar estaciones manteniendo el objetivo (LSCP con S) y acercarlas a su demanda."""
    red_id, radio, separacion, regla = argumentos
    mes = viajes_mes()
    cat = catalogo_fino(mes, RES_AFINADO)
    por_id = pd.Series(cat.index, index=cat["candidate_id"])
    red = por_id.loc[leer("T28_ubicacion_exacta_estaciones").query("network_id == @red_id")["station_id"]].tolist()
    modelo = CoberturaSeparada(alcance(extremos(mes), cat, radio), len(mes), conflictos(cat, separacion))
    objetivo = ceil(len(mes) * OBJETIVO_PCT / 100)
    historia = [{"ciclo": 0, "k": len(red), "pct_viajes_cubiertos": 100 * modelo.cubiertos(red) / len(mes)}]
    for ciclo in range(1, CICLOS + 1):
        menor, ok = modelo.minimo(objetivo, red)
        if not ok:
            break
        menor, _ = acercar(menor, cat, mes, radio, separacion, regla=regla)
        historia.append({"ciclo": ciclo, "k": len(menor), "pct_viajes_cubiertos": 100 * modelo.cubiertos(menor) / len(mes)})
        if len(menor) >= len(red):
            break
        red = menor
    red = sorted(red)
    nuevo_id = red_id.replace("_exacta", "_final")
    ll = cat.loc[red, ["lon", "lat"]].to_numpy()
    fila = {"network_id": nuevo_id, "base": red_id, "radio_m": radio, "separacion_m": separacion, "k": len(red),
            "ciclos": len(historia) - 1,
            "d_mediana_m": float(np.median(distancia_minima(extremos(mes), ll))),
            **medir(ll, radio, mes), **solape(ll, radio)}
    estaciones = cat.loc[red, ["candidate_id", "lon", "lat", "extremos"]].rename(
        columns={"candidate_id": "station_id"}).assign(network_id=nuevo_id)
    return fila, estaciones, pd.DataFrame(historia).assign(network_id=nuevo_id)


def alternar(redes):
    with ProcessPoolExecutor(max_workers=len(redes)) as ex:
        salidas = list(ex.map(_alternar, redes))
    guardar_union(pd.DataFrame([f for f, _, _ in salidas]), "T28_ubicacion_final")
    guardar_union(pd.concat([e for _, e, _ in salidas], ignore_index=True)[["network_id", "station_id", "lon", "lat", "extremos"]],
                  "T28_ubicacion_final_estaciones")
    guardar_union(pd.concat([h for _, _, h in salidas], ignore_index=True), "T28_ubicacion_ciclos")
    print(pd.DataFrame([f for f, _, _ in salidas]).round(1).T.to_string())
    print(pd.concat([h for _, _, h in salidas]).round(2).to_string())


REDES_EXACTAS = (("r300_s375_h11", 300, 375, REGLA_AFINADO), ("fusion_relleno_r300_u375", 300, 375, REGLA_AFINADO),
                 ("milp_r300_s375_h11", 300, 375, REGLA_AFINADO), ("milp_r300_s375_h11", 300, 375, "viajes"),
                 ("milp_r350_s475_h11", 350, 475, REGLA_AFINADO), ("milp_r250_s312_h11", 250, 312, REGLA_AFINADO))


def _dimensionar(argumentos):
    red_id, radio = argumentos
    tablas = [leer(t) for t in TABLAS_REDES]
    estaciones = pd.concat(tablas).query("network_id == @red_id").sort_values("station_id")
    salida = dimensionar_red(estaciones[["station_id", "lon", "lat"]], radio)
    return red_id, salida


def dimensionado(redes):
    with ProcessPoolExecutor(max_workers=len(redes)) as ex:
        salidas = list(ex.map(_dimensionar, redes))
    etapas = pd.concat([s["etapas"].assign(network_id=i, cuantil=s["cuantil"]) for i, s in salidas])
    estaciones = pd.concat([s["estaciones"].assign(network_id=i) for i, s in salidas])
    cuantiles = pd.concat([s["barrido_cuantiles"].assign(network_id=i) for i, s in salidas])
    historial = pd.concat([s["historial"].assign(network_id=i) for i, s in salidas])
    guardar_union(etapas, "T28_ubicacion_dimensionado")
    guardar_union(cuantiles, "T28_ubicacion_cuantiles")
    guardar_union(historial, "T28_ubicacion_traslados")
    guardar_union(estaciones[["network_id", "station_id", "lon", "lat", "stock_cuantil", "anclajes_cuantil", "stock_final",
                        "anclajes_final", "salidas", "llegadas", "rotacion_dia", "ocupacion_media_pct",
                        "pct_tiempo_vacia", "pct_tiempo_llena"]], "T28_ubicacion_patinetes")
    print(etapas.round(2).to_string())


REDES_DIMENSIONADO = (("r300_s375_h11", 300), ("fusion_relleno_r300_u375", 300), ("r350_s475_h11", 350),
                      ("r300_s375_h11_final", 300), ("fusion_relleno_r300_u375_final", 300),
                      ("milp_r300_s375_h11_final", 300), ("milp_r300_s375_h11_final_viajes", 300),
                      ("milp_r350_s475_h11_final", 350), ("milp_r250_s312_h11_final", 250))
TABLAS_REDES = ("T28_ubicacion_estaciones", "T28_ubicacion_afinado_estaciones", "T28_ubicacion_fusion_estaciones",
                "T28_ubicacion_exacto_estaciones", "T28_ubicacion_exacta_estaciones", "T28_ubicacion_final_estaciones")
REDES_A_PIE = ("r300_s375_h10", "r350_s475_h10", "r400_s550_h10", "r300_s0_h10", "r300_s375_h11",
               "r350_s475_h11", "r400_s550_h11", "fusion_relleno_r300_u375", "r300_s375_h11_exacta",
               "fusion_relleno_r300_u375_exacta", "r300_s375_h11_final", "fusion_relleno_r300_u375_final",
               "milp_r300_s375_h11", "milp_r300_s375_h11_final", "milp_r300_s375_h11_final_viajes",
               "milp_r350_s475_h11_final", "milp_r250_s312_h11_final")


def a_pie(ids=REDES_A_PIE):
    """Cobertura a pie con el grafo peatonal de T29 en sus dos sectores, con la red actual de referencia."""
    import peatones
    tabla = pd.concat([leer(t) for t in TABLAS_REDES]).query("network_id in @ids")
    actual = red_80()
    est = pd.concat([tabla, actual])
    est = est[["network_id", "station_id", "lon", "lat"]].assign(
        station_id=lambda d: d["network_id"] + ":" + d["station_id"].astype(str))
    radios = {i: radio_de(i) for i in ids} | {actual.network_id[0]: int(actual.radio_m[0])}
    redes = pd.DataFrame([{"network_id": i, "radio_m": r, "rol": "estudio",
                           "estaciones": est.loc[est["network_id"].eq(i), "station_id"].tolist()} for i, r in radios.items()])
    _, _, _, curva = peatones.evaluar(redes, est)
    salida = curva.loc[curva["sector"].eq("ambos"), ["network_id", "radio_m", "viajes_comparables", "pct_linea", "pct_a_pie"]]
    guardar(salida, "T28_ubicacion_a_pie")
    print(salida.pivot_table(index="network_id", columns="radio_m", values="pct_a_pie").round(1).to_string())


SEPARACIONES_CONTINUACION = {
    300: (375, 400, 425, 450, 475, 520),
    350: (438, 475, 500, 525, 550, 575, 606),
    400: (500, 550, 600, 650, 693),
}

# ---------------------------------------------------------------------------------------
# Respaldo exacto y resolución de los candidatos
# ---------------------------------------------------------------------------------------

LIMITE_EXACTO_S = 2400
TRABAJADORES_EXACTO = 14
CASOS_EXACTOS = ((RES_BARRIDO, 300, 375), (RES_AFINADO, 300, 375), (RES_BARRIDO, 300, 0), (RES_AFINADO, 300, 0),
                 (RES_AFINADO, 350, 475), (RES_AFINADO, 250, 312), (RES_AFINADO, 300, 450))
# Barrido del objetivo para la norma de la TTC (el 84 % ya está en CASOS_EXACTOS).
CASOS_OBJETIVO = tuple((RES_AFINADO, 300, 375, p) for p in OBJETIVOS_PROBADOS if p != OBJETIVO_PCT)


def id_exacto(res, radio, separacion, pct=OBJETIVO_PCT):
    return f"milp_r{radio}_s{separacion}_h{res}" + ("" if pct == OBJETIVO_PCT else f"_p{pct}")


def _exacto(argumentos):
    """MILP completo (HiGHS) del LSCP con separación, con límite de tiempo largo. Devuelve la
    mejor red encontrada y la cota inferior del número de estaciones; si el solver termina
    antes del límite, la red es óptima (con la tolerancia relativa del 1 %)."""
    res, radio, separacion, *resto = argumentos
    pct = resto[0] if resto else OBJETIVO_PCT
    mes = viajes_mes()
    cat = catalogo_fino(mes, res)
    modelo = CoberturaSeparada(alcance(extremos(mes), cat, radio), len(mes), conflictos(cat, separacion))
    objetivo = ceil(len(mes) * pct / 100)
    t0 = perf_counter()
    red, cota = modelo.resolver_milp(objetivo, cat, separacion, limite=LIMITE_EXACTO_S)
    red_id = id_exacto(res, radio, separacion, pct)
    fila = {"network_id": red_id, "objetivo_pct": pct, "resolucion": res, "radio_m": radio,
            "separacion_m": separacion, "candidatos": len(cat), "k": len(red) if red else None,
            "cota_inferior": cota, "segundos": perf_counter() - t0}
    if not red:
        return fila, None
    ll = cat.loc[red, ["lon", "lat"]].to_numpy()
    fila |= {"alcanza_objetivo": modelo.cubiertos(red) >= objetivo,
             "d_mediana_m": float(np.median(distancia_minima(extremos(mes), ll))),
             **medir(ll, radio, mes), **solape(ll, radio)}
    estaciones = cat.loc[sorted(red), ["candidate_id", "lon", "lat", "extremos"]].rename(
        columns={"candidate_id": "station_id"}).assign(network_id=red_id)
    return fila, estaciones


# Separaciones mayores a 300 m, para ver dónde deja de llegarse al objetivo con el MILP.
CASOS_SEPARACION = ((RES_BARRIDO, 300, 425), (RES_BARRIDO, 300, 450), (RES_BARRIDO, 300, 475))


def exacto(casos=CASOS_EXACTOS):
    with ProcessPoolExecutor(max_workers=min(len(casos), TRABAJADORES_EXACTO)) as ex:
        salidas = list(ex.map(_exacto, casos))
    tabla = pd.DataFrame([f for f, _ in salidas])
    guardar_union(tabla, "T28_ubicacion_exacto")
    guardar_union(pd.concat([e for _, e in salidas if e is not None], ignore_index=True)[
        ["network_id", "station_id", "lon", "lat", "extremos"]], "T28_ubicacion_exacto_estaciones")
    print(tabla.round(1).T.to_string())


# Con febrero completo (23 370 viajes y 8 550 candidatos H3 11) el MILP completo en H3 11 no
# encuentra en 40 minutos redes mejores que la heurística, aunque su cota inferior sí es válida.
# Se resuelve el mismo modelo con los candidatos H3 11 a menos de VECINDAD_EXACTO_M de las
# mejores redes conocidas del mismo radio (MILP en H3 10 y heurística en H3 11). La cota que se
# publica sigue siendo la del modelo completo, y se conserva la mejor de las dos redes.
VECINDAD_EXACTO_M = 150
SEMILLAS = {
    (300, 375): ("milp_r300_s375_h10", "r300_s375_h11"),
    (300, 0): ("milp_r300_s375_h10", "r300_s0_h10"),
    (300, 450): ("milp_r300_s425_h10", "r300_s375_h11"),
    (350, 475): ("r350_s475_h10", "r350_s475_h11"),
    (250, 312): ("milp_r250_s312_h11",),
}
CASOS_VECINDAD = tuple(c for c in CASOS_EXACTOS + CASOS_OBJETIVO if c[0] == RES_AFINADO)


def _exacto_vecindad(argumentos):
    """MILP del LSCP con separación sobre los candidatos de la vecindad de las semillas."""
    res, radio, separacion, *resto = argumentos
    pct = resto[0] if resto else OBJETIVO_PCT
    mes = viajes_mes()
    cat = catalogo_fino(mes, res)
    est = pd.concat([leer(t) for t in ("T28_ubicacion_estaciones", "T28_ubicacion_afinado_estaciones",
                                        "T28_ubicacion_exacto_estaciones")])
    pts = est.loc[est["network_id"].isin(SEMILLAS[radio, separacion]), ["lon", "lat"]].to_numpy()
    assert len(pts), (radio, separacion)
    d, _ = cKDTree(proyectar(pts)).query(cat[["x", "y"]].to_numpy())
    sub = cat.loc[d <= VECINDAD_EXACTO_M].reset_index(drop=True)
    modelo = CoberturaSeparada(alcance(extremos(mes), sub, radio), len(mes), conflictos(sub, separacion))
    t0 = perf_counter()
    red, _ = modelo.resolver_milp(ceil(len(mes) * pct / 100), sub, separacion, limite=LIMITE_EXACTO_S)
    ids = sub.loc[red, "candidate_id"].tolist() if red and modelo.cubiertos(red) >= ceil(len(mes) * pct / 100) else None
    return ids, len(sub), perf_counter() - t0


def vecindad(casos=CASOS_VECINDAD):
    """Sustituye en T28_ubicacion_exacto las redes H3 11 por la del MILP en la vecindad cuando
    tiene menos estaciones. La cota inferior es la del modelo completo."""
    with ProcessPoolExecutor(max_workers=min(len(casos), TRABAJADORES_EXACTO)) as ex:
        salidas = list(ex.map(_exacto_vecindad, casos))
    mes = viajes_mes()
    cat = catalogo_fino(mes, RES_AFINADO).set_index("candidate_id")
    completo = leer("T28_ubicacion_exacto").set_index("network_id")
    previas = leer("T28_ubicacion_exacto_estaciones")
    filas, estaciones = [], []
    for (res, radio, separacion, *resto), (ids, n_sub, segundos) in zip(casos, salidas):
        pct = resto[0] if resto else OBJETIVO_PCT
        red_id = id_exacto(res, radio, separacion, pct)
        antes = completo.loc[red_id]
        mejora = ids is not None and (pd.isna(antes["k"]) or len(ids) < antes["k"])
        if not mejora:
            filas.append({**antes.to_dict(), "network_id": red_id, "metodo": "MILP completo",
                          "k_modelo_completo": antes["k"], "candidatos_vecindad": n_sub,
                          "k_vecindad": len(ids) if ids else None, "segundos_vecindad": segundos})
            continue
        ll = cat.loc[ids, ["lon", "lat"]].to_numpy()
        filas.append({"network_id": red_id, "objetivo_pct": pct, "resolucion": res, "radio_m": radio,
                      "separacion_m": separacion, "candidatos": antes["candidatos"], "k": len(ids),
                      "cota_inferior": antes["cota_inferior"], "segundos": antes["segundos"],
                      "metodo": f"MILP en la vecindad de {VECINDAD_EXACTO_M} m", "k_modelo_completo": antes["k"],
                      "candidatos_vecindad": n_sub, "k_vecindad": len(ids), "segundos_vecindad": segundos,
                      "alcanza_objetivo": True,
                      "d_mediana_m": float(np.median(distancia_minima(extremos(mes), ll))),
                      **medir(ll, radio, mes), **solape(ll, radio)})
        estaciones.append(cat.loc[sorted(ids), ["lon", "lat", "extremos"]].reset_index()
                          .rename(columns={"candidate_id": "station_id"}).assign(network_id=red_id))
    tabla = pd.DataFrame(filas)
    guardar_union(tabla, "T28_ubicacion_exacto")
    if estaciones:
        nuevas = pd.concat(estaciones, ignore_index=True)
        guardar_union(nuevas[["network_id", "station_id", "lon", "lat", "extremos"]], "T28_ubicacion_exacto_estaciones")
    print(tabla[["network_id", "metodo", "k_modelo_completo", "k_vecindad", "k", "cota_inferior",
                 "candidatos_vecindad", "segundos_vecindad", "pct_viajes_cubiertos",
                 "pct_extremos_cubiertos"]].round(2).to_string())


def objetivo(radio=300, separacion=375, res=RES_AFINADO):
    """Norma de la TTC: el objetivo es el menor porcentaje de viajes con los dos extremos
    cubiertos cuya red MILP deja al menos el 90 % de los orígenes y destinos a menos de R."""
    ids = [id_exacto(res, radio, separacion, p) for p in OBJETIVOS_PROBADOS]
    tabla = leer("T28_ubicacion_exacto").set_index("network_id").loc[ids, [
        "objetivo_pct", "k", "cota_inferior", "segundos", "pct_viajes_cubiertos", "pct_extremos_cubiertos",
        "d_p90_m"]].reset_index()
    tabla["cumple_norma"] = tabla["pct_extremos_cubiertos"] >= EXTREMOS_NORMA_PCT
    guardar(tabla, "T28_ubicacion_objetivo")
    print(tabla.round(2).to_string())
    elegido = tabla.loc[tabla["cumple_norma"], "objetivo_pct"].min()
    print(f"menor objetivo que cumple la norma: {elegido} % (OBJETIVO_PCT = {OBJETIVO_PCT})")


def catalogo_t24():
    from redes import catalogo
    t24 = catalogo()[["candidate_id", "lon", "lat", "extremos"]].copy()
    t24[["x", "y"]] = proyectar(t24[["lon", "lat"]].to_numpy())
    return t24


def resolucion_t24(radio=300, separacion=375):
    """Misma formulación sobre los 600 candidatos de T24, sin separación y con ella."""
    mes = viajes_mes()
    objetivo = ceil(len(mes) * OBJETIVO_PCT / 100)
    t24 = catalogo_t24()
    filas = []
    for s in (0, separacion):
        m = CoberturaSeparada(alcance(extremos(mes), t24, radio), len(mes), conflictos(t24, s))
        red, ok = m.minimo(objetivo)
        metodo, cota = "heurística", None
        if s == 0:
            # Mismo trato que los catálogos finos: MILP con límite largo y la mejor de las dos.
            red_milp, cota = m.resolver_milp(objetivo, t24, s, limite=LIMITE_EXACTO_S)
            if red_milp and m.cubiertos(red_milp) >= objetivo and len(red_milp) < len(red):
                red, ok, metodo = red_milp, True, "MILP"
        ll = t24.loc[red, ["lon", "lat"]].to_numpy()
        filas.append({"catalogo": "T24 (H3 9, centros revisados)", "candidatos": len(t24), "separacion_m": s,
                      "k": len(red), "cota_inferior": cota, "metodo": metodo, "alcanza_objetivo": ok,
                      **medir(ll, radio, mes), **solape(ll, radio),
                      "d_mediana_m": float(np.median(distancia_minima(extremos(mes), ll)))})
    guardar(pd.DataFrame(filas), "T28_ubicacion_resolucion_t24")


def resolucion(radio=300, separacion=375):
    """¿Limita el catálogo de T24 la ubicación? Las filas de T24 (`resolucion_t24`) frente a los
    catálogos finos y a H3 12 sembrado con la red recomendada."""
    mes = viajes_mes()
    objetivo = ceil(len(mes) * OBJETIVO_PCT / 100)
    t24 = catalogo_t24()
    filas = leer("T28_ubicacion_resolucion_t24").to_dict("records")
    final = leer("T28_ubicacion_final_estaciones").query("network_id == @RED_RECOMENDADA")
    cat12 = catalogo_fino(mes, 12)
    _, k = cKDTree(cat12[["x", "y"]].to_numpy()).query(proyectar(final[["lon", "lat"]].to_numpy()))
    red, _ = acercar(list(dict.fromkeys(k.tolist())), cat12, mes, radio, separacion)
    m12 = CoberturaSeparada(alcance(extremos(mes), cat12, radio), len(mes), conflictos(cat12, separacion))
    red, ok = m12.minimo(objetivo, red)
    red, _ = acercar(red, cat12, mes, radio, separacion)
    ll = cat12.loc[red, ["lon", "lat"]].to_numpy()
    filas.append({"catalogo": "H3 12 sembrado con la recomendada", "candidatos": len(cat12), "separacion_m": separacion,
                  "k": len(red), "metodo": "heurística sembrada", "alcanza_objetivo": ok, **medir(ll, radio, mes), **solape(ll, radio),
                  "d_mediana_m": float(np.median(distancia_minima(extremos(mes), ll)))})
    # Distancia de cada estación recomendada al candidato de T24 más próximo.
    xy24 = proyectar(t24[["lon", "lat"]].to_numpy())
    d, _ = cKDTree(xy24).query(proyectar(final[["lon", "lat"]].to_numpy()))
    tabla = pd.DataFrame(filas)
    tabla.attrs["d_t24"] = d
    guardar(tabla, "T28_ubicacion_resolucion")
    guardar(pd.DataFrame({"station_id": final["station_id"].to_numpy(), "d_candidato_t24_m": d}),
            "T28_ubicacion_distancia_t24")
    print(tabla.round(1).T.to_string())
    print("distancia al candidato T24 más próximo: mediana", round(float(np.median(d))), "P90", round(float(np.quantile(d, .9))),
          "a menos de 50 m:", int((d < 50).sum()), "de", len(d))


# ---------------------------------------------------------------------------------------
# Viajes a los que se renuncia y por qué
# ---------------------------------------------------------------------------------------

def rechazados(red_id=RED_RECOMENDADA, radio=300, separacion=375):
    """Clasifica los viajes no cubiertos según lo que costaría cubrirlos y los cubiertos no atendidos
    según su causa en la simulación, con el coste marginal de recuperarlos."""
    from inventario import Demanda, Red, repartir_flota, simular
    mes = viajes_mes()
    n = len(mes)
    cat = catalogo_fino(mes, RES_AFINADO)
    por_id = pd.Series(cat.index, index=cat["candidate_id"])
    est = leer("T28_ubicacion_final_estaciones").query("network_id == @red_id")
    red = por_id.loc[est["station_id"]].tolist()
    a = alcance(extremos(mes), cat, radio)
    m = CoberturaSeparada(a, n, conflictos(cat, separacion))
    co, cd = m.cuentas(red)
    o, d = co > 0, cd > 0
    # Productividad de cada estación de la red: viajes que se pierden si se quita.
    cub = o & d
    uo, ud = cub & (co == 1), cub & (cd == 1)
    perdida = (m.Ot @ uo.astype(float) + m.Dt @ ud.astype(float) - m.At @ (uo & ud).astype(float))[red]
    umbral = float(perdida.min())
    ganancia = m.ganancia(o, d)
    permitido = m.bloqueados(red) == 0
    permitido[red] = False
    dmin = distancia_minima(extremos(mes), est[["lon", "lat"]].to_numpy())
    filas = []
    for t in np.flatnonzero(~cub):
        if o[t] or d[t]:
            falta = n + t if o[t] else t
            cands = a[[falta]].indices
            tipo = "falta el destino" if o[t] else "falta el origen"
            d_falta = dmin[falta]
        else:
            cands = m.ambos[[t]].indices
            tipo = "faltan los dos extremos"
            d_falta = max(dmin[t], dmin[n + t])
        g_libre = float(ganancia[cands].max()) if len(cands) else 0.0
        g_perm = float(ganancia[cands][permitido[cands]].max()) if len(cands) and permitido[cands].any() else 0.0
        if tipo == "faltan los dos extremos" and not len(cands):
            motivo = "necesita dos estaciones nuevas"
        elif g_perm >= umbral:
            motivo = "cubrible: sería el siguiente al subir el objetivo"
        elif g_libre >= umbral:
            motivo = "solo con una estación a menos de la separación (solape)"
        else:
            motivo = "la estación que lo cubriría rinde menos que la menos productiva"
        filas.append({"viaje": int(mes["trip_id"].iloc[t]), "tipo": tipo, "motivo": motivo,
                      "d_extremo_sin_estacion_m": float(d_falta), "ganancia_mejor_estacion": g_libre,
                      "ganancia_mejor_permitida": g_perm})
    nc = pd.DataFrame(filas)
    nc["tramo_distancia"] = pd.cut(nc["d_extremo_sin_estacion_m"], [radio, 400, 600, 1000, np.inf],
                                   labels=["300–400 m", "400–600 m", "600 m–1 km", "más de 1 km"])
    guardar(nc, "T28_ubicacion_no_cubiertos")
    resumen = (nc.groupby(["motivo", "tipo"]).agg(viajes=("viaje", "size"),
                                                 d_mediana_m=("d_extremo_sin_estacion_m", "median"),
                                                 ganancia_mediana=("ganancia_mejor_estacion", "median"))
               .reset_index().assign(pct_del_total=lambda x: 100 * x["viajes"] / n))
    guardar(resumen, "T28_ubicacion_no_cubiertos_resumen")
    # Cubiertos no atendidos y coste marginal de recuperarlos.
    pat = leer("T28_ubicacion_patinetes").query("network_id == @red_id").set_index("station_id").loc[est["station_id"]]
    rd = Red.de_tabla(est.reset_index(drop=True), radio)
    dem = Demanda.de_viajes(mes, rd)
    reb = cargar_config()["movilidad"]["rebalanceo_base_patinetes_dia"]
    stock, anclajes = pat["stock_final"].to_numpy(int), pat["anclajes_final"].to_numpy(int)
    base = simular(dem, rd, stock, anclajes, reb).resumen
    margen = []
    for extra in (0, 10, 25, 50, 100):
        flota = int(stock.sum()) + extra
        an = anclajes + np.ceil(extra * anclajes / anclajes.sum()).astype(int) if flota > anclajes.sum() else anclajes
        r = simular(dem, rd, repartir_flota(stock, an, flota), an, reb).resumen
        margen.append({"patinetes_extra": extra, "flota": flota, "anclajes": int(an.sum()), "atendidos": r["n_atendido"],
                       "sin_patinete": r["n_sin_patinete"], "sin_anclaje": r["n_sin_anclaje"],
                       "pct_atendidos_cubiertos": r["pct_atendidos_cubiertos"]})
    margen = pd.DataFrame(margen)
    margen["atendidos_por_patinete_extra"] = (margen["atendidos"] - base["n_atendido"]) / margen["patinetes_extra"].replace(0, np.nan)
    guardar(margen, "T28_ubicacion_coste_rechazos")
    print("estación menos productiva de la red:", umbral, "viajes del mes")
    print(resumen.round(1).to_string())
    print(nc.groupby("tramo_distancia", observed=False).size())
    print({k: base[k] for k in ("n_atendido", "n_sin_cobertura", "n_sin_patinete", "n_sin_anclaje")})
    print(margen.round(2).to_string())


# ---------------------------------------------------------------------------------------
# Decisión multicriterio (TOPSIS con pesos aleatorios)
# ---------------------------------------------------------------------------------------

ALTERNATIVAS = {
    "lscp_r300_k159": "Red anterior (80 %)",
    "fusion_relleno_r300_u375": "Fusión y relleno",
    "fusion_relleno_r300_u375_final": "Fusión y relleno, ajustada",
    RED_HEURISTICA: "Heurística, ajustada",
    RED_RECOMENDADA: "MILP, ajustada",
    "milp_r350_s475_h11_final": "350 m, S = 475 m (MILP, ajustada)",
    "milp_r250_s312_h11_final": "250 m, S = 312 m (MILP, ajustada)",
}
# Un indicador por dimensión (columna: sentido). Patinetes y anclajes salen del dimensionado y
# van casi a la par que las estaciones y el servicio; puestos como criterios aparte, el coste
# pesaría tres veces.
CRITERIOS = {"estaciones": -1, "pct_area_solapada": -1, "pct_atendidos_total": 1, "pct_a_pie_400": 1}
MUESTRAS_PESOS = 10_000


def topsis(x, sentido, pesos):
    v = x / np.sqrt((x ** 2).sum(axis=0)) * pesos
    ideal = np.where(sentido > 0, v.max(axis=0), v.min(axis=0))
    peor = np.where(sentido > 0, v.min(axis=0), v.max(axis=0))
    d_ideal = np.sqrt(((v - ideal) ** 2).sum(axis=1))
    d_peor = np.sqrt(((v - peor) ** 2).sum(axis=1))
    return d_peor / (d_ideal + d_peor)


def decision():
    from inventario import Demanda, Red, simular
    mes = viajes_mes()
    redes = pd.concat([leer(t) for t in TABLAS_REDES])
    dim = leer("T28_ubicacion_dimensionado").query("etapa == 'flota mínima tras traslados'")
    a_pie = leer("T28_ubicacion_a_pie").query("radio_m == 400").set_index("network_id")["pct_a_pie"]
    est_actual = red_80()
    actual = est_actual.iloc[0]
    filas = []
    for red_id, nombre in ALTERNATIVAS.items():
        if red_id == actual.network_id:
            ll = est_actual[["lon", "lat"]].to_numpy()
            rd = Red.de_tabla(est_actual, actual.radio_m)
            stock = est_actual["stock_inicial"].to_numpy(int)
            anclajes = est_actual["anclajes"].to_numpy(int)
            reb = cargar_config()["movilidad"]["rebalanceo_base_patinetes_dia"]
            r = simular(Demanda.de_viajes(mes, rd), rd, stock, anclajes, reb).resumen
            fila = {"patinetes": int(stock.sum()), "anclajes": int(anclajes.sum()),
                    "pct_atendidos_total": r["pct_atendidos_total"]}
            radio = int(actual.radio_m)
        else:
            ll = redes.query("network_id == @red_id")[["lon", "lat"]].to_numpy()
            d = dim.query("network_id == @red_id").iloc[0]
            fila = {"patinetes": int(d["flota"]), "anclajes": int(d["anclajes"]),
                    "pct_atendidos_total": float(d["pct_atendidos_total"])}
            radio = radio_de(red_id)
        filas.append({"network_id": red_id, "alternativa": nombre, "estaciones": len(ll), **fila,
                      "pct_area_solapada": solape(ll, radio)["pct_area_solapada"],
                      "pct_a_pie_400": float(a_pie.loc[red_id])})
    tabla = pd.DataFrame(filas)
    tabla["radio_m"] = [int(actual.radio_m) if i == actual.network_id else radio_de(i) for i in tabla.network_id]
    sentido = np.array(list(CRITERIOS.values()))
    pesos = np.random.default_rng(cargar_config()["semilla"]).dirichlet(np.ones(len(CRITERIOS)), MUESTRAS_PESOS)
    # Con todas las alternativas y solo con las que respetan el radio de 300 m elegido en T28.
    for sufijo, filtro in (("", tabla.index), ("_r300", tabla.index[tabla.radio_m == 300])):
        x = tabla.loc[filtro, list(CRITERIOS)].to_numpy(float)
        tabla.loc[filtro, "topsis_pesos_iguales" + sufijo] = topsis(x, sentido, np.full(len(CRITERIOS), 1 / len(CRITERIOS)))
        primeros = np.bincount([np.argmax(topsis(x, sentido, w)) for w in pesos], minlength=len(x))
        tabla.loc[filtro, "pct_veces_primera" + sufijo] = 100 * primeros / MUESTRAS_PESOS
    x = tabla[list(CRITERIOS)].to_numpy(float)
    # Dominancia de Pareto: otra alternativa igual o mejor en todo y mejor en algo.
    mejor_o_igual = lambda i, j: np.all(sentido * x[j] >= sentido * x[i]) and np.any(sentido * x[j] > sentido * x[i])
    tabla["dominada_por"] = [", ".join(tabla["alternativa"][j] for j in range(len(x)) if mejor_o_igual(i, j)) or "—"
                             for i in range(len(x))]
    guardar(tabla, "T28_ubicacion_decision")
    print(tabla.round(2).to_string())


# ---------------------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------------------

COLOR_RADIO = {300: "#0072B2", 350: "#009E73", 400: "#CC79A7"}
GRIS = "#7F7F7F"


def figuras():
    from comun.figuras import guardar_figura, plt
    est_actual = red_80()
    actual = est_actual.iloc[0]
    mes = viajes_mes()
    ref = {**solape(est_actual[["lon", "lat"]].to_numpy(), int(actual.radio_m)), "k": len(est_actual)}
    finales = leer("T28_ubicacion_final").set_index("network_id")
    final, heuristica = finales.loc[RED_RECOMENDADA], finales.loc[RED_HEURISTICA]

    # 1. Estaciones frente a solape en el barrido.
    b = leer("T28_ubicacion_barrido")
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for radio, g in b.groupby("radio_m"):
        g = g.sort_values("separacion_m")
        ok = g["alcanza_objetivo"].astype(bool)
        c = COLOR_RADIO[radio]
        ax.plot(g.loc[ok, "pct_area_solapada"], g.loc[ok, "k"], color=c, lw=2, marker="o", ms=5)
        ax.scatter(g.loc[~ok, "pct_area_solapada"], g.loc[~ok, "k"], s=30, facecolors="none", edgecolors=c, lw=1.2)
        primera = g.loc[ok].sort_values("pct_area_solapada").iloc[-1]
        ax.annotate(f"{radio} m", (primera["pct_area_solapada"], primera["k"]), xytext=(10, 6),
                    textcoords="offset points", va="bottom", fontsize=8, color="0.2")
    ax.scatter([ref["pct_area_solapada"]], [ref["k"]], marker="*", s=160, color=GRIS, zorder=5)
    ax.annotate("Red anterior (80 %)", (ref["pct_area_solapada"], ref["k"]), xytext=(-8, 8), textcoords="offset points",
                ha="right", fontsize=8, color="0.2")
    ax.scatter([heuristica["pct_area_solapada"]], [heuristica["k"]], marker="D", s=50, facecolors="white",
               edgecolors=COLOR_RADIO[300], lw=1.5, zorder=6)
    ax.annotate(f"Heurística ajustada ({int(heuristica['k'])})", (heuristica["pct_area_solapada"], heuristica["k"]),
                xytext=(8, -12), textcoords="offset points", fontsize=8, color="0.2")
    # MILP sobre los mismos candidatos de H3 10 con separaciones de 0 a 450 m.
    ex = leer("T28_ubicacion_exacto").query("radio_m == 300 and resolucion == @RES_BARRIDO and k.notna()")
    ax.scatter(ex["pct_area_solapada"], ex["k"], marker="s", s=22, color="0.15", zorder=6)
    centro = (ex["pct_area_solapada"].min(), ex["k"].max())
    ax.annotate(f"MILP en H3 10, S de {int(ex.separacion_m.min())} a {int(ex.separacion_m.max())} m",
                centro, xytext=(1.6, 150), textcoords="data", fontsize=8, color="0.2",
                arrowprops=dict(arrowstyle="-", color="0.4", lw=0.8))
    ax.scatter([final["pct_area_solapada"]], [final["k"]], marker="D", s=60, color=COLOR_RADIO[300],
               edgecolors="black", lw=1, zorder=7)
    ax.annotate(f"Recomendada: MILP en H3 11\ny ubicación exacta ({int(final['k'])})",
                (final["pct_area_solapada"], final["k"]), xytext=(9.8, 128), textcoords="data", fontsize=8,
                color="0.2", va="center", arrowprops=dict(arrowstyle="-", color="0.4", lw=0.8))
    ax.set(xlabel="Área de los círculos que se pisa (%)", ylabel="Estaciones para el 84 %",
           title="Heurística por separación mínima (hueco = no llega al 84 %) y MILP")
    guardar_figura(fig, "movilidad", "T28_ubicacion_barrido")

    # 2. Cobertura a pie frente al umbral andando.
    p = leer("T28_ubicacion_a_pie")
    series = [(actual.network_id, "Red anterior", GRIS, "--"), (RED_HEURISTICA, "Heurística ajustada", "#56B4E9", "-"),
              (RED_RECOMENDADA, "Recomendada", COLOR_RADIO[300], "-"),
              ("milp_r350_s475_h11_final", "350 m, S = 475 m", COLOR_RADIO[350], "-"),
              ("r400_s550_h11", "400 m, S = 550 m", COLOR_RADIO[400], "-")]
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    finales = []
    for red_id, nombre, c, estilo in series:
        g = p.query("network_id == @red_id").sort_values("radio_m")
        ax.plot(g["radio_m"], g["pct_a_pie"], color=c, ls=estilo, lw=2, marker="o", ms=4)
        finales.append([g["pct_a_pie"].iloc[-1], nombre, g["radio_m"].iloc[-1]])
    # Etiquetas al final de cada curva, separadas al menos 4 puntos para que no se pisen.
    finales.sort()
    for i in range(1, len(finales)):
        finales[i][0] = max(finales[i][0], finales[i - 1][0] + 4)
    for y, nombre, x in finales:
        ax.annotate(nombre, (x, y), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8, color="0.2")
    ax.set(xlabel="Distancia máxima andando por la calle (m)", ylabel="Viajes con estación a pie en los dos extremos (%)",
           title=f"Sectores Trastevere y Termini ({int(p['viajes_comparables'].max())} viajes de febrero)",
           xlim=(190, 480), ylim=(0, 100))
    guardar_figura(fig, "movilidad", "T28_ubicacion_a_pie")

    # 3. Mapa del centro: círculos de 300 m de la red actual y de la recomendada.
    est_final = leer("T28_ubicacion_final_estaciones").query("network_id == @RED_RECOMENDADA")
    caja = (12.445, 12.525, 41.875, 41.915)
    pts = proyectar(extremos(mes))
    fig, ejes = plt.subplots(1, 2, figsize=(9.5, 4.2), sharex=True, sharey=True)
    for ax, (nombre, e, radio, c) in zip(ejes, (("Red anterior", est_actual, int(actual.radio_m), GRIS),
                                                  ("Red recomendada", est_final, 300, COLOR_RADIO[300]))):
        xy = proyectar(e[["lon", "lat"]].to_numpy())
        x0, y0 = proyectar(np.array([[caja[0], caja[2]]]))[0]
        x1, y1 = proyectar(np.array([[caja[1], caja[3]]]))[0]
        dentro = (pts[:, 0] > x0) & (pts[:, 0] < x1) & (pts[:, 1] > y0) & (pts[:, 1] < y1)
        ax.scatter((pts[dentro, 0] - x0) / 1000, (pts[dentro, 1] - y0) / 1000, s=0.3, color="0.75", rasterized=True)
        for x, y in xy:
            ax.add_patch(plt.Circle(((x - x0) / 1000, (y - y0) / 1000), radio / 1000, color=c, alpha=0.18, lw=0))
            ax.add_patch(plt.Circle(((x - x0) / 1000, (y - y0) / 1000), radio / 1000, fill=False, ec=c, lw=0.6))
        ax.scatter((xy[:, 0] - x0) / 1000, (xy[:, 1] - y0) / 1000, s=8, color=c, zorder=3)
        s = solape(e[["lon", "lat"]].to_numpy(), radio)
        ax.set(xlim=(0, (x1 - x0) / 1000), ylim=(0, (y1 - y0) / 1000), aspect="equal", xlabel="km",
               title=f"{nombre}\n{len(e)} estaciones, {s['pct_area_solapada']:.1f} % del área solapada".replace(".", ","))
        ax.grid(False)
    ejes[0].set_ylabel("km")
    guardar_figura(fig, "movilidad", "T28_ubicacion_mapa")

    # 4. Anclajes por estación.
    pat = leer("T28_ubicacion_patinetes").query("network_id == @RED_RECOMENDADA")
    act = red_80()
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    tope = int(max(pat["anclajes_final"].max(), act["anclajes"].max())) + 2
    bins = np.arange(0.5, tope, 1)
    ax.hist(act["anclajes"], bins=bins, histtype="step", lw=2, color=GRIS, ls="--",
            label=f"Red anterior: {int(act['anclajes'].sum())} anclajes, {int(act['stock_inicial'].sum())} patinetes")
    ax.hist(pat["anclajes_final"], bins=bins, histtype="step", lw=2, color=COLOR_RADIO[300],
            label=f"Recomendada: {int(pat['anclajes_final'].sum())} anclajes, {int(pat['stock_final'].sum())} patinetes")
    ax.set(xlabel="Anclajes por estación", ylabel="Estaciones")
    ax.legend(frameon=False)
    guardar_figura(fig, "movilidad", "T28_ubicacion_anclajes")


# ---------------------------------------------------------------------------------------
# Patinetes y anclajes por estación
# ---------------------------------------------------------------------------------------

CUANTILES = (0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0)
SERVICIO_OBJETIVO = 95   # % de viajes cubiertos atendidos, el criterio de T32 y T34
PASOS_MARGINALES = 80
RECEPTORAS = 8


def rechazos(dem, r, n, seleccion=True):
    """Rechazos por falta de patinete (estación más cercana al origen) y de anclaje (al destino)."""
    o, d = dem.mas_cercana()
    res = r.viajes["resultado"].to_numpy()
    sin_p = np.bincount(o[(res == "sin_patinete") & (o >= 0) & seleccion], minlength=n)
    sin_a = np.bincount(d[(res == "sin_anclaje") & (d >= 0) & seleccion], minlength=n)
    return sin_p, sin_a


def marginal(dem, red, stock, anclajes, reb, pasos=PASOS_MARGINALES):
    """Traslados de un patinete o un anclaje que más viajes atienden, con totales fijos.

    En cada paso cede la estación que menos los necesita (la que menos tiempo pasa vacía, o
    llena, sin rechazos de ese tipo) y se prueban las que más rechazan. Se acepta el mejor
    traslado si atiende más viajes del mes.
    """
    from inventario import ANCLAJES_MIN, STOCK_MIN, dias, simular, tipo_dia
    stock, anclajes = stock.copy(), anclajes.copy()
    actual = simular(dem, red, stock, anclajes, reb)
    por_tipo = stock.ndim == 2
    tipos = tipo_dia(dias(dem.t_o, dem)) if por_tipo else None
    historial = []
    for paso in range(pasos):
        e = actual.estaciones
        sin_p, sin_a = rechazos(dem, actual, red.n)
        pruebas = []
        for i, perfil in enumerate(np.atleast_2d(stock)):
            faltas = rechazos(dem, actual, red.n, tipos == i)[0] if por_tipo else sin_p
            cede_p = np.flatnonzero((perfil > STOCK_MIN) & (faltas == 0))
            if len(cede_p):
                s = cede_p[np.lexsort((cede_p, e["pct_tiempo_vacia"].to_numpy()[cede_p]))][0]
                for c in np.argsort(-faltas, kind="stable")[:RECEPTORAS]:
                    if faltas[c] > 0 and perfil[c] + 1 <= anclajes[c]:
                        pruebas.append(("patinete", s, c, i))
        cede_a = np.flatnonzero((anclajes - 1 >= np.maximum(stock.max(axis=0) if por_tipo else stock,
                                                         ANCLAJES_MIN)) & (sin_a == 0))
        if len(cede_a):
            s = cede_a[np.lexsort((cede_a, e["pct_tiempo_llena"].to_numpy()[cede_a]))][0]
            for c in np.argsort(-sin_a, kind="stable")[:RECEPTORAS]:
                if sin_a[c] > 0:
                    pruebas.append(("anclaje", s, c, None))
        mejor = None
        for tipo, s, c, perfil in pruebas:
            st, an = stock.copy(), anclajes.copy()
            v = np.atleast_2d(st)[perfil] if tipo == "patinete" else an
            v[s] -= 1
            v[c] += 1
            r = simular(dem, red, st, an, reb)
            if mejor is None or r.resumen["n_atendido"] > mejor[0].resumen["n_atendido"]:
                mejor = (r, st, an, tipo, s, c, perfil)
        if mejor is None or mejor[0].resumen["n_atendido"] <= actual.resumen["n_atendido"]:
            break
        actual, stock, anclajes, tipo, s, c, perfil = mejor
        historial.append({"paso": paso + 1, "tipo": tipo, "sale": red.ids[s], "entra": red.ids[c],
                          "atendidos": actual.resumen["n_atendido"]})
        if por_tipo:
            historial[-1]["perfil"] = ("laborable", "fin_de_semana")[perfil] if perfil is not None else "comun"
    return stock, anclajes, pd.DataFrame(historial)


def flota_minima(dem, red, pesos, anclajes, reb, desde, paso=5, *, objetivo=SERVICIO_OBJETIVO):
    """Reduce la flota según el reparto dado hasta el primer incumplimiento del objetivo."""
    from inventario import repartir_flota, simular
    elegida = None
    for flota in range(desde, 0, -paso):
        r = simular(dem, red, repartir_flota(pesos, anclajes, flota), anclajes, reb).resumen
        if r["pct_atendidos_cubiertos"] < objetivo:
            break
        elegida = flota
    return elegida


def dimensionar_red(estaciones, radio):
    """Regla de T32 (cuantil), regla de T34 (flota mínima) y mes marginal por estación."""
    from inventario import Demanda, Red, dimensionar, referencia, repartir_flota, simular
    reb = cargar_config()["movilidad"]["rebalanceo_base_patinetes_dia"]
    red = Red.de_tabla(estaciones.reset_index(drop=True), radio)
    dem = Demanda.de_viajes(viajes_mes(), red)
    ref = referencia(dem, red.n)
    barrido_q = []
    for q in CUANTILES:
        s, a = dimensionar(ref, q)
        r = simular(dem, red, s, a, reb).resumen
        barrido_q.append({"cuantil": q, "flota": int(s.sum()), "anclajes": int(a.sum()),
                          "pct_atendidos_cubiertos": r["pct_atendidos_cubiertos"]})
    barrido_q = pd.DataFrame(barrido_q)
    cumple = barrido_q.loc[barrido_q["pct_atendidos_cubiertos"].ge(SERVICIO_OBJETIVO), "cuantil"]
    q = float(cumple.min()) if len(cumple) else 1.0
    stock_diseno, anclajes = dimensionar(ref, q)
    flota_t34 = flota_minima(dem, red, stock_diseno, anclajes, reb, int(stock_diseno.sum()))
    flota_t34 = flota_t34 or int(stock_diseno.sum())
    stock_t34 = repartir_flota(stock_diseno, anclajes, flota_t34)
    stock_m, anclajes_m, historial = marginal(dem, red, stock_t34, anclajes, reb)
    flota_m = flota_minima(dem, red, stock_m, anclajes_m, reb, int(stock_m.sum()), paso=1) or int(stock_m.sum())
    stock_f = repartir_flota(stock_m, anclajes_m, flota_m)
    etapas = []
    for nombre, s, a in (("cuantil (T32)", stock_diseno, anclajes), ("flota mínima (T34)", stock_t34, anclajes),
                         ("traslados marginales", stock_m, anclajes_m), ("flota mínima tras traslados", stock_f, anclajes_m)):
        r = simular(dem, red, s, a, reb)
        etapas.append({"etapa": nombre, "flota": int(s.sum()), "anclajes": int(a.sum()),
                       **{k: r.resumen[k] for k in ("solicitudes", "cubiertas", "n_atendido", "n_sin_patinete",
                                                    "n_sin_anclaje", "pct_atendidos_cubiertos", "pct_atendidos_total",
                                                    "viajes_por_patinete_dia")}})
    final = simular(dem, red, stock_f, anclajes_m, reb).estaciones
    por_estacion = final.assign(stock_cuantil=stock_diseno, anclajes_cuantil=anclajes,
                                stock_final=stock_f, anclajes_final=anclajes_m)
    return {"cuantil": q, "barrido_cuantiles": barrido_q, "etapas": pd.DataFrame(etapas),
            "historial": historial, "estaciones": por_estacion}


if __name__ == "__main__":
    {"barrido": barrido, "continuacion": lambda: continuacion(SEPARACIONES_CONTINUACION),
     "afinado": afinado, "fusion": fusion,
     "exacta": lambda: ubicacion_exacta(REDES_EXACTAS),
     "alternar": lambda: alternar(tuple((f"{i}_exacta{sufijo(g)}", r, s, g) for i, r, s, g in REDES_EXACTAS)),
     "dimensionado": lambda: dimensionado(REDES_DIMENSIONADO), "a_pie": a_pie, "figuras": figuras,
     "exacto": lambda: exacto(CASOS_EXACTOS + CASOS_SEPARACION + CASOS_OBJETIVO),
     "exacto_separacion": lambda: exacto(CASOS_SEPARACION), "vecindad": vecindad, "objetivo": objetivo,
     "resolucion_t24": resolucion_t24, "resolucion": resolucion, "rechazados": rechazados,
     "decision": decision}[sys.argv[1]]()
