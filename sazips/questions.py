"""The figures the questions page states, each from the tables. It words nothing.

Three answers carry something that could change: how many zips land outside their usual range in a month by chance,
the line under which a measure is too few to judge, how many zips with offenses on file have no brief, and the zip
each of two example links opens.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import edition as edition_module
from . import methods, months, rules

# Answer 5 says many zips reach into other cities "such as" these two. They were chosen by hand, on the mockup.
# The build stops if either no longer holds part of a zip the site judges.
NAMED = ("Castle Hills", "Alamo Heights")


@dataclass(frozen=True)
class Facts:
    month: str
    judged: int             # zips judged on reported crime this month
    by_chance: int          # zips that land outside their usual range in a month by chance alone
    minimum: int            # a measure that averages under this many a month is too few to judge
    named: tuple            # two other cities that hold part of a zip judged on reported crime
    without: int            # zips with an offense on file and no brief: the Census draws no shape for them, so no map can be drawn
    few: str | None         # a zip with a brief whose reported crime is too few to judge: the one with the most offenses in 12 months
    receipt: str | None     # a zip with a receipt: the flagged one with the most offenses this month. None in a month with no flagged zip


def facts(tables, month: str, briefed, mapped) -> Facts:
    """`tables` is a brief.Tables. `briefed` names every zip the site has a brief for: the example of a zip too few to
    judge is one of them, so its link opens a page. `mapped` names every zip the site has a map of. A zip with an
    offense on file gets a brief when it has a map, so the zips with none are counted as the front page's zip box
    tells them apart (`build.no_brief`): on file, not mapped, and not one the build was told has a brief."""
    f = methods.facts(tables, month)
    missing = [name for name in NAMED if name not in f.cities]
    if missing:
        raise ValueError(f"the questions page names {' and '.join(missing)}, which holds no part of a zip the site judges")
    ed = edition_module.build(tables.offenses, month)
    year = months.span(months.shift(month, -11), month)
    held = lambda zip_code: sum(tables.offenses.by_zip[zip_code].get(each, 0) for each in year)
    few = max((zip_code for zip_code in ed.too_few if zip_code in set(briefed)), key=lambda zip_code: (held(zip_code), zip_code), default=None)
    without = len(set(ed.zips) - set(mapped) - set(briefed))
    return Facts(month=month, judged=f.judged, by_chance=f.by_chance, minimum=rules.MINIMUM, named=NAMED, without=without, few=few,
                 receipt=f.flagged.zip_code if f.flagged else None)
