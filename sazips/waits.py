"""How long calls waited, kept as counts so any set of zips can be combined.

The table has six columns: zip, month, type, hour, seconds and count. A row
says how many calls of one type (the city's "Emergency" or "Non-Emergency"),
placed in one hour of the day in one zip and month, waited exactly that many
seconds. `seconds` is empty where the city recorded no arrival. Nothing is
rounded into wider steps, so a figure read from the table is the figure the
city's own records give, and the tables for several zips add up to the right
answer for all of them together. Medians cannot be averaged; counts can.

What counts as a wait (docs/spec.md, Data quirks and Rules and definitions):

  * A wait is the city's `Seconds` column: from the 911 pickup to the first
    officer arriving.
  * Under 4 seconds, an officer started the call and no one waited. Those
    calls are left out, as the city leaves them out.
  * A call with no arrival recorded has no wait. It is still counted, so a
    page can say what share of calls its waits rest on.
  * A wait is given only from 100 timed calls. Emergency and non-emergency
    calls are counted apart.
  * An hour of the day is given its wait from 50. The line was tested
    (docs/hour-minimum-test.md): from 50 calls a typical wait lands within
    about 5 minutes of the truth 9 times in 10, and half as many hours are
    left blank as at 100. From 30 it is off by over 5 minutes 1 time in 5.
  * A percentile is read the way a spreadsheet reads one: line the waits up,
    shortest first, and where the mark falls between two of them take the
    point that far between. The arithmetic is exact (fractions, not floats)
    and the answer is given to the nearest second, halves rounded up.
  * "More than an hour" is more than 3,600 seconds.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from fractions import Fraction

EMERGENCY, NON_EMERGENCY = "Emergency", "Non-Emergency"   # the city's two values for a call's type
TIMED_FROM = 4    # seconds; under this an officer started the call
ENOUGH = 100      # timed calls needed before a wait is given
ENOUGH_IN_AN_HOUR = 50   # and before one hour of the day is given its own
AN_HOUR = 3600
COLUMNS = ["zip", "month", "type", "hour", "seconds", "count"]
CITY_COLUMNS = ["first", "last", "type", "seconds", "count"]   # the whole city summed over a run of months


def whole(value) -> int:
    """A wait to the nearest second, halves rounded up."""
    return int(Fraction(value) + Fraction(1, 2))


@dataclass
class Tally:
    """Calls counted by the whole seconds they waited."""

    waited: dict = field(default_factory=dict)   # seconds -> calls, for calls with a wait
    by_officer: int = 0                           # under 4 seconds: an officer started the call
    no_arrival: int = 0                           # the city recorded no arrival

    def add(self, seconds, count: int = 1) -> None:
        """`seconds` is None where the city recorded no arrival."""
        if seconds is None:
            self.no_arrival += count
        elif seconds < TIMED_FROM:
            self.by_officer += count
        else:
            self.waited[seconds] = self.waited.get(seconds, 0) + count

    def take(self, other: "Tally") -> None:
        """Add another tally's calls to this one."""
        for seconds, count in other.waited.items():
            self.waited[seconds] = self.waited.get(seconds, 0) + count
        self.by_officer += other.by_officer
        self.no_arrival += other.no_arrival

    @property
    def timed(self) -> int:
        return sum(self.waited.values())

    @property
    def calls(self) -> int:
        return self.timed + self.by_officer + self.no_arrival

    def at(self, place: int) -> int:
        """The wait of the call at `place` when the timed calls are lined up shortest first, counting from 0."""
        seen = 0
        for seconds in sorted(self.waited):
            seen += self.waited[seconds]
            if seen > place:
                return seconds
        raise IndexError(place)

    def percentile(self, of: int, parts: int) -> Fraction:
        """The wait that `of` in `parts` timed calls came in under: percentile(9, 10) is the 90th."""
        place = Fraction((self.timed - 1) * of, parts)
        below = place.numerator // place.denominator
        lower = self.at(below)
        if place == below:
            return Fraction(lower)
        return lower + (self.at(below + 1) - lower) * (place - below)

    def over(self, seconds: int) -> int:
        """Timed calls that waited more than `seconds`."""
        return sum(count for waited, count in self.waited.items() if waited > seconds)


@dataclass(frozen=True)
class Reading:
    """The wait figures a page gives. The waits are whole seconds, and None when there are too few timed calls."""

    calls: int          # every call counted, with a wait or not
    timed: int          # calls with a wait
    by_officer: int     # started by an officer, so no one waited
    no_arrival: int     # no arrival recorded
    median: int | None = None
    three_in_four: int | None = None
    nine_in_ten: int | None = None
    over_an_hour: int | None = None   # timed calls that waited more than an hour
    needed: int = ENOUGH              # timed calls it takes to give these waits

    @property
    def enough(self) -> bool:
        return self.timed >= self.needed


def read(tally: Tally, needed: int = ENOUGH) -> Reading:
    """`needed` is the number of timed calls it takes: 100, or 50 for one hour of the day."""
    counted = {"calls": tally.calls, "timed": tally.timed, "by_officer": tally.by_officer, "no_arrival": tally.no_arrival, "needed": needed}
    if tally.timed < needed:
        return Reading(**counted)
    return Reading(**counted, median=whole(tally.percentile(1, 2)), three_in_four=whole(tally.percentile(3, 4)),
                   nine_in_ten=whole(tally.percentile(9, 10)), over_an_hour=tally.over(AN_HOUR))


@dataclass(frozen=True)
class Waited:
    """What a brief says about waits over a run of months."""

    non_emergency: Reading
    emergency: Reading   # a page gives its median and its count, and no finer percentiles
    by_hour: dict        # hour of the call, 0 to 23 -> Reading, non-emergency calls only


class Waits:
    """The wait table: (zip, month, type, hour) -> Tally."""

    def __init__(self):
        self.cells = {}

    def add(self, zip_code: str, month: str, kind: str, hour: int, seconds, count: int = 1) -> None:
        if kind not in (EMERGENCY, NON_EMERGENCY):
            raise ValueError(f"a call's type is {EMERGENCY} or {NON_EMERGENCY}, not {kind!r}")
        if not 0 <= hour <= 23:
            raise ValueError(f"an hour runs from 0 to 23, not {hour!r}")
        self.cells.setdefault((zip_code, month, kind, hour), Tally()).add(seconds, count)

    def tally(self, months, zips=None, kind: str = NON_EMERGENCY, hour: int | None = None) -> Tally:
        """Every call of one type in `months`, for the zips given or, with none given, the whole city."""
        months, zips, out = set(months), None if zips is None else set(zips), Tally()
        for (zip_code, month, cell_kind, cell_hour), cell in self.cells.items():
            if month in months and cell_kind == kind and (zips is None or zip_code in zips) and hour in (None, cell_hour):
                out.take(cell)
        return out

    def waited(self, months, zips=None) -> Waited:
        months = list(months)
        return Waited(non_emergency=read(self.tally(months, zips)),
                      emergency=read(self.tally(months, zips, EMERGENCY)),
                      by_hour={hour: read(self.tally(months, zips, hour=hour), ENOUGH_IN_AN_HOUR) for hour in range(24)})

    def rows(self) -> list:
        """The table as rows in the order of COLUMNS, sorted, with an empty `seconds` for no arrival."""
        out = []
        for (zip_code, month, kind, hour), cell in self.cells.items():
            out += [[zip_code, month, kind, hour, seconds, count] for seconds, count in cell.waited.items()]
            if cell.by_officer:
                out.append([zip_code, month, kind, hour, 0, cell.by_officer])
            if cell.no_arrival:
                out.append([zip_code, month, kind, hour, "", cell.no_arrival])
        return sorted(out, key=lambda row: (row[0], row[1], row[2], row[3], -1 if row[4] == "" else row[4]))


@dataclass
class City:
    """Every call in a run of months, the whole city together: one Tally for each type of call.

    The whole city's wait table is close to a row for each timed call, too large to keep with the tests or to read
    again for each brief. Its sum over a run of months is small, and gives the same waits to the second.
    """

    first: str      # the run of months, both included
    last: str
    tallies: dict = field(default_factory=dict)   # the city's word for the type of call -> Tally

    def covers(self, months) -> bool:
        """Whether this is the sum of exactly these months."""
        months = sorted(months)
        return bool(months) and (months[0], months[-1]) == (self.first, self.last)

    def reading(self, kind: str = NON_EMERGENCY) -> Reading:
        return read(self.tallies.get(kind, Tally()))

    def rows(self) -> list:
        """One row for each number of seconds, in the order of CITY_COLUMNS: 0 for calls an officer started, empty for no arrival."""
        out = []
        for kind, tally in sorted(self.tallies.items()):
            if tally.no_arrival:
                out.append([self.first, self.last, kind, "", tally.no_arrival])
            if tally.by_officer:
                out.append([self.first, self.last, kind, 0, tally.by_officer])
            out += [[self.first, self.last, kind, seconds, tally.waited[seconds]] for seconds in sorted(tally.waited)]
        return out


def city(table: Waits, months) -> City:
    """The whole city's sum over `months`, from a table that holds every zip."""
    months = sorted(months)
    return City(months[0], months[-1], {kind: table.tally(months, kind=kind) for kind in (EMERGENCY, NON_EMERGENCY)})


def load_city(path) -> City:
    out = None
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            if out is None:
                out = City(row["first"], row["last"])
            elif (row["first"], row["last"]) != (out.first, out.last):
                raise ValueError(f"{path} mixes two runs of months: {out.first} to {out.last}, and {row['first']} to {row['last']}")
            out.tallies.setdefault(row["type"], Tally()).add(seconds_of(row["seconds"]), int(row["count"]))
    if out is None:
        raise ValueError(f"{path} holds no calls")
    return out


def save_city(summed: City, path) -> None:
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CITY_COLUMNS)
        writer.writerows(summed.rows())


def seconds_of(text):
    """The city's `Seconds` as a whole number, or None where it is empty. It is always whole in the city's file."""
    if text in (None, ""):
        return None
    value = Fraction(str(text))
    if value.denominator != 1 or value < 0:
        raise ValueError(f"a wait is a whole number of seconds, not {text!r}")
    return int(value)


def count(records) -> Waits:
    """Build the table from call records with the city's own field names."""
    table = Waits()
    for record in records:
        stamp = record["Response_Date"]   # "2026-10-14 13:05:22.000"
        table.add(record["Postal_Code"] or "", stamp[:7], record["Type"], int(stamp[11:13]), seconds_of(record["Seconds"]))
    return table


def load(path) -> Waits:
    table = Waits()
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            table.add(row["zip"], row["month"], row["type"], int(row["hour"]), seconds_of(row["seconds"]), int(row["count"]))
    return table


def save(table: Waits, path) -> None:
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(table.rows())
