"""The rule on made-up series, one behavior at a time."""

import unittest
from fractions import Fraction

from sazips import months, rules

FIRST = "2023-01"
MONTH = "2026-10"   # judged month; last month is 2026-09; the usual range is 2025-09 to 2026-08


def series(per_day_base, last=None, this=None, base=None):
    """A series with the same count per day every month, then overrides.

    `base` maps a month to a per-day value, `last` and `this` are per-day values
    for September and October 2026.
    """
    out = {}
    for m in months.span(FIRST, MONTH):
        out[m] = per_day_base * months.days_in(m)
    for m, value in (base or {}).items():
        out[m] = value * months.days_in(m)
    if last is not None:
        out["2026-09"] = last * 30
    if this is not None:
        out[MONTH] = this * 31
    return out


# A baseline that runs from 8 to 12 a day: ten months at 10, one at 8, one at 12.
SPREAD = {"2025-11": 8, "2026-03": 12}


def judge(s, month=MONTH, **options):
    return rules.judge(s, month, FIRST, **options)


class Sides(unittest.TestCase):
    def test_flat_series_is_inside(self):
        v = judge(series(10))
        self.assertEqual((v.status, v.words), (rules.INSIDE, "inside its usual range"))
        self.assertFalse(v.flagged or v.outside)

    def test_touching_the_edge_of_the_range_is_inside(self):
        self.assertEqual(judge(series(10, base=SPREAD, this=12)).status, rules.INSIDE)
        self.assertEqual(judge(series(10, base=SPREAD, this=8)).status, rules.INSIDE)

    def test_one_month_outside_is_above_or_below_and_not_flagged(self):
        high = judge(series(10, base=SPREAD, this=20))
        self.assertEqual((high.status, high.words, high.flagged, high.outside),
                         (rules.ABOVE, "above its usual range", False, True))
        self.assertEqual(judge(series(10, base=SPREAD, this=2)).status, rules.BELOW)

    def test_months_are_compared_per_day(self):
        # At the same daily rate, February has fewer offenses than every longer month.
        # Counted whole, it would sit below them. Counted per day, it is inside.
        v = rules.judge(series(10), "2026-02", FIRST)
        longer = [count for month, count in v.baseline if months.days_in(month) > 28]
        self.assertLess(v.this.count, min(longer))
        self.assertEqual(v.status, rules.INSIDE)
        self.assertEqual((v.this.usual_low, v.this.usual_high), (280, 280))


class TwoMonthsRunning(unittest.TestCase):
    def test_two_months_far_above_is_unusually_high(self):
        v = judge(series(10, base=SPREAD, last=20, this=20))
        self.assertEqual((v.status, v.words, v.flagged), (rules.HIGH, "unusually high", True))

    def test_two_months_far_below_is_unusually_low(self):
        v = judge(series(10, base=SPREAD, last=2, this=2))
        self.assertEqual((v.status, v.words), (rules.LOW, "unusually low"))

    def test_last_month_inside_means_no_flag(self):
        self.assertEqual(judge(series(10, base=SPREAD, last=10, this=20)).status, rules.ABOVE)

    def test_opposite_sides_mean_no_flag(self):
        self.assertEqual(judge(series(10, base=SPREAD, last=2, this=20)).status, rules.ABOVE)
        self.assertEqual(judge(series(10, base=SPREAD, last=20, this=2)).status, rules.BELOW)

    def test_both_outside_but_one_without_the_margin_means_no_flag(self):
        # A baseline that swings from 4 to 16 a day puts the high flag line at 17.2, above the top of the
        # range. So 16.5 a day is outside the range and still short of the line.
        wide = {"2025-09": 4, "2025-10": 16, "2025-11": 4, "2025-12": 16}
        barely = judge(series(10, base=wide, last=16.5, this=30))
        self.assertTrue(barely.last.side == rules.ABOVE and not barely.last.wide)
        self.assertTrue(barely.this.wide)
        self.assertEqual(barely.status, rules.ABOVE)
        self.assertEqual(judge(series(10, base=wide, last=30, this=30)).status, rules.HIGH)

    def test_the_standard_deviation_is_the_sample_form(self):
        # Baseline: eleven months at 10 a day and one at 12. Average 10 1/6.
        # Sample form (divide by 11): deviation 0.577, flag line 11.321.
        # Population form (divide by 12): deviation 0.553, flag line 11.272.
        # 12.3 a day is outside the range either way; the forms would only differ on the margin,
        # so pin the line itself.
        v = judge(series(10, base={"2026-03": 12}, last=12.3, this=12.3))
        self.assertAlmostEqual(v.spread_per_day, 0.57735, places=5)
        self.assertAlmostEqual(v.this.flag_high / 31, 10 + 1 / 6 + 2 * 0.57735, places=4)

    def test_margin_is_met_exactly_at_two_deviations(self):
        # Baseline of six months at 9 and six at 11: average 10, sample variance 12/11.
        # The high flag line is 10 + 2 * sqrt(12/11) = 12.089 a day, which is 374.8 in October.
        # No whole count lands on the line, so check the counts on either side of it.
        base = {m: (9 if i % 2 else 11) for i, m in enumerate(months.span("2025-09", "2026-08"))}
        s = series(10, base=base, last=13)
        s[MONTH] = 375
        over = judge(s)
        self.assertAlmostEqual(over.this.flag_high, 374.76, places=2)
        self.assertEqual(over.status, rules.HIGH)
        s[MONTH] = 374
        self.assertEqual(judge(s).status, rules.ABOVE)


class TooFew(unittest.TestCase):
    """Under 30 a month a measure is small. It is called out only when luck could not explain the change."""

    def flat(self, count, last, this):
        s = {m: count for m in months.span(FIRST, MONTH)}
        s["2026-09"], s[MONTH] = last, this
        return judge(s)

    def test_a_small_measure_inside_its_range_is_too_few_to_judge(self):
        v = self.flat(20, 20, 20)
        self.assertEqual((v.status, v.words, v.judged, v.flagged, v.small), (rules.FEW, "too few to judge", False, False, True))
        # Its range is still shown: 20 in the longest months, and 20 in a 28-day month is 22 at October's length.
        self.assertEqual((v.this.usual_low, v.this.usual_high), (20, 22))
        self.assertIsNone(v.this.by_chance)   # inside the range, so there is nothing to ask of chance

    def test_outside_its_range_by_no_more_than_luck_could_explain_is_still_too_few(self):
        v = self.flat(20, 20, 30)
        self.assertEqual((v.status, v.this.side), (rules.FEW, rules.ABOVE))
        self.assertTrue(Fraction(1, 30) < v.this.by_chance < Fraction(1, 28))   # luck does this 1 time in 29

    def test_a_jump_too_big_for_luck_is_called_out_for_one_month(self):
        v = self.flat(20, 20, 45)
        self.assertEqual((v.status, v.words, v.judged, v.flagged), (rules.ABOVE, "above its usual range", True, False))
        self.assertLess(v.this.by_chance, rules.CHANCE)

    def test_two_such_months_running_are_unusually_high(self):
        v = self.flat(20, 90, 90)
        self.assertEqual((v.status, v.words, v.flagged), (rules.HIGH, "unusually high", True))

    def test_one_such_month_after_one_that_luck_could_explain_is_not_a_flag(self):
        v = self.flat(20, 30, 90)   # September is outside and two standard deviations out, but luck could do it
        self.assertEqual((v.last.side, v.last.wide, v.status), (rules.ABOVE, True, rules.ABOVE))

    def test_the_low_side_works_the_same_way(self):
        self.assertEqual(self.flat(20, 20, 9).status, rules.FEW)         # luck does this 1 time in 192
        self.assertEqual(self.flat(20, 20, 5).status, rules.BELOW)
        self.assertEqual(self.flat(20, 4, 5).status, rules.LOW)

    def test_the_owners_example_twenty_where_there_were_none(self):
        self.assertEqual(self.flat(0, 0, 20).words, "above its usual range")
        self.assertEqual(self.flat(0, 20, 20).words, "unusually high")

    def test_one_where_there_were_none_is_luck_one_time_in_thirteen(self):
        v = self.flat(0, 0, 1)
        self.assertEqual((v.status, v.this.by_chance), (rules.FEW, Fraction(31, 396)))   # October's 31 days of the 396 with the 12 months before
        self.assertEqual(self.flat(0, 1, 1).status, rules.FEW)

    def test_the_chance_check_is_exact(self):
        # Four reports in all, each landing in a 31-day month with chance 31 in 396: all four, or at least three of them.
        self.assertEqual(rules.by_chance(4, 31, 0, 365, rules.ABOVE), Fraction(31, 396) ** 4)
        self.assertEqual(rules.by_chance(3, 31, 1, 365, rules.ABOVE), Fraction(31, 396) ** 4 + 4 * Fraction(31, 396) ** 3 * Fraction(365, 396))
        # None of 240 landing here.
        self.assertEqual(rules.by_chance(0, 31, 240, 365, rules.BELOW), Fraction(365, 396) ** 240)

    def test_at_thirty_or_more_chance_is_not_asked(self):
        v = self.flat(30, 36, 36)
        self.assertEqual((v.small, v.this.by_chance, v.last.by_chance), (False, None, None))
        # Luck alone puts 36 where 30 is usual 1 time in 5. At 30 or more the flag stands as it always did:
        # the check would drop slow, steady changes that last (docs/small-numbers-test.md).
        self.assertEqual(v.status, rules.HIGH)
        self.assertGreater(rules.by_chance(36, 31, 360, 365, rules.ABOVE), Fraction(1, 6))

    def test_exactly_thirty_a_month_is_judged(self):
        s = {m: 30 for m in months.span(FIRST, MONTH)}
        self.assertTrue(judge(s).judged)
        s["2026-08"] = 29
        self.assertFalse(judge(s).judged)

    def test_the_minimum_can_be_set_for_another_kind_of_measure(self):
        s = {m: 20 for m in months.span(FIRST, MONTH)}
        self.assertTrue(judge(s, minimum=10).judged)

    def test_missing_months_count_as_zero(self):
        s = {m: 40 for m in months.span(FIRST, MONTH) if m != "2026-01"}
        v = judge(s)
        self.assertEqual(dict(v.baseline)["2026-01"], 0)
        self.assertEqual(v.this.usual_low, 0)


class WhatThePageShows(unittest.TestCase):
    def test_the_range_is_shown_for_a_month_this_long_and_rounded_inward(self):
        # Lowest month: 400 in a 30-day month (13.33 a day). Highest: 500 in a 28-day month (17.86 a day).
        s = {m: 15 * months.days_in(m) for m in months.span(FIRST, MONTH)}
        s["2025-11"], s["2026-02"] = 400, 500
        v = judge(s)
        self.assertEqual((v.this.usual_low, v.this.usual_high), (414, 553))   # 413.33 up, 553.57 down
        self.assertEqual((v.last.usual_low, v.last.usual_high), (400, 535))   # 400 exactly, 535.71 down

    def test_baseline_is_the_twelve_months_before_last_month(self):
        v = judge(series(10))
        self.assertEqual([m for m, _ in v.baseline], months.span("2025-09", "2026-08"))
        self.assertEqual((v.this.month, v.last.month), ("2026-10", "2026-09"))

    def test_change_from_a_year_ago(self):
        s = series(10)
        s["2025-10"], s[MONTH] = 400, 300
        v = judge(s)
        self.assertEqual((v.year_ago, v.change_from_year_ago), (400, -25.0))
        s["2025-10"] = 0
        self.assertIsNone(judge(s).change_from_year_ago)


class History(unittest.TestCase):
    def test_first_month_that_can_be_judged_has_thirteen_months_behind_it(self):
        s = series(10)
        self.assertTrue(rules.judge(s, "2024-02", FIRST).judged)
        with self.assertRaises(rules.NotEnoughHistory):
            rules.judge(s, "2024-01", FIRST)


if __name__ == "__main__":
    unittest.main()
