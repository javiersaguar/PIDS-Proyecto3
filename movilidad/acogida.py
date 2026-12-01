"""Criterios geométricos y de longitud por pares para solicitudes de viaje.

El acceso a las estaciones se mide en línea recta (por `factor_rodeo` en el criterio relativo)
o, si se da `pie`, con la distancia a pie por las calles de T94 (matriz extremos × estaciones,
primero los orígenes y luego los destinos, inf donde no hay ruta). El tramo en patinete entre
estaciones se mide siempre igual (`red.entre`).
"""

from pathlib import Path

import numpy as np
import yaml

from inventario import Demanda, segundos
from redes import distancias, extremos


def cargar_criterios():
    return yaml.safe_load(Path(__file__).with_name("criterios.yaml").read_text(encoding="utf-8"))


def radio_efectivo(criterio):
    radio = float(criterio["radio_m"])
    return radio if criterio["incluye_limite"] else np.nextafter(radio, 0)


def demanda_radial_pie(viajes, red, radio, pie):
    """Como `Demanda.de_viajes`, con la distancia a pie en lugar de la recta."""
    orden = np.argsort(pie, axis=1, kind="stable")
    dist = np.take_along_axis(pie, orden, axis=1)
    dentro = (dist <= radio).sum(axis=1)
    opc = [orden[i, :k] for i, k in enumerate(dentro)]
    dis = [dist[i, :k] for i, k in enumerate(dentro)]
    n = len(viajes)
    return Demanda(viajes["trip_id"].to_numpy(), segundos(viajes["tsO"]), segundos(viajes["tsD"]),
                   opc[:n], dis[:n], opc[n:], dis[n:])


def demanda(viajes, red, criterio, factor_rodeo, pie=None):
    if pie is not None and pie.shape != (2 * len(viajes), red.n):
        raise ValueError("La matriz a pie no coincide con los viajes y estaciones.")
    if "radio_m" in criterio:
        red.radio = radio_efectivo(criterio)
        if pie is not None:
            return demanda_radial_pie(viajes, red, red.radio, pie)
        return Demanda.de_viajes(viajes, red)
    n = len(viajes)
    if pie is None:
        d = distancias(extremos(viajes), np.column_stack([red.lon, red.lat]))
        acceso_m = d * factor_rodeo
    else:
        d = acceso_m = pie
    orden = np.argsort(acceso_m, axis=1, kind="stable")
    presupuesto = viajes["dis_m"].to_numpy(float) * criterio["multiplicador"]
    opc_o, opc_d, dist_o, dist_d = [], [], [], []
    for i, maximo in enumerate(presupuesto):
        o, de = orden[i], orden[i + n]
        o, de = o[acceso_m[i, o] < maximo], de[acceso_m[i + n, de] < maximo]
        acceso = acceso_m[i, o]
        salida = acceso_m[i + n, de]
        valido = acceso[:, None] + red.entre[np.ix_(o, de)] + salida[None, :] < maximo
        o, de = o[valido.any(axis=1)], de[valido.any(axis=0)]
        opc_o.append(o)
        opc_d.append(de)
        dist_o.append(d[i, o])
        dist_d.append(d[i + n, de])
    factor = 1.0 if pie is not None else factor_rodeo

    def compatibles(i, k_o, destinos):
        k = np.asarray(destinos, dtype=int)
        longitud = (factor * dist_o[i][k_o] + red.entre[opc_o[i][k_o], opc_d[i][k]]
                    + factor * dist_d[i][k])
        return k[longitud < presupuesto[i]].tolist()

    return Demanda(viajes.trip_id.to_numpy(), segundos(viajes.tsO), segundos(viajes.tsD),
                   opc_o, dist_o, opc_d, dist_d, destinos_compatibles=compatibles)
