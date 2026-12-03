"""T108–T110. Horizonte urbano, emplazamiento y balance económico anual."""

import gzip
import json
from functools import lru_cache

import numpy as np
import pandas as pd
import yaml
from pyproj import Transformer
from shapely import unary_union
from shapely.geometry import Point

import anual
import balance
import costes
import emplazamiento as emp
import solar
from bateria import Carga
from comun.config import cargar_config, ruta
from comun.datos import cargar_viajes
from fuentes_solar_red import GIS, OSM, PV, RAIZ, estaciones, parametros_t52, valida_pv
from inventario import Demanda, Red, simular
from redes import distancias, extremos


TABLAS = RAIZ / "resultados/tablas/estacion_recarga"
FIGURAS = RAIZ / "resultados/figuras/estacion_recarga"
A_WGS = Transformer.from_crs(32633, 4326, always_xy=True)
TILT = parametros_t52()["tilt"]
AZIMUT = parametros_t52()["azimuth"]


def capas_osm():
    elementos = {}
    comprimidos = [(OSM / f"sector_{i}_{j}.json.gz") for i in range(3) for j in range(3)]
    completas = all(p.is_file() for p in comprimidos)
    if not completas:
        # La capa cartográfica archivada abarca 320 m alrededor de la red. Conserva
        # la altura estimada a 3 m por planta, pero no la procedencia de cada altura.
        web = json.loads((RAIZ / "frontend/public/estaciones/edificios.json").read_bytes())
        lon0, lat0 = web["origen"]
        escala = web["escala"]
        def puntos(anillo):
            return [{"lon": lon0 + x * escala, "lat": lat0 + y * escala}
                    for x, y in zip(anillo[::2], anillo[1::2])]
        for i, (altura, *anillos) in enumerate(web["edificios"]):
            miembros = [{"type": "way", "role": "outer" if k == 0 else "inner",
                         "geometry": puntos(a + a[:2])} for k, a in enumerate(anillos)]
            elementos["edificio", i] = {"type": "relation", "id": i, "members": miembros,
                                        "tags": {"building": "yes", "height": altura / 10}}
        for i, p in enumerate(puntos(web["arboles"])):
            elementos["árbol", i] = dict(p, type="node", id=i, tags={"natural": "tree"})
    else:
        for archivo in comprimidos:
            js = solar._leer(OSM, archivo.name.removesuffix(".json.gz"))
            crudo = js["elements"]
            if any("nodes" in e and "geometry" not in e for e in crudo if e["type"] == "way"):
                crudo = emp.con_geometria(crudo)
            for x in crudo:
                clave = (x["type"], x["id"])
                if clave not in elementos or x.get("geometry"):
                    elementos[clave] = x
    raiz_osm = OSM.parent
    archivos = [raiz_osm / "accesibilidad/osm_roma_peatonal_2026-12-01.json.gz",
                raiz_osm / "accesibilidad/osm_roma_peatonal_extra_2026-12-01.json.gz"]
    if not completas:
        archivos.append(raiz_osm / "osm_roma_calles_2026-11-19.json.gz")
    for archivo in archivos:
        js = json.loads(gzip.decompress(archivo.read_bytes()))
        for x in js["elements"]:
            elementos.setdefault((x["type"], x["id"]), x)
    filas = []
    for e in elementos.values():
        puntos = e.get("geometry") or [p for m in e.get("members", []) for p in (m.get("geometry") or [])]
        if e["type"] == "node":
            puntos = [e]
        if puntos:
            filas.append((e, min(p["lon"] for p in puntos), min(p["lat"] for p in puntos),
                          max(p["lon"] for p in puntos), max(p["lat"] for p in puntos)))
    datos, *cotas = zip(*filas)
    return datos, np.asarray(cotas), completas


def reloj_demanda(kwh, reloj):
    civil = pd.date_range("2021-01-01", periods=len(kwh), freq="h")
    zonal = civil.tz_localize("Europe/Rome", ambiguous=True, nonexistent="shift_forward")
    demanda = pd.Series(kwh, index=zonal).groupby(level=0).sum().reindex(reloj, fill_value=0)
    np.testing.assert_allclose(demanda.sum(), kwh.sum())
    return demanda


def irradiancia(f, reloj, lat, lon):
    alt, az = emp.posicion_solar(reloj.tz_convert("UTC") + pd.Timedelta(minutes=30), lat, lon)
    horizonte = np.floor(az).astype(int) % 360
    a, b = np.radians(alt), np.radians(TILT)
    cos = np.sin(a) * np.cos(b) + np.cos(a) * np.sin(b) * np.cos(np.radians(az - AZIMUT))
    directa = np.clip(f.dn.to_numpy() * np.maximum(cos, 0), 0, f.poa.to_numpy())
    return alt, horizonte, directa


def sombrear(f, sol, horizonte):
    """Conserva el residual difuso/reflejado y atenúa el AC por la fracción de POA restada."""
    alt, az, directa = sol
    oculto = alt <= horizonte[az]
    poa = f.poa.to_numpy()
    perdida = np.divide(directa * oculto, poa, out=np.zeros_like(directa), where=poa > 0)
    return np.maximum(f.ac.to_numpy(), 0) * (1 - perdida) / 1000


def candidatos(capas, ancho, largo):
    libre, _ = emp.suelo_libre(capas)
    peatonal = unary_union([p["geom"].buffer(ancho / 2 + 0.5) for p in capas["peatonal"]
                           if p["highway"] in {"footway", "pedestrian"}] + capas["areas"])
    limites = peatonal.intersection(libre)
    radio = emp.ajustes()["radio_superficie_m"]
    for x, y in [(0, 0)] + [(x, y) for x in range(-24, 25, 4) for y in range(-24, 25, 4)
                            if 0 < np.hypot(x, y) <= radio]:
        p = Point(x, y)
        if not limites.covers(p):
            continue
        orientaciones = [g["geom"] for g in capas["peatonal"]
                          if g["highway"] in {"footway", "pedestrian"} and g["geom"].distance(p) <= 3]
        ejes = {0, 90}
        for g in orientaciones:
            t = g.project(p)
            a, b = g.interpolate(max(0, t-3)), g.interpolate(min(g.length, t+3))
            ejes.add(round(np.degrees(np.arctan2(b.x-a.x, b.y-a.y)) % 180))
        caben = 0
        for eje in sorted(ejes):
            techo = emp.marquesina((x, y), eje, largo, ancho)
            if limites.covers(techo):
                modulos, _ = solar.modulos_en_cubierta(largo, ancho, eje, TILT)
                caben = max(caben, modulos)
        if caben:
            yield (x, y), caben


def seleccion(e, datos, cotas, f, sol, coords, i, puntas, cuentas, radios, separacion, osm_completo):
    cfg = emp.ajustes()
    x0, y0 = emp.A_UTM.transform(e.lon, e.lat)
    w, s, emax, n = cotas
    cerca = (w <= e.lon + .003) & (emax >= e.lon - .003) & (s <= e.lat + .0025) & (n >= e.lat - .0025)
    elementos = [datos[j] for j in np.flatnonzero(cerca)]
    elementos = [x for x in elementos if not (
        x.get("tags", {}).get("highway") in {"footway", "pedestrian"}
        and (x["tags"].get("foot") in {"no", "private"} or x["tags"].get("access") in {"no", "private"})
    )]
    capas = emp.geometrias(e.station_id, e.lon, e.lat, elementos_osm=elementos)
    obs = [(b["geom"], b["altura_m"]) for b in capas["edificios"]]
    if osm_completo:
        capas4 = emp.geometrias(e.station_id, e.lon, e.lat, cfg["altura_planta_sensibilidad_m"], elementos_osm=elementos)
        obs4 = [(b["geom"], b["altura_m"]) for b in capas4["edificios"]]
    else:
        # Cota superior si todas las alturas procedieran de plantas estimadas.
        factor = cfg["altura_planta_sensibilidad_m"] / cfg["altura_planta_m"]
        obs4 = [(g, h * factor) for g, h in obs]
    arboles = [(p.buffer(cfg["arbol_radio_m"]), cfg["arbol_altura_m"]) for p in capas["arboles"]]
    altura = cfg["altura_marquesina_m"]
    base = sombrear(f, sol, emp.horizonte(obs, altura_obs=altura))
    mejor = None
    d0 = distancias(puntas, coords[i:i+1])[:, 0]
    for punto, modulos in candidatos(capas, cfg["fondo_marquesina_m"], e.anclajes * cfg["paso_anclaje_m"]):
        xy = A_WGS.transform(x0+punto[0], y0+punto[1])
        if punto != (0, 0):
            distancia = distancias(np.asarray([xy]), coords)[0]
            distancia[i] = np.inf
            if np.min(distancia) < separacion:
                continue
            dd = distancias(puntas, np.asarray([xy]))[:, 0]
            if any(np.any((c == 1) & (d0 <= r) & (dd > r)) for c, r in zip(cuentas, radios)):
                continue
        pv = sombrear(f, sol, emp.horizonte(obs, punto, altura))
        puntuacion = (pv.sum(), -np.hypot(*punto))
        if mejor is None or puntuacion > mejor[0]:
            mejor = puntuacion, punto, xy, modulos, pv
    if mejor is None:
        mejor = (base.sum(), 0), (0, 0), (e.lon, e.lat), 0, base
    _, punto, xy, modulos, pv = mejor
    if punto != (0, 0):
        dd = distancias(puntas, np.asarray([xy]))[:, 0]
        for c, r in zip(cuentas, radios):
            c += (dd <= r).astype(int) - (d0 <= r)
        coords[i] = xy
    variantes = [sombrear(f, sol, emp.horizonte(o, punto, altura)) for o in (obs4, obs + arboles)]
    return base, pv, xy, float(np.hypot(*punto)), modulos, variantes, len(obs), any(
        g.covers(Point(0, 0)) for g, _ in obs)


@lru_cache
def coste_anual(modulos, bateria, kw_modulo):
    if not modulos:
        return 0.
    tabla = costes.inversion(modulos * kw_modulo, bateria.nominal_kwh, bateria.potencia_kw)
    if not bateria.nominal_kwh:
        tabla = tabla.loc[tabla.partida.isin(["Módulos FV (sistema instalado)", "O&M FV"])]
    return tabla.eur_anio.sum()


def rentable(ahorro, coste):
    return ahorro >= coste


def evaluar(demanda, pv, maxmod, kwmod, tarifa, co2):
    variantes = [(0, balance.SIN_BATERIA)] + [
        (m, b) for m in range(1, maxmod+1)
        for b in [balance.SIN_BATERIA, *(balance.Bateria.del_enunciado(f"b{k}") for k in (4, 8, 12))]
    ]
    filas = []
    for m, b in variantes:
        t = balance.simular(demanda, pv * m * kwmod, b)
        if not balance.cierre(t)[0]:
            raise ValueError("Balance de energía abierto.")
        q = balance.indicadores(t)
        mes = anual.mensual(t)
        coste = coste_anual(m, b, kwmod)
        evitada = q["demanda_kwh"] - q["red_kwh"]
        ahorro = evitada * tarifa
        filas.append((dict(
            modulos=m, bateria_kwh=b.nominal_kwh, autoconsumo_pct=q["autoconsumo_pct"],
            autonomia_pct=q["autonomia_horas_pct"], red_kwh=q["red_kwh"], vertido_kwh=q["vertido_kwh"],
            peor_mes_pct=mes.autonomia_horas_pct.min(), energia_fv_kwh=q["solar_kwh"],
            coste_fv_anual_eur=coste, coste_total_eur=coste + q["red_kwh"] * tarifa,
            ahorro_eur=ahorro, saldo_eur=ahorro-coste, co2_evitado_kg=evitada * co2 / 1000,
            tarifa_equilibrio_eur_kwh=coste/evitada if evitada > 0 else np.nan,
            rentable=rentable(ahorro, coste),
        ), t))
    mejor = min((par for par in filas if par[0]["rentable"]),
                key=lambda par: (par[0]["coste_total_eur"], par[0]["modulos"]))
    return [f for f, _ in filas], mejor


def comprobar_movilidad(viajes, red, coords, radio, pat, reserva, limite):
    matrices = []
    for nombre, tabla in (("oficial", red), ("candidata", red.assign(lon=coords[:, 0], lat=coords[:, 1]))):
        r = Red.de_tabla(tabla, radio)
        d = Demanda.de_viajes(viajes, r)
        wh = viajes.dis_m.to_numpy() * pat["consumo_wh_km"] / 1000
        c = Carga(wh, pat["bateria_wh"], pat["tiempo_recarga_h"], reserva, politica="compartidos",
                  cargadores=tuple(np.ones(r.n, int)))
        s = simular(d, r, tabla.stock_inicial, tabla.anclajes, limite, carga=c).resumen
        matrices.append(dict(red=nombre, cubiertas=s["cubiertas"], atendidas=s["n_atendido"],
                             sin_bateria=s["n_sin_bateria"], cobertura_pct=100*s["cubiertas"]/len(viajes)))
    return pd.DataFrame(matrices)


def validar_colosseo():
    original, _ = solar.pvwatts_publicado()
    ficha = pd.read_csv(TABLAS / "T52_resumen.csv").iloc[0]
    np.testing.assert_allclose(original.ac.sum() / 1000, ficha.anual_ac_kwh_kwp, atol=1e-6)
    np.testing.assert_allclose(solar.febrero(original).ac.sum() / 1000, ficha.feb_ac_kwh_kwp, atol=1e-6)
    bateria = pd.read_csv(TABLAS / "T55_ficha_diseno.csv").iloc[0]
    demanda = balance.demanda_febrero(ficha.station_id)
    t = balance.simular(demanda, bateria.kwp * balance.solar_febrero_kwp(),
                        balance.Bateria.del_enunciado(f"b{int(bateria.bateria_nominal_kwh)}"))
    q = balance.indicadores(t)
    np.testing.assert_allclose(q["autonomia_horas_pct"], bateria.autonomia_ref_pct, atol=1e-6)
    np.testing.assert_allclose(q["demanda_kwh"], bateria.demanda_feb_kwh, atol=1e-6)
    nuevo = solar._marco_pvwatts(valida_pv(solar._leer(PV, ficha.station_id)))
    return pd.DataFrame([{
        "station_id": ficha.station_id, "t52_kwh_kwp": original.ac.sum()/1000,
        "nueva_consulta_kwh_kwp": nuevo.ac.sum()/1000, "t55_autonomia_pct": q["autonomia_horas_pct"],
        "t55_demanda_feb_kwh": q["demanda_kwh"],
    }])


def publicar():
    from acogida import cargar_criterios

    conf = cargar_config()
    rec = solar.ajustes()
    energia = yaml.safe_load((RAIZ / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))
    if energia["solar_red_anual"] != {
        "criterio": "ahorro_eur_anio_gte_coste_anualizado", "incluir_excedente_como_ingreso": False,
    }:
        raise ValueError("El criterio solar configurado no coincide con el balance.")
    tarifa = energia["carga_red_anual"]["tarifa_eurostat_ia_eur_kwh"]
    kwmod = rec["modulo"]["potencia_w"] / 1000
    co2 = costes.ajustes()["factor_co2_g_kwh"]
    red = estaciones()
    datos, cotas, osm_completo = capas_osm()
    viajes = cargar_viajes()
    puntas = extremos(viajes)
    coords = red[["lon", "lat"]].to_numpy(copy=True)
    desde = distancias(puntas, coords)
    c = cargar_criterios()
    radio, separacion = c["criterios"]["r300"]["radio_m"], c["barrido"]["separacion_min_m"]
    radios = radio, radio / conf["movilidad"]["factor_rodeo"]
    cuentas = [(desde <= r).sum(axis=1) for r in radios]
    del desde
    filas, alternativas, contraste = [], [], []
    horas_red, horas_fv, horas_demanda = [], [], []
    with np.load(ruta("viajes_limpios").parent / "T106_plana_carga_ac.npz", allow_pickle=False) as p:
        np.testing.assert_array_equal(p["station_id"], red.station_id)
        demand = p["kwh_hora"]
    for i, e in enumerate(red.itertuples()):
        js = valida_pv(solar._leer(PV, e.station_id))
        f = solar._marco_pvwatts(js)
        sol = irradiancia(f, f.index, e.lat, e.lon)
        base, pv, xy, metros, maxmod, variantes, obst, dentro = seleccion(
            e, datos, cotas, f, sol, coords, i, puntas, cuentas, radios, separacion, osm_completo)
        d = reloj_demanda(demand[i], f.index)
        opciones, (elegida, t) = evaluar(d, pv, maxmod, kwmod, tarifa, co2)
        libre = f.ac.sum() / 1000
        sombra = lambda p: 100 * (1 - p.sum() / libre)
        alternativas.extend(dict(station_id=e.station_id, **z) for z in opciones)
        filas.append(dict(station_id=e.station_id, lon=e.lon, lat=e.lat, lon_candidata=xy[0],
                          lat_candidata=xy[1], movida_m=metros, modulos_caben=maxmod, edificios=obst,
                          punto_original_en_edificio=dentro,
                          pv_sin_sombra_kwh_kwp=libre, pv_base_kwh_kwp=base.sum(), pv_kwh_kwp=pv.sum(),
                          pv_feb_kwh_kwp=pv[f.index.month == 2].sum(), sombra_base_pct=sombra(base),
                          sombra_candidata_pct=sombra(pv), sombra_4m_pct=sombra(variantes[0]),
                          sombra_arboles_pct=sombra(variantes[1]), demanda_kwh=d.sum(),
                          osm_original=osm_completo,
                          decision="solar" if elegida["modulos"] else "red", **elegida))
        horas_red.append(t.red.to_numpy())
        horas_fv.append(t.solar.to_numpy())
        horas_demanda.append(t.demanda.to_numpy())
        if (GIS / f"{e.station_id}.json.gz").exists():
            dato = solar._leer(GIS, e.station_id)["outputs"]["totals"]["fixed"]["E_y"]
            contraste.append(dict(station_id=e.station_id, pvwatts_kwh_kwp=libre,
                                   pvgis_kwh_kwp=dato, diferencia_pct=100*(libre/dato-1)))
        print(f"Balance {i+1}/128", flush=True)
    sitio = pd.DataFrame(filas)
    opciones = pd.DataFrame(alternativas)
    renta = sitio.decision.eq("solar")
    demanda_red = np.sum(horas_demanda, axis=0)
    red_neta, fv = np.sum(horas_red, axis=0), np.sum(horas_fv, axis=0)
    meses = pd.DataFrame(dict(mes=f.index.month, red_kwh=red_neta, demanda_kwh=demanda_red,
                              solar_kwh=fv, pico_red_kw=red_neta, coste_eur=red_neta*tarifa))
    meses = meses.groupby("mes", as_index=False).agg({
        "red_kwh": "sum", "demanda_kwh": "sum", "solar_kwh": "sum", "pico_red_kw": "max", "coste_eur": "sum",
    })
    resumen = pd.DataFrame([dict(
        estaciones=len(sitio), con_solar=int(renta.sum()), solo_red=int((~renta).sum()),
        candidatas_movidas=int(sitio.movida_m.gt(0).sum()), con_encaje=int(sitio.modulos_caben.gt(0).sum()),
        demanda_kwh=demanda_red.sum(), red_kwh=red_neta.sum(), solar_kwh=fv.sum(), pico_red_kw=red_neta.max(),
        coste_electricidad_eur=red_neta.sum()*tarifa, coste_fv_anual_eur=sitio.coste_fv_anual_eur.sum(),
        co2_evitado_kg=sitio.co2_evitado_kg.sum(), tarifa_eur_kwh=tarifa,
    )])
    movilidad = comprobar_movilidad(viajes, red, coords, radio, conf["patinete"],
                                     c["diseno"]["reserva_bateria_pct"],
                                     conf["movilidad"]["rebalanceo_base_patinetes_dia"])
    mejor_fv = opciones.query("modulos > 0").sort_values("saldo_eur", ascending=False).head(1)
    t105 = pd.read_csv(TABLAS / "T105_resumen.csv").query("politica == 'compartidos'")
    t105 = t105.loc[~t105.escenario.str.startswith("febrero"), [
        "escenario", "cargadores", "potencia_instalada_kw", "red_ac_kwh", "coste_electricidad_eur", "pico_red_kw_15min",
    ]]
    for nombre, tabla in dict(T107_contraste=pd.DataFrame(contraste), T107_control=validar_colosseo(),
                              T108_movilidad=movilidad, T109_estaciones=sitio,
                              T109_opciones=opciones, T109_mensual=meses, T109_resumen=resumen,
                              T109_mejor_fv=mejor_fv, T109_red_sensibilidad=t105).items():
        tabla.to_csv(TABLAS / f"{nombre}.csv", index=False, lineterminator="\n", float_format="%.8f")
    figuras(sitio, opciones)
    return resumen, movilidad


def figuras(sitio, opciones):
    from matplotlib.collections import LineCollection
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 7), layout="constrained")
    for tema, color, ancho in (("calles", "#e4e6e9", .35), ("agua", "#accbe4", 1.3)):
        p = OSM.parent / f"osm_roma_{tema}_2026-11-19.json.gz"
        lineas = [
            [(p["lon"], p["lat"]) for p in e["geometry"]]
            for e in json.loads(gzip.decompress(p.read_bytes()))["elements"] if e.get("geometry")
        ]
        ax.add_collection(LineCollection(lineas, colors=color, linewidths=ancho, zorder=0))
    puntos = ax.scatter(sitio.lon, sitio.lat, c=sitio.sombra_base_pct, cmap="viridis_r", edgecolor="white", s=38)
    ax.set(title="Pérdida fotovoltaica estimada por sombra urbana", xlabel="Longitud (°)", ylabel="Latitud (°)")
    ax.set_aspect(1 / np.cos(np.radians(sitio.lat.mean())))
    ax.set_xlim(sitio.lon.min() - .006, sitio.lon.max() + .006)
    ax.set_ylim(sitio.lat.min() - .005, sitio.lat.max() + .005)
    ax.text(.01, .01, "© OpenStreetMap contributors (ODbL)", transform=ax.transAxes, fontsize=7)
    fig.colorbar(puntos, ax=ax, label="Pérdida anual de producción (%)")
    fig.savefig(FIGURAS / "T110_sombra_roma.pdf")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    fv = opciones.loc[opciones.modulos.gt(0)].copy()
    for bat, grupo in fv.groupby("bateria_kwh"):
        ax.scatter(grupo.autonomia_pct, grupo.coste_total_eur, s=12, alpha=.5, label=f"{bat:g} kWh")
    ax.set(title="Coste y autonomía en las opciones con paneles", xlabel="Horas con demanda sin importar red (%)",
           ylabel="Electricidad y equipo anualizado (€/año)")
    if not fv.empty:
        ax.legend(title="Batería")
    fig.savefig(FIGURAS / "T110_coste_autonomia.pdf")
    plt.close(fig)


if __name__ == "__main__":
    for tabla in publicar():
        print(tabla.to_string(index=False))
