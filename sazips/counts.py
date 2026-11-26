"""Counts by zip and month for one of the city's files.

The table has three columns, zip, month and count, which is the form the daily
watch keeps on the `watch-data` branch (counts/offenses.csv, counts/calls.csv).

Two of the values in the city's zip column are not zip codes: "Not Listed" and
"Out of Jurisdiction". Their records count toward the city's total and belong
to no zip (docs/spec.md, Data quirks).
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

ZIP = re.compile(r"^\d{5}$")
MONTH = re.compile(r"^\d{4}-\d{2}$")


@dataclass
class Counts:
    by_zip: dict = field(default_factory=dict)   # zip -> {month: count}, real zip codes only
    city: dict = field(default_factory=dict)     # month -> count, every record with a month
    no_zip: dict = field(default_factory=dict)   # the zip column's other values -> total
    undated: int = 0                              # records with no usable month

    @property
    def zips(self) -> list:
        return sorted(self.by_zip)

    @property
    def first(self) -> str:
        return min(self.city)

    @property
    def last(self) -> str:
        return max(self.city)

    def add(self, zip_code: str, month: str, count: int) -> None:
        if not MONTH.match(month):
            self.undated += count
            return
        self.city[month] = self.city.get(month, 0) + count
        if ZIP.match(zip_code):
            series = self.by_zip.setdefault(zip_code, {})
            series[month] = series.get(month, 0) + count
        else:
            self.no_zip[zip_code] = self.no_zip.get(zip_code, 0) + count


def load(path) -> Counts:
    counts = Counts()
    with Path(path).open(newline="") as handle:
        for row in csv.DictReader(handle):
            counts.add(row["zip"], row["month"], int(row["count"]))
    return counts


def load_types(path, file: str | None = None) -> dict:
    """Counts by zip, type and month: (zip, type) -> {month: count}.

    The CSV has the columns zip, month, type and count. When it also has a
    `file` column, only the rows for `file` ("offenses" or "calls") are read.
    """
    table = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            if file and row.get("file") not in (None, file):
                continue
            series = table.setdefault((row["zip"], row["type"]), {})
            series[row["month"]] = series.get(row["month"], 0) + int(row["count"])
    return table


def load_city_types(path) -> dict:
    """The whole city's counts by type and month: type -> {month: count}. The CSV has the columns month, type and count."""
    table = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            series = table.setdefault(row["type"], {})
            series[row["month"]] = series.get(row["month"], 0) + int(row["count"])
    return table


def city_types(types: dict) -> dict:
    """The same, added up from a table of counts by (zip, type) that holds every zip."""
    table = {}
    for (_, name), series in types.items():
        mine = table.setdefault(name, {})
        for month, count in series.items():
            mine[month] = mine.get(month, 0) + count
    return table


def load_groups(path) -> dict:
    """How the city classes each type of offense: type -> "PERSON", "PROPERTY" or "SOCIETY" (scripts/fetch_offense_groups.py)."""
    with open(path, newline="") as handle:
        return {row["type"]: row["against"] for row in csv.DictReader(handle)}


def load_reports(path) -> dict:
    """Police reports behind a month's offenses: (zip, month) -> reports. One report can list several offenses."""
    with open(path, newline="") as handle:
        return {(row["zip"], row["month"]): int(row["reports"]) for row in csv.DictReader(handle)}
