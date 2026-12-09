"""Regenera las capturas del README en docs/capturas/.

Abre Chrome sin ventana, carga cada vista, espera a que terminen las animaciones y guarda
la captura en JPEG. El mapa y la página de estaciones salen de la web publicada (con
--local, de la compilada que sirve `npm --prefix frontend run preview` en el puerto 4173);
las láminas, de presentacion/presentacion.html. Solo usa tornado y pillow, que ya están en
requirements.txt.

    .venv\\Scripts\\python docs\\capturas\\capturar.py
    .venv\\Scripts\\python docs\\capturas\\capturar.py --solo lamina_05 lamina_10
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import io
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

from PIL import Image
from tornado.websocket import websocket_connect

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = Path(__file__).resolve().parent
WEB = "https://javiersaguar.github.io/PIDS-Proyecto3/"
LOCAL = "http://127.0.0.1:4173/"
LAMINAS = (RAIZ / "presentacion" / "presentacion.html").as_uri()
CHROME = [
    os.environ.get("CHROME", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "google-chrome",
    "chromium",
]

# nombre, ruta (relativa a la web o "lamina:N"), ancho, alto, segundos de espera
CAPTURAS = [
    ("mapa_demanda", "?sin-ayuda&tema=claro#/mapa/demanda", 1600, 1000, 25),
    ("mapa_jornada", "?sin-ayuda&tema=claro#/mapa/jornada", 1600, 1000, 25),
    ("estaciones", "#/estaciones", 1600, 1000, 12),
    ("lamina_01", "lamina:1", 1600, 900, 8),
    ("lamina_05", "lamina:5", 1600, 900, 8),
    ("lamina_10", "lamina:10", 1600, 900, 8),
    ("lamina_11", "lamina:11", 1600, 900, 8),
]


def chrome() -> str:
    for ruta in CHROME:
        if ruta and (Path(ruta).exists() or shutil.which(ruta)):
            return ruta
    raise SystemExit("No encuentro Chrome; indica su ruta en la variable CHROME.")


def puerto(perfil: Path, limite: float = 30) -> int:
    fichero = perfil / "DevToolsActivePort"
    fin = time.time() + limite
    while time.time() < fin:
        if fichero.exists() and fichero.read_text().strip():
            return int(fichero.read_text().split()[0])
        time.sleep(0.2)
    raise SystemExit("Chrome no ha abierto el puerto de depuración.")


class Pestana:
    def __init__(self, conexion):
        self.conexion = conexion
        self.ultimo = 0

    async def orden(self, metodo: str, **parametros):
        self.ultimo += 1
        await self.conexion.write_message(json.dumps({"id": self.ultimo, "method": metodo, "params": parametros}))
        while True:
            mensaje = await self.conexion.read_message()
            if mensaje is None:
                raise SystemExit("Chrome ha cerrado la conexión.")
            datos = json.loads(mensaje)
            if datos.get("id") == self.ultimo:
                if "error" in datos:
                    raise SystemExit(f"{metodo}: {datos['error']}")
                return datos.get("result", {})


async def capturar(base: str, nombres: set[str] | None) -> None:
    pendientes = [c for c in CAPTURAS if not nombres or c[0] in nombres]
    with tempfile.TemporaryDirectory() as tmp:
        perfil = Path(tmp)
        proceso = subprocess.Popen(
            [chrome(), "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={perfil}",
             "--hide-scrollbars", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
             "--no-first-run", "--no-default-browser-check", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            p = puerto(perfil)
            with urllib.request.urlopen(f"http://127.0.0.1:{p}/json/list") as r:
                destino = next(t for t in json.load(r) if t["type"] == "page")
            conexion = await websocket_connect(destino["webSocketDebuggerUrl"], max_message_size=256 * 2**20)
            pestana = Pestana(conexion)
            for nombre, ruta, ancho, alto, espera in pendientes:
                url = f"{LAMINAS}#/{ruta.split(':')[1]}" if ruta.startswith("lamina:") else base + ruta
                await pestana.orden("Emulation.setDeviceMetricsOverride", width=ancho, height=alto,
                                    deviceScaleFactor=1, mobile=False)
                await pestana.orden("Page.navigate", url="about:blank")
                await pestana.orden("Page.navigate", url=url)
                await asyncio.sleep(espera)
                png = await pestana.orden("Page.captureScreenshot", format="png")
                imagen = Image.open(io.BytesIO(base64.b64decode(png["data"]))).convert("RGB")
                destino_jpg = SALIDA / f"{nombre}.jpg"
                imagen.save(destino_jpg, "JPEG", quality=85, optimize=True, progressive=True)
                print(f"{destino_jpg.relative_to(RAIZ)}  {imagen.width}×{imagen.height}  "
                      f"{destino_jpg.stat().st_size // 1024} kB  ← {url}")
            conexion.close()
        finally:
            proceso.terminate()
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--local", action="store_true", help="usar la web compilada en el puerto 4173")
    parser.add_argument("--solo", nargs="*", help="capturas que regenerar (por nombre)")
    args = parser.parse_args()
    asyncio.run(capturar(LOCAL if args.local else WEB, set(args.solo) if args.solo else None))


if __name__ == "__main__":
    main()
