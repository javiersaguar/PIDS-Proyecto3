"""Genera las conclusiones de la web con las tablas publicadas.

Ejecutar desde la raíz con PYTHONPATH=.:
.venv/Scripts/python.exe -X utf8 frontend/scripts/conclusiones.py
"""

import pandas as pd

from comun.config import carpeta_tablas
from comun.web import exportar


def tabla(tema, archivo):
    return pd.read_csv(carpeta_tablas(tema) / f"{archivo}.csv")


def fila(tabla, **filtros):
    seleccion = tabla
    for campo, valor in filtros.items():
        seleccion = seleccion.loc[seleccion[campo].eq(valor)]
    if len(seleccion) != 1:
        raise ValueError(f"Se esperaba una fila para {filtros}; hay {len(seleccion)}")
    return seleccion.to_dict(orient="records")[0]


def campos(registro, *nombres):
    return {nombre: registro[nombre] for nombre in nombres}


def main():
    dimensionado = tabla("movilidad", "T101_dimensionado")
    redes = []
    for escenario, politica in (
        ("recta_r300_referencia", "archivado"),
        ("pie_r400_84", "fijo"),
        ("pie_r500_84", "fijo"),
        ("pie_r500_90", "fijo"),
        ("pie_r500_95", "fijo"),
    ):
        red = fila(dimensionado, escenario=escenario, politica=politica)
        redes.append(campos(
            red, "escenario", "distancia", "umbral_m", "estaciones", "flota", "anclajes",
            "solicitudes", "cubiertas", "n_atendido", "n_sin_anclaje", "n_sin_patinete",
            "n_sin_cobertura",
        ))

    cobertura = tabla("movilidad", "T101_cobertura")
    limite_pie = fila(cobertura, distancia="pie", umbral_m=300, meta_viajes_pct=84)
    equilibrio = fila(
        tabla("movilidad", "T101_equilibrio"), base="pie_r500_84:fijo", alternativa="pie_r500_90:fijo",
    )
    consumo = fila(tabla("consumo", "T44_resumen"), red="habitual", periodo="mes", modelo="a")
    carga_anual = tabla("estacion_recarga", "T105_resumen")
    febrero = fila(carga_anual, escenario="febrero", politica="compartidos")
    compartida = fila(carga_anual, escenario="plana", politica="compartidos")
    estres_anual = fila(carga_anual, escenario="plana_alta_demanda", politica="compartidos")
    diseno = tabla("estacion_recarga", "T55_ficha_diseno").iloc[0].to_dict()
    costes = tabla("estacion_recarga", "T59_opciones")
    estres = fila(tabla("estacion_recarga", "T60_anual"), caso="ambos")

    carga = tabla("movilidad", "T102_comparacion")
    flota_carga = []
    for escenario in ("recta_r300_referencia", "pie_r500_84", "pie_r500_95"):
        filtros = {"escenario": escenario, "periodo": "febrero"}
        anclaje = fila(carga, **filtros, politica="por_anclaje")
        ajustada = fila(carga, **filtros, politica="ajustada")
        estres_carga = fila(carga, escenario=escenario, periodo="alta_demanda", politica="ajustada")
        flota_carga.append({
            "escenario": escenario,
            "por_anclaje": campos(anclaje, "cargadores", "n_atendido"),
            "ajustada": campos(ajustada, "cargadores", "n_atendido"),
            "estres": campos(estres_carga, "pct_atendidos_cubiertos", "sin_bateria"),
        })

    solar = tabla("movilidad", "T102_solar")
    filtros_solar = {"escenario": "pie_r500_84", "politica": "ajustada"}
    solar_febrero = {
        suministro: fila(
            solar, **filtros_solar, periodo="febrero", clima="normal", suministro=suministro,
        )["red_sitio_kwh"]
        for suministro in ("red", "solar_red", "solar_bateria_red")
    }
    solar_estres = fila(
        solar, **filtros_solar, periodo="alta_demanda", clima="poco_sol", suministro="solar_bateria_red",
    )

    cierre = tabla("movilidad", "T73_cierre")
    habitual = fila(cierre, red="habitual")
    redundante = fila(cierre, red="redundante")
    exportar("fase4", "conclusiones", {
        "redes": redes,
        "limite_pie": campos(limite_pie, "umbral_m", "estaciones", "pct_cubiertas"),
        "equilibrio": campos(
            equilibrio, "delta_estaciones", "delta_margen_parcial_anio_eur", "equilibrio_eur_por_estaciones",
        ),
        "energia": {
            "bateria_kwh_dia": consumo["kwh_dia"],
            "red_kwh_mes": febrero["red_ac_kwh"],
            "fuera_sol_pct": 100 * febrero["fuera_sol_ac_kwh"] / febrero["red_ac_kwh"],
        },
        "carga_anual": {
            **campos(compartida, "cargadores", "potencia_instalada_kw", "red_ac_kwh", "coste_electricidad_eur",
                     "pct_atendidos_cubiertos", "soc_min_pct"),
            "servicio_estres_pct": estres_anual["pct_atendidos_cubiertos"],
        },
        "diseno": {
            **campos(diseno, "direccion", "modulos", "kwp", "bateria_nominal_kwh", "autonomia_baja_pct"),
            "coste_red_eur_anio": fila(costes, opcion="red")["coste_total_eur_anio"],
            "coste_autonomo_eur_anio": fila(costes, opcion="diseno")["coste_total_eur_anio"],
            "estres": campos(estres, "peor_dia", "sin_servir_kwh"),
        },
        "carga": flota_carga,
        "solar_candidato": {**solar_febrero, "red_estres_kwh": solar_estres["red_sitio_kwh"]},
        "cierre": {
            **campos(
                habitual, "estacion", "inicio", "fin", "atendidos_normal_franja", "atendidos_cierre_franja",
                "perdida_mes", "atendidos_mes_cierre",
            ),
            "redundante": campos(redundante, "perdida_mes", "atendidos_mes_cierre"),
        },
    })


if __name__ == "__main__":
    main()
