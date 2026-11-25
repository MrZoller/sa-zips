import sys, json, math
from shapely.geometry import shape, box, LineString, Point
from shapely.ops import unary_union, transform, linemerge
from shapely.validation import make_valid
import warnings; warnings.simplefilter("ignore")
def polys(g):
    g = make_valid(g)
    if g.geom_type in ("Polygon", "MultiPolygon"): return g
    return unary_union([q for q in getattr(g, "geoms", []) if q.geom_type in ("Polygon", "MultiPolygon")])
D = sys.argv[1]; R = sys.argv[2]; out = sys.argv[3]; target = sys.argv[4]
cfg = json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}
W, H = 700, 400
PAPER, INK, SOFT, FILL, BAR = "#F3F0E8", "#15130F", "#4A463D", "#E7E1D3", "#857F71"
def load(p): return json.load(open(p))["features"]
zc = {f["properties"]["GEOID"]: polys(shape(f["geometry"])) for f in load(D + "/zcta_fine.geojson")}
B = cfg.get("bounds", D)
cosa = unary_union([polys(shape(f["geometry"])) for f in load(B + "/cosa.geojson")])
ocf = load(B + "/other_cities.geojson")
namekey = [k for k in ocf[0]["properties"] if "name" in k.lower()]
cities = {}
for f in ocf:
    n = str(f["properties"].get(namekey[0])) if namekey else "?"
    cities[n] = polys(shape(f["geometry"]))
Z = zc[target]
minx, miny, maxx, maxy = Z.bounds
cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
k = math.cos(math.radians(cy))
s = min(W * cfg.get("fw", 0.40) / ((maxx - minx) * k), H * cfg.get("fh", 0.74) / (maxy - miny))
ox, oy = cfg.get("ox", 0), cfg.get("oy", 0)
def tf(g): return transform(lambda x, y, z=None: ((x - cx) * k * s + W / 2 + ox, (cy - y) * s + H / 2 + oy), g)
frame = box(0, 0, W, H)
# geographic window a bit larger than the frame, to pre-clip heavy shapes
gw = box(cx - (W / 2 + abs(ox) + 40) / (k * s), cy - (H / 2 + abs(oy) + 40) / s, cx + (W / 2 + abs(ox) + 40) / (k * s), cy + (H / 2 + abs(oy) + 40) / s)
def path(g, close=True, tol=0.7):
    g = g.simplify(tol)
    d = ""
    geoms = [g] if g.geom_type in ("Polygon", "LineString") else list(getattr(g, "geoms", []))
    for q in geoms:
        if q.is_empty: continue
        if q.geom_type == "Polygon":
            for ring in [q.exterior] + list(q.interiors):
                d += "M" + " ".join("%.1f,%.1f" % c for c in ring.coords) + "Z"
        elif q.geom_type == "LineString":
            d += "M" + " ".join("%.1f,%.1f" % c for c in q.coords)
        else:
            d += path(q, close, tol)
    return d
P = {z: tf(g.intersection(gw)).intersection(frame) for z, g in zc.items() if g.intersects(gw)}
Zp = P[target]
cosa_p = polys(tf(cosa.intersection(gw)))
covered = polys(Zp.intersection(cosa_p))
uncovered = polys(Zp.difference(cosa_p))
othercity = polys(unary_union([tf(g.intersection(gw)) for g in cities.values() if g.intersects(gw)]).intersection(frame))
hatch_area = polys(frame.difference(cosa_p))
hl = [LineString([(c, 0), (c + H, H)]) for c in range(-H, W + H, 9)]
hatch = unary_union(hl).intersection(hatch_area)
# roads
prim = [(f["properties"].get("NAME") or "", shape(f["geometry"])) for f in load(R + "/primary.geojson")]
roads = tf(unary_union([g for n, g in prim]).intersection(gw)).intersection(frame)
r_cov = roads.intersection(covered); r_rest = roads.difference(covered)
o = []
o.append('<rect x="0" y="0" width="%d" height="%d" fill="%s"/>' % (W, H, PAPER))
for z, g in P.items():
    if z == target or g.is_empty: continue
    o.append('<path d="%s" fill="%s" stroke="%s" stroke-width="1.2" stroke-linejoin="round"/>' % (path(g), FILL, INK))
o.append('<path d="%s" fill="%s" stroke="none"/>' % (path(uncovered), PAPER))
o.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.1"/>' % (path(hatch.difference(Zp), tol=0.1), BAR))
o.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.4"/>' % (path(hatch.intersection(Zp), tol=0.1), INK))
o.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.9" stroke-linejoin="round"/>' % (path(othercity.difference(Zp)), INK))
o.append('<path d="%s" fill="none" stroke="%s" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>' % (path(r_rest), PAPER))
o.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>' % (path(r_rest), SOFT))
o.append('<path d="%s" fill="%s" stroke="none"/>' % (path(covered), INK))
o.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="butt" stroke-linejoin="round"/>' % (path(r_cov), PAPER))
o.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>' % (path(Zp), INK))
# inset: whole city
iw = cfg.get("iw", 118); ix, iy = cfg.get("ix", W - iw - 10), cfg.get("iy", H - iw - 10)
cs = polys(cosa.simplify(0.004))
bx0, by0, bx1, by1 = cs.bounds; pad = 9
si = min((iw - 2 * pad) / ((bx1 - bx0) * k), (iw - 2 * pad) / (by1 - by0))
def ti(g): return transform(lambda x, y, z=None: (ix + iw / 2 + (x - (bx0 + bx1) / 2) * k * si, iy + iw / 2 + ((by0 + by1) / 2 - y) * si), g)
o.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" fill="%s" stroke="%s" stroke-width="1.6"/>' % (ix, iy, iw, iw, PAPER, INK))
o.append('<path d="%s" fill="%s" stroke="%s" stroke-width="0.8" stroke-linejoin="round"/>' % (path(ti(cs), tol=0.3), FILL, INK))
zi = ti(Z)
o.append('<path d="%s" fill="%s" stroke="%s" stroke-width="1"/>' % (path(zi, tol=0.2), INK, INK))
o.append('<rect x="0.8" y="0.8" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="1.6"/>' % (W - 1.6, H - 1.6, INK))
svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">%s</svg>' % (W, H, W, H, "".join(o))
open(out + "/locator-%s.svg" % target, "w").write(svg)
# labels
from shapely.ops import polylabel
inner = box(34, 22, W - 34, H - 22)
insetbox = box(ix - 8, iy - 8, ix + iw + 8, iy + iw + 8)
obst = unary_union([roads.buffer(11), Zp.buffer(8), insetbox])
def pole(g, minr):
    if g.is_empty: return None
    gs = [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]
    best = None
    for q in gs:
        if q.area < 200: continue
        pt = polylabel(q, tolerance=1.5); r = q.exterior.distance(pt)
        if best is None or r > best[0]: best = (r, (pt.x, pt.y))
    return best[1] if best and best[0] >= minr else None
labels = []
labels.append(("focus", target, pole(covered.difference(roads.buffer(8)), 10)))
for z, g in P.items():
    if z == target or g.is_empty: continue
    if g.distance(Zp) < 2:
        pt = pole(g.intersection(inner).difference(obst), 20)
        if pt: labels.append(("zip", z, pt))
for n, g in cities.items():
    gp = polys(tf(g.intersection(gw))).intersection(Zp)
    if not gp.is_empty and gp.area / Zp.area > 0.05: labels.append(("city", n, pole(gp.difference(roads.buffer(8)), 8)))
want = {"I- 10": "I-10", "I- 410": "Loop 410", "US Hwy 281": "US 281", "McAllister Fwy": "US 281", "I- 35": "I-35", "I- 35 N": "I-35", "State Loop 1604": "Loop 1604", "C W Anderson Loop": "Loop 1604"}
byname = {}
for n, g in prim:
    if n in want: byname.setdefault(want[n], []).append(g)
placed = [Point(p) for _, _, p in labels if p]
rinner = box(60, 30, W - 60, H - 30)
for disp, gs in sorted(byname.items()):
    g = tf(unary_union(gs).intersection(gw)).intersection(rinner).difference(Zp.buffer(26)).difference(insetbox.buffer(30))
    others = roads.difference(tf(unary_union(gs).intersection(gw)).buffer(3))
    if g.is_empty: continue
    parts = [g] if g.geom_type == "LineString" else [q for q in g.geoms if q.geom_type == "LineString"]
    best = None
    for q in parts:
        n_s = int(q.length // 8)
        for i in range(1, n_s):
            pt = q.interpolate(i * 8)
            d = min([pt.distance(o) for o in placed] + [pt.distance(others) * 1.5, pt.distance(rinner.exterior) * 2])
            if best is None or d > best[0]: best = (d, pt)
    if best: labels.append(("road", disp, (best[1].x, best[1].y))); placed.append(best[1])
json.dump({"W": W, "H": H, "labels": [(k_, t_, None if not p_ else [round(p_[0] / W * 100, 1), round(p_[1] / H * 100, 1)]) for k_, t_, p_ in labels], "cov_pct": round(covered.area / Zp.area * 100, 1)}, open(out + "/locator-%s-labels.json" % target, "w"))
# preview with labels
t = []
for kind, txt, p in labels:
    if not p: continue
    x, y = p
    if kind == "focus": t.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Georgia, serif" font-weight="700" font-size="30" fill="%s">%s</text>' % (x, y + 10, PAPER, txt))
    elif kind == "zip": t.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="21" fill="%s" text-decoration="underline">%s</text>' % (x, y + 7, INK, txt))
    elif kind == "city": t.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="18" fill="%s" stroke="%s" stroke-width="5" paint-order="stroke">%s</text>' % (x, y + 6, INK, PAPER, txt))
    else: t.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="17" fill="%s" stroke="%s" stroke-width="5" paint-order="stroke">%s</text>' % (x, y + 6, SOFT, PAPER, txt.upper()))
open(out + "/locator-%s-preview.svg" % target, "w").write(svg.replace("</svg>", "".join(t) + "</svg>"))
print("svg bytes", len(svg), "covered %", round(covered.area / Zp.area * 100, 1))
for l in labels: print(l[0], l[1], None if not l[2] else "%.1f%%, %.1f%%" % (l[2][0] / W * 100, l[2][1] / H * 100))
