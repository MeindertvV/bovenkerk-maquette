"""Render een LEGO-niveau met SolidCraft vanuit vaste camerastandpunten -> uit/render/<niveau>_<view>.png
De stenen worden als mesh (per kleur een OBJ, in mm op echte LEGO-maat) in SolidCraft geladen.
Gebruik: python lego/render_lego.py minifig [view ...]"""
import os, sys, json, math, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "uit"); RD = os.path.join(OUT, "render")
SC = r"C:\Program Files\SolidCraft\solidcraft-cli.exe"
S, PL = 8.0, 3.2   # mm

def box(x0, y0, z0, x1, y1, z1):
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return V, F

def prism_along(profile, a0, a1, axis, flip):
    """profiel (u = diepte langs 'axis' van 0..2, v = hoogte) uitgetrokken over breedte a0..a1 -> lokale coords"""
    pass

def part_mesh(x, y, z, sx, sy, h, s, d):
    """driehoeken (V, F) voor één onderdeel; x,y in noppen, z in platen (z = 1 is bovenkant grondplaat)"""
    g = 0.12
    X0, Y0, Z0 = x * S + g, y * S + g, (z - 1) * PL
    X1, Y1, Z1 = (x + sx) * S - g, (y + sy) * S - g, (z - 1 + h) * PL - 0.02
    if s in (0, 2, 7, 8, 10, 12): return box(X0, Y0, Z0, X1, Y1, Z1)
    if s == 9:   # hoekpan: bovenvlak = achterste cel, hellingen naar a en ccw(a)
        from scipy.spatial import ConvexHull
        a = [(0, -1), (0, 1), (1, 0), (-1, 0)][d]; b = (-a[1], a[0])
        bx = (x + 0.5 + (1 if (a[0] + b[0]) < 0 else 0)) * S; by = (y + 0.5 + (1 if (a[1] + b[1]) < 0 else 0)) * S   # midden achterste cel
        top = [(bx + ex * S / 2, by + ey * S / 2, Z1) for ex in (-1, 1) for ey in (-1, 1)]
        base = [(X0, Y0, Z0), (X1, Y0, Z0), (X1, Y1, Z0), (X0, Y1, Z0)]
        pts = np.array(top + base); hull = ConvexHull(pts)
        return [tuple(v) for v in pts], [tuple(int(i) for i in f) for f in hull.simplices]
    if s in (5, 6):   # kegel / rond: achthoekige cilinder (kegel: smaller boven)
        cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2; r0 = (X1 - X0) / 2; r1 = r0 * (0.35 if s == 5 else 1.0)
        V = [(cx + r0 * math.cos(k * math.pi / 4), cy + r0 * math.sin(k * math.pi / 4), Z0) for k in range(8)] + \
            [(cx + r1 * math.cos(k * math.pi / 4), cy + r1 * math.sin(k * math.pi / 4), Z1) for k in range(8)] + [(cx, cy, Z0), (cx, cy, Z1)]
        F = []
        for k in range(8):
            a, b = k, (k + 1) % 8
            F += [(a, b, b + 8), (a, b + 8, a + 8), (16, b, a), (17, a + 8, b + 8)]
        return V, F
    dirs = [(0, -1), (0, 1), (1, 0), (-1, 0)]
    if s == 4:   # nokstuk: nok in het midden, as langs x (d=2) of y
        if d == 2:   # nok langs x, hellingen naar +-y
            ym = (Y0 + Y1) / 2; lip = Z0 + 0.8
            V = [(X0, Y0, Z0), (X1, Y0, Z0), (X1, Y1, Z0), (X0, Y1, Z0), (X0, Y0, lip), (X1, Y0, lip), (X1, Y1, lip), (X0, Y1, lip), (X0, ym, Z1), (X1, ym, Z1)]
        else:
            xm = (X0 + X1) / 2; lip = Z0 + 0.8
            V = [(X0, Y0, Z0), (X0, Y1, Z0), (X1, Y1, Z0), (X1, Y0, Z0), (X0, Y0, lip), (X0, Y1, lip), (X1, Y1, lip), (X1, Y0, lip), (xm, Y0, Z1), (xm, Y1, Z1)]
        F = [(0, 2, 1), (0, 3, 2), (0, 1, 5), (0, 5, 4), (3, 7, 6), (3, 6, 2), (4, 5, 9), (4, 9, 8), (7, 8, 9), (7, 9, 6), (0, 4, 8), (0, 8, 3), (3, 8, 7), (1, 2, 6), (1, 6, 9), (1, 9, 5)]
        return V, F
    dx, dy = dirs[d]
    # dakpan (1) / omgekeerd (3): voorkant in richting d, diepte 2 noppen
    def loc(u, w, zz):   # u = 0..2*S langs d vanaf de achterkant, w = 0..breedte dwars
        if dx == 1: return (X0 + u, Y0 + w, zz)
        if dx == -1: return (X1 - u, Y0 + w, zz)
        if dy == 1: return (X0 + w, Y0 + u, zz)
        return (X0 + w, Y1 - u, zz)
    D_ = (X1 - X0) if dx else (Y1 - Y0); W = (Y1 - Y0) if dx else (X1 - X0)
    if s in (1, 11): prof = [(0, Z0), (D_, Z0), (D_, Z0 + 1.3), (D_ / 2, Z1), (0, Z1)]
    else: prof = [(0, Z0), (D_ / 2, Z0), (D_, Z1 - 1.3), (D_, Z1), (0, Z1)]
    n = len(prof)
    V = [loc(u, 0, zz) for u, zz in prof] + [loc(u, W, zz) for u, zz in prof]
    F = [(0, i, i + 1) for i in range(1, n - 1)] + [(n, n + i + 1, n + i) for i in range(1, n - 1)]
    for i in range(n):
        j = (i + 1) % n; F += [(i, j, j + n), (i, j + n, i + n)]
    return V, F

def write_objs(niveau):
    D = json.load(open(os.path.join(OUT, f"viewer_{niveau}.json")))
    P = np.array(D["parts"]).reshape(-1, 9); kl = D["kleuren"]
    os.makedirs(RD, exist_ok=True)
    files = []
    for k, (naam, hexc) in enumerate(kl):
        sel = P[P[:, 6] == k]
        if not len(sel): continue
        fn = os.path.join(RD, f"{niveau}_{naam.replace(' ', '_').replace('-', '_')}.obj")
        with open(fn, "w") as f:
            off = 1
            for (x, y, z, sx, sy, h, kk, s, d) in sel:
                V, F = part_mesh(int(x), int(y), int(z), int(sx), int(sy), int(h), int(s), int(d))
                f.write("".join(f"v {a:.2f} {b:.2f} {c:.2f}\n" for a, b, c in V))
                f.write("".join(f"f {a + off} {b + off} {c + off}\n" for a, b, c in F))
                off += len(V)
        files.append((fn, naam, hexc))
    return files, D

VIEWS = {   # yaw, pitch, afstandsfactor, doel (fractie van de maat)
    "zuidwest": (0.75, 0.30, 1.25, (0.5, 0.5, 0.30)),
    "noordoost": (3.89, 0.30, 1.25, (0.5, 0.5, 0.30)),
    "zuidoost": (-0.75, 0.30, 1.25, (0.5, 0.5, 0.30)),
    "noordwest": (2.36, 0.35, 1.25, (0.5, 0.5, 0.30)),
    "boven": (0.0, 1.45, 1.3, (0.5, 0.5, 0.0)),
    "viering_boven": (0.9, 0.85, 0.45, (0.56, 0.5, 0.22)),
    "toren": (0.6, 0.15, 0.55, (0.08, 0.5, 0.55)),
    "koor": (-1.2, 0.35, 0.6, (0.82, 0.5, 0.15)),
    "portaal_zuid": (0.15, 0.12, 0.35, (0.48, 0.12, 0.08)),
    "schipdak": (0.5, 0.75, 0.25, (0.37, 0.5, 0.44)),
    "toren_zuid": (0.0, 0.05, 0.3, (0.05, 0.5, 0.33)),
}

def render(niveau, views=None):
    files, D = write_objs(niveau)
    nx, ny, nz = D["stats"]["raster"]
    cmds = []
    for fn, naam, hexc in files:
        cmds.append({"command": "file.insert_mesh", "params": {"path": fn, "units": "mm", "name": naam}})
    for fn, naam, hexc in files:
        cmds.append({"command": "appearance.assign", "params": {"components": [naam], "color": hexc}})
    sj = os.path.join(RD, f"{niveau}_scene.json"); scn = os.path.join(RD, f"{niveau}_scene.sc")
    json.dump({"commands": cmds}, open(sj, "w"))
    r = subprocess.run([SC, "run", sj, "--save", scn, "--allow-errors"], capture_output=True, text=True)
    if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:])
    L = max(nx, ny) * S
    out = []
    for v in (views or VIEWS):
        yaw, pitch, fac, (fx, fy, fz) = VIEWS[v]
        cam = {"target": [fx * nx * S, fy * ny * S, fz * nz * PL], "yaw": yaw, "pitch": pitch, "distance": fac * L * 1.4}
        png = os.path.join(RD, f"{niveau}_{v}.png")
        subprocess.run([SC, "snapshot", "--in", scn, "--out", png, "--width", "1400", "--height", "1000", "--no-grid", "--no-axes", "--camera", json.dumps(cam)], capture_output=True)
        out.append(png)
    print("\n".join(out))
    return out

if __name__ == "__main__":
    render(sys.argv[1] if len(sys.argv) > 1 else "minifig", sys.argv[2:] or None)
