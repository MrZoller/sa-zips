"""One month's verdicts for one measure: the city first, then every zip.

The city is judged by the same rule as the zips and reported beside them. How
a citywide move should change what is said about the zips is an open question
in the spec, so nothing here uses the city's verdict to alter a zip's.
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


def build(counts: Counts, month: str) -> Edition:
    first = counts.first
    zips = {z: rules.judge(counts.by_zip[z], month, first) for z in counts.zips}
    before = months.shift(month, -1)
    try:
        was = {z for z in counts.zips if rules.judge(counts.by_zip[z], before, first).flagged}
    except rules.NotEnoughHistory:
        was = set()  # the first month that can be judged has no edition before it
    return Edition(
        month=month,
        city=rules.judge(counts.city, month, first),
        zips=zips,
        no_longer_unusual=tuple(sorted(z for z in was if not zips[z].flagged)),
    )


def first_judgeable(counts: Counts) -> str:
    """The first month with 13 months of records behind it."""
    return months.shift(counts.first, rules.BASELINE + 1)
