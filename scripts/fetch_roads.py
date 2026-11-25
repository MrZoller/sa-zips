import sys, json, urllib.request, urllib.parse
zc = json.load(open(sys.argv[1])); out = sys.argv[2]; target = sys.argv[3]
f = [x for x in zc["features"] if x["properties"]["GEOID"] == target][0]
g = f["geometry"]; polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
pts = [p for poly in polys for ring in poly for p in ring]
x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
print("bbox", x0, y0, x1, y1)
mx, my = (x1-x0)*1.2, (y1-y0)*1.2
env = "%f,%f,%f,%f" % (x0-mx, y0-my, x1+mx, y1+my)
base = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Transportation/MapServer/%d/query"
for layer, name in [(2, "primary"), (6, "secondary")]:
    feats, off = [], 0
    while True:
        p = urllib.parse.urlencode({"geometry": env, "geometryType": "esriGeometryEnvelope", "inSR": "4326", "spatialRel": "esriSpatialRelIntersects", "outFields": "NAME,RTTYP,MTFCC", "outSR": "4326", "geometryPrecision": "5", "f": "geojson", "resultOffset": off, "resultRecordCount": 500})
        with urllib.request.urlopen(base % layer + "?" + p, timeout=120) as r: d = json.load(r)
        fs = d.get("features", []); feats.extend(fs)
        if len(fs) < 500: break
        off += 500
    json.dump({"type": "FeatureCollection", "features": feats}, open("%s/%s.geojson" % (out, name), "w"))
    names = {}
    for x in feats:
        k = (x["properties"].get("NAME"), x["properties"].get("RTTYP"), x["properties"].get("MTFCC")); names[k] = names.get(k, 0) + 1
    print(name, len(feats)); [print("   ", k, v) for k, v in sorted(names.items(), key=lambda kv: -kv[1])[:40]]
