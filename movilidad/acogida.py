"""Criterios geométricos y de longitud por pares para solicitudes de viaje."""

from pathlib import Path

import numpy as np
import yaml

from inventario import Demanda, segundos
from redes import distancias, extremos


def cargar_criterios():
    return yaml.safe_load(Path(__file__).with_name("criterios.yaml").read_text(encoding="utf-8"))


def demanda(viajes, red, criterio, factor_rodeo):
    if "radio_m" in criterio:
        red.radio = float(criterio["radio_m"])
        if not criterio["incluye_limite"]:
            red.radio = np.nextafter(red.radio, 0)
        return Demanda.de_viajes(viajes, red)
    n = len(viajes)
    d = distancias(extremos(viajes), np.column_stack([red.lon, red.lat]))
    orden = np.argsort(d, axis=1, kind="stable")
    presupuesto = viajes["dis_m"].to_numpy(float) * criterio["multiplicador"]
    opc_o, opc_d, dist_o, dist_d = [], [], [], []
    for i, maximo in enumerate(presupuesto):
        o, de = orden[i], orden[i + n]
        o, de = o[d[i, o] * factor_rodeo < maximo], de[d[i + n, de] * factor_rodeo < maximo]
        acceso = d[i, o] * factor_rodeo
        salida = d[i + n, de] * factor_rodeo
        valido = acceso[:, None] + red.entre[np.ix_(o, de)] + salida[None, :] < maximo
        o, de = o[valido.any(axis=1)], de[valido.any(axis=0)]
        opc_o.append(o)
        opc_d.append(de)
        dist_o.append(d[i, o])
        dist_d.append(d[i + n, de])

    def compatibles(i, k_o, destinos):
        k = np.asarray(destinos, dtype=int)
        longitud = (factor_rodeo * dist_o[i][k_o] + red.entre[opc_o[i][k_o], opc_d[i][k]]
                    + factor_rodeo * dist_d[i][k])
        return k[longitud < presupuesto[i]].tolist()

    return Demanda(viajes.trip_id.to_numpy(), segundos(viajes.tsO), segundos(viajes.tsD),
                   opc_o, dist_o, opc_d, dist_d, destinos_compatibles=compatibles)
