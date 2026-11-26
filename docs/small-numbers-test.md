# How small numbers were tested

Run on November 26, 2026, on the city's SAPD Offenses and SAPD Calls for Service files as pulled November 25. The owner decided the same day, and the decision is at the end.

## The question

A zip, or a type within a zip, that averaged under 30 a month was "too few to judge". The line kept the flag rule from calling 1 and 1 unusual where there are usually none. The owner asked whether it should be a limit at all: if there were no vehicle thefts last month and 20 this month, would that not be unusual? Under the flat line it was "too few to judge".

## What was tested

One condition is added to the rule for a measure under 30 a month, and the flat minimum is dropped.

- **The chance check.** A month counts as outside its usual range only if luck alone would put a count that far out less than 1 time in N. Take the month's count and the 12 baseline months' counts together. Had the rate not changed, each of those reports would fall in this month with a chance equal to the month's share of the days. The check asks how often as many as this, or as few, would fall here. It is exact, and N is the only number to choose.
- **By that check:** one where there were none comes by luck 1 time in 13. Four where there were none, 1 time in 26,628. Twenty where there were none, never.
- **Everything else is the adopted rule.** A month must still be outside the range. A flag still takes two months running on the same side, each two standard deviations from the average.
- **Series:** one zip and one type, 1,230 for offenses and 8,165 for calls, and the whole zips, 67 and 77.
- **Months judged:** January 2025 to October 2026, which is 22 months.
- **N tried:** 100, 1,000 and 10,000.
- **Benchmarks,** as in the earlier tests. Chance: made-up series with nothing going on, at each series' own steady rate. Shuffled: the real series with their months in random order.
- **Does it last?** The month after, is the series outside the same side of the same usual range?

The engine's rule was checked against the test's own arithmetic on 10,042 verdicts: everything either calls out, and a sample of the rest.

## Results: kinds of call

Two months running, "unusually high" or "unusually low", among kinds under 30 a month. Today's rule at 30 or more is the last row, for comparison.

| Rule | Called out | A month | By chance | Shuffled | Still outside the next month |
| --- | --- | --- | --- | --- | --- |
| Under 30, no minimum and no chance check | 1,363 | 62.0 | 33.0 | 38.0 | 34% of 1,310 |
| Under 30, chance check at 1 in 100 | 398 | 18.1 | 0.5 | 7.0 | 50% of 385 |
| **Under 30, chance check at 1 in 1,000** | 217 | 9.9 | 0.0 | 2.7 | 60% of 208 |
| Under 30, chance check at 1 in 10,000 | 146 | 6.6 | 0.0 | 1.7 | 61% of 140 |
| 30 or more, today's rule | 387 | 17.6 | 6.0 | 6.1 | 51% of 370 |

One month, "above" or "below its usual range":

| Rule | Called out | A month | By chance | Shuffled | Still outside the next month |
| --- | --- | --- | --- | --- | --- |
| Under 30, no minimum and no chance check | 12,693 | 577.0 | 532.5 | 567.6 | 17% of 12,187 |
| Under 30, chance check at 1 in 100 | 3,085 | 140.2 | 40.2 | 162.3 | 23% of 2,954 |
| **Under 30, chance check at 1 in 1,000** | 1,114 | 50.6 | 3.4 | 63.3 | 31% of 1,072 |
| Under 30, chance check at 1 in 10,000 | 591 | 26.9 | 0.3 | 33.1 | 39% of 572 |
| 30 or more, today's rule | 3,215 | 146.1 | 128.8 | 129.4 | 30% of 3,095 |

- **With no check, small kinds are noise.** Nearly as many are called out as chance alone gives, and a third last. That is why the flat line was there.
- **With the check at 1 in 1,000, the two-month call-outs on small kinds last more often than today's on large ones:** 60% against 51%. They come 3.6 times as often as in shuffled series, against 2.9 times.
- **The one-month call-outs last as often as today's on large kinds:** 31% against 30%. About 7% of them are what luck alone would give. At 1 in 100 it is 29%.
- **The shuffled column means little for one month.** A spike is still a spike when the months are shuffled.
- **The gain is mostly in kinds that were near zero.** By size, the two-month call-outs at 1 in 1,000:

| Average a month | Called out | Shuffled | Still outside the next month |
| --- | --- | --- | --- |
| 0 to 1 | 100 | 10.9 | 73% of 95 |
| 1 to 2 | 23 | 3.6 | 74% of 23 |
| 2 to 5 | 24 | 10.7 | 48% of 23 |
| 5 to 10 | 16 | 12.0 | 25% of 16 |
| 10 to 15 | 22 | 6.9 | 40% of 20 |
| 15 to 20 | 9 | 5.5 | 44% of 9 |
| 20 to 30 | 23 | 9.9 | 50% of 22 |

Between 5 and 20 a month the call-outs are fewer, and last less often, than at either end. They are still real jumps by the chance check. They are less often the start of something.

## Results: types of offense

| Rule | Two months running | Shuffled | One month | By chance | Still outside the next month |
| --- | --- | --- | --- | --- | --- |
| Under 30, no minimum and no chance check | 154 | 111 | 1,824 | 1,609 | 16% of 1,743 |
| Under 30, chance check at 1 in 100 | 18 | 14 | 338 | 116 | 20% of 322 |
| **Under 30, chance check at 1 in 1,000** | 3 | 5 | 79 | 10 | 30% of 76 |
| Under 30, chance check at 1 in 10,000 | 2 | 3 | 24 | 1 | 35% of 23 |
| 30 or more, today's rule | 42 | 17 | 406 | 370 | 28% of 388 |

The last column is for the one-month call-outs. Small types of offense rarely have two months that extreme: 3 in 22 months across the city, no more than shuffling gives. The check does no harm there and adds little. The one-month call-outs behave as they do for calls.

## Results: whole zips

A zip under 30 a month is almost never called out at 1 in 1,000: 4 zip-months in 22, all for one month, and none flagged.

| | Month | Zip | Count | Usual |
| --- | --- | --- | --- | --- |
| Offenses | June 2025 | 78264 | 18 | 2 to 9 |
| Offenses | September 2026 | 78241 | 4 | 0 to 1 |
| Calls | October 2025 | 78279 | 10 | 0 to 5 |
| Calls | September 2026 | 78261 | 1 | 6 to 21 |

October 2026 is unchanged: 51 zips judged, 16 too few to judge, 3 flagged.

## Why the check is not applied at 30 or more

It was tried there too, and it takes away flags that last.

| Whole zips, reported crime, 30 or more a month | Flags in 22 months | Still outside the next month |
| --- | --- | --- |
| Today's rule | 25 | 10 of 22 |
| With the check at 1 in 100 | 16 | 3 of 13 |
| With the check at 1 in 1,000 | 9 | 2 of 6 |

The 16 flags the check would drop at 1 in 1,000 lasted 8 times in 16. The 9 it would keep lasted 2 times in 6. What it drops are slow, steady changes: each month only a little past the range, month after month. The two-month rule is built to catch those, and a test of one month against luck is not. For kinds of call at 30 or more it would drop 182 of 387 flags, and for types of offense 32 of 42.

## What a brief gains

Across the 77 zips with calls, the rule adds on average 0.13 "unusually high" or "unusually low" and 0.66 "above" or "below its usual range" to a zip's kinds of call each month. Today's rule on the larger kinds gives 0.23 and 1.90. For types of offense it adds 0.002 and 0.05.

Cases it would have caught:

- 78213, April 2026: vehicle break-in calls, usually 14 to 38, came in at 50.
- 78239, October 2026: fight calls, usually 0 to 2, came in at 7.
- 78235, October 2026: thefts, usually 9 to 36, came in at 44. Luck does that 1 time in 713,685. The zip is flagged unusually high, and its receipt had nothing to say about types, because none averages 30 a month. It now names theft.

Cases it leaves alone, as before:

- 78213, October 2026: fight calls at 19 against a usual 7 to 13, and major crashes at 45 against 17 to 41. Luck does each about 1 time in 140.
- 78235, October 2026: vehicle thefts at 9 against a usual 1 to 7. Luck does that 1 time in 48.

## The decision

Decided by the owner on November 26, 2026:

- **At 30 or more a month, the rule is unchanged.**
- **Under 30 a month, a measure is judged by the same rule plus the chance check at 1 in 1,000.** When it clears the check it is called out in the site's usual words: "above" or "below its usual range" for one month, "unusually high" or "unusually low" for two. When it does not, it stays "too few to judge", and its count and usual range are shown with no label.
- **Every kind of offense or call the city defines is judged this way.** No kinds are grouped by hand.

## To run it again

    python scripts/fetch_type_counts.py offenses data/types/offenses.csv
    python scripts/fetch_type_counts.py calls data/types/calls.csv
    python scripts/beyond_chance_test.py data/types/offenses.csv
    python scripts/beyond_chance_test.py data/types/calls.csv

Needs numpy and scipy. The draws are seeded.
