"""What a zip's brief says, worked out from the tables.

This module gathers the figures and does nothing else. The rule is sazips/rules.py, the list of kinds is
sazips/kinds.py, a wait is read through sazips/waits.py and an outcome through sazips/outcomes.py. The words are
picked by sazips/sentences.py and the page is laid out by sazips/site.

A brief looks at four stretches of time:

  the month           judged by the rule against the 12 months before last month
  the last 12 months  ending with the month: offenses by type, waits, how calls end, and which kinds officers start
  the 12 before those to say how each type of offense and the zip's calls changed
  the year so far     January through the month, set beside the same months of each year on record

The city is set beside the zip only as how much each changed, as how its reported crime splits, and as one typical
wait. Zips are never set beside each other (docs/spec.md, Purpose and principles).

A brief also says how much of the zip lies inside San Antonio, because the figures stop at the city's limits. That
is read through sazips/coverage.py, and a zip that has not been measured gets no brief.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from . import counts as counts_module
from . import coverage as coverage_module
from . import kinds as kinds_module
from . import months, outcomes, rules, waits
from .counts import Counts
from .starts import Starts

# A change is said as a percent only from this many in the earlier period: the site's line for a count large enough
# to judge. From fewer, one report moves the percent by more than 3 points, so the earlier count is given in its place.
PERCENT_FROM = rules.MINIMUM


def in_percent(before: int | None) -> bool:
    """Whether a change from `before` is said as a percent. It holds for every change a brief gives: a type of offense
    against the year before, a zip's month against the same month last year, its calls over 12 months."""
    return before is not None and before >= PERCENT_FROM
AGAINST = ("PROPERTY", "PERSON", "SOCIETY")   # the city's three classes of offense, in the order a brief says them


class NoBrief(ValueError):
    """The tables do not hold what a brief for this zip needs."""


@dataclass(frozen=True)
class Tables:
    """The tables a brief is read from."""

    offenses: Counts            # offenses by zip and month
    calls: Counts               # calls by zip and month
    types: dict                 # offenses by (zip, type) and month: counts.load_types(path, "offenses")
    groups: dict                # the city's class for each type of offense: counts.load_groups(path)
    kinds: dict                 # calls by (zip, kind) and month: counts.load_types(path, "calls")
    waits: waits.Waits          # calls by the seconds they waited
    outcomes: outcomes.Outcomes  # calls by how they ended
    starts: Starts              # for the whole city, calls by whether an officer started them
    city_types: dict | None = None         # the whole city's offenses by type and month. Without it, `types` must hold every zip
    city_waits: waits.City | None = None   # the whole city's waits, summed. Without it, `waits` must hold every zip
    coverage: dict | None = None           # how much of each zip lies inside San Antonio: coverage.load(folder)


@dataclass(frozen=True)
class Type:
    """One type of offense over the last 12 months."""

    name: str                # the city's own name for it
    now: int                 # offenses in the last 12 months
    before: int | None       # and in the 12 before; None where the records do not reach back

    @property
    def percent(self) -> bool:
        """Whether the change can be said as a percent: the earlier year had enough to take one from."""
        return in_percent(self.before)


@dataclass(frozen=True)
class Brief:
    zip_code: str
    month: str
    year: tuple                 # the 12 months that end with `month`
    crime: rules.Verdict        # offenses reported
    calls: rules.Verdict
    city_crime: rules.Verdict
    city_calls: rules.Verdict
    crime_extreme: str | None   # "fewest" or "most": this month against each of the 24 before it, when all 24 are on record
    types: list                 # every type of offense with a report in `year` or the 12 months before it, most first
    split: dict                 # offenses over `year` by the city's class: PROPERTY, PERSON, SOCIETY
    city_split: dict
    by_year: list               # (year, offenses from January through the month), for each year on record
    city_by_year: list
    kinds: kinds_module.Kinds   # every kind of call, judged
    waited: waits.Waited        # over `year`
    city_wait: waits.Reading    # the city's non-emergency wait over `year`
    listing: outcomes.Listing   # how calls ended over `year`, by kind
    calls_year: tuple           # calls over `year`, and over the 12 months before it: None where the records do not reach back
    city_calls_year: tuple
    coverage: coverage_module.Coverage   # how much of the zip lies inside San Antonio, and what the rest is

    @property
    def types_compared(self) -> bool:
        """Whether the list of types sets each count against the 12 months before. It does only where the records reach
        back that far: in the editions for February to November 2024 they do not, and the list gives the count alone."""
        return any(kind.before is not None for kind in self.types)

    @property
    def small(self) -> bool:
        """Reported crime here is too few to judge, so the brief opens by saying so in place of its five sentences."""
        return not self.crime.judged

    @property
    def timed(self) -> Fraction | None:
        """The share of the zip's calls over `year` that a wait could be read from. None when it had no calls."""
        both = (self.waited.non_emergency, self.waited.emergency)
        calls = sum(reading.calls for reading in both)
        return Fraction(sum(reading.timed for reading in both), calls) if calls else None


def so_far(series: dict, month: str, first: str) -> list:
    """January through `month`, for each year on record whose January is on record: [(year, count)]."""
    this_year, number = months.split(month)
    out = []
    for year in range(months.split(first)[0], this_year + 1):
        span = [f"{year:04d}-{m:02d}" for m in range(1, number + 1)]
        if span[0] >= first:
            out.append((year, sum(int(series.get(m, 0)) for m in span)))
    return out


def extreme(series: dict, month: str, first: str) -> str | None:
    """Whether `month` had fewer offenses than each of the 24 months before it, or more: by its count and by its count a day.

    A brief says "than any month in two years" only when both hold and two full years are on record.
    """
    earlier = months.span(months.shift(month, -24), months.shift(month, -1))
    if earlier[0] < first:
        return None
    count = lambda m: int(series.get(m, 0))
    rate = lambda m: Fraction(count(m), months.days_in(m))
    if all(count(month) < count(m) and rate(month) < rate(m) for m in earlier):
        return "fewest"
    if all(count(month) > count(m) and rate(month) > rate(m) for m in earlier):
        return "most"
    return None


def by_class(types: dict, groups: dict, span) -> dict:
    """Offenses over `span` by the city's class. `types` is type -> {month: count}."""
    out = dict.fromkeys(AGAINST, 0)
    for name, series in types.items():
        count = sum(int(series.get(m, 0)) for m in span)
        if count:
            if groups.get(name) not in out:
                raise NoBrief(f"the city's classes do not cover the type {name!r}: fetch them again (scripts/fetch_offense_groups.py)")
            out[groups[name]] += count
    return out


def build(tables: Tables, zip_code: str, month: str) -> Brief:
    for name, table in (("offenses", tables.offenses), ("calls", tables.calls)):
        if zip_code not in table.by_zip:
            # Which zips get a brief is an open question in the spec. Until it is settled, one needs both files.
            raise NoBrief(f"{zip_code} is not in the table of {name}: a brief needs both offenses and calls")
    if not tables.coverage or zip_code not in tables.coverage:
        # The figures stop at the city's limits, and a brief has to say where that leaves this zip.
        raise NoBrief(f"nothing says how much of {zip_code} lies inside San Antonio: scripts/make_locator.py measures it and draws its map")
    year = months.span(months.shift(month, -11), month)
    before = months.span(months.shift(month, -23), months.shift(month, -12))
    if tables.city_waits is None:
        city_waits = waits.city(tables.waits, year)
    elif tables.city_waits.covers(year):
        city_waits = tables.city_waits
    else:
        raise NoBrief(f"the city's waits are summed over {tables.city_waits.first} to {tables.city_waits.last}, "
                      f"and a brief for {month} needs {year[0]} to {year[-1]}")
    offenses, calls = tables.offenses, tables.calls
    reaches = lambda table: before[0] >= table.first
    total = lambda series, span: sum(int(series.get(m, 0)) for m in span)
    mine = {name: series for (z, name), series in tables.types.items() if z == zip_code}
    types = [Type(name, total(series, year), total(series, before) if reaches(offenses) else None) for name, series in mine.items()]
    types = sorted((t for t in types if t.now or t.before), key=lambda t: (-t.now, -(t.before or 0), t.name))
    city_types = tables.city_types if tables.city_types is not None else counts_module.city_types(tables.types)
    return Brief(
        zip_code=zip_code, month=month, year=tuple(year),
        crime=rules.judge(offenses.by_zip[zip_code], month, offenses.first),
        calls=rules.judge(calls.by_zip[zip_code], month, calls.first),
        city_crime=rules.judge(offenses.city, month, offenses.first),
        city_calls=rules.judge(calls.city, month, calls.first),
        crime_extreme=extreme(offenses.by_zip[zip_code], month, offenses.first),
        types=types, split=by_class(mine, tables.groups, year), city_split=by_class(city_types, tables.groups, year),
        by_year=so_far(offenses.by_zip[zip_code], month, offenses.first), city_by_year=so_far(offenses.city, month, offenses.first),
        kinds=kinds_module.judge(tables.kinds, zip_code, month, calls.first, tables.starts.by_officers(year)),
        waited=tables.waits.waited(year, [zip_code]),
        city_wait=city_waits.reading(),
        listing=outcomes.listing(tables.outcomes, year, [zip_code], tables.starts.by_officers(year)),
        calls_year=(total(calls.by_zip[zip_code], year), total(calls.by_zip[zip_code], before) if reaches(calls) else None),
        city_calls_year=(total(calls.city, year), total(calls.city, before) if reaches(calls) else None),
        coverage=tables.coverage[zip_code],
    )
