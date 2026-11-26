"""What a zip's brief says, worked out from the tables. So far the calls half: the crime half and the map come next.

This module gathers the figures and does nothing else. The rule is sazips/rules.py, the list of kinds is
sazips/kinds.py, a wait is read through sazips/waits.py and an outcome through sazips/outcomes.py. The words are
picked by sazips/sentences.py and the page is laid out by sazips/site.

A brief looks at three stretches of time:

  the month           judged by the rule against the 12 months before last month
  the last 12 months  ending with the month: waits, how calls end, and which kinds officers start
  the 12 before those for one line of the comparison with the city

The city is set beside the zip only as how much each changed, and as one typical wait. Zips are never set beside
each other (docs/spec.md, Purpose and principles).
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from . import kinds as kinds_module
from . import months, outcomes, rules, waits
from .counts import Counts
from .starts import Starts


class NoBrief(ValueError):
    """The tables do not hold what a brief for this zip needs."""


@dataclass(frozen=True)
class Tables:
    """The tables a brief is read from."""

    offenses: Counts            # offenses by zip and month
    calls: Counts               # calls by zip and month
    kinds: dict                 # calls by (zip, kind) and month: counts.load_types(path, "calls")
    waits: waits.Waits          # calls by the seconds they waited
    outcomes: outcomes.Outcomes  # calls by how they ended
    starts: Starts              # for the whole city, calls by whether an officer started them
    city_waits: waits.City | None = None   # the whole city's waits, summed. Without it, `waits` must hold every zip


@dataclass(frozen=True)
class Brief:
    zip_code: str
    month: str
    year: tuple                 # the 12 months that end with `month`
    crime: rules.Verdict        # offenses reported
    calls: rules.Verdict
    city_crime: rules.Verdict
    city_calls: rules.Verdict
    kinds: kinds_module.Kinds   # every kind of call, judged
    waited: waits.Waited        # over `year`
    city_wait: waits.Reading    # the city's non-emergency wait over `year`
    listing: outcomes.Listing   # how calls ended over `year`, by kind
    calls_year: tuple           # calls over `year`, and over the 12 months before it: None where the records do not reach back
    city_calls_year: tuple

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


def build(tables: Tables, zip_code: str, month: str) -> Brief:
    for name, table in (("offenses", tables.offenses), ("calls", tables.calls)):
        if zip_code not in table.by_zip:
            # Which zips get a brief is an open question in the spec. Until it is settled, one needs both files.
            raise NoBrief(f"{zip_code} is not in the table of {name}: a brief needs both offenses and calls")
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
    total = lambda series, span: sum(int(series.get(m, 0)) for m in span) if span[0] >= calls.first else None
    return Brief(
        zip_code=zip_code, month=month, year=tuple(year),
        crime=rules.judge(offenses.by_zip[zip_code], month, offenses.first),
        calls=rules.judge(calls.by_zip[zip_code], month, calls.first),
        city_crime=rules.judge(offenses.city, month, offenses.first),
        city_calls=rules.judge(calls.city, month, calls.first),
        kinds=kinds_module.judge(tables.kinds, zip_code, month, calls.first, tables.starts.by_officers(year)),
        waited=tables.waits.waited(year, [zip_code]),
        city_wait=city_waits.reading(),
        listing=outcomes.listing(tables.outcomes, year, [zip_code], tables.starts.by_officers(year)),
        calls_year=(total(calls.by_zip[zip_code], year), total(calls.by_zip[zip_code], before)),
        city_calls_year=(total(calls.city, year), total(calls.city, before)),
    )
