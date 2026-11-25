import sys, json, math
geo = json.load(open(sys.argv[1])); flags = json.load(open(sys.argv[2])); out = sys.argv[3]
W, PAD = 318.0, 4.0
feats = geo["features"]
def rings(g):
    if g["type"] == "Polygon": return [g["coordinates"]]
    return g["coordinates"]
pts = [p for f in feats for poly in rings(f["geometry"]) for ring in poly for p in ring]
lon0, lon1 = min(p[0] for p in pts), max(p[0] for p in pts); lat0, lat1 = min(p[1] for p in pts), max(p[1] for p in pts)
k = math.cos(math.radians((lat0+lat1)/2))
sx = (W-2*PAD)/((lon1-lon0)*k); H = (lat1-lat0)*sx + 2*PAD
def xy(p): return (PAD + (p[0]-lon0)*k*sx, PAD + (lat1-p[1])*sx)
col = {"high": "#EA580C", "low": "#1D4ED8", "": "#CBD5E1"}
paths, labels = [], []
order = sorted(feats, key=lambda f: 1 if flags.get(f["properties"]["GEOID"],{}).get("flag") else 0)
for f in order:
    z = f["properties"]["GEOID"]; fl = flags.get(z, {}).get("flag", "")
    d = ""; best=None
    for poly in rings(f["geometry"]):
        for ring in poly:
            c = [xy(p) for p in ring]
            d += "M" + " ".join("%.1f,%.1f" % q for q in c) + "Z"
        ext = [xy(p) for p in poly[0]]
        a = 0; cx = 0; cy = 0
        for i in range(len(ext)-1):
            cr = ext[i][0]*ext[i+1][1]-ext[i+1][0]*ext[i][1]; a += cr; cx += (ext[i][0]+ext[i+1][0])*cr; cy += (ext[i][1]+ext[i+1][1])*cr
        if a != 0:
            A = abs(a/2); c0 = (cx/(3*a), cy/(3*a))
            if best is None or A > best[0]: best = (A, c0)
    paths.append('<path d="%s" fill="%s" stroke="#FFFFFF" stroke-width="0.8" stroke-linejoin="round"/>' % (d, col[fl]))
    if fl and best: labels.append((z, fl, best[1], best[0]))
FONT = 'font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif" font-size="11" font-weight="700" fill="#0F172A" stroke="#FFFFFF" stroke-width="3" paint-order="stroke" stroke-linejoin="round"'
txt = ""
for z, fl, c, A in labels:
    if A < 400:
        txt += '<circle cx="%.1f" cy="%.1f" r="8" fill="%s" stroke="#FFFFFF" stroke-width="1.5"/>' % (c[0], c[1], col[fl])
        txt += '<text x="%.1f" y="%.1f" text-anchor="middle" %s>%s</text>' % (c[0], c[1]-12, FONT, z)
    else:
        txt += '<text x="%.1f" y="%.1f" text-anchor="middle" %s>%s</text>' % (c[0], c[1]+4, FONT, z)
svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">%s%s</svg>' % (W, math.ceil(H), W, math.ceil(H), "".join(paths), txt)
open(out, "w").write(svg)
print("H", math.ceil(H), "bytes", len(svg), "labels", [(z, fl, round(c[0]), round(c[1]), round(A)) for z, fl, c, A in labels])
