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
PUNTEN = {
    "01": {"titel": "Vanaf de kruising Spireastraat/Azaleastraat (noordhoek)", "fov": (0.6, 1.1), "max_afstand": 450, "punten": [
        ((1191, 403), (47, 112, 58.5)),       # dakkapel 1: bovenkant kap, voorkant
        ((1095, 414), (69, 112, 58.5)),       # dakkapel 2
        ((1007, 424), (91, 112, 58.5)),       # dakkapel 3
        ((928, 435), (113, 112, 58.5)),       # dakkapel 4
        ((854, 444), (135, 112, 58.5)),       # dakkapel 5
        ((1377, 386), (6.5, 105.5, 58.5)),    # hoek plat dak noordwest/noordoost
        ((577, 536), (136, 192, 32)),         # entreegevel: eind bij de luifel, bovenkant
        ((925, 530), (58, 192, 32)),          # hoek F (entreegevel / noordwestwand), bovenkant
        ((925, 718), (58, 192, 0)),           # hoek F, maaiveld
        ((1387, 541), (0, 112, 32)),          # noordhoek kerkzaal, goot
        ((1572, 440), (6.5, 6.5, 58.5)),      # hoek plat dak noordwest/zuidwest
        ((1600, 512), (0, 0, 32)),            # westhoek kerkzaal, goot
    ]},
    "02": {"titel": "Vanaf de Azaleastraat (oosten)", "fov": (0.4, 1.1), "max_afstand": 500,  "punten": [
        ((497, 287), (135, 112, 58.5)),       # dakkapel 5: bovenkant kap
        ((542, 291), (113, 112, 58.5)),       # dakkapel 4
        ((586, 296), (91, 112, 58.5)),        # dakkapel 3
        ((626, 301), (69, 112, 58.5)),        # dakkapel 2
        ((662, 305), (47, 112, 58.5)),        # dakkapel 1
        ((340, 273), (191.5, 105.5, 58.5)),   # hoek plat dak oost
        ((189, 300), (191.5, 6.5, 58.5)),     # hoek plat dak zuid
        ((252, 341), (252, 207, 32)),         # hoek C (oosthoek aanbouw), bovenkant   } deze drie blijven 30-40 px
        ((252, 490), (252, 207, 0)),          # hoek C, maaiveld                       } afwijken: zie rapport
        ((675, 343), (170, 207, 32)),         # hoek D (naast de luifel), bovenkant     }
    ]},
}
CENTER = np.array([126, 104, 30.0]); MM_PER_M = 10.0

def project(params, obj, W, H):
    """SolidCraft-camera: positie (cx, cy, cz), yaw, pitch, verticale fov; geen kanteling opzij."""
    cx, cy, cz, yaw, pitch, fov = params
    C = np.array([cx, cy, cz])
    fwd = np.array([math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), -math.sin(pitch)])
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    f = (H / 2) / math.tan(fov / 2)
    X = obj - C
    return np.c_[W / 2 + f * (X @ right) / (X @ fwd), H / 2 - f * (X @ up) / (X @ fwd)]

def solve(nr, spec, eye=1.6 * MM_PER_M):
    from scipy.optimize import least_squares
    fn = glob.glob(os.path.join(HERE, "fotos", f"{nr}_*.jpg"))[0]
    W, H = Image.open(fn).size
    img = np.array([p for p, _ in spec["punten"]], float)
    obj = np.array([q for _, q in spec["punten"]], float)
    best = None
    # veel startpunten rondom de kerk; camera op ooghoogte (licht vrij), geen kanteling
    for ang in np.linspace(0, 2 * math.pi, 24, endpoint=False):
        for r in (200, 350, 600):
            c0 = np.array([CENTER[0] + r * math.cos(ang), CENTER[1] + r * math.sin(ang), eye])
            to = CENTER - c0
            yaw0 = math.atan2(to[0], to[1]); pitch0 = -math.atan2(to[2], math.hypot(to[0], to[1]))
            for fov0 in (0.5, 1.0):
                x0 = [c0[0], c0[1], c0[2], yaw0, pitch0, fov0]
                def res(p):
                    pr = project(p, obj, W, H)
                    if np.any(((obj - p[:3]) @ np.array([math.sin(p[3]) * math.cos(p[4]), math.cos(p[3]) * math.cos(p[4]), -math.sin(p[4])])) <= 1):
                        return np.full(2 * len(obj) + 1, 1e4)
                    return np.r_[(pr - img).ravel(), (p[2] - eye) * spec.get("hoogte_gewicht", 5.0)]
                try:
                    flo, fhi = spec.get("fov", (0.1, 2.5))
                    if not (flo <= fov0 <= fhi): x0[5] = (flo + fhi) / 2
                    sol = least_squares(res, x0, loss="soft_l1", f_scale=15, bounds=([-2000, -2000, 0, -10, -1.2, flo], [2500, 2000, 80, 10, 1.2, fhi]))
                    if np.hypot(sol.x[0] - CENTER[0], sol.x[1] - CENTER[1]) > spec.get("max_afstand", 1e9): continue
                except Exception:
                    continue
                e = np.sqrt(((project(sol.x, obj, W, H) - img) ** 2).sum(1))
                score = np.median(e) + 0.2 * e.mean()
                if best is None or score < best[0]: best = (score, sol.x, e)
    _, p, e = best
    cx, cy, cz, yaw, pitch, fov = p
    C = np.array([cx, cy, cz])
    fwd = np.array([math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), -math.sin(pitch)])
    dist = float(np.dot(CENTER - C, fwd)); T = C + fwd * dist
    # SolidCraft: camera = target + d*(-sin y cos p, -cos y cos p, sin p)  -> yaw_sc = yaw, pitch_sc = pitch
    cam = dict(target=[round(float(v), 3) for v in T], yaw=round(float(yaw), 5), pitch=round(float(pitch), 5),
               distance=round(dist, 3), fov=round(float(fov), 5))
    pr = project(p, obj, W, H)
    print(f"foto {nr}: mediane afwijking {np.median(e):.1f} px, gemiddeld {e.mean():.1f} px ({e.mean() / W * 100:.1f}% van de breedte); "
          f"camera op ({cx / MM_PER_M:.0f}, {cy / MM_PER_M:.0f}, {cz / MM_PER_M:.1f}) m, fov {math.degrees(fov):.0f} graden")
    for (pp, q), rr in zip(spec["punten"], pr):
        print(f"    {pp} -> {np.round(rr).astype(int).tolist()}  ({np.hypot(*(rr - pp)):.0f} px)")
    return dict(nr=nr, titel=spec["titel"], foto=os.path.basename(fn), breedte=W, hoogte=H, camera=cam,
                afwijking_px=round(float(np.median(e)), 1), camera_m=[round(float(v) / MM_PER_M, 1) for v in C])

if __name__ == "__main__":
    res = [solve(nr, spec) for nr, spec in PUNTEN.items()]
    json.dump(res, open(os.path.join(HERE, "camera_match.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    if "--render" in sys.argv:
        for r in res:
            out = os.path.join(HERE, "screenshots", f"match_{r['nr']}.png")
            subprocess.run([SC, "snapshot", "--in", os.path.join(HERE, "bethelkerk.sc"), "--out", out,
                            "--camera", json.dumps(r["camera"]), "--width", str(r["breedte"]), "--height", str(r["hoogte"]),
                            "--no-axes", "--no-grid", "--quality", "fine"], check=True, capture_output=True)
            print("gerenderd:", out)
