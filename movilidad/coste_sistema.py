"""T118. Inversión inicial y coste anual de todo el sistema con la red adoptada.

Partidas publicadas, sin estimaciones propias:
- Patinetes, piezas, seguro, vandalismo y robo, telemática y software, personal de campo y
  mecánicos, furgonetas, atención al cliente, gestión, local, app y web, marketing y pasarela de
  pago: modelo de costes de patinetes compartidos de Abt y Krauss (2025), tabla 4 y ecuaciones
  (1)–(13). Son precios brutos en Alemania (2021); no se descuenta el IVA.
- Estaciones con anclajes: ITDP, The Bikeshare Planning Guide (Yanocha et al., 2018), apartado
  7.1.2: de 40 000 a 50 000 dólares por estación. Dólares pasados a euros con la media anual del
  BCE de 2021, la más cercana disponible (la de 2018 es prácticamente igual).
- Cargadores, electricidad y estación solar: resultados propios (T105, T59) con sus fuentes.
- Canon municipal de Roma: 1 € al mes por vehículo (Roma Capitale, 2026).

La flota, los viajes al año y los ingresos son los de la red adoptada (T101, opción
recta_r300_referencia). Este proyecto carga en la estación, así que no se cuentan las baterías
de repuesto para cambiar en la calle del modelo publicado. No se cuenta el mantenimiento de las
estaciones (no hay una cifra publicada comparable) ni el canon de ocupación del suelo.
"""

import argparse
from math import ceil, sqrt

import pandas as pd
import yaml

from comun.config import RAIZ, carpeta_tablas
from costes import usd_por_eur
from redes import guardar

OPCION = "recta_r300_referencia:archivado"

# Abt y Krauss (2025), tabla 4 (columna SES) y apartado 3.1.
PATINETE_EUR = 736.81          # Compra por patinete (apartado 3.1.1).
VIDA_ANIOS = (1, 2)            # Un año en el modelo publicado; dos como sensibilidad.
PIEZAS_EUR_MES = 25            # Piezas de mantenimiento por patinete y mes.
SEGURO_EUR_ANIO = 25           # Responsabilidad civil por patinete y año.
VANDALISMO_MES = 0.01          # Vandalismo y robo: 1 % del precio del patinete al mes.
IOT_EUR_MES = 5 + 5 + 5        # Telemática, gestión de flota y software de operación, por patinete y mes.
SALARIO_CAMPO_EUR = 34_467     # Operario de campo o mecánico, coste anual para la empresa.
PATINETES_POR_MECANICO = 375   # Ecuación (10).
PATINETES_POR_FURGONETA = 188  # Ecuaciones (9) y (10).
AGENTES_POR_VIAJE = 0.4        # Operarios extra por furgoneta y viaje diario por patinete por encima de uno.
FURGONETA_EUR_MES = 993.70     # Alquiler, combustible, seguro e impuestos de una furgoneta.
ATENCION_EUR_MES = 2_460       # Agente de atención al cliente subcontratado.
PATINETES_POR_AGENTE = 1_000   # Ecuación (11).
GESTION_EUR_ANIO = 63_389      # Empleado de gestión con oficina, informática y suministros.
GESTION_F = 0.3                # Factor de la ecuación (2) para patinetes (tabla E.7).
LOCAL_M2_PATINETE = 400 / 800  # Ecuación (8): 400 m2 por cada 800 patinetes.
LOCAL_EUR_M2_MES = 5
APP_EUR_ANIO = 219_145         # App: desarrollo amortizado en tres años más un 35 % al año de funcionamiento.
WEB_EUR_ANIO = 14_690          # Web, con el mismo reparto.
AMORT_APP, FUNC_APP = 1 / 3, 0.35
MARKETING = 0.091              # Fracción de los ingresos.
PASARELA = 0.02                # Comisión de la pasarela de pago sobre los ingresos.

# ITDP (2018), apartado 7.1.2.
ESTACION_USD = (40_000, 50_000)
ANIO_DOLAR = 2021

# Roma Capitale (2026), apartado 6.2.
CANON_EUR_MES = 1

ABT, ITDP, ROMA, PROPIO = "Abt y Krauss (2025)", "ITDP (2018)", "Roma Capitale (2026)", "Este trabajo"


def datos_fijos():
    """Partidas que no dependen de la red ni de la flota: estación solar, cargador y cambio."""
    t59 = pd.read_csv(carpeta_tablas("estacion_recarga") / "T59_partidas.csv")
    carga = yaml.safe_load((RAIZ / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))["carga_red_anual"]
    return dict(solar_inversion=t59.loc[t59.tipo.eq("inversion"), "eur"].sum(),
                solar_operacion=t59.loc[t59.tipo.eq("operacion"), "eur"].sum(),
                cargador=carga["coste_cargador_comparable_eur"], cambio=usd_por_eur()[ANIO_DOLAR])


def partidas():
    ref = pd.read_csv(carpeta_tablas("movilidad") / "T101_beneficio.csv").set_index("opcion").loc[OPCION]
    flota, k = int(ref.flota), int(ref.estaciones)
    vpd = float(ref.viajes_por_patinete_dia)
    ingresos = float(ref.ingreso_anio_eur)
    viajes_anio = float(ref.n_atendido * ref.anualizador)
    tabla = tabla_costes(flota, k, vpd, ingresos, float(ref.electricidad_anio_eur), **datos_fijos())
    inv, anual = (tabla[tabla.tipo.eq(t)] for t in ("inversion", "anual"))
    resumen = pd.DataFrame([dict(
        flota=flota, estaciones=k, viajes_anio=viajes_anio, ingresos_anio_eur=ingresos,
        inversion_eur=inv.eur.sum(), inversion_bajo_eur=inv.eur_bajo.sum(), inversion_alto_eur=inv.eur_alto.sum(),
        estaciones_eur=inv.eur.iloc[0], anual_eur=anual.eur.sum(), anual_bajo_eur=anual.eur_bajo.sum(),
        anual_alto_eur=anual.eur_alto.sum(), personal_eur=anual.loc[anual.partida.isin([
            "Gestión y oficina", "Operarios de campo y mecánicos", "Atención al cliente"]), "eur"].sum(),
        coste_viaje_eur=anual.eur.sum() / viajes_anio, ingreso_viaje_eur=ingresos / viajes_anio,
        saldo_anio_eur=ingresos - anual.eur.sum(), usd_por_eur=datos_fijos()["cambio"],
    )])
    return tabla, resumen


def tabla_costes(flota, k, vpd, ingresos, electricidad, *, solar_inversion, solar_operacion, cargador, cambio,
                 vida_anios=VIDA_ANIOS, plataforma=None):
    """Partidas de inversión y coste anual para una red de `k` estaciones y `flota` patinetes.

    `vida_anios` da la vida del patinete (central y alternativa). `plataforma`, si se da, es un
    par (partida, euros al año) que sustituye a la app propia: la web se sigue desarrollando
    con el modelo publicado, la app pasa a ser una cuota anual.
    """
    furgonetas = flota / PATINETES_POR_FURGONETA
    campo = ceil(flota / PATINETES_POR_MECANICO) + furgonetas * (1 + AGENTES_POR_VIAJE * max(vpd - 1, 0))
    gestion = ceil(GESTION_F * sqrt(flota))
    atencion = ceil(flota / PATINETES_POR_AGENTE)
    web = WEB_EUR_ANIO / (AMORT_APP + FUNC_APP)
    desarrollo = (APP_EUR_ANIO + WEB_EUR_ANIO) / (AMORT_APP + FUNC_APP)
    vida = vida_anios[0]
    detalle_vida = "vida de uno o dos años" if tuple(vida_anios) == (1, 2) else f"vida de {vida:g} años"

    def fila(tipo, partida, eur, fuente, bajo=None, alto=None, detalle=""):
        return dict(tipo=tipo, partida=partida, eur=eur, eur_bajo=eur if bajo is None else bajo,
                    eur_alto=eur if alto is None else alto, detalle=detalle, fuente=fuente)

    estacion = [u / cambio for u in ESTACION_USD]
    if plataforma is None:
        app_inv = [fila("inversion", "Desarrollo de la app y la web", desarrollo, ABT)]
        app_anual = [fila("anual", "Funcionamiento de la app y la web", FUNC_APP * desarrollo, ABT)]
    else:
        nombre, eur_anio, fuente = plataforma
        app_inv = [fila("inversion", "Desarrollo de la web", web, ABT)]
        app_anual = [fila("anual", nombre, eur_anio, fuente),
                     fila("anual", "Funcionamiento de la web", FUNC_APP * web, ABT)]
    filas = [
        fila("inversion", "Estaciones con anclajes", k * sum(estacion) / 2, ITDP, k * estacion[0], k * estacion[1],
             f"{k} estaciones, de {ESTACION_USD[0]} a {ESTACION_USD[1]} USD cada una"),
        fila("inversion", "Patinetes", flota * PATINETE_EUR, ABT, detalle=f"{flota} patinetes"),
        *app_inv,
        fila("inversion", "Cargadores", k * sum(cargador) / 2, PROPIO, k * cargador[0], k * cargador[1],
             f"{k} cargadores compartidos"),
        fila("inversion", "Estación solar de Via del Colosseo", solar_inversion, PROPIO),
        fila("anual", "Gestión y oficina", gestion * GESTION_EUR_ANIO, ABT, detalle=f"{gestion} empleados"),
        fila("anual", "Reposición de patinetes", flota * PATINETE_EUR / vida, ABT,
             flota * PATINETE_EUR / max(vida_anios), flota * PATINETE_EUR / min(vida_anios), detalle_vida),
        fila("anual", "Operarios de campo y mecánicos", campo * SALARIO_CAMPO_EUR, ABT,
             detalle=f"{campo:.1f} personas a jornada completa"),
        fila("anual", "Piezas y reparaciones", flota * PIEZAS_EUR_MES * 12, ABT),
        *app_anual,
        fila("anual", "Telemática y software de flota", flota * IOT_EUR_MES * 12, ABT),
        fila("anual", "Marketing", MARKETING * ingresos, ABT),
        fila("anual", "Vandalismo y robo", flota * VANDALISMO_MES * PATINETE_EUR * 12, ABT),
        fila("anual", "Atención al cliente", atencion * ATENCION_EUR_MES * 12, ABT, detalle=f"{atencion} agente"),
        fila("anual", "Furgonetas", furgonetas * FURGONETA_EUR_MES * 12, ABT, detalle=f"{furgonetas:.1f} furgonetas"),
        fila("anual", "Pasarela de pago", PASARELA * ingresos, ABT),
        fila("anual", "Local y taller", flota * LOCAL_M2_PATINETE * LOCAL_EUR_M2_MES * 12, ABT,
             detalle=f"{flota * LOCAL_M2_PATINETE:.0f} m2"),
        fila("anual", "Seguro", flota * SEGURO_EUR_ANIO, ABT),
        fila("anual", "Canon municipal", flota * CANON_EUR_MES * 12, ROMA),
        fila("anual", "Electricidad", electricidad, PROPIO),
        fila("anual", "Mantenimiento de la estación solar", solar_operacion, PROPIO),
    ]
    return pd.DataFrame(filas)


def main():
    tabla, resumen = partidas()
    guardar(tabla, "T118_coste_sistema")
    guardar(resumen, "T118_resumen")
    print(tabla[["tipo", "partida", "eur", "eur_bajo", "eur_alto"]].round(0).to_string())
    print(resumen.T)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    main()
