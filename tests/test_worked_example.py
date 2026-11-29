"""The spec's worked examples, reproduced from a pinned table of counts.

docs/spec.md says the build should reproduce these figures. The counts are the
city's two files as the daily watch recorded them on November 25, 2026, by zip
and month (tests/fixtures/counts-2026-11-25). They hold no records, only counts.
The wait and outcome figures come from two more tables of counts, pinned the
same day for the two zips with a mocked-up brief (tests/fixtures/calls-2026-11-25).

If one of these fails, either the rule changed or a figure in the spec is
wrong. Say which; do not quietly edit the number.
"""

import csv
import re
import unittest
from pathlib import Path

from sazips import counts, coverage, edition, kinds, months, outcomes, rules, sentences, starts, waits
from sazips.sentences import minutes

FIXTURES = Path(__file__).parent / "fixtures" / "counts-2026-11-25"
OFFENSES = counts.load(FIXTURES / "offenses.csv")
CALLS = counts.load(FIXTURES / "calls.csv")
TYPES = Path(__file__).parent / "fixtures" / "types-2026-11-25" / "worked-examples.csv"

# The two call tables for 78213 and 78239, November 2025 to October 2026, as the
# city's service added them up on November 25, 2026: calls counted by the seconds
# they waited and by how they ended (tests/fixtures/calls-2026-11-25).
CALL_TABLES = Path(__file__).parent / "fixtures" / "calls-2026-11-25"
WAITS = waits.load(CALL_TABLES / "waits.csv")
OUTCOMES = outcomes.load(CALL_TABLES / "outcomes.csv")
STARTS = starts.load(CALL_TABLES / "starts.csv")   # the whole city, by kind of call: how many an officer started
WORDS = sentences.Words.load("en")
YEAR = months.span("2025-11", "2026-10")   # "the last 12 months" in the October 2026 edition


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


def clock(seconds):
    """Whole seconds the way the spec writes a wait: "17:22"."""
    return f"{seconds // 60}:{seconds % 60:02d}"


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
        for kind, average, expected, odds in (("Fight", 9.3, (19, 7, 13), 149), ("Accident Major", 29.1, (45, 17, 41), 136)):
            v = self.judge("calls", "78213", kind)
            self.assertEqual(shown(v), (rules.FEW,) + expected)        # the count and the usual range still show
            self.assertEqual(round(float(v.average_count), 1), average)
            # Each is above its range, but luck alone does that about 1 time in 140. The line is 1 in 1,000.
            self.assertEqual((v.this.side, round(1 / v.this.by_chance)), (rules.ABOVE, odds))
            # With no minimum, and so no chance check, each would read above its usual range.
            self.assertEqual(self.judge("calls", "78213", kind, minimum=0).status, rules.ABOVE)


class SmallNumbers(unittest.TestCase):
    """Under 30 a month a measure is called out only when luck could not explain the change: under 1 time in 1,000.

    Decided November 26, 2026. docs/small-numbers-test.md has the test over history.
    """

    def test_78235_theft_is_called_out_where_it_was_too_few_to_judge(self):
        v = rules.judge(type_series("offenses", "78235", "Larceny/Theft Offenses"), "2026-10", "2023-01")
        self.assertEqual(shown(v), (rules.ABOVE, 44, 9, 36))
        self.assertEqual((round(float(v.average_count), 1), round(1 / v.this.by_chance)), (18.2, 713_685))

    def test_78235_vehicle_theft_is_not(self):
        v = rules.judge(type_series("offenses", "78235", "Motor Vehicle Theft"), "2026-10", "2023-01")
        self.assertEqual(shown(v), (rules.FEW, 9, 1, 7))
        self.assertEqual(round(1 / v.this.by_chance), 48)

    def test_october_2026_has_the_same_zips_judged_as_before(self):
        october = edition.build(OFFENSES, "2026-10")
        self.assertEqual((len(october.judged), len(october.too_few), len(october.flagged)), (51, 16, 3))

    def test_in_22_months_four_small_zip_months_would_have_been_called_out(self):
        found = []
        for name, table in (("offenses", OFFENSES), ("calls", CALLS)):
            for month in months.span("2025-01", "2026-10"):
                for zip_code, counted in sorted(table.by_zip.items()):
                    if not (len(zip_code) == 5 and zip_code.isdigit()):
                        continue
                    v = rules.judge(counted, month, "2023-01")
                    if v.small and v.judged:
                        found.append((name, month, zip_code, v.status, v.this.count, v.this.usual_low, v.this.usual_high))
        self.assertEqual(found, [("offenses", "2025-06", "78264", rules.ABOVE, 18, 2, 9), ("offenses", "2026-09", "78241", rules.ABOVE, 4, 0, 1),
                                 ("calls", "2025-10", "78279", rules.ABOVE, 10, 0, 5), ("calls", "2026-09", "78261", rules.BELOW, 1, 6, 21)])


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


class Waits78213(unittest.TestCase):
    """ "How long is the wait?" on the 78213 brief: the last 12 months."""

    @classmethod
    def setUpClass(cls):
        cls.waited = WAITS.waited(YEAR, ["78213"])

    def test_non_emergency_calls(self):
        got = self.waited.non_emergency
        self.assertEqual(got.timed, 14_714)
        self.assertEqual((clock(got.median), clock(got.three_in_four), clock(got.nine_in_ten)), ("17:22", "34:49", "67:52"))
        self.assertEqual((minutes(got.median), minutes(got.three_in_four), minutes(got.nine_in_ten)), (17, 35, 68))

    def test_the_median_falls_between_two_calls(self):
        self.assertEqual(WAITS.tally(YEAR, ["78213"]).percentile(1, 2) * 2, 2083)   # 1,041.5 seconds, said as 17:22

    def test_about_1_in_8_waited_more_than_an_hour(self):
        got = self.waited.non_emergency
        self.assertEqual(got.over_an_hour, 1_797)
        self.assertEqual(round(got.over_an_hour / got.timed * 100, 1), 12.2)

    def test_the_share_of_calls_the_waits_rest_on(self):
        got = self.waited.non_emergency
        self.assertEqual((got.calls, got.no_arrival, got.by_officer), (25_111, 6_946, 3_451))
        self.assertEqual(round(got.timed / got.calls * 100, 1), 58.6)   # about 4 in 10 have no usable time

    def test_emergency_calls_are_few_and_get_a_median_and_a_count(self):
        got = self.waited.emergency
        self.assertEqual((got.calls, got.timed, clock(got.median), minutes(got.median)), (141, 107, "4:18", 4))

    def test_by_hour_of_the_call(self):
        by_hour = {hour: minutes(reading.median) for hour, reading in self.waited.by_hour.items()}
        self.assertEqual((by_hour[13], by_hour[21]), (55, 39))
        others = [minute for hour, minute in by_hour.items() if hour not in (13, 21)]
        self.assertEqual((min(others), max(others)), (11, 25))
        self.assertEqual(min(reading.timed for reading in self.waited.by_hour.values()), 260)   # every hour has its 50 several times over

    def test_the_9_pm_hour_is_39_minutes_not_40(self):
        # 39 minutes 29 seconds. The mockup said 40 until November 25, 2026: it had rounded 39.48 to 39.5 first.
        self.assertEqual(clock(self.waited.by_hour[21].median), "39:29")


class HowCallsEnd78213(unittest.TestCase):
    """ "What people call about, and how it ends" on the 78213 brief: the last 12 months."""

    def test_all_calls(self):
        got = OUTCOMES.ending(YEAR, ["78213"])
        self.assertEqual((got.calls, got.no_report, got.report, got.cancelled, got.other), (25_252, 17_095, 7_344, 813, 0))
        self.assertEqual(got.percent("report"), 29)

    def test_the_kinds_on_the_mockup(self):
        by_kind = OUTCOMES.by_kind(YEAR, ["78213"])
        self.assertEqual({kind: (by_kind[kind].calls, by_kind[kind].percent("report")) for kind in (
            "Shoplifting", "Burglary Vehicle", "Theft of Vehicle", "Shot Fired/Heard",
            "Disturbance", "911 Hang Up", "Disturbance Loud Music", "Burglary Alarm")},
            {"Shoplifting": (201, 88), "Burglary Vehicle": (284, 71), "Theft of Vehicle": (255, 57), "Shot Fired/Heard": (783, 54),
             "Disturbance": (2_529, 24), "911 Hang Up": (2_581, 20), "Disturbance Loud Music": (881, 9), "Burglary Alarm": (680, 3)})

    def test_how_many_kinds_have_the_50_calls(self):
        by_kind = OUTCOMES.by_kind(YEAR, ["78213"])
        self.assertEqual((len(by_kind), sum(1 for ending in by_kind.values() if ending.enough)), (121, 61))


class TheSmallZip78239(unittest.TestCase):
    """The same two sections on the 78239 brief, where crime is too few to judge and calls are not."""

    @classmethod
    def setUpClass(cls):
        cls.waited = WAITS.waited(YEAR, ["78239"])

    def test_non_emergency_calls(self):
        got = self.waited.non_emergency
        self.assertEqual(got.timed, 2_313)
        self.assertEqual((clock(got.median), clock(got.three_in_four), clock(got.nine_in_ten)), ("21:44", "43:12", "77:52"))
        self.assertEqual((minutes(got.median), minutes(got.three_in_four), minutes(got.nine_in_ten)), (22, 43, 78))
        self.assertEqual((got.over_an_hour, round(got.over_an_hour / got.timed * 100, 1)), (364, 15.7))   # about 1 in 6

    def test_emergency_calls_are_too_few(self):
        got = self.waited.emergency
        self.assertEqual((got.timed, got.enough, got.median), (13, False, None))

    def test_four_hours_have_under_50_timed_calls(self):
        short = [hour for hour, reading in self.waited.by_hour.items() if not reading.enough]
        self.assertEqual(short, [3, 4, 5, 6])
        self.assertEqual([self.waited.by_hour[hour].timed for hour in short], [35, 37, 44, 49])
        self.assertTrue(all(self.waited.by_hour[hour].median is None for hour in short))

    def test_at_the_first_line_tried_100_eleven_hours_would_have_been_blank(self):
        self.assertEqual(sum(1 for reading in self.waited.by_hour.values() if reading.timed < 100), 11)

    def test_how_calls_end(self):
        got = OUTCOMES.ending(YEAR, ["78239"])
        self.assertEqual((got.calls, got.no_report, got.report, got.cancelled), (3_511, 2_244, 1_144, 123))
        self.assertEqual(got.percent("report"), 33)

    def test_the_kinds_on_the_mockup(self):
        by_kind = OUTCOMES.by_kind(YEAR, ["78239"])
        self.assertEqual({kind: (by_kind[kind].calls, by_kind[kind].percent("report")) for kind in (
            "Accident Major", "Theft of Vehicle", "Theft", "Accident Minor", "911 Hang Up", "Disturbance", "Welfare Check", "Burglary Alarm")},
            {"Accident Major": (104, 95), "Theft of Vehicle": (51, 80), "Theft": (106, 57), "Accident Minor": (232, 56),
             "911 Hang Up": (284, 21), "Disturbance": (394, 19), "Welfare Check": (239, 13), "Burglary Alarm": (107, 2)})
        self.assertEqual(sum(1 for ending in by_kind.values() if ending.enough), 19)


class TheCallTablesAgree(unittest.TestCase):
    """The wait table, the outcome table and the counts the daily watch keeps all count the same calls."""

    def test_month_by_month_with_the_counts_by_zip(self):
        for zip_code in ("78213", "78239"):
            for month in YEAR:
                in_waits = WAITS.tally([month], [zip_code]).calls + WAITS.tally([month], [zip_code], waits.EMERGENCY).calls
                self.assertEqual((in_waits, OUTCOMES.ending([month], [zip_code]).calls),
                                 (CALLS.by_zip[zip_code][month],) * 2, (zip_code, month))

    def test_kind_by_kind_with_the_counts_by_type(self):
        pinned = counts.load_types(TYPES, "calls")
        for zip_code, on_record in (("78213", 128), ("78239", 118)):
            kinds = sorted(kind for (z, kind) in pinned if z == zip_code)
            self.assertEqual(len(kinds), on_record)   # every kind of call with a record in the zip since January 2023
            for kind in kinds:
                for month in YEAR:
                    self.assertEqual(OUTCOMES.ending([month], [zip_code], [kind]).calls, pinned[(zip_code, kind)].get(month, 0), (zip_code, kind, month))
            # And nothing is in the outcome table that the counts by type leave out.
            self.assertEqual(sum(pinned[(zip_code, kind)].get(month, 0) for kind in kinds for month in YEAR), OUTCOMES.ending(YEAR, [zip_code]).calls)

    def test_two_zips_together_are_their_calls_added_up(self):
        both = WAITS.waited(YEAR, ["78213", "78239"]).non_emergency
        self.assertEqual((both.timed, clock(both.median), clock(both.nine_in_ten)), (17_027, "17:53", "69:13"))
        self.assertEqual(WAITS.waited(YEAR).non_emergency, both)   # the pinned table holds these two zips and no others


class ReportedCrimeOnABrief(unittest.TestCase):
    """The section on reported crime: every type of offense over 12 months, how they split, and the year so far.

    Offenses by type are pinned for 78213 and 78239, and for the city as a whole, as pulled November 25, 2026. The
    city's class for each type (against a person, property or society) was fetched the next day, when the city's file
    still held the same 559,843 records.
    """

    @classmethod
    def setUpClass(cls):
        cls.types = counts.load_types(TYPES, "offenses")
        cls.city = counts.load_city_types(TYPES.parent / "city-offenses.csv")
        cls.groups = counts.load_groups(TYPES.parent.parent / "groups-2026-11-26" / "offense-groups.csv")
        cls.before = months.span("2024-11", "2025-10")

    def year(self, series, span=YEAR):
        return sum(series.get(month, 0) for month in span)

    def test_the_tables_by_type_count_the_same_offenses_as_the_counts_by_month(self):
        for month in OFFENSES.city:
            for zip_code in ("78213", "78239"):
                by_type = sum(series.get(month, 0) for (z, _), series in self.types.items() if z == zip_code)
                self.assertEqual(by_type, OFFENSES.by_zip[zip_code].get(month, 0), (zip_code, month))
            self.assertEqual(sum(series.get(month, 0) for series in self.city.values()), OFFENSES.city[month], month)

    def test_the_city_gives_each_of_its_24_types_one_class(self):
        self.assertEqual((len(self.groups), sorted(set(self.groups.values()))), (24, ["PERSON", "PROPERTY", "SOCIETY"]))
        self.assertEqual(set(self.city), set(self.groups))            # every type the city's file holds is classed
        self.assertEqual((self.groups["Robbery"], self.groups["Assault Offenses"], self.groups["Drug/Narcotics Offenses"]), ("PROPERTY", "PERSON", "SOCIETY"))

    def test_78213_has_twenty_types_and_the_mockups_seven_come_first(self):
        mine = {name: series for (z, name), series in self.types.items() if z == "78213"}
        rows = sorted(((self.year(series), self.year(series, self.before), WORDS.offense(name)["label"]) for name, series in mine.items()), reverse=True)
        self.assertEqual(len([row for row in rows if row[0] or row[1]]), 20)
        self.assertEqual(rows[:7], [(848, 898, "Theft"), (654, 629, "Assault"), (299, 367, "Vandalism"), (190, 189, "Fraud"),
                                    (172, 278, "Vehicle theft"), (126, 125, "Drugs"), (109, 121, "Burglary")])
        self.assertEqual([sentences.moved(now, then) for now, then, _ in rows[:7]],
                         [("down", 6), ("up", 4), ("down", 19), ("up", 1), ("down", 38), ("up", 1), ("down", 10)])
        self.assertEqual(sum(row[0] for row in rows), 2_542)
        # Homicides: 5, against 1 the year before. The brief gives both counts and no percent.
        self.assertEqual((self.year(mine["Homicide Offenses"]), self.year(mine["Homicide Offenses"], self.before)), (5, 1))

    def test_how_reported_crime_splits(self):
        def split(types):
            classes = {"PROPERTY": 0, "PERSON": 0, "SOCIETY": 0}
            for name, series in types.items():
                classes[self.groups[name]] += self.year(series)
            total = sum(classes.values())
            return total, [round(100 * count / total) for count in classes.values()]
        self.assertEqual(split({name: series for (z, name), series in self.types.items() if z == "78213"}), (2_542, [66, 28, 7]))
        self.assertEqual(split({name: series for (z, name), series in self.types.items() if z == "78239"}), (309, [67, 29, 4]))
        self.assertEqual(split(self.city), (131_115, [65, 24, 12]))

    def test_january_through_october_by_year(self):
        so_far = lambda series, year: sum(series.get(f"{year}-{month:02d}", 0) for month in range(1, 11))
        for name, series, by_year, change in (("78213", OFFENSES.by_zip["78213"], [3_342, 3_013, 2_271, 2_077], ("down", 38)),
                                              ("78239", OFFENSES.by_zip["78239"], [273, 273, 218, 264], ("down", 3)),
                                              ("the city", OFFENSES.city, [133_445, 131_048, 115_302, 109_727], ("down", 18))):
            self.assertEqual([so_far(series, year) for year in (2023, 2024, 2025, 2026)], by_year, name)
            self.assertEqual(sentences.moved(by_year[-1], by_year[0]), change, name)

    def test_october_had_the_fewest_offenses_in_78213_in_two_years(self):
        series = OFFENSES.by_zip["78213"]
        earlier = months.span("2024-10", "2026-09")
        fewest = min(earlier, key=lambda month: series[month])
        self.assertEqual((series["2026-10"], fewest, series[fewest]), (171, "2026-02", 181))    # the next fewest of the 24 months before


class TheCityBesideAZip(unittest.TestCase):
    """ "Compared with the city" on a brief: how much each changed, and one typical wait.

    The whole city's wait table is too large to pin. Its sum over the 12 months is pinned instead: one row for each
    number of seconds, 15,588 rows where the table has about 812,000. It gives the same waits to the second.
    """

    @classmethod
    def setUpClass(cls):
        cls.city = waits.load_city(CALL_TABLES / "city-waits.csv")

    def test_the_citys_wait_is_17_34_from_784_590_timed_calls(self):
        wait = self.city.reading()
        self.assertTrue(self.city.covers(YEAR))
        self.assertEqual((wait.timed, clock(wait.median), clock(wait.nine_in_ten)), (784_590, "17:34", "66:18"))
        # Citywide about half of calls cannot be timed: about 1 in 4 has no arrival recorded and about 3 in 10 an officer started.
        self.assertEqual((wait.calls, wait.no_arrival, wait.by_officer), (1_663_234, 399_719, 478_925))

    def test_the_sum_counts_every_call_the_watch_counted(self):
        both = self.city.reading().calls + self.city.reading(waits.EMERGENCY).calls
        self.assertEqual(both, sum(CALLS.city[month] for month in YEAR))   # 1,668,505

    def test_78213_is_12_seconds_under_the_city_and_78239_is_about_four_minutes_over(self):
        for zip_code, median, apart in (("78213", "17:22", -12), ("78239", "21:44", 250)):
            here = WAITS.waited(YEAR, [zip_code]).non_emergency
            self.assertEqual((clock(here.median), here.median - self.city.reading().median), (median, apart))

    def test_calls_over_12_months_against_the_12_before(self):
        before = months.span("2024-11", "2025-10")
        total = lambda series, span: sum(series.get(month, 0) for month in span)
        for name, series, now, then, said in (("78213", CALLS.by_zip["78213"], 25_252, 28_730, ("down", 12)),
                                              ("78239", CALLS.by_zip["78239"], 3_511, 3_102, ("up", 13)),
                                              ("the city", CALLS.city, 1_668_505, 1_718_411, ("down", 3))):
            self.assertEqual((total(series, YEAR), total(series, before), sentences.moved(total(series, YEAR), total(series, before))), (now, then, said), name)

    def test_the_share_of_calls_a_wait_rests_on(self):
        # "Waits cover the 59% of calls with a recorded arrival", at the foot of the 78213 brief, and 66% on 78239's.
        for zip_code, timed, calls, percent in (("78213", 14_821, 25_252, 59), ("78239", 2_326, 3_511, 66)):
            waited = WAITS.waited(YEAR, [zip_code])
            self.assertEqual((waited.non_emergency.timed + waited.emergency.timed, waited.non_emergency.calls + waited.emergency.calls), (timed, calls))
            self.assertEqual(round(100 * timed / calls), percent)


class StartedByOfficers(unittest.TestCase):
    """About 3 in 10 rows in the calls file are work officers start themselves, logged as a call with no wait."""

    def test_the_whole_city_over_the_12_months(self):
        counted = STARTS.counted(YEAR)
        self.assertEqual((len(counted), sum(calls for _, calls in counted.values()), sum(by_officer for by_officer, _ in counted.values())),
                         (153, 1_668_505, 478_956))

    def test_month_by_month_it_counts_the_calls_the_daily_watch_counts(self):
        for month in YEAR:
            self.assertEqual(sum(calls for (m, kind), (_, calls) in STARTS.cells.items() if m == month), CALLS.city[month], month)

    def test_the_kinds_officers_mostly_start(self):
        counted, by_officers = STARTS.counted(YEAR), STARTS.by_officers(YEAR)
        large = sorted((kind for kind in by_officers if counted[kind][1] >= 600), key=lambda kind: -counted[kind][1])
        self.assertEqual(large, ["Traffic Related", "On Site Activity", "Patrol By", "Traffic Stop", "Crime Plan - High Visibility",
                                 "Prisoner Transport", "CRT Follow Up"])
        self.assertEqual(len(by_officers), 13)

    def test_the_kinds_divide_cleanly_which_is_why_half_is_a_safe_line(self):
        shares = [by_officer / calls for by_officer, calls in STARTS.counted(YEAR).values() if calls >= 600]
        self.assertEqual((len(shares), sum(1 for share in shares if share < 0.1), sum(1 for share in shares if share >= 0.9)), (92, 75, 6))
        self.assertEqual([round(share, 2) for share in shares if 0.45 < share < 0.9], [0.65])   # Traffic Related, the one kind near the line


class TheListOn78213(unittest.TestCase):
    """ "What people call about, and how it ends": every kind with 50 calls, and the rest added together."""

    @classmethod
    def setUpClass(cls):
        cls.listing = outcomes.listing(OUTCOMES, YEAR, ["78213"], STARTS.by_officers(YEAR))

    def test_every_call_is_in_the_list(self):
        got = self.listing
        self.assertEqual((len(got.people), len(got.officers), got.listed, got.smaller_kinds), (56, 5, 61, 60))
        on_rows = sum(kind.ending.calls for kind in got.people + got.officers)
        self.assertEqual((on_rows, got.smaller.calls, got.everything.calls), (24_203, 1_049, 25_252))
        self.assertEqual(got.smaller.percent("report"), 51)

    def test_the_eight_rows_a_phone_shows_first(self):
        rows = [(WORDS.call(kind.name)["label"], kind.ending.calls, kind.ending.percent("report")) for kind in self.listing.people[:8]]
        self.assertEqual(rows, [("911 hang-up", 2_581, 20), ("Disturbance", 2_529, 24), ("Welfare check", 1_217, 14), ("Loud music", 881, 9),
                                ("Minor crash", 834, 63), ("Shots fired or heard", 783, 54), ("Suspicious person", 771, 14), ("Family disturbance", 703, 29)])

    def test_they_are_under_half_the_calls_which_is_why_the_list_does_not_stop_there(self):
        first_eight = sum(kind.ending.calls for kind in self.listing.people[:8])
        self.assertEqual((first_eight, round(first_eight / self.listing.everything.calls * 100)), (10_299, 41))

    def test_the_kinds_officers_start(self):
        self.assertEqual([(WORDS.call(kind.name)["label"], kind.ending.calls) for kind in self.listing.officers],
                         [("Traffic related", 1_880), ("On-site activity", 1_489), ("Patrol-by", 504), ("Crime plan, high visibility", 411), ("Traffic stop", 89)])

    def test_the_sentence_under_it(self):
        self.assertEqual(sentences.ended(WORDS, self.listing).text,
                         "The kind most likely to lead to a written report was shoplifting, at 88%. The least likely was burglar alarm, at 3%. Across all calls, 29% did.")

    def test_the_hours(self):
        self.assertEqual([line.text for line in sentences.hours(WORDS, WAITS.waited(YEAR, ["78213"]).by_hour)],
                         ["Calls placed around 1 pm waited the longest, a typical 55 minutes. Other hours ran 11 to 39."])


class TheListOn78239(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.listing = outcomes.listing(OUTCOMES, YEAR, ["78239"], STARTS.by_officers(YEAR))

    def test_every_call_is_in_the_list(self):
        got = self.listing
        self.assertEqual((len(got.people), len(got.officers), got.smaller_kinds, got.smaller.calls, got.everything.calls), (16, 3, 83, 1_060, 3_511))
        self.assertEqual(got.smaller.percent("report"), 41)

    def test_the_sentence_under_it(self):
        self.assertEqual(sentences.ended(WORDS, self.listing).text,
                         "The kind most likely to lead to a written report was major crash, at 95%. The least likely was burglar alarm, at 2%. Across all calls, 33% did.")

    def test_the_hours_that_have_their_50_are_shown_and_the_rest_are_named_as_too_few(self):
        self.assertEqual([line.text for line in sentences.hours(WORDS, WAITS.waited(YEAR, ["78239"]).by_hour)], [
            "Of the 20 hours with enough calls to judge, calls placed around 1 pm waited the longest, a typical 61 minutes. The others ran 14 to 40.",
            "The other four hours have under 50 timed calls each, too few to give a typical wait."])


class KindsOfCallInOctober(unittest.TestCase):
    """The list of kinds under "Police calls" on a brief: every kind of call the city defines, judged, with none grouped by hand.

    Decided November 26, 2026. Until then the 78213 mockup judged seven groups put together for it.
    """

    @classmethod
    def setUpClass(cls):
        types, by_officers = counts.load_types(TYPES, "calls"), STARTS.by_officers(YEAR)
        cls.listed = {zip_code: kinds.judge(types, zip_code, "2026-10", "2023-01", by_officers) for zip_code in ("78213", "78239")}

    def rows(self, part):
        return [(WORDS.call(kind.name)["label"], kind.verdict.this.count, kind.verdict.this.usual_low, kind.verdict.this.usual_high) for kind in part]

    def said(self, zip_code):
        return sentences.kinds(WORDS, [(kind.name, kind.verdict) for kind in self.listed[zip_code].judged]).text

    def test_78213_has_one_kind_outside_its_range(self):
        got = self.listed["78213"]
        self.assertEqual(self.rows(got.outside), [("Assist the public", 29, 31, 57)])
        self.assertEqual((got.outside[0].verdict.status, got.outside[0].verdict.small), (rules.BELOW, False))
        self.assertEqual(self.said("78213"), "One kind of call was outside its usual range: 29 assist the public calls, below the usual 31 to 57.")

    def test_78213_has_fourteen_inside_and_a_phone_shows_the_first_eight(self):
        got = self.listed["78213"]
        self.assertEqual(len(got.inside), 14)
        self.assertEqual(self.rows(got.inside[:sentences.FOLD]), [
            ("Disturbance", 227, 187, 253), ("911 hang-up", 211, 179, 261), ("Welfare check", 100, 81, 116), ("Loud music", 92, 51, 106),
            ("Minor crash", 74, 43, 92), ("Suspicious person", 65, 50, 77), ("Assault in progress", 55, 48, 65), ("Theft", 54, 41, 59)])

    def test_78213_kinds_officers_start_are_listed_apart(self):
        got = self.listed["78213"].officers
        self.assertEqual(self.rows(got), [("Traffic related", 144, 129, 228), ("On-site activity", 132, 88, 190), ("Patrol-by", 41, 27, 58),
                                          ("Crime plan, high visibility", 0, 0, 159)])
        self.assertEqual({kind.verdict.status for kind in got}, {rules.INSIDE})

    def test_78213_has_103_too_few_to_judge(self):
        got = self.listed["78213"]
        self.assertEqual(len(got.few), 103)
        self.assertEqual(self.rows(got.few[:sentences.FOLD]), [
            ("Major crash", 45, 17, 41), ("Mental health, routine", 31, 8, 36), ("Stolen vehicle", 23, 12, 39), ("Neighbor disturbance", 22, 13, 33),
            ("Threats", 21, 12, 31), ("Abandoned vehicle", 20, 18, 35), ("Fight", 19, 7, 13), ("Animal related", 18, 11, 27)])
        # Three of them are kinds officers start. Nothing is said about a kind too few to judge, so who starts it changes nothing.
        self.assertEqual([kind.name for kind in got.few if kind.name in STARTS.by_officers(YEAR)], ["CRT Follow Up", "Traffic Stop", "Crime Plan - Proactive"])
        # 128 kinds are on record in the zip. Six had no call in the 14 months shown and are not listed.
        self.assertEqual(len(got.outside) + len(got.inside) + len(got.officers) + len(got.few), 122)

    def test_78213_two_small_kinds_are_above_their_range_and_not_called_out(self):
        # Major crashes average 29.1 a month and fights 9.3. Luck alone would put each this far out about 1 time in 140,
        # and a kind under 30 a month is called out only past 1 time in 1,000.
        few = {kind.name: kind.verdict for kind in self.listed["78213"].few}
        for name, count, low, high, odds in (("Accident Major", 45, 17, 41, 136), ("Fight", 19, 7, 13, 149)):
            v = few[name]
            self.assertEqual((v.this.count, v.this.usual_low, v.this.usual_high, v.this.side, v.status), (count, low, high, rules.ABOVE, rules.FEW))
            self.assertEqual(round(1 / v.this.by_chance), odds)

    def test_78239_fight_calls_are_called_out_by_the_chance_check(self):
        got = self.listed["78239"]
        self.assertEqual(self.rows(got.outside), [("Fight", 7, 0, 2)])
        fights = got.outside[0].verdict
        self.assertEqual((fights.status, fights.small, round(1 / fights.this.by_chance)), (rules.ABOVE, True, 2_566))   # 7 where the year held 12
        self.assertEqual(self.said("78239"), "One kind of call was outside its usual range: 7 fight calls, above the usual 0 to 2.")

    def test_78239_has_one_kind_at_30_a_month_and_the_rest_are_too_few(self):
        got = self.listed["78239"]
        self.assertEqual(self.rows(got.inside), [("Disturbance", 25, 20, 41)])
        # No kind officers start reaches 30 a month here, so there is no "Started by officers" part: all five are too few to judge.
        self.assertEqual((len(got.officers), len(got.few)), (0, 102))
        self.assertEqual(self.rows(got.few[:sentences.FOLD]), [
            ("911 hang-up", 29, 13, 30), ("Welfare check", 18, 8, 33), ("Loud music", 15, 2, 15), ("Minor crash", 11, 15, 27),
            ("Burglar alarm", 10, 4, 12), ("Miscellaneous", 10, 3, 12), ("Traffic related", 10, 8, 20), ("Theft", 9, 4, 14)])
        # Minor crashes are below their range, and luck could do that (1 time in 58), so they carry no label.
        crashes = next(kind.verdict for kind in got.few if kind.name == "Accident Minor")
        self.assertEqual((crashes.this.count, crashes.this.usual_low, crashes.this.usual_high, crashes.this.side), (11, 15, 27, rules.BELOW))
        self.assertEqual(round(1 / crashes.this.by_chance), 58)


class WhereAZipsFiguresStop(unittest.TestCase):
    """Coverage, in docs/spec.md: how much of each zip is inside San Antonio, as measured again on November 26, 2026."""

    SPEC = (Path(__file__).parent.parent / "docs" / "spec.md").read_text()

    def test_the_specs_table_row_for_row(self):
        table = self.SPEC[self.SPEC.index("| Zip | In San Antonio | In other cities | Outside any city |"):self.SPEC.index("The other 21 zips are fully inside")]
        measured, rows = coverage.load(), [line for line in table.splitlines()[2:] if line.startswith("| 78")]
        self.assertEqual(len(rows), 30)
        for row in rows:
            c = measured[row.split("|")[1].strip()]
            cities = ", ".join(f"{name} {int(share + 0.5)}%" for name, share in c.cities) or "None"
            self.assertEqual(row, f"| {c.zip_code} | {int(c.inside + 0.5)}% | {cities} | {int(c.outside + 0.5)}% |")
        # Two rows had been a point off: 78231 said 42% and 58%, and 78226 said 80% and 20%. Each had been rounded twice.
        self.assertIn("| 78231 | 41% | Shavano Park 59% | 0% |", rows)
        self.assertIn("| 78226 | 81% | None | 19% |", rows)

    def test_the_21_zips_the_spec_calls_fully_inside(self):
        said = self.SPEC[self.SPEC.index("The other 21 zips are fully inside San Antonio:"):self.SPEC.index("78239 is not one of the 51")]
        whole = sorted(zip_code for zip_code, c in coverage.load().items() if c.whole)
        # 78234 is the one zip of the nine added on November 29, 2026 that is all inside the city. It is not one of the 51.
        self.assertEqual(sorted(set(re.findall(r"\b78\d{3}\b", said)) | {"78234"}), whole)
        self.assertEqual(len(whole), 22)

    def test_the_nine_zips_added_row_for_row(self):
        table = self.SPEC[self.SPEC.index("Nine more zips have a brief since November 29, 2026"):self.SPEC.index("A part under half a percent of a zip is not listed.")]
        measured, rows = coverage.load(), [line for line in table.splitlines() if line.startswith("| 78")]
        self.assertEqual([row.split("|")[1].strip() for row in rows], ["78234", "78264", "78255", "78266", "78260", "78243", "78236", "78261", "78263"])
        share = lambda value: f"{value:g}%" if 0 < value < 1 else f"{int(value + 0.5)}%"      # under 1%, as measured: the page says "about 1%"
        for row in rows:
            c = measured[row.split("|")[1].strip()]
            cities = ", ".join(f"{name} {int(amount + 0.5)}%" for name, amount in c.cities) or "None"
            self.assertEqual(row, f"| {c.zip_code} | {share(c.inside)} | {cities} | {int(c.outside + 0.5)}% |")

    def test_78213_is_70_percent_inside_with_castle_hills_and_balcones_heights(self):
        c = coverage.load()["78213"]
        self.assertEqual((round(c.inside), [(name, round(share)) for name, share in c.cities], round(c.outside)),
                         (70, [("Castle Hills", 28), ("Balcones Heights", 1)], 0))
        self.assertEqual(c.measured, "2026-11-26")

    def test_78239_is_19_percent_inside_with_windcrest_and_land_outside_any_city(self):
        c = coverage.load()["78239"]
        self.assertEqual((round(c.inside), [(name, round(share)) for name, share in c.cities], round(c.outside)), (19, [("Windcrest", 27)], 54))

    def test_what_each_brief_says_of_it(self):
        said = lambda zip_code: sentences.inside(WORDS, coverage.load()[zip_code]).text
        self.assertEqual(said("78213"), "About 70% of the zip's area is inside San Antonio. The rest is Castle Hills and Balcones Heights.")
        self.assertEqual(said("78239"), "About 19% of the zip's area is inside San Antonio. The rest is Windcrest and land outside any city.")


class APercentFromUnderThirty(unittest.TestCase):
    """The spec's test of November 28, 2026: how often a judged zip's month is set against under 30 the year before.

    February 2024 to October 2026, for the zips with a brief, which are the ones with a map on file: 52 when the test
    was first run, and 61 since nine small zips were added on November 29, 2026. The rule did not change and no figure
    was wrong: the same count over more zips. The spec gives both.
    """

    ZIPS = sorted(path.stem for path in (Path(__file__).parent.parent / "sazips" / "site" / "data" / "locators").glob("*.json"))
    MONTHS = months.span("2024-02", "2026-10")

    def under_thirty(self, table) -> tuple:
        briefs, judged, found = 0, 0, []
        for month in self.MONTHS:
            ed = edition.build(table, month)
            for zip_code in self.ZIPS:
                v = ed.zips[zip_code]
                briefs, judged = briefs + 1, judged + v.judged
                if v.judged and v.year_ago < rules.MINIMUM:
                    found.append((month, zip_code, v.this.count, v.year_ago, v.status))
        return briefs, judged, found

    ADDED = {"78234", "78236", "78243", "78255", "78260", "78261", "78263", "78264", "78266"}     # on November 29, 2026

    def test_twelve_briefs_in_five_zips_and_three_more_in_the_nine_added(self):
        briefs, judged, found = self.under_thirty(OFFENSES)
        self.assertEqual((len(self.ZIPS), len(self.MONTHS), briefs, judged, len(found)), (61, 33, 2_013, 1_689, 15))
        by_zip = {zip_code: sum(1 for row in found if row[1] == zip_code) for zip_code in {row[1] for row in found}}
        self.assertEqual(by_zip, {"78235": 4, "78248": 4, "78239": 2, "78231": 1, "78252": 1, "78255": 1, "78264": 1, "78266": 1})
        # The first run's figures, for the 52 zips there were then: the nine added are judged in three briefs between them.
        first = [row for row in found if row[1] not in self.ADDED]
        self.assertEqual((len(self.ZIPS) - len(self.ADDED), briefs - 33 * len(self.ADDED), judged - 3, len(first)), (52, 1_716, 1_686, 12))
        self.assertEqual([row for row in found if row[1] in self.ADDED],
                         [("2024-07", "78255", 41, 19, rules.ABOVE), ("2024-10", "78266", 17, 8, rules.ABOVE), ("2025-06", "78264", 18, 2, rules.ABOVE)])

    def test_nine_openings_gave_the_percent_and_four_were_50_or_more(self):
        found = [row for row in self.under_thirty(OFFENSES)[2] if row[1] not in self.ADDED]
        self.assertEqual(sum(1 for row in found if row[4] == rules.INSIDE), 9)     # only a month inside its range says the change in its opening
        self.assertEqual(sorted((month, zip_code, sentences.percent(now, ago)) for month, zip_code, now, ago, _ in found if sentences.percent(now, ago) >= 50),
                         [("2026-07", "78248", 52), ("2026-08", "78235", 167), ("2026-09", "78235", 121), ("2026-10", "78235", 242)])
        # The three in the nine added were each above their usual range, so none said the change in its opening.
        self.assertEqual(sum(1 for row in self.under_thirty(OFFENSES)[2] if row[4] == rules.INSIDE), 9)

    def test_october_2026_has_two(self):
        found = self.under_thirty(OFFENSES)[2]
        self.assertEqual([row for row in found if row[0] == "2026-10"], [("2026-10", "78235", 82, 24, rules.HIGH), ("2026-10", "78252", 30, 25, rules.INSIDE)])

    def test_calls_are_that_few_only_in_the_nine_added(self):
        briefs, judged, found = self.under_thirty(CALLS)
        self.assertEqual([row for row in found if row[1] not in self.ADDED], [])      # among the first 52, never
        self.assertEqual((briefs, judged, len(found)), (2_013, 1_903, 16))
        by_zip = {zip_code: sum(1 for row in found if row[1] == zip_code) for zip_code in {row[1] for row in found}}
        self.assertEqual(by_zip, {"78236": 8, "78234": 6, "78243": 1, "78261": 1})
        self.assertEqual(sum(1 for row in found if row[4] == rules.INSIDE), 11)      # eleven openings would have given a percent
        self.assertIn(("2025-02", "78234", 50, 18, rules.ABOVE), found)             # 50 calls against 18 would read "up 178%"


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
