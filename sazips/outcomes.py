"""How calls ended, counted by zip, month and kind of call.

The table has five columns: zip, month, type, outcome and count. `type` is the
city's "Problem" and `outcome` is its "Disposition_Type", both as the city
writes them. These are counts, so the tables for several zips, or several of
the city's problem codes, add up to the right answer for all of them together.

What the city's outcomes mean (docs/spec.md, Data quirks):

  * "Cleared": an officer wrote a report.
  * "NOR": No Official Report. The officer wrote none and closed the call
    with a short code. The site says "no report".
  * "Cancelled Call": the call was cancelled.
  * Anything else, which today is "Other" on about 1 call in 12,000, is
    counted in the total and in none of the three shares.

A share is a share of every call counted, whatever its outcome. A kind of call
has its outcomes shown from 50 calls (docs/spec.md, Rules and definitions).

A brief lists every kind with its 50 calls, most calls first, and adds the
smaller kinds together in one last row, so no call is left out of the list.
Fifty is the only line, and its reason is the data: from fewer calls a share
swings too much to mean anything. Kinds officers mostly start themselves
(sazips/starts.py) are listed apart, because they are not what people call
about, and the sentence under the list is drawn from the others.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from fractions import Fraction

REPORT, NO_REPORT, CANCELLED, OTHER = "report", "no_report", "cancelled", "other"
CITY_WORDS = {"Cleared": REPORT, "NOR": NO_REPORT, "Cancelled Call": CANCELLED}   # the city's value -> ours
ENOUGH = 50   # calls of one kind needed before its outcomes are shown
COLUMNS = ["zip", "month", "type", "outcome", "count"]


@dataclass
class Ending:
    """Calls counted by how they ended."""

    report: int = 0
    no_report: int = 0
    cancelled: int = 0
    other: int = 0

    def add(self, how: str, count: int = 1) -> None:
        setattr(self, how, getattr(self, how) + count)

    def take(self, other: "Ending") -> None:
        for how in (REPORT, NO_REPORT, CANCELLED, OTHER):
            self.add(how, getattr(other, how))

    @property
    def calls(self) -> int:
        return self.report + self.no_report + self.cancelled + self.other

    @property
    def enough(self) -> bool:
        return self.calls >= ENOUGH

    def share(self, how: str) -> Fraction:
        """The share of every call counted that ended this way."""
        return Fraction(getattr(self, how), self.calls)

    def percent(self, how: str) -> int:
        """That share as a whole percent, halves rounded up."""
        return int(self.share(how) * 100 + Fraction(1, 2))

    def counted(self) -> dict:
        """The form the sentences take: calls by outcome."""
        return {NO_REPORT: self.no_report, REPORT: self.report, CANCELLED: self.cancelled, OTHER: self.other}


@dataclass(frozen=True)
class Kind:
    """One row of a brief's list."""

    name: str      # the city's own name for the kind of call
    ending: Ending


@dataclass(frozen=True)
class Listing:
    """ "What people call about, and how it ends": every call in a zip over a run of months, by kind."""

    people: list           # kinds the public starts with 50 calls or more, most calls first
    officers: list         # kinds officers mostly start themselves, the same way
    smaller: Ending        # every kind with under 50 calls, added together
    smaller_kinds: int     # how many kinds that is
    everything: Ending     # every call
    most: Kind | None      # of `people`, the kind most likely to end in a report; None when there is no contrast to draw
    least: Kind | None     # and the least likely

    @property
    def listed(self) -> int:
        return len(self.people) + len(self.officers)


def listing(table: "Outcomes", months, zips=None, by_officers=frozenset()) -> Listing:
    """`by_officers` names the kinds officers mostly start themselves: starts.Starts.by_officers."""
    months = list(months)
    people, officers, smaller, smaller_kinds = [], [], Ending(), 0
    for name, ending in table.by_kind(months, zips).items():
        if not ending.enough:
            smaller.take(ending)
            smaller_kinds += 1
        else:
            (officers if name in by_officers else people).append(Kind(name, ending))
    order = lambda kind: (-kind.ending.calls, kind.name)
    people.sort(key=order)
    officers.sort(key=order)
    # The most and least likely to end in a report. Equal shares go to the kind with more calls.
    most = min(people, key=lambda kind: (-kind.ending.share(REPORT), order(kind)), default=None)
    least = min(people, key=lambda kind: (kind.ending.share(REPORT), order(kind)), default=None)
    if most is None or most.ending.share(REPORT) == least.ending.share(REPORT):
        most = least = None
    return Listing(people, officers, smaller, smaller_kinds, table.ending(months, zips), most, least)


class Outcomes:
    """The outcome table: (zip, month, kind of call) -> Ending."""

    def __init__(self):
        self.cells = {}

    def add(self, zip_code: str, month: str, kind: str, outcome: str, count: int = 1) -> None:
        self.cells.setdefault((zip_code, month, kind), Ending()).add(CITY_WORDS.get(outcome, OTHER), count)

    def ending(self, months, zips=None, kinds=None) -> Ending:
        """Every call in `months`, for the zips and kinds given or, with none given, all of them."""
        months, out = set(months), Ending()
        zips, kinds = None if zips is None else set(zips), None if kinds is None else set(kinds)
        for (zip_code, month, kind), cell in self.cells.items():
            if month in months and (zips is None or zip_code in zips) and (kinds is None or kind in kinds):
                out.take(cell)
        return out

    def by_kind(self, months, zips=None) -> dict:
        """Kind of call -> Ending, for the city's problem codes one by one."""
        months, zips, out = set(months), None if zips is None else set(zips), {}
        for (zip_code, month, kind), cell in self.cells.items():
            if month in months and (zips is None or zip_code in zips):
                out.setdefault(kind, Ending()).take(cell)
        return out

    def rows(self) -> list:
        """The table as rows in the order of COLUMNS, sorted, with the city's own words for each outcome."""
        city = {ours: theirs for theirs, ours in CITY_WORDS.items()} | {OTHER: "Other"}
        out = [[zip_code, month, kind, city[how], getattr(cell, how)]
               for (zip_code, month, kind), cell in self.cells.items()
               for how in (CANCELLED, REPORT, NO_REPORT, OTHER) if getattr(cell, how)]
        return sorted(out)


def count(records) -> Outcomes:
    """Build the table from call records with the city's own field names."""
    table = Outcomes()
    for record in records:
        table.add(record["Postal_Code"] or "", record["Response_Date"][:7], record["Problem"] or "", record["Disposition_Type"] or "")
    return table


def load(path) -> Outcomes:
    table = Outcomes()
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            table.add(row["zip"], row["month"], row["type"], row["outcome"], int(row["count"]))
    return table


def save(table: Outcomes, path) -> None:
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(table.rows())
