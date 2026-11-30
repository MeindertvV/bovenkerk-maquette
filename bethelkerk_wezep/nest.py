"""Legt alle onderdelen op snijplaten en schrijft SVG + DXF (+ PNG-voorbeeld).
Rood (#ff0000) = snijden, blauw (#0000ff) = graveren (onderdeelnummer).
Gebruik: python nest.py [breedte] [hoogte] [panelen.json] [uitvoermap] [dikte-label]
         python nest.py                                  -> hoofdplaten 400x300, 3 mm
         python nest.py 200 150 maaswerk.json snijbestanden_maaswerk 1   -> maaswerk op 1 mm"""
import json, math, os, sys
import numpy as np
from shapely.geometry import Polygon, box
from shapely import affinity
from shapely.ops import polylabel, unary_union

OUT = os.path.dirname(os.path.abspath(__file__))
NUMMERS = "--zonder-nummers" not in sys.argv          # zonder: geen gravure van onderdeelnummers (goedkoper)
sys.argv = [a for a in sys.argv if a != "--zonder-nummers"]
SW = float(sys.argv[1]) if len(sys.argv) > 1 else 400.0
SH = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
MARGIN, GAP = 5.0, 2.5
SRC = sys.argv[3] if len(sys.argv) > 3 else "panels.json"
ODIR = sys.argv[4] if len(sys.argv) > 4 else "snijbestanden"
TLAB = sys.argv[5] if len(sys.argv) > 5 else "3"
MAIN = SRC == "panels.json"
KLEM = 0.12   # mm: buitenrand van maaswerk-klemstukken groter snijden
P = json.load(open(os.path.join(OUT, SRC)))

parts = []
for p in P:
    g = Polygon(p["outline"][0], p["outline"][1:]).buffer(0)
    if p.get("group") == "maaswerk" and KLEM > 0:
        # klemstuk: buitenrand iets groter snijden (compenseert de kerf), openingen ongewijzigd
        g = Polygon(p["outline"][0]).buffer(KLEM, join_style=2).difference(unary_union([Polygon(r) for r in p["outline"][1:]])).buffer(0)
    n = np.cross(p["u"], p["v"])
    grav = [Polygon(c) for c in p.get("gravure", [])]
    # de laser graveert de bovenkant. Zonder spiegelen ligt de c=T-zijde boven. Daken (n omhoog) spiegelen zodat
    # nummers + brandsporen aan de binnenkant zitten; onderdelen MET gevelgravure (op c=0 = buitenkant) spiegelen
    # zodat de gravure aan de buitenkant komt.
    gc = p.get("grav_c", 0.0)      # 0: gravure op c=0 (buitenkant muren); T: op c=T (buitenkant daken)
    if (grav and gc == 0) or (not grav and n[2] > 0.3 and p["name"] != "grondplaat"):
        g = affinity.scale(g, xfact=-1, origin=(0, 0)); grav = [affinity.scale(x, xfact=-1, origin=(0, 0)) for x in grav]
    # beste rotatie: kleinste omhullende rechthoek
    best = None
    mrr = g.minimum_rotated_rectangle
    cs = list(mrr.exterior.coords)
    angs = {0.0, 90.0}
    for a, b in zip(cs[:-1], cs[1:]):
        angs.add(-math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
    for ang in angs:
        for extra in (0, 90):
            gg = affinity.rotate(g, ang + extra, origin=(0, 0))
            x0, y0, x1, y1 = gg.bounds
            w, h = x1 - x0, y1 - y0
            if w > SW - 2 * MARGIN or h > SH - 2 * MARGIN: continue
            key = (w * h, -w)  # liefst liggend
            if best is None or key < best[0]:
                best = (key, affinity.translate(gg, -x0, -y0), w, h,
                        [affinity.translate(affinity.rotate(x, ang + extra, origin=(0, 0)), -x0, -y0) for x in grav])
    if best is None:
        sys.exit(f"onderdeel {p['code']} {p['name']} past niet op {SW}x{SH}")
    parts.append(dict(code=p["code"], name=p["name"], g=best[1], w=best[2], h=best[3], grav=best[4]))

# proefstrook: sleuven 2.7 .. 3.2 mm om de pasvorm met jouw plaat + laser te testen
strip = Polygon()
if MAIN:
  widths = [2.7, 2.8, 2.9, 3.0, 3.1, 3.2]
  strip = box(0, 0, 8 + 11 * len(widths), 16)
  for i, wd in enumerate(widths):
      cx = 9 + 11 * i
      strip = strip.difference(box(cx - wd / 2, 4, cx + wd / 2, 12))
  parts.append(dict(code="PROEF", name="proefstrook sleuven 2.7-3.2", g=strip, w=8 + 11 * len(widths), h=16,
                    labels=[(9 + 11 * i, 13.6, f"{wd:.1f}") for i, wd in enumerate(widths)]))

# MaxRects-packing (rectpack), met rotatie
from rectpack import newPacker, MaxRectsBssf, MaxRectsBaf, MaxRectsBl, MaxRectsBlsf, PackingMode, PackingBin
from rectpack import SORT_AREA, SORT_PERI, SORT_LSIDE, SORT_SSIDE, SORT_RATIO, SORT_DIFF
def pack(nbins, algo, sort_):
    pk = newPacker(mode=PackingMode.Offline, bin_algo=PackingBin.BFF, pack_algo=algo, sort_algo=sort_, rotation=True)
    S = 100  # 0.01 mm resolutie
    for i, q in enumerate(parts):
        pk.add_rect(int((q["w"] + GAP) * S) + 1, int((q["h"] + GAP) * S) + 1, rid=i)
    for _ in range(nbins):
        pk.add_bin(int((SW - 2 * MARGIN + GAP) * S), int((SH - 2 * MARGIN + GAP) * S))
    pk.pack()
    return pk, S
# zuinigste combinatie van algoritme en sorteervolgorde (minste platen)
best_pk = None
for nb in range(1, 20):
    for algo in (MaxRectsBssf, MaxRectsBaf, MaxRectsBl, MaxRectsBlsf):
        for sort_ in (SORT_AREA, SORT_LSIDE, SORT_PERI, SORT_SSIDE, SORT_RATIO, SORT_DIFF):
            pk, Sc = pack(nb, algo, sort_)
            if len(pk.rect_list()) == len(parts): best_pk = (pk, Sc); break
        if best_pk: break
    if best_pk: break
pk, Sc = best_pk
sheets = [dict(parts=[]) for _ in range(len(pk))]
for b, x, y, w, h, rid in pk.rect_list():
    q = parts[rid]
    rot = (abs(w - (int((q["w"] + GAP) * Sc) + 1)) > 1)
    if rot:
        q["g"] = affinity.translate(affinity.rotate(q["g"], 90, origin=(0, 0)), q["h"], 0)
        q["grav"] = [affinity.translate(affinity.rotate(x, 90, origin=(0, 0)), q["h"], 0) for x in q.get("grav", [])]
        q["w"], q["h"] = q["h"], q["w"]; q["rot"] = True
    q["pos"] = (MARGIN + x / Sc, MARGIN + y / Sc)
    sheets[b]["parts"].append(q)
sheets = [s_ for s_ in sheets if s_["parts"]]
# kleine onderdelen in gaten van grote plaatsen gebeurt niet; wel een tweede pass om lege plekken op te vullen: niet nodig

outdir = os.path.join(OUT, ODIR); os.makedirs(outdir, exist_ok=True)
for f in os.listdir(outdir): os.remove(os.path.join(outdir, f))

def svg_path(poly):
    d = ""
    for ring in [poly.exterior] + list(poly.interiors):
        cs = list(ring.coords)
        d += "M" + " L".join(f"{x:.3f},{SH - y:.3f}" for x, y in cs[:-1]) + " Z "
    return d

def dxf_lines(poly, layer):
    out = []
    for ring in [poly.exterior] + list(poly.interiors):
        cs = list(ring.coords)
        for (x1, y1), (x2, y2) in zip(cs[:-1], cs[1:]):
            out += ["0", "LINE", "8", layer, "10", f"{x1:.4f}", "20", f"{y1:.4f}", "30", "0", "11", f"{x2:.4f}", "21", f"{y2:.4f}", "31", "0"]
    return out

import matplotlib; matplotlib.use("Agg")
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
_FONT = FontProperties(family="DejaVu Sans")
def tekst_lijnen(txt, x, y, size):
    """tekst als lijnen (polygonen) in plaat-coördinaten (mm, y omhoog), horizontaal gecentreerd op x, met de onderkant
    van de letters ongeveer op y. Lasersoftware en snijdiensten herkennen tekst-elementen vaak niet; lijnen wel."""
    tp = TextPath((0, 0), txt, size=size, prop=_FONT)
    polys = tp.to_polygons()
    if not polys: return []
    allp = np.vstack(polys); x0, x1 = allp[:, 0].min(), allp[:, 0].max()
    return [[(x + px - (x0 + x1) / 2, y + py) for px, py in poly] for poly in polys]
def svg_lijnen(polys):
    return "".join("M" + " L".join(f"{px:.3f},{SH - py:.3f}" for px, py in p) + " Z " for p in polys)
def dxf_tekst(polys, layer):
    out = []
    for p in polys:
        for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
            out += ["0", "LINE", "8", layer, "10", f"{x1:.4f}", "20", f"{y1:.4f}", "30", "0", "11", f"{x2:.4f}", "21", f"{y2:.4f}", "31", "0"]
    return out
import matplotlib.pyplot as plt
summary = []
for si, sh in enumerate(sheets, 1):
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{SW}mm" height="{SH}mm" viewBox="0 0 {SW} {SH}">',
           f'<!-- Bethelkerk Wezep 1:100 - plaat {si}/{len(sheets)} - {TLAB} mm - rood=snijden, blauw=graveren -->',
           f'<rect x="0" y="0" width="{SW}" height="{SH}" fill="none" stroke="#00ff00" stroke-width="0.1"/>']
    dxf = ["0", "SECTION", "2", "ENTITIES"]
    fig, ax = plt.subplots(figsize=(SW / 25.4, SH / 25.4), dpi=100)
    for q in sh["parts"]:
        g = affinity.translate(q["g"], *q["pos"])
        if q["code"] == "PROEF": svg.append("<!-- PROEF: proefstrook met sleuven 2,7-3,2 mm -->")
        svg.append(f'<path d="{svg_path(g)}" fill="none" stroke="#ff0000" stroke-width="0.1"/>')
        dxf += dxf_lines(g, "SNIJDEN")
        # label
        lp = polylabel(g, tolerance=0.2)
        room = g.exterior.distance(lp)
        for r in g.interiors: room = min(room, r.distance(lp))
        fs = min(3.0, room * 0.9)
        # gevelgravure (blinde nissen, wijzerplaat): altijd, ook zonder nummers
        for x in q.get("grav", []):
            gx = affinity.translate(x, *q["pos"])
            svg.append(f'<path d="{svg_path(gx)}" fill="none" stroke="#0000ff" stroke-width="0.1"/>')
            dxf += dxf_lines(gx, "GRAVEREN")
            xs, ys = gx.exterior.xy; ax.plot(xs, ys, color="#0000c0", lw=0.3)
        if fs >= 1.6 and NUMMERS and not q.get("grav"):
            tl_ = tekst_lijnen(q["code"], lp.x, lp.y - fs * 0.35, fs)
            svg.append(f'<path d="{svg_lijnen(tl_)}" fill="none" stroke="#0000ff" stroke-width="0.1"/>')
            dxf += dxf_tekst(tl_, "GRAVEREN")
        for (lx, ly, txt) in q.get("labels", []):
            X, Y = q["pos"][0] + lx, q["pos"][1] + ly
            if q.get("rot"): X, Y = q["pos"][0] + q["w"] - ly, q["pos"][1] + lx
            tl_ = tekst_lijnen(txt, X, Y - 0.6, 1.8)
            svg.append(f'<path d="{svg_lijnen(tl_)}" fill="none" stroke="#0000ff" stroke-width="0.1"/>')
            dxf += dxf_tekst(tl_, "GRAVEREN")
        for ring in [g.exterior] + list(g.interiors):
            xs, ys = ring.xy; ax.plot(xs, ys, color="#c00000", lw=0.4)
        ax.text(lp.x, lp.y, q["code"], color="#0000c0", fontsize=4, ha="center", va="center")
        summary.append((q["code"], q["name"], si, round(q["w"], 1), round(q["h"], 1)))
    svg.append("</svg>")
    dxf += ["0", "ENDSEC", "0", "EOF"]
    open(os.path.join(outdir, f"plaat_{si:02d}.svg"), "w", encoding="utf8").write("\n".join(svg))
    open(os.path.join(outdir, f"plaat_{si:02d}.dxf"), "w").write("\n".join(dxf))
    ax.add_patch(plt.Rectangle((0, 0), SW, SH, fill=False, ec="green", lw=0.6))
    ax.set_xlim(-2, SW + 2); ax.set_ylim(-2, SH + 2); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"Plaat {si}/{len(sheets)}  ({SW:.0f} x {SH:.0f} mm, {TLAB} mm)", fontsize=8)
    plt.savefig(os.path.join(outdir, f"plaat_{si:02d}_voorbeeld.png"), dpi=110, bbox_inches="tight"); plt.close(fig)

# onderdelenkaart: alle platen met nummers in één pdf (om de onderdelen te herkennen, ook zonder gravure)
from matplotlib.backends.backend_pdf import PdfPages
with PdfPages(os.path.join(outdir, "onderdelenkaart.pdf")) as pdf:
    for si, sh in enumerate(sheets, 1):
        fig, ax = plt.subplots(figsize=(11.69, 8.27))
        for q in sh["parts"]:
            g = affinity.translate(q["g"], *q["pos"])
            for ring in [g.exterior] + list(g.interiors):
                xs, ys = ring.xy; ax.plot(xs, ys, color="#b00000", lw=0.35)
            for x in q.get("grav", []):
                xs, ys = affinity.translate(x, *q["pos"]).exterior.xy; ax.plot(xs, ys, color="#3060ff", lw=0.25)
            lp = polylabel(g, tolerance=0.2)
            ax.text(lp.x, lp.y, q["code"], color="#0000b0", fontsize=5 if q["w"] * q["h"] > 300 else 3.5, ha="center", va="center")
        ax.add_patch(plt.Rectangle((0, 0), SW, SH, fill=False, ec="green", lw=0.5))
        ax.set_xlim(-2, SW + 2); ax.set_ylim(-2, SH + 2); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(f"Onderdelenkaart – plaat {si}/{len(sheets)} ({TLAB} mm). Schrijf de nummers met potlood op de binnenkant voordat je de delen uit de plaat haalt.", fontsize=8)
        pdf.savefig(fig); plt.close(fig)

summary.sort()
with open(os.path.join(OUT, "onderdelenlijst.csv" if MAIN else f"onderdelenlijst_{ODIR}.csv"), "w", encoding="utf8") as f:
    f.write("nummer;naam;plaat;breedte_mm;hoogte_mm\n")
    for r in summary: f.write(";".join(map(str, r)) + "\n")
used = sum(Polygon(p["outline"][0], p["outline"][1:]).area for p in P) + strip.area
print(f"{len(P)} onderdelen op {len(sheets)} platen van {SW:.0f}x{SH:.0f} mm; benutting {used / (len(sheets) * SW * SH) * 100:.0f}%")
