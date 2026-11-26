"""The spec's worked examples, reproduced from a pinned table of counts.

docs/spec.md says the build should reproduce these figures. The counts are the
city's two files as the daily watch recorded them on November 25, 2026, by zip
and month (tests/fixtures/counts-2026-11-25). They hold no records, only counts.

If one of these fails, either the rule changed or a figure in the spec is
wrong. Say which; do not quietly edit the number.
"""

import csv
import unittest
from pathlib import Path

from sazips import counts, edition, months, rules

FIXTURES = Path(__file__).parent / "fixtures" / "counts-2026-11-25"
OFFENSES = counts.load(FIXTURES / "offenses.csv")
CALLS = counts.load(FIXTURES / "calls.csv")
TYPES = Path(__file__).parent / "fixtures" / "types-2026-11-25" / "worked-examples.csv"


def type_series(file, zip_code, kind):
    """Monthly counts of one kind of offense or call in one zip, from the pinned table."""
    with open(TYPES, newline="") as handle:
        return {row["month"]: int(row["count"]) for row in csv.DictReader(handle)
                if (row["file"], row["zip"], row["type"]) == (file, zip_code, kind)}


def shown(v):
    """A verdict the way a page shows it: status, count, usual range."""
    return (v.status, v.this.count, v.this.usual_low, v.this.usual_high)


def last_month(v):
    return (v.last.side, v.last.count, v.last.usual_low, v.last.usual_high)


class TheFiles(unittest.TestCase):
    def test_offenses(self):
        self.assertEqual(sum(OFFENSES.city.values()), 559_843)
        self.assertEqual((OFFENSES.first, OFFENSES.last), ("2023-01", "2026-10"))
        self.assertEqual(len(OFFENSES.zips), 67)
        self.assertEqual(OFFENSES.no_zip, {"Not Listed": 196, "Out of Jurisdiction": 5_268})
        self.assertEqual(OFFENSES.undated, 0)

    def test_calls(self):
        self.assertEqual(sum(CALLS.city.values()), 6_577_152)
        self.assertEqual(len(CALLS.zips), 77)
        self.assertEqual(CALLS.no_zip, {"Not Listed": 210_931, "Out of Jurisdiction": 25})

    def test_records_with_no_zip_count_toward_the_city_only(self):
        in_zips = sum(sum(series.values()) for series in OFFENSES.by_zip.values())
        self.assertEqual(in_zips + 196 + 5_268, 559_843)

    def test_first_month_that_can_be_judged(self):
        self.assertEqual(edition.first_judgeable(OFFENSES), "2024-02")


class October2026(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.offenses = edition.build(OFFENSES, "2026-10")
        cls.calls = edition.build(CALLS, "2026-10")

    def test_citywide_offenses(self):
        city = self.offenses.city
        self.assertEqual(shown(city), (rules.INSIDE, 10_593, 10_409, 11_969))
        self.assertEqual(city.year_ago, 11_587)
        self.assertEqual(round(city.change_from_year_ago), -9)
        self.assertEqual(sum(OFFENSES.city[m] for m in months.span("2026-01", "2026-10")), 109_727)

    def test_citywide_calls(self):
        self.assertEqual((self.calls.city.this.count, self.calls.city.year_ago), (138_193, 145_521))

    def test_front_page_48_of_51_normal_and_3_flagged(self):
        ed = self.offenses
        self.assertEqual((len(ed.judged), len(ed.normal), len(ed.flagged)), (51, 48, 3))
        self.assertEqual(ed.flagged, ["78216", "78235", "78240"])

    def test_the_three_flagged_zips(self):
        z = self.offenses.zips
        self.assertEqual(shown(z["78235"]), (rules.HIGH, 82, 22, 62))
        self.assertEqual(last_month(z["78235"]), (rules.ABOVE, 62, 22, 60))
        self.assertEqual(shown(z["78216"]), (rules.LOW, 411, 443, 583))
        self.assertEqual(last_month(z["78216"]), (rules.BELOW, 387, 429, 565))
        self.assertEqual(shown(z["78240"]), (rules.LOW, 247, 269, 334))
        self.assertEqual(last_month(z["78240"]), (rules.BELOW, 224, 261, 323))

    def test_78235_clears_its_flag_line_by_less_than_one_report(self):
        september = self.offenses.zips["78235"].last
        self.assertEqual(round(september.flag_high, 1), 61.6)
        self.assertTrue(september.wide)
        self.assertLess(september.count - september.flag_high, 1)

    def test_nine_more_were_outside_their_range_in_october_and_not_flagged(self):
        ed = self.offenses
        self.assertEqual({z: ed.zips[z].status for z in ed.outside}, {
            "78205": rules.ABOVE, "78213": rules.BELOW, "78221": rules.BELOW, "78222": rules.BELOW, "78223": rules.BELOW,
            "78226": rules.BELOW, "78227": rules.BELOW, "78230": rules.BELOW, "78249": rules.BELOW,
        })

    def test_78213_offenses_are_below_the_range_and_not_flagged(self):
        v = self.offenses.zips["78213"]
        self.assertEqual(shown(v), (rules.BELOW, 171, 197, 265))
        self.assertEqual(last_month(v), (rules.INSIDE, 201, 191, 257))
        self.assertEqual(round(float(v.this.per_day), 1), 5.5)
        self.assertEqual((round(float(v.low_per_day), 1), round(float(v.high_per_day), 1)), (6.4, 8.6))
        self.assertEqual(round(v.this.flag_low / 31, 1), 5.6)
        self.assertTrue(v.this.wide)   # October is past the flag line; September is what keeps it unflagged

    def test_78213_calls(self):
        v = self.calls.zips["78213"]
        self.assertEqual(shown(v), (rules.INSIDE, 2_041, 1_993, 2_453))
        self.assertEqual(round(v.change_from_year_ago, 1), -16.8)
        self.assertEqual((v.last.side, v.last.count), (rules.BELOW, 1_859))

    def test_78216_receipt(self):
        v = self.offenses.zips["78216"]
        self.assertEqual([m for m, _ in v.baseline], months.span("2025-09", "2026-08"))
        self.assertEqual([round(count / months.days_in(m), 1) for m, count in v.baseline],
                         [18.8, 16.0, 18.0, 16.4, 14.3, 17.7, 16.9, 16.4, 16.6, 15.4, 15.9, 15.5])
        self.assertEqual(round(float(v.average_per_day), 1), 16.5)
        self.assertEqual(round(v.this.flag_low / 31, 1), 14.0)
        self.assertEqual((round(float(v.last.per_day), 1), round(float(v.this.per_day), 1)), (12.9, 13.3))
        series = OFFENSES.by_zip["78216"]
        lowest = sorted(series, key=lambda m: series[m] / months.days_in(m))[:2]
        self.assertEqual(sorted(lowest), ["2026-09", "2026-10"])   # its two lowest months since January 2023

    def test_78205_reads_above_its_usual_range(self):
        v = self.offenses.zips["78205"]
        self.assertEqual(shown(v), (rules.ABOVE, 354, 214, 311))
        self.assertEqual(last_month(v), (rules.ABOVE, 306, 208, 300))
        self.assertFalse(v.last.wide)   # September was not two standard deviations out

    def test_78239_is_too_few_on_offenses_and_judged_on_calls(self):
        self.assertEqual(shown(self.offenses.zips["78239"]), (rules.FEW, 28, 17, 37))
        self.assertEqual(shown(self.calls.zips["78239"]), (rules.INSIDE, 284, 260, 336))

    def test_sixteen_zips_are_too_few_to_judge_and_eight_average_under_one_a_month(self):
        ed = self.offenses
        self.assertEqual(len(ed.too_few), 16)
        self.assertEqual(sum(1 for z in ed.too_few if ed.zips[z].average_count < 1), 8)
        self.assertEqual(len(ed.judged) + len(ed.too_few), len(OFFENSES.zips))


class July2026(unittest.TestCase):
    """The front page for a month with nothing unusual."""

    @classmethod
    def setUpClass(cls):
        cls.ed = edition.build(OFFENSES, "2026-07")

    def test_no_zip_is_flagged(self):
        self.assertEqual((len(self.ed.judged), self.ed.flagged), (51, []))

    def test_city(self):
        self.assertEqual(shown(self.ed.city), (rules.INSIDE, 11_549, 10_409, 12_093))
        self.assertEqual(round(self.ed.city.change_from_year_ago), -4)

    def test_five_zips_outside_their_range(self):
        got = {z: shown(self.ed.zips[z]) for z in self.ed.outside}
        self.assertEqual(got, {
            "78209": (rules.BELOW, 210, 211, 273),
            "78231": (rules.BELOW, 12, 30, 55),
            "78240": (rules.BELOW, 284, 293, 334),
            "78249": (rules.ABOVE, 369, 303, 366),
            "78259": (rules.BELOW, 84, 87, 122),
        })
        self.assertEqual(self.ed.zips["78249"].last.side, rules.ABOVE)   # above in June too
        self.assertEqual(self.ed.zips["78259"].last.side, rules.BELOW)   # below in June too

    def test_78225_is_no_longer_unusual(self):
        self.assertEqual(self.ed.no_longer_unusual, ("78225",))
        self.assertEqual(shown(self.ed.zips["78225"]), (rules.INSIDE, 76, 61, 108))
        self.assertEqual(edition.build(OFFENSES, "2026-06").zips["78225"].status, rules.HIGH)


class TypesInOctober2026(unittest.TestCase):
    """A kind of offense or call is judged by the same rule and the same 30 a month.

    Decided November 25, 2026. docs/type-and-city-tests.md has the test over history.
    """

    def judge(self, file, zip_code, kind, **options):
        return rules.judge(type_series(file, zip_code, kind), "2026-10", "2023-01", **options)

    def test_78216_theft_is_unusually_low(self):
        v = self.judge("offenses", "78216", "Larceny/Theft Offenses")
        self.assertEqual(shown(v), (rules.LOW, 147, 179, 240))
        self.assertEqual(last_month(v), (rules.BELOW, 155, 174, 232))

    def test_78213_theft_is_below_its_range_and_assault_is_inside(self):
        theft = self.judge("offenses", "78213", "Larceny/Theft Offenses")
        self.assertEqual(shown(theft), (rules.BELOW, 49, 57, 100))
        self.assertEqual(last_month(theft), (rules.INSIDE, 59, 56, 97))
        self.assertEqual(shown(self.judge("offenses", "78213", "Assault Offenses")), (rules.INSIDE, 46, 43, 66))

    def test_78213_fights_and_major_crashes_are_too_few_to_judge(self):
        for kind, average, expected in (("Fight", 9.3, (19, 7, 13)), ("Accident Major", 29.1, (45, 17, 41))):
            v = self.judge("calls", "78213", kind)
            self.assertEqual(shown(v), (rules.FEW,) + expected)        # the count and the usual range still show
            self.assertEqual(round(float(v.average_count), 1), average)
            # Only the minimum holds them back: with none, each would read above its usual range.
            self.assertEqual(self.judge("calls", "78213", kind, minimum=0).status, rules.ABOVE)


class WhenTheCityMoves(unittest.TestCase):
    """The city is judged first and said once. No zip's verdict changes because of it."""

    def test_january_2026_the_city_and_five_zips_are_unusually_low(self):
        ed = edition.build(OFFENSES, "2026-01")
        self.assertEqual(shown(ed.city), (rules.LOW, 10_409, 11_022, 12_093))
        self.assertTrue(ed.city_outside)
        self.assertEqual(ed.flagged, ["78214", "78215", "78221", "78224", "78237"])
        self.assertEqual({ed.zips[z].status for z in ed.flagged}, {rules.LOW})
        self.assertEqual(ed.flagged_with_city, ed.flagged)
        self.assertEqual((len(ed.judged), len(ed.normal)), (51, 46))

    def test_december_2025(self):
        ed = edition.build(OFFENSES, "2025-12")
        self.assertEqual(shown(ed.city), (rules.LOW, 10_722, 11_157, 12_093))
        self.assertEqual(ed.flagged_with_city, ["78201", "78228", "78242"])

    def test_october_2026_the_city_is_inside_so_nothing_is_said(self):
        ed = edition.build(OFFENSES, "2026-10")
        self.assertFalse(ed.city_outside)
        self.assertEqual(ed.flagged_with_city, [])

    def tally(self, table):
        """Months the city was outside its range, and zip flags in and out of those months."""
        outside, with_city, against_city, other = [], 0, 0, 0
        for month in months.span("2025-01", "2026-10"):
            ed = edition.build(table, month)
            if ed.city_outside:
                outside.append((month, ed.city.status))
                with_city += len(ed.flagged_with_city)
                against_city += len(ed.flagged) - len(ed.flagged_with_city)
            else:
                other += len(ed.flagged)
        return outside, with_city, against_city, other

    def test_offenses_over_22_months(self):
        outside, with_city, against_city, other = self.tally(OFFENSES)
        self.assertEqual(outside, [("2025-01", rules.BELOW), ("2025-02", rules.BELOW), ("2025-11", rules.BELOW),
                                   ("2025-12", rules.LOW), ("2026-01", rules.LOW)])
        self.assertEqual((with_city, against_city, other), (13, 0, 12))

    def test_calls_over_22_months(self):
        outside, with_city, against_city, other = self.tally(CALLS)
        self.assertEqual(outside, [("2026-01", rules.BELOW)])
        self.assertEqual((with_city, against_city, other), (3, 0, 36))


class TwentyTwoMonths(unittest.TestCase):
    """The totals in docs/flag-rule-test.md for the adopted rule, January 2025 to October 2026."""

    def test_flag_counts(self):
        high = low = quiet = worst = 0
        for month in months.span("2025-01", "2026-10"):
            ed = edition.build(OFFENSES, month)
            h = sum(1 for z in ed.flagged if ed.zips[z].status == rules.HIGH)
            l = len(ed.flagged) - h
            high, low = high + h, low + l
            quiet += h + l == 0
            worst = max(worst, h + l)
        self.assertEqual((high, low, quiet, worst), (6, 19, 9, 5))


if __name__ == "__main__":
    unittest.main()
