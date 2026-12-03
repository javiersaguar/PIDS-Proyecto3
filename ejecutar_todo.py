"""Regenera todas las tablas, figuras y datos de la web desde el CSV original y los datos externos guardados.

Uso: python ejecutar_todo.py [--desde PASO] [--hasta PASO]

Los pasos se ejecutan en orden. Los notebooks se ejecutan de principio a fin y se guardan
con sus salidas; los scripts se lanzan con el mismo Python. Los que todavía no existen se
indican como pendientes.
"""

import argparse
from importlib.util import find_spec
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent

PASOS = [
    # Fase 0. Datos
    "exploracion/T10_limpieza.ipynb",
    "exploracion/T11_recolocaciones.ipynb",
    "exploracion/T12_temporal.ipynb",
    "exploracion/T13_densidad.ipynb",
    "exploracion/T14_saldo.ipynb",
    "exploracion/T15_recorridos.ipynb",
    "exploracion/T16_energia_referencia.ipynb",
    "exploracion/T17_meteorologia.ipynb",
    "exploracion/T18_tarifa_ingresos.ipynb",
    # Fase 1. Movilidad
    "movilidad/T20_matrices_od.ipynb",
    "movilidad/T21_matrices_od_administrativas.ipynb",
    "movilidad/T22_matrices_od_temporales.ipynb",
    "movilidad/T23_indicadores_lineas_deseo.ipynb",
    "movilidad/T24_candidatos_estacion.ipynb",
    "movilidad/T25_linea_base_localizacion.ipynb",
    "movilidad/T26_cobertura_parcial.ipynb",
    "movilidad/T27_pmediana_mclp.ipynb",
    "movilidad/certificados.py",
    # El estudio de ubicación (movilidad/ubicacion.py, órdenes en su cabecera) tarda varias horas
    # por los MILP y se ejecuta aparte: T28 lee sus tablas T28_ubicacion_*.
    "movilidad/T28_pareto_eleccion.ipynb",
    "movilidad/T29_rutas_peatonales.ipynb",
    "movilidad/T30_validacion_temporal.ipynb",
    "movilidad/test_inventario.py",
    "movilidad/T32_inventario.ipynb",
    "movilidad/T31_asignacion_estaciones.ipynb",
    "movilidad/T34_curva_flota.ipynb",
    "movilidad/T36_capas_mapa.ipynb",
    "consumo/modelo_a.py",
    "movilidad/cierre.py",
    "movilidad/T33_T39_cierre.ipynb",
    "movilidad/T80_T81_capacidad.ipynb",
    # Fase 2. Consumo
    "consumo/T41_T43_modelo_b.ipynb",
    "consumo/T44_T45_agregados.ipynb",
    "consumo/T46_sensibilidad.ipynb",
    "consumo/test_consumo.py",
    # Fase 3. Estación de recarga
    "estacion_recarga/T50_demanda_estaciones.ipynb",
    "estacion_recarga/test_demanda.py",
    "estacion_recarga/T51_emplazamientos.ipynb",
    "estacion_recarga/test_emplazamiento.py",
    "estacion_recarga/T52_produccion_pvwatts.ipynb",
    "estacion_recarga/T53_contraste_solar.ipynb",
    "estacion_recarga/test_solar.py",
    "estacion_recarga/T54_balance.ipynb",
    "estacion_recarga/T55_disenos.ipynb",
    "estacion_recarga/test_balance.py",
    "estacion_recarga/T56_carga_solar.ipynb",
    "estacion_recarga/test_carga_solar.py",
    "estacion_recarga/T57_prevision.ipynb",
    "estacion_recarga/test_prevision.py",
    "estacion_recarga/T58_anual.ipynb",
    "estacion_recarga/T59_coste_co2.ipynb",
    "estacion_recarga/test_costes.py",
    "estacion_recarga/T60_estres.ipynb",
    "estacion_recarga/T61_conclusiones.ipynb",
    "estacion_recarga/T105_T106_carga_red_anual.ipynb",
    "estacion_recarga/test_carga_red_anual.py",
    "estacion_recarga/T107_T110_solar_red_anual.ipynb",
    "estacion_recarga/test_solar_red_anual.py",
    # Comparación de acogida. Requiere la red accesible archivada de T86.
    "movilidad/barrido_acogida.py",
    "movilidad/redes_acogida.py",
    "movilidad/dimensionado_acogida.py",
    "movilidad/energia_acogida.py",
    "movilidad/web_acogida.py",
]


NOTEBOOKS_RECARGA = (
    "estacion_recarga/T51_emplazamientos.ipynb",
    "estacion_recarga/T52_produccion_pvwatts.ipynb",
    "estacion_recarga/T53_contraste_solar.ipynb",
)


def fuentes_recarga_ausentes(notebooks: set[str]) -> list[str]:
    """Comprueba las entradas locales de los notebooks seleccionados."""
    import csv

    import yaml

    from comun.config import carpeta_tablas, ruta

    tablas = carpeta_tablas("estacion_recarga")
    externos = ruta("externos")
    archivos = []
    if NOTEBOOKS_RECARGA[0] in notebooks:
        with (tablas / "T50_candidatas.csv").open(encoding="utf-8", newline="") as archivo:
            candidatas = [f["station_id"] for f in csv.DictReader(archivo)]
        archivos += [externos / "osm/estacion_recarga" / f"osm_emplazamiento_{e}.json.gz" for e in candidatas]
    contraste = NOTEBOOKS_RECARGA[2] in notebooks
    if contraste:
        with (tablas / "T51_ficha.csv").open(encoding="utf-8", newline="") as archivo:
            sid = next(csv.DictReader(archivo))["station_id"]
        cfg = yaml.safe_load((RAIZ / "estacion_recarga/config.yaml").read_text(encoding="utf-8"))["solar"]
        kw = cfg["pvwatts"]["capacidad_kw"]
        archivos += [externos / "pvgis" / f"pvgis_{serie}_{sid}.json.gz" for serie in ("optimo", "2021", "tmy")]
        archivos.append(externos / "pvwatts" / f"pvwatts_v8_{sid}_{kw:g}kw.json.gz")
    ausentes = [ruta_archivo.relative_to(RAIZ).as_posix() for ruta_archivo in archivos if not ruta_archivo.is_file()]
    if contraste and find_spec("pvlib") is None:
        ausentes.append("paquete pvlib")
    return ausentes


def ejecutar_notebook(ruta: Path) -> int:
    """Ejecuta el notebook con el Python de este entorno y lo guarda con las salidas."""
    import nbformat
    from ipykernel.kernelspec import get_kernel_dict
    from jupyter_client.kernelspec import KernelSpec, KernelSpecManager
    from jupyter_client.manager import KernelManager
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError

    class EsteEntorno(KernelSpecManager):
        # Evita que un kernel «python3» instalado fuera del proyecto ejecute los notebooks.
        def get_kernel_spec(self, kernel_name):
            return KernelSpec(resource_dir="", **get_kernel_dict())

    nb = nbformat.read(ruta, as_version=4)
    km = KernelManager(kernel_spec_manager=EsteEntorno())
    # Sin tiempos de ejecución en los metadatos, para que dos ejecuciones den el mismo fichero.
    cliente = NotebookClient(nb, km=km, timeout=1800, record_timing=False,
                             resources={"metadata": {"path": str(ruta.parent)}})
    try:
        cliente.execute()
    except CellExecutionError as error:
        print(error)
        return 1
    finally:
        nbformat.write(nb, ruta)
        if km.has_kernel:
            km.shutdown_kernel(now=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--desde", help="empezar en este paso, por ejemplo exploracion/T13_densidad.ipynb")
    parser.add_argument("--hasta", help="último paso que se ejecuta (incluido)")
    args = parser.parse_args()
    for nombre in (args.desde, args.hasta):
        if nombre and nombre not in PASOS:
            parser.error(f"paso desconocido: {nombre}")

    if sys.platform == "win32":
        import asyncio

        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    primero = PASOS.index(args.desde) if args.desde else 0
    ultimo = PASOS.index(args.hasta) if args.hasta else len(PASOS) - 1
    if ultimo < primero:
        parser.error("--hasta precede a --desde")
    pasos = PASOS[primero:ultimo + 1]
    notebooks = set(pasos).intersection(NOTEBOOKS_RECARGA)
    inicio_total = time.perf_counter()
    fuentes_ausentes = None
    for paso in pasos:
        if paso == "estacion_recarga/T107_T110_solar_red_anual.ipynb":
            carpeta = RAIZ / "datos/externos/pvwatts/red"
            if len(list(carpeta.glob("*.json.gz"))) != 128:
                print("[recarga] Faltan las 128 series PVWatts de T107; consulta estacion_recarga/README.md")
                if args.desde == paso:
                    return 1
                continue
        if paso in NOTEBOOKS_RECARGA:
            if fuentes_ausentes is None:
                fuentes_ausentes = fuentes_recarga_ausentes(notebooks)
                if fuentes_ausentes:
                    print("[recarga] Faltan entradas locales: " + ", ".join(fuentes_ausentes))
                    print("[recarga] Preparación de fuentes: estacion_recarga/README.md")
                    if args.desde in NOTEBOOKS_RECARGA:
                        return 1
                    print("[recarga] Se conservan las salidas archivadas de T51–T53")
            if fuentes_ausentes:
                continue
        ruta = RAIZ / paso
        if not ruta.exists():
            print(f"[pendiente] {paso}")
            continue
        print(f"[ejecutando] {paso}", flush=True)
        inicio = time.perf_counter()
        if ruta.suffix == ".ipynb":
            codigo = ejecutar_notebook(ruta)
        else:
            orden = [sys.executable, paso]
            if paso == "estacion_recarga/test_solar.py" and NOTEBOOKS_RECARGA[2] in notebooks and fuentes_ausentes == []:
                orden.append("--con-fuentes")
            codigo = subprocess.run(orden, cwd=RAIZ).returncode
        if codigo != 0:
            print(f"[error] {paso} terminó con código {codigo}")
            return codigo
        print(f"[hecho] {paso} en {time.perf_counter() - inicio:.1f} s")
    print(f"Todo regenerado en {time.perf_counter() - inicio_total:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
