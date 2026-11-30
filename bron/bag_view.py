"""Leest de 3D BAG-data (kerk + toren), legt een lokaal assenstelsel langs de lengteas
(x = oost, toren-middelpunt = 0, z = 0 op maaiveld) en tekent plattegrond + aanzichten.
Uitvoer: data/local_faces.json en bag_views.png."""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import json, math, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

d = json.load(open("data/bag_area.json"))
ids = {"NL.IMBAG.Pand.0166100000016074-0": "kerk", "NL.IMBAG.Pand.0166100000016070-0": "toren"}
surfs = []  # (name, Nx3 array)
for ft in d["features"]:
    V = np.array(ft["vertices"], float)
    tr = d["metadata"]["transform"] if "transform" in d["metadata"] else None
    sc = np.array(tr["scale"]); tl = np.array(tr["translate"])
    V = V * sc + tl
    for k, o in ft["CityObjects"].items():
        if k not in ids: continue
        for g in o["geometry"]:
            if g["lod"] != "2.2": continue
            for shell in g["boundaries"]:
                for face in shell:
                    ring = face[0]
                    surfs.append((ids[k], V[ring]))
allp = np.vstack([s for _, s in surfs])
ground = allp[:, 2].min()
print("ground", ground, "top", allp[:, 2].max())

# principal axis of the church (long axis) from roof points
kerk = np.vstack([s for n, s in surfs if n == "kerk"])
c = kerk[:, :2].mean(0)
cov = np.cov((kerk[:, :2] - c).T)
w, vec = np.linalg.eigh(cov)
ax = vec[:, np.argmax(w)]
ang = math.degrees(math.atan2(ax[1], ax[0]))
print("long axis angle deg", ang)
# local frame: x along axis, tower at negative x (west)
tor = np.vstack([s for n, s in surfs if n == "toren"])
tc = tor[:, :2].mean(0)
if np.dot(tc - c, ax) > 0: ax = -ax
ay = np.array([-ax[1], ax[0]])
def loc(P):
    Q = P.copy(); rel = P[:, :2] - tc
    Q[:, 0] = rel @ ax; Q[:, 1] = rel @ ay; Q[:, 2] = P[:, 2] - ground
    return Q
L = [(n, loc(s)) for n, s in surfs]
json.dump({"angle": float(math.degrees(math.atan2(ax[1], ax[0]))), "origin": tc.tolist(), "ground": float(ground),
           "faces": [[n, s.tolist()] for n, s in L]}, open("data/local_faces.json", "w"))

fig, axs = plt.subplots(3, 1, figsize=(16, 20))
# plan: roof faces coloured by mean height (draw low first)
polys = sorted([(s[:, 2].mean(), s) for n, s in L if abs(np.cross(s[1]-s[0], s[2]-s[0])[2]) > 1e-6 and s[:, 2].min() > 0.5], key=lambda t: t[0])
pc = PolyCollection([s[:, :2] for _, s in polys], array=np.array([h for h, _ in polys]), cmap="viridis", edgecolors="k", linewidths=0.3)
axs[0].add_collection(pc); fig.colorbar(pc, ax=axs[0], label="hoogte (m)")
axs[0].set_aspect("equal"); axs[0].autoscale(); axs[0].grid(True, alpha=.3); axs[0].set_title("Plattegrond daken (m, lokaal: x = lengteas, toren bij 0)")
axs[0].set_xticks(np.arange(-10, 110, 5))
# side elevation (x-z), from south: sort by y descending far first
for i, (title, a, b) in enumerate([("Zijaanzicht (x-z)", 0, 2), ("Vooraanzicht (y-z)", 1, 2)]):
    ax_ = axs[i + 1]
    order = sorted(L, key=lambda t: t[1][:, 1 - a if a == 0 else 0].mean())
    pc = PolyCollection([s[:, [a, b]] for _, s in L], facecolors=(0.8, 0.7, 0.55, 0.25), edgecolors="k", linewidths=0.3)
    ax_.add_collection(pc); ax_.set_aspect("equal"); ax_.autoscale(); ax_.grid(True, alpha=.3); ax_.set_title(title)
    ax_.set_xticks(np.arange(-40 if a else -10, 110, 5)); ax_.set_yticks(np.arange(0, 55, 5))
plt.tight_layout(); plt.savefig("bag_views.png", dpi=80)
