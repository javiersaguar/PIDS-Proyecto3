
"""T99. Rediseño de estaciones mediante rutas a pie por el grafo de T94."""

import argparse
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.sparse import csr_array

from acogida import cargar_criterios, radio_efectivo
from comun.config import ruta
from distancias_a_pie import (
    CORTE_M, EXTRA, EPS, Grafo, cargar_barreras, capas, denso, matriz, medir,
)
from redes import distancias, extremos, guardar, leer
from ubicacion import CoberturaSeparada, RED_RECOMENDADA, conflictos, proyectar, viajes_mes

RADIOS = ("r300", "r400", "r500")
CACHE = ruta("viajes_limpios").parent / "T99_distancias_candidatos_pie.npz"


def candidatos():
    # Las posiciones de T86 también compiten, incluida su localización exacta si el H3
    # coincide con otro emplazamiento de T88. La separación impide abrir ambos.
    base = leer("T32_estaciones").query("network_id == @RED_RECOMENDADA").sort_values("station_id")
    base = base[["station_id", "lon", "lat"]].merge(
        leer("T28_ubicacion_accesible")[["station_id", "tipo_lugar", "parada_cercana", "parada_cercana_m"]],
        on="station_id", how="left", validate="one_to_one",
    )
    base = base.rename(columns={"tipo_lugar": "tipo", "parada_cercana": "parada",
                                 "parada_cercana_m": "parada_m"})
    base.insert(0, "candidate_id", "t86_" + base.station_id)
    base["procedencia"] = "T86"
    cat = leer("T88_candidatos_accesibles").sort_values("candidate_id")
    cat = cat[["candidate_id", "lon", "lat", "tipo", "parada", "parada_m"]].assign(procedencia="T88")
    todo = pd.concat([base, cat], ignore_index=True)
    todo = todo.drop_duplicates(["lon", "lat"]).reset_index(drop=True)
    todo[["x", "y"]] = proyectar(todo[["lon", "lat"]].to_numpy())
    return todo


def medir_catalogo(viajes, cat, corte, archivo):
    if not EXTRA.is_file():
        raise FileNotFoundError(f"Falta la capa peatonal de T94: {EXTRA}. Prepara T94 antes de T99.")
    t0 = perf_counter()
    puntos = np.vstack([extremos(viajes), cat[["lon", "lat"]].to_numpy()])
    grafo = Grafo.desde_sector(capas())
    print(f"T99 · grafo construido en {perf_counter() - t0:.1f} s. Proyectando {len(puntos):,} puntos", flush=True)
    enlace = grafo.conectar(puntos, cargar_barreras())
    print(f"T99 · {len(grafo.coords):,} nodos de calle y {len(cat):,} candidatos enlazados en "
          f"{perf_counter() - t0:.1f} s", flush=True)
    filas, columnas, valores = medir(enlace, 2 * len(viajes), len(viajes), corte_m=corte)
    archivo.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(archivo, filas=filas.astype(np.int32), columnas=columnas.astype(np.int32),
                        metros=valores, trip_id=viajes.trip_id.to_numpy(),
                        candidate_id=cat.candidate_id.to_numpy(str), xy=puntos,
                        corte_m=corte, enlazados=(enlace.nodo >= 0))
    print(f"T99 · {len(valores):,} distancias de hasta {corte:g} m en {perf_counter() - t0:.1f} s",
          flush=True)


def cargar_matriz(viajes, cat, corte, archivo, recalcular=False):
    if recalcular or not archivo.exists():
        medir_catalogo(viajes, cat, corte, archivo)
    with np.load(archivo, allow_pickle=False) as z:
        if not (np.array_equal(z["trip_id"], viajes.trip_id.to_numpy())
                and np.array_equal(z["candidate_id"], cat.candidate_id.to_numpy(str))
                and np.array_equal(z["xy"], np.vstack([extremos(viajes), cat[["lon", "lat"]].to_numpy()]))
                and z["corte_m"].item() == corte):
            raise ValueError(f"{archivo.name} corresponde a otro catálogo o periodo. Usa --recalcular.")
        m = matriz(2 * len(viajes), len(cat), z["filas"], z["columnas"], z["metros"])
        return m, z["enlazados"]




def cobertura_radial(m, radio):
    """Máscara dispersa (extremos × candidatos), con el límite de cada escenario."""
    c = m.tocoo()
    dentro = (c.data - EPS) <= radio
    return csr_array((np.ones(dentro.sum(), np.int32), (c.row[dentro], c.col[dentro])), shape=m.shape)


def recuentos(modelo, red):
    o, d = modelo.cuentas(red)
    return int(((o > 0) & (d > 0)).sum()), int((o > 0).sum() + (d > 0).sum())


def evaluar_prefijos(modelo, red):
    o = np.zeros(modelo.n_viajes, bool)
    d = o.copy()
    for i, j in enumerate(red, 1):
        o[modelo.Ot[[j]].indices] = True
        d[modelo.Dt[[j]].indices] = True
        yield i, int((o & d).sum()), int(o.sum() + d.sum())


def recortar(modelo, red, min_v, min_e):
    """Retira emplazamientos manteniendo ambos objetivos; la separación se conserva."""
    red = list(red)
    while True:
        co, cd = modelo.cuentas(red)
        o, d = co > 0, cd > 0
        unico_o, unico_d = co == 1, cd == 1
        baja_e = modelo.Ot @ unico_o + modelo.Dt @ unico_d
        baja_v = modelo.Ot @ (unico_o & d) + modelo.Dt @ (o & unico_d) - modelo.At @ (unico_o & unico_d)
        v, e = (o & d).sum(), o.sum() + d.sum()
        salen = [j for j in red if v - baja_v[j] >= min_v and e - baja_e[j] >= min_e]
        if not salen:
            return red
        red.remove(min(salen, key=lambda j: (baja_v[j], baja_e[j], j)))


def resolver_radial(modelo, referencia, min_v, min_e, opciones):
    """Selecciona la mejor red a tamaño fijo y una segunda que comprueba ambos objetivos."""
    n = modelo.n_viajes
    k = len(referencia)
    limite = k * opciones["max_factor_tamano"]
    pesos = opciones["pesos_extremos"]
    prefijos = [modelo.voraz(n, peso_extremos=p, max_estaciones=limite)[0] for p in pesos]
    fija = max([referencia, *(red[:k] for red in prefijos if len(red) >= k)],
               key=lambda red: recuentos(modelo, red))
    fija = modelo.intercambiar(fija, candidatas=opciones["candidatos_intercambio"],
                               max_pasos=opciones["pasos_intercambio"])
    prefijos.append(modelo.voraz(n, inicial=fija, peso_extremos=pesos[0], max_estaciones=limite)[0])
    factibles = []
    for red in prefijos:
        for i, v, e in evaluar_prefijos(modelo, red):
            if v >= min_v and e >= min_e:
                factibles.append(recortar(modelo, red[:i], min_v, min_e))
                break
    if factibles:
        ampliada = min(factibles, key=lambda red: (len(red), *(-x for x in recuentos(modelo, red))))
        return fija, ampliada, "objetivo"
    mejor = max([fija, *prefijos], key=lambda red: recuentos(modelo, red))
    return fija, mejor, "ampliada"





def pares_relativos(viajes, pie, entre, multiplicador):
    """Tripletas (viaje, salida, llegada) que cumplen el presupuesto completo."""
    n = len(viajes)
    bloques = []
    for i, maximo in enumerate(viajes.dis_m.to_numpy(float) * multiplicador):
        salidas = np.flatnonzero(pie[i] < maximo)
        llegadas = np.flatnonzero(pie[i + n] < maximo)
        if not len(salidas) or not len(llegadas):
            continue
        longitud = pie[i, salidas, None] + entre[np.ix_(salidas, llegadas)] + pie[i + n, llegadas]
        a, b = np.nonzero(longitud < maximo)
        if len(a):
            bloques.append(np.column_stack((np.full(len(a), i), salidas[a], llegadas[b])).astype(np.int32))
    return np.concatenate(bloques) if bloques else np.empty((0, 3), dtype=np.int32)


def recortar_relativa(pares, n_viajes, n_est, objetivo):
    """Quita la estación que invalida menos viajes, considerando todos sus pares."""
    red = list(range(n_est))
    for _ in range(n_est - 1):
        ids, primero = np.unique(pares[:, 0], return_index=True)
        if len(ids) < objetivo:
            break
        v, a, b = pares.T
        perdidas = np.zeros(n_est, dtype=int)
        # Una estación imprescindible tiene que aparecer en el primer par válido.
        # Si existe otro par que prescinde de ella, el viaje sobrevive a su retirada.
        for lateral in (1, 2):
            claves = np.zeros(n_viajes, dtype=int)
            claves[ids] = pares[primero, lateral]
            sin = (a != claves[v]) & (b != claves[v])
            imprescindible = np.bincount(v[sin], minlength=n_viajes)[ids] == 0
            if lateral == 2:
                imprescindible &= pares[primero, 1] != pares[primero, 2]
            perdidas += np.bincount(claves[ids[imprescindible]], minlength=n_est)
        sale = min(red, key=lambda j: (perdidas[j], j))
        if len(ids) - perdidas[sale] < objetivo:
            break
        pares = pares[(a != sale) & (b != sale)]
        red.remove(sale)
    return red, pares


def evaluar_relativas(viajes, cat, redes, multiplicador, objetivo, recalcular):
    # La semilla es una red separada de 128 sitios. Se prueban las tres redes radiales
    # y la base. Dentro de cada semilla se cuentan exactamente todos los pares válidos.
    semillas = list(dict.fromkeys(tuple(sorted(r)) for r in redes))
    union = cat.iloc[sorted({x for r in semillas for x in r})]
    matriz_pie, _ = cargar_matriz(viajes, union, CORTE_M, CACHE.with_name("T99_distancias_pares_pie.npz"), recalcular)
    pos = pd.Series(np.arange(len(union)), index=union.index)
    cubiertas = {}
    datos = []
    for semilla in semillas:
        pie = denso(matriz_pie, pos.loc[list(semilla)].to_numpy())
        puntos = cat.iloc[list(semilla)][["lon", "lat"]].to_numpy()
        pares = pares_relativos(viajes, pie, distancias(puntos, puntos), multiplicador)
        fijos = len(np.unique(pares[:, 0]))
        cubiertas[semilla] = fijos
        if fijos >= objetivo:
            red, resultado = recortar_relativa(pares, len(viajes), len(semilla), objetivo)
            datos.append((tuple(semilla[i] for i in red), len(np.unique(resultado[:, 0]))))
        print(f"T99 · criterio relativo, semilla de {len(semilla)}: {fijos:,} viajes", flush=True)
    fija = max(semillas, key=cubiertas.__getitem__)
    objetivo_red = min(datos, key=lambda d: (len(d[0]), -d[1]))[0] if datos else fija
    return tuple(sorted(redes[0])), fija, objetivo_red, bool(datos), matriz_pie, pos


def percentil(distancia, q):
    """Percentil empírico con censura explícita en el límite de cálculo."""
    pos = int(np.ceil(q * len(distancia))) - 1
    valor = np.partition(distancia, pos)[pos]
    return valor if np.isfinite(valor) else None


def medir_red(criterio, viajes, cat, opcion, pie, corte, meta_v, meta_e):
    """Métricas comparables calculadas a partir de las rutas asignables."""
    sub = cat.iloc[list(opcion)]
    puntos = sub[["lon", "lat"]].to_numpy()
    n = len(viajes)
    entre = distancias(puntos, puntos)
    separado = np.where(np.eye(len(puntos), dtype=bool), np.inf, entre).min()
    cercano = pie.min(axis=1)
    radio = radio_efectivo(criterio) if "radio_m" in criterio else None
    if radio is not None:
        o, d = (cercano <= radio).reshape(2, n)
        cubiertas = int((o & d).sum())
        extremos_cubiertos = int(o.sum() + d.sum())
        distintos = None
    else:
        pares = pares_relativos(viajes, pie, entre, criterio["multiplicador"])
        cubiertas = len(np.unique(pares[:, 0]))
        distintos = len(np.unique(pares[pares[:, 1] != pares[:, 2], 0]))
        extremos_cubiertos = None
    return {
        "estaciones": len(puntos), "solicitudes": n, "cubiertas": cubiertas,
        "pct_cubiertas": 100 * cubiertas / n, "extremos_cubiertos": extremos_cubiertos,
        "pct_extremos_cubiertos": (100 * extremos_cubiertos / (2 * n) if extremos_cubiertos is not None else None),
        "cumple_objetivo": cubiertas >= meta_v and (extremos_cubiertos is None or extremos_cubiertos >= meta_e),
        "viajes_con_par_distinto": distintos,
        "p50_pie_m": percentil(cercano, .5), "p90_pie_m": percentil(cercano, .9),
        "pct_extremos_fuera_corte": 100 * (~np.isfinite(cercano)).mean(),
        "separacion_m": separado if np.isfinite(separado) else None, "corte_m": corte,
        "pct_extremos_recta_300": 100 * (distancias(extremos(viajes), puntos).min(axis=1) <= 300).mean(),
    }


def publicar(viajes, cat, referencias, config, m, enlaces, corte, recalcular):
    criterios = config["criterios"]
    n = len(viajes)
    separacion = config["barrido"]["separacion_min_m"]
    min_v = int(np.ceil(config["diseno"]["cobertura_viajes_pct"] * n / 100))
    min_e = int(np.ceil(config["diseno"]["cobertura_extremos_radios_pct"] * 2 * n / 100))
    conf = conflictos(cat, separacion)
    assert not conf[referencias, :][:, referencias].nnz, "La red de referencia incumple la separación"
    filas, estaciones = [], []
    fijas = [referencias]

    def anotar(slug, variante, red, pie, limite):
        red = np.sort(red)
        cat_red = cat.iloc[red]
        assert not conf[red, :][:, red].nnz, (slug, variante, "separación")
        r = medir_red(criterios[slug], viajes, cat, red, pie, limite, min_v, min_e)
        assert r["separacion_m"] is None or r["separacion_m"] >= separacion
        filas.append({"criterio": slug, "escenario": variante, **r})
        coordenadas = cat_red.drop(columns=["x", "y"]).rename(columns={"station_id": "estacion_t86"})
        estaciones.append(coordenadas.assign(station_id=cat_red.candidate_id, criterio=slug, escenario=variante))
        print(f"T99 · {slug} {variante}: {r['estaciones']} estaciones, {r['cubiertas']:,} viajes "
              f"({r['pct_cubiertas']:.2f} %)", flush=True)

    for slug in RADIOS:
        radio = radio_efectivo(criterios[slug])
        modelo = CoberturaSeparada(cobertura_radial(m, radio), n, conf)
        fija, ampliada, modo = resolver_radial(modelo, referencias, min_v, min_e, config["t99"])
        fijas.append(fija)
        for grupo, red in (("T86", referencias), ("128", fija), (modo, ampliada)):
            anotar(slug, grupo, red, denso(m, np.sort(red)), corte)
            assert filas[-1]["cubiertas"] == modelo.cubiertos(red)

    ref, fija, red, cumple, datos, pos = evaluar_relativas(
        viajes, cat, fijas, criterios["x25"]["multiplicador"], min_v, recalcular,
    )
    for grupo, red in (("T86", ref), ("128", fija), ("objetivo" if cumple else "ampliada", red)):
        anotar("x25", grupo, red, denso(datos, pos.loc[np.sort(red)].to_numpy()), CORTE_M)

    tabla = pd.DataFrame(filas)
    geometria = pd.concat(estaciones, ignore_index=True)
    guardar(tabla, "T99_comparacion")
    guardar(geometria, "T99_estaciones")
    catalogo = pd.DataFrame([{
        "viajes": n, "candidatos_t88": int(cat.procedencia.eq("T88").sum()),
        "emplazamientos_t86": len(referencias),
        "candidatos_sin_enganche": int((~enlaces[2*n:]).sum()),
        "extremos_sin_enganche": int((~enlaces[:2*n]).sum()),
        "pares_radiales_hasta_corte": m.nnz, "corte_radial_m": corte,
        "corte_relativo_m": CORTE_M, "separacion_min_m": separacion,
    }])
    guardar(catalogo, "T99_catalogo")

    from comun.web import exportar

    etiquetas = {c: criterios[c] for c in tabla.criterio.unique()}
    exportar("fase1", "t99_red_peatonal", {
        "criterios": [{"id": c, "etiqueta": x["etiqueta"]} for c, x in etiquetas.items()],
        "comparacion": tabla, "catalogo": catalogo.iloc[0].to_dict(),
        "estaciones": geometria[["candidate_id", "lon", "lat", "tipo", "parada", "criterio", "escenario"]],
        "objetivo_viajes": config["diseno"]["cobertura_viajes_pct"],
        "objetivo_extremos": config["diseno"]["cobertura_extremos_radios_pct"],
    })
    figuras(tabla, geometria, etiquetas)





def figuras(tabla, geometria, criterios):
    from comun.figuras import guardar_figura, plt

    fig, eje = plt.subplots(figsize=(8, 4), layout="constrained")
    x = np.arange(len(criterios))
    for j, (escenario, etiqueta, color, marca) in enumerate((
        ("T86", "Red actual", "#687682", "o"),
        ("128", "Rediseño · 128 estaciones", "#0072B2", "s"),
        ("variable", "Rediseño · tamaño variable", "#008663", "^"),
    )):
        datos = tabla.loc[tabla.escenario.eq(escenario) if escenario != "variable"
                          else tabla.escenario.isin(["objetivo", "ampliada"])].set_index("criterio")
        d = datos.loc[list(criterios)]
        p = x + (j - 1) * .22
        eje.scatter(p, d.pct_cubiertas, color=color, marker=marca, s=55, label=etiqueta, zorder=3)
        for t, f in zip(p, d.itertuples()):
            eje.annotate(str(f.estaciones), (t, f.pct_cubiertas), xytext=(0, 7), textcoords="offset points",
                         ha="center", color=color, fontsize=8)
    eje.axhline(84, color="#697884", linewidth=.9, linestyle="--", label="Objetivo de viajes")
    eje.set(xticks=x, xticklabels=["300 m", "400 m", "500 m", "×2,5"][:len(x)], ylim=(0, 103),
            xlabel="Criterio medido a pie", ylabel="Viajes con acceso en ambos extremos (%)",
            title="Cobertura peatonal en febrero · las etiquetas indican el número de estaciones")
    eje.legend(frameon=False, loc="lower right")
    guardar_figura(fig, "movilidad", "T99_cobertura_peatonal")

    radios = [c for c in criterios if c in RADIOS]
    fig, ejes = plt.subplots(1, len(radios), figsize=(10, 4.2), layout="constrained", sharex=True, sharey=True)
    for eje, slug in zip(ejes, radios):
        g = geometria.loc[geometria.criterio.eq(slug)]
        a, b = [g.loc[g.escenario.eq(k)] for k in ("T86", "128")]
        eje.scatter(a.lon, a.lat, marker="x", s=10, color="#727e88", alpha=.58, label="T86")
        eje.scatter(b.lon, b.lat, marker="o", facecolors="none", edgecolors="#0072B2", linewidths=.7,
                    s=17, label="Rediseño · 128")
        eje.set(title=f"{criterios[slug]['radio_m']} m andando", xlabel="Longitud (°E)",
                aspect=1 / np.cos(np.radians(41.9)))
    ejes[0].set_ylabel("Latitud (°N)")
    ejes[-1].legend(frameon=False, loc="upper right")
    guardar_figura(fig, "movilidad", "T99_mapas_128")



def principal():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--medir", action="store_true", help="prepara solo las distancias del catálogo")
    ap.add_argument("--recalcular", action="store_true", help="vuelve a medir las rutas")
    args = ap.parse_args()
    viajes = viajes_mes().reset_index(drop=True)
    cat = candidatos()
    config = cargar_criterios()
    corte = max(config["criterios"][c]["radio_m"] for c in RADIOS)
    m, enlaces = cargar_matriz(viajes, cat, corte, CACHE, args.recalcular)
    n = 2 * len(viajes)
    print(f"Extremos sin enganche: {(~enlaces[:n]).sum()}; candidatos sin enganche: "
          f"{(~enlaces[n:]).sum()} de {len(cat)}.", flush=True)
    if not args.medir:
        ref = cat.index[cat.procedencia.eq("T86")].to_list()
        publicar(viajes, cat, ref, config, m, enlaces, corte, args.recalcular)


if __name__ == "__main__":
    principal()
