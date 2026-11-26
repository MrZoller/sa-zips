"""The wait table and the figures read from it, on made-up calls small enough to check by hand."""

import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from sazips import waits


def tally(*seconds):
    out = waits.Tally()
    for value in seconds:
        out.add(value)
    return out


def call(zip_code, stamp, seconds, kind="Non-Emergency"):
    """A made-up call with the city's field names."""
    return {"Postal_Code": zip_code, "Response_Date": stamp, "Type": kind, "Seconds": seconds}


class WhatCountsAsAWait(unittest.TestCase):
    def test_under_four_seconds_an_officer_started_the_call(self):
        got = tally(0, 3, 4, 600)
        self.assertEqual((got.timed, got.by_officer, got.no_arrival, got.calls), (2, 2, 0, 4))

    def test_a_call_with_no_arrival_is_counted_and_has_no_wait(self):
        got = tally(None, None, 600)
        self.assertEqual((got.timed, got.no_arrival, got.calls), (1, 2, 3))

    def test_more_than_an_hour_is_more_than_3600_seconds(self):
        self.assertEqual(tally(3599, 3600, 3601, 7200).over(waits.AN_HOUR), 2)

    def test_the_citys_seconds_are_whole_numbers(self):
        self.assertEqual(waits.seconds_of("2492.0"), 2492)
        self.assertIsNone(waits.seconds_of(None))
        self.assertIsNone(waits.seconds_of(""))
        with self.assertRaises(ValueError):
            waits.seconds_of("12.5")


class Percentiles(unittest.TestCase):
    def test_the_median_of_an_odd_number_is_the_middle_wait(self):
        self.assertEqual(tally(10, 20, 90).percentile(1, 2), 20)

    def test_the_median_of_an_even_number_is_halfway_between_the_middle_two(self):
        self.assertEqual(tally(10, 20, 30, 40).percentile(1, 2), 25)

    def test_between_two_waits_the_mark_is_taken_that_far_between(self):
        # Four waits: the 90th percentile sits 0.7 of the way from the third to the fourth.
        self.assertEqual(tally(10, 20, 30, 40).percentile(9, 10), 37)
        self.assertEqual(tally(10, 20, 30, 45).percentile(3, 4), Fraction(135, 4))

    def test_calls_with_the_same_wait_each_hold_a_place(self):
        got = waits.Tally()
        got.add(60, 5)
        got.add(600, 1)
        self.assertEqual(got.percentile(1, 2), 60)
        self.assertEqual(got.percentile(9, 10), 330)

    def test_the_answer_is_given_to_the_nearest_second_halves_up(self):
        self.assertEqual(waits.whole(Fraction(2083, 2)), 1042)   # 1041.5, the 78213 median
        self.assertEqual(waits.whole(Fraction(40717, 10)), 4072)
        self.assertEqual(waits.whole(Fraction(10414, 10)), 1041)

    def test_the_order_calls_arrive_in_does_not_matter(self):
        self.assertEqual(tally(40, 10, 30, 20).percentile(9, 10), tally(10, 20, 30, 40).percentile(9, 10))


class EnoughToSay(unittest.TestCase):
    def test_under_100_timed_calls_no_wait_is_given(self):
        got = waits.read(tally(*range(100, 199)))
        self.assertEqual((got.timed, got.enough, got.median, got.nine_in_ten, got.over_an_hour), (99, False, None, None, None))

    def test_at_100_it_is(self):
        got = waits.read(tally(*range(100, 200)))
        self.assertEqual((got.timed, got.enough, got.median, got.three_in_four, got.nine_in_ten, got.over_an_hour),
                         (100, True, 150, 174, 189, 0))   # 149.5, 174.25 and 189.1, each to the nearest second

    def test_untimed_calls_do_not_count_toward_the_100(self):
        self.assertFalse(waits.read(tally(*([None] * 500), *range(100, 150))).enough)

    def test_an_hour_of_the_day_is_given_its_wait_from_50(self):
        few, enough = waits.read(tally(*range(100, 149)), waits.ENOUGH_IN_AN_HOUR), waits.read(tally(*range(100, 150)), waits.ENOUGH_IN_AN_HOUR)
        self.assertEqual((few.timed, few.enough, few.median, few.needed), (49, False, None, 50))
        self.assertEqual((enough.timed, enough.enough, enough.median), (50, True, 125))   # 124.5, to the nearest second

    def test_a_table_reads_the_whole_day_at_100_and_each_hour_at_50(self):
        table = waits.Waits()
        for n in range(60):
            table.add("78201", "2026-10", "Non-Emergency", 13, 600 + n)
        got = table.waited(["2026-10"], ["78201"])
        self.assertEqual((got.non_emergency.timed, got.non_emergency.median, got.non_emergency.needed), (60, None, 100))
        self.assertEqual((got.by_hour[13].median, got.by_hour[13].needed, got.by_hour[14].median), (630, 50, None))


class TheTable(unittest.TestCase):
    def setUp(self):
        self.table = waits.count([
            call("78201", "2026-10-01 13:05:22.000", "100.0"),
            call("78201", "2026-10-02 13:59:59.000", "300.0"),
            call("78201", "2026-10-03 21:00:00.000", "0.0"),
            call("78201", "2026-09-30 23:59:59.000", "900.0"),
            call("78202", "2026-10-09 13:30:00.000", "500.0"),
            call("78202", "2026-10-09 02:30:00.000", None),
            call("78202", "2026-10-10 02:31:00.000", "250.0", "Emergency"),
            call(None, "2026-10-11 04:00:00.000", "700.0"),
        ])

    def test_a_zip_and_a_month(self):
        got = self.table.tally(["2026-10"], ["78201"])
        self.assertEqual((got.waited, got.by_officer), ({100: 1, 300: 1}, 1))

    def test_zips_are_combined_by_adding_their_calls_never_by_averaging_medians(self):
        one, two = self.table.tally(["2026-10"], ["78201"]), self.table.tally(["2026-10"], ["78202"])
        both = self.table.tally(["2026-10"], ["78201", "78202"])
        self.assertEqual(both.waited, {100: 1, 300: 1, 500: 1})
        self.assertEqual(both.percentile(1, 2), 300)
        self.assertNotEqual(both.percentile(1, 2), (one.percentile(1, 2) + two.percentile(1, 2)) / 2)

    def test_with_no_zips_given_it_is_the_whole_city_and_calls_with_no_zip_count(self):
        self.assertEqual(self.table.tally(["2026-10"]).waited, {100: 1, 300: 1, 500: 1, 700: 1})

    def test_emergency_calls_are_kept_apart(self):
        self.assertEqual(self.table.tally(["2026-10"], kind=waits.EMERGENCY).waited, {250: 1})

    def test_the_hour_is_the_hour_the_call_was_placed(self):
        self.assertEqual(self.table.tally(["2026-10"], hour=13).waited, {100: 1, 300: 1, 500: 1})
        self.assertEqual(self.table.tally(["2026-09", "2026-10"], hour=23).waited, {900: 1})

    def test_a_type_the_city_does_not_use_is_refused(self):
        with self.assertRaises(ValueError):
            self.table.add("78201", "2026-10", "Urgent", 3, 60)

    def test_saved_and_loaded_it_is_the_same_table(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "waits.csv"
            waits.save(self.table, path)
            lines = path.read_text().splitlines()
            self.assertEqual(waits.load(path).rows(), self.table.rows())
        self.assertEqual(lines[0], "zip,month,type,hour,seconds,count")
        self.assertIn("78202,2026-10,Non-Emergency,2,,1", lines)    # no arrival recorded: seconds left empty
        self.assertIn("78201,2026-10,Non-Emergency,21,0,1", lines)  # started by an officer


if __name__ == "__main__":
    unittest.main()
