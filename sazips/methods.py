"""The figures the methods page states, each from the tables. It words nothing.

Every number on that page that could change comes from here, so the page can be rebuilt from the city's files
like any other: how many records the two files hold, the shares it quotes, and the two worked examples.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from . import edition as edition_module
from . import months, rules, waits

# A usual range is the lowest and highest of 12 months, so a count whose level never changed would still land
# outside it 2 months in 13. That is how many zips are above or below their range in a month by chance alone.
OUTSIDE_BY_CHANCE = Fraction(2, 13)


@dataclass(frozen=True)
class Example:
    """One zip's month, worked through on the methods page."""

    zip_code: str
    verdict: rules.Verdict

    @property
    def line_per_day(self) -> float:
        """The flag line on the side the month fell: two standard deviations from the 12-month average."""
        way = -1 if self.verdict.this.side == rules.BELOW else 1
        return float(self.verdict.average_per_day) + way * 2 * self.verdict.spread_per_day

    def per_day(self, reading: rules.Reading) -> Fraction:
        return Fraction(reading.count, months.days_in(reading.month))


@dataclass(frozen=True)
class Facts:
    month: str
    first: str                  # the first month the city's files hold
    first_judged: str           # the first month with 12 months and a month before it to judge it against
    offenses: int               # offenses on file, since `first`
    calls: int                  # calls on file
    no_zip: Fraction            # the share of calls that list no zip
    judged: int                 # zips judged on reported crime this month
    no_arrival: Fraction        # of the city's non-emergency calls over 12 months: the share with no recorded arrival
    by_officer: Fraction        # and the share an officer started
    cities: tuple               # every other city that holds part of a judged zip, by name
    partly: int                 # judged zips with land outside San Antonio
    flagged: Example | None     # a zip that is unusually high or low: the one with the most offenses
    one_month: Example | None   # a zip one month outside its range, named by the caller

    @property
    def by_chance(self) -> int:
        """Zips that land outside their range in a month by chance alone, to the nearest whole zip."""
        return int(self.judged * OUTSIDE_BY_CHANCE + Fraction(1, 2))


def facts(tables, month: str, one_month: str | None = None) -> Facts:
    """`tables` is a brief.Tables. `one_month` names the zip used as the example of one month outside its range."""
    offenses, calls = tables.offenses, tables.calls
    ed = edition_module.build(offenses, month)
    year = months.span(months.shift(month, -11), month)
    city = tables.city_waits if tables.city_waits is not None and tables.city_waits.covers(year) else waits.city(tables.waits, year)
    wait = city.reading()       # the city's non-emergency calls over the 12 months
    total = sum(calls.city.values())
    judged = [zip_code for zip_code in ed.judged if zip_code in tables.coverage]
    flagged = max(ed.flagged, key=lambda zip_code: (ed.zips[zip_code].this.count, zip_code), default=None)
    return Facts(
        month=month, first=offenses.first, first_judged=months.shift(offenses.first, 13),
        offenses=sum(offenses.city.values()), calls=total,
        no_zip=Fraction(total - sum(sum(series.values()) for series in calls.by_zip.values()), total),
        judged=len(ed.judged),
        no_arrival=Fraction(wait.no_arrival, wait.calls), by_officer=Fraction(wait.by_officer, wait.calls),
        cities=tuple(sorted({name for zip_code in judged for name in tables.coverage[zip_code].names})),
        partly=sum(1 for zip_code in judged if not tables.coverage[zip_code].whole),
        flagged=Example(flagged, ed.zips[flagged]) if flagged else None,
        one_month=Example(one_month, ed.zips[one_month]) if one_month else None)


def axis(example: Example) -> tuple:
    """The ends of the example's bar, in offenses a day: the nearest half on each side, a quarter clear of what it shows."""
    v = example.verdict
    shown = [float(v.low_per_day), float(v.high_per_day), example.line_per_day, float(example.per_day(v.last)), float(example.per_day(v.this))]
    return math.floor((min(shown) - 0.25) * 2) / 2, math.ceil((max(shown) + 0.25) * 2) / 2
