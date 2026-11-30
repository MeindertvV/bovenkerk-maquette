"""Van raster naar LEGO-stenen, per detailniveau.

1. raster (voxel.py) -> kleur per cel (nop x plaat), met niveau-regels (massief/hol, ramen, dakgoot op steenhoogte)
2. grondplaat eronder
3. per steenlaag (3 platen): dakpannen (Slope 45 2x1) op de dakrand, daarna stenen (grootste eerst, richting
   wisselt per laag zodat de naden verspringen), losse plaatjes waar een laag niet vol is
4. controle: geen overlap, elke steen via noppen verbonden met de grondplaat
5. uitvoer: .mpd (LDraw, opent in Studio/LeoCAD), onderdelenlijst, BrickLink Wanted List, Rebrickable-csv, viewerdata
"""
import os, json, time, math
from collections import Counter, defaultdict
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import voxel as VX
import onderdelen as OD

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "uit")
BOUNDS = (-2.0, -26.0, 84.0, 26.0, 73.0)

NIVEAUS = {
    "micro":   dict(titel="Micro", scale=800, ss=4, massa=True,  hol=None,   ramen="wand",  drempel=0.30),
    "midi":    dict(titel="Midi", scale=400, ss=3, massa=True,  hol=(1, 3), ramen="zwart", drempel=0.35),
    "minifig": dict(titel="Minifig", scale=round(6.48 / 19 / 0.008, 3), ss=2, massa=False, hol=(2, 3), ramen="glas", drempel=0.40, creatief=True,
                    glas="Trans-Black", symmetrie=True),
}
WEIGHTS = {"glas": 3.0, "maaswerk": 2.0, "goud": 3.0, "wijzerplaat": 3.0, "deur": 2.0, "leisteen": 1.2}
BINNEN_GROEPEN = ("Interieur", "Inrichting")
X_NAVE0, BAY, N_BAYS = 10.5, 6.48, 5          # uit detail/gen_detail.py: oostkant toren, traveemaat schip

def raster_grenzen(scale):
    """grenzen zo dat de lengteas (y=0) precies op een naad tussen twee noppenrijen valt (spiegelsymmetrie)
    en de traveegrenzen van het schip op hele noppen (herhaalbaarheid)"""
    p = 0.008 * scale
    x0 = X_NAVE0 - math.ceil((X_NAVE0 - BOUNDS[0]) / p) * p
    ny2 = math.ceil(BOUNDS[3] / p)
    return (x0, -ny2 * p, BOUNDS[2], ny2 * p, BOUNDS[4])

def travee_info(V):
    p = V["pitch"]; x0 = V["origin"][0]
    per = BAY / p; P = int(round(per))
    return dict(start=int(round((X_NAVE0 - x0) / p)), periode=P if abs(per - P) < 0.03 else 0, n=N_BAYS)

KL = list(OD.KLEUREN)                     # kleurindex -> naam
KI = {k: i for i, k in enumerate(KL)}

# ------------------------------------------------------------------ 1. raster -> kleuren
def kleurraster(V, cfg):
    names = V["materialen"]; mat = V["mat"]; cov = V["cov"]
    nx, ny, nz = V["shape"]
    glas_like = {"glas", "maaswerk"}
    gi = [i for i, n in enumerate(names) if n in glas_like]
    if cfg["massa"]:
        occ = cov > cfg["drempel"]
        occ |= cov > 0.06            # dunne daken en de naald tellen voor de bovenkant van de kolom
        # massief: alles onder het hoogste gevulde punt van de kolom
        anyc = occ.any(2); top = np.where(anyc, nz - 1 - np.argmax(occ[:, :, ::-1], axis=2), -1)
        kk = np.arange(nz)[None, None, :]
        occ = kk <= top[:, :, None]
    else:
        occ = cov > cfg["drempel"]
        dun = glas_like | {"deur", "wijzerplaat", "lood", "goud", "ijzer"}   # dunne onderdelen: lagere drempel
        gl = sum((V["per"][n] for n in dun if n in V["per"]), np.zeros(V["shape"], np.float32))
        occ |= gl > 0.12
        # buitenschil (daken, muren): ook dunne randjes meetellen, zodat naden en kieren dichtgaan
        schil = [i for i, n in enumerate(names) if n in OD.DAK | {"baksteen", "baksteen_rood", "natuursteen", "tufsteen", "zandsteen_licht", "balustrade"}]
        occ |= (cov > 0.06) & np.isin(mat, schil)
        # waar het model dicht is (ook glas, deuren), moet de LEGO-schil ook dicht zijn: de eerste laag naast de buitenlucht
        binnenmat = [i for i, n in enumerate(names) if n in {"gewelf", "rib", "natuursteen_binnen", "vloer", "hout"}]
        ref = (cov > 0.06) & ~np.isin(mat, binnenmat)
        lab, _ = ndimage.label(~ref)
        rand = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, -1].ravel()]))
        ref_ext = np.isin(lab, rand[rand > 0])
        huid = ~ref_ext & ndimage.binary_dilation(ref_ext, structure=ndimage.generate_binary_structure(3, 1))
        huid[:, :, 0] = False
        occ |= huid
    # materiaal per cel; ramen afhankelijk van niveau
    m = mat.copy()
    if cfg["ramen"] == "wand":
        for i in gi + [i for i, n in enumerate(names) if n in ("deur", "wijzerplaat")]: m[m == i] = -1
    known = m >= 0
    if (occ & ~known).any():   # cellen zonder materiaal: neem het dichtstbijzijnde materiaal
        idx = ndimage.distance_transform_edt(~known, return_distances=False, return_indices=True)
        m = m[tuple(idx)]
    col = np.full(V["shape"], -1, np.int16)
    for i, n in enumerate(names):
        k = OD.MATERIAAL_KLEUR[n]
        if n in glas_like and cfg["ramen"] == "zwart": k = OD.GLAS_KLEUR_DICHT
        if n == "glas" and cfg.get("glas"): k = cfg["glas"]
        col[occ & (m == i)] = KI[k]
    if cfg.get("creatief"):
        # montants: ramen breder dan 4 noppen krijgen elke ~3 noppen een verticale stijl in de kleur van het maaswerk
        g = KI[cfg.get("glas") or "Trans-Clear"]; stijl = KI[OD.MATERIAAL_KLEUR["maaswerk"]]
        lab, _ = ndimage.label(col == g)
        for i_, sl in enumerate(ndimage.find_objects(lab)):
            if sl is None: continue
            ex, ey = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            ax = 0 if ex >= ey else 1; L = max(ex, ey)
            if L < 5: continue
            m_ = max(2, int(round((L + 1) / 3.0)))
            sub = col[sl]; msk = lab[sl] == i_ + 1
            for j in range(1, m_):
                p_ = int(np.floor(j * (L + 1) / m_ + 0.5)) - 1
                if ax == 0: sub[p_][msk[p_]] = stijl
                else: sub[:, p_][msk[:, p_]] = stijl
        # balustrades: plint (een steenlaag), hekwerk (een steenlaag, wordt Fence 1x4x1) en een tegel als leuning erop
        V["hek"] = np.zeros(col.shape, bool)
        if "balustrade" in names:
            bal = (m == names.index("balustrade")) & (col >= 0)
            for x_, y_ in zip(*np.nonzero(bal.any(2))):
                zs_ = np.nonzero(bal[x_, y_])[0]; a_, b_ = zs_.min(), zs_.max()
                c0 = a_ // 3; top_ = 3 * c0 + 7
                if top_ >= col.shape[2]: continue
                col[x_, y_, 3 * c0:top_] = KI["Tan"]
                V["hek"][x_, y_, 3 * c0 + 3:3 * c0 + 6] = True
                for z_ in range(top_, b_ + 1):
                    if bal[x_, y_, z_]: col[x_, y_, z_] = -1
        # kieren onder de dakrand tegen een muur: lege cel met dak erboven en muur ernaast -> muurkleur (tot 3 platen diep)
        dakc = KI["Dark Bluish Gray"]; muurk = [KI[k] for k in ("Tan", "Reddish Brown", "Dark Tan", "Dark Orange")]
        for _ in range(3):
            leeg_ = col < 0
            onder_dak = np.zeros_like(leeg_); onder_dak[:, :, :-1] = col[:, :, 1:] == dakc
            buur = np.full(col.shape, -1, col.dtype)
            for a_, s_ in ((0, 1), (0, -1), (1, 1), (1, -1)):
                r_ = np.roll(col, s_, a_); buur = np.where((buur < 0) & np.isin(r_, muurk), r_, buur)
            vul = leeg_ & onder_dak & (buur >= 0)
            if not vul.any(): break
            col[vul] = buur[vul]
        # kleurruis: een losse muurcel met vier gelijke buren (in een andere muurkleur) krijgt de kleur van de buren
        muur = np.isin(col, [KI[k] for k in ("Tan", "Reddish Brown", "Dark Tan", "Dark Orange")])
        n1, n2, n3, n4 = (np.roll(col, 1, 0), np.roll(col, -1, 0), np.roll(col, 1, 1), np.roll(col, -1, 1))
        ruis = muur & (n1 == n2) & (n2 == n3) & (n3 == n4) & (n1 != col) & np.isin(n1, [KI[k] for k in ("Tan", "Reddish Brown", "Dark Tan", "Dark Orange")])
        col[ruis] = n1[ruis]
    # daken op steenhoogte afronden (zodat dakpannen passen)
    dak = [KI[OD.MATERIAAL_KLEUR[n]] for n in names if n in OD.DAK]
    filled = col >= 0
    anyc = filled.any(2); top = np.where(anyc, nz - 1 - np.argmax(filled[:, :, ::-1], axis=2), -1)
    tc = np.where(anyc, col[np.arange(nx)[:, None], np.arange(ny)[None, :], np.maximum(top, 0)], -1)
    for x, y in zip(*np.nonzero(np.isin(tc, dak))):
        t = top[x, y] + 1; nt = int(round(t / 3.0)) * 3
        c = tc[x, y]
        if nt <= 0: continue
        col[x, y, nt:t] = -1
        lo = max(nt - 3, 0)
        col[x, y, lo:nt] = np.where(col[x, y, lo:nt] >= 0, col[x, y, lo:nt], c) if not cfg["massa"] else c
    # dunne schalen (daken, gewelven) aan de onderkant een steenlaag dikker, zodat elke trede op de vorige rust
    if not cfg["massa"]:
        schaal = np.isin(m, [i for i, n in enumerate(names) if n in OD.DAK | {"gewelf", "rib"}]) & (col >= 0)
        for s in range(1, 4):
            cand = (col[:, :, :-s] < 0) & schaal[:, :, s:]
            col[:, :, :-s][cand] = col[:, :, s:][cand]
            schaal[:, :, :-s] |= cand
        # dakkolom die meer dan een laag lager ligt dan een buur: de plaat zo ver doortrekken dat hij die buur overlapt
        # (anders raken de twee alleen langs een ribbe en blijft er een kier in het dakvlak)
        dak = np.isin(m, [i for i, n in enumerate(names) if n in OD.DAK]) & (col >= 0)
        anyd = dak.any(2)
        nz_ = col.shape[2]
        topd = np.where(anyd, nz_ - 1 - np.argmax(dak[:, :, ::-1], 2), -1)
        botd = np.where(anyd, np.argmax(dak, 2), nz_)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb_bot = np.roll(np.roll(botd, dx, 0), dy, 1); nb_any = np.roll(np.roll(anyd, dx, 0), dy, 1)
            need = anyd & nb_any & (nb_bot > topd) & (np.roll(np.roll(topd, dx, 0), dy, 1) > topd)
            for x, y in zip(*np.nonzero(need)):
                bx, by = (x - dx) % col.shape[0], (y - dy) % col.shape[1]     # de hogere buur
                lo, hi = topd[x, y], botd[bx, by]                             # buur omlaag tot de bovenkant van deze kolom
                if lo >= hi: continue
                seg = col[bx, by, lo:hi]
                col[bx, by, lo:hi] = np.where(seg >= 0, seg, col[bx, by, topd[bx, by]])
    # hol maken: alleen een schil van hol[0] noppen / hol[1] platen dik houden
    vol = col.copy()
    if cfg["hol"]:
        a, b = cfg["hol"]
        st = np.ones((2 * a + 1, 2 * a + 1, 2 * b + 1), bool)
        filled = col >= 0
        inner = ndimage.binary_erosion(filled, structure=st, border_value=0)
        inner[:, :, :3] = False            # onderste steenlaag vol laten
        col[inner] = -1
    return col, vol

def ondersteun(col, vol, parts, los_idx):
    """onder losse stenen het uitgeholde materiaal terugzetten tot op de volgende gevulde cel"""
    n = 0
    for i in los_idx:
        p = parts[i]
        if p["soort"] == "grondplaat": continue
        for x in range(p["x"], p["x"] + p["sx"]):
            for y in range(p["y"], p["y"] + p["sy"]):
                k = p["z0"] - 1
                while k >= 0 and col[x, y, k] < 0 and vol[x, y, k] >= 0:
                    col[x, y, k] = vol[x, y, k]; k -= 1; n += 1
    return n

# ------------------------------------------------------------------ 3. stenen leggen
def maten(tabel):
    """alle (sx, sy, onderdeel, rot) varianten, grootste eerst"""
    out = []
    for (w, d), pid in tabel.items():
        out.append((w, d, pid, 0))
        if w != d: out.append((d, w, pid, 1))
    return sorted(out, key=lambda t: -t[0] * t[1])

def leg_laag(colors, avail, tabel, voorkeur, x_first, naad=None, opts=None):
    """greedy: per vrije cel (scanvolgorde) het grootste passende onderdeel; bij gelijke grootte de voorkeursrichting.
    naad[i] = True: geen onderdeel over de grens tussen kolom i-1 en i (vaste naden -> herhaalbare travees)"""
    nx, ny = colors.shape
    opts = opts or maten(tabel)
    res = []
    xs, ys = np.nonzero(avail)
    order = np.lexsort((ys, xs)) if x_first else np.lexsort((xs, ys))
    for i in order:
        x, y = int(xs[i]), int(ys[i])
        if not avail[x, y]: continue
        c = colors[x, y]; best = None
        for sx, sy, pid, rot in opts:
            if best is not None and sx * sy < best[0] * best[1]: break
            if x + sx > nx or y + sy > ny: continue
            if naad is not None and sx > 1 and naad[x + 1:x + sx].any(): continue
            a = avail[x:x + sx, y:y + sy]
            if not a.all() or not (colors[x:x + sx, y:y + sy] == c).all(): continue
            if best is None or (sx * sy == best[0] * best[1] and (sx >= sy) == voorkeur and (best[0] >= best[1]) != voorkeur):
                best = (sx, sy, pid, rot)
        sx, sy, pid, rot = best
        avail[x:x + sx, y:y + sy] = False
        res.append((x, y, sx, sy, pid, int(c)))
    return res

def leg_vlak(colors, avail, tabel, voorkeur, x_first, naad=None, sym=False, kruis=False):
    """als leg_laag, maar spiegelsymmetrisch rond de lengteas: de helft leggen en spiegelen.
    kruis=True: eerst gecentreerde onderdelen over de as (2 noppen breed), zodat beide helften verbonden zijn."""
    nx, ny = colors.shape
    if not sym or ny % 2:
        return leg_laag(colors, avail, tabel, voorkeur, x_first, naad)
    mid = ny // 2; res = []
    spiegel = avail & avail[:, ::-1] & (colors == colors[:, ::-1])
    av = avail.copy()
    if kruis:
        band = np.zeros_like(av); band[:, mid - 1:mid + 1] = spiegel[:, mid - 1:mid + 1]
        band[:, mid - 1] &= band[:, mid]; band[:, mid] &= band[:, mid - 1]
        opts = [o for o in maten(tabel) if o[1] == 2]
        if opts:
            for r in leg_laag(colors, band.copy(), tabel, voorkeur, True, naad, opts):
                res.append(r); av[r[0]:r[0] + r[2], r[1]:r[1] + r[3]] = False
    half = av & spiegel; half[:, mid:] = False
    for (x, y, sx, sy, pid, c) in leg_laag(colors, half.copy(), tabel, voorkeur, x_first, naad):
        res.append((x, y, sx, sy, pid, c)); res.append((x, ny - y - sy, sx, sy, pid, c))
        av[x:x + sx, y:y + sy] = False; av[x:x + sx, ny - y - sy:ny - y] = False
    if av.any():
        res += leg_laag(colors, av, tabel, voorkeur, x_first, naad)
    return res

def _dakpannen(cands, creatief, dakk, z0, naad=None, kleuren=None):
    """kandidaten (front, back, dir) samenvoegen tot dakpannen van 1-4 breed (langs de goot)"""
    out = []
    groups = defaultdict(list)
    for (fx, fy, bx, by, dx, dy) in cands:
        if dx == 0: groups[(dx, dy, fy)].append(fx)          # rij langs x
        else: groups[(dx, dy, fx)].append(fy)                # rij langs y
    for (dx, dy, line), ps in groups.items():
        ps.sort(); runs = []; cur = [ps[0]]
        for v in ps[1:]:
            breek = dx == 0 and naad is not None and naad[v]          # rij langs x: niet over een naad
            if kleuren is not None:                                      # alleen gelijke kleur samenvoegen
                a_ = (cur[-1], line) if dx == 0 else (line, cur[-1]); b_ = (v, line) if dx == 0 else (line, v)
                breek = breek or kleuren[a_] != kleuren[b_]
            if v == cur[-1] + 1 and not breek: cur.append(v)
            else: runs.append(cur); cur = [v]
        runs.append(cur)
        for run in runs:
            i = 0
            while i < len(run):
                rest = len(run) - i
                w = 1 if not creatief else (4 if rest >= 4 else (3 if rest == 3 else (2 if rest == 2 else 1)))
                if creatief and rest in (5,): w = 3
                seg = run[i:i + w]; i += w
                if dx == 0:
                    fy = line; by = fy - dy
                    x0 = seg[0]; y0 = min(fy, by)
                    part = dict(x=x0, y=y0, sx=w, sy=2, front=[(v, fy) for v in seg], back=[(v, by) for v in seg])
                else:
                    fx = line; bx = fx - dx
                    y0 = seg[0]; x0 = min(fx, bx)
                    part = dict(x=x0, y=y0, sx=2, sy=w, front=[(fx, v) for v in seg], back=[(bx, v) for v in seg])
                kl = int(dakk) if kleuren is None else int(kleuren[part["front"][0]])
                part.update(pid=OD.SLOPES[w], z0=z0, h=3, kleur=kl, soort="dakpan", dir=(dx, dy))
                out.append(part)
    return out

def leg(col, bruggen=None, creatief=False, trav=None, sym=False):
    """bruggen: {plaat-z: [(x1, y1, x2, y2, kleur), ...]} = 1x2-plaatjes die een losse cel aan een vaste buurcel koppelen"""
    bruggen = bruggen or {}
    nx, ny, nz = col.shape
    parts = []
    glas = KI["Trans-Clear"]; dakk = KI["Dark Bluish Gray"]
    ncourse = nz // 3
    D4 = ((0, -1), (0, 1), (1, 0), (-1, 0))
    def naden(c):
        if not trav or not trav["periode"]: return None
        P = trav["periode"]; s = trav["start"] + (0 if c % 2 == 0 else P // 2)
        nd = np.zeros(nx + 1, bool)
        for i in range(s % P, nx, P):
            if 0 < i < nx: nd[i] = True
        return nd
    gereserveerd = {}
    for c in range(ncourse + (1 if nz % 3 else 0)):
        naad = naden(c)
        z0 = 3 * c; zz = col[:, :, z0:z0 + 3]
        full = (zz.shape[2] == 3) & (zz[:, :, 0] >= 0) & (zz[:, :, 0] == zz[:, :, 1]) & (zz[:, :, 1] == zz[:, :, 2])
        if zz.shape[2] < 3: full = np.zeros((nx, ny), bool)
        for k in range(3):
            for (x1, y1, x2, y2, kb) in bruggen.get(z0 + k, []): full[x1, y1] = full[x2, y2] = False
        fc = np.where(full, zz[:, :, 0], -1)
        used = np.zeros((nx, ny), bool)
        for (gx, gy) in gereserveerd.pop(c, []): used[gx, gy] = True
        above = col[:, :, z0 + 3:z0 + 6] if z0 + 3 < nz else np.full((nx, ny, 1), -1)
        top = full & (fc == dakk) & (above.max(2) < 0)
        inb = lambda x, y: 0 <= x < nx and 0 <= y < ny
        leeg = lambda x, y: (not inb(x, y)) or fc[x, y] < 0
        # dakpan 65 graden (2 stenen hoog) waar het dak twee lagen in een keer stijgt (anders een groef in het dakvlak)
        if creatief and z0 + 6 <= nz:
            zz2 = col[:, :, z0 + 3:z0 + 6]
            full2 = (zz2[:, :, 0] >= 0) & (zz2[:, :, 0] == zz2[:, :, 1]) & (zz2[:, :, 1] == zz2[:, :, 2])
            fc2 = np.where(full2, zz2[:, :, 0], -1)
            above2 = col[:, :, z0 + 6:z0 + 9] if z0 + 6 < nz else np.full((nx, ny, 1), -1)
            top2 = full2 & (fc2 == dakk) & (above2.max(2) < 0)
            for x, y in zip(*np.nonzero(full & (fc == dakk) & top2 & ~used)):
                if used[x, y]: continue
                for dx, dy in D4:
                    fx, fy = x + dx, y + dy; bx, by = x - dx, y - dy
                    if not inb(bx, by): continue
                    leeg2 = (not inb(fx, fy)) or fc2[fx, fy] < 0
                    if leeg(fx, fy) and leeg2 and full[bx, by] and fc[bx, by] == dakk and full2[bx, by] and fc2[bx, by] == dakk and not used[bx, by]:
                        used[x, y] = used[bx, by] = True
                        gereserveerd.setdefault(c + 1, []).extend([(x, y), (bx, by)])
                        parts.append(dict(pid=OD.SLOPE65, x=int(min(x, bx)), y=int(min(y, by)), sx=1 + abs(dx), sy=1 + abs(dy), z0=z0, h=6,
                                          kleur=int(dakk), soort="dakpan65", dir=(dx, dy), back=[(int(bx), int(by))], front=[(int(x), int(y))]))
                        break
        # nokstukken 2x2 (dubbele dakpan) waar twee dakcellen naast elkaar aan beide kanten aflopen
        if creatief:
            for x, y in zip(*np.nonzero(top)):
                if used[x, y]: continue
                for (dx, dy) in ((1, 0), (0, 1)):          # dakrichting; nok loopt dwars daarop
                    px, py = dy, dx
                    cells = [(x, y), (x + dx, y + dy), (x + px, y + py), (x + dx + px, y + dy + py)]
                    if not all(inb(a, b) and top[a, b] and not used[a, b] for a, b in cells): continue
                    if not (leeg(x - dx, y - dy) and leeg(x + px - dx, y + py - dy) and leeg(x + 2 * dx, y + 2 * dy) and leeg(x + px + 2 * dx, y + py + 2 * dy)): continue
                    for a, b in cells: used[a, b] = True
                    parts.append(dict(pid=OD.RIDGE2, x=int(x), y=int(y), sx=2, sy=2, z0=z0, h=3, kleur=int(dakk), soort="nok",
                                      as_=("x" if dy else "y"), nostud=cells))
                    break
        # hoekpannen (Slope 45 2x2 dubbel convex) op graten: twee kanten lopen af
        if creatief:
            for x, y in zip(*np.nonzero(top)):
                if used[x, y]: continue
                for a in D4:
                    b = (-a[1], a[0])                                   # ccw(a): hellingen naar a en b
                    if not (leeg(x + a[0], y + a[1]) and leeg(x + b[0], y + b[1])): continue
                    bk = (x - a[0] - b[0], y - a[1] - b[1]); ca = (x - b[0], y - b[1]); cb = (x - a[0], y - a[1])
                    cells = [(x, y), ca, cb, bk]
                    if not all(inb(*q) and full[q] and fc[q] == dakk and not used[q] for q in cells): continue
                    if not (leeg(ca[0] + a[0], ca[1] + a[1]) and leeg(cb[0] + b[0], cb[1] + b[1])): continue
                    for q in cells: used[q] = True
                    parts.append(dict(pid=OD.CORNER, x=int(min(q[0] for q in cells)), y=int(min(q[1] for q in cells)), sx=2, sy=2, z0=z0, h=3,
                                      kleur=int(dakk), soort="hoek", dir=a, back=[(int(bk[0]), int(bk[1]))],
                                      nostud=[(int(q[0]), int(q[1])) for q in cells[:3]]))
                    break
        # dakpannen op de dakrand
        cands = []
        for x, y in zip(*np.nonzero(top)):
            if used[x, y]: continue
            for dx, dy in D4:
                fx, fy = x + dx, y + dy; bx, by = x - dx, y - dy
                if not inb(bx, by): continue
                if leeg(fx, fy) and full[bx, by] and fc[bx, by] == dakk and not used[bx, by]:
                    used[x, y] = used[bx, by] = True
                    cands.append((int(x), int(y), int(bx), int(by), dx, dy)); break
        parts += _dakpannen(cands, creatief, dakk, z0, naad)
        # waterlijsten: schuine afdekking op versprongen natuursteen (steunberen, lijsten) waar de muur erachter doorloopt
        if creatief:
            steen = {KI["Tan"], KI["Dark Tan"]}
            wl = []
            topc = full & (above.max(2) < 0) & np.isin(fc, list(steen)) & ~used
            for x, y in zip(*np.nonzero(topc)):
                if used[x, y]: continue
                for dx, dy in D4:
                    bx, by = x - dx, y - dy
                    if not inb(bx, by) or not leeg(x + dx, y + dy): continue
                    if full[bx, by] and fc[bx, by] == fc[x, y] and not used[bx, by] and above[bx, by].max() >= 0:
                        used[x, y] = used[bx, by] = True; wl.append((int(x), int(y), int(bx), int(by), dx, dy)); break
            for p_ in _dakpannen(wl, True, None, z0, naad, kleuren=fc):
                p_["soort"] = "dakpan"; parts.append(p_)
        # omgekeerde dakpannen onder overstekken (cel zonder iets eronder, naast een ondersteunde cel)
        if creatief and z0 >= 3:
            below = col[:, :, z0 - 1]
            over = full & (below < 0) & (fc != glas) & ~used
            for x, y in zip(*np.nonzero(over)):
                if used[x, y]: continue
                for dx, dy in D4:
                    bx, by = x - dx, y - dy
                    if inb(bx, by) and full[bx, by] and fc[bx, by] == fc[x, y] and not used[bx, by] and below[bx, by] >= 0:
                        used[x, y] = used[bx, by] = True
                        parts.append(dict(pid=OD.INVSLOPE, x=int(min(x, bx)), y=int(min(y, by)), sx=1 + abs(dx), sy=1 + abs(dy), z0=z0, h=3,
                                          kleur=int(fc[x, y]), soort="omgekeerd", dir=(dx, dy), back=[(int(bx), int(by))], front=[(int(x), int(y))]))
                        break
        # stenen (glas apart: alleen glasstenen)
        voorkeur = (c % 2 == 0)
        for tabel, sel in ((OD.BRICKS, (fc >= 0) & (fc != glas)), (OD.GLASS, fc == glas)):
            av = sel & ~used
            for (x, y, sx, sy, pid, k) in leg_vlak(fc, av, tabel, voorkeur, (c % 2 == 1), naad, sym, kruis=(c % 2 == 1)):
                parts.append(dict(pid=pid, x=x, y=y, sx=sx, sy=sy, z0=z0, h=3, kleur=k, soort="steen"))
            used |= sel
        # losse plaatjes waar de laag niet vol is
        for k in range(zz.shape[2]):
            lay = zz[:, :, k]; av = (lay >= 0) & ~full
            for (x1, y1, x2, y2, kb) in bruggen.get(z0 + k, []):
                if av[x1, y1] and av[x2, y2]:
                    av[x1, y1] = av[x2, y2] = False
                    parts.append(dict(pid=OD.PLATES[(2, 1)], x=min(x1, x2), y=min(y1, y2), sx=1 + abs(x1 - x2), sy=1 + abs(y1 - y2), z0=z0 + k, h=1, kleur=int(kb), soort="plaat"))
            if not av.any(): continue
            for (x, y, sx, sy, pid, kk) in leg_vlak(lay, av.copy(), OD.PLATES, voorkeur, ((c + k) % 2 == 1), naad, sym, kruis=((c + k) % 2 == 1)):
                parts.append(dict(pid=pid, x=x, y=y, sx=sx, sy=sy, z0=z0 + k, h=1, kleur=kk, soort="plaat"))
    return parts

def verfraai(parts, shape, mat=None, names=None, hek=None):
    """afwerking: tegels op vrije bovenkanten, metselwerkstenen aan de buitenkant, kegels op pinakels,
    ronde stenen voor losse zuiltjes. Verandert alleen het onderdeel, niet de vorm (geen nieuwe gaten of losse stenen)."""
    nx, ny, nz = shape
    idg = np.full((nx + 2, ny + 2, nz + 4), -1, np.int32)     # rand van 1 cel lucht rondom
    for i, p in enumerate(parts):
        idg[p["x"] + 1:p["x"] + 1 + p["sx"], p["y"] + 1:p["y"] + 1 + p["sy"], p["z0"] + 2:p["z0"] + 2 + p["h"]] = i
    air = idg < 0
    lab, n = ndimage.label(air)
    ext = air & np.isin(lab, np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, -1].ravel()])))
    natuur = {KI["Tan"], KI["Dark Tan"], KI["Reddish Brown"]}
    teller = Counter()
    lood = names.index("lood") if names and "lood" in names else -99
    nieuw = []
    for i, p in enumerate(parts):
        if p["soort"] not in ("steen", "plaat") or p["kleur"] == KI["Trans-Clear"]: continue
        X0, Y0, Z0 = p["x"] + 1, p["y"] + 1, p["z0"] + 2
        X1, Y1, Z1 = X0 + p["sx"], Y0 + p["sy"], Z0 + p["h"]
        boven_vrij = (idg[X0:X1, Y0:Y1, Z1] < 0).all()
        if p["soort"] == "plaat":
            key = (max(p["sx"], p["sy"]), min(p["sx"], p["sy"]))
            if boven_vrij and key in OD.TILES:
                p["pid"] = OD.TILES[key]; p["soort"] = "tegel"; teller["tegel"] += 1
            continue
        rondom = idg[X0 - 1:X1 + 1, Y0 - 1:Y1 + 1, Z0:Z1].copy(); rondom[1:-1, 1:-1] = -1
        alleen = (rondom < 0).all()
        # balustrades: 1x4-stenen van het balustrademateriaal -> hekwerk
        L_ = max(p["sx"], p["sy"])
        if hek is not None and min(p["sx"], p["sy"]) == 1 and L_ >= 4 and hek[p["x"], p["y"], min(p["z0"], hek.shape[2] - 1)]:
            ax_ = 0 if p["sx"] >= p["sy"] else 1
            stukken = [4] * (L_ // 4) + ([L_ % 4] if L_ % 4 else [])
            off = 0
            for j, ln in enumerate(stukken):
                q = dict(p); q["x"] = p["x"] + (off if ax_ == 0 else 0); q["y"] = p["y"] + (off if ax_ == 1 else 0)
                q["sx"], q["sy"] = (ln, 1) if ax_ == 0 else (1, ln)
                if ln == 4: q["pid"] = OD.FENCE; q["soort"] = "hek"; teller["hek"] += 1
                else: q["pid"] = OD.BRICKS[(ln, 1)]; q["soort"] = "steen"
                if j == 0: p.update(q)
                else: nieuw.append(q)
                off += ln
            continue
        # galmborden: 1x2 stenen van lood -> steen met rooster
        if mat is not None and (p["sx"], p["sy"]) in ((2, 1), (1, 2)) and mat[p["x"], p["y"], min(p["z0"], mat.shape[2] - 1)] == lood:
            p["pid"] = OD.GRILLE_BRICK; p["soort"] = "rooster"; teller["rooster"] += 1; continue
        # pinakels: losse 1x1- of 2x2-zuiltjes met een vrije bovenkant krijgen een kegel erop
        if boven_vrij and p["kleur"] in natuur and (p["sx"], p["sy"]) in ((1, 1), (2, 2)) and Z1 + 4 < idg.shape[2]:
            ring = idg[X0 - 1:X1 + 1, Y0 - 1:Y1 + 1, Z1 - 1].copy(); ring[1:-1, 1:-1] = -1
            vrij_rond = (ring < 0).sum() >= ring.size - (p["sx"] * p["sy"]) - 5
            if vrij_rond and (idg[X0:X1, Y0:Y1, Z1:Z1 + 4] < 0).all():
                z = p["z0"] + p["h"]
                if (p["sx"], p["sy"]) == (2, 2):
                    nieuw.append(dict(pid=OD.JUMPER, x=p["x"], y=p["y"], sx=2, sy=2, z0=z, h=1, kleur=p["kleur"], soort="jumper"))
                    nieuw.append(dict(pid=OD.CONE, x=p["x"], y=p["y"], sx=2, sy=2, z0=z + 1, h=3, kleur=p["kleur"], soort="kegel", midden=True))
                else:
                    nieuw.append(dict(pid=OD.CONE, x=p["x"], y=p["y"], sx=1, sy=1, z0=z, h=3, kleur=p["kleur"], soort="kegel"))
                teller["kegel"] += 1
        if (p["sx"], p["sy"]) == (1, 1) and alleen:
            if boven_vrij: p["pid"] = OD.CONE; p["soort"] = "kegel"; teller["kegel"] += 1
            else: p["pid"] = OD.ROUND1; p["soort"] = "rond"; teller["rond"] += 1
            continue
        if (p["sx"], p["sy"]) == (2, 2) and alleen:
            p["pid"] = OD.ROUND2; p["soort"] = "rond"; teller["rond"] += 1; continue
        key = (max(p["sx"], p["sy"]), min(p["sx"], p["sy"]))
        if p["kleur"] in natuur and key in OD.MASONRY:
            buiten = ext[X0 - 1:X1 + 1, Y0:Y1, Z0:Z1].any() or ext[X0:X1, Y0 - 1:Y1 + 1, Z0:Z1].any()
            if buiten: p["pid"] = OD.MASONRY[key]; p["soort"] = "metselwerk"; teller["metselwerk"] += 1
    for p in parts:
        if p["soort"] != "omgekeerd": continue
        fx, fy = p["front"][0]
        if not ext[fx + 1, fy + 1, p["z0"] + 1]:
            p["pid"] = OD.BRICKS[(2, 1)]; p["soort"] = "steen"; teller["omgekeerd_verborgen_naar_steen"] += 1
    parts += nieuw
    return teller

# ------------------------------------------------------------------ 2. grondplaat
def grondplaat(col):
    nx, ny, nz = col.shape
    fp = ndimage.binary_dilation((col >= 0).any(2), iterations=2)
    lay = np.where(fp, KI["Light Bluish Gray"], -1).astype(np.int16)
    tab = dict(OD.PLATES); tab.update(OD.BASEPLATES)
    return [dict(pid=pid, x=x, y=y, sx=sx, sy=sy, z0=-1, h=1, kleur=k, soort="grondplaat")
            for (x, y, sx, sy, pid, k) in leg_laag(lay, fp.copy(), tab, True, x_first=False)]

# ------------------------------------------------------------------ 4. controles
def controle(parts, shape):
    nx, ny, nz = shape
    idg = np.full((nx, ny, nz + 1), -1, np.int32)   # laag 0 = grondplaat
    overlap = 0
    for i, p in enumerate(parts):
        sl = idg[p["x"]:p["x"] + p["sx"], p["y"]:p["y"] + p["sy"], p["z0"] + 1:p["z0"] + 1 + p["h"]]
        overlap += int((sl >= 0).sum()); sl[...] = i
    nostud = np.zeros((nx, ny, nz + 1), bool)       # bovenkant zonder noppen
    for p in parts:
        zt = p["z0"] + p["h"]
        if zt > nz: continue
        if p["soort"] in ("dakpan", "dakpan65"):
            for fx, fy in p["front"]: nostud[fx, fy, zt] = True
        elif p["soort"] == "hoek":
            for fx, fy in p["nostud"]: nostud[fx, fy, zt] = True
        elif p["soort"] in ("tegel", "nok"):
            nostud[p["x"]:p["x"] + p["sx"], p["y"]:p["y"] + p["sy"], zt] = True
    a = idg[:, :, :-1]; b = idg[:, :, 1:]
    m = (a >= 0) & (b >= 0) & (a != b) & ~nostud[:, :, :-1]
    ea, eb = a[m], b[m]
    n = len(parts)
    G = coo_matrix((np.ones(len(ea)), (ea, eb)), shape=(n, n))
    ncomp, lab = connected_components(G, directed=False)
    grounded = set(lab[i] for i, p in enumerate(parts) if p["soort"] == "grondplaat")
    los = [i for i in range(n) if lab[i] not in grounded]
    return dict(overlap_cellen=overlap, losse_stenen=len(los), los_idx=los, componenten=int(ncomp), lab=lab, vast=grounded), idg

def palen(col, parts, chk, max_onderdelen=12, max_gat=45):
    """kleine losse groepen (kruis, windvaan, bol) krijgen een paaltje recht omlaag tot de eerste gevulde cel"""
    lab = chk["lab"]; groepen = defaultdict(list)
    for i in chk["los_idx"]: groepen[lab[i]].append(i)
    n = 0
    for g, idx in groepen.items():
        if len(idx) > max_onderdelen: continue
        p = min((parts[i] for i in idx), key=lambda q: q["z0"])
        x, y = p["x"] + p["sx"] // 2, p["y"] + p["sy"] // 2
        k = p["z0"] - 1; gat = []
        while k >= 0 and col[x, y, k] < 0 and len(gat) <= max_gat:
            gat.append(k); k -= 1
        if k >= 0 and col[x, y, k] >= 0 and len(gat) <= max_gat and gat:
            col[x, y, gat] = p["kleur"]; n += len(gat)
    return n

def vind_bruggen(col, parts, chk, idg, bruggen, per_comp=6):
    """per losse groep een paar plekken waar een losse cel naast een vaste cel ligt (zelfde plaathoogte) -> brugplaatje"""
    lab = chk["lab"]; vast = chk["vast"]
    n = len(parts)
    soort_ok = np.array([p["soort"] in ("steen", "plaat") and p["kleur"] != KI["Trans-Clear"] for p in parts] + [False])
    isvast = np.array([lab[i] in vast for i in range(n)] + [False])
    G = np.where(idg >= 0, idg, n)
    bezet = set((z, x, y) for z, L in bruggen.items() for (x1, y1, x2, y2, _) in L for (x, y) in ((x1, y1), (x2, y2)))
    telling = Counter(); nieuw = 0
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        A = G[max(0, -dx):G.shape[0] - max(0, dx), max(0, -dy):G.shape[1] - max(0, dy), 1:]
        Bn = G[max(0, dx):G.shape[0] - max(0, -dx) if dx < 0 else G.shape[0], max(0, dy):G.shape[1] - max(0, -dy) if dy < 0 else G.shape[1], 1:]
        Bn = G[max(0, dx):G.shape[0] + min(0, dx), max(0, dy):G.shape[1] + min(0, dy), 1:]
        m = (A < n) & (Bn < n) & ~isvast[A] & isvast[Bn] & soort_ok[A] & soort_ok[Bn]
        for x, y, z in zip(*np.nonzero(m)):
            x1, y1 = x + max(0, -dx), y + max(0, -dy); x2, y2 = x1 + dx, y1 + dy
            comp = lab[A[x, y, z]]
            if telling[comp] >= per_comp or (z, x1, y1) in bezet or (z, x2, y2) in bezet: continue
            if col[x1, y1, z] < 0 or col[x2, y2, z] < 0: continue
            bruggen.setdefault(int(z), []).append((int(x1), int(y1), int(x2), int(y2), int(col[x2, y2, z])))
            bezet.add((z, x1, y1)); bezet.add((z, x2, y2)); telling[comp] += 1; nieuw += 1
    return nieuw

# ------------------------------------------------------------------ 5. uitvoer
# viewer: 0 steen/plaat, 1 dakpan, 2 grondplaat, 3 omgekeerde dakpan, 4 nokstuk, 5 kegel, 6 rond, 7 tegel, 8 metselwerk
SOORT_CODE = {"steen": 0, "plaat": 0, "dakpan": 1, "grondplaat": 2, "omgekeerd": 3, "nok": 4, "kegel": 5, "rond": 6, "tegel": 7, "metselwerk": 8,
              "hoek": 9, "rooster": 10, "jumper": 0, "dakpan65": 11, "hek": 12}
PRIJS = {"steen": 0.012, "plaat": 0.007, "grondplaat": 0.006, "tegel": 0.012, "metselwerk": 0.02, "rond": 0.02, "kegel": 0.03}   # euro per nop, grof
def prijs(p):
    if p["soort"] in ("dakpan", "omgekeerd", "nok", "hoek", "dakpan65"): return 0.04 + 0.03 * max(p["sx"], p["sy"])
    if p["soort"] in ("rooster", "jumper", "hek"): return 0.08
    if p["kleur"] == KI["Trans-Clear"]: return 0.08 + 0.02 * p["sx"] * p["sy"]
    return 0.02 + PRIJS[p["soort"]] * p["sx"] * p["sy"]

def schrijf(niveau, cfg, parts, V, chk):
    os.makedirs(OUT, exist_ok=True)
    nx, ny, nz = V["shape"]
    # LDraw
    L = [f"0 FILE bovenkerk_{niveau}.ldr", f"0 Bovenkerk Kampen - {cfg['titel']} (1:{cfg['scale']})", f"0 Name: bovenkerk_{niveau}.ldr",
         "0 Author: gegenereerd uit detail/bovenkerk_detail (SolidCraft) door lego/legger.py", "0 !LDRAW_ORG Unofficial_Model", ""]
    cx = nx / 2; cy = ny / 2
    for p in sorted(parts, key=lambda p: (p["z0"], p["y"], p["x"])):
        pass
    by_course = defaultdict(list)
    for p in parts: by_course[(p["z0"] + 1) // 3 if p["soort"] != "grondplaat" else -1].append(p)
    for course in sorted(by_course):
        for p in by_course[course]:
            k = OD.KLEUREN[KL[p["kleur"]]][0]
            Y = -(p["z0"] + 1 + p["h"]) * 8 + 8   # grondplaat-bovenkant op Y=0
            if p["soort"] in ("dakpan", "omgekeerd", "hoek", "dakpan65"):
                bx = sum(b[0] for b in p["back"]) / len(p["back"]); by = sum(b[1] for b in p["back"]) / len(p["back"])
                X = (bx + 0.5 - cx) * 20; Z = (by + 0.5 - cy) * 20; R = OD.ldraw_rot(p["dir"])
            elif p["soort"] == "nok":
                X = (p["x"] + 1 - cx) * 20; Z = (p["y"] + 1 - cy) * 20; R = OD.ROT0 if p["as_"] == "x" else OD.ROT90
            else:
                X = (p["x"] + p["sx"] / 2 - cx) * 20; Z = (p["y"] + p["sy"] / 2 - cy) * 20
                R = OD.ROT0 if p["sx"] >= p["sy"] else OD.ROT90
            L.append(f"1 {k} {X:g} {Y:g} {Z:g} " + " ".join(str(v) for v in R) + f" {OD.ldraw_file(p['pid'])}")
        L.append("0 STEP")
    open(os.path.join(OUT, f"bovenkerk_{niveau}.mpd"), "w", newline="\r\n").write("\n".join(L) + "\n")
    # onderdelenlijst
    cnt = Counter((p["pid"], KL[p["kleur"]]) for p in parts)
    rows = sorted(cnt.items(), key=lambda t: (t[0][1], t[0][0]))
    with open(os.path.join(OUT, f"onderdelen_{niveau}.csv"), "w", encoding="utf-8") as f:
        f.write("aantal;onderdeel;naam;kleur;ldraw_kleur;bricklink_kleur\n")
        for (pid, kn), n in rows:
            f.write(f"{n};{pid};{OD.NAMEN.get(pid, pid)};{kn};{OD.KLEUREN[kn][0]};{OD.KLEUREN[kn][1]}\n")
    with open(os.path.join(OUT, f"bricklink_{niveau}.xml"), "w", encoding="utf-8") as f:
        f.write("<INVENTORY>\n")
        for (pid, kn), n in rows:
            f.write(f"  <ITEM><ITEMTYPE>P</ITEMTYPE><ITEMID>{pid}</ITEMID><COLOR>{OD.KLEUREN[kn][1]}</COLOR><MINQTY>{n}</MINQTY><CONDITION>X</CONDITION></ITEM>\n")
        f.write("</INVENTORY>\n")
    with open(os.path.join(OUT, f"rebrickable_{niveau}.csv"), "w", encoding="utf-8") as f:
        f.write("Part,Color,Quantity\n")
        for (pid, kn), n in rows: f.write(f"{pid},{OD.KLEUREN[kn][0]},{n}\n")
    # viewerdata: [x, y, z0, sx, sy, h, kleur, soort(0 steen/plaat, 1 dakpan, 2 grondplaat), dir]
    dirs = {(0, -1): 0, (0, 1): 1, (1, 0): 2, (-1, 0): 3}
    losset = set(chk.get("los_idx", []))
    for i, p in enumerate(parts): p["los"] = i in losset
    P = []; LOS = []
    for j, p in enumerate(sorted(parts, key=lambda p: p["z0"])):
        if p["los"]: LOS.append(j)
        s = SOORT_CODE.get(p["soort"], 0)
        d = dirs.get(p.get("dir"), 0) if p["soort"] != "nok" else (2 if p["as_"] == "x" else 0)
        P += [p["x"], p["y"], p["z0"] + 1, p["sx"], p["sy"], p["h"], p["kleur"], s, d]
    stats = dict(niveau=niveau, titel=cfg["titel"], schaal=f"1:{round(cfg['scale'])}", raster=[nx, ny, nz], onderdelen=len(parts),
                 travee=V.get("travee"), origin=list(V["origin"]), pitch=V["pitch"],
                 soorten=len(cnt), prijs_schatting_eur=round(sum(prijs(p) for p in parts)),
                 afmeting_cm=[round(nx * 0.8, 1), round(ny * 0.8, 1), round((nz + 1) * 0.32, 1)],
                 overlap_cellen=chk["overlap_cellen"], losse_stenen=chk["losse_stenen"],
                 per_soort=dict(Counter(p["soort"] for p in parts)))
    json.dump(dict(stats=stats, parts=P, los=LOS, kleuren=[[k, OD.KLEUREN[k][2]] for k in KL], lijst=[[n, pid, OD.NAMEN.get(pid, pid), kn] for (pid, kn), n in rows]),
              open(os.path.join(OUT, f"viewer_{niveau}.json"), "w"), separators=(",", ":"))
    return stats

def bouw(niveau, B=None, M=None, groepen=None):
    cfg = NIVEAUS[niveau]; t = time.time()
    if B is None:
        B, M = VX.load_model()
    if cfg["massa"]:   # binnenkant telt niet mee bij massieve niveaus
        binnen = set(n for g in BINNEN_GROEPEN for n in groepen.get(g, []))
        B = {n: t_ for n, t_ in B.items() if VX.re.sub(r" \(\d+\)$", "", n) not in binnen}
    V = VX.voxelize(B, M, cfg["scale"], raster_grenzen(cfg["scale"]), ss=cfg["ss"], weights=WEIGHTS)
    trav = travee_info(V); V["travee"] = trav
    t1 = time.time()
    col, vol = kleurraster(V, cfg)
    # bovenste lege lagen weg
    zmax = int(np.nonzero((col >= 0).any((0, 1)))[0].max()) + 1
    zmax = int(math.ceil(zmax / 3.0)) * 3
    col = col[:, :, :zmax]; vol = vol[:, :, :zmax]; V["shape"] = col.shape
    bruggen = {}
    for ronde in range(14):
        parts = grondplaat(col) + leg(col, bruggen, cfg.get("creatief", False), trav, cfg.get("symmetrie", False))
        chk, idg = controle(parts, col.shape)
        if chk["losse_stenen"] == 0: break
        bij = ondersteun(col, vol, parts, chk["los_idx"])
        nb = vind_bruggen(col, parts, chk, idg, bruggen) if bij == 0 else 0
        npl = palen(col, parts, chk) if bij == 0 and nb == 0 else 0
        print(f"  {niveau}: ronde {ronde + 1}: {chk['losse_stenen']} losse stenen, {bij} steuncellen, {nb} brugplaatjes, {npl} paalcellen")
        if bij == 0 and nb == 0 and npl == 0: break
    if cfg.get("creatief"):
        print("  afwerking:", dict(verfraai(parts, col.shape, V["mat"][:, :, :col.shape[2]], V["materialen"], V.get("hek", np.zeros(col.shape, bool))[:, :, :col.shape[2]])))
        chk, idg = controle(parts, col.shape)
    chk.pop("lab", None); chk.pop("vast", None)
    t2 = time.time()
    np.save(os.path.join(OUT, f"raster_{niveau}.npy"), col)
    st = schrijf(niveau, cfg, parts, V, chk)
    st["tijd_s"] = dict(raster=round(t1 - t, 1), leggen=round(t2 - t1, 1), totaal=round(time.time() - t, 1))
    print(json.dumps(st, ensure_ascii=False))
    return st

if __name__ == "__main__":
    import sys
    B, M = VX.load_model()
    groepen = json.load(open(os.path.join(VX.ROOT, "detail", "materialen.json")))["groepen"]
    alle = {}
    for nv in (sys.argv[1:] or list(NIVEAUS)):
        alle[nv] = bouw(nv, B, M, groepen)
    pass   # samenvatting: zie bouw_lego.py
