# How the type minimum and the citywide check were tested

Run on November 25, 2026, on the city's SAPD Offenses and SAPD Calls for Service files as they stood that day. Both questions had been open in the spec. The owner decided both the same day, and the decisions are at the end of each part.

## Part 1: how many a month before a type can be flagged

### The question

A brief breaks a zip's month down by type: thefts, assaults, fight calls. The flag rule was tested on whole zips. Run on a small type it flags things like "homicide: 1 and 1, usual 0 to 0". The test asked how many a month a type needs before a flag on it means something.

### What was tested

- **Series:** one zip and one type, such as thefts in 78216. Offenses use the city's 24 offense groups, which gives 1,230 series. Calls use the city's problem codes, which gives 8,165.
- **Rule:** the adopted rule, with no minimum at all.
- **Months judged:** January 2025 to October 2026, which is 22 months.
- **Size:** each series is sorted by its average a month over the 12 months of its usual range.
- **Benchmark:** the flags chance alone would give. Each series is replaced with made-up counts drawn at a steady rate equal to its own average, and the rule is run on those.
- **Do flags hold?** After a flag, is the series still more than one standard deviation out the next month, against the same 12 months? This is the measure the flag rule test used. Whole-zip flags held 68% of the time.

Every flag the test counts was checked against the rules engine.

### Results: offenses

By size of the series:

| Average a month | High | Low | Flags a month | By chance | Times chance | Still out next month |
| --- | --- | --- | --- | --- | --- | --- |
| 0 to 1 | 47 | 0 | 2.14 | 1.67 | 1.3 | 22% of 45 |
| 1 to 2 | 18 | 2 | 0.91 | 0.56 | 1.6 | 40% of 20 |
| 2 to 5 | 18 | 8 | 1.18 | 0.96 | 1.2 | 27% of 26 |
| 5 to 10 | 13 | 1 | 0.64 | 0.45 | 1.4 | 50% of 14 |
| 10 to 15 | 10 | 5 | 0.68 | 0.36 | 1.9 | 60% of 15 |
| 15 to 20 | 11 | 4 | 0.68 | 0.30 | 2.3 | 60% of 15 |
| 20 to 30 | 8 | 9 | 0.77 | 0.35 | 2.2 | 59% of 17 |
| 30 to 50 | 4 | 8 | 0.55 | 0.36 | 1.5 | 75% of 12 |
| 50 to 100 | 7 | 12 | 0.86 | 0.33 | 2.6 | 65% of 17 |
| 100 or more | 4 | 7 | 0.50 | 0.14 | 3.7 | 62% of 8 |

With a minimum:

| Minimum a month | High | Low | Flags a month | By chance | Times chance | Still out next month |
| --- | --- | --- | --- | --- | --- | --- |
| None | 140 | 56 | 8.91 | 5.47 | 1.6 | 45% of 189 |
| 5 | 57 | 46 | 4.68 | 2.22 | 2.1 | 61% of 98 |
| 10 | 44 | 45 | 4.05 | 1.76 | 2.3 | 63% of 84 |
| 20 | 23 | 36 | 2.68 | 1.12 | 2.4 | 65% of 54 |
| 30 | 15 | 27 | 1.91 | 0.85 | 2.2 | 68% of 37 |
| 50 | 11 | 19 | 1.36 | 0.42 | 3.3 | 64% of 25 |

### Results: calls

By size of the series:

| Average a month | High | Low | Flags a month | By chance | Times chance | Still out next month |
| --- | --- | --- | --- | --- | --- | --- |
| 0 to 1 | 541 | 0 | 24.59 | 9.04 | 2.7 | 45% of 513 |
| 1 to 2 | 140 | 9 | 6.77 | 4.94 | 1.4 | 49% of 143 |
| 2 to 5 | 191 | 40 | 10.50 | 7.16 | 1.5 | 46% of 223 |
| 5 to 10 | 124 | 42 | 7.55 | 5.48 | 1.4 | 46% of 161 |
| 10 to 15 | 77 | 36 | 5.14 | 2.84 | 1.8 | 44% of 108 |
| 15 to 20 | 40 | 16 | 2.55 | 1.70 | 1.5 | 52% of 56 |
| 20 to 30 | 64 | 43 | 4.86 | 2.09 | 2.3 | 50% of 106 |
| 30 to 50 | 45 | 38 | 3.77 | 1.99 | 1.9 | 64% of 76 |
| 50 to 100 | 68 | 52 | 5.45 | 2.11 | 2.6 | 63% of 116 |
| 100 or more | 112 | 72 | 8.36 | 1.91 | 4.4 | 69% of 178 |

With a minimum:

| Minimum a month | High | Low | Flags a month | By chance | Times chance | Still out next month |
| --- | --- | --- | --- | --- | --- | --- |
| None | 1,402 | 348 | 79.55 | 39.49 | 2.0 | 51% of 1,680 |
| 5 | 530 | 299 | 37.68 | 18.16 | 2.1 | 56% of 801 |
| 10 | 406 | 257 | 30.14 | 12.56 | 2.4 | 58% of 640 |
| 20 | 289 | 205 | 22.45 | 8.04 | 2.8 | 62% of 476 |
| 30 | 225 | 162 | 17.59 | 6.04 | 2.9 | 66% of 370 |
| 50 | 180 | 124 | 13.82 | 4.01 | 3.4 | 66% of 294 |

### What a brief has left

In October 2026, for the zips judged on the whole file:

| Minimum a month | Offense types a zip, median | Zips with none, of 51 | Call types a zip, median | Zips with none, of 64 |
| --- | --- | --- | --- | --- |
| 10 | 6 | 1 | 30 | 1 |
| 20 | 3 | 8 | 20.5 | 4 |
| 30 | 2 | 11 | 15 | 5 |

### What the results say

- **Under 10 a month, a flag is mostly noise.** Offense types there flag at 1.3 times chance and 30% of the flags hold (32 of 105). Call types hold 46% of the time (477 of 1,040).
- **The smallest call types look better than they are.** They flag at 2.7 times chance, but 225 of the 541 flags came from a type with no calls at all in its usual-range year, such as a call code the city had just started using. Any two months of use is then "unusually high".
- **Between 10 and 30 the two files disagree.** Offense flags hold 60% of the time (28 of 47). Call flags hold 48% (130 of 270), no better than under 10.
- **From 30 up, both files match whole-zip flags.** Offense flags hold 68% of the time (25 of 37) and call flags 66% (244 of 370). Whole-zip flags held 68%.
- **The cost is on the offense side.** At 30 a month a typical zip has two offense types that can be judged, and 11 of the 51 zips have none. Calls are less affected: a typical zip keeps 15 call types.

### Decided

**A type is judged only if it averages 30 or more a month in that zip, the same line as for a zip's offenses or its calls.** Below that it shows its count and its usual range, with no label, and is marked too few to judge.

One number covers every measure, so the methods page explains it once. A minimum of 10 would about double the offense flags and judge three times as many offense types in a typical zip. The cost is call flags that hold about half the time.

In the 78213 brief for October 2026 this changes two rows. Fight calls (19, usual 7 to 13) average 9.3 a month and major crashes (45, usual 17 to 41) average 29.1. Both had read "above"; both are now too few to judge.

## Part 2: what happens to zip flags when the whole city moves

### The question

The spec said to test the city total first and, if the whole city moved, to say so once. It left open whether a citywide move should change the zip flags themselves.

### What was tested

- **Data:** the counts by zip and month pinned in `tests/fixtures/counts-2026-11-25`.
- **Months judged:** January 2025 to October 2026.
- **Measured each month:** the city's own verdict, the zip flags on each side, how many were on the same side as the city, and the flags each zip would get if it were judged on its share of the city total in place of its own count.
- **One alternative:** in a month when the city is outside its usual range, a zip on the city's side keeps its flag only if its share of the city is flagged too. In words: it moved more than the city did.

### Results: offenses

| The city was | Months | Zip flags high | Zip flags low |
| --- | --- | --- | --- |
| Inside its usual range | 17 | 6 | 6 |
| Below its usual range | 3 | 0 | 5 |
| Unusually low | 2 | 0 | 8 |

- The city was below its range in January 2025, February 2025 and November 2025, and unusually low in December 2025 and January 2026. It was never above.
- Of the 25 zip flags, 13 came in those five months. All 13 were on the city's side.
- The city was below the same month a year earlier in 21 of the 22 months, by 8.2% on average. A usual range built from last year sits high for this one, which is why lows outnumber highs 19 to 6.
- Judged on share of the city, the flags are 11 high and 11 low. Eight of the 19 lows are also low by share, and five of the 6 highs are also high by share. The other six highs by share are zips whose own counts are not unusually high.
- Under the alternative, 14 of the 25 flags are kept and 11 are set aside. Months with no flag go from 9 to 12 and the worst month from 5 flags to 3. Two flags survive in months when the city was outside its range: one in December 2025 and one in January 2026.

### Results: calls

- The city was outside its range in one month of 22: below it in January 2026, with three zips unusually low.
- Of the 39 zip flags, 16 high and 23 low, those three are the only ones that came with a citywide move.
- Judged on share of the city, the flags are 37 high and 15 low.
- The city was below the same month a year earlier in 19 of the 22 months, by 2.2% on average.

### Decided

**The city is judged first, by the same rule. When it is outside its own usual range, the front page says so once, in the sentence under its headline. No zip's flag changes.**

- A zip is compared with its own past. That stays true in a month when the city moves, and its receipt stays one rule long.
- The alternative adds a second rule, and the site promises one.
- Judging by share has been tested twice. In the flag rule test its flags held 61% of the time against 68% for the adopted rule. Here it adds six highs for zips whose own counts are not unusually high.

A first draft of the sentence, for January 2026: "Citywide there were 10,409 offenses reported, unusually low against a usual 11,022 to 12,093. All five flagged zips were low along with the city." The engine reports which flagged zips are on the city's side (`flagged_with_city`), and whether sentences are templated is still open.

## Limits of these tests

- 22 months is short, and both tests use one snapshot of the city's files.
- Call types here are the city's raw problem codes. Briefs will group them under plain names, and that mapping is not written yet. A group is at least as large as its largest code, so more groups will clear 30 than codes do.
- "Holds" means still more than one standard deviation out the next month. It is a check on noise and says nothing about why a count moved.
- The city was only ever outside its range on the low side. Nothing here shows what a month looks like when the city runs high.

## Reproduce it

From the repository root. The first two commands fetch counts by zip, month and type into `data/types/`, which is not committed.

```
python scripts/fetch_type_counts.py offenses data/types/offenses.csv
python scripts/fetch_type_counts.py calls data/types/calls.csv
python scripts/category_minimum_test.py data/types/offenses.csv
python scripts/category_minimum_test.py data/types/calls.csv
python scripts/citywide_check_test.py tests/fixtures/counts-2026-11-25/offenses.csv
python scripts/citywide_check_test.py tests/fixtures/counts-2026-11-25/calls.csv
```

The worked examples are held as tests in `tests/test_worked_example.py`, under `TypesInOctober2026` and `WhenTheCityMoves`.
