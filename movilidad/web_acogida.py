"""Exporta las redes de T88–T91 para el selector web de T92."""

from acogida import cargar_criterios
from comun.web import exportar
from redes import leer


def principal():
    criterios = cargar_criterios()["criterios"]
    t = leer("T90_comparacion")
    ref = t.set_index("criterio")
    efectos = []
    for slug, cfg in criterios.items():
        tabla = leer(f"T91_barrido_{slug}")
        estaciones = leer(f"T91_estaciones_{slug}")
        redes = [{"id": f"barrido-{f.estaciones}", "resumen": f._asdict(),
                  "estaciones": estaciones.loc[estaciones.estaciones.eq(f.estaciones), [
                      "station_id", "lon", "lat", "stock_inicial", "anclajes", "salidas", "llegadas"]]}
                 for f in tabla.itertuples(index=False)]
        if slug != "r300":
            est = leer(f"T89_estaciones_{slug}")
            diseno = ref.loc[slug]
            red = leer(f"T89_dimensionado_{slug}").iloc[-1].to_dict()
            red.update({"estaciones": len(est), "pct_cubiertas": diseno.pct_cubiertas,
                        "kwh_dia_bateria": diseno.kwh_dia_bateria})
            redes.append({"id": "diseno", "resumen": red, "estaciones": est})
        exportar("fase1", f"t92_estaciones_{slug}", {"redes": redes})
        barrido = tabla.set_index("estaciones")
        efectos.append({"criterio": slug, "desde": 160, "hasta": 200,
                        "atendidos_mas": int(barrido.loc[200, "n_atendido"] - barrido.loc[160, "n_atendido"])})
    exportar("fase1", "t92_comparacion", {"criterios": [{"id": s, "etiqueta": c["etiqueta"]} for s, c in criterios.items()],
                                          "disenos": t, "efectos": efectos})


if __name__ == "__main__":
    principal()
