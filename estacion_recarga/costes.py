"""Coste e impacto en CO₂ de la estación (T59).

Fuentes (respuestas archivadas en datos/externos/ con su `.meta.json`):

- Precio de la electricidad: Eurostat `nrg_pc_205`, Italia, consumidores no domésticos de menos
  de 20 MWh/año (banda IA), sin IVA (recuperable para un operador). El valor central es el del
  primer semestre de 2026 (`X_VAT_2026S1`), el mismo que valora la red en T105–T110; los
  semestres de 2021, año de los datos de movilidad, quedan como sensibilidad.
- Tipo de cambio: BCE, media anual USD por EUR.
- Inversión y operación: NREL/NLR Annual Technology Baseline 2024, FV residencial (precio del
  sistema en $/W DC y O&M fijo en $/kW DC·año) y batería residencial (componentes de coste para
  5 kW/12,5 kWh, O&M del 2,5 % de la inversión al año y 15 años de vida).
- Factor de emisión de los consumos eléctricos en Italia: ISPRA, Rapporti 413/2025, tabla 1.3.

Uso: `python estacion_recarga/costes.py descargar`.
"""

import hashlib
import io
import json
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from comun.config import ruta
from demanda import cargar_ajustes
from solar import _pedir

EXTERNOS = ruta("externos")
FUENTES = {
    "eurostat": ("eurostat", "eurostat_nrg_pc_205_IT_2021.json",
                 "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_205?format=JSON&lang=EN"
                 "&geo=IT&nrg_cons=MWH_LT20&currency=EUR&unit=KWH&time=2021-S1&time=2021-S2",
                 "Eurostat, Electricity prices for non-household consumers - bi-annual data (nrg_pc_205)",
                 "Reutilización autorizada citando la fuente (política de copyright de Eurostat, CC BY 4.0)"),
    "bce": ("bce", "bce_exr_usd_eur_2021_2023.csv",
            "https://data-api.ecb.europa.eu/service/data/EXR/A.USD.EUR.SP00.A?startPeriod=2021&endPeriod=2023&format=csvdata",
            "Banco Central Europeo, tipos de cambio de referencia del euro (EXR), media anual USD/EUR",
            "Reutilización autorizada citando la fuente (BCE)"),
    "atb_fv": ("nrel_atb", "atb_2024_residential_pv.html", "https://atb.nlr.gov/electricity/2024/residential_pv",
               "NREL/NLR Annual Technology Baseline 2024, Residential PV", "Obra del Gobierno de EE. UU."),
    "atb_bateria": ("nrel_atb", "atb_2024_residential_battery_storage.html",
                    "https://atb.nlr.gov/electricity/2024/residential_battery_storage",
                    "NREL/NLR Annual Technology Baseline 2024, Residential Battery Storage", "Obra del Gobierno de EE. UU."),
}


def ajustes():
    return cargar_ajustes()["costes"]


def descargar(forzar=False):
    for clave, (carpeta, nombre, url, fuente, licencia) in FUENTES.items():
        destino = EXTERNOS / carpeta / nombre
        if destino.exists() and not forzar:
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        crudo = _pedir(url)
        destino.write_bytes(crudo)
        meta = {"fuente": fuente, "url": url, "fichero": nombre, "licencia": licencia,
                "fecha_descarga_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "sha256": hashlib.sha256(crudo).hexdigest(), "uso": "T59 (estacion_recarga/costes.py)"}
        destino.with_name(destino.stem + ".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n",
                                                                   encoding="utf-8")
        print(clave, len(crudo) // 1024, "kB")


def leer(clave):
    carpeta, nombre, *_ = FUENTES[clave]
    return (EXTERNOS / carpeta / nombre).read_bytes()


def tarifa_2026():
    """€/kWh sin IVA de Italia, banda IA, 2026-S1, de la respuesta archivada con su ficha."""
    destino = EXTERNOS / "costes" / "eurostat_it_2026s1_ia.json"
    meta = json.loads(destino.with_name("eurostat_it_2026s1_ia.meta.json").read_text(encoding="utf-8"))
    crudo = destino.read_bytes()
    assert hashlib.sha256(crudo).hexdigest() == meta["sha256"], "La respuesta de Eurostat 2026-S1 no coincide con su ficha"
    valor = float(json.loads(crudo)["value"]["0"])
    referencia = cargar_ajustes()["carga_red_anual"]["tarifa_eurostat_ia_eur_kwh"]
    assert np.isclose(valor, referencia), "La tarifa de T105 no coincide con la de Eurostat archivada"
    return valor


def precio_electricidad():
    """€/kWh por tratamiento fiscal: X_TAX, X_VAT e I_TAX de 2021 (media de los dos semestres) y
    X_VAT_2026S1, la tarifa central del proyecto."""
    js = json.loads(leer("eurostat"))
    dims, tam = js["id"], js["size"]
    idx = {d: js["dimension"][d]["category"]["index"] for d in dims}
    salida = {}
    for imp, i in idx["tax"].items():
        vals = []
        for t, j in idx["time"].items():
            pos = 0
            for d, n in zip(dims, tam):
                k = i if d == "tax" else j if d == "time" else 0
                pos = pos * n + k
            vals.append(js["value"][str(pos)])
        salida[imp] = {"semestres": dict(zip(idx["time"], vals)), "media": sum(vals) / len(vals)}
    actual = tarifa_2026()
    salida["X_VAT_2026S1"] = {"semestres": {"2026-S1": actual}, "media": actual}
    return salida


def usd_por_eur():
    t = pd.read_csv(io.BytesIO(leer("bce")))
    return dict(zip(t["TIME_PERIOD"].astype(int), t["OBS_VALUE"].astype(float)))


def inversion(kwp, bateria_kwh, bateria_kw):
    """Inversión y operación anual (€) del diseño, por partidas, con los precios de la configuración."""
    c = ajustes()
    cambio = usd_por_eur()
    fv = c["fv"]
    fv_eur = kwp * 1000 * fv["precio_usd_w"] / cambio[fv["anio_dolar"]]
    fv_om = kwp * fv["om_usd_kw_anio"] / cambio[fv["anio_dolar"]]
    b = c["bateria"]
    f_eur = 1 / cambio[b["anio_dolar"]]
    pack = bateria_kwh * b["pack_usd_kwh"]
    # El inversor bidireccional se da en $/kWh de un sistema de 5 kW/12,5 kWh: se pasa a $/kW y se escala por potencia.
    inversor = bateria_kw * b["inversor_usd_kwh"] * b["ref_kwh"] / b["ref_kw"]
    hardware = (pack + inversor) * (1 + b["cadena_suministro"])
    tramites = b["permisos_usd"]
    filas = [
        {"partida": "Módulos FV (sistema instalado)", "tipo": "inversion", "eur": fv_eur, "vida_anios": fv["vida_anios"]},
        {"partida": "Batería: celdas e inversor (con cadena de suministro)", "tipo": "inversion", "eur": hardware * f_eur,
         "vida_anios": b["vida_anios"]},
        {"partida": "Batería: permisos, inspección y conexión", "tipo": "inversion", "eur": tramites * f_eur, "vida_anios": b["vida_anios"]},
        {"partida": "O&M FV", "tipo": "operacion", "eur": fv_om, "vida_anios": 1},
        {"partida": "O&M batería (2,5 % de la inversión)", "tipo": "operacion", "eur": b["om_fraccion"] * (hardware + tramites) * f_eur,
         "vida_anios": 1},
    ]
    t = pd.DataFrame(filas)
    t["eur_anio"] = t["eur"] / t["vida_anios"]
    return t


if __name__ == "__main__":
    if sys.argv[1:] == ["descargar"]:
        descargar()
    else:
        print(__doc__)
