"""T89. Capacidad, asignación y operación de las redes alternativas."""

from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np
import pandas as pd

from acogida import cargar_criterios, demanda
from capacidad import Base, MODULO, MINIMO_ANCLAJES, anclajes_t80, despliegue_t81
from comun.config import cargar_config
from comun.figuras import guardar_figura, plt
from inventario import Red, dias_naturales, dimensionar, referencia, repartir_flota, simular, tipo_dia
from redes import guardar, leer
from ubicacion import CUANTILES, flota_minima, marginal, viajes_mes


def dimensionar_por_tipo(ref, cuantil, tipos):
    """Dimensiona cada perfil y usa la mayor flota y capacidad necesarias."""
    stocks, anclajes = zip(*(dimensionar({k: ref[k][:, tipos == i] for k in ("necesidad", "excedente")},
                                        cuantil) for i in range(2)))
    plazas = np.maximum(*anclajes)
    flota = max(s.sum() for s in stocks)
    return repartir_flota(stocks, plazas, flota), plazas


def ajustar_inventario(dem, red, diseno, limite, *, por_tipo=False):
    """Ensaya cuantiles, reduce la flota y mejora su reparto por estación."""
    ref = referencia(dem, red.n)
    etapas = []
    objetivo = diseno["servicio_cubiertos_pct"]
    if por_tipo:
        primero, ultimo = dias_naturales(dem)
        tipos = tipo_dia(np.arange(primero, ultimo + 1))
        if len(np.unique(tipos)) != 2:
            raise ValueError("El periodo de dimensionado debe incluir ambos tipos de día.")
    for q in CUANTILES:
        stock, plazas = dimensionar_por_tipo(ref, q, tipos) if por_tipo else dimensionar(ref, q)
        r = simular(dem, red, stock, plazas, limite)
        etapas.append({"etapa": f"cuantil {q}", **r.resumen})
        if r.resumen["pct_atendidos_cubiertos"] >= objetivo:
            break
    flota = int(stock.sum(axis=-1).max())
    f = flota_minima(dem, red, stock, plazas, limite, flota, objetivo=objetivo) or flota
    stock = repartir_flota(stock, plazas, f)
    stock, plazas, cambios = marginal(dem, red, stock, plazas, limite, pasos=diseno["pasos_marginales"])
    f = flota_minima(dem, red, stock, plazas, limite, f, paso=1, objetivo=objetivo) or f
    stock = repartir_flota(stock, plazas, f)
    base = simular(dem, red, stock, plazas, limite)
    if por_tipo:
        # El redondeo puede cambiar qué estación pierde la siguiente unidad.
        # Comprobar la reducción desde los dos perfiles que se entregan.
        while f > 1:
            menor = repartir_flota(stock, plazas, f - 1)
            prueba = simular(dem, red, menor, plazas, limite)
            if prueba.resumen["pct_atendidos_cubiertos"] < objetivo:
                break
            f, stock, base = f - 1, menor, prueba
    if base.resumen["pct_atendidos_cubiertos"] < objetivo:
        raise ValueError(f"No se alcanza el {objetivo} % de servicio en la red de {red.n} estaciones")
    etapas.append({"etapa": "dimensionado final", **base.resumen})
    return base, stock, plazas, cambios, etapas


def ejecutar(slug):
    conf = cargar_criterios()
    c, diseno = conf["criterios"][slug], conf["diseno"]
    mov = cargar_config()["movilidad"]
    via = viajes_mes()
    est = leer(f"T88_estaciones_{slug}")
    preparar = partial(demanda, criterio=c, factor_rodeo=mov["factor_rodeo"])
    red = Red.de_tabla(est, c.get("radio_m", 300))
    dem = preparar(via, red)
    limite = mov["rebalanceo_base_patinetes_dia"]
    base, stock, plazas, cambios, etapas = ajustar_inventario(dem, red, diseno, limite)
    assert base.resumen["cubiertas"] == leer(f"T88_red_{slug}").cubiertas.item()
    assert base.estaciones.salidas.sum() == base.estaciones.llegadas.sum() == base.resumen["n_atendido"]
    guardar(pd.DataFrame(etapas), f"T89_dimensionado_{slug}")
    guardar(base.estaciones.merge(est[["station_id", "tipo", "via", "parada", "parada_m"]], on="station_id",
                                  validate="one_to_one"), f"T89_estaciones_{slug}")
    guardar(base.viajes, f"T89_viajes_{slug}")
    guardar(base.noches, f"T89_noches_{slug}")
    guardar(cambios.reindex(columns=["paso", "tipo", "sale", "entra", "atendidos"]), f"T89_traslados_{slug}")
    od = (base.viajes.query("resultado == 'atendido'").groupby(["estacion_origen", "estacion_destino"])
          .size().rename("viajes").reset_index())
    guardar(od, f"T89_od_{slug}")
    reb = pd.DataFrame([simular(dem, red, stock, plazas, b).resumen if b != limite else base.resumen
                        for b in sorted(set(mov["rebalanceo_sensibilidad_patinetes_dia"]) | {limite})])
    guardar(reb, f"T89_rebalanceo_{slug}")

    def guardar_alternativa(t, n):
        if not len(t.columns):
            t = pd.DataFrame(columns=["paso", "station_id"])
        guardar(t, f"{n}_{slug}")
        return t

    capacidad = Base(base.estaciones, red.radio, preparar)
    anclajes_t80(capacidad, publicar=guardar_alternativa)
    inicio = MODULO * np.ceil(np.maximum(stock + 1, MINIMO_ANCLAJES) / MODULO).astype(int)
    if inicio.sum() <= plazas.sum():
        despliegue_t81(capacidad, publicar=guardar_alternativa)
    else:
        guardar_alternativa(pd.DataFrame([{"estado":"sin presupuesto para los módulos iniciales",
                                           "plazas_iniciales":inicio.sum(), "presupuesto":plazas.sum()}]), "T81_etapas")

    fig, eje = plt.subplots(figsize=(7, 4), layout="constrained")
    eje.plot(reb.rebalanceo_max, reb.n_atendido, marker="o", color="#0072B2")
    eje.set(title=c["etiqueta"], xlabel="Máximo de traslados por noche", ylabel="Viajes atendidos en febrero")
    guardar_figura(fig, "movilidad", f"T89_rebalanceo_{slug}")
    print(slug, base.resumen, flush=True)


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as ex:
        list(ex.map(ejecutar, ("r400", "r500", "x25")))
