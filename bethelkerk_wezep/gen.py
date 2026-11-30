"""Bethelkerk Wezep (Azaleastraat 4) - lasergesneden bouwpakket, schaal 1:100, 3 mm plaat.

Bouwt alle panelen als 2D-contouren met lipjes, plaatst ze in 3D, rekent sleuven uit waar lipjes van
andere panelen doorheen steken en schrijft: een SolidCraft-script (assemblage), panels.json (voor
controles, plaatindeling en handleiding), verbindingen.json en subassemblages.json.
Maten in mm (maquette). Bronnen: 3D BAG (pand 0269100000011961), AHN4 DSM 0,5 m, foto's.

Lokaal assenstelsel: x langs de lange as van de kerkzaal naar het zuidoosten, y naar het noordoosten
(Azaleastraat), z omhoog; 0 = noordwestelijke hoek van de kerkzaal aan de zuidwestkant, bovenkant grondplaat.
"""
import json, math, os, re
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity

OUT = os.path.dirname(os.path.abspath(__file__))
T = 3.0           # plaatdikte
S = 10.0          # 1 m werkelijk = 10 mm (1:100)
m = lambda v: v * S
EZ = np.array([0, 0, 1.0])

# ---------------------------------------------------------------- hoofdmaten (uit 3D BAG + AHN4, zie bron/)
XH, YH = m(19.8), m(11.2)                       # kerkzaal (buitenwerks)
FP = [(0, 0), (25.2, 0), (25.2, 20.7), (17.0, 20.7), (17.0, 19.2), (5.8, 19.2), (5.8, 16.8), (2.8, 16.8), (2.8, 11.2), (0, 11.2)]
FP = [(m(x), m(y)) for x, y in FP]              # buitenomtrek van het hele gebouw
Z_A = m(3.2) - T                                # bovenkant muren aanbouw (daarop de dakplaat)
Z_E = m(3.2)                                    # goot van het mansardedak
Z_TOP = m(5.85)                                 # bovenkant platte dak kerkzaal
Z_TU = Z_TOP - T                                # onderkant dekplaat
ALPHA = math.radians(67.5)                      # helling mansard (AHN: ~1,1 m horizontaal voor 2,65 m hoogte)
Z_SC = Z_TU - T * math.cos(ALPHA)               # waar de schuine dakvlakken (onderkant) ophouden
DORMERS = [m(x) for x in (4.7, 6.9, 9.1, 11.3, 13.5)]   # middens dakkapellen (AHN-pieken langs de NO-dakrand)
DBW, DTW = m(0.75), m(0.25)                     # halve breedte dakkapel onder en boven
BETA = math.atan((Z_TU - Z_E) / (DBW - DTW))    # helling wangen dakkapel
Z_SCD = Z_TU - T * math.cos(BETA)
RIB_X = [m(3.0), m(16.0)]                       # dwarsspanten kerkzaal (buiten de dakkapellen: daar staan de wangen te dicht op elkaar)

WALL = "#b0806a"; WALL2 = "#c9a46e"; ROOF = "#55504c"; FASCIA = "#e6dcc4"; BASECOL = "#e3cfa6"; DORMER = "#ddd6c4"

# ---------------------------------------------------------------- geometrie
def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)

BIG = 5000.0
BIGBOX = box(-BIG, -BIG, BIG, BIG)
def halfplane(a, b, d):
    """polygon {a*s + b*w + d <= 0} (afgekapt op +-BIG)."""
    nn = math.hypot(a, b)
    if nn < 1e-12:
        return box(-BIG, -BIG, BIG, BIG) if d <= 0 else Polygon()
    a, b, d = a / nn, b / nn, d / nn
    p0 = np.array([-a * d, -b * d]); dl = np.array([-b, a]); nv = np.array([a, b])
    pts = [p0 + BIG * dl, p0 - BIG * dl, p0 - BIG * dl - BIG * nv, p0 + BIG * dl - BIG * nv]
    return Polygon(pts)

class Plane:
    """Dakvlak (onderkant) door een gootlijn e1 op hoogte z, helling ang, 'inward' = horizontale richting de helling op."""
    cut_only = False
    def __init__(self, e1, inward, ang, name=""):
        self.e1 = np.array(e1, float); self.h = unit([inward[0], inward[1], 0]); self.ang = ang
        self.N = -self.h * math.sin(ang) + EZ * math.cos(ang)
        self.name = name
    def z(self, x, y):
        return self.e1[2] + ((x - self.e1[0]) * self.h[0] + (y - self.e1[1]) * self.h[1]) * math.tan(self.ang)
    def lin(self):
        k = math.tan(self.ang)
        return (self.e1[2] - (self.e1[0] * self.h[0] + self.e1[1] * self.h[1]) * k, self.h[0] * k, self.h[1] * k)
    def f(self, X):
        return float(np.dot(self.N, np.asarray(X) - self.e1))

class HPlane(Plane):
    def __init__(self, z, name="", cut_only=False):
        self.e1 = np.array([0, 0, z], float); self.N = EZ.copy(); self.h = np.array([1.0, 0, 0]); self.ang = 0.0
        self.name = name; self.cut_only = cut_only

def plan_le(P, Q):
    c0p, cxp, cyp = P.lin(); c0q, cxq, cyq = Q.lin()
    return halfplane(cxp - cxq, cyp - cyq, c0p - c0q)

class Panel:
    def __init__(self, name, O, u, v, geom, group, color):
        self.name = name; self.O = np.array(O, float); self.u = unit(u); self.v = unit(v)
        self.n = np.cross(self.u, self.v); self.geom = geom; self.group = group; self.color = color
        self.tabs = []; self.gravure = []; self.grav_c = 0.0; self.windows = []; self.slots_from = []
    def loc(self, X):
        d = np.asarray(X, float) - self.O
        return np.array([d @ self.u, d @ self.v, d @ self.n])
    def world(self, s, w, c=0.0):
        return self.O + s * self.u + w * self.v + c * self.n
    def below(self, plane, c):
        N = plane.N
        return halfplane(N @ self.u, N @ self.v, c * (N @ self.n) + N @ (self.O - plane.e1))
    def clip_below(self, planes):
        g = self.geom
        for p in planes:
            g = g.intersection(self.below(p, 0.0)).intersection(self.below(p, T))
        self.geom = g.buffer(0).simplify(1e-5)

panels = []
def add(p):
    panels.append(p); return p

def wall(name, a, b, inward, group="muur", color=WALL):
    """verticaal paneel; buitenvlak op lijn a-b (plan), dikte naar 'inward'."""
    n_in = unit([inward[0], inward[1], 0])
    u = np.cross(EZ, n_in)
    O = np.array([a[0], a[1], 0.0])
    p = Panel(name, O, u, EZ, Polygon(), group, color)
    sa = 0.0; sb = float((np.array([b[0], b[1], 0.0]) - O) @ p.u)
    p.s0, p.s1 = min(sa, sb), max(sa, sb)
    return p

def rect(s0, s1, w0, w1):
    return box(min(s0, s1), min(w0, w1), max(s0, s1), max(w0, w1))

def sw(p, X, Y, z=0.0):
    """lokale (s, w) van een wereldpunt"""
    l = p.loc((X, Y, z)); return l[0], l[1]

# ---------------------------------------------------------------- lipjes
def tab_rects(L, n, tl):
    return [((i + 0.5) * L / n - tl / 2, (i + 0.5) * L / n + tl / 2) for i in range(n)]

def add_edge_tabs(p, P, Q, n=None, tl=None, depth=T, fingers=False):
    """lipjes op lokale rand P->Q, naar buiten van de polygoon"""
    P = np.array(P, float); Q = np.array(Q, float); d = Q - P; L = np.linalg.norm(d)
    if L < 4: return
    e = d / L; o = np.array([e[1], -e[0]])
    mid = (P + Q) / 2
    if p.geom.contains(Point(*(mid + 0.3 * o))) or not p.geom.buffer(1e-6).contains(Point(*(mid - 0.3 * o))):
        o = -o
    if fingers:
        n = n or max(2, int(L // 22)); seg = L / (2 * n + 1)
        spans = [((2 * i + 1) * seg, (2 * i + 2) * seg) for i in range(n)]
    else:
        n = n or max(1, min(4, int(L // 24)))
        tl = tl or min(9.0, L / (2.2 * n))
        spans = tab_rects(L, n, tl)
    for a0, a1 in spans:
        pts = [P + e * a0 - o * 0.05, P + e * a1 - o * 0.05, P + e * a1 + o * depth, P + e * a0 + o * depth]
        p.tabs.append(Polygon(pts))

def auto_top_tabs(p, planes, nforce=None):
    """lipjes op randen die precies op een dak-/plaatvlak liggen (paneel staat ~loodrecht op dat vlak)"""
    g = p.geom
    rings = [g.exterior] if isinstance(g, Polygon) else [gg.exterior for gg in g.geoms]
    for ring in rings:
        cs = list(ring.coords)
        for A, B in zip(cs[:-1], cs[1:]):
            for pl in planes:
                if abs(p.n @ pl.N) > 0.25: continue
                on = any(abs(pl.f(p.world(*A, c))) < 1e-5 and abs(pl.f(p.world(*B, c))) < 1e-5 for c in (0.0, T))
                if not on: continue
                L = math.dist(A, B)
                if L < 7: continue
                e = (np.array(B) - np.array(A)) / L; o = np.array([e[1], -e[0]])
                W = o[0] * p.u + o[1] * p.v
                if W @ pl.N < 0: o = -o; W = -W
                depth = min(3 * T, T / max(0.3, abs(W @ pl.N)))
                n = nforce or max(1, min(4, int(L // 26)))
                if n == 1 and abs(A[1] - B[1]) > 0.2 * L:
                    lo_, hi_ = (A, B) if A[1] < B[1] else (B, A)
                    tl_ = min(7.0, 0.4 * L); cpos = 0.55 * L
                    e2 = (np.array(hi_) - np.array(lo_)) / L
                    P0 = np.array(lo_) + e2 * (cpos - tl_ / 2); P1 = np.array(lo_) + e2 * (cpos + tl_ / 2)
                    add_edge_tabs(p, tuple(P0), tuple(P1), n=1, tl=tl_ * 0.999, depth=depth)
                else:
                    add_edge_tabs(p, A, B, n=n, depth=depth)
                break

def bottom_tabs_now(p):
    """onderlipjes op de onderrand (w = 0), niet onder openingen"""
    g = p.geom; rings = [g.exterior] if isinstance(g, Polygon) else [gg.exterior for gg in g.geoms]
    for ring in rings:
        cs = list(ring.coords)
        for A, B in zip(cs[:-1], cs[1:]):
            if abs(A[1]) < 1e-6 and abs(B[1]) < 1e-6 and math.dist(A, B) > 8:
                n0 = len(p.tabs); add_edge_tabs(p, A, B)
                new = p.tabs[n0:]; del p.tabs[n0:]
                for tb in new:
                    if not any(tb.buffer(1.0).intersects(wd) for wd in p.windows): p.tabs.append(tb)

def side_tabs(p, s, z0, z1, n=1, depth=T):
    """lipje(s) op de zijrand s (lokaal) tussen hoogte z0 en z1"""
    L = z1 - z0
    add_edge_tabs(p, (s, z0), (s, z1), n=n, tl=min(7, L / 2.5), depth=depth)

def raam(p, X0, Y0, X1, Y1, z0, z1):
    """rechthoekige opening; wereld-hoekpunten (X0,Y0)-(X1,Y1) in het muurvlak, hoogte z0..z1"""
    s0, _ = sw(p, X0, Y0); s1, _ = sw(p, X1, Y1)
    r = rect(s0, s1, z0, z1); p.windows.append(r); return r

def gravure_rect(p, X0, Y0, X1, Y1, z0, z1):
    s0, _ = sw(p, X0, Y0); s1, _ = sw(p, X1, Y1)
    p.gravure.append(rect(s0, s1, z0, z1))

# ================================================================ DAKSYSTEMEN kerkzaal
P_NW = Plane((0, 0, Z_E), (1, 0), ALPHA, "NW")
P_SE = Plane((XH, 0, Z_E), (-1, 0), ALPHA, "ZO")
P_SW = Plane((0, 0, Z_E), (0, 1), ALPHA, "ZW")
P_NE = Plane((0, YH, Z_E), (0, -1), ALPHA, "NO")
HP_SC = HPlane(Z_SC, "plat (snijvlak)", cut_only=True)
HP_TU = HPlane(Z_TU, "dekplaat")
SYS_H = dict(planes=[P_NW, P_SE, P_SW, P_NE, HP_SC], foot=box(0, 0, XH, YH))
SLOPES = [P_NW, P_SE, P_SW, P_NE]

SYS_D = []
for kant, y0_, y1_ in (("NO", YH - 60, YH), ("ZW", 0, 60)):
    for i, xc in enumerate(DORMERS, 1):
        cl = Plane((xc - DBW, 0, Z_E), (1, 0), BETA, f"dakkapel {kant} {i} wang W")
        cr = Plane((xc + DBW, 0, Z_E), (-1, 0), BETA, f"dakkapel {kant} {i} wang O")
        SYS_D.append(dict(planes=[cl, cr, HPlane(Z_SCD, cut_only=True)], foot=box(xc - DBW, y0_, xc + DBW, y1_), xc=xc, i=i, kant=kant))

def roof_panels(sysA, label, color, others=(), cond2_on=False):
    """dakpanelen van een systeem: per vlak het gebied waar dat vlak het laagst is; met 'others' alleen waar het
    hoger ligt dan elk ander systeem (of buiten diens plattegrond + T). De kilgootregel van de Bovenkerk (verschuiving
    -T*N_xy) is bij deze steile vlakken (67-78 graden) veel te streng; overlap wordt daarom achteraf exact
    weggesneden met trim_overlap()."""
    out = []
    for P in sysA["planes"]:
        if P.cut_only: continue
        cond = sysA.get("clip", BIGBOX)
        for Q in sysA["planes"]:
            if Q is not P: cond = cond.intersection(plan_le(P, Q))
        for other in others:
            higher = unary_union([plan_le(Q, P) for Q in other["planes"]])
            cond = cond.intersection(higher.union(BIGBOX.difference(other["foot"].buffer(T, join_style=2))))
        cell = sysA["foot"].intersection(cond)
        if cond2_on: cell = cell.intersection(affinity.translate(cond, -T * P.N[0], -T * P.N[1]))
        cell = cell.buffer(0)
        if cell.area < 1: continue
        d = unit(P.h * math.cos(P.ang) + EZ * math.sin(P.ang))
        u = unit(np.cross(d, P.N))
        geoms = [cell] if isinstance(cell, Polygon) else [g for g in cell.geoms if g.area >= 1]
        for gi, g in enumerate(geoms):
            pan = Panel("", P.e1, u, d, Polygon(), "dak", color)
            def tl(c):
                X = np.array([c[0], c[1], P.z(c[0], c[1])]); l = pan.loc(X); return (l[0], l[1])
            pan.geom = Polygon([tl(c) for c in g.exterior.coords]).buffer(0).simplify(1e-5)
            pan.plane = P; pan.name = f"{label} {P.name}" + (f" strook {gi+1}" if len(geoms) > 1 else "")
            out.append(add(pan))
    return out

# mansard: vier schuine vlakken; de lange vlakken krijgen uitsparingen voor de dakkapellen (aan beide kanten)
MANSARD = roof_panels(SYS_H, "mansard", ROOF, others=[dict(planes=s["planes"], foot=s["foot"]) for s in SYS_D])
# wangen van de dakkapellen (alleen waar ze boven het lange dakvlak uitkomen)
WANGEN = {"NO": [], "ZW": []}
for s in SYS_D:
    pm = P_NE if s["kant"] == "NO" else P_SW
    WANGEN[s["kant"]] += roof_panels(s, "", DORMER, others=[dict(planes=[pm], foot=SYS_H["foot"].buffer(50))])
import shapely as _shp
def clip_slab_hull(P):
    """convexe romp van (punten-wolk ∩ plaat 0<=c<=T), geprojecteerd op het plaatvlak"""
    from itertools import combinations
    from shapely.geometry import MultiPoint
    hullpts = [p for p in P if -1e-6 <= p[2] <= T + 1e-6]
    for i, j in combinations(range(len(P)), 2):
        a, b = P[i], P[j]
        for cz in (0.0, T):
            if (a[2] - cz) * (b[2] - cz) < 0:
                tt = (cz - a[2]) / (b[2] - a[2]); hullpts.append(a + (b - a) * tt)
    if len(hullpts) < 3: return None
    cs = [p[2] for p in hullpts]
    if max(cs) - min(cs) < 0.05: return None
    h = MultiPoint([(p[0], p[1]) for p in hullpts]).convex_hull
    return h if h.area > 1e-3 else None

def trim_overlap(A, B, mg=0.05):
    """snijd uit paneel A weg wat (over de hele dikte) in het volume van paneel B zou zitten"""
    tris = _shp.constrained_delaunay_triangles(B.geom)
    hulls = []
    for tri in getattr(tris, "geoms", [tris]):
        pts = [A.loc(B.world(s, w, c)) for (s, w) in list(tri.exterior.coords)[:-1] for c in (0.0, T)]
        P = np.array(pts)
        if P[:, 2].max() < mg or P[:, 2].min() > T - mg: continue
        # alleen echte doordringing: punten iets naar binnen schuiven in de dikte van A
        h = clip_slab_hull(P)
        if h is not None and h.intersects(A.geom): hulls.append(h)
    if hulls:
        A.geom = A.geom.difference(unary_union(hulls).buffer(mg, join_style=2)).buffer(0).simplify(1e-5)
        if isinstance(A.geom, MultiPolygon):
            A.geom = max(A.geom.geoms, key=lambda g: g.area)

NE = [p for p in MANSARD if p.plane is P_NE]
SW_ = [p for p in MANSARD if p.plane is P_SW]
LANG = NE + SW_
for p in MANSARD:
    if p.plane in (P_NW, P_SE):
        for q in LANG: trim_overlap(p, q)          # de lange dakvlakken lopen door over de hoeken
for strips, kant in ((NE, "NO"), (SW_, "ZW")):
    for q in strips:
        for c_ in WANGEN[kant]: trim_overlap(q, c_)   # de wangen blijven heel; het lange dakvlak wijkt in de kilgoot
def opening(p, r=0.65):
    """dunne puntjes (< 2r) weghalen"""
    g = p.geom.buffer(-r, join_style=2).buffer(r, join_style=2).intersection(p.geom)
    p.geom = (max(g.geoms, key=lambda x: x.area) if isinstance(g, MultiPolygon) else g).simplify(1e-5)
# lipjes aan de bovenrand van de schuine dakvlakken, schuin omhoog de dekplaat in
LV = (Z_SC - Z_E) / math.sin(ALPHA)
for p in MANSARD:
    g = p.geom
    cs = list(g.exterior.coords)
    for A_, B_ in zip(cs[:-1], cs[1:]):
        if abs(A_[1] - LV) < 1e-4 and abs(B_[1] - LV) < 1e-4 and math.dist(A_, B_) > 6:
            L_ = math.dist(A_, B_)
            add_edge_tabs(p, A_, B_, n=max(1, min(3, int(L_ // 30))), tl=min(8.0, L_ / 2.2), depth=3.0)
# dakpannen-banen als lijngravure op de buitenkant (c = T)
for p in MANSARD:
    L = (Z_SC - Z_E) / math.sin(ALPHA)
    for k in range(1, 6):
        w = L * k / 6.0
        band = p.geom.intersection(rect(-BIG, BIG, w - 0.08, w + 0.08))
        if isinstance(band, Polygon) and band.area > 0.5:
            p.gravure.append(band)
        elif isinstance(band, MultiPolygon):
            p.gravure += [g for g in band.geoms if g.area > 0.5]
    p.grav_c = T

# dekplaat (plat dak) met tongen over de dakkapellen
d_top = (Z_SC - Z_E) / math.tan(ALPHA) - T * math.sin(ALPHA)
xt = DBW - (Z_SCD - Z_E) / math.tan(BETA) + T * math.sin(BETA)
top_geom = unary_union([box(d_top, d_top, XH - d_top, YH - d_top)] +
                       [box(xc - xt, YH - d_top - 1, xc + xt, YH) for xc in DORMERS] +
                       [box(xc - xt, 0, xc + xt, d_top + 1) for xc in DORMERS])
top_plate = add(Panel("dekplaat", (0, 0, Z_TU), (1, 0, 0), (0, 1, 0), top_geom, "kap", ROOF))
HP_A = HPlane(Z_A, "dak aanbouw")

# ================================================================ GRONDPLAAT
base = add(Panel("grondplaat", (0, 0, -T), (1, 0, 0), (0, 1, 0), box(-8, -8, m(25.2) + 8, m(20.7) + 8), "grond", BASECOL))

# ================================================================ KERKZAAL (doos met vingerverbindingen)
W1 = wall("zaal zuidwestmuur", (0, 0), (XH, 0), (0, 1), group="zaal")
W1.geom = rect(W1.s0, W1.s1, 0, Z_E)
W3 = wall("zaal noordoostmuur", (0, YH), (XH, YH), (0, -1), group="zaal")
W3.geom = rect(W3.s0, W3.s1, 0, Z_E)
W2 = wall("zaal noordwestmuur", (0, 0), (0, YH), (1, 0), group="zaal")
W2.geom = rect(W2.s0 + T, W2.s1 - T, 0, Z_E)
for y0_ in (7.0, 19.0):
    raam(W2, 0, y0_, 0, y0_ + 4.0, 2.0, 28.0)
W4 = wall("zaal zuidoostmuur", (XH, 0), (XH, YH), (-1, 0), group="zaal")
W4.geom = rect(W4.s0 + T, W4.s1 - T, 0, Z_E)
raam(W4, XH, 10.0, XH, 19.0, 0.0, 21.0)
for p in (W2, W4):
    add_edge_tabs(p, (p.s0 + T, 0), (p.s0 + T, Z_E), fingers=True)
    add_edge_tabs(p, (p.s1 - T, 0), (p.s1 - T, Z_E), fingers=True)
for p in (W1, W2, W3, W4): add(p)

# ================================================================ KAP (afneembaar: dekplaat, dakvlakken, dakkapellen, kapspanten)
# voorkanten van de dakkapellen: in het vlak van de gevel, staan op de muur, horen bij de kap
GEVELS = {"NO": [], "ZW": []}
for s in SYS_D:
    xc, kant = s["xc"], s["kant"]
    if kant == "NO": G = wall(f"dakkapel NO {s['i']} voorkant", (0, YH), (XH, YH), (0, -1), group="kap", color=DORMER)
    else:            G = wall(f"dakkapel ZW {s['i']} voorkant", (0, 0), (XH, 0), (0, 1), group="kap", color=DORMER)
    yy = YH if kant == "NO" else 0
    a_, _ = sw(G, xc - DBW, yy); b_, _ = sw(G, xc + DBW, yy); c_, _ = sw(G, xc, yy)
    G.geom = rect(a_, b_, Z_E, 400); G.clip_below(s["planes"][:2] + [HP_TU])
    zb, zt = Z_E + 2.5, Z_TU - 4.0
    inset = 2.2 / math.sin(BETA)
    hw = lambda z: DBW - (z - Z_E) / math.tan(BETA) - inset
    G.windows.append(Polygon([(c_ - hw(zb), zb), (c_ + hw(zb), zb), (c_ + max(0.6, hw(zt)), zt), (c_ - max(0.6, hw(zt)), zt)]))
    auto_top_tabs(G, s["planes"][:2])                             # lipje in elke wang
    G.tabs.append(rect(c_ - 1.5, c_ + 1.5, Z_TU - 0.05, Z_TU + T))   # pen in de tong van de dekplaat
    GEVELS[kant].append(add(G))
for strips, kant in ((NE, "NO"), (SW_, "ZW")):
    for q in strips:
        for G in GEVELS[kant]: trim_overlap(q, G)
        opening(q)
        gr = [g.intersection(q.geom) for g in q.gravure]            # dakbanen binnen het bijgesneden vlak houden
        q.gravure = [x for g in gr for x in (g.geoms if hasattr(g, "geoms") else [g]) if isinstance(x, Polygon) and x.area > 0.5]

# kapspanten: hangen aan de dekplaat en dragen de dakvlakken. Ze komen niet tot de vloer, zodat het interieur vrij is.
# De kap ligt met de schuine dakvlakken op de muren; de kapspanten steken binnen de muren omlaag en houden hem op zijn plek.
RIB_PL = SLOPES + [HP_TU]
Z_KAPSPANT = Z_E - 6.0          # 6 mm binnen de muren: zo ligt de kap vast en kan hij alleen omhoog
def cross_rib(name, x, y0, y1, planes, zmax=400, color=WALL2, group="spant", zmin=0.0):
    p = Panel(name, (x + T, y1, 0), (0, -1, 0), (0, 0, 1), Polygon(), group, color)   # n = -x: dikte x..x+T
    p.geom = rect(0, y1 - y0, zmin, zmax); p.clip_below(planes)
    return p
for i, x in enumerate(RIB_X, 1):
    p = cross_rib(f"kapspant {i}", x - T / 2, T, YH - T, RIB_PL, group="kap", zmin=Z_KAPSPANT)
    auto_top_tabs(p, RIB_PL); add(p)
yc = YH / 2
for nm, x0, x1 in (("kapspant noordwest", T, RIB_X[0] - T / 2), ("kapspant zuidoost", RIB_X[1] + T / 2, XH - T)):
    p = Panel(nm, (x0, yc + T / 2, 0), (1, 0, 0), (0, 0, 1), Polygon(), "kap", WALL2)   # n = -y
    p.geom = rect(0, x1 - x0, Z_KAPSPANT, 400); p.clip_below(RIB_PL)
    auto_top_tabs(p, RIB_PL); add(p)
for p in MANSARD + WANGEN["NO"] + WANGEN["ZW"]: p.group = "kap"

# ================================================================ AANBOUW (lage L-vormige vleugel, plat dak)
def F(i): return FP[i]
A = {}
def awall(nm, a, b, inward, at_a=0.0, at_b=0.0):
    """muur aanbouw van hoekpunt a naar b. at_a/at_b: +T = tussenstuk bij een vingerhoek (korter, met vingers),
    -T = verlengd (binnenhoek), 0 = vol."""
    p = wall(nm, a, b, inward, group="aanbouw")
    sb = float((np.array([b[0], b[1], 0.0]) - p.O) @ p.u); dr = 1.0 if sb > 0 else -1.0
    ea, eb = dr * at_a, sb - dr * at_b
    p.geom = rect(ea, eb, 0, Z_A)
    for e, at in ((ea, at_a), (eb, at_b)):
        if at > 0: add_edge_tabs(p, (e, 0), (e, Z_A), fingers=True)
    A[nm] = p; return p
a1 = awall("aanbouw zuidwest", (XH, 0), F(1), (0, 1))
a2 = awall("aanbouw zuidoost", F(1), F(2), (-1, 0), at_a=T)                  # tussenstuk bij hoek B
a3 = awall("aanbouw noordoost", F(2), F(3), (0, -1), at_a=T, at_b=T)        # tussenstuk bij C en D
a4 = awall("aanbouw portaalwand", F(3), F(4), (1, 0))                        # vol bij D
a5 = awall("aanbouw entreegevel", F(4), F(5), (0, -1), at_a=-T)              # binnenhoek E: verlengd
a6 = awall("aanbouw noordwest 1", F(5), F(6), (1, 0), at_a=T)                # tussenstuk bij F
a7 = awall("aanbouw raamgevel", F(6), F(7), (0, -1), at_a=-T)                # binnenhoek G: verlengd
a8 = awall("aanbouw noordwest 2", F(7), F(8), (1, 0), at_a=T)                # tussenstuk bij H
# ramen en gravure (naar foto's)
# noordoost (Azaleastraat), naast de ingang: twee paar hoge ramen met donkere borstwering
for x0 in (m(19.6), m(20.6), m(22.6), m(23.6)):
    raam(a3, x0, m(20.7), x0 + 8, m(20.7), 9.5, 26.5)
    gravure_rect(a3, x0, m(20.7), x0 + 8, m(20.7), 2.0, 8.5)
# entreegevel: vier glazen deuren onder de luifel, en de naam van de kerk
for k in range(4):
    x0 = m(13.8) + 7.5 * k
    raam(a5, x0 + 1.3, m(19.2), x0 + 7.5 - 1.3, m(19.2), 3.0, 24.0)
gravure_rect(a5, m(13.75), m(19.2), m(16.85), m(19.2), 0.6, 25.3)
# raamgevel (NO-kant van de inspringende hoek): groot raam, 4 x 2 ruiten
for k in range(4):
    x0 = m(3.35) + k * (4.375 + 1.5)
    raam(a7, x0, m(16.8), x0 + 4.375, m(16.8), 3.0, 7.5)
    raam(a7, x0, m(16.8), x0 + 4.375, m(16.8), 9.0, 26.5)
# zuidoost: glazen hoek bij het zuiden en een strook bovenlichten onder de dakrand
# zuidoost (Street View, april 2025): glazen pui van 4 ruiten met donkere borstwering, een deur, en een band van 8 bovenlichten
for k in range(4):
    y0_ = 5.5 + k * (4.5 + 1.5)
    raam(a2, F(1)[0], y0_, F(1)[0], y0_ + 4.5, 9.5, 26.5)
    gravure_rect(a2, F(1)[0], y0_, F(1)[0], y0_ + 4.5, 2.5, 8.0)
gravure_rect(a2, F(1)[0], 31.0, F(1)[0], 39.0, 0.5, 21.5)        # deur
for k in range(8):
    y0_ = 44.0 + k * (16.9 + 3.0)
    raam(a2, F(1)[0], y0_, F(1)[0], y0_ + 16.9, 21.0, 26.5)
# letters "Hersteld Hervormde Kerk" (als lijnen; gespiegeld zodat ze van buiten leesbaar zijn)
import matplotlib; matplotlib.use("Agg")
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
tp = TextPath((0, 0), "Hersteld Hervormde Kerk", size=10, prop=FontProperties(family="DejaVu Sans"))
polys = [np.array(q) for q in tp.to_polygons() if len(q) > 2]
allp = np.vstack(polys); tx0, tx1 = allp[:, 0].min(), allp[:, 0].max(); ty0, ty1 = allp[:, 1].min(), allp[:, 1].max()
X_TXT0, X_TXT1, Z_TXT0, Z_TXT1 = m(13.5), m(9.6), 25.4, 28.4     # van de ingang naar het noordwesten (hoogte naar foto 1)
for q in polys:
    pts = []
    for px, py in q:
        X = X_TXT0 + (px - tx0) / (tx1 - tx0) * (X_TXT1 - X_TXT0)
        z = Z_TXT0 + (py - ty0) / (ty1 - ty0) * (Z_TXT1 - Z_TXT0)
        pts.append((sw(a5, X, m(19.2))[0], z))
    g = Polygon(pts).buffer(0)
    if g.area > 0.02: a5.gravure.append(g if isinstance(g, Polygon) else max(g.geoms, key=lambda x: x.area))
for p in A.values():
    auto_top_tabs(p, [HP_A]); add(p)
# dakplaat aanbouw, met de luifel boven de ingang; 3 mm vrij van de zaalmuren, zodat hij los van de kap op te tillen is
roof_a = Polygon([(XH, 0), F(1), F(2), (m(13.6), m(20.7)), (m(13.6), m(19.2)), F(5), F(6), F(7), F(8), (XH, YH)])
roof_a = roof_a.difference(box(-1, -1, XH + T, YH + T))
# in twee rechthoekige delen: past zuiniger op de platen
for nm, bx in (("dak aanbouw zuidoost", box(XH, -1, 400, 400)), ("dak aanbouw noordoost", box(-1, -1, XH, 400))):
    add(Panel(nm, (0, 0, Z_A), (1, 0, 0), (0, 1, 0), roof_a.intersection(bx).buffer(0), "dak", FASCIA))

# ================================================================ INTERIEUR kerkzaal (naar de foto's op ReliWiki)
# Voorin (noordwest): bakstenen podium met preekstoel, een hoog wit paneel erachter, rechts het orgel. Banken over de breedte.
INT = "#b98a55"; INT2 = "#e8e2d6"; BRICK = "#a0684f"
def staand_yz(name, x, y0, y1, z0, z1, color, group="interieur"):
    """verticaal paneel in het yz-vlak, dikte x..x+T, buitenkant (c=0) naar +x (naar de banken)"""
    return Panel(name, (x + T, y1, z0), (0, -1, 0), (0, 0, 1), rect(0, y1 - y0, 0, z1 - z0), group, color)
def staand_xz(name, x0, x1, y, z0, z1, color, group="interieur"):
    """verticaal paneel in het xz-vlak, dikte y-T..y"""
    return Panel(name, (x0, y, z0), (1, 0, 0), (0, 0, 1), rect(0, x1 - x0, 0, z1 - z0), group, color)
def plat(name, x0, x1, y0, y1, z, color, group="interieur"):
    return Panel(name, (0, 0, z), (1, 0, 0), (0, 1, 0), box(x0, y0, x1, y1), group, color)
def onderlipjes(p):
    bottom_tabs_now(p)
    if not p.tabs:   # te kort voor de standaardlipjes: één lipje in het midden
        b = p.geom.bounds; mid_ = (b[0] + b[2]) / 2
        p.tabs.append(rect(mid_ - 2, mid_ + 2, -T, 0.05))
# podium (kansel): voorkant, twee zijkanten, vloer
Z_POD = 7.0
X_POD, Y_POD0, Y_POD1 = T + 12.0, 41.0, 71.0
for p in (staand_yz("podium voorkant", X_POD, Y_POD0, Y_POD1, 0, Z_POD, BRICK),
          staand_xz("podium zijkant zuidwest", T, X_POD, Y_POD0 + T, 0, Z_POD, BRICK),
          staand_xz("podium zijkant noordoost", T, X_POD, Y_POD1, 0, Z_POD, BRICK)):
    onderlipjes(p); auto_top_tabs(p, [HPlane(Z_POD)]); add(p)
add(plat("podium vloer", T, X_POD + T, Y_POD0, Y_POD1, Z_POD, BRICK))
# preekstoel voor het podium, met gegraveerde panelen
ps = staand_yz("preekstoel", X_POD + T, 49.0, 63.0, 0, 15.0, BRICK)      # baksteen (aanwijzing gebruiker)
onderlipjes(ps)
ps.gravure += [rect(0.4, 13.6, 13.3, 14.4)] + [rect(0.4, 13.6, z_, z_ + 0.12) for z_ in (3.0, 6.0, 9.0, 12.0)]   # houten rand, voegen
add(ps)
# hoog wit paneel achter de preekstoel (staat op het podium, tegen de voormuur)
wp = staand_yz("wit paneel", T, 50.0, 62.0, Z_POD + T, Z_KAPSPANT - 1.0, INT2)
bottom_tabs_now(wp)
if not wp.tabs: wp.tabs.append(rect(4, 8, -T, 0.05))
add(wp)
# orgel (Leeflang, foto van de gebruiker): brede bovenkas met pijpen en bladornament rechtsboven, op een smallere
# onderkas met klavieren; orgelbank ervoor
Z_ORG = 30.0; Z_ONDER = 14.0; X_ORG = T + 9.0; Y_ORG0, Y_ORG1 = 78.0, 96.0; INSPRONG = 2.5
of = staand_yz("orgel front", X_ORG, Y_ORG0, Y_ORG1, 0, Z_ORG, INT)
L_ = Y_ORG1 - Y_ORG0
of.geom = unary_union([rect(0, L_, Z_ONDER, Z_ORG), rect(INSPRONG, L_ - INSPRONG, 0, Z_ONDER + 0.5)])
of.gravure.append(rect(1.0, L_ - 1.0, Z_ONDER + 1.5, Z_ORG - 1.0))                   # bovenkas
for k in range(13):                                                                   # pijpen: links lang, rechts kort
    s0_ = 1.8 + k * (L_ - 3.6) / 13
    of.gravure.append(rect(s0_ + 0.2, s0_ + (L_ - 3.6) / 13 - 0.2, Z_ONDER + 2.5, Z_ORG - 2.0 - k * 0.75))
# bladornament rechtsboven: een paar schuine bladeren
from shapely import affinity as _aff
for k in range(5):
    blad = Point(0, 0).buffer(1.0, 12)
    blad = _aff.scale(blad, 1.9, 0.55); blad = _aff.rotate(blad, 35); blad = _aff.translate(blad, L_ * 0.45 + k * 1.9, Z_ORG - 2.0 - k * 1.05 + 0.3)
    of.gravure.append(blad.intersection(rect(1.0, L_ - 1.0, Z_ONDER + 1.5, Z_ORG - 1.0)))
of.gravure += [rect(INSPRONG + 1.5, L_ - INSPRONG - 1.5, 7.0, 9.0), rect(INSPRONG + 3.0, L_ - INSPRONG - 3.0, 10.0, 12.5)]   # klavieren, lessenaar
of.gravure = [_aff.scale(g, -1, 1, origin=(L_ / 2, 0)) for g in of.gravure]   # gezien vanuit de zaal: lange pijpen links, ornament rechtsboven
for p in (of, staand_xz("orgel zijkant zuidwest", T, X_ORG, Y_ORG0 + INSPRONG + T, 0, Z_ORG, INT),
          staand_xz("orgel zijkant noordoost", T, X_ORG, Y_ORG1 - INSPRONG, 0, Z_ORG, INT)):
    onderlipjes(p); auto_top_tabs(p, [HPlane(Z_ORG)]); add(p)
add(plat("orgel kap", T, X_ORG + T, Y_ORG0, Y_ORG1, Z_ORG, INT))
ob = staand_yz("orgelbank", X_ORG + T + 4.0, Y_ORG0 + INSPRONG + 1.0, Y_ORG1 - INSPRONG - 1.0, 0, 5.0, INT)
Lb = Y_ORG1 - Y_ORG0 - 2 * INSPRONG - 2.0
ob.geom = ob.geom.difference(rect(2.5, Lb - 2.5, -1, 2.5))
for s0_ in (0.5, Lb - 2.5): ob.tabs.append(rect(s0_, s0_ + 2.0, -T, 0.05))
add(ob)
# banken: één blok; ze houden op waar de gebruiker de lijnen trok (ca. 2,5 m uit de zuidwestmuur, 1,6 m uit de
# noordoostmuur). Langs de zuidwestmuur blijft zo ruimte vrij, met voorin de kerkenraadsbanken.
BANK_X = [44.0 + 9.5 * k for k in range(15)]
VAKKEN = (("", 28.0, 93.0),)
for r, x in enumerate(BANK_X, 1):
    for vak, y0, y1 in VAKKEN:
        p = staand_yz(f"bank {r:02d}" + (f" {vak}" if vak else ""), x, y0, y1, 0, 9.0, INT)
        L_ = y1 - y0; poot = min(5.0, L_ / 3.2)
        poten = [0.0, L_ - poot] + ([L_ / 2 - poot / 2] if L_ > 40 else [])
        g = rect(0, L_, 4.5, 9.0).union(unary_union([rect(q, q + poot, 0, 4.5) for q in poten]))
        p.geom = g.buffer(0)
        for q in poten: p.tabs.append(rect(q + poot / 2 - 1.5, q + poot / 2 + 1.5, -T, 0.05))
        add(p)
# twee kerkenraadsbanken voorin aan de zuidwestkant, 90 graden gedraaid, tegen de voormuur bij de twee smalle ramen
for k, y in enumerate((12.0, 19.0), 1):
    p = staand_xz(f"kerkenraadsbank {k}", T, T + 18.0, y, 0, 9.0, INT)    # tegen de voormuur, bij de smalle ramen (aanwijzing gebruiker)
    L_ = 18.0
    p.geom = p.geom.difference(rect(5.0, L_ - 5.0, -1, 4.5))
    for s0_ in (2.5, L_ - 4.0): p.tabs.append(rect(s0_, s0_ + 2.5, -T, 0.05))   # eerste sleuf niet vlak naast die van de voormuur
    add(p)
# drie lichtgrijze pijlers bij de westhoek, vóór de noordwestgevel (Street View); ca. 4,5 m hoog
for k, y0_ in enumerate((0.0, 12.0, 24.0), 1):
    p = Panel(f"pijler {k}", (-T, y0_ + 6.0, 0), (0, -1, 0), (0, 0, 1), rect(0, 6.0, 0, 45.0), "pijler", "#cfcac0")   # dikte x -6..-3
    p.tabs.append(rect(1.0, 5.0, -T, 0.05))
    add(p)


# ================================================================ onderlipjes + ramen uitsnijden
for p in panels:
    if p.group in ("zaal", "aanbouw") and abs(p.v @ EZ - 1) < 1e-9 and abs(p.O[2]) < 1e-9:
        bottom_tabs_now(p)
for p in panels:
    for wdw in p.windows:
        p.geom = p.geom.difference(wdw)

# ================================================================ lipjes -> sleuven
def tab_box_local(src, tab, dst):
    pts = []
    for (s, w) in list(tab.exterior.coords)[:-1]:
        for c in (0.0, T):
            pts.append(dst.loc(src.world(s, w, c)))
    return np.array(pts)

def clip_slab_hull(P):
    from itertools import combinations
    from shapely.geometry import MultiPoint
    hullpts = [p for p in P if -1e-6 <= p[2] <= T + 1e-6]
    for i, j in combinations(range(len(P)), 2):
        a, b = P[i], P[j]
        for cz in (0.0, T):
            if (a[2] - cz) * (b[2] - cz) < 0:
                tt = (cz - a[2]) / (b[2] - a[2]); hullpts.append(a + (b - a) * tt)
    if len(hullpts) < 3: return None
    cs = [p[2] for p in hullpts]
    if max(cs) - min(cs) < 0.05: return None
    h = MultiPoint([(p[0], p[1]) for p in hullpts]).convex_hull
    return h if h.area > 1e-3 else None

orphans = []; verbindingen = []
for src in panels:
    newtabs = []
    for tab in src.tabs:
        hosts = []
        for dst in panels:
            if dst is src: continue
            P = tab_box_local(src, tab, dst)
            if P[:, 2].max() < -1e-6 or P[:, 2].min() > T + 1e-6: continue
            h = clip_slab_hull(P)
            if h is None: continue
            if h.intersection(dst.geom).area < 0.05: continue
            dst.geom = dst.geom.difference(h)
            dst.slots_from.append(src.name); hosts.append(dst.name); verbindingen.append((src, dst))
        if hosts: newtabs.append(tab)
        else:
            orphans.append(src.name)
            cc = tab.centroid; Wc = src.world(cc.x, cc.y, T / 2)
            print("  los lipje:", src.name, "lokaal", (round(cc.x, 1), round(cc.y, 1)), "wereld", np.round(Wc, 1))
    src.tabs = newtabs
for p in panels:
    p.geom = unary_union([p.geom] + p.tabs).buffer(0).simplify(0.001)

# splitsen van losse delen
final = []
for p in panels:
    g = p.geom
    parts = [g] if isinstance(g, Polygon) else [x for x in g.geoms if x.area > 2]
    for i, gg in enumerate(parts):
        q = Panel(p.name + (f" {chr(97+i)}" if len(parts) > 1 else ""), p.O, p.u, p.v, gg, p.group, p.color)
        q._orig = p; q.grav_c = p.grav_c
        q.gravure = [x for x in p.gravure if x.intersects(gg)] if len(parts) > 1 else p.gravure
        final.append(q)
panels = final
seen = {}
for i, p in enumerate(panels):
    p.name = p.name.strip()
    if p.name in seen: seen[p.name] += 1; p.name = f"{p.name} ({seen[p.name]})"
    else: seen[p.name] = 1
    p.code = f"{i+1:03d}"
print(f"panelen: {len(panels)}, lipjes zonder gastheer weggelaten: {len(orphans)}")
_fin = {}
for q in panels: _fin.setdefault(id(q._orig), []).append(q.code)
_vb = sorted({tuple(sorted((a, b))) for s_, d_ in verbindingen for a in _fin.get(id(s_), []) for b in _fin.get(id(d_), [])})
json.dump(_vb, open(os.path.join(OUT, "verbindingen.json"), "w"))
print("klemverbindingen tussen onderdelen:", len(_vb))

# ================================================================ SolidCraft-script
cmds = []
def ring_pts(r):
    cs = [[round(x, 4), round(y, 4)] for x, y in list(r.coords)[:-1]]
    out = []
    for c in cs:
        if not out or math.dist(c, out[-1]) > 0.002: out.append(c)
    while len(out) > 1 and math.dist(out[0], out[-1]) <= 0.002: out.pop()
    return out
for p in panels:
    sk = f"SK{p.code}"
    cmds.append({"command": "sketch.create", "params": {"plane": {"origin": [round(float(v), 5) for v in p.O],
                 "x_dir": [round(float(v), 7) for v in p.u], "y_dir": [round(float(v), 7) for v in p.v]}, "name": sk}})
    cmds.append({"command": "sketch.line", "params": {"points": ring_pts(p.geom.exterior), "closed": True, "infer": False}})
    for r in p.geom.interiors:
        if Polygon(r).area < 0.3 or len(ring_pts(r)) < 3:
            print("klein gat overgeslagen in", p.name, Polygon(r).area); continue
        cmds.append({"command": "sketch.line", "params": {"points": ring_pts(r), "closed": True, "infer": False}})
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append({"command": "solid.extrude", "params": {"sketch": sk, "distance": T, "operation": "new", "body_name": f"{p.code} {p.name}"}})
GRAV_BODIES = []
for p in panels:
    for gi, gp in enumerate(p.gravure):
        strip = gp.exterior.buffer(0.1, 4).buffer(0)
        if not isinstance(strip, Polygon) or strip.area < 0.01: continue
        sk = f"SKG{p.code}_{gi}"
        Og = p.O - 0.06 * p.n if p.grav_c == 0 else p.O + T * p.n
        cmds.append({"command": "sketch.create", "params": {"plane": {"origin": [round(float(v), 5) for v in Og],
                     "x_dir": [round(float(v), 7) for v in p.u], "y_dir": [round(float(v), 7) for v in p.v]}, "name": sk}})
        cmds.append({"command": "sketch.line", "params": {"points": ring_pts(strip.exterior), "closed": True, "infer": False}})
        for r in strip.interiors:
            if len(ring_pts(r)) >= 3 and Polygon(r).area > 0.002:
                cmds.append({"command": "sketch.line", "params": {"points": ring_pts(r), "closed": True, "infer": False}})
        cmds.append({"command": "sketch.finish", "params": {}})
        nmg = f"G{p.code} gravure {gi + 1}"
        cmds.append({"command": "solid.extrude", "params": {"sketch": sk, "distance": 0.06, "operation": "new", "body_name": nmg}})
        GRAV_BODIES.append(nmg)
if GRAV_BODIES: cmds.append({"command": "appearance.assign", "params": {"bodies": GRAV_BODIES, "color": "#2a2420"}})
colors = {}
for p in panels: colors.setdefault(p.color, []).append(f"{p.code} {p.name}")
for c, bs in colors.items():
    cmds.append({"command": "appearance.assign", "params": {"bodies": bs, "color": c}})
json.dump([{"code": p.code, "name": p.name, "group": p.group, "O": p.O.tolist(), "u": p.u.tolist(), "v": p.v.tolist(),
            "outline": [list(p.geom.exterior.coords)] + [list(r.coords) for r in p.geom.interiors], "color": p.color,
            "gravure": [list(gp.exterior.coords) for gp in p.gravure], "grav_c": p.grav_c}
           for p in panels], open(os.path.join(OUT, "panels.json"), "w"))
print("script geschreven:", len(cmds), "commando's")

# ---------------------------------------------------------------- groeperen in SolidCraft (componenten)
def groep(p):
    return {"grond": "Grondplaat", "zaal": "Kerkzaal", "aanbouw": "Aanbouw", "kap": "Kap (afneembaar)",
            "dak": "Daken aanbouw (afneembaar)", "interieur": "Interieur", "pijler": "Kerkzaal"}.get(p.group, "Overig")
GROEPEN = ["Grondplaat", "Kerkzaal", "Aanbouw", "Interieur", "Daken aanbouw (afneembaar)", "Kap (afneembaar)", "Overig"]
leden = {g: [f"{p.code} {p.name}" for p in panels if groep(p) == g] for g in GROEPEN}
grp = [{"command": "component.create", "params": {"name": "Bouwpakket 3 mm", "activate": False}}]
for g in GROEPEN:
    if not leden[g]: continue
    grp.append({"command": "component.create", "params": {"name": g, "parent": "Bouwpakket 3 mm", "activate": False}})
    grp.append({"command": "browser.reparent", "params": {"bodies": leden[g], "component": g}})
if GRAV_BODIES:
    grp.append({"command": "component.create", "params": {"name": "Gravure", "parent": "Bouwpakket 3 mm", "activate": False}})
    grp.append({"command": "browser.reparent", "params": {"bodies": GRAV_BODIES, "component": "Gravure"}})
json.dump({"commands": cmds + grp}, open(os.path.join(OUT, "bethelkerk_model.json"), "w"), indent=0)
print("groepen:", {g: len(v) for g, v in leden.items() if v})

SUB = [("Kerkzaal", lambda p: p.group == "zaal"), ("Aanbouw", lambda p: p.group == "aanbouw"), ("Kap", lambda p: p.group == "kap")]
json.dump([(nm, [p.code for p in panels if f(p)]) for nm, f in SUB], open(os.path.join(OUT, "subassemblages.json"), "w", encoding="utf8"),
          ensure_ascii=False, indent=1)
# afneembare daken: mogen los liggen (alleen omhoog vrij) en moeten er in het complete model recht af te tillen zijn
AF = [("Kap", [p.code for p in panels if p.group == "kap"])] + [(p.name, [p.code]) for p in panels if p.group == "dak"]
json.dump(AF, open(os.path.join(OUT, "afneembaar.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
for p in panels: print(f"  {p.code} {p.name:32s} {p.geom.area:8.0f} mm2  lipjes->{len(p._orig.tabs)}")
