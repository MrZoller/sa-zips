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

# With nothing going on, luck alone flags a zip in about 1 month in 150: both months outside the range of the 12
# before them, on the same side, and each two standard deviations out. scripts/flag_chance.py draws it, and
# docs/flag-rule-test.md records it as 0.3 flags a month among 51 zips. It changes only if the rule does.
FLAGGED_BY_CHANCE = Fraction(1, 150)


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

    @property
    def places(self) -> int:
        """How many decimals the example's figures are said to. One, unless a month would then read the same as the flag
        line or the edge of the range it is past: "is 2.5. March came in at 2.5 a day". Then two, or three, for every
        figure in the example."""
        v = self.verdict
        edge = v.low_per_day if v.this.side == rules.BELOW else v.high_per_day
        past = [self.per_day(v.this)] + ([self.per_day(v.last)] if v.flagged else [])
        rounded = lambda value, places: int(Fraction(value) * 10 ** places + Fraction(1, 2))     # as sentences.rate rounds
        for places in (1, 2):
            if all(rounded(month, places) != rounded(other, places) for month in past for other in (self.line_per_day, edge)):
                return places
        return 3

    @property
    def one_month_out(self) -> bool:
        """Outside its usual range this month and past its flag line, after a month inside the range: one month of the
        two a flag takes. This is what the page's second example shows."""
        v = self.verdict
        return (v.status in (rules.ABOVE, rules.BELOW) and v.last.side == rules.INSIDE
                and abs(self.per_day(v.this) - v.average_per_day) >= rules.MARGIN * v.spread_per_day)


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
    one_month: Example | None   # a zip one month outside its range and past its flag line: the one with the most offenses

    @property
    def examples(self) -> tuple:
        """The worked examples the month has, the flagged zip first: two, one or none."""
        return tuple(example for example in (self.flagged, self.one_month) if example is not None)

    @property
    def months_a_flag(self) -> int:
        """How many months pass, on average, between flags that luck alone gives one of the judged zips."""
        return int(1 / (self.judged * FLAGGED_BY_CHANCE) + Fraction(1, 2))

    @property
    def by_chance(self) -> int:
        """Zips that land outside their range in a month by chance alone, to the nearest whole zip."""
        return int(self.judged * OUTSIDE_BY_CHANCE + Fraction(1, 2))


def picked(ed) -> tuple:
    """The two worked examples for an edition, each an Example or None: the flagged zip with the most offenses that
    month, and the zip judged on reported crime with the most that is one month outside its range and past its flag line."""
    largest = lambda zips: max(zips, key=lambda zip_code: (ed.zips[zip_code].this.count, zip_code), default=None)
    example = lambda zip_code: Example(zip_code, ed.zips[zip_code]) if zip_code else None
    return (example(largest(ed.flagged)),
            example(largest([zip_code for zip_code in ed.judged if Example(zip_code, ed.zips[zip_code]).one_month_out])))


def facts(tables, month: str) -> Facts:
    """`tables` is a brief.Tables. Each example is picked by one rule, the same for both: of the zips that fit, the one
    with the most offenses that month. The first is a flagged zip. The second is a zip judged on reported crime that is
    one month outside its range and past its flag line (`Example.one_month_out`). A month with no zip that fits one of
    them has the other alone, and a month with neither has no example."""
    offenses, calls = tables.offenses, tables.calls
    ed = edition_module.build(offenses, month)
    year = months.span(months.shift(month, -11), month)
    city = tables.city_waits if tables.city_waits is not None and tables.city_waits.covers(year) else waits.city(tables.waits, year)
    wait = city.reading()       # the city's non-emergency calls over the 12 months
    total = sum(calls.city.values())
    judged = [zip_code for zip_code in ed.judged if zip_code in tables.coverage]
    flagged, one_month = picked(ed)
    return Facts(
        month=month, first=offenses.first, first_judged=months.shift(offenses.first, 13),
        offenses=sum(offenses.city.values()), calls=total,
        no_zip=Fraction(total - sum(sum(series.values()) for series in calls.by_zip.values()), total),
        judged=len(ed.judged),
        no_arrival=Fraction(wait.no_arrival, wait.calls), by_officer=Fraction(wait.by_officer, wait.calls),
        cities=tuple(sorted({name for zip_code in judged for name in tables.coverage[zip_code].names})),
        partly=sum(1 for zip_code in judged if not tables.coverage[zip_code].whole),
        flagged=flagged, one_month=one_month)


def axis(example: Example) -> tuple:
    """The ends of the example's bar, in offenses a day: the nearest half on each side, a quarter clear of what it shows."""
    v = example.verdict
    shown = [float(v.low_per_day), float(v.high_per_day), example.line_per_day, float(example.per_day(v.last)), float(example.per_day(v.this))]
    return math.floor((min(shown) - 0.25) * 2) / 2, math.ceil((max(shown) + 0.25) * 2) / 2
