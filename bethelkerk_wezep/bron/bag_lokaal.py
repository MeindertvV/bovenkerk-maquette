"""3D BAG (pand 0269100000011961, LoD 2.2) en AHN4 (DSM 0,5 m) naar het lokale assenstelsel van het model.
Lokaal: X langs de lange as van de kerkzaal naar het zuidoosten, Y naar het noordoosten, Z vanaf maaiveld.
Uitvoer:
  ../controle/3dbag_bethelkerk_1op100.stl   (mm, 1:100, voor de overlay in SolidCraft)
  bag_ahn_views.png                         (AHN-hoogtekaart met BAG-omtrek, en doorsneden AHN vs. model)
"""
import os, json, struct, math
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from shapely.geometry import Polygon
from shapely import constrained_delaunay_triangles
from PIL import Image
from scipy.ndimage import map_coordinates
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

MV = 5.951                                     # maaiveld (NAP), b3_h_maaiveld
O = np.array([196709.57, 497382.97])           # BAG-hoekpunt zuidwest-noordwest van de kerkzaal (RD)
EU = np.array([-12.19, 13.92]) / 18.503        # langs de lange zijde (naar het noordwesten)
EW = np.array([7.82, 7.14]) / 10.589           # dwars (naar het noordoosten)
def lokaal(P):
    """RD + NAP -> lokale meters (X naar ZO, Y naar NO, Z boven maaiveld)"""
    P = np.atleast_2d(P); d = P[:, :2] - O
    return np.c_[19.4 - d @ EU, d @ EW, (P[:, 2] - MV) if P.shape[1] > 2 else np.zeros(len(P))]
def rd(X, Y):
    u = 19.4 - np.asarray(X, float); return O + np.outer(u, EU) + np.outer(np.asarray(Y, float) * np.ones_like(u), EW)

d = json.load(open("bag_pand.json", encoding="utf8"))
f = d["feature"]; tr = d["metadata"]["transform"]
V = np.array(f["vertices"]) * tr["scale"] + tr["translate"]
g = [g for g in f["CityObjects"]["NL.IMBAG.Pand.0269100000011961-0"]["geometry"] if g["lod"] == "2.2"][0]
faces = [lokaal(V[face[0]]) for face in g["boundaries"][0]]
sem = [g["semantics"]["surfaces"][i]["type"] for i in g["semantics"]["values"][0]]

# STL 1:100 in mm
tris = []
for P in faces:
    P = P * 10.0
    nn = np.zeros(3)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        nn += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    if np.linalg.norm(nn) < 1e-9: continue
    nn /= np.linalg.norm(nn)
    u = np.cross(nn, [0, 0, 1] if abs(nn[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(nn, u)
    pg = Polygon([(float((p - P[0]) @ u), float((p - P[0]) @ v)) for p in P]).buffer(0)
    if pg.area < 1e-6: continue
    for t in constrained_delaunay_triangles(pg).geoms:
        tris.append([P[0] + a * u + b * v for a, b in list(t.exterior.coords)[:3]])
os.makedirs("../controle", exist_ok=True)
with open("../controle/3dbag_bethelkerk_1op100.stl", "wb") as fh:
    fh.write(b"3D BAG Bethelkerk".ljust(80, b" ")); fh.write(struct.pack("<I", len(tris)))
    for t in tris:
        fh.write(struct.pack("<3f", 0, 0, 0))
        for p in t: fh.write(struct.pack("<3f", *p))
        fh.write(b"\0\0")
print("STL driehoeken:", len(tris))

# AHN4 DSM in lokale coordinaten
A = np.array(Image.open("ahn_dsm.tif"), dtype=float); A[(A > 1e30) | (A < -100)] = np.nan
H = A - MV; X0, Y1 = 196685, 497415
def ahn(X, Y):
    p = rd(X, Y); c = (p[:, 0] - X0) / 0.5 - 0.5; r = (Y1 - p[:, 1]) / 0.5 - 0.5
    return map_coordinates(H, [r, c], order=1, cval=np.nan)

# model-doorsneden (buitenkant), in meters
ALPHA = math.radians(67.5); ZE, ZT = 3.2, 5.85; XH, YH = 19.8, 11.2
def model_dwars(Y):
    z = np.full_like(Y, np.nan, dtype=float)
    hall = (Y >= 0) & (Y <= YH)
    dd = np.minimum(Y - 0, YH - Y)
    z[hall] = np.minimum(ZE + dd[hall] * math.tan(ALPHA), ZT)
    z[(Y > YH) & (Y <= 19.2)] = 3.2
    return z
def model_lang(X):
    z = np.full_like(X, np.nan, dtype=float)
    hall = (X >= 0) & (X <= XH)
    dd = np.minimum(X, XH - X)
    z[hall] = np.minimum(ZE + dd[hall] * math.tan(ALPHA), ZT)
    z[(X > XH) & (X <= 25.2)] = 3.2
    return z

fig, axs = plt.subplots(1, 3, figsize=(17, 5.6), gridspec_kw=dict(width_ratios=[1.15, 1, 1]))
ax = axs[0]
Xg, Yg = np.meshgrid(np.arange(-4, 29, 0.25), np.arange(-4, 25, 0.25))
Z = ahn(Xg.ravel(), Yg.ravel()).reshape(Xg.shape)
im = ax.imshow(Z, origin="lower", extent=[-4, 29, -4, 25], vmin=0, vmax=6.5, cmap="viridis")
for P, t in zip(faces, sem):
    if t == "GroundSurface":
        ax.plot(list(P[:, 0]) + [P[0, 0]], list(P[:, 1]) + [P[0, 1]], "w-", lw=1.2)
for xc in (4.7, 6.9, 9.1, 11.3, 13.5): ax.plot(xc, 11.0, "r^", ms=7)
ax.axhline(5.6, color="orange", lw=0.8, ls="--"); ax.axvline(9.0, color="orange", lw=0.8, ls="--")
ax.set_title("AHN4 hoogte (m boven maaiveld), wit = BAG-omtrek,\nrood = dakkapellen, oranje = doorsneden", fontsize=9)
ax.set_xlabel("X (m, naar zuidoost)"); ax.set_ylabel("Y (m, naar noordoost)")
plt.colorbar(im, ax=ax, fraction=0.04)
Ys = np.arange(-2, 22, 0.1)
axs[1].plot(Ys, ahn(np.full_like(Ys, 9.0), Ys), ".", ms=3, color="#888", label="AHN4 (X = 9,0 m)")
axs[1].plot(Ys, model_dwars(Ys), "-", color="#c0392b", lw=1.6, label="model")
axs[1].set_title("Dwarsdoorsnede (door dakkapel 3)", fontsize=9); axs[1].set_xlabel("Y (m)"); axs[1].set_ylabel("hoogte (m)")
axs[1].legend(fontsize=8); axs[1].set_ylim(-0.3, 7); axs[1].grid(alpha=0.3)
Xs = np.arange(-2, 27, 0.1)
axs[2].plot(Xs, ahn(Xs, np.full_like(Xs, 5.6)), ".", ms=3, color="#888", label="AHN4 (Y = 5,6 m)")
axs[2].plot(Xs, model_lang(Xs), "-", color="#c0392b", lw=1.6, label="model")
axs[2].set_title("Lengtedoorsnede (midden kerkzaal)", fontsize=9); axs[2].set_xlabel("X (m)")
axs[2].legend(fontsize=8); axs[2].set_ylim(-0.3, 7); axs[2].grid(alpha=0.3)
plt.tight_layout(); plt.savefig("bag_ahn_views.png", dpi=110)
# getallen voor het rapport
Ysl = np.arange(0.5, 10.7, 0.1)
print("AHN plat dak gemiddeld: %.2f m" % np.nanmedian(ahn(np.full(50, 9.0), np.linspace(2, 9, 50))))
print("AHN aanbouw gemiddeld: %.2f m" % np.nanmedian(ahn(np.full(50, 22.5), np.linspace(2, 18, 50))))
