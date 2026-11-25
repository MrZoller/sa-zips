import sys, json, urllib.request, urllib.parse
out = sys.argv[1]
def q(url, where="1=1", fields="*"):
    feats, off = [], 0
    while True:
        p = urllib.parse.urlencode({"where": where, "outFields": fields, "outSR": "4326", "f": "geojson", "resultOffset": off, "resultRecordCount": 200})
        with urllib.request.urlopen(url + "/query?" + p, timeout=180) as r: d = json.load(r)
        fs = d.get("features", []); feats.extend(fs)
        if len(fs) < 200: break
        off += 200
    return {"type": "FeatureCollection", "features": feats}
base = "https://services.arcgis.com/g1fRTDLeMgspWrYp/arcgis/rest/services/"
cosa = q(base + "COSABoundary/FeatureServer/1"); json.dump(cosa, open(out + "/cosa.geojson", "w"))
print("cosa features", len(cosa["features"]), [list(f["properties"].items())[:6] for f in cosa["features"][:2]])
oc = q(base + "Other_Cities_Towns/FeatureServer/5"); json.dump(oc, open(out + "/other_cities.geojson", "w"))
print("other cities", len(oc["features"])); print("props sample", oc["features"][0]["properties"])
flags = json.load(open(sys.argv[2])); zips = sorted(z for z in flags if z.isdigit())
url = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1/query"
feats = []
for i in range(0, len(zips), 10):
    ch = zips[i:i+10]
    p = urllib.parse.urlencode({"where": "GEOID IN (%s)" % ",".join("'%s'" % z for z in ch), "outFields": "GEOID,POP100", "returnGeometry": "true", "outSR": "4326", "maxAllowableOffset": "0.0002", "geometryPrecision": "5", "f": "geojson"})
    with urllib.request.urlopen(url + "?" + p, timeout=180) as r: d = json.load(r)
    feats.extend(d.get("features", []))
json.dump({"type": "FeatureCollection", "features": feats}, open(out + "/zcta_fine.geojson", "w"))
print("zcta fine", len(feats), feats[0]["properties"])
