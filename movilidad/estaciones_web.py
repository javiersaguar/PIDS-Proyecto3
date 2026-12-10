"""Datos de la vista de estaciones (`#/estaciones`) y del mapa 3D (`#/mapa`): T86, T95 y T96.

Cada escenario es una red de estaciones con su stock y sus anclajes, una forma de medir el
acceso (en recta o a pie por las calles, T94), una política de carga y una flota. Para cada uno
se simula febrero con las solicitudes reales del dataset, los patinetes y anclajes del diseño,
el rebalanceo nocturno y la batería de cada patinete (modelo de consumo A), y se escribe en
`frontend/public/estaciones/`:

- `escenarios.json`: catálogo con las cifras de cada escenario, la red actual aceptando viajes
  con las reglas relajadas y las curvas del barrido de T91.
- `escenarios/<id>/red.json`: estaciones (posición, dirección, foto, parada, patinetes al
  empezar, anclajes, cargadores y energía al día) y parámetros de la simulación.
- `escenarios/<id>/dias/AAAA-MM-DD.json`: estado de cada patinete a las 00:00, eventos del día
  (salidas, llegadas, rebalanceos y, si la política no carga siempre, inicio y corte de carga),
  viajes atendidos (qué patinete, entre qué estaciones y cuánto se anda) y solicitudes perdidas.
- `solicitudes/AAAA-MM-DD.json`: los datos observados de cada solicitud del día (patinete de
  Helbiz, origen, destino, distancia, duración y energía), comunes a todos los escenarios.

Los tiempos son la hora local de Roma contada como si fuera UTC (igual que en T45).
Uso: `python movilidad/estaciones_web.py` (todos) o `python movilidad/estaciones_web.py r300-recta-compartido`.
"""

import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "movilidad"))
from comun.config import cargar_config  # noqa: E402
from acogida import cargar_criterios, demanda  # noqa: E402
from bateria import Carga  # noqa: E402
from distancias_a_pie import cargar as cargar_pie  # noqa: E402
from inventario import Red, repartir_flota, simular  # noqa: E402
from redes import distancias, extremos  # noqa: E402
from ubicacion import RED_RECOMENDADA, viajes_mes  # noqa: E402

MOV = RAIZ / "resultados" / "tablas" / "movilidad"
CONSUMO = RAIZ / "resultados" / "tablas" / "consumo"
RECARGA = RAIZ / "resultados" / "tablas" / "estacion_recarga"
SALIDA = RAIZ / "frontend" / "public" / "estaciones"
PROCESADOS = RAIZ / "datos" / "procesados"
MODELO = "a"
EVENTOS = {"salida": 0, "llegada": 1, "rebalanceo": 2, "carga": 3, "corte": 4}
# Orden de los eventos de un mismo segundo: primero llega, luego empieza a cargar y al final sale.
RANGO = {"inicio": -1, "llegada": 0, "rebalanceo": 0, "carga": 1, "corte": 2, "salida": 3, "fin": 4}
RECHAZOS = {"sin_patinete": 0, "sin_anclaje": 1, "sin_cobertura": 2, "sin_bateria": 3}
PASO_S = 900   # curvas de potencia cada 15 minutos, como T50

# Redes: criterio de acogida y objetivo. «ahorrar» es la red de T88-T89, que mantiene el 84 %
# de viajes cubiertos; «acoger» son las 128 estaciones de la referencia dimensionadas para el
# criterio en el barrido de T91 (más viajes con las mismas estaciones).
REDES = {
    "r300": ("r300", "referencia"),
    "r400": ("r400", "ahorrar"), "r500": ("r500", "ahorrar"), "x25": ("x25", "ahorrar"),
    "r400-acoger": ("r400", "acoger"), "r500-acoger": ("r500", "acoger"), "x25-acoger": ("x25", "acoger"),
}
# Políticas de carga (T96): nombre, política del simulador y parámetros. «compartido» es el caso
# de diseño de T105-T106 y T113: un cargador por estación, por orden de llegada. Como en T102, si
# una red pierde viajes con él frente a un cargador en cada anclaje, se añade un cargador en las
# estaciones de salida de los viajes perdidos hasta recuperarlos (en la red de 128 estaciones no
# hace falta ninguno).
POLITICAS = {
    "anclaje": ("Cargador en cada anclaje", "anclaje", {}),
    "compartido": ("Cargador compartido por estación", "compartidos", {"por_estacion": 1, "ajustar": True}),
    "c2": ("Un cargador cada 2 anclajes", "compartidos", {"fraccion": 0.5}),
    "c4": ("Un cargador cada 4 anclajes", "compartidos", {"fraccion": 0.25}),
    "umbral": ("Carga solo por debajo del 80 %", "umbral", {"umbral_pct": 80.0}),
    "sol": ("Carga solo con sol", "sol", {}),
}
FLOTAS = (350, 300)
# Escenario con el que se abren el mapa y la tabla de escenarios: la red de 128 estaciones con el
# cargador compartido del diseño final. Sus cifras se contrastan con T105 al exportar. Los
# identificadores llevan la política salvo la de un cargador por anclaje (`r300-recta`).
POR_DEFECTO = "r300-recta-compartido"


def escenarios():
    # Todas las redes y flotas se simulan con la carga del diseño; las demás políticas, incluida
    # la de un cargador en cada anclaje, se comparan sobre la referencia de 300 m en recta.
    lista = [(red, dist, "compartido", None) for red in REDES for dist in ("recta", "pie")]
    lista += [("r300", "recta", p, None) for p in POLITICAS if p != "compartido"]
    lista += [("r300", "recta", "compartido", f) for f in FLOTAS]
    return lista


def ident(red, dist, politica, flota):
    return f"{red}-{dist}" + (f"-{politica}" if politica != "anclaje" else "") + (f"-f{flota}" if flota else "")


def texto(x):
    return "" if pd.isna(x) else str(x)


def redondear(x, d=1):
    return None if pd.isna(x) else round(float(x), d)


def limpio(x):
    """Valores sin NaN para JSON (las tablas convierten los None en NaN)."""
    if isinstance(x, dict):
        return {k: limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpio(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, np.integer):
        return int(x)
    return x


def escribir(ruta, datos):
    ruta.write_text(json.dumps(limpio(datos), ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")


# ---------------------------------------------------------------------------------------
# Estaciones
# ---------------------------------------------------------------------------------------

def foto_de(f):
    if not texto(f.get("foto_url")):
        return None
    return {"url": f["foto_url"], "pagina": f["foto_pagina"], "titulo": texto(f["foto_titulo"]),
            "autor": texto(f["foto_autor"]), "licencia": texto(f["foto_licencia"]),
            "fecha": texto(f["foto_fecha"]), "m": redondear(f["foto_m"], 0)}


def fichas_t86():
    """Datos fijos de las 128 estaciones de la referencia (T28 y T86)."""
    t32 = pd.read_csv(MOV / "T32_estaciones.csv", dtype={"station_id": str}).query("network_id == @RED_RECOMENDADA")
    t32 = t32.sort_values("station_id").reset_index(drop=True)
    acc = pd.read_csv(MOV / "T28_ubicacion_accesible.csv", dtype={"station_id": str}).set_index("station_id")
    fichas = pd.read_csv(MOV / "T28_estaciones_fichas.csv", dtype={"codigo_postal": str, "station_id": str})
    fichas = fichas.set_index("station_id")
    assert set(acc.index) == set(t32["station_id"])
    assert np.allclose(acc.loc[t32["station_id"], ["lon", "lat"]].to_numpy(), t32[["lon", "lat"]].to_numpy(), atol=1e-7)
    filas = []
    for s in t32.itertuples():
        a, f = acc.loc[s.station_id], fichas.loc[s.station_id]
        filas.append({
            "id": s.station_id, "lon": round(float(s.lon), 7), "lat": round(float(s.lat), 7),
            "lon_original": round(float(a["lon_original"]), 7), "lat_original": round(float(a["lat_original"]), 7),
            "desplazamiento_m": redondear(a["desplazamiento_m"]), "motivo": a["motivo"],
            "lugar": texto(a["tipo_lugar"]), "via": texto(a["via_osm"]),
            "direccion": texto(f["direccion"]), "codigo_postal": texto(f["codigo_postal"]).removesuffix(".0"),
            "direccion_m": redondear(f["direccion_m"], 0),
            "parada": {"nombre": texto(a["parada_cercana"]).title(), "modo": a["parada_cercana_modo"],
                       "lineas": texto(a["parada_cercana_lineas"]).split(), "m": redondear(a["parada_cercana_m"], 0)},
            "foto": foto_de(f),
        })
    t122 = MOV / "T122_sitios.csv"
    if t122.exists():
        # Las que caen en un bloque de viviendas se dibujan en su sitio de instalación (T122);
        # la simulación sigue con la posición del diseño de T32.
        from sitio_viviendas import sitio_web
        for s in pd.read_csv(t122, dtype={"station_id": str}).itertuples():
            fila = next(x for x in filas if x["id"] == s.station_id)
            fila |= sitio_web(fila, s)
    return t32, pd.DataFrame(filas)


def fichas_t88(slug):
    """Datos fijos de las estaciones de la red «ahorrar» de un criterio (T88 y T95)."""
    t88 = pd.read_csv(MOV / f"T88_estaciones_{slug}.csv", dtype={"station_id": str}).set_index("station_id")
    ruta = MOV / f"T95_fichas_{slug}.csv"
    fichas = (pd.read_csv(ruta, dtype={"codigo_postal": str, "station_id": str}).set_index("station_id")
              if ruta.exists() else pd.DataFrame(index=t88.index))
    filas = []
    for sid, a in t88.sort_index().iterrows():
        f = fichas.loc[sid] if sid in fichas.index else pd.Series(dtype=object)
        filas.append({
            "id": sid, "lon": round(float(a["lon"]), 7), "lat": round(float(a["lat"]), 7),
            "lon_original": round(float(a["lon_original"]), 7), "lat_original": round(float(a["lat_original"]), 7),
            "desplazamiento_m": redondear(a["desplazamiento_m"]), "motivo": "",
            "lugar": texto(a["tipo"]), "via": texto(a["via"]),
            "direccion": texto(f.get("direccion")), "codigo_postal": texto(f.get("codigo_postal")).removesuffix(".0"),
            "direccion_m": redondear(f.get("direccion_m"), 0),
            "parada": {"nombre": texto(a["parada"]).title(), "modo": "", "lineas": [], "m": redondear(a["parada_m"], 0)},
            "foto": foto_de(f) if len(f) else None,
        })
    return pd.DataFrame(filas)


def red_de(nombre):
    """Tabla de estaciones (id, posición, stock, anclajes) y fichas de una red."""
    criterio, objetivo = REDES[nombre]
    t32, fichas = fichas_t86()
    if objetivo == "referencia":
        est = t32[["station_id", "lon", "lat", "stock_inicial", "anclajes"]].copy()
    elif objetivo == "acoger":
        t91 = pd.read_csv(MOV / f"T91_estaciones_{criterio}.csv", dtype={"station_id": str})
        t91 = t91[(t91.estaciones == len(t32)) & t91.red_t86].set_index("station_id")
        assert set(t91.index) == set(t32.station_id)
        est = t32[["station_id", "lon", "lat"]].assign(
            stock_inicial=t91.loc[t32.station_id, "stock_inicial"].to_numpy(),
            anclajes=t91.loc[t32.station_id, "anclajes"].to_numpy())
    else:
        est = pd.read_csv(MOV / f"T89_estaciones_{criterio}.csv", dtype={"station_id": str})
        est = est.sort_values("station_id").reset_index(drop=True)[["station_id", "lon", "lat", "stock_inicial", "anclajes"]]
        fichas = fichas_t88(criterio)
    fichas = fichas.set_index("id").loc[est.station_id].reset_index()
    return est.reset_index(drop=True), fichas


def papel_recarga(nombre):
    """Estación elegida y alternativas para la fase 3 (T50); las redes «acoger» no la tienen."""
    criterio, objetivo = REDES[nombre]
    ruta = {"referencia": RECARGA / "T50_candidatas.csv",
            "ahorrar": RECARGA / f"T50_candidatas_{criterio}.csv"}.get(objetivo)
    if ruta is None or not ruta.exists():
        return {}
    return pd.read_csv(ruta, dtype={"station_id": str}).set_index("station_id")["papel"].to_dict()


# ---------------------------------------------------------------------------------------
# Simulación
# ---------------------------------------------------------------------------------------

def ventanas_sol(lat, lon):
    """Intervalos (s locales) con el sol a la altura mínima de T50, de febrero al 2 de marzo."""
    from estacion_recarga.demanda import altura_solar, cargar_ajustes
    minima = cargar_ajustes()["demanda"]["altura_solar_min_grados"]
    local = pd.date_range("2021-02-01", "2021-03-03", freq="1min", inclusive="left")
    utc = local.tz_localize(cargar_config()["datos"]["zona_horaria"]).tz_convert("UTC")
    sol = np.asarray(altura_solar(utc, lat, lon)) >= minima
    s = ((local - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")).to_numpy()
    cambio = np.diff(np.r_[0, sol.astype(int), 0])
    ini, fin = np.flatnonzero(cambio == 1), np.flatnonzero(cambio == -1)
    return tuple((int(s[a]), int(s[b - 1]) + 60) for a, b in zip(ini, fin))


def acumulado(t, ventanas):
    """Segundos de sol desde el principio hasta cada t (vectorizado)."""
    v = np.asarray(ventanas, float)
    acum = np.r_[0, np.cumsum(v[:, 1] - v[:, 0])]
    k = np.searchsorted(v[:, 0], t, side="right")
    previo = np.maximum(k - 1, 0)
    return np.where(k == 0, 0, acum[previo] + np.minimum(t, v[previo, 1]) - v[previo, 0])


def curva_potencia(ses, wh_por_s, eta, t0, t1):
    """Energía AC (Wh) cada 15 minutos de todas las sesiones de carga, por estación."""
    n = int(np.ceil((t1 - t0) / PASO_S))
    total = np.zeros(n)
    for a, b in zip(ses.inicio.to_numpy(float) - t0, ses.fin.to_numpy(float) - t0):
        i, j = int(a // PASO_S), int(min(b, n * PASO_S - 1e-9) // PASO_S)
        if i == j:
            total[i] += b - a
            continue
        total[i] += (i + 1) * PASO_S - a
        total[i + 1:j] += PASO_S
        total[j] += b - j * PASO_S
    return total * wh_por_s / eta


def preparar(viajes):
    energia = pd.read_parquet(PROCESADOS / "T43_energia_viaje.parquet", columns=["trip_id", f"energia_wh_{MODELO}"])
    return energia.set_index("trip_id").loc[viajes.trip_id, f"energia_wh_{MODELO}"].to_numpy(float)


def simular_escenario(red_nombre, dist, politica, flota, viajes, wh, ventanas):
    cfg = cargar_config()
    mov, pat = cfg["movilidad"], cfg["patinete"]
    conf = cargar_criterios()
    criterio = conf["criterios"][REDES[red_nombre][0]]
    est, fichas = red_de(red_nombre)
    red = Red.de_tabla(est, criterio.get("radio_m", 300))
    pie = cargar_pie(viajes.trip_id.to_numpy(), est.station_id.to_numpy()) if dist == "pie" else None
    dem = demanda(viajes, red, criterio, mov["factor_rodeo"], pie=pie)
    stock, anclajes = est.stock_inicial.to_numpy(int), est.anclajes.to_numpy(int)
    if flota:
        stock = repartir_flota(stock, anclajes, flota)
    _, tipo, extra = POLITICAS[politica]
    cargadores = anclajes.copy()
    if "por_estacion" in extra:
        cargadores = np.full_like(anclajes, extra["por_estacion"])
    elif tipo == "compartidos":
        cargadores = np.maximum(1, np.ceil(anclajes * extra["fraccion"] - 1e-9)).astype(int)

    def correr(politica_sim, equipo):
        carga = Carga(wh, pat["bateria_wh"], pat["tiempo_recarga_h"], conf["diseno"]["reserva_bateria_pct"],
                      registrar_traza=True, registrar_sesiones=True, politica=politica_sim,
                      umbral_pct=extra.get("umbral_pct", 80.0), ventanas=ventanas if politica_sim == "sol" else (),
                      cargadores=tuple(equipo) if politica_sim == "compartidos" else None)
        return simular(dem, red, stock, anclajes, mov["rebalanceo_base_patinetes_dia"], carga=carga)

    res = correr(tipo, cargadores)
    if extra.get("ajustar"):
        # Regla de T102: mismos viajes y no más rechazos por batería que con un cargador por anclaje.
        base = correr("anclaje", anclajes)
        salida = dem.mas_cercana()[0]
        while (res.resumen["n_atendido"] < base.resumen["n_atendido"]
               or res.resumen["n_sin_bateria"] > base.resumen["n_sin_bateria"]):
            perdidos = (base.viajes.resultado.eq("atendido") & res.viajes.resultado.ne("atendido")).to_numpy()
            perdidos = perdidos | res.viajes.resultado.eq("sin_bateria").to_numpy()
            subir = np.zeros(len(anclajes), bool)
            subir[salida[perdidos & (salida >= 0)]] = True
            subir &= cargadores < anclajes
            if not subir.any():
                break
            cargadores = cargadores + subir
            res = correr(tipo, cargadores)
    return est, fichas, red, dem, pie, stock, anclajes, cargadores, res


# ---------------------------------------------------------------------------------------
# Exportación
# ---------------------------------------------------------------------------------------

def segundos(ts):
    """Hora local de Roma contada como si fuera UTC, en segundos (la escala de la traza)."""
    return ((ts.dt.tz_localize(None) - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")).to_numpy(np.int64)


def accesos(viajes, red, res, pie):
    """Distancia de acceso (a pie o en recta, según el escenario) a las estaciones usadas
    (atendidos) o a la más cercana (rechazos); -1 si no hay ruta a pie."""
    n = len(viajes)
    ids = pd.Series(np.arange(red.n), index=red.ids)
    medida = pie if pie is not None else distancias(extremos(viajes), np.column_stack([red.lon, red.lat]))
    ok = res.viajes.resultado.eq("atendido").to_numpy()
    o = np.full(n, -1)
    d = np.full(n, -1)
    o[ok] = ids.loc[res.viajes.estacion_origen[ok]].to_numpy()
    d[ok] = ids.loc[res.viajes.estacion_destino[ok]].to_numpy()
    cerca_o, cerca_d = medida[:n].argmin(axis=1), medida[n:].argmin(axis=1)
    o_final = np.where(ok, o, cerca_o)
    d_final = np.where(ok, d, cerca_d)
    m_o = medida[np.arange(n), o_final]
    m_d = medida[np.arange(n) + n, d_final]
    sin_o, sin_d = ~np.isfinite(m_o), ~np.isfinite(m_d)
    return np.where(sin_o, -1, o_final), np.where(sin_d, -1, d_final), np.where(sin_o, -1, m_o), np.where(sin_d, -1, m_d), ok


def exportar_dias(destino, traza, viajes, t0v, t1v, unidad, o, d, m_o, m_d, resultado, politica):
    traza = traza.assign(rango=traza["evento"].map(RANGO), t=np.floor(traza["t"].to_numpy(float)).astype(np.int64))
    traza = traza.sort_values(["t", "rango", "unidad"], kind="stable")
    inicio0 = int(traza["t"].min())
    unidades = np.sort(traza["unidad"].unique())
    ok = resultado == "atendido"
    tipo_r = pd.Series(resultado).map(RECHAZOS).to_numpy()
    fechas = []
    implicita = politica == "anclaje"
    estado_carga = traza[traza["evento"].isin(["llegada", "rebalanceo", "carga", "corte", "salida", "inicio"])]
    for inicio in range(inicio0, inicio0 + 28 * 86400, 86400):
        fin = inicio + 86400
        fecha = pd.Timestamp(inicio, unit="s").date().isoformat()
        antes = estado_carga[estado_carga["t"] <= inicio].groupby("unidad").tail(1).set_index("unidad")
        posicion = traza[(traza["t"] <= inicio) & traza["evento"].isin(["inicio", "llegada", "rebalanceo", "salida"])]
        posicion = posicion.groupby("unidad").tail(1).set_index("unidad")
        estado = []
        for u in unidades:
            p, e = posicion.loc[u], antes.loc[u]
            anclada = p["evento"] != "salida"
            cargando = int(anclada and (implicita or e["evento"] == "carga"))
            estado.append([int(u), int(p["estacion"]) if anclada else -1, round(float(e["energia_wh"]), 1),
                           int(e["t"] - inicio) if anclada else 0, cargando])
        # Lo que pasa justo a las 00:00 ya está en el estado inicial.
        dia = traza[(traza["t"] > inicio) & (traza["t"] < fin) & traza["evento"].isin(EVENTOS)]
        eventos = [[int(r.t - inicio), int(r.unidad), EVENTOS[r.evento], int(r.estacion), round(float(r.energia_wh), 1)]
                   for r in dia.itertuples()]
        en_dia = ok & (t1v > inicio) & (t0v < fin)
        perdidas = ~ok & (t0v >= inicio) & (t0v < fin)
        filas_v = [[int(t0v[i] - inicio), int(t1v[i] - inicio), int(unidad[i]), int(o[i]), int(d[i]),
                    int(viajes.trip_id.iat[i]), round(float(m_o[i])), round(float(m_d[i]))]
                   for i in np.flatnonzero(en_dia)]
        filas_r = [[int(t0v[i] - inicio), int(tipo_r[i]), int(o[i]), int(d[i]), int(viajes.trip_id.iat[i]),
                    round(float(m_o[i])), round(float(m_d[i]))] for i in np.flatnonzero(perdidas)]
        salen = int((ok & (t0v >= inicio) & (t0v < fin)).sum())
        (destino / f"{fecha}.json").write_text(json.dumps(
            {"fecha": fecha, "estado": estado, "eventos": eventos, "viajes": filas_v, "rechazos": filas_r},
            separators=(",", ":"), ensure_ascii=False, allow_nan=False), encoding="utf-8")
        fechas.append({"fecha": fecha, "viajes": salen,
                       "rebalanceos": int((dia["evento"] == "rebalanceo").sum()),
                       "solicitudes": salen + int(perdidas.sum()),
                       **{k: int((perdidas & (tipo_r == n)).sum()) for k, n in RECHAZOS.items()}})
    return fechas


def exportar_solicitudes(viajes, wh, t0v, t1v):
    """Datos observados de cada solicitud que se ve un día (sale ese día o sigue en curso a las 00:00)."""
    destino = SALIDA / "solicitudes"
    destino.mkdir(parents=True, exist_ok=True)
    inicio0 = int(pd.Timestamp("2021-02-01").value // 10**9)
    for inicio in range(inicio0, inicio0 + 28 * 86400, 86400):
        fin = inicio + 86400
        sel = np.flatnonzero((t0v < fin) & ((t0v >= inicio) | (t1v > inicio)))
        fecha = pd.Timestamp(inicio, unit="s").date().isoformat()
        filas = {str(int(viajes.trip_id.iat[i])): [
            str(viajes.idS.iat[i]), round(float(viajes.lonO.iat[i]), 6), round(float(viajes.latO.iat[i]), 6),
            round(float(viajes.lonD.iat[i]), 6), round(float(viajes.latD.iat[i]), 6), round(float(viajes.dis_m.iat[i])),
            int(viajes.tt_s.iat[i]), round(float(wh[i]), 1)] for i in sel}
        (destino / f"{fecha}.json").write_text(json.dumps(filas, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def metricas(res, est, anclajes, cargadores, ventanas, wh_por_s, eta, papel, dias, m_o, m_d, ok):
    traza, ses = res.traza_carga, res.sesiones
    cap = cargar_config()["patinete"]["bateria_wh"]
    llegadas = traza.loc[traza.evento.eq("llegada"), "energia_wh"].to_numpy()
    t0, t1 = float(traza.t.min()), float(traza.t.max())
    curva = curva_potencia(ses, wh_por_s, eta, t0, t1)
    energia_ses = (ses.fin - ses.inicio).to_numpy(float) * wh_por_s
    sol = acumulado(ses.fin.to_numpy(float), ventanas) - acumulado(ses.inicio.to_numpy(float), ventanas)
    fuera = energia_ses - sol * wh_por_s
    por_est = np.bincount(ses.estacion, weights=energia_ses, minlength=len(est)) / dias
    fuera_est = np.bincount(ses.estacion, weights=fuera, minlength=len(est)) / dias
    elegida = next((i for i, sid in enumerate(est.station_id) if papel.get(sid) == "elegida"), None)
    r = res.resumen
    acceso = np.r_[m_o[ok], m_d[ok]]
    return {
        "solicitudes": r["solicitudes"], "cubiertas": r["cubiertas"], "atendidos": r["n_atendido"],
        "sin_patinete": r["n_sin_patinete"], "sin_anclaje": r["n_sin_anclaje"],
        "sin_cobertura": r["n_sin_cobertura"], "sin_bateria": r["n_sin_bateria"],
        "pct_cubiertas": 100 * r["cubiertas"] / r["solicitudes"], "pct_atendidos": 100 * r["n_atendido"] / r["solicitudes"],
        "estaciones": len(est), "flota": r["flota"], "anclajes": int(anclajes.sum()), "cargadores": int(cargadores.sum()),
        "potencia_instalada_kw": float(cargadores.sum() * wh_por_s * 3600 / eta / 1000),
        "kwh_dia_bateria": float(energia_ses.sum() / dias / 1000),
        "kwh_dia_ac": float(energia_ses.sum() / eta / dias / 1000),
        "pico_red_kw_ac": float(curva.max() * 3600 / PASO_S / 1000),
        "pct_fuera_sol": float(100 * fuera.sum() / max(energia_ses.sum(), 1e-9)),
        "soc_min_pct": float(100 * llegadas.min() / cap), "soc_p05_pct": float(100 * np.quantile(llegadas, .05) / cap),
        "acceso_p50_m": float(np.median(acceso)), "acceso_p90_m": float(np.quantile(acceso, .9)),
        "patinetes_movidos": r["patinetes_movidos"], "km_rebalanceo": r["km_rebalanceo"],
        "fase3": None if elegida is None else {
            "estacion": f"E{elegida + 1:03d}", "kwh_dia_ac": float(por_est[elegida] / eta / 1000),
            "kwh_dia_fuera_sol_ac": float(fuera_est[elegida] / eta / 1000)},
    }, por_est


def exportar(args):
    red_nombre, dist, politica, flota, viajes, wh, ventanas = args
    cfg = cargar_config()
    pat = cfg["patinete"]
    from estacion_recarga.demanda import cargar_ajustes
    eta = cargar_ajustes()["demanda"]["eta_cargador"]
    wh_por_s = pat["bateria_wh"] / (3600 * pat["tiempo_recarga_h"])
    est, fichas, red, dem, pie, stock, anclajes, cargadores, res = simular_escenario(
        red_nombre, dist, politica, flota, viajes, wh, ventanas)
    eid = ident(red_nombre, dist, politica, flota)
    t0v, t1v = dem.t_o, dem.t_d
    o, d, m_o, m_d, ok = accesos(viajes, red, res, pie)
    resultado = res.viajes.resultado.to_numpy()
    destino = SALIDA / "escenarios" / eid
    if destino.exists():
        shutil.rmtree(destino)
    (destino / "dias").mkdir(parents=True)
    fechas = exportar_dias(destino / "dias", res.traza_carga, viajes, t0v, t1v, res.unidad_viaje, o, d, m_o, m_d,
                           resultado, POLITICAS[politica][1])
    papel = papel_recarga(red_nombre)
    medidas, por_est = metricas(res, est, anclajes, cargadores, ventanas, wh_por_s, eta, papel, len(fechas), m_o, m_d, ok)
    estaciones = []
    for i, (s, f) in enumerate(zip(est.itertuples(), fichas.to_dict("records"))):
        estaciones.append({
            "i": i, "nombre": f"E{i + 1:03d}", **f, "patinetes": int(stock[i]), "anclajes": int(anclajes[i]),
            "cargadores": int(cargadores[i]),
            "salidas_mes": int(res.estaciones.salidas.iat[i]), "llegadas_mes": int(res.estaciones.llegadas.iat[i]),
            "kwh_dia": round(float(por_est[i]) / 1000, 4), "recarga": papel.get(s.station_id, ""),
        })
    criterio, objetivo = REDES[red_nombre]
    conf = cargar_criterios()
    info = {"id": eid, "red": red_nombre, "criterio": criterio, "etiqueta_criterio": conf["criterios"][criterio]["etiqueta"],
            "objetivo": objetivo, "distancia": dist, "carga": politica, "etiqueta_carga": POLITICAS[politica][0],
            "variante_flota": flota}
    web = {
        "escenario": info, "red": red_nombre, "modelo_consumo": MODELO, "flota": int(stock.sum()),
        "anclajes": int(anclajes.sum()), "bateria_wh": float(pat["bateria_wh"]),
        "horas_recarga": float(pat["tiempo_recarga_h"]), "reserva_pct": float(conf["diseno"]["reserva_bateria_pct"]),
        "politica": POLITICAS[politica][1], "dias": fechas, "estaciones": estaciones, "medidas": medidas,
        "fuentes": {"direcciones": "OpenStreetMap (© OpenStreetMap contributors, ODbL)",
                    "fotos": "Wikimedia Commons (autor y licencia en cada foto)",
                    "paradas": "GTFS de Roma Mobilità", "calles": "OpenStreetMap (rutas a pie de T94)"},
    }
    assert sum(f["viajes"] for f in fechas) == medidas["atendidos"], eid
    assert sum(f["solicitudes"] for f in fechas) == medidas["solicitudes"], eid
    escribir(destino / "red.json", web)
    print(f"{eid}: {medidas['atendidos']} atendidos, pico {medidas['pico_red_kw_ac']:.2f} kW", flush=True)
    return {**info, **medidas}


def red_actual(viajes):
    """Las 128 estaciones de la referencia, con su stock y anclajes, aceptando con cada regla."""
    mov = cargar_config()["movilidad"]
    conf = cargar_criterios()["criterios"]
    est, _ = red_de("r300")
    filas = []
    for dist in ("recta", "pie"):
        pie = cargar_pie(viajes.trip_id.to_numpy(), est.station_id.to_numpy()) if dist == "pie" else None
        for slug in ("r300", "r400", "r500", "x25"):
            red = Red.de_tabla(est, conf[slug].get("radio_m", 300))
            dem = demanda(viajes, red, conf[slug], mov["factor_rodeo"], pie=pie)
            r = simular(dem, red, est.stock_inicial.to_numpy(int), est.anclajes.to_numpy(int),
                        mov["rebalanceo_base_patinetes_dia"]).resumen
            filas.append({"criterio": slug, "distancia": dist, "cubiertas": r["cubiertas"], "atendidos": r["n_atendido"],
                          "sin_patinete": r["n_sin_patinete"], "sin_anclaje": r["n_sin_anclaje"],
                          "sin_cobertura": r["n_sin_cobertura"]})
    return filas


def barrido():
    """Curvas de T91 (en recta): viajes y recursos frente al número de estaciones."""
    salida = {}
    for slug in ("r300", "r400", "r500", "x25"):
        t = pd.read_csv(MOV / f"T91_barrido_{slug}.csv")
        salida[slug] = t[["estaciones", "pct_cubiertas", "n_atendido", "flota", "anclajes", "kwh_dia_bateria",
                          "p90_pie_origen_m"]].round(2).to_dict("records")
    return salida


def contrastar_t105(filas):
    """La referencia con cada política de carga reproduce el febrero de T105 (mismas cifras de la memoria)."""
    t105 = pd.read_csv(RECARGA / "T105_resumen.csv").query("escenario == 'febrero'").set_index("politica")
    for f in filas:
        if f["red"] != "r300" or f["distancia"] != "recta" or f["variante_flota"] or f["carga"] not in ("anclaje", "compartido"):
            continue
        t = t105.loc[POLITICAS[f["carga"]][1]]
        dias = pd.Timestamp("2021-02-01").days_in_month
        pares = [(f["atendidos"], t.n_atendido), (f["cargadores"], t.cargadores),
                 (f["potencia_instalada_kw"], t.potencia_instalada_kw), (f["pico_red_kw_ac"], t.pico_red_kw_15min),
                 (f["kwh_dia_ac"] * dias, t.red_ac_kwh)]
        assert all(np.isclose(a, b, rtol=1e-3) for a, b in pares), (f["id"], pares)


def principal():
    pedidos = set(sys.argv[1:])
    viajes = viajes_mes().reset_index(drop=True)
    wh = preparar(viajes)
    t32, _ = fichas_t86()
    ventanas = ventanas_sol(float(t32.lat.mean()), float(t32.lon.mean()))
    t0v, t1v = segundos(viajes.tsO), segundos(viajes.tsD)
    exportar_solicitudes(viajes, wh, t0v, t1v)
    trabajos = [(*e, viajes, wh, ventanas) for e in escenarios() if not pedidos or ident(*e) in pedidos]
    with ProcessPoolExecutor(max_workers=4) as ex:
        filas = list(ex.map(exportar, trabajos))
    contrastar_t105(filas)
    catalogo = SALIDA / "escenarios.json"
    anterior = json.loads(catalogo.read_text(encoding="utf-8")) if pedidos and catalogo.exists() else {}
    previo = {e["id"]: e for e in anterior.get("escenarios", [])}
    previo.update({f["id"]: f for f in filas})
    orden = [ident(*e) for e in escenarios()]
    pd.DataFrame([previo[i] for i in orden if i in previo]).drop(columns=["fase3"]).to_csv(
        MOV / "T95_escenarios.csv", index=False, lineterminator="\n", float_format="%.6f")
    actual = anterior.get("red_actual", []) if pedidos else red_actual(viajes)
    if actual:
        pd.DataFrame(actual).to_csv(MOV / "T95_red_actual.csv", index=False, lineterminator="\n")
    escribir(catalogo, {
        "por_defecto": POR_DEFECTO, "escenarios": [previo[i] for i in orden if i in previo],
        "red_actual": actual, "barrido": barrido(),
        "politicas": {k: v[0] for k, v in POLITICAS.items()}, "ventanas_sol": len(ventanas),
    })
    # La vista antigua (un solo escenario en la raíz) queda sustituida por los escenarios.
    for viejo in (SALIDA / "red.json", SALIDA / "dias"):
        if viejo.is_dir():
            shutil.rmtree(viejo)
        elif viejo.exists():
            viejo.unlink()
    print(f"{len(filas)} escenarios exportados")


if __name__ == "__main__":
    principal()
