# How the hourly minimum was tested

Run on November 26, 2026, on the city's SAPD Calls for Service file as pulled November 25: the 12 months from November 2025 to October 2026, 1.67 million calls.

## The question

A brief charts the typical non-emergency wait for each hour of the day. An hour with few timed calls gives a typical wait that jumps around, so it is left blank and marked as too few. The line had been 100 timed calls, carried over from the line for a zip's wait as a whole. That number was a starting value and had never been tested. The owner asked where it came from, and whether it would leave many hours blank.

## What was tested

- **Slots:** one zip and one hour of the day. 63 zips have the 100 timed calls for a wait at all, which makes 1,512 slots.
- **Blank:** for each line tried, how many slots fall under it, and how many zips get a full chart, a chart with gaps, or no chart.
- **Off by:** how far a typical wait from that many calls lands from the truth. The truth is taken from the 550 slots with 600 timed calls or more. Their typical waits run 8 to 58 minutes, with 18 in the middle. From each slot, 200 random samples of the size tried are drawn, and each sample's median is set against the median of all the slot's calls.

## What it found

| Line | Blank slots | Full chart | Chart with gaps | No chart |
| --- | --- | --- | --- | --- |
| 100 | 300 of 1,512, 20% | 39 zips | 16 | 8 |
| 75 | 228, 15% | 46 | 13 | 4 |
| 50 | 172, 11% | 47 | 13 | 3 |
| 30 | 100, 7% | 54 | 7 | 2 |
| 20 | 62, 4% | 56 | 6 | 1 |

| Calls | Half the time within | 8 in 10 within | 9 in 10 within | Off by over 5 minutes |
| --- | --- | --- | --- | --- |
| 100 | 1.2 min | 2.5 min | 3.7 min | 6% |
| 75 | 1.4 min | 3.0 min | 4.4 min | 8% |
| 50 | 1.7 min | 3.7 min | 5.4 min | 11% |
| 30 | 2.2 min | 4.8 min | 7.1 min | 18% |
| 20 | 2.7 min | 5.9 min | 8.8 min | 25% |

- At 100, 1 slot in 5 is blank and 8 zips with a wait get no chart at all.
- At 50, the blanks nearly halve and 3 zips get no chart. A typical wait is off by about a minute and a half more than at 100.
- At 30, nearly 1 hour in 5 is off by more than 5 minutes. The sentence under the chart names the slowest hour, and an error that size can name the wrong one.

## The decision

Decided by the owner on November 26, 2026: **an hour of the day is given its typical wait from 50 timed calls.** The line for a zip's wait as a whole, and for its emergency calls, stays at 100. That line leaves out 11 of the 74 zips with calls, and it has not been tested the same way.

In 78239 this shows 20 of the 24 hours where 100 showed 13. Only 3 am to 6 am stay blank, with 35 to 49 timed calls each. 78213 has at least 260 timed calls in every hour and does not change.

## To run it again

    python scripts/fetch_call_tables.py 2025-11 2026-10 data/calls
    python scripts/hour_minimum_test.py data/calls/waits.csv 2025-11 2026-10

The draws are seeded, so the same table gives the same figures.
