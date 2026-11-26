"""Test how many timed calls an hour of the day needs before its typical wait can be shown.

    python scripts/fetch_call_tables.py 2025-11 2026-10 data/calls
    python scripts/hour_minimum_test.py data/calls/waits.csv 2025-11 2026-10

A brief charts the typical non-emergency wait for each hour of the day. An hour
with few timed calls gives a typical wait that jumps around, so it is left
blank. This asks where the line should sit, by two counts.

  blank     for each line tried, how many of the hour slots (zips with a wait,
            times 24 hours) are left blank, and how many zips get a full chart,
            a chart with gaps, or none

  off by    how far a typical wait from that many calls lands from the truth.
            The truth is taken from the slots with 600 timed calls or more.
            From each, random samples of the size tried are drawn without
            putting calls back, and each sample's median is set against the
            median of all the slot's calls.

Uses the standard library only. The draws are seeded, so the figures repeat.
Writes work/hourtest/result.json.
"""
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sazips import months, waits  # noqa: E402

LINES = (100, 75, 50, 30, 20)
TRUTH_FROM = 600   # timed calls a slot needs to stand in for the truth
DRAWS = 200        # samples from each such slot, at each size
SEED = 20261126


def at(sorted_values, share):
    return sorted_values[int(share * (len(sorted_values) - 1))]


def main():
    path, first, last = sys.argv[1], sys.argv[2], sys.argv[3]
    year = set(months.span(first, last))
    slots = {}   # (zip, hour) -> every non-emergency call in the months asked about
    for (zip_code, month, kind, hour), cell in waits.load(path).cells.items():
        if zip_code.isdigit() and month in year and kind == waits.NON_EMERGENCY:
            slots.setdefault((zip_code, hour), waits.Tally()).take(cell)
    timed = Counter()
    for (zip_code, hour), tally in slots.items():
        timed[zip_code] += tally.timed
    with_a_wait = sorted(zip_code for zip_code in timed if timed[zip_code] >= waits.ENOUGH)
    result = {"months": [first, last], "zips_with_calls": len(timed), "zips_with_a_wait": len(with_a_wait),
              "slots": len(with_a_wait) * 24, "lines": {}}
    print(f"{len(timed)} zips have calls, {len(with_a_wait)} have the {waits.ENOUGH} timed calls for a wait: {result['slots']} hour slots")

    print("\nline  blank slots   full chart  with gaps  no chart")
    for line in LINES:
        shown = {zip_code: sum(1 for hour in range(24) if (zip_code, hour) in slots and slots[(zip_code, hour)].timed >= line)
                 for zip_code in with_a_wait}
        full, none = sum(1 for n in shown.values() if n == 24), sum(1 for n in shown.values() if n == 0)
        blank = result["slots"] - sum(shown.values())
        result["lines"][line] = {"blank": blank, "full": full, "gaps": len(shown) - full - none, "none": none}
        print(f"{line:>4}  {blank:>5} ({100 * blank / result['slots']:>2.0f}%)  {full:>10}  {len(shown) - full - none:>9}  {none:>8}")

    truths = [(key, sorted(seconds for seconds, calls in tally.waited.items() for _ in range(calls)))
              for key, tally in sorted(slots.items()) if tally.timed >= TRUTH_FROM]
    middles = sorted(statistics.median(pool) / 60 for _, pool in truths)
    result["truth_slots"] = len(truths)
    result["truth_minutes"] = {"lowest": round(middles[0], 1), "middle": round(at(middles, 0.5), 1), "highest": round(middles[-1], 1)}
    print(f"\n{len(truths)} slots have {TRUTH_FROM} timed calls or more. Their typical waits run "
          f"{middles[0]:.0f} to {middles[-1]:.0f} minutes, {at(middles, 0.5):.0f} in the middle.")
    print("\ncalls  half within  8 in 10 within  9 in 10 within  off by over 5 min")
    for size in LINES:
        draw = random.Random(f"{SEED}-{size}")
        off = []
        for _, pool in truths:
            truth = statistics.median(pool)
            off += [abs(statistics.median(draw.sample(pool, size)) - truth) / 60 for _ in range(DRAWS)]
        off.sort()
        over = sum(1 for minutes in off if minutes > 5) / len(off)
        result["lines"][size]["off_by_minutes"] = {"half": round(at(off, 0.5), 1), "8_in_10": round(at(off, 0.8), 1), "9_in_10": round(at(off, 0.9), 1)}
        result["lines"][size]["over_5_minutes"] = round(over, 3)
        print(f"{size:>5}  {at(off, 0.5):>8.1f} min  {at(off, 0.8):>11.1f} min  {at(off, 0.9):>11.1f} min  {100 * over:>16.0f}%")

    out = Path("work/hourtest")
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
