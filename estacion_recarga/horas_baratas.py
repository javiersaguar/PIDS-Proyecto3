"""T135–T137. ¿Compensa cargar los patinetes en las horas más baratas del mercado eléctrico?

El diseño central (T105) carga cada patinete en cuanto llega, con un cargador compartido por
estación. Aquí los cargadores solo dan potencia en las k horas más baratas de cada día, que se
conocen la víspera porque el mercado diario publica sus precios el día anterior. Si una estación
se queda con menos de `listos_min` patinetes listos, el que ocupa el cargador sigue cargando fuera
de esas horas (política `compartidos_ventanas` de movilidad/bateria.py).

Criterio fijado antes de simular (bloque `horas_baratas` de la configuración): se adopta si, cada
mes, atiende al menos el 95 % de los viajes cubiertos, sin rechazos por batería y sin bajar de la
reserva, y además rebaja al menos un 10 % el coste anual de la luz, descontando los cargadores de más.

Precios: PUN Index GME horario de 2025 (y de 2021 y la zona Centro-Sur como sensibilidad), de los
ficheros anuales del Mercato del Giorno Prima. Fonte: Gestore dei Mercati Energetici S.p.A. Se
usan sin fines comerciales, como permiten sus condiciones de uso, y no se versionan; la ficha
`.meta.json` guarda la URL y la huella. Solo la parte de energía cambia con la hora: peajes, cargas
e impuestos de la tarifa de T105 son iguales a cualquier hora y se anulan al comparar.

Cada mes de 2025 se aplica a los 28 días de febrero simulados, empezando en el primer lunes del
mes para conservar el día de la semana, y se escala a los días del mes.

- T136 (cota): con los cargadores y las estancias de la simulación base, una optimización lineal
  por estación reparte la energía de cada estancia en las horas más baratas en que el patinete está
  anclado, como si se conocieran de antemano llegadas y salidas. También se dan dos cotas más
  holgadas: sin mirar si el patinete está anclado y sin límite de cargadores.
- T137: simulación de la política en los mismos viajes, con 4, 6, 8 y 12 horas y uno o dos
  cargadores por estación, y sensibilidad a la reserva, al año y a la zona de los precios.

Uso: `python estacion_recarga/horas_baratas.py descargar` (una vez) y
`python estacion_recarga/horas_baratas.py`.
"""

import hashlib
import io
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog

from acogida import cargar_criterios
from bateria import Carga
from carga_red_anual import EPOCA, cumple, perfil_ac
from comun.config import carpeta_figuras, carpeta_tablas, cargar_config, ruta
from comun.datos import cargar_viajes
from comun.figuras import guardar_figura, plt
from demanda import cargar_ajustes
from inventario import Demanda, Red, simular
from redes import leer
from solar import _pedir

TABLAS = carpeta_tablas("estacion_recarga")
GME = ruta("externos") / "gme"
URL_GME = ("https://www.mercatoelettrico.org/it-it/Home/Esiti/Elettricita/MGP/Statistiche/DatiStorici/"
           "moduleId/10874/controller/GmeDatiStoriciItem/action/DownloadFile?fileName=Anno{anio}.zip")
LICENCIA_GME = ("Condizioni generali di utilizzo del sito www.mercatoelettrico.org: uso informativo y no comercial, "
                "citando «Fonte: Gestore dei Mercati Energetici S.p.A.». No se redistribuye el fichero.")
INICIO = pd.Timestamp("2021-02-01")  # Lunes; la simulación base cubre 28 días desde aquí.
DIAS_SIM = 28
H = DIAS_SIM * 24
DIAS_MES = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


# --- Precios del GME ---------------------------------------------------------------------------

def descargar(anios=(2025, 2021), forzar=False):
    GME.mkdir(parents=True, exist_ok=True)
    for anio in anios:
        destino = GME / f"gme_mgp_anno{anio}.zip"
        if destino.exists() and not forzar:
            continue
        url = URL_GME.format(anio=anio)
        crudo = _pedir(url)
        destino.write_bytes(crudo)
        meta = {"fuente": "Gestore dei Mercati Energetici, MGP, dati storici annuali (prezzi orari)", "url": url,
                "fichero": destino.name, "licencia": LICENCIA_GME,
                "fecha_descarga_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "sha256": hashlib.sha256(crudo).hexdigest(), "uso": "T135–T137 (estacion_recarga/horas_baratas.py)"}
        destino.with_name(destino.stem + ".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n",
                                                                   encoding="utf-8")
        print(anio, len(crudo) // 1024, "kB")


def hoja_xlsx(contenido, nombre):
    """Lee una hoja de un .xlsx con la biblioteca estándar (un .xlsx es un zip de XML)."""
    x = zipfile.ZipFile(io.BytesIO(contenido))
    hojas = dict(re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', x.read("xl/workbook.xml").decode()))
    destinos = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="([^"]+)"', x.read("xl/_rels/workbook.xml.rels").decode()))
    comunes = ["".join(t.text or "" for t in si.iter(NS + "t"))
               for si in ET.fromstring(x.read("xl/sharedStrings.xml")).iter(NS + "si")]
    filas = []
    for _, fila in ET.iterparse(io.BytesIO(x.read("xl/" + destinos[hojas[nombre]].lstrip("/").removeprefix("xl/")))):
        if fila.tag != NS + "row":
            continue
        valores = {}
        for c in fila.iter(NS + "c"):
            v = c.find(NS + "v")
            if v is not None:
                valores[re.match(r"[A-Z]+", c.get("r")).group()] = comunes[int(v.text)] if c.get("t") == "s" else v.text
        filas.append(valores)
        fila.clear()
    return pd.DataFrame(filas)


def precios(anio, zona):
    """€/MWh de cada hora en reloj civil de Roma (la hora que falta en primavera se interpola y
    las dos de otoño se promedian, como en el reloj sin saltos del simulador)."""
    destino = GME / f"gme_mgp_anno{anio}.zip"
    meta = json.loads(destino.with_name(destino.stem + ".meta.json").read_text(encoding="utf-8"))
    crudo = destino.read_bytes()
    assert hashlib.sha256(crudo).hexdigest() == meta["sha256"], f"El fichero del GME de {anio} no coincide con su ficha"
    z = zipfile.ZipFile(io.BytesIO(crudo))
    # En 2025 hay un libro horario (_60) y otro cuartohorario (_15); se usa el horario.
    nombre = next(n for n in z.namelist() if n.endswith(".xlsx") and not n.endswith("_15.xlsx"))
    t = hoja_xlsx(z.read(nombre), "Prezzi-Prices")
    cabecera = t.iloc[0]
    t = t.iloc[1:].rename(columns=lambda c: str(cabecera[c]).split("\n")[0].strip())
    col = next(c for c in t.columns if c == zona or (zona == "PUN" and c.startswith("PUN")))
    t = t.assign(dia=pd.to_datetime(t.iloc[:, 0], format="%Y%m%d"), hora=t.iloc[:, 1].astype(int),
                 eur_mwh=t[col].astype(float))
    reloj = []
    for dia, g in t.groupby("dia", sort=True):
        assert np.array_equal(g.hora, np.arange(1, len(g) + 1)) and len(g) in (23, 24, 25)
        reloj.append(pd.date_range(dia.tz_localize("Europe/Rome"), periods=len(g), freq="h").tz_localize(None))
    s = pd.Series(t.eur_mwh.to_numpy(), index=np.concatenate(reloj))
    s = s.groupby(level=0).mean()
    return s.reindex(pd.date_range(f"{anio}-01-01", f"{anio}-12-31 23:00", freq="h")).interpolate()


def precio_mes(serie, anio, mes):
    """Precios de 28 días desde el primer lunes del mes (o una semana antes si se sale del año)."""
    primero = pd.Timestamp(anio, mes, 1)
    lunes = primero + pd.Timedelta(days=(7 - primero.weekday()) % 7)
    while lunes + pd.Timedelta(hours=H - 1) > serie.index[-1]:
        lunes -= pd.Timedelta(days=7)
    p = serie.reindex(pd.date_range(lunes, periods=H, freq="h")).to_numpy()
    assert not np.isnan(p).any()
    return lunes, p


def ventanas(precio, k, inicio):
    """Intervalos (s) con las k horas más baratas de cada día, unidos si son seguidos."""
    v = []
    for d in range(DIAS_SIM):
        for h in np.sort(np.argsort(precio[d * 24:(d + 1) * 24], kind="stable")[:k]):
            a = inicio + (d * 24 + int(h)) * 3600
            if v and v[-1][1] == a:
                v[-1][1] = a + 3600
            else:
                v.append([a, a + 3600])
    return tuple(x for par in v for x in par)


# --- Simulación --------------------------------------------------------------------------------

def preparar():
    cfg, conf = cargar_config(), cargar_criterios()
    pat = cfg["patinete"]
    estaciones = leer("T39_estaciones").query("red == 'habitual' and periodo == 'mes'").sort_values("station_id").reset_index(drop=True)
    red = Red.de_tabla(estaciones, conf["criterios"]["r300"]["radio_m"])
    viajes = cargar_viajes()
    return dict(pat=pat, reserva=conf["diseno"]["reserva_bateria_pct"], red=red, dem=Demanda.de_viajes(viajes, red),
                wh=viajes.dis_m.to_numpy() * pat["consumo_wh_km"] / 1000, plazas=estaciones.anclajes.to_numpy(int),
                stock=estaciones.stock_inicial.to_numpy(int), limite=cfg["movilidad"]["rebalanceo_base_patinetes_dia"])


def correr(e, inicio, cargadores=1, horas=None, precio=None, listos_min=0, listo_pct=50.0):
    equipo = tuple(np.minimum(e["plazas"], cargadores))
    pat = e["pat"]
    extra = {} if horas is None else dict(politica="compartidos_ventanas", ventanas=ventanas(precio, horas, inicio),
                                          listos_min=listos_min, listo_pct=listo_pct)
    carga = Carga(e["wh"], pat["bateria_wh"], pat["tiempo_recarga_h"], e["reserva"], cargadores=equipo,
                  registrar_traza=True, registrar_sesiones=True, **({"politica": "compartidos"} | extra))
    return simular(e["dem"], e["red"], e["stock"], e["plazas"], e["limite"], carga=carga), int(sum(equipo))


def medir(e, r, inicio, precio, horas, eta):
    """kWh en batería por hora, precio medio pagado y servicio de una simulación."""
    pat = e["pat"]
    potencia = pat["bateria_wh"] / pat["tiempo_recarga_h"]
    h = perfil_ac(r.sesiones, e["red"].n, inicio, inicio + H * 3600, potencia, eta).sum(axis=0).reshape(H, 4).sum(axis=1)
    dentro = np.zeros(H, bool)
    if horas:
        for d in range(DIAS_SIM):
            dentro[d * 24 + np.argsort(precio[d * 24:(d + 1) * 24], kind="stable")[:horas]] = True
    f = r.resumen
    return h, dict(atendidos_pct=f["pct_atendidos_cubiertos"], rechazos_bateria=int(f["n_sin_bateria"]),
                   soc_min_pct=100 * r.traza_carga.energia_wh.min() / pat["bateria_wh"],
                   pendiente_kwh=f["pendiente_kwh"], kwh_ac=h.sum(), precio_pagado=(h * precio).sum() / h.sum(),
                   en_ventana_pct=100 * h[dentro].sum() / h.sum() if horas else np.nan,
                   pico_red_kw=h.max())


# --- T136: cota con las estancias de la simulación base -----------------------------------------

def estancias(r, potencia):
    """Energía cargada en cada estancia (de una llegada a la siguiente salida o llegada)."""
    tr = r.traza_carga.sort_values(["unidad", "t"], kind="stable")
    filas = []
    for u, g in tr.groupby("unidad", sort=False):
        ev, t, s = g.evento.to_numpy(), g.t.to_numpy(), g.estacion.to_numpy()
        for k in np.flatnonzero(np.isin(ev, ["inicio", "llegada", "rebalanceo"])):
            j = k + 1
            while j < len(ev) and ev[j] not in ("salida", "fin", "llegada", "rebalanceo"):
                j += 1
            filas.append((u, s[k], t[k], t[j] if j < len(ev) else t[-1]))
    est = pd.DataFrame(filas, columns=["unidad", "estacion", "a", "d"])
    ses = r.sesiones.assign(wh=(r.sesiones.fin - r.sesiones.inicio) / 3600 * potencia)
    m = ses.merge(est, on=["unidad", "estacion"])
    m = m.loc[(m.inicio >= m.a - 1e-6) & (m.fin <= m.d + 1e-6)]
    assert np.isclose(m.wh.sum(), ses.wh.sum())
    est = est.merge(m.groupby(["unidad", "estacion", "a"], as_index=False).wh.sum(), on=["unidad", "estacion", "a"])
    return est.loc[est.wh > 1e-6].reset_index(drop=True)


def cota_estancias(est, precio, inicio, potencia):
    """Coste mínimo (€·Wh/MWh, en batería) repartiendo cada estancia en sus horas, un cargador por estación."""
    total = 0.
    for _, g in est.groupby("estacion"):
        col, hora, tope = [], [], []
        for i, (a, d) in enumerate(zip(g.a, g.d)):
            for h in range(max(int((a - inicio) // 3600), 0), min(int(np.ceil((d - inicio) / 3600)), H)):
                solape = min(d, inicio + (h + 1) * 3600) - max(a, inicio + h * 3600)
                if solape > 0:
                    col.append(i), hora.append(h), tope.append(potencia * solape / 3600)
        n = len(col)
        r = linprog(precio[hora], A_ub=sparse.csr_matrix((np.ones(n), (hora, np.arange(n))), shape=(H, n)),
                    b_ub=np.full(H, potencia), A_eq=sparse.csr_matrix((np.ones(n), (col, np.arange(n))), shape=(len(g), n)),
                    b_eq=g.wh.to_numpy(), bounds=np.c_[np.zeros(n), tope], method="highs")
        assert r.status == 0, r.message
        total += r.fun
    return total


def cota_cargador(por_estacion, precio, potencia):
    """Cada estación compra la energía de cada día en sus horas más baratas, sin mirar quién está anclado."""
    p = precio.reshape(DIAS_SIM, 24)
    orden = np.argsort(p, axis=1, kind="stable")
    total = 0.
    for diaria in por_estacion.reshape(len(por_estacion), DIAS_SIM, 24).sum(axis=2):
        for d, e in enumerate(diaria):
            # Horas completas a la potencia del cargador en las más baratas y el resto en la siguiente.
            n = min(int(e // potencia), 23)
            total += potencia * p[d, orden[d, :n]].sum() + (e - n * potencia) * p[d, orden[d, n]]
    return total


# --- Experimento -------------------------------------------------------------------------------

def experimento():
    a = cargar_ajustes()
    hb, eta = a["horas_baratas"], a["demanda"]["eta_cargador"]
    criterios = a["carga_red_anual"]
    tarifa = criterios["tarifa_eurostat_ia_eur_kwh"]
    e = preparar()
    potencia = e["pat"]["bateria_wh"] / e["pat"]["tiempo_recarga_h"]
    inicio = int((INICIO - EPOCA).total_seconds())
    series = {(hb["anio_precios"], hb["zona"]): precios(hb["anio_precios"], hb["zona"]),
              (hb["anio_sensibilidad"], hb["zona"]): precios(hb["anio_sensibilidad"], hb["zona"]),
              (hb["anio_precios"], hb["zona_sensibilidad"]): precios(hb["anio_precios"], hb["zona_sensibilidad"])}
    central = (hb["anio_precios"], hb["zona"])
    casos = [dict(caso="actual", precios="central", horas=None, cargadores=1, listos_min=0)]
    for k in hb["horas"]:
        for c in hb["cargadores_por_estacion"]:
            casos.append(dict(caso=f"{k}h_{c}c", precios="central", horas=k, cargadores=c, listos_min=hb["listos_min"]))
    k0 = hb["horas_central"]
    for n in hb["listos_min_sensibilidad"]:
        casos.append(dict(caso=f"{k0}h_1c_listos{n}", precios="central", horas=k0, cargadores=1, listos_min=n))
    for etiqueta, clave in (("anio", (hb["anio_sensibilidad"], hb["zona"])), ("zona", (hb["anio_precios"], hb["zona_sensibilidad"]))):
        for caso in ("actual", f"{k0}h_1c"):
            casos.append(dict(caso=f"{caso}_{etiqueta}", precios=etiqueta, horas=None if caso == "actual" else k0,
                              cargadores=1, listos_min=0 if caso == "actual" else hb["listos_min"]))
    claves = {"central": central, "anio": (hb["anio_sensibilidad"], hb["zona"]), "zona": (hb["anio_precios"], hb["zona_sensibilidad"])}

    mensual, cotas, perfiles = [], [], {}
    for mes in range(1, 13):
        datos = {nombre: precio_mes(series[c], c[0], mes) for nombre, c in claves.items()}
        for caso in casos:
            desde, precio = datos[caso["precios"]]
            r, equipo = correr(e, inicio, caso["cargadores"], caso["horas"], precio, caso["listos_min"], hb["listo_pct"])
            h, m = medir(e, r, inicio, precio, caso["horas"], eta)
            mensual.append(dict(caso=caso["caso"], mes=mes, desde=desde.date(), cargadores=equipo, **m))
            if caso["caso"] in ("actual", f"{k0}h_1c"):
                perfiles.setdefault(caso["caso"], []).append(h.reshape(DIAS_SIM, 24).mean(axis=0))
            if caso["caso"] == "actual":
                desde, precio = datos["central"]
                est = estancias(r, potencia)
                por_estacion = perfil_ac(r.sesiones, e["red"].n, inicio, inicio + H * 3600, potencia, 1.0).reshape(e["red"].n, H, 4).sum(axis=2) * 1000
                base = por_estacion.sum(axis=0)
                cotas.append(dict(mes=mes, desde=desde.date(), kwh_bateria=base.sum() / 1000,
                                  precio_medio=precio.mean(), precio_base=(base * precio).sum() / base.sum(),
                                  precio_cota_estancias=cota_estancias(est, precio, inicio, potencia) / base.sum(),
                                  precio_cota_cargador=cota_cargador(por_estacion, precio, potencia) / base.sum(),
                                  precio_cota_dia=(base.reshape(DIAS_SIM, 24).sum(axis=1) * precio.reshape(DIAS_SIM, 24).min(axis=1)).sum() / base.sum()))
        print("mes", mes, flush=True)
    mensual, cotas = pd.DataFrame(mensual), pd.DataFrame(cotas)
    perfil = pd.DataFrame({"hora": np.arange(24), **{c: np.mean(v, axis=0) for c, v in perfiles.items()},
                           "precio_eur_mwh": series[central].groupby(series[central].index.hour).mean().to_numpy()})
    return resumir(mensual, cotas, hb, criterios, tarifa, eta, e), mensual, cotas, perfil


def resumir(mensual, cotas, hb, criterios, tarifa, eta, e):
    w = dict(zip(range(1, 13), DIAS_MES / DIAS_SIM))
    mensual = mensual.assign(w=mensual.mes.map(w))
    referencia = {"central": "actual", "anio": "actual_anio", "zona": "actual_zona"}
    filas = []
    for caso, x in mensual.groupby("caso", sort=False):
        etiqueta = "anio" if caso.endswith("_anio") else "zona" if caso.endswith("_zona") else "central"
        base = mensual.loc[mensual.caso.eq(referencia[etiqueta])].set_index("mes")
        x = x.set_index("mes")
        kwh_anio = (base.kwh_ac * base.w).sum()
        ahorro = ((base.precio_pagado - x.precio_pagado) / 1000 * x.kwh_ac * x.w).sum()
        servicio = all(cumple(s, rch, soc, criterios, e["reserva"]) for s, rch, soc in
                       zip(x.atendidos_pct, x.rechazos_bateria, x.soc_min_pct))
        extra = int(x.cargadores.max() - base.cargadores.max())
        ahorro_pct = 100 * ahorro / (kwh_anio * tarifa)
        filas.append(dict(caso=caso, precios=etiqueta, cargadores=int(x.cargadores.max()), cargadores_extra=extra,
                          atendidos_min_pct=x.atendidos_pct.min(), rechazos_max=int(x.rechazos_bateria.max()),
                          soc_min_pct=x.soc_min_pct.min(), pendiente_max_kwh=x.pendiente_kwh.max(),
                          en_ventana_pct=(x.en_ventana_pct * x.kwh_ac).sum() / x.kwh_ac.sum(),
                          precio_pagado=(x.precio_pagado * x.kwh_ac).sum() / x.kwh_ac.sum(),
                          kwh_ac_anio=(x.kwh_ac * x.w).sum(), coste_tarifa_eur_anio=kwh_anio * tarifa,
                          ahorro_eur_anio=ahorro, ahorro_pct=ahorro_pct, pico_red_kw=x.pico_red_kw.max(),
                          cumple_servicio=servicio,
                          # Ningún caso con cargadores de más necesita su vida útil: basta el ahorro bruto.
                          cumple_criterio=bool(servicio and ahorro_pct >= hb["ahorro_min_pct"])))
    casos = pd.DataFrame(filas)
    c = cotas.assign(w=cotas.mes.map(w))
    kwh_ac = (c.kwh_bateria / eta * c.w).sum()
    cota = {k: ((c.precio_base - c[f"precio_cota_{k}"]) / 1000 * c.kwh_bateria / eta * c.w).sum() for k in ("estancias", "cargador", "dia")}
    central = casos.set_index("caso").loc[f"{hb['horas_central']}h_1c"]
    actual = casos.set_index("caso").loc["actual"]
    ind = {"criterio_ahorro_min_pct": hb["ahorro_min_pct"], "anio_precios": hb["anio_precios"],
           "coste_tarifa_eur_anio": actual.coste_tarifa_eur_anio, "precio_actual": actual.precio_pagado,
           **{f"cota_{k}_eur": v for k, v in cota.items()},
           **{f"cota_{k}_pct": 100 * v / (kwh_ac * tarifa) for k, v in cota.items()},
           "horas_central": hb["horas_central"], "central_en_ventana_pct": central.en_ventana_pct,
           "central_precio": central.precio_pagado, "central_ahorro_eur": central.ahorro_eur_anio,
           "central_ahorro_pct": central.ahorro_pct, "central_soc_min_pct": central.soc_min_pct,
           "actual_soc_min_pct": actual.soc_min_pct, "central_pendiente_max_kwh": central.pendiente_max_kwh,
           "actual_pendiente_max_kwh": actual.pendiente_max_kwh, "central_pico_kw": central.pico_red_kw,
           "actual_pico_kw": actual.pico_red_kw, "central_rechazos": central.rechazos_max,
           "mejor_ahorro_pct": casos.loc[casos.cumple_servicio & casos.precios.eq("central"), "ahorro_pct"].max(),
           "cumple_algun_caso": bool(casos.cumple_criterio.any())}
    return casos, pd.DataFrame({"indicador": list(ind), "valor": list(ind.values())})


def figura(perfil):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.4))
    a.plot(perfil.hora, perfil.precio_eur_mwh, color="#2e6e68")
    a.set(xlabel="Hora del día", ylabel="€/MWh", title="Precio medio del PUN, 2025", xticks=range(0, 24, 3))
    b.plot(perfil.hora, perfil["actual"], label="Al llegar (actual)", color="#8a8f98")
    col = [c for c in perfil.columns if c.endswith("h_1c")][0]
    b.plot(perfil.hora, perfil[col], label=f"{col.split('h')[0]} horas baratas", color="#2e6e68")
    b.set(xlabel="Hora del día", ylabel="kWh de red por hora", title="Carga media de toda la red", xticks=range(0, 24, 3))
    b.legend(frameon=False)
    guardar_figura(fig, "estacion_recarga", "T137_horas_baratas")


def publicar():
    (casos, indicadores), mensual, cotas, perfil = experimento()
    casos.to_csv(TABLAS / "T137_casos.csv", index=False)
    mensual.to_csv(TABLAS / "T137_mensual.csv", index=False)
    cotas.to_csv(TABLAS / "T136_cota.csv", index=False)
    perfil.to_csv(TABLAS / "T137_perfil_hora.csv", index=False)
    indicadores.to_csv(TABLAS / "T137_resumen.csv", index=False)
    figura(perfil)
    pd.set_option("display.width", 250)
    print(casos.round(2).to_string(index=False))
    print(indicadores.to_string(index=False))


if __name__ == "__main__":
    if "descargar" in sys.argv[1:]:
        descargar(forzar="--forzar" in sys.argv)
    else:
        publicar()
