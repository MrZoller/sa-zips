"""The methods page: every figure it states comes from the pinned tables, and its sentences come from the strings file.

The figures below are the ones on design/mockups/AlmanacMethods.dc.html. scripts/compare_page.py goes further and
compares the built page with that mockup pixel by pixel; that needs a browser, so it is not part of these tests.
"""

import contextlib
import html
import io
import re
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from sazips import brief, edition, methods, months, rules, sentences
from sazips.site import build, copies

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

    def test_above_or_below_covers_two_months_outside_by_too_little(self):
        # The page once said such a zip was "not for two months running" outside its range. In October two of the nine
        # were: 78205 above both months and 78223 below both, and neither far enough out both times to be flagged.
        ed = edition.build(TABLES.offenses, MONTH)
        outside = {zip_code: v for zip_code, v in ed.zips.items() if v.status in (rules.ABOVE, rules.BELOW)}
        both = sorted(zip_code for zip_code, v in outside.items() if v.last.side == v.this.side)
        self.assertEqual((len(outside), both, [outside[zip_code].flagged for zip_code in both]), (9, ["78205", "78223"], [False, False]))

    def test_how_often_luck_alone_flags_a_zip(self):
        # About 1 month in 150 for each zip (scripts/flag_chance.py), so among 51 zips one flag every 2.9 months: "three".
        import dataclasses
        self.assertEqual((methods.FLAGGED_BY_CHANCE, FACTS.judged, FACTS.months_a_flag), (Fraction(1, 150), 51, 3))
        between = lambda judged: dataclasses.replace(FACTS, judged=judged).months_a_flag
        self.assertEqual([judged for judged in range(30, 80) if between(judged) == 3], list(range(43, 61)))
        self.assertTrue(sentences.methods(WORDS, dataclasses.replace(FACTS, judged=67))["why"].text.endswith("about one zip every two months."))
        with self.assertRaisesRegex(ValueError, "no wording for a flag by chance every 1 month among 120 zips"):
            sentences.methods(WORDS, dataclasses.replace(FACTS, judged=120))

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


class TheSentences(unittest.TestCase):
    def test_the_lines_with_a_figure_in_them(self):
        self.assertTrue(SAID["offenses"].endswith("It holds 559,843 offenses since January 2023."))
        self.assertTrue(SAID["calls"].endswith("It holds 6.58 million calls since January 2023."))
        self.assertTrue(SAID["zip"].endswith("About 3 in 100 calls list no zip, and count only toward the city total."))
        self.assertEqual(SAID["outside"], "Outside the range this month, but not by a wide margin two months running. It is not flagged. "
                                          "About 8 of 51 zips land here every month by chance.")
        self.assertIn("fewer than 30 a month", SAID["few"])
        self.assertIn("less than 1 time in 1,000", SAID["few"])
        self.assertEqual(SAID["examples"], "Two examples from October")
        self.assertEqual(SAID["why"], "One month outside the range happens often by chance. Two in a row rarely does: about one zip every three months.")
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

    def test_the_other_side_has_the_same_sentences_with_one_word_changed(self):
        # The owner approved both on November 28, 2026: "below" becomes "above", and nothing else moves.
        example = WORDS.raw("methods.example")
        self.assertEqual(example["high"], example["low"].replace("Two standard deviations below that average", "Two standard deviations above that average"))
        self.assertEqual(example["above"], example["below"].replace("is below the usual range", "is above the usual range"))
        # April 2026 had both: 78225 unusually high, and 78212 a month above its range and past its flag line.
        flagged, one_month = methods.picked(edition.build(TABLES.offenses, "2026-04"))
        self.assertEqual((flagged.zip_code, flagged.verdict.status, one_month.zip_code, one_month.verdict.status), ("78225", rules.HIGH, "78212", rules.ABOVE))
        self.assertEqual(sentences.methods_example(WORDS, flagged)["said"].text,
                         "The 12 months before March ran from 1.96 to 2.52 offenses a day and averaged 2.17. Two standard deviations above that average is 2.49. "
                         "March came in at 2.55 a day and April at 2.77. Both are past the line, so the zip is flagged.")
        self.assertEqual(sentences.methods_example(WORDS, one_month)["said"].text,
                         "April's 10.6 offenses a day is above the usual range of 8.0 to 9.8, and past the flag line of 9.9. March, at 9.6, was inside the range. "
                         "That makes one month, not two, so it is not flagged.")

    def test_figures_that_would_read_alike_get_a_second_decimal(self):
        # At one decimal April 2026's example read "above that average is 2.5. March came in at 2.5 a day": March was 2.55
        # against a line of 2.49. The owner chose on November 28, 2026: two decimals, in such an example only.
        month, shown = months.shift(TABLES.offenses.first, 13), {}
        while month <= MONTH:
            for example in methods.picked(edition.build(TABLES.offenses, month)):
                if example:
                    shown[month, example.zip_code] = example.places
            month = months.shift(month, 1)
        self.assertEqual({key for key, places in shown.items() if places != 1}, {("2024-02", "78251"), ("2025-07", "78221"), ("2026-03", "78225"), ("2026-04", "78225")})
        self.assertEqual((len(shown), max(shown.values()), FACTS.flagged.places, FACTS.one_month.places), (51, 2, 1, 1))
        # Every figure in such an example has the second decimal, on its bar and under it, and each now differs from the line it is past.
        low = methods.picked(edition.build(TABLES.offenses, "2024-02"))[0]
        said = {key: line.text for key, line in sentences.methods_example(WORDS, low).items()}
        self.assertEqual((said["line"], said["usual"], said["both"]), ("Flag line, 11.82", "Usual range, 11.87 to 14.39", "Jan 11.29, Feb 11.76"))
        self.assertIn("averaged 13.42. Two standard deviations below that average is 11.82. January came in at 11.29 a day and February at 11.76.", said["said"])
        # Its wider labels are given more room on the bar.
        self.assertEqual((build.example_bar(low)["usual_at"], build.example_bar(low)["last_under"]), ("62.0", "12.0"))

    def test_a_rate_rounds_halves_up_at_any_number_of_decimals(self):
        self.assertEqual([sentences.rate(Fraction(255, 100), 2), sentences.rate(2.494, 2), sentences.rate(Fraction(1, 3)), sentences.rate(Fraction(5, 100)),
                          sentences.rate(13.25), sentences.rate(Fraction(1005, 100), 2), sentences.rate(Fraction(7, 2), 3)],
                         ["2.55", "2.49", "0.3", "0.1", "13.3", "10.05", "3.500"])

    def test_a_zip_that_is_neither_kind_of_example_is_refused(self):
        # 78205 is above its range for a second month without being flagged: no sentence on the page describes that.
        other = methods.Example("78205", edition.build(TABLES.offenses, MONTH).zips["78205"])
        with self.assertRaisesRegex(ValueError, "no wording for an example that is above after a month above its range"):
            sentences.methods_example(WORDS, other)

    def test_the_heading_says_how_many_examples_the_month_has(self):
        import dataclasses
        heading = lambda **missing: sentences.methods(WORDS, dataclasses.replace(FACTS, **missing)).get("examples")
        self.assertEqual(heading().text, "Two examples from October")
        self.assertEqual(heading(flagged=None).text, "One example from October")
        self.assertEqual(heading(one_month=None).text, "One example from October")
        self.assertIsNone(heading(flagged=None, one_month=None))

    def test_a_count_that_opens_a_sentence_is_a_word_up_to_twenty(self):
        self.assertEqual([WORDS.spelled(n) for n in (3, 11, 16, 20, 21)], ["three", "eleven", "sixteen", "twenty", "21"])
        self.assertEqual(WORDS.count(16), "16")            # elsewhere a count past ten stays in digits


class ThePage(unittest.TestCase):
    def test_where_each_example_sits_on_its_bar(self):
        flagged, one_month = PAGE["judged"]["examples"]
        self.assertEqual(flagged["bar"], {"band_left": "25.6", "band_width": "64.9", "usual_at": "58.0", "line_at": "21.5", "line_end": "start", "last_at": "5.7",
                                          "this_at": "10.8", "last_under": "10.0", "this_under": "10.8", "together": True, "end": "left"})
        self.assertEqual((one_month["bar"]["this_at"], one_month["bar"]["last_at"], one_month["bar"]["together"]), ("11.8", "37.8", False))
        self.assertEqual((flagged["mark"], flagged["status"]["label"], one_month["mark"], one_month["status"]["label"]), ("low", "Unusually low", "", "Below its usual range"))
        self.assertEqual((flagged["link"]["href"], one_month["link"]["href"]), ("../78216/2026-10/offenses", "../78227/2026-10"))

    def test_a_label_gives_way_to_stay_on_the_bar_and_clear_of_its_neighbour(self):
        picked = lambda month: methods.picked(edition.build(TABLES.offenses, month))
        # November 2024: the month's mark sits 3.5% along, and its label is centred no nearer the end than 10%.
        bar = build.example_bar(picked("2024-11")[1])
        self.assertEqual((bar["this_at"], bar["this_under"], bar["last_at"], bar["last_under"], bar["together"]), ("3.5", "10.0", "42.7", "42.7", False))
        # July 2024, on the high side: the flag line's label is at the far end, and the range's label stays clear of it.
        bar = build.example_bar(picked("2024-07")[1])
        self.assertEqual((bar["line_end"], bar["usual_at"], bar["this_at"], bar["this_under"]), ("end", "44.0", "94.7", "90.0"))
        # October 2026 sits where its figures put it: nothing had to give way but one label that shares its mark's end.
        for example in (FACTS.flagged, FACTS.one_month):
            bar, v = build.example_bar(example), example.verdict
            low, high = methods.axis(example)
            centre = (float(v.low_per_day) + float(v.high_per_day)) / 2
            self.assertEqual(bar["usual_at"], f"{round((centre - low) / (high - low) * 100, 1):.1f}")
        self.assertEqual(build.example_bar(FACTS.one_month)["this_under"], build.example_bar(FACTS.one_month)["this_at"])

    def test_a_month_shows_the_examples_it_has(self):
        import dataclasses
        from unittest import mock

        def page(**missing):
            with mock.patch.object(build.methods_module, "facts", return_value=dataclasses.replace(FACTS, **missing)):
                context = build.methods_context(TABLES, MONTH, PULLED, WORDS)
            return context, build.render_methods(context)

        # A month with no flagged zip: the other example alone. Its receipt is the list of every zip, in the front page's words.
        context, html = page(flagged=None)
        self.assertEqual(([shown["zip"] for shown in context["judged"]["examples"]], context["judged"]["examples_heading"]), (["78227"], "One example from October"))
        self.assertEqual((html.count('<figure class="example">'), context["check"]),
                         (1, [{"href": "../2026-10/zips", "label": "See all 51 zips"}, {"href": build.CODE, "label": "The code"},
                              {"href": "../corrections", "label": "Corrections log"}]))
        self.assertEqual(context["check"][0]["label"], WORDS.raw("ui.front.box_all_link").format(judged=51))
        context, html = page(one_month=None)
        self.assertEqual(([shown["zip"] for shown in context["judged"]["examples"]], context["judged"]["examples_heading"]), (["78216"], "One example from October"))
        self.assertEqual(context["judged"]["examples"][0]["link"]["href"], "../78216/2026-10/offenses")
        context, html = page(flagged=None, one_month=None)
        self.assertEqual((context["judged"]["examples"], context["judged"]["examples_heading"], html.count('<figure class="example">')), ([], None, 0))
        self.assertNotIn("example from", html)
        self.assertNotRegex(html, r"\{\{|None|Undefined")

    def test_an_example_opens_its_brief_only_when_the_site_has_it(self):
        # As a bordering zip on a brief's map does. The example is still the one the rule picks.
        link = lambda **given: build.methods_context(TABLES, MONTH, PULLED, WORDS, **given)["judged"]["examples"][1]["link"]
        self.assertEqual(link(), {"href": "../78227/2026-10", "label": "See its brief"})
        self.assertEqual(link(briefed=("78213", "78227")), {"href": "../78227/2026-10", "label": "See its brief"})
        self.assertIsNone(link(briefed=("78213", "78239")))
        page = build.render_methods(build.methods_context(TABLES, MONTH, PULLED, WORDS, briefed=("78213", "78239")))
        self.assertEqual((page.count('<figure class="example">'), page.count("See its brief"), page.count("See its receipt"), page.count(">78227<")), (2, 0, 1, 1))

    def test_only_the_newest_edition_writes_the_page(self):
        # The page is the site's, not a month's: rebuilding an older month must not put that month's figures on it.
        import tempfile
        fixtures = FIXTURES
        tables = [str(COUNTS / "offenses.csv"), str(fixtures / "areas-2026-11-25" / "areas.csv"), MONTH, "--pulled", PULLED,
                  "--types", str(TYPES), "--reports", str(fixtures / "reports-2026-11-25" / "reports.csv"),
                  "--groups", str(fixtures / "groups-2026-11-26" / "offense-groups.csv"), "--city-types", str(fixtures / "types-2026-11-25" / "city-offenses.csv"),
                  "--calls", str(COUNTS / "calls.csv"), "--kinds", str(TYPES), "--waits", str(CALL_TABLES / "waits.csv"),
                  "--outcomes", str(CALL_TABLES / "outcomes.csv"), "--starts", str(CALL_TABLES / "starts.csv"), "--city-waits", str(CALL_TABLES / "city-waits.csv")]
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build.main(tables + ["--out", out]), 0)
            self.assertTrue((Path(out) / "78213" / "2026-10" / "index.html").exists())
            self.assertFalse((Path(out) / "methods").exists())
            self.assertEqual(build.main(tables + ["--out", out, "--latest"]), 0)
            page = (Path(out) / "methods" / "index.html").read_text()
            # These tables hold two zips' briefs, and the second example's zip is not one of them: it is shown without the link.
            self.assertEqual((page.count(">78227<"), page.count("See its brief"), page.count("See its receipt")), (1, 0, 1))

    def test_the_examples_of_every_month_on_file_can_be_worded(self):
        # Of the 33 months the rule can judge, 20 have both examples, 11 have one and 2 have none.
        month, shown = months.shift(TABLES.offenses.first, 13), []
        while month <= MONTH:
            examples = [example for example in methods.picked(edition.build(TABLES.offenses, month)) if example]
            for example in examples:
                sentences.methods_example(WORDS, example)
                build.example_bar(example)
            shown.append(len(examples))
            month = months.shift(month, 1)
        self.assertEqual((len(shown), shown.count(2), shown.count(1), shown.count(0)), (33, 20, 11, 2))

    def test_every_name_is_listed_in_the_sites_own_order_and_folds_after_eight(self):
        offenses, calls = PAGE["names"]["offenses"], PAGE["names"]["calls"]
        self.assertEqual((len(offenses), len(calls), PAGE["names"]["offenses_show"], PAGE["names"]["calls_show"]), (24, 150, "Show all 24 types", "Show all 150 kinds"))
        self.assertEqual([row["says"] for row in offenses[:3]], ["Animal cruelty", "Arson", "Assault"])
        self.assertEqual((calls[0], calls[2]["says"]), ({"says": "911 hang-up", "city": "911 Hang Up", "more": False}, "Air operations area inspection"))
        for rows in (offenses, calls):
            self.assertEqual([row["more"] for row in rows], [False] * 8 + [True] * (len(rows) - 8))
            self.assertEqual([row["says"].lower() for row in rows], sorted(row["says"].lower() for row in rows))

    def test_as_html(self):
        page = build.render_methods(PAGE)
        self.assertNotRegex(page, r"\{\{|\}\}|\{%|None|Undefined")
        self.assertEqual((page.count("<h1"), page.count('<section class="section"')), (1, 9))
        self.assertEqual(len(re.findall(r'<div class="row more">', page)), (24 - 8) + (150 - 8))
        # Nothing is loaded from a third party: the only addresses off the site are links to the city and, since launch, to the code.
        self.assertNotRegex(page, r'(src|href)="(https?:)?//(?!data\.sanantonio\.gov|github\.com/MrZoller/sa-zips")')
        self.assertNotRegex(page, r'src="(https?:)?//')

    def test_the_page_is_dated_like_every_other(self):
        self.assertEqual(PAGE["dates"], ["Records through October 31, 2026, as pulled from the city's files on November 24, 2026.",
                                         "If the city later changes a number shown here, the corrections log says so."])
        page = build.render_methods(PAGE)
        self.assertLess(page.index("How current this is"), page.index("Records through October 31, 2026"))
        self.assertLess(page.index("Records through October 31, 2026"), page.index(PAGE["page"]["foot"]["source"]))

    def test_the_mockup_shows_the_names_the_page_shows_before_its_fold(self):
        """The mockup's two tables of names are the page's first eight rows, and its "Show all" lines give the page's counts:
        150 kinds of call: the 149 of before launch, since the seven that were out of use came back when the city confirmed them on
        December 21, 2026, and "Forced entry alarm", new on that answer."""
        mockup = (Path(__file__).parent.parent / "design" / "mockups" / "AlmanacMethods.dc.html").read_text()
        row = re.compile(r'<span style="font-size: 18px; line-height: 1\.3">([^<]+)</span><span style="[^"]*">([^<]+)</span></div>')
        for heading, rows, show in (("Offenses", PAGE["names"]["offenses"], PAGE["names"]["offenses_show"]), ("Calls", PAGE["names"]["calls"], PAGE["names"]["calls_show"])):
            table = mockup[mockup.index(f">{heading}</h3>"):]
            table = table[:table.index("</button>")]
            self.assertEqual([(html.unescape(says), html.unescape(city)) for says, city in row.findall(table)], [(each["says"], each["city"]) for each in rows[:8]], heading)
            self.assertTrue(table.endswith(f">{show}"), (heading, table[-40:]))
        check = mockup[mockup.index('<section id="check"'):]
        self.assertEqual(re.findall(r'<a href="[^"]*" style="display: flex; align-items: center; min-height: 44px">([^<]+)</a>', check[:check.index("</section>")]),
                         [link["label"] for link in PAGE["check"]])
        self.assertIn(f'<a href="{build.CODE}" style="display: flex; align-items: center; min-height: 44px">The code</a>', check)

    def test_a_name_the_city_has_not_confirmed_is_not_in_the_table(self):
        """The page lists the names in use. A reading that is not confirmed is out of use (`sentences.UNCONFIRMED`): its kind has no row,
        as a kind with no name has none. Seven were so from launch until the city confirmed them."""
        self.assertIn({"says": "Air operations area inspection", "city": "AOA INSPECTION", "more": False}, PAGE["names"]["calls"])
        self.assertIn(">AOA INSPECTION<", build.render_methods(PAGE))
        with mock.patch.object(sentences, "UNCONFIRMED", frozenset({"AOA INSPECTION", "Accident Major Officer"})):
            page = build.methods_context(TABLES, MONTH, PULLED, WORDS)
        self.assertEqual((len(page["names"]["calls"]), page["names"]["calls_show"]), (148, "Show all 148 kinds"))
        self.assertEqual(page["names"]["calls"][2]["says"], "Alarm")
        said = {row["says"] for row in page["names"]["calls"]} | {row["city"] for row in page["names"]["calls"]}
        for name in ("Air operations area inspection", "AOA INSPECTION", "Major crash involving an officer", "Accident Major Officer"):
            self.assertNotIn(name, said)
        self.assertNotIn("AOA INSPECTION", build.render_methods(page))

    def test_the_code_is_linked_since_launch_and_not_without_an_address(self):
        self.assertEqual(build.CODE, "https://github.com/MrZoller/sa-zips")
        self.assertEqual([link["label"] for link in PAGE["check"]], ["See a receipt", "The code", "Corrections log"])
        self.assertEqual(build.render_methods(PAGE).count('<a href="https://github.com/MrZoller/sa-zips">The code</a>'), 1)
        with mock.patch.object(build, "CODE", None):        # as it was until launch, while the repository was private
            page = build.methods_context(TABLES, MONTH, PULLED, WORDS)
        self.assertEqual([link["label"] for link in page["check"]], ["See a receipt", "Corrections log"])
        self.assertNotIn("github.com", build.render_methods(page))

    def test_one_address_turns_the_link_to_the_code_on_everywhere(self):
        """The About page says the rules and the code are public. The owner chose on December 8, 2026 to make the repository
        public at launch. Until then the link stayed off: a link to a private repository opens GitHub's not-found page. The launch
        set `build.CODE` and nothing else: this page and the About page, in each language, and their copies as text go by it."""
        address = "https://github.com/MrZoller/sa-zips"
        for language, label in (("en", "The code"), ("es", "El código")):
            words = sentences.Words.load(language)
            with mock.patch.object(build, "CODE", address):
                page = build.methods_context(TABLES, MONTH, PULLED, words)
                about = build.about_context(MONTH, PULLED, words)
            self.assertEqual([link["href"] for link in page["check"]][1:], [address, "../corrections"], language)
            self.assertEqual(page["check"][1]["label"], label)
            self.assertEqual(about["links"][1], {"href": address, "label": label})
            for drawn in (build.render_methods(page), build.render_about(about)):
                self.assertEqual(drawn.count(f'<a href="{address}">{label}</a>'), 1, language)
                self.assertEqual(drawn.count("github.com"), 1, language)
            site = build.site_of(words)
            for copy in (copies.methods(page, site, build.METHODS), copies.about(about, site, build.ABOUT)):
                self.assertEqual(copy.count(f"{label}: {address}"), 1, language)


class TheTwoEntriesOfDecember3(unittest.TestCase):
    """Two entries the mockup did not have at first: why a brief gives a count where another gives a percent, and what
    "calls reporting" counts. The owner's words of December 3, 2026 (docs/spec.md, "The methods page")."""

    PERCENT = ("A change is given as a percent only when the earlier count was 30 or more. From fewer, a few reports would swing it, so the "
               "earlier count is given instead. The change is then not compared with the city's, because there is no percent to set beside it.")
    REPORTING = 'Some kinds of call carry the name of a crime. They are still calls: "calls reporting a rape" counts calls, not rapes.'

    def test_percent_changes_is_in_the_fine_print_after_the_city(self):
        fine = PAGE["judged"]["fine"]
        self.assertEqual([row["term"] for row in fine], ["Why two months", "Standard deviation", "The city goes first", "Percent changes",
                                                         "The front page and callouts", "Dates and the first month"])
        self.assertEqual(fine[3]["text"], self.PERCENT)

    def test_its_30_is_the_line_a_brief_takes_a_percent_from(self):
        self.assertEqual(brief.PERCENT_FROM, 30)
        self.assertNotIn("30", WORDS.raw("methods.judged.percent"))                 # filled in, never typed
        with mock.patch.object(sentences, "PERCENT_FROM", 40):
            self.assertIn("the earlier count was 40 or more", sentences.methods(WORDS, FACTS)["percent"].text)

    def test_what_it_says_is_what_a_brief_does(self):
        ed = edition.build(TABLES.offenses, MONTH)
        here, city = ed.zips["78252"], ed.city                                      # 30 offenses, against 25 last October
        # "The earlier count is given instead": in the opening, as the figure, and beside a type of offense.
        self.assertEqual(sentences.change(WORDS, here), "up from 25 last October")
        self.assertEqual(build.against_last_year(WORDS, here, city), {"label": "Last October", "value": "25", "note": "too few for a percent"})
        self.assertEqual(sentences.type_change(WORDS, brief.Type("Burglary/Breaking & Entering", 24, 6)), "6 the year before")
        # "Not compared with the city's": the opening and the figure leave the city's change out. The table beside the city says
        # "too few" for the zip and keeps the city's own figure, so the entry does not say the city's change is left off.
        self.assertEqual(sentences.city_change(WORDS, here, city), "")
        table = WORDS.raw("ui.brief.city")
        self.assertEqual((sentences.beside_city(table, here.this.count, here.year_ago), sentences.beside_city(table, city.this.count, city.year_ago)),
                         ("too few", "down 9%"))

    def test_calls_reporting_sits_under_calls_are_not_crimes(self):
        counted = PAGE["counted"]
        self.assertEqual([row["term"] for row in counted], ["A month", "Offenses, not reports", "Calls are not crimes", "Calls reporting",
                                                            "Zip codes only", "Patrol areas"])
        self.assertEqual(counted[3]["text"], self.REPORTING)

    def test_the_words_it_quotes_are_the_ones_a_brief_says(self):
        # If the plain name for the city's "Rape" changes, the entry that quotes it must change with it.
        self.assertEqual(sentences.counted(WORDS, "Rape", 11), "11 calls reporting a rape")
        self.assertIn('"calls reporting a rape"', self.REPORTING)

    def test_both_are_on_the_page_and_on_its_mockup(self):
        page = build.render_methods(PAGE)
        mockup = (Path(__file__).parent.parent / "design" / "mockups" / "AlmanacMethods.dc.html").read_text()
        for term, text in (("Percent changes", self.PERCENT), ("Calls reporting", self.REPORTING)):
            self.assertEqual(mockup.count(f"{term}</span>"), 1, term)
            self.assertEqual(mockup.count(text), 1, term)
            self.assertEqual(page.count(f">{term}</span>"), 1, term)
        # The page escapes a quote and an apostrophe; the words are the same.
        self.assertIn("counts calls, not rapes.", page)
        self.assertIn("because there is no percent to set beside it.", page)


if __name__ == "__main__":
    unittest.main()
