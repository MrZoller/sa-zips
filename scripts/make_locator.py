"""Draw a zip's locator map, place its names and measure how much of the zip lies inside San Antonio.

    python scripts/fetch_locator_shapes.py data/shapes
    python scripts/make_locator.py data/shapes <zip> [<zip> ...]

The folder holds what scripts/fetch_locator_shapes.py fetched: the Census zip shapes around the city
(zcta_fine.geojson), the Census primary roads (primary.geojson), the city's limits and the other cities
(cosa.geojson, other_cities.geojson), and the day they were fetched (fetched.json). --roads and --bounds name
another folder for those files, and --measured another day.

It writes two files for each zip to sazips/site/data/locators/, and the page builder needs nothing else:

    <zip>.svg    the picture: the zip in black where it is inside San Antonio, hatched where it
                 is not, the zips around it, the primary roads, and an inset of the whole city
    <zip>.json   what the page says and sets over the picture: the share of the zip inside
                 San Antonio, the other cities in it, the land outside any city, and where each
                 name sits and the room it takes, as a percent of the picture's width and height

A name is placed by rule. Where the rule's place reads badly, scripts/locators.toml moves it by
hand, and this script applies the move. Every zip that borders this one must be named: if the
rule finds no room for one, the script stops and asks for a place by hand. It also lists every pair
of names that sit on top of each other, and every name that runs off the picture or over the inset,
so that a map is looked at where it needs it.

A name's room is measured from the faces the site serves, so that what is checked here is what the
page draws. --fonts names the folder of @fontsource-variable packages they are in, the one the page
builder copies them from (default: scripts/render/node_modules/@fontsource-variable).

Needs shapely and numpy, and fonttools, brotli and uharfbuzz to measure the names.
"""
import argparse
import functools
import json
from io import BytesIO
import math
import sys
import tomllib
import warnings
from pathlib import Path

import numpy
import shapely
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
# How the page sets each kind of name (.locator in sazips/site/static/site.css): its face and weight, its size in px on a
# phone, the space the page adds after each letter in em, the px of chip to its left and right together, and how tall
# its line is in px. A name's width is measured from the face itself: letters differ, and reckoning by their number
# put "Alamo Heights" 11px short. A highway's name is set in capitals.
SET_IN = {"focus": ("display", 600, 18, 0, 0, 18), "zip": ("label", 700, 12, 0, 0, 15),
          "city": ("label", 700, 10, 0, 8, 15), "road": ("label", 700, 10, 0.08, 6, 13)}
FACES = {"display": "fraunces/files/fraunces-latin-opsz-normal.woff2", "label": "libre-franklin/files/libre-franklin-latin-wght-normal.woff2"}
FONTS = HERE / "render" / "node_modules" / "@fontsource-variable"    # where the faces are, unless --fonts says otherwise
ZIP_CHIP, NEIGHBOR_CHIP = (10, 4), (6, 0)    # what a chip adds to this zip's name and to a neighbor's, in px: wide, tall
ON_BLACK = 0.97      # this zip's name is set in paper on the black part when this share of it lies there: all but a pixel and a half
ON_HATCHING = 0.10   # a neighbor's name gets a paper chip when this share of it lies across hatching
NAMED_FROM = 5   # a city is named on the map from this percent of the zip. Below it, its part is too small to carry a name
LAT0 = 29.45     # shares and gaps are measured on a flat grid at this latitude, in km
BORDERS = 25     # metres: two zips border when their shapes come this close on the ground. The shapes are drawn to about 20 metres,
                 # and of the pairs near each other, 320 are within 20 metres and the next is 48 metres apart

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


@functools.lru_cache(maxsize=None)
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


@functools.lru_cache(maxsize=None)
def face(folder, name, weight, size):
    """One of the site's faces at one weight, ready to measure with. At a size, as the browser picks the cut for it."""
    try:
        import uharfbuzz
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
    except ImportError:
        raise SystemExit("measuring a name needs fonttools, brotli and uharfbuzz: pip install -r requirements.txt")
    path = Path(folder) / FACES[name]
    if not path.exists():
        raise SystemExit(f"{path} is not there: the names are measured from the faces the site serves. Say where they are with --fonts")
    font = TTFont(path)
    axes = {axis.axisTag for axis in font["fvar"].axes}
    cut = instantiateVariableFont(font, {"wght": weight, **({"opsz": size} if "opsz" in axes else {})})
    cut.flavor = None
    data = BytesIO()
    cut.save(data)
    return uharfbuzz, uharfbuzz.Font(uharfbuzz.Face(data.getvalue())), cut["head"].unitsPerEm


@functools.lru_cache(maxsize=None)
def size_of(kind, text):
    """How wide and tall the page sets a name, in px on a phone, with the chip a city's or a highway's name always has."""
    name, weight, size, spacing, chip, tall = SET_IN[kind]
    hb, font, upm = face(str(FONTS), name, weight, size)
    buf = hb.Buffer()
    buf.add_str(text.upper() if kind == "road" else text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True})
    wide = sum(pos.x_advance for pos in buf.glyph_positions) * size / upm + spacing * size * len(text)
    return (wide + chip, tall)


def name_box(spot, size):
    """The room a name takes in the picture, centered on its spot."""
    wide, tall = size[0] * W / PHONE, size[1] * W / PHONE
    return box(spot[0] - wide / 2, spot[1] - tall / 2, spot[0] + wide / 2, spot[1] + tall / 2)


def room_of(label):
    """What a placed name covers in the picture: its chip where it has one, and its letters where it has none."""
    spot = (label["x"] * W / 100, label["y"] * H / 100)
    wide, tall = size_of(label["kind"], label["text"])
    if label["kind"] == "focus":
        return name_box(spot, (wide + ZIP_CHIP[0], tall + ZIP_CHIP[1]) if label["chip"] else (wide, 13))    # 13: the digits alone
    if label["kind"] == "zip":
        return name_box(spot, (wide + NEIGHBOR_CHIP[0], tall + NEIGHBOR_CHIP[1]) if label["chip"] else (wide, 11))   # 11: the digits and their underline
    return name_box(spot, (wide, tall))


def lies_on(room, ground, least):
    """Whether at least this share of a name's room lies on that ground."""
    return room.intersection(ground).area >= room.area * least


def flat(g):
    """A shape on a flat grid in km, for measuring areas and gaps."""
    return transform(lambda x, y, z=None: (x * math.cos(math.radians(LAT0)) * 111.32, y * 110.57), g)


def shares(zone, city, others):
    """Percent of a zip's area inside San Antonio, in each other city, and outside any city, to two places.

    A part under coverage.LEAST percent of the zip is left out: see sazips/coverage.py. Two places are kept so that a
    page can round a share to a whole percent once, from here, and not round a rounded figure.
    """
    zone, city = flat(zone), flat(city)
    inside = zone.intersection(city).area / zone.area * 100
    in_each = {name: zone.intersection(flat(g)).area / zone.area * 100 for name, g in others.items() if zone.intersects(flat(g))}
    cities = sorted(((name, round(share, 2)) for name, share in in_each.items() if share >= coverage.LEAST), key=lambda row: (-row[1], row[0]))
    outside = max(0.0, 100 - inside - sum(in_each.values()))     # every other city is taken off, the slivers too
    return round(inside, 2), cities, round(outside, 2) if outside >= coverage.LEAST else 0.0


@functools.lru_cache(maxsize=None)
def read_shapes(shapes_dir, roads_dir, bounds_dir):
    """The four files as shapes: every zip, the city's limits, the other cities by name, and the primary roads with their names."""
    zc = {f["properties"]["GEOID"]: polys(shape(f["geometry"])) for f in load(shapes_dir + "/zcta_fine.geojson")}
    cosa = unary_union([polys(shape(f["geometry"])) for f in load(bounds_dir + "/cosa.geojson")])
    ocf = load(bounds_dir + "/other_cities.geojson")
    namekey = [k for k in ocf[0]["properties"] if "name" in k.lower()]
    cities = {}
    for f in ocf:
        n = str(f["properties"].get(namekey[0])) if namekey else "?"
        cities[n] = polys(shape(f["geometry"]))
    prim = [(f["properties"].get("NAME") or "", shape(f["geometry"])) for f in load(roads_dir + "/primary.geojson")]
    return zc, cosa, cities, prim, {z: flat(g) for z, g in zc.items()}


def squeeze(g, size, keep_off, road_room, least=0.0):
    """A place for a name when the middle of its shape will not do. `size` is the name's, in px on a phone.

    Of the spots inside the shape where the name stays clear of what it must keep off, it takes the one where the
    name lies most on its own shape and least across a road, to the nearest hundredth of the name. Between spots
    that are equal in that, it takes the one farthest from the shape's edge, the roads and everything it must keep
    off. With `least`, only spots where that share of the name lies on the shape are considered.
    """
    wide, tall = size[0] * W / PHONE, size[1] * W / PHONE
    x0, y0, x1, y1 = g.bounds
    xs = numpy.arange(max(x0, wide / 2 + 6), min(x1, W - wide / 2 - 6) + 0.01, 4)
    ys = numpy.arange(max(y0, tall / 2 + 6), min(y1, H - tall / 2 - 6) + 0.01, 4)
    if not len(xs) or not len(ys):
        return None
    gx, gy = (grid.ravel() for grid in numpy.meshgrid(xs, ys))
    inside = shapely.contains_xy(g, gx, gy)
    gx, gy = gx[inside], gy[inside]
    if not len(gx):
        return None
    rooms = shapely.box(gx - wide / 2, gy - tall / 2, gx + wide / 2, gy + tall / 2)
    clear = ~shapely.intersects(rooms, keep_off)
    gx, gy, rooms = gx[clear], gy[clear], rooms[clear]
    if not len(gx):
        return None
    on_shape = shapely.area(shapely.intersection(rooms, g)) / (wide * tall)
    enough = on_shape >= least
    gx, gy, rooms, on_shape = gx[enough], gy[enough], rooms[enough], on_shape[enough]
    if not len(gx):
        return None
    spots = shapely.points(gx, gy)
    open_ground = numpy.minimum(numpy.minimum(shapely.distance(spots, g.boundary), shapely.distance(spots, keep_off)),
                                shapely.distance(spots, road_room) if not road_room.is_empty else 60)
    across_roads = shapely.area(shapely.intersection(rooms, road_room)) / (wide * tall)
    score = 10000 * numpy.round(on_shape - 4 * across_roads, 2) + numpy.minimum(open_ground, 60)
    best = int(numpy.argmax(score))
    return float(gx[best]), float(gy[best])


def draw(target, shapes_dir, roads_dir, bounds_dir, cfg, moves):
    """The picture as SVG text, every name with its place, and the zip's shares.

    `moves` holds the names placed by hand, as percents of the picture. They are set down first, and the rule places
    the rest around them.
    """
    zc, cosa, cities, prim, on_the_ground = read_shapes(shapes_dir, roads_dir, bounds_dir)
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

    # Names. Places are worked out against the same roads joined end to end: as drawn they are over a thousand short
    # pieces, and widening that many takes seconds.
    roads = shapely.line_merge(roads)
    inner = box(34, 22, W - 34, H - 22)
    inset = box(ix, iy, ix + iw, iy + iw)
    insetbox = inset.buffer(8, join_style="mitre")
    obst = unary_union([roads.buffer(11), Zp.buffer(8), insetbox])
    road_room = roads.buffer(5)
    labels, taken, missing, known = [], [], [], set()     # taken: the room of each name set down so far

    def place(kind, text, spot):
        label = {"kind": kind, "text": text, "x": round(spot[0] / W * 100, 1), "y": round(spot[1] / H * 100, 1)}
        if kind == "focus":
            # In paper on the black part when the name fits there. In ink on a paper chip when it does not.
            label["chip"] = not lies_on(name_box(spot, size_of("focus", text)), covered, ON_BLACK)
        elif kind == "zip":
            label["chip"] = chipped(text, spot)
        labels.append(label)
        taken.append(room_of(label).buffer(3))

    def chipped(text, spot):
        """Whether a neighbor's name gets a paper chip here: where it would sit across hatching, or has to sit over this zip itself."""
        room = name_box(spot, size_of("zip", text))
        return lies_on(room, hatch_area, ON_HATCHING) or room.intersects(Zp)

    def neighbor_room(text, spot):
        """The room a neighbor's name would take here, with its chip where it would get one."""
        return room_of({"kind": "zip", "text": text, "x": spot[0] / W * 100, "y": spot[1] / H * 100, "chip": chipped(text, spot)})

    def by_hand(text):
        return (moves[text][0] * W / 100, moves[text][1] * H / 100)

    keep_clear = unary_union([Zp.buffer(2), inset.buffer(1), roads.buffer(1.5), frame.exterior.buffer(2)])

    def in_the_way(room):
        """Whether a name set here would touch this zip, the inset, the frame, a road or a name already down."""
        return room.intersects(keep_clear) or any(room.intersects(other) for other in taken)

    # What there is to name: this zip, every zip that borders it, each other city that is a twentieth of it, and the
    # highways that cross the picture clear of the zip and the inset. Bordering is measured on the ground, so that
    # it does not depend on how large a map is drawn: if one zip's map names another, the other's names it back.
    beside = [z for z in zc if z != target and on_the_ground[z].distance(on_the_ground[target]) * 1000 <= BORDERS]
    out_of_sight = [z for z in beside if z not in P or P[z].is_empty]
    if out_of_sight:
        raise SystemExit(f"{target}: {', '.join(out_of_sight)} border it and are outside the picture: frame it wider in scripts/locators.toml")
    inside, in_cities, outside = shares(Z, cosa, {n: g for n, g in cities.items() if g.intersects(Z)})
    towns = {}
    for n, g in cities.items():
        gp = polys(tf(g.intersection(gw))).intersection(Zp)
        if not gp.is_empty and gp.area / Zp.area > NAMED_FROM / 100:
            towns[n] = gp
    byname = {}
    for n, g in prim:
        if n in HIGHWAYS:
            byname.setdefault(HIGHWAYS[n], []).append(g)
    rinner = box(60, 30, W - 60, H - 30)
    highways = {}
    for disp, gs in sorted(byname.items()):
        g = tf(unary_union(gs).intersection(gw)).intersection(rinner).difference(Zp.buffer(26)).difference(insetbox.buffer(22, join_style="mitre"))
        if not g.is_empty:
            highways[disp] = (g, roads.difference(tf(unary_union(gs).intersection(gw)).buffer(3)))
    known = {target, *beside, *towns, *highways}

    # 1. This zip's own name: at the middle of the largest black part when the whole name is on black there and clear
    #    of the roads; failing that, at the best spot on black; and at the middle of the whole zip, on a chip, when no
    #    black part holds it.
    if target in moves:
        place("focus", target, by_hand(target))
    else:
        spot = pole(covered.difference(roads.buffer(8)), 10)
        room = name_box(spot, size_of("focus", target)) if spot else None
        if spot is None or not lies_on(room, covered, 0.995) or room.intersects(roads.buffer(1.5)):
            spot = (squeeze(covered, size_of("focus", target), unary_union([inset.buffer(2), frame.exterior.buffer(4)]), road_room, least=ON_BLACK)
                    or pole(Zp, 0) or (W / 2, H / 2))
        place("focus", target, spot)
    # 2. Every name placed by hand, so that the rule sets the rest around them.
    for text in moves:
        if text != target and text in known:
            place("zip" if text in beside else "city" if text in towns else "road", text, by_hand(text))
    # 3. Each other city, at the middle of its part of the zip, clear of the names already down.
    for n, gp in towns.items():
        if n not in moves:
            size = size_of("city", n)
            spot = pole(gp.difference(roads.buffer(8)), 8)
            if spot and any(name_box(spot, size).intersects(other) for other in taken):
                # Its middle is under a name already down: the best spot left on its part of the zip.
                spot = squeeze(gp, size, unary_union([inset.buffer(2), frame.exterior.buffer(4)] + taken), road_room) or spot
            if spot:
                place("city", n, spot)
            else:
                print(f"  no room on the picture for {n}: the words under the map still name it")
    # 4. Each bordering zip: at the middle of the open part of its shape, where it has one and the name sits clear
    #    there. The ones that sit clear go down first, and the rest take the best spot left, the smallest shape first.
    waiting = []
    for z in beside:
        if z not in moves:
            spot = pole(P[z].intersection(inner).difference(obst), 20)
            if spot and not in_the_way(neighbor_room(z, spot)):
                place("zip", z, spot)
            else:
                waiting.append((z, spot))
    for z, spot in sorted(waiting, key=lambda pair: P[pair[0]].area):    # the smallest shape first: it has the fewest places to go
        plain = size_of("zip", z)
        on_chip = (plain[0] + NEIGHBOR_CHIP[0], plain[1] + NEIGHBOR_CHIP[1])
        keep_off = unary_union([Zp.buffer(3), inset.buffer(2), frame.exterior.buffer(4)] + taken)
        better = squeeze(P[z], plain, keep_off, road_room)
        if better and neighbor_room(z, better).intersects(keep_off):
            # It would get a chip there, and with the chip it is in the way: the best spot that has room for the chip.
            better = squeeze(P[z], on_chip, keep_off, road_room)
        if not better and not spot:
            # A zip this one surrounds, or all but: its name has to sit partly over this zip, on a chip.
            better = squeeze(P[z], on_chip, unary_union([inset.buffer(2), frame.exterior.buffer(4)] + taken), road_room)
        if better or spot:
            place("zip", z, better or spot)
        else:
            missing.append(z)
    # 5. Each highway: on its own line, as far as it can get from the other names, the other roads and the frame.
    #    A highway with no spot where its name sits clear of the other names, the inset and the frame is drawn
    #    without one: it is there to help find the zip, and a name on top of another helps nobody.
    placed = [Point(label["x"] * W / 100, label["y"] * H / 100) for label in labels]
    crowded = []
    for disp, (g, others) in highways.items():
        if disp in moves:
            continue
        parts = [g] if g.geom_type == "LineString" else [q for q in g.geoms if q.geom_type == "LineString"]
        best = None
        for q in parts:
            n_s = int(q.length // 8)
            for i in range(1, n_s):
                pt = q.interpolate(i * 8)
                d = min([pt.distance(o_) for o_ in placed] + [pt.distance(others) * 1.5, pt.distance(rinner.exterior) * 2])
                if best is None or d > best[0]:
                    room = room_of({"kind": "road", "text": disp, "x": pt.x / W * 100, "y": pt.y / H * 100})
                    if frame.buffer(-2).contains(room) and not room.intersects(inset.buffer(1)) and not any(room.intersects(other) for other in taken):
                        best = (d, pt)
        if best:
            place("road", disp, (best[1].x, best[1].y))
            placed.append(best[1])
        else:
            crowded.append(disp)
    unnamed = sorted({n for n, g in prim if n and n not in HIGHWAYS and not tf(g.intersection(gw)).intersection(rinner).is_empty}) + crowded
    ground = {"covered": covered, "hatched": hatch_area, "zip": Zp, "zips": P, "roads": roads, "inset": inset}
    order = {"focus": 0, "zip": 1, "city": 2, "road": 3}
    labels.sort(key=lambda label: (order[label["kind"]], label["text"]))
    return svg, labels, missing, sorted(set(moves) - known), (inside, in_cities, outside), ground, unnamed


def to_look_at(labels, ground) -> list:
    """What a person should look at on this map: names on top of each other, off the picture, over the inset, or astray."""
    found = []
    rooms = [(label, room_of(label)) for label in labels]
    frame = box(0, 0, W, H)
    for i, (a, room_a) in enumerate(rooms):
        for b, room_b in rooms[i + 1:]:
            if room_a.intersects(room_b):
                found.append(f"{a['text']} and {b['text']} sit on top of each other")
        if not frame.contains(room_a):
            found.append(f"{a['text']} runs off the picture")
        if room_a.intersects(ground["inset"]):
            found.append(f"{a['text']} sits over the inset")
        spot = Point(a["x"] * W / 100, a["y"] * H / 100)
        if a["kind"] == "zip":
            if not ground["zips"][a["text"]].buffer(1).contains(spot):
                found.append(f"{a['text']} is not on its own zip")
            if room_a.intersects(ground["zip"]):
                found.append(f"{a['text']} sits over the zip the map is about" + (", on a chip" if a["chip"] else ""))
            if room_a.intersects(ground["roads"].buffer(1.5)):
                found.append(f"{a['text']} sits across a road")
        if a["kind"] == "city" and not ground["zip"].buffer(1).contains(spot):
            found.append(f"{a['text']} is not on the zip")
    return found


def make(zip_code: str, shapes: str, roads: str, bounds: str, measured: str, out: Path, by_hand: dict) -> list | None:
    """Draw one zip's map and write its two files. Returns what to look at, or None when the map could not be written."""
    moves = by_hand.get("move", {})
    svg, labels, missing, unknown, (inside, cities, outside), ground, unnamed = draw(zip_code, shapes, roads, bounds, by_hand.get("frame", {}), moves)
    if unknown:
        print(f"{zip_code}: scripts/locators.toml moves names this map does not have: {', '.join(unknown)}", file=sys.stderr)
        return None
    if missing:
        print(f"{zip_code}: no room found for {', '.join(missing)}, which border{'s' if len(missing) == 1 else ''} it. "
              "Every bordering zip is named: give each a place under move in scripts/locators.toml.", file=sys.stderr)
        return None

    for label in labels:    # the room each name takes, for the page to keep one name's tap clear of the next
        x0, y0, x1, y1 = room_of(label).bounds
        label["w"], label["h"] = round((x1 - x0) / W * 100, 2), round((y1 - y0) / H * 100, 2)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{zip_code}.svg").write_text(svg)
    record = {"zip": zip_code, "measured": measured, "inside": inside, "cities": [list(row) for row in cities], "outside": outside,
              "width": W, "height": H}
    lines = [f' "{key}": {json.dumps(value, ensure_ascii=False)},' for key, value in record.items()]
    lines.append(' "labels": [\n' + ",\n".join("  " + json.dumps(label, ensure_ascii=False) for label in labels) + "\n ]")
    (out / f"{zip_code}.json").write_text("{\n" + "\n".join(lines) + "\n}\n")
    print(f"{zip_code}: {inside}% inside San Antonio; other cities {cities or 'none'}; outside any city {outside}%; picture {len(svg):,} bytes")
    for label in labels:
        print(f"  {label['kind']:<5} {label['text']:<18} {label['x']:>5}%, {label['y']:>5}%"
              + ("  on a chip" if label.get("chip") else "") + ("  placed by hand" if label["text"] in moves else ""))
    if unnamed:
        print("  drawn without a name: " + ", ".join(unnamed))
    look = to_look_at(labels, ground)
    for line in look:
        print("  LOOK: " + line)
    return look


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Draw a zip's locator map and measure how much of the zip lies inside San Antonio.")
    parser.add_argument("shapes", help="the folder scripts/fetch_locator_shapes.py wrote")
    parser.add_argument("zips", nargs="+", metavar="ZIP")
    parser.add_argument("--roads", help="folder with primary.geojson (default: the shapes folder)")
    parser.add_argument("--bounds", help="folder with cosa.geojson and other_cities.geojson (default: the shapes folder)")
    parser.add_argument("--measured", help="the day the shapes were fetched, YYYY-MM-DD (default: the day in the folder's fetched.json)")
    parser.add_argument("--out", default=str(OUT), help="where to write the two files")
    parser.add_argument("--fonts", help="folder of @fontsource-variable packages the names are measured from (default: scripts/render/node_modules/@fontsource-variable)")
    args = parser.parse_args(argv)
    if args.fonts:
        global FONTS
        FONTS = Path(args.fonts)
    measured = args.measured or json.loads((Path(args.shapes) / "fetched.json").read_text())["fetched"]
    by_hand = tomllib.loads(PLACED_BY_HAND.read_text())
    failed, look = [], {}
    for zip_code in args.zips:
        found = make(zip_code, args.shapes, args.roads or args.shapes, args.bounds or args.shapes, measured, Path(args.out), by_hand.get(zip_code, {}))
        if found is None:
            failed.append(zip_code)
        elif found:
            look[zip_code] = found
    if len(args.zips) > 1:
        print(f"\n{len(args.zips) - len(failed)} of {len(args.zips)} maps written; {len(look)} to look at: {', '.join(look) or 'none'}")
    if failed:
        print(f"not written: {', '.join(failed)}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
