"""The receipt for the whole city's reported crime, in a month when the rule flags its own total.

Every flag gets a receipt: the owner's choice of December 2, 2026. The city's total is judged first, by the same
rule, and the front page says its reading once, under the headline. In four of the 33 months on the site that
reading is "unusually low", and until December 3, 2026 it had no receipt. The pinned counts hold the city's totals
and its offenses by type, so these read the real months: November 2024 and January 2026.
"""

import dataclasses
import tempfile
import unittest
import urllib.parse
from pathlib import Path

from sazips import counts as counts_module, months, rules, sentences
from sazips.site import build
from tests import test_brief, test_site

OFFENSES, AREAS, WORDS, PULLED = test_site.OFFENSES, test_site.AREAS, test_site.WORDS, test_site.PULLED
BY_TYPE = test_brief.TABLES.city_types
CITY_TYPES_PATH = test_site.FIXTURES / "types-2026-11-25" / "city-offenses.csv"
FLAGGED = ("2024-11", "2024-12", "2025-12", "2026-01")
PAGE = {month: build.city_receipt_context(OFFENSES, BY_TYPE, month, PULLED, WORDS) for month in ("2024-11", "2026-01")}


class WhenTheCityHasOne(unittest.TestCase):
    def test_the_four_months_its_total_is_flagged(self):
        flagged = [month for month in months.span("2024-02", "2026-10") if rules.judge(OFFENSES.city, month, OFFENSES.first).flagged]
        self.assertEqual(tuple(flagged), FLAGGED)
        self.assertEqual({rules.judge(OFFENSES.city, month, OFFENSES.first).status for month in FLAGGED}, {"low"})

    def test_only_a_flag_has_one(self):
        # October 2026: 10,593 offenses, inside the city's usual range. September 2025: below it, for one month.
        self.assertEqual(rules.judge(OFFENSES.city, "2026-10", OFFENSES.first).status, "inside")
        for month in ("2026-10", "2025-11"):
            self.assertFalse(rules.judge(OFFENSES.city, month, OFFENSES.first).flagged)
            with self.assertRaises(ValueError):
                build.city_receipt_context(OFFENSES, BY_TYPE, month, PULLED, WORDS)

    def test_the_types_pinned_are_the_citys_whole_count(self):
        for month in FLAGGED:
            self.assertEqual(sum(int(series.get(month, 0)) for series in BY_TYPE.values()), OFFENSES.city[month])


class TheClaim(unittest.TestCase):
    def test_what_it_says_and_where_it_is(self):
        page = PAGE["2024-11"]
        self.assertEqual(page["side"], "low")
        self.assertEqual(page["title"], "Citywide, November 2024: how we know | SA Zips")
        self.assertEqual(page["headline"], "Citywide there were 11,197 offenses reported in November. The usual range is 12,126 to 13,703.")
        self.assertEqual(page["last"], "October was below its range too, with 12,367 against a usual 12,530 to 14,159.")
        self.assertEqual(page["address"], "https://sazips.com/2024-11/offenses")
        self.assertEqual(build.city_receipt_address("2024-11"), "2024-11/offenses")
        self.assertEqual(page["text_href"], "../offenses.txt")
        self.assertEqual(page["other_language"]["href"], "../../es/2024-11/offenses")

    def test_it_closes_to_the_front_page_its_link_is_on(self):
        self.assertEqual(PAGE["2024-11"]["close"], "../../" + build.front_address("2024-11"))

    def test_it_is_the_front_pages_own_figures(self):
        front = build.front_context(OFFENSES, AREAS, "2024-11", PULLED, WORDS)
        self.assertEqual(front["city"], "Citywide there were 11,197 offenses reported, unusually low against a usual 12,126 to 13,703.")
        for figure in ("11,197", "12,126", "13,703"):
            self.assertIn(figure, PAGE["2024-11"]["headline"])


class TheNumbers(unittest.TestCase):
    def test_the_two_months_the_chart_and_the_table(self):
        page = PAGE["2024-11"]
        self.assertEqual(page["months"], [{"month": "October 2024", "rate": "398.9", "count": "12,367 offenses"},
                                          {"month": "November 2024", "rate": "373.2", "count": "11,197 offenses"}])
        self.assertEqual(page["chart"]["caption"], "Offenses a day, by month. The dashed lines mark the usual range, 404.2 to 456.8 a day. The last two bars are October and November.")
        self.assertEqual(page["chart"]["alt"], "Offenses reported a day citywide, each month from October 2023 to November 2024. The first twelve months ranged from "
                                               "404.2 to 456.8 a day. October 2024 was 398.9 and November 2024 was 373.2.")
        self.assertEqual(page["table"]["label"], "The 12 months before, October 2023 to September 2024, in offenses a day")
        self.assertFalse(page["table"]["wide"])      # "448.2" has five characters and one decimal: four months to a row

    def test_why_it_was_flagged(self):
        self.assertEqual(PAGE["2024-11"]["why"], [
            "October and November were each lower than every one of the 12 months before them, and each was well below those months' average of 433.6 a day. "
            "A flag needs all of that, two months running.",
            "They are also the city's two lowest months since its records begin, in January 2023."])

    def test_the_other_side_has_its_words(self):
        high = dataclasses.replace(rules.judge(OFFENSES.city, "2024-11", OFFENSES.first), status="high")
        self.assertEqual(WORDS.line("receipt.city.why.highest", first="January 2023").text, "They are also the city's two highest months since its records begin, in January 2023.")
        self.assertEqual(sentences.receipt_city(WORDS, high, OFFENSES.city, OFFENSES.first, [("Theft", high)], PULLED)["headline"].text, PAGE["2024-11"]["headline"])


class WhatDroveIt(unittest.TestCase):
    def test_the_citys_offenses_by_type_judged_by_the_same_rule(self):
        types = PAGE["2024-11"]["types"]
        self.assertEqual(types["label"], "November, by type of offense")
        self.assertEqual([(row["name"], row["usual"], row["count"]) for row in types["rows"][:4]], [
            ("Theft", "usual 4,089 to 4,746", "3,796"), ("Vandalism", "usual 1,422 to 2,337", "1,390"), ("Vehicle theft", "usual 922 to 1,832", "901"),
            ("Assault", "usual 2,211 to 2,613", "2,299")])
        self.assertEqual(len(types["rows"]), 13)       # of the city's 24 types, the 13 that can be judged
        self.assertEqual(len(BY_TYPE), 24)
        self.assertEqual(types["said"], "No one type accounts for most of the drop. Theft, vandalism, vehicle theft, and forgery and counterfeiting were below their usual range in November. "
                                        "Theft and vehicle theft were below their usual range in October as well.")
        self.assertEqual(types["listed"], "Types that average 30 or more a month here are listed. A smaller type is listed only when its change is more than luck could explain.")
        self.assertIsNone(types["officers"])

    def test_it_never_names_a_zip(self):
        # No rankings: the receipt for the city says which types moved, never which zips.
        for page in PAGE.values():
            for text in (build.render_receipt(page), page["text"]):
                self.assertNotRegex(text, r"\b78\d{3}\b")
                self.assertNotIn("this zip", text.lower())
                self.assertNotIn("zip:", text.lower())
                self.assertNotIn("in zip ", text.lower())
                self.assertNotIn("  had ", text)

    def test_a_city_with_no_type_to_judge_or_too_few_offenses_has_no_words(self):
        v = rules.judge(OFFENSES.city, "2024-11", OFFENSES.first)
        few = dataclasses.replace(v, status=rules.FEW)
        with self.assertRaises(ValueError):
            sentences.receipt_city(WORDS, v, OFFENSES.city, OFFENSES.first, [("Theft", few)], PULLED)


class WhatWasCountedAndTheSource(unittest.TestCase):
    def test_what_was_counted(self):
        self.assertEqual(PAGE["2024-11"]["counted"], [
            "Offenses reported to San Antonio police, wherever in the city they were located, dated October 1 to November 30, 2024. "
            "Every offense type the city publishes. Records that list no zip are counted too.",
            "Months are compared per day, because some are longer than others."])

    def test_it_does_not_count_reports(self):
        # The tables count police reports zip by zip. A report that lists offenses in two zips is in both, so they do not
        # add up to the city's: 10,320 added up for November 2024, where the city's service gives 10,309.
        for page in PAGE.values():
            self.assertNotIn("reports, since one report", page["text"])
            self.assertNotIn("came from", page["text"])

    def test_the_button_opens_the_two_months_of_the_whole_city(self):
        source = PAGE["2024-11"]["source"]
        self.assertEqual(source["open"], "Open these 23,564 records at the city")       # 12,367 in October and 11,197 in November
        self.assertEqual(urllib.parse.unquote(source["records"]),
                         "https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql=SELECT * FROM \"f36bb931-8fb4-481c-83d9-a3589108bb20\" "
                         "WHERE \"Report_Date\">='2024-10-01' AND \"Report_Date\"<'2024-12-01'")
        self.assertNotIn("Zip_Code", source["records"])
        self.assertEqual(source["dataset"], build.DATASET)
        self.assertEqual(source["credit"], "SAPD Offenses, Open Data SA, City of San Antonio. License CC BY. "
                                           "Records through November 30, 2024, as pulled from the city's files on November 24, 2026.")

    def test_keep_in_mind_and_look_further(self):
        page = PAGE["2024-11"]
        self.assertEqual(page["mind"], ["Fewer reports can mean less crime or less reporting. These figures cannot tell which.",
                                        "If the city later changes these records, this receipt changes with them, and the corrections log says so."])
        # No one patrol area is the whole city's: the block names the lookup and no substation.
        self.assertEqual(page["look"]["who"], "The city's address lookup names the police substation, the council member and the neighborhood association for an address.")
        self.assertEqual(page["look"]["saffe"], [])

    def test_a_problem_is_reported_for_the_whole_city(self):
        letter = urllib.parse.unquote(PAGE["2024-11"]["report"])
        self.assertEqual(letter, "mailto:contact@sazips.com?subject=A problem with a receipt: the whole city, November 2024&body=For: the whole city\n"
                                 "Month: November 2024\n"
                                 "The receipt says: Citywide there were 11,197 offenses reported in November. The usual range is 12,126 to 13,703.\n"
                                 "Page: https://sazips.com/2024-11/offenses\n\nWhat looks wrong: ")
        # A zip's letter is as it was.
        self.assertEqual([line.text for line in sentences.report_mail(WORDS, "78216", "2026-10", "x", "y")][:2], ["A problem with a receipt: 78216, October 2026", "Zip: 78216"])


class WhatAButtonMayOpen(unittest.TestCase):
    """The city's service gives one question at most 32,000 records, and cuts a longer answer off without saying so on the page."""

    def test_no_button_promises_more_than_the_city_gives(self):
        self.assertEqual(build.ROWS_MAX, 32000)
        self.assertEqual(build.openable(32000), 32000)
        with self.assertRaisesRegex(ValueError, "32,001 records"):
            build.openable(32001)

    def test_a_receipt_whose_two_months_pass_it_is_not_built(self):
        # Two months of the whole city come nearest: 23,564 here, and never over 28,447 since the records begin.
        busiest = max(a + b for a, b in zip(list(OFFENSES.city.values()), list(OFFENSES.city.values())[1:]))
        self.assertLess(busiest, build.ROWS_MAX)
        v = rules.judge(OFFENSES.city, "2024-11", OFFENSES.first)
        swollen = dataclasses.replace(v, last=dataclasses.replace(v.last, count=21_000))
        said = sentences.receipt_city(WORDS, v, OFFENSES.city, OFFENSES.first, [(name, rules.judge(s, "2024-11", OFFENSES.first)) for name, s in BY_TYPE.items()], PULLED)
        with self.assertRaisesRegex(ValueError, "gives at most 32,000"):
            build.receipt_page(WORDS, None, swollen, OFFENSES.city, said, {}, "2024-11", build.LOGO, "../../", "2024-11/offenses", title="t", close="c",
                               count="receipt.count", records="r", dataset=build.DATASET, text="x", pulled=PULLED)


class TheCopyAsText(unittest.TestCase):
    def test_its_own_first_line_rule_and_word_on_rankings(self):
        text = PAGE["2024-11"]["text"].splitlines()
        self.assertEqual(text[0], "SA Zips receipt · the whole city · November 2024")
        self.assertEqual(text[2], "Finding: Unusually low. Citywide there were 11,197 offenses reported in November. The usual range is 12,126 to 13,703. "
                                  "October was below its range too, with 12,367 against a usual 12,530 to 14,159.")
        self.assertTrue(text[4].startswith("The 12 months before, in offenses a day: Oct 2023 448.2, Nov 2023 420.1, "))
        self.assertTrue(text[5].startswith("By type in November: Theft 3,796 (usual 4,089 to 4,746); Vandalism 1,390 (usual 1,422 to 2,337); "))
        rule = next(line for line in text if line.startswith("The rule:"))
        self.assertTrue(rule.startswith("The rule: the city's total is unusually high or unusually low when this month and last month are both outside its usual range"))
        self.assertIn("A type of offense that averages under 30 a month must also clear a chance check", rule)
        self.assertEqual(rule.replace("the city's total is", "a zip is").replace("A type of offense that averages", "A zip, or a type within it, that averages"), WORDS.raw("receipt.text.rule"))
        self.assertTrue(next(line for line in text if line.startswith("Keep in mind:")).endswith("This is not a ranking. The city is compared only with its own past."))
        self.assertEqual(text[-1], "This receipt: https://sazips.com/2024-11/offenses")

    def test_a_zips_receipt_reads_as_it_did(self):
        text = test_site.receipt("78216")["text"]
        self.assertTrue(text.startswith("SA Zips receipt · zip 78216 · October 2026\n"))
        self.assertIn("This is not a ranking. Each zip is compared only with its own past.", text)
        self.assertIn("The rule: a zip is unusually high or unusually low", text)


class TheFrontPageLinksIt(unittest.TestCase):
    def test_the_sentence_about_the_city_opens_the_receipt(self):
        front = build.front_context(OFFENSES, AREAS, "2024-11", PULLED, WORDS)
        self.assertEqual(front["city_how"], {"href": "../2024-11/offenses", "label": "How we know"})
        page = build.render_front(front)
        self.assertIn('<p class="body">Citywide there were 11,197 offenses reported, unusually low against a usual 12,126 to 13,703. '
                      'All three flagged zips were low along with the city.</p>\n<a class="text-link start" href="../2024-11/offenses">How we know</a>\n</section>', page)

    def test_from_the_sites_first_page_the_link_starts_at_the_top(self):
        front = build.front_context(OFFENSES, AREAS, "2024-11", PULLED, WORDS, root="", map_src="2024-11/map.svg")
        self.assertEqual(front["city_how"]["href"], "2024-11/offenses")

    def test_a_city_that_is_not_flagged_has_no_link(self):
        # Inside its range in October 2026, and one month below it in November 2025: neither is a flag.
        for month in ("2026-10", "2025-11"):
            front = build.front_context(OFFENSES, AREAS, month, PULLED, WORDS)
            self.assertIsNone(front["city_how"])
            self.assertNotIn(f'href="../{month}/offenses"', build.render_front(front))
        self.assertEqual(rules.judge(OFFENSES.city, "2025-11", OFFENSES.first).status, "below")


class WhatIsWritten(unittest.TestCase):
    def test_a_month_with_the_city_flagged_writes_its_receipt_and_its_copy_as_text(self):
        with tempfile.TemporaryDirectory() as folder:
            written = build.build_front(test_site.OFFENSES_PATH, test_site.AREAS_PATH, "2024-11", PULLED, folder, types_path=test_site.TYPES_PATH,
                                        reports_path=test_site.REPORTS_PATH, city_types_path=CITY_TYPES_PATH)
            names = sorted(str(path.relative_to(folder)) for path in written)
            self.assertIn("2024-11/offenses/index.html", names)
            self.assertIn("2024-11/offenses.txt", names)
            self.assertEqual((Path(folder) / "2024-11/offenses.txt").read_text(encoding="utf-8"), PAGE["2024-11"]["text"])
            self.assertEqual((Path(folder) / "2024-11/offenses/index.html").read_text(encoding="utf-8"), build.render_receipt(PAGE["2024-11"]))
            # The front page's link, written from where the front page sits, lands on it.
            self.assertIn('href="../2024-11/offenses">How we know</a>', (Path(folder) / "2024-11/index.html").read_text(encoding="utf-8"))

    def test_a_month_with_the_city_inside_its_range_writes_none(self):
        with tempfile.TemporaryDirectory() as folder:
            written = build.build_front(test_site.OFFENSES_PATH, test_site.AREAS_PATH, "2026-10", PULLED, folder, types_path=test_site.TYPES_PATH,
                                        reports_path=test_site.REPORTS_PATH, city_types_path=CITY_TYPES_PATH)
            names = [str(path.relative_to(folder)) for path in written]
            self.assertNotIn("2026-10/offenses/index.html", names)
            self.assertNotIn("2026-10/offenses.txt", names)
            self.assertIn("78216/2026-10/offenses/index.html", names)        # the month's flagged zips still have theirs

    def test_the_command_line_hands_the_citys_types_on(self):
        # The pinned table by type holds three zips. Added up, it would not be the city's.
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(build.main([str(test_site.OFFENSES_PATH), str(test_site.AREAS_PATH), "2024-11", "--pulled", PULLED, "--out", folder,
                                         "--types", str(test_site.TYPES_PATH), "--reports", str(test_site.REPORTS_PATH), "--city-types", str(CITY_TYPES_PATH)]), 0)
            self.assertEqual((Path(folder) / "2024-11/offenses.txt").read_text(encoding="utf-8"), PAGE["2024-11"]["text"])

    def test_with_every_zip_in_the_table_the_types_are_added_up(self):
        # The job's table by type holds every zip, with the records that list none: added up, it is the city's.
        whole = {("78216", name): series for name, series in BY_TYPE.items()}
        self.assertEqual(counts_module.city_types(whole), BY_TYPE)


if __name__ == "__main__":
    unittest.main()
