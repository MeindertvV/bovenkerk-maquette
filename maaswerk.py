"""Maaswerk (gotische tracering) als inzetstukjes voor de ramen.

Elk inzetstuk heeft precies de vorm van de raamopening en wordt uit dun materiaal
(standaard 1 mm) gesneden. Het patroon is hiërarchisch, zoals bij echte gotische ramen:
  - het raam wordt door een middenstijl verdeeld in twee lancetten (spitsboogjes);
  - in de kop daarboven komt een rond venster (oculus) met een vierpas;
  - de overgebleven zwikken worden kleine vensters (visblazen);
  - bij brede ramen herhaalt dit zich binnen elke lancet (diepte 2).
Alle stijlen zijn minstens BAR mm breed.
"""
import math
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union, polylabel
from shapely import affinity

BAR = 0.8        # breedte van de stenen stijlen in mm (maquette)
MIN_OPEN = 0.9   # kleinste opening die nog gesneden wordt (mm breed)

def pointed_arch(cx, y0, width, height, seg=16):
    """spitsboog (gelijkzijdig) met onderkant-midden op (cx, y0)"""
    hw = width / 2; hr = height - width * 0.866
    if hr < 0: hr = 0
    pts = [(cx - hw, y0), (cx + hw, y0), (cx + hw, y0 + hr)]
    for k in range(1, seg + 1):
        th = math.radians(60 * k / seg); pts.append((cx - hw + width * math.cos(th), y0 + hr + width * math.sin(th)))
    for k in range(1, seg + 1):
        th = math.radians(120 + 60 * k / seg); pts.append((cx + hw + width * math.cos(th), y0 + hr + width * math.sin(th)))
    return Polygon(pts).buffer(0)

def quatrefoil(c, r):
    """vierpas: vier overlappende cirkels binnen een cirkel met straal r"""
    rf = r * 0.46; d = r - rf
    lobes = [Point(c.x + dx * d, c.y + dy * d).buffer(rf, 24) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return unary_union(lobes + [c.buffer(d, 24)])   # midden open, anders blijft er een los eilandje over

def openings(cx, y0, width, height, depth):
    """open stukken (lichtdoorlaat) binnen een spitsboog van width x height"""
    outer = pointed_arch(cx, y0, width, height)
    inner = outer.buffer(-BAR, join_style=2)
    lw = (width - 3 * BAR) / 2
    if depth == 0 or lw < 2.2:
        return [inner] if not inner.is_empty else []
    hr = height - width * 0.866
    # twee lancetten, zelfde aanzet als het hoofdraam
    lwo = lw + 2 * BAR                       # lancet inclusief de stijlen eromheen
    lh = hr + lwo * 0.866                    # lancetten springen aan op dezelfde hoogte als het raam
    res = []
    lanc_outer = []
    for sgn in (-1, 1):
        lcx = cx + sgn * (lw / 2 + BAR / 2)
        lanc_outer.append(pointed_arch(lcx, y0, lwo, lh))
        res += openings(lcx, y0, lwo, lh, depth - 1)
    # kop: ruimte tussen boog en lancetten (met een stijl ertussen)
    head = inner.difference(unary_union(lanc_outer))
    head = head.buffer(0)
    if head.is_empty: return res
    big = max(getattr(head, "geoms", [head]), key=lambda g: g.area)
    c = polylabel(big, tolerance=0.02); r = big.exterior.distance(c)
    if r > 0.7:
        circ = c.buffer(r, 32)
        if r > 1.5:
            res.append(quatrefoil(c, r))
        else:
            res.append(circ)
        # zwikken (visblazen) naast de oculus
        rest = head.difference(circ.buffer(BAR, 24))
        for g in getattr(rest, "geoms", [rest]):
            g2 = g.buffer(-MIN_OPEN / 2).buffer(MIN_OPEN / 2)
            if g2.area > 0.5: res.append(g2)
    return res

def tracery(win_poly, cx, y0, width, height):
    """inzetstuk: raamvorm min openingen"""
    depth = 2 if width >= 15 else 1
    ops = openings(cx, y0, width, height, depth)
    return win_poly.difference(unary_union(ops)).buffer(0)
