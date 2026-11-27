"""Draw a zip's locator map, place its labels and measure how much of the zip lies inside San Antonio.

    python scripts/make_locator.py <shapes dir> <roads dir> <zip> --measured YYYY-MM-DD [--bounds <dir>] [--out <dir>]

<shapes dir> holds zcta_fine.geojson, the Census zip shapes around the zip (fetch_bounds.py or
fetch_small.py). <roads dir> holds primary.geojson, the Census primary roads (fetch_roads.py).
--bounds names the folder with the city's limits and the other cities (cosa.geojson and
other_cities.geojson, from fetch_bounds.py) when the shapes folder does not hold them.
--measured is the day those files were fetched.

It writes two files to sazips/site/data/locators/, and the page builder needs nothing else:

    <zip>.svg    the picture: the zip in black where it is inside San Antonio, hatched where it
                 is not, the zips around it, the primary roads, and an inset of the whole city
    <zip>.json   what the page says and sets over the picture: the share of the zip inside
                 San Antonio, the other cities in it, the land outside any city, and where each
                 name sits, as a percent of the picture's width and height

A name is placed by rule. Where the rule's place reads badly, scripts/locators.toml moves it by
hand, and this script applies the move. Every zip that borders this one must be named: if the
rule finds no room for one, the script stops and asks for a place by hand.

Needs shapely.
"""
import argparse
import json
import math
import sys
import tomllib
import warnings
from pathlib import Path

from shapely.geometry import LineString, Point, box, shape
from shapely.ops import polylabel, transform, unary_union
from shapely.validation import make_valid

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sazips import coverage  # noqa: E402

warnings.simplefilter("ignore")

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "sazips" / "site" / "data" / "locators"
PLACED_BY_HAND = HERE / "locators.toml"

W, H = 700, 400
PAPER, INK, SOFT, FILL, BAR = "#F3F0E8", "#15130F", "#4A463D", "#E7E1D3", "#857F71"
PHONE = 350      # the picture's width on a phone, in px: a name's size in the picture is worked out from it
ZIP_NAME = (52, 18)     # this zip's name on a phone, in px: five digits in the display face at 18px
NEIGHBOR_NAME = (36, 15)    # a neighbor's name: five digits in the label face at 12px
ON_BLACK = 0.95      # this zip's name is set in paper on the black part when this share of it lies there
ON_HATCHING = 0.10   # a neighbor's name gets a paper chip when this share of it lies across hatching
NAMED_FROM = 5   # a city is named on the map from this percent of the zip. Below it, its part is too small to carry a name
LAT0 = 29.45     # shares are measured on a flat grid at this latitude, in km

# The highways a name is set on: the Census's name for each, and the name people use. Every primary road is drawn, and
# the rest carry no name: a locator map says where the zip is, and on a phone it has room for the roads people steer by.
# I-37, US 90 and Highway 151 cross neither picture drawn so far.
HIGHWAYS = {"I- 10": "I-10", "I- 35": "I-35", "I- 35 N": "I-35", "I- 37": "I-37", "I- 410": "Loop 410",
            "State Loop 1604": "Loop 1604", "C W Anderson Loop": "Loop 1604", "US Hwy 281": "US 281", "McAllister Fwy": "US 281",
            "US Hwy 90": "US 90", "W US Hwy 90": "US 90", "State Hwy 151": "Highway 151"}


def polys(g):
    g = make_valid(g)
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    return unary_union([q for q in getattr(g, "geoms", []) if q.geom_type in ("Polygon", "MultiPolygon")])


def load(path):
    return json.load(open(path))["features"]


def path(g, close=True, tol=0.7):
    g = g.simplify(tol)
    d = ""
    geoms = [g] if g.geom_type in ("Polygon", "LineString") else list(getattr(g, "geoms", []))
    for q in geoms:
        if q.is_empty:
            continue
        if q.geom_type == "Polygon":
            for ring in [q.exterior] + list(q.interiors):
                d += "M" + " ".join("%.1f,%.1f" % c for c in ring.coords) + "Z"
        elif q.geom_type == "LineString":
            d += "M" + " ".join("%.1f,%.1f" % c for c in q.coords)
        else:
            d += path(q, close, tol)
    return d


def pole(g, minr):
    """The point of a shape farthest from its edge, if it is at least `minr` from it."""
    if g.is_empty:
        return None
    gs = [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]
    best = None
    for q in gs:
        if q.area < 200:
            continue
        pt = polylabel(q, tolerance=1.5)
        r = q.exterior.distance(pt)
        if best is None or r > best[0]:
            best = (r, (pt.x, pt.y))
    return best[1] if best and best[0] >= minr else None


def name_box(spot, size):
    """The room a name takes in the picture, centered on its spot."""
    wide, tall = size[0] * W / PHONE, size[1] * W / PHONE
    return box(spot[0] - wide / 2, spot[1] - tall / 2, spot[0] + wide / 2, spot[1] + tall / 2)


def lies_on(room, ground, least):
    """Whether at least this share of a name's room lies on that ground."""
    return room.intersection(ground).area >= room.area * least


def shares(zone, city, others):
    """Percent of a zip's area inside San Antonio, in each other city, and outside any city.

    A part under coverage.LEAST percent of the zip is left out: see sazips/coverage.py.
    """
    flat = lambda g: transform(lambda x, y, z=None: (x * math.cos(math.radians(LAT0)) * 111.32, y * 110.57), g)
    zone, city = flat(zone), flat(city)
    inside = zone.intersection(city).area / zone.area * 100
    cities = []
    for name, g in others.items():
        if zone.intersects(flat(g)):
            share = zone.intersection(flat(g)).area / zone.area * 100
            if share >= coverage.LEAST:
                cities.append((name, round(share, 1)))
    cities.sort(key=lambda row: (-row[1], row[0]))
    outside = max(0.0, 100 - inside - sum(share for _, share in cities))
    return round(inside, 1), cities, round(outside, 1) if outside >= coverage.LEAST else 0.0


def draw(target, shapes_dir, roads_dir, bounds_dir, cfg):
    """The picture as SVG text, the names with the places the rule gives them, and the zip's shares."""
    zc = {f["properties"]["GEOID"]: polys(shape(f["geometry"])) for f in load(shapes_dir + "/zcta_fine.geojson")}
    cosa = unary_union([polys(shape(f["geometry"])) for f in load(bounds_dir + "/cosa.geojson")])
    ocf = load(bounds_dir + "/other_cities.geojson")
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

    def tf(g):
        return transform(lambda x, y, z=None: ((x - cx) * k * s + W / 2 + ox, (cy - y) * s + H / 2 + oy), g)

    frame = box(0, 0, W, H)
    # A window on the ground a little larger than the frame, to cut heavy shapes down first.
    gw = box(cx - (W / 2 + abs(ox) + 40) / (k * s), cy - (H / 2 + abs(oy) + 40) / s, cx + (W / 2 + abs(ox) + 40) / (k * s), cy + (H / 2 + abs(oy) + 40) / s)
    P = {z: tf(g.intersection(gw)).intersection(frame) for z, g in zc.items() if g.intersects(gw)}
    Zp = P[target]
    cosa_p = polys(tf(cosa.intersection(gw)))
    covered = polys(Zp.intersection(cosa_p))
    uncovered = polys(Zp.difference(cosa_p))
    othercity = polys(unary_union([tf(g.intersection(gw)) for g in cities.values() if g.intersects(gw)]).intersection(frame))
    hatch_area = polys(frame.difference(cosa_p))
    hl = [LineString([(c, 0), (c + H, H)]) for c in range(-H, W + H, 9)]
    hatch = unary_union(hl).intersection(hatch_area)
    prim = [(f["properties"].get("NAME") or "", shape(f["geometry"])) for f in load(roads_dir + "/primary.geojson")]
    roads = tf(unary_union([g for n, g in prim]).intersection(gw)).intersection(frame)
    r_cov = roads.intersection(covered)
    r_rest = roads.difference(covered)
    o = []
    o.append('<rect x="0" y="0" width="%d" height="%d" fill="%s"/>' % (W, H, PAPER))
    for z, g in P.items():
        if z == target or g.is_empty:
            continue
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
    # The inset: the whole city, with the zip in black.
    iw = cfg.get("iw", 118)
    ix, iy = cfg.get("ix", W - iw - 10), cfg.get("iy", H - iw - 10)
    cs = polys(cosa.simplify(0.004))
    bx0, by0, bx1, by1 = cs.bounds
    pad = 9
    si = min((iw - 2 * pad) / ((bx1 - bx0) * k), (iw - 2 * pad) / (by1 - by0))

    def ti(g):
        return transform(lambda x, y, z=None: (ix + iw / 2 + (x - (bx0 + bx1) / 2) * k * si, iy + iw / 2 + ((by0 + by1) / 2 - y) * si), g)

    o.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" fill="%s" stroke="%s" stroke-width="1.6"/>' % (ix, iy, iw, iw, PAPER, INK))
    o.append('<path d="%s" fill="%s" stroke="%s" stroke-width="0.8" stroke-linejoin="round"/>' % (path(ti(cs), tol=0.3), FILL, INK))
    zi = ti(Z)
    o.append('<path d="%s" fill="%s" stroke="%s" stroke-width="1"/>' % (path(zi, tol=0.2), INK, INK))
    o.append('<rect x="0.8" y="0.8" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="1.6"/>' % (W - 1.6, H - 1.6, INK))
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">%s</svg>' % (W, H, W, H, "".join(o))

    # Names. Each is (kind, text, spot or None).
    inner = box(34, 22, W - 34, H - 22)
    insetbox = box(ix - 8, iy - 8, ix + iw + 8, iy + iw + 8)
    obst = unary_union([roads.buffer(11), Zp.buffer(8), insetbox])
    names = [("focus", target, pole(covered.difference(roads.buffer(8)), 10))]
    for z, g in P.items():
        if z == target or g.is_empty:
            continue
        if g.distance(Zp) < 2:
            names.append(("zip", z, pole(g.intersection(inner).difference(obst), 20)))
    inside, in_cities, outside = shares(Z, cosa, {n: g for n, g in cities.items() if g.intersects(Z)})
    for n, g in cities.items():
        gp = polys(tf(g.intersection(gw))).intersection(Zp)
        if not gp.is_empty and gp.area / Zp.area > NAMED_FROM / 100:
            names.append(("city", n, pole(gp.difference(roads.buffer(8)), 8)))
    byname = {}
    for n, g in prim:
        if n in HIGHWAYS:
            byname.setdefault(HIGHWAYS[n], []).append(g)
    placed = [Point(p) for _, _, p in names if p]
    rinner = box(60, 30, W - 60, H - 30)
    for disp, gs in sorted(byname.items()):
        g = tf(unary_union(gs).intersection(gw)).intersection(rinner).difference(Zp.buffer(26)).difference(insetbox.buffer(30))
        others = roads.difference(tf(unary_union(gs).intersection(gw)).buffer(3))
        if g.is_empty:
            continue
        parts = [g] if g.geom_type == "LineString" else [q for q in g.geoms if q.geom_type == "LineString"]
        best = None
        for q in parts:
            n_s = int(q.length // 8)
            for i in range(1, n_s):
                pt = q.interpolate(i * 8)
                d = min([pt.distance(o_) for o_ in placed] + [pt.distance(others) * 1.5, pt.distance(rinner.exterior) * 2])
                if best is None or d > best[0]:
                    best = (d, pt)
        if best:
            names.append(("road", disp, (best[1].x, best[1].y)))
            placed.append(best[1])
    unnamed = sorted({n for n, g in prim if n and n not in HIGHWAYS and not tf(g.intersection(gw)).intersection(rinner).is_empty})
    ground = {"covered": covered, "hatched": hatch_area, "zip": Zp}
    return svg, names, (inside, in_cities, outside), ground, unnamed


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Draw a zip's locator map and measure how much of the zip lies inside San Antonio.")
    parser.add_argument("shapes", help="folder with zcta_fine.geojson")
    parser.add_argument("roads", help="folder with primary.geojson")
    parser.add_argument("zip")
    parser.add_argument("--measured", required=True, help="the day the shapes were fetched, YYYY-MM-DD")
    parser.add_argument("--bounds", help="folder with cosa.geojson and other_cities.geojson (default: the shapes folder)")
    parser.add_argument("--out", default=str(OUT), help="where to write the two files")
    args = parser.parse_args(argv)
    by_hand = tomllib.loads(PLACED_BY_HAND.read_text()).get(args.zip, {})
    moves = by_hand.get("move", {})
    svg, names, (inside, cities, outside), ground, unnamed = draw(args.zip, args.shapes, args.roads, args.bounds or args.shapes, by_hand.get("frame", {}))

    labels, missing = [], []
    for kind, text, spot in names:
        if text in moves:
            spot = (moves[text][0] * W / 100, moves[text][1] * H / 100)
        elif kind == "focus" and (spot is None or not lies_on(name_box(spot, ZIP_NAME), ground["covered"], ON_BLACK)):
            # No black part is large enough to hold the name, so it goes at the middle of the whole zip.
            spot = pole(ground["zip"], 0) or (W / 2, H / 2)
        if spot is None:
            if kind == "zip":
                missing.append(text)
            else:
                print(f"  no room on the picture for {text}: the words under the map still name it")
            continue
        label = {"kind": kind, "text": text, "x": round(spot[0] / W * 100, 1), "y": round(spot[1] / H * 100, 1)}
        if kind == "focus":
            # In paper on the black part when the name fits there. In ink on a paper chip when it does not.
            label["chip"] = not lies_on(name_box(spot, ZIP_NAME), ground["covered"], ON_BLACK)
        elif kind == "zip":
            # On a paper chip where the name would sit across hatching.
            label["chip"] = lies_on(name_box(spot, NEIGHBOR_NAME), ground["hatched"], ON_HATCHING)
        labels.append(label)
    unknown = sorted(set(moves) - {text for _, text, _ in names})
    if unknown:
        print(f"scripts/locators.toml moves names this map does not have: {', '.join(unknown)}", file=sys.stderr)
        return 1
    if missing:
        print(f"no room found for {', '.join(missing)}, which border{'s' if len(missing) == 1 else ''} {args.zip}. "
              "Every bordering zip is named: give each a place under move in scripts/locators.toml.", file=sys.stderr)
        return 1

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.zip}.svg").write_text(svg)
    record = {"zip": args.zip, "measured": args.measured, "inside": inside, "cities": [list(row) for row in cities], "outside": outside,
              "width": W, "height": H}
    lines = [f' "{key}": {json.dumps(value, ensure_ascii=False)},' for key, value in record.items()]
    lines.append(' "labels": [\n' + ",\n".join("  " + json.dumps(label, ensure_ascii=False) for label in labels) + "\n ]")
    (out / f"{args.zip}.json").write_text("{\n" + "\n".join(lines) + "\n}\n")
    print(f"{args.zip}: {inside}% inside San Antonio; other cities {cities or 'none'}; outside any city {outside}%; picture {len(svg):,} bytes")
    for label in labels:
        print(f"  {label['kind']:<5} {label['text']:<18} {label['x']:>5}%, {label['y']:>5}%"
              + ("  on a chip" if label.get("chip") else "") + ("  placed by hand" if label["text"] in moves else ""))
    if unnamed:
        print("  drawn without a name: " + ", ".join(unnamed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
