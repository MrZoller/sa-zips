"""Test a rule that needs no minimum: is this month's count too far out for chance to explain?

    python scripts/beyond_chance_test.py data/types/offenses.csv
    python scripts/beyond_chance_test.py data/types/calls.csv

Today a zip, or a type within a zip, that averages under 30 a month is "too few
to judge". That keeps the flag rule from calling 1 and 1 unusual where there are
usually none. It also hides a real jump: 20 vehicle thefts where there are
usually none is "too few to judge" as well.

The candidate adds one condition to the adopted rule and drops the minimum. A
month is outside its usual range when

  1. it is above the highest or below the lowest of the 12 baseline months (as now), and
  2. chance alone would give a count that far out less than 1 time in N.

Two such months running, on the same side and each at least two standard
deviations from the baseline average, make a flag, as now.

Condition 2 is an exact test with nothing to tune but N. Take this month's
count and the 12 baseline months' counts together. If the rate had not changed,
each of those reports would fall in this month with a chance equal to this
month's share of the days. The test asks how likely it is that as many as this
(or as few) fell here. One where there were none: 1 time in 13. Twenty where
there were none: never.

Every series here is one zip and one type, or one whole zip. The rules are run
on January 2025 to October 2026 and set against the two benchmarks the earlier
tests used:

  chance    made-up series with nothing going on, at each series' own steady rate
  shuffled  the real series with their months in random order

It also asks whether what was called out lasts: is the series outside the same
side of the same usual range the month after?

Needs numpy and scipy. Writes work/chancetest/<name>.json.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.special import betainc

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sazips import months, rules  # noqa: E402

FIRST_JUDGED, LAST_JUDGED = "2025-01", "2026-10"
BINS = [0, 1, 2, 5, 10, 15, 20, 30, 50, 100, 1e9]
CUTS = {"1 in 100": 1e-2, "1 in 1,000": 1e-3, "1 in 10,000": 1e-4}
TODAY = "today's rule"
ADOPTED = "1 in 1,000"   # the candidate the owner adopted for measures under 30 a month, on November 26, 2026
rng = np.random.default_rng(7)


def load(path):
    series = defaultdict(dict)
    for row in csv.DictReader(open(path)):
        if len(row["zip"]) == 5 and row["zip"].isdigit() and row["type"]:
            series[(row["zip"], row["type"])][row["month"]] = int(row["count"])
    return series


def how_likely(count, count_days, base_total, base_days):
    """The chance of a count this high, and of one this low, if the rate were the baseline's. Arrays in, two arrays out."""
    share = count_days / (count_days + base_days)
    high = np.where(count > 0, betainc(np.maximum(count, 1), base_total + 1, share), 1.0)
    low = np.where(base_total > 0, betainc(np.maximum(base_total, 1), count + 1, 1 - share), 1.0)
    return high, low


def sides(base_counts, base_days, count, count_days):
    """One month against its 12 baseline months, on per-day rates as the engine does it.

    Returns (above the range, below it, two standard deviations out, chance of a count this high, chance of one this low).
    """
    base = base_counts / base_days
    rate = count / count_days
    mean, var = base.mean(1), base.var(1, ddof=1)
    wide = (rate - mean) ** 2 >= 4 * var
    high, low = how_likely(count, count_days, base_counts.sum(1), base_days.sum(1))
    return rate > base.max(1), rate < base.min(1), wide, high, low


def verdicts(base_counts, base_days, last, last_days, this, this_days):
    """Each rule's verdict for one month: +2 or -2 flagged, +1 or -1 outside this month but not flagged, 0 neither.

    Today's rule is the engine's: flagged when this month and last are outside on the same side and both two standard
    deviations out; otherwise outside when this month is past the range. The candidates ask the same, and ask of every
    month they count that chance could not explain it.
    """
    up_t, down_t, wide_t, p_up_t, p_down_t = sides(base_counts, base_days, this, this_days)
    up_l, down_l, wide_l, p_up_l, p_down_l = sides(base_counts, base_days, last, last_days)
    out = {}
    for name, cut in [(TODAY, None)] + list(CUTS.items()):
        ut, dt, ul, dl = up_t, down_t, up_l, down_l
        if cut is not None:
            ut, dt, ul, dl = up_t & (p_up_t < cut), down_t & (p_down_t < cut), up_l & (p_up_l < cut), down_l & (p_down_l < cut)
        both = wide_t & wide_l
        out[name] = np.where(ut & ul & both, 2, np.where(dt & dl & both, -2, np.where(ut, 1, np.where(dt, -1, 0))))
    return out


def study(title, series, all_months, first):
    days = np.array([months.days_in(m) for m in all_months], dtype=float)
    index = {m: i for i, m in enumerate(all_months)}
    keys = sorted(series)
    counts = np.array([[series[k].get(m, 0) for m in all_months] for k in keys], dtype=float)
    judged = [index[m] for m in months.span(FIRST_JUDGED, LAST_JUDGED)]
    names = [TODAY] + list(CUTS)
    n = len(keys)

    def window(table, j):
        """(baseline counts, baseline days, last, last days, this, this days) for the month at column j."""
        base_days = np.broadcast_to(days[j - 13:j - 1], (table.shape[0], 12))
        return table[:, j - 13:j - 1], base_days, table[:, j - 1], days[j - 1], table[:, j], days[j]

    average = np.concatenate([counts[:, j - 13:j - 1].mean(1) for j in judged])
    real = {name: [] for name in names}
    lasted = {name: [] for name in names}     # the month after is outside the same side of the same range
    followed = []
    for j in judged:
        got = verdicts(*window(counts, j))
        base = counts[:, j - 13:j - 1] / days[j - 13:j - 1]
        if j + 1 < len(all_months):
            after = counts[:, j + 1] / days[j + 1]
            above, below = after > base.max(1), after < base.min(1)
        else:
            above = below = np.zeros(n, bool)
        followed.append(np.full(n, j + 1 < len(all_months)))
        for name in names:
            real[name].append(got[name])
            lasted[name].append(np.where(got[name] > 0, above, np.where(got[name] < 0, below, False)))
    real = {name: np.concatenate(v) for name, v in real.items()}
    lasted = {name: np.concatenate(v) for name, v in lasted.items()}
    followed = np.concatenate(followed)

    # Today's rule here must be the engine's. Check every flag and a sample of the rest.
    checked = 0
    for position, j in enumerate(judged):
        for i in range(n):
            v = real[TODAY][position * n + i]
            if abs(v) == 2 or (i * 31 + j) % 197 == 0:
                verdict = rules.judge(series[keys[i]], all_months[j], first, minimum=0)
                want = {rules.HIGH: 2, rules.LOW: -2, rules.ABOVE: 1, rules.BELOW: -1}.get(verdict.status, 0)
                assert want == v, (keys[i], all_months[j], verdict.status, v)
                checked += 1

    # The adopted rule is today's rule at 30 or more and the 1 in 1,000 candidate under 30. It too must be the engine's:
    # check everything it calls out and a sample of the rest. The engine's check is exact; this one uses floats.
    adopted = np.where(average >= rules.MINIMUM, real[TODAY], real[ADOPTED])
    for position, j in enumerate(judged):
        for i in range(n):
            v = adopted[position * n + i]
            if v != 0 or (i * 31 + j) % 197 == 0:
                verdict = rules.judge(series[keys[i]], all_months[j], first)
                want = {rules.HIGH: 2, rules.LOW: -2, rules.ABOVE: 1, rules.BELOW: -1}.get(verdict.status, 0)
                assert want == v, (keys[i], all_months[j], verdict.status, v)
                checked += 1

    # Benchmark 1: nothing going on. Fourteen months drawn at a steady daily rate equal to the baseline average.
    draws = 40
    by_chance = {name: {2: [], 1: []} for name in names}
    for j in judged:
        rate = counts[:, j - 13:j - 1].sum(1) / days[j - 13:j - 1].sum()
        made = rng.poisson(np.repeat(rate, draws)[:, None] * days[j - 13:j + 1]).astype(float)
        base_days = np.broadcast_to(days[j - 13:j - 1], (made.shape[0], 12))
        got = verdicts(made[:, :12], base_days, made[:, 12], days[j - 1], made[:, 13], days[j])
        for name in names:
            for level in (2, 1):
                by_chance[name][level].append((np.abs(got[name]) == level).reshape(n, draws).mean(1))
    by_chance = {name: {level: np.concatenate(v) for level, v in levels.items()} for name, levels in by_chance.items()}

    # Benchmark 2: the real series with their months shuffled.
    reps = 30
    shuffled = {name: {2: np.zeros(n * len(judged)), 1: np.zeros(n * len(judged))} for name in names}
    for _ in range(reps):
        mixed = rng.permuted(counts, axis=1)
        for position, j in enumerate(judged):
            got = verdicts(*window(mixed, j))
            for name in names:
                for level in (2, 1):
                    shuffled[name][level][position * n:(position + 1) * n] += np.abs(got[name]) == level
    shuffled = {name: {level: v / reps for level, v in levels.items()} for name, levels in shuffled.items()}

    n_months = len(judged)
    out = {"title": title, "series": n, "months": n_months, "checked_against_engine": checked, "bands": []}
    print(f"\n=== {title}: {n:,} series, {n_months} months, {n * n_months:,} series-months. {checked:,} verdicts checked against the engine.")
    for level, what in ((2, "FLAGGED: this month and last, the same side"), (1, "ONE MONTH: outside this month only")):
        print(f"\n{what}")
        print(f"{'average a month':>16} {'rule':>14} {'high':>6} {'low':>6} {'a month':>8} {'chance':>8} {'shuffled':>9} {'x chance':>9} {'lasted':>12}")
        for a, b in list(zip(BINS, BINS[1:])) + [(0, 30), (30, 1e9), (0, 1e9)]:
            band = (average >= a) & (average < b)
            if not band.any():
                continue
            label = f"{a:g} to {b:g}" if b < 1e9 else f"{a:g} or more"
            for name in names:
                hit = band & (np.abs(real[name]) == level)
                high, low = int((real[name][band] == level).sum()), int((real[name][band] == -level).sum())
                chance = float(by_chance[name][level][band].sum()) / n_months
                mixed = float(shuffled[name][level][band].sum()) / n_months
                follow = hit & followed
                row = {"band": label, "rule": name, "level": "flagged" if level == 2 else "one month", "series_months": int(band.sum()),
                       "high": high, "low": low, "a_month": (high + low) / n_months, "chance_a_month": chance, "shuffled_a_month": mixed,
                       "lasted": int(lasted[name][follow].sum()), "followed": int(follow.sum())}
                out["bands"].append(row)
                ratio = f"{row['a_month'] / chance:>9.1f}" if chance > 0 else f"{'-':>9}"
                kept = f"{row['lasted']}/{row['followed']}" if row["followed"] else "-"
                print(f"{label:>16} {name:>14} {high:>6} {low:>6} {row['a_month']:>8.2f} {chance:>8.2f} {mixed:>9.2f} {ratio} {kept:>12}")
            print()

    # At 30 or more, does the new condition take anything away from today's rule?
    big = average >= 30
    out["at_30_or_more"] = {}
    for name in CUTS:
        lost_flags = int((big & (np.abs(real[TODAY]) == 2) & (np.abs(real[name]) != 2)).sum())
        lost_single = int((big & (np.abs(real[TODAY]) == 1) & (real[name] == 0)).sum())
        out["at_30_or_more"][name] = {"flags_today": int((big & (np.abs(real[TODAY]) == 2)).sum()), "flags_lost": lost_flags,
                                      "one_month_today": int((big & (np.abs(real[TODAY]) == 1)).sum()), "one_month_lost": lost_single}
    print("At 30 or more a month, what the new condition takes away from today's rule:", json.dumps(out["at_30_or_more"]))

    # What was called out under 30, to read: the largest and a spread of the rest, at 1 in 1,000.
    small = np.flatnonzero((average < 30) & (real["1 in 1,000"] != 0))
    out["called_out_under_30"] = []
    for row in small:
        position, i = divmod(int(row), n)
        j = judged[position]
        base = counts[i, j - 13:j - 1]
        after = int(counts[i, j + 1]) if j + 1 < len(all_months) else None
        out["called_out_under_30"].append({"series": list(keys[i]) if isinstance(keys[i], tuple) else keys[i], "month": all_months[j],
                                           "verdict": int(real["1 in 1,000"][row]), "usual_low": int(base.min()), "usual_high": int(base.max()),
                                           "last": int(counts[i, j - 1]), "this": int(counts[i, j]), "next": after})
    return out, keys, real, average, judged, n


def main(path):
    series = load(path)
    name = Path(path).stem
    all_months = months.span(min(m for s in series.values() for m in s), LAST_JUDGED)
    first = all_months[0]
    out = {"file": name}

    types, keys, real, average, judged, n = study(f"{name}, one zip and one type", series, all_months, first)
    out["types"] = types

    whole = defaultdict(lambda: defaultdict(int))
    for (zip_code, kind), counted in series.items():
        for month, count in counted.items():
            whole[zip_code][month] += count
    out["zips"], *_ = study(f"{name}, whole zips", {z: dict(v) for z, v in whole.items()}, all_months, first)

    # What a brief would show in the last month: types with a label, zip by zip.
    last = slice((len(judged) - 1) * n, len(judged) * n)
    out["last_month"] = {}
    print(f"\n{months.name(LAST_JUDGED)}: types with a label, by zip")
    for rule in [TODAY] + list(CUTS):
        verdict = real[rule][last].copy()
        if rule == TODAY:
            verdict[average[last] < 30] = 0   # today, a type under 30 a month is too few to judge
        per_zip = defaultdict(lambda: [0, 0])
        for i, (zip_code, kind) in enumerate(keys):
            per_zip[zip_code][0] += int(abs(verdict[i]) == 2)
            per_zip[zip_code][1] += int(abs(verdict[i]) == 1)
        flagged, single = sorted(v[0] for v in per_zip.values()), sorted(v[1] for v in per_zip.values())
        out["last_month"][rule] = {"zips": len(per_zip), "types_flagged": sum(flagged), "types_one_month": sum(single),
                                   "most_flagged_in_a_zip": flagged[-1], "most_one_month_in_a_zip": single[-1],
                                   "zips_with_any": sum(1 for z in per_zip.values() if z[0] or z[1])}
        print(f"  {rule:>14}: {sum(flagged)} types flagged and {sum(single)} outside for one month, across {len(per_zip)} zips; "
              f"{out['last_month'][rule]['zips_with_any']} zips have any; the most in one zip is {flagged[-1]} and {single[-1]}")

    Path("work/chancetest").mkdir(parents=True, exist_ok=True)
    json.dump(out, open(f"work/chancetest/{name}.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
