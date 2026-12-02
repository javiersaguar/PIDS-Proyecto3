"""T101. Cotas y alternativas de red a partir del catálogo de T99."""

import argparse
from math import ceil

import numpy as np
import pandas as pd
from scipy.sparse import csr_array
from scipy.spatial import cKDTree

from acogida import cargar_criterios, radio_efectivo
from red_peatonal import CACHE, RADIOS, candidatos, cargar_matriz, recortar, recuentos, resolver_radial
from redes import extremos, guardar, leer
from ubicacion import CoberturaSeparada, alcance, conflictos, proyectar, viajes_mes

METAS = (84, 90, 95)
CUMPLE = "cumple"
INVIABLE = "inviable demostrada"
SIN_SOLUCION = "búsqueda sin solución"


def umbral_estricto(criterio):
    return {**criterio, "incluye_limite": False}


def mascara_pie(matriz, radio):
    """Conserva las distancias reales menores que el umbral, incluido el acceso de 0 m."""
    m = matriz.tocoo()
    dentro = m.data <= radio
    return csr_array((np.ones(dentro.sum(), np.int32), (m.row[dentro], m.col[dentro])), shape=m.shape)


def cota_catalogo(mascara, n_viajes):
    """Cobertura con todos los candidatos abiertos y sin imponer separación."""
    o, d = (np.diff(mascara.tocsr().indptr) > 0).reshape(2, n_viajes)
    return int(np.count_nonzero(o & d)), int(o.sum() + d.sum())


def estado_meta(cota, meta, encontrada=None):
    if any(c < m for c, m in zip(cota, meta)):
        return INVIABLE
    if encontrada is not None and all(c >= m for c, m in zip(encontrada, meta)):
        return CUMPLE
    return SIN_SOLUCION


def preparar():
    viajes = viajes_mes().reset_index(drop=True)
    cat = candidatos()
    config = cargar_criterios()
    corte = max(config["criterios"][slug]["radio_m"] for slug in RADIOS)
    pie, _ = cargar_matriz(viajes, cat, corte, CACHE)
    return viajes, cat, config, pie


def semilla_barrido(cat):
    """Proyecta el extremo del barrido de T91 sobre el catálogo accesible común."""
    t91 = leer("T91_estaciones_r300")
    puntos = t91.loc[t91.estaciones.eq(t91.estaciones.max()), ["lon", "lat"]].to_numpy()
    _, indices = cKDTree(cat[["x", "y"]].to_numpy()).query(proyectar(puntos))
    return list(dict.fromkeys(indices.tolist()))


def registrar(cat, destinos, nombre, indices, distancia, criterio, clase):
    estaciones = cat.iloc[sorted(indices)].drop(columns=["x", "y"]).rename(columns={"station_id": "estacion_t86"})
    destinos.append(estaciones.assign(red_id=nombre, distancia=distancia, criterio=criterio, clase=clase))


def evaluar():
    viajes, cat, config, pie = preparar()
    puntos, n = extremos(viajes), len(viajes)
    referencia = cat.index[cat.procedencia.eq("T86")].tolist()
    reglas = config["criterios"]
    opciones = config["t99"]
    tope = len(referencia) * opciones["max_factor_tamano"]
    sepa = config["barrido"]["separacion_min_m"]
    min_e = ceil(config["diseno"]["cobertura_extremos_radios_pct"] * 2 * n / 100)
    conf = conflictos(cat, sepa)
    assert not conf[referencia, :][:, referencia].nnz
    semilla = semilla_barrido(cat)
    t95 = leer("T95_red_actual").set_index(["distancia", "criterio"])
    t99 = leer("T99_estaciones")
    por_id = pd.Series(cat.index, index=cat.candidate_id)
    filas, destinos = [], []

    for distancia in ("pie", "recta"):
        for slug in RADIOS:
            print(f"T101 · {distancia} · {slug}", flush=True)
            criterio = reglas[slug]
            radio = radio_efectivo(umbral_estricto(criterio))
            matriz = mascara_pie(pie, radio) if distancia == "pie" else alcance(puntos, cat, radio)
            cota = cota_catalogo(matriz, n)
            modelo = CoberturaSeparada(matriz, n, conf)
            ref_v, ref_e = recuentos(modelo, referencia)
            assert ref_v == t95.at[(distancia, slug), "cubiertas"], (distancia, slug, ref_v)
            clave = f"{distancia}_{slug}"
            registrar(cat, destinos, f"{clave}_referencia", referencia, distancia, slug, "referencia")
            chica, _ = modelo.voraz(n, max_estaciones=config["barrido"]["estaciones_min"])
            registrar(cat, destinos, f"{clave}_reducida", chica, distancia, slug, "reducida")

            conocida = []
            if distancia == "pie" and slug in ("r400", "r500"):
                ids = t99.loc[t99.criterio.eq(slug) & t99.escenario.eq("objetivo"), "candidate_id"]
                conocida = por_id.loc[ids].tolist()
                assert len(conocida) == {"r400": 155, "r500": 102}[slug]
                assert recuentos(modelo, conocida)[0] == 19654
                assert not conf[conocida, :][:, conocida].nnz

            barrido = []
            if distancia == "recta":
                barrido, _ = modelo.voraz(n, modelo.reparar(semilla), max_estaciones=tope)
            for meta in METAS:
                limites = ceil(meta * n / 100), min_e
                estado = estado_meta(cota, limites)
                red_id = v = e = k = None
                if estado != INVIABLE:
                    _, candidata, _ = resolver_radial(modelo, referencia, *limites, opciones)
                    redes = [r for r in (candidata, referencia, barrido, conocida) if r]
                    factibles = [r for r in redes if estado_meta(cota, limites, recuentos(modelo, r)) == CUMPLE]
                    if factibles:
                        red = min((recortar(modelo, r, *limites) for r in factibles),
                                  key=lambda r: (len(r), *(-x for x in recuentos(modelo, r))))
                    else:
                        red = max(redes, key=lambda r: recuentos(modelo, r))
                    v, e = recuentos(modelo, red)
                    k = len(red)
                    estado = estado_meta(cota, limites, (v, e))
                    assert not conf[red, :][:, red].nnz, (clave, meta)
                    assert k <= tope and v <= cota[0] and e <= cota[1]
                    red_id = f"{clave}_{meta}"
                    registrar(cat, destinos, red_id, red, distancia, slug, "meta")
                filas.append({
                    "distancia": distancia, "criterio": slug, "umbral_m": criterio["radio_m"], "meta_viajes_pct": meta,
                    "meta_extremos_pct": config["diseno"]["cobertura_extremos_radios_pct"], "estado": estado,
                    "solicitudes": n, "cota_viajes": cota[0], "cota_extremos": cota[1],
                    "cota_viajes_pct": 100 * cota[0] / n, "cota_extremos_pct": 100 * cota[1] / (2 * n),
                    "red_id": red_id, "estaciones": k, "tope_busqueda": tope if k is not None else None,
                    "cubiertas": v, "pct_cubiertas": 100 * v / n if v is not None else None,
                    "extremos": e, "pct_extremos": 100 * e / (2 * n) if e is not None else None,
                    "cumple_solo_viajes": v >= limites[0] if v is not None else None,
                    "ref_cubiertas": ref_v, "ref_extremos": ref_e,
                })
                print(f"  {meta}%: {estado}, cota {cota[0]}/{n}, encontrada {v} con {k} estaciones", flush=True)

    guardar(pd.DataFrame(filas).convert_dtypes(), "T101_cobertura")
    guardar(pd.concat(destinos, ignore_index=True), "T101_estaciones")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    evaluar()
