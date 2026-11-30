"""Montagecontrole: kan het bouwpakket echt in elkaar?

Werkwijze (demontage-planning): begin met het complete model en haal steeds één onderdeel
(of een vooraf samengestelde groep) weg dat langs een rechte lijn helemaal vrij kan schuiven
zonder een ander nog aanwezig onderdeel te raken. Lukt dat tot alleen de grondplaat over is,
dan is de omgekeerde volgorde een geldige bouwvolgorde.

Botsingen worden getest door elk onderdeel te bemonsteren (raster 0.8 mm, 3 lagen in de dikte)
en bij elke stap van 0.5 mm te kijken of een punt meer dan 0.1 mm in een ander onderdeel zit.
Een lipje dat in zijn sleuf schuift raakt dus niets; een lipje dat dwars door hout zou moeten wel.

Uitvoer: montage.json (volgorde + richting per onderdeel/groep) en een samenvatting.
"""
import json, os, sys, time, re
import numpy as np
import shapely
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
EPS, GRID, STEP, MAXD = 0.1, 0.8, 0.5, 450.0

def load():
    P = json.load(open(os.path.join(HERE, "panels.json")))
    if os.path.exists(os.path.join(HERE, "maaswerk.json")) and "--zonder-maaswerk" not in sys.argv:
        P += json.load(open(os.path.join(HERE, "maaswerk.json")))
    for p in P:
        p["t"] = p.get("t", 3.0)
        p["O"] = np.array(p["O"]); p["u"] = np.array(p["u"]); p["v"] = np.array(p["v"]); p["n"] = np.cross(p["u"], p["v"])
        p["poly"] = Polygon(p["outline"][0], p["outline"][1:]).buffer(0)
        p["shr"] = p["poly"].buffer(-EPS); shapely.prepare(p["shr"])
        b = p["poly"].bounds
        S, W = np.meshgrid(np.arange(b[0] + GRID / 2, b[2], GRID), np.arange(b[1] + GRID / 2, b[3], GRID))
        S, W = S.ravel(), W.ravel(); k = shapely.contains_xy(p["poly"], S, W)
        S, W = S[k], W[k]
        # ook de randpunten (lipjes zijn smal)
        bnd = []
        for ring in [p["poly"].exterior] + list(p["poly"].interiors):
            L = ring.length; n = max(4, int(L / 0.5))
            for i in range(n):
                q = ring.interpolate(i * L / n); bnd.append((q.x, q.y))
        bnd = np.array(bnd)
        # randpunten 0.15 mm naar binnen schuiven (anders liggen ze precies op het contactvlak)
        inward = []
        for x, y in bnd:
            c = shapely.Point(x, y)
            inward.append((x, y))
        S = np.concatenate([S, bnd[:, 0]]); W = np.concatenate([W, bnd[:, 1]])
        levels = [0.5] if p["t"] < 2 else [0.2, 0.5, 0.8]
        pts = [p["O"] + np.outer(S, p["u"]) + np.outer(W, p["v"]) + (lv * p["t"]) * p["n"] for lv in levels]
        p["pts"] = np.vstack(pts)
        p["bb"] = np.array([p["pts"].min(0) - 0.5, p["pts"].max(0) + 0.5])
    return P

def inside(q, X):
    d = X - q["O"]; c = d @ q["n"]
    ok = (c > EPS) & (c < q["t"] - EPS)
    if ok.any():
        idx = np.where(ok)[0]
        s = d[idx] @ q["u"]; w = d[idx] @ q["v"]
        ok[idx] = shapely.contains_xy(q["shr"], s, w)
    return ok

def free_path(group, others, d, start=None, maxd=MAXD):
    """kan de groep (lijst onderdelen) langs d helemaal vrij schuiven, tot buiten de omhullende doos van de rest?
    (alleen 'geen buur meer raken' is te soepel: dan kan een onderdeel de lege binnenruimte in schuiven)"""
    pts = np.vstack([g["pts"] for g in group])
    if start is not None: pts = pts + start
    gb = np.array([pts.min(0), pts.max(0)])
    if not others: return True, 0.0
    OB = np.array([o["bb"] for o in others])
    env = np.array([OB[:, 0].min(0), OB[:, 1].max(0)])
    k = 1
    while k * STEP <= maxd:
        sh = k * STEP * d
        lo, hi = gb[0] + sh, gb[1] + sh
        if not np.all((env[0] <= hi) & (env[1] >= lo)):
            return True, k * STEP
        hit = np.all((OB[:, 0] <= hi) & (OB[:, 1] >= lo), axis=1)
        X = None
        for j in np.where(hit)[0]:
            o = others[j]
            if X is None: X = pts + sh
            m = np.all((X >= o["bb"][0]) & (X <= o["bb"][1]), axis=1)
            if m.any() and inside(o, X[m]).any():
                return False, k * STEP
        k += 1
    return True, maxd

def free_two_step(group, others, dirs):
    """eerst een kort stukje (lipje uit de sleuf, max. 6 mm) langs d1, daarna recht weg langs d2.
    Bij het bouwen: van boven/buiten aanvoeren langs -d2 en het laatste stukje langs -d1 op het lipje schuiven."""
    for d1 in dirs:
        for s1 in (1.5, 3.0, 4.5, 6.0):
            ok1, _ = free_path(group, others, d1, maxd=s1)
            if not ok1: break
            for d2 in dirs:
                if np.dot(d1, d2) > 0.999: continue
                ok2, dist = free_path(group, others, d2, start=d1 * s1)
                if ok2: return d1, s1, d2, dist
    return None

def directions(group, others, allow_down=False):
    ds = [np.array(v, float) for v in ((0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]
    for g in group:
        ds += [g["n"], -g["n"]]
    # normalen van buren (lipjes door sleuven in buren bewegen langs hun normaal)
    gb = np.array([np.vstack([g["pts"] for g in group]).min(0) - 4, np.vstack([g["pts"] for g in group]).max(0) + 4])
    for o in others:
        if np.all((o["bb"][0] <= gb[1]) & (o["bb"][1] >= gb[0])):
            ds += [o["n"], -o["n"]]
    out = []
    for d in ds:
        d = d / np.linalg.norm(d)
        if d[2] < -0.3 and not allow_down: continue          # niet door de grondplaat naar beneden
        if not any(np.dot(d, e) > 0.999 for e in out): out.append(d)
    out.sort(key=lambda d: -d[2])         # liefst omhoog
    if allow_down:
        out += [d2 for d2 in (-o for o in out) if not any(np.dot(d2, e) > 0.999 for e in out)]
    return out

def plan(P, groups, order_key, fixed=None, allow_down=False):
    """groups: lijst van lijsten codes die samen bewegen (subassemblages)."""
    fixed = fixed or (lambda p: p["name"] == "grondplaat")
    byc = {p["code"]: p for p in P}
    units = []
    used = set()
    for gname, codes in groups:
        codes = [c for c in codes if c in byc]
        if codes: units.append((gname, codes)); used |= set(codes)
    for p in P:
        if p["code"] not in used and not fixed(p):
            units.append((p["code"] + " " + p["name"], [p["code"]]))
    base = [p for p in P if fixed(p)]
    remaining = list(units)
    seq = []
    while remaining:
        remaining.sort(key=lambda u: order_key(u, byc))
        done = False
        present = [byc[c] for _, cs in remaining for c in cs] + base
        for ui, (gname, codes) in enumerate(remaining):
            group = [byc[c] for c in codes]
            others = [p for p in present if p["code"] not in codes]
            dirs = directions(group, others, allow_down)
            for d in dirs:
                ok, dist = free_path(group, others, d)
                if ok:
                    seq.append(dict(unit=gname, codes=codes, richting=[round(float(x), 3) for x in d], afstand=dist))
                    remaining.pop(ui); done = True
                    print(f"  eruit: {gname:45s} richting {np.round(d, 2)}", flush=True)
                    break
            if done: break
        if not done:
            for ui, (gname, codes) in enumerate(remaining):
                group = [byc[c] for c in codes]
                others = [p for p in present if p["code"] not in codes]
                r = free_two_step(group, others, directions(group, others, allow_down))
                if r:
                    d1, s1, d2, dist = r
                    seq.append(dict(unit=gname, codes=codes, richting=[round(float(x), 3) for x in d2], afstand=dist,
                                    eerst=[round(float(x), 3) for x in d1], eerst_mm=s1))
                    remaining.pop(ui); done = True
                    print(f"  eruit: {gname:45s} eerst {np.round(d1, 2)} ({s1} mm), dan {np.round(d2, 2)}", flush=True)
                    break
        if not done:
            return seq, remaining
    return seq, []

if __name__ == "__main__":
    t0 = time.time()
    P = load()
    stepinfo = json.load(open(os.path.join(HERE, "bouwstappen.json"), encoding="utf8")) if os.path.exists(os.path.join(HERE, "bouwstappen.json")) else []
    stage = {o.split(" ", 1)[0]: s["stap"] for s in stepinfo for o in s["onderdelen"]}
    groups = json.load(open(os.path.join(HERE, "subassemblages.json"), encoding="utf8")) if os.path.exists(os.path.join(HERE, "subassemblages.json")) else []
    # maaswerk wordt plat op zijn muur gelijmd: muur + maaswerk bewegen altijd samen
    byname = {p["name"]: p["code"] for p in P}
    lijm = {}
    for p in P:
        if p["code"].startswith("M") and p["name"].startswith("maaswerk "):
            lijm.setdefault(byname[p["name"][len("maaswerk "):]], []).append(p["code"])
    groups = [(g, cs + [m for c in cs for m in lijm.get(c, [])]) for g, cs in groups]
    in_group = {c for _, cs in groups for c in cs}
    LIJM = [(f"{h} {next(p['name'] for p in P if p['code'] == h)} + maaswerk", [h] + ms) for h, ms in lijm.items()]
    def key(u, byc):
        st = max(stage.get(c, 6 if c.startswith("M") else 3) for c in u[1])
        return (-st, -max(byc[c]["bb"][1][2] for c in u[1]))   # laatste stap en hoogste eerst eruit
    # 1. elke subassemblage apart (in de hand, zonder grondplaat)
    byc = {p["code"]: p for p in P}
    sub_res = {}
    for gname, codes in groups:
        mem = [byc[c] for c in codes]
        big = max(mem, key=lambda p: p["poly"].area)
        sub_lijm = [(n, cs_) for n, cs_ in LIJM if cs_[0] in codes and big["code"] not in cs_]
        if any(big["code"] == cs_[0] for _, cs_ in LIJM):   # basisonderdeel met maaswerk: maaswerk staat dan ook vast
            vast = {big["code"]} | set(lijm.get(big["code"], []))
        else:
            vast = {big["code"]}
        sseq, sstuck = plan(mem, sub_lijm, lambda u, b: (0, 0), fixed=lambda p, vast=vast: p["code"] in vast, allow_down=True)
        sub_res[gname] = dict(basis=big["code"] + " " + big["name"], volgorde=list(reversed(sseq)), vast=[g for g, _ in sstuck])
        print(f"subassemblage {gname}: {'OK' if not sstuck else 'VAST: ' + ', '.join(g for g, _ in sstuck)}")
    # 2. het geheel op de grondplaat
    seq, stuck = plan(P, groups + [(n, cs_) for n, cs_ in LIJM if cs_[0] not in in_group], key)
    print(f"klaar in {time.time() - t0:.0f} s")
    # past de gevonden volgorde bij de bouwstappen? (demontage moet stap voor stap teruglopen)
    stv = [max(stage.get(c, 0) for c in e["codes"]) for e in seq]
    viol = [(seq[i]["unit"], stv[i], seq[i - 1]["unit"], stv[i - 1]) for i in range(1, len(seq)) if stv[i] > stv[i - 1]]
    print("volgorde past bij de bouwstappen" if not viol else f"LET OP: {len(viol)} onderdelen passen niet in de stapvolgorde: {viol[:5]}")
    if stuck:
        print("VAST (kan niet zonder botsing worden geplaatst/verwijderd):")
        for g, cs in stuck: print("   ", g)
    else:
        print("Alles kan in elkaar: bouwvolgorde gevonden.")
    json.dump(dict(volgorde=list(reversed(seq)), vast=[g for g, _ in stuck], subassemblages=sub_res), open(os.path.join(HERE, "montage.json"), "w", encoding="utf8"),
              ensure_ascii=False, indent=1)
