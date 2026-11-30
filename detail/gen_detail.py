"""Bovenkerk Kampen - gedetailleerd massief model voor SolidCraft (schaal 1:100).

Anders dan de lasergesneden maquette (gen.py, 1:300, 3 mm panelen) is dit een
'digitale tweeling': muren met echte dikte, nissen, ramen met maaswerk en glas,
pijlers, arcades, gewelven, steunberen, pinakels, de achtkantige spits op een
schildvoet, dakruiter, traptoren, kapellenkrans met eigen kapjes, portalen.

Alle maten in METERS (werkelijk); bij het schrijven x SC (mm in SolidCraft).
Assen als gen.py: x = lengteas vanaf de westgevel van de toren, y = noord, z = omhoog.
Bronnen per maat: detail/MATEN.md.

Uitvoer: detail/bovenkerk_detail.json (SolidCraft-script),
         detail/materialen.json (body -> materiaal), detail/onderdelen.json (samenvatting).
"""
import json, math, os, sys
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, box, Point
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import maaswerk as MW   # traceringspatroon van de maquette (werkt in maquette-mm, 1:300)

SC = 10.0   # 1 m = 10 mm  -> 1:100

# ================================================================ MATEN (m) - zie MATEN.md
TW = 10.5                 # toren: breedte (vierkant), x 0..TW
YN = 5.25                 # buitenvlak lichtbeuk (schip/koor) uit de as
Z_EAVE, Z_RIDGE = 26.8, 33.6
ALPHA = math.atan((Z_RIDGE - Z_EAVE) / YN)          # 52 graden
X_NAVE0, X_NAVE1 = TW, 42.9                         # schip
N_BAYS = 5; BAY = (X_NAVE1 - X_NAVE0) / N_BAYS      # 6.48
X_TR0, X_TR1 = X_NAVE1, 53.4                        # transept
YA = 17.25                                          # buitenmuur zijbeuken / transeptgevels
Y_MID = 11.25                                       # tweede pijlerrij (vijfbeukig)
Z_AISLE, Z_AISLE_RIDGE = 12.6, 17.3
APSE_C = 67.2; R8 = YN / math.cos(math.radians(22.5))
Y_AMB = 13.5; X_AMB_END = 81.6; N_CHAP = 7
Z_TOWER = 40.0
TOWER_STAGES = [0.0, 11.0, 20.5, 30.0, Z_TOWER]
Z_NEEDLE0, Z_APEX, Z_VANE = 44.5, 68.0, 71.5
YP = 23.4; X_PORT0 = X_NAVE1 - BAY                  # portalen in de laatste travee, tegen het transept
Z_PORT_EAVE = 9.5
X_ANNEX0, Y_ANNEX, Z_ANNEX = 1.5, 15.8, 4.5
Z_VAULT_CROWN = 27.0                                # binnenhoogte gewelf (Reliwiki)
Z_VAULT_SPRING = 19.6                               # aanzet hoofdgewelven: kapitelen van de schalken (interieurfoto's)
Z_ARC_NAVE = 14.3                                   # top arcade schip -> binnenste zijbeuk (foto's: tot ruim halve hoogte)
Z_AISLE_IN = (8.5, 11.4, 15.0)                      # binnenste zijbeuk: aanzet, top dwarsboog (onder de kilgoot), top langsboog (onder de dwarskap)
Z_AISLE_OUT = (8.0, 11.4, 11.4)                     # buitenste zijbeuk (onder het schild van de dwarskap)
Z_AMB = (7.6, 11.2)                                 # kooromgang en kapellen

T_WALL = 1.0; T_TOWER = 2.0; T_AISLE = 0.9; T_ROOF = 0.35; OVH = 0.5
SKIN = 0.35               # diepte van nissen en blindtracering (minstens een nop op minifig-schaal)

# ================================================================ uitvoer
CMDS = []; MAT = {}; COMP = {}; NAMES = set()
_sk = [0]

def uniq(name):
    n, k = name, 2
    while n in NAMES: n = f"{name} {k}"; k += 1
    NAMES.add(n); return n

def _loops(geom):
    gs = [geom] if isinstance(geom, Polygon) else list(getattr(geom, "geoms", []))
    out = []
    for g in gs:
        if g.is_empty or g.area < 1e-4: continue
        g = g.simplify(0.003)
        out.append(list(g.exterior.coords)[:-1])
        for r in g.interiors:
            if Polygon(r).area > 1e-4: out.append(list(r.coords)[:-1])
    return out

def prism(name, O, u, v, poly, d, mat, comp, direction="positive"):
    """2D-polygoon (shapely, in m, coords (s,t) langs u,v) op vlak O,u,v, d m dik langs n = u x v."""
    loops = _loops(poly)
    if not loops: return None
    name = uniq(name); _sk[0] += 1; sk = f"S{_sk[0]:04d}"
    O = [float(c) * SC for c in O]
    CMDS.append({"command": "sketch.create", "params": {"plane": {"origin": O, "x_dir": list(map(float, u)), "y_dir": list(map(float, v))}, "name": sk}})
    for L in loops:
        pts = []
        for a, b in L:
            q = [round(a * SC, 3), round(b * SC, 3)]
            if not pts or abs(q[0] - pts[-1][0]) + abs(q[1] - pts[-1][1]) > 0.004: pts.append(q)
        while len(pts) > 1 and abs(pts[0][0] - pts[-1][0]) + abs(pts[0][1] - pts[-1][1]) <= 0.004: pts.pop()
        if len(pts) < 3: continue
        CMDS.append({"command": "sketch.line", "params": {"points": pts, "closed": True, "infer": False}})
    CMDS.append({"command": "sketch.finish", "params": {}})
    p = {"sketch": sk, "distance": f"{d * SC:.4f} mm", "operation": "new", "body_name": name}
    if direction != "positive": p["direction"] = direction
    CMDS.append({"command": "solid.extrude", "params": p})
    MAT[name] = mat; COMP.setdefault(comp, []).append(name)
    return name

def hprism(name, poly, z0, z1, mat, comp):
    """horizontale plattegrond-polygoon, van z0 tot z1"""
    return prism(name, (0, 0, z0), (1, 0, 0), (0, 1, 0), poly, z1 - z0, mat, comp)

def loft_apex(name, pts3, apex, mat, comp):
    """piramide/spits: horizontale veelhoek (lijst (x,y), op hoogte z) naar een top"""
    (pts, z) = pts3
    name = uniq(name); _sk[0] += 1; a = f"S{_sk[0]:04d}"; _sk[0] += 1; b = f"S{_sk[0]:04d}"
    CMDS.append({"command": "sketch.create", "params": {"plane": {"origin": [0, 0, z * SC], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, "name": a}})
    CMDS.append({"command": "sketch.line", "params": {"points": [[x * SC, y * SC] for x, y in pts], "closed": True, "infer": False}})
    CMDS.append({"command": "sketch.finish", "params": {}})
    CMDS.append({"command": "sketch.create", "params": {"plane": {"origin": [0, 0, apex[2] * SC], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, "name": b}})
    CMDS.append({"command": "sketch.point", "params": {"point": [apex[0] * SC, apex[1] * SC], "id": "top"}})
    CMDS.append({"command": "sketch.finish", "params": {}})
    CMDS.append({"command": "solid.loft", "params": {"sections": [{"sketch": a}, {"sketch": b, "point": "top"}], "operation": "new", "body_name": name}})
    MAT[name] = mat; COMP.setdefault(comp, []).append(name)
    return name

def ngon(cx, cy, r, n, rot=None):
    rot = math.pi / n if rot is None else rot
    return [(cx + r * math.cos(rot + 2 * math.pi * i / n), cy + r * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]

def cyl(name, cx, cy, r, z0, z1, mat, comp, n=16):
    return hprism(name, Polygon(ngon(cx, cy, r, n)), z0, z1, mat, comp)

# ---------------------------------------------------------------- vormen in een muurvlak (s, z)
def arch(cx, z0, w, h, seg=10):
    """spitsboog (gelijkzijdig als h >= 0.866 w), onderkant-midden (cx, z0), breedte w, totale hoogte h"""
    hw = w / 2; r = w; hr = max(h - w * 0.866, 0.0)
    pts = [(cx - hw, z0), (cx + hw, z0), (cx + hw, z0 + hr)]
    for k in range(1, seg + 1):
        th = math.radians(60 * k / seg); pts.append((cx - hw + r * math.cos(th), z0 + hr + r * math.sin(th)))
    for k in range(1, seg + 1):
        th = math.radians(120 + 60 * k / seg); pts.append((cx + hw + r * math.cos(th), z0 + hr + r * math.sin(th)))
    return Polygon(pts).buffer(0)

def tracery_poly(cx, z0, w, h):
    """maaswerk (stenen stijlen) voor een raam van w x h, via maaswerk.py (rekent in maquette-mm)"""
    k = 10.0 / 3.0   # m -> maquette-mm
    win = MW.pointed_arch(cx * k, z0 * k, w * k, h * k)
    tr = MW.tracery(win, cx * k, z0 * k, w * k, h * k)
    return affinity.scale(tr, 1 / k, 1 / k, origin=(0, 0))

class Wall:
    """Rechte muur van P naar Q (plattegrond), buitenvlak op de lijn PQ, dikte naar 'inward'.
    profile: polygoon in (s, z) (s = afstand vanaf P); standaard rechthoek z0..z1."""
    def __init__(self, name, P, Q, z0, z1, t, mat, comp, inward=None, profile=None):
        self.name, self.mat, self.comp, self.t = name, mat, comp, t
        self.P = np.array(P, float); self.Q = np.array(Q, float)
        d = self.Q - self.P; self.L = float(np.linalg.norm(d)); self.u = d / self.L
        nrm = np.array([-self.u[1], self.u[0]])           # links van P->Q
        if inward is not None and np.dot(nrm, np.array(inward, float)) < 0: nrm = -nrm
        self.nin = nrm
        self.poly = profile if profile is not None else box(0, z0, self.L, z1)
        self.open = []      # echte openingen (door de hele muur)
        self.niches = []    # alleen in de buitenhuid (SKIN diep)
        self.windows = []   # (cx, z0, w, h) -> opening + maaswerk + glas
        self.extra = []

    def frame(self, off=0.0):
        """(O, u, v, richting) zodat de extrusie vanaf off (m binnen het buitenvlak) naar binnen gaat"""
        u3 = np.array([self.u[0], self.u[1], 0.0]); v3 = np.array([0, 0, 1.0])
        n = np.cross(u3, v3)
        O = np.array([self.P[0], self.P[1], 0.0]) + off * np.array([self.nin[0], self.nin[1], 0])
        dirn = "positive" if np.dot(n[:2], self.nin) > 0 else "negative"
        return O, u3, v3, dirn

    def window(self, cx, z0, w, h, tracery=True, glass=True):
        self.windows.append((cx, z0, w, h, tracery, glass))
    def opening(self, poly): self.open.append(poly)
    def niche(self, poly): self.niches.append(poly)

    def build(self):
        wins = [arch(cx, z0, w, h) for cx, z0, w, h, _, _ in self.windows]
        holes = unary_union(self.open + wins) if (self.open or wins) else None
        nich = unary_union(self.niches) if self.niches else None
        body = self.poly
        if holes is not None: body = body.difference(holes)
        if nich is not None and self.t > SKIN + 0.2:
            O, u, v, dr = self.frame(0)
            prism(f"{self.name} huid", O, u, v, body.difference(nich), SKIN, self.mat, self.comp, dr)
            O, u, v, dr = self.frame(SKIN)
            prism(f"{self.name}", O, u, v, body, self.t - SKIN, self.mat, self.comp, dr)
        else:
            O, u, v, dr = self.frame(0)
            prism(f"{self.name}", O, u, v, body, self.t, self.mat, self.comp, dr)
        for i, (cx, z0, w, h, trc, gl) in enumerate(self.windows):
            if trc:
                tr = tracery_poly(cx, z0, w, h).intersection(self.poly)
                O, u, v, dr = self.frame(0.15)
                prism(f"{self.name} maaswerk {i + 1}", O, u, v, tr, 0.25, "maaswerk", "Maaswerk en glas", dr)
            if gl:
                O, u, v, dr = self.frame(0.35)
                prism(f"{self.name} glas {i + 1}", O, u, v, arch(cx, z0, w, h).intersection(self.poly), 0.2, "glas", "Maaswerk en glas", dr)

    def world(self, s, z, off=0.0):
        p = self.P + s * self.u + off * self.nin
        return (p[0], p[1], z)

# ================================================================ DAKEN
class RPlane:
    """dakvlak: gootlijn door e (x,y) op hoogte ze, stijgt met hoek ang in richting d (horizontaal, eenheid)"""
    def __init__(self, e, d, ze, ang):
        self.e = np.array(e, float); self.d = np.array(d, float) / np.linalg.norm(d); self.ze = ze; self.ang = ang
        self.k = math.tan(ang)
    def z(self, x, y): return self.ze + self.k * ((x - self.e[0]) * self.d[0] + (y - self.e[1]) * self.d[1])

def halfplane_le(A, B):
    """gebied (polygoon, groot) waar A.z <= B.z"""
    # A.z - B.z = c0 + cx x + cy y <= 0
    cx = A.k * A.d[0] - B.k * B.d[0]; cy = A.k * A.d[1] - B.k * B.d[1]
    c0 = (A.ze - A.k * (A.e @ A.d)) - (B.ze - B.k * (B.e @ B.d))
    BIG = 1000.0
    if abs(cx) < 1e-12 and abs(cy) < 1e-12:
        return box(-BIG, -BIG, BIG, BIG) if c0 <= 1e-9 else Polygon()
    n = np.array([cx, cy]); nn = n / np.linalg.norm(n); p0 = -c0 * n / (n @ n)
    t = np.array([-nn[1], nn[0]])
    a = p0 + t * BIG; b = p0 - t * BIG
    return Polygon([tuple(a), tuple(b), tuple(b - nn * BIG), tuple(a - nn * BIG)])

def roof(name, foot, planes, mat="leisteen", comp="Daken", t=T_ROOF):
    """dak = minimum van de vlakken boven 'foot'; per vlak een plaat van t dik (bovenop het vlak)"""
    out = []
    for i, A in enumerate(planes):
        reg = foot
        for j, B in enumerate(planes):
            if i != j: reg = reg.intersection(halfplane_le(A, B))
        if reg.is_empty or reg.area < 0.01: continue
        # lokale assen: s langs de goot, w omhoog langs de helling
        uh = np.array([-A.d[1], A.d[0]])
        c, s_ = math.cos(A.ang), math.sin(A.ang)
        u3 = np.array([uh[0], uh[1], 0.0]); v3 = np.array([A.d[0] * c, A.d[1] * c, s_])
        n = np.cross(u3, v3)
        if n[2] < 0: u3 = -u3; uh = -uh; n = -n
        O = tuple(np.array([A.e[0], A.e[1], A.ze]) - n / np.linalg.norm(n) * t)   # bovenkant plaat = gemeten dakvlak (3D BAG meet de bovenkant)
        def loc(x, y):
            dx, dy = x - A.e[0], y - A.e[1]
            return ((dx * uh[0] + dy * uh[1]), (dx * A.d[0] + dy * A.d[1]) / c)
        gs = [reg] if isinstance(reg, Polygon) else [g for g in reg.geoms if isinstance(g, Polygon)]
        for g in gs:
            lp = Polygon([loc(*p) for p in g.exterior.coords], [[loc(*p) for p in r.coords] for r in g.interiors]).buffer(0)
            out.append(prism(f"{name} {i + 1}", O, u3, v3, lp, t, mat, comp))
    return out

def zmin(planes, x, y): return min(P.z(x, y) for P in planes)

def gable_profile(W, planes, z0=0.0, lift=0.0, n=60):
    """profiel van muur W tot onder het dak (min over de vlakken), in (s, z)"""
    pts = [(0, z0)]
    ss = sorted(set(list(np.linspace(0, W.L, n)) + [W.L]))
    for s in ss:
        x, y, _ = W.world(s, 0, W.t / 2)
        pts.append((s, zmin(planes, x, y) + lift))
    pts.append((W.L, z0))
    return Polygon(pts).buffer(0)

# ================================================================ ELEMENTEN
def pinnacle(name, cx, cy, z0, w, hshaft, hspire, mat="natuursteen", comp="Pinakels"):
    hw = w / 2
    hprism(name + " schacht", box(cx - hw, cy - hw, cx + hw, cy + hw), z0, z0 + hshaft, mat, comp)
    loft_apex(name + " spitsje", ([(cx - hw * 1.1, cy - hw * 1.1), (cx + hw * 1.1, cy - hw * 1.1), (cx + hw * 1.1, cy + hw * 1.1), (cx - hw * 1.1, cy + hw * 1.1)], z0 + hshaft),
              (cx, cy, z0 + hshaft + hspire), mat, comp)

def buttress(name, P, out_dir, z_steps, width, mat, comp):
    """steunbeer tegen een muurpunt P (x,y), naar buiten in richting out_dir; z_steps = [(z_top, diepte), ...] van laag naar hoog"""
    o = np.array(out_dir, float); o /= np.linalg.norm(o); t = np.array([-o[1], o[0]])
    z0 = 0.0
    for k, (zt, dp) in enumerate(z_steps):
        P0 = np.array(P) - t * width / 2; P1 = np.array(P) + t * width / 2
        poly = Polygon([tuple(P0 - o * 0.05), tuple(P1 - o * 0.05), tuple(P1 + o * dp), tuple(P0 + o * dp)])
        hprism(f"{name} {k + 1}", poly, z0, zt, mat, comp)
        z0 = zt

def cornice_ring(name, outer, inner, z0, z1, mat, comp):
    hprism(name, Polygon(outer).difference(Polygon(inner)), z0, z1, mat, comp)

def sq(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

# ================================================================================ BOUW
def bouw_terrein():
    hprism("terrein", box(-8, -32, 92, 32), -0.4, 0.0, "grond", "Terrein")

# ---------------------------------------------------------------- toren
def bouw_toren():
    C = "Toren"; M = "natuursteen"
    faces = {  # buitenvlak, van links naar rechts gezien van buiten, met binnenwaartse richting
        "W": ((0, -YN), (0, YN), (1, 0)),
        "N": ((0, YN), (TW, YN), (0, -1)),
        "O": ((TW, YN), (TW, -YN), (-1, 0)),
        "Z": ((TW, -YN), (0, -YN), (0, 1)),
    }
    st = TOWER_STAGES
    for fn, (P, Q, inw) in faces.items():
        # oostzijde: onder de lichtbeuk zit het schip ertegen; boven het schipdak vrij
        W = Wall(f"toren {fn}", P, Q, 0, Z_TOWER, T_TOWER, M, C, inward=inw)
        L = W.L; thirds = [L / 2 - 3.1, L / 2, L / 2 + 3.1]
        # geleding 1
        if fn == "W":
            W.opening(box(L / 2 - 1.0, 0, L / 2 + 1.0, 4.2))                  # doorgang (klassiek poortje)
            W.niche(arch(L / 2, 5.2, 3.2, 5.6))
        elif fn != "O":
            W.niche(arch(L / 2, 2.5, 3.0, 7.5))
        # geleding 2: hoge middennis + twee smallere
        for i, cx in enumerate(thirds):
            w = 2.6 if i == 1 else 2.0
            W.niche(arch(cx, st[1] + 0.8, w, st[2] - st[1] - 1.6))
        # geleding 3: drie nissen, de middelste met galmgat
        for i, cx in enumerate(thirds):
            W.niche(arch(cx, st[2] + 0.8, 2.2, st[3] - st[2] - 1.6))
        W.opening(arch(L / 2, st[2] + 2.5, 1.0, 5.0))
        # geleding 4 (klokkenverdieping): drie nissen met galmgaten; wijzerplaat bovenin
        for i, cx in enumerate(thirds):
            W.niche(arch(cx, st[3] + 0.6, 2.2, 6.3))
            W.opening(arch(cx, st[3] + 1.6, 0.9, 4.6))
        W.build()
        # galmborden in de galmgaten
        for i, cx in enumerate(thirds):
            for k in range(6):
                zz = st[3] + 1.8 + k * 0.62
                O = W.world(cx - 0.45, zz, 0.6)
                prism(f"toren {fn} galmbord", O, (W.u[0], W.u[1], 0), (W.nin[0] * 0.5, W.nin[1] * 0.5, 0.866), box(0, 0, 0.9, 0.5), 0.06, "lood", "Toren")
        # donkere achterwand in de galmgaten (binnen de muur): je kijkt niet dwars door de toren
        for (cx_, z0_, w_, h_) in [(cx, st[3] + 1.6, 0.9, 4.6) for cx in thirds] + [(L / 2, st[2] + 2.5, 1.0, 5.0)]:
            O, u, v, dr = W.frame(1.6)
            prism(f"toren {fn} galmgat achterwand", O, u, v, arch(cx_, z0_, w_ + 0.2, h_ + 0.1), 0.2, "lood", "Toren", dr)
        # ook in het galmgat van de derde geleding (anders kijk je dwars door de toren)
        for k in range(7):
            zz = st[2] + 2.6 + k * 0.62
            O = W.world(L / 2 - 0.5, zz, 0.6)
            prism(f"toren {fn} galmbord", O, (W.u[0], W.u[1], 0), (W.nin[0] * 0.5, W.nin[1] * 0.5, 0.866), box(0, 0, 1.0, 0.5), 0.06, "lood", "Toren")
        # wijzerplaat
        O = W.world(0, 0, -0.18)
        prism(f"wijzerplaat {fn}", O, (W.u[0], W.u[1], 0), (0, 0, 1), Point(L / 2, 38.3).buffer(1.3, 32), 0.18, "wijzerplaat", C,
              "positive" if np.dot(np.cross([W.u[0], W.u[1], 0], [0, 0, 1])[:2], W.nin) > 0 else "negative")
        ring = Point(L / 2, 38.3).buffer(1.15, 32).difference(Point(L / 2, 38.3).buffer(0.95, 32))
        O = W.world(0, 0, -0.26)
        dr = "positive" if np.dot(np.cross([W.u[0], W.u[1], 0], [0, 0, 1])[:2], W.nin) > 0 else "negative"
        prism(f"wijzerplaat {fn} ring", O, (W.u[0], W.u[1], 0), (0, 0, 1), ring, 0.08, "goud", C, dr)
        hands = unary_union([box(L / 2 - 0.05, 38.3, L / 2 + 0.05, 39.2), affinity.rotate(box(L / 2 - 0.06, 38.3, L / 2 + 0.06, 38.95), -70, origin=(L / 2, 38.3))])
        prism(f"wijzerplaat {fn} wijzers", O, (W.u[0], W.u[1], 0), (0, 0, 1), hands, 0.08, "goud", C, dr)
    # waterlijsten tussen de geledingen + kroonlijst
    for k, z in enumerate(st[1:]):
        o = 0.25 if z < Z_TOWER else 0.45
        cornice_ring(f"toren lijst {k + 1}", sq(-o, -YN - o, TW + o, YN + o), sq(0.1, -YN + 0.1, TW - 0.1, YN - 0.1), z - 0.35, z, M, C)
    # plinten op de hoeken (lichte versterking zoals op foto's)
    for (x, y) in [(0, -YN), (0, YN), (TW, YN), (TW, -YN)]:
        sx = -1 if x == 0 else 1; sy = -1 if y < 0 else 1
        hprism("toren hoekpijler", box(min(x, x + sx * 0.35), min(y, y + sy * 0.35), max(x, x + sx * 0.35), max(y, y + sy * 0.35)).union(
            box(min(x, x - sx * 0.9), min(y, y + sy * 0.35), max(x, x - sx * 0.9), max(y, y + sy * 0.35))).union(
            box(min(x, x + sx * 0.35), min(y, y - sy * 0.9), max(x, x + sx * 0.35), max(y, y - sy * 0.9))), 0, Z_TOWER - 0.35, M, C)
    # klassiek poortje (begin 19e eeuw) aan de westzijde
    C2 = "Toren"
    hprism("westpoortje omlijsting", box(-0.6, -1.7, 0.02, -1.0).union(box(-0.6, 1.0, 0.02, 1.7)), 0, 4.6, "zandsteen_licht", C2)
    hprism("westpoortje hoofdgestel", box(-0.7, -1.9, 0.02, 1.9), 4.6, 5.2, "zandsteen_licht", C2)
    prism("westpoortje fronton", (-0.7, -1.9, 5.2), (0, 1, 0), (0, 0, 1), Polygon([(0, 0), (3.8, 0), (1.9, 1.0)]), 0.7, "zandsteen_licht", C2)
    hprism("westpoortje deur", box(0.2, -1.0, 0.6, 1.0), 0, 4.2, "deur", C2)   # dubbele deur, iets terug in de doorgang

def bouw_spits():
    C = "Spits"; M = "leisteen"
    o = 0.45; cx, cy = TW / 2, 0.0
    base = sq(-o, -YN - o, TW + o, YN + o)
    a = math.radians(55); htop = (YN + o) * math.tan(a)
    loft_apex("spitsvoet (schilddak)", (base, Z_TOWER), (cx, cy, Z_TOWER + htop), M, C)
    r_ap = 2.65 / math.cos(math.pi / 8)
    loft_apex("naaldspits (achtkant)", (ngon(cx, cy, r_ap, 8, rot=math.pi / 8), Z_NEEDLE0), (cx, cy, Z_APEX), M, C)
    # dakkapelletjes: 4 op de voet, 4 op de naald
    for k, (dx, dy) in enumerate([(-1, 0), (0, 1), (1, 0), (0, -1)]):
        d = 3.4; px, py = cx + dx * d, cy + dy * d
        z = Z_TOWER + ((YN + o) - d) * math.tan(a) - 0.6
        ux, uy = -dy, dx
        P = (px - ux * 0.5 + dx * 0.0, py - uy * 0.5)
        prism("dakkapel voet", (px - ux * 0.55, py - uy * 0.55, z), (ux, uy, 0), (0, 0, 1), Polygon([(0, 0), (1.1, 0), (1.1, 1.0), (0.55, 1.55), (0, 1.0)]), 1.2, M, C,
              "positive" if np.dot(np.cross([ux, uy, 0], [0, 0, 1])[:2], [-dx, -dy]) > 0 else "negative")
    for k in range(4):
        th = k * math.pi / 2; dx, dy = math.cos(th), math.sin(th)
        zz = 51.5; rr = 2.65 * (1 - (zz - Z_NEEDLE0) / (Z_APEX - Z_NEEDLE0)) - 0.1
        px, py = cx + dx * rr, cy + dy * rr; ux, uy = -dy, dx
        prism("dakkapel naald", (px - ux * 0.3, py - uy * 0.3, zz), (ux, uy, 0), (0, 0, 1), Polygon([(0, 0), (0.6, 0), (0.6, 0.6), (0.3, 0.95), (0, 0.6)]), 0.6, M, C,
              "positive" if np.dot(np.cross([ux, uy, 0], [0, 0, 1])[:2], [-dx, -dy]) > 0 else "negative")
    # bol, windvaan en kruis
    cyl("spits bol", cx, cy, 0.42, Z_APEX - 0.6, Z_APEX + 0.75, "goud", C, n=16)
    cyl("spits stang", cx, cy, 0.15, Z_APEX + 0.6, Z_VANE, "ijzer", C, n=8)
    hprism("spits kruis", box(cx - 0.9, cy - 0.15, cx + 0.9, cy + 0.15), Z_VANE - 1.7, Z_VANE - 1.45, "ijzer", C)
    prism("windvaan", (cx, cy, Z_VANE - 1.2), (1, 0, 0), (0, 0, 1), Polygon([(0, 0), (1.3, 0.1), (1.3, 0.7), (0.4, 0.8), (0, 0.5)]), 0.15, "goud", C)

# ---------------------------------------------------------------- schip (middenbeuk, lichtbeuk, arcades)
def bouw_schip():
    C = "Schip"
    rib_x = [X_NAVE0 + k * BAY for k in range(N_BAYS + 1)]
    planes = [RPlane((0, YN), (0, -1), Z_EAVE, ALPHA), RPlane((0, -YN), (0, 1), Z_EAVE, ALPHA)]
    for sgn in (1, -1):
        y = sgn * YN; side = "N" if sgn > 0 else "Z"
        W = Wall(f"schipmuur {side}", (X_NAVE0, y), (X_NAVE1, y), 0, Z_EAVE, T_WALL, "baksteen", C, inward=(0, -sgn))
        for k in range(N_BAYS):
            cx = (k + 0.5) * BAY
            W.opening(arch(cx, 0, BAY - 1.2, Z_ARC_NAVE))           # hoge arcade naar de zijbeuk (rest: kern van de ronde pijler)
            W.window(cx, 17.8, 3.6, 8.0)                            # lichtbeukraam boven de nok van de dwarskappen
        W.build()
        # steunberen/lisenen op de lichtbeuk met pinakeltjes
        for k, x in enumerate(rib_x):
            if k == 0: continue
            hprism(f"lichtbeukpijler {side}", box(x - 0.4, min(y, y + sgn * 0.6), x + 0.4, max(y, y + sgn * 0.6)), Z_AISLE, Z_EAVE - 0.4, "natuursteen", C)
            pinnacle(f"pinakel lichtbeuk {side}", x, y + sgn * 0.3, Z_EAVE - 0.4, 0.5, 0.7, 1.3, comp="Pinakels")
        # kroonlijst
        hprism(f"kroonlijst schip {side}", box(X_NAVE0, min(y, y + sgn * 0.35), X_TR1 + (APSE_C - X_TR1), max(y, y + sgn * 0.35)), Z_EAVE - 0.4, Z_EAVE, "natuursteen", C)

def bouw_zijbeuken():
    for sgn in (1, -1):
        side = "N" if sgn > 0 else "Z"; C = f"Zijbeuk {side}"
        y = sgn * YA
        W = Wall(f"zijbeukmuur {side}", (X_NAVE0, y), (X_NAVE1, y), 0, Z_AISLE, T_AISLE, "natuursteen", C, inward=(0, -sgn))
        for k in range(N_BAYS):
            cx = (k + 0.5) * BAY
            if k == N_BAYS - 1: W.opening(arch(cx, 0, 3.4, 7.6)); continue   # doorgang naar het portaal
            W.window(cx, 2.6, 4.2, 9.0)
        W.build()
        # westgevel van de zijbeuken (toren staat vrij aan drie zijden)
        Wg = Wall(f"zijbeuk westgevel {side}", (X_NAVE0, sgn * YN), (X_NAVE0, y), 0, Z_AISLE, T_AISLE, "natuursteen", C, inward=(1, 0))
        Wg.window(Wg.L * 0.25, 2.6, 3.4, 8.6); Wg.window(Wg.L * 0.75, 2.6, 3.4, 8.6)
        Wg.build()
        # tweede pijlerrij (vijfbeukig) als arcade
        A = Wall(f"tussenarcade {side}", (X_NAVE0, sgn * (Y_MID + 0.4)), (X_NAVE1, sgn * (Y_MID + 0.4)), 0, Z_AISLE_OUT[2] + 0.3, 0.8, "natuursteen_binnen", "Interieur", inward=(0, -sgn))
        for k in range(N_BAYS): A.opening(arch((k + 0.5) * BAY, 0, BAY - 0.9, 11.6))
        A.build()
        # steunberen aan de buitenmuur
        for k in range(N_BAYS + 1):
            x = X_NAVE0 + k * BAY
            if k == N_BAYS: continue
            buttress(f"steunbeer zijbeuk {side}", (x if k else x + 0.45, y), (0, sgn), [(6.5, 1.3), (11.0, 0.8)], 0.9, "natuursteen", C)
        # dwarskapjes per travee: zadeldak dwars met schild naar buiten
        for k in range(N_BAYS):
            x0 = X_NAVE0 + k * BAY; x1 = x0 + BAY
            beta = math.atan((Z_AISLE_RIDGE - Z_AISLE) / (BAY / 2))
            pl = [RPlane((x0, 0), (1, 0), Z_AISLE, beta), RPlane((x1, 0), (-1, 0), Z_AISLE, beta), RPlane((0, y), (0, -sgn), Z_AISLE, beta)]
            foot = box(x0 - (OVH if k == 0 else 0), min(sgn * YN, y + sgn * OVH), x1, max(sgn * YN, y + sgn * OVH))
            roof(f"dwarskap {side} {k + 1}", foot, pl, comp="Daken")
            # topgevel-driehoekjes op de travee-grenzen (binnen) niet nodig: daken dekken af
        # gootlijst
        hprism(f"gootlijst zijbeuk {side}", box(X_NAVE0, min(y, y + sgn * 0.3), X_NAVE1, max(y, y + sgn * 0.3)), Z_AISLE - 0.35, Z_AISLE, "natuursteen", C)

def bouw_portalen():
    for sgn in (1, -1):
        side = "N" if sgn > 0 else "Z"; C = f"Portaal {side}"
        x0, x1 = X_PORT0 + 0.2, X_NAVE1 - 0.15
        yb, yf = sgn * YA, sgn * YP
        # voorgevel met grote spitsboog
        Wf = Wall(f"portaal {side} voorgevel", (x0, yf), (x1, yf), 0, Z_PORT_EAVE, 1.0, "zandsteen_licht", C, inward=(0, -sgn))
        Wf.opening(arch(Wf.L / 2, 0, 3.8, 8.2))
        Wf.build()
        # zijgevels: west met blindtracering
        Ww = Wall(f"portaal {side} westgevel", (x0, yb), (x0, yf), 0, Z_PORT_EAVE, 0.8, "zandsteen_licht", C, inward=(1, 0))
        Ww.niche(arch(Ww.L / 2, 1.6, 3.6, 6.8)); Ww.build()
        O = Ww.world(0, 0, 0.0)
        tr = tracery_poly(Ww.L / 2, 1.6, 3.6, 6.8)
        prism(f"portaal {side} blindtracering", Ww.world(0, 0, 0.05), (Ww.u[0], Ww.u[1], 0), (0, 0, 1), tr, 0.2, "maaswerk", "Maaswerk en glas",
              "positive" if np.dot(np.cross([Ww.u[0], Ww.u[1], 0], [0, 0, 1])[:2], Ww.nin) > 0 else "negative")
        We = Wall(f"portaal {side} oostgevel", (x1, yb), (x1, yf), 0, Z_PORT_EAVE, 0.8, "zandsteen_licht", C, inward=(-1, 0))
        We.build()
        # deuren en glas in de spitsboog, 0,8 m terugliggend
        cxm = (x0 + x1) / 2
        hprism(f"portaal {side} deuren", box(cxm - 1.6, min(yf - sgn * 1.0, yf - sgn * 0.9), cxm + 1.6, max(yf - sgn * 1.0, yf - sgn * 0.9)), 0, 3.9, "deur", C)
        prism(f"portaal {side} bovenlicht", (x0, yf - sgn * 0.95, 0), (1, 0, 0), (0, 0, 1), arch(cxm - x0, 0, 3.6, 8.0).intersection(box(0, 4.0, 20, 20)), 0.2, "glas", "Maaswerk en glas")
        # diagonale hoeksteunberen
        for xc in (x0, x1):
            d = np.array([(-1 if xc == x0 else 1), sgn], float) / math.sqrt(2)
            buttress(f"portaal {side} hoekbeer", (xc, yf), d, [(5.5, 1.2), (9.0, 0.7)], 0.8, "zandsteen_licht", C)
            pinnacle(f"portaal {side} pinakel", xc + d[0] * 0.5, yf + d[1] * 0.5, 9.0, 0.5, 1.0, 1.6)
        # steil schilddak (nok loopt naar de zijbeukmuur)
        g = math.radians(58)
        pl = [RPlane((x0, 0), (1, 0), Z_PORT_EAVE, g), RPlane((x1, 0), (-1, 0), Z_PORT_EAVE, g), RPlane((0, yf), (0, -sgn), Z_PORT_EAVE, g)]
        foot = box(x0 - OVH, min(yb, yf + sgn * OVH), x1 + 0.1, max(yb, yf + sgn * OVH))
        roof(f"portaaldak {side}", foot, pl, comp="Daken")

# ---------------------------------------------------------------- transept
def bouw_transept():
    C = "Transept"
    beta = ALPHA
    plT = [RPlane((X_TR0, 0), (1, 0), Z_EAVE, beta), RPlane((X_TR1, 0), (-1, 0), Z_EAVE, beta),
           RPlane((0, YA), (0, -1), Z_EAVE, beta), RPlane((0, -YA), (0, 1), Z_EAVE, beta)]
    for sgn in (1, -1):
        side = "N" if sgn > 0 else "Z"
        y = sgn * YA
        # kopgevel: vlak tot de goot (schild erboven)
        G = Wall(f"transeptgevel {side}", (X_TR0, y), (X_TR1, y), 0, Z_EAVE, T_WALL, "baksteen", C, inward=(0, -sgn))
        G.window(G.L / 2, 4.0, 6.0, 19.5)
        G.build()
        # west- en oostwanden van de transeptarmen
        for xw, inw, nm in ((X_TR0, (1, 0), "west"), (X_TR1, (-1, 0), "oost")):
            y0 = sgn * YN
            W = Wall(f"transept {side} {nm}", (xw, y0), (xw, y), 0, Z_EAVE, T_WALL, "baksteen", C, inward=inw)
            L = W.L
            if nm == "west":
                W.opening(arch((Y_MID - YN) / 2, 0, Y_MID - YN - 1.2, 11.8))      # arcade naar de binnenste zijbeuk: onder de goot van het zijbeukdak (12,6), anders een gat boven het dak
                W.opening(arch((Y_MID - YN + L) / 2, 0, L - (Y_MID - YN) - 1.6, 11.0))  # en naar de buitenste
            else:
                W.opening(arch((Y_AMB - YN) / 2, 0, Y_AMB - YN - 1.6, 11.0))   # arcade naar de kooromgang
                W.window((Y_AMB - YN + L) / 2, 2.6, 2.4, 8.5)             # laag raam buiten de kooromgang
            W.window(L * 0.33, 14.5, 3.2, 10.5); W.window(L * 0.75, 14.5, 3.2, 10.5)
            W.build()
        # hoekpijlers met pinakels
        for xc in (X_TR0, X_TR1):
            dx = -1 if xc == X_TR0 else 1
            hprism(f"transept hoekpijler {side}", box(min(xc, xc + dx * 1.0), min(y, y + sgn * 1.0), max(xc, xc + dx * 1.0), max(y, y + sgn * 1.0)), 0, Z_EAVE + 0.6, "natuursteen", C)
            pinnacle(f"pinakel transept {side}", xc + dx * 0.5, y + sgn * 0.5, Z_EAVE + 0.6, 0.8, 1.5, 3.0)
        hprism(f"kroonlijst transept {side}", box(X_TR0, min(y, y + sgn * 0.35), X_TR1, max(y, y + sgn * 0.35)), Z_EAVE - 0.4, Z_EAVE, "natuursteen", C)
    footT = box(X_TR0 - OVH, -YA - OVH, X_TR1 + OVH, YA + OVH)   # loopt door over de viering: snijdt het hoofddak (kruisdak)
    roof("transeptdak", footT, plT)

# ---------------------------------------------------------------- koor + koorsluiting
def apse_pts():
    return [(APSE_C + R8 * math.cos(math.radians(a)), R8 * math.sin(math.radians(a))) for a in (67.5, 22.5, -22.5, -67.5)]

def bouw_koor():
    C = "Koor"
    ap = apse_pts()
    # rechte koorwanden (boven de kooromgang) met arcades onder
    for sgn in (1, -1):
        side = "N" if sgn > 0 else "Z"
        y = sgn * YN; xe = ap[0][0]
        W = Wall(f"koormuur {side}", (X_TR1, y), (xe, y), 0, Z_EAVE, T_WALL, "natuursteen", C, inward=(0, -sgn))
        nb = 3; b = W.L / nb
        for k in range(nb):
            cx = (k + 0.5) * b
            W.opening(arch(cx, 0, b - 1.0, 11.0))
            W.window(cx, 15.0, 3.0, 10.8)
        W.build()
        for k in range(1, nb + 1):
            x = X_TR1 + k * b
            hprism(f"koorpijler {side}", box(x - 0.4, min(y, y + sgn * 0.7), x + 0.4, max(y, y + sgn * 0.7)), Z_AISLE, Z_EAVE + 0.3, "natuursteen", C)
            pinnacle(f"pinakel koor {side}", x, y + sgn * 0.35, Z_EAVE + 0.3, 0.5, 0.8, 1.4)
    # sluiting: 3 vlakken
    pts = [ap[0], ap[1], ap[2], ap[3]]
    for i in range(3):
        P, Q = pts[i], pts[i + 1]
        mx, my = (P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2
        W = Wall(f"koorsluiting {i + 1}", P, Q, 0, Z_EAVE, T_WALL, "natuursteen", C, inward=(APSE_C - mx, -my))
        W.opening(arch(W.L / 2, 0, W.L - 1.0, 11.0))
        W.window(W.L / 2, 15.0, 2.7, 10.8)
        W.build()
    for (x, y) in ap[1:3]:
        d = np.array([x - APSE_C, y]); d /= np.linalg.norm(d)
        hprism("koorsluiting pijler", Polygon([(x - d[1] * 0.4, y + d[0] * 0.4), (x + d[1] * 0.4, y - d[0] * 0.4), (x + d[1] * 0.4 + d[0] * 0.8, y - d[0] * 0.4 + d[1] * 0.8), (x - d[1] * 0.4 + d[0] * 0.8, y + d[0] * 0.4 + d[1] * 0.8)]), Z_AISLE, Z_EAVE + 0.3, "natuursteen", C)
        pinnacle("pinakel koorsluiting", x + d[0] * 0.4, y + d[1] * 0.4, Z_EAVE + 0.3, 0.5, 0.8, 1.4)
    # galerij/borstwering langs de goot van het koor (foto 08, 32)
    ring = [(X_TR1 + 0.3, YN)] + pts + [(X_TR1 + 0.3, -YN)]
    for i, (P, Q) in enumerate(zip(ring[:-1], ring[1:])):
        mx, my = (P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2
        B = Wall(f"koorgalerij {i + 1}", P, Q, Z_EAVE, Z_EAVE + 0.9, 0.25, "balustrade", C, inward=(APSE_C - mx, -my) if mx > APSE_C - 0.01 else (0, -np.sign(my)))
        n = max(1, int(B.L / 1.6))
        for k in range(n):
            s0 = k * B.L / n + 0.2; s1 = (k + 1) * B.L / n - 0.2
            B.opening(arch((s0 + s1) / 2, Z_EAVE + 0.15, s1 - s0, 0.6, seg=6))
        B.build()
    # dak schip + koor (loopt door over de viering), met sluiting
    planes = [RPlane((0, YN), (0, -1), Z_EAVE, ALPHA), RPlane((0, -YN), (0, 1), Z_EAVE, ALPHA)]
    for P, Q in zip(pts[:-1], pts[1:]):
        mx, my = (P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2
        planes.append(RPlane(P, (APSE_C - mx, -my), Z_EAVE, ALPHA))
    outline = Polygon([(X_NAVE0, YN)] + pts + [(X_NAVE0, -YN)]).buffer(OVH, join_style=2).intersection(box(X_NAVE0, -50, 200, 50))
    roof("hoofddak", outline, planes)
    return planes

# ---------------------------------------------------------------- kooromgang + kapellenkrans
def amb_outline():
    """buitenmuur kooromgang: rechte stukken y=+-Y_AMB vanaf het transept, dan 7 kapelvlakken"""
    Rx = (X_AMB_END - APSE_C) / math.cos(math.pi / (2 * N_CHAP)); Ry = Y_AMB
    ang = [90 - k * 180 / N_CHAP for k in range(N_CHAP + 1)]
    pts = [(APSE_C + Rx * math.cos(math.radians(a)), Ry * math.sin(math.radians(a))) for a in ang]
    return pts

def bouw_kooromgang():
    C = "Kooromgang"; M = "tufsteen"
    pts = amb_outline()
    Zb = Z_AISLE
    # rechte stukken: 2 travees per zijde
    segs = []
    for sgn in (1, -1):
        side = "N" if sgn > 0 else "Z"
        W = Wall(f"kooromgang {side}", (X_TR1, sgn * Y_AMB), (APSE_C, sgn * Y_AMB), 0, Zb, T_AISLE, M, C, inward=(0, -sgn))
        for k in range(2): W.window(W.L * (k + 0.5) / 2, 2.4, 3.6, 8.6)
        W.build(); segs.append(((X_TR1, sgn * Y_AMB), (APSE_C, sgn * Y_AMB), sgn))
        # transept-oostwand buiten de kooromgang tussen Y_AMB en YA zit al in transept
    # kapellen
    chap = []
    for i in range(N_CHAP):
        P, Q = pts[i], pts[i + 1]
        mx, my = (P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2
        W = Wall(f"kapel {i + 1}", P, Q, 0, Zb, T_AISLE, M, C, inward=(APSE_C - mx, -my))
        W.window(W.L / 2, 2.4, min(3.8, W.L - 1.6), 8.8)
        W.build(); chap.append((P, Q))
    # steunberen tussen de kapellen en op de travee-grenzen
    for i, (x, y) in enumerate(pts):
        d = np.array([x - APSE_C, y]); d /= np.linalg.norm(d)
        buttress("steunbeer kapel", (x, y), d, [(2.0, 0.9), (Zb - 0.4, 0.45)], 0.8, M, C)
    for sgn in (1, -1):
        for x in (X_TR1 + (APSE_C - X_TR1) / 2,):
            buttress("steunbeer kooromgang", (x, sgn * Y_AMB), (0, sgn), [(2.0, 0.9), (Zb - 0.4, 0.45)], 0.8, M, C)
    # balustrade (1957-72) op de kapellen
    ring = [(X_TR1, Y_AMB)] + pts + [(X_TR1, -Y_AMB)]
    for i, (P, Q) in enumerate(zip(ring[:-1], ring[1:])):
        mx, my = (P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2
        B = Wall(f"balustrade {i + 1}", P, Q, Zb, Zb + 1.1, 0.3, "balustrade", C, inward=(APSE_C - mx, -my))
        n = max(1, int(B.L / 2.2))
        for k in range(n):
            s0 = k * B.L / n + 0.25; s1 = (k + 1) * B.L / n - 0.25
            for j in range(3):   # drie spitsboogjes per vak (blindtracering-achtig)
                w = (s1 - s0) / 3
                B.opening(arch(s0 + (j + 0.5) * w, Zb + 0.2, w - 0.1, 0.7, seg=6))
        B.build()
    # pijlers met pinakels op de hoeken van de balustrade (foto 08, 32)
    for (x, y) in [(X_TR1 + 0.4, Y_AMB), (X_TR1 + 0.4, -Y_AMB)] + list(pts):
        pinnacle("pinakel balustrade", x, y, Zb - 0.2, 0.6, 1.7, 1.1)
    # daken: per kapel en per rechte travee een laag schilddak achter de balustrade (foto 08: lage kapjes per kapel),
    # laag genoeg om onder de koorramen te blijven
    beta = math.radians(30); k_in = 0.6
    c = np.array([APSE_C, 0.0])
    apin = Polygon([(X_TR1, YN)] + apse_pts() + [(X_TR1, -YN)])
    from shapely.geometry import LineString
    def hit(p):
        d = np.array(p) - c; far = c + d * 3
        g = LineString([tuple(c), tuple(far)]).intersection(apin.exterior)
        gs = [g] if g.geom_type == "Point" else list(getattr(g, "geoms", []))
        return max(((q.x, q.y) for q in gs), key=lambda q: np.linalg.norm(np.array(q) - c))
    def schilddak(name, poly):
        poly = poly.buffer(0)
        if poly.is_empty or poly.area < 1: return
        pc = np.array(poly.centroid.coords[0]); vs = list(poly.exterior.coords)[:-1]
        pl = []
        for a_, b_ in zip(vs, vs[1:] + vs[:1]):
            a_ = np.array(a_); b_ = np.array(b_); t_ = b_ - a_
            if np.linalg.norm(t_) < 0.2: continue
            n_ = np.array([-t_[1], t_[0]]); n_ /= np.linalg.norm(n_)
            if np.dot(n_, pc - a_) < 0: n_ = -n_
            pl.append(RPlane(tuple(a_), tuple(n_), Zb, beta))
        roof(name, poly.buffer(0.15, join_style=2), pl)
    for i in range(N_CHAP):
        P, Q = np.array(pts[i]), np.array(pts[i + 1])
        Pi = P + (c - P) / np.linalg.norm(c - P) * k_in; Qi = Q + (c - Q) / np.linalg.norm(c - Q) * k_in
        schilddak(f"kapeldak {i + 1}", Polygon([hit(P), tuple(Pi), tuple(Qi), hit(Q)]))
    for sgn in (1, -1):
        Lb = (APSE_C - X_TR1) / 2
        for k in range(2):
            x0 = X_TR1 + k * Lb
            schilddak(f"kooromgangdak {'N' if sgn > 0 else 'Z'} {k + 1}", box(x0, min(sgn * YN, sgn * (Y_AMB - k_in)), x0 + Lb, max(sgn * YN, sgn * (Y_AMB - k_in))))

# ---------------------------------------------------------------- interieur: pijlers, gewelven
def vault_band(name, axis, a0, a1, c, half, z_spring, crown, t, comp="Interieur", mat="gewelf"):
    """spitstongewelf: profiel dwars op 'axis' ('x' of 'y'), van a0 tot a1 langs de as; c = middellijn"""
    w = 2 * half; rise = crown - z_spring
    def pa(hw, zc):
        # spitsboog met halve breedte hw en top op zc (aanzet z_spring)
        r = (hw ** 2 + (zc - z_spring) ** 2) / (2 * hw)
        pts = []
        for k in range(13):
            th = math.radians(k / 12 * math.degrees(math.asin(min(1, (zc - z_spring) / r))))
            pts.append((-hw + r - r * math.cos(th) - 0, z_spring + r * math.sin(th)))
        return pts
    outer = pa(half + t, crown + t); inner = pa(half, crown)
    L = outer + [(-x, z) for x, z in reversed(outer)]
    I = inner + [(-x, z) for x, z in reversed(inner)]
    shell = Polygon(L).buffer(0).difference(Polygon(I).buffer(0))
    if axis == "x":
        return prism(name, (a0, c, 0), (0, 1, 0), (0, 0, 1), shell, a1 - a0, mat, comp)
    else:
        return prism(name, (c, a0, 0), (-1, 0, 0), (0, 0, 1), shell, a1 - a0, mat, comp)

# ---------------------------------------------------------------- ribgewelven (foto's interieur)
def combine(target, tools, op):
    CMDS.append({"command": "solid.combine", "params": {"target": target, "tools": tools, "operation": op}})
    for t in tools:
        MAT.pop(t, None)
        for g in COMP.values():
            if t in g: g.remove(t)

def pointed_pts(hw, zs, zc, n=12):
    """spitsboog van (-hw, zs) via (0, zc) naar (hw, zs): twee cirkelbogen met middelpunt op de aanzetlijn"""
    rise = zc - zs; r = (hw ** 2 + rise ** 2) / (2 * hw)
    pts = []
    for k in range(n + 1):
        d = hw * k / n
        pts.append((-hw + d, zs + math.sqrt(max(r * r - (r - d) ** 2, 0))))
    return pts + [(-x, z) for x, z in reversed(pts[:-1])]

def arch_h(u, hw, zs, zc):
    d = hw - abs(u)
    if d <= 0: return zs
    rise = zc - zs; r = (hw ** 2 + rise ** 2) / (2 * hw)
    return zs + math.sqrt(max(r * r - (r - min(d, hw)) ** 2, 0))

def rib_slab(name, P, Q, f, comp="Interieur", depth=0.32, w=0.26, n=16, mat="rib"):
    """rib langs plattegrondlijn P->Q (wereld x,y), onderkant volgt het gewelf f(x,y) (intrados), depth eronder"""
    P = np.array(P, float); Q = np.array(Q, float); L = float(np.linalg.norm(Q - P))
    if L < 0.05: return
    u = (Q - P) / L; nrm = np.array([-u[1], u[0]])
    top = []; bot = []
    for k in range(n + 1):
        s = L * k / n; X = P + u * s; z = f(X[0], X[1])
        top.append((s, z + 0.03)); bot.append((s, z - depth))
    poly = Polygon(top + bot[::-1]).buffer(0)
    O = (P[0] - nrm[0] * w / 2, P[1] - nrm[1] * w / 2, 0)
    u3 = (u[0], u[1], 0); v3 = (0, 0, 1)
    nn = np.cross(u3, v3)
    prism(name, O, u3, v3, poly, w, mat, comp, "positive" if np.dot(nn[:2], nrm) > 0 else "negative")

def groin_bay(name, c, e_long, L, hwA, zsA, zcA, hwB, zsB, zcB, t=0.25, pattern="kruis", comp="Interieur", gordel=(True, True)):
    """kruisribgewelf: twee spitstongewelven (A langs de as, B dwars) door elkaar; c = middelpunt bay (x,y)
    e_long = eenheidsvector langs de as, L = lengte, hwA = halve breedte (dwars), hwB = halve lengte boog B."""
    e = np.array(e_long, float); a = np.array([-e[1], e[0]]); c = np.array(c, float)
    e3 = (e[0], e[1], 0.0); a3 = (a[0], a[1], 0.0); z3 = (0, 0, 1)
    # A: profiel in (dwars, z), geëxtrudeerd langs e over L
    O = c - e * L / 2
    ext = Polygon(pointed_pts(hwA + t, zsA, zcA + t)).buffer(0).intersection(box(-hwA, zsA - 1, hwA, 200))   # niet buiten de bay uitsteken
    inn = Polygon(pointed_pts(hwA, zsA, zcA) + [(hwA, zsA - 0.6), (-hwA, zsA - 0.6)]).buffer(0)
    nA = np.cross(a3, z3)
    dA = "positive" if np.dot(nA[:2], e) > 0 else "negative"
    A1 = prism(name, (O[0], O[1], 0), a3, z3, ext, L, "gewelf", comp, dA)
    A2 = prism(name + " uitsparing", (O[0], O[1], 0), a3, z3, inn, L, "gewelf", comp, dA)
    # B: profiel in (langs, z), geëxtrudeerd dwars over 2(hwA+t)
    O2 = c + a * (hwA + t)
    extB = Polygon(pointed_pts(hwB + t, zsB, zcB + t)).buffer(0).intersection(box(-hwB, zsB - 1, hwB, 200))
    innB = Polygon(pointed_pts(hwB, zsB, zcB) + [(hwB, zsB - 0.6), (-hwB, zsB - 0.6)]).buffer(0)
    nB = np.cross(e3, z3)
    dB = "positive" if np.dot(nB[:2], -a) > 0 else "negative"
    B1 = prism(name + " b", (O2[0], O2[1], 0), e3, z3, extB, 2 * (hwA + t), "gewelf", comp, dB)
    B2 = prism(name + " b uitsparing", (O2[0], O2[1], 0), e3, z3, innB, 2 * (hwA + t), "gewelf", comp, dB)
    combine(A1, [B1], "join"); combine(A2, [B2], "join"); combine(A1, [A2], "cut")
    # ribben
    def f(x, y):
        p = np.array([x, y]) - c
        return max(arch_h(p @ a, hwA, zsA, zcA), arch_h(p @ e, hwB, zsB, zcB))
    W = lambda ua, ue: tuple(c + a * ua + e * ue)
    hl = L / 2
    segs = [(W(-hwA, -hl), W(hwA, hl)), (W(hwA, -hl), W(-hwA, hl))]
    if pattern in ("kruis_nok", "ster"):
        segs.append((W(0, -hl), W(0, hl)))
    if pattern == "ster":
        segs.append((W(-hwA, 0), W(hwA, 0)))
        for sa in (-1, 1):
            for se in (-1, 1):
                segs.append((W(sa * hwA, se * hl), W(0, se * hl * 0.45)))
                segs.append((W(sa * hwA, se * hl), W(sa * hwA * 0.45, 0)))
    for P, Q in segs: rib_slab(name + " rib", P, Q, f, comp)
    # gordelbogen (dwarsribben) op de bay-grenzen
    for k, se in enumerate((-1, 1)):
        if not gordel[k]: continue
        band = Polygon(pointed_pts(hwA, zsA, zcA)).buffer(0).difference(Polygon(pointed_pts(hwA - 0.42, zsA, zcA - 0.45)).buffer(0))
        Og = c + e * (se * hl - 0.25)
        prism(name + " gordelboog", (Og[0], Og[1], 0), a3, z3, band, 0.5, "rib", comp, dA)
    return f

def cell_vault(name, poly_pts, apex_xy, zs, zc, t=0.25, comp="Interieur"):
    """kapelgewelf: pyramidevormige schaal van de veelhoek (op aanzethoogte) naar een sluitsteen, met ribben naar de hoeken"""
    outer = loft_apex(name, ([tuple(p) for p in poly_pts], zs), (apex_xy[0], apex_xy[1], zc + t), "gewelf", comp)
    inner = loft_apex(name + " uitsparing", ([tuple(p) for p in poly_pts], zs - 0.01), (apex_xy[0], apex_xy[1], zc), "gewelf", comp)
    combine(outer, [inner], "cut")
    A = np.array(apex_xy, float)
    for p in poly_pts:
        p = np.array(p, float); Lr = np.linalg.norm(A - p)
        f = lambda x, y, p=p, Lr=Lr: zs + (zc - zs) * min(1.0, np.linalg.norm(np.array([x, y]) - p) / Lr)
        rib_slab(name + " rib", tuple(p), tuple(A), f, comp, n=4)

def gewelftest():
    groin_bay("testbay", (20.0, 0.0), (1, 0), BAY, 4.25, 19.6, Z_VAULT_CROWN, BAY / 2, 19.6, Z_VAULT_CROWN, pattern="kruis_nok")
    groin_bay("testbay ster", (60.0, 0.0), (1, 0), 5.3, 4.25, 19.6, Z_VAULT_CROWN, 2.65, 19.6, Z_VAULT_CROWN, pattern="ster")
    cell_vault("testcel", [(30, 10), (36, 10), (35, 15), (31, 15)], (33, 12.5), 7.5, 11.2)

def pier(name, x, y, r, z1, shafts, comp="Interieur", cap=True):
    """ronde pijler met aangezette schalken; shafts = [(richting (dx,dy), straal, z_top), ...]"""
    cyl(name, x, y, r, 0.0, z1, "natuursteen_binnen", comp, n=20)
    if cap: cyl(name + " kapiteel", x, y, r + 0.12, z1 - 0.35, z1, "natuursteen_binnen", comp, n=20)
    for (dx, dy), rs, zt in shafts:
        d = np.array([dx, dy], float); d /= np.linalg.norm(d)
        px, py = x + d[0] * (r + rs * 0.4), y + d[1] * (r + rs * 0.4)
        cyl(name + " schalk", px, py, rs, 0.0, zt, "natuursteen_binnen", comp, n=10)
        cyl(name + " schalkkapiteel", px, py, rs + 0.1, zt - 0.3, zt, "natuursteen_binnen", comp, n=10)

def trekbalk(name, P, Q, z, b=0.35, h=0.4, mat="hout", comp="Interieur"):
    P = np.array(P, float); Q = np.array(Q, float); L = np.linalg.norm(Q - P); u = (Q - P) / L; n = np.array([-u[1], u[0]])
    poly = Polygon([tuple(P - n * b / 2), tuple(Q - n * b / 2), tuple(Q + n * b / 2), tuple(P + n * b / 2)])
    hprism(name, poly, z - h, z, mat, comp)

def bouw_interieur():
    """interieur naar de foto's in fotos/interieur: ronde pijlers met schalken, hoge arcades,
    kruisribgewelven (schip, transept), stergewelven (viering, koor), kapelgewelven, trekbalken."""
    C = "Interieur"
    hi = YN - T_WALL                       # halve binnenbreedte middenschip/koor/transept (4,25)
    zs, zc = Z_VAULT_SPRING, Z_VAULT_CROWN
    yp = YN - T_WALL / 2                   # hart van de pijlers in de lichtbeukmuur
    # --- hoofdgewelven
    for k in range(N_BAYS):
        x0 = X_NAVE0 + k * BAY
        groin_bay(f"gewelf schip {k + 1}", (x0 + BAY / 2, 0), (1, 0), BAY, hi, zs, zc, BAY / 2, zs, zc, pattern="kruis_nok", gordel=(k > 0, True))
    groin_bay("gewelf viering", ((X_TR0 + X_TR1) / 2, 0), (1, 0), X_TR1 - X_TR0, hi, zs, zc, (X_TR1 - X_TR0) / 2, zs, zc, pattern="ster", gordel=(False, True))
    arm = (YA - T_WALL - YN) / 2
    for sgn in (1, -1):
        for k in range(2):
            yc = sgn * (YN + arm * (k + 0.5))
            groin_bay(f"gewelf transept {'N' if sgn > 0 else 'Z'} {k + 1}", ((X_TR0 + X_TR1) / 2, yc), (0, sgn), arm, (X_TR1 - X_TR0) / 2 - T_WALL, zs, zc, arm / 2, zs, zc,
                      pattern="kruis_nok", gordel=(True, k == 0))
    ap = apse_pts(); xe = ap[0][0]; nb = 3; b = (xe - X_TR1) / nb
    for k in range(nb):
        groin_bay(f"gewelf koor {k + 1}", (X_TR1 + (k + 0.5) * b, 0), (1, 0), b, hi, zs, zc, b / 2, zs, zc, pattern="ster", gordel=(True, True))
    # koorsluiting: sluitsteen bij de koorde, ribben naar de hoeken
    inner = Polygon(ap + [(xe - 1.0, -YN), (xe - 1.0, YN)]).buffer(-T_WALL, join_style=2)
    pts = list(inner.exterior.coords)[:-1]
    cell_vault("gewelf koorsluiting", pts, (xe + 0.3, 0.0), zs, zc)
    # --- zijbeuken (binnenste hoog in de dwarskap, buitenste lager onder het schild) en kooromgang
    zi, zo = Z_AISLE_IN, Z_AISLE_OUT
    for sgn in (1, -1):
        side = "N" if sgn > 0 else "Z"
        for k in range(N_BAYS):
            xc = X_NAVE0 + (k + 0.5) * BAY
            hwi = (Y_MID - YN) / 2
            groin_bay(f"gewelf zijbeuk binnen {side} {k + 1}", (xc, sgn * (YN + hwi)), (1, 0), BAY, hwi, zi[0], zi[1], BAY / 2, zi[0], zi[2], pattern="kruis", gordel=(k > 0, False))
            y0o = Y_MID + 0.8; y1o = YA - T_AISLE; hwo = (y1o - y0o) / 2
            groin_bay(f"gewelf zijbeuk buiten {side} {k + 1}", (xc, sgn * (y0o + hwo)), (1, 0), BAY, hwo, zo[0], zo[1], BAY / 2, zo[0], zo[2], pattern="kruis", gordel=(k > 0, False))
        for k in range(2):
            Lb = (APSE_C - X_TR1) / 2; x0 = X_TR1 + k * Lb
            hw = (Y_AMB - T_AISLE - YN) / 2
            groin_bay(f"gewelf kooromgang {side} {k + 1}", (x0 + Lb / 2, sgn * (YN + hw)), (1, 0), Lb, hw, Z_AMB[0], Z_AMB[1], Lb / 2, Z_AMB[0], Z_AMB[1], pattern="kruis", gordel=(False, False))
    # kapellenkrans: een gewelfcel per kapel, van de kapelwand tot de koorsluiting
    from shapely.geometry import LineString
    outer = amb_outline(); c = np.array([APSE_C, 0.0])
    choir = Polygon([(X_TR1, YN)] + ap + [(X_TR1, -YN)])
    def hit(p):
        d = np.array(p) - c; far = c + d * 3
        g = LineString([tuple(c), tuple(far)]).intersection(choir.exterior)
        gs = [g] if g.geom_type == "Point" else list(getattr(g, "geoms", []))
        return max(((q.x, q.y) for q in gs), key=lambda q: np.linalg.norm(np.array(q) - c))
    for i in range(N_CHAP):
        P, Q = outer[i], outer[i + 1]
        cellp = Polygon([hit(P), P, Q, hit(Q)]).buffer(-0.5, join_style=2)
        if cellp.is_empty: continue
        ctr = cellp.centroid
        cell_vault(f"gewelf kapel {i + 1}", list(cellp.exterior.coords)[:-1], (ctr.x, ctr.y), Z_AMB[0], Z_AMB[1])
    # --- pijlers
    z_arc = Z_ARC_NAVE - (BAY - 1.2) * 0.866          # aanzet van de arcadebogen
    z_arc2 = 11.6 - (BAY - 0.9) * 0.866
    for sgn in (1, -1):
        for k in range(1, N_BAYS):
            x = X_NAVE0 + k * BAY
            pier("pijler schip", x, sgn * yp, 0.85, z_arc,
                 [((0, -sgn), 0.3, zs), ((0, sgn), 0.28, zi[0]), ((1, 0), 0.25, z_arc), ((-1, 0), 0.25, z_arc)])
            pier("pijler zijbeuk", x, sgn * (Y_MID + 0.4), 0.6, z_arc2,
                 [((0, 1), 0.2, zo[0]), ((0, -1), 0.2, zi[0]), ((1, 0), 0.2, z_arc2), ((-1, 0), 0.2, z_arc2)])
        for x in (X_TR0, X_TR1):   # vieringspijlers: zwaar, schalkenbundels tot de gewelfaanzet
            pier("vieringpijler", x, sgn * yp, 1.35, zs, [((0, -sgn), 0.35, zs), ((1, 0), 0.35, zs), ((-1, 0), 0.35, zs), ((0, sgn), 0.3, zi[0])])
        cyl("wandschalk toren", X_NAVE0 + 0.1, sgn * (hi - 0.2), 0.3, 0, zs, "natuursteen_binnen", C, n=10)
        for k in range(1, nb + 1):
            x = X_TR1 + k * b
            pier("koorpijler", x, sgn * yp, 0.75, 11.0 - (b - 1.0) * 0.866, [((0, -sgn), 0.3, zs), ((0, sgn), 0.22, Z_AMB[0])])
        pier("transeptpijler", X_TR0 + T_WALL / 2, sgn * Y_MID, 0.8, Z_ARC_NAVE - (Y_MID - YN - 1.2) * 0.866, [((1, 0), 0.3, zs)])
        for x in (X_TR0 + T_WALL + 0.2, X_TR1 - T_WALL - 0.2):
            cyl("wandschalk transept", x, sgn * (YN + arm), 0.3, 0, zs, "natuursteen_binnen", C, n=10)
    for (x, y) in ap[1:3]:
        d = np.array([x - APSE_C, y]); d /= np.linalg.norm(d)
        pier("pijler koorsluiting", x - d[0] * 0.5, y - d[1] * 0.5, 0.65, 11.0 - 3.3 * 0.866, [((-d[0], -d[1]), 0.28, zs)])
    # --- trekbalken: hout op aanzethoogte in elke travee, ijzeren trekstangen in de zijbeuken
    for k in range(1, N_BAYS + 1):
        x = X_NAVE0 + k * BAY
        if k < N_BAYS: trekbalk("trekbalk schip", (x, -hi), (x, hi), zs + 0.2)
    for k in range(1, nb + 1):
        trekbalk("trekbalk koor", (X_TR1 + k * b, -hi), (X_TR1 + k * b, hi), zs + 0.2)
    for sgn in (1, -1):
        trekbalk("trekbalk transept", (X_TR0 + T_WALL, sgn * (YN + arm)), (X_TR1 - T_WALL, sgn * (YN + arm)), zs + 0.2)
        for k in range(1, N_BAYS):
            x = X_NAVE0 + k * BAY
            trekbalk("trekstang zijbeuk", (x, sgn * (yp + 1.0)), (x, sgn * (Y_MID - 0.3)), zi[0] + 0.1, b=0.08, h=0.08, mat="ijzer")
    # zware balken met korbelen aan beide zijden van de viering (interieurfoto naar het westen)
    for x in (X_TR0 - 1.0, X_TR1 + 1.0):
        trekbalk("vieringbalk", (x, -hi), (x, hi), 13.6, b=0.5, h=0.6)
        for sgn in (1, -1):
            u3 = (0, -sgn, 0)
            nn = np.cross(u3, (0, 0, 1))
            prism("vieringbalk korbeel", (x - 0.2, sgn * hi, 0), u3, (0, 0, 1), Polygon([(0, 13.0), (2.2, 13.0), (0, 10.6)]), 0.4, "hout", C,
                  "positive" if nn[0] > 0 else "negative")
    # --- vloer
    hprism("vloer", Polygon([(X_NAVE0, -YA), (X_TR1, -YA), (X_TR1, -Y_AMB)] + amb_outline()[::-1] + [(X_TR1, Y_AMB), (X_TR1, YA), (X_NAVE0, YA)]).buffer(0)
           .union(box(0, -YN, TW, YN)), 0.0, 0.05, "vloer", C)

def bouw_inrichting():
    """vereenvoudigde inrichting naar de interieurfoto's: Hinsz-orgel, koorhek, preekstoel"""
    C = "Inrichting"
    x0 = X_NAVE0
    hprism("orgelgalerij", box(x0, -4.2, x0 + 3.2, 4.2), 6.4, 7.0, "hout", C)
    for y in (-3.6, 3.6):
        cyl("orgelgalerij zuil", x0 + 2.8, y, 0.25, 0, 6.4, "hout", C, n=10)
    hprism("orgel kas", box(x0, -3.6, x0 + 2.4, 3.6), 7.0, 15.5, "hout", C)
    for y, h, r in ((-2.6, 17.0, 0.9), (0.0, 18.0, 1.0), (2.6, 17.0, 0.9)):
        hprism("orgel toren", Polygon(ngon(x0 + 2.3, y, r, 6)), 7.4, h, "hout", C)
        hprism("orgel pijpen", box(x0 + 2.4, y - r * 0.8, x0 + 2.75, y + r * 0.8), 9.0, h - 1.6, "lood", C)
        cyl("orgel beeld", x0 + 2.3, y, 0.3, h, h + 1.6, "goud", C, n=8)
    hprism("rugwerk", box(x0 + 3.2, -2.0, x0 + 4.4, 2.0), 7.0, 10.6, "hout", C)
    hprism("rugwerk pijpen", box(x0 + 4.4, -1.7, x0 + 4.6, 1.7), 7.6, 10.0, "lood", C)
    # koorhek aan de koorzijde van de viering
    H = Wall("koorhek", (X_TR1 + 0.3, -YN + T_WALL), (X_TR1 + 0.3, YN - T_WALL), 0, 4.6, 0.25, "hout", C, inward=(1, 0))
    n = 22
    for k in range(n):
        s0 = (k + 0.25) * H.L / n; s1 = (k + 0.75) * H.L / n
        if abs((s0 + s1) / 2 - H.L / 2) < 0.9: continue
        H.opening(box(s0, 1.2, s1, 3.6))
    H.opening(box(H.L / 2 - 0.8, 0, H.L / 2 + 0.8, 3.6))
    H.build()
    prism("koorhek kroon", (X_TR1 + 0.3, -1.6, 4.6), (0, 1, 0), (0, 0, 1), Polygon([(0, 0), (3.2, 0), (1.6, 0.9)]), 0.25, "hout", C)
    # preekstoel bij de zuidelijke vieringspijler
    px, py = X_TR0 - 1.6, -(YN - T_WALL / 2) + 2.1
    cyl("preekstoel voet", px, py, 0.3, 0, 2.2, "zandsteen_licht", C, n=8)
    hprism("preekstoel kuip", Polygon(ngon(px, py, 0.95, 8)), 2.2, 3.5, "zandsteen_licht", C)
    hprism("klankbord", Polygon(ngon(px, py, 1.5, 8)), 6.2, 6.6, "zandsteen_licht", C)

# ---------------------------------------------------------------- dakruiter, traptoren, bijgebouwen
def bouw_dakruiter():
    C = "Dakruiter"
    cx, cy = (X_TR0 + X_TR1) / 2, 0.0
    z0 = Z_RIDGE - 0.6
    hprism("dakruiter voet", Polygon(ngon(cx, cy, 1.15, 8)), z0, Z_RIDGE + 1.0, "lood", C)
    for k in range(8):   # open lantaarn: acht stijltjes
        a = math.pi / 8 + k * math.pi / 4
        cyl("dakruiter stijl", cx + 0.95 * math.cos(a), cy + 0.95 * math.sin(a), 0.2, Z_RIDGE + 1.0, Z_RIDGE + 3.4, "lood", C, n=6)
    hprism("dakruiter lijst", Polygon(ngon(cx, cy, 1.25, 8)), Z_RIDGE + 3.4, Z_RIDGE + 3.7, "lood", C)
    loft_apex("dakruiter spitsje", (ngon(cx, cy, 1.25, 8), Z_RIDGE + 3.7), (cx, cy, Z_RIDGE + 9.5), "lood", C)
    cyl("dakruiter bol", cx, cy, 0.18, Z_RIDGE + 9.4, Z_RIDGE + 9.8, "goud", C, n=10)
    hprism("dakruiter kruis", box(cx - 0.05, cy - 0.5, cx + 0.05, cy + 0.5), Z_RIDGE + 10.6, Z_RIDGE + 10.7, "ijzer", C)
    cyl("dakruiter stang", cx, cy, 0.04, Z_RIDGE + 9.8, Z_RIDGE + 11.4, "ijzer", C, n=6)

def bouw_traptoren():
    C = "Traptoren"
    cx, cy = X_TR1 + 1.5, YN + 1.5
    hprism("traptoren onderbouw", Polygon(ngon(cx, cy, 1.5, 8)), 0, 15.0, "baksteen", C)
    hprism("traptoren", Polygon(ngon(cx, cy, 1.4, 8)), 15.0, Z_EAVE - 0.6, "natuursteen", C)
    for z in (9, 17, 21.5):
        hprism("traptoren venstertje", box(cx + 1.25, cy - 0.15, cx + 1.45, cy + 0.15), z, z + 1.2, "glas", "Maaswerk en glas")
    hprism("traptoren lijst", Polygon(ngon(cx, cy, 1.65, 8)), Z_EAVE - 0.6, Z_EAVE - 0.2, "natuursteen", C)
    loft_apex("traptoren kap", (ngon(cx, cy, 1.65, 8), Z_EAVE - 0.2), (cx, cy, Z_EAVE + 0.6), "lood", C)

def bouw_bijgebouwen():
    for sgn in (1, -1):
        side = "N" if sgn > 0 else "Z"; C = "Bijgebouwen"
        x0, x1 = X_ANNEX0, TW
        y0, y1 = sgn * YN, sgn * Y_ANNEX
        walls = [((x0, y0), (x0, y1), (1, 0)), ((x0, y1), (x1, y1), (0, -sgn)), ((x1, y1), (x1, y0), (-1, 0))]
        for i, (P, Q, inw) in enumerate(walls):
            W = Wall(f"bijgebouw {side} {i + 1}", P, Q, 0, Z_ANNEX, 0.5, "baksteen_rood", C, inward=inw)
            n = max(1, int(W.L / 2.2))
            for k in range(n):
                s = (k + 0.5) * W.L / n
                if i == 0 and k == n // 2: W.opening(box(s - 0.6, 0, s + 0.6, 2.6)); continue
                W.opening(box(s - 0.55, 1.0, s + 0.55, 2.9))
            W.build()
        g = math.radians(40)
        pl = [RPlane((x0, 0), (1, 0), Z_ANNEX, g), RPlane((x1, 0), (-1, 0), Z_ANNEX, g), RPlane((0, y1), (0, -sgn), Z_ANNEX, g), RPlane((0, y0), (0, sgn), Z_ANNEX, g)]
        roof(f"bijgebouwdak {side}", box(x0 - 0.4, min(y0, y1 + sgn * 0.4), x1 + 0.4, max(y0, y1 + sgn * 0.4)), pl)
        hprism(f"bijgebouw {side} plafond", box(x0, min(y0, y1), x1, max(y0, y1)), Z_ANNEX - 0.2, Z_ANNEX, "hout", C)

# ---------------------------------------------------------------- topgevels/tussenmuren boven daken
def bouw_gevels_boven_zijbeuken():
    """westgevel middenschip boven de zijbeuken en de toren: alleen het stukje naast de toren ontbreekt niet,
    de toren is even breed als het schip; het schip sluit direct op de toren aan."""
    pass

# ================================================================================ SCHRIJVEN
GROUP_ORDER = ["Terrein", "Toren", "Spits", "Schip", "Zijbeuk N", "Zijbeuk Z", "Portaal N", "Portaal Z", "Transept", "Koor",
               "Kooromgang", "Traptoren", "Dakruiter", "Bijgebouwen", "Daken", "Pinakels", "Interieur", "Inrichting", "Maaswerk en glas"]

KLEUR = {
    "natuursteen": "#c9b58c", "natuursteen_binnen": "#d8c9a4", "zandsteen_licht": "#d9cfb6", "tufsteen": "#b8b29a",
    "baksteen": "#8c6c58", "baksteen_rood": "#a0523a", "leisteen": "#4b5560", "lood": "#6e7880", "glas": "#2f3d4c",
    "maaswerk": "#e0d6bc", "goud": "#d4a83a", "wijzerplaat": "#1f2f5a", "deur": "#4a3020", "ijzer": "#2a2a2a",
    "grond": "#8d8b80", "balustrade": "#c9b58c", "gewelf": "#e8e0cc", "rib": "#d2bc8e", "vloer": "#b9b2a0", "hout": "#7a5a3a",
}

def main():
    bouw_terrein(); bouw_toren(); bouw_spits(); bouw_schip(); bouw_zijbeuken(); bouw_portalen()
    bouw_transept(); bouw_koor(); bouw_kooromgang(); bouw_interieur(); bouw_inrichting(); bouw_dakruiter(); bouw_traptoren(); bouw_bijgebouwen()
    # kleuren
    bymat = {}
    for b, m in MAT.items(): bymat.setdefault(m, []).append(b)
    for m, bs in bymat.items():
        CMDS.append({"command": "appearance.assign", "params": {"bodies": bs, "color": KLEUR[m]}})
    # componenten
    CMDS.append({"command": "component.create", "params": {"name": "Bovenkerk detail 1:100", "activate": False}})
    for g in GROUP_ORDER + [g for g in COMP if g not in GROUP_ORDER]:
        if g not in COMP: continue
        CMDS.append({"command": "component.create", "params": {"name": g, "parent": "Bovenkerk detail 1:100", "activate": False}})
        CMDS.append({"command": "browser.reparent", "params": {"bodies": COMP[g], "component": g}})
    json.dump({"commands": CMDS}, open(os.path.join(HERE, "bovenkerk_detail.json"), "w"))
    json.dump({"schaal": "1:100 (1 mm = 10 cm)", "bodies": MAT, "groepen": COMP, "kleuren": KLEUR}, open(os.path.join(HERE, "materialen.json"), "w"), indent=1)
    print(f"{len(MAT)} bodies, {len(CMDS)} commando's, groepen: " + ", ".join(f"{g} {len(v)}" for g, v in COMP.items()))

if __name__ == "__main__":
    only = sys.argv[1:]
    if only:   # alleen bepaalde onderdelen (testen): python gen_detail.py toren spits
        for f in only: (globals()["bouw_" + f] if "bouw_" + f in globals() else globals()[f])()
        bymat = {}
        for b, m in MAT.items(): bymat.setdefault(m, []).append(b)
        for m, bs in bymat.items(): CMDS.append({"command": "appearance.assign", "params": {"bodies": bs, "color": KLEUR[m]}})
        json.dump({"commands": CMDS}, open(os.path.join(HERE, "test.json"), "w"))
        print(f"{len(MAT)} bodies -> test.json")
    else:
        main()
