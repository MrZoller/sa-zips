"""Fetch the shapes every brief's map is drawn from, for the whole city at once.

    python scripts/fetch_locator_shapes.py <out dir>

Four files, and a note of the day they were fetched:

    cosa.geojson           San Antonio's limits, from the city's boundary service
    other_cities.geojson   the other cities and towns around it, from the same service
    zcta_fine.geojson      every Census zip shape that touches a window around the city: the zips with a brief and
                           the ones that border them
    primary.geojson        the Census's primary roads in the same window
    fetched.json           the day, the window and how many of each

The window is the city's limits and MARGIN degrees more on every side, so that a map of a zip at the edge of the
city still has its neighbors and its roads. scripts/make_locator.py reads the folder.

The shapes are not the city's police records, and none are committed: git ignores data/.
"""
import datetime
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

CITY = "https://services.arcgis.com/g1fRTDLeMgspWrYp/arcgis/rest/services/"
CENSUS = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/"
ZIPS = CENSUS + "PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1"
ROADS = CENSUS + "Transportation/MapServer/2"      # primary roads
MARGIN = 0.35    # degrees: about 21 miles east and west, 24 north and south. The widest map drawn reaches under half of that past the limits
FINE = {"maxAllowableOffset": "0.0002", "geometryPrecision": "5"}   # the detail the first two maps were drawn at: about 20 metres


def ask(url: str, params: dict, page: int) -> list:
    """Every feature a query gives, a page at a time."""
    found, start = [], 0
    while True:
        query = urllib.parse.urlencode({**params, "outSR": "4326", "f": "geojson", "resultOffset": start, "resultRecordCount": page})
        with urllib.request.urlopen(f"{url}/query?{query}", timeout=180) as reply:
            answer = json.load(reply)
        if "error" in answer:
            raise SystemExit(f"{url} refused the query: {answer['error']}")
        features = answer.get("features", [])
        found.extend(features)
        if len(features) < page and not answer.get("exceededTransferLimit") and not answer.get("properties", {}).get("exceededTransferLimit"):
            return found
        if not features:
            return found
        start += len(features)


def corners(features: list) -> tuple:
    points = []

    def walk(coordinates):
        if isinstance(coordinates[0], (int, float)):
            points.append(coordinates)
        else:
            for part in coordinates:
                walk(part)

    for feature in features:
        walk(feature["geometry"]["coordinates"])
    return min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)

    def save(name: str, features: list):
        (out / name).write_text(json.dumps({"type": "FeatureCollection", "features": features}))

    city = ask(CITY + "COSABoundary/FeatureServer/1", {"where": "1=1", "outFields": "*"}, 200)
    others = ask(CITY + "Other_Cities_Towns/FeatureServer/5", {"where": "1=1", "outFields": "*"}, 200)
    west, south, east, north = corners(city)
    window = [round(west - MARGIN, 4), round(south - MARGIN, 4), round(east + MARGIN, 4), round(north + MARGIN, 4)]
    there = {"geometry": ",".join(str(edge) for edge in window), "geometryType": "esriGeometryEnvelope", "inSR": "4326", "spatialRel": "esriSpatialRelIntersects"}
    zips = ask(ZIPS, {**there, **FINE, "outFields": "GEOID,POP100", "returnGeometry": "true", "orderByFields": "GEOID"}, 25)
    roads = ask(ROADS, {**there, "geometryPrecision": "5", "outFields": "NAME,RTTYP,MTFCC", "orderByFields": "OBJECTID"}, 500)
    names = [feature["properties"]["GEOID"] for feature in zips]
    if len(set(names)) != len(names):
        raise SystemExit("a zip came back twice: the pages overlapped")
    save("cosa.geojson", city)
    save("other_cities.geojson", others)
    save("zcta_fine.geojson", zips)
    save("primary.geojson", roads)
    note = {"fetched": datetime.date.today().isoformat(), "window": window,
            "city_limits": len(city), "other_cities": len(others), "zips": len(zips), "primary_roads": len(roads)}
    (out / "fetched.json").write_text(json.dumps(note, indent=1) + "\n")
    print(json.dumps(note))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
