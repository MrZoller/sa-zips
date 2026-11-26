"""Test what a citywide move does to zip flags.

    python scripts/citywide_check_test.py tests/fixtures/counts-2026-11-25/offenses.csv
    python scripts/citywide_check_test.py tests/fixtures/counts-2026-11-25/calls.csv

The spec says the city is tested first by the same rule, and asks what should
happen to zip flags when the whole city moves. This measures, month by month:

  * how the city itself was judged,
  * how many zips were flagged, and on which side,
  * how many of those flags were on the same side as the city that month, and
  * what the flags would be if each zip were judged on its share of the city
    total in place of its own count (the same rule, on zip / city), and
  * what would be left if, in a month when the city is outside its range, a
    zip on the city's side kept its flag only when its share is flagged too.

Needs numpy. Uses the engine in sazips/ for the plain flags.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sazips import counts as counts_module, edition, months, rules  # noqa: E402

FIRST_JUDGED, LAST_JUDGED = "2025-01", "2026-10"


def share_flag(zip_series, city_series, month, first):
    """The adopted rule on the zip's share of the city total. Returns 'high', 'low' or ''."""
    base = [months.shift(month, -n) for n in range(13, 1, -1)]
    share = lambda m: zip_series.get(m, 0) / city_series[m]
    b = np.array([share(m) for m in base])
    low, high, mean, var = b.min(), b.max(), b.mean(), b.var(ddof=1)
    this, last = share(month), share(months.shift(month, -1))
    wide = lambda x: (x - mean) ** 2 >= 4 * var
    if this > high and last > high and wide(this) and wide(last):
        return rules.HIGH
    if this < low and last < low and wide(this) and wide(last):
        return rules.LOW
    return ""


def main(path):
    table = counts_module.load(path)
    first = table.first
    rows, totals = [], dict(plain_high=0, plain_low=0, share_high=0, share_low=0, both=0, with_city=0, against_city=0,
                            low_own=0, low_with=0, high_own=0, high_with=0)
    held_back = []   # (month, zip flags, flags kept if a zip must move more than the city)
    print(f"{'month':8} {'city':>8} {'usual range':>17} {'city is':24} {'vs last yr':>10} | plain H/L | share H/L | same flags")
    for month in months.span(FIRST_JUDGED, LAST_JUDGED):
        ed = edition.build(table, month)
        city = ed.city
        plain = {z: ed.zips[z].status for z in ed.flagged}
        share = {}
        for z in ed.judged:
            f = share_flag(table.by_zip[z], table.city, month, first)
            if f:
                share[z] = f
        ph = sum(1 for s in plain.values() if s == rules.HIGH); pl = len(plain) - ph
        sh = sum(1 for s in share.values() if s == rules.HIGH); sl = len(share) - sh
        both = sum(1 for z, s in plain.items() if share.get(z) == s)
        city_side = {rules.HIGH: "above", rules.ABOVE: "above", rules.LOW: "below", rules.BELOW: "below"}.get(city.status, "")
        for z, s in plain.items():
            side = "above" if s == rules.HIGH else "below"
            totals["with_city"] += side == city_side
            totals["against_city"] += bool(city_side) and side != city_side
            own = share.get(z) == s
            totals[("high" if s == rules.HIGH else "low") + ("_own" if own else "_with")] += 1
        totals["plain_high"] += ph; totals["plain_low"] += pl; totals["share_high"] += sh; totals["share_low"] += sl; totals["both"] += both
        kept = sum(1 for z, s in plain.items()
                   if not (city_side and ("above" if s == rules.HIGH else "below") == city_side and share.get(z) != s))
        held_back.append((month, len(plain), kept))
        rows.append((month, city.status, ph, pl))
        print(f"{month:8} {city.this.count:>8,} {city.this.usual_low:>8,}-{city.this.usual_high:<8,} {city.words:24} "
              f"{city.change_from_year_ago:>+9.1f}% | {ph:>4}/{pl:<4} | {sh:>4}/{sl:<4} | {both:>4}")
    n = len(rows)
    by_status = {}
    for _, status, ph, pl in rows:
        d = by_status.setdefault(status, [0, 0, 0]); d[0] += 1; d[1] += ph; d[2] += pl
    print(f"\n{n} months. City status, months, and zip flags in those months (high/low):")
    for status, (k, ph, pl) in sorted(by_status.items()):
        print(f"  {rules.WORDS[status]:24} {k:>2} months   {ph} high, {pl} low")
    t = totals
    print(f"\nZip flags on their own counts: {t['plain_high']} high, {t['plain_low']} low.")
    print(f"  On the same side as the city that month: {t['with_city']}. On the opposite side: {t['against_city']}. City inside its range: {t['plain_high'] + t['plain_low'] - t['with_city'] - t['against_city']}.")
    print(f"Zip flags on share of the city: {t['share_high']} high, {t['share_low']} low. Flagged both ways: {t['both']}.")
    print(f"  Of the {t['plain_low']} lows: {t['low_own']} are also low as a share of the city, {t['low_with']} are not.")
    print(f"  Of the {t['plain_high']} highs: {t['high_own']} are also high as a share of the city, {t['high_with']} are not.")
    flags, kept = sum(f for _, f, _ in held_back), sum(k for _, _, k in held_back)
    print(f"\nIf a zip on the city's side kept its flag only when its share of the city is flagged too:")
    print(f"  {kept} of {flags} flags kept, {flags - kept} set aside. Months with no flag: "
          f"{sum(1 for _, f, _ in held_back if f == 0)} now, {sum(1 for _, _, k in held_back if k == 0)} then. "
          f"Worst month: {max(f for _, f, _ in held_back)} now, {max(k for _, _, k in held_back)} then.")
    survivors = [(m, k) for m, f, k in held_back if k and any(s for mm, s, _, _ in rows if mm == m and s != rules.INSIDE)]
    print(f"  Flags kept in months when the city was outside its range: {sum(k for _, k in survivors)} "
          f"({', '.join(m for m, _ in survivors) or 'none'}).")
    year = [(m, table.city[m] / table.city[months.shift(m, -12)] - 1) for m in months.span(FIRST_JUDGED, LAST_JUDGED)]
    down = sum(1 for _, c in year if c < 0)
    print(f"\nThe city was below the same month a year earlier in {down} of {n} months, by {abs(np.mean([c for _, c in year])) * 100:.1f}% on average.")


if __name__ == "__main__":
    main(sys.argv[1])
