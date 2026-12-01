"""Lectura de las respuestas externas archivadas de T51–T53."""

import gzip
import hashlib
import json
from pathlib import Path


def leer_respuesta(archivo: Path, sha256: str):
    """Comprueba el contenido descomprimido descrito en la ficha de procedencia."""
    if not archivo.is_file():
        raise FileNotFoundError(f"Falta {archivo}. Restaura la respuesta archivada; consulta estacion_recarga/README.md.")
    crudo = gzip.decompress(archivo.read_bytes())
    if hashlib.sha256(crudo).hexdigest() != sha256:
        raise ValueError(f"{archivo.name} no coincide con el SHA-256 de su ficha de procedencia.")
    return json.loads(crudo)
