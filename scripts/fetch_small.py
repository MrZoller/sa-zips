import sys, json, urllib.request, urllib.parse
out, target = sys.argv[1], sys.argv[2]
Z = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1/query"
def get(params):
    with urllib.request.urlopen(Z + "?" + urllib.parse.urlencode(params), timeout=180) as r: return json.load(r)
d = get({"where": "GEOID='%s'" % target, "outFields": "GEOID,POP100", "returnGeometry": "true", "outSR": "4326", "maxAllowableOffset": "0.0002", "geometryPrecision": "5", "f": "geojson"})
f = d["features"][0]; g = f["geometry"]; polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
pts = [p for poly in polys for ring in poly for p in ring]
x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
print("target", f["properties"], "bbox", x0, y0, x1, y1)
mx, my = max((x1 - x0) * 2.2, 0.06), max((y1 - y0) * 1.2, 0.04)
env = "%f,%f,%f,%f" % (x0 - mx, y0 - my, x1 + mx, y1 + my)
d2 = get({"geometry": env, "geometryType": "esriGeometryEnvelope", "inSR": "4326", "spatialRel": "esriSpatialRelIntersects", "outFields": "GEOID,POP100", "returnGeometry": "true", "outSR": "4326", "maxAllowableOffset": "0.0002", "geometryPrecision": "5", "f": "geojson"})
feats = d2.get("features", [])
if not any(x["properties"]["GEOID"] == target for x in feats): feats.append(f)
json.dump({"type": "FeatureCollection", "features": feats}, open(out + "/zcta_fine.geojson", "w"))
print("zctas in window:", sorted(x["properties"]["GEOID"] for x in feats))
