"""A zip's brief, built from the pinned tables and checked against its two mockups. Its map is in tests/test_locator.py.

The figures below are the ones on design/mockups/AlmanacBrief.dc.html (78213) and AlmanacBriefSmall.dc.html
(78239, where reported crime is too few to judge). scripts/compare_page.py goes further and compares each built
page with its mockup pixel by pixel; that needs a browser, so it is not part of these tests.
"""

import copy
import dataclasses
import re
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

from sazips import areas, brief, counts, edition, rules, sentences, waits
from sazips.site import build

FIXTURES = Path(__file__).parent / "fixtures"
COUNTS = FIXTURES / "counts-2026-11-25"
CALL_TABLES = FIXTURES / "calls-2026-11-25"
TYPES = FIXTURES / "types-2026-11-25" / "worked-examples.csv"     # offenses by type and calls by kind, for the zips the tests use
GROUPS = FIXTURES / "groups-2026-11-26" / "offense-groups.csv"   # the city's class for each type of offense
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
TABLES = build.load_tables(COUNTS / "offenses.csv", COUNTS / "calls.csv", TYPES, GROUPS, TYPES, CALL_TABLES / "waits.csv", CALL_TABLES / "outcomes.csv",
                           CALL_TABLES / "starts.csv", FIXTURES / "types-2026-11-25" / "city-offenses.csv", CALL_TABLES / "city-waits.csv")
AREAS = areas.load(AREAS_PATH)
WORDS = sentences.Words.load("en")
MONTH, PULLED = "2026-10", "2026-11-24"
BRIEFS = {zip_code: brief.build(TABLES, zip_code, MONTH) for zip_code in ("78213", "78239")}
PAGES = {zip_code: build.brief_context(b, TABLES, AREAS, PULLED, WORDS) for zip_code, b in BRIEFS.items()}


def reading(timed=0, median=None, over=None, calls=None):
    return waits.Reading(calls=timed if calls is None else calls, timed=timed, by_officer=0, no_arrival=0, median=median,
                         three_in_four=median, nine_in_ten=median, over_an_hour=over)


class TheSecondFigure(unittest.TestCase):
    """Beside a month's count on a brief: its change from the same month last year, or from under 30 that month, the month's count."""

    def figure(self, zip_code: str, table=None) -> dict:
        ed = edition.build(table or TABLES.offenses, MONTH)
        return build.against_last_year(WORDS, ed.zips[zip_code], ed.city)

    def test_a_percent_over_the_citys(self):
        self.assertEqual(self.figure("78213"), {"label": "Against last October", "value": "Down 30%", "note": "city down 9%"})
        self.assertEqual(self.figure("78213", TABLES.calls), {"label": "Against last October", "value": "Down 17%", "note": "city down 5%"})

    def test_78235_had_24_last_october(self):
        # 82 offenses against 24: the figure read "Up 242%".
        self.assertEqual(self.figure("78235"), {"label": "Last October", "value": "24", "note": "too few for a percent"})

    def test_78252_had_25(self):
        self.assertEqual(self.figure("78252"), {"label": "Last October", "value": "25", "note": "too few for a percent"})


class TheTwoNewestBars(unittest.TestCase):
    """On a brief's chart of months, the two newest bars are black. They are red or navy when what the chart counts is
    unusually high or low, as on a receipt and as the brand book says. Decided November 28, 2026: the brief had
    painted them black whatever the status.
    """

    def side(self, table, zip_code: str):
        verdict = edition.build(table, MONTH).zips[zip_code]
        return build.long_chart(table.by_zip[zip_code], verdict, table.first)["side"]

    def test_each_chart_goes_by_its_own_count(self):
        self.assertEqual([self.side(TABLES.offenses, zip_code) for zip_code in ("78235", "78216", "78240")], ["high", "low", "low"])
        self.assertEqual([self.side(TABLES.calls, zip_code) for zip_code in ("78216", "78221", "78240")], ["low", "low", "low"])
        # 78221's calls are unusually low and its reported crime is not, so only its chart of calls takes the color.
        self.assertIsNone(self.side(TABLES.offenses, "78221"))

    def test_one_month_outside_its_range_stays_black(self):
        self.assertEqual(BRIEFS["78213"].crime.status, rules.BELOW)
        self.assertIsNone(PAGES["78213"]["crime"]["chart"]["side"])
        self.assertIsNone(PAGES["78213"]["calls"]["chart"]["side"])
        page = build.render_brief(PAGES["78213"])
        self.assertEqual(page.count('<div class="chart long" role="img"'), 2)

    def test_a_flagged_reading_opens_its_receipt_and_no_other_reading_does(self):
        # Every flag gets a receipt, and only a flag: the owner's choice of December 2, 2026. 78216's reported crime is
        # unusually low in October, so its brief's status line carries "How we know", as its row on the front page does.
        flagged = dataclasses.replace(BRIEFS["78213"], zip_code="78216", crime=edition.build(TABLES.offenses, MONTH).zips["78216"])
        context = build.brief_context(flagged, TABLES, AREAS, PULLED, WORDS)
        self.assertEqual(context["crime"]["status"], {"side": "low", "label": "Unusually low", "how": {"href": "../../78216/2026-10/offenses", "label": "How we know"}})
        page = build.render_brief(context)
        self.assertIn('<div class="status-line"><div class="status kicker low">Unusually low</div>'
                      '<a class="text-link" href="../../78216/2026-10/offenses">How we know</a></div>', page)
        self.assertEqual(page.count(">How we know</a>"), 1)
        # Its text copy gives the receipt's address with the line it belongs to.
        line = next(line for line in context["text"].splitlines() if line.startswith("Reported crime in October"))
        self.assertTrue(line.startswith("Reported crime in October: 411 offenses. Usual range 443 to 583. Unusually low."))
        self.assertTrue(line.endswith("How we know: https://sazips.com/78216/2026-10/offenses"))
        # One month below its range, and too few to judge, are no flag: no link on the page, and none in the text.
        for zip_code in ("78213", "78239"):
            plain = build.render_brief(PAGES[zip_code])
            self.assertNotIn("How we know", plain)
            self.assertNotIn("status-line", plain)
            self.assertNotIn("How we know", PAGES[zip_code]["text"])
        # The address the brief links is the one the receipt is written at.
        self.assertEqual(build.receipt_address("78216", MONTH), "78216/2026-10/offenses")

    def test_the_page_carries_the_color_as_a_class(self):
        context = copy.deepcopy(PAGES["78213"])
        context["crime"]["chart"]["side"], context["calls"]["chart"]["side"] = "high", "low"
        page = build.render_brief(context)
        self.assertEqual((page.count('<div class="chart long high" role="img"'), page.count('<div class="chart long low" role="img"')), (1, 1))
        css = (Path(build.__file__).parent / "static" / "site.css").read_text()
        self.assertIn(".chart.long.high .now { background: var(--red); }", css)
        self.assertIn(".chart.long.low .now { background: var(--navy); }", css)
        self.assertNotIn(".chart.hours.high", css)             # an hour of the day is never red

    def test_the_caption_names_the_color_it_shows(self):
        offenses = edition.build(TABLES.offenses, MONTH)
        said = lambda zip_code: sentences.reported_caption(WORDS, offenses.zips[zip_code])
        self.assertEqual((said("78235").key, said("78216").key, said("78213").key),
                         ("brief.reported.caption_high", "brief.reported.caption_low", "brief.reported.caption"))
        self.assertTrue(said("78235").text.endswith("The two red bars are September and October."))
        self.assertTrue(said("78216").text.endswith("The two navy bars are September and October."))
        self.assertTrue(said("78213").text.endswith("The two black bars are September and October."))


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
        tables = brief.Tables(TABLES.offenses, TABLES.calls, TABLES.types, TABLES.groups, TABLES.kinds, TABLES.waits, TABLES.outcomes, TABLES.starts,
                              coverage=TABLES.coverage)
        both = TABLES.waits.tally(BRIEFS["78213"].year)
        alone = brief.build(tables, "78213", MONTH)
        self.assertEqual(alone.city_wait, waits.read(both))
        # The same holds for offenses by type: with no table for the city, the city is every zip in the table added up.
        self.assertEqual(sum(alone.city_split.values()), sum(sum(series.get(m, 0) for m in alone.year) for series in TABLES.types.values()))

    def test_offenses_by_type_over_12_months_and_the_12_before(self):
        types = BRIEFS["78213"].types
        self.assertEqual(len(types), 20)                                  # every type with a report in either year
        self.assertEqual([(t.name, t.now, t.before) for t in types[:3]],
                         [("Larceny/Theft Offenses", 848, 898), ("Assault Offenses", 654, 629), ("Destruction/Damage/Vandalism of Property", 299, 367)])
        self.assertEqual(sum(t.now for t in types), 2_542)                # the zip's offenses over the 12 months
        # A type with none in the last 12 months is still listed if it had one the year before.
        self.assertEqual([(t.name, t.now, t.before) for t in BRIEFS["78239"].types[-2:]], [("Weapon Law Violations", 0, 2), ("Homicide Offenses", 0, 1)])

    def test_a_percent_is_taken_only_from_30_the_year_before(self):
        by_name = {t.name: t for t in BRIEFS["78213"].types}
        self.assertEqual(brief.PERCENT_FROM, 30)
        self.assertTrue(by_name["Weapon Law Violations"].percent)         # 30 the year before
        self.assertFalse(by_name["Counterfeiting/Forgery"].percent)       # 29
        self.assertFalse(by_name["Homicide Offenses"].percent)            # 1 the year before and 5 since: not "up 400%"
        self.assertFalse(brief.Type("Theft", 5, None).percent)            # the records do not reach back

    def test_the_split_by_the_citys_three_classes(self):
        self.assertEqual(BRIEFS["78213"].split, {"PROPERTY": 1_668, "PERSON": 707, "SOCIETY": 167})
        self.assertEqual(BRIEFS["78213"].city_split, {"PROPERTY": 84_971, "PERSON": 30_960, "SOCIETY": 15_184})
        with self.assertRaisesRegex(brief.NoBrief, "do not cover the type 'Assault Offenses'"):
            brief.by_class({"Assault Offenses": {MONTH: 3}}, {}, [MONTH])

    def test_the_year_so_far_beside_each_year_on_record(self):
        self.assertEqual(BRIEFS["78213"].by_year, [(2023, 3_342), (2024, 3_013), (2025, 2_271), (2026, 2_077)])
        self.assertEqual(BRIEFS["78213"].city_by_year, [(2023, 133_445), (2024, 131_048), (2025, 115_302), (2026, 109_727)])
        # A year whose January is not on record is left out: its count would be of fewer months.
        self.assertEqual(brief.so_far({"2023-03": 5, "2024-01": 2, "2024-02": 3}, "2024-02", "2023-03"), [(2024, 5)])

    def test_fewer_than_any_month_in_two_years(self):
        self.assertEqual(BRIEFS["78213"].crime_extreme, "fewest")
        self.assertIsNone(BRIEFS["78239"].crime_extreme)
        flat = {f"{year}-{month:02d}": 60 for year in (2024, 2025, 2026) for month in range(1, 13)}
        self.assertEqual(brief.extreme({**flat, "2026-10": 90}, "2026-10", "2024-01"), "most")
        self.assertIsNone(brief.extreme({**flat, "2026-10": 60}, "2026-10", "2024-01"))     # level with others: not the most
        self.assertIsNone(brief.extreme({**flat, "2026-10": 90}, "2026-10", "2025-01"))     # two full years are not on record
        # February's 58 is fewer than any other month's 60, and more a day than a 31-day month's: it does not stand alone.
        self.assertIsNone(brief.extreme({**flat, "2026-02": 58}, "2026-02", "2024-01"))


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

    def test_under_the_chart_of_offenses(self):
        said = [line.text for line in sentences.reported_note(WORDS, BRIEFS["78213"].crime, "fewest")]
        self.assertEqual(said, ["October had fewer reported offenses than any month in two years, and fell below the usual range.",
                                "September was inside it.", "One low month is not counted as unusually low; it takes two in a row."])
        plain = [line.key for line in sentences.reported_note(WORDS, BRIEFS["78213"].crime)]
        self.assertEqual(plain, ["brief.reported.month.below", "brief.reported.last.inside", "brief.reported.rule.below"])
        # "The most in two years" does not go with a month below its range.
        self.assertEqual(sentences.reported_note(WORDS, BRIEFS["78213"].crime, "most")[0].key, "brief.reported.month.below")

    def test_a_types_change_is_a_percent_or_last_years_count(self):
        said = lambda now, before: sentences.type_change(WORDS, brief.Type("Theft", now, before))
        self.assertEqual((said(848, 898), said(654, 629), said(100, 100)), ("down 6%", "up 4%", "level"))
        self.assertEqual((said(5, 1), said(5, 0), said(12, 29)), ("1 the year before", "none the year before", "29 the year before"))
        self.assertEqual(said(16, 30), "down 47%")
        self.assertIsNone(said(5, None))

    def test_the_split_and_the_years_need_30_to_be_said(self):
        split = lambda here: [line.text for line in sentences.split(WORDS, here, BRIEFS["78213"].city_split, 30)]
        self.assertEqual(split(BRIEFS["78213"].split), ["66% were property crimes, 28% were against people, and 7% were drug, weapon and similar offenses.",
                                                         "Citywide the split is 65, 24 and 12."])
        self.assertEqual(split({"PROPERTY": 20, "PERSON": 9, "SOCIETY": 0}), [])                # 29 offenses in the 12 months
        years = lambda here, city=((2023, 1000), (2026, 820)): [line.text for line in sentences.years(WORDS, list(here), list(city), 30)]
        self.assertEqual(years([(2023, 3_342), (2024, 3_013), (2026, 2_077)]), ["Down 38% since 2023.", "Citywide the drop is 18%."])
        self.assertEqual(years([(2023, 100), (2026, 120)]), ["Up 20% since 2023.", "Citywide the count fell 18%."])
        self.assertEqual(years([(2023, 100), (2026, 120)], [(2023, 1000), (2026, 1100)]), ["Up 20% since 2023.", "Citywide the rise is 10%."])
        self.assertEqual(years([(2023, 100), (2026, 100)], [(2023, 1000), (2026, 1002)]), ["Level with 2023.", "Citywide the count is level."])
        self.assertEqual(years([(2023, 29), (2026, 50)]), [])                                   # too few in the first year for a percent
        self.assertEqual(years([(2026, 500)]), [])                                              # one year on record

    def test_the_slowest_hour_can_be_marked_for_bold(self):
        by_hour = BRIEFS["78213"].waited.by_hour
        self.assertEqual(sentences.slowest_hour(by_hour), 13)
        self.assertEqual(sentences.hours(WORDS, by_hour, ("[", "]"))[0].text,
                         "Calls placed around [1 pm] waited the longest, a typical 55 minutes. Other hours ran 11 to 39.")
        self.assertEqual(build.bold("around \x021 pm\x03 & <on>"), "around <strong>1 pm</strong> &amp; &lt;on&gt;")


class Brief78213(unittest.TestCase):
    """design/mockups/AlmanacBrief.dc.html. Its map is in tests/test_locator.py."""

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
            "One kind of call was outside its usual range: 29 assist the public calls, below the usual 31 to 57.",
            "A typical non-emergency call waited 17 minutes. One in ten waited more than 68 minutes.",
            "Two of every three calls ended with no report written."])

    def test_reported_crime(self):
        crime = self.page["crime"]
        self.assertEqual(crime["status"], {"side": "below", "label": "Below its usual range", "how": None})      # one month outside is no flag, so no receipt
        self.assertEqual(crime["cells"], [{"label": "Offenses in October", "value": "171", "note": "usual 197 to 265"},
                                          {"label": "Against last October", "value": "Down 30%", "note": "city down 9%"}])
        chart = crime["chart"]
        self.assertEqual((len(chart["bars"]), max(bar["height"] for bar in chart["bars"]), chart["band_bottom"], chart["band_height"]), (25, 119, 88, 31))
        self.assertEqual(crime["caption"], "Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before September. "
                                           "The two black bars are September and October.")
        self.assertEqual(crime["note"], "October had fewer reported offenses than any month in two years, and fell below the usual range. September was inside it. "
                                        "One low month is not counted as unusually low; it takes two in a row.")

    def test_reported_crime_by_type(self):
        crime = self.page["crime"]
        rows = [(row["name"], row["count"], row["change"], row["width"]) for row in crime["types"]]
        self.assertEqual(rows[:8], [("Theft", "848", "down 6%", 100), ("Assault", "654", "up 4%", 77), ("Vandalism", "299", "down 19%", 35), ("Fraud", "190", "up 1%", 22),
                                    ("Vehicle theft", "172", "down 38%", 20), ("Drugs", "126", "up 1%", 15), ("Burglary", "109", "down 10%", 13),
                                    ("Forcible sex offenses", "47", "up 21%", 6)])
        self.assertEqual(rows[8:11], [("Robbery", "28", "22 the year before", 3), ("Pornography or obscene material", "19", "23 the year before", 2),
                                      ("Weapons violations", "16", "down 47%", 2)])
        self.assertIn(("Homicide", "5", "1 the year before", 1), rows)
        self.assertEqual(([row["more"] for row in crime["types"]], crime["types_show"]), ([False] * 8 + [True] * 12, "Show all 20 types"))
        self.assertEqual(crime["split"], "66% were property crimes, 28% were against people, and 7% were drug, weapon and similar offenses. Citywide the split is 65, 24 and 12.")
        self.assertEqual(crime["types_note"], "A change is given as a percent from 30 offenses the year before. From fewer, a few reports would swing it, so that year's count is given.")

    def test_reported_crime_by_year_and_its_records(self):
        crime = self.page["crime"]
        self.assertEqual(crime["years_heading"], "January through October, by year")
        self.assertEqual(crime["years"], [{"year": 2023, "count": "3,342"}, {"year": 2024, "count": "3,013"}, {"year": 2025, "count": "2,271"}, {"year": 2026, "count": "2,077"}])
        self.assertEqual(crime["years_said"], "Down 38% since 2023. Citywide the drop is 18%.")
        self.assertEqual(crime["records"]["label"], "Open these 171 records at the city")
        # The button opens the city's own table of October's records, and the link under it the query behind the count
        # (tests/test_records_links.py).
        self.assertEqual(crime["records"]["href"], build.table_address("78213", MONTH, MONTH))
        self.assertEqual(crime["records"]["raw"], build.records_address("78213", MONTH, MONTH))
        self.assertIn("%2778213%27", crime["records"]["raw"])
        self.assertIn("%272026-10-01%27", crime["records"]["raw"])
        self.assertIn("%272026-11-01%27", crime["records"]["raw"])       # October's records and no others

    def test_the_months_calls_open_at_the_city_too(self):
        # Every flag has a receipt. For every other reading the brief is its own: the chart, the rule, and the records.
        records = self.page["calls"]["records"]
        self.assertEqual(records["label"], "Open these 2,041 records at the city")
        self.assertEqual(BRIEFS["78213"].calls.this.count, 2041)
        self.assertEqual(urllib.parse.unquote(records["href"]),
                         "https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql=SELECT * FROM \"9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5\" "
                         "WHERE \"Postal_Code\"='78213' AND \"Response_Date\">='2026-10-01' AND \"Response_Date\"<'2026-11-01'")
        self.assertNotEqual(records["href"], self.page["crime"]["records"]["href"])       # the calls file, not the offenses file
        self.assertEqual(PAGES["78239"]["calls"]["records"]["label"], "Open these 284 records at the city")

    def test_a_month_with_no_call_has_nothing_to_open(self):
        # None of the 2,013 briefs on file has such a month. A zip that small could.
        b = BRIEFS["78213"]
        none = dataclasses.replace(b, calls=dataclasses.replace(b.calls, this=dataclasses.replace(b.calls.this, count=0)))
        self.assertIsNone(sentences.records(WORDS, 0))
        context = build.brief_context(none, TABLES, AREAS, PULLED, WORDS)
        self.assertIsNone(context["calls"]["records"])
        self.assertNotIn('class="button outline" href=', build.render_brief(context))
        one = dataclasses.replace(b, calls=dataclasses.replace(b.calls, this=dataclasses.replace(b.calls.this, count=1)))
        self.assertEqual(build.brief_context(one, TABLES, AREAS, PULLED, WORDS)["calls"]["records"]["label"], "Open this record at the city")

    def test_calls_by_month(self):
        calls = self.page["calls"]
        self.assertEqual((calls["heading"], calls["status"]), ("Police calls", {"side": "inside", "label": "Inside its usual range", "how": None}))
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
                                                     "status": "Below its usual range", "side": "below", "how": None, "more": False}])
        inside = parts["inside"]["rows"]
        self.assertEqual((inside[0]["name"], inside[0]["count"], inside[0]["usual"], inside[0]["status"]), ("Disturbance", "227", "usual 187 to 253", None))
        self.assertEqual([row["more"] for row in inside], [False] * 8 + [True] * 6)     # a phone shows eight; the rest open in place
        self.assertTrue(parts["few"]["ring"] and not parts["inside"]["ring"])
        self.assertEqual(sum(len(part["rows"]) for part in parts.values()), 122)       # every kind with a call to show is on the page

    def test_the_wait(self):
        waited = self.page["waits"]
        self.assertEqual(waited["cells"], [{"label": "Non-emergency, typical", "value": "17 min", "note": "14,714 calls", "words": False},
                                           {"label": "Emergency, typical", "value": "4 min", "note": "107 calls", "words": False}])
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
                         ['"Usual range"', '"Unusual" means', "Waits cover", '"No report"', "These are"])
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

    def test_reported_crime_gives_a_typical_month_in_place_of_a_percent(self):
        crime = self.page["crime"]
        self.assertEqual(crime["status"], {"side": "few", "label": "Too few to judge", "how": None})
        self.assertEqual(crime["cells"], [{"label": "Offenses in October", "value": "28", "note": "usual 17 to 37"},
                                          {"label": "A typical month", "value": "25", "note": "12-month average"}])
        self.assertIsNone(crime["note"])           # nothing is said about a month that cannot be judged: the opening has said why

    def test_reported_crime_is_listed_by_type_and_by_year_all_the_same(self):
        crime = self.page["crime"]
        rows = [(row["name"], row["count"], row["change"]) for row in crime["types"]]
        self.assertEqual(rows[:5], [("Assault", "85", "up 13%"), ("Theft", "66", "up 2%"), ("Fraud", "41", "up 5%"),
                                    ("Vehicle theft", "40", "28 the year before"), ("Vandalism", "39", "29 the year before")])
        self.assertEqual((len(rows), crime["types_show"]), (16, "Show all 16 types"))
        self.assertEqual(crime["split"], "67% were property crimes, 29% were against people, and 4% were drug, weapon and similar offenses. Citywide the split is 65, 24 and 12.")
        self.assertEqual([cell["count"] for cell in crime["years"]], ["273", "273", "218", "264"])
        self.assertEqual(crime["years_said"], "Down 3% since 2023. Citywide the drop is 18%.")
        self.assertEqual(crime["records"]["label"], "Open these 28 records at the city")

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
        # The wait is said in words, and the page is told so: it sets words to fit their half of the row (tests/test_languages.py).
        self.assertEqual(waited["cells"][1], {"label": "Emergency, typical", "value": "Too few", "note": "13 calls", "words": True})
        self.assertEqual((waited["cells"][0]["value"], waited["cells"][0]["words"]), ("22 min", False))      # the figure beside it is a figure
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

    def test_how_to_read_it_starts_with_a_key_to_the_marks(self):
        # Each reading on a brief has a mark in front of it. On 78239's the first mark a reader meets is the ring before
        # "too few to judge", with nothing to say what it was: the owner took it for a stray bullet on December 1, 2026.
        # He chose to keep the marks and give every brief a key, since the other three would want explaining too.
        key = [{"swatch": "high", "label": "Unusually high"}, {"swatch": "low", "label": "Unusually low"},
               {"swatch": "ink", "label": "Not flagged"}, {"swatch": "ring", "label": "Too few to judge"}]
        for zip_code in ("78213", "78239"):
            self.assertEqual(PAGES[zip_code]["marks"], key)
            page = build.render_brief(PAGES[zip_code])
            foot = page[page.index('<footer class="footer"'):]
            self.assertTrue(foot.split("\n")[1].startswith('<div class="kicker">How to read this</div>'))
            self.assertEqual(foot.split("\n")[2],
                             '<div class="legend label marks"><span><span class="swatch high" aria-hidden="true"></span>Unusually high</span>'
                             '<span><span class="swatch low" aria-hidden="true"></span>Unusually low</span>'
                             '<span><span class="swatch ink" aria-hidden="true"></span>Not flagged</span>'
                             '<span><span class="swatch ring" aria-hidden="true"></span>Too few to judge</span></div>')
        # The key's marks are the ones a status line draws: the same shape and color for each word.
        css = (build.HERE / "static" / "site.css").read_text()
        for mark, status in ((".swatch.high { border-radius: 50%; background: var(--red); }", ".status.high::before { border-radius: 50%; background: var(--red); }"),
                             (".swatch.low { background: var(--navy); }", ".status.low::before { background: var(--navy); }"),
                             (".swatch.ink { border-radius: 50%; background: var(--ink); }", "border-radius: 50%; background: var(--ink); }"),
                             (".swatch.ring { border-radius: 50%; border: 2px solid var(--ink); }", ".status.few::before { border-radius: 50%; border: 2px solid var(--ink);")):
            self.assertIn(mark, css)
            self.assertIn(status, css)
        # Three of the four labels are the words a status line says, and the fourth is the only new one.
        self.assertEqual(WORDS.raw("ui")["brief"]["marks"], {"other": "Not flagged"})

    def test_how_to_read_it_starts_with_what_too_few_means(self):
        read = self.page["read"]
        self.assertEqual(read[0], '"Too few to judge" means the zip averages fewer than 30 a month of that measure, so luck alone swings its counts a long way. '
                                  "It is called out only when a change is more than luck could explain. "
                                  "Here that covers reported crime and the kinds of call listed as too few, not calls as a whole.")
        self.assertEqual(read[1:4], PAGES["78213"]["read"][:2] + ['Waits cover the 66% of calls with a recorded arrival. "Typical" means the median.'])
        self.assertEqual(read[4], PAGES["78213"]["read"][3])
        self.assertEqual(len(read), 6)      # and last, where this zip's figures stop: tests/test_locator.py


class ThePages(unittest.TestCase):
    def test_as_html(self):
        for zip_code, context in PAGES.items():
            page = build.render_brief(context)
            self.assertNotRegex(page, r"\{\{|\}\}|\{%|None|Undefined", zip_code)
            self.assertEqual(page.count("<h1"), 1)
            self.assertIn('<link rel="alternate" type="text/plain" href="../2026-10.txt">', page)
            # Nothing is loaded from a third party: the only addresses off the site are links to the city.
            self.assertNotRegex(page, r'(src|href)="(https?:)?//(?!www\.sa\.gov|gis\.sanantonio\.gov|data\.sanantonio\.gov)', zip_code)
            self.assertNotRegex(page, r'src="(https?:)?//', zip_code)
        page = build.render_brief(PAGES["78213"])
        self.assertEqual(len(re.findall(r'<div class="kind( more)?">', page)), 122)
        self.assertEqual(len(re.findall(r'<div class="kind more">', page)), 6 + 95)          # past the first eight of 14, and of 103
        self.assertEqual(page.count('data-do="show"'), 4)
        self.assertEqual(len(re.findall(r'<div class="type( more)?">', page)), 20)
        self.assertEqual(page.count('<a class="button" href="https://data.sanantonio.gov/'), 1)        # one solid button a screen
        # The month's calls open from the outlined form of the button, which does not count as the screen's one. It ends "Police calls".
        self.assertEqual(page.count('<a class="button outline" href="https://data.sanantonio.gov/'), 1)
        calls = page[page.index("<h2>Police calls</h2>"):page.index("<h2>How long is the wait?</h2>")]
        self.assertTrue(calls.rstrip().endswith('">Open these 2,041 records at the city</a>\n<p class="caption">This opens the city&#39;s raw data, as text. '
                                                'The city&#39;s own table cannot be set to a month of calls.</p>\n'
                                                '<p class="caption">The city shows its records as they are today. This page counts them as they were on '
                                                'November 24, 2026, so the two counts can differ.</p>\n</section>\n\n<section class="section">'))
        self.assertNotIn("Open these 171 records", calls)
        # As a link the outlined button was 50 px tall where the mockup's is 48: its 1 px edge went on top of its height.
        # And a link's hover would turn its words the color of the page.
        css = (build.HERE / "static" / "site.css").read_text()
        self.assertIn(".button.outline { box-sizing: border-box; border: 1px solid var(--ink);", css)
        self.assertIn("a.button.outline:hover { color: var(--ink); }", css)
        self.assertIn("<noscript><style>.fold .more { display: flex !important; } .show-all { display: none; }</style></noscript>", page)
        self.assertIn("around <strong>1 pm</strong> waited the longest", page)

    def test_where_the_records_do_not_reach_back_the_list_of_types_promises_no_change(self):
        # The city's files start in January 2023, so an edition before December 2024 has no whole 12 months before its
        # last 12. Its list gives each count alone, and neither the page nor the text copy says a change is shown.
        self.assertTrue(BRIEFS["78213"].types_compared)
        page = build.render_brief(PAGES["78213"])
        self.assertIn('<p class="caption">Count, and change from the 12 months before.</p>', page)
        early = dataclasses.replace(BRIEFS["78213"], types=[dataclasses.replace(kind, before=None) for kind in BRIEFS["78213"].types])
        self.assertFalse(early.types_compared)
        context = build.brief_context(early, TABLES, AREAS, PULLED, WORDS)
        page = build.render_brief(context)
        self.assertIn('<p class="caption">Count.</p>', page)
        self.assertNotIn("change from the 12 months before", page)
        listed = page[page.index('id="types"'):page.index('<div class="years">')]
        self.assertEqual(set(re.findall(r'<span class="label">([^<]*)</span>', listed)), {""})       # a count on every row, and no change beside it
        types = next(line for line in context["text"].split("\n") if line.startswith("Offenses by type over the last 12 months"))
        self.assertTrue(types.startswith("Offenses by type over the last 12 months: Theft 848; Assault 654;"))
        self.assertNotIn("brackets", context["text"])
        self.assertEqual(types.split(". ")[0].count("("), 0)

    def test_a_chart_is_said_to_start_where_it_does(self):
        # A chart of months goes back two years, or to the first month on file. What is read aloud in its place had
        # always said two years: in the edition for February 2024, "from February 2022", a year before the city's files start.
        self.assertIn('aria-label="Reported offenses a day, by month, from October 2024 to October 2026.', build.render_brief(PAGES["78213"]))
        later = lambda table: counts.Counts(by_zip={z: {m: n for m, n in series.items() if m >= "2025-03"} for z, series in table.by_zip.items()},
                                            city={m: n for m, n in table.city.items() if m >= "2025-03"})
        tables = dataclasses.replace(TABLES, offenses=later(TABLES.offenses), calls=later(TABLES.calls))
        early = brief.build(tables, "78213", MONTH)
        page = build.render_brief(build.brief_context(early, tables, AREAS, PULLED, WORDS))
        self.assertIn('aria-label="Reported offenses a day, by month, from March 2025 to October 2026.', page)
        self.assertIn('aria-label="Police calls a day, by month, from March 2025 to October 2026.', page)
        self.assertNotIn("October 2024", page)
        self.assertIn('<p class="caption">Count.</p>', page)       # and with under two years on file, the list of types promises no change

    def test_a_usual_range_of_none_is_said_as_usually_none(self):
        # 78263 had no offense in any of the 12 months to December 2023, so in February 2024 its usual range is 0 to 0.
        # The site says "usually none" of a kind of call, and now of a zip.
        crime, calls = (edition.build(table, "2024-02").zips["78263"] for table in (TABLES.offenses, TABLES.calls))
        self.assertEqual((crime.this.count, crime.this.usual_low, crime.this.usual_high, crime.judged), (0, 0, 0, False))
        lead = [line.text for line in sentences.small_brief(WORDS, crime, calls)]
        self.assertEqual(lead[:2], ["San Antonio police recorded no offenses here in February.",
                                    "This zip usually has none, but counts this small swing too much to judge."])
        self.assertEqual(sentences.reported_alt(WORDS, crime, "2023-01").text,
                         "Reported offenses a day, by month, from January 2023 to February 2024. February 2024 had 0 offenses. Usually none.")
        # One offense where there are usually none is said the same way: March 2025.
        march = edition.build(TABLES.offenses, "2025-03").zips["78263"]
        self.assertEqual((march.this.count, march.this.usual_high), (1, 0))
        self.assertEqual(sentences.small_brief(WORDS, march, calls)[1].text, "This zip usually has none, but counts this small swing too much to judge.")
        # A range with something in it is said as before.
        self.assertEqual(sentences.small_brief(WORDS, BRIEFS["78239"].crime, BRIEFS["78239"].calls)[1].text,
                         "That is inside this zip's usual range of 17 to 37, but counts this small swing too much to judge.")
        self.assertNotIn("0 to 0", " ".join(lead))

    def test_the_copy_as_text_holds_every_list_whole(self):
        text = PAGES["78213"]["text"]
        self.assertTrue(text.startswith("SA Zips brief · zip 78213 · October 2026\n\nReported crime was low: 171 offenses"))
        self.assertIn("Reported crime in October: 171 offenses. Usual range 197 to 265. Below its usual range. October had fewer reported offenses", text)
        types = next(line for line in text.split("\n") if line.startswith("Offenses by type over the last 12 months"))
        self.assertIn("Theft 848 (898); Assault 654 (629);", types)
        self.assertIn("Homicide 5 (1);", types)                    # the two counts, and no percent of them
        self.assertEqual(types.count(" ("), 20)
        self.assertIn("January through October, by year: 2023 3,342, 2024 3,013, 2025 2,271, 2026 2,077. Down 38% since 2023. Citywide the drop is 18%. "
                      "An offense report records a possible crime as first written up.", text)
        self.assertIn("Outside their usual range: Assist the public 29 (usual 31 to 57, below its usual range).", text)
        kinds = next(line for line in text.split("\n") if line.startswith("Kinds of call in October"))
        self.assertEqual(kinds.count("(usual ") + kinds.count("(usually "), 122)
        self.assertIn("Drowning 1 (usually none)", kinds)                    # none in any of the 12 months: not "usual 0 to 0"
        self.assertNotIn(" 0 to 0", text)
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
                             ["78213/2026-10.json", "78213/2026-10.txt", "78213/2026-10/index.html", "78213/map.svg",
                              "78239/2026-10.json", "78239/2026-10.txt", "78239/2026-10/index.html", "78239/map.svg"])
            self.assertEqual((Path(folder) / "78239" / "2026-10.txt").read_text(), PAGES["78239"]["text"])

    def test_the_command_wants_every_call_table_or_none(self):
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            build.main([str(COUNTS / "offenses.csv"), str(AREAS_PATH), MONTH, "--pulled", PULLED, "--calls", str(COUNTS / "calls.csv")])
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):     # every call table, and no offenses by type
            build.main([str(COUNTS / "offenses.csv"), str(AREAS_PATH), MONTH, "--pulled", PULLED, "--groups", str(GROUPS), "--calls", str(COUNTS / "calls.csv"),
                        "--kinds", str(TYPES), "--waits", str(CALL_TABLES / "waits.csv"), "--outcomes", str(CALL_TABLES / "outcomes.csv"),
                        "--starts", str(CALL_TABLES / "starts.csv")])


if __name__ == "__main__":
    unittest.main()
