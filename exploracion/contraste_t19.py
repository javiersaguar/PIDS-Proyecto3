"""Recalcula desde el CSV bruto las cifras clave de T10, T11, T12 y T18, sin usar el código del proyecto."""
import numpy as np
import pandas as pd

R = ""  # rutas relativas a la raíz del repositorio
b = pd.read_csv(R + "datos/brutos/rome_u_journeys.csv")
for c in ("tsO", "tsD"):
    b[c] = pd.to_datetime(b[c], format="%d/%m/%Y %H:%M:%S").dt.tz_localize("Europe/Rome")
print("viajes CSV", len(b), "patinetes", b.idS.nunique())

# T10: reglas reimplementadas
tt, dis, vel = b.tt, b.dis, b.vel
lento = vel < 2
largo = tt > 7200
basicas = (tt >= 60) & (dis >= 100) & (vel <= 25)
normal = basicas & ~lento & ~largo
paradas = basicas & (dis >= 1000) & ((lento & ~largo) | (largo & ~lento & (tt <= 9000)))
zona = b.lonO.between(12.2, 12.8) & b.latO.between(41.7, 42.1) & b.lonD.between(12.2, 12.8) & b.latD.between(41.7, 42.1)
eleg = (normal | paradas) & zona
per = np.where(b.tsO.dt.date <= pd.Timestamp("2021-02-21").date(), "ajuste", "reservada")
print("elegibles", eleg.sum(), "ajuste", (eleg & (per == "ajuste")).sum(), "reservada", (eleg & (per == "reservada")).sum(),
      "con paradas", (paradas & ~normal & zona).sum())

v = pd.read_parquet(R + "datos/procesados/viajes_limpios.parquet")
v = v.sort_values("trip_id")
mio = pd.Series(eleg.to_numpy(), index=b.index)
print("coincide elegibilidad con el parquet:", (v.elegible.to_numpy() == mio.to_numpy()).mean(),
      "discrepancias", int((v.elegible.to_numpy() != mio.to_numpy()).sum()))

# T12: medias diarias y aumento
e = b[eleg].copy()
e["dia"] = e.tsO.dt.date
e["per"] = per[eleg]
diario = e.groupby(["per", "dia"]).size()
ma, mr = diario["ajuste"].mean(), diario["reservada"].mean()
print(f"media ajuste {ma:.3f} reservada {mr:.3f} aumento {100 * (mr / ma - 1):.3f} %")
print("dia minimo", diario.idxmin(), diario.min())

# T12: simultáneos por minuto (ajuste y reservada)
for p in ("ajuste", "reservada"):
    s = e[e.per == p]
    ev = pd.concat([pd.Series(1, s.tsO), pd.Series(-1, s.tsD)]).sort_index()
    print("simultaneos max", p, ev.groupby(level=0).sum().cumsum().max())

# T11: recolocaciones con salto > 200 m entre viajes consecutivos (todos los viajes)
t = b.sort_values(["idS", "tsO"])
sig = t.groupby("idS").shift(-1)
ok = sig.tsO.notna()
lat1, lon1, lat2, lon2 = map(np.radians, (t.latD[ok], t.lonD[ok], sig.latO[ok], sig.lonO[ok]))
a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
salto = 2 * 6371008.8 * np.arcsin(np.sqrt(a))
print("encadenamientos", ok.sum(), "solapes", int((sig.tsO[ok] < t.tsD[ok]).sum()),
      "recolocaciones >200 m", int((salto > 200).sum()), f"mediana salto {np.median(salto):.1f} m")

# T18: tarifa e importes
precio = 1 + 0.15 * b.tt / 60
print("precios fuera de 0,01 €", int((abs(precio - b.price) > 0.01).sum()))
print(f"importe CSV {b.price.sum():.2f} elegible {b.price[eleg].sum():.2f} excluido {100 * (1 - b.price[eleg].sum() / b.price.sum()):.2f} %")
