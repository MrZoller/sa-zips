"""Which SAPD patrol area a zip's row names, and why.

    python scripts/patrol_areas.py <last month, YYYY-MM> [zip ...]
    python scripts/patrol_areas.py <last month, YYYY-MM> --csv <out.csv>

The city tags every offense and every call with one of seven service areas.
The site calls them patrol areas and shows Prue as Northwest, the city's other
name for it. A zip's row names the area on most of its records in the 12
months ending with the month given, both files counted together. A second area
is named when it is on at least a fifth of them.

With no zips given, every zip is listed, the split ones first. With --csv, the
counts are saved as zip, area and count, which is what the page builder reads.
The rule itself is in sazips/areas.py.
"""
import collections
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "watch"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import watch  # noqa: E402
from sazips import areas, months, sentences  # noqa: E402

COLUMNS = {"offenses": ("Zip_Code", "Report_Date"), "calls": ("Postal_Code", "Response_Date")}
WORDS = sentences.Words.load("en")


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


def label(table_row):
    return WORDS.area(areas.named(table_row))


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    table = fetch(argv[0])
    if argv[1:2] == ["--csv"]:
        with open(argv[2], "w", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["zip", "area", "count"])
            writer.writerows(sorted((z, a, n) for z, found in table.items() for a, n in found.items()))
        print(f"{len(table)} zips saved to {argv[2]}")
        return 0
    two = lambda z: len(areas.named(table[z])) == 2
    for z in argv[1:] or sorted(table, key=lambda z: (not two(z), z)):
        total = sum(table[z].values())
        shares = ", ".join(f"{WORDS.raw('areas.names').get(a, a)} {100 * n / total:.1f}%" for a, n in table[z].most_common(3))
        print(f"{z}  {label(table[z]):<36} {total:>7,} records: {shares}")
    if not argv[1:]:
        print(f"\n{len(table)} zips, {sum(two(z) for z in table)} with two areas named.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
