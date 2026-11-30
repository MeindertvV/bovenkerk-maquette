"""Detailmodel (OBJ) -> raster van noppen x plaathoogtes, met per cel het materiaal.

Werkwijze: per materiaal worden alle driehoeken op verticale 'staafjes' (subkolommen) gerasterd.
Langs elk staafje tellen we in/uit-gangen (winding: onderkant naar beneden = in, bovenkant = uit),
zodat elk gesloten lichaam als vol volume telt, ook als lichamen elkaar overlappen.
Per cel volgt de bedekkingsgraad per materiaal; het materiaal met de hoogste (gewogen) bedekking wint.
"""
import os, re, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
STUD = 0.008; PLATE = 0.0032    # m

def load_obj(fn):
    """-> dict naam -> driehoeken (N,3,3) in meters (OBJ is in mm op 1:100)"""
    V = []; cur = None; faces = {}
    with open(fn) as f:
        for line in f:
            if line.startswith("v "):
                V.append(line.split()[1:4])
            elif line.startswith("o "):
                cur = line[2:].strip(); faces.setdefault(cur, [])
            elif line.startswith("f "):
                faces[cur].append([int(t.split("/")[0]) - 1 for t in line.split()[1:]])
    V = np.array(V, float) / 10.0
    out = {}
    for name, fs in faces.items():
        tris = []
        for f in fs:
            for k in range(1, len(f) - 1): tris.append((f[0], f[k], f[k + 1]))
        if tris: out[name] = V[np.array(tris)]
    return out

def material_of(name, mats):
    base = re.sub(r" \(\d+\)$", "", name)
    if base in mats: return mats[base]
    for k in sorted(mats, key=len, reverse=True):     # langste voorvoegsel
        if base.startswith(k): return mats[k]
    return None

def _raster(tris, x0, y0, p, nsx, nsy, chunk=200000):
    """per driehoek de subkolommen (i,j) binnen de projectie -> (kolomindex, z, teken)"""
    nrm_z = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])[:, 2]
    keep = np.abs(nrm_z) > 1e-12
    tris = tris[keep]; sgn = np.where(nrm_z[keep] < 0, 1, -1)   # normaal omlaag = binnengaan
    mn = tris[:, :, :2].min(1); mx = tris[:, :, :2].max(1)
    i0 = np.clip(np.ceil((mn[:, 0] - x0) / p - 0.5).astype(int), 0, nsx); i1 = np.clip(np.floor((mx[:, 0] - x0) / p - 0.5).astype(int) + 1, 0, nsx)
    j0 = np.clip(np.ceil((mn[:, 1] - y0) / p - 0.5).astype(int), 0, nsy); j1 = np.clip(np.floor((mx[:, 1] - y0) / p - 0.5).astype(int) + 1, 0, nsy)
    ni = np.maximum(i1 - i0, 0); nj = np.maximum(j1 - j0, 0); cnt = ni * nj
    cols, zs, ss = [], [], []
    order = np.nonzero(cnt)[0]
    start = 0
    while start < len(order):
        # blokken met een begrensd aantal kandidaat-kolommen
        cs = np.cumsum(cnt[order[start:]])
        end = start + max(1, int(np.searchsorted(cs, chunk)))
        idx = order[start:end]; start = end
        c = cnt[idx]; T = np.repeat(idx, c)
        off = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c)
        ii = i0[T] + off // nj[T]; jj = j0[T] + off % nj[T]
        X = x0 + (ii + 0.5) * p + 1.3e-6; Y = y0 + (jj + 0.5) * p + 0.7e-6
        a = tris[T, 0]; b = tris[T, 1]; cc = tris[T, 2]
        d = (b[:, 1] - cc[:, 1]) * (a[:, 0] - cc[:, 0]) + (cc[:, 0] - b[:, 0]) * (a[:, 1] - cc[:, 1])
        l1 = ((b[:, 1] - cc[:, 1]) * (X - cc[:, 0]) + (cc[:, 0] - b[:, 0]) * (Y - cc[:, 1])) / d
        l2 = ((cc[:, 1] - a[:, 1]) * (X - cc[:, 0]) + (a[:, 0] - cc[:, 0]) * (Y - cc[:, 1])) / d
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        Z = l1 * a[:, 2] + l2 * b[:, 2] + l3 * cc[:, 2]
        cols.append((ii * nsy + jj)[m]); zs.append(Z[m]); ss.append(sgn[T][m])
    if not cols: return np.zeros(0, int), np.zeros(0), np.zeros(0, int)
    return np.concatenate(cols), np.concatenate(zs), np.concatenate(ss)

def _intervals(col, z, s):
    """gevulde z-intervallen per subkolom uit de in/uit-gangen"""
    o = np.lexsort((-s, z, col)); col, z, s = col[o], z[o], s[o]
    cs = np.cumsum(s)
    first = np.r_[True, col[1:] != col[:-1]]
    base = np.maximum.accumulate(np.where(first, np.arange(len(cs)), 0))     # eerste element van de kolom
    w = cs - (cs[base] - s[base])
    prev = np.r_[0, w[:-1]]; prev[first] = 0
    st = np.nonzero((w > 0) & (prev <= 0))[0]
    en = np.nonzero((w <= 0) & (prev > 0))[0]
    if len(st) == 0 or len(en) == 0: return col[:0], z[:0], z[:0]
    k = np.searchsorted(en, st); okk = k < len(en)
    st = st[okk]; en2 = en[k[okk]]
    ok = col[st] == col[en2]
    return col[st][ok], z[st][ok], z[en2][ok]

def voxelize(bodies, mats, scale, bounds, ss=3, skip=("terrein",), weights=None, keep_per=("glas", "maaswerk", "deur", "wijzerplaat", "lood", "goud", "ijzer")):
    """bodies: naam->tris (m, werkelijk). scale: 1:scale. bounds: (x0,y0,x1,y1,z1) in m.
    -> dict met cov (totale bedekking 0..1 per cel), mat (materiaalindex), materialen, rasterinfo"""
    p = STUD * scale; pz = PLATE * scale
    x0, y0, x1, y1, z1 = bounds
    nx = int(np.ceil((x1 - x0) / p)); ny = int(np.ceil((y1 - y0) / p)); nz = int(np.ceil(z1 / pz))
    ps = p / ss; nsx, nsy = nx * ss, ny * ss
    names = sorted(set(m for m in (material_of(n, mats) for n in bodies) if m))
    weights = weights or {}
    total = np.zeros((nx, ny, nz), np.float32); best = np.zeros((nx, ny, nz), np.float32); bm = np.full((nx, ny, nz), -1, np.int16)
    per = {}
    for mi, mname in enumerate(names):
        T = [t for n, t in bodies.items() if material_of(n, mats) == mname and not any(n.startswith(s) for s in skip)]
        if not T: continue
        tris = np.concatenate(T)
        col, z, s = _raster(tris, x0, y0, ps, nsx, nsy)
        if len(col) == 0: continue
        c, za, zb = _intervals(col, z, s)
        za = np.clip(za, 0, nz * pz); zb = np.clip(zb, 0, nz * pz)
        keep = zb > za; c, za, zb = c[keep], za[keep], zb[keep]
        k0 = np.floor(za / pz).astype(int); k1 = np.minimum(np.ceil(zb / pz).astype(int), nz)
        n = np.maximum(k1 - k0, 0)
        R = np.repeat(np.arange(len(c)), n); kk = k0[R] + (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n))
        lo = np.maximum(za[R], kk * pz); hi = np.minimum(zb[R], (kk + 1) * pz)
        frac = np.clip((hi - lo) / pz, 0, 1) / (ss * ss)
        ix = (c[R] // nsy) // ss; iy = (c[R] % nsy) // ss
        cov = np.zeros((nx, ny, nz), np.float32)
        np.add.at(cov, (ix, iy, kk), frac.astype(np.float32))
        cov = np.minimum(cov, 1.0)
        total += cov
        wcov = cov * weights.get(mname, 1.0)
        upd = wcov > best; best[upd] = wcov[upd]; bm[upd] = mi
        if mname in keep_per: per[mname] = cov
    return dict(cov=np.minimum(total, 1.0), mat=bm, best=best, materialen=names, per=per,
                pitch=p, pitch_z=pz, origin=(x0, y0), shape=(nx, ny, nz), scale=scale)

def load_model():
    bodies = load_obj(os.path.join(ROOT, "detail", "bovenkerk_detail.obj"))
    mats = json.load(open(os.path.join(ROOT, "detail", "materialen.json")))["bodies"]
    return bodies, mats

if __name__ == "__main__":
    import time
    t = time.time(); B, M = load_model(); print(len(B), "lichamen", round(time.time() - t, 1), "s")
    miss = [n for n in B if material_of(n, M) is None]; print("zonder materiaal:", miss[:10])
    t = time.time()
    V = voxelize(B, M, 400, (-2.0, -26.0, 84.0, 26.0, 73.0))
    occ = V["cov"] > 0.4
    print("midi", V["shape"], "gevuld", int(occ.sum()), round(time.time() - t, 1), "s")
