"""Onafhankelijke overlapcontrole: bemonstert elk paneel (raster 0.4 mm, 3 lagen in de dikte)
en telt punten die strikt binnen een ander paneel liggen (marge 0.05 mm)."""
import json, sys, itertools
import numpy as np
import shapely
from shapely.geometry import Polygon

T = 3.0; EPS = 0.05; STEP = 0.4
import os
P = json.load(open("panels.json"))
if os.path.exists("maaswerk.json") and "--zonder-maaswerk" not in sys.argv:
    P += json.load(open("maaswerk.json"))      # inzetstukjes (dikte 1 mm) meecontroleren
for p in P:
    p["t"] = p.get("t", T)
    p["O"] = np.array(p["O"]); p["u"] = np.array(p["u"]); p["v"] = np.array(p["v"]); p["n"] = np.cross(p["u"], p["v"])
    ring = p["outline"]
    p["poly"] = Polygon(ring[0], ring[1:]).buffer(0)
    p["inner"] = p["poly"].buffer(-EPS)
    # wereld-bbox
    pts = np.array([p["O"] + a * p["u"] + b * p["v"] + c * p["n"] for a, b in ring[0] for c in (0, p["t"])])
    p["bb"] = (pts.min(0), pts.max(0))

def inside(q, X):
    d = X - q["O"]; s = d @ q["u"]; w = d @ q["v"]; c = d @ q["n"]
    ok = (c > EPS) & (c < q["t"] - EPS)
    if ok.any():
        idx = np.where(ok)[0]
        ok[idx] = shapely.contains_xy(q["inner"], s[idx], w[idx])
    return ok

res = []
for a, b in itertools.combinations(P, 2):
    lo = np.maximum(a["bb"][0], b["bb"][0]); hi = np.minimum(a["bb"][1], b["bb"][1])
    if (hi - lo < 0).any(): continue
    # bemonster a binnen zijn eigen polygoon, beperkt tot het bbox-overlapgebied
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    d = corners - a["O"]; ss = d @ a["u"]; ww = d @ a["v"]
    s0, s1 = max(ss.min(), a["poly"].bounds[0]), min(ss.max(), a["poly"].bounds[2])
    w0, w1 = max(ww.min(), a["poly"].bounds[1]), min(ww.max(), a["poly"].bounds[3])
    if s1 <= s0 or w1 <= w0: continue
    S, W = np.meshgrid(np.arange(s0 + STEP / 2, s1, STEP), np.arange(w0 + STEP / 2, w1, STEP))
    S = S.ravel(); W = W.ravel()
    m = shapely.contains_xy(a["inner"], S, W); S = S[m]; W = W[m]
    if len(S) == 0: continue
    hits = 0; where = []
    for c in (0.1 * a["t"], 0.5 * a["t"], 0.9 * a["t"]):
        X = a["O"] + np.outer(S, a["u"]) + np.outer(W, a["v"]) + c * a["n"]
        h = inside(b, X); hits += h.sum()
        if h.any(): where.append(X[h].mean(0))
    if hits:
        vol = hits * STEP * STEP * a["t"] / 3
        res.append((vol, a["code"] + " " + a["name"], b["code"] + " " + b["name"], np.mean(where, 0).round(1)))
res.sort(key=lambda r: -r[0])
print(f"overlappende paren: {len(res)}")
for r in res: print("  ~%8.2f mm3  %s <-> %s  bij %s" % r)

# ---- dunne stukjes (< 1.2 mm) en gesplitste onderdelen
Wmin = 1.2; thin_n = 0
for p in P:
    if p.get("group") == "maaswerk": continue    # maaswerk heeft bewust stijlen van 0.8 mm
    g = p["poly"]
    op = g.buffer(-Wmin / 2, join_style=2).buffer(Wmin / 2, join_style=2)
    thin = g.difference(op).buffer(-0.05)
    for t in ([thin] if thin.geom_type == "Polygon" else list(thin.geoms)):
        if t.area > 0.3:
            thin_n += 1; print("  dun stukje:", p["code"], p["name"], round(t.area, 2), [round(c, 1) for c in t.centroid.coords[0]])
print(f"dunne stukjes: {thin_n}")
import re
print("gesplitste onderdelen:", [p["name"] for p in P if re.search(r" [a-z]$", p["name"]) and not p["name"].startswith(("dak", "spits"))])
print("maaswerk uit meerdere stukken:", [p["code"] for p in P if p.get("group") == "maaswerk" and p["poly"].geom_type != "Polygon"])
