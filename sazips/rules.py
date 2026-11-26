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
  * A measure that averages under 30 a month over those 12 months is too few
    to judge. A measure is a zip's offenses or its calls, or one kind of
    offense or call within a zip. The line is the same for all of them.

Nothing here knows about zips, offenses or calls. It takes a series of monthly
counts and a month. The arithmetic is exact (fractions, not floats), so the
same counts give the same verdict on any machine. docs/flag-rule-test.md has
the test over history that led to this rule, and docs/type-and-city-tests.md
the one that set the same minimum for kinds of offense and call.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from . import months

BASELINE = 12   # months in the usual range
MARGIN = 2      # sample standard deviations from the average that count as a wide margin
MINIMUM = 30    # a measure is judged only if it averages this many a month; kinds of offense and call too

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
    def outside(self) -> bool:
        """Outside its usual range this month, but not flagged."""
        return self.status in (ABOVE, BELOW)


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
        )

    this, last = reading(month), reading(months.shift(month, -1))
    average_count = Fraction(sum(count(m) for m in base_months), BASELINE)
    if average_count < minimum:
        status = FEW
    elif this.side == last.side != INSIDE and this.wide and last.wide:
        status = HIGH if this.side == ABOVE else LOW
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
