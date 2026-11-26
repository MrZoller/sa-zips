"""The outcome table and the shares read from it, on made-up calls small enough to check by hand."""

import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from sazips import outcomes


def call(zip_code, stamp, problem, outcome):
    """A made-up call with the city's field names."""
    return {"Postal_Code": zip_code, "Response_Date": stamp, "Problem": problem, "Disposition_Type": outcome}


class TheTable(unittest.TestCase):
    def setUp(self):
        self.table = outcomes.count(
            [call("78201", "2026-10-01 13:05:22.000", "Burglary Alarm", "NOR")] * 5
            + [call("78201", "2026-10-02 08:00:00.000", "Burglary Alarm", "Cancelled Call")] * 2
            + [call("78201", "2026-10-03 09:00:00.000", "Burglary Alarm", "Cleared")]
            + [call("78201", "2026-10-04 10:00:00.000", "Shoplifting", "Cleared")] * 3
            + [call("78201", "2026-09-30 23:00:00.000", "Shoplifting", "NOR")]
            + [call("78202", "2026-10-05 11:00:00.000", "Shoplifting", "NOR")]
            + [call(None, "2026-10-06 12:00:00.000", "Shoplifting", "Other")]
        )

    def test_the_citys_words_are_read_as_report_no_report_and_cancelled(self):
        got = self.table.ending(["2026-10"], ["78201"], ["Burglary Alarm"])
        self.assertEqual((got.report, got.no_report, got.cancelled, got.other, got.calls), (1, 5, 2, 0, 8))

    def test_a_share_is_a_share_of_every_call_counted(self):
        got = self.table.ending(["2026-10"], ["78201"], ["Burglary Alarm"])
        self.assertEqual(got.share("report"), Fraction(1, 8))
        self.assertEqual(got.percent("report"), 13)      # 12.5%, halves up
        self.assertEqual(got.percent("no_report"), 63)   # 62.5%

    def test_any_other_outcome_is_in_the_total_and_in_none_of_the_three_shares(self):
        got = self.table.ending(["2026-10"])
        self.assertEqual((got.calls, got.other), (13, 1))
        self.assertEqual(got.report + got.no_report + got.cancelled, 12)
        self.assertEqual(got.share("report"), Fraction(4, 13))

    def test_kinds_one_by_one_and_several_together(self):
        by_kind = self.table.by_kind(["2026-10"], ["78201"])
        self.assertEqual(sorted(by_kind), ["Burglary Alarm", "Shoplifting"])
        self.assertEqual(by_kind["Shoplifting"].calls, 3)
        self.assertEqual(self.table.ending(["2026-10"], ["78201"], ["Burglary Alarm", "Shoplifting"]).calls, 11)

    def test_zips_and_months_add_up(self):
        self.assertEqual(self.table.ending(["2026-09", "2026-10"], ["78201", "78202"], ["Shoplifting"]).counted(),
                         {"no_report": 2, "report": 3, "cancelled": 0, "other": 0})

    def test_a_kind_is_shown_from_50_calls(self):
        few, enough = outcomes.Ending(report=20, no_report=29), outcomes.Ending(report=20, no_report=29, cancelled=1)
        self.assertEqual((few.enough, enough.enough), (False, True))

    def test_saved_and_loaded_it_is_the_same_table(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "outcomes.csv"
            outcomes.save(self.table, path)
            lines = path.read_text().splitlines()
            self.assertEqual(outcomes.load(path).rows(), self.table.rows())
        self.assertEqual(lines[0], "zip,month,type,outcome,count")
        self.assertIn("78201,2026-10,Burglary Alarm,NOR,5", lines)   # the city's own words are kept


class TheListOnABrief(unittest.TestCase):
    """Every call is somewhere in the list: a kind with 50 calls on its own row, the smaller kinds added together."""

    def setUp(self):
        table = outcomes.Outcomes()
        for kind, report, no_report, cancelled in (("Disturbance", 20, 79, 1), ("Shoplifting", 54, 6, 0), ("Burglary Alarm", 2, 58, 0),
                                                   ("Welfare Check", 20, 80, 0), ("Patrol By", 1, 199, 0), ("Fight", 10, 39, 0), ("Prowler", 0, 9, 1)):
            for outcome, count in (("Cleared", report), ("NOR", no_report), ("Cancelled Call", cancelled)):
                if count:
                    table.add("78201", "2026-10", kind, outcome, count)
        self.listing = outcomes.listing(table, ["2026-10"], ["78201"], by_officers={"Patrol By", "Traffic Stop"})

    def test_kinds_people_start_most_calls_first_and_by_name_when_level(self):
        self.assertEqual([(kind.name, kind.ending.calls) for kind in self.listing.people],
                         [("Disturbance", 100), ("Welfare Check", 100), ("Burglary Alarm", 60), ("Shoplifting", 60)])

    def test_kinds_officers_start_are_listed_apart(self):
        self.assertEqual([kind.name for kind in self.listing.officers], ["Patrol By"])
        self.assertEqual(self.listing.listed, 5)

    def test_kinds_under_50_calls_are_added_together_so_no_call_is_left_out(self):
        self.assertEqual((self.listing.smaller_kinds, self.listing.smaller.calls, self.listing.smaller.report), (2, 59, 10))
        on_rows = sum(kind.ending.calls for kind in self.listing.people + self.listing.officers)
        self.assertEqual(on_rows + self.listing.smaller.calls, self.listing.everything.calls)
        self.assertEqual(self.listing.everything.calls, 579)

    def test_the_most_and_least_likely_to_end_in_a_report_are_kinds_people_start(self):
        self.assertEqual((self.listing.most.name, self.listing.least.name), ("Shoplifting", "Burglary Alarm"))   # not Patrol By, at 1 in 200

    def test_level_shares_go_to_the_kind_with_more_calls(self):
        table = outcomes.Outcomes()
        for kind, calls in (("Theft", 60), ("Fraud", 100), ("Noise", 80)):
            table.add("78201", "2026-10", kind, "Cleared", calls // 2 if kind != "Noise" else 8)
            table.add("78201", "2026-10", kind, "NOR", calls - (calls // 2 if kind != "Noise" else 8))
        listing = outcomes.listing(table, ["2026-10"])
        self.assertEqual((listing.most.name, listing.least.name), ("Fraud", "Noise"))

    def test_with_nothing_to_set_apart_no_kind_is_named(self):
        table = outcomes.Outcomes()
        for kind in ("Theft", "Fraud"):
            table.add("78201", "2026-10", kind, "Cleared", 30)
            table.add("78201", "2026-10", kind, "NOR", 30)
        listing = outcomes.listing(table, ["2026-10"])
        self.assertEqual((listing.most, listing.least), (None, None))
        self.assertEqual(outcomes.listing(outcomes.Outcomes(), ["2026-10"]).most, None)


if __name__ == "__main__":
    unittest.main()
