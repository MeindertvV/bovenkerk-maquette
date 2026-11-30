"""Vergelijk het detailmodel met de 3D BAG (LoD 2.2): hoogtekaart (hoogste punt per 0,5 m) van beide,
verschil als afbeelding (shots/bag_verschil.png) en statistiek (bag_vergelijk.json)."""
import os, struct, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
G = 0.5   # m

def load_stl(fn):
    b = open(fn, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)

def load_obj(fn, skip=("terrein",)):
    V = []; F = []; cur = ""; tris = []
    for line in open(fn):
        if line.startswith("v "): V.append(list(map(float, line.split()[1:4])))
        elif line.startswith("o "): cur = line[2:].strip()
        elif line.startswith("f ") and not any(cur.startswith(s) for s in skip):
            idx = [int(t.split("/")[0]) - 1 for t in line.split()[1:4]]; tris.append(idx)
    V = np.array(V); return V[np.array(tris)]

def heightmap(T, x0, y0, nx, ny):
    H = np.zeros((ny, nx))
    for tri in T:
        mn = tri.min(0); mx = tri.max(0)
        i0 = max(int((mn[0] - x0) / G), 0); i1 = min(int((mx[0] - x0) / G) + 1, nx)
        j0 = max(int((mn[1] - y0) / G), 0); j1 = min(int((mx[1] - y0) / G) + 1, ny)
        if i1 <= i0 or j1 <= j0: continue
        xs = x0 + (np.arange(i0, i1) + 0.5) * G; ys = y0 + (np.arange(j0, j1) + 0.5) * G
        X, Y = np.meshgrid(xs, ys)
        a, b, c = tri
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12: continue
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        Z = l1 * a[2] + l2 * b[2] + l3 * c[2]
        sub = H[j0:j1, i0:i1]; H[j0:j1, i0:i1] = np.where(m, np.maximum(sub, Z), sub)
    return H

if __name__ == "__main__":
    bag = load_stl(os.path.join(ROOT, "controle", "3dbag_bovenkerk_1op300.stl")) * 0.3
    mod = load_obj(os.path.join(HERE, "bovenkerk_detail.obj")) / 10.0
    x0, y0, x1, y1 = -5, -28, 88, 28
    nx, ny = int((x1 - x0) / G), int((y1 - y0) / G)
    Hb = heightmap(bag, x0, y0, nx, ny); Hm = heightmap(mod, x0, y0, nx, ny)
    both = (Hb > 1) & (Hm > 1); either = (Hb > 1) | (Hm > 1)
    D = Hm - Hb
    st = {"cellen_beide": int(both.sum()), "alleen_bag": int(((Hb > 1) & ~(Hm > 1)).sum()), "alleen_model": int(((Hm > 1) & ~(Hb > 1)).sum()),
          "mediaan_abs_verschil_m": round(float(np.median(np.abs(D[both]))), 2), "gemiddeld_verschil_m": round(float(np.mean(D[both])), 2),
          "p90_abs_m": round(float(np.percentile(np.abs(D[both]), 90)), 2),
          "overlap_footprint_IoU": round(float(both.sum() / either.sum()), 3),
          "max_hoogte_bag": round(float(Hb.max()), 1), "max_hoogte_model": round(float(Hm.max()), 1)}
    json.dump(st, open(os.path.join(HERE, "bag_vergelijk.json"), "w"), indent=1); print(st)
    fig, ax = plt.subplots(3, 1, figsize=(14, 15))
    ext = (x0, x1, y0, y1)
    for a, H, t in ((ax[0], Hb, "3D BAG (hoogste punt, m)"), (ax[1], Hm, "Detailmodel (hoogste punt, m)")):
        im = a.imshow(H, origin="lower", extent=ext, vmin=0, vmax=40, cmap="viridis"); a.set_title(t); plt.colorbar(im, ax=a)
    Dm = np.where(either, D, np.nan)
    im = ax[2].imshow(Dm, origin="lower", extent=ext, vmin=-8, vmax=8, cmap="RdBu_r"); ax[2].set_title("model - BAG (m); rood = model hoger"); plt.colorbar(im, ax=ax[2])
    for a in ax: a.set_aspect("equal")
    plt.tight_layout(); plt.savefig(os.path.join(HERE, "shots", "bag_verschil.png"), dpi=70)
