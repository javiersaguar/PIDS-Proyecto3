"""Genera memoria/generado/: las cifras y tablas que cita la memoria, leídas de resultados/tablas.

La memoria no escribe ningún número a mano: usa \\cifra{clave} y \\input de las tablas de
este script. Así, después de `python ejecutar_todo.py`, basta con volver a compilar para que
la memoria cuente lo mismo que los notebooks.

Uso: python memoria/generar_cifras.py (lo llama memoria/compilar.py).
"""

from __future__ import annotations

import ast
import math
import re
from calendar import monthrange
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd
import yaml

from comun.config import cargar_config, ruta

RAIZ = Path(__file__).resolve().parent

# Costes publicados para valorar las alternativas (fichas en datos/externos/costes/).
PATINETE_EUR = 736.81     # Compra por patinete compartido, Abt y Krauss (2025), apartado 3.1.1.
SEGURO_EUR_ANIO = 25.0    # Responsabilidad civil por patinete y año, Abt y Krauss (2025).
PIEZAS_EUR_MES = 25.0     # Piezas de mantenimiento por patinete y mes, Abt y Krauss (2025), tabla 4.
VANDALISMO_MES = 0.01     # Vandalismo y robo: 1 % del precio al mes, Abt y Krauss (2025).
SALIDA = RAIZ / "generado"
TABLAS = ruta("tablas")


# --- Formato español: coma decimal y espacio fino de millares ---------------------------

def num(x: float, decimales: int = 0) -> str:
    """Número con coma decimal y espacio fino (\\,) cada tres cifras a partir de 1 000."""
    # Redondeo a la mitad hacia arriba sobre el valor escrito en la tabla (0,745 -> 0,75),
    # igual que se lee en los CSV y en docs/conclusiones_eda.md.
    x = float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP))
    texto = f"{abs(x):,.{decimales}f}".replace(",", " ").replace(".", ",").replace(" ", "\\,")
    return ("\\textminus{}" if x < 0 and float(texto.replace("\\,", "").replace(",", ".")) != 0 else "") + texto


def leer(nombre: str) -> pd.DataFrame:
    return pd.read_csv(TABLAS / nombre)


# Parte de los ingresos de Citi Bike que cubre el patrocinio de Citi (Streetsblog NYC, 26/05/2023).
PATROCINIO_CITI_PCT = 10

NOMBRES_MES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre "
               "diciembre").split()


def indicadores(nombre: str) -> dict[str, float | str]:
    t = leer(nombre)
    salida = {}
    for k, v in zip(t["indicador"], t["valor"]):
        try:
            salida[k] = float(v)
        except ValueError:
            salida[k] = v
    return salida


def fila(t: pd.DataFrame, **filtro) -> pd.Series:
    m = pd.Series(True, index=t.index)
    for k, v in filtro.items():
        m &= t[k] == v
    assert m.sum() == 1, filtro
    return t[m].iloc[0]


# --- Cifras ------------------------------------------------------------------------------

def cifras() -> dict[str, str]:
    c: dict[str, str] = {}
    cfg = cargar_config()
    c["grupo"] = str(cfg["entrega"]["grupo"])
    mov = cfg["movilidad"]
    sens = [num(x) for x in mov["rebalanceo_sensibilidad_patinetes_dia"] if x != mov["rebalanceo_base_patinetes_dia"]]
    c |= {"rebalanceo_base": num(mov["rebalanceo_base_patinetes_dia"]), "rebalanceo_sensibilidad": " y ".join(sens)}

    # T10. Limpieza.
    embudo = leer("exploracion/T10_embudo.csv")
    brutos, elegibles = int(embudo["quedan"].iloc[0]), int(embudo["quedan"].iloc[-1])
    comp = leer("exploracion/T10_comparacion_limpiezas.csv")
    principal = fila(comp, limpieza="principal", periodo="mes")
    perm = fila(comp, limpieza="permisiva", periodo="mes")["viajes_elegibles"]
    c |= {
        "viajes_brutos": num(brutos), "viajes_elegibles": num(elegibles),
        "pct_elegibles": num(100 * elegibles / brutos, 1),
        "excluidos_umbral": num(brutos - elegibles),
        "permisiva_mas_pct": num(100 * (perm / elegibles - 1), 1),
        "concentracion_20pc_res8": num(principal["extremos_en_20pc_celdas_pc"], 1),
        "km_mes": num(principal["km_totales"]),
    }
    paradas = leer("exploracion/T10_viajes_con_paradas.csv").set_index("grupo")
    lentos = paradas.loc["lentos con paradas (rescatados de vel_baja)"]
    largos = paradas.loc["largos con paradas (rescatados de tt_largo)"]
    fuera = paradas.loc["largos y lentos de al menos 1 km (siguen fuera)"]
    resto = paradas.loc["resto de viajes elegibles"]
    lim = cfg["limpieza"]
    c |= {
        "paradas_dis_min_m": num(lim["viaje_con_paradas"]["dis_min_m"]),
        "paradas_tt_max_h": num(lim["viaje_con_paradas"]["tt_max_s"] / 3600, 1),
        "paradas_viajes": num(lentos["viajes"] + largos["viajes"]),
        "paradas_lentos": num(lentos["viajes"]), "paradas_largos": num(largos["viajes"]),
        "paradas_lentos_dis": num(lentos["dis_m_mediana"]), "resto_dis": num(resto["dis_m_mediana"]),
        "paradas_lentos_recta": num(lentos["recta_m_mediana"]),
        "paradas_lentos_tt": num(lentos["tt_min_mediana"]), "resto_tt": num(resto["tt_min_mediana"], 1),
        "paradas_fuera": num(fuera["viajes"]), "paradas_fuera_tt_h": num(fuera["tt_min_mediana"] / 60, 1),
    }

    # Repaso viaje a viaje de los excluidos solo por velocidad baja.
    rl = leer("exploracion/T10_lentos_resumen.csv").set_index("clave")["valor"]
    c |= {
        **{f"lentos_{k}": num(rl[k]) for k in ("grupo_a", "grupo_b", "grupo_c", "grupo_d")},
        "lentos_revisados": num(rl["lentos"]),
        "cortos_plausibles": num(rl["cortos_plausibles"]),
        "cortos_cob": num(rl["cobertura_con_cortos_pct"], 2),
        "lentos_cubiertos": num(rl["rescatados_cubiertos"]),
        "lentos_duracion_min": num(rl["rescatados_duracion_min"]),
        "viajes_ubicacion": num(rl["viajes_ubicacion"]),
        "lentos_cob_antes": num(rl["cobertura_antes_pct"], 2),
        "lentos_cob_despues": num(rl["cobertura_despues_pct"], 2),
    }

    # Cobertura de la red fija sobre todos los excluidos, por regla (exploracion/cobertura_excluidos.py).
    ce = leer("exploracion/T10_cobertura_excluidos.csv").set_index("grupo")
    cr = leer("exploracion/T10_cobertura_excluidos_resumen.csv").set_index("clave")["valor"]
    assert abs(cr["cobertura_elegibles_pct"] - rl["cobertura_antes_pct"]) < 1e-6
    for regla in ("tt_largo", "vel_alta", "tt_corto", "dis_corta", "vel_baja", "excluidos", "elegibles"):
        g, clave = ce.loc[regla], "excl_" + regla.replace("_", "")
        c |= {
            f"{clave}_n": num(g["viajes"]),
            f"{clave}_cub": num(g["cubiertos"]),
            f"{clave}_cub_pct": num(g["pct_cubiertos"], 1),
            f"{clave}_misma": num(g["cubiertos_misma_estacion"]),
            f"{clave}_misma_pct": num(g["pct_misma_estacion_de_cubiertos"], 1),
            f"{clave}_recta": num(g["recta_mediana_m"]),
        }
    c |= {
        "excl_cob_todos": num(cr["cobertura_todos_pct"], 2),
        "excl_distintas": num(cr["excluidos_estaciones_distintas"]),
        "excl_viajes_todos": num(ce.loc["todos", "viajes"]),
    }

    # T11. Recolocaciones.
    t11 = indicadores("exploracion/T11_resumen.csv")
    c |= {
        "patinetes": num(t11["patinetes"]), "encadenamientos": num(t11["encadenamientos"]),
        "salto_mediana_m": num(t11["salto_m_mediana"], 1), "recolocaciones": num(t11["recolocaciones"]),
        "recolocaciones_dia": num(t11["recolocaciones_por_dia_media"], 1),
        "recolocacion_km": num(t11["recolocacion_salto_km_mediana"], 2),
        "parado_recolocado_h": num(t11["recolocacion_parado_h_mediana"], 1),
        "parado_sin_salto_h": num(t11["sin_salto_parado_h_mediana"], 1),
        "recolocaciones_noche_pct": num(t11["recolocaciones_con_noche_pc"], 1),
        "recolocaciones_intradia_pct": num(t11["recolocaciones_intradia_pc"], 1),
        "patinetes_recolocados": num(t11["patinetes_recolocados"]),
    }

    # T12. Patrones temporales.
    t12 = indicadores("exploracion/T12_resumen.csv")
    franjas = leer("exploracion/T12_franjas.csv").set_index("franja")
    c |= {
        "viajes_dia": num(t12["viajes_dia_media"], 1),
        "viajes_dia_semana_1": num(t12["viajes_dia_semana_1"], 1),
        "viajes_dia_semana_2": num(t12["viajes_dia_semana_2"], 1),
        "viajes_dia_semana_3": num(t12["viajes_dia_semana_3"], 1),
        "viajes_dia_semana_4": num(t12["viajes_dia_semana_4"], 1),
        "tendencia_viajes_dia": num(t12["tendencia_viajes_por_dia"], 1),
        "ultima_semana_mas_pct": num(t12["aumento_ultima_semana_pct"], 1),
        "viajes_dia_laborable": num(t12["viajes_dia_laborable"], 1),
        "viajes_dia_finde": num(t12["viajes_dia_fin_de_semana"], 1),
        "punta_manana_lab_pct": num(franjas.loc["punta_manana", "laborable_cuota_pc"], 1),
        "punta_manana_finde_pct": num(franjas.loc["punta_manana", "fin_de_semana_cuota_pc"], 1),
        "punta_tarde_lab_pct": num(franjas.loc["punta_tarde", "laborable_cuota_pc"], 1),
        "punta_tarde_finde_pct": num(franjas.loc["punta_tarde", "fin_de_semana_cuota_pc"], 1),
        "diferencia_perfiles_pct": num(t12["diferencia_perfiles_laborable_finde_pc"], 1),
        "simultaneos_max": num(t12["simultaneos_max"]),
        "patinetes_activos_dia": num(t12["patinetes_activos_dia_media"], 1),
        "patinetes_elegibles": num(t12["patinetes_mes"]),
    }

    # T13. Densidad.
    res = leer("exploracion/T13_resoluciones_h3.csv").set_index("res")
    conc = leer("exploracion/T13_concentracion.csv").set_index("res")
    c |= {
        "arista_res8_m": num(res.loc[8, "arista_media_m"]), "arista_res9_m": num(res.loc[9, "arista_media_m"]),
        "celdas_res8": num(res.loc[8, "celdas_con_demanda"]), "celdas_res9": num(res.loc[9, "celdas_con_demanda"]),
        "celdas_res9_80": num(conc.loc[9, "celdas_80pct"]), "celdas_res9_95": num(conc.loc[9, "celdas_95pct"]),
        "concentracion_20pc_res9": num(conc.loc[9, "pct_extremos_top20pct_celdas"], 1),
    }

    # T14. Saldo.
    t14 = indicadores("exploracion/T14_resumen.csv")
    c |= {
        "celdas_saldo": num(t14["celdas_incluidas"]), "celdas_emisoras": num(t14["celdas_emisoras"]),
        "celdas_receptoras": num(t14["celdas_receptoras"]),
        "celdas_equilibradas": num(t14["celdas_equilibradas"]),
        "rebalanceo_res8": num(t14["cota_rebalanceo_res8_media_patinetes_dia"], 1),
        "rebalanceo_res8_max": num(t14["cota_rebalanceo_res8_max_patinetes_dia"]),
        "rebalanceo_res9": num(t14["cota_rebalanceo_res9_media_patinetes_dia"], 1),
        "rebalanceo_estructural_res8": num(t14["desplazamiento_estructural_res8_patinetes_dia"], 1),
        "operador_spearman": num(t14["operador_spearman_saldo_neto_entregas"], 2),
        "operador_pendiente": num(t14["operador_pendiente_neto_entregas_sobre_saldo"], 2),
        "operador_compensado_pct": num(t14["operador_pct_saldo_compensado"], 1),
    }

    # T15. Recorridos.
    t15 = indicadores("exploracion/T15_resumen.csv")
    dist = leer("exploracion/T15_distribuciones.csv").set_index("variable")
    c |= {
        "rodeo": num(t15["rodeo_mediana"], 3), "circulares_pct": num(t15["pct_viajes_circulares"], 2),
        "velocidad_pie": num(t15["velocidad_pie_ms"], 1),
        "dis_mediana_m": num(dist.loc["dis_m", "p50"]), "tt_mediana_min": num(dist.loc["tt_s", "p50"] / 60, 1),
        "vel_mediana": num(dist.loc["vel_kmh", "p50"], 1),
        # Caso medio: viajes en los que andar a las dos estaciones tarda más que el propio viaje.
        "andar_supera_300_pct": num(leer("exploracion/T15_radios_acceso.csv").set_index("radio_m")
                                    .loc[300, "pct_t_pie_supera_viaje_medio"], 1),
    }

    # T16. Energía de referencia.
    t16 = indicadores("exploracion/T16_resumen.csv")
    t16p = indicadores("exploracion/T16_patinete_resumen.csv")
    c |= {
        "flota_kwh_dia": num(t16["flota_kwh_dia_media"], 1),
        "flota_kwh_dia_max": num(t16["flota_kwh_dia_max"], 1),
        "flota_kwh_dia_ultima_semana": num(t16["flota_kwh_dia_media_ultima_semana"], 1),
        "flota_cargas_dia": num(t16["flota_cargas_dia_media"], 1),
        "celda_kwh_max": num(t16["celda_kwh_dia_max"], 2), "celda_kwh_p50": num(t16["celda_kwh_dia_p50"], 2),
        "energia_sol_pct": num(t16["pct_energia_llega_10_16h"], 1),
        "energia_tarde_pct": num(t16["pct_energia_llega_16_24h"], 1),
        "autonomia_mediana_dias": num(t16p["dias_autonomia_estimada_p50"], 1),
    }

    # T17. Meteorología.
    t17 = indicadores("exploracion/T17_resumen.csv")
    corr = leer("exploracion/T17_correlaciones.csv")
    lluvia = leer("exploracion/T17_lluvia_horaria_resumen.csv").set_index("grupo")
    tend = leer("exploracion/T17_tendencia.csv")
    vd = leer("exploracion/T17_viento_diario.csv")
    vh = leer("exploracion/T17_viento_horario.csv")
    vs = leer("exploracion/T17_viento_horas_secas.csv").set_index("tipo_dia")
    serie = leer("exploracion/T17_serie_diaria.csv").set_index("fecha")
    semanas17 = leer("exploracion/T17_semanas.csv").set_index("semana")
    fds_v = fila(vd, variable="viento_max_kmh", grupo="fin_de_semana")
    viento = lambda tipo, modelo: fila(vh, tipo_dia=tipo, modelo=modelo, efecto="+10 km/h de viento")
    c |= {
        "lluvia_mes_mm": num(t17["lluvia_total_mm"], 1),
        "dias_lluvia": num(t17["dias_con_lluvia_mayor_1mm"]),
        "temp_mes": num(t17["temperatura_media_c"], 1),
        "lluvia_semanas_12_mm": num(semanas17.loc[[1, 2], "lluvia_mm"].sum(), 1),
        "lluvia_semanas_34_mm": num(semanas17.loc[[3, 4], "lluvia_mm"].sum(), 1),
        "semana4_sobre_media_pct": num(semanas17.loc[4, "pct_sobre_media_mes"], 1),
        "rho_lluvia": num(fila(corr, variable="precipitacion_mm", grupo="todos")["spearman_rho"], 2),
        "rho_lluvia_finde": num(fila(corr, variable="precipitacion_mm", grupo="fin_de_semana")["spearman_rho"], 2),
        "cociente_lluvia": num(100 * lluvia.loc["todos", "cociente_agregado"]),
        "cociente_lluvia_lab": num(100 * lluvia.loc["laborable", "cociente_agregado"]),
        "cociente_lluvia_finde": num(100 * lluvia.loc["fin_de_semana", "cociente_agregado"]),
        "viajes_0702": num(serie.loc["2021-02-07", "viajes"]),
        "pct_mediana_0702": num(serie.loc["2021-02-07", "pct_mediana_tipo_dia"], 1),
        "lluvia_0702": num(serie.loc["2021-02-07", "precipitacion_mm"], 1),
        "viajes_1402": num(serie.loc["2021-02-14", "viajes"]),
        "pendiente_mes": num(fila(tend, modelo="tendencia + fin_de_semana")["pendiente_viajes_dia_por_dia"], 1),
        "pendiente_mes_tiempo": num(fila(tend, modelo="tendencia + fin_de_semana + lluvia + temperatura")
                                    ["pendiente_viajes_dia_por_dia"], 1),
        "viento_max_mes": num(t17["viento_max_medio_kmh"], 1),
        "rho_viento_finde": num(fds_v["rho_viajes"], 2), "rho_viento_lluvia_finde": num(fds_v["rho_con_lluvia"], 2),
        "rho_viento_parcial_finde": num(fds_v["rho_parcial_sin_lluvia"], 2),
        "rho_lluvia_parcial_finde": num(fds_v["rho_lluvia_parcial_sin_viento"], 2),
        "viento_finde_pct": num(-viento("fin_de_semana", "entre_dias")["pct"]),
        "viento_finde_inf": num(viento("fin_de_semana", "entre_dias")["pct_inf"]),
        "viento_finde_sup": num(viento("fin_de_semana", "entre_dias")["pct_sup"]),
        "viento_lab_pct": num(-viento("laborable", "entre_dias")["pct"]),
        "viento_secas_finde": num(100 * vs.loc["fin_de_semana", "cociente"]),
    }

    # T20. Matriz OD.
    t20 = indicadores("movilidad/T20_resumen.csv")
    c |= {
        "od_pares": num(t20["pares_con_viajes"]), "od_intrazonales_pct": num(t20["pct_viajes_intrazonales"], 1),
        "od_top20_pct": num(t20["pct_viajes_top20_pares"], 1), "od_top30_pct": num(t20["pct_viajes_entre_top30_celdas"], 1),
        "od_asimetria": num(t20["cociente_asimetria_observada_esperada"], 2),
    }

    # T21–T23. Divisiones administrativas, cortes temporales y líneas de deseo.
    t21 = leer("movilidad/T21_resumen.csv")
    municipio = fila(t21, nivel="municipio", periodo="mes")
    zona = fila(t21, nivel="zona_urbanistica", periodo="mes")
    t22 = leer("movilidad/T22_segmentos.csv")
    t23 = leer("movilidad/T23_indicadores.csv")
    flujo = fila(t23, nivel="h3", periodo="mes", tipo_dia="todos", franja="todas")
    c |= {
        "od_adm_asignados": num(municipio["asignados"]),
        "od_adm_sin_zona": num(municipio["sin_asignar"]),
        "od_municipio_intra_pct": num(municipio["pct_intrazonales"], 1),
        "od_urbanistica_intra_pct": num(zona["pct_intrazonales"], 1),
        "od_h3_intra_muestra_adm_pct": num(municipio["pct_intrazonales_h3"], 1),
        "od_matrices_temporales": num(t23["tipo_dia"].ne("todos").sum()),
        "od_manana_lab_dia": num(fila(t22, periodo="mes", tipo_dia="laborable",
                                    franja="punta_manana")["viajes_dia"], 1),
        "od_manana_fds_dia": num(fila(t22, periodo="mes", tipo_dia="fin_de_semana",
                                    franja="punta_manana")["viajes_dia"], 1),
        "od_interzonales": num(flujo["interzonales"]),
        "od_top10_inter_pct": num(flujo["pct_top10_interzonales"], 1),
        "od_asimetria_obs_pct": num(100 * flujo["asimetria"], 1),
        "od_asimetria_azar_pct": num(100 * flujo["asimetria_azar"], 1),
    }

    t18 = fila(leer("exploracion/T18_resumen.csv"), periodo="mes")
    tarifa = cfg["limpieza"]["tarifa"]
    t24 = leer("movilidad/T24_resumen.csv").iloc[0]
    t25 = leer("movilidad/T25_barrido.csv")
    ref25 = leer("movilidad/T25_resumen.csv")
    medoids = fila(ref25, radio_m=300, metodo="kmedoids")
    means = fila(ref25, radio_m=300, metodo="kmeans")
    barrido300 = t25[t25["radio_m"].eq(300)]
    k_max = barrido300["k"].max()
    c |= {
        "tarifa_desbloqueo": num(tarifa["desbloqueo_eur"]),
        "tarifa_minuto": num(tarifa["minuto_eur"], 2),
        "tarifa_discrepancias": num(t18["precios_fuera_tolerancia"]),
        "tarifa_importe_elegible": num(t18["importe_elegible_eur"], 2),
        "tarifa_importe_excluido_pct": num(t18["pct_importe_excluido"], 1),
        "tarifa_importe_largos": num(t18["importe_viajes_largos_eur"], 2),
        "candidatos_n": num(t24["candidatos"]),
        "candidatos_desplazados": num(t24["desplazados"]),
        "candidatos_avisos": num(t24["candidatos_con_avisos"]),
        "redes_base_n": num(t25["network_id"].nunique()),
        "redes_base_eval_n": num(len(t25)),
        "redes_base_k_ref": num(medoids["k_referencia"]),
        "redes_base_medoids_ref_pct": num(medoids["pct_viajes_cubiertos_ref"], 1),
        "redes_base_means_ref_pct": num(means["pct_viajes_cubiertos_ref"], 1),
        "redes_base_k_max_300": num(k_max),
        "redes_base_mejor_max_pct": num(barrido300.loc[barrido300["k"].eq(k_max), "pct_viajes_cubiertos"].max(), 1),
    }

    finalistas = leer("movilidad/T28_finalistas.csv")
    red = fila(finalistas, rol="recomendada")
    alternativa = fila(finalistas, rol="menos_estaciones")
    radio_menor = fila(finalistas, rol="radio_menor")
    principal = {"network_id": red["network_id"], "periodo": "mes"}
    cota = fila(leer("movilidad/T26_certificados.csv"), radio_m=red["radio_m"])
    t27 = leer("movilidad/T27_resultados.csv")
    presupuesto = {"radio_m": cota["radio_m"], "k": cota["k_factible"]}
    mclp = fila(t27, **presupuesto, metodo="mclp")
    voraz = fila(t27, **presupuesto, metodo="voraz")
    cota_mclp = fila(leer("movilidad/T27_certificados.csv"), network_id=mclp["network_id"])
    c |= {
        "red_estaciones": num(red["k"]),
        "red_radio": num(red["radio_m"]),
        "red_separacion": num(red["separacion_m"]),
        "red_pct": num(red["pct_viajes_cubiertos"], 2),
        "red_extremos_pct": num(red["pct_extremos_cubiertos"], 1),
        "red_p90": num(red["d_p90_m"], 1),
        "red_solape_pct": num(red["pct_area_solapada"], 1),
        "red_vecino_min": num(red["vecino_min_m"]),
        "red_alternativa_k": num(alternativa["k"]),
        "red_alternativa_radio": num(alternativa["radio_m"]),
        "red_alternativa_pct": num(alternativa["pct_viajes_cubiertos"], 2),
        "red_radio_menor": num(radio_menor["radio_m"]),
        "red_radio_menor_k": num(radio_menor["k"]),
        "red_radio_menor_sep": num(radio_menor["separacion_m"]),
        "red_alternativa_sep": num(alternativa["separacion_m"]),
        # Radio de la alternativa pasado a distancia por la calle con el rodeo mediano de T15.
        "red_alternativa_pie_m": num(alternativa["radio_m"] * t15["rodeo_mediana"]),
        "red_lscp_cota": num(cota["cota_inferior"]),
        "red_lscp_factible": num(cota["k_factible"]),
        "red_lscp_margen": num(cota["viajes_margen"]),
        "red_mclp_ganancia": num(mclp["viajes_cubiertos"] - voraz["viajes_cubiertos"]),
        "red_mclp_brecha": num(cota_mclp["brecha_viajes"]),
    }

    # Estudio de ubicación con separación mínima (movilidad/ubicacion.py).
    exacto = leer("movilidad/T28_ubicacion_exacto.csv").set_index("network_id")
    base_id = red["network_id"].removesuffix("_final")
    milp = exacto.loc[base_id]
    # Prueba del mínimo (movilidad/minimo_estaciones.py): en la vecindad, k <= 127 es infactible;
    # en el catálogo completo se agota el tiempo sin solución ni prueba.
    minimo = leer("movilidad/T112_minimo_estaciones.csv").set_index("caso")
    k_descartado = int(minimo.at["vec150", "metodo"].split("≤")[1])
    assert k_descartado == int(red["k"]) - 1 == int(milp["k_vecindad"]) - 1
    assert int(minimo.at["vec150", "candidatos"]) == int(milp["candidatos_vecindad"])
    assert "Infeasible" in minimo.at["vec150", "mensaje"]
    assert "Time limit" in minimo.at["completo", "mensaje"]
    c |= {"ubic_k_descartado": num(k_descartado),
          "ubic_minimo_h": num(minimo.at["completo", "segundos"] / 3600, 1)}
    resolucion =leer("movilidad/T28_ubicacion_resolucion.csv")
    t24_libre = fila(resolucion, candidatos=615, separacion_m=0)
    t24_sep = fila(resolucion, candidatos=615, separacion_m=int(red["separacion_m"]))
    exacta = leer("movilidad/T28_ubicacion_exacta.csv").set_index("network_id")
    afinado, afinado_viajes = exacta.loc[f"{base_id}_exacta"], exacta.loc[f"{base_id}_exacta_viajes"]
    decision = leer("movilidad/T28_ubicacion_decision.csv").set_index("network_id")
    elegida, anterior = decision.loc[red["network_id"]], decision.loc["lscp_r300_k159"]
    no_cub = leer("movilidad/T28_ubicacion_no_cubiertos_resumen.csv").set_index("tipo")
    poco = no_cub[no_cub["motivo"].str.startswith("la estación")]
    nocub_viajes = leer("movilidad/T28_ubicacion_no_cubiertos.csv")
    assert (~nocub_viajes["motivo"].str.startswith("necesita")).sum() == poco["viajes"].sum()
    final = leer("movilidad/T28_ubicacion_final.csv").set_index("network_id")
    objetivo = leer("movilidad/T28_ubicacion_objetivo.csv")
    coste = leer("movilidad/T28_ubicacion_coste_rechazos.csv").set_index("patinetes_extra")
    c |= {
        "ubic_candidatos_h11": num(milp["candidatos"]),
        "ubic_cota": num(milp["cota_inferior"]),
        "ubic_vecindad_m": num(150),
        "ubic_candidatos_vecindad": num(milp["candidatos_vecindad"]),
        "ubic_t24_k": num(t24_libre["k"]),
        "ubic_t24_cota": num(t24_libre["cota_inferior"]),
        "ubic_t24_solape_pct": num(t24_libre["pct_area_solapada"], 1),
        "ubic_t24_redundantes_pct": num(t24_libre["pct_extremos_redundantes"], 1),
        "ubic_t24_sep_pct": num(t24_sep["pct_viajes_cubiertos"], 1),
        "ubic_redundantes_pct": num(final.loc[red["network_id"], "pct_extremos_redundantes"], 1),
        "ubic_vecino_mediana": num(final.loc[red["network_id"], "vecino_mediana_m"]),
        "ubic_k_completo": num(milp["k_modelo_completo"]),
        "ubic_movidas": num(afinado["estaciones_movidas"]),
        "ubic_movidas_viajes": num(afinado_viajes["estaciones_movidas"]),
        "ubic_dmed_antes": num(afinado["d_mediana_antes_m"], 1),
        "ubic_dmed_despues": num(afinado["d_mediana_despues_m"], 1),
        "ubic_dmed_viajes": num(afinado_viajes["d_mediana_despues_m"], 1),
        "ubic_anterior_k": num(anterior["estaciones"]),
        "ubic_anterior_solape_pct": num(anterior["pct_area_solapada"], 1),
        "ubic_anterior_pie_pct": num(anterior["pct_a_pie_400"], 1),
        "ubic_pie_pct": num(elegida["pct_a_pie_400"], 1),
        "ubic_topsis": num(elegida["topsis_pesos_iguales"], 2),
        "ubic_topsis_primera": num(elegida["pct_veces_primera"], 1),
        "ubic_topsis_r300": num(elegida["topsis_pesos_iguales_r300"], 2),
        "ubic_topsis_r300_primera": num(elegida["pct_veces_primera_r300"], 1),
        "ubic_nocub_destino": num(poco.loc["falta el destino", "viajes"]),
        "ubic_nocub_origen": num(poco.loc["falta el origen", "viajes"]),
        "ubic_nocub_ambos": num(poco.loc["faltan los dos extremos", "viajes"]),
        "ubic_nocub_dos": num(no_cub.loc[no_cub["motivo"].str.startswith("necesita"), "viajes"].sum()),
        "ubic_nocub_total": num(no_cub["viajes"].sum()),
        "ubic_nocub_una": num(poco["viajes"].sum()),
        # Con la separación mínima, parte de esos viajes ya no tiene ningún sitio válido.
        "ubic_nocub_una_sep": num(nocub_viajes["motivo"].str.startswith("necesita").eq(False)
                                  .mul(nocub_viajes["ganancia_mejor_permitida"].gt(0)).sum()),
        "ubic_pie_r250": num(decision.loc[radio_menor["network_id"], "pct_a_pie_400"], 1),
        "ubic_pie_r350": num(decision.loc[alternativa["network_id"], "pct_a_pie_400"], 1),
        "ubic_topsis_r350_primera": num(decision.loc[alternativa["network_id"], "pct_veces_primera"], 1),
        "ubic_fusion_k": num(decision.loc["fusion_relleno_r300_u375_final", "estaciones"]),
        "ubic_fusion_pie_pct": num(decision.loc["fusion_relleno_r300_u375_final", "pct_a_pie_400"], 1),
        "ubic_patinetes": num(elegida["patinetes"]),
        "ubic_anclajes": num(elegida["anclajes"]),
        "ubic_extra100": num(coste.loc[100, "atendidos"] - coste.loc[0, "atendidos"]),
        "ubic_extra10": num(coste.loc[10, "atendidos"] - coste.loc[0, "atendidos"]),
    }
    # Ajuste de cada estación a un sitio accesible (movilidad/accesibilidad.py).
    acc = leer("movilidad/T28_ubicacion_accesible.csv")
    acc_res = leer("movilidad/T28_ubicacion_accesible_resumen.csv").set_index("momento")
    junto = acc[acc["motivo"].eq("hacia la parada")]
    c |= {
        "acc_junto": num(len(junto)),
        "acc_junto_mediana": num(junto["parada_objetivo_despues_m"].median()),
        "acc_junto_50": num((junto["parada_objetivo_despues_m"] <= 50).sum()),
        "acc_junto_metro": num(junto["parada_objetivo_modo"].isin(["metro", "tren"]).sum()),
        "acc_junto_tranvia": num(junto["parada_objetivo_modo"].eq("tranvía").sum()),
        "acc_junto_bus": num(junto["parada_objetivo_modo"].eq("autobús").sum()),
        "acc_publico": num(acc["motivo"].eq("a espacio público").sum()),
        "acc_quietas": num(acc["motivo"].str.startswith("sin punto").sum()),
        "acc_peatonal": num(acc["tipo_lugar"].eq("peatonal").sum()),
        "acc_desplaz_mediana": num(acc["desplazamiento_m"].median()),
        "acc_desplaz_max": num(acc["desplazamiento_m"].max()),
        "acc_parada_antes": num(acc_res.loc["antes", "parada_mediana_m"]),
        "acc_parada_despues": num(acc_res.loc["despues", "parada_mediana_m"]),
        "acc_50_antes": num(acc_res.loc["antes", "estaciones_parada_50m"]),
        "acc_50_despues": num(acc_res.loc["despues", "estaciones_parada_50m"]),
        "acc_cub_antes": num(acc_res.loc["antes", "pct_viajes_cubiertos"], 2),
        "acc_cub_despues": num(acc_res.loc["despues", "pct_viajes_cubiertos"], 2),
    }
    # Revisión de cada sitio entre los edificios de OpenStreetMap (movilidad/edificios_web.py).
    calle = leer("movilidad/T28_ubicacion_edificios.csv")
    dentro = calle[calle["dentro_edificio"]]
    assert dentro["edificio_tipo"].eq("roof").sum() == 1 and set(dentro["edificio_tipo"]) <= {"roof", "apartments"}, \
        "El texto describe una estación bajo una marquesina y el resto en bloques de viviendas"
    c |= {
        "calle_dentro_antes": num(calle["dentro_edificio_antes"].sum()),
        "calle_dentro": num(len(dentro)),
    }
    # Sitio de instalación de las que caen en un bloque de viviendas (movilidad/sitio_viviendas.py).
    sitios = leer("movilidad/T122_sitios.csv").set_index("estacion")
    efecto = leer("movilidad/T122_efecto.csv").set_index("caso")
    viviendas = dentro.loc[dentro["edificio_tipo"].eq("apartments"), "estacion"]
    assert sorted(sitios.index) == sorted(viviendas) == ["E031", "E102"], "El texto nombra E031 y E102"
    diseno, movidas = efecto.loc["diseno"], efecto.loc["sitios"]
    assert int(diseno["n_atendido"]) == int(leer("movilidad/T34_curva_flota.csv").query(
        "flota == @diseno.flota and rebalanceo_max == @mov['rebalanceo_base_patinetes_dia']")["n_atendido"].iloc[0])
    assert movidas["pct_atendidos_cubiertos"] >= 95, "El texto dice que con los sitios se sigue cumpliendo"
    emp_v = yaml.safe_load((RAIZ.parent / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))["emplazamiento"]
    c |= {
        "viv_e031_m": num(sitios.at["E031", "desplazamiento_m"], 1),
        "viv_e102_m": num(sitios.at["E102", "desplazamiento_m"], 1),
        "viv_fachada_min": num(emp_v["fondo_marquesina_m"] + 1.8, 1),
        "viv_cubiertos_menos": num(diseno["cubiertos"] - movidas["cubiertos"]),
        "viv_atendidos": num(movidas["n_atendido"]),
        "viv_atendidos_menos": num(diseno["n_atendido"] - movidas["n_atendido"]),
        "viv_pct": num(movidas["pct_atendidos_cubiertos"], 2),
    }
    dia_gtfs = str(acc["dia_gtfs"].iloc[0])
    assert dia_gtfs[4:6] == "12", "El texto de la memoria da el día de referencia del GTFS en diciembre"
    c["acc_dia_gtfs"] = f"{int(dia_gtfs[6:])} de diciembre de {dia_gtfs[:4]}"
    # El objetivo y la norma se fijan en movilidad/redes.py; se leen de ahí sin importar el módulo.
    constantes = dict(re.findall(r"^(OBJETIVO_PCT|EXTREMOS_NORMA_PCT) = (\d+)", (RAIZ.parent / "movilidad/redes.py")
                                 .read_text(encoding="utf-8"), flags=re.M))
    OBJETIVO_PCT, EXTREMOS_NORMA_PCT = int(constantes["OBJETIVO_PCT"]), int(constantes["EXTREMOS_NORMA_PCT"])
    obj = objetivo.set_index("objetivo_pct")
    assert obj.loc[OBJETIVO_PCT, "cumple_norma"] and not obj.loc[OBJETIVO_PCT - 1, "cumple_norma"]
    c |= {"objetivo_pct": num(OBJETIVO_PCT), "norma_extremos_pct": num(EXTREMOS_NORMA_PCT),
          "objetivo_extremos_pct": num(obj.loc[OBJETIVO_PCT, "pct_extremos_cubiertos"], 1),
          "objetivo_anterior_pct": num(OBJETIVO_PCT - 1),
          "objetivo_anterior_extremos_pct": num(obj.loc[OBJETIVO_PCT - 1, "pct_extremos_cubiertos"], 1)}
    for _, o in objetivo.iterrows():
        p = int(o["objetivo_pct"])
        c |= {f"obj_{p}_k": num(o["k"]), f"obj_{p}_cota": num(o["cota_inferior"]),
              f"obj_{p}_extremos": num(o["pct_extremos_cubiertos"], 1)}

    # T29. Acceso por calles en Tíber y Termini.
    t29 = leer("movilidad/T29_cobertura_peatonal.csv")
    t29_radios = leer("movilidad/T29_sensibilidad_radio.csv")
    radio_max = t29_radios["radio_m"].max()
    pie = fila(t29, **principal, sector="ambos")
    c |= {
        "red_pie_comparables": num(pie["viajes_comparables"]),
        "red_pie_linea_pct": num(pie["pct_linea"], 1),
        "red_pie_pct": num(pie["pct_a_pie"], 1),
        "red_pie_delta": num(pie["delta_pp"], 1),
        "red_pierde_o": num(pie["pierde_origen"]),
        "red_pierde_d": num(pie["pierde_destino"]),
        "red_pierde_ambos": num(pie["pierde_ambos"]),
        "red_ruta_p90": num(pie["p90_a_pie_m"]),
        "red_pie_umbral_max": num(radio_max),
        "red_pie_sensibilidad_pct": num(fila(t29_radios, **principal, sector="ambos", radio_m=radio_max)["pct_a_pie"], 1),
    }

    # T30. Variación de la cobertura por días, semanas y franjas.
    var = fila(leer("movilidad/T30_variacion.csv"), network_id=red["network_id"])
    semanas30 = var[[f"pct_semana_{s}" for s in range(1, 5)]].astype(float)
    franja = str(var["franja_min"]).split(" · ")
    c |= {
        "red_dia_min_pct": num(var["pct_dia_min"], 1),
        "red_dia_min": pd.Timestamp(var["fecha_min"]).strftime("%d/%m"),
        "red_dia_max_pct": num(var["pct_dia_max"], 1),
        "red_dia_max": pd.Timestamp(var["fecha_max"]).strftime("%d/%m"),
        "red_dias_bajo": num(var["dias_bajo_objetivo"]),
        "red_correlacion": num(var["correlacion_viajes_cobertura"], 2),
        "red_semana_min_pct": num(semanas30.min(), 1),
        "red_semana_min": num(int(semanas30.idxmin().rsplit("_", 1)[1])),
        "red_semana_max_pct": num(semanas30.max(), 1),
        "red_semana_max": num(int(semanas30.idxmax().rsplit("_", 1)[1])),
        "red_franja_min_pct": num(var["pct_franja_min"], 1),
        "red_franja_min": {"madrugada": "la madrugada", "punta_manana": "la punta de mañana", "mediodia": "el mediodía",
                           "punta_tarde": "la punta de tarde", "noche": "la noche"}.get(franja[1], franja[1].replace("_", " "))
                          + (" de los laborables" if franja[0] == "laborable" else " del fin de semana"),
    }

    # Comprobaciones de robustez (T11, T12, T13, T16, T17, T20 y T30).
    enc = leer("exploracion/T11_encadenados.csv").set_index("pausa_max_s")
    enc_p, enc_ref = enc.loc[300], enc.iloc[-1]
    conc = leer("exploracion/T11_concentracion_res9.csv").set_index("serie")
    noche = leer("exploracion/T12_noche.csv").set_index("hora")["viajes_mes"]
    oferta = leer("exploracion/T13_oferta_celdas.csv").head(30)
    fisico = leer("exploracion/T16_modelo_fisico.csv")
    central = fila(fisico, rodadura=0.015, area_cd_m2=0.55)
    desfase = leer("exploracion/T17_desfase_lluvia.csv").set_index("desfase_h")
    estab = leer("movilidad/T20_estabilidad_pares.csv").set_index("comparacion")
    semanas = estab[estab.index.str.startswith("semana")]
    # Semanas consecutivas: «semana 1–7 frente a 8–14» (el segundo tramo empieza al día siguiente).
    seguidas = semanas[[int(s.split("frente a ")[1].split("–")[0]) - int(s.split("–")[1].split(" ")[0]) == 1
                        for s in semanas.index]]
    rob = leer("movilidad/T30_robustez_encadenados.csv")
    entregas = leer("movilidad/T30_entregas_operador.csv").set_index("puntos")["pct_a_menos_del_radio"]
    c |= {
        "consumo_wh_km": num(cfg["patinete"]["consumo_wh_km"], 1),
        "enc_pares": num(enc_p["pares"]),
        "enc_pct": num(enc_p["pct_viajes_elegibles"], 2),
        "enc_sigue": num(enc_p["pct_sigue"], 1),
        "enc_vuelve": num(enc_p["pct_vuelve"], 1),
        "enc_ref_sigue": num(enc_ref["pct_sigue"], 1),
        "enc_ref_vuelve": num(enc_ref["pct_vuelve"], 1),
        "enc_cob": num(fila(rob, periodo="mes", version="encadenados unidos")["pct_viajes_cubiertos"], 2),
        "entregas_top20": num(conc.loc["entregas", "pct_top20_celdas"], 1),
        "recogidas_top20": num(conc.loc["recogidas", "pct_top20_celdas"], 1),
        "entregas_red_pct": num(entregas["entregas del operador"], 1),
        "origenes_red_pct": num(entregas["orígenes de los viajes"], 1),
        "noche_pct": num(100 * noche[(noche.index >= 22) | (noche.index < 5)].sum() / noche.sum(), 1),
        "caida_22_pct": num(100 * (1 - noche[22] / noche[21]), 0),
        "caida_21_pct": num(100 * (1 - noche[21] / noche[20]), 0),
        "oferta_vacia_mediana": num(oferta["pct_tiempo_vacia"].median(), 1),
        "oferta_vacia_max": num(oferta["pct_tiempo_vacia"].max(), 1),
        "fisico_central": num(central["wh_km_velocidad_media"], 1),
        "fisico_crucero": num(central["wh_km_crucero"], 1),
        "fisico_max": num(fisico[["wh_km_velocidad_media", "wh_km_crucero"]].max().max(), 1),
        "desfase_0": num(desfase.loc[0, "deficit_pc"], 1),
        "desfase_mas1": num(desfase.loc[1, "deficit_pc"], 1),
        "pares_tvd_min": num(seguidas["tvd_pc"].min(), 1), "pares_tvd_max": num(seguidas["tvd_pc"].max(), 1),
        "pares_azar_min": num(seguidas["tvd_azar_pc"].min(), 1),
        "pares_azar_max": num(seguidas["tvd_azar_pc"].max(), 1),
        "pares_semanas_min": num(seguidas["exceso_pp"].min(), 1),
        "pares_semanas_max": num(seguidas["exceso_pp"].max(), 1),
        "pares_lejanas_max": num(semanas["exceso_pp"].max(), 1),
    }
    # Inventario (T32).
    inv = indicadores("movilidad/T32_resumen.csv")
    dim = leer("movilidad/T32_dimensionado.csv")
    base_reb = int(cfg["movilidad"]["rebalanceo_base_patinetes_dia"])
    reb_max = int(dim["rebalanceo_max"].max())
    base = dim[dim["rebalanceo_max"].eq(base_reb)].reset_index(drop=True)
    q = float(inv["cuantil"])
    i_q = int(base.index[base["cuantil"].eq(q)][0])
    p100 = fila(base, cuantil=1.0)
    est = leer("movilidad/T32_estaciones.csv")
    noches = leer("movilidad/T32_noches.csv")
    ref = leer("movilidad/T32_referencia.csv")
    sem32 = leer("movilidad/T32_semanas.csv")
    sem32 = sem32[sem32["rebalanceo_max"].eq(base_reb)].set_index("semana")["pct_atendidos_cubiertos"]
    c |= {
        "inv_objetivo": num(95),
        "inv_cuantil": f"P{round(100 * q)}",
        "inv_flota": num(float(inv["flota"])),
        "inv_anclajes": num(float(inv["anclajes"])),
        "inv_anclajes_min": num(est["anclajes"].min()),
        "inv_anclajes_max": num(est["anclajes"].max()),
        "inv_anclajes_mediana": num(est["anclajes"].median()),
        "inv_pct": num(float(inv["pct_atendidos_cubiertos"]), 1),
        "inv_pct_anterior": num(base.loc[i_q - 1, "pct_atendidos_cubiertos"], 1),
        "inv_q": num(q, 2 if round(100 * q) % 10 else 1),
        "inv_q_anterior": num(base.loc[i_q - 1, "cuantil"], 2),
        # El barrido no prueba todos los cuantiles: la memoria dice cuántos y desde cuál.
        "inv_niveles": num(base["cuantil"].nunique()),
        "inv_q_primero": num(base["cuantil"].min(), 1),
        "inv_p100_anclajes": num(float(p100["anclajes"])),
        "inv_p100_flota": num(float(p100["flota"])),
        "inv_p100_pct": num(float(p100["pct_atendidos_cubiertos"]), 1),
        "inv_p100_anclajes_mas_pct": num(100 * (float(p100["anclajes"]) / float(base.loc[i_q, "anclajes"]) - 1)),
        "inv_p100_viajes_mas": num(float(p100["n_atendido"]) - float(base.loc[i_q, "n_atendido"])),
        "inv_mes_flota": num(ref["stock_mes"].sum()),
        "inv_mes_anclajes": num(ref["anclajes_mes"].sum()),
        "inv_sin_reb_max_pct": num(fila(dim, rebalanceo_max=0, cuantil=1.0)["pct_atendidos_cubiertos"], 1),
        "inv_reb_max": num(reb_max),
        "inv_reb_max_pct": num(fila(dim, rebalanceo_max=reb_max, cuantil=q)["pct_atendidos_cubiertos"], 1),
        "inv_sin_patinete": num(float(inv["n_sin_patinete"])),
        "inv_sin_anclaje": num(float(inv["n_sin_anclaje"])),
        "inv_desvios": num(float(inv["viajes_con_desvio"])),
        "inv_desvio_m": num(float(inv["desvio_medio_m"])),
        "inv_sin_desvio_pct": num(float(inv["pct_atendidos_sin_desvio"]), 1),
        "inv_noches_agotadas": num(int(noches["patinetes_movidos"].eq(base_reb).sum())),
        "inv_noches": num(len(noches)),
        "inv_vpd": num(float(inv["viajes_por_patinete_dia"]), 2),
        "inv_peor_semana": num(sem32.idxmin()),
        "inv_peor_semana_pct": num(sem32.min(), 1),
        "inv_mejor_semana": num(sem32.idxmax()),
        "inv_mejor_semana_pct": num(sem32.max(), 1),
        "inv_flota_diseno": num(base.loc[i_q, "flota"]),
        "inv_pct_diseno": num(base.loc[i_q, "pct_atendidos_cubiertos"], 1),
    }
    # Asignación y matriz estación → estación (T31).
    conc = leer("movilidad/T31_conciliacion.csv").set_index("resultado")
    acceso = leer("movilidad/T31_acceso.csv")
    org = fila(acceso, extremo="origen", medida="linea_recta")
    dst = fila(acceso, extremo="destino", medida="linea_recta")
    org_pie = fila(acceso, extremo="origen", medida="a_pie_estimada")
    ind31 = leer("movilidad/T31_indicadores.csv").set_index("indicador")
    est31 = leer("movilidad/T31_estaciones.csv")
    rech = est31["rechazos_sin_patinete"] + est31["rechazos_sin_anclaje"]
    # El desglose de los no cubiertos (T28) es de la red antes del ajuste a espacios accesibles.
    acc_antes = leer("movilidad/T28_ubicacion_accesible_resumen.csv").set_index("momento").loc["antes"]
    no_cub_total = int(leer("movilidad/T28_ubicacion_no_cubiertos_resumen.csv")["viajes"].sum())
    assert no_cub_total == round(int(conc["viajes"].sum()) * (1 - acc_antes.pct_viajes_cubiertos / 100))
    c |= {
        "asig_sin_cobertura": num(conc.loc["sin_cobertura", "viajes"]),
        "asig_no_atendidas": num(conc.loc[conc.index != "atendido", "viajes"].sum()),
        "asig_sin_patinete": num(conc.loc["sin_patinete", "viajes"]),
        "asig_sin_anclaje": num(conc.loc["sin_anclaje", "viajes"]),
    }
    c |= {
        "asig_atendidos": num(conc.loc["atendido", "viajes"]),
        "asig_pct_total": num(conc.loc["atendido", "pct_solicitudes"], 1),
        "asig_acceso_o": num(org["media_m"]),
        "asig_acceso_d": num(dst["media_m"]),
        "asig_acceso_p90": num(max(org["p90_m"], dst["p90_m"])),
        "asig_acceso_pie": num(org_pie["media_m"]),
        "asig_pares": num(ind31.loc["pares_con_viajes", "atendidos"]),
        "asig_pares_pct": num(ind31.loc["pct_pares_posibles", "atendidos"], 1),
        "asig_circular_pct": num(ind31.loc["pct_mismo_origen_destino", "atendidos"], 1),
        "asig_top10_pct": num(ind31.loc["pct_top10_pares", "atendidos"], 1),
        "asig_asimetria": num(ind31.loc["asimetria_pct", "atendidos"], 1),
        "asig_asimetria_azar": num(ind31.loc["asimetria_aleatoria_pct", "atendidos"], 1),
        "asig_spearman": num(est31["saldo_punta_manana"].corr(est31["saldo_punta_tarde"], method="spearman"), 2),
        "asig_rechazos": num(rech.sum()),
        "asig_rechazos_top10": num(100 * rech.nlargest(10).sum() / rech.sum(), 1),
    }
    # Curva de flota (T34).
    curva = leer("movilidad/T34_curva_flota.csv")
    cb = curva[curva["rebalanceo_max"].eq(base_reb)].reset_index(drop=True)
    flota_min = int(cb.loc[cb["pct_atendidos_cubiertos"].ge(95), "flota"].min())
    mejor = cb.loc[cb["pct_atendidos_cubiertos"].idxmax()]
    sin_reb = curva[curva["rebalanceo_max"].eq(0)]
    comp = leer("movilidad/T34_comparacion.csv")
    sem34 = comp[comp["periodo"].str.startswith("semana") & comp["flota"].eq(flota_min)]
    peor34 = sem34.loc[sem34["pct_atendidos_cubiertos"].idxmin()]
    assert flota_min == int(inv["flota"]), "La flota de T32 no es la mínima de T34"
    c |= {
        "flota_min": num(flota_min),
        "flota_min_pct": num(fila(cb, flota=flota_min)["pct_atendidos_cubiertos"], 1),
        "flota_antes": num(flota_min - 25),
        "flota_antes_pct": num(fila(cb, flota=flota_min - 25)["pct_atendidos_cubiertos"], 1),
        "flota_max": num(mejor["flota"]),
        "flota_max_pct": num(mejor["pct_atendidos_cubiertos"], 1),
        "flota_700_pct": num(fila(cb, flota=700)["pct_atendidos_cubiertos"], 1),
        "flota_700_anclaje": num(fila(cb, flota=700)["n_sin_anclaje"]),
        "flota_min_anclaje": num(fila(cb, flota=flota_min)["n_sin_anclaje"]),
        "flota_sin_reb_pct": num(sin_reb["pct_atendidos_cubiertos"].max(), 1),
        "flota_vpd_min": num(fila(cb, flota=flota_min)["viajes_por_patinete_dia"], 2),
        "flota_vpd_max": num(mejor["viajes_por_patinete_dia"], 2),
        "flota_peor_min": num(peor34["pct_atendidos_cubiertos"], 1),
        "flota_peor_semana": peor34["periodo"].removeprefix("semana "),
        "flota_peor_diseno": num(fila(comp, periodo=peor34["periodo"], caso="diseño T32")["pct_atendidos_cubiertos"], 1),
        "flota_min_pct2": num(fila(cb, flota=flota_min)["pct_atendidos_cubiertos"], 2),
        "flota_antes_pct2": num(fila(cb, flota=flota_min - 25)["pct_atendidos_cubiertos"], 2),
    }
    # La misma red con el reparto reajustado (T85, un solo perfil): la flota mínima baja de la
    # del primer barrido y cumple por poco.
    t85 = leer("movilidad/T85_comparacion.csv")
    reajuste = fila(t85, escenario="actual_300_recta", politica="unico")
    referencia85 = fila(t85, escenario="actual_300_recta", politica="unico_archivado")
    assert int(referencia85.flota) == flota_min and int(reajuste.flota) < flota_min
    c |= {
        "flota_reajuste": num(reajuste.flota),
        "flota_reajuste_atendidos": num(reajuste.n_atendido),
        "flota_reajuste_pct": num(reajuste.pct_atendidos_cubiertos, 2),
        "flota_reajuste_margen": num(referencia85.n_atendido - reajuste.n_atendido),
    }
    # Barrido de uno en uno entre los dos tamaños de T34 que rodean el objetivo (T121). No cambia
    # la flota adoptada: es una referencia del anexo.
    fina = leer("movilidad/T121_flota_fina.csv")
    sem_fina = leer("movilidad/T121_semanas.csv")
    desde, hasta = int(fina["flota"].min()), int(fina["flota"].max())
    assert (desde, hasta) == (flota_min - 25, flota_min)
    for f in (desde, hasta):
        assert int(fila(fina, flota=f)["n_atendido"]) == int(fila(cb, flota=f)["n_atendido"])
    fina_min = int(fina.loc[fina["pct_atendidos_cubiertos"].ge(95), "flota"].min())
    assert fina.loc[fina["flota"].ge(fina_min), "pct_atendidos_cubiertos"].ge(95).all()
    assert fina["n_atendido"].is_monotonic_increasing
    min_f, ref_f = fila(fina, flota=fina_min), fila(fina, flota=hasta)
    objetivo_viajes = math.ceil(0.95 * int(min_f["cubiertas"]))
    peor_min = sem_fina[sem_fina["flota"].eq(fina_min)].set_index("semana")["pct_atendidos_cubiertos"]
    peor_ref = sem_fina[sem_fina["flota"].eq(hasta)].set_index("semana")["pct_atendidos_cubiertos"]
    assert peor_min.idxmin() == peor_ref.idxmin() == int(c["flota_peor_semana"])
    assert int(reajuste.flota) == fina_min - 1
    c |= {
        "fina_desde": num(desde),
        "fina_hasta": num(hasta),
        "fina_min": num(fina_min),
        "fina_min_pct2": num(min_f["pct_atendidos_cubiertos"], 2),
        "fina_min_atendidos": num(min_f["n_atendido"]),
        "fina_objetivo_viajes": num(objetivo_viajes),
        "fina_min_sobra": num(min_f["n_atendido"] - objetivo_viajes),
        "fina_desde_faltan": num(objetivo_viajes - fila(fina, flota=desde)["n_atendido"]),
        "fina_ahorro": num(hasta - fina_min),
        "fina_margen": num(ref_f["n_atendido"] - min_f["n_atendido"]),
        "fina_viajes_patinete": num((ref_f["n_atendido"] - fila(fina, flota=desde)["n_atendido"]) / (hasta - desde), 1),
        "fina_sem_bajo_min": num(int(peor_min.lt(95).sum())),
        "fina_sem_bajo_ref": num(int(peor_ref.lt(95).sum())),
        "fina_peor_min": num(peor_min.min(), 1),
        "fina_peor_ref": num(peor_ref.min(), 1),
    }
    # La menor flota con la que las cuatro semanas llegan al objetivo, de uno en uno hasta el
    # máximo de servicio de T34 (T121).
    peor_sem = sem_fina.groupby("flota")["pct_atendidos_cubiertos"].min()
    todas = peor_sem.ge(95)
    sem_min = int(todas.idxmax())
    assert todas.any() and todas.loc[sem_min:].all() and sem_min > hasta
    assert int(peor_sem.index.max()) == int(mejor["flota"])
    mes_sem = leer("movilidad/T121_mes_semanas.csv").iloc[0]
    assert int(mes_sem["flota"]) == sem_min
    filas_min = sem_fina[sem_fina["flota"].eq(sem_min)].set_index("semana")
    filas_ref = sem_fina[sem_fina["flota"].eq(hasta)].set_index("semana")
    s_peor = int(filas_ref["pct_atendidos_cubiertos"].idxmin())
    assert int(filas_min["pct_atendidos_cubiertos"].idxmin()) == s_peor
    w = filas_ref.loc[s_peor]
    c |= {
        "sem_min": num(sem_min),
        "sem_tope": num(int(peor_sem.index.max())),
        "sem_extra": num(sem_min - hasta),
        "sem_min_peor": num(filas_min["pct_atendidos_cubiertos"].min(), 2),
        "sem_ref_peor": num(w["pct_atendidos_cubiertos"], 2),
        "sem_ref_faltan": num(math.ceil(0.95 * int(w["cubiertas"])) - int(w["n_atendido"])),
        "sem_mes_pct": num(mes_sem["pct_atendidos_cubiertos"], 2),
        "sem_mes_mas": num(int(mes_sem["n_atendido"]) - int(ref_f["n_atendido"])),
    }
    t33 = leer("movilidad/T33_politicas.csv")
    deficit = fila(t33, periodo="mes", politica="deficit", limite=base_reb)
    beneficio = fila(t33, periodo="mes", politica="beneficio", limite=base_reb)
    sin_reb33 = fila(t33, periodo="mes", politica="deficit", limite=0)
    factibles = t33.loc[t33["pct_atendidos_cubiertos"].ge(95)]
    mejor33 = factibles.loc[factibles["km_rebalanceo"].idxmin()]
    assert (mejor33["politica"], mejor33["limite"]) == ("beneficio", base_reb), "Cambia la regla de rebalanceo elegida"
    t35_todo = leer("movilidad/T35_carga.csv")
    t35 = fila(t35_todo, periodo="mes", caso="reserva20")
    doble = fila(t35_todo, periodo="mes", caso="consumo_doble")
    sin_rec = fila(t35_todo, periodo="mes", caso="sin_recarga")
    t39 = leer("movilidad/T39_redes.csv")
    red39 = {r: fila(t39, red=r, periodo="mes") for r in t39["red"].unique()}
    intercambios = leer("movilidad/T37_T38_intercambios.csv")
    t37 = leer("movilidad/T37_zonas.csv").query("prioritaria and periodo == 'mes'")
    tasas = t37.groupby("red")["pct"].mean()
    cierres = leer("movilidad/T38_cierres.csv").query("periodo == 'mes'").groupby("red")[["perdidos", "recuperados"]].sum()
    habitual = red39["habitual"]
    c |= {
        "cierre_km_deficit": num(deficit["km_rebalanceo"]),
        "cierre_km_beneficio": num(beneficio["km_rebalanceo"]),
        "cierre_km_ahorro": num(deficit["km_rebalanceo"] - beneficio["km_rebalanceo"]),
        "cierre_extra_reb": num(beneficio["n_atendido"] - deficit["n_atendido"]),
        "cierre_beneficio_pct": num(beneficio["pct_atendidos_cubiertos"], 1),
        "cierre_sin_reb_atendidos": num(sin_reb33["n_atendido"]),
        "cierre_bat_rechazos": num(t35["n_sin_bateria"]),
        "cierre_bat_pendiente": num(t35["pendiente_kwh"], 3),
        "cierre_bat_doble": num(doble["n_sin_bateria"]),
        "cierre_bat_doble_dias": num(doble["dias_hasta_primer_rechazo"], 1),
        "cierre_sinrec_rechazos": num(sin_rec["n_sin_bateria"]),
        "cierre_sinrec_dias": num(sin_rec["dias_hasta_primer_rechazo"], 1),
        "cierre_sinrec_pct": num(sin_rec["pct_atendidos_cubiertos"], 1),
        "cierre_equidad_cambios": num(intercambios["red"].eq("equidad").sum()),
        "cierre_red_intercambios": num(intercambios["red"].eq("redundante").sum()),
        "cierre_zonas": num(t37["zona"].nunique()),
        "cierre_equidad_antes": num(tasas["habitual"], 1),
        "cierre_equidad_despues": num(tasas["equidad"], 1),
        "cierre_equidad_pp": num(tasas["equidad"] - tasas["habitual"], 2),
        "cierre_equidad_atendidos": num(red39["equidad"]["n_atendido"]),
        "cierre_red_atendidos": num(red39["redundante"]["n_atendido"]),
        "cierre_fallos_habitual": num(cierres.loc["habitual", "perdidos"] - cierres.loc["habitual", "recuperados"]),
        "cierre_fallos_redundante": num(cierres.loc["redundante", "perdidos"] - cierres.loc["redundante", "recuperados"]),
        "cierre_anc": num(habitual["anclajes"]),
        "cierre_atendidos": num(habitual["n_atendido"]),
        "cierre_solicitudes": num(habitual["solicitudes"]),
        "cierre_cubiertos": num(habitual["cubiertas"]),
        "cierre_sin_cobertura": num(habitual["n_sin_cobertura"]),
        "cierre_perdidos_cub": num(habitual["n_sin_patinete"] + habitual["n_sin_anclaje"]),
        "cierre_sin_patinete": num(habitual["n_sin_patinete"]),
        "cierre_sin_anclaje": num(habitual["n_sin_anclaje"]),
        "cierre_pct_total": num(habitual["pct_atendidos_total"], 2),
        "cierre_pct_cub": num(habitual["pct_atendidos_cubiertos"], 2),
        "cierre_kwh_dia": num(habitual["kwh_dia"], 2),
        "cierre_kw_red": num(habitual["pico_red_kw"], 2),
        "cierre_kw_est": num(habitual["pico_estacion_kw"], 2),
        "cierre_top10": num(habitual["cuota_top10_pct"], 2),
        "cierre_r350_atendidos": num(red39["menos_estaciones"]["n_atendido"]),
        "cierre_r350_pct": num(red39["menos_estaciones"]["pct_atendidos_cubiertos"], 1),
        "cierre_r250_atendidos": num(red39["radio_menor"]["n_atendido"]),
        "cierre_r250_pct": num(red39["radio_menor"]["pct_atendidos_cubiertos"], 1),
    }
    t80 = leer("movilidad/T80_anclajes.csv")
    t81 = leer("movilidad/T81_etapas.csv")
    voraz80 = fila(t80, periodo="mes", estrategia="beneficio")
    uso80 = fila(t80, periodo="mes", estrategia="uso")
    etapa = {e: fila(t81, periodo="mes", etapa=e) for e in ("primera etapa", "tras las ampliaciones", "despliegue completo")}
    primera, ampliada, completa = etapa.values()
    semanas81 = t81[t81["periodo"].eq("semana")]
    modulos = int(semanas81["modulos_nuevos"].sum())
    c |= {
        "t80_movidos": num(voraz80["anclajes_movidos"]),
        "t80_voraz": num(voraz80["recuperados"]),
        "t80_por_anclaje": num(voraz80["por_anclaje"], 1),
        "t80_uso": num(uso80["recuperados"]),
        "t81_anc_inicial": num(primera["anclajes"]),
        "t81_anc_inicial_pct": num(100 * (1 - primera["anclajes"] / completa["anclajes"])),
        "t81_anc_final": num(ampliada["anclajes"]),
        "t81_ampliaciones": num(semanas81["modulos_nuevos"].gt(0).sum()),
        "t81_modulos": num(modulos),
        "t81_perdida_inicial": num(completa["atendidos"] - primera["atendidos"]),
        "t81_perdida_final": num(completa["atendidos"] - ampliada["atendidos"]),
        "t81_sin_anclaje_inicial": num(primera["sin_anclaje"]),
        "t81_sin_anclaje_completo": num(completa["sin_anclaje"]),
        "t81_por_modulo": num((ampliada["atendidos"] - primera["atendidos"]) / modulos, 1),
    }
    fisica = fila(leer("consumo/T43_calibracion.csv"), periodo="mes")
    desnivel = fila(leer("consumo/T42_desnivel.csv"), periodo="mes")
    reparto = leer("consumo/T44_resumen.csv")
    observado = fila(leer("consumo/T44_observado_flota.csv"), periodo="mes")
    conciliacion = leer("consumo/T44_conciliacion.csv")
    soc = leer("consumo/T45_resultados.csv")
    ranking = fila(leer("consumo/T44_ranking.csv"), periodo="mes", red="habitual")
    c |= {
        "consumo_llano": num(fisica["llano_t16_wh_km"], 2),
        "consumo_bruto": num(fisica["b_bruto_wh_km"], 2),
        "consumo_factor": num(fisica["k"], 4),
        "consumo_b": num(fisica["b_wh_km"], 2),
        "consumo_a_max": num(fisica["max_a_wh"], 2),
        "consumo_viaje_bateria_pct": num(fila(leer("consumo/T40_energia_viaje.csv").groupby("periodo")["bateria_pct"]
                                              .mean().rename("media").reset_index(), periodo="mes")["media"], 1),
        "consumo_mae": num(fisica["mae_wh"], 2),
        "consumo_desnivel": num(desnivel["p95_abs_m"], 1),
        "consumo_desnivel_kwh": num(desnivel["aporte_kwh"], 2),
        "consumo_bajo": num(fisica["rango_bajo_wh_km"], 2),
        "consumo_alto": num(fisica["rango_alto_wh_km"], 2),
        "consumo_viento": num(fisica["viento_wh_km"], 2),
        "consumo_picos_b": num(ranking["estaciones_pico_b_mayor"]),
        "consumo_spearman": num(ranking["spearman"], 3),
        "consumo_traccion_nula": num(fisica["traccion_nula_b"]),
        "consumo_ceros_antes": num(fisica["cero_calibracion_total"]),
    }
    for m in ("a", "b"):
        s = fila(reparto, periodo="mes", modelo=m, red="habitual")
        z = fila(soc, periodo="mes", modelo=m)
        c |= {
            f"consumo_obs_{m}": num(observado[f"energia_wh_{m}"] / 1000, 2),
            f"consumo_sim_{m}": num(s["kwh_dia"], 2),
            f"consumo_pico_{m}": num(s["pico_red_w"] / 1000, 2),
            f"consumo_soc_{m}": num(z["min_soc_pct"], 2),
            f"consumo_estacion_{m}": str(s["estacion_energia_max"]),
        }
    conc_mes = fila(conciliacion, periodo="mes", modelo="a", red="habitual")
    # Los «sin destino» de T44 son todas las solicitudes no atendidas de T31.
    assert num(conc_mes["sin_destino_en_red"]) == c["asig_no_atendidas"]
    z_a = fila(soc, periodo="mes", modelo="a")
    c |= {"consumo_sin_destino": num(conc_mes["sin_destino_en_red"]),
          "consumo_sin_destino_kwh": num(conc_mes["sin_destino_wh"] / 1000, 2),
          "consumo_reserva": num(z_a["reserva_pct"]),
          "consumo_rechazos_bateria": num(soc["rechazos_bateria"].sum())}
    tornado = leer("consumo/T46_tornado.csv")
    fisicos = tornado.loc[~tornado["parametro"].isin(["central", "referencia_relativa", "calibracion"])]
    referencia = tornado.loc[tornado["parametro"].eq("referencia_relativa")]
    c |= {"consumo_t46_estacion": num(fisicos["cambio_estacion_max_kwh_dia_pct"].abs().max(), 1),
          "consumo_t46_pico": num(fisicos["cambio_pico_red_kw_pct"].abs().max(), 1),
          "consumo_t46_spearman": num(fisicos["spearman_central"].min(), 3),
          "consumo_t46_pico_bajo": num(referencia["pico_red_kw"].min(), 2),
          "consumo_t46_pico_alto": num(referencia["pico_red_kw"].max(), 2)}
    c["acogida_rodeo"] = num(cfg["movilidad"]["factor_rodeo"], 3)
    rodeo_t15 = indicadores("exploracion/T15_resumen.csv")["rodeo_mediana"]
    c["rodeo_dif_pct"] = num(100 * (rodeo_t15 / cfg["movilidad"]["factor_rodeo"] - 1), 2)
    disenos = leer("movilidad/T90_comparacion.csv").set_index("criterio")
    ref, recomendado = disenos.loc["r300"], disenos.loc["r400"]
    for campo in ("estaciones", "atendidos", "flota", "anclajes"):
        c[f"acogida_ahorro_{campo}"] = num(ref[campo] - recomendado[campo])
    for criterio in disenos.index:
        barrido = leer(f"movilidad/T91_barrido_{criterio}.csv").set_index("estaciones")
        for desde, hasta in ((60, 120), (160, 200)):
            c[f"acogida_{criterio}_{desde}_{hasta}"] = num(
                barrido.at[hasta, "n_atendido"] - barrido.at[desde, "n_atendido"])
        if criterio != "r300":
            red = leer(f"movilidad/T88_red_{criterio}.csv").iloc[0]
            c[f"acogida_recta_{criterio}"] = num(red["p90_recta_m"])
            c[f"acogida_soc_{criterio}"] = num(disenos.at[criterio, "min_soc_pct_a"], 2)
    t50 = fila(leer("estacion_recarga/T50_resumen.csv"), periodo="mes", modelo="a", caso="cargadores_100")
    candidata = fila(leer("estacion_recarga/T50_candidatas.csv"), papel="elegida")
    t51 = leer("estacion_recarga/T51_ficha.csv").iloc[0]
    t52 = fila(leer("estacion_recarga/T52_resumen.csv"), station_id=t51.station_id, network_id=t51.network_id)
    contraste = leer("estacion_recarga/T53_contraste.csv").set_index("serie")
    emp = yaml.safe_load((RAIZ.parent / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))["emplazamiento"]
    assert abs(t51.marquesina_m2 - t51.anclajes * emp["paso_anclaje_m"] * emp["fondo_marquesina_m"]) < 1e-6
    c |= {
        "rec_cubierta_paso": num(emp["paso_anclaje_m"], 1),
        "rec_cubierta_fondo": num(emp["fondo_marquesina_m"], 1),
    }
    c |= {
        "rec_red_kwh": num(t50["servida_kwh"], 2),
        "rec_red_pico": num(t50["pico_red_kw"], 2),
        "rec_red_sin_sol": num(t50["fuera_sol_pct"], 1),
        "rec_candidata_t50": candidata.station_id,
        "rec_estacion": t51.station_id,
        "rec_direccion": t51.direccion,
        "rec_lat": num(t51.lat, 5),
        "rec_lon": num(t51.lon, 5),
        "rec_anclajes": num(t51.anclajes),
        "rec_patinete_inicio": num(t51.patinetes_inicio),
        "rec_patinete_diseno": num(t51.patinetes_diseno),
        "rec_demanda": num(t51.pedida_kwh, 2),
        "rec_pico_w": num(t51.pico_w),
        "rec_sombra": num(t51.sombra_base_pct, 2),
        "rec_sombra_alta": num(t51.sombra_planta_4m_pct, 2),
        "rec_eje": num(t51.eje_grados),
        "rec_cubierta_m2": num(t51.marquesina_m2),
        "rec_cubierta_largo": num(t51.marquesina_m, 1),
        "rec_modulos": num(t52.modulos_marquesina_minima),
        "rec_modulo_w": num(t52.modulo_w),
        "rec_kwp": num(t52.kwp_marquesina_minima, 2),
        "rec_tilt": num(t52.inclinacion),
        "rec_feb_ac": num(t52.feb_ac_kwh_kwp, 1),
        "rec_feb_dc": num(t52.feb_dc_kwh_kwp, 1),
        "rec_anual": num(t52.anual_ac_kwh_kwp),
        "rec_horas": num(len(leer("estacion_recarga/T52_produccion_hora.csv"))),
        "rec_pvgis_2021": num(contraste.at["pvgis_2021", "feb_kwh_kwp"], 1),
        "rec_pvgis_media": num(contraste.at["pvgis_largo_plazo", "feb_kwh_kwp"], 1),
        "rec_pvlib_pct": num(contraste.at["pvlib_clima_pvwatts", "feb_vs_pvwatts_pct"], 1),
    }
    # T54–T60: balance, diseño, carga con el sol, año típico y estrés.
    t54 = leer("estacion_recarga/T54_casos.csv").set_index("caso")
    t55 = leer("estacion_recarga/T55_ficha_diseno.csv").iloc[0]
    d55 = leer("estacion_recarga/T55_disenos.csv")
    m55 = leer("estacion_recarga/T55_capacidad_minima.csv").set_index(["produccion", "modulos", "objetivo_pct"])["util_min_kwh"]
    t56 = leer("estacion_recarga/T56_politicas.csv").set_index("caso")
    t58 = leer("estacion_recarga/T58_capacidad_minima_mes.csv").set_index(["escenario", "produccion"])
    r58 = leer("estacion_recarga/T58_resumen.csv").set_index(["escenario", "produccion", "bateria"])
    t59 = leer("estacion_recarga/T59_opciones.csv").set_index("opcion")
    t60 = leer("estacion_recarga/T60_anual.csv").set_index("caso")
    sin_bat = d55[d55["bateria"].astype(str).eq("0") & d55["produccion"].eq("referencia")]
    t51e = leer("estacion_recarga/T51_emplazamientos.csv")
    c["rec_t51_otras_sombra"] = num(t51e.loc[t51e["papel"].ne("elegida"), "sombra_base_pct"].min())
    c["rec_t53_pvwatts_bajo"] = num(100 * (1 - contraste.at["pvwatts_tmy", "feb_kwh_kwp"]
                                           / contraste.at["pvgis_largo_plazo", "feb_kwh_kwp"]))
    p59 = leer("estacion_recarga/T59_partidas.csv")
    inv59 = p59[p59["tipo"].eq("inversion")]
    c["rec_t59_bateria_pct"] = num(100 * inv59.loc[inv59["partida"].str.contains("atería"), "eur"].sum() / inv59["eur"].sum())
    c["rec_t58_meses_baja"] = num(r58.at[("plana", "baja", "diseno"), "meses_no_autonomos"])
    c["rec_t58_objetivo"] = num(yaml.safe_load((RAIZ.parent / "estacion_recarga/config.yaml")
                                               .read_text(encoding="utf-8"))["anual"]["objetivo_mes_pct"])
    c |= {
        "rec_t54_sinbat_aut": num(t54.at["solar_sin_bateria", "autonomia_horas_pct"]),
        "rec_t54_sinbat_red": num(t54.at["solar_sin_bateria", "red_kwh"], 2),
        "rec_t54_sinbat_vertido": num(t54.at["solar_sin_bateria", "vertido_kwh"], 1),
        "rec_t54_aut": num(t54.at["solar_b4", "autonomia_horas_pct"]),
        "rec_t54_red": num(t54.at["solar_b4", "red_kwh"], 2),
        "rec_t54_perdidas": num(t54.at["solar_b4", "perdidas_kwh"], 2),
        "rec_t54_saldo": num(t54.at["solar_b4", "saldo_final_kwh"], 2),
        "rec_t55_modulos_max": num(d55["modulos"].max()),
        "rec_t55_sinbat_max": num(sin_bat["autonomia_horas_pct"].max()),
        "rec_t55_sinbat_modulos": num(sin_bat["modulos"].max()),
        "rec_t55_modulos": num(t55.modulos),
        "rec_t55_kwp": num(t55.kwp, 3),
        "rec_t55_m2": num(t55.m2_modulos, 1),
        "rec_t55_bat": num(t55.bateria_nominal_kwh),
        "rec_t55_bat_util": num(t55.bateria_util_kwh, 1),
        "rec_t55_bat_kw": num(t55.bateria_kw),
        "rec_t55_aut_baja": num(t55.autonomia_baja_pct),
        "rec_t55_util95": num(m55[("baja", 1, 95)], 2),
        "rec_t55_util100": num(m55[("referencia", 1, 100)], 2),
        "rec_t56_rech_inm": num(t56.at["inmediata", "rechazos_bateria"]),
        "rec_t56_rech_sol": num(t56.at["sol", "rechazos_bateria"]),
        "rec_t56_rech_res": num(t56.at["sol_reserva", "rechazos_bateria"]),
        "rec_t56_pend_inm": num(t56.at["inmediata", "pendiente_kwh"], 2),
        "rec_t56_pend_res": num(t56.at["sol_reserva", "pendiente_kwh"], 1),
        "rec_t56_aut_inm": num(t56.at["inmediata", "sin_bateria_autonomia_pct"]),
        "rec_t56_aut_res": num(t56.at["sol_reserva", "sin_bateria_autonomia_pct"]),
        "rec_t56_pico_inm": num(t56.at["inmediata", "red_pico_kw"], 2),
        "rec_t56_pico_res": num(t56.at["sol_reserva", "red_pico_kw"], 2),
        "rec_t58_dic": num(t58.max(axis=1).max(), 1),
        # Menor capacidad útil probada con la que ningún escenario toma energía de la red en el año.
        "rec_t58_total": num(r58.reset_index().query("red_kwh <= 1e-9")
                             .groupby(["escenario", "produccion"]).bateria_util_kwh.min().max(), 1),
        "rec_t58_red": num(r58.at[("plana", "baja", "diseno"), "red_kwh"], 2),
        "rec_t59_inversion": num(t59.at["diseno", "inversion_eur"]),
        "rec_t59_anual": num(t59.at["diseno", "coste_total_eur_anio"]),
        "rec_t59_red": num(t59.at["red", "coste_total_eur_anio"]),
        "rec_t59_co2": num(t59.at["diseno", "co2_evitado_kg_anio_259"], 1),
        "rec_t60_dia": (lambda d: f"{d.day} de " + ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
                                                     "noviembre diciembre").split()[d.month - 1])(pd.Timestamp(t60.at["ambos", "peor_dia"])),
        "rec_t60_kwh": num(t60.at["ambos", "sin_servir_kwh"], 2),
    }
    t57 = leer("estacion_recarga/T57_metricas.csv").set_index(["serie", "modelo"])
    t61 = leer("estacion_recarga/T61_cifras.csv").iloc[0]
    c |= {
        "rec_t57_mase_red": num(t57.at[("red", "tipo_dia_hora_nivel"), "mase"], 2),
        "rec_t57_mase_semana": num(t57.at[("red", "ingenua_estacional"), "mase"], 2),
        "rec_t57_mase_est": num(t57.at[("estacion", "tipo_dia_franja"), "mase"], 2),
        "rec_t57_corto_red": num(-t57.at[("red", "tipo_dia_hora"), "error_energia_pct"]),
        "rec_t61_eur_kg": num(t61.eur_kg, 1),
    }
    peatonal = leer("movilidad/T99_comparacion.csv").set_index(["criterio", "escenario"])
    c |= {
        "peatonal_k_ref": num(peatonal.at[("r300", "T86"), "estaciones"]),
        "peatonal_300_base": num(peatonal.at[("r300", "T86"), "pct_cubiertas"], 2),
        "peatonal_300_nueva": num(peatonal.at[("r300", "128"), "pct_cubiertas"], 2),
        "peatonal_ref_400_extremos": num(peatonal.at[("r400", "T86"), "pct_extremos_cubiertos"], 2),
        "peatonal_ref_400_viajes": num(peatonal.at[("r400", "T86"), "pct_cubiertas"], 2),
        "peatonal_400_k": num(peatonal.at[("r400", "objetivo"), "estaciones"]),
        "peatonal_500_k": num(peatonal.at[("r500", "objetivo"), "estaciones"]),
        "peatonal_relativa_p90": num(peatonal.at[("x25", "objetivo"), "p90_pie_m"]),
        "peatonal_relativa_solo_misma": num(peatonal.at[("x25", "objetivo"), "cubiertas"]
                                           - peatonal.at[("x25", "objetivo"), "viajes_con_par_distinto"]),
    }

    operacion = leer("movilidad/T100_comparacion.csv").set_index("escenario")
    red_actual = operacion.loc["actual_500_dimensionada"]
    red_nueva = operacion.loc["t99_102_500_dimensionada"]
    c |= {
        "op_pie_k": num(red_nueva.estaciones),
        "op_pie_atendidos": num(red_nueva.n_atendido),
        "op_pie_flota": num(red_nueva.flota),
        "op_pie_anclajes": num(red_nueva.anclajes),
        "op_pie_pct": num(red_nueva.pct_atendidos_cubiertos, 2),
        "op_pie_atendidos_mas": num(red_nueva.n_atendido - red_actual.n_atendido),
        "op_pie_flota_menos": num(red_actual.flota - red_nueva.flota),
        "op_pie_anclajes_menos": num(red_actual.anclajes - red_nueva.anclajes),
    }
    dias = leer("movilidad/T85_comparacion.csv").set_index(["escenario", "politica"])
    nueva_dias = dias.loc[("t99_102_500_dimensionada", "por_tipo")]
    transiciones = leer("movilidad/T85_rebalanceo.csv").query(
        "escenario == 't99_102_500_dimensionada' and transicion != 'mismo_tipo'")
    servicio_dia = leer("movilidad/T85_tipo_dia.csv").set_index(["escenario", "tipo"])
    c |= {
        "stock_dia_pct": num(nueva_dias.pct_atendidos_cubiertos, 2),
        "stock_dia_fds_pct": num(servicio_dia.at[("t99_102_500_dimensionada", "fin_de_semana"),
                                                 "pct_atendidos_cubiertos"], 2),
        "stock_dia_cambio_mov": num(transiciones.patinetes_movidos.sum()),
        "stock_dia_cambio_km": num(transiciones.km.sum()),
    }
    metas = leer("movilidad/T101_cobertura.csv").set_index(["distancia", "criterio", "meta_viajes_pct"])
    dimensionado = leer("movilidad/T101_dimensionado.csv").query("politica == 'fijo'").set_index("escenario")
    meta_recta = metas.loc[("recta", "r300", 84)]
    c |= {
        "metas_recta_ref_k": num(meta_recta.estaciones),
        "metas_recta_ref_pct": num(meta_recta.pct_cubiertas, 2),
        "metas_recta_ref_extremos": num(meta_recta.pct_extremos, 2),
    }
    # La red de 127 frente a la adoptada (T101): mismo radio y meta, dimensionada al 95 % de sus cubiertos.
    d127 = dimensionado.loc[meta_recta.red_id]
    adoptada = leer("movilidad/T101_beneficio.csv").set_index("opcion").loc["recta_r300_referencia:archivado"]
    assert num(adoptada.estaciones) == c["red_estaciones"] and int(d127.estaciones) == int(meta_recta.estaciones)
    alternativa127 = leer("movilidad/T101_beneficio.csv").set_index("opcion").loc[f"{meta_recta.red_id}:fijo"]
    c |= {
        "alt127_flota": num(d127.flota),
        "alt127_anclajes": num(d127.anclajes),
        "alt127_atendidos": num(d127.n_atendido),
        "alt127_servicio": num(d127.pct_atendidos_cubiertos, 2),
        "alt127_atendidos_menos": num(adoptada.n_atendido - d127.n_atendido),
        "alt127_patinetes_menos": num(adoptada.flota - d127.flota),
        "alt127_anclajes_menos": num(adoptada.anclajes - d127.anclajes),
        "alt127_margen_menos": num(round(adoptada.margen_parcial_anio_eur - alternativa127.margen_parcial_anio_eur, -1)),
    }
    for meta in (90, 95):
        red_meta = metas.loc[("pie", "r500", meta)]
        diseno_meta = dimensionado.loc[red_meta.red_id]
        c |= {
            f"metas_pie_{meta}_k": num(red_meta.estaciones),
            f"metas_pie_{meta}_viajes": num(diseno_meta.n_atendido),
            f"metas_pie_{meta}_flota": num(diseno_meta.flota),
            f"metas_pie_{meta}_anclajes": num(diseno_meta.anclajes),
        }
    c["metas_pie_300_max"] = num(metas.at[("pie", "r300", 95), "pct_cubiertas"], 2)

    # Alternativas según el criterio: flota y carga (T96), cargadores (T102) y margen (T101).
    esc = leer("movilidad/T95_escenarios.csv").set_index("id")
    ref95, f300, sol = esc.loc["r300-recta-compartido"], esc.loc["r300-recta-compartido-f300"], esc.loc["r300-recta-sol"]
    assert int(ref95.flota) == flota_min and int(f300.flota) == 300, "Flotas de T96 inesperadas"
    eco = leer("movilidad/T101_beneficio.csv").set_index("opcion")
    ref101 = eco.loc["recta_r300_referencia:archivado"]
    assert int(ref101.n_atendido) == int(ref95.atendidos), "T96 y T101 no parten del mismo caso"
    margen_viaje = ref101.margen_parcial_anio_eur / ref101.n_atendido
    menos_viajes = int(ref95.atendidos - f300.atendidos)
    margen_300 = menos_viajes * margen_viaje
    equil = leer("movilidad/T101_equilibrio.csv").set_index(["base", "alternativa"])
    e375 = equil.loc[("recta_r300_referencia:archivado", "recta_r300_referencia:fijo")]
    e124 = equil.loc[("pie_r500_84:fijo", "pie_r500_90:fijo")]
    t105 = leer("estacion_recarga/T105_resumen.csv").set_index(["escenario", "politica"])
    rec = yaml.safe_load((RAIZ.parent / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))["carga_red_anual"]
    feb_carga = t105.loc[("febrero", "compartidos")]
    central = t105.loc[(rec["central"], "compartidos")]
    verano = t105.loc[("verano_50", "compartidos")]
    estres_carga = t105.loc[("plana_alta_demanda", "compartidos")]
    por_anc = t105.loc[("febrero", "anclaje")]
    ahorro_cargadores = por_anc.cargadores - feb_carga.cargadores
    c105 = leer("estacion_recarga/T106_colosseo.csv")
    t111 = leer("estacion_recarga/T111_politicas.csv").set_index(["escenario", "politica"])
    cola = t111.loc[("plana", "compartidos")]
    interrumpe = t111.loc[("plana", "prioridad_interrumpe")]
    normales = t111.loc[~t111.index.get_level_values("escenario").str.contains("consumo|potencia")]
    tope = t111.loc[t111.salida_p_baja_vs_cola_pp.idxmax()]
    doble = t111.loc["febrero_doble_consumo"]
    c |= {
        "pol_casos": num(t111.index.get_level_values("escenario").nunique()),
        "pol_salida_cola": num(cola.salida_p_baja_pct, 1),
        "pol_salida_interrumpe": num(interrumpe.salida_p_baja_pct, 1),
        "pol_mejora_normal": num(normales.salida_p_baja_vs_cola_pp.max(), 1),
        "pol_mejora_estres": num(tope.salida_p_baja_vs_cola_pp, 1),
        "pol_llenado_cola": num(cola.llenado_p95_h, 1),
        "pol_llenado_interrumpe": num(interrumpe.llenado_p95_h, 1),
    }
    colosseo = fila(c105, demanda="compartidos", clima="poco_sol")
    fotovoltaica = leer("estacion_recarga/T109_resumen.csv").iloc[0]
    emplazamientos = leer("estacion_recarga/T109_estaciones.csv")
    contraste = leer("estacion_recarga/T107_contraste.csv")
    panel = leer("estacion_recarga/T109_mejor_fv.csv").iloc[0]
    c |= {
        "alt_ingreso_viaje": num(ref101.ingreso_feb_eur / ref101.n_atendido, 2),
        "alt_anualizador": num(ref101.anualizador, 2),
        "alt_300_viajes": num(menos_viajes),
        "alt_300_margen": num(round(margen_300, -2)),
        "alt_300_umbral": num(margen_300 / (ref95.flota - f300.flota)),
        "alt_375_flota": num(eco.loc["recta_r300_referencia:fijo"].flota),
        "alt_375_viajes": num(ref101.n_atendido - eco.loc["recta_r300_referencia:fijo"].n_atendido),
        "alt_375_umbral": num(e375.equilibrio_eur_por_flota),
        "alt_124_margen": num(round(e124.delta_margen_parcial_anio_eur, -1)),
        "alt_124_umbral": num(e124.equilibrio_eur_por_estaciones),
        "alt_pot_anclaje": num(por_anc.potencia_instalada_kw, 1),
        "alt_pot_estacion": num(feb_carga.potencia_instalada_kw, 1),
        "alt_ref_pico": num(ref95.pico_red_kw_ac, 2),
        "alt_sol_pico": num(sol.pico_red_kw_ac, 1),
        "alt_124_anclaje": num(e124.equilibrio_eur_por_anclajes),
        "alt_124_dk": num(e124.delta_estaciones),
        "alt_124_da": num(e124.delta_anclajes),
        "alt_124_df": num(e124.delta_flota),
        "alt_124_flota": num(e124.equilibrio_eur_por_flota),
        "alt_cargadores_menos": num(ahorro_cargadores),
        "carga_compartida_k": num(central.cargadores),
        "carga_feb_kwh": num(feb_carga.red_ac_kwh, 2),
        "carga_feb_pico": num(feb_carga.pico_red_kw_15min, 2),
        "carga_feb_sombra_pct": num(100 * feb_carga.fuera_sol_ac_kwh / feb_carga.red_ac_kwh, 1),
        "carga_ano_servicio": num(central.pct_atendidos_cubiertos, 2),
        "carga_ano_kwh": num(central.red_ac_kwh, 0),
        "carga_ano_coste": num(central.coste_electricidad_eur),
        "carga_precio_kwh": num(rec["tarifa_eurostat_ia_eur_kwh"], 4),
        "carga_ano_soc": num(central.soc_min_pct, 1),
        "carga_ano_pico": num(central.pico_red_kw_15min, 2),
        "carga_ano_espera_p95": num(central.espera_p95_min, 1),
        "carga_estres_servicio": num(estres_carga.pct_atendidos_cubiertos, 2),
        "carga_verano_cargadores": num(verano.cargadores),
        "carga_verano_extra": num(verano.cargadores - central.cargadores),
        "carga_verano_servicio": num(verano.pct_atendidos_cubiertos, 2),
        "carga_verano_sin_bateria": num(verano.n_sin_bateria),
        "carga_ahorro_componentes_bajo": num(ahorro_cargadores * rec["coste_cargador_sensibilidad_eur"][0]),
        "carga_ahorro_componentes_alto": num(ahorro_cargadores * rec["coste_cargador_sensibilidad_eur"][1]),
        "carga_colosseo_kwh": num(colosseo.demanda_kwh, 2),
        "carga_colosseo_w": num(colosseo.pico_demanda_w),
        "carga_colosseo_autonomia": num(colosseo.autonomia_horas_pct),
        # El mismo diseño con un cargador por anclaje (perfil de T50) y poco sol.
        "carga_colosseo_t50_autonomia": num(fila(c105, demanda="T55", clima="poco_sol").autonomia_horas_pct),
        "fv_red_solar": num(fotovoltaica.con_solar),
        "fv_red_red": num(fotovoltaica.solo_red),
        # Estaciones en las que la búsqueda automática encuentra sitio para al menos un módulo.
        "fv_red_con_sitio": num(emplazamientos.modulos_caben.gt(0).sum()),
        "fv_red_sombra": num(emplazamientos.sombra_base_pct.median(), 1),
        "fv_red_pvgis_muestra": num(len(contraste)),
        "fv_red_pvgis_min": num(-contraste.diferencia_pct.max(), 1),
        "fv_red_pvgis_max": num(-contraste.diferencia_pct.min(), 1),
        "fv_red_mejor_coste": num(panel.coste_fv_anual_eur, 2),
        "fv_red_mejor_ahorro": num(panel.ahorro_eur, 2),
        "fv_red_mejor_brecha": num(-panel.saldo_eur, 2),
        "fv_red_mejor_autonomia": num(panel.autonomia_pct, 1),
        "fv_red_mejor_tarifa": num(panel.tarifa_equilibrio_eur_kwh, 2),
        "fv_red_mejor_co2": num(panel.co2_evitado_kg, 1),
        "fv_red_verano_kwh": num(verano.red_ac_kwh),
    }

    # Coste anual de un patinete con las partidas publicadas (Abt y Krauss, 2025) y flota a partir
    # de la cual el margen de los viajes que añade cada patinete deja de pagarlo (curva de T34).
    marg = cb.sort_values("flota").assign(
        extra=lambda t: t["n_atendido"].diff() * margen_viaje / t["flota"].diff())
    for vida in (1, 2):
        coste = PATINETE_EUR / vida + SEGURO_EUR_ANIO + 12 * PIEZAS_EUR_MES + 12 * VANDALISMO_MES * PATINETE_EUR
        compensa = marg[marg["extra"].ge(coste)]
        flota_eco = int(compensa["flota"].max())
        c |= {
            f"alt_coste_patinete_{vida}": num(coste),
            f"alt_flota_eco_{vida}": num(flota_eco),
            f"alt_flota_eco_{vida}_pct": num(fila(cb, flota=flota_eco)["pct_atendidos_cubiertos"], 1),
        }
    c["alt_marg_375_400"] = num(fila(marg, flota=flota_min)["extra"])

    # Red a 300 m andando con y sin la separación mínima entre estaciones (T116).
    pie = leer("movilidad/T116_pie300_separacion.csv")
    con_sep, sin_sep = pie[pie.separacion_m.gt(0)], pie[pie.separacion_m.eq(0)]
    assert not con_sep.cumple.any() and sin_sep.cumple.all()
    c |= {
        "pie300_sep_m": num(con_sep.separacion_m.iloc[0]),
        "pie300_sep_max_pct": num(con_sep.pct_cubiertas.max(), 1),
        "pie300_sep_max_k": num(con_sep.estaciones.max()),
        "pie300_sin_sep_k": num(sin_sep.estaciones.min()),
        "pie300_sin_sep_k_max": num(sin_sep.estaciones.max()),
    }

    # Cota de lo que ahorraría un panel en cualquier estación y años para recuperarlo (T117).
    cota = leer("estacion_recarga/T117_resumen.csv").iloc[0]
    c |= {
        "paneles_compensan": num(cota.compensan),
        "paneles_inversion": num(cota.inversion_panel_eur),
        "paneles_vida": num(cota.vida_anios),
        "paneles_coste_anual": num(cota.coste_anual_panel_eur, 2),
        "pan_om": num(cota.om_eur_anio, 2),
        "paneles_cota_ahorro": num(cota.cota_ahorro_max_eur, 2),
        "paneles_cota_amort": num(cota.cota_amortizacion_anios),
        "paneles_amort": num(cota.mejor_amortizacion_anios),
        "paneles_tarifa": num(cota.tarifa_eur_kwh, 2),
    }

    # Inversión y coste anual de todo el sistema (T118).
    sistema = leer("movilidad/T118_resumen.csv").iloc[0]
    c |= {
        "coste_inversion_m": num(sistema.inversion_eur / 1e6, 1),
        "coste_inversion_bajo_m": num(sistema.inversion_bajo_eur / 1e6, 1),
        "coste_inversion_alto_m": num(sistema.inversion_alto_eur / 1e6, 1),
        "coste_estaciones_pct": num(100 * sistema.estaciones_eur / sistema.inversion_eur),
        "coste_anual_m": num(sistema.anual_eur / 1e6, 1),
        "coste_anual_bajo_m": num(sistema.anual_bajo_eur / 1e6, 1),
        "coste_personal_pct": num(100 * sistema.personal_eur / sistema.anual_eur),
        "coste_viaje": num(sistema.coste_viaje_eur, 2),
        "coste_ingreso_viaje": num(sistema.ingreso_viaje_eur, 2),
        "coste_ingresos_k": num(sistema.ingresos_anio_eur / 1e3),
        "coste_saldo_k": num(-sistema.saldo_anio_eur / 1e3),
        "coste_usd_eur": num(sistema.usd_por_eur, 4),
    }

    # Versión del sistema cerca de la rentabilidad (T127).
    esc = leer("movilidad/T127_escenarios.csv").set_index("capa")
    par = leer("movilidad/T127_parametros.csv").iloc[0]
    partidas = leer("movilidad/T127_partidas.csv").set_index("partida")
    for capa, r in esc.iterrows():
        c |= {
            f"rent_{capa}_k": num(r.estaciones),
            f"rent_{capa}_flota": num(r.flota),
            f"rent_{capa}_pct": num(r.pct_viajes_elegibles),
            f"rent_{capa}_viajes_k": num(r.atendidos_anio / 1e3),
            f"rent_{capa}_vpd": num(r.viajes_por_patinete_dia, 1),
            f"rent_{capa}_inv_k": num(r.inversion_eur / 1e3),
            f"rent_{capa}_inv_m": num(r.inversion_eur / 1e6, 2),
            f"rent_{capa}_anual_k": num(r.coste_anual_eur / 1e3),
            f"rent_{capa}_ingresos_k": num(r.ingresos_anio_eur / 1e3),
            f"rent_{capa}_saldo_k": num(r.saldo_anio_eur / 1e3),
            f"rent_{capa}_perdida_k": num(-r.saldo_anio_eur / 1e3),
            f"rent_{capa}_anios": num(r.anios_recuperar, 1) if r.anios_recuperar > 0 else "--",
            f"rent_{capa}_minuto": num(r.minuto_equilibrio_eur, 2),
            f"rent_{capa}_colchon": num(r.colchon_ingresos_pct) if r.colchon_ingresos_pct > 0 else "--",
            f"rent_{capa}_ingreso_viaje": num(r.ingreso_viaje_eur, 2),
            f"rent_{capa}_coste_viaje": num(r.coste_viaje_eur, 2),
        }
    final = esc.loc["corrales"]
    anual_final = partidas.loc[partidas.tipo.eq("anual"), "eur_version"].sum()
    c |= {
        "rent_vida_min": num(par.vida_min), "rent_vida_max": num(par.vida_max),
        "rent_desbloqueo_roma": num(par.desbloqueo_roma_eur, 2), "rent_minuto_roma": num(par.minuto_roma_eur, 2),
        "rent_minuto_piloto": num(par.minuto_piloto_eur, 2),
        "rent_corral_usd": num(par.corral_usd), "rent_corral_anio": f"{par.corral_anio:.0f}",
        "rent_corral_eur": num(par.corral_eur),
        "rent_baterias_pct": num(100 * par.baterias_extra), "rent_bateria_eur": num(par.bateria_eur, 2),
        "rent_plataforma_eur": num(round(par.plataforma_eur_anio, -2)), "rent_anio_cambio_app": f"{par.anio_cambio_app:.0f}",
        "rent_simulaciones": num(par.simulaciones), "rent_paso_flota": num(par.paso_flota),
        "rent_flota_max": num(par.flota_max), "rent_paso_estaciones": num(par.paso_estaciones),
        "rent_gestion_personas": num(par.gestion_personas), "rent_gestion_mas": num(par.gestion_personas + 1),
        "rent_flota_tope_gestion": num(par.flota_tope_gestion),
        "rent_gestion_pct": num(100 * partidas.at["Gestión y oficina", "eur_version"] / anual_final),
        "rent_baterias_anual_eur": num(round(partidas.at["Reposición de baterías", "eur_version"], -2)),
        "rent_anclajes_medios": num(final.anclajes / final.estaciones, 1),
        "rent_subida_minuto_pct": num(100 * (par.minuto_roma_eur / par.minuto_piloto_eur - 1)),
    }

    # Frecuencia del rebalanceo (T128).
    fr = leer("movilidad/T128_frecuencias.csv")
    medias = fr.groupby(["cada", "esfuerzo"]).pct_atendidos_cubiertos.mean()
    dia, nunca = fila(fr, cada=1), fila(fr, esfuerzo="nunca")
    sem = fr[fr.cada.eq(7) & fr.esfuerzo.eq("semanal")]
    mejor = sem.loc[sem.n_atendido.idxmax()]
    assert mejor.primera == leer("movilidad/T128_parametros.csv").primera_semanal.item()
    curva_f = leer("movilidad/T128_rediseno_curva.csv")
    est_f = leer("movilidad/T128_rediseno_estaciones.csv")
    bat = leer("movilidad/T128_baterias.csv").set_index("caso")
    cos = leer("movilidad/T128_costes.csv").set_index("version")
    adoptada, rediseno = cos.loc["semanal_red_adoptada"], cos.loc["semanal_rediseno"]
    c |= {f"frec_{cada}_{esfuerzo}_pct": num(v, 1) for (cada, esfuerzo), v in medias.items() if cada > 1}
    c |= {
        "frec_nunca_pct": num(nunca.pct_atendidos_cubiertos, 1), "frec_dia_pct": num(dia.pct_atendidos_cubiertos, 1),
        "frec_sem_noche": mejor.noche, "frec_sem_pct": num(mejor.pct_atendidos_cubiertos, 1),
        "frec_sem_min_pct": num(fr[fr.cada.eq(7)].pct_atendidos_cubiertos.min(), 1),
        "frec_sem_perdidos": num(dia.n_atendido - mejor.n_atendido),
        "frec_sem_puntos": num(dia.pct_atendidos_cubiertos - mejor.pct_atendidos_cubiertos, 1),
        "frec_dia_sin_patinete": num(dia.n_sin_patinete), "frec_sem_sin_patinete": num(mejor.n_sin_patinete),
        "frec_dia_sin_anclaje": num(dia.n_sin_anclaje), "frec_sem_sin_anclaje": num(mejor.n_sin_anclaje),
        "frec_dia_peor_semana": num(dia.peor_semana_pct, 1), "frec_sem_peor_semana": num(mejor.peor_semana_pct, 1),
        "frec_dia_movidos": num(dia.patinetes_movidos), "frec_sem_movidos": num(mejor.patinetes_movidos),
        "frec_dia_movidos_noche": num(dia.patinetes_movidos / len(leer("movilidad/T32_noches.csv"))),
        "frec_dia_km": num(dia.km_rebalanceo), "frec_sem_km": num(mejor.km_rebalanceo),
        "frec_red_anclajes": num(est_f.anclajes_semanal.sum()),
        "frec_red_anclajes_mas": num(est_f.anclajes_semanal.sum() - est_f.anclajes_diario.sum()),
        "frec_red_stock": num(est_f.stock_diseno_semanal.sum()),
        "frec_red_anc_max": num(est_f.anclajes_semanal.max()), "frec_dia_anc_max": num(est_f.anclajes_diario.max()),
        "frec_red_flota_mas": num(curva_f.flota.iloc[-1] - curva_f.flota.iloc[0]),
        "frec_red_flota": num(curva_f.flota.iloc[-1]), "frec_red_pct": num(curva_f.pct_atendidos_cubiertos.iloc[-1], 1),
        "frec_red_400_pct": num(curva_f.pct_atendidos_cubiertos.iloc[0], 1),
        "frec_bat_sin": num(bat.n_sin_bateria.max()),
        "frec_bat_dia": num(bat.at["diario", "salida_p_baja_pct"], 1),
        "frec_bat_sem": num(bat.at["semanal_red_adoptada", "salida_p_baja_pct"], 1),
        "frec_bat_red": num(bat.at["semanal_rediseno", "salida_p_baja_pct"], 1),
        "frec_col_dia": num(bat.at["diario", "colosseo_demanda_kwh"], 2),
        "frec_col_sem": num(bat.at["semanal_red_adoptada", "colosseo_demanda_kwh"], 2),
        "frec_col_red": num(bat.at["semanal_rediseno", "colosseo_demanda_kwh"], 2),
        "frec_col_red_kwh": num(bat[[c_ for c_ in bat if c_.endswith("_red_kwh")]].to_numpy().max()),
        "frec_cos_reparto_k": num(cos.at["diario", "furgonetas_y_personal_eur"] / 1e3),
        "frec_cos_ahorro_k": num(adoptada.ahorro_max_eur / 1e3),
        "frec_cos_ingresos_k": num((cos.at["diario", "ingresos_anio_eur"] - adoptada.ingresos_anio_eur) / 1e3),
        "frec_cos_viajes": num(round(cos.at["diario", "viajes_anio"] - adoptada.viajes_anio, -2)),
        "frec_cos_sem_mejora_k": num(adoptada.saldo_frente_diario_eur / 1e3),
        # Gastos que bajan con los viajes (marketing, pasarela de pago, operarios por viaje y luz).
        "frec_cos_variable_k": num((cos.at["diario", "coste_anual_eur"] - adoptada.coste_anual_eur) / 1e3),
        "frec_cos_red_peor_k": num(-rediseno.saldo_frente_diario_eur / 1e3),
        "frec_cos_red_anual_k": num((rediseno.coste_anual_eur - cos.at["diario", "coste_anual_eur"]) / 1e3),
        "frec_cos_red_inv_k": num((rediseno.inversion_eur - cos.at["diario", "inversion_eur"]) / 1e3),
    }

    # Venta del excedente fotovoltaico (T129).
    rv = leer("estacion_recarga/T129_resumen.csv").set_index("precio")
    precios = leer("estacion_recarga/T129_precios.csv").set_index("precio").eur_mwh
    ev = leer("estacion_recarga/T129_estaciones.csv").precio_equilibrio_eur_mwh
    cv = leer("estacion_recarga/T129_cota.csv").precio_equilibrio_eur_mwh
    colv = leer("estacion_recarga/T129_colosseo.csv").set_index("produccion")
    ps = leer("estacion_recarga/T140_precio_sol.csv").set_index("mes")
    # Partidas del saldo con el precio captado: luz que se deja de comprar y coste de los paneles
    # de la opción que elige cada estación (T109), más la venta.
    elegidas = leer("estacion_recarga/T129_estaciones.csv").query("modulos_captado_2025 > 0")
    cuenta_cap = elegidas.merge(leer("estacion_recarga/T109_opciones.csv"),
                                left_on=["station_id", "modulos_captado_2025", "bateria_kwh_captado_2025"],
                                right_on=["station_id", "modulos", "bateria_kwh"], validate="1:1")
    assert len(cuenta_cap) == rv.at["captado_2025", "estaciones_con_paneles"]
    # En T109 el saldo es el ahorro menos el coste anual de los paneles.
    cuenta_cap["coste_eur"] = cuenta_cap.ahorro_eur - cuenta_cap.saldo_eur
    assert (cuenta_cap.coste_eur - cuenta_cap.coste_fv_anual_eur).abs().max() < 0.01
    assert abs((cuenta_cap.saldo_eur + cuenta_cap.venta_eur_captado_2025).sum() - rv.at["captado_2025", "saldo_eur"]) < 0.01
    coste_cap = (round(rv.at["captado_2025", "venta_eur"]) + round(cuenta_cap.ahorro_eur.sum())
                 - round(rv.at["captado_2025", "saldo_eur"]))
    assert abs(coste_cap - cuenta_cap.coste_eur.sum()) < 1
    c |= {
        "venta_minimo": num(precios["minimo_gse"], 1), "venta_pun": num(precios["pun_2025"], 2),
        "venta_sitio": num(rv.at["minimo_gse", "estaciones_con_sitio"]),
        "venta_minimo_estaciones": num(rv.at["minimo_gse", "estaciones_con_paneles"]),
        "venta_pun_estaciones": num(rv.at["pun_2025", "estaciones_con_paneles"]),
        "venta_pun_modulos": num(rv.at["pun_2025", "modulos"]),
        "venta_pun_mwh": num(rv.at["pun_2025", "vendido_kwh"] / 1e3, 1),
        "venta_pun_ingreso": num(rv.at["pun_2025", "venta_eur"]),
        "venta_pun_saldo": num(rv.at["pun_2025", "saldo_eur"]),
        "venta_eq_min": num(ev.min()), "venta_eq_mediana": num(ev.median()), "venta_eq_max": num(ev.max()),
        "venta_cota_minimo": num(rv.at["minimo_gse", "cota_compensan_de_128"]),
        "venta_cota_pun": num(rv.at["pun_2025", "cota_compensan_de_128"]),
        "venta_cota_eq_max": num(cv.max()),
        "venta_col_kwh": num(colv.at["referencia", "vertido_kwh"]),
        "venta_col_pct": num(colv.at["referencia", "vertido_pct"]),
        "venta_col_baja_kwh": num(colv.at["baja", "vertido_kwh"]),
        "venta_col_min_eur": num(colv.at["referencia", "ingreso_minimo_gse_eur"]),
        "venta_col_pun_eur": num(colv.at["referencia", "ingreso_pun_2025_eur"]),
        "venta_col_baja_min_eur": num(colv.at["baja", "ingreso_minimo_gse_eur"]),
        "venta_cap": num(precios["captado_2025"], 2),
        "venta_cap_menos_pct": num(100 * (1 - precios["captado_2025"] / precios["pun_2025"])),
        "venta_cap_estaciones": num(rv.at["captado_2025", "estaciones_con_paneles"]),
        "venta_cap_modulos": num(rv.at["captado_2025", "modulos"]),
        "venta_cap_mwh": num(rv.at["captado_2025", "vendido_kwh"] / 1e3, 1),
        "venta_cap_ingreso": num(rv.at["captado_2025", "venta_eur"]),
        "venta_cap_saldo": num(rv.at["captado_2025", "saldo_eur"]),
        "venta_cap_ahorro": num(cuenta_cap.ahorro_eur.sum()),
        # Redondeado para que la cuenta de la presentación cuadre con el saldo redondeado.
        "venta_cap_coste": num(coste_cap),
        "venta_col_cap_eur": num(colv.at["referencia", "ingreso_captado_2025_eur"]),
        "venta_zona_media": num(ps.at[0, "zona_media_eur_mwh"], 2),
        "venta_cap_menos_zona_pct": num(100 * (1 - ps.at[0, "zona_captado_eur_mwh"] / ps.at[0, "zona_media_eur_mwh"])),
        "venta_cap_mayo": num(ps.at[5, "zona_captado_eur_mwh"]),
        "venta_media_mayo": num(ps.at[5, "zona_media_eur_mwh"]),
    }
    # Qué estaciones con sitio ponen paneles al precio de las horas de sol, según su sombra.
    sitios = leer("estacion_recarga/T109_estaciones.csv")
    sv = leer("estacion_recarga/T129_estaciones.csv").merge(sitios, on="station_id", validate="1:1")
    pone = sv.modulos_captado_2025 > 0
    assert pone.sum() == rv.at["captado_2025", "estaciones_con_paneles"]
    c |= {
        "venta_sin_paneles": num((~pone).sum()),
        "venta_sin_sitio": num(len(sitios) - len(sv)),
        "venta_sombra_con": num(sv.loc[pone, "sombra_candidata_pct"].median(), 1),
        "venta_sombra_sin": num(sv.loc[~pone, "sombra_candidata_pct"].median(), 1),
        "venta_eq_con": num(sv.loc[pone, "precio_equilibrio_eur_mwh"].median()),
        "venta_eq_sin": num(sv.loc[~pone, "precio_equilibrio_eur_mwh"].median()),
    }

    # Carga en las horas más baratas (T135–T137).
    hb = indicadores("estacion_recarga/T137_resumen.csv")
    hc = leer("estacion_recarga/T137_casos.csv").set_index("caso")
    k = int(hb["horas_central"])
    c |= {
        "hb_criterio": num(hb["criterio_ahorro_min_pct"]), "hb_anio": num(hb["anio_precios"]).replace("\\,", ""),
        "hb_coste_tarifa": num(hb["coste_tarifa_eur_anio"]), "hb_precio_actual": num(hb["precio_actual"]),
        "hb_cota_est_eur": num(hb["cota_estancias_eur"]), "hb_cota_est_pct": num(hb["cota_estancias_pct"], 1),
        "hb_cota_carg_eur": num(hb["cota_cargador_eur"]), "hb_cota_carg_pct": num(hb["cota_cargador_pct"], 1),
        "hb_cota_dia_eur": num(hb["cota_dia_eur"]), "hb_cota_dia_pct": num(hb["cota_dia_pct"], 1),
        "hb_horas": num(k), "hb_en_ventana": num(hb["central_en_ventana_pct"]),
        "hb_precio": num(hb["central_precio"]), "hb_ahorro_eur": num(hb["central_ahorro_eur"]),
        "hb_ahorro_pct": num(hb["central_ahorro_pct"], 1), "hb_soc_min": num(hb["central_soc_min_pct"]),
        "hb_soc_actual": num(hb["actual_soc_min_pct"]), "hb_pend": num(hb["central_pendiente_max_kwh"]),
        "hb_pend_actual": num(hb["actual_pendiente_max_kwh"], 1), "hb_pico": num(hb["central_pico_kw"], 1),
        "hb_pico_actual": num(hb["actual_pico_kw"], 1), "hb_mejor_pct": num(hb["mejor_ahorro_pct"], 1),
        "hb_anio_pct": num(hc.at[f"{k}h_1c_anio", "ahorro_pct"], 1),
        "hb_zona_pct": num(hc.at[f"{k}h_1c_zona", "ahorro_pct"], 1),
        "hb_anio_rech": num(hc.at[f"{k}h_1c_anio", "rechazos_max"]),
    }

    # Cómo trabaja el cargador compartido del diseño, con los modelos A y B (T139).
    cr = leer("estacion_recarga/T139_resumen.csv").set_index("modelo")
    cq = leer("estacion_recarga/T139_cola.csv").set_index("modelo")
    qa = cq.loc["a"]
    assert num(cr.at["a", "soc_min_pct"], 1) == c["carga_ano_soc"], "T139 y T105 no parten del mismo caso"
    c |= {
        "cc_potencia_w": num(cr.at["a", "potencia_cargador_w"]),
        "cc_pico_est_w": num(1000 * cr["pico_estacion_kw_15min"].max()),
        "cc_llegadas": num(qa.llegadas_a_cargar), "cc_al_momento_pct": num(qa.al_momento_pct, 1),
        "cc_esperan_pct": num(qa.esperan_pct, 1), "cc_sin_turno_pct": num(qa.sin_turno_pct, 1),
        "cc_espera_si_media": num(qa.espera_si_esperan_media_min), "cc_espera_si_p95": num(qa.espera_si_esperan_p95_min),
        "cc_espera_max_h": num(qa.espera_max_min / 60, 1), "cc_cola_max": num(qa.cola_max), "cc_espera_tarde_pct": num(qa.espera_16_20_pct),
        "cc_sesion_media": num(qa.sesion_media_min), "cc_ocupacion_media": num(qa.ocupacion_media_pct, 1),
        "cc_ocupacion_max": num(qa.ocupacion_max_pct), "cc_cortadas_pct": num(qa.cortadas_por_alquiler_pct),
        "cc_fig_dia": str(pd.Timestamp(qa.figura_dia).day),
    }
    for m in ("a", "b"):
        c |= {f"cc_soc_{m}": num(cr.at[m, "soc_min_pct"], 2), f"cc_pico_{m}": num(cr.at[m, "pico_red_kw_15min"], 2),
              f"cc_rechazos_{m}": num(cr.at[m, "rechazos_bateria"])}

    # Cuentas con unidades para el tribunal: parámetros, cadena de energía, simultaneidad,
    # modelo B, dimensionado solar y contraste de la cola con M/G/1.
    def val(k: str) -> float:
        return float(c[k].replace("\\,", "").replace(",", "."))

    pat = cfg["patinete"]
    rec = yaml.safe_load((RAIZ.parent / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))
    eta = rec["demanda"]["eta_cargador"]
    p_bat = pat["bateria_wh"] / pat["tiempo_recarga_h"]
    assert abs(p_bat / eta - cr.at["a", "potencia_cargador_w"]) < 1e-9, "Potencia del cargador distinta de la ficha"
    c |= {
        "par_bat_wh": num(pat["bateria_wh"]), "par_bat_v": num(pat["bateria_v"]), "par_bat_ah": num(pat["bateria_ah"]),
        "par_carga_h": num(pat["tiempo_recarga_h"]), "par_p_bat": num(p_bat, 1), "par_eta": num(eta, 2),
        "par_p_red": num(p_bat / eta, 1), "par_wh_km": num(pat["consumo_wh_km"], 1),
        "par_reserva_wh": num(pat["bateria_wh"] * val("consumo_reserva") / 100),
        "par_eta_bajo": num(min(rec["demanda"]["eta_cargador_sensibilidad"]), 2),
        "par_eta_alto": num(max(rec["demanda"]["eta_cargador_sensibilidad"]), 2),
        "par_eta_bajo_mas_pct": num(100 * (eta / min(rec["demanda"]["eta_cargador_sensibilidad"]) - 1)),
        "par_p_red_bajo": num(p_bat / min(rec["demanda"]["eta_cargador_sensibilidad"]), 1),
        # Umbral de 5 puntos de batería de la comparación de políticas (anexo G), en Wh y km.
        "pol_umbral_wh": num(0.05 * pat["bateria_wh"], 1),
        "pol_umbral_km": num(0.05 * pat["bateria_wh"] / pat["consumo_wh_km"], 1),
        "hb_criterio_eur": num(val("hb_coste_tarifa") * val("hb_criterio") / 100),
    }
    kwh_dia_ac = cr.at["a", "kwh_dia_ac"]
    c |= {
        "cadena_red_dia": num(kwh_dia_ac, 2), "cadena_feb": num(kwh_dia_ac * 28),
        "cadena_anual_factor": num(365 / 28, 2), "cadena_anual": num(kwh_dia_ac * 365),
        "simultaneidad": num(cr.at["a", "pico_red_kw_15min"] / cr.at["a", "potencia_instalada_kw"], 2),
    }
    fb = yaml.safe_load((RAIZ.parent / "consumo/config.yaml").read_text(encoding="utf-8"))["modelo_b"]
    central = fb["escenarios"]["central"]
    c |= {
        "mb_masa": num(pat["masa_kg"] + fb["masa_usuario_kg"], 1), "mb_masa_pat": num(pat["masa_kg"], 1),
        "mb_masa_usuario": num(fb["masa_usuario_kg"]), "mb_g": num(fb["gravedad_m_s2"], 2),
        "mb_crr": num(central["crr"], 3), "mb_cda": num(central["cda_m2"], 2),
        "mb_rho": num(fb["densidad_referencia_kg_m3"], 3), "mb_eta_t": num(fb["eta_traccion"], 2),
        "mb_eta_d": num(fb["eta_descarga"], 2), "mb_aux": num(fb["potencia_auxiliar_w"]),
    }
    c["red_sep_max"] = num(val("red_radio") * math.sqrt(3))
    pv_feb = val("rec_modulo_w") / 1000 * val("rec_feb_ac")
    dia_col = val("carga_colosseo_kwh") / 28
    # Días de autonomía de la fórmula de los equipos aislados, N = C·DoD·η/E. La energía útil ya
    # lleva la profundidad de descarga; η es el rendimiento de descarga del balance, √(ida y vuelta).
    eta_desc = math.sqrt(rec["balance"]["rendimiento_ida_vuelta"])
    contraste = leer("estacion_recarga/T53_contraste.csv").set_index("serie").loc["pvgis_largo_plazo"]
    sd_pct = 100 * contraste.feb_sd_entre_anos / contraste.feb_kwh_kwp
    c |= {
        "dim_pv_feb": num(pv_feb, 1), "dim_pv_veces": num(pv_feb / val("carga_colosseo_kwh")),
        "dim_dia_kwh": num(dia_col, 2), "dim_eta_desc": num(eta_desc, 2),
        "dim_dias_bat": num(val("rec_t55_bat_util") * eta_desc / dia_col),
        "dim_dias_total": num(val("rec_t58_total") * eta_desc / dia_col),
        "rec_pvgis_sd": num(contraste.feb_sd_entre_anos, 1),
        "rec_pvgis_sd_pct": num(sd_pct, 1),
        # El caso de poco sol quita un 40 % a la producción de PVWatts. Se compara con la variación
        # relativa de un año a otro de PVGIS para no mezclar el nivel medio de las dos fuentes.
        "rec_baja_kwh": num(rec["diseno"]["produccion_baja"] * val("rec_feb_ac"), 1),
        "rec_baja_sd": num(100 * (1 - rec["diseno"]["produccion_baja"]) / sd_pct, 1),
    }
    mg = leer("estacion_recarga/T139_mg1.csv").set_index("alcance")
    for clave, alcance in (("est", "estacion_mas_cola"), ("red", "red")):
        f = mg.loc[alcance]
        c |= {f"mg1_{clave}_lambda": num(f.llegadas_por_hora, 2), f"mg1_{clave}_s": num(f.servicio_medio_min),
              f"mg1_{clave}_cv": num(f.servicio_cv, 2), f"mg1_{clave}_rho": num(f.ocupacion_rho, 2),
              f"mg1_{clave}_wq": num(f.espera_mg1_min, 1), f"mg1_{clave}_sim": num(f.espera_simulada_min, 1)}

    # Alternativa con menos anclajes (T147): misma red, flota y carga, otro cuantil.
    r147 = leer("movilidad/T147_resultados.csv").set_index(["escenario", "red"])
    ctl147 = leer("movilidad/T147_control.csv")
    dem147 = leer("movilidad/T147_demanda.csv")
    per147 = leer("movilidad/T147_periodos.csv")
    eco147 = leer("movilidad/T147_economia.csv").set_index("red")
    # El cuantil de la alternativa solo está en el programa que la simula.
    arbol = ast.parse((RAIZ.parent / "movilidad/alternativa_anclajes.py").read_text(encoding="utf-8"))
    cuantiles = next(ast.literal_eval(n.value) for n in arbol.body if isinstance(n, ast.Assign)
                     and getattr(n.targets[0], "id", "") == "CUANTILES")
    fb, fa = r147.loc[("febrero", "base")], r147.loc[("febrero", "alternativa")]
    assert num(fb.n_atendido) == c["asig_atendidos"] and num(fb.anclajes) == c["inv_anclajes"], \
        "T147 no parte del diseño de la memoria"
    assert num(cuantiles["base"], 1) == c["inv_q"]
    sin_reparto = fila(ctl147, stock="base", plazas="alternativa", limite=int(cfg["movilidad"]["rebalanceo_base_patinetes_dia"]))
    meses = per147[(per147.escenario == "plana") & (per147.periodo == "mes")].pivot(
        index="numero", columns="red", values="servicio_pct")
    fallan = [NOMBRES_MES[m - 1] for m in meses.index[meses["alternativa"] < 95]]
    c |= {
        "alt_q": num(cuantiles["alternativa"], 2),
        "alt_anclajes": num(fa.anclajes),
        "alt_menos": num(fb.anclajes - fa.anclajes),
        "alt_menos_pct": num(100 * (1 - fa.anclajes / fb.anclajes), 1),
        "alt_viajes_menos": num(fb.n_atendido - fa.n_atendido),
        "alt_margen": num(fa.margen_viajes), "alt_margen_diseno": num(fb.margen_viajes),
        "alt_sin_reparto": num(sin_reparto.n_atendido),
        "alt_semillas": num(dem147.semilla.nunique()),
        "alt_meses_cumple": num((meses["alternativa"] >= 95).sum()),
        "alt_meses_cumple_diseno": num((meses["base"] >= 95).sum()),
        "alt_meses_fallo": " y ".join(fallan) if len(fallan) < 3 else ", ".join(fallan[:-1]) + " y " + fallan[-1],
        "alt_ingresos_menos": num(eco147.at["base", "ingresos_eur"] - eco147.at["alternativa", "ingresos_eur"]),
        "alt_costes_menos": num(eco147.at["base", "costes_eur"] - eco147.at["alternativa", "costes_eur"]),
        "alt_umbral": num(eco147.at["alternativa", "umbral_anual_por_plaza_eur"], 2),
    }

    # T155. La partida de las estaciones ya contiene los anclajes.
    partidas = leer("movilidad/T118_coste_sistema.csv")
    patinetes = partidas.loc[partidas.partida.eq("Patinetes"), "eur"].item()
    reposicion = partidas.loc[partidas.partida.eq("Reposición de patinetes"), "eur"].item()
    equipo = sistema.estaciones_eur + patinetes
    disponible = sistema.ingresos_anio_eur - reposicion
    metas = leer("movilidad/T155_umbrales.csv").set_index("plazo")
    pruebas = leer("movilidad/T155_demanda.csv")
    medias = pruebas.groupby("escenario").mean(numeric_only=True)
    piloto = medias.loc["piloto"]
    operacion = medias.loc["meta_0"]
    c |= {
        "eq_equipo": num(equipo), "eq_ingreso": num(sistema.ingresos_anio_eur),
        "eq_bruto": num(equipo / sistema.ingresos_anio_eur, 2),
        "eq_disponible": num(disponible), "eq_renovacion": num(equipo / disponible, 2),
        "eq_margen": num(metas.at[0, "margen_eur"], 2),
        "eq_replicas": num(pruebas.escenario.eq("meta_0").sum()),
        "eq_servicio_inicial": num(piloto.pct_atendidos_total, 2),
        "eq_meta": num(metas.at[0, "atendidos"]), "eq_solicitudes": num(metas.at[0, "solicitudes"]),
        "eq_deficit": num(-operacion.saldo_eur),
        "eq_sin_pat": num(operacion.n_sin_patinete), "eq_sin_plaza": num(operacion.n_sin_anclaje),
        "eq_sin_bateria": num(operacion.n_sin_bateria, 1),
        "eq_cobertura": num(100 * operacion.cubiertas / operacion.solicitudes, 2),
        "eq_servicio": num(operacion.pct_atendidos_cubiertos, 2),
        "eq_adicional": num(100 * (metas.at[0, "factor"] - 1), 1),
        "eq_anualidad_20": num(sistema.inversion_eur / 20),
        "eq_anualidad_10": num(sistema.inversion_eur / 10),
        "eq_presupuesto_20": num(disponible - equipo / 20),
    }

    for plazo in (0, 20, 10):
        limite = sistema.inversion_eur / plazo if plazo else 0
        superan = medias[medias.saldo_eur.ge(limite)].sort_values("factor")
        if superan.empty:
            raise ValueError(f"T155: ningún nivel cubre el objetivo a {plazo} años. Revisar el anexo.")
        caso = superan.iloc[0]
        c[f"eq_factor_{plazo}"] = num(caso.factor, 1)
        c[f"eq_pct_{plazo}"] = num(caso.pct_atendidos_cubiertos, 1)
        if plazo == 0:
            saldos = pruebas.loc[pruebas.escenario == caso.name, "saldo_eur"]
            c["eq_veces_0"] = num(saldos.ge(limite).sum())
            c["eq_tarifa_cruce"] = num(caso.ingresos_eur / caso.atendidos_anio, 2)

    # T156. La red crece con la demanda para no bajar del objetivo de servicio. El anexo dice que
    # el mejor rebalanceo es el del diseño y que la mitad no llega; que con la tarifa del piloto
    # ningún nivel cubre gastos y que con los recortes y la tarifa de Roma sí, y recupera la
    # inversión en veinte años salvo si cada estación costara en proporción a sus anclajes.
    rd_ens = leer("movilidad/T156_ensayos.csv")
    rd = leer("movilidad/T156_mejor.csv")
    rd_pub, rd_rec, rd_roma = (rd[rd.costes.eq(k)].set_index("factor").sort_index()
                               for k in ("publicado", "recortes", "roma"))
    viables = rd_ens.groupby(["factor", "rebalanceo"]).viable.first().unstack()
    if not (rd.rebalanceo.eq("diseno").all() and not viables["mitad"].any()
            and viables[["diseno", "doble"]].all().all()):
        raise ValueError("T156: cambia qué rebalanceo conviene o cuál llega al objetivo. Revisar el anexo.")
    rd_lim = leer("movilidad/T156_umbrales.csv").set_index(["costes", "meta"]).factor
    alcanzados = [("roma", "equilibrio"), ("roma", "veinte_anios")]
    if rd_lim.drop(alcanzados).notna().any() or rd_lim[alcanzados].isna().any():
        raise ValueError("T156: cambia qué caso cubre gastos o recupera la inversión. Revisar el anexo.")
    meseta_desde = 3.5
    meseta = -rd_rec.saldo_recortes_eur[rd_rec.index >= meseta_desde]
    if not (rd_pub.saldo_publicado_eur.is_monotonic_decreasing and meseta.max() / meseta.min() < 1.15
            and -rd_rec.saldo_recortes_eur.iloc[0] < meseta.min()):
        raise ValueError("T156: cambia cómo crece el déficit con la demanda. Revisar el anexo.")
    flotas = rd_ens[rd_ens.viable].groupby(["factor", "rebalanceo"]).flota_diseno.first().unstack()
    ahorro_doble = flotas.diseno - flotas.doble
    rd_min, rd_max = rd_pub.iloc[0], rd_pub.iloc[-1]
    assert rd_min.name == 1
    # Patinetes por cada 100 viajes atendidos al día: dice si la flota crece menos que la demanda.
    por_viaje = 100 * rd_pub.flota_diseno / (rd_pub.n_atendido / 28)
    base_anio = rd_min.solicitudes * 365 / 28
    eq_roma = rd_lim[("roma", "equilibrio")]
    nivel = rd_roma.loc[(rd_roma.index.to_series() - eq_roma).abs().idxmin()]
    roma_max = rd_roma.iloc[-1]
    anios_prop = roma_max.inversion_prop_roma_eur / roma_max.saldo_roma_eur
    assert anios_prop > 20
    c |= {
        "rd_factor_max": num(rd_max.name), "rd_niveles": num(len(rd_pub)),
        "rd_pruebas": num(rd_ens.query("factor > 1").semilla.nunique()),
        "rd_flota_1": num(rd_min.flota_diseno), "rd_flota_max": num(rd_max.flota_diseno),
        "rd_anclajes_max": num(rd_max.anclajes_diseno),
        "rd_anclajes_est_max": num(rd_max.anclajes_diseno / 128),
        "rd_solicitudes_max": num(round(rd_max.solicitudes * 365 / 28, -4)),
        "rd_por_viaje_min": num(por_viaje.min()), "rd_por_viaje_max": num(por_viaje.max()),
        "rd_vpd_min": num(rd_pub.viajes_patinete_dia.min(), 2), "rd_vpd_max": num(rd_pub.viajes_patinete_dia.max(), 2),
        "rd_doble_min": num(ahorro_doble.min()), "rd_doble_max": num(ahorro_doble.max()),
        "rd_deficit_pub_1": num(-rd_min.saldo_publicado_eur / 1e3), "rd_deficit_pub_max": num(-rd_max.saldo_publicado_eur / 1e3),
        "rd_deficit_rec_1": num(-rd_min.saldo_recortes_eur / 1e3),
        "rd_meseta_min": num(meseta.min() / 1e3), "rd_meseta_max": num(meseta.max() / 1e3),
        "rd_meseta_desde": num(meseta_desde, 1),
        "rd_tarifa_pub_min": num(rd_pub.tarifa_equilibrio_publicado.min(), 2),
        "rd_tarifa_pub_max": num(rd_pub.tarifa_equilibrio_publicado.max(), 2),
        "rd_tarifa_rec_min": num(rd_pub.tarifa_equilibrio_recortes.min(), 2),
        "rd_tarifa_rec_max": num(rd_pub.tarifa_equilibrio_recortes.max(), 2),
        "rd_roma_veces": num((rd_roma.ingresos_roma_eur / rd_roma.ingresos_eur).mean(), 2),
        "rd_roma_eq": num(eq_roma, 1), "rd_roma_eq_solicitudes": num(round(eq_roma * base_anio, -4)),
        "rd_roma_nivel": num(nivel.name), "rd_roma_nivel_flota": num(nivel.flota_diseno),
        "rd_roma_nivel_anclajes": num(nivel.anclajes_diseno),
        "rd_roma_nivel_est": num(nivel.anclajes_diseno / 128),
        "rd_roma_nivel_veces": num(nivel.anclajes_diseno / rd_min.anclajes_diseno, 1),
        "rd_roma_20": num(rd_lim[("roma", "veinte_anios")], 1),
        "rd_roma_saldo_max": num(roma_max.saldo_roma_eur / 1e3),
        "rd_roma_anios_max": num(roma_max.inversion_roma_eur / roma_max.saldo_roma_eur, 1),
        "rd_roma_prop_max": num(anios_prop),
    }

    # Cota de una red colocada para captar más sol, vendiendo el excedente (T129, T117 y T147).
    # Cada estación tendría un panel sin sombra y los demás que caben en la marquesina; el primero
    # ya cubre toda su demanda con sol, así que los otros solo venden.
    cota_sol = leer("estacion_recarga/T129_cota.csv")
    precio_sol = leer("estacion_recarga/T129_precios.csv").set_index("precio").eur_mwh["captado_2025"]
    coste_panel = leer("estacion_recarga/T117_resumen.csv").iloc[0].coste_anual_panel_eur
    assert (cota_sol.demanda_con_sol_kwh < cota_sol.produccion_kwh).all()
    extra = int(t52.modulos_marquesina_minima) - 1
    margen_extra = cota_sol.produccion_kwh * precio_sol / 1000 - coste_panel
    total_sol = (cota_sol.beneficio_max_captado_2025_eur - coste_panel).sum() + extra * margen_extra.sum()
    # Lo que pierde el sistema por cada viaje que deja de atender, con los costes de T118.
    neto_viaje = ((eco147.at["base", "ingresos_eur"] - eco147.at["alternativa", "ingresos_eur"])
                  - (eco147.at["base", "costes_eur"] - eco147.at["alternativa", "costes_eur"])) \
        / ((fb.n_atendido - fa.n_atendido) * 365 / 28)
    viajes_sol = total_sol / neto_viaje
    t118 = leer("movilidad/T118_resumen.csv").iloc[0]
    saldo_sistema, sistema_ingresos = t118.saldo_anio_eur, t118.ingresos_anio_eur
    c |= {
        "sol_prod_min": num(cota_sol.produccion_kwh.min()), "sol_prod_max": num(cota_sol.produccion_kwh.max()),
        "sol_paneles_extra": num(extra),
        "sol_margen_extra": num(margen_extra.mean()),
        "sol_total": num(round(total_sol, -2)),
        "sol_viaje_neto": num(neto_viaje, 2),
        "sol_viajes": num(round(viajes_sol, -2)),
        "sol_viajes_pct": num(100 * viajes_sol / (fb.n_atendido * 365 / 28), 1),
        "sol_deficit_pct": num(100 * total_sol / -saldo_sistema, 1),
    }

    # Comunidad energética (T152) y patrocinio como el de Citi Bike, que cubre un 10 % de los
    # ingresos según Streetsblog NYC (26/05/2023).
    cer = leer("estacion_recarga/T152_comunidad.csv").set_index("caso")
    assert cer.at["solo_venta", "modulos"] == rv.at["captado_2025", "modulos"]
    c |= {
        "cer_premio": num(cer.at["comunidad", "premio_eur_mwh"]),
        "cer_valorizacion": num(cer.at["comunidad", "valorizacion_eur_mwh"], 2),
        "cer_precio": num(cer.at["comunidad", "eur_mwh"]),
        "cer_estaciones": num(cer.at["comunidad", "estaciones_con_paneles"]),
        "cer_modulos": num(cer.at["comunidad", "modulos"]),
        "cer_mwh": num(cer.at["comunidad", "vertido_kwh"] / 1e3, 1),
        "cer_saldo": num(round(cer.at["comunidad", "saldo_eur"], -2)),
        "cer_deficit_pct": num(100 * cer.at["comunidad", "saldo_eur"] / -saldo_sistema, 1),
        "patrocinio_pct": num(PATROCINIO_CITI_PCT),
        "patrocinio_k": num(PATROCINIO_CITI_PCT / 100 * sistema_ingresos / 1e3),
    }
    return c


# --- Tablas ------------------------------------------------------------------------------

REGLAS = {"tt_largo": "Duración mayor de 2 h", "vel_alta": "Velocidad mayor de 25 km/h",
          "tt_corto": "Duración menor de 60 s", "dis_corta": "Distancia menor de 100 m",
          "vel_baja": "Velocidad menor de 2 km/h"}


def tabla_embudo() -> str:
    t = leer("exploracion/T10_embudo.csv")
    filas = [r"Viajes del fichero original & & " + num(t["quedan"].iloc[0]) + r" \\",
             r"Nulos, duplicados, incoherencias, fuera de zona y solapes & 0 & " + num(t["quedan"].iloc[0]) + r" \\"]
    for _, f in t[t["regla"].isin(REGLAS)].iterrows():
        filas.append(f"{REGLAS[f['regla']]} & {num(f['excluidos'])} & {num(f['quedan'])} \\\\")
    return "\n".join(filas) + FIN_TABLA


# Las tablas generadas terminan en \bottomrule: un \input seguido de una regla dentro de un
# tabular da el error «Misplaced \noalign».
FIN_TABLA = "\n\\bottomrule\n"


def tabla_estaciones() -> str:
    t = leer("exploracion/T13_estaciones_orden_magnitud.csv")
    radios = leer("exploracion/T15_radios_acceso.csv").set_index("radio_m")
    filas = []
    for r, g in t.groupby("radio_m"):
        g = g.set_index("cuota_pct")
        rango = f"{num(g.loc[80, 'estaciones_orden_magnitud'])}--{num(g.loc[95, 'estaciones_orden_magnitud'])}"
        lo = math.floor(0.8 * g.loc[80, "estaciones_orden_magnitud"])
        hi = math.ceil(1.2 * g.loc[95, "estaciones_orden_magnitud"])
        papel = "sensibilidad" if r == 400 else "barrido"
        filas.append(f"{r} & {papel} & {num(radios.loc[r, 'pct_t_pie_supera_viaje_medio'], 1)} & "
                     f"{num(radios.loc[r, 'pct_dis_le_2R'], 1)} & {rango} & {num(lo)}--{num(hi)} \\\\")
    return "\n".join(filas) + FIN_TABLA


def tabla_acogida() -> str:
    disenos = leer("movilidad/T90_comparacion.csv")
    etiquetas = {"r300": "300 m en recta", "r400": "400 m en recta", "r500": "500 m en recta",
                 "x25": "Relativo (2,5 veces), pie estimado"}
    filas = []
    for f in disenos.itertuples(index=False):
        filas.append(
            f"{etiquetas[f.criterio]} & {num(f.estaciones)} & {num(f.pct_cubiertas, 2)}"
            f" & {num(f.atendidos)} & {num(f.flota)} & {num(f.anclajes)}"
            f" & {num(f.kwh_dia_bateria, 2)}" + r" \\"
        )
    return "\n".join(filas) + FIN_TABLA


def tabla_peatonal() -> str:
    filas = []
    etiquetas = {"r300": "300 m a pie", "r400": "400 m a pie", "r500": "500 m a pie",
                 "x25": "Relativo (2,5 veces), a pie"}
    for criterio, t in leer("movilidad/T99_comparacion.csv").groupby("criterio", sort=False):
        g = t.set_index("escenario")
        v = g.drop(index=["T86", "128"]).iloc[0]
        filas.append(
            f"{etiquetas[criterio]} & {num(g.at['T86', 'pct_cubiertas'], 2)}"
            f" & {num(g.at['128', 'pct_cubiertas'], 2)} & {num(v.estaciones)}"
            f" & {num(v.pct_cubiertas, 2)} & {'Sí' if v.cumple_objetivo else 'No'}" + r" \\"
        )
    return "\n".join(filas) + FIN_TABLA


def tabla_operacion_peatonal() -> str:
    filas = []
    etiquetas = {
        "actual_300_recta": "Actual, 300 m en recta",
        "actual_500_pie": "Actual, 500 m a pie",
        "actual_500_dimensionada": "Actual, 500 m a pie, redimensionada",
        "t99_102_500_dimensionada": "Rediseño, 500 m a pie",
    }
    for f in leer("movilidad/T100_comparacion.csv").itertuples(index=False):
        filas.append(
            f"{etiquetas[f.escenario]} & {num(f.estaciones)} & {num(f.flota)} & {num(f.anclajes)}"
            f" & {num(f.cubiertas)} & {num(f.n_atendido)} & {num(f.pct_atendidos_cubiertos, 2)}" + r" \\"
        )
    return "\n".join(filas) + FIN_TABLA


def tabla_stock_dia() -> str:
    etiquetas = {
        "actual_300_recta": "Actual, 300 m en recta",
        "actual_500_dimensionada": "Actual, 500 m a pie",
        "t99_102_500_dimensionada": "Rediseño, 500 m a pie",
    }
    datos = leer("movilidad/T85_comparacion.csv").set_index(["escenario", "politica"])
    filas = []
    for escenario, etiqueta in etiquetas.items():
        fijo, doble = (datos.loc[(escenario, p)] for p in ("unico", "por_tipo"))
        valores = [f"{num(fijo[k])} $\\to$ {num(doble[k])}" for k in (
            "flota", "anclajes", "n_atendido", "patinetes_movidos", "km_rebalanceo")]
        filas.append(" & ".join([etiqueta, *valores]) + r" \\")
    return "\n".join(filas) + FIN_TABLA


def tabla_alternativas() -> str:
    """Una fila por alternativa medida: qué recursos pide y cuántos viajes atiende."""
    esc = leer("movilidad/T95_escenarios.csv").set_index("id")
    eco = leer("movilidad/T101_beneficio.csv").set_index("opcion")
    t105 = leer("estacion_recarga/T105_resumen.csv").query("escenario == 'febrero'").set_index("politica")

    def de_t95(etiqueta, clave):
        f = esc.loc[clave]
        return (etiqueta, f.estaciones, f.flota, f.anclajes, f.cargadores, f.atendidos,
                100 * f.atendidos / f.cubiertas)

    # Redes con el cargador compartido ya simulado (T102): mismos viajes con menos cargadores.
    t102 = leer("movilidad/T102_comparacion.csv").query("periodo == 'febrero' and politica == 'ajustada'").set_index("escenario")

    def de_t101(etiqueta, clave, compartido=False):
        f = eco.loc[clave]
        cargadores, red = f.cargadores, clave.split(":")[0]
        if compartido and red in t102.index:
            assert int(t102.at[red, "n_atendido"]) == int(f.n_atendido), red
            cargadores = t102.at[red, "cargadores"]
        return (etiqueta, f.estaciones, f.flota, f.anclajes, cargadores, f.n_atendido,
                f.pct_atendidos_cubiertos)

    ref = esc.loc["r300-recta-compartido"]

    def carga(etiqueta, politica):
        f = t105.loc[politica]
        return (etiqueta, ref.estaciones, ref.flota, ref.anclajes, f.cargadores,
                f.n_atendido, f.pct_atendidos_cubiertos)

    grupos = [
        ("Flota", [carga("Elegida, cargador compartido", "compartidos"),
                   de_t101("Mínima, reparto reajustado", "recta_r300_referencia:fijo"),
                   de_t95("350, reparto de la elegida", "r300-recta-compartido-f350"),
                   de_t95("300, reparto de la elegida", "r300-recta-compartido-f300")]),
        ("Carga", [de_t95("Un cargador cada 4 anclajes", "r300-recta-c4"),
                   carga("Un cargador por anclaje", "anclaje")]),
        ("Cobertura", [de_t101("84 \\% a 500 m a pie", "pie_r500_84:fijo", True),
                       de_t101("90 \\% a 500 m a pie", "pie_r500_90:fijo", True),
                       de_t101("95 \\% a 500 m a pie", "pie_r500_95:fijo", True)]),
    ]
    filas = []
    for i, (grupo, lista) in enumerate(grupos):
        if i:
            filas.append(r"\midrule")
        for j, (etiqueta, k, flota, anclajes, cargadores, atendidos, pct) in enumerate(lista):
            filas.append(f"{grupo if j == 0 else ''} & {etiqueta} & {num(k)} & {num(flota)} & {num(anclajes)}"
                         f" & {num(cargadores)} & {num(atendidos)} & {num(pct, 1)}" + r" \\")
    return "\n".join(filas) + FIN_TABLA


def tablas_anexo_solar() -> dict[str, str]:
    meses = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
             "Septiembre", "Octubre", "Noviembre", "Diciembre")
    mensual = leer("estacion_recarga/T109_mensual.csv").sort_values("mes")
    actividad = [
        (meses[r.mes - 1], num(r.red_kwh, 2), num(r.pico_red_kw, 2), num(r.coste_eur, 2))
        for r in mensual.itertuples()
    ]
    actividad.append((
        r"\textbf{Total anual}", num(mensual.red_kwh.sum(), 2), num(mensual.pico_red_kw.max(), 2),
        num(mensual.coste_eur.sum(), 2),
    ))
    muestra = leer("estacion_recarga/T107_contraste.csv")
    contraste = (
        (r"\texttt{" + r.station_id + "}", num(r.pvwatts_kwh_kwp, 1), num(r.pvgis_kwh_kwp, 1),
         num(r.diferencia_pct, 1))
        for r in muestra.itertuples()
    )
    return {
        nombre: "\n".join(" & ".join(valores) + r" \\" for valores in filas) + FIN_TABLA
        for nombre, filas in (
            ("tabla_solar_mensual", actividad),
            ("tabla_solar_contraste", contraste),
        )
    }


def tablas_coste_sistema() -> dict[str, str]:
    """Inversión y coste anual (T118). El título del primer bloque va en la memoria, porque un
    \\multicolumn no puede ser lo primero que lee un \\input dentro de una tabla."""
    partidas = leer("movilidad/T118_coste_sistema.csv")
    lineas = []
    for tipo in ("inversion", "anual"):
        t = partidas[partidas.tipo.eq(tipo)]
        if tipo == "anual":
            lineas += [r"\midrule", r"\multicolumn{3}{@{}l}{\textbf{Coste anual}} \\"]
        for r in t.itertuples():
            rango = "" if r.eur_bajo == r.eur_alto else f" ({num(r.eur_bajo)}--{num(r.eur_alto)})"
            lineas.append(f"{r.partida} & {num(r.eur)}{rango} & {r.fuente} " + r"\\")
        lineas.append(r"\textit{Total} & \textit{" + num(t.eur.sum()) + r"} & \\")
    return {"tabla_coste_sistema": "\n".join(lineas) + FIN_TABLA}


VERSIONES = {"actual": "Diseño elegido", "publicado": "Costes publicados",
             "vida": "+ patinete de tres años", "plataforma": "+ app de plataforma",
             "tarifa": "+ tarifa de Roma", "corrales": "+ corrales sin anclajes",
             "servicio": "Más servicio sin pérdidas"}


PARTIDA_MIN_EUR = 30_000


def tablas_rentabilidad() -> dict[str, str]:
    """Versiones del sistema y partidas de la versión rentable (T127). Euros en miles."""
    esc = leer("movilidad/T127_escenarios.csv").set_index("capa")
    assert list(esc.index) == list(VERSIONES), "Faltan versiones en la tabla"
    versiones = []
    for capa, etiqueta in VERSIONES.items():
        r = esc.loc[capa]
        anios = num(r.anios_recuperar, 1) if r.anios_recuperar > 0 else "--"
        if capa == "servicio":
            versiones.append(r"\midrule")
        versiones.append(" & ".join([
            etiqueta, num(r.estaciones), num(r.flota), num(r.pct_viajes_elegibles),
            num(r.inversion_eur / 1e3), num(r.coste_anual_eur / 1e3), num(r.ingresos_anio_eur / 1e3),
            num(r.saldo_anio_eur / 1e3), anios, num(r.minuto_equilibrio_eur, 2)]) + r" \\")
    partidas = leer("movilidad/T127_partidas.csv")
    lineas = []
    for tipo in ("inversion", "anual"):
        t = partidas[partidas.tipo.eq(tipo)]
        if tipo == "anual":
            lineas += [r"\midrule", r"\multicolumn{4}{@{}l}{\textbf{Coste anual}} \\"]
        # Solo se detallan las partidas que cambian al menos PARTIDA_MIN_EUR; el resto va sumado.
        cambio = (t.eur_adoptado.fillna(0) - t.eur_version.fillna(0)).abs()
        for r in t[cambio >= PARTIDA_MIN_EUR].itertuples():
            a, b = ("--" if pd.isna(v) else num(v / 1e3, 1) for v in (r.eur_adoptado, r.eur_version))
            lineas.append(f"{r.partida} & {a} & {b} & {r.fuente} " + r"\\")
        resto = t[cambio < PARTIDA_MIN_EUR]
        lineas.append(f"Otras {len(resto)} partidas & {num(resto.eur_adoptado.sum() / 1e3, 1)} & "
                      f"{num(resto.eur_version.sum() / 1e3, 1)} & Varias " + r"\\")
        lineas.append(r"\textit{Total} & \textit{" + num(t.eur_adoptado.sum() / 1e3, 1) + r"} & \textit{"
                      + num(t.eur_version.sum() / 1e3, 1) + r"} & \\")
    return {"tabla_rentabilidad": "\n".join(versiones) + FIN_TABLA,
            "tabla_rentabilidad_partidas": "\n".join(lineas) + FIN_TABLA}


VERSIONES_FRECUENCIA = {"diario": "Cada noche, red adoptada", "semanal_red_adoptada": "Semanal, red adoptada",
                        "semanal_rediseno": "Semanal, rediseño"}
PRECIOS_VENTA = {"sin_venta": "Sin venta (anexo~\\ref{anx:solar-red})", "minimo_gse": "Mínimo garantizado del GSE, 2026",
                 "captado_2025": "Precio con sol, Centro-Sur 2025", "pun_2025": "PUN medio de 2025"}


def tablas_frecuencia() -> dict[str, str]:
    """Rebalanceo cada varias noches (T128): medias sobre las noches de inicio y versiones semanales."""
    fr = leer("movilidad/T128_frecuencias.csv")
    filas = []
    for (cada, _), t in fr.groupby(["cada", "esfuerzo"], sort=False):
        etiqueta = {0: "Nunca", 1: "Cada noche"}.get(cada, f"Cada {cada} noches")
        p = t.pct_atendidos_cubiertos
        rango = "--" if len(t) == 1 else f"{num(p.min(), 1)}--{num(p.max(), 1)}"
        filas.append(" & ".join([
            etiqueta, num(t.rebalanceo_max.iloc[0]), num(p.mean(), 1), rango, num(t.peor_semana_pct.min(), 1),
            num(t.n_sin_patinete.mean()), num(t.n_sin_anclaje.mean()), num(t.patinetes_movidos.mean()),
            num(t.km_rebalanceo.mean())]) + r" \\")
    bat = leer("movilidad/T128_baterias.csv").set_index("caso")
    cos = leer("movilidad/T128_costes.csv").set_index("version")
    versiones = []
    for clave, etiqueta in VERSIONES_FRECUENCIA.items():
        b, k = bat.loc[clave], cos.loc[clave]
        frente = "--" if clave == "diario" else num(k.saldo_frente_diario_eur / 1e3)
        versiones.append(" & ".join([
            etiqueta, num(k.anclajes), num(k.flota), num(k.pct_atendidos_cubiertos, 1), num(b.n_sin_bateria),
            num(b.salida_p_baja_pct, 1), num(b.colosseo_demanda_kwh, 2), num(k.saldo_anio_eur / 1e3), frente]) + r" \\")
    return {"tabla_frecuencia": "\n".join(filas) + FIN_TABLA,
            "tabla_frecuencia_versiones": "\n".join(versiones) + FIN_TABLA}


def tabla_venta() -> dict[str, str]:
    """Paneles en las estaciones conectadas cuando se vende el excedente (T129)."""
    rv = leer("estacion_recarga/T129_resumen.csv").set_index("precio")
    assert list(rv.index) == list(PRECIOS_VENTA), "Faltan precios en la tabla"
    filas = []
    for clave, etiqueta in PRECIOS_VENTA.items():
        r = rv.loc[clave]
        precio = "--" if clave == "sin_venta" else num(r.eur_mwh, 1 if clave == "minimo_gse" else 2)
        filas.append(" & ".join([
            etiqueta, precio, num(r.estaciones_con_paneles), num(r.modulos), num(r.vendido_kwh / 1e3, 1),
            num(r.venta_eur), num(r.saldo_eur)]) + r" \\")
    return {"tabla_venta": "\n".join(filas) + FIN_TABLA}


def tabla_horas_baratas() -> dict[str, str]:
    """Casos de la carga en las horas más baratas con los precios centrales (T137)."""
    t = leer("estacion_recarga/T137_casos.csv").query("precios == 'central'")
    filas = []
    for r in t.itertuples():
        if r.caso == "actual":
            nombre, horas = "Al llegar (diseño actual)", "--"
        else:
            partes = r.caso.split("_")
            horas = partes[0].removesuffix("h")
            nombre = f"{partes[1].removesuffix('c')} por estación"
            if len(partes) > 2:
                nombre += f", reserva de {partes[2].removeprefix('listos')}"
        filas.append(" & ".join([
            horas, nombre, num(r.cargadores), num(r.atendidos_min_pct, 2), num(r.rechazos_max), num(r.soc_min_pct, 1),
            "--" if r.caso == "actual" else num(r.en_ventana_pct), num(r.precio_pagado),
            "--" if r.caso == "actual" else num(r.ahorro_eur_anio), "--" if r.caso == "actual" else num(r.ahorro_pct, 1)]) + r" \\")
    return {"tabla_horas_baratas": "\n".join(filas) + FIN_TABLA}


def tabla_anclajes() -> dict[str, str]:
    """Diseño de 978 anclajes frente a la alternativa de T147, en febrero y con más demanda."""
    r = leer("movilidad/T147_resultados.csv").query("escenario == 'febrero'").set_index("red")
    d = leer("movilidad/T147_demanda.csv")
    p = leer("movilidad/T147_periodos.csv").query("escenario == 'plana' and periodo == 'mes'")
    filas = [("Anclajes", lambda k: num(r.at[k, "anclajes"])),
             ("Viajes atendidos", lambda k: num(r.at[k, "n_atendido"])),
             ("Servicio sobre cubiertos (\\%)", lambda k: num(r.at[k, "pct_atendidos_cubiertos"], 2)),
             ("Margen sobre el objetivo (viajes)", lambda k: num(r.at[k, "margen_viajes"])),
             ("Sin patinete", lambda k: num(r.at[k, "n_sin_patinete"])),
             ("Sin plaza al llegar", lambda k: num(r.at[k, "n_sin_anclaje"])),
             ("Sin batería", lambda k: num(r.at[k, "n_sin_bateria"]))]
    for extra in sorted(d.extra_pct.unique())[:2]:
        s = d[d.extra_pct.eq(extra)]
        filas.append((f"Con un {extra}\\,\\% más de solicitudes (\\%)",
                      lambda k, s=s: num(s.loc[s.red.eq(k), "pct_atendidos_cubiertos"].mean(), 2)))
        filas.append((f"\\quad Sorteos que llegan al 95\\,\\%",
                      lambda k, s=s: f"{num(s.loc[s.red.eq(k), 'pct_atendidos_cubiertos'].ge(95).sum())} de "
                                     f"{num(s.semilla.nunique())}"))
    filas.append(("Meses que llegan al 95\\,\\% en un año", lambda k: num(p.loc[p.red.eq(k), "servicio_pct"].ge(95).sum())))
    lineas = [" & ".join([etiqueta, f("base"), f("alternativa")]) + r" \\" for etiqueta, f in filas]
    return {"tabla_anclajes": "\n".join(lineas) + FIN_TABLA}


POLITICAS_CARGA = {
    "compartidos": "Cola por orden de llegada", "prioridad": "Prioridad sin interrumpir",
    "prioridad_interrumpe": "Prioridad que interrumpe", "reparto_2": "Reparto entre 2",
    "reparto_4": "Reparto entre 4", "reparto_todos": "Reparto entre todos",
}


def tablas_politicas_carga() -> dict[str, str]:
    """Tablas del anexo de políticas de carga (T111)."""
    t = leer("estacion_recarga/T111_politicas.csv").set_index(["escenario", "politica"])
    detalle = []
    for clave, etiqueta in POLITICAS_CARGA.items():
        f = t.loc[("plana", clave)]
        detalle.append(" & ".join([
            etiqueta, num(f.n_atendido), num(f.salida_p_baja_pct, 1), num(f.completan_pct, 1),
            num(f.llenado_p95_h, 2), num(f.pico_15min_kw, 2)]) + r" \\")
    casos = {
        "febrero": "Febrero", "febrero_alta_demanda": "Febrero, demanda alta",
        "febrero_doble_consumo": "Febrero, doble consumo",
        "febrero_alta_demanda_doble_consumo": "Demanda alta y doble consumo",
        "febrero_media_potencia": "Febrero, media potencia",
        "febrero_alta_demanda_media_potencia": "Demanda alta y media potencia",
        "plana": "Año plano", "plana_alta_demanda": "Año plano, demanda alta",
        "verano_50": "Año con verano", "verano_50_alta_demanda": "Año con verano, demanda alta",
    }
    assert set(casos) == set(t.index.get_level_values("escenario")), "Faltan casos en la tabla"
    # Una sola tabla por caso: percentil 5 de la batería de salida y, entre paréntesis, los
    # rechazos por batería cuando los hay.
    filas = []
    for caso, etiqueta in casos.items():
        celdas = []
        for p in POLITICAS_CARGA:
            f = t.loc[(caso, p)]
            celdas.append(num(f.salida_p_baja_pct, 1) + (f" ({num(f.n_sin_bateria)})" if f.n_sin_bateria else ""))
        filas.append(" & ".join([etiqueta, *celdas]) + r" \\")
    return {"tabla_politicas_detalle": "\n".join(detalle) + FIN_TABLA,
            "tabla_politicas_casos": "\n".join(filas) + FIN_TABLA}


def tablas_equilibrio() -> dict[str, str]:
    metas = leer("movilidad/T155_umbrales.csv")
    datos = leer("movilidad/T155_demanda.csv")
    grupos = datos.groupby("escenario", sort=False)
    medias = grupos.mean(numeric_only=True)
    objetivos, escenarios = [], []
    for m in metas.itertuples():
        nombre = "Operación" if not m.plazo else f"Recuperar en {m.plazo} años"
        sim = medias.loc[f"meta_{m.plazo}"]
        objetivos.append(" & ".join([nombre, num(m.atendidos), num(m.solicitudes),
                                    num(sim.atendidos_anio), num(sim.atendidos_anio / m.atendidos * 100, 1)]))
    for caso, f in medias.sort_values("factor").iterrows():
        saldo = grupos.get_group(caso).saldo_eur / 1000
        escenarios.append(" & ".join([num(f.factor, 2), num(f.solicitudes_anio / 1000),
                                     num(f.atendidos_anio / 1000), num(f.pct_atendidos_cubiertos, 2),
                                     num(f.ingresos_eur / 1000), num(f.gastos_eur / 1000),
                                     num(saldo.mean()), f"{num(saldo.min())} a {num(saldo.max())}"
                                     if len(saldo) > 1 else "---"]))
    # T156, la misma demanda con la red redimensionada para el objetivo de servicio.
    rd = leer("movilidad/T156_mejor.csv").query("costes == 'publicado'").sort_values("factor")
    redimensionada = [" & ".join([num(f.factor, 1), num(f.solicitudes * 365 / 28 / 1000), num(f.flota_diseno),
                                  num(f.anclajes_diseno),
                                  num(f.viajes_patinete_dia, 2), num(f.saldo_publicado_eur / 1000),
                                  num(f.saldo_recortes_eur / 1000), num(f.saldo_roma_eur / 1000),
                                  num(f.tarifa_equilibrio_publicado, 2), num(f.tarifa_equilibrio_recortes, 2)])
                      for f in rd.itertuples()]
    return {nombre: "\n".join(fila + r" \\" for fila in filas) + FIN_TABLA for nombre, filas in
            (("tabla_umbrales", objetivos), ("tabla_demanda_equilibrio", escenarios),
             ("tabla_demanda_redimensionada", redimensionada))}


def tablas_estacionalidad() -> dict[str, str]:
    roma = leer("movilidad/T157_roma_alquileres.csv").set_index("mes")
    piloto = leer("movilidad/T155_demanda.csv").query("escenario == 'piloto'").iloc[0]
    medias = pd.DataFrame(index=roma.index)
    anuales = []
    for anio in (2023, 2024, 2025):
        dias = pd.Series({mes: monthrange(anio, mes)[1] for mes in roma.index})
        for modo in ("patinete", "bicicleta"):
            clave = f"{modo}_{anio}"
            medias[clave] = roma[clave] / dias
        diaria = roma[f"patinete_{anio}"].sum() / dias.sum()
        febrero = medias.at[2, f"patinete_{anio}"]
        factor = diaria / febrero
        anuales.append(" & ".join([str(anio), num(febrero), num(diaria), num(factor, 3),
                                   num(piloto.solicitudes_anio * factor)]))

    columnas = ["patinete_2023", "patinete_2024", "patinete_2025", "bicicleta_2025"]
    indices = medias[columnas] / medias.loc[2, columnas]
    mensuales = [" & ".join([NOMBRES_MES[mes - 1].capitalize(), *(num(v, 2) for v in fila)])
                 for mes, fila in indices.iterrows()]
    return {nombre: "\n".join(fila + r" \\" for fila in filas) + FIN_TABLA for nombre, filas in
            (("tabla_estacionalidad_anual", anuales), ("tabla_estacionalidad_mensual", mensuales))}


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    lineas = ["% Generado por memoria/generar_cifras.py a partir de resultados/tablas. No editar a mano."]
    lineas += [f"\\defcifra{{{k}}}{{{v}}}" for k, v in sorted(cifras().items())]
    (SALIDA / "cifras.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")
    cabecera = "% Generado por memoria/generar_cifras.py. No editar a mano.\n"
    (SALIDA / "tabla_embudo.tex").write_text(cabecera + tabla_embudo(), encoding="utf-8", newline="\n")
    (SALIDA / "tabla_estaciones.tex").write_text(cabecera + tabla_estaciones(), encoding="utf-8", newline="\n")
    (SALIDA / "tabla_acogida.tex").write_text(cabecera + tabla_acogida(), encoding="utf-8", newline="\n")
    (SALIDA / "tabla_peatonal.tex").write_text(cabecera + tabla_peatonal(), encoding="utf-8", newline="\n")
    (SALIDA / "tabla_operacion_peatonal.tex").write_text(
        cabecera + tabla_operacion_peatonal(), encoding="utf-8", newline="\n")
    (SALIDA / "tabla_stock_dia.tex").write_text(cabecera + tabla_stock_dia(), encoding="utf-8", newline="\n")
    (SALIDA / "tabla_alternativas.tex").write_text(cabecera + tabla_alternativas(), encoding="utf-8", newline="\n")
    for nombre, contenido in (tablas_anexo_solar() | tablas_politicas_carga() | tablas_coste_sistema()
                             | tablas_rentabilidad() | tablas_frecuencia() | tabla_venta() | tabla_horas_baratas()
                             | tabla_anclajes() | tablas_equilibrio() | tablas_estacionalidad()).items():
        (SALIDA / f"{nombre}.tex").write_text(cabecera + contenido, encoding="utf-8", newline="\n")
    print(f"Cifras y tablas escritas en {SALIDA}")


if __name__ == "__main__":
    main()
