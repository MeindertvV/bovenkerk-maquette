"""snelle controle-afbeelding van een niveau (matplotlib voxels) -> uit/debug_<niveau>.png"""
import sys, json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
nv = sys.argv[1]
D = json.load(open(f"uit/viewer_{nv}.json")); P = np.array(D["parts"]).reshape(-1, 9)
nx, ny, nz = D["stats"]["raster"]
G = np.full((nx, ny, nz + 2), -1)
for x, y, z, sx, sy, h, k, s, d in P: G[x:x + sx, y:y + sy, z:z + h] = k
cols = [c for _, c in D["kleuren"]]
fc = np.empty(G.shape, object)
for i, c in enumerate(cols): fc[G == i] = c
fig = plt.figure(figsize=(12, 9)); ax = fig.add_subplot(projection="3d")
ax.voxels(G >= 0, facecolors=fc, edgecolor=(0, 0, 0, 0.15), linewidth=0.2)
ax.set_box_aspect((nx, ny, nz * 0.4 + 2)); ax.view_init(22, -60); ax.set_axis_off()
plt.tight_layout(); plt.savefig(f"uit/debug_{nv}.png", dpi=80)
