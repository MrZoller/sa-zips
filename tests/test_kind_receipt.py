"""The receipt for one kind of call in a zip, which every flag on a kind gets: the owner's choice of December 2, 2026.

The pinned briefs flag no kind of call in October 2026, so these read the pinned counts in months that do, all in
78213: shots fired or heard in September 2026, unusually low, a kind people start; the high-visibility crime plan in
October 2025, unusually high, a kind police start; and automatic crash alerts in May 2026, a kind with no call on
record before January 2026 and so few that its figures take two decimals. A usual range with one number in it, or
none, is made by hand: the pinned zips have neither.
"""

import dataclasses
import tempfile
import unittest
import urllib.parse
from fractions import Fraction
from pathlib import Path
from unittest import mock

from sazips import kinds, months, rules, sentences, starts
from sazips.site import build
from tests import test_brief
from tests.test_calls_receipt import flagged, judged, series

TABLES, AREAS, WORDS, PULLED = test_brief.TABLES, test_brief.AREAS, test_brief.WORDS, test_brief.PULLED


def receipt(zip_code: str, month: str, city_name: str):
    """The brief for the zip and month, the kind as the brief judges it, and the receipt's page."""
    b = flagged(zip_code, month)
    kind, by_officers = next((kind, by_officers) for kind, by_officers in build.flagged_kinds(b) if kind.name == city_name)
    return b, kind, build.kind_receipt_context(b, kind, by_officers, TABLES, AREAS, PULLED, WORDS)


SHOTS_BRIEF, SHOTS_KIND, SHOTS = receipt("78213", "2026-09", "Shot Fired/Heard")
PLAN_BRIEF, PLAN_KIND, PLAN = receipt("78213", "2025-10", "Crime Plan - High Visibility")
CRASH_BRIEF, CRASH_KIND, CRASH = receipt("78213", "2026-05", "Automatic Crash Alert")


def said(values: list, city_name: str = "Fight", by_officers: bool = False, zip_code: str = "78213") -> dict:
    """The receipt's sentences for a kind whose months are made by hand, ending in October 2026."""
    return sentences.receipt_kind(WORDS, zip_code, city_name, judged(values), series(values), "2025-09", by_officers, PULLED)


class TheClaim(unittest.TestCase):
    def test_what_it_says_and_where_it_is(self):
        self.assertEqual(SHOTS["side"], "low")
        self.assertEqual(SHOTS["title"], "78213, September 2026: Shots fired or heard, how we know | SA Zips")
        self.assertEqual(SHOTS["headline"], "78213 had 32 shots fired or heard calls in September. The usual range is 48 to 101.")
        self.assertEqual(SHOTS["last"], "August was below its range too, with 35 against a usual 49 to 105.")
        self.assertEqual(SHOTS["address"], "https://sazips.com/78213/2026-09/calls/shot-fired-heard")
        self.assertEqual(SHOTS["text_href"], "../shot-fired-heard.txt")
        self.assertEqual(SHOTS["other_language"]["href"], "../../../../es/78213/2026-09/calls/shot-fired-heard")

    def test_it_closes_to_the_brief_one_folder_further_up(self):
        self.assertEqual(SHOTS["close"], "../../../../78213/2026-09")

    def test_a_kind_police_start_unusually_high(self):
        self.assertEqual(PLAN["side"], "high")
        self.assertEqual(PLAN["headline"], "78213 had 146 high-visibility crime plan calls in October. The usual range is 0 to 90.")
        self.assertEqual(PLAN["last"], "September was above its range too, with 142 against a usual 0 to 87.")

    def test_a_count_is_said_as_the_brief_says_it(self):
        # A name that cannot take a number in front of it gives its own words: never softened, never run together.
        self.assertEqual(said([40] * 12 + [90, 90], "911 Hang Up")["headline"].text, "78213 had 90 hang-up calls to 911 in October. The usual range is 40 to 44.")
        self.assertEqual(sentences.counted(WORDS, "911 Hang Up", 90), "90 hang-up calls to 911")

    def test_the_receipt_is_the_briefs_own_judging_of_the_kind(self):
        row = next(row for part in build.brief_context(SHOTS_BRIEF, TABLES, AREAS, PULLED, WORDS)["calls"]["parts"] for row in part["rows"] if row["how"])
        self.assertEqual((row["name"], row["count"], row["usual"], row["status"]), ("Shots fired or heard", "32", "usual 48 to 101", "Unusually low"))
        self.assertIs(SHOTS_KIND, SHOTS_BRIEF.kinds.outside[0])

    def test_only_a_flag_has_one(self):
        # In October 2026 no kind in either pinned zip is unusually high or low. One a single month outside is no flag.
        for b in test_brief.BRIEFS.values():
            self.assertEqual(build.flagged_kinds(b), [])
        below = test_brief.BRIEFS["78213"].kinds.outside[0]
        self.assertEqual((below.name, below.verdict.status), ("Assist the Public", "below"))
        with self.assertRaises(ValueError):
            build.kind_receipt_context(test_brief.BRIEFS["78213"], below, False, TABLES, AREAS, PULLED, WORDS)

    def test_which_kinds_have_one(self):
        # The kinds people start that are unusually high or low, then the kinds police start that are: never one too few to judge.
        self.assertEqual([(kind.name, by_officers) for kind, by_officers in build.flagged_kinds(SHOTS_BRIEF)], [("Shot Fired/Heard", False)])
        self.assertEqual([(kind.name, by_officers) for kind, by_officers in build.flagged_kinds(PLAN_BRIEF)], [("Crime Plan - High Visibility", True)])
        both = dataclasses.replace(SHOTS_BRIEF, kinds=dataclasses.replace(SHOTS_BRIEF.kinds, officers=[PLAN_KIND], few=[CRASH_KIND]))
        self.assertEqual([(kind.name, by_officers) for kind, by_officers in build.flagged_kinds(both)], [("Shot Fired/Heard", False), ("Crime Plan - High Visibility", True)])


class AUsualRangeOfOneNumberOrNone(unittest.TestCase):
    def test_none(self):
        told = said([0] * 12 + [61, 81], "Crime Plan - High Visibility", by_officers=True)
        self.assertEqual(told["headline"].text, "78213 had 81 high-visibility crime plan calls in October. There are usually none.")
        self.assertEqual(told["last"].text, "September was above it too, with 61 where there are usually none.")
        self.assertEqual(told["chart_caption"].text, "Calls a day, by month. The 12 months before had none. The last two bars are September and October.")
        self.assertEqual(told["chart_alt"].text, "Calls of this kind a day in 78213, each month from September 2025 to October 2026. The first twelve months had none. "
                                                 "September 2026 was 2.0 and October 2026 was 2.6.")
        self.assertIn("average of 0.0 a day", told["why"].text)

    def test_one_number(self):
        # A call a day, month after month: 31 in a month of 31 days and 30 in a month of 30, so each month's range is one number.
        steady = [30, 31, 30, 31, 31, 28, 31, 30, 31, 30, 31, 31]
        low = said(steady + [10, 10])
        self.assertEqual(low["headline"].text, "78213 had 10 fight calls in October. The usual count is 31.")
        self.assertEqual(low["last"].text, "September was below it too, with 10 against a usual 30.")
        high = said(steady + [60, 62])
        self.assertEqual(high["headline"].text, "78213 had 62 fight calls in October. The usual count is 31.")
        self.assertEqual(high["last"].text, "September was above it too, with 60 against a usual 30.")
        # And one call in every month: 1 to 1 for a month of any length, though a call a month is more a day in February than in March.
        ones = said([1] * 12 + [8, 8])
        self.assertEqual(ones["headline"].text, "78213 had 8 fight calls in October. The usual count is 1.")
        self.assertEqual(ones["last"].text, "September was above it too, with 8 against a usual 1.")
        self.assertIn("ranged from 0.03 to 0.04 a day", ones["chart_alt"].text)

    def test_each_month_goes_by_its_own_range(self):
        # One call in December 2025 and none in the other 11 months: 0 to 0.03 a day. That is none in September,
        # a month of 30 days, and 0 to 1 in October, a month of 31.
        values = [0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 5, 5]
        v = judged(values)
        self.assertEqual((v.last.usual_low, v.last.usual_high, v.this.usual_low, v.this.usual_high), (0, 0, 0, 1))
        told = said(values)
        self.assertEqual(told["headline"].text, "78213 had 5 fight calls in October. The usual range is 0 to 1.")
        self.assertEqual(told["last"].text, "September was above it too, with 5 where there are usually none.")
        # The 12 months had a call, so the chart gives a range and not "had none".
        self.assertIn("The first twelve months ranged from 0.000 to 0.032 a day.", told["chart_alt"].text)
        self.assertEqual(told["chart_caption"].text, "Calls a day, by month. The dashed lines mark the usual range, 0.000 to 0.032 a day. The last two bars are September and October.")
        self.assertEqual(told["began"].text, "No call of this kind is on record here before December 2025.")


class TheNumbers(unittest.TestCase):
    def test_the_two_months(self):
        self.assertEqual(SHOTS["months"], [{"month": "August 2026", "rate": "1.1", "count": "35 calls"}, {"month": "September 2026", "rate": "1.1", "count": "32 calls"}])

    def test_the_chart_and_its_table(self):
        chart = SHOTS["chart"]
        self.assertEqual(chart["caption"], "Calls a day, by month. The dashed lines mark the usual range, 1.6 to 3.4 a day. The last two bars are August and September.")
        self.assertEqual(chart["alt"], "Calls of this kind a day in 78213, each month from August 2025 to September 2026. The first twelve months ranged from "
                                       "1.6 to 3.4 a day. August 2026 was 1.1 and September 2026 was 1.1.")
        self.assertEqual((chart["first"], chart["last"], len(chart["bars"])), ("Aug 2025", "Sep 2026", 14))
        self.assertEqual(SHOTS["table"]["label"], "The 12 months before, August 2025 to July 2026, in calls a day")
        self.assertEqual([cell["rate"] for cell in SHOTS["table"]["cells"]], ["1.6", "1.6", "2.3", "2.6", "2.7", "2.7", "3.4", "2.5", "2.3", "2.2", "2.0", "1.7"])

    def test_why_it_was_flagged(self):
        self.assertEqual(SHOTS["why"], [
            "August and September were each lower than every one of the 12 months before them, and each was well below those months' average of 2.3 a day. "
            "A flag needs all of that, two months running.",
            "They are also the two lowest months for this kind of call here since the city's records begin, in January 2023."])

    def test_a_small_kind_says_it_cleared_the_chance_check(self):
        self.assertEqual(PLAN["why"][1:], [
            "They are also the two highest months for this kind of call here since the city's records begin, in January 2023.",
            "This kind of call averages under 30 a month here, where luck alone moves the count a long way. So each month also had to be higher than luck could explain: "
            "fewer than 1 time in 1,000."])
        self.assertIn("So each month also had to be lower than luck could explain", said([20, 22, 18, 21, 19, 20, 23, 18, 20, 21, 19, 22, 3, 2])["small"].text)
        self.assertEqual(len(SHOTS["why"]), 2)       # shots fired or heard average about 70 a month there

    def test_a_kind_that_began_inside_the_months_shown_says_when(self):
        # Automatic crash alerts: no call on record in 78213 before January 2026, and nine of the 12 months of its usual range are before that.
        self.assertEqual(CRASH["why"][2], "No call of this kind is on record here before January 2026.")
        self.assertEqual(min(m for m, n in TABLES.kinds["78213", "Automatic Crash Alert"].items() if int(n)), "2026-01")
        # Shots fired or heard are on record from the first month, and the crime plan from long before the months its receipt shows.
        for page in (SHOTS, PLAN):
            self.assertFalse([line for line in page["why"] if line.startswith("No call of this kind")])
        self.assertLess(min(m for m, n in TABLES.kinds["78213", "Crime Plan - High Visibility"].items() if int(n)), "2024-09")

    def test_a_kind_that_began_before_the_months_shown_does_not(self):
        # 78239's patrol-by calls in September 2025: on record from February 2023, a month after the records begin.
        _, _, page = receipt("78239", "2025-09", "Patrol By")
        self.assertEqual(min(m for m, n in TABLES.kinds["78239", "Patrol By"].items() if int(n)), "2023-02")
        self.assertFalse([line for line in page["why"] if line.startswith("No call of this kind")])


class TheDecimals(unittest.TestCase):
    """A receipt's per-day figures have one decimal. A kind of a few calls a month needs more to show what the receipt says."""

    def test_one_where_one_shows_it(self):
        self.assertEqual(sentences.places_for(SHOTS_KIND.verdict), 1)
        self.assertEqual(sentences.places_for(PLAN_KIND.verdict), 1)

    def test_two_for_a_kind_whose_average_would_read_as_nothing(self):
        v = CRASH_KIND.verdict
        self.assertEqual(sentences.rate(v.average_per_day), "0.0")       # 0.02 a day: at one decimal, "an average of 0.0 a day"
        self.assertEqual(sentences.places_for(v), 2)
        self.assertEqual(CRASH["months"], [{"month": "April 2026", "rate": "0.30", "count": "9 calls"}, {"month": "May 2026", "rate": "0.19", "count": "6 calls"}])
        self.assertEqual([cell["rate"] for cell in CRASH["table"]["cells"]][-3:], ["0.03", "0.14", "0.03"])
        self.assertIn("average of 0.02 a day", CRASH["why"][0])
        self.assertIn("the usual range, 0.00 to 0.14 a day", CRASH["chart"]["caption"])
        self.assertIn("Jan 2026 0.03, Feb 2026 0.14, Mar 2026 0.03.", CRASH["text"])

    def test_more_where_a_month_would_read_as_the_edge_it_is_past(self):
        # The range tops out at 108 calls in March, 3.48 a day, and October had 109, 3.52: both "3.5" at one decimal.
        v = judged([100, 101, 99, 100, 101, 90, 108, 100, 101, 99, 100, 101, 105, 109])
        self.assertEqual(v.status, "high")
        self.assertEqual((sentences.rate(v.this.per_day), sentences.rate(v.high_per_day)), ("3.5", "3.5"))
        self.assertEqual(sentences.places_for(v), 2)
        self.assertEqual((sentences.rate(v.this.per_day, 2), sentences.rate(v.high_per_day, 2)), ("3.52", "3.48"))

    def test_more_where_the_two_edges_of_the_range_would_read_alike(self):
        # A steady kind: 1.27 to 1.32 a day, which one decimal gives as "the usual range, 1.3 to 1.3 a day".
        v = judged([39, 40, 39, 41, 40, 36, 40, 38, 40, 39, 40, 40, 10, 10])
        self.assertEqual((v.status, sentences.rate(v.low_per_day), sentences.rate(v.high_per_day)), ("low", "1.3", "1.3"))
        self.assertEqual(sentences.rate(v.this.per_day), "0.3")      # the month itself reads well apart from the range
        self.assertEqual(sentences.places_for(v), 2)
        self.assertEqual((sentences.rate(v.low_per_day, 2), sentences.rate(v.high_per_day, 2)), ("1.27", "1.32"))

    def test_a_range_of_none_needs_no_more(self):
        self.assertEqual(sentences.places_for(judged([0] * 12 + [61, 81])), 1)

    def test_three_where_two_would_still_read_as_nothing(self):
        # One call in 12 months is 0.003 a day: "0.00" at two decimals.
        v = judged([0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 5, 5])
        self.assertEqual((sentences.rate(v.average_per_day, 2), sentences.rate(v.average_per_day, 3)), ("0.00", "0.003"))
        self.assertEqual(sentences.places_for(v), 3)

    def test_never_more_than_three(self):
        v = judged([0] * 12 + [61, 81])
        near = dataclasses.replace(v, high_per_day=v.this.per_day - Fraction(1, 100000))
        self.assertEqual(sentences.places_for(near), 3)

    def test_long_figures_go_three_months_to_a_row(self):
        # A quarter of the row holds "156.9" and not "0.000" at 390 px: at 320, eight receipts ran 2 or 3 px past the screen's edge.
        # Below 390 px every table is three to a row since December 8, 2026, whatever its figures (tests/test_languages.py).
        b = dataclasses.replace(SHOTS_BRIEF, month="2026-10")
        long = kinds.Kind("Shot Fired/Heard", judged([0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 5, 5]))
        tables = dataclasses.replace(TABLES, kinds={**TABLES.kinds, ("78213", "Shot Fired/Heard"): series([0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 5, 5])})
        page = build.kind_receipt_context(b, long, False, tables, AREAS, PULLED, WORDS)
        self.assertEqual([cell["rate"] for cell in page["table"]["cells"]][:4], ["0.000", "0.000", "0.000", "0.032"])
        self.assertTrue(page["table"]["wide"])
        self.assertIn('<div class="year wide">', build.render_receipt(page))
        # Two decimals of four characters, and one decimal of any length, keep four to a row: the zip's receipts are as they were.
        from tests import test_calls_receipt
        for other in (CRASH, SHOTS, test_calls_receipt.PAGE["78213"]):
            self.assertFalse(other["table"]["wide"])
            self.assertIn('<div class="year">', build.render_receipt(other))
        # A busy kind's "133.3" has five characters and one decimal, as a zip's "156.9" has: four to a row, as the mockup draws it.
        busy = [4000, 4100, 3950, 4050, 4000, 3700, 4100, 3950, 4050, 4000, 4100, 4050, 3000, 3000]
        tables = dataclasses.replace(TABLES, kinds={**TABLES.kinds, ("78213", "Shot Fired/Heard"): series(busy)})
        page = build.kind_receipt_context(b, kinds.Kind("Shot Fired/Heard", judged(busy)), False, tables, AREAS, PULLED, WORDS)
        self.assertEqual(max(len(cell["rate"]) for cell in page["table"]["cells"]), 5)
        self.assertFalse(page["table"]["wide"])
        self.assertEqual(max(len(cell["rate"]) for cell in CRASH["table"]["cells"]), 4)
        self.assertEqual(max(len(cell["rate"]) for cell in test_calls_receipt.PAGE["78213"]["table"]["cells"]), 4)
        self.assertEqual(build.WIDE_FIGURE, 5)

    def test_the_other_receipts_keep_one(self):
        from tests import test_calls_receipt
        self.assertEqual([month["rate"] for month in test_calls_receipt.PAGE["78213"]["months"]], ["65.6", "64.3"])


class WhatWasCountedAndTheSource(unittest.TestCase):
    def test_it_gives_the_citys_own_name_for_the_kind(self):
        self.assertEqual(SHOTS["counted"], [
            "Calls to San Antonio police that the city files as \"Shot Fired/Heard\", located in zip 78213, dated August 1 to September 30, 2026.",
            "Months are compared per day, because some are longer than others."])

    def test_a_kind_police_start_says_so(self):
        self.assertEqual(PLAN["counted"][1], "Months are compared per day, because some are longer than others. Police mostly start this kind themselves: "
                                             "work an officer starts, such as a traffic stop or a patrol past an address, is logged as a call.")

    def test_the_button_opens_the_two_months_of_that_kind(self):
        source = SHOTS["source"]
        self.assertEqual(source["open"], "Open these 67 records at the city")       # 35 in August and 32 in September
        self.assertEqual(urllib.parse.unquote(source["records"]),
                         "https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql=SELECT * FROM \"9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5\" "
                         "WHERE \"Postal_Code\"='78213' AND \"Problem\"='Shot Fired/Heard' AND \"Response_Date\">='2026-08-01' AND \"Response_Date\"<'2026-10-01'")
        self.assertNotIn(" ", source["records"])
        self.assertIn("Shot%20Fired%2FHeard", source["records"])
        self.assertEqual(source["dataset"], build.CALLS_DATASET)
        self.assertEqual(source["credit"], "SAPD Calls for Service, Open Data SA, City of San Antonio. License CC BY. "
                                           "Records through September 30, 2026, as pulled from the city's files on November 24, 2026.")

    def test_a_name_the_query_cannot_hold_is_refused(self):
        with self.assertRaises(ValueError):
            build.kind_records_address("78213", "Officer's Call", "2026-08", "2026-09")

    def test_keep_in_mind_for_a_kind_people_start(self):
        self.assertEqual(SHOTS["mind"], [
            "A call is a request for police, not a confirmed crime.",
            "Fewer calls of one kind can mean less of it happening, fewer people calling, or the city filing such calls under another kind. These figures cannot tell which.",
            "If the city later changes these records, this receipt changes with them, and the corrections log says so."])
        self.assertEqual(CRASH["mind"][1], "More calls of one kind can mean more of it happening, more people calling, or the city filing more calls under this kind. "
                                           "These figures cannot tell which.")

    def test_keep_in_mind_for_a_kind_police_start(self):
        self.assertEqual(PLAN["mind"], [
            "More of these calls can mean officers doing more of this work, or the city filing more of it under this kind. These figures cannot tell which.",
            "If the city later changes these records, this receipt changes with them, and the corrections log says so."])
        low = said([40] * 12 + [10, 10], "Patrol By", by_officers=True)
        self.assertEqual(low["mind"][0].text, "Fewer of these calls can mean officers doing less of this work, or the city filing it under another kind. These figures cannot tell which.")

    def test_a_zip_with_a_note_of_its_own_keeps_it(self):
        told = said([40] * 12 + [10, 10], zip_code="78216")
        self.assertEqual([line.text for line in told["mind"]][2], "78216 holds the airport and a large mall, so its counts reflect visitors as much as residents.")

    def test_a_problem_is_reported_with_the_claim(self):
        letter = urllib.parse.unquote(SHOTS["report"])
        self.assertIn("The receipt says: 78213 had 32 shots fired or heard calls in September. The usual range is 48 to 101.", letter)
        self.assertIn("Page: https://sazips.com/78213/2026-09/calls/shot-fired-heard", letter)


class TheAddress(unittest.TestCase):
    def test_it_is_the_citys_name_for_the_kind(self):
        for city_name, slug in (("Shot Fired/Heard", "shot-fired-heard"), ("Crime Plan - High Visibility", "crime-plan-high-visibility"), ("911 Hang Up", "911-hang-up"),
                                ("Burglary (In Progress)", "burglary-in-progress"), ("AOA INSPECTION", "aoa-inspection")):
            self.assertEqual(build.kind_slug(city_name), slug)
        self.assertEqual(build.kind_receipt_address("78213", "2026-09", "Shot Fired/Heard"), "78213/2026-09/calls/shot-fired-heard")

    def test_no_two_kinds_share_one(self):
        # Every kind in the city's file over the pinned 12 months.
        named = {city_name for (_, city_name) in starts.load(test_brief.CALL_TABLES / "starts.csv").cells}
        self.assertEqual(len(named), 153)
        slugs = {}
        for city_name in named:
            slugs.setdefault(build.kind_slug(city_name), set()).add(city_name)
        self.assertEqual({slug: names for slug, names in slugs.items() if len(names) > 1}, {})
        self.assertNotIn("", slugs)
        self.assertNotIn("index", slugs)       # the folder also holds the page for the zip's calls
        self.assertFalse([city_name for city_name in named if "'" in city_name])


class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = {name: build.render_receipt(page) for name, page in (("shots", SHOTS), ("plan", PLAN), ("crash", CRASH))}

    def test_a_kind_has_no_what_drove_it(self):
        for name, html in self.html.items():
            self.assertNotIn("What drove it", html)
            self.assertNotIn('id="drove"', html)
            self.assertNotIn("type-row", html)
        self.assertIsNone(SHOTS["types"])
        # The sections either side of it are there, in order.
        order = [self.html["shots"].index(f"<span>{heading}</span>") for heading in ("The numbers", "Why it was flagged", "What was counted", "Source")]
        self.assertEqual(order, sorted(order))

    def test_calls_are_not_crimes(self):
        for name, page in (("shots", SHOTS), ("plan", PLAN), ("crash", CRASH)):
            for text in (self.html[name], page["text"]):
                self.assertNotIn("offense", text.lower())
                self.assertNotIn("reported crime", text.lower())
                self.assertNotIn("type of", text.lower())

    def test_the_strip_the_title_and_the_copy_as_text(self):
        html = self.html["shots"]
        self.assertIn("<title>78213, September 2026: Shots fired or heard, how we know | SA Zips</title>", html)
        self.assertIn('href="../../../../78213/2026-09"', html)
        self.assertIn('<link rel="alternate" type="text/plain" href="../shot-fired-heard.txt">', html)
        self.assertIn('<link rel="stylesheet" href="../../../../assets/site.css">', html)
        self.assertIn("Unusually low", html)
        self.assertIn("Unusually high", self.html["plan"])

    def test_the_receipts_for_a_zip_still_have_their_list(self):
        from tests import test_calls_receipt, test_site
        self.assertIn('id="drove"', build.render_receipt(test_calls_receipt.PAGE["78213"]))
        self.assertIn("What drove it", build.render_receipt(test_site.receipt("78216")))


class TheCopyAsText(unittest.TestCase):
    def test_shots_whole(self):
        self.assertEqual(SHOTS["text"].splitlines(), [
            "SA Zips receipt · police calls · Shots fired or heard · zip 78213 · September 2026",
            "",
            "Finding: Unusually low. 78213 had 32 shots fired or heard calls in September. The usual range is 48 to 101. "
            "August was below its range too, with 35 against a usual 49 to 105.",
            "August and September were each lower than every one of the 12 months before them, and each was well below those months' average of 2.3 a day. "
            "A flag needs all of that, two months running. They are also the two lowest months for this kind of call here since the city's records begin, in January 2023.",
            "The 12 months before, in calls a day: Aug 2025 1.6, Sep 2025 1.6, Oct 2025 2.3, Nov 2025 2.6, Dec 2025 2.7, Jan 2026 2.7, Feb 2026 3.4, Mar 2026 2.5, "
            "Apr 2026 2.3, May 2026 2.2, Jun 2026 2.0, Jul 2026 1.7.",
            "",
            "Calls to San Antonio police that the city files as \"Shot Fired/Heard\", located in zip 78213, dated August 1 to September 30, 2026. "
            "Months are compared per day, because some are longer than others.",
            WORDS.raw("receipt.kind.text.rule"),
            "Keep in mind: A call is a request for police, not a confirmed crime. Fewer calls of one kind can mean less of it happening, fewer people calling, "
            "or the city filing such calls under another kind. These figures cannot tell which. If the city later changes these records, this receipt changes with them, "
            "and the corrections log says so. This is not a ranking. Each zip is compared only with its own past.",
            "SAPD Calls for Service, Open Data SA, City of San Antonio. License CC BY. Records through September 30, 2026, as pulled from the city's files on November 24, 2026. "
            "The city shows its records as they are today. This page counts them as they were on November 24, 2026, so the two counts can differ.",
            "",
            "How to cite: SA Zips, zip 78213, police calls, Shots fired or heard, September 2026, https://sazips.com/78213/2026-09/calls/shot-fired-heard. "
            "Data: SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.",
            "This receipt: https://sazips.com/78213/2026-09/calls/shot-fired-heard"])

    def test_the_rule_is_worded_for_a_kind(self):
        rule = WORDS.raw("receipt.kind.text.rule")
        self.assertTrue(rule.startswith("The rule: a kind of call in a zip is unusually high or unusually low when this month and last month are both outside its usual range"))
        self.assertIn("A kind that averages under 30 a month must also clear a chance check", rule)
        # It is the receipt's rule but for whose it is.
        self.assertEqual(rule.replace("a kind of call in a zip is", "a zip is").replace("A kind that averages", "A zip, or a type within it, that averages"), WORDS.raw("receipt.text.rule"))

    def test_when_the_kind_began_is_in_it(self):
        self.assertIn("in January 2023. No call of this kind is on record here before January 2026. This kind of call averages under 30 a month here", CRASH["text"])

    def test_the_other_two_receipts_read_as_they_did(self):
        from tests import test_calls_receipt
        self.assertTrue(test_calls_receipt.PAGE["78213"]["text"].startswith("SA Zips receipt · police calls · zip 78213 · August 2026\n"))
        self.assertIn("Jul 2025 74.0, Aug 2025 70.7,", test_calls_receipt.PAGE["78213"]["text"])


class TheBriefLinksIt(unittest.TestCase):
    def test_a_flagged_kinds_row_opens_its_receipt_and_no_other_row_does(self):
        context = build.brief_context(SHOTS_BRIEF, TABLES, AREAS, PULLED, WORDS)
        rows = [row for part in context["calls"]["parts"] for row in part["rows"]]
        self.assertEqual([(row["name"], row["how"]) for row in rows if row["how"]],
                         [("Shots fired or heard", {"href": "../../78213/2026-09/calls/shot-fired-heard", "label": "How we know"})])
        # Welfare checks were above their usual range that month, for one month: no flag, no link.
        welfare = next(row for row in rows if row["name"] == "Welfare check")
        self.assertEqual((welfare["status"], welfare["how"]), ("Above its usual range", None))
        page = build.render_brief(context)
        self.assertIn('<span class="named"><span class="name">Shots fired or heard</span><span class="label mark low">Unusually low</span>'
                      '<a class="text-link" href="../../78213/2026-09/calls/shot-fired-heard">How we know</a></span>', page)
        self.assertEqual(page.count(">How we know</a>"), 1)

    def test_a_kind_police_start_has_the_link_too(self):
        context = build.brief_context(PLAN_BRIEF, TABLES, AREAS, PULLED, WORDS)
        officers = next(part for part in context["calls"]["parts"] if part["key"] == "officers")
        self.assertEqual([(row["name"], row["how"] and row["how"]["href"]) for row in officers["rows"] if row["how"]],
                         [("Crime plan, high visibility", "../../78213/2025-10/calls/crime-plan-high-visibility")])

    def test_the_briefs_copy_as_text_gives_the_address_with_the_kind(self):
        text = build.brief_context(SHOTS_BRIEF, TABLES, AREAS, PULLED, WORDS)["text"]
        self.assertIn("Outside their usual range: Shots fired or heard 32 (usual 48 to 101, unusually low; how we know: https://sazips.com/78213/2026-09/calls/shot-fired-heard); "
                      "Welfare check 120 (usual 79 to 113, above its usual range).", text)
        self.assertEqual(text.count("how we know:"), 1)

    def test_october_has_no_flagged_kind_in_the_pinned_zips_and_no_link(self):
        for page in test_brief.PAGES.values():
            self.assertFalse([row for part in page["calls"]["parts"] for row in part["rows"] if row["how"]])
            self.assertNotIn("how we know", page["text"].lower())


class WhatIsWritten(unittest.TestCase):
    def test_each_flagged_kind_gets_a_receipt_and_its_copy_as_text(self):
        # The zip's calls are not flagged that month: the kind's receipt does not wait on one for the zip.
        self.assertFalse(SHOTS_BRIEF.calls.flagged)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(build.brief_module, "build", lambda tables, zip_code, month: SHOTS_BRIEF):
            written = build.build_briefs(TABLES, test_brief.AREAS_PATH, "2026-09", PULLED, folder, zips=["78213"])
            self.assertEqual(sorted(str(path.relative_to(folder)) for path in written),
                             ["78213/2026-09.json", "78213/2026-09.txt", "78213/2026-09/calls/shot-fired-heard.json", "78213/2026-09/calls/shot-fired-heard.txt", "78213/2026-09/calls/shot-fired-heard/index.html",
                              "78213/2026-09/index.html", "78213/map.svg"])
            self.assertEqual((Path(folder) / "78213/2026-09/calls/shot-fired-heard.txt").read_text(encoding="utf-8"), SHOTS["text"])
            self.assertEqual((Path(folder) / "78213/2026-09/calls/shot-fired-heard/index.html").read_text(encoding="utf-8"), build.render_receipt(SHOTS))
            self.assertIn('href="../../78213/2026-09/calls/shot-fired-heard">How we know</a>', (Path(folder) / "78213/2026-09/index.html").read_text(encoding="utf-8"))

    def test_a_kind_police_start_gets_one_too(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(build.brief_module, "build", lambda tables, zip_code, month: PLAN_BRIEF):
            written = build.build_briefs(TABLES, test_brief.AREAS_PATH, "2025-10", PULLED, folder, zips=["78213"])
            self.assertIn("78213/2025-10/calls/crime-plan-high-visibility/index.html", [str(path.relative_to(folder)) for path in written])


if __name__ == "__main__":
    unittest.main()
