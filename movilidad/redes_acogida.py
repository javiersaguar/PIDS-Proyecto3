"""T88. Redes comparables con candidatos H3 ajustados a los lugares de T86."""

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from accesibilidad import ORDEN_TIPO, paradas, puntos_posibles
from acogida import cargar_criterios, demanda
from comun.config import cargar_config
from comun.figuras import guardar_figura, plt
from inventario import Red
from redes import distancias, extremos, guardar, leer
from ubicacion import CoberturaSeparada, alcance, catalogo_fino, conflictos, proyectar, viajes_mes


def catalogo(viajes, res, margen):
    fino = catalogo_fino(viajes, res)
    lugares = puntos_posibles()
    par, _ = paradas()
    xy = proyectar(lugares[["lon", "lat"]].to_numpy())
    d, vecinos = cKDTree(xy).query(proyectar(fino[["lon", "lat"]].to_numpy()), k=8)
    tipo = lugares.tipo.map(ORDEN_TIPO).to_numpy()[vecinos]
    # Entre posiciones casi equidistantes, preferir aparcamientos o tramos peatonales.
    j = np.argmin(d + 4 * tipo, axis=1)
    m = d[np.arange(len(j)), j]
    indices = vecinos[np.arange(len(j)), j]
    p = lugares.iloc[indices].reset_index(drop=True)
    total = fino.rename(columns={"lon": "lon_original", "lat": "lat_original"}).copy()
    total[["lon", "lat", "tipo", "via"]] = p[["lon", "lat", "tipo", "via"]]
    total["desplazamiento_m"] = m
    total = total.loc[m <= margen].drop_duplicates(["lon", "lat"]).reset_index(drop=True)
    total[["x", "y"]] = proyectar(total[["lon", "lat"]].to_numpy())
    dp, kp = cKDTree(proyectar(par[["lon", "lat"]].to_numpy())).query(total[["x", "y"]].to_numpy())
    total["parada"] = par.iloc[kp].stop_name.to_numpy()
    total["parada_m"] = dp
    return total


def red_radial(viajes, cat, radio, s, config):
    pts = extremos(viajes)
    modelo = CoberturaSeparada(alcance(pts, cat, radio), len(viajes), conflictos(cat, s))
    min_v = np.ceil(len(viajes) * config["cobertura_viajes_pct"] / 100)
    min_e = np.ceil(len(pts) * config["cobertura_extremos_radios_pct"] / 100)

    def cumple(o, d):
        return int(((o > 0) & (d > 0)).sum()) >= min_v and int((o > 0).sum() + (d > 0).sum()) >= min_e

    red, ok = modelo.voraz(min_v)
    if not ok:
        raise ValueError(f"No se llega al objetivo de viajes con el radio {radio}")
    o, d = modelo.cuentas(red)
    libres = modelo.bloqueados(red) == 0
    libres[red] = False
    while not cumple(o, d):
        ganancia = modelo.Ot @ (o == 0).astype(int) + modelo.Dt @ (d == 0).astype(int)
        j = int(np.argmax(np.where(libres, ganancia, -1)))
        if not libres[j] or ganancia[j] == 0:
            raise ValueError("No se alcanza el objetivo de acceso por extremo")
        red.append(j)
        libres[j] = False
        libres[modelo.conf[[j]].indices] = False
        o += modelo.O[:, [j]].toarray().ravel()
        d += modelo.D[:, [j]].toarray().ravel()
    # Retirar estaciones redundantes frente a ambos objetivos.
    for j in sorted(red, key=lambda i: cat.extremos.iloc[i]):
        co = o - modelo.O[:, [j]].toarray().ravel()
        cd = d - modelo.D[:, [j]].toarray().ravel()
        if cumple(co, cd):
            red.remove(j)
            o, d = co, cd
    return cat.iloc[sorted(red)].copy()


def red_relativa(viajes, semilla, mult, factor, config):
    # Se usa toda la compatibilidad OD de un conjunto accesible y separado.
    ll = semilla[["lon", "lat"]].to_numpy()
    r = len(ll)
    n = len(viajes)
    d = distancias(extremos(viajes), ll) * factor
    entre = distancias(ll, ll)
    presupuesto = viajes.dis_m.to_numpy() * mult
    pares = np.empty((n, r, r), dtype=bool)
    for i in range(0, n, 256):
        j = min(n, i + 256)
        pares[i:j] = d[i:j, :, None] + entre + d[n+i:n+j, None, :] < presupuesto[i:j, None, None]
    min_v = np.ceil(n * config["cobertura_viajes_pct"] / 100)
    red = list(range(r))
    total = pares.sum(axis=(1, 2))
    if (total > 0).sum() < min_v:
        raise ValueError("La semilla accesible no cubre el objetivo con el criterio relativo")
    while len(red) > 1:
        vitales = (pares.sum(axis=1) + pares.sum(axis=2) - pares.diagonal(axis1=1, axis2=2)) == total[:, None]
        perdidas = (vitales & (total > 0)[:, None]).sum(axis=0)
        j = int(np.argmin(perdidas))
        if (total > 0).sum() - perdidas[j] < min_v:
            break
        total -= pares[:, j, :].sum(axis=1) + pares[:, :, j].sum(axis=1) - pares[:, j, j]
        red.pop(j)
        mascara = np.arange(len(red) + 1) != j
        pares = pares[:, mascara, :][:, :, mascara]
    return semilla.iloc[red].copy()


def publicar(slug, criterio, viajes, est, s, conf, rodeo):
    est = est.rename(columns={"candidate_id": "station_id"}).sort_values("station_id").reset_index(drop=True)
    red = Red.de_tabla(est, 300)
    dem = demanda(viajes, red, criterio, rodeo)
    puntos = est[["lon", "lat"]].to_numpy()
    entre = distancias(puntos, puntos)
    np.fill_diagonal(entre, np.inf)
    d = distancias(extremos(viajes), puntos)
    minimo = entre.min()
    cobertura = float(100 * dem.cubierto.mean())
    assert minimo >= s and cobertura >= conf["cobertura_viajes_pct"]
    pct_ext = None
    if "radio_m" in criterio:
        pct_ext = float(100 * (d.min(axis=1) < criterio["radio_m"]).mean())
        assert pct_ext >= conf["cobertura_extremos_radios_pct"]
    medidas = pd.DataFrame([{"criterio": slug, "estaciones": len(est), "cubiertas": int(dem.cubierto.sum()),
                             "pct_cubiertas": cobertura, "pct_extremos_radio": pct_ext,
                             "separacion_m": minimo, "p90_recta_m": np.quantile(d.min(axis=1), .9),
                             "mediana_desplazamiento_m": est.desplazamiento_m.median()}])
    guardar(medidas, f"T88_red_{slug}")
    guardar(est, f"T88_estaciones_{slug}")
    fig, eje = plt.subplots(figsize=(7, 7), layout="constrained")
    ref = leer("T32_estaciones")
    eje.scatter(ref.lon, ref.lat, marker="x", s=18, label="T86 · 300 m", color="#595959", alpha=.55)
    for tipo, grupo in est.groupby("tipo"):
        eje.scatter(grupo.lon, grupo.lat, marker={"calle":"o","peatonal":"s","aparcamiento":"^"}[tipo], label=tipo)
    eje.set(title=f"{criterio['etiqueta']} · {len(est)} estaciones", xlabel="Longitud (°E)", ylabel="Latitud (°N)",
            aspect=1 / np.cos(np.radians(41.9)))
    eje.legend(frameon=False)
    guardar_figura(fig, "movilidad", f"T88_red_{slug}")
    print(medidas.to_string(index=False), flush=True)


def principal():
    cfg = cargar_criterios()
    b, c = cfg["barrido"], cfg["diseno"]
    s = b["separacion_min_m"]
    factor = cargar_config()["movilidad"]["factor_rodeo"]
    viajes = viajes_mes()
    cat = catalogo(viajes, b["resolucion_candidatos"], c["ajuste_m"])
    guardar(cat, "T88_candidatos_accesibles")
    semillas = {}
    for slug in ("r400", "r500"):
        criterio = cfg["criterios"][slug]
        semillas[slug] = red_radial(viajes, cat, np.nextafter(criterio["radio_m"], 0), s, c)
        publicar(slug, criterio, viajes, semillas[slug], s, c, factor)
    relativo = cfg["criterios"]["x25"]
    publicar("x25", relativo, viajes, red_relativa(viajes, semillas["r400"], relativo["multiplicador"],
                                                   factor, c), s, c, factor)


if __name__ == "__main__":
    principal()
