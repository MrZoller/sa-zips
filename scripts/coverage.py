import sys, json, math
from shapely.geometry import shape
from shapely.ops import transform, unary_union
from shapely.validation import make_valid
d = sys.argv[1]
LAT0 = 29.45; kx = math.cos(math.radians(LAT0)) * 111.32; ky = 110.57
proj = lambda x, y, z=None: (x * kx, y * ky)
def load(path):
    out = []
    for f in json.load(open(path))["features"]:
        g = make_valid(shape(f["geometry"])); out.append((f["properties"], transform(proj, g)))
    return out
cosa = unary_union([g for _, g in load(d + "/cosa.geojson")])
others = load(d + "/other_cities.geojson")
zips = load(d + "/zcta_fine.geojson")
print("COSA area sq mi", round(cosa.area / 2.59, 1), "| other cities:", sorted(p["Name"] for p, _ in others))
rows = []
for p, g in zips:
    a = g.area; in_sa = g.intersection(cosa).area / a
    oc = []
    for op, og in others:
        if g.intersects(og):
            s = g.intersection(og).area / a
            if s >= 0.005: oc.append((op["Name"], round(s * 100, 1)))
    oc.sort(key=lambda t: -t[1]); oshare = sum(s for _, s in oc)
    rows.append({"zip": p["GEOID"], "pop2020": p.get("POP100"), "sq_mi": round(a / 2.59, 1), "sa_pct": round(in_sa * 100, 1), "other_cities": oc, "other_pct": round(oshare, 1), "neither_pct": round(max(0, 100 - in_sa * 100 - oshare), 1)})
rows.sort(key=lambda r: r["sa_pct"])
json.dump(rows, open(sys.argv[2], "w"))
for r in rows:
    print(r["zip"], "SA %5.1f | other %5.1f | neither %5.1f | pop %s |" % (r["sa_pct"], r["other_pct"], r["neither_pct"], r["pop2020"]), r["other_cities"])
print("\nzips >=99% SA:", sum(1 for r in rows if r["sa_pct"] >= 99), "| 95-99:", sum(1 for r in rows if 95 <= r["sa_pct"] < 99), "| <95:", sum(1 for r in rows if r["sa_pct"] < 95))
