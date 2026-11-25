import json as _j, sys as _s
DOTS = set(_j.load(open(_s.argv[4]))['dots'])
import sys, json, math
geo = json.load(open(sys.argv[1])); flags = json.load(open(sys.argv[2])); outdir = sys.argv[3]
W, PAD = 318.0, 5.0
feats = geo["features"]
def rings(g): return [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
pts = [p for f in feats for poly in rings(f["geometry"]) for ring in poly for p in ring]
lon0, lon1 = min(p[0] for p in pts), max(p[0] for p in pts); lat0, lat1 = min(p[1] for p in pts), max(p[1] for p in pts)
k = math.cos(math.radians((lat0+lat1)/2)); sx = (W-2*PAD)/((lon1-lon0)*k); H = math.ceil((lat1-lat0)*sx + 2*PAD)
def xy(p): return (PAD + (p[0]-lon0)*k*sx, PAD + (lat1-p[1])*sx)
shapes = []
for f in sorted(feats, key=lambda f: 1 if flags.get(f["properties"]["GEOID"],{}).get("flag") else 0):
    z = f["properties"]["GEOID"]; fl = flags.get(z, {}).get("flag", ""); d = ""; best = None
    for poly in rings(f["geometry"]):
        for ring in poly: d += "M" + " ".join("%.1f,%.1f" % xy(p) for p in ring) + "Z"
        ext = [xy(p) for p in poly[0]]; a = cx = cy = 0
        for i in range(len(ext)-1):
            cr = ext[i][0]*ext[i+1][1]-ext[i+1][0]*ext[i][1]; a += cr; cx += (ext[i][0]+ext[i+1][0])*cr; cy += (ext[i][1]+ext[i+1][1])*cr
        if a and (best is None or abs(a/2) > best[0]): best = (abs(a/2), (cx/(3*a), cy/(3*a)))
    shapes.append((z, fl, d, best))
styles = {
 "almanac": dict(fill="#E7E1D3", stroke="#15130F", sw=0.45, dash="", high="#C8321A", low="#1E3A5F", halo="#F3F0E8", ink="#15130F", font="Georgia, 'Times New Roman', serif", fs=11.5, marker="circle"),
 "signal":  dict(fill="#FFFFFF", stroke="#0A0A0A", sw=1.1, dash="", high="#FF4F00", low="#0B4DDB", halo="#FFFFFF", ink="#0A0A0A", font="'Arial Narrow', 'Helvetica Neue', Arial, sans-serif", fs=12.5, marker="square"),
 "ledger":  dict(fill="#FFFFFF", stroke="#1A1A1A", sw=0.6, dash="1.5 2", high="#C1121F", low="#1D3557", halo="#FFFFFF", ink="#1A1A1A", font="ui-monospace, 'SF Mono', Menlo, Consolas, monospace", fs=10.5, marker="circle"),
}
for name, s in styles.items():
    out = []
    for z, fl, d, best in shapes:
        fill = s[fl] if fl else s["fill"]
        dash = ' stroke-dasharray="%s"' % s["dash"] if (s["dash"] and not fl) else ""
        out.append('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"%s/>' % (d, fill, s["stroke"], s["sw"], dash))
    for z, fl, d, best in shapes:
        if not fl: continue
        A, c = best; font = 'font-family="%s" font-size="%s" font-weight="700" fill="%s" stroke="%s" stroke-width="3" paint-order="stroke" stroke-linejoin="round"' % (s["font"], s["fs"], s["ink"], s["halo"])
        if A < 400:
            if s["marker"] == "square": out.append('<rect x="%.1f" y="%.1f" width="14" height="14" fill="%s" stroke="%s" stroke-width="1.5"/>' % (c[0]-7, c[1]-7, s[fl], s["stroke"]))
            else: out.append('<circle cx="%.1f" cy="%.1f" r="7.5" fill="%s" stroke="%s" stroke-width="1.5"/>' % (c[0], c[1], s[fl], s["halo"]))
            out.append('<text x="%.1f" y="%.1f" text-anchor="middle" %s>%s</text>' % (c[0], c[1]-12, font, z))
        else:
            out.append('<text x="%.1f" y="%.1f" text-anchor="middle" %s>%s</text>' % (c[0], c[1]+4, font, z))
    for z, fl, d, best in shapes:
        if str(z) in DOTS:
            A, c = best; out.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="%s" stroke-width="1.5"/>' % (c[0], c[1], s["ink"], s["halo"]))
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">%s</svg>' % (W, H, W, H, "".join(out))
    open("%s/map-%s.svg" % (outdir, name), "w").write(svg); print(name, H, len(svg))
