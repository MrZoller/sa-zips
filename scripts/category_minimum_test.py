"""Test how many a month a type needs before the flag rule means anything.

    python scripts/category_minimum_test.py data/types/offenses.csv
    python scripts/category_minimum_test.py data/types/calls.csv

Every series here is one zip and one type: thefts in 78216, say. The adopted
rule (sazips/rules.py) is run on each series for January 2025 to October 2026
with no minimum at all. The flags are then sorted by how many a month the
series averaged over its 12 baseline months, and set against two benchmarks:

  chance    the same rule on made-up series with nothing going on: counts drawn
            at a steady rate equal to the series' baseline average
  shuffled  the same rule on the real series with its months in random order

It also asks whether a flag holds: is the series still more than one standard
deviation out the month after, against the same 12 months?

Last, it counts what a brief would have left to work with: in October 2026,
how many types each judged zip has at or above a minimum of 10, 20 and 30.

Needs numpy. Writes work/typetest/<name>.json.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sazips import months, rules  # noqa: E402

FIRST_JUDGED, LAST_JUDGED = "2025-01", "2026-10"
BINS = [0, 1, 2, 5, 10, 15, 20, 30, 50, 100, 1e9]
MINIMUMS = [0, 1, 2, 5, 10, 15, 20, 30, 50]
rng = np.random.default_rng(7)


def load(path):
    series = defaultdict(dict)
    for row in csv.DictReader(open(path)):
        if len(row["zip"]) == 5 and row["zip"].isdigit() and row["type"]:
            series[(row["zip"], row["type"])][row["month"]] = int(row["count"])
    return series


def flags(base, last, this):
    """The adopted rule on arrays of per-day rates: base is (n, 12), last and this are (n,).
    Returns +1 for unusually high, -1 for unusually low, 0 otherwise."""
    low, high, mean = base.min(1), base.max(1), base.mean(1)
    var = base.var(1, ddof=1)
    wide = lambda x: (x - mean) ** 2 >= 4 * var
    up = (this > high) & (last > high) & wide(this) & wide(last)
    down = (this < low) & (last < low) & wide(this) & wide(last)
    return up.astype(int) - down.astype(int)


def main(path):
    series = load(path)
    all_months = months.span(min(m for s in series.values() for m in s), LAST_JUDGED)
    first = all_months[0]
    days = np.array([months.days_in(m) for m in all_months], dtype=float)
    index = {m: i for i, m in enumerate(all_months)}
    keys = sorted(series)
    counts = np.array([[series[k].get(m, 0) for m in all_months] for k in keys], dtype=float)
    rates = counts / days
    judged = [index[m] for m in months.span(FIRST_JUDGED, LAST_JUDGED)]

    rows = []   # one per series and month: (series, month index, baseline average count, flag, still out next month)
    for j in judged:
        base, last, this = rates[:, j - 13:j - 1], rates[:, j - 1], rates[:, j]
        f = flags(base, last, this)
        average = counts[:, j - 13:j - 1].mean(1)
        mean, sd = base.mean(1), base.std(1, ddof=1)
        if j + 1 < len(all_months):
            gap = rates[:, j + 1] - mean
            still = np.where(f > 0, gap > sd, np.where(f < 0, gap < -sd, False))
            followed = True
        else:
            still, followed = np.zeros(len(keys), bool), False
        for i in range(len(keys)):
            rows.append((i, j, average[i], f[i], bool(still[i]), followed))

    # The numpy rule must agree with the engine. Check every flag, and a sample of non-flags, against sazips.rules.
    checked = 0
    for i, j, average, f, _, _ in rows:
        if f != 0 or (i * 31 + j) % 97 == 0:
            v = rules.judge(series[keys[i]], all_months[j], first, minimum=0)
            want = 1 if v.status == rules.HIGH else -1 if v.status == rules.LOW else 0
            assert want == f, (keys[i], all_months[j], v.status, f)
            checked += 1

    average = np.array([r[2] for r in rows])
    flag = np.array([r[3] for r in rows])
    still = np.array([r[4] for r in rows])
    followed = np.array([r[5] for r in rows])
    n_months = len(judged)

    # Benchmark 1: nothing going on. Fourteen months drawn at a steady daily rate equal to the baseline average.
    def chance(sel, draws=40):
        lam = np.repeat(average[sel], draws)
        month_days = np.array([days[r[1] - 13:r[1] + 1] for r, s in zip(rows, sel) if s])
        month_days = np.repeat(month_days, draws, axis=0)
        mean_days = month_days[:, :12].mean(1, keepdims=True)
        sim = rng.poisson(lam[:, None] * month_days / mean_days) / month_days
        return np.abs(flags(sim[:, :12], sim[:, 12], sim[:, 13])).mean()

    # Benchmark 2: the real series with their months shuffled.
    shuffled_flags = np.zeros(len(rows))
    reps = 30
    for _ in range(reps):
        perm = rng.permuted(rates, axis=1)
        k = 0
        for j in judged:
            shuffled_flags[k:k + len(keys)] += np.abs(flags(perm[:, j - 13:j - 1], perm[:, j - 1], perm[:, j]))
            k += len(keys)
    shuffled_flags /= reps
    order = np.array([r[1] for r in rows]).argsort(kind="stable")   # rows are already grouped by month
    assert (order == np.arange(len(rows))).all()

    def line(sel):
        n = int(sel.sum())
        if n == 0:
            return None
        nf = int((flag[sel] != 0).sum())
        c = chance(sel) if n else 0.0
        s = float(shuffled_flags[sel].mean())
        follow = sel & (flag != 0) & followed
        return {
            "series_months": n, "series": len({rows[i][0] for i in np.flatnonzero(sel)}),
            "high": int((flag[sel] > 0).sum()), "low": int((flag[sel] < 0).sum()),
            "flags_a_month": nf / n_months, "chance_a_month": c * n / n_months, "shuffled_a_month": s * n / n_months,
            "per_1000": 1000 * nf / n, "chance_per_1000": 1000 * c, "shuffled_per_1000": 1000 * s,
            "held": int(still[follow].sum()), "followed": int(follow.sum()),
        }

    out = {"file": Path(path).stem, "series": len(keys), "months": n_months, "checked_against_engine": checked, "bins": [], "minimums": []}
    print(f"{Path(path).stem}: {len(keys):,} zip-and-type series, {n_months} months, {len(rows):,} series-months. "
          f"{checked:,} verdicts checked against the engine.\n")
    head = f"{'':>14} {'series':>7} {'ser-mo':>8} {'high':>5} {'low':>5} {'flags/mo':>9} {'chance/mo':>10} {'shuffled/mo':>12} {'x chance':>9} {'held':>10}"
    for title, groups, store in (
        ("By baseline average a month", [(f"{a:g} to {b:g}" if b < 1e9 else f"{a:g}+", (average >= a) & (average < b)) for a, b in zip(BINS, BINS[1:])], "bins"),
        ("With a minimum of", [(f"{m:g} or more", average >= m) for m in MINIMUMS], "minimums"),
    ):
        print(title); print(head)
        for label, sel in groups:
            r = line(sel)
            if not r:
                continue
            ratio = r["flags_a_month"] / r["chance_a_month"] if r["chance_a_month"] else float("inf")
            held = f"{r['held']}/{r['followed']}" if r["followed"] else "-"
            print(f"{label:>14} {r['series']:>7,} {r['series_months']:>8,} {r['high']:>5} {r['low']:>5} {r['flags_a_month']:>9.2f} "
                  f"{r['chance_a_month']:>10.2f} {r['shuffled_a_month']:>12.2f} {ratio:>9.1f} {held:>10}")
            out[store].append({"label": label, **r})
        print()

    # What a reader would see at the small end: the flags among series averaging under 10 a month.
    small = [(keys[r[0]], all_months[r[1]], r[2], r[3]) for r in rows if r[3] != 0 and r[2] < 10]
    print(f"Flags among series averaging under 10 a month: {len(small)}. A sample:")
    for (zip_code, kind), month, avg, f in small[:: max(1, len(small) // 12)][:12]:
        v = rules.judge(series[(zip_code, kind)], month, first, minimum=0)
        print(f"  {zip_code} {kind[:34]:<34} {month}: {v.this.count} and {v.last.count}, usual {v.this.usual_low} to {v.this.usual_high}  ({v.words}, averaged {avg:.1f})")

    # What a brief would have left: types at or above each minimum, per zip judged on the whole file.
    whole = defaultdict(lambda: defaultdict(int))
    for (zip_code, kind), s in series.items():
        for m, n in s.items():
            whole[zip_code][m] += n
    judged_zips = [z for z in sorted(whole) if rules.judge(whole[z], LAST_JUDGED, first).judged]
    j = index[LAST_JUDGED]
    last_average = counts[:, j - 13:j - 1].mean(1)
    last_flags = flags(rates[:, j - 13:j - 1], rates[:, j - 1], rates[:, j])
    print(f"\n{months.name(LAST_JUDGED)}, the {len(judged_zips)} zips judged on the whole file. Types at or above a minimum:")
    out["coverage"] = []
    for minimum in (10, 20, 30):
        per_zip = {z: 0 for z in judged_zips}
        flagged = 0
        for i, (zip_code, kind) in enumerate(keys):
            if zip_code in per_zip and last_average[i] >= minimum:
                per_zip[zip_code] += 1
                flagged += int(last_flags[i] != 0)
        n = sorted(per_zip.values())
        row = {"minimum": minimum, "median_types": float(np.median(n)), "fewest": n[0], "most": n[-1],
               "zips_with_none": sum(1 for x in n if x == 0), "flags": flagged}
        out["coverage"].append(row)
        print(f"  {minimum:>2} a month: median {row['median_types']:g} types a zip (from {row['fewest']} to {row['most']}), "
              f"{row['zips_with_none']} zips with none, {flagged} types flagged")
    Path("work/typetest").mkdir(parents=True, exist_ok=True)
    json.dump(out, open(f"work/typetest/{Path(path).stem}.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
