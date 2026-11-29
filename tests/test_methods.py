"""The methods page: every figure it states comes from the pinned tables, and its sentences come from the strings file.

The figures below are the ones on design/mockups/AlmanacMethods.dc.html. scripts/compare_page.py goes further and
compares the built page with that mockup pixel by pixel; that needs a browser, so it is not part of these tests.
"""

import re
import unittest
from fractions import Fraction
from pathlib import Path

from sazips import edition, methods, rules, sentences
from sazips.site import build

FIXTURES = Path(__file__).parent / "fixtures"
COUNTS = FIXTURES / "counts-2026-11-25"
CALL_TABLES = FIXTURES / "calls-2026-11-25"
TYPES = FIXTURES / "types-2026-11-25" / "worked-examples.csv"
TABLES = build.load_tables(COUNTS / "offenses.csv", COUNTS / "calls.csv", TYPES, FIXTURES / "groups-2026-11-26" / "offense-groups.csv", TYPES,
                           CALL_TABLES / "waits.csv", CALL_TABLES / "outcomes.csv", CALL_TABLES / "starts.csv",
                           FIXTURES / "types-2026-11-25" / "city-offenses.csv", CALL_TABLES / "city-waits.csv")
WORDS = sentences.Words.load("en")
MONTH, PULLED = "2026-10", "2026-11-24"
FACTS = methods.facts(TABLES, MONTH)
SAID = {key: line.text for key, line in sentences.methods(WORDS, FACTS).items()}
PAGE = build.methods_context(TABLES, MONTH, PULLED, WORDS)


class TheFigures(unittest.TestCase):
    """sazips/methods.py gathers them. Nothing here is worded yet."""

    def test_what_the_two_files_hold(self):
        self.assertEqual((FACTS.offenses, FACTS.calls, FACTS.first, FACTS.first_judged), (559_843, 6_577_152, "2023-01", "2024-02"))
        self.assertEqual(round(FACTS.no_zip * 100), 3)                    # about 3 calls in 100 list no zip

    def test_zips_outside_their_range_by_chance(self):
        # A usual range is the lowest and highest of 12 months, so a level count lands outside it 2 months in 13.
        self.assertEqual((FACTS.judged, methods.OUTSIDE_BY_CHANCE, FACTS.by_chance), (51, Fraction(2, 13), 8))

    def test_the_calls_that_cannot_be_timed(self):
        # Of the city's 1,663,234 non-emergency calls in the 12 months: 399,719 with no arrival, 478,925 an officer started.
        self.assertEqual((FACTS.no_arrival, FACTS.by_officer), (Fraction(399_719, 1_663_234), Fraction(478_925, 1_663_234)))

    def test_what_is_not_covered(self):
        self.assertEqual(FACTS.cities, ("Alamo Heights", "Balcones Heights", "Castle Hills", "China Grove", "Elmendorf", "Helotes", "Hill Country Village",
                                        "Hollywood Park", "Kirby", "Leon Valley", "Live Oak", "Olmos Park", "Shavano Park", "Terrell Hills", "Universal City", "Windcrest"))
        self.assertEqual(FACTS.partly, 30)

    def test_the_two_examples(self):
        # Each is picked by the same rule: of the zips that fit, the one with the most offenses that month. The first is
        # a flagged zip, as in the front page's box. The second is one month outside its range and past its flag line.
        low, below = FACTS.flagged, FACTS.one_month
        self.assertEqual((low.zip_code, low.verdict.status, round(low.line_per_day, 1), methods.axis(low)), ("78216", rules.LOW, 14.0, (12.5, 19.5)))
        self.assertEqual((below.zip_code, below.verdict.status, round(below.line_per_day, 1), methods.axis(below)), ("78227", rules.BELOW, 10.6, (9.5, 14.0)))

    def test_the_second_example_is_the_largest_zip_that_fits(self):
        ed = edition.build(TABLES.offenses, MONTH)
        fits = {zip_code: ed.zips[zip_code].this.count for zip_code in ed.judged if methods.Example(zip_code, ed.zips[zip_code]).one_month_out}
        self.assertEqual(fits, {"78213": 171, "78221": 228, "78227": 311, "78230": 254})
        # 78205 and 78223 are outside their range both months without being flagged, and 78222 is outside for one month
        # without passing its flag line. None of them is what the example shows.
        for zip_code in ("78205", "78223", "78222", "78216"):
            self.assertFalse(methods.Example(zip_code, ed.zips[zip_code]).one_month_out, zip_code)

    def test_a_month_without_both_examples_stops_the_build(self):
        import dataclasses
        from unittest import mock
        for missing, reason in (({"one_month": None}, "no zip one month outside its range and past its flag line"), ({"flagged": None}, "no flagged zip")):
            with mock.patch.object(build.methods_module, "facts", return_value=dataclasses.replace(FACTS, **missing)):
                with self.assertRaisesRegex(ValueError, reason):
                    build.methods_context(TABLES, MONTH, PULLED, WORDS)


class TheSentences(unittest.TestCase):
    def test_the_lines_with_a_figure_in_them(self):
        self.assertTrue(SAID["offenses"].endswith("It holds 559,843 offenses since January 2023."))
        self.assertTrue(SAID["calls"].endswith("It holds 6.58 million calls since January 2023."))
        self.assertTrue(SAID["zip"].endswith("About 3 in 100 calls list no zip, and count only toward the city total."))
        self.assertTrue(SAID["outside"].endswith("About 8 of 51 zips land here every month by chance."))
        self.assertIn("fewer than 30 a month", SAID["few"])
        self.assertIn("less than 1 time in 1,000", SAID["few"])
        self.assertEqual(SAID["examples"], "Two examples from October")
        self.assertEqual(SAID["front"], "The front page counts only the zips judged on reported crime, 51 today. Any page calls out at most three things.")
        self.assertTrue(SAID["dates"].endswith("The city's files start in January 2023, so February 2024 is the first month that can be judged."))
        self.assertEqual(SAID["left"], "Calls with no recorded arrival, about 1 in 4, cannot be timed. Waits under four seconds, about 3 in 10, are calls an officer "
                                       "started, and the city leaves those out too. Every brief says how many calls were timed. Waits appear once a zip has 100 timed "
                                       "calls in the last 12 months, and for an hour of the day once it has 50.")
        self.assertTrue(SAID["rows"].startswith("Each kind with at least 50 calls has its own row"))
        self.assertTrue(SAID["cities"].startswith("Sixteen other cities touch these zips"))
        self.assertTrue(SAID["names"].endswith("Terrell Hills, Universal City and Windcrest."))
        self.assertTrue(SAID["zips"].startswith("Of the 51 zips judged on reported crime, 30 include land outside San Antonio."))

    def test_the_example_of_a_flagged_zip(self):
        said = {key: line.text for key, line in sentences.methods_example(WORDS, FACTS.flagged).items()}
        self.assertEqual((said["line"], said["usual"], said["both"]), ("Flag line, 14.0", "Usual range, 14.3 to 18.8", "Sep 12.9, Oct 13.3"))
        self.assertEqual(said["said"], "The 12 months before September ran from 14.3 to 18.8 offenses a day and averaged 16.5. Two standard deviations below that "
                                       "average is 14.0. September came in at 12.9 a day and October at 13.3. Both are past the line, so the zip is flagged.")

    def test_the_example_of_one_month_outside(self):
        said = {key: line.text for key, line in sentences.methods_example(WORDS, FACTS.one_month).items()}
        self.assertEqual((said["line"], said["usual"], said["this"], said["last"]), ("Flag line, 10.6", "Usual range, 10.5 to 13.6", "Oct 10.0", "Sep 11.2"))
        self.assertEqual(said["said"], "October's 10.0 offenses a day is below the usual range of 10.5 to 13.6, and past the flag line of 10.6. September, at 11.2, "
                                       "was inside the range. That makes one month, not two, so it is not flagged.")

    def test_a_case_with_no_wording_yet_is_refused_and_not_written_by_the_build(self):
        # 78235 is unusually high. The page has wording for a zip that is unusually low, and for one a month below its range.
        high = methods.Example("78235", edition.build(TABLES.offenses, MONTH).zips["78235"])
        with self.assertRaisesRegex(ValueError, "no wording for an example that is high"):
            sentences.methods_example(WORDS, high)

    def test_a_count_that_opens_a_sentence_is_a_word_up_to_twenty(self):
        self.assertEqual([WORDS.spelled(n) for n in (3, 11, 16, 20, 21)], ["three", "eleven", "sixteen", "twenty", "21"])
        self.assertEqual(WORDS.count(16), "16")            # elsewhere a count past ten stays in digits


class ThePage(unittest.TestCase):
    def test_where_each_example_sits_on_its_bar(self):
        flagged, one_month = PAGE["judged"]["examples"]
        self.assertEqual(flagged["bar"], {"band_left": "25.6", "band_width": "64.9", "usual_at": "58.0", "line_at": "21.5", "last_at": "5.7", "this_at": "10.8",
                                          "together": True, "end": "left"})
        self.assertEqual((one_month["bar"]["this_at"], one_month["bar"]["last_at"], one_month["bar"]["together"]), ("11.8", "37.8", False))
        self.assertEqual((flagged["mark"], flagged["status"]["label"], one_month["mark"], one_month["status"]["label"]), ("low", "Unusually low", "", "Below its usual range"))
        self.assertEqual((flagged["link"]["href"], one_month["link"]["href"]), ("../78216/2026-10/offenses", "../78227/2026-10"))

    def test_every_name_is_listed_in_the_sites_own_order_and_folds_after_eight(self):
        offenses, calls = PAGE["names"]["offenses"], PAGE["names"]["calls"]
        self.assertEqual((len(offenses), len(calls), PAGE["names"]["offenses_show"], PAGE["names"]["calls_show"]), (24, 149, "Show all 24 types", "Show all 149 kinds"))
        self.assertEqual([row["says"] for row in offenses[:3]], ["Animal cruelty", "Arson", "Assault"])
        self.assertEqual((calls[0], calls[2]["says"]), ({"says": "911 hang-up", "city": "911 Hang Up", "more": False}, "Air operations area inspection"))
        for rows in (offenses, calls):
            self.assertEqual([row["more"] for row in rows], [False] * 8 + [True] * (len(rows) - 8))
            self.assertEqual([row["says"].lower() for row in rows], sorted(row["says"].lower() for row in rows))

    def test_as_html(self):
        page = build.render_methods(PAGE)
        self.assertNotRegex(page, r"\{\{|\}\}|\{%|None|Undefined")
        self.assertEqual((page.count("<h1"), page.count('<section class="section"')), (1, 9))
        self.assertEqual(len(re.findall(r'<div class="row more">', page)), (24 - 8) + (149 - 8))
        # Nothing is loaded from a third party: the only addresses off the site are links to the city and to the maker.
        self.assertNotRegex(page, r'(src|href)="(https?:)?//(?!data\.sanantonio\.gov|zoller\.ai)')
        self.assertNotRegex(page, r'src="(https?:)?//')

    def test_the_page_is_dated_like_every_other(self):
        self.assertEqual(PAGE["dates"], ["Records through October 31, 2026, as pulled from the city's files on November 24, 2026.",
                                         "If the city later changes a number shown here, the corrections log says so."])
        page = build.render_methods(PAGE)
        self.assertLess(page.index("How current this is"), page.index("Records through October 31, 2026"))
        self.assertLess(page.index("Records through October 31, 2026"), page.index(PAGE["page"]["foot"]["source"]))

    def test_the_code_is_not_linked_while_the_repository_is_private(self):
        self.assertIsNone(build.CODE)
        self.assertEqual([link["label"] for link in PAGE["check"]], ["See a receipt", "Corrections log"])
        self.assertNotIn("github.com", build.render_methods(PAGE))


if __name__ == "__main__":
    unittest.main()
