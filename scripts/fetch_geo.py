import sys, json, urllib.request, urllib.parse
flags = json.load(open(sys.argv[1])); zips = sorted(z for z in flags if z.isdigit())
url = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1/query"
feats=[]
for i in range(0, len(zips), 20):
    chunk = zips[i:i+20]
    q = urllib.parse.urlencode({"where": "GEOID IN (%s)" % ",".join("'%s'" % z for z in chunk), "outFields": "GEOID", "returnGeometry": "true", "outSR": "4326", "maxAllowableOffset": "0.0015", "geometryPrecision": "4", "f": "geojson"})
    with urllib.request.urlopen(url + "?" + q, timeout=120) as r: d = json.load(r)
    feats.extend(d.get("features", [])); print("chunk", i, len(d.get("features", [])), flush=True)
json.dump({"type":"FeatureCollection","features":feats}, open(sys.argv[2], "w"))
got = sorted(f["properties"]["GEOID"] for f in feats); print("got", len(got), "missing", sorted(set(zips)-set(got)))
