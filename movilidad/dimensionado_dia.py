"""T85. Dimensiona un stock de arranque laborable y otro de fin de semana.

Desde la raíz: python -X utf8 movilidad/dimensionado_dia.py.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from acogida import cargar_criterios
from comun.config import cargar_config
from dimensionado_acogida import ajustar_inventario
from dimensionado_peatonal import escenarios, resumir
from inventario import dias, repartir_flota, simular, tipo_dia
from redes import guardar, leer

SALIDA_WEB = Path(__file__).resolve().parents[1] / "frontend/public/datos/fase1/t85_stock_dia.json"


def comparar():
    conf = cargar_criterios()
    mov = cargar_config()["movilidad"]
    diseno = conf["diseno"]
    limite = mov["rebalanceo_base_patinetes_dia"]
    base = leer("T100_comparacion").set_index("escenario")
    resultados, estaciones, noches, por_dia, fases = [], [], [], [], []
    for nombre, (_, red, dem, distancia, metros) in escenarios(conf["criterios"], mov["factor_rodeo"]).items():
        print(f"Dimensionando {nombre}", flush=True)
        anterior = base.loc[nombre].to_dict()
        politica = "unico_archivado" if nombre == "actual_300_recta" else "unico"
        resultados.append({"politica": politica, "escenario": nombre, **anterior})
        if nombre == "actual_300_recta":
            # Separa el efecto de volver a dimensionar del efecto de los dos perfiles.
            fijo, _, _, _, _ = ajustar_inventario(dem, red, diseno, limite)
            resultados.append({"politica": "unico", **resumir(nombre, fijo, distancia, metros)})

        r, stock, plazas, _, etapas = ajustar_inventario(dem, red, diseno, limite, por_tipo=True)
        resumen = resumir(nombre, r, distancia, metros)
        assert resumen["cubiertas"] == anterior["cubiertas"]
        assert np.all(stock.sum(axis=1) == r.resumen["flota"]), nombre
        assert int(r.estaciones.stock_final.sum()) == r.resumen["flota"]
        assert np.all(stock <= plazas)
        flota_menor = repartir_flota(stock, plazas, r.resumen["flota"] - 1)
        previo = simular(dem, red, flota_menor, plazas, limite)
        assert previo.resumen["pct_atendidos_cubiertos"] < diseno["servicio_cubiertos_pct"], nombre
        fases.extend({"escenario": nombre, **fila} for fila in etapas)
        fases.append({"escenario": nombre, "etapa": "un patinete menos", **previo.resumen})
        resultados.append({"politica": "por_tipo", **resumen})
        print(resumen, flush=True)

        estaciones.append(r.estaciones.assign(escenario=nombre, stock_laborable=stock[0],
                                              stock_fin_de_semana=stock[1]))
        n = r.noches.assign(escenario=nombre, fecha=pd.to_datetime(r.noches.corte, unit="s").dt.date)
        n["transicion"] = np.select([(n.tipo_saliente == 0) & (n.tipo_entrante == 1),
                                     (n.tipo_saliente == 1) & (n.tipo_entrante == 0)],
                                    ["viernes_sabado", "domingo_lunes"], default="mismo_tipo")
        n["tipo_saliente"] = n.tipo_saliente.map({0: "laborable", 1: "fin_de_semana"})
        n["tipo_entrante"] = n.tipo_entrante.map({0: "laborable", 1: "fin_de_semana"})
        assert n.patinetes_movidos.le(limite).all()
        assert n.patinetes_movidos.sum() == resumen["patinetes_movidos"]
        noches.append(n)

        tipo = tipo_dia(dias(dem.t_o, dem))
        for i, etiqueta in enumerate(("laborable", "fin_de_semana")):
            cuenta = r.viajes.loc[tipo == i, "resultado"].value_counts()
            solicitudes = int(cuenta.sum())
            cubiertas = solicitudes - int(cuenta.get("sin_cobertura", 0))
            atendidos = int(cuenta.get("atendido", 0))
            por_dia.append({"escenario": nombre, "tipo": etiqueta, "solicitudes": solicitudes,
                            "cubiertas": cubiertas, "atendidos": atendidos,
                            "pct_atendidos_cubiertos": 100 * atendidos / max(cubiertas, 1),
                            "sin_patinete": int(cuenta.get("sin_patinete", 0)),
                            "sin_anclaje": int(cuenta.get("sin_anclaje", 0))})

    n = pd.concat(noches, ignore_index=True)
    transiciones = (n.groupby(["escenario", "transicion"], sort=False)
                    .agg(noches=("corte", "size"), patinetes_movidos=("patinetes_movidos", "sum"),
                         km=("km", "sum"), deficit_despues=("deficit_despues", "sum")).reset_index())
    guardar(pd.DataFrame(resultados), "T85_comparacion")
    guardar(pd.concat(estaciones, ignore_index=True), "T85_estaciones")
    guardar(n, "T85_noches")
    guardar(transiciones, "T85_rebalanceo")
    guardar(pd.DataFrame(por_dia), "T85_tipo_dia")
    guardar(pd.DataFrame(fases), "T85_dimensionado")


def exportar_web():
    """Publica solo las columnas que usa la comparación de inventario."""
    columnas = {
        "comparacion": ["escenario", "politica", "estaciones", "n_atendido", "flota", "anclajes",
                        "pct_atendidos_cubiertos", "patinetes_movidos", "km_rebalanceo"],
        "tipo_dia": ["escenario", "tipo", "cubiertas", "atendidos", "pct_atendidos_cubiertos"],
        "rebalanceo": ["escenario", "transicion", "noches", "patinetes_movidos", "km"],
        "estaciones": ["escenario", "station_id", "stock_laborable", "stock_fin_de_semana", "anclajes"],
    }
    datos = {tabla: leer(f"T85_{tabla}")[campos].to_dict("records") for tabla, campos in columnas.items()}
    datos["objetivo_servicio"] = cargar_criterios()["diseno"]["servicio_cubiertos_pct"]
    datos["max_traslados"] = cargar_config()["movilidad"]["rebalanceo_base_patinetes_dia"]
    SALIDA_WEB.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n",
                          encoding="utf-8")


if __name__ == "__main__":
    comparar()
    exportar_web()
