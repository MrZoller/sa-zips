# How the flag rule was tested

Run on November 24, 2026, on the city's SAPD Offenses file as it stood that day.

## The question

The front page says which zips had an unusual month. The first rule called a month unusual when its count fell outside the range of the prior 12 months and sat at least two standard deviations from their average. The test asked whether that rule flags real changes or ordinary noise.

## What was tested

- **Data:** offenses reported, by zip and month.
- **Zips:** the 51 that average 30 or more offenses a month.
- **Months judged:** January 2025 to October 2026, which is 22 months.
- **Benchmark:** the number of flags that chance alone would give with nothing going on. This comes from a simulation of 12 earlier months and one or two new ones drawn from the same distribution.
- **Do flags hold?** After a flag, the test checks whether the zip is still more than one standard deviation out the next month, measured against the same 12 months.

## Results

Flags a month among the 51 zips, set against chance.

| Rule | High | Low | Flags a month | By chance | Months with no flag | Worst month | Still out next month |
| --- | --- | --- | --- | --- | --- | --- | --- |
| One month, raw counts, 2 SD (the first rule) | 24 | 63 | 4.0 | 3.9 | 1 | 14 | not measured |
| One month, per day, 2 SD | 29 | 63 | 4.2 | 3.9 | 2 | 11 | 57% of 86 |
| One month, per day, 2.5 SD | 16 | 31 | 2.1 | 1.8 | 4 | 7 | 58% of 45 |
| One month, per day, 3 SD | 6 | 14 | 0.9 | 0.8 | 10 | 3 | 79% of 19 |
| Against the city when the city itself is flagged | 39 | 45 | 3.8 | 3.9 | 2 | 8 | 54% of 78 |
| Against the city always, 2 SD | 58 | 45 | 4.7 | 3.9 | 1 | 9 | 50% of 100 |
| **Two months running, per day, 2 SD (adopted)** | **6** | **19** | **1.1** | **0.3** | **9** | **5** | **68% of 22** |
| Two months running, per day, 1.5 SD | 9 | 41 | 2.3 | 0.8 | 3 | 8 | 65% of 46 |
| Two months running, against the city, 2 SD | 11 | 11 | 1.0 | 0.3 | 8 | 4 | 61% of 18 |
| Two months outside the range, no other test | 10 | 55 | 3.0 | 1.1 | not counted | 10 | 60% |
| One month outside the range, no other test | not counted | not counted | 8.1 | 7.8 | not counted | not counted | not measured |

SD means standard deviations, in the sample form that divides by 11. "Against the city" judges a zip's share of the city total in place of its own count.

## What the results say

- **One-month rules flag at the rate of chance.** Every one-month rule lands within a few tenths of its benchmark, whatever the threshold. A stricter threshold makes flags rarer without making them mean more.
- **Counting per day fixes February and nothing else.** February 2025 drops from 14 unusually low zips to 3. The bunching then moves to 31-day winter months, and January 2026 rises from 8 to 11.
- **Two months running beats chance by about three to one.** It gives 1.1 flags a month against 0.3. Of the 22 flags that could be followed, 15 were still well outside average the next month.
- **By chance, the adopted rule flags a zip in about 1 month in 150.** A million simulated runs with nothing going on put it at 1 in 150 to 1 in 153, whether the counts were drawn from a bell curve or as counts averaging 60 or 250 a month. Among 51 zips that is the 0.3 flags a month above, or one zip every three months, which is what the methods page says. The page divides 150 by the zips judged that month.
- **The flags are not empty even under the old rule.** After an unusually high month under the one-month, per-day rule, 41% of zips were still more than one standard deviation above average the next month, against 10% otherwise. After a low month it was 64% against 25%. The trouble is that a reader cannot tell the real ones from the rest.
- **Lows outnumber highs.** Under the adopted rule it is 19 to 6, because reported crime citywide has been falling. The citywide check exists for the months when the whole city dips.

## The rule adopted

- Months are compared per day.
- The usual range is the lowest and highest of the 12 months before last month.
- A zip is unusually high or unusually low when this month and last month are both outside that range, on the same side, and each is at least two standard deviations from that 12-month average.
- One month outside the range reads "above" or "below" its usual range and is not flagged.
- The city total is tested by the same rule first.

Under this rule 9 of the 22 months flag nothing, so the front page needs a version for a quiet month. October 2026 flags three zips: 78235 high, and 78216 and 78240 low.

## How a page shows the range

Pages show monthly totals, not daily rates. The usual range is scaled to the length of the month on the page: the low end is rounded up and the high end is rounded down, so a count is inside the printed range exactly when its daily rate is inside the real one.

## Limits of this test

- It covers offenses only. Calls were not tested.
- It uses one snapshot of the city's file. The latest months may still be revised, and only saved monthly snapshots will show by how much.
- 22 months is short. Under the adopted rule there are only 25 flags to study.
- 78235's high flag in October 2026 rests on a September count of 62 against a line of 61.6. A single revised record would remove it.

## Reproduce it

From the repository root, after fetching `data/off/off_all.json` as the README describes:

```
python scripts/flag_test.py     # the first rule, per day, and against the city
python scripts/flag_null.py     # the chance benchmark and whether flags hold
python scripts/flag_fixes.py    # stricter thresholds, two months running, and the city switch
python scripts/quiet.py 2026-07 # month by month under the adopted rule, with detail for one month
python scripts/flag_chance.py   # how often luck alone flags a zip under the adopted rule; needs no data
```
