"""Kwaliteitscontrole van een LEGO-niveau tegen het detailmodel.

- gaten: plekken waar buitenlucht in de LEGO-versie naar binnen kan, terwijl het detailmodel daar dicht is
  (dak, muur, raam met glas). Gemeten met een 'overstroming' van buitenlucht door de lege cellen.
- binnenwerk zichtbaar: cellen van gewelf/ribben/vloer/inrichting die aan buitenlucht grenzen
- losse stenen (geen nopverbinding met de grondplaat) en zwevende stenen (niets eronder)
- variatie: aandeel 1x1, aantal soorten, gebruik van bijzondere onderdelen
Uitvoer: uit/kwaliteit_<niveau>.json en uit/kwaliteit_<niveau>.png (bovenaanzicht met de probleemplekken)
"""
import os, sys, json
from collections import Counter
import numpy as np
from scipy import ndimage
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "uit")
sys.path.insert(0, HERE)
import voxel as VX, legger as LG, onderdelen as OD

BINNEN = {"gewelf", "rib", "natuursteen_binnen", "vloer", "hout", "ijzer"}

def raster_uit_parts(D):
    nx, ny, nz = D["stats"]["raster"]
    P = np.array(D["parts"]).reshape(-1, 9)
    G = np.full((nx, ny, nz + 2), -1, np.int32)
    for i, (x, y, z, sx, sy, h, k, s, d) in enumerate(P):
        if s == 2: continue                      # grondplaat
        G[x:x + sx, y:y + sy, z - 1:z - 1 + h] = i
    return G, P

def buitenlucht(empty):
    """lege cellen die vanaf de rand (zijkanten en bovenkant) bereikbaar zijn"""
    lab, n = ndimage.label(empty)
    rand = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, -1].ravel()]))
    rand = rand[rand > 0]
    return np.isin(lab, rand)

def check(niveau="minifig"):
    cfg = LG.NIVEAUS[niveau]
    D = json.load(open(os.path.join(OUT, f"viewer_{niveau}.json")))
    G, P = raster_uit_parts(D)
    nx, ny, nz2 = G.shape
    B, M = VX.load_model()
    V = VX.voxelize(B, M, cfg["scale"], LG.raster_grenzen(cfg["scale"]), ss=cfg["ss"], weights=LG.WEIGHTS)
    nz = min(nz2, V["shape"][2]); G = G[:, :, :nz]
    ref = V["cov"][:, :, :nz] > 0.06                   # detailmodel: alles wat er is (ook dunne daken en glas)
    mat = V["mat"][:, :, :nz]; names = V["materialen"]
    ref &= ~np.isin(mat, [i for i, n in enumerate(names) if n in BINNEN])   # alleen de buitenschil telt voor gaten
    ref[:, :, 0] = False
    lego = G >= 0
    ref_ext = buitenlucht(~ref); lego_ext = buitenlucht(~lego)
    # gaten: binnen in het model (niet bereikbaar van buiten), maar in LEGO wel buitenlucht
    lek = lego_ext & ~ref_ext & ~ref          # alleen lucht die in het model binnenlucht is (geen afrondingsverschil van een dakvlak)
    # de eigenlijke openingen: lege LEGO-cellen waar het model materiaal heeft, grenzend aan zo'n lek
    # de eigenlijke openingen: waar buitenlucht (ook buiten in het model) overgaat in lucht die in het model binnen is
    opening = lek & ndimage.binary_dilation(ref_ext & lego_ext, structure=ndimage.generate_binary_structure(3, 1))
    lab, nlek = ndimage.label(opening)
    clusters = []
    if nlek:
        sizes = ndimage.sum(np.ones_like(lab), lab, index=range(1, nlek + 1))
        coms = ndimage.center_of_mass(np.ones_like(lab), lab, index=range(1, nlek + 1))
        p, pz = V["pitch"], V["pitch_z"]; x0, y0 = V["origin"]
        for s_, c_ in sorted(zip(sizes, coms), key=lambda t: -t[0])[:25]:
            mm = mat[int(c_[0]), int(c_[1]), int(c_[2])]
            clusters.append(dict(cellen=int(s_), x_m=round(x0 + (c_[0] + .5) * p, 1), y_m=round(y0 + (c_[1] + .5) * p, 1), z_m=round((c_[2] + .5) * pz, 1),
                                 materiaal_model=names[mm] if mm >= 0 else None))
    # binnenwerk dat aan buitenlucht grenst
    bi = np.isin(mat, [i for i, n in enumerate(names) if n in BINNEN]) & lego
    zichtbaar = bi & ndimage.binary_dilation(lego_ext, structure=ndimage.generate_binary_structure(3, 1))
    # zwevend: onderdeel met niets direct eronder en niet op de grond
    zwevend = 0
    for i, (x, y, z, sx, sy, h, k, s, d) in enumerate(P):
        if s == 2 or z <= 1: continue
        if (G[x:x + sx, y:y + sy, z - 2] < 0).all(): zwevend += 1
    # --- symmetrie (spiegeling noord-zuid rond de lengteas) en herhaling (travees van het schip)
    C = np.full(G.shape, -1, np.int16)
    for i, (x, y, z, sx, sy, h, k, s_, d) in enumerate(P):
        if s_ != 2: C[x:x + sx, y:y + sy, z - 1:z - 1 + h] = k
    C = C[:, :, :nz]; vol_ = C >= 0
    sym_vox = float(((C == C[:, ::-1, :]) & vol_).sum() / max(vol_.sum(), 1))
    # waar wijkt noord van zuid af? clusters van cellen die niet gelijk zijn aan hun spiegelbeeld (alleen de zuidhelft geteld)
    asym = (C != C[:, ::-1, :]) & (vol_ | vol_[:, ::-1, :]); asym[:, C.shape[1] // 2:, :] = False
    labA, nA = ndimage.label(asym)
    asym_lijst = []
    if nA:
        p_, pz_ = V["pitch"], V["pitch_z"]; x0_, y0_ = V["origin"]
        szs = ndimage.sum(np.ones_like(labA), labA, index=range(1, nA + 1)); cms = ndimage.center_of_mass(np.ones_like(labA), labA, index=range(1, nA + 1))
        for s_, c_ in sorted(zip(szs, cms), key=lambda t: -t[0])[:10]:
            asym_lijst.append(dict(cellen=int(s_), x_m=round(x0_ + (c_[0] + .5) * p_, 1), y_m=round(y0_ + (c_[1] + .5) * p_, 1), z_m=round((c_[2] + .5) * pz_, 1)))
    spiegel_dir = {0: 1, 1: 0, 2: 2, 3: 3}
    sleutels = set((int(pid), int(k), int(x), int(y), int(sx), int(sy), int(z), int(s_), int(d)) for (x, y, z, sx, sy, h, k, s_, d), pid in zip(P, range(len(P))) if False)
    pidarr = D.get("pids")
    key = lambda x, y, z, sx, sy, k, s_, d: (k, x, y, z, sx, sy, s_, d)
    alle = set(key(*map(int, (x, y, z, sx, sy, k, s_, d))) for (x, y, z, sx, sy, h, k, s_, d) in P if s_ != 2)
    nyy = G.shape[1]
    sym_st = float(np.mean([key(int(x), int(nyy - y - sy), int(z), int(sx), int(sy), int(k), int(s_), spiegel_dir.get(int(d), int(d)) if s_ in (1, 3, 11) else int(d)) in alle
                            for (x, y, z, sx, sy, h, k, s_, d) in P if s_ != 2]))
    tr = D["stats"].get("travee") or {}
    her_vox = her_st = None
    if tr.get("periode"):
        Pp, st0 = tr["periode"], tr["start"]
        a0, a1 = st0 + 2 * Pp, st0 + 4 * Pp      # travee 3 en 4 tegen de vorige (binnenste travees: 1 heeft de westgevel, 5 het portaal)
        A = C[a0:a1]; Bv = C[a0 - Pp:a1 - Pp]; m_ = (A >= 0) | (Bv >= 0)
        her_vox = float(((A == Bv) & m_).sum() / max(m_.sum(), 1))
        inb = [(x, y, z, sx, sy, k, s_, d) for (x, y, z, sx, sy, h, k, s_, d) in P if s_ != 2 and a0 <= x < a1]
        her_st = float(np.mean([key(int(x - Pp), int(y), int(z), int(sx), int(sy), int(k), int(s_), int(d)) in alle for (x, y, z, sx, sy, k, s_, d) in inb])) if inb else None
    lijst = Counter()
    for q, pid, nm, kn in D["lijst"]: lijst[pid] += q
    totaal = sum(lijst.values())
    bijzonder = {pid: n for pid, n in lijst.items() if pid in {OD.FENCE, OD.SLOPE65, OD.RIDGE2, OD.INVSLOPE, OD.CONE, OD.ROUND1, OD.ROUND2, OD.GRILLE, OD.GRILLE_BRICK, OD.CORNER, OD.JUMPER,
                                                                 *OD.SLOPES.values(), *OD.MASONRY.values(), *OD.TILES.values()}}
    rapport = dict(niveau=niveau, onderdelen=totaal,
                   losse_stenen=D["stats"]["losse_stenen"], hangend_alleen_van_boven=zwevend, overlap=D["stats"]["overlap_cellen"],
                   gaten=dict(lek_volume_cellen=int(lek.sum()), openingen=len(clusters), grootste=clusters[:12]),
                   binnenwerk_zichtbaar_cellen=int(zichtbaar.sum()),
                   symmetrie=dict(cellen=round(sym_vox, 3), stenen=round(sym_st, 3), grootste_verschillen_zuidkant=asym_lijst),
                   herhaling_travees=dict(cellen=None if her_vox is None else round(her_vox, 3), stenen=None if her_st is None else round(her_st, 3)),
                   variatie=dict(soorten_onderdeel=len(lijst), soorten_onderdeel_kleur=D["stats"]["soorten"],
                                 aandeel_1x1=round((lijst.get("3005", 0) + lijst.get("3024", 0)) / totaal, 3),
                                 bijzondere_onderdelen=dict(sorted(bijzonder.items(), key=lambda t: -t[1]))))
    # punten (0-10 per onderdeel; hoger is beter)
    N = rapport["onderdelen"]; var = rapport["variatie"]
    pt = dict(gaten=round(10 * (1 - min(1, rapport["gaten"]["lek_volume_cellen"] / 40000)), 1),
              verbonden=round(10 * (1 - min(1, rapport["losse_stenen"] / (0.03 * N))), 1),
              variatie=round(min(10, var["soorten_onderdeel"] / 7) * (1 - var["aandeel_1x1"]), 1),
              symmetrie=round(10 * (sym_vox + sym_st) / 2, 1),
              herhaling=round(10 * ((her_vox or 0) + (her_st or 0)) / 2, 1))
    pt["totaal_van_50"] = round(sum(pt.values()), 1)
    rapport["punten"] = pt
    json.dump(rapport, open(os.path.join(OUT, f"kwaliteit_{niveau}.json"), "w"), indent=1, ensure_ascii=False)
    # bovenaanzicht met probleemplekken
    fig, ax = plt.subplots(figsize=(12, 7.5))
    top = np.where(lego.any(2), nz - np.argmax(lego[:, :, ::-1], 2), 0)
    ax.imshow(top.T, origin="lower", cmap="Greys", alpha=0.6)
    for name, m_, c in (("opening (lek)", opening, "red"), ("binnenwerk zichtbaar", zichtbaar, "orange")):
        xs, ys = np.nonzero(m_.any(2))
        ax.scatter(xs, ys, s=6, c=c, label=f"{name}: {int(m_.sum())} cellen")
    los = set(D.get("los", []))
    if los:
        L_ = P[sorted(los)]
        ax.scatter(L_[:, 0] + L_[:, 3] / 2, L_[:, 1] + L_[:, 4] / 2, s=4, c="magenta", label=f"losse stenen: {len(los)}")
    ax.set_title(f"Kwaliteit {niveau}: probleemplekken (bovenaanzicht, noppen)"); ax.legend(loc="upper right", fontsize=8)
    plt.tight_layout(); plt.savefig(os.path.join(OUT, f"kwaliteit_{niveau}.png"), dpi=80)
    print(json.dumps(rapport, ensure_ascii=False))
    return rapport

if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv) > 1 else "minifig")
