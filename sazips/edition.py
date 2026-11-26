"""One month's verdicts for one measure: the city first, then every zip.

The city is judged by the same rule as the zips and reported beside them. When
the city is outside its own usual range the front page says so once, and no
zip's verdict changes because of it: each zip is still judged against its own
past. Decided November 25, 2026; docs/type-and-city-tests.md has the test.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import months, rules
from .counts import Counts


@dataclass(frozen=True)
class Edition:
    month: str
    city: rules.Verdict
    zips: dict               # zip -> Verdict, every zip in the file
    no_longer_unusual: tuple  # zips flagged last month and not this month
    flagged_last_month: dict  # zip -> HIGH or LOW, as last month's edition judged it

    def _where(self, test) -> list:
        return [z for z, v in sorted(self.zips.items()) if test(v)]

    @property
    def judged(self) -> list:
        return self._where(lambda v: v.judged)

    @property
    def too_few(self) -> list:
        return self._where(lambda v: not v.judged)

    @property
    def flagged(self) -> list:
        return self._where(lambda v: v.flagged)

    @property
    def outside(self) -> list:
        """Outside their usual range this month, and not flagged."""
        return self._where(lambda v: v.outside)

    @property
    def normal(self) -> list:
        """Judged and not flagged. The front page counts these as normal."""
        return self._where(lambda v: v.judged and not v.flagged)

    @property
    def city_outside(self) -> bool:
        """The city is outside its own usual range this month, flagged or not."""
        return self.city.flagged or self.city.outside

    @property
    def flagged_with_city(self) -> list:
        """Flagged zips on the same side as the city, in a month when the city is outside its range.

        This is for the one sentence that says the city moved. It changes no verdict.
        """
        if not self.city_outside:
            return []
        return self._where(lambda v: v.flagged and v.this.side == self.city.this.side)


def build(counts: Counts, month: str) -> Edition:
    first = counts.first
    zips = {z: rules.judge(counts.by_zip[z], month, first) for z in counts.zips}
    before = months.shift(month, -1)
    try:
        then = {z: rules.judge(counts.by_zip[z], before, first) for z in counts.zips}
        was = {z: v.status for z, v in sorted(then.items()) if v.flagged}
    except rules.NotEnoughHistory:
        was = {}  # the first month that can be judged has no edition before it
    return Edition(
        month=month,
        city=rules.judge(counts.city, month, first),
        zips=zips,
        no_longer_unusual=tuple(sorted(z for z in was if not zips[z].flagged)),
        flagged_last_month=was,
    )


def first_judgeable(counts: Counts) -> str:
    """The first month with 13 months of records behind it."""
    return months.shift(counts.first, rules.BASELINE + 1)
