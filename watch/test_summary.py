"""Tests for the weekly summary. They never touch the network.

    python -m unittest discover -s watch
"""

import unittest
from datetime import date

import summary
from watch import CHANGES_HEADER, CHECKS_HEADER


def check(day, name="offenses", result="ok", months_new="", modified="2026-11-25T11:30:19", note="", rows=559843):
    values = dict.fromkeys(CHECKS_HEADER, "")
    values.update(checked_at=f"{day}T23:17:00Z", file=name, result=result, rows=str(rows) if result != "failed" else "",
                  last_record="2026-10-31" if result != "failed" else "", months_new=months_new,
                  city_last_modified=modified if result != "failed" else "", note=note)
    return values


def change(day, zip_code, month, before, after, name="offenses"):
    return dict(zip(CHANGES_HEADER, [f"{day}T23:17:00Z", name, zip_code, month, before, after]))


WEEK = summary.week(date(2026, 12, 6), 7)  # November 30 to December 6


def quiet_week(name="offenses"):
    return [check(day, name, modified=f"{day}T11:30:00") for day in WEEK]


class Week(unittest.TestCase):
    def test_seven_days_ending_on_the_given_day(self):
        self.assertEqual((WEEK[0], WEEK[-1], len(WEEK)), ("2026-11-30", "2026-12-06", 7))


class Summarize(unittest.TestCase):
    def test_quiet_week(self):
        s = summary.summarize(quiet_week() + quiet_week("calls"), [], WEEK)
        self.assertEqual((s["posted"], s["arrivals"], s["missed"]), ([], [], []))
        self.assertEqual(s["files"]["offenses"]["checks_done"], 7)
        self.assertEqual(summary.headline(s), "Week of November 30 to December 6, 2026: nothing changed.")

    def test_stamp_that_moves_daily_is_counted_but_is_not_a_change(self):
        before = [check("2026-11-29", modified="2026-11-29T11:30:00")]
        s = summary.summarize(before + quiet_week(), [], WEEK)
        self.assertEqual(s["files"]["offenses"]["stamp_days"], 7)
        self.assertEqual(s["posted"], [])

    def test_days_before_the_record_began_are_not_missed(self):
        s = summary.summarize([check("2026-12-05"), check("2026-12-06")], [], WEEK)
        self.assertEqual((s["files"]["offenses"]["checks_due"], s["missed"]), (2, []))

    def test_failed_and_absent_days_are_missed(self):
        checks = [c for c in quiet_week() if c["checked_at"][:10] not in ("2026-12-02", "2026-12-04")]
        checks.append(check("2026-12-02", result="failed", note="HTTP 403."))
        s = summary.summarize(checks, [], WEEK)
        self.assertEqual(s["missed"], [("2026-12-02", "offenses", "HTTP 403."), ("2026-12-04", "offenses", "no check ran")])
        self.assertIn("the check missed 2 days", summary.headline(s))
        self.assertIn("ran on 5 of 7 days", summary.render(s))

    def test_new_month_is_an_arrival_and_its_counts_are_not_posted_changes(self):
        checks = quiet_week()
        checks[2] = check("2026-12-02", months_new="2026-11")
        changes = [
            change("2026-12-02", "78213", "2026-11", "", "180"),     # the new month arriving
            change("2026-12-02", "78216", "2026-11", "", "400"),
            change("2026-12-02", "78213", "2026-10", "171", "173"),  # a posted month revised the same day
        ]
        s = summary.summarize(checks, changes, WEEK)
        self.assertEqual(s["arrivals"], [("2026-12-02", "offenses", "2026-11")])
        self.assertEqual([(c["zip"], c["month"]) for c in s["posted"]], [("78213", "2026-10")])
        self.assertEqual(summary.headline(s),
                         "Week of November 30 to December 6, 2026: November 2026 arrived; 1 count changed in months already posted.")

    def test_new_cell_in_an_old_month_is_a_posted_change(self):
        changes = [change("2026-12-03", "78299", "2026-09", "", "2")]
        s = summary.summarize(quiet_week(), changes, WEEK)
        self.assertEqual(len(s["posted"]), 1)

    def test_changes_outside_the_week_are_left_out(self):
        changes = [change("2026-11-28", "78213", "2026-10", "171", "173")]
        self.assertEqual(summary.summarize(quiet_week(), changes, WEEK)["posted"], [])


class Render(unittest.TestCase):
    def test_posted_changes_are_grouped_by_month_with_the_largest_named(self):
        changes = [
            change("2026-12-01", "78213", "2026-10", "171", "173"),
            change("2026-12-01", "78216", "2026-10", "411", "421"),
            change("2026-12-03", "78207", "2026-09", "300", "297"),
        ]
        text = summary.render(summary.summarize(quiet_week() + quiet_week("calls"), changes, WEEK))
        self.assertIn("**Months already posted:** 3 counts changed.", text)
        self.assertIn("SAPD Offenses, October 2026: 2 counts, 12 more records in all.", text)
        self.assertIn("SAPD Offenses, September 2026: 1 count, 3 fewer records in all.", text)
        self.assertIn("Largest single change: 78216 in October 2026 went from 411 to 421 (SAPD Offenses).", text)
        self.assertTrue(text.startswith("**Week of November 30 to December 6, 2026: 3 counts changed in months already posted.**"))

    def test_file_never_checked_says_so(self):
        text = summary.render(summary.summarize(quiet_week(), [], WEEK))
        self.assertIn("**SAPD Calls for Service:** not checked yet.", text)


if __name__ == "__main__":
    unittest.main()
