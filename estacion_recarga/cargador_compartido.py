"""T139. Cómo trabaja el cargador compartido del diseño, con los modelos de consumo A y B.

El diseño (T105–T106) pone un cargador en cada estación. Los patinetes que llegan con la batería
sin llenar entran en una cola por orden de llegada; el cargador carga uno cada vez, a la potencia
nominal del patinete, hasta llenarlo o hasta que se alquila, y entonces pasa al siguiente. Al
alquilar se da el patinete con menos batería que llega al destino con la reserva, de modo que los
más cargados quedan para los viajes largos (movilidad/bateria.py, política `compartidos`).

Se simula febrero con los dos modelos de consumo y se publica:

- `T139_resumen.csv`: servicio, rechazos por batería, batería mínima, energía y picos de red con
  el cargador compartido, para A y para B (las cifras de T44–T45 suponen un cargador por anclaje).
- `T139_cola.csv`: cuántas llegadas empiezan a cargar al momento, cuántas esperan y cuánto, cuántas
  se alquilan antes de que les toque, cola máxima, ocupación del cargador y cargas cortadas por un
  alquiler.
- `T139_mg1.csv`: contraste de la espera simulada con la de una cola M/G/1 (fórmula de
  Pollaczek-Khinchine) en la franja de 16 a 20 h, en la estación con más cola y en toda la red.
- Figura `T139_cola_estacion`: un día de la estación con más cola, patinete a patinete.
- `frontend/public/datos/fase3/t139_cargador_compartido.json`: las dos tablas para la web.

Uso: `python estacion_recarga/cargador_compartido.py`.
"""

import numpy as np
import pandas as pd

from comun.config import carpeta_tablas, ruta
from comun.datos import cargar_viajes
from comun.figuras import guardar_figura, plt
from comun.web import exportar
from demanda import cargar_ajustes
from carga_red_anual import EPOCA, perfil_ac
from horas_baratas import DIAS_SIM, INICIO, correr, preparar

TABLAS = carpeta_tablas("estacion_recarga")
LLEGADAS = ("llegada", "rebalanceo")


def estancias(traza, capacidad):
    """Una fila por llegada a una estación: batería al llegar, inicio de carga y salida."""
    filas = []
    tr = traza.sort_values(["unidad", "t"], kind="stable")
    for u, g in tr.groupby("unidad", sort=False):
        ev, t, wh, s = g.evento.to_numpy(), g.t.to_numpy(), g.energia_wh.to_numpy(), g.estacion.to_numpy()
        for i in np.flatnonzero(np.isin(ev, LLEGADAS)):
            j, carga = i + 1, np.nan
            while j < len(ev) and ev[j] not in ("salida", "rebalanceo", "fin"):
                if ev[j] == "carga" and np.isnan(carga):
                    carga = t[j]
                j += 1
            # Un rebalanceo se apunta como llegada a la estación de destino: la estancia de origen
            # acaba en ese instante.
            filas.append((u, s[i], t[i], wh[i], carga, t[j], ev[j]))
    e = pd.DataFrame(filas, columns=["unidad", "estacion", "llega", "wh", "carga", "sale", "como"])
    e["necesita"] = e.wh < capacidad - 1e-6
    e["al_momento"] = e.necesita & ((e.carga - e.llega).abs() < 1)
    e["espera_s"] = np.where(~e.necesita | e.al_momento, 0., np.where(e.carga.notna(), e.carga, e.sale) - e.llega)
    return e


def cola(r, capacidad, n_estaciones, dias):
    e = estancias(r.traza_carga, capacidad)
    nec = e.loc[e.necesita]
    esperan = nec.loc[~nec.al_momento & nec.carga.notna()]
    sin_turno = nec.loc[nec.carga.isna()]
    ses = r.sesiones.loc[r.sesiones.unidad >= 0]
    dur = ses.fin - ses.inicio
    ocupacion = dur.groupby(ses.estacion).sum() / (dias * 86400) * 100
    salidas = r.traza_carga.loc[r.traza_carga.evento.eq("salida"), ["unidad", "t"]]
    cortadas = ses.merge(salidas, left_on=["unidad", "fin"], right_on=["unidad", "t"]).shape[0]
    # Cola máxima: patinetes esperando a la vez en una estación.
    marcas = pd.concat([nec.loc[nec.espera_s > 1, ["estacion", "llega"]].rename(columns={"llega": "t"}).assign(d=1),
                        nec.loc[nec.espera_s > 1].assign(t=lambda x: x.llega + x.espera_s)[["estacion", "t"]].assign(d=-1)])
    marcas = marcas.sort_values(["estacion", "t", "d"])
    en_cola = marcas.groupby("estacion").d.cumsum()
    w = nec.espera_s / 60
    # Hora local de llegada (los segundos de la simulación son la hora de Roma contada como UTC).
    hora = pd.to_datetime(nec.llega, unit="s").dt.hour
    return {
        "llegadas_a_cargar": len(nec),
        "al_momento_pct": 100 * nec.al_momento.mean(),
        "esperan_pct": 100 * len(esperan) / len(nec),
        "sin_turno_pct": 100 * len(sin_turno) / len(nec),
        "espera_media_min": w.mean(),
        "espera_p95_min": w.quantile(.95),
        "espera_si_esperan_media_min": (esperan.carga - esperan.llega).mean() / 60,
        "espera_si_esperan_p95_min": (esperan.carga - esperan.llega).quantile(.95) / 60,
        "espera_max_min": w.max(),
        "espera_16_20_pct": 100 * nec.espera_s[hora.between(16, 19)].sum() / nec.espera_s.sum(),
        "cola_max": int(en_cola.max()),
        "estaciones_con_cola": int(marcas.estacion.nunique()),
        "sesiones": len(ses),
        "sesion_media_min": dur.mean() / 60,
        "sesion_p95_min": dur.quantile(.95) / 60,
        "cortadas_por_alquiler_pct": 100 * cortadas / len(ses),
        "ocupacion_media_pct": 100 * dur.sum() / (n_estaciones * dias * 86400),
        "ocupacion_max_pct": ocupacion.max(),
    }, e


def contraste_mg1(est, r, nombre, desde=16, hasta=20):
    """Espera media de la teoría de colas frente a la simulada, en la franja de más llegadas.

    Cada estación es una cola M/G/1, con llegadas de Poisson de tasa λ (patinetes que necesitan
    carga por minuto), un servidor (el cargador) y tiempo de servicio S cualquiera (lo que dura
    cada carga, cortada o no por un alquiler). Pollaczek-Khinchine da la espera media en cola,
    Wq = λ·E[S²] / (2·(1 − ρ)), con ρ = λ·E[S]. La simulada es la media de todas las llegadas de
    la franja, contando como cero las que empiezan a cargar al momento.
    """
    nec = est.loc[est.necesita]
    nec = nec.loc[pd.to_datetime(nec.llega, unit="s").dt.hour.between(desde, hasta - 1)]
    ses = r.sesiones.loc[r.sesiones.unidad >= 0]
    ses = ses.loc[pd.to_datetime(ses.inicio, unit="s").dt.hour.between(desde, hasta - 1)]
    minutos = DIAS_SIM * (hasta - desde) * 60
    filas = []
    for alcance, n, s in (("estacion_mas_cola", nec.loc[nec.estacion == nombre], ses.loc[ses.estacion == nombre]),
                          ("red", nec, ses)):
        grupos = [(g, s.loc[s.estacion == k]) for k, g in n.groupby("estacion")] if alcance == "red" else [(n, s)]
        wq, peso = [], []
        for g, sg in grupos:
            if len(sg) == 0:
                continue
            dur = (sg.fin - sg.inicio) / 60
            lam, es, es2 = len(g) / minutos, dur.mean(), (dur ** 2).mean()
            rho = lam * es
            wq.append(lam * es2 / (2 * (1 - rho)))
            peso.append(len(g))
        dur = (s.fin - s.inicio) / 60
        filas.append({
            "alcance": alcance, "franja": f"{desde}-{hasta} h", "llegadas": len(n),
            "llegadas_por_hora": len(n) / (minutos / 60) / (1 if alcance != "red" else n.estacion.nunique()),
            "servicio_medio_min": dur.mean(), "servicio_cv": dur.std() / dur.mean(),
            "ocupacion_rho": len(n) / minutos * dur.mean() / (1 if alcance != "red" else n.estacion.nunique()),
            "espera_mg1_min": np.average(wq, weights=peso), "espera_simulada_min": n.espera_s.mean() / 60,
        })
    return pd.DataFrame(filas)


def resumen(e, r, inicio, eta):
    pat = e["pat"]
    potencia = pat["bateria_wh"] / pat["tiempo_recarga_h"]
    p = perfil_ac(r.sesiones, e["red"].n, inicio, inicio + DIAS_SIM * 86400, potencia, eta)
    f = r.resumen
    return {
        "atendidos": int(f["n_atendido"]), "pct_atendidos_cubiertos": f["pct_atendidos_cubiertos"],
        "rechazos_bateria": int(f["n_sin_bateria"]),
        "soc_min_pct": 100 * r.traza_carga.energia_wh.min() / pat["bateria_wh"],
        "cargadores": e["red"].n, "potencia_cargador_w": potencia / eta,
        "potencia_instalada_kw": e["red"].n * potencia / eta / 1000,
        "red_ac_kwh": p.sum(), "kwh_dia_ac": p.sum() / DIAS_SIM,
        "pico_red_kw_15min": 4 * p.sum(axis=0).max(), "pico_estacion_kw_15min": 4 * p.max(),
        "pendiente_kwh": f["pendiente_kwh"],
    }


def figura(est, r, dia, nombre):
    """24 h de una estación, de 6 a 6 para no partir la noche: cada fila es una estancia."""
    t0 = int((pd.Timestamp(dia) + pd.Timedelta(hours=6) - EPOCA).total_seconds())
    t1 = t0 + 86400
    d = est.loc[(est.estacion == nombre) & (est.sale > t0) & (est.llega < t1)].sort_values("llega")
    fig, ax = plt.subplots(figsize=(10, 0.22 * len(d) + 1.2))
    ses = r.sesiones.loc[(r.sesiones.estacion == nombre) & (r.sesiones.unidad >= 0)]
    for k, x in enumerate(d.itertuples()):
        a, b = max(x.llega, t0), min(x.sale, t1)
        ax.barh(k, (b - a) / 3600, left=(a - t0) / 3600, height=.6, color="#d9dce1")
        if x.espera_s > 1:
            fin = min(x.llega + x.espera_s, t1)
            ax.barh(k, (fin - a) / 3600, left=(a - t0) / 3600, height=.6, color="#d08c2c")
        for s in ses.loc[ses.unidad == x.unidad].itertuples():
            ia, ib = max(s.inicio, a), min(s.fin, b)
            if ib > ia:
                ax.barh(k, (ib - ia) / 3600, left=(ia - t0) / 3600, height=.6, color="#2e6e68")
    ax.set(xlim=(0, 24), xticks=range(0, 25, 3), yticks=[], xlabel="Hora del día", ylabel="Estancias en la estación")
    ax.set_xticklabels([f"{(6 + h) % 24} h" for h in range(0, 25, 3)])
    ax.invert_yaxis()
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#d9dce1", label="Anclado sin cargar"), Patch(color="#d08c2c", label="En cola"),
                       Patch(color="#2e6e68", label="Cargando")], frameon=False, ncol=3, loc="upper center",
              bbox_to_anchor=(.5, 1.12))
    guardar_figura(fig, "estacion_recarga", "T139_cola_estacion")


def publicar():
    a = cargar_ajustes()
    eta = a["demanda"]["eta_cargador"]
    e = preparar()
    viajes = pd.read_parquet(ruta("viajes_limpios").with_name("T43_energia_viaje.parquet"))
    inicio = int((INICIO - EPOCA).total_seconds())
    filas, colas, trazas = [], [], {}
    for modelo in ("a", "b"):
        em = dict(e)
        if modelo == "b":
            orden = cargar_viajes().trip_id
            em["wh"] = viajes.set_index("trip_id").loc[orden, "energia_wh_b"].to_numpy()
        r, _ = correr(em, inicio)
        filas.append({"modelo": modelo} | resumen(em, r, inicio, eta))
        c, est = cola(r, e["pat"]["bateria_wh"], e["red"].n, DIAS_SIM)
        colas.append({"modelo": modelo} | c)
        trazas[modelo] = (r, est)
    res, col = pd.DataFrame(filas), pd.DataFrame(colas)
    # Con el modelo A debe salir lo mismo que el caso de diseño de T105.
    t105 = pd.read_csv(TABLAS / "T105_resumen.csv").query("escenario == 'febrero' and politica == 'compartidos'").iloc[0]
    fa = res.set_index("modelo").loc["a"]
    assert fa.atendidos == t105.n_atendido and fa.rechazos_bateria == t105.n_sin_bateria
    np.testing.assert_allclose([fa.red_ac_kwh, fa.soc_min_pct, fa.pico_red_kw_15min],
                               [t105.red_ac_kwh, t105.soc_min_pct, t105.pico_red_kw_15min], rtol=1e-6)
    np.testing.assert_allclose(col.set_index("modelo").loc["a", "espera_p95_min"], t105.espera_p95_min, rtol=1e-6)
    # Figura: la estación con más tiempo de cola en el mes, en su día con más cola.
    r, est = trazas["a"]
    est = est.assign(dia=pd.to_datetime(est.llega, unit="s").dt.normalize())
    nombre = est.groupby("estacion").espera_s.sum().idxmax()
    dia = est.loc[est.estacion == nombre].groupby("dia").espera_s.sum().idxmax()
    figura(est, r, dia, nombre)
    mg1 = contraste_mg1(est, r, nombre)
    mg1.to_csv(TABLAS / "T139_mg1.csv", index=False)
    print(mg1.round(3).to_string(index=False))
    col["figura_estacion"], col["figura_dia"] = e["red"].ids[nombre], dia.date().isoformat()
    res.to_csv(TABLAS / "T139_resumen.csv", index=False)
    col.to_csv(TABLAS / "T139_cola.csv", index=False)
    exportar("fase3", "t139_cargador_compartido", {"resumen": res, "cola": col})
    pd.set_option("display.width", 250)
    print(res.round(3).to_string(index=False))
    print(col.round(2).T.to_string())


if __name__ == "__main__":
    publicar()
