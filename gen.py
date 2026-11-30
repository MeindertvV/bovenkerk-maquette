"""Bovenkerk Kampen - lasergesneden bouwpakket (schaal 1:300, 3 mm plaat).

Bouwt alle panelen als 2D-contouren met lipjes, plaatst ze in 3D, rekent
sleuven/uitsparingen uit waar lipjes van andere panelen doorheen steken en
schrijft: een SolidCraft-script (assemblage), SVG/DXF-snijvellen en een rapport.
Maten in mm (maquette). Bron maten: 3D BAG LoD2.2 (AHN4, 2022) + foto's.
"""
import json, math, os, sys, re
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity

OUT = os.path.dirname(os.path.abspath(__file__))
T = 3.0          # plaatdikte
OVH = 2.0        # dakoverstek
SPAARZAAM = True # minder spanten binnenin (minder hout en snijlijn); False = de oude, stevigere variant
S = 10.0 / 3.0   # 1 m werkelijk = 3.333 mm (1:300)
m = lambda v: v * S

# ---------------------------------------------------------------- hoofdmaten
X_TOWER0, X_TOWER1 = 0.0, m(10.5)             # toren
YT = m(5.25)                                  # halve breedte toren = schip
X_NAVE1 = m(42.9)                             # begin transept
X_TR1 = m(53.4)                               # eind transept
YN = m(5.25)                                  # halve breedte middenschip/koor
Z_EAVE = m(26.8); Z_RIDGE = m(33.6)
ALPHA = math.atan((Z_RIDGE - Z_EAVE) / YN)    # dakhelling middenschip
YA = m(17.25)                                 # buitenmuur zijbeuken / transeptgevel
Z_AISLE = m(12.6); Z_AISLE_RIDGE = m(17.3)
N_BAYS = 5
YP = m(23.4)                                  # portalen voor transept
APSE_C = m(67.2)                              # middelpunt koorsluiting
Y_AMB = m(13.5); X_AMB_END = m(81.6)          # kooromgang
Z_TOWER = m(40.0)
# spits met twee hellingen (zelfde maten als detail/MATEN.md): flauwe spitsvoet tot ca. 44,5 m, daarboven de naald
Z_SPIRE = m(68.0)                             # top van de naald (3D BAG geeft 63,5: de laser mist de dunne top)
Z_NAALD0 = m(44.5); NAALD_R = m(2.65)         # voet van de naald en zijn halve breedte daar (buitenmaat)
VOET_ANG = math.radians(55.0)                 # helling van de spitsvoet (schilddak)
X_ANNEX0 = m(1.5); Y_ANNEX = m(15.8); Z_ANNEX = m(5.0)

BAY = (X_NAVE1 - X_TOWER1) / N_BAYS
BETA = math.atan((Z_AISLE_RIDGE - Z_AISLE) / (BAY / 2))   # helling dwarskapjes
EZ = np.array([0, 0, 1.0])

# ---------------------------------------------------------------- geometrie
def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)

BIG = 5000.0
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
    """Dakvlak (onderkant) door een gootlijn e1-e2 op hoogte z, helling ang, 'inward' = horizontale richting de helling op."""
    def __init__(self, e1, inward, ang, name=""):
        self.e1 = np.array(e1, float); self.h = unit([inward[0], inward[1], 0]); self.ang = ang
        self.N = -self.h * math.sin(ang) + EZ * math.cos(ang)
        self.name = name
    def z(self, x, y):
        return self.e1[2] + ((x - self.e1[0]) * self.h[0] + (y - self.e1[1]) * self.h[1]) * math.tan(self.ang)
    def lin(self):  # z = c0 + cx*x + cy*y
        k = math.tan(self.ang)
        return (self.e1[2] - (self.e1[0] * self.h[0] + self.e1[1] * self.h[1]) * k, self.h[0] * k, self.h[1] * k)
    def f(self, X):  # >0 boven het vlak
        return float(np.dot(self.N, np.asarray(X) - self.e1))

class HPlane(Plane):
    """horizontaal vlak (onderkant van een plaat)"""
    def __init__(self, z, name=""):
        self.e1 = np.array([0, 0, z], float); self.N = EZ.copy(); self.h = np.array([1.0, 0, 0]); self.ang = 0.0; self.name = name

def plan_le(P, Q):
    """plan-gebied waar z_P <= z_Q"""
    c0p, cxp, cyp = P.lin(); c0q, cxq, cyq = Q.lin()
    return halfplane(cxp - cxq, cyp - cyq, c0p - c0q)

class Panel:
    def __init__(self, name, O, u, v, geom, group, color):
        self.name = name; self.O = np.array(O, float); self.u = unit(u); self.v = unit(v)
        self.n = np.cross(self.u, self.v); self.geom = geom; self.group = group; self.color = color
        self.tabs = []      # lokale polygonen die in andere panelen steken
        self.gravure = []   # lokale polygonen waarvan de omtrek op de BUITENkant (c=0) gegraveerd wordt
        self.windows = []
        self.slots_from = []
    def loc(self, X):
        d = np.asarray(X, float) - self.O
        return np.array([d @ self.u, d @ self.v, d @ self.n])
    def world(self, s, w, c=0.0):
        return self.O + s * self.u + w * self.v + c * self.n
    def below(self, plane, c):
        """lokaal gebied (op vlak c) dat onder 'plane' ligt"""
        N = plane.N
        return halfplane(N @ self.u, N @ self.v, c * (N @ self.n) + N @ (self.O - plane.e1))
    def clip_below_systems(self, systems):
        """voor verticale panelen: per systeem het stuk boven de plattegrond van dat systeem"""
        parts = []
        for sy in systems:
            A = self.world(-BIG, 0); B = self.world(BIG, 0)
            seg = LineString([(A[0], A[1]), (B[0], B[1])]).intersection(sy["foot"])
            if seg.is_empty: continue
            segs = [seg] if isinstance(seg, LineString) else [g for g in getattr(seg, "geoms", []) if isinstance(g, LineString)]
            for sg_ in segs:
                ss = [self.loc((c[0], c[1], 0))[0] for c in sg_.coords]
                reg = rect(min(ss), max(ss), -BIG, BIG)
                for pl in sy["planes"]:
                    reg = reg.intersection(self.below(pl, 0.0)).intersection(self.below(pl, T))
                parts.append(reg)
        self.geom = self.geom.intersection(unary_union(parts)).buffer(0).simplify(1e-5)
    def clip_below(self, planes):
        g = self.geom
        for p in planes:
            g = g.intersection(self.below(p, 0.0)).intersection(self.below(p, T))
        self.geom = g.buffer(0).simplify(1e-5)

panels = []
def add(p):
    panels.append(p); return p

def wall(name, a, b, inward, s_range=None, group="muur", color="#c9a46e"):
    """verticaal paneel; buitenvlak op lijn a-b (plan), dikte naar 'inward'. Geeft paneel met lege geom; lokale s langs u."""
    n_in = unit([inward[0], inward[1], 0])
    u = np.cross(EZ, n_in)
    O = np.array([a[0], a[1], 0.0])
    p = Panel(name, O, u, EZ, Polygon(), group, color)
    sa = 0.0; sb = float((np.array([b[0], b[1], 0.0]) - O) @ p.u)
    p.s0, p.s1 = min(sa, sb), max(sa, sb)
    return p

def rect(s0, s1, w0, w1):
    return box(min(s0, s1), min(w0, w1), max(s0, s1), max(w0, w1))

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

def auto_top_tabs(p, planes, nforce=None, extra=0.0, pos=0.62, frac=0.4):
    """lipjes op randen die precies op een dakvlak liggen (en waar paneel ~loodrecht op dak staat);
    pos = plek van een enkel lipje op een schuine rand (fractie van de rand, van onder af), frac = zijn lengte
    als deel van de rand (lipjes korter dan 4 mm worden niet gemaakt)"""
    g = p.geom
    rings = [g.exterior] if isinstance(g, Polygon) else [gg.exterior for gg in g.geoms]
    for ring in rings:
        cs = list(ring.coords)
        for A, B in zip(cs[:-1], cs[1:]):
            for pl in planes:
                if getattr(pl, "notabs", False): continue
                if getattr(pl, "vtabs", False):
                    # verticaal lipje (alleen voor verticale panelen): het dakvlak zakt er recht van boven overheen
                    if abs(p.v @ EZ - 1) > 1e-6 or abs(p.n @ pl.N) > 0.25: continue
                    if not all(abs(pl.f(p.world(*X_, c))) < 1e-5 for X_ in (A, B) for c in (0.0, T)): continue
                    L = math.dist(A, B)
                    if L < 7 or abs(A[1] - B[1]) < 0.2 * L: continue
                    lo_, hi_ = (A, B) if A[1] < B[1] else (B, A)
                    e2 = (np.array(hi_) - np.array(lo_)) / L
                    tl_ = min(6.0, 0.35 * L); cpos = 0.55 * L
                    Pa = np.array(lo_) + e2 * (cpos - tl_ / 2); Pb = np.array(lo_) + e2 * (cpos + tl_ / 2)
                    dz = T / max(0.2, pl.N[2])                      # verticale dikte van het dakvlak
                    p.tabs.append(Polygon([tuple(Pa - [0, 0.05]), tuple(Pb - [0, 0.05]), tuple(Pb + [0, dz]), tuple(Pa + [0, dz])]))
                    break
                if abs(p.n @ pl.N) > 0.25: continue
                on = False
                for c in (0.0, T):
                    if abs(pl.f(p.world(*A, c))) < 1e-5 and abs(pl.f(p.world(*B, c))) < 1e-5: on = True
                if not on: continue
                L = math.dist(A, B)
                if L < 7: continue
                e = (np.array(B) - np.array(A)) / L; o = np.array([e[1], -e[0]])
                W = o[0] * p.u + o[1] * p.v
                if W @ pl.N < 0: o = -o; W = -W
                depth = min(3 * T, T / max(0.3, abs(W @ pl.N))) + extra
                n = nforce or max(1, min(4, int(L // 26)))
                if n == 1 and abs(A[1] - B[1]) > 0.2 * L:
                    # schuine rand: lipje richting de bovenkant (weg van kilgoot/goot)
                    lo_, hi_ = (A, B) if A[1] < B[1] else (B, A)
                    tl_ = min(7.0, frac * L); cpos = pos * L
                    e2 = (np.array(hi_) - np.array(lo_)) / L
                    P0 = np.array(lo_) + e2 * (cpos - tl_ / 2); P1 = np.array(lo_) + e2 * (cpos + tl_ / 2)
                    add_edge_tabs(p, tuple(P0), tuple(P1), n=1, tl=tl_ * 0.999, depth=depth)
                else:
                    add_edge_tabs(p, A, B, n=n, depth=depth)
                break

def bottom_tabs(p):
    p.base = True

def bottom_tabs_now(p):
    # onderrand(en) op w=0; geen lipjes onder deuren/ramen
    g = p.geom; rings = [g.exterior] if isinstance(g, Polygon) else [gg.exterior for gg in g.geoms]
    for ring in rings:
        cs = list(ring.coords)
        for A, B in zip(cs[:-1], cs[1:]):
            if abs(A[1]) < 1e-6 and abs(B[1]) < 1e-6 and math.dist(A, B) > 8:
                n0 = len(p.tabs); add_edge_tabs(p, A, B)
                new = p.tabs[n0:]; del p.tabs[n0:]
                for tb in new:
                    if not any(tb.buffer(1.0).intersects(wd) for wd in p.windows): p.tabs.append(tb)

def boog_vorm(p, X, width, height):
    """spitsboog als lokale polygoon (niet uitgesneden); X = wereldpunt onderkant midden"""
    s, w, _ = p.loc(X)
    hw = width / 2; hr = height - width * 0.866
    pts = [(s - hw, w), (s + hw, w), (s + hw, w + hr)]
    for k in range(1, 13):
        th = math.radians(60 * k / 12); pts.append((s - hw + width * math.cos(th), w + hr + width * math.sin(th)))
    for k in range(1, 13):
        th = math.radians(120 + 60 * k / 12); pts.append((s + hw + width * math.cos(th), w + hr + width * math.sin(th)))
    return Polygon(pts)

def window(p, X, width, height):
    """spitsboograam; X = wereldpunt onderkant midden"""
    s, w, _ = p.loc(X)
    hw = width / 2; hr = height - width * 0.866
    pts = [(s - hw, w), (s + hw, w), (s + hw, w + hr)]
    for k in range(1, 7):  # rechterboog, middelpunt links
        th = math.radians(0 + 60 * k / 6); pts.append((s - hw + width * math.cos(th), w + hr + width * math.sin(th)))
    for k in range(1, 7):  # linkerboog, middelpunt rechts
        th = math.radians(120 + 60 * k / 6); pts.append((s + hw + width * math.cos(th), w + hr + width * math.sin(th)))
    p.windows.append(Polygon(pts))
    if not hasattr(p, "winspec"): p.winspec = []
    p.winspec.append(dict(kind="raam", s=s, w=w, width=width, height=height))

# ================================================================ DAKSYSTEMEN
k = math.tan(ALPHA)
# middenschip + koor (zadeldak met veelhoekige sluiting 5/8)
R8 = YN / math.cos(math.radians(22.5))
apse_pts = [(APSE_C + R8 * math.cos(math.radians(a)), R8 * math.sin(math.radians(a))) for a in (67.5, 22.5, -22.5, -67.5)]
choir_outline = Polygon([(X_TOWER1, YN)] + apse_pts + [(X_TOWER1, -YN)])
P_N = Plane((0, YN, Z_EAVE), (0, -1), ALPHA, "schip N")
P_S = Plane((0, -YN, Z_EAVE), (0, 1), ALPHA, "schip Z")
apse_planes = []
for (x1, y1), (x2, y2) in zip(apse_pts[:-1], apse_pts[1:]):
    mx, my = (x1 + x2) / 2 - APSE_C, (y1 + y2) / 2
    apse_planes.append(Plane((x1, y1, Z_EAVE), (-mx, -my), ALPHA, "koorsluiting"))
SYS_N = dict(planes=[P_N, P_S] + apse_planes,
             foot=choir_outline.buffer(OVH, join_style=2).intersection(box(X_TOWER1, -500, 1000, 500)))
# transept (zadeldak, nok dwars)
P_TW = Plane((X_NAVE1, 0, Z_EAVE), (1, 0), ALPHA, "transept W")
P_TE = Plane((X_TR1, 0, Z_EAVE), (-1, 0), ALPHA, "transept O")
P_TSN = Plane((0, YA, Z_EAVE), (0, -1), ALPHA, "transept N schild")
P_TSZ = Plane((0, -YA, Z_EAVE), (0, 1), ALPHA, "transept Z schild")
SYS_T = dict(planes=[P_TW, P_TE, P_TSN, P_TSZ], foot=box(X_NAVE1 - OVH, -YA - OVH, X_TR1 + OVH, YA + OVH))
# bovenkant van het hoofddak (onderkant + plaatdikte): het transeptdak sluit daarop aan, het hoofddak loopt door
def _op(P_, dz):
    q = Plane(P_.e1 + np.array([0, 0, dz]), P_.h[:2], P_.ang, P_.name + " (bovenkant)"); return q
# zijbeuken: dwarse zadeldakjes per travee (nok loodrecht op de as)
def aisle_system(sgn):
    """lijst van daksystemen, een per travee (zaagtand)"""
    out = []
    y0, y1 = sorted([sgn * YN, sgn * (YA + OVH)])
    for i in range(N_BAYS):
        x0 = X_TOWER1 + i * BAY; x1 = x0 + BAY
        planes = [Plane((x0, 0, Z_AISLE), (1, 0), BETA, f"zijbeuk {i+1}a"), Plane((x1, 0, Z_AISLE), (-1, 0), BETA, f"zijbeuk {i+1}b")]
        for pl in planes: pl.vtabs = True    # zijbeukdakjes zakken verticaal op hun plek: lipjes dus ook verticaal (klemmen zonder te blokkeren)
        foot = box(x0 - (OVH if i == 0 else 0), y0, x1, y1)
        clip = box(x0 - (OVH if i == 0 else 0), -BIG, x1, BIG)
        py0, py1 = sorted([sgn * YA, sgn * (YP + OVH)])
        if i == N_BAYS - 2:
            # overstek van de voorlaatste travee stopt voor de portaalmuur
            foot = foot.difference(box(x1 - OVH - 1.0, py0 - (OVH + 1 if sgn < 0 else 0), x1 + 1, py1 + (OVH + 1 if sgn > 0 else 0)).intersection(
                box(-BIG, min(sgn * YA, sgn * (YA + OVH + 1)), BIG, max(sgn * YA, sgn * (YA + OVH + 1)))))
        if i == N_BAYS - 1:
            # portaal: aan beide kanten een echte goot met overstek (geen kilgoot)
            foot = foot.union(box(x0 - OVH, py0, x1 + OVH, py1))
            ys0, ys1 = sorted([sgn * YN, sgn * YA])
            clip = box(x0, ys0 - 0.001, x1, ys1 + 0.001).union(box(x0 - OVH - 4, py0, x1 + OVH + 4, py1 + sgn * 0))
            clip = clip.union(box(x0 - OVH - 4, min(py0, py1), x1 + OVH + 4, max(py0, py1)))
        out.append(dict(planes=planes, foot=foot, clip=clip))
    return out
SYS_AN = aisle_system(1); SYS_AS = aisle_system(-1)

def roof_panels(sysA, label, color, other=None):
    out = []
    for P in sysA["planes"]:
        cond = sysA.get("clip", box(-BIG, -BIG, BIG, BIG))
        for Q in sysA["planes"]:
            if Q is not P: cond = cond.intersection(plan_le(P, Q))
        if other is not None:
            # alleen waar dit dak hoger ligt dan het andere systeem (kilgoten)
            higher = unary_union([plan_le(Q, P) for Q in other["planes"]])
            cond = cond.intersection(higher.union(box(-BIG, -BIG, BIG, BIG).difference(other["foot"].buffer(T, join_style=2))))
        # ook de bovenkant van de plaat moet boven het eigen stuk plattegrond blijven (geen overlap in kilgoten)
        cond2 = affinity.translate(cond, -T * P.N[0], -T * P.N[1])
        cell = sysA["foot"].intersection(cond).intersection(cond2).buffer(0)
        if cell.area < 1: continue
        # lokaal frame: u langs goot, v hellingopwaarts
        d = unit(P.h * math.cos(P.ang) + EZ * math.sin(P.ang))
        u = unit(np.cross(d, P.N))  # u x d = N
        geoms = [cell] if isinstance(cell, Polygon) else list(cell.geoms)
        for gi, g in enumerate(geoms):
            if g.area < 1: continue
            pan = Panel("", P.e1, u, d, Polygon(), "dak", color)
            def tl(c):
                X = np.array([c[0], c[1], P.z(c[0], c[1])]); l = pan.loc(X); return (l[0], l[1])
            pan.geom = Polygon([tl(c) for c in g.exterior.coords])
            pan.plane = P; pan.name = f"{label} {P.name}" + (f" {chr(97+gi)}" if len(geoms) > 1 else "")
            out.append(add(pan))
    return out

ROOF = "#7d8a94"
SYS_N_TOP = dict(planes=[_op(P_, T / math.cos(P_.ang)) for P_ in SYS_N["planes"]], foot=SYS_N["foot"])
# geen dakoverstek boven de transeptarmen (daar lopen de transeptmuren door tot de goot)
SYS_N["clip"] = box(-BIG, -BIG, BIG, BIG).difference(box(X_NAVE1, YN, X_TR1, BIG)).difference(box(X_NAVE1, -BIG, X_TR1, -YN))
roof_panels(SYS_N, "dak", ROOF)                       # hoofddak: één doorlopend vlak per kant over de viering
roof_panels(SYS_T, "dak", ROOF, other=SYS_N_TOP)      # transeptdak eindigt op het hoofddak
for sy in SYS_AN: roof_panels(sy, "dak N", ROOF)
for sy in SYS_AS: roof_panels(sy, "dak Z", ROOF)

# ================================================================ GRONDPLAAT
base = add(Panel("grondplaat", (0, 0, -T), (1, 0, 0), (0, 1, 0),
                 box(-6, -(YP + 6), X_AMB_END + 6, YP + 6), "grond", "#e3cfa6"))

# ================================================================ TOREN
WOOD = "#c9a46e"; WOOD2 = "#b8915b"; STONE = "#d6c29a"
TP_Z = Z_TOWER
top_plate = add(Panel("toren dekplaat", (0, 0, TP_Z), (1, 0, 0), (0, 1, 0),
                      box(X_TOWER0 - 2, -YT - 2, X_TOWER1 + 2, YT + 2), "toren", STONE))
HP_TOWER = HPlane(TP_Z, "toren dekplaat")
tw = {}
for nm, a, b, inw, full in [("toren N", (X_TOWER0, YT), (X_TOWER1, YT), (0, -1), True),
                            ("toren Z", (X_TOWER0, -YT), (X_TOWER1, -YT), (0, 1), True),
                            ("toren W", (X_TOWER0, -YT), (X_TOWER0, YT), (1, 0), False),
                            ("toren O", (X_TOWER1, -YT), (X_TOWER1, YT), (-1, 0), False)]:
    p = wall(nm, a, b, inw, group="toren", color=WOOD)
    s0, s1 = (p.s0, p.s1) if full else (p.s0 + T, p.s1 - T)
    p.geom = rect(s0, s1, 0, Z_TOWER)
    if not full:
        add_edge_tabs(p, (s0, 0), (s0, Z_TOWER), fingers=True)
        add_edge_tabs(p, (s1, 0), (s1, Z_TOWER), fingers=True)
    tw[nm] = add(p)
# toren: 2 verdiepingen; per zijde 3 spitsbogen: de middelste open (galmgat), de buitenste gegraveerd (blinde nissen)
from shapely.geometry import Point as _Pt
def wijzerplaat(cx, cy, hz):
    """lijnen voor een torenuurwerk, gecentreerd op (cx, cy), halve plaatbreedte hz (mm)"""
    out = [box(cx - hz, cy - hz, cx + hz, cy + hz)]                        # vierkante wijzerplaat
    R1, R2 = hz * 0.88, hz * 0.62                                          # cijferring
    out += [_Pt(cx, cy).buffer(R1, 64), _Pt(cx, cy).buffer(R2, 64)]
    for k in range(12):                                                    # uurstreepjes in de ring
        a = math.radians(90 - 30 * k); ca, sa = math.cos(a), math.sin(a)
        r0, r1, hw = R2 + 0.25, R1 - 0.25, (0.28 if k % 3 else 0.42)
        out.append(Polygon([(cx + r0 * ca - hw * sa, cy + r0 * sa + hw * ca), (cx + r1 * ca - hw * sa, cy + r1 * sa + hw * ca),
                            (cx + r1 * ca + hw * sa, cy + r1 * sa - hw * ca), (cx + r0 * ca + hw * sa, cy + r0 * sa - hw * ca)]))
    for uur, L, w in ((10 + 10 / 60, R2 * 0.75, 0.45), (2.0, R1 * 0.95, 0.32)):   # uurwijzer, minutenwijzer (10:10)
        a = math.radians(90 - 30 * uur); ca, sa = math.cos(a), math.sin(a)
        out.append(Polygon([(cx - 0.6 * ca, cy - 0.6 * sa), (cx + L * 0.55 * ca - w * sa, cy + L * 0.55 * sa + w * ca),
                            (cx + L * ca, cy + L * sa), (cx + L * 0.55 * ca + w * sa, cy + L * 0.55 * sa - w * ca)]))
    out.append(_Pt(cx, cy).buffer(0.35, 16))
    return out
def _plek(p, nm, off, z):
    return ((X_TOWER0 + X_TOWER1) / 2 + off, p.O[1], z) if nm in ("toren N", "toren Z") else (p.O[0], off, z)
for nm, p in tw.items():
    for z0, h in [(m(17.5), m(8.5)), (m(28.0), m(8.0))]:
        window(p, _plek(p, nm, 0.0, z0), m(1.9), h)                       # galmgat (open)
        for off in (-m(2.9), m(2.9)):
            p.gravure.append(boog_vorm(p, _plek(p, nm, off, z0 + m(0.5)), m(1.5), h - m(0.5)))   # blinde nis
    # uurwerk onder de kroonlijst: vierkante wijzerplaat met cijferring, uurstreepjes en wijzers (foto 21)
    cs_, cw_, _ = p.loc(_plek(p, nm, 0.0, m(37.85)))
    p.gravure += wijzerplaat(cs_, cw_, 4.3)
window(tw["toren W"], (X_TOWER0, 0, 0.0), m(2.6), m(6))
# spits met twee hellingen: een flauwe spitsvoet (4 vlakken) en daarop een steile naald (4 vlakken), om een kruis
# van 2 kernen. De naald loopt binnen de voet door tot op de dekplaat; de voetvlakken leunen tegen de buitenkant
# van de naald (V-groefje, zoals in een kilgoot). Boven de naaldvlakken vormt kern A zelf de punt, met het kruis.
SP_GRIJS = "#5f6b75"
z_sp0 = TP_Z + T
xc_t = (X_TOWER0 + X_TOWER1) / 2
# voet: het buitenvlak begint op de rand van de dekplaat (overstek 2 mm); de onderkant ligt T/sin verder naar binnen
VOET_IN = T / math.sin(VOET_ANG) - 2.0
vx0, vx1, vy = X_TOWER0 + VOET_IN, X_TOWER1 - VOET_IN, YT - VOET_IN
SYS_VOET = dict(planes=[Plane((vx0, 0, z_sp0), (1, 0), VOET_ANG, "voet W"), Plane((vx1, 0, z_sp0), (-1, 0), VOET_ANG, "voet O"),
                        Plane((xc_t, vy, z_sp0), (0, -1), VOET_ANG, "voet N"), Plane((xc_t, -vy, z_sp0), (0, 1), VOET_ANG, "voet Z")],
                foot=box(vx0, -vy, vx1, vy))
# naald: het buitenvlak gaat door (NAALD_R uit de as op Z_NAALD0) en de top Z_SPIRE
NAALD_ANG = math.atan((Z_SPIRE - Z_NAALD0) / NAALD_R)
_kN = math.tan(NAALD_ANG); _dN = T / math.sin(NAALD_ANG)       # helling; horizontale dikte van een naaldvlak
def naald_z(hw, buiten=True):
    """hoogte waarop de naald een halve breedte hw heeft (buitenkant of onderkant van de plaat)"""
    return Z_SPIRE - _kN * (hw + (0 if buiten else _dN))
hn = (Z_SPIRE - z_sp0) / _kN - _dN                             # halve breedte van de onderkant op de dekplaat
SYS_NAALD = dict(planes=[Plane((xc_t - hn, 0, z_sp0), (1, 0), NAALD_ANG, "naald W"), Plane((xc_t + hn, 0, z_sp0), (-1, 0), NAALD_ANG, "naald O"),
                         Plane((xc_t, hn, z_sp0), (0, -1), NAALD_ANG, "naald N"), Plane((xc_t, -hn, z_sp0), (0, 1), NAALD_ANG, "naald Z")],
                 foot=box(xc_t - hn, -hn, xc_t + hn, hn))
# top van de naaldvlakken open laten (vierkantje van 4 mm): daar komt kern A naar buiten (geen dunne puntjes)
NAALD_GAT = 2.0
SYS_NAALD["clip"] = box(-BIG, -BIG, BIG, BIG).difference(box(xc_t - NAALD_GAT, -NAALD_GAT, xc_t + NAALD_GAT, NAALD_GAT))
naald_pan = roof_panels(SYS_NAALD, "spits", SP_GRIJS)
# de voet eindigt tegen de buitenkant van de naald
SYS_NAALD_TOP = dict(planes=[_op(P_, T / math.cos(P_.ang)) for P_ in SYS_NAALD["planes"]],
                     foot=box(xc_t - hn - _dN, -hn - _dN, xc_t + hn + _dN, hn + _dN))
voet_pan = roof_panels(SYS_VOET, "spits", SP_GRIJS, other=SYS_NAALD_TOP)
# hoogte waar de onderkant van de voet het buitenvlak van de naald raakt
_tV = math.tan(VOET_ANG)
x_j = (Z_SPIRE - _kN * xc_t - z_sp0 + vx0 * _tV) / (_tV - _kN)
z_j = z_sp0 + (x_j - vx0) * _tV
z_e = naald_z(NAALD_GAT, buiten=False)                         # bovenrand van de naaldvlakken (onderkant plaat)
z_cut = z_e + T * math.cos(NAALD_ANG) + 0.3                    # daarboven is kern A vrij en volgt hij de buitenvorm
z_hc = naald_z(4.8, buiten=False)                              # hoogte van de kruisinkeping (holte daar 9,6 mm breed)
z_B = naald_z(3.5, buiten=False)                               # top van kern B (daarboven worden zijn benen te smal)
KERN_IN = 1.5                                                  # vleugels beginnen 1,5 mm binnen de gootlijn (geen spitse punt)
def onder(p, planes):
    g = box(-BIG, -BIG, BIG, BIG)
    for pl in planes: g = g.intersection(p.below(pl, 0.0)).intersection(p.below(pl, T))
    return g
def kernvorm(c, s0, s1, w_top):
    """binnen de naald tot aan de naaldvlakken; daarbuiten vleugels onder de voetvlakken, die met een vlakke
    bovenkant (z_j) door een inkeping onderin de naaldvlakken steken"""
    g = onder(c, SYS_NAALD["planes"]).union(onder(c, SYS_VOET["planes"]).intersection(rect(-BIG, BIG, -BIG, z_j - z_sp0)))
    return g.intersection(rect(s0 + KERN_IN, s1 - KERN_IN, 0, w_top)).buffer(0).simplify(1e-5)
c1 = Panel("spits kern A", (vx0 - 5, T / 2, z_sp0), (1, 0, 0), (0, 0, 1), Polygon(), "toren", SP_GRIJS)   # grijs: zijn bovenkant is de punt van de naald
c1.geom = kernvorm(c1, c1.loc((vx0, 0, 0))[0], c1.loc((vx1, 0, 0))[0], z_cut - z_sp0)
c2 = Panel("spits kern B", (xc_t + T / 2, vy + 5, z_sp0), (0, -1, 0), (0, 0, 1), Polygon(), "toren", SP_GRIJS)
c2.geom = kernvorm(c2, c2.loc((0, vy, 0))[0], c2.loc((0, -vy, 0))[0], z_B - z_sp0)   # kern A loopt door tot de top (kruis)
# kruisverbinding (halverwege inkepen)
hc = z_hc - z_sp0
sA = c1.loc((xc_t, 0, 0))[0]; c1.geom = c1.geom.difference(rect(sA - T / 2, sA + T / 2, -1, hc))   # A: inkeping van onder
sB = c2.loc((0, 0, 0))[0]; c2.geom = c2.geom.difference(rect(sB - T / 2, sB + T / 2, hc, 500))    # B: inkeping van boven
# punt van de naald: kern A volgt boven de naaldvlakken de buitenvorm van de naald, en eindigt in steel en kruis
_top = Z_SPIRE - z_sp0
_wc = z_cut - z_sp0; _hc_ = (Z_SPIRE - z_cut) / _kN            # halve breedte van de naald op z_cut
_ws = naald_z(1.0) - z_sp0                                     # vanaf hier een steel van 2 mm
c1.geom = c1.geom.union(unary_union([
    Polygon([(sA - _hc_, _wc - 0.01), (sA + _hc_, _wc - 0.01), (sA + 1.0, _ws), (sA + 1.0, _top + 11), (sA - 1.0, _top + 11), (sA - 1.0, _ws)]),
    rect(sA - 4.5, sA + 4.5, _top + 5.0, _top + 7.0)])).buffer(0).simplify(1e-5)    # dwarsbalk van het kruis
for c in (c1, c2):
    bottom_tabs_now(c)
    auto_top_tabs(c, SYS_VOET["planes"], pos=0.5, frac=0.5)        # een lipje per voetvlak (korte rand: de helft ervan)
    auto_top_tabs(c, SYS_NAALD["planes"], pos=0.4 if c is c1 else 0.62)   # een lipje per naaldvlak, laag (daar is het vlak breed)
    c.no_slot_from = {"spits kern A", "spits kern B"}; add(c)
c1.local_base = True
# punt van de naald, dwars op kern A: twee vinnetjes (N en Z) met elk een lipje in kern A, zodat de punt ook van
# het westen en oosten gezien taps toeloopt. Ze eindigen waar ze smaller dan 1,4 mm zouden worden.
_w0 = z_cut - z_sp0; _w1 = naald_z(2.9) - z_sp0
for tag, sg, (ta, tb) in (("N", -1, (2.0, 7.0)), ("Z", 1, (9.0, 14.0))):        # lipjes op verschillende hoogte: ze gaan allebei door kern A heen
    pv = Panel(f"spits punt {tag}", c2.O, c2.u, c2.v, Polygon(), "toren", SP_GRIJS)
    pv.geom = Polygon([(sB + sg * T / 2, _w0), (sB + sg * (Z_SPIRE - z_cut) / _kN, _w0), (sB + sg * 2.9, _w1), (sB + sg * T / 2, _w1)])
    add_edge_tabs(pv, (sB + sg * T / 2, _w0 + ta), (sB + sg * T / 2, _w0 + tb), n=1, tl=(tb - ta) * 0.999, depth=T)
    add(pv)
# inkeping onderin de naaldvlakken waar de vleugels van de kernen doorheen steken
_vn = (z_j - z_sp0) / math.sin(NAALD_ANG)
for pan in naald_pan:
    pan.geom = pan.geom.difference(rect(-T / 2, T / 2, -1, _vn)).buffer(0).simplify(1e-5)
for p in tw.values(): auto_top_tabs(p, [HP_TOWER])

# ================================================================ ANNEXEN bij de toren (laag)
for sg, tag in ((1, "N"), (-1, "Z")):
    yo = sg * Y_ANNEX
    # lessenaarsdak: laag aan de buitenkant, hoog tegen de toren (helling 15 graden)
    P_AX = Plane((0, yo, Z_ANNEX), (0, -sg), math.radians(15), f"bijgebouw {tag}")
    ya_, yb_ = sorted([sg * YT, yo + sg * OVH])
    roof_panels(dict(planes=[P_AX], foot=box(X_ANNEX0 - OVH, ya_, X_TOWER1, yb_)), "dak", ROOF)
    pw = wall(f"bijgebouw {tag} W", (X_ANNEX0, sg * YT), (X_ANNEX0, yo), (1, 0), group="bijgebouw")
    pw.geom = rect(pw.loc((0, sg * YT, 0))[0], pw.loc((0, yo - sg * T, 0))[0], 0, 400); pw.clip_below([P_AX])
    add_edge_tabs(pw, (pw.loc((0, yo - sg * T, 0))[0], 0), (pw.loc((0, yo - sg * T, 0))[0], Z_ANNEX), fingers=True, n=1)
    po = wall(f"bijgebouw {tag} buiten", (X_ANNEX0, yo), (X_TOWER1, yo), (0, -sg), group="bijgebouw")
    po.geom = rect(po.s0, po.s1, 0, Z_ANNEX)
    auto_top_tabs(pw, [P_AX]); add(pw); add(po)      # de westmuur (haaks op het dak) houdt het dak vast
    window(po, ((X_ANNEX0 + X_TOWER1) / 2, yo, m(0.8)), m(1.6), m(3))

# ================================================================ MIDDENSCHIP + KOOR (lange muren + sluiting)
CHOIR_WIN = [X_TR1 + 8 + i * 12 for i in range(3)]
CHOIR_RIBS = [218.5] if SPAARZAAM else [199.0, 218.5]   # spanten koor
CHOIR_ARC = [(184.5, 194.5), (203.0, 214.0)]      # arcades koor -> kooromgang (x-bereik)
ARC_Z0, ARC_H = 4.0, 30.0                         # arcades: dorpel 4 mm, hoogte 30 mm
choir_walls = []
inner = choir_outline.buffer(-T, join_style=2)
vs = list(choir_outline.exterior.coords)[:-1]
# zorg voor CCW volgorde
if not choir_outline.exterior.is_ccw: vs = vs[::-1]
nv = len(vs)
iv = []
for i in range(nv):
    # snijpunt van naar binnen verschoven randen i-1 en i
    def off_line(j):
        a = np.array(vs[j]); b = np.array(vs[(j + 1) % nv]); e = unit(b - a); nrm = np.array([-e[1], e[0]])  # links = binnen (CCW)
        return a + nrm * T, e
    (a1, e1), (a2, e2) = off_line(i - 1), off_line(i)
    A = np.array([[e1[0], -e2[0]], [e1[1], -e2[1]]]);
    tt = np.linalg.solve(A, a2 - a1); iv.append(a1 + e1 * tt[0])
for i in range(nv):
    a = np.array(vs[i]); b = np.array(vs[(i + 1) % nv])
    if abs(a[0] - X_TOWER1) < 1e-6 and abs(b[0] - X_TOWER1) < 1e-6: continue   # westkant = toren
    e = unit(b - a); nin = np.array([-e[1], e[0]])
    nm = "lange muur N" if (a[1] > YN - 1e-6 and b[1] > YN - 1e-6) else ("lange muur Z" if (a[1] < -YN + 1e-6 and b[1] < -YN + 1e-6) else f"koorsluiting {i}")
    p = wall(nm, a, b, nin, group="schip", color=WOOD)
    ia, ib = iv[i], iv[(i + 1) % nv]
    sa = p.loc((ia[0], ia[1], 0))[0]; sb = p.loc((ib[0], ib[1], 0))[0]
    if abs(a[0] - X_TOWER1) < 1e-6: sa = p.loc((a[0], a[1], 0))[0]
    if abs(b[0] - X_TOWER1) < 1e-6: sb = p.loc((b[0], b[1], 0))[0]
    p.geom = rect(sa, sb, 0, Z_EAVE)
    choir_walls.append(add(p))
cw = {p.name: p for p in choir_walls}
# ramen: lichtbeuk schip (boven zijbeukdak) en koor (boven kooromgang)
for p, yy in ((cw["lange muur N"], YN), (cw["lange muur Z"], -YN)):
    for i in range(N_BAYS):
        window(p, (X_TOWER1 + (i + 0.5) * BAY, yy, Z_AISLE_RIDGE + 3), m(2.4), Z_EAVE - Z_AISLE_RIDGE - 7)
    for xx in CHOIR_WIN:
        window(p, (xx, yy, Z_AISLE + T + 4), m(2.4), Z_EAVE - Z_AISLE - T - 9)
for nm, p in cw.items():
    if nm.startswith("koorsluiting"):
        s_mid = (p.geom.bounds[0] + p.geom.bounds[2]) / 2
        X = p.world(s_mid, Z_AISLE + T + 4)
        window(p, X, m(2.4), Z_EAVE - Z_AISLE - T - 9)

# spanten middenschip/koor (dwars, YZ-vlak)
def cross_rib(name, x, y0, y1, planes, zmax=400, group="spant", side_tabs=True, top=True):
    p = Panel(name, (x + T, y1, 0), (0, -1, 0), (0, 0, 1), Polygon(), group, WOOD2)  # n = -x: dikte x..x+T
    p.geom = rect(0, y1 - y0, 0, zmax); p.clip_below(planes)
    if side_tabs:
        add_edge_tabs(p, (0, 0), (0, min(30, Z_AISLE)), n=1, tl=6) if False else None
    return p
def finish_rib(p, side_edges=(), top_planes=(), zr=(0, 45), depth=T):
    bottom_tabs(p)
    for s in side_edges:
        g = p.geom; ws = [c[1] for c in g.exterior.coords if abs(c[0] - s) < 1e-6]
        if ws:
            h = min(max(ws), zr[1]); L = h - zr[0]
            add_edge_tabs(p, (s, zr[0]), (s, h), n=max(1, min(2, int(L // 20))), tl=min(7, L / 2.5), depth=depth)
    if top_planes: auto_top_tabs(p, top_planes)
    add(p)

NAVE_PL = SYS_N["planes"]
if SPAARZAAM:   # westkant (toren), midden schip, beide kanten van de viering, koorsluiting
    rib_x = [X_TOWER1 + 1.5, X_TOWER1 + 3 * BAY, X_NAVE1 - 1.5, X_TR1 + 1.5] + CHOIR_RIBS
else:
    rib_x = [X_TOWER1 + 1.5, X_TOWER1 + 1 * BAY, X_TOWER1 + 2 * BAY, X_TOWER1 + 3 * BAY, X_TOWER1 + 4 * BAY, X_NAVE1 - 1.5,
             X_TR1 + 1.5] + CHOIR_RIBS
for i, x in enumerate(rib_x):
    p = cross_rib(f"spant schip {i+1}", x - T / 2, -(YN - T), YN - T, NAVE_PL)
    finish_rib(p, side_edges=(0, 2 * (YN - T)), top_planes=NAVE_PL)
# radiale spanten in de koorsluiting
for ang in (45, 0, -45):
    r0 = 6.0; r1 = YN - T - 1.3     # 1.3 mm vrij van de muur: daar zit het maaswerk achter het raam
    d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0]); nrm = np.cross(EZ, d)
    O = np.array([APSE_C, 0, 0]) + d * r0 - nrm * T / 2
    p = Panel(f"spant sluiting {ang}", O, d, EZ, Polygon(), "spant", WOOD2)
    if p.n @ nrm < 0: p = Panel(p.name, np.array([APSE_C, 0, 0]) + d * r0 + nrm * T / 2, d, -EZ, Polygon(), "spant", WOOD2)
    # eenvoudiger: u = d, v = z, n = d x z
    p = Panel(f"spant sluiting {ang}", np.array([APSE_C, 0, 0]) + d * r0 + np.cross(d, EZ) * (-T / 2), d, EZ, Polygon(), "spant", WOOD2)
    p.geom = rect(0, r1 - r0, 0, 400); p.clip_below(NAVE_PL)
    finish_rib(p, side_edges=(r1 - r0,), top_planes=NAVE_PL, zr=(37, 46), depth=T + 1.3)

# ================================================================ TRANSEPT
TRW = {}
for sg, tag in ((1, "N"), (-1, "Z")):
    yo = sg * YA
    for nm, xw, inw in ((f"transept {tag} W", X_NAVE1, 1), (f"transept {tag} O", X_TR1, -1)):
        p = wall(nm, (xw, sg * YN), (xw, yo), (inw, 0), group="transept", color=WOOD)
        p.geom = rect(p.s0, p.s1, 0, Z_EAVE)
        # twee hoge ramen boven de daken van zijbeuk/kooromgang (zie foto's van het noordtransept)
        for yy in (YN + 12.5, YN + 28.0):
            window(p, (xw, sg * yy, Z_AISLE + 8), m(2.4), Z_EAVE - Z_AISLE - 13)
        TRW[nm] = add(p)
    g = wall(f"transeptgevel {tag}", (X_NAVE1, yo), (X_TR1, yo), (0, -sg), group="transept", color=WOOD)
    sa = g.loc((X_NAVE1, yo, 0))[0]; sb = g.loc((X_TR1, yo, 0))[0]
    lo, hi = min(sa, sb), max(sa, sb)
    g.geom = rect(lo + T, hi - T, 0, Z_EAVE)            # vlakke gevel tot de goot; het dak is afgewolfd (schild)
    add_edge_tabs(g, (lo + T, 0), (lo + T, Z_EAVE), fingers=True); add_edge_tabs(g, (hi - T, 0), (hi - T, Z_EAVE), fingers=True)
    window(g, ((X_NAVE1 + X_TR1) / 2, yo, m(3)), m(5.5), m(19))
    # geen deur: de enige ingang is het portaal. Het lipje van het schildspantje zit boven het raam, zodat er
    # onderaan de gevel geen zichtbare sleuf zit
    add(g)
    # spanten transept (XZ-vlak)
    for j, yy in enumerate((sg * (YN + YA) / 2,) if SPAARZAAM else (sg * m(9.0), sg * m(14.0))):
        p = Panel(f"spant transept {tag}{j+1}", (X_NAVE1 + T, yy + T / 2, 0), (1, 0, 0), (0, 0, 1), Polygon(), "spant", WOOD2)
        p.geom = rect(0, X_TR1 - X_NAVE1 - 2 * T, 0, 400); p.clip_below(SYS_T["planes"])
        finish_rib(p, side_edges=(0, X_TR1 - X_NAVE1 - 2 * T), top_planes=SYS_T["planes"], zr=(37, 46))
    # schildspantje: draagt het schild en houdt het met een lipje vast (staat haaks op het schild)
    y_a, y_b = sorted([sg * ((YN + YA) / 2 + T / 2 + 2.0), sg * (YA - T)])
    p = cross_rib(f"spant schild {tag}", (X_NAVE1 + X_TR1) / 2 - T / 2, y_a, y_b, SYS_T["planes"])
    s_gevel = 0.0 if sg > 0 else (y_b - y_a)
    finish_rib(p, side_edges=(s_gevel,), top_planes=[P_TSN if sg > 0 else P_TSZ], zr=(Z_EAVE - 12, Z_EAVE - 2))   # boven het raam, niet bij de deur
    for p in TRW.values():
        pass
for p in TRW.values():
    window(p, None, 0, 0) if False else None

# ================================================================ ZIJBEUKEN + PORTALEN
for sg, tag, SYS in ((1, "N", SYS_AN), (-1, "Z", SYS_AS)):
    yo = sg * YA
    # buitenmuur met zaagtand-bovenkant (gevels van de dwarskapjes)
    p = wall(f"zijbeuk {tag} buitenmuur", (X_TOWER1, yo), (X_NAVE1, yo), (0, -sg), group="zijbeuk", color=WOOD)
    p.geom = rect(p.s0, p.s1, 0, 400); p.clip_below_systems(SYS)
    APL = [pl for sy in SYS for pl in sy["planes"]]
    bottom_tabs(p); auto_top_tabs(p, APL)
    for i in range(N_BAYS - 1):              # laatste travee zit achter het portaal
        window(p, (X_TOWER1 + (i + 0.5) * BAY, yo, m(3.0)), m(3.0), m(10.5))
    add(p)
    aw = p
    # westmuur zijbeuk
    pw = wall(f"zijbeuk {tag} west", (X_TOWER1, sg * YN), (X_TOWER1, yo), (1, 0), group="zijbeuk", color=WOOD)
    s_in = pw.loc((X_TOWER1, sg * YN, 0))[0]; s_out = pw.loc((X_TOWER1, yo - sg * T, 0))[0]
    pw.geom = rect(s_in, s_out, 0, Z_AISLE)
    add_edge_tabs(pw, (s_out, 0), (s_out, Z_AISLE), fingers=True, n=2)
    bottom_tabs(pw); add(pw)
    # spant (zaagtand) halverwege de zijbeuk (niet nodig: de dakjes worden gelijmd op buitenmuur en lange muur)
    if not SPAARZAAM:
        ym = sg * (YN + YA) / 2
        r = Panel(f"spant zijbeuk {tag}", (X_TOWER1 + T, ym + T / 2, 0), (1, 0, 0), (0, 0, 1), Polygon(), "spant", WOOD2)
        r.geom = rect(0, X_NAVE1 - X_TOWER1 - T, 0, 400); r.clip_below_systems(SYS)
        finish_rib(r, side_edges=(0,), top_planes=APL)    # alleen lipje in de westmuur (zelfde subassemblage)
    # portaal (verlengde laatste travee)
    xp0 = X_TOWER1 + (N_BAYS - 1) * BAY
    yp = sg * YP
    for nm, xw, inw in ((f"portaal {tag} W", xp0, 1), (f"portaal {tag} O", X_NAVE1, -1)):
        q = wall(nm, (xw, yo), (xw, yp), (inw, 0), group="portaal", color=WOOD)
        q.geom = rect(q.s0, q.s1, 0, Z_AISLE)
        bottom_tabs(q); add(q)
    g = wall(f"portaalgevel {tag}", (xp0, yp), (X_NAVE1, yp), (0, -sg), group="portaal", color=WOOD)
    sa = g.loc((xp0, yp, 0))[0]; sb = g.loc((X_NAVE1, yp, 0))[0]; lo, hi = min(sa, sb), max(sa, sb)
    g.geom = rect(lo + T, hi - T, 0, Z_AISLE).union(rect(lo, hi, Z_AISLE, 400)); g.clip_below(SYS[-1]["planes"])
    add_edge_tabs(g, (lo + T, 0), (lo + T, Z_AISLE), fingers=True, n=2); add_edge_tabs(g, (hi - T, 0), (hi - T, Z_AISLE), fingers=True, n=2)
    bottom_tabs(g); auto_top_tabs(g, SYS[-1]["planes"])
    # portaal zoals op foto 40/48: hoge spitsboog, bovenin glas (open), onderin een dubbele deur (gegraveerd)
    xm_ = (xp0 + X_NAVE1) / 2
    window(g, (xm_, yp, m(4.2)), m(2.6), m(7.0))                               # glas boven de deur
    g.gravure.append(boog_vorm(g, (xm_, yp, 0.4), m(3.6), m(11.9) - 0.4))           # omlijsting van de spitsboog
    ds_, dw_, _ = g.loc((xm_, yp, 0.0)); dh_ = m(3.8); dl_ = m(1.15); gap_ = 0.35
    g.gravure.append(rect(ds_ - dl_ - gap_ / 2, ds_ - gap_ / 2, dw_ + 0.6, dw_ + dh_))   # linker deurvleugel
    g.gravure.append(rect(ds_ + gap_ / 2, ds_ + dl_ + gap_ / 2, dw_ + 0.6, dw_ + dh_))   # rechter deurvleugel
    add(g)

# ================================================================ KOOROMGANG + KAPELLENKRANS
amb_pts = [(X_TR1, Y_AMB)]
NCH = 7
for i in range(NCH + 1):
    th = math.radians(90 - 180 * i / NCH)
    amb_pts.append((APSE_C + (X_AMB_END - APSE_C) * math.cos(th), Y_AMB * math.sin(th)))
amb_pts.append((X_TR1, -Y_AMB))
amb_poly = Polygon(amb_pts)
if not amb_poly.exterior.is_ccw: amb_pts = amb_pts[::-1]; amb_poly = Polygon(amb_pts)
HP_AMB = HPlane(Z_AISLE)
amb_roof = add(Panel("kooromgang dak", (0, 0, Z_AISLE), (1, 0, 0), (0, 1, 0),
                     amb_poly.buffer(OVH, join_style=2).intersection(box(X_TR1, -500, 1000, 500)).difference(choir_outline),
                     "kooromgang", STONE))
vs = list(amb_poly.exterior.coords)[:-1]; nv = len(vs)
def off_vertex(i):
    def off_line(j):
        a = np.array(vs[j % nv]); b = np.array(vs[(j + 1) % nv]); e = unit(b - a); return a + np.array([-e[1], e[0]]) * T, e
    (a1, e1), (a2, e2) = off_line(i - 1), off_line(i)
    tt = np.linalg.solve(np.array([[e1[0], -e2[0]], [e1[1], -e2[1]]]), a2 - a1); return a1 + e1 * tt[0]
amb_walls = []
for i in range(nv):
    a = np.array(vs[i]); b = np.array(vs[(i + 1) % nv])
    if abs(a[0] - X_TR1) < 1e-6 and abs(b[0] - X_TR1) < 1e-6: continue
    e = unit(b - a); nin = np.array([-e[1], e[0]])
    p = wall(f"kooromgang {i}", a, b, nin, group="kooromgang", color=WOOD)
    ia, ib = off_vertex(i), off_vertex(i + 1)
    sa = p.loc((*ia, 0))[0] if abs(a[0] - X_TR1) > 1e-6 else p.loc((*a, 0))[0]
    sb = p.loc((*ib, 0))[0] if abs(b[0] - X_TR1) > 1e-6 else p.loc((*b, 0))[0]
    p.geom = rect(sa, sb, 0, Z_AISLE)
    bottom_tabs(p); auto_top_tabs(p, [HP_AMB], nforce=2, extra=1.5)
    L = abs(sb - sa)
    if L > 30:
        yy = a[1]
        for x0_, x1_ in CHOIR_ARC:
            window(p, ((x0_ + x1_) / 2, yy, m(2.5)), m(2.4), m(8))
    else:
        window(p, p.world((sa + sb) / 2, m(2.5)), m(2.4), m(8))
    amb_walls.append(add(p))
# balustrade (borstwering) op de kooromgang
for i in range(nv):
    a = np.array(vs[i]); b = np.array(vs[(i + 1) % nv])
    if abs(a[0] - X_TR1) < 1e-6 and abs(b[0] - X_TR1) < 1e-6: continue
    e = unit(b - a); nin = np.array([-e[1], e[0]])
    e3 = np.append(e, 0.0)
    p = Panel(f"balustrade {i}", (a[0], a[1], Z_AISLE + T), e3, EZ, Polygon(), "kooromgang", STONE)
    if p.n @ np.append(nin, 0) < 0: p = Panel(p.name, (b[0], b[1], Z_AISLE + T), -e3, EZ, Polygon(), "kooromgang", STONE)
    ia, ib = off_vertex(i), off_vertex(i + 1)
    s_a = p.loc((*ia, 0))[0] if abs(a[0] - X_TR1) > 1e-6 else p.loc((*a, 0))[0]
    s_b = p.loc((*ib, 0))[0] if abs(b[0] - X_TR1) > 1e-6 else p.loc((*b, 0))[0]
    lo, hi = min(s_a, s_b), max(s_a, s_b)
    p.geom = rect(lo, hi, 0, m(1.5))
    add(p)
# spanten in de kooromgang (niet nodig: het dak rust op alle buitenmuren en klemt om het koor)
for ang in (() if SPAARZAAM else (50, 0, -50)):
    d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0])
    r0 = m(7.5)
    inner_amb = amb_poly.buffer(-T, join_style=2)
    side = np.cross(d, EZ)[:2]
    r1 = 1e9
    for off in (-T / 2, T / 2):
        o2 = np.array([APSE_C, 0.0]) + side * off
        ray = LineString([tuple(o2 + d[:2] * r0), tuple(o2 + d[:2] * 200)])
        hit = ray.intersection(inner_amb.exterior)
        pts = [hit] if isinstance(hit, Point) else list(hit.geoms)
        r1 = min(r1, min(float(np.dot(np.array([q.x, q.y]) - o2, d[:2])) for q in pts))
    p = Panel(f"spant kapel {ang}", np.array([APSE_C, 0, 0]) + d * r0 + np.cross(d, EZ) * (-T / 2), d, EZ, Polygon(), "spant", WOOD2)
    p.geom = rect(0, r1 - r0, 0, Z_AISLE)
    finish_rib(p, side_edges=(), top_planes=[HP_AMB])     # staat los in de grondplaat

# ================================================================ ARCADES EN OPEN SPANTEN (doorkijk)
# Interieur (foto's RCE / Commons): stenen spitsboog-kruisribgewelven die hoog aanzetten, met per travee een houten
# trekbalk op aanzethoogte. Een spant laat dat zien zonder extra onderdelen: twee schalken (smalle staanders langs de
# muur), een trekbalk en daarboven de open spitsboog van het gewelf (gordelboog).
Z_AANZET = m(18.5)      # aanzet van de gewelven
SCHALK, BALK = 2.5, 2.2
def gewelfspant(p):
    b = p.geom.bounds; sm = (b[0] + b[2]) / 2; wd = (b[2] - b[0]) - 2 * SCHALK
    holes = [rect(sm - wd / 2, sm + wd / 2, ARC_Z0, Z_AANZET),                                   # het schip onder de trekbalk
             boog_vorm(p, p.world(sm, Z_AANZET + BALK), wd, wd * 0.866)]                         # gewelfboog boven de balk
    for h in holes:
        p.windows.append(h)
        if not hasattr(p, "winspec"): p.winspec = []
        p.winspec.append(dict(kind="gewelf", s=sm, w=0, width=wd, height=0))
def arcade(p, X, width, height):
    window(p, X, width, height); p.winspec[-1]["kind"] = "arcade"
PN = {p.name: p for p in panels}
# sleuven in de lange muren (spanten + transeptmuren) waar arcades minstens 2.5 mm vandaan blijven
SLOTS_X = [(x - T / 2, x + T / 2) for x in rib_x] + [(X_NAVE1, X_NAVE1 + T), (X_TR1 - T, X_TR1)]
def shrink(lo, hi, slots=SLOTS_X, mg=2.5):
    for a_, b_ in slots:
        if b_ <= (lo + hi) / 2: lo = max(lo, b_ + mg)
        else: hi = min(hi, a_ - mg)
    return lo, hi
for nm, yy in (("lange muur N", YN), ("lange muur Z", -YN)):
    p = PN[nm]
    for i in range(N_BAYS):                                   # schip -> zijbeuken
        lo_, hi_ = shrink(X_TOWER1 + i * BAY + 3.5, X_TOWER1 + (i + 1) * BAY - 3.5)
        arcade(p, ((lo_ + hi_) / 2, yy, ARC_Z0), hi_ - lo_, ARC_H)
    arcade(p, ((X_NAVE1 + X_TR1) / 2, yy, ARC_Z0), 25.0, 76.0)   # viering -> transept
    for x0_, x1_ in CHOIR_ARC:                                  # koor -> kooromgang
        arcade(p, ((x0_ + x1_) / 2, yy, ARC_Z0), x1_ - x0_, ARC_H + 2)
for nm, p in PN.items():
    if nm.startswith("koorsluiting"):
        s_mid = (p.geom.bounds[0] + p.geom.bounds[2]) / 2
        arcade(p, p.world(s_mid, ARC_Z0), 8.0, ARC_H + 2)
    if nm.startswith("spant schip") or nm.startswith("spant transept"):
        gewelfspant(p)
    if nm.startswith("spant zijbeuk"):
        xs0, xs1 = X_TOWER1 + T, X_NAVE1
        for i in range(N_BAYS):
            lo_ = max(X_TOWER1 + i * BAY + 4, xs0 + 5); hi_ = min(X_TOWER1 + (i + 1) * BAY - 4, xs1 - 5)
            arcade(p, ((lo_ + hi_) / 2, p.O[1], ARC_Z0), hi_ - lo_, ARC_H)
    if nm.startswith("spant kapel"):
        L_ = p.geom.bounds[2]
        arcade(p, p.world(L_ / 2 - 1, ARC_Z0), L_ - 10, ARC_H)
    if nm.startswith("transept") and (nm.endswith(" W") or nm.endswith(" O")):
        sg_ = 1 if " N " in nm else -1
        if nm.endswith(" W"):
            spans = [(YN + 3.5, (YN + YA) / 2 - T / 2 - 3), ((YN + YA) / 2 + T / 2 + 2.5, YA - T - 2)]
        else:
            spans = [(YN + 3.5, Y_AMB - T - 2.5)]
        for a_, b_ in spans:
            arcade(p, (p.O[0], sg_ * (a_ + b_) / 2, ARC_Z0), b_ - a_, ARC_H)

# ================================================================ onderlipjes + ramen uitsnijden
for p in panels:
    if getattr(p, "base", False) or p.group in ("muur", "toren", "schip", "transept", "bijgebouw", "zijbeuk", "portaal", "kooromgang", "spant"):
        if p.group == "dak" or p.name.startswith(("balustrade", "spits", "toren dekplaat", "kooromgang dak", "bijgebouw N dak", "bijgebouw Z dak")):
            continue
        if abs(p.v @ EZ - 1) < 1e-9 and abs(p.O[2]) < 1e-9:   # verticaal paneel dat op de grond staat
            bottom_tabs_now(p)
for p in panels:
    for wdw in p.windows:
        p.geom = p.geom.difference(wdw)

# ================================================================ MAASWERK (inzetstukjes 1 mm, optioneel)
import maaswerk
T_MAAS = 1.0
MAASWERK_KLEM = True   # True: klemstuk in de raamopening (lijmvrij); False: met plakrand achter het raam (lijmen)
maas = []
for p in panels:
    for wd, spec in zip(p.windows, getattr(p, "winspec", [])):
        if spec["kind"] != "raam" or p.group == "toren" or spec["w"] < 1e-6:   # geen arcades, galmgaten of deuren
            continue
        tr = maaswerk.tracery(wd, spec["s"], spec["w"], spec["width"], spec["height"])
        O = p.O if MAASWERK_KLEM else p.O + p.n * T   # klem: in de opening, gelijk met de buitenkant; anders tegen de binnenkant
        maas.append(dict(name=f"maaswerk {p.name}", host=p.name, O=O, u=p.u, v=p.v, geom=tr, raam=wd))

# ================================================================ lipjes -> sleuven
def tab_box_local(src, tab, dst):
    pts = []
    for (s, w) in list(tab.exterior.coords)[:-1]:
        for c in (0.0, T):
            pts.append(dst.loc(src.world(s, w, c)))
    return np.array(pts)

def clip_slab_hull(P):
    # convexe romp van (doos ∩ plaat 0<=c<=T), geprojecteerd
    from itertools import combinations
    hullpts = [p for p in P if -1e-6 <= p[2] <= T + 1e-6]
    for i, j in combinations(range(len(P)), 2):
        a, b = P[i], P[j]
        for cz in (0.0, T):
            if (a[2] - cz) * (b[2] - cz) < 0:
                tt = (cz - a[2]) / (b[2] - a[2]); hullpts.append(a + (b - a) * tt)
    if len(hullpts) < 3: return None
    cs = [p[2] for p in hullpts]
    if max(cs) - min(cs) < 0.05: return None
    from shapely.geometry import MultiPoint
    h = MultiPoint([(p[0], p[1]) for p in hullpts]).convex_hull
    return h if h.area > 1e-3 else None

report = []
orphans = []
verbindingen = []   # (bron-paneel, gastheer-paneel): een lipje van bron steekt in een sleuf van gastheer
for src in panels:
    newtabs = []
    for tab in src.tabs:
        hosts = []
        for dst in panels:
            if dst is src: continue
            if dst.name in getattr(src, "no_slot_from", set()) and src.name in getattr(dst, "no_slot_from", set()):
                continue
            P = tab_box_local(src, tab, dst)
            if P[:, 2].max() < -1e-6 or P[:, 2].min() > T + 1e-6: continue
            h = clip_slab_hull(P)
            if h is None: continue
            if h.intersection(dst.geom).area < 0.05: continue
            dst.geom = dst.geom.difference(h)
            dst.slots_from.append(src.name); hosts.append(dst.name); verbindingen.append((src, dst))
        if hosts:
            newtabs.append(tab); report.append((src.name, hosts))
        else:
            orphans.append(src.name)
            cc = tab.centroid; Wc = src.world(cc.x, cc.y, T / 2)
            print("  los lipje:", src.name, "lokaal", (round(cc.x, 1), round(cc.y, 1)), "wereld", np.round(Wc, 1))
    src.tabs = newtabs   # lipjes zonder gastheer weglaten
# kruisverbindingen met halverwege-inkepingen (bijv. het spitskruis) zijn ook klemverbindingen
for a_ in panels:
    for b_ in panels:
        if a_ is not b_ and b_.name in getattr(a_, "no_slot_from", set()) and a_.name in getattr(b_, "no_slot_from", set()) and id(a_) < id(b_):
            verbindingen.append((a_, b_))
for p in panels:
    p.geom = unary_union([p.geom] + p.tabs).buffer(0)
    p.geom = p.geom.simplify(0.001)

# splitsen van losse delen
final = []
for p in panels:
    g = p.geom
    parts = [g] if isinstance(g, Polygon) else [x for x in g.geoms if x.area > 2]
    for i, gg in enumerate(parts):
        q = Panel(p.name + (f" {chr(97+i)}" if len(parts) > 1 else ""), p.O, p.u, p.v, gg, p.group, p.color)
        q._orig = p
        q.gravure = p.gravure if len(parts) == 1 else []
        final.append(q)
panels = final
# unieke namen + nummers
seen = {}
for i, p in enumerate(panels):
    p.name = p.name.strip()
    if p.name in seen: seen[p.name] += 1; p.name = f"{p.name} ({seen[p.name]})"
    else: seen[p.name] = 1
    p.code = f"{i+1:03d}"

print(f"panelen: {len(panels)}, lipjes zonder gastheer weggelaten: {len(orphans)}")
# verbindingen per definitief onderdeel (voor de lijmvrij-controle)
_fin = {}
for q in panels: _fin.setdefault(id(q._orig), []).append(q.code)
_vb = sorted({tuple(sorted((a, b))) for s_, d_ in verbindingen for a in _fin.get(id(s_), []) for b in _fin.get(id(d_), [])})
json.dump(_vb, open(os.path.join(OUT, "verbindingen.json"), "w"))
print("klemverbindingen tussen onderdelen:", len(_vb))
from collections import Counter
print(Counter(orphans).most_common(10))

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
# gravure: dunne donkere lijnen (0,5 mm breed, 0,06 mm dik) net op de buitenkant, alleen voor de 3D-weergave
GRAV_BODIES = []
for p in panels:
    for gi, gp in enumerate(p.gravure):
        strip = gp.exterior.buffer(0.12, 8).buffer(0)
        sk = f"SKG{p.code}_{gi}"; Og = p.O - 0.06 * np.cross(p.u, p.v)
        cmds.append({"command": "sketch.create", "params": {"plane": {"origin": [round(float(v), 5) for v in Og],
                     "x_dir": [round(float(v), 7) for v in p.u], "y_dir": [round(float(v), 7) for v in p.v]}, "name": sk}})
        cmds.append({"command": "sketch.line", "params": {"points": ring_pts(strip.exterior), "closed": True, "infer": False}})
        for r in strip.interiors:
            cmds.append({"command": "sketch.line", "params": {"points": ring_pts(r), "closed": True, "infer": False}})
        cmds.append({"command": "sketch.finish", "params": {}})
        nmg = f"G{p.code} gravure {gi + 1}"
        cmds.append({"command": "solid.extrude", "params": {"sketch": sk, "distance": 0.06, "operation": "new", "body_name": nmg}})
        GRAV_BODIES.append(nmg)
if GRAV_BODIES: cmds.append({"command": "appearance.assign", "params": {"bodies": GRAV_BODIES, "color": "#4a3520"}})
colors = {}
for p in panels: colors.setdefault(p.color, []).append(f"{p.code} {p.name}")
for c, bs in colors.items():
    cmds.append({"command": "appearance.assign", "params": {"bodies": bs, "color": c}})
json.dump([{"code": p.code, "name": p.name, "group": p.group, "O": p.O.tolist(), "u": p.u.tolist(), "v": p.v.tolist(),
            "outline": [list(p.geom.exterior.coords)] + [list(r.coords) for r in p.geom.interiors], "color": p.color,
            "gravure": [list(gp.exterior.coords) for gp in p.gravure]}
           for p in panels], open(os.path.join(OUT, "panels.json"), "w"))
print("script geschreven:", len(cmds), "commando's")

# ---------------------------------------------------------------- maaswerk: plakrand achter het raam
RAND = 3.0   # breedte van de plakrand rondom het raam (mm), alleen bij MAASWERK_KLEM = False
def sample_world(q, step=0.5):
    """punten in en op de rand van een definitief paneel (wereldcoördinaten), 5 lagen in de dikte"""
    g = q.geom; b = g.bounds
    S, W = np.meshgrid(np.arange(b[0], b[2] + step, step), np.arange(b[1], b[3] + step, step))
    S, W = S.ravel(), W.ravel()
    import shapely as _sh
    k = _sh.contains_xy(g, S, W); S, W = list(S[k]), list(W[k])
    for ring in [g.exterior] + list(g.interiors):
        L = ring.length
        for i in range(max(4, int(L / 0.3))):
            pt = ring.interpolate(i * L / max(4, int(L / 0.3))); S.append(pt.x); W.append(pt.y)
    S, W = np.array(S), np.array(W)
    pts = [q.O + np.outer(S, q.u) + np.outer(W, q.v) + (f * T) * q.n for f in (0.02, 0.25, 0.5, 0.75, 0.98)]
    return np.vstack(pts)
byname = {p.name: p for p in panels}
_cache = {}
geplaatst = {}   # per muur: al gebruikte plakranden
for q in ([] if MAASWERK_KLEM else maas):
    host = byname[q["host"]]
    win = q["raam"]
    zone = win.buffer(RAND + 1.0, join_style=2)
    zb = zone.bounds
    # wereld-bbox van de zone (voor snelle selectie van buren)
    corners = np.array([host.world(x, y, c) for x in (zb[0], zb[2]) for y in (zb[1], zb[3]) for c in (T, T + T_MAAS)])
    lo, hi = corners.min(0) - 1, corners.max(0) + 1
    verboden = []
    for o in panels:
        if o is host: continue
        if o.name not in _cache: _cache[o.name] = sample_world(o)
        X = _cache[o.name]
        m_ = np.all((X >= lo) & (X <= hi), axis=1)
        if not m_.any(): continue
        L = np.array([host.loc(x) for x in X[m_]])
        k = (L[:, 2] > T - 0.05) & (L[:, 2] < T + T_MAAS + 0.05)
        if k.any():
            from shapely.geometry import MultiPoint
            verboden.append(MultiPoint([tuple(v) for v in L[k, :2]]).buffer(0.6))
    rand = win.buffer(RAND, join_style=2).difference(win).intersection(host.geom)
    if verboden: rand = rand.difference(unary_union(verboden).buffer(0.3))
    if host.name in geplaatst: rand = rand.difference(geplaatst[host.name].buffer(0.5))
    rand = rand.buffer(-0.45, join_style=2).buffer(0.45, join_style=2)     # geen flinterdunne stukjes
    nieuw = unary_union([q["geom"], rand]).buffer(0)
    if nieuw.geom_type != "Polygon":
        nieuw = max(nieuw.geoms, key=lambda g: g.intersection(win).area)   # alleen wat aan het maaswerk vastzit
    q["geom"] = nieuw.simplify(0.001)
    geplaatst[host.name] = unary_union([geplaatst.get(host.name, Polygon()), nieuw])

# maaswerk: apart script + panelenlijst (dikte T_MAAS)
mc = []
for i, q in enumerate(maas, 1):
    q["code"] = f"M{i:02d}"
    sk = f"SKM{i:02d}"
    mc.append({"command": "sketch.create", "params": {"plane": {"origin": [round(float(v), 5) for v in q["O"]],
               "x_dir": [round(float(v), 7) for v in q["u"]], "y_dir": [round(float(v), 7) for v in q["v"]]}, "name": sk}})
    mc.append({"command": "sketch.line", "params": {"points": ring_pts(q["geom"].exterior), "closed": True, "infer": False}})
    for r in q["geom"].interiors:
        if Polygon(r).area < 0.05 or len(ring_pts(r)) < 3: continue
        mc.append({"command": "sketch.line", "params": {"points": ring_pts(r), "closed": True, "infer": False}})
    mc.append({"command": "sketch.finish", "params": {}})
    mc.append({"command": "solid.extrude", "params": {"sketch": sk, "distance": T_MAAS, "operation": "new", "body_name": f"{q['code']} {q['name']}"}})
mc.append({"command": "appearance.assign", "params": {"bodies": [f"{q['code']} {q['name']}" for q in maas], "color": "#efe6d2"}})

# ---------------------------------------------------------------- groeperen in SolidCraft (componenten)
def groep(name):
    n = name
    if n == "grondplaat": return "Grondplaat"
    if n.startswith(("toren", "spits")): return "Toren"
    if n.startswith("bijgebouw"): return "Bijgebouwen"
    if n.startswith("dak"): return "Daken"
    if n.startswith(("lange muur", "koorsluiting", "spant schip", "spant sluiting")): return "Kern schip en koor"
    for side, nm in (("N", "noord"), ("Z", "zuid")):
        if n in (f"transept {side} W", f"transept {side} O", f"transeptgevel {side}") or n.startswith((f"spant transept {side}", f"spant schild {side}")): return f"Transept {nm}"
        if n.startswith(f"zijbeuk {side}") or n.startswith(f"spant zijbeuk {side}"): return f"Zijbeuk {nm}"
        if n.startswith((f"portaal {side}", f"portaalgevel {side}")): return f"Portaal {nm}"
    if n.startswith(("kooromgang", "balustrade", "spant kapel")): return "Kooromgang"
    return "Overig"
GROEPEN = ["Grondplaat", "Toren", "Bijgebouwen", "Kern schip en koor", "Transept noord", "Transept zuid", "Zijbeuk noord",
           "Zijbeuk zuid", "Portaal noord", "Portaal zuid", "Kooromgang", "Daken", "Overig"]
leden = {g: [f"{p.code} {p.name}" for p in panels if groep(p.name) == g] for g in GROEPEN}
grp = [{"command": "component.create", "params": {"name": "Bouwpakket 3 mm", "activate": False}}]
for g in GROEPEN:
    if not leden[g]: continue
    grp.append({"command": "component.create", "params": {"name": g, "parent": "Bouwpakket 3 mm", "activate": False}})
    grp.append({"command": "browser.reparent", "params": {"bodies": leden[g], "component": g}})
if GRAV_BODIES:
    grp.append({"command": "component.create", "params": {"name": "Gravure", "parent": "Bouwpakket 3 mm", "activate": False}})
    grp.append({"command": "browser.reparent", "params": {"bodies": GRAV_BODIES, "component": "Gravure"}})
grp.append({"command": "component.create", "params": {"name": "Maaswerk 1 mm (optioneel)", "activate": False}})
grp.append({"command": "browser.reparent", "params": {"bodies": [f"{q['code']} {q['name']}" for q in maas], "component": "Maaswerk 1 mm (optioneel)"}})
# één script: bouwpakket + maaswerk + groepering
json.dump({"commands": cmds + mc + grp}, open(os.path.join(OUT, "bovenkerk_model.json"), "w"), indent=0)
print("groepen:", {g: len(v) for g, v in leden.items() if v})
json.dump([{"code": q["code"], "name": q["name"], "group": "maaswerk", "t": T_MAAS, "O": q["O"].tolist(), "u": q["u"].tolist(), "v": q["v"].tolist(),
            "outline": [list(q["geom"].exterior.coords)] + [list(r.coords) for r in q["geom"].interiors], "color": "#efe6d2"}
           for q in maas], open(os.path.join(OUT, "maaswerk.json"), "w"))
print("maaswerk:", len(maas), "inzetstukjes")
# klemverbinding maaswerk <-> muur (voor de lijmvrij-controle)
json.dump([[q["code"], byname[q["host"]].code] for q in maas] if MAASWERK_KLEM else [], open(os.path.join(OUT, "verbindingen_maaswerk.json"), "w"))

# subassemblages: worden eerst in de hand in elkaar gezet en dan als geheel op de grondplaat gezet
SUB = [("Toren", lambda n: re.match(r"toren [NZWO]$", n)),
       ("Kern schip + koor", lambda n: n.startswith(("lange muur", "koorsluiting", "spant schip", "spant sluiting"))),
       ("Transeptarm N", lambda n: n in ("transept N W", "transept N O", "transeptgevel N") or n.startswith(("spant transept N", "spant schild N"))),
       ("Transeptarm Z", lambda n: n in ("transept Z W", "transept Z O", "transeptgevel Z") or n.startswith(("spant transept Z", "spant schild Z"))),
       ("Zijbeuk N", lambda n: n in ("zijbeuk N buitenmuur", "zijbeuk N west", "spant zijbeuk N")),
       ("Zijbeuk Z", lambda n: n in ("zijbeuk Z buitenmuur", "zijbeuk Z west", "spant zijbeuk Z")),
       ("Portaal N", lambda n: n in ("portaal N W", "portaal N O", "portaalgevel N")),
       ("Portaal Z", lambda n: n in ("portaal Z W", "portaal Z O", "portaalgevel Z")),
       ("Bijgebouw N", lambda n: n in ("bijgebouw N W", "bijgebouw N buiten")),
       ("Bijgebouw Z", lambda n: n in ("bijgebouw Z W", "bijgebouw Z buiten"))]
json.dump([(nm, [p.code for p in panels if f(p.name)]) for nm, f in SUB], open(os.path.join(OUT, "subassemblages.json"), "w", encoding="utf8"),
          ensure_ascii=False, indent=1)
