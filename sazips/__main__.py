"""Judge one month from a table of counts and print what the rule found.

    python -m sazips <counts.csv> <YYYY-MM> [--json FILE]

<counts.csv> has the columns zip, month and count, as the daily watch keeps
them on the `watch-data` branch. The report is for a person checking the
engine. It is not the site's wording.
"""

from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction

from . import counts as counts_module
from . import edition, months, rules


def number(n) -> str:
    return f"{n:,}"


def line(label: str, v: rules.Verdict) -> str:
    """One measure in one line: this month, its usual range, and last month."""
    t, p = v.this, v.last
    return (f"{label:<8}{number(t.count):>8}  usual {number(t.usual_low)} to {number(t.usual_high)}"
            f"  |  {months.name(p.month).split()[0]} {number(p.count)}, usual {number(p.usual_low)} to {number(p.usual_high)}"
            f"  |  {v.words}")


def report(ed: edition.Edition) -> str:
    out = [f"{months.name(ed.month)}", ""]
    c = ed.city
    change = "" if c.change_from_year_ago is None else f" {c.change_from_year_ago:+.0f}% from {months.name(months.shift(ed.month, -12))}."
    out.append(f"City: {number(c.this.count)}, {c.words}: usual {number(c.this.usual_low)} to {number(c.this.usual_high)}.{change}")
    out.append(f"Zips judged: {len(ed.judged)}. Too few to judge: {len(ed.too_few)}. "
               f"Normal: {len(ed.normal)}. Flagged: {len(ed.flagged)}.")
    if ed.city_outside:
        out.append(f"The city is outside its usual range. Flagged on the same side as the city: "
                   f"{len(ed.flagged_with_city)} of {len(ed.flagged)}. No zip's verdict changes.")
    for title, zips in (("Flagged", ed.flagged), ("Outside the usual range this month, not flagged", ed.outside),
                        ("No longer unusual", list(ed.no_longer_unusual))):
        out += ["", f"{title} ({len(zips)})"]
        out += [line(z, ed.zips[z]) for z in zips] or ["none"]
    return "\n".join(out) + "\n"


def plain(value):
    """Dataclasses and fractions as plain JSON values."""
    if isinstance(value, Fraction):
        return float(value)
    if hasattr(value, "__dataclass_fields__"):
        return {k: plain(getattr(value, k)) for k in value.__dataclass_fields__}
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("counts", help="CSV of counts by zip and month")
    parser.add_argument("month", help="the month to judge, YYYY-MM")
    parser.add_argument("--json", help="also write every verdict to this file")
    args = parser.parse_args(argv)

    table = counts_module.load(args.counts)
    try:
        ed = edition.build(table, args.month)
    except rules.NotEnoughHistory as error:
        print(f"{error}. The first month that can be judged is {edition.first_judgeable(table)}.", file=sys.stderr)
        return 2
    print(report(ed), end="")
    if args.json:
        with open(args.json, "w") as handle:
            json.dump(plain(ed), handle, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
