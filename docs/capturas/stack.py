"""Genera docs/capturas/stack.svg, el stack del proyecto en el README.

Cada herramienta es un rectángulo que entra con un pequeño desplazamiento, uno tras otro, y
cada pocos segundos un brillo cruza todos. Con «reducir movimiento» se ve quieto. Al cambiar
de herramientas, editar GRUPOS y volver a ejecutar:

    .venv\\Scripts\\python docs\\capturas\\stack.py
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

SALIDA = Path(__file__).resolve().parent / "stack.svg"

# grupo, color de fondo, herramientas
GRUPOS = [
    ("Análisis", "#2f6b5e", ["Python 3.12", "pandas", "NumPy", "SciPy · HiGHS", "GeoPandas", "Shapely",
                             "H3", "pvlib", "Matplotlib", "Jupyter"]),
    ("Web y láminas", "#b5452c", ["React", "TypeScript", "Vite", "Plotly", "deck.gl", "Motion", "Radix UI"]),
    ("Memoria y datos", "#8a5a12", ["LaTeX", "OpenStreetMap", "GitHub Actions", "GitHub Pages"]),
]

ANCHO = 900
ETIQUETA = 132          # ancho de la columna con el nombre del grupo
ALTO_CAJA = 30
HUECO = 8
FILA = ALTO_CAJA + HUECO
LETRA = 7.3             # ancho medio de un carácter a 13 px


def ancho_caja(texto: str) -> int:
    return round(len(texto) * LETRA + 26)


def main() -> None:
    cajas, etiquetas = [], []
    y = 4
    for grupo, color, herramientas in GRUPOS:
        etiquetas.append((grupo, y))
        x = ETIQUETA
        for nombre in herramientas:
            w = ancho_caja(nombre)
            if x + w > ANCHO - 4:
                x, y = ETIQUETA, y + FILA
            cajas.append((nombre, color, x, y, w))
            x += w + HUECO
        y += FILA + 10
    alto = y - 10 + 4

    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ANCHO}" height="{alto}" viewBox="0 0 {ANCHO} {alto}" '
        f'role="img" aria-label="Stack del proyecto: '
        + escape("; ".join(f"{g}: {', '.join(h)}" for g, _, h in GRUPOS)) + '">',
        "<style>",
        "text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}",
        ".g{font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;fill:#8b949e}",
        ".t{font-size:13px;font-weight:500;fill:#fff}",
        ".c{opacity:0;animation:entra .7s cubic-bezier(.23,1,.32,1) forwards}",
        "@keyframes entra{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}",
        ".brillo{animation:cruza 7s cubic-bezier(.77,0,.175,1) 2.4s infinite;transform:translateX(-160px)}",
        f"@keyframes cruza{{0%{{transform:translateX(-160px)}}30%,100%{{transform:translateX({ANCHO + 40}px)}}}}",
        "@media (prefers-reduced-motion:reduce){.c{animation:none;opacity:1}.brillo{display:none}}",
        "</style>",
        "<defs>",
        '<linearGradient id="luz" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        "</linearGradient>",
        '<clipPath id="cajas">'
        + "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{ALTO_CAJA}" rx="6"/>' for _, _, x, y, w in cajas)
        + "</clipPath>",
        "</defs>",
    ]
    for grupo, y in etiquetas:
        partes.append(f'<text class="g" x="0" y="{y + 19}">{escape(grupo)}</text>')
    for i, (nombre, color, x, y, w) in enumerate(cajas):
        partes.append(
            f'<g class="c" style="animation-delay:{0.15 + i * 0.06:.2f}s">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{ALTO_CAJA}" rx="6" fill="{color}"/>'
            f'<text class="t" x="{x + w / 2:.1f}" y="{y + 19.5}" text-anchor="middle">{escape(nombre)}</text></g>'
        )
    partes.append(f'<g clip-path="url(#cajas)"><rect class="brillo" x="0" y="0" width="120" height="{alto}" '
                  'fill="url(#luz)"/></g>')
    partes.append("</svg>")
    SALIDA.write_text("\n".join(partes) + "\n", encoding="utf-8", newline="\n")
    print(f"{SALIDA.name}: {len(cajas)} herramientas, {ANCHO}×{alto}")


if __name__ == "__main__":
    main()
