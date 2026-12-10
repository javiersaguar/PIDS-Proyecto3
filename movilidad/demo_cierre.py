"""T73. Cierre de una estación en la punta de tarde para el capítulo «Cierre» del mapa (`#/mapa/cierre`).

Se toma el cierre crítico de T38 que más viajes del mes cuesta a la red habitual y se simula con la
misma demanda, flota, anclajes y política de carga que el resto del mapa (un cargador compartido
por estación, batería de cada patinete, 100 traslados por noche) en cuatro casos: la red habitual y la red
redundante de T38 (mismo número de estaciones, patinetes y anclajes), cada una sin cierre y con la
estación cerrada en la misma franja. Se escriben, con el formato de `estaciones_web.py` y solo para
el día del cierre:

- `frontend/public/estaciones/escenarios/cierre-<red>-<caso>/`: red y día de cada caso.
- `frontend/public/estaciones/cierre.json`: estación, franja y cifras que enseña el mapa.
- `resultados/tablas/movilidad/T73_cierre.csv`: las mismas cifras en tabla.

Uso desde la raíz: python -X utf8 movilidad/demo_cierre.py
"""

import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import estaciones_web as ew
from acogida import cargar_criterios, demanda
from bateria import Carga
from comun.config import cargar_config
from inventario import Red, simular
from redes import guardar
from ubicacion import viajes_mes

RED_CATALOGO = {"habitual": "r300-recta-compartido"}
REDES = ("habitual", "redundante")
CASOS = ("normal", "cierre")


def segundos(ts):
    return int((pd.Timestamp(ts) - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s"))


def caso_critico():
    """Cierre de T38 con más viajes perdidos en el mes para la red habitual."""
    t = pd.read_csv(ew.MOV / "T38_cierres.csv", dtype={"station_id": str})
    t = t[t.periodo.eq("mes") & t.red.eq("habitual")]
    fila = t.sort_values(["perdida_periodo", "station_id"], ascending=[False, True]).iloc[0]
    return fila.station_id, segundos(fila.inicio), segundos(fila.fin), t


def red_t38(nombre):
    """Estaciones, stock y anclajes de la red de T38 (T39 guarda los de cada red)."""
    t39 = pd.read_csv(ew.MOV / "T39_estaciones.csv", dtype={"station_id": str})
    est = t39[t39.red.eq(nombre) & t39.periodo.eq("mes")].sort_values("station_id").reset_index(drop=True)
    est = est[["station_id", "lon", "lat", "stock_inicial", "anclajes"]]
    t32, fichas = ew.fichas_t86()
    fichas = fichas.set_index("id")
    filas = []
    for s in est.itertuples():
        if s.station_id in fichas.index:
            filas.append({"id": s.station_id, **fichas.loc[s.station_id].to_dict()})
        else:
            # Sitio nuevo de la red redundante: solo se conoce su posición.
            filas.append({"id": s.station_id, "lon": round(float(s.lon), 7), "lat": round(float(s.lat), 7),
                          "lon_original": round(float(s.lon), 7), "lat_original": round(float(s.lat), 7),
                          "desplazamiento_m": None, "motivo": "sitio de la red redundante (T38)", "lugar": "", "via": "",
                          "direccion": "", "codigo_postal": "", "direccion_m": None,
                          "parada": {"nombre": "", "modo": "", "lineas": [], "m": None}, "foto": None})
    if nombre == "habitual":
        assert est.station_id.tolist() == t32.station_id.tolist()
        assert (est.stock_inicial.to_numpy() == t32.stock_inicial.to_numpy()).all()
        assert (est.anclajes.to_numpy() == t32.anclajes.to_numpy()).all()
    return est, pd.DataFrame(filas)


def simular_caso(est, viajes, wh, cierre=None):
    cfg = cargar_config()
    mov, pat = cfg["movilidad"], cfg["patinete"]
    conf = cargar_criterios()
    criterio = conf["criterios"]["r300"]
    red = Red.de_tabla(est, criterio["radio_m"])
    dem = demanda(viajes, red, criterio, mov["factor_rodeo"])
    stock, anclajes = est.stock_inicial.to_numpy(int), est.anclajes.to_numpy(int)
    carga = Carga(wh, pat["bateria_wh"], pat["tiempo_recarga_h"], conf["diseno"]["reserva_bateria_pct"],
                  registrar_traza=True, registrar_sesiones=True, politica="compartidos",
                  cargadores=tuple(np.ones(len(est), int)))
    res = simular(dem, red, stock, anclajes, mov["rebalanceo_base_patinetes_dia"], carga=carga, cierre=cierre)
    return red, dem, stock, anclajes, res


def exportar_caso(eid, nombre_red, caso, est, fichas, red, dem, stock, anclajes, res, viajes, fecha, ventanas):
    cfg = cargar_config()
    pat = cfg["patinete"]
    from estacion_recarga.demanda import cargar_ajustes
    eta = cargar_ajustes()["demanda"]["eta_cargador"]
    wh_por_s = pat["bateria_wh"] / (3600 * pat["tiempo_recarga_h"])
    o, d, m_o, m_d, ok = ew.accesos(viajes, red, res, None)
    # Con la estación cerrada, un viaje sin otra estación en el radio se muestra como fuera de cobertura.
    resultado = np.where(res.viajes.resultado.eq("sin_estacion"), "sin_cobertura", res.viajes.resultado.to_numpy())
    destino = ew.SALIDA / "escenarios" / eid
    if destino.exists():
        shutil.rmtree(destino)
    (destino / "dias").mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        fechas = ew.exportar_dias(Path(tmp), res.traza_carga, viajes, dem.t_o, dem.t_d, res.unidad_viaje,
                                  o, d, m_o, m_d, resultado, "compartidos")
        shutil.copy(Path(tmp) / f"{fecha}.json", destino / "dias" / f"{fecha}.json")
    cargadores = np.ones_like(anclajes)
    papel = ew.papel_recarga("r300") if nombre_red == "habitual" else {}
    medidas, por_est = ew.metricas(res, est, anclajes, cargadores, ventanas, wh_por_s, eta, papel, len(fechas), m_o, m_d, ok)
    estaciones = [{
        "i": i, "nombre": f"E{i + 1:03d}", **f, "patinetes": int(stock[i]), "anclajes": int(anclajes[i]),
        "cargadores": int(cargadores[i]),
        "salidas_mes": int(res.estaciones.salidas.iat[i]), "llegadas_mes": int(res.estaciones.llegadas.iat[i]),
        "kwh_dia": round(float(por_est[i]) / 1000, 4), "recarga": papel.get(s.station_id, ""),
    } for i, (s, f) in enumerate(zip(est.itertuples(), fichas.to_dict("records")))]
    etiqueta = {"habitual": "Red habitual", "redundante": "Red redundante (T38)"}[nombre_red]
    info = {"id": eid, "red": nombre_red, "criterio": "r300", "etiqueta_criterio": f"{etiqueta}, 300 m",
            "objetivo": "referencia", "distancia": "recta", "carga": "compartido",
            "etiqueta_carga": ew.POLITICAS["compartido"][0], "variante_flota": None}
    ew.escribir(destino / "red.json", {
        "escenario": info, "red": nombre_red, "modelo_consumo": ew.MODELO, "flota": int(stock.sum()),
        "anclajes": int(anclajes.sum()), "bateria_wh": float(pat["bateria_wh"]),
        "horas_recarga": float(pat["tiempo_recarga_h"]), "reserva_pct": float(cargar_criterios()["diseno"]["reserva_bateria_pct"]),
        "politica": "compartidos", "dias": [f for f in fechas if f["fecha"] == fecha], "estaciones": estaciones,
        "medidas": medidas, "fuentes": {"direcciones": "OpenStreetMap (© OpenStreetMap contributors, ODbL)",
                                        "fotos": "Wikimedia Commons (autor y licencia en cada foto)",
                                        "paradas": "GTFS de Roma Mobilità"},
    })
    return medidas


def comparar(nombre_red, red, dem, normal, cerrada, i, a, b):
    """Cifras del cierre frente a la misma red sin cierre (mismas definiciones que T38)."""
    sin, con = normal.viajes, cerrada.viajes
    dentro = (dem.t_o >= a) & (dem.t_o < b)
    s, c = sin.resultado.eq("atendido").to_numpy(), con.resultado.eq("atendido").to_numpy()
    o = con.estacion_origen.ne(sin.estacion_origen).to_numpy()
    d = con.estacion_destino.ne(sin.estacion_destino).to_numpy()
    desviadas = dentro & c & s & (o | d)
    extra = (con.desvio_origen_m + con.desvio_destino_m - sin.desvio_origen_m - sin.desvio_destino_m).to_numpy()
    vecinas = con.loc[desviadas & d, "estacion_destino"].value_counts()
    vecinas = vecinas.sort_index().sort_values(ascending=False, kind="stable")
    por_tipo = con.loc[dentro, "resultado"].value_counts()
    return {
        "red": nombre_red, "station_id": red.ids[i], "estacion": f"E{i + 1:03d}", "indice": i,
        "solicitudes_franja": int(dentro.sum()), "atendidos_normal_franja": int((s & dentro).sum()),
        "atendidos_cierre_franja": int((c & dentro).sum()), "perdidos": int((s & ~c & dentro).sum()),
        "recuperados": int((~s & c & dentro).sum()), "desviados": int(desviadas.sum()),
        "recogidas_desviadas": int((desviadas & o).sum()), "devoluciones_desviadas": int((desviadas & d).sum()),
        "metros_adicionales": float(extra[desviadas].sum()),
        "sin_patinete_franja": int(por_tipo.get("sin_patinete", 0)), "sin_anclaje_franja": int(por_tipo.get("sin_anclaje", 0)),
        "sin_cobertura_franja": int(por_tipo.get("sin_cobertura", 0) + por_tipo.get("sin_estacion", 0)),
        "atendidos_mes_normal": int(s.sum()), "atendidos_mes_cierre": int(c.sum()), "perdida_mes": int(s.sum() - c.sum()),
        "vecina_mas_usada": vecinas.index[0] if len(vecinas) else "",
        "llegadas_desviadas_vecina": int(vecinas.iloc[0]) if len(vecinas) else 0,
    }


def principal():
    station_id, a, b, t38 = caso_critico()
    fecha = pd.Timestamp(a, unit="s").date().isoformat()
    viajes = viajes_mes().reset_index(drop=True)
    wh = ew.preparar(viajes)
    t32, _ = ew.fichas_t86()
    ventanas = ew.ventanas_sol(float(t32.lat.mean()), float(t32.lon.mean()))
    catalogo = json.loads((ew.SALIDA / "escenarios.json").read_text(encoding="utf-8"))
    referencia = {e["id"]: e for e in catalogo["escenarios"]}
    filas, cifras = [], {}
    for nombre in REDES:
        est, fichas = red_t38(nombre)
        i, = np.flatnonzero(est.station_id.to_numpy() == station_id)
        sims = {}
        for caso in CASOS:
            cierre = (int(i), a, b) if caso == "cierre" else None
            red, dem, stock, anclajes, res = simular_caso(est, viajes, wh, cierre)
            sims[caso] = res
            eid = f"cierre-{nombre}-{caso}"
            medidas = exportar_caso(eid, nombre, caso, est, fichas, red, dem, stock, anclajes, res, viajes, fecha, ventanas)
            cifras[eid] = {k: medidas[k] for k in ("solicitudes", "atendidos", "sin_patinete", "sin_anclaje",
                                                     "sin_cobertura", "sin_bateria", "flota", "anclajes", "estaciones")}
            if nombre in RED_CATALOGO and caso == "normal":
                # Sin cierre, la red habitual es el escenario de referencia del mapa.
                ref = referencia[RED_CATALOGO[nombre]]
                assert medidas["atendidos"] == ref["atendidos"] and medidas["solicitudes"] == ref["solicitudes"], eid
            print(f"{eid}: {medidas['atendidos']} atendidos en el mes", flush=True)
        fila = comparar(nombre, red, dem, sims["normal"], sims["cierre"], int(i), a, b)
        assert fila["atendidos_mes_cierre"] == cifras[f"cierre-{nombre}-cierre"]["atendidos"]
        # Con la batería de cada patinete, el cierre cuesta lo mismo que en T38.
        previo = pd.read_csv(ew.MOV / "T38_cierres.csv", dtype={"station_id": str}).query(
            "periodo == 'mes' and red == @nombre and station_id == @station_id").iloc[0]
        for k in ("perdidos", "recuperados", "desviados", "recogidas_desviadas", "devoluciones_desviadas"):
            assert fila[k] == previo[k], (nombre, k)
        assert fila["perdida_mes"] == previo["perdida_periodo"] and fila["solicitudes_franja"] == previo["solicitudes"]
        filas.append(fila)
    tabla = pd.DataFrame(filas).assign(inicio=pd.Timestamp(a, unit="s").isoformat(), fin=pd.Timestamp(b, unit="s").isoformat())
    guardar(tabla, "T73_cierre")
    ew.escribir(ew.SALIDA / "cierre.json", {
        "fecha": fecha, "inicio_s": a % 86400, "fin_s": b % 86400, "station_id": station_id,
        "criterio": "T38: el cierre de la punta de tarde con más viajes perdidos en el mes para la red habitual",
        "exposicion": int(t38.loc[t38.station_id.eq(station_id), "exposicion"].iat[0]),
        "escenarios": {r: {c: f"cierre-{r}-{c}" for c in CASOS} for r in REDES},
        "redes": {f["red"]: f for f in filas}, "mes": cifras,
    })
    print(tabla.drop(columns=["inicio", "fin"]).T.to_string(), flush=True)


if __name__ == "__main__":
    principal()
