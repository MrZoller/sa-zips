"""How much of a zip lies inside San Antonio, and what the rest is.

San Antonio police files hold what happens inside the city's limits. Part of
many zips lies in another city with its own police, or outside any city, and
nothing there is counted. scripts/make_locator.py measures each zip's shares,
by area, from the city's boundary files and the Census Bureau's zip shapes,
and writes them beside the zip's map. This module reads them.

A share is kept to two places, so that a page rounds it to a whole percent once.
A part under LEAST percent of a zip is not listed. The Census's shapes and the
city's were drawn separately and do not meet to the foot, so a sliver that
thin is as likely to be a difference between the two drawings as land.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

MEASURED = Path(__file__).parent / "site" / "data" / "locators"   # one <zip>.json for each zip measured, beside its map
LEAST = 0.5   # percent of a zip's area: a part smaller than this is not listed, and rounds to none


@dataclass(frozen=True)
class Coverage:
    zip_code: str
    inside: float        # percent of the zip's area inside San Antonio
    cities: tuple        # ((name, percent), ...): the other cities in it, largest first
    outside: float       # percent outside any city
    measured: str        # the day the shapes were fetched

    @property
    def whole(self) -> bool:
        """All of the zip is inside San Antonio."""
        return not self.cities and not self.outside

    @property
    def names(self) -> tuple:
        return tuple(name for name, _ in self.cities)


def read(record: dict) -> Coverage:
    return Coverage(record["zip"], record["inside"], tuple((name, share) for name, share in record["cities"]), record["outside"], record["measured"])


def load(folder=MEASURED) -> dict:
    """Every zip measured so far: zip → Coverage."""
    found = {}
    for path in sorted(Path(folder).glob("*.json")):
        record = json.loads(path.read_text())
        found[record["zip"]] = read(record)
    return found
