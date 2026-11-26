"""Which patrol area a zip's row names.

The city tags every offense and every call with one of seven service areas.
The site calls them patrol areas. A zip's row names the area on most of its
records in the last 12 months, both files counted together, and a second area
when it is on at least a fifth of them (docs/spec.md, Screens and controls).
"""

from __future__ import annotations

import csv

SECOND = 5  # a second area is named at one record in this many, or more


def load(path) -> dict:
    """zip -> {area: records}, from a CSV with the columns zip, area and count."""
    table = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            areas = table.setdefault(row["zip"], {})
            areas[row["area"]] = areas.get(row["area"], 0) + int(row["count"])
    return table


def named(areas: dict) -> list:
    """The one or two areas a zip's row names, largest first. Ties go to the area whose name sorts first."""
    total = sum(areas.values())
    ranked = sorted(areas, key=lambda area: (-areas[area], area))
    return [area for area in ranked if areas[area] * SECOND >= total][:2] or ranked[:1]
