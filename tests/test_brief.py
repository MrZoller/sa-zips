"""A zip's brief, built from the pinned tables and checked against its two mockups. So far the calls half.

The figures below are the ones on design/mockups/AlmanacBrief.dc.html (78213) and AlmanacBriefSmall.dc.html
(78239, where reported crime is too few to judge). scripts/compare_page.py goes further and compares each built
page with its mockup pixel by pixel; that needs a browser, so it is not part of these tests.
"""

import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sazips import areas, brief, rules, sentences, waits
from sazips.site import build

FIXTURES = Path(__file__).parent / "fixtures"
COUNTS = FIXTURES / "counts-2026-11-25"
CALL_TABLES = FIXTURES / "calls-2026-11-25"
KINDS = FIXTURES / "types-2026-11-25" / "worked-examples.csv"
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
TABLES = build.load_tables(COUNTS / "offenses.csv", COUNTS / "calls.csv", KINDS, CALL_TABLES / "waits.csv", CALL_TABLES / "outcomes.csv",
                           CALL_TABLES / "starts.csv", CALL_TABLES / "city-waits.csv")
AREAS = areas.load(AREAS_PATH)
WORDS = sentences.Words.load("en")
MONTH, PULLED = "2026-10", "2026-11-24"
BRIEFS = {zip_code: brief.build(TABLES, zip_code, MONTH) for zip_code in ("78213", "78239")}
PAGES = {zip_code: build.brief_context(b, TABLES, AREAS, PULLED, WORDS) for zip_code, b in BRIEFS.items()}


def reading(timed=0, median=None, over=None, calls=None):
    return waits.Reading(calls=timed if calls is None else calls, timed=timed, by_officer=0, no_arrival=0, median=median,
                         three_in_four=median, nine_in_ten=median, over_an_hour=over)


class TheFigures(unittest.TestCase):
    """sazips/brief.py gathers them. Nothing here is worded yet."""

    def test_which_kind_of_brief(self):
        self.assertFalse(BRIEFS["78213"].small)          # it opens with five sentences
        self.assertTrue(BRIEFS["78239"].small)           # reported crime is too few to judge
        self.assertEqual(BRIEFS["78239"].crime.status, rules.FEW)

    def test_the_three_stretches_of_time(self):
        b = BRIEFS["78213"]
        self.assertEqual((b.year[0], b.year[-1], len(b.year)), ("2025-11", "2026-10", 12))
        self.assertEqual(b.calls_year, (25_252, 28_730))                 # the last 12 months, and the 12 before
        self.assertEqual(b.city_calls_year, (1_668_505, 1_718_411))
        self.assertEqual(BRIEFS["78239"].calls_year, (3_511, 3_102))

    def test_the_share_of_calls_a_wait_could_be_read_from(self):
        self.assertEqual(BRIEFS["78213"].timed * 25_252, 14_714 + 107)   # non-emergency and emergency, of every call
        self.assertEqual(round(BRIEFS["78239"].timed * 100), 66)

    def test_the_citys_wait_comes_from_its_summed_table(self):
        city = BRIEFS["78213"].city_wait
        self.assertEqual((city.timed, sentences.clock(city.median), sentences.clock(city.nine_in_ten)), (784_590, "17:34", "66:18"))

    def test_a_zip_missing_from_a_file_has_no_brief_yet(self):
        with self.assertRaisesRegex(brief.NoBrief, "00000 is not in the table of offenses"):
            brief.build(TABLES, "00000", MONTH)

    def test_the_citys_sum_must_cover_the_same_12_months(self):
        with self.assertRaisesRegex(brief.NoBrief, "summed over 2025-11 to 2026-10, and a brief for 2026-09 needs 2025-10 to 2026-09"):
            brief.build(TABLES, "78213", "2026-09")

    def test_without_a_sum_the_city_is_read_from_the_wait_table_itself(self):
        # The pinned table holds two zips, so "the city" here is those two together: the point is where it is read from.
        tables = brief.Tables(TABLES.offenses, TABLES.calls, TABLES.kinds, TABLES.waits, TABLES.outcomes, TABLES.starts)
        both = TABLES.waits.tally(BRIEFS["78213"].year)
        self.assertEqual(brief.build(tables, "78213", MONTH).city_wait, waits.read(both))


class TheCitysSum(unittest.TestCase):
    """waits.City: the whole city over a run of months, small enough to keep and exact to the second."""

    def setUp(self):
        table = waits.Waits()
        for zip_code, month, seconds in (("78201", "2026-09", 600), ("78202", "2026-10", 900), ("78202", "2026-10", None),
                                         ("78203", "2026-10", 0), ("78203", "2026-08", 60)):
            table.add(zip_code, month, waits.NON_EMERGENCY, 9, seconds)
        table.add("78201", "2026-10", waits.EMERGENCY, 9, 240)
        self.table = table
        self.summed = waits.city(table, ["2026-09", "2026-10"])

    def test_it_adds_every_zip_and_only_the_months_asked(self):
        tally = self.summed.tallies[waits.NON_EMERGENCY]
        self.assertEqual((tally.waited, tally.by_officer, tally.no_arrival), ({600: 1, 900: 1}, 1, 1))
        self.assertEqual(self.summed.tallies[waits.EMERGENCY].waited, {240: 1})

    def test_it_knows_its_months(self):
        self.assertTrue(self.summed.covers(["2026-09", "2026-10"]))
        self.assertFalse(self.summed.covers(["2026-08", "2026-09", "2026-10"]))

    def test_it_is_saved_and_read_back_the_same(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "city-waits.csv"
            waits.save_city(self.summed, path)
            self.assertEqual(path.read_text().splitlines()[0], "first,last,type,seconds,count")
            again = waits.load_city(path)
        self.assertEqual((again.first, again.last), ("2026-09", "2026-10"))
        self.assertEqual(again.rows(), self.summed.rows())

    def test_a_file_that_mixes_two_runs_of_months_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "city-waits.csv"
            path.write_text("first,last,type,seconds,count\n2026-09,2026-10,Non-Emergency,600,1\n2026-08,2026-10,Non-Emergency,700,1\n")
            with self.assertRaisesRegex(ValueError, "mixes two runs of months"):
                waits.load_city(path)

    def test_the_pinned_sum_gives_the_same_waits_as_the_pinned_zips_do_alone(self):
        # Summing loses nothing: a tally read back from rows is the tally that was saved.
        year = BRIEFS["78213"].year
        mine = waits.city(TABLES.waits, year)
        self.assertEqual(mine.reading(), waits.read(TABLES.waits.tally(year)))


class TheSentences(unittest.TestCase):
    """The page's sentences beyond the opening five, each from made-up figures."""

    def test_a_clock_and_a_change(self):
        self.assertEqual((sentences.clock(1042), sentences.clock(59), sentences.clock(3978)), ("17:22", "0:59", "66:18"))
        self.assertEqual(sentences.moved(83, 100), ("down", 17))
        self.assertEqual(sentences.moved(113, 100), ("up", 13))
        self.assertEqual(sentences.moved(1004, 1000), ("level", 0))     # under half a percent
        self.assertIsNone(sentences.moved(5, 0))

    def test_waits_over_an_hour_as_one_in_so_many(self):
        said = lambda timed, over: sentences.over_an_hour(WORDS, reading(timed, 600, over))
        self.assertEqual(said(14_714, 1_797).text, "About 1 in 8 non-emergency calls waited more than an hour.")
        self.assertEqual(said(2_313, 364).text, "About 1 in 6 non-emergency calls waited more than an hour.")
        self.assertEqual(said(500, 0).key, "brief.over.none")
        self.assertEqual(said(500, 334).key, "brief.over.most")          # 1 in 1.497 is nearer 1 in 1: more than two in three
        self.assertEqual(said(500, 333).text, "About 1 in 2 non-emergency calls waited more than an hour.")
        self.assertEqual(said(50_000, 400).key, "brief.over.rare")       # 1 in 125
        self.assertEqual(said(500, 5).text, "About 1 in 100 non-emergency calls waited more than an hour.")
        self.assertIsNone(sentences.over_an_hour(WORDS, reading(13)))    # too few timed calls: nothing is said

    def test_the_wait_beside_the_citys(self):
        said = lambda here, city=1054: sentences.against_city(WORDS, reading(500, here), reading(500, city)).text
        self.assertEqual(said(1042), "The typical non-emergency wait here is about the same as the city's, 12 seconds shorter.")
        self.assertEqual(said(1055), "The typical non-emergency wait here is about the same as the city's, 1 second longer.")
        self.assertEqual(said(1054), "The typical non-emergency wait here is the same as the city's.")
        self.assertEqual(said(1304), "The typical non-emergency wait here is about four minutes longer than the city's.")
        self.assertEqual(said(1054 + 60), "The typical non-emergency wait here is about one minute longer than the city's.")
        self.assertEqual(said(1054 - 89), "The typical non-emergency wait here is about one minute shorter than the city's.")
        self.assertEqual(said(1054 - 90), "The typical non-emergency wait here is about two minutes shorter than the city's.")
        self.assertEqual(said(None), "Too few calls here have a recorded wait to set beside the city's.")

    def test_under_the_chart_the_two_black_bars_are_placed(self):
        self.assertEqual(sentences.chart_pair(WORDS, BRIEFS["78213"].calls).text, "September dipped below the range, and October is back inside.")
        self.assertIsNone(sentences.chart_pair(WORDS, BRIEFS["78239"].calls))     # both inside: the chart needs no line under it

    def test_the_slowest_hour_can_be_marked_for_bold(self):
        by_hour = BRIEFS["78213"].waited.by_hour
        self.assertEqual(sentences.slowest_hour(by_hour), 13)
        self.assertEqual(sentences.hours(WORDS, by_hour, ("[", "]"))[0].text,
                         "Calls placed around [1 pm] waited the longest, a typical 55 minutes. Other hours ran 11 to 39.")
        self.assertEqual(build.bold("around \x021 pm\x03 & <on>"), "around <strong>1 pm</strong> &amp; &lt;on&gt;")


class Brief78213(unittest.TestCase):
    """design/mockups/AlmanacBrief.dc.html, without its map and its section on reported crime."""

    page = PAGES["78213"]

    def test_the_top(self):
        self.assertEqual((self.page["zip"], self.page["edition"]), ("78213", "October 2026"))
        self.assertEqual(self.page["lead"], "San Antonio police calls and offense reports. Real figures from the city's open data, through October 31, 2026.")
        self.assertEqual(self.page["title"], "78213, October 2026: zip code brief | SA Zips")
        self.assertEqual(self.page["home"], "../../2026-10/")

    def test_the_month_in_five_sentences(self):
        self.assertEqual(self.page["opening"]["sentences"], [
            "Reported crime was low: 171 offenses, below the usual range of 197 to 265. One low month does not count as unusual.",
            "Police calls were normal: 2,041, inside the usual range of 1,993 to 2,453 and down 17% from last October, against 5% citywide.",
            "One kind of call stood out: 29 assist the public calls, below the usual 31 to 57.",
            "A typical non-emergency call waited 17 minutes. One in ten waited more than 68 minutes.",
            "Two of every three calls ended with no report written."])

    def test_calls_by_month(self):
        calls = self.page["calls"]
        self.assertEqual((calls["heading"], calls["status"]), ("Police calls", {"side": "inside", "label": "Inside its usual range"}))
        self.assertEqual(calls["intro"], "Calls to San Antonio police. A call is a request for police, not a confirmed crime. The dashed lines mark the usual range.")
        self.assertEqual(calls["cells"], [{"label": "Calls in October", "value": "2,041", "note": "usual 1,993 to 2,453"},
                                          {"label": "Against last October", "value": "Down 17%", "note": "city down 5%"}])
        # One line under the chart, because September's bar is under the range and the totals do not say so.
        self.assertEqual(calls["caption"], "September dipped below the range, and October is back inside.")
        chart = calls["chart"]
        self.assertEqual([bar["height"] for bar in chart["bars"]],
                         [114, 119, 118, 96, 98, 108, 104, 101, 100, 97, 93, 100, 104, 99, 94, 92, 98, 88, 90, 95, 95, 86, 84, 81, 86])
        self.assertEqual([bar["now"] for bar in chart["bars"]], [False] * 23 + [True, True])
        self.assertEqual((chart["band_bottom"], chart["band_height"], chart["axis"]), (84, 20, ["Oct 2024", "Oct 2025", "Oct 2026"]))

    def test_every_kind_of_call_in_four_parts(self):
        parts = {part["key"]: part for part in self.page["calls"]["parts"]}
        self.assertEqual([(part["key"], part["heading"], len(part["rows"]), part["show"]) for part in self.page["calls"]["parts"]], [
            ("outside", "Outside their usual range", 1, None), ("inside", "Inside their usual range", 14, "Show all 14 kinds"),
            ("officers", "Started by officers", 4, None), ("few", "Too few to judge", 103, "Show all 103 kinds")])
        self.assertEqual(parts["outside"]["rows"], [{"name": "Assist the public", "count": "29", "usual": "usual 31 to 57",
                                                     "status": "Below its usual range", "side": "below", "more": False}])
        inside = parts["inside"]["rows"]
        self.assertEqual((inside[0]["name"], inside[0]["count"], inside[0]["usual"], inside[0]["status"]), ("Disturbance", "227", "usual 187 to 253", None))
        self.assertEqual([row["more"] for row in inside], [False] * 8 + [True] * 6)     # a phone shows eight; the rest open in place
        self.assertTrue(parts["few"]["ring"] and not parts["inside"]["ring"])
        self.assertEqual(sum(len(part["rows"]) for part in parts.values()), 122)       # every kind with a call to show is on the page

    def test_the_wait(self):
        waited = self.page["waits"]
        self.assertEqual(waited["cells"], [{"label": "Non-emergency, typical", "value": "17 min", "note": "14,714 calls"},
                                           {"label": "Emergency, typical", "value": "4 min", "note": "107 calls"}])
        self.assertEqual([(cell["label"], cell["value"]) for cell in waited["within"]], [("Half within", "17 min"), ("3 in 4 within", "35 min"), ("9 in 10 within", "68 min")])
        self.assertEqual(waited["over"], "About 1 in 8 non-emergency calls waited more than an hour.")

    def test_the_wait_by_hour(self):
        hours = self.page["waits"]["hours"]
        self.assertEqual([bar["height"] for bar in hours["bars"]],
                         [22, 21, 22, 22, 19, 32, 37, 24, 27, 29, 28, 32, 41, 100, 46, 32, 30, 32, 33, 35, 35, 72, 39, 25])
        self.assertEqual([hour for hour, bar in enumerate(hours["bars"]) if bar["slowest"]], [13])
        self.assertEqual(hours["axis"], ["12 am", "6 am", "12 pm", "6 pm", "11 pm"])
        self.assertIsNone(hours["key"])              # every hour has a bar
        self.assertEqual(hours["said"], "Calls placed around <strong>1 pm</strong> waited the longest, a typical 55 minutes. Other hours ran 11 to 39.")
        self.assertEqual(hours["notes"], [])

    def test_how_calls_end(self):
        ended = self.page["ended"]
        first = ended["rows"][0]
        self.assertEqual((first["name"], first["calls"], first["percent"], first["parts"]),
                         ("911 hang-up", "2,581 calls", 20, [{"how": "report", "share": 20}, {"how": "no_report", "share": 68}, {"how": "cancelled", "share": 12}]))
        # A share that rounds to nothing has no segment: shots fired or heard were almost never cancelled.
        self.assertEqual([part["how"] for part in ended["rows"][5]["parts"]], ["report", "no_report"])
        self.assertEqual((len(ended["rows"]), len(ended["officers"]), ended["show"]), (56, 5, "Show all 61 kinds"))
        self.assertEqual([row["more"] for row in ended["rows"]], [False] * 8 + [True] * 48)
        self.assertTrue(ended["officers_more"] and all(row["more"] for row in ended["officers"]))
        self.assertEqual((ended["smaller"]["name"], ended["smaller"]["calls"], ended["smaller"]["more"]), ("The 60 smaller kinds", "1,049 calls", True))
        self.assertEqual(ended["said"], "The kind most likely to lead to a written report was shoplifting, at 88%. The least likely was burglar alarm, at 3%. Across all calls, 29% did.")

    def test_beside_the_city(self):
        self.assertEqual(self.page["city"]["rows"], [
            {"label": "Calls against last October", "here": "down 17%", "city": "down 5%"},
            {"label": "Calls, 12 months", "here": "down 12%", "city": "down 3%"},
            {"label": "Typical wait", "here": "17:22", "city": "17:34"}])
        self.assertEqual(self.page["city"]["said"], "The typical non-emergency wait here is about the same as the city's, 12 seconds shorter.")

    def test_look_further_and_how_to_read_it(self):
        look = self.page["look"]
        self.assertEqual(look["lead"], "These figures show what was counted. They cannot say why. Here is where to take a question.")
        self.assertEqual([link["label"] for link in look["saffe"]], ["SAFFE officers, Central substation", "SAFFE officers, North substation"])
        self.assertEqual([line.split(" ")[0] + " " + line.split(" ")[1] for line in self.page["read"]],
                         ['"Usual range"', '"Unusual" means', "Waits cover", '"No report"'])
        self.assertNotIn("A call is a request for police, not a confirmed crime.", self.page["read"])   # the section on calls has said it
        self.assertIn('Waits cover the 59% of calls with a recorded arrival. "Typical" means the median.', self.page["read"])
        self.assertEqual(self.page["dates"][0], "Records through October 31, 2026, as pulled from the city's files on November 24, 2026.")


class Brief78239(unittest.TestCase):
    """design/mockups/AlmanacBriefSmall.dc.html: reported crime is too few to judge, and calls can be judged."""

    page = PAGES["78239"]

    def test_it_opens_by_saying_crime_is_too_few_to_judge(self):
        opening = self.page["opening"]
        self.assertEqual(opening["headline"], "San Antonio police recorded 28 offenses here in October.")
        self.assertEqual(opening["paragraphs"], [
            "That is inside this zip's usual range of 17 to 37, but counts this small swing too much to judge. Last October had 19, and nine more reports would read as a 47% jump.",
            "So crime here is called out only when a change is more than luck could explain. Police calls are frequent enough to judge, and October's 284 were inside their usual range."])

    def test_calls_by_month_is_laid_out_the_same(self):
        calls = self.page["calls"]
        self.assertEqual((calls["heading"], calls["status"]["label"], calls["caption"]), ("Police calls", "Inside its usual range", None))
        self.assertEqual(calls["intro"], "Calls to San Antonio police. A call is a request for police, not a confirmed crime. The dashed lines mark the usual range.")
        self.assertEqual(calls["cells"], [{"label": "Calls in October", "value": "284", "note": "usual 260 to 336"},
                                          {"label": "Against last October", "value": "Down 10%", "note": "city down 5%"}])
        self.assertEqual((calls["chart"]["band_bottom"], calls["chart"]["band_height"], max(bar["height"] for bar in calls["chart"]["bars"])), (92, 27, 119))

    def test_no_part_for_kinds_officers_start(self):
        self.assertEqual([(part["key"], len(part["rows"]), part["show"]) for part in self.page["calls"]["parts"]],
                         [("outside", 1, None), ("inside", 1, None), ("few", 102, "Show all 102 kinds")])
        fight = self.page["calls"]["parts"][0]["rows"][0]
        self.assertEqual((fight["name"], fight["count"], fight["usual"], fight["status"]), ("Fight", "7", "usual 0 to 2", "Above its usual range"))

    def test_too_few_emergency_calls_for_a_wait(self):
        waited = self.page["waits"]
        self.assertEqual(waited["cells"][1], {"label": "Emergency, typical", "value": "Too few", "note": "13 calls"})
        self.assertEqual([cell["value"] for cell in waited["within"]], ["22 min", "43 min", "78 min"])

    def test_four_hours_have_no_bar_and_the_page_says_why(self):
        hours = self.page["waits"]["hours"]
        self.assertEqual([hour for hour, bar in enumerate(hours["bars"]) if not bar["height"]], [3, 4, 5, 6])
        self.assertEqual(hours["key"], "No bar: under 50 timed calls")
        self.assertEqual(hours["said"], "Of the 20 hours with enough calls to judge, calls placed around <strong>1 pm</strong> waited the longest, a typical 61 minutes. The others ran 14 to 40.")
        self.assertEqual(hours["notes"], ["The other four hours have under 50 timed calls each, too few to give a typical wait."])

    def test_beside_the_city(self):
        self.assertEqual([(row["here"], row["city"]) for row in self.page["city"]["rows"]], [("down 10%", "down 5%"), ("up 13%", "down 3%"), ("21:44", "17:34")])
        self.assertEqual(self.page["city"]["said"], "The typical non-emergency wait here is about four minutes longer than the city's.")

    def test_how_to_read_it_starts_with_what_too_few_means(self):
        read = self.page["read"]
        self.assertEqual(read[0], '"Too few to judge" means the zip averages fewer than 30 a month of that measure, so luck alone swings its counts a long way. '
                                  "It is called out only when a change is more than luck could explain. "
                                  "Here that covers reported crime and the kinds of call listed as too few, not calls as a whole.")
        self.assertEqual(read[1:], PAGES["78213"]["read"][:2] + ['Waits cover the 66% of calls with a recorded arrival. "Typical" means the median.'] + PAGES["78213"]["read"][3:])


class ThePages(unittest.TestCase):
    def test_as_html(self):
        for zip_code, context in PAGES.items():
            page = build.render_brief(context)
            self.assertNotRegex(page, r"\{\{|\}\}|\{%|None|Undefined", zip_code)
            self.assertEqual(page.count("<h1"), 1)
            self.assertIn('<link rel="alternate" type="text/plain" href="../2026-10.txt">', page)
            self.assertNotRegex(page, r'(src|href)="(https?:)?//(?!www\.sa\.gov|gis\.sanantonio\.gov|zoller\.ai)', zip_code)   # nothing is loaded from a third party
        page = build.render_brief(PAGES["78213"])
        self.assertEqual(len(re.findall(r'<div class="kind( more)?">', page)), 122)
        self.assertEqual(len(re.findall(r'<div class="kind more">', page)), 6 + 95)          # past the first eight of 14, and of 103
        self.assertEqual(page.count('data-do="show"'), 3)
        self.assertIn("<noscript><style>.fold .more { display: flex !important; } .show-all { display: none; }</style></noscript>", page)
        self.assertIn("around <strong>1 pm</strong> waited the longest", page)

    def test_the_copy_as_text_holds_every_list_whole(self):
        text = PAGES["78213"]["text"]
        self.assertTrue(text.startswith("SA Zips brief · zip 78213 · October 2026\n\nReported crime was low: 171 offenses"))
        self.assertIn("Outside their usual range: Assist the public 29 (usual 31 to 57, below its usual range).", text)
        kinds = next(line for line in text.split("\n") if line.startswith("Kinds of call in October"))
        self.assertEqual(kinds.count("(usual "), 122)
        ended = next(line for line in text.split("\n") if line.startswith("How calls ended"))
        self.assertEqual(ended.count("%;") + ended.count("%. Started by officers") + ended.count("%. The 60 smaller kinds"), 61)
        self.assertIn("The 60 smaller kinds, together: 1,049 calls, 51%.", ended)
        self.assertIn("Typical non-emergency wait: 17:22 here, 17:34 citywide.", text)
        self.assertIn("This is not a ranking. Each zip is compared only with its own past.", text)
        self.assertTrue(text.endswith("\nThis brief: https://sazips.com/78213/2026-10\n"))
        # What a call is travels with the figures on either kind of brief.
        for zip_code in PAGES:
            self.assertEqual(PAGES[zip_code]["text"].count("A call is a request for police, not a confirmed crime."), 1, zip_code)

    def test_what_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            written = build.build_briefs(TABLES, AREAS_PATH, MONTH, PULLED, folder)
            self.assertEqual(sorted(str(path.relative_to(folder)) for path in written),
                             ["78213/2026-10.txt", "78213/2026-10/index.html", "78239/2026-10.txt", "78239/2026-10/index.html"])
            self.assertEqual((Path(folder) / "78239" / "2026-10.txt").read_text(), PAGES["78239"]["text"])

    def test_the_command_wants_every_call_table_or_none(self):
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            build.main([str(COUNTS / "offenses.csv"), str(AREAS_PATH), MONTH, "--pulled", PULLED, "--calls", str(COUNTS / "calls.csv")])


if __name__ == "__main__":
    unittest.main()
