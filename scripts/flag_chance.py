"""How often luck alone flags a zip under the adopted rule: the figure behind "about one zip every three months".

With nothing going on, a zip's counts are draws from one distribution. The rule flags it when this month and last
month are both outside the range of the 12 months before them, on the same side, and each at least two standard
deviations from their average. This draws many such runs and counts the flags. It needs numpy and no data.

    python scripts/flag_chance.py

docs/flag-rule-test.md records the result, and `methods.FLAGGED_BY_CHANCE` holds it for the methods page.
"""

import numpy as np

RUNS, MARGIN, ZIPS = 1_000_000, 2.0, 51
rng = np.random.default_rng(7)


def chance(draw) -> float:
    x = draw((RUNS, 14))
    before, last, this = x[:, :12], x[:, 12], x[:, 13]
    average, spread, low, high = before.mean(1), before.std(1, ddof=1), before.min(1), before.max(1)
    above = (last > high) & (this > high) & (last >= average + MARGIN * spread) & (this >= average + MARGIN * spread)
    below = (last < low) & (this < low) & (last <= average - MARGIN * spread) & (this <= average - MARGIN * spread)
    return float((above | below).mean())


print(f"{RUNS:,} runs of 14 months each, nothing going on. The chance that the rule flags a zip in a month:")
for name, draw in (("bell curve", lambda shape: rng.normal(0, 1, shape)),
                   ("counts averaging 60 a month", lambda shape: rng.poisson(60, shape).astype(float)),
                   ("counts averaging 250 a month", lambda shape: rng.poisson(250, shape).astype(float))):
    p = chance(draw)
    print(f"  {name:29s} {p:.4f}, 1 month in {1 / p:.0f}: {ZIPS * p:.2f} flags a month among {ZIPS} zips, one zip every {1 / (ZIPS * p):.1f} months")
