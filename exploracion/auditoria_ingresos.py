"""Reconcilia importes de T18 y ensaya la recuperación de alquileres largos.

Ejecutar desde la raíz con PYTHONPATH=".;movilidad;estacion_recarga".
Los importes registrados son nominales. Las salidas por viaje quedan fuera de Git.
"""

import numpy as np
import pandas as pd

from auditoria_limpieza import contextualizar, dictamen, estaciones_referencia
from comun.config import cargar_config, ruta
from comun.limpieza import leer_bruto, limpiar
from inventario import Demanda, Red, simular


def ensayar(viajes, recuperados, red, estaciones, cfg):
    incluidos = viajes.elegible | viajes.index.isin(recuperados.index)
    muestra = viajes.loc[incluidos].reset_index()
    resultado = simular(
        Demanda.de_viajes(muestra, red), red,
        estaciones.stock_inicial.to_numpy(int), estaciones.anclajes.to_numpy(int),
        cfg["movilidad"]["rebalanceo_base_patinetes_dia"],
    ).viajes.set_index("trip_id")
    atendidos = viajes.loc[resultado.index[resultado.resultado.eq("atendido")]]
    base = atendidos.loc[atendidos.elegible]
    altas = atendidos.loc[~atendidos.elegible]
    tarifa = cfg["limpieza"]["tarifa"]
    # Se conserva la ocupación observada y se limita solo el importe simulado.
    cargo_maximo = tarifa["desbloqueo_eur"] + tarifa["minuto_eur"] * cfg["limpieza"]["tt_max_s"] / 60
    metricas = {
        "solicitudes_anadidas": len(recuperados),
        "nominal_anadidos_eur": recuperados.price_eur.sum(),
        "atendidos_total": len(atendidos),
        "atendidos_base": len(base),
        "atendidos_anadidos": len(altas),
        "importe_base_eur": base.price_eur.sum(),
        "importe_anadidos_eur": altas.price_eur.sum(),
        "importe_anadidos_tope_2h_eur": altas.price_eur.clip(upper=cargo_maximo).sum(),
        "horas_ocupacion_anadidos": altas.tt_s.sum() / 3600,
    }
    return metricas, resultado.resultado


def main():
    cfg = cargar_config()
    viajes = contextualizar(limpiar(leer_bruto(ruta("csv_bruto")))[0])
    excluidos = viajes.loc[~viajes.elegible]
    largos = excluidos.loc[excluidos.tt_s.gt(cfg["limpieza"]["tt_max_s"])].copy()
    largos["dictamen_od"] = [dictamen(fila) for fila in largos.itertuples()]
    largos["apoyos"] = largos.anterior_apoya.astype(int) + largos.siguiente_apoya.astype(int)
    multidia = largos.dictamen_od.eq("multidia")
    con_apoyo = ~multidia & largos.apoyos.ge(1)
    largos["uso_economico"] = np.select(
        [largos.dictamen_od.eq("largo_od"), con_apoyo, multidia],
        ["plausible para cobertura y sensibilidad económica", "sensibilidad económica con apoyo",
         "incidencia de cierre de uno o más días"],
        default="importe nominal en revisión",
    )
    estaciones = estaciones_referencia()
    red = Red.de_tabla(estaciones, 300)
    escenarios = [
        ("T10 publicada", largos.iloc[:0], None),
        ("Largos de la sensibilidad OD", largos.loc[largos.dictamen_od.eq("largo_od")], "resultado_15_od"),
        ("Largos con al menos un apoyo", largos.loc[con_apoyo], "resultado_30_con_apoyo"),
        ("Todos los largos de menos de un día", largos.loc[~multidia], "resultado_102_menos_de_un_dia"),
        ("Todos los largos descartados", largos, "resultado_112_descartados"),
    ]
    filas = []
    for nombre, recuperados, columna in escenarios:
        metricas, estados = ensayar(viajes, recuperados, red, estaciones, cfg)
        filas.append({"escenario": nombre, **metricas})
        if columna:
            largos[columna] = estados.reindex(largos.index)
    impacto = pd.DataFrame(filas)
    base = impacto.iloc[0]
    impacto["delta_importe_base_eur"] = impacto.importe_base_eur - base.importe_base_eur
    impacto["delta_nominal_total_eur"] = impacto.delta_importe_base_eur + impacto.importe_anadidos_eur
    impacto["delta_con_tope_2h_eur"] = impacto.delta_importe_base_eur + impacto.importe_anadidos_tope_2h_eur
    impacto["delta_atendidos_total"] = impacto.atendidos_total - base.atendidos_total

    carpeta = ruta("viajes_limpios").parent
    carpeta.mkdir(parents=True, exist_ok=True)
    opciones = {"encoding": "utf-8-sig", "sep": ";", "decimal": ",", "float_format": "%.6f", "lineterminator": "\n"}
    columnas = [
        "uso_economico", "dictamen_od", "motivo", "tt_s", "dis_m", "recta_m", "price_eur", "apoyos",
        "anterior_apoya", "siguiente_apoya", "resultado_15_od", "resultado_30_con_apoyo",
        "resultado_102_menos_de_un_dia", "resultado_112_descartados",
    ]
    largos[columnas].to_csv(carpeta / "T18_largos_revision_importes.csv", **opciones)
    impacto.to_csv(carpeta / "T18_largos_impacto_economico.csv", index=False, **opciones)
    print(f"Todos los registros: {viajes.price_eur.sum():.4f} EUR")
    print(f"Descartados: {len(excluidos)} registros, {excluidos.price_eur.sum():.4f} EUR")
    print(f"Descartados > 2 h: {len(largos)} registros, {largos.price_eur.sum():.4f} EUR")
    print(largos.groupby("uso_economico").price_eur.agg(["size", "sum", "median"]).round(4).to_string())
    print("\n" + impacto.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
