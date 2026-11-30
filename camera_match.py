"""Standpunt van een foto terugrekenen, zodat het model vanuit precies dezelfde camera gerenderd kan worden.

Per foto zijn herkenbare punten aangeklikt (pixelpositie) met hun 3D-positie in het model (mm).
Met OpenCV solvePnP wordt voor een reeks brandpuntsafstanden de camerastand bepaald; de
brandpuntsafstand met de kleinste afwijking (reprojectiefout) wint. Daarna wordt de camera omgezet
naar de SolidCraft-conventie (target, yaw, pitch, distance, verticale fov), die met een testscène is
nagemeten: camera = target + distance * (-sin(yaw)cos(pitch), -cos(yaw)cos(pitch), sin(pitch)).
Uitvoer: camera_match.json en screenshots/match_<nr>.png (zelfde beeldverhouding als de foto)."""
import json, math, os, glob, subprocess, sys
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SC = r"C:\Program Files\SolidCraft\solidcraft-cli.exe"

# (pixel x, y in de foto van 1280 px breed) -> (x, y, z in mm in het model)
Z_SPITS = 226.7   # top van de naald (68 m, Z_SPIRE in gen.py): op de foto's de bol onder het kruis
PUNTEN = {
    "08": {"titel": "Het koor vanuit het noordoosten", "punten": [
        ((858, 14), (17.5, 0, Z_SPITS)),        # top van de spits
        ((512, 118), (224, 0, 112)),          # top van het koordak (koorsluiting)
        ((1025, 392), (143, 57.5, 89.3)),     # noordtransept: westhoek van de gevel, goothoogte
        ((1046, 872), (143, 57.5, 0)),        # noordtransept: westhoek, maaiveld
    ]},
    "32": {"titel": "Koor en noordtransept (Rijksdienst, ca. 1970)", "punten": [
        ((958, 100), (17.5, 0, Z_SPITS)),       # top van de spits
        ((588, 150), (224, 0, 112)),          # top van het koordak
        ((1052, 395), (143, 57.5, 89.3)),     # noordtransept: westhoek, goothoogte
        ((1058, 775), (143, 57.5, 0)),        # noordtransept: westhoek, maaiveld
    ]},
    "07": {"titel": "Toren en schip vanuit het zuidwesten", "fov": (0.5, 1.7), "max_afstand": 700, "punten": [
        ((375, 118), (17.5, 0, Z_SPITS)),       # top van de spits
        ((478, 705), (35, 0, 112)),           # nok van het schip tegen de toren
        ((475, 568), (35, -17.5, 133.3)),     # torenhoek zuidoost, bovenkant romp
        ((482, 762), (35, -17.5, 89.3)),      # goot van het schip tegen de toren
        ((1035, 1140), (143, -78, 0)),        # zuidportaal: oosthoek, maaiveld
        ((942, 1135), (121.4, -78, 0)),       # zuidportaal: westhoek, maaiveld
    ]},
}

def project(params, obj, W, H):
    """SolidCraft-camera: positie (cx, cy, cz), yaw, pitch, verticale fov; geen kanteling opzij."""
    cx, cy, cz, yaw, pitch, fov = params
    C = np.array([cx, cy, cz])
    fwd = np.array([math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), -math.sin(pitch)])
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    f = (H / 2) / math.tan(fov / 2)
    X = obj - C
    return np.c_[W / 2 + f * (X @ right) / (X @ fwd), H / 2 - f * (X @ up) / (X @ fwd)]

def solve(nr, spec, eye=1.6 * 3.3333):
    from scipy.optimize import least_squares
    fn = glob.glob(os.path.join(HERE, "fotos", f"{nr}_*.jpg"))[0]
    W, H = Image.open(fn).size
    img = np.array([p for p, _ in spec["punten"]], float)
    obj = np.array([q for _, q in spec["punten"]], float)
    best = None
    # veel startpunten rondom de kerk; camera op ooghoogte (licht vrij), geen kanteling
    for ang in np.linspace(0, 2 * math.pi, 24, endpoint=False):
        for r in (150, 300, 600):
            c0 = np.array([140 + r * math.cos(ang), r * math.sin(ang), eye])
            to = np.array([140, 0, 70.0]) - c0
            yaw0 = math.atan2(to[0], to[1]); pitch0 = -math.atan2(to[2], math.hypot(to[0], to[1]))
            for fov0 in (0.5, 1.0):
                x0 = [c0[0], c0[1], c0[2], yaw0, pitch0, fov0]
                def res(p):
                    pr = project(p, obj, W, H)
                    if np.any(((obj - p[:3]) @ np.array([math.sin(p[3]) * math.cos(p[4]), math.cos(p[3]) * math.cos(p[4]), -math.sin(p[4])])) <= 1):
                        return np.full(2 * len(obj) + 1, 1e4)
                    return np.r_[(pr - img).ravel(), (p[2] - eye) * 5.0]
                try:
                    flo, fhi = spec.get("fov", (0.1, 2.5))
                    if not (flo <= fov0 <= fhi): x0[5] = (flo + fhi) / 2
                    sol = least_squares(res, x0, loss="soft_l1", f_scale=15, bounds=([-2000, -2000, 0, -10, -1.2, flo], [2500, 2000, 80, 10, 1.2, fhi]))
                    if np.hypot(sol.x[0] - 140, sol.x[1]) > spec.get("max_afstand", 1e9): continue
                except Exception:
                    continue
                e = np.sqrt(((project(sol.x, obj, W, H) - img) ** 2).sum(1))
                score = np.median(e) + 0.2 * e.mean()
                if best is None or score < best[0]: best = (score, sol.x, e)
    _, p, e = best
    cx, cy, cz, yaw, pitch, fov = p
    C = np.array([cx, cy, cz])
    fwd = np.array([math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), -math.sin(pitch)])
    dist = float(np.dot(np.array([140, 0, 70.0]) - C, fwd)); T = C + fwd * dist
    # SolidCraft: camera = target + d*(-sin y cos p, -cos y cos p, sin p)  -> yaw_sc = yaw, pitch_sc = pitch
    cam = dict(target=[round(float(v), 3) for v in T], yaw=round(float(yaw), 5), pitch=round(float(pitch), 5),
               distance=round(dist, 3), fov=round(float(fov), 5))
    pr = project(p, obj, W, H)
    print(f"foto {nr}: mediane afwijking {np.median(e):.1f} px, gemiddeld {e.mean():.1f} px ({e.mean() / W * 100:.1f}% van de breedte); "
          f"camera op ({cx / 3.333:.0f}, {cy / 3.333:.0f}, {cz / 3.333:.1f}) m, fov {math.degrees(fov):.0f} graden")
    for (pp, q), rr in zip(spec["punten"], pr):
        print(f"    {pp} -> {np.round(rr).astype(int).tolist()}  ({np.hypot(*(rr - pp)):.0f} px)")
    return dict(nr=nr, titel=spec["titel"], foto=os.path.basename(fn), breedte=W, hoogte=H, camera=cam,
                afwijking_px=round(float(np.median(e)), 1), camera_m=[round(float(v) / 3.3333, 1) for v in C])

if __name__ == "__main__":
    res = [solve(nr, spec) for nr, spec in PUNTEN.items()]
    json.dump(res, open(os.path.join(HERE, "camera_match.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    if "--render" in sys.argv:
        for r in res:
            out = os.path.join(HERE, "screenshots", f"match_{r['nr']}.png")
            subprocess.run([SC, "snapshot", "--in", os.path.join(HERE, "bovenkerk.sc"), "--out", out,
                            "--camera", json.dumps(r["camera"]), "--width", str(r["breedte"]), "--height", str(r["hoogte"]),
                            "--no-axes", "--no-grid", "--quality", "fine"], check=True, capture_output=True)
            print("gerenderd:", out)
