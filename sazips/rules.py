"""The one rule for "unusual", applied the same way to every zip and every month.

In words (docs/spec.md, Rules and definitions):

  * Months are compared per day, so a short month is not marked low.
  * The usual range is the lowest and highest of the 12 months before last month.
  * This month and last month are both measured against that one range.
  * A measure is unusually high or unusually low only when both months are
    outside the range, on the same side, and each is at least two sample
    standard deviations from the 12-month average.
  * One month outside, or two without that margin, is above or below its usual
    range. It is not flagged.
  * A measure that averages under 30 a month over those 12 months is small,
    and chance alone moves a small count a long way. So a small measure must
    also clear a chance check: a month counts as outside only if a count that
    far out would come by chance less than 1 time in 1,000. One that does not
    is too few to judge. A measure is a zip's offenses or its calls, or one
    kind of offense or call within a zip. The line is the same for all of them.
  * The chance check is exact and has nothing to tune but the 1,000. Take the
    month's count and the 12 baseline months' counts together. Had the rate
    not changed, each of those reports would fall in this month with a chance
    equal to the month's share of the days. The check asks how often as many
    as this, or as few, would fall here. One where there were none: 1 time in
    13. Twenty where there were none: never.

Nothing here knows about zips, offenses or calls. It takes a series of monthly
counts and a month. The arithmetic is exact (fractions, not floats), so the
same counts give the same verdict on any machine. docs/flag-rule-test.md has
the test over history that led to this rule, docs/type-and-city-tests.md the
one that set the same line for kinds of offense and call, and
docs/small-numbers-test.md the one that replaced a flat minimum with the
chance check. A measure at 30 or more is judged exactly as before: the check
is not applied there, because it would drop slow, steady changes that last.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from . import months

BASELINE = 12   # months in the usual range
MARGIN = 2      # sample standard deviations from the average that count as a wide margin
MINIMUM = 30    # under this many a month a measure is small and must also clear the chance check; kinds of offense and call too
CHANCE = Fraction(1, 1000)   # a small measure's month counts as outside only if chance would put it there less often than this

# Status codes, and the fixed words the site uses for each.
HIGH, LOW, ABOVE, BELOW, INSIDE, FEW = "high", "low", "above", "below", "inside", "few"
WORDS = {
    HIGH: "unusually high",
    LOW: "unusually low",
    ABOVE: "above its usual range",
    BELOW: "below its usual range",
    INSIDE: "inside its usual range",
    FEW: "too few to judge",
}


class NotEnoughHistory(ValueError):
    """The month has fewer than 13 months of records behind it."""


@dataclass(frozen=True)
class Reading:
    """One month measured against the usual range."""

    month: str
    count: int
    per_day: Fraction
    side: str          # ABOVE, BELOW or INSIDE
    wide: bool         # outside the range by at least the margin
    usual_low: int     # the usual range as counts for a month this long:
    usual_high: int    # the low end rounded up, the high end rounded down
    flag_low: float    # counts at the flag lines for a month this long
    flag_high: float
    by_chance: Fraction | None = None   # for a small measure outside its range: how often chance alone would put a month this far out


@dataclass(frozen=True)
class Verdict:
    """Everything a page or a receipt says about one measure in one month."""

    status: str                 # HIGH, LOW, ABOVE, BELOW, INSIDE or FEW
    this: Reading
    last: Reading
    baseline: tuple             # (month, count) for the 12 months of the usual range
    low_per_day: Fraction
    high_per_day: Fraction
    average_per_day: Fraction
    spread_per_day: float       # the sample standard deviation
    average_count: Fraction     # monthly average over the baseline, for "too few to judge"
    year_ago: int
    change_from_year_ago: float | None  # percent, or None when the year-ago count is zero

    @property
    def words(self) -> str:
        return WORDS[self.status]

    @property
    def flagged(self) -> bool:
        return self.status in (HIGH, LOW)

    @property
    def judged(self) -> bool:
        return self.status != FEW

    @property
    def small(self) -> bool:
        """Averages under the minimum, so any call-out also cleared the chance check."""
        return self.average_count < MINIMUM

    @property
    def departure(self) -> float:
        """How far this month sits from the 12-month average, in standard deviations. With no spread at all, infinitely far."""
        return abs(float(self.this.per_day - self.average_per_day)) / self.spread_per_day if self.spread_per_day else float("inf")

    @property
    def outside(self) -> bool:
        """Outside its usual range this month, but not flagged."""
        return self.status in (ABOVE, BELOW)


def by_chance(count: int, days: int, base_total: int, base_days: int, side: str) -> Fraction:
    """How often chance alone would put a month's count this far out, had the rate not changed.

    `count` reports came in a month of `days` days, and `base_total` in the `base_days` days of the baseline. With the
    rate unchanged, each of those reports falls in this month with chance days / (days + base_days). The answer is the
    chance that `count` or more of them do (side ABOVE), or `count` or fewer (side BELOW). Whole numbers throughout.
    """
    reports = count + base_total
    here = range(count, reports + 1) if side == ABOVE else range(0, count + 1)
    ways = sum(math.comb(reports, n) * days ** n * base_days ** (reports - n) for n in here)
    return Fraction(ways, (days + base_days) ** reports)


def judge(series, month: str, first: str, minimum: int = MINIMUM) -> Verdict:
    """Judge `month` of a series of monthly counts.

    `series` maps "YYYY-MM" to a count; a month it leaves out counts as zero.
    `first` is the first month the source has records for at all, which is how
    a zero is told apart from a month before the records begin.
    """
    base_months = [months.shift(month, -n) for n in range(BASELINE + 1, 1, -1)]  # 13 back to 2 back
    if base_months[0] < first:
        raise NotEnoughHistory(f"{month} needs records back to {base_months[0]}, and they start in {first}")

    def count(m):
        return int(series.get(m, 0))

    def rate(m):
        return Fraction(count(m), months.days_in(m))

    rates = [rate(m) for m in base_months]
    low, high = min(rates), max(rates)
    average = sum(rates) / BASELINE
    variance = sum((r - average) ** 2 for r in rates) / (BASELINE - 1)  # the sample form
    spread = math.sqrt(variance)

    base_total = sum(count(m) for m in base_months)
    base_days = sum(months.days_in(m) for m in base_months)
    average_count = Fraction(base_total, BASELINE)
    small = average_count < minimum

    def reading(m):
        r, days = rate(m), months.days_in(m)
        side = ABOVE if r > high else BELOW if r < low else INSIDE
        # "At least MARGIN standard deviations from the average", compared as squares
        # so that no square root, and so no rounding, decides a verdict.
        wide = side != INSIDE and (r - average) ** 2 >= MARGIN ** 2 * variance
        return Reading(
            month=m, count=count(m), per_day=r, side=side, wide=wide,
            usual_low=math.ceil(low * days), usual_high=math.floor(high * days),
            flag_low=(float(average) - MARGIN * spread) * days,
            flag_high=(float(average) + MARGIN * spread) * days,
            by_chance=by_chance(count(m), days, base_total, base_days, side) if small and side != INSIDE else None,
        )

    def out(r):
        """Outside its usual range and, for a small measure, by more than chance could explain."""
        return r.side != INSIDE and (not small or r.by_chance < CHANCE)

    this, last = reading(month), reading(months.shift(month, -1))
    if this.side == last.side and this.wide and last.wide and out(this) and out(last):
        status = HIGH if this.side == ABOVE else LOW
    elif small:
        status = this.side if out(this) else FEW
    else:
        status = this.side

    year_ago = count(months.shift(month, -12))
    return Verdict(
        status=status, this=this, last=last,
        baseline=tuple((m, count(m)) for m in base_months),
        low_per_day=low, high_per_day=high, average_per_day=average, spread_per_day=spread,
        average_count=average_count, year_ago=year_ago,
        change_from_year_ago=(this.count / year_ago - 1) * 100 if year_ago else None,
    )
