"""Zet de 3D BAG-vlakken om naar een STL op maquetteschaal (1:300, mm, zelfde assen als het model)
voor de vergelijking in SolidCraft: ../controle/3dbag_bovenkerk_1op300.stl."""
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import json, numpy as np, struct
from shapely.geometry import Polygon
from shapely import constrained_delaunay_triangles
d = json.load(open("data/local_faces.json"))
S = 10/3
tris = []
for n, s in d["faces"]:
    P = np.array(s); P[:, 0] += 3.44; P[:, 1] += 1.4; P *= S
    nrm = np.cross(P[1]-P[0], P[2]-P[0])
    # Newell normal
    nn = np.zeros(3)
    for i in range(len(P)):
        a, b = P[i], P[(i+1) % len(P)]
        nn += [(a[1]-b[1])*(a[2]+b[2]), (a[2]-b[2])*(a[0]+b[0]), (a[0]-b[0])*(a[1]+b[1])]
    if np.linalg.norm(nn) < 1e-9: continue
    nn /= np.linalg.norm(nn)
    u = np.cross(nn, [0,0,1] if abs(nn[2]) < 0.9 else [1,0,0]); u /= np.linalg.norm(u); v = np.cross(nn, u)
    q = [(float((p-P[0])@u), float((p-P[0])@v)) for p in P]
    pg = Polygon(q).buffer(0)
    if pg.area < 1e-6: continue
    for t in constrained_delaunay_triangles(pg).geoms:
        cs = list(t.exterior.coords)[:3]
        tris.append([P[0] + a*u + b*v for a, b in cs])
with open("../controle/3dbag_bovenkerk_1op300.stl", "wb") as f:
    f.write(b"BAG".ljust(80, b" ")); f.write(struct.pack("<I", len(tris)))
    for t in tris:
        f.write(struct.pack("<3f", 0, 0, 0))
        for p in t: f.write(struct.pack("<3f", *p))
        f.write(b"\0\0")
print(len(tris))
