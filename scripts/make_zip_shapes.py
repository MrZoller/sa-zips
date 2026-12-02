"""Turn Census zip shapes into the small file the front-page map is drawn from.

    python scripts/fetch_geo.py <flags.json> data/geo/zips.geojson     # any JSON object keyed by zip
    python scripts/make_zip_shapes.py data/geo/zips.geojson sazips/site/data/zip_shapes.json [more.geojson]

The output holds, for each zip, its outline as an SVG path on a map 318 units
wide, the middle of its largest piece and that piece's area. The map is framed
by the zips in the first file, the 51 judged on reported crime. The zips in a
second file are drawn on the same map and may run past its edge: they are the
ten others with a brief, which the front page outlines as too few to judge. The shapes are the
U.S. Census Bureau's ZIP Code Tabulation Areas, simplified by the Census
service on the way out. They are public domain, and the pages credit them.
"""
import json
import math
import sys

WIDTH, PAD = 318.0, 5.0


def rings(geometry):
    return [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]


def main(source, target, more=None):
    features = json.load(open(source))["features"]
    points = [p for f in features for polygon in rings(f["geometry"]) for ring in polygon for p in ring]
    west, east = min(p[0] for p in points), max(p[0] for p in points)
    south, north = min(p[1] for p in points), max(p[1] for p in points)
    squeeze = math.cos(math.radians((south + north) / 2))
    scale = (WIDTH - 2 * PAD) / ((east - west) * squeeze)
    height = math.ceil((north - south) * scale + 2 * PAD)

    def xy(p):
        return (PAD + (p[0] - west) * squeeze * scale, PAD + (north - p[1]) * scale)

    zips = {}
    for feature in features + (json.load(open(more))["features"] if more else []):     # the frame is the first file's alone
        path, largest = "", None
        for polygon in rings(feature["geometry"]):
            for ring in polygon:
                path += "M" + " ".join("%.1f,%.1f" % xy(p) for p in ring) + "Z"
            outline = [xy(p) for p in polygon[0]]
            area = cx = cy = 0
            for a, b in zip(outline, outline[1:]):
                cross = a[0] * b[1] - b[0] * a[1]
                area += cross
                cx += (a[0] + b[0]) * cross
                cy += (a[1] + b[1]) * cross
            if area and (largest is None or abs(area / 2) > largest[0]):
                largest = (abs(area / 2), cx / (3 * area), cy / (3 * area))
        zips[feature["properties"]["GEOID"]] = {"path": path, "area": round(largest[0], 1), "x": round(largest[1], 1), "y": round(largest[2], 1)}
    out = {"source": "U.S. Census Bureau, ZIP Code Tabulation Areas, via TIGERweb", "width": int(WIDTH), "height": height,
           "frame": sorted(feature["properties"]["GEOID"] for feature in features),     # the zips the map is framed by
           "zips": dict(sorted(zips.items()))}
    with open(target, "w") as handle:
        json.dump(out, handle, separators=(",", ":"))
        handle.write("\n")
    print(len(zips), "zips,", height, "units tall")


if __name__ == "__main__":
    main(*sys.argv[1:4])
