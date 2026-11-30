"""Meet plattegrond en hoogteprofielen uit data/local_faces.json (printregels met hoogte per positie)
en tekent bag_plan.png. Hieruit komen de maten in gen.py."""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import json, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Polygon
from shapely.ops import unary_union
d = json.load(open("data/local_faces.json"))
F = [(n, np.array(s)) for n, s in d["faces"]]
# footprint = union of projections of all non-vertical faces
polys = {}
for n, s in F:
    nz = np.cross(s[1]-s[0], s[2]-s[0])
    p = Polygon(s[:, :2]).buffer(0)
    if p.area > 0.01: polys.setdefault(n, []).append(p)
fp = {n: unary_union(v) for n, v in polys.items()}
for n, g in fp.items():
    print(n, "bounds", [round(b, 2) for b in g.bounds], "area", round(g.area))
fig, ax = plt.subplots(figsize=(18, 9))
for n, g in fp.items():
    gs = getattr(g, "geoms", [g])
    for p in gs:
        x, y = p.exterior.xy; ax.plot(x, y, lw=1)
        for i, (a, b) in enumerate(zip(p.exterior.coords[:-1], p.exterior.coords[1:])):
            pass
# height samples: max roof height along centerline and along y at several x
def hmax(x, y):
    from shapely.geometry import Point
    best = 0
    for n, s in F:
        if abs(np.cross(s[1]-s[0], s[2]-s[0])[2]) < 1e-6: continue
        if Polygon(s[:, :2]).buffer(0).contains(Point(x, y)):
            # plane height
            nrm = np.cross(s[1]-s[0], s[2]-s[0]); z = s[0, 2] - (nrm[0]*(x-s[0, 0]) + nrm[1]*(y-s[0, 1]))/nrm[2]
            best = max(best, z)
    return best
print("centerline y search:")
for x in [15, 30, 45, 60]:
    ys = np.arange(-20, 20, 0.5); hs = [hmax(x, y) for y in ys]
    print(x, " ".join(f"{y:.1f}:{h:.1f}" for y, h in zip(ys, hs)))
print("along x at y=-1.5 and y=-12:")
xs = np.arange(-5, 80, 1)
print(" ".join(f"{x:.0f}:{hmax(x, -1.5):.1f}" for x in xs))
print(" ".join(f"{x:.0f}:{hmax(x, -12):.1f}" for x in xs))
print(" ".join(f"{x:.0f}:{hmax(x, 9):.1f}" for x in xs))
ax.set_aspect("equal"); ax.grid(True, alpha=.4); ax.set_xticks(np.arange(-6, 82, 2)); ax.set_yticks(np.arange(-26, 26, 2))
plt.tight_layout(); plt.savefig("bag_plan.png", dpi=70)
