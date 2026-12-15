"""Prepara el ZIP de entrega a partir de una revisión confirmada del repositorio.

El código está en el repositorio de GitHub, con su historial. El ZIP lleva el documento que lo
explica y enlaza (LEEME_CÓDIGO), la memoria y la presentación, para que se puedan abrir sin
conexión. El código, los datos y el vídeo de la demo se consultan en el repositorio.
"""

import argparse
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import yaml


RAIZ = Path(__file__).resolve().parent
# Ficheros de la revisión que van al ZIP: (origen, sufijo tras G<grupo>-P3)
FICHEROS = (
    ("entrega/enlaces.pdf", "-LEEME_CÓDIGO.pdf"),
    ("memoria/{base}.pdf", ".pdf"),
    ("presentacion/presentacion.html", "_presentacion.html"),
)
# Tamaño máximo de cada fichero en la tarea de Moodle (20 MB)
LIMITE = 20 * 1000 * 1000


def copiar(origen, destino, miembro, nombre):
    entrada = ZipInfo(nombre, miembro.date_time)
    entrada.compress_type = ZIP_DEFLATED
    entrada.external_attr = miembro.external_attr
    with origen.open(miembro) as lectura, destino.open(entrada, "w") as escritura:
        shutil.copyfileobj(lectura, escritura)


def empaquetar(destino):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip()
    with TemporaryFile() as instantanea:
        subprocess.run(["git", "archive", "--format=zip", revision], cwd=RAIZ, stdout=instantanea, check=True)
        instantanea.seek(0)
        with ZipFile(instantanea) as fuente:
            cfg = yaml.safe_load(fuente.read("config.yaml"))
            grupo = str(cfg["entrega"]["grupo"])
            if not re.fullmatch(r"[0-9]{2}", grupo):
                raise ValueError("El número de grupo debe tener dos dígitos.")
            base = f"G{grupo}-P3"
            destino.mkdir(parents=True, exist_ok=True)
            salida = destino / f"{base}.zip"
            with NamedTemporaryFile(dir=destino, suffix=".tmp", delete=False) as f:
                temporal = Path(f.name)
            try:
                with ZipFile(temporal, "w") as archivo:
                    for origen, sufijo in FICHEROS:
                        copiar(fuente, archivo, fuente.getinfo(origen.format(base=base)), base + sufijo)
                with ZipFile(temporal) as archivo:
                    defectuoso = archivo.testzip()
                    if defectuoso:
                        raise ValueError(f"Falló la verificación ZIP de {defectuoso}.")
                peso = temporal.stat().st_size
                if peso > LIMITE:
                    raise ValueError(f"El ZIP ocupa {peso / 1e6:.1f} MB y Moodle admite {LIMITE / 1e6:.0f} MB.")
                temporal.replace(salida)
            finally:
                temporal.unlink(missing_ok=True)
    return salida, revision, peso


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destino", type=Path, default=RAIZ / "build" / "entrega",
                        help="directorio donde guardar el ZIP")
    args = parser.parse_args()
    try:
        salida, revision, peso = empaquetar(args.destino.resolve())
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"{salida} · {peso / 1e6:.1f} MB · revisión {revision[:12]}")


if __name__ == "__main__":
    main()
