"""Which SAPD patrol area a zip's row names, and why.

    python scripts/patrol_areas.py <last month, YYYY-MM> [zip ...]

The city tags every offense and every call with one of seven service areas.
The site calls them patrol areas and shows Prue as Northwest, the city's other
name for it. A zip's row names the area on most of its records in the 12
months ending with the month given, both files counted together. A second area
is named when it is on at least a fifth of them.

With no zips given, every zip is listed, the split ones first.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "watch"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import watch  # noqa: E402
from sazips import months  # noqa: E402

NAMES = {"WEST": "West", "PRUE": "Northwest", "SOUTH": "South", "NORTH": "North",
         "EAST": "East", "CENTRAL": "Central", "DOWNTOWN": "Downtown"}
SECOND = 5  # a second area is named at one record in this many, or more
COLUMNS = {"offenses": ("Zip_Code", "Report_Date"), "calls": ("Postal_Code", "Response_Date")}


def fetch(last):
    """Records by zip and service area for the 12 months ending with `last`."""
    start, end = months.shift(last, -11) + "-01", months.shift(last, 1) + "-01"
    table = collections.defaultdict(collections.Counter)
    for name, (zip_column, date_column) in COLUMNS.items():
        resource = watch.FILES[name]["resource"]
        for row in watch.sql(f'SELECT "{zip_column}" AS z, "Service_Area" AS a, count(*) AS n FROM "{resource}" '
                             f"WHERE \"{date_column}\" >= '{start}' AND \"{date_column}\" < '{end}' GROUP BY 1, 2"):
            if row["z"] and row["z"].isdigit() and len(row["z"]) == 5 and row["a"]:
                table[row["z"]][row["a"]] += int(row["n"])
    return table


def named(areas):
    """The areas a zip's row names, largest first."""
    total = sum(areas.values())
    ranked = [a for a, n in areas.most_common() if n * SECOND >= total]
    return ranked[:2] or [areas.most_common(1)[0][0]]


def label(areas):
    names = [NAMES.get(a, a.title()) for a in named(areas)]
    return f"{names[0]} patrol area" if len(names) == 1 else f"{names[0]} and {names[1]} patrol areas"


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    table = fetch(argv[0])
    zips = argv[1:] or sorted(table, key=lambda z: (len(named(table[z])) == 1, z))
    for z in zips:
        areas = table[z]
        total = sum(areas.values())
        shares = ", ".join(f"{NAMES.get(a, a)} {100 * n / total:.1f}%" for a, n in areas.most_common(3))
        print(f"{z}  {label(areas):<36} {total:>7,} records: {shares}")
    if not argv[1:]:
        print(f"\n{len(table)} zips, {sum(len(named(a)) == 2 for a in table.values())} with two areas named.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
