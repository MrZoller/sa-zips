"""The data file beside a brief (sazips/site/data.py): the brief's figures as numbers under fixed names.

The owner chose its shape on December 3, 2026: numbers and the page's sentences, a reading as one of six short codes
with the site's words for each listed once, everything the brief shows, and a line that says how to cite the page.
"""

import dataclasses
import json
import re
import tempfile
import unittest
from pathlib import Path

from sazips import brief, months, rules
from sazips.site import build, data
from tests import test_brief, test_calls_receipt, test_kind_receipt

TABLES, AREAS, WORDS, PULLED, MONTH = test_brief.TABLES, test_brief.AREAS, test_brief.WORDS, test_brief.PULLED, test_brief.MONTH
BRIEFS, PAGES = test_brief.BRIEFS, test_brief.PAGES
FILES = {zip_code: page["data"] for zip_code, page in PAGES.items()}
BIG, SMALL = FILES["78213"], FILES["78239"]         # reported crime judged, and too few to judge


def made(b) -> dict:
    """The data file of a brief the tests put together from the pinned one."""
    return build.brief_context(b, TABLES, AREAS, PULLED, WORDS)["data"]


def leaves(value, at=""):
    """Every value in the file that is not a table or a list, with where it sits."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from leaves(inner, f"{at}.{key}" if at else key)
    elif isinstance(value, list):
        for inner in value:
            yield from leaves(inner, at + "[]")
    else:
        yield at, value


class TheFile(unittest.TestCase):
    def test_it_is_one_line_of_json_that_reads_back_the_same(self):
        for zip_code, held in FILES.items():
            written = data.dumps(held)
            self.assertEqual(json.loads(written), json.loads(json.dumps(held)), zip_code)
            self.assertEqual((written.count("\n"), written[-1]), (1, "\n"), zip_code)
            self.assertNotRegex(written, r"NaN|Infinity|\\u", zip_code)        # plain numbers, and its words in UTF-8 as written
            self.assertNotIn(", ", written[:200])                              # no padding between its parts

    def test_its_words_are_written_as_they_are(self):
        # The file is UTF-8, as JSON is by default: a Spanish file's words must not come out as escapes.
        self.assertEqual(data.dumps({"said": "Español · 70%"}), '{"said":"Español · 70%"}\n')

    def test_its_parts_in_the_order_the_brief_gives_things(self):
        for held in FILES.values():
            self.assertEqual(list(held), ["file", "version", "language", "zip", "month", "page", "as_text", "summary", "cite", "source",
                                          "keep_in_mind", "rule", "readings", "where", "reported_crime", "police_calls"])
        self.assertEqual({key: BIG[key] for key in ("file", "version", "language", "zip", "month", "page", "as_text")},
                         {"file": "brief", "version": 1, "language": "en", "zip": "78213", "month": "2026-10",
                          "page": "https://sazips.com/78213/2026-10", "as_text": "https://sazips.com/78213/2026-10.txt"})

    def test_every_value_is_a_number_a_word_or_nothing(self):
        for zip_code, held in FILES.items():
            for at, value in leaves(held):
                self.assertIn(type(value), (int, float, str, type(None)), f"{zip_code} {at}")
                self.assertNotIsInstance(value, bool, at)

    def test_the_names_are_the_same_whatever_the_zip(self):
        # A program reads the file by its names. A zip too few to judge has the same ones as any other: the one part
        # it lacks is a list with nothing in it, which is still there.
        names = lambda held: {at for at, _ in leaves(held)}
        self.assertLessEqual(names(SMALL), names(BIG))
        self.assertEqual({at.rsplit(".", 1)[0] for at in names(BIG) - names(SMALL)}, {"police_calls.kinds.started_by_officers[]"})
        self.assertEqual(SMALL["police_calls"]["kinds"]["started_by_officers"], [])


class ItsWordsAreThePages(unittest.TestCase):
    def test_the_summary_is_the_briefs_opening(self):
        self.assertEqual(BIG["summary"], PAGES["78213"]["opening"]["sentences"])
        self.assertEqual(len(BIG["summary"]), 5)
        # A zip whose crime is too few to judge opens with a headline and two paragraphs: the same sentences, in order.
        opening = PAGES["78239"]["opening"]
        self.assertEqual(" ".join(SMALL["summary"]), " ".join([opening["headline"], *opening["paragraphs"]]))

    def test_what_to_keep_in_mind_is_what_the_copy_as_text_carries(self):
        for zip_code, held in FILES.items():
            mind, text = held["keep_in_mind"], PAGES[zip_code]["text"]
            for line in mind:
                self.assertIn(line, text, zip_code)
            self.assertEqual(len(mind), len(set(mind)), zip_code)
            self.assertEqual(mind[0], "A call is a request for police, not a confirmed crime.")
            self.assertEqual(mind[-1], "This is not a ranking. Each zip is compared only with its own past.")
            self.assertIn("An offense report records a possible crime as first written up. It is not a conviction, and totals differ from official FBI counts.", mind)
            self.assertIn("\"Usual range\" is the lowest and highest of the 12 months before last month. Months are compared per day, and the range is shown for a month this long.", mind)
        # How much of the zip San Antonio police cover goes with the figures of a zip they cover in part.
        self.assertTrue(any("Castle Hills and Balcones Heights, which have their own police departments" in line for line in BIG["keep_in_mind"]))

    def test_the_rule_and_the_six_readings_in_the_sites_words(self):
        self.assertEqual(BIG["rule"], WORDS.raw("receipt.text.rule"))
        self.assertIn(BIG["rule"], PAGES["78213"]["text"])
        self.assertEqual(BIG["readings"], {"high": "Unusually high", "low": "Unusually low", "above": "Above its usual range",
                                           "below": "Below its usual range", "inside": "Inside its usual range", "few": "Too few to judge"})
        self.assertEqual(set(BIG["readings"]), {rules.HIGH, rules.LOW, rules.ABOVE, rules.BELOW, rules.INSIDE, rules.FEW})

    def test_every_reading_in_the_file_is_one_of_the_six(self):
        for zip_code, held in FILES.items():
            found = [value for at, value in leaves(held) if at.endswith(".reading")]
            self.assertGreater(len(found), 100, zip_code)
            self.assertLessEqual(set(found), set(held["readings"]), zip_code)
        self.assertEqual((BIG["reported_crime"]["reading"], SMALL["reported_crime"]["reading"]), ("below", "few"))

    def test_how_to_cite_it(self):
        self.assertEqual(BIG["cite"], "SA Zips, zip 78213, October 2026, https://sazips.com/78213/2026-10. "
                                      "Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY.")
        self.assertIn("zip 78239, October 2026, https://sazips.com/78239/2026-10.", SMALL["cite"])
        # The brief's copy as text says the same, on the line before its last, which is the brief's address.
        for zip_code, held in (("78213", BIG), ("78239", SMALL)):
            self.assertEqual(PAGES[zip_code]["text"].rstrip("\n").split("\n")[-3:],
                             ["", f"How to cite: {held['cite']}", f"This brief: https://sazips.com/{zip_code}/2026-10"], zip_code)

    def test_the_source_is_dated_and_gives_each_file_and_the_license(self):
        source = BIG["source"]
        self.assertEqual(source["said"], "SAPD Calls for Service and SAPD Offenses, Open Data SA, City of San Antonio. License CC BY. "
                                         "Records through October 31, 2026, as pulled from the city's files on November 24, 2026. "
                                         "If the city later changes a number shown here, the corrections log says so.")
        self.assertIn(source["said"], PAGES["78213"]["text"])
        self.assertEqual({key: value for key, value in source.items() if key != "said"},
                         {"records_through": "2026-10-31", "pulled": "2026-11-24", "license": "CC BY",
                          "offenses_file": "https://data.sanantonio.gov/dataset/sapd-offenses",
                          "calls_file": "https://data.sanantonio.gov/dataset/sapd-calls-for-service", "corrections": "https://sazips.com/corrections"})
        self.assertIn(f"License {build.LICENSE}.", source["said"])        # the license it gives by itself is the one the line names

    def test_where_the_figures_stop(self):
        self.assertEqual(BIG["where"], {"patrol_area": "Central and North patrol areas", "inside_san_antonio_percent": 70.2,
                                        "other_cities": [{"name": "Castle Hills", "percent": 28.4}, {"name": "Balcones Heights", "percent": 1.4}],
                                        "outside_any_city_percent": 0.0,
                                        "said": "About 70% of the zip's area is inside San Antonio. The rest is Castle Hills and Balcones Heights."})
        self.assertEqual((SMALL["where"]["inside_san_antonio_percent"], SMALL["where"]["outside_any_city_percent"]), (18.6, 53.9))
        # A share is given to one decimal, however finely the shapes were measured.
        measured = dataclasses.replace(BRIEFS["78213"].coverage, inside=69.5678, cities=(("Castle Hills", 28.4321),), outside=2.0001)
        where = made(dataclasses.replace(BRIEFS["78213"], coverage=measured))["where"]
        self.assertEqual((where["inside_san_antonio_percent"], where["other_cities"], where["outside_any_city_percent"]),
                         (69.6, [{"name": "Castle Hills", "percent": 28.4}], 2.0))
        for held in FILES.values():
            where = held["where"]
            whole = where["inside_san_antonio_percent"] + where["outside_any_city_percent"] + sum(city["percent"] for city in where["other_cities"])
            self.assertAlmostEqual(whole, 100, delta=0.2)
            self.assertIn(where["said"], PAGES[held["zip"]]["text"])


class ItsFigures(unittest.TestCase):
    def test_a_count_against_its_usual_range_and_what_the_rule_makes_of_it(self):
        crime, calls = BIG["reported_crime"], BIG["police_calls"]
        self.assertEqual({key: crime[key] for key in ("count", "usual_low", "usual_high", "reading", "same_month_last_year")},
                         {"count": 171, "usual_low": 197, "usual_high": 265, "reading": "below", "same_month_last_year": 244})
        self.assertEqual(crime["last_month"], {"month": "2026-09", "count": 201, "usual_low": 191, "usual_high": 257, "side": "inside"})
        self.assertEqual({key: calls[key] for key in ("count", "usual_low", "usual_high", "reading", "same_month_last_year")},
                         {"count": 2041, "usual_low": 1993, "usual_high": 2453, "reading": "inside", "same_month_last_year": 2453})
        self.assertEqual(calls["last_month"]["side"], "below")
        # The copy as text says the same of each.
        text = PAGES["78213"]["text"]
        self.assertIn("Reported crime in October: 171 offenses. Usual range 197 to 265. Below its usual range.", text)
        self.assertIn("Police calls in October: 2,041. Usual range 1,993 to 2,453. Inside its usual range.", text)

    def test_the_months_each_chart_draws(self):
        for zip_code, held in FILES.items():
            for part, table in (("reported_crime", TABLES.offenses), ("police_calls", TABLES.calls)):
                drawn = held[part]["by_month"]
                self.assertEqual([row["month"] for row in drawn], months.span("2024-10", "2026-10"), part)
                self.assertEqual([row["count"] for row in drawn], [table.by_zip[zip_code].get(month, 0) for month in months.span("2024-10", "2026-10")], part)
                self.assertEqual(drawn[-1]["count"], held[part]["count"], part)

    def test_a_change_is_the_two_counts_and_never_a_percent(self):
        # The site says a percent only from 30 (sazips/brief.py). The file gives what a percent would be taken from.
        for held in FILES.values():
            for part in ("reported_crime", "police_calls"):
                figures = json.dumps(held[part])
                self.assertNotIn("%", figures.replace("%20", "").replace("%22", "").replace("%27", "").replace("%3D", "").replace("%3E", "").replace("%3C", ""))
                self.assertFalse([at for at, _ in leaves(held[part]) if "percent" in at or "change" in at])
        calls = BIG["police_calls"]
        self.assertEqual(calls["over_12_months"], {"count": 25252, "year_before": 28730})
        self.assertEqual(calls["city"], {"count": 138193, "same_month_last_year": 145521, "over_12_months": {"count": 1668505, "year_before": 1718411},
                                         "non_emergency_typical_seconds": 1054})
        self.assertEqual((BIG["reported_crime"]["city"]["count"], BIG["reported_crime"]["city"]["same_month_last_year"]), (10593, 11587))

    def test_every_type_of_offense_with_both_names_and_its_class(self):
        b, listed = BRIEFS["78213"], BIG["reported_crime"]["types_over_12_months"]
        self.assertEqual(listed[0], {"type": "Theft", "city_name": "Larceny/Theft Offenses", "class": "property", "count": 848, "year_before": 898})
        self.assertEqual([(row["city_name"], row["count"], row["year_before"]) for row in listed], [(kind.name, kind.now, kind.before) for kind in b.types])
        self.assertEqual(len(listed), 20)
        self.assertLessEqual({row["class"] for row in listed}, {"property", "person", "society"})
        by_class = BIG["reported_crime"]["by_class_over_12_months"]
        self.assertEqual(by_class, {"property": 1668, "person": 707, "society": 167})
        for name, count in by_class.items():
            self.assertEqual(count, sum(row["count"] for row in listed if row["class"] == name), name)
        self.assertEqual(BIG["reported_crime"]["by_year_january_through_this_month"],
                         [{"year": 2023, "count": 3342}, {"year": 2024, "count": 3013}, {"year": 2025, "count": 2271}, {"year": 2026, "count": 2077}])
        # The copy as text lists the same types with the same two counts.
        for row in listed:
            self.assertIn(f"{row['type']} {WORDS.number(row['count'])} ({WORDS.number(row['year_before'])})", PAGES["78213"]["text"], row["type"])

    def test_every_kind_of_call_in_the_four_parts_of_the_pages_list(self):
        for zip_code, held in FILES.items():
            b, parts = BRIEFS[zip_code], held["police_calls"]["kinds"]
            self.assertEqual(list(parts), ["outside_usual_range", "inside_usual_range", "started_by_officers", "too_few_to_judge"])
            for name, judged in (("outside_usual_range", b.kinds.outside), ("inside_usual_range", b.kinds.inside),
                                 ("started_by_officers", b.kinds.officers), ("too_few_to_judge", b.kinds.few)):
                self.assertEqual([(row["city_name"], row["count"], row["usual_low"], row["usual_high"], row["reading"]) for row in parts[name]],
                                 [(kind.name, kind.verdict.this.count, kind.verdict.this.usual_low, kind.verdict.this.usual_high, kind.verdict.status) for kind in judged], name)
            self.assertEqual({row["reading"] for row in parts["too_few_to_judge"]}, {"few"})
            self.assertEqual({row["reading"] for row in parts["inside_usual_range"]}, {"inside"})
            # The copy as text lists the same kinds with the same counts.
            for row in (row for rows in parts.values() for row in rows):
                self.assertIn(f"{row['kind']} {WORDS.number(row['count'])} (", PAGES[zip_code]["text"], row["kind"])
        parts = BIG["police_calls"]["kinds"]
        self.assertEqual({name: len(rows) for name, rows in parts.items()},
                         {"outside_usual_range": 1, "inside_usual_range": 14, "started_by_officers": 4, "too_few_to_judge": 103})
        self.assertEqual(parts["outside_usual_range"][0], {"kind": "Assist the public", "city_name": "Assist the Public", "count": 29,
                                                           "usual_low": 31, "usual_high": 57, "reading": "below", "receipt": None})

    def test_waits_in_seconds_from_timed_calls(self):
        waits = BIG["police_calls"]["waits_over_12_months"]
        self.assertEqual(waits["non_emergency"], {"calls": 25111, "timed": 14714, "needed": 100, "typical_seconds": 1042,
                                                  "three_in_four_seconds": 2089, "nine_in_ten_seconds": 4072, "over_an_hour": 1797})
        self.assertEqual(waits["emergency"], {"calls": 141, "timed": 107, "needed": 100, "typical_seconds": 258})       # a typical wait and a count, and nothing finer
        self.assertEqual([row["hour"] for row in waits["by_hour"]], list(range(24)))
        self.assertEqual(waits["by_hour"][0], {"hour": 0, "timed": 664, "needed": 50, "typical_seconds": 740})
        # The brief says "A typical non-emergency call waited 17 minutes": 1,042 seconds.
        self.assertEqual(1042 // 60, 17)
        self.assertIn("A typical non-emergency call waited 17 minutes.", BIG["summary"][3])

    def test_too_few_timed_calls_gives_no_wait_and_says_how_many_it_takes(self):
        waits = SMALL["police_calls"]["waits_over_12_months"]
        self.assertEqual(waits["emergency"], {"calls": 15, "timed": 13, "needed": 100, "typical_seconds": None})
        self.assertEqual([row for row in waits["by_hour"] if row["typical_seconds"] is None][:2],
                         [{"hour": 3, "timed": 35, "needed": 50, "typical_seconds": None}, {"hour": 4, "timed": 37, "needed": 50, "typical_seconds": None}])
        for row in waits["by_hour"]:
            self.assertEqual(row["typical_seconds"] is None, row["timed"] < row["needed"], row)

    def test_how_calls_ended_adds_up(self):
        for zip_code, held in FILES.items():
            ended = held["police_calls"]["how_calls_ended_over_12_months"]
            rows = ended["kinds"] + ended["started_by_officers"]
            for row in [ended["all"], ended["smaller_kinds_together"], *rows]:
                self.assertEqual(row["calls"], row["report_written"] + row["no_report"] + row["cancelled"] + row["other"], row)
            self.assertEqual(ended["all"]["calls"], sum(row["calls"] for row in rows) + ended["smaller_kinds_together"]["calls"], zip_code)
            self.assertEqual(ended["all"]["calls"], held["police_calls"]["over_12_months"]["count"], zip_code)
        ended = BIG["police_calls"]["how_calls_ended_over_12_months"]
        self.assertEqual(ended["all"], {"calls": 25252, "report_written": 7344, "no_report": 17095, "cancelled": 813, "other": 0})
        self.assertEqual(ended["kinds"][0], {"kind": "911 hang-up", "city_name": "911 Hang Up", "calls": 2581, "report_written": 521,
                                             "no_report": 1745, "cancelled": 315, "other": 0})
        self.assertEqual((len(ended["kinds"]), len(ended["started_by_officers"]), ended["smaller_kinds_together"]["kinds"]), (56, 5, 60))


class WhatNothingMeans(unittest.TestCase):
    """`None` is the brief having nothing to give, never a figure left out."""

    def test_a_reading_that_is_not_a_flag_has_no_receipt(self):
        for held in FILES.values():
            self.assertEqual((held["reported_crime"]["receipt"], held["police_calls"]["receipt"]), (None, None))
            self.assertEqual([at for at, value in leaves(held) if at.endswith(".receipt") and value is not None], [])

    def test_a_flag_gives_its_receipts_address(self):
        low = made(test_calls_receipt.LOW)                  # 78213's calls, unusually low in August 2026
        self.assertEqual((low["police_calls"]["reading"], low["police_calls"]["receipt"]), ("low", "https://sazips.com/78213/2026-08/calls"))
        self.assertIsNone(low["reported_crime"]["receipt"])
        flagged = rules.judge(TABLES.offenses.by_zip["78216"], MONTH, TABLES.offenses.first)       # 78216's reported crime, set in 78213's brief
        crime = made(dataclasses.replace(BRIEFS["78213"], crime=flagged))["reported_crime"]
        self.assertEqual((crime["reading"], crime["receipt"]), ("low", "https://sazips.com/78213/2026-10/offenses"))

    def test_a_flagged_kind_gives_its_own_whoever_starts_it(self):
        shots = made(test_kind_receipt.SHOTS_BRIEF)["police_calls"]["kinds"]
        given = {name: [(row["city_name"], row["reading"], row["receipt"]) for row in rows if row["receipt"]] for name, rows in shots.items()}
        self.assertEqual(given["outside_usual_range"], [("Shot Fired/Heard", "low", "https://sazips.com/78213/2026-09/calls/shot-fired-heard")])
        plan = made(test_kind_receipt.PLAN_BRIEF)["police_calls"]["kinds"]
        self.assertEqual([(row["city_name"], row["reading"], row["receipt"]) for row in plan["started_by_officers"] if row["receipt"]],
                         [("Crime Plan - High Visibility", "high", "https://sazips.com/78213/2025-10/calls/crime-plan-high-visibility")])
        # Only a flag has one: every kind with a receipt is unusually high or low, and every such kind has one.
        for parts in (shots, plan):
            for row in (row for rows in parts.values() for row in rows):
                self.assertEqual(row["receipt"] is not None, row["reading"] in ("high", "low"), row["city_name"])

    def test_where_the_citys_files_do_not_reach_back_the_earlier_count_is_nothing(self):
        early = dataclasses.replace(BRIEFS["78213"], types=[brief.Type(kind.name, kind.now, None) for kind in BRIEFS["78213"].types],
                                    calls_year=(BRIEFS["78213"].calls_year[0], None))
        held = made(early)
        self.assertEqual({row["year_before"] for row in held["reported_crime"]["types_over_12_months"]}, {None})
        self.assertEqual(held["police_calls"]["over_12_months"], {"count": 25252, "year_before": None})

    def test_each_count_opens_its_months_records_at_the_city(self):
        self.assertEqual(BIG["reported_crime"]["records_at_the_city"], build.records_address("78213", MONTH, MONTH))
        self.assertEqual(BIG["police_calls"]["records_at_the_city"], build.calls_records_address("78213", MONTH, MONTH))
        # The file gives the query, which a program can read. The page's button opens the city's table of the same records.
        self.assertEqual(BIG["reported_crime"]["records_at_the_city"], PAGES["78213"]["crime"]["records"]["raw"])


class TheSite(unittest.TestCase):
    LINK = re.compile(r'<link rel="alternate" type="application/json" href="([^"]+)">')

    def test_it_is_written_beside_the_brief_and_the_page_links_it(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            build.build_briefs(TABLES, test_brief.AREAS_PATH, MONTH, PULLED, out)
            for zip_code in ("78213", "78239"):
                page = (out / zip_code / MONTH / "index.html").read_text()
                self.assertEqual(self.LINK.findall(page), ["../2026-10.json"], zip_code)
                there = (out / zip_code / MONTH / "../2026-10.json").resolve()
                self.assertEqual(there, (out / zip_code / "2026-10.json").resolve())
                self.assertEqual(there.read_text(encoding="utf-8"), data.dumps(FILES[zip_code]), zip_code)
                self.assertEqual(json.loads(there.read_text(encoding="utf-8"))["page"], f"https://sazips.com/{zip_code}/2026-10")
                # The page still links its copy as text, and the data file names it.
                self.assertIn('<link rel="alternate" type="text/plain" href="../2026-10.txt">', page)
                self.assertTrue((out / zip_code / "2026-10.txt").is_file())


if __name__ == "__main__":
    unittest.main()
