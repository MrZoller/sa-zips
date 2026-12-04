"""The receipt for a zip's calls, which every flag on them gets: the owner's choice of December 2, 2026.

The pinned briefs flag no calls in October 2026, so these read the pinned counts in two months that do: 78213 in
August 2026, unusually low, with the kinds police start listed apart and a list long enough to fold, and 78239 in
May 2026, unusually high, where every kind listed is a small one and police start none of them. The verdict and the
kinds are the pinned figures'; the rest of each brief is October's, which the receipt does not read.
"""

import dataclasses
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

from sazips import kinds, months, rules, sentences
from sazips.site import build
from tests import test_brief, test_site

TABLES, AREAS, WORDS, PULLED = test_brief.TABLES, test_brief.AREAS, test_brief.WORDS, test_brief.PULLED


def flagged(zip_code: str, month: str):
    """The pinned brief for the zip, with its calls and its kinds of call as the pinned counts give them for `month`."""
    year = months.span(months.shift(test_brief.MONTH, -11), test_brief.MONTH)     # the one window of starts the fixtures pin
    return dataclasses.replace(
        test_brief.BRIEFS[zip_code], month=month, calls=rules.judge(TABLES.calls.by_zip[zip_code], month, TABLES.calls.first),
        kinds=kinds.judge(TABLES.kinds, zip_code, month, "2023-01", TABLES.starts.by_officers(year)))


LOW, HIGH = flagged("78213", "2026-08"), flagged("78239", "2026-05")
PAGE = {b.zip_code: build.calls_receipt_context(b, TABLES, AREAS, PULLED, WORDS) for b in (LOW, HIGH)}


def series(values: list, last: str = "2026-10") -> dict:
    """Monthly counts that end in `last`, for a verdict made by hand."""
    return dict(zip(months.span(months.shift(last, -(len(values) - 1)), last), values))


def judged(values: list) -> rules.Verdict:
    return rules.judge(series(values), "2026-10", "2025-09")


class TheClaim(unittest.TestCase):
    def test_what_it_says_and_where_it_is(self):
        page = PAGE["78213"]
        self.assertEqual(page["side"], "low")
        self.assertEqual(page["title"], "78213, August 2026: police calls, how we know | SA Zips")
        self.assertEqual(page["headline"], "78213 had 1,993 police calls in August. Its usual range is 2,078 to 2,453.")
        self.assertEqual(page["last"], "July was below its range too, with 2,033 against a usual 2,078 to 2,453.")
        self.assertEqual(page["address"], "https://sazips.com/78213/2026-08/calls")
        self.assertEqual(build.calls_receipt_address("78213", "2026-08"), "78213/2026-08/calls")
        self.assertEqual(page["text_href"], "../calls.txt")
        self.assertEqual(page["other_language"]["href"], "../../../es/78213/2026-08/calls")

    def test_it_closes_to_the_brief_its_link_is_on(self):
        # The receipt for reported crime closes to the front page, where its row is. A zip's calls are only on its brief.
        self.assertEqual(PAGE["78213"]["close"], "../../../78213/2026-08")

    def test_unusually_high(self):
        page = PAGE["78239"]
        self.assertEqual(page["side"], "high")
        self.assertEqual(page["headline"], "78239 had 336 police calls in May. Its usual range is 244 to 314.")
        self.assertEqual(page["last"], "April was above its range too, with 319 against a usual 236 to 303.")

    def test_only_a_flag_has_one(self):
        # 78213's calls in October are inside their usual range, and 78239's are too.
        for zip_code, b in test_brief.BRIEFS.items():
            self.assertFalse(b.calls.flagged)
            with self.assertRaises(ValueError):
                build.calls_receipt_context(b, TABLES, AREAS, PULLED, WORDS)


class TheNumbers(unittest.TestCase):
    def test_the_two_months_are_said_in_calls(self):
        self.assertEqual(PAGE["78213"]["months"], [{"month": "July 2026", "rate": "65.6", "count": "2,033 calls"},
                                                   {"month": "August 2026", "rate": "64.3", "count": "1,993 calls"}])

    def test_the_chart_and_its_table(self):
        chart = PAGE["78213"]["chart"]
        self.assertEqual(chart["caption"], "Calls a day, by month. The dashed lines mark the usual range, 67.0 to 79.1 a day. The last two bars are July and August.")
        self.assertEqual(chart["alt"], "Police calls a day in 78213, each month from July 2025 to August 2026. The first twelve months ranged from "
                                       "67.0 to 79.1 a day. July 2026 was 65.6 and August 2026 was 64.3.")
        self.assertEqual((chart["first"], chart["last"], len(chart["bars"])), ("Jul 2025", "Aug 2026", 14))
        self.assertEqual([bar["now"] for bar in chart["bars"]], [False] * 12 + [True, True])
        table = PAGE["78213"]["table"]
        self.assertEqual(table["label"], "The 12 months before, July 2025 to June 2026, in calls a day")
        self.assertEqual(table["cells"][:2], [{"month": "Jul", "rate": "74.0"}, {"month": "Aug", "rate": "70.7"}])

    def test_why_it_was_flagged(self):
        self.assertEqual(PAGE["78213"]["why"], [
            "July and August were each lower than every one of the 12 months before them, and each was well below those months' average of 72.8 a day. "
            "A flag needs all of that, two months running.",
            "They are also this zip's two lowest months since the city's records begin, in January 2023."])
        self.assertEqual(PAGE["78239"]["why"], [
            "April and May were each higher than every one of the 12 months before them, and each was well above those months' average of 8.8 a day. "
            "A flag needs all of that, two months running."])

    def test_a_zip_under_30_calls_a_month_says_it_cleared_the_chance_check(self):
        usual = [20, 22, 18, 21, 19, 20, 23, 18, 20, 21, 19, 22]
        for values, word in ((usual + [3, 2], "lower"), (usual + [48, 50], "higher")):
            small = judged(values)
            self.assertTrue(small.flagged and small.small)
            said = sentences.receipt_calls(WORDS, "78213", small, series(values), "2025-09", kinds.Kinds([], [], [], []), PULLED)
            self.assertEqual(said["small"].text, "This zip averages under 30 calls a month, where luck alone moves the count a long way. "
                                                 f"So each month also had to be {word} than luck could explain: fewer than 1 time in 1,000.")
        self.assertFalse(LOW.calls.small)
        self.assertEqual(len(PAGE["78213"]["why"]), 2)       # and a zip of 2,000 calls a month says nothing of it


class WhatDroveIt(unittest.TestCase):
    def test_the_kinds_people_start_come_first_and_fold_after_eight(self):
        types = PAGE["78213"]["types"]
        self.assertEqual(types["label"], "August, by kind of call")
        self.assertEqual([(row["name"], row["usual"], row["count"]) for row in types["rows"][:5]], [
            ("Shots fired or heard", "usual 49 to 105", "35"), ("Loud music", "usual 51 to 106", "62"), ("Disturbance", "usual 187 to 253", "205"),
            ("Suspicious person", "usual 55 to 75", "50"), ("Shoplifting", "usual 9 to 29", "5")])
        # Room justifies a fold, never a cut: all 16 are in the page, and the button opens the eight below the fold.
        self.assertEqual(len(types["rows"]), 16)
        self.assertEqual([row["more"] for row in types["rows"]], [False] * 8 + [True] * 8)
        self.assertEqual(types["show"], "Show all 16 kinds")
        self.assertEqual(types["listed"], "Kinds that average 30 or more a month here are listed. A smaller kind is listed only when its change is more than luck could explain.")

    def test_the_list_is_the_briefs_own_judging_of_each_kind(self):
        names = lambda part: sorted(WORDS.call(kind.name)["label"] for kind in part)
        self.assertEqual(sorted(row["name"] for row in PAGE["78213"]["types"]["rows"]), names(LOW.kinds.judged))
        self.assertEqual(sorted(row["name"] for row in PAGE["78213"]["types"]["officers"]["rows"]), names(LOW.kinds.officers))

    def test_the_kinds_police_start_are_listed_apart(self):
        self.assertEqual(PAGE["78213"]["types"]["officers"], {
            "heading": "Started by officers",
            "rows": [{"name": "Crime plan, high visibility", "usual": "usual 0 to 159", "count": "0"}, {"name": "On-site activity", "usual": "usual 99 to 190", "count": "102"},
                     {"name": "Traffic related", "usual": "usual 132 to 228", "count": "135"}, {"name": "Patrol-by", "usual": "usual 32 to 58", "count": "46"}],
            "note": "Police mostly start these themselves: a traffic stop or a patrol past an address is logged as a call. They are judged the same way and listed apart."})
        self.assertIsNone(PAGE["78239"]["types"]["officers"])     # none of the kinds police start can be judged in 78239

    def test_which_kinds_were_outside_is_the_briefs_own_sentence(self):
        said = "Three kinds of call were outside their usual range: 35 shots fired or heard calls, below the usual 49 to 105; " \
               "5 shoplifting calls, below the usual 9 to 29; and 50 suspicious person calls, below the usual 55 to 75."
        self.assertEqual(PAGE["78213"]["types"]["outside"], said)
        self.assertEqual(sentences.kinds(WORDS, [(kind.name, kind.verdict) for kind in LOW.kinds.judged]).text, said)

    def test_a_short_list_has_no_fold(self):
        types = PAGE["78239"]["types"]
        self.assertEqual([(row["name"], row["usual"], row["count"], row["more"]) for row in types["rows"]], [
            ("Welfare check", "usual 8 to 21", "33", False), ("Family disturbance", "usual 3 to 16", "24", False), ("Assault in progress", "usual 2 to 10", "16", False)])
        self.assertIsNone(types["show"])

    def test_no_one_kind_holds_most_of_either(self):
        self.assertEqual(PAGE["78213"]["types"]["said"], "No one kind of call accounts for most of the drop.")
        self.assertEqual(PAGE["78239"]["types"]["said"], "No one kind of call accounts for most of the rise.")


class MostOfTheChange(unittest.TestCase):
    """A zip of about 3,000 calls a month that fell to 2,400 for two months, and a rise the same size, with the kinds made by hand."""

    USUAL = [3000, 3100, 2950, 3050, 3000, 3100, 2900, 3050, 3000, 3100, 2950, 3050]
    ZIP = {"low": judged(USUAL + [2400, 2400]), "high": judged(USUAL + [3700, 3700])}
    STOPS = {"low": judged([1000] * 12 + [600, 600]), "high": judged([1000] * 12 + [1500, 1500])}       # more than half of the 600 or so
    STEADY = judged([500, 510, 490, 505, 500, 495, 510, 500, 490, 505, 500, 495, 500, 500])
    SOME = {"low": judged([400, 410, 390, 405, 400, 395, 410, 400, 390, 405, 400, 395, 300, 300]),     # 100 of it: not most
            "high": judged([400, 410, 390, 405, 400, 395, 410, 400, 390, 405, 400, 395, 500, 500])}

    def said(self, side: str, **parts) -> str:
        listed = kinds.Kinds(**{"outside": [], "inside": [], "officers": [], "few": [], **parts})
        return " ".join(line.text for line in sentences.receipt_calls(WORDS, "78213", self.ZIP[side], series(self.USUAL), "2025-09", listed, PULLED)["drove"])

    def test_the_stand_ins_are_what_they_are_meant_to_be(self):
        self.assertEqual([self.ZIP[side].status for side in ("low", "high")], ["low", "high"])
        for side in ("low", "high"):
            whole = sentences.gap(self.ZIP[side], side)
            self.assertGreater(2 * sentences.gap(self.STOPS[side], side), whole)
            self.assertLess(2 * sentences.gap(self.SOME[side], side), whole)
            self.assertGreater(sentences.gap(self.SOME[side], side), 0)

    def test_a_kind_people_start(self):
        for side, word in (("low", "drop"), ("high", "rise")):
            self.assertEqual(self.said(side, inside=[kinds.Kind("Disturbance", self.STEADY)], outside=[kinds.Kind("Burglary Alarm", self.STOPS[side])]),
                             f"Most of the {word} is in one kind of call: burglar alarm.")

    def test_a_kind_police_start_is_said_to_be_one(self):
        for side, word in (("low", "drop"), ("high", "rise")):
            self.assertEqual(self.said(side, inside=[kinds.Kind("Disturbance", self.STEADY)], officers=[kinds.Kind("Traffic Related", self.STOPS[side])]),
                             f"Most of the {word} is in one kind of call: traffic related. Police mostly start that kind themselves.")

    def test_no_kind_holds_most(self):
        for side, word in (("low", "drop"), ("high", "rise")):
            self.assertEqual(self.said(side, inside=[kinds.Kind("Disturbance", self.STEADY)], outside=[kinds.Kind("Burglary Alarm", self.SOME[side])]),
                             f"No one kind of call accounts for most of the {word}.")

    def test_when_a_kind_too_few_to_judge_holds_most_neither_is_said(self):
        # 78252 in April 2025: 444 calls, 113 over its average, and 61 of them a kind too few to judge there. The receipt
        # cannot name a kind the rule cannot judge, and "no one kind accounts for most of the rise" would be false.
        for side in ("low", "high"):
            listed = dict(inside=[kinds.Kind("Disturbance", self.STEADY)], outside=[kinds.Kind("Burglary Alarm", self.SOME[side])])
            self.assertEqual(self.said(side, **listed, few=[kinds.Kind("Traffic Related", self.STOPS[side])]), "")
            self.assertIs(sentences.most_of(self.ZIP[side], [self.STEADY, self.SOME[side]], [self.STOPS[side]]), sentences.NOT_SAID)
            self.assertIsNone(sentences.most_of(self.ZIP[side], [self.STEADY, self.SOME[side]], []))
            self.assertIs(sentences.most_of(self.ZIP[side], [self.STEADY, self.STOPS[side]], [self.SOME[side]]), self.STOPS[side])

    def test_nothing_said_leaves_no_gap_in_the_copy_as_text(self):
        listed = kinds.Kinds(outside=[kinds.Kind("Burglary Alarm", self.SOME["high"])], inside=[kinds.Kind("Disturbance", self.STEADY)], officers=[],
                             few=[kinds.Kind("Traffic Related", self.STOPS["high"])])
        said = sentences.receipt_calls(WORDS, "78213", self.ZIP["high"], series(self.USUAL), "2025-09", listed, PULLED)
        text = sentences.receipt_text(WORDS, "78213", self.ZIP["high"], said, "https://sazips.com/78213/2026-10/calls", calls=True).splitlines()
        at = next(place for place, line in enumerate(text) if line.startswith("By kind in October:"))
        self.assertEqual(text[at + 1], "")
        self.assertTrue(text[at + 2].startswith("Calls to San Antonio police, located in zip 78213"))

    def test_the_briefs_sentence_counts_the_kinds_people_start_and_no_others(self):
        # A kind police start that is outside its range is in their list, with its count and usual range. The sentence
        # is the brief's, and on the brief it does not count that kind either.
        people = [kinds.Kind("Burglary Alarm", self.SOME["low"])]
        listed = kinds.Kinds(outside=people, inside=[kinds.Kind("Disturbance", self.STEADY)], officers=[kinds.Kind("Traffic Related", self.STOPS["low"])], few=[])
        self.assertIn(self.STOPS["low"].status, sentences.OUTSIDE)
        said = sentences.receipt_calls(WORDS, "78213", self.ZIP["low"], series(self.USUAL), "2025-09", listed, PULLED)
        self.assertTrue(said["outside"].text.startswith("One kind of call was outside its usual range: 300 burglar alarm calls, unusually low, a second month below the usual "))
        self.assertNotIn("traffic related", said["outside"].text)
        self.assertEqual(said["outside"].text, sentences.kinds(WORDS, [(kind.name, kind.verdict) for kind in listed.judged]).text)
        self.assertEqual([row["name"] for row in said["officers"]], ["Traffic related"])

    def test_the_receipt_for_reported_crime_goes_by_the_same(self):
        # Its sentence was worked out over the types it lists alone. No receipt in the site's 33 months changes.
        for side, word in (("low", "drop"), ("high", "rise")):
            few = dataclasses.replace(self.STOPS[side], status=rules.FEW)
            listed = [("Assault Offenses", self.STEADY), ("Larceny/Theft Offenses", self.SOME[side])]
            self.assertEqual(sentences.drove(WORDS, self.ZIP[side], listed)[0].text, f"No one type accounts for most of the {word}.")
            self.assertNotIn("most of the", " ".join(line.text for line in sentences.drove(WORDS, self.ZIP[side], listed + [("Robbery", few)])))

    def test_with_no_kind_to_list_it_says_so(self):
        said = sentences.receipt_calls(WORDS, "78213", self.ZIP["low"], series(self.USUAL), "2025-09", kinds.Kinds([], [], [], [kinds.Kind("Fight", self.STEADY)]), PULLED)
        self.assertEqual([line.text for line in said["drove"]],
                         ["No kind of call averages 30 a month in this zip, and none changed by more than luck could explain, so none is broken out."])
        self.assertEqual((said["types"], said["officers"], said["outside"], said["listed"]), ([], [], None, None))

    def test_with_only_kinds_police_start_the_briefs_sentence_is_left_out(self):
        # 78264 in February 2025. The brief's sentence counts the kinds people start, and here it would say none can be judged,
        # right over a list of two that are.
        said = sentences.receipt_calls(WORDS, "78213", self.ZIP["high"], series(self.USUAL), "2025-09",
                                       kinds.Kinds([], [], [kinds.Kind("Patrol By", self.STOPS["high"])], []), PULLED)
        self.assertIsNone(said["outside"])
        self.assertEqual([row["name"] for row in said["officers"]], ["Patrol-by"])
        self.assertEqual(" ".join(line.text for line in said["drove"]), "Most of the rise is in one kind of call: patrol-by. Police mostly start that kind themselves.")


class WhatWasCountedAndTheSource(unittest.TestCase):
    def test_what_was_counted(self):
        self.assertEqual(PAGE["78213"]["counted"], [
            "Calls to San Antonio police, located in zip 78213, dated July 1 to August 31, 2026. Every kind of call the city publishes.",
            "Months are compared per day, because some are longer than others. Calls that police start themselves are counted too: "
            "a traffic stop or a patrol past an address is logged as a call."])

    def test_the_source_is_the_calls_file(self):
        source = PAGE["78213"]["source"]
        self.assertEqual(source["credit"], "SAPD Calls for Service, Open Data SA, City of San Antonio. License CC BY. "
                                           "Records through August 31, 2026, as pulled from the city's files on November 24, 2026.")
        self.assertEqual(source["dataset"], build.CALLS_DATASET)
        self.assertNotEqual(build.CALLS_DATASET, build.DATASET)

    def test_the_button_opens_the_two_months_of_calls_it_counts(self):
        source = PAGE["78213"]["source"]
        self.assertEqual(source["open"], "Open these 4,026 records at the city")       # 2,033 in July and 1,993 in August
        self.assertEqual(LOW.calls.last.count + LOW.calls.this.count, 4026)
        self.assertEqual(urllib.parse.unquote(source["records"]),
                         "https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql=SELECT * FROM \"9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5\" "
                         "WHERE \"Postal_Code\"='78213' AND \"Response_Date\">='2026-07-01' AND \"Response_Date\"<'2026-09-01'")
        self.assertNotIn(" ", source["records"])

    def test_keep_in_mind_says_what_the_count_cannot_tell(self):
        self.assertEqual(PAGE["78213"]["mind"], [
            "Fewer calls can mean less happening, fewer people calling, or fewer stops and patrols by police. These figures cannot tell which.",
            "If the city later changes these records, this receipt changes with them, and the corrections log says so."])
        self.assertEqual(PAGE["78239"]["mind"][0], "More calls can mean more happening, more people calling, or more stops and patrols by police. These figures cannot tell which.")

    def test_a_problem_is_reported_with_the_claim(self):
        letter = urllib.parse.unquote(PAGE["78213"]["report"])
        self.assertTrue(letter.startswith("mailto:contact@sazips.com?subject=A problem with a receipt: 78213, August 2026"))
        self.assertIn("The receipt says: 78213 had 1,993 police calls in August. Its usual range is 2,078 to 2,453.", letter)
        self.assertIn("Page: https://sazips.com/78213/2026-08/calls", letter)


class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = {zip_code: build.render_receipt(page) for zip_code, page in PAGE.items()}

    def test_calls_are_not_crimes(self):
        # The receipt for reported crime is written for offenses throughout. Not one of its words for them reaches this page.
        for zip_code, page in PAGE.items():
            for text in (self.html[zip_code], page["text"]):
                self.assertNotIn("offense", text.lower())
                self.assertNotIn("reported crime", text.lower())
                self.assertNotIn("type of", text.lower())
                self.assertNotIn("police reports", text.lower())

    def test_every_kind_is_in_the_page_and_eight_show(self):
        html = self.html["78213"]
        self.assertEqual(html.count('<div class="type-row">'), 8 + 4)        # eight that people start, and the four that police start
        self.assertEqual(html.count('<div class="type-row more">'), 8)
        self.assertIn('<div class="rows fold" id="drove">', html)
        self.assertIn('<button type="button" class="text-button" data-do="show" aria-expanded="false" aria-controls="drove">Show all 16 kinds</button>', html)
        # Without the script nothing opens the fold, so the page shows every row and no button.
        self.assertIn("<noscript><style>.fold .more { display: flex !important; } .show-all { display: none; }</style></noscript>", html)
        self.assertNotIn("show-all\"", self.html["78239"])
        self.assertNotIn(" fold", self.html["78239"])

    def test_the_sentence_about_kinds_outside_sits_under_the_list_it_counts(self):
        # It counts the kinds people start. Under the kinds police start it would read as counting those too.
        html = self.html["78213"]
        order = [html.index(part) for part in ('id="drove"', "Three kinds of call were outside their usual range", ">Started by officers<", "Patrol-by",
                                               "They are judged the same way and listed apart.", "No one kind of call accounts for most of the drop.",
                                               "Kinds that average 30 or more a month here are listed.", "Calls to San Antonio police")]
        self.assertEqual(order, sorted(order))

    def test_the_strip_and_the_colors(self):
        html = self.html["78213"]
        self.assertIn("<title>78213, August 2026: police calls, how we know | SA Zips</title>", html)
        self.assertIn('href="../../../78213/2026-08"', html)
        self.assertIn('<link rel="alternate" type="text/plain" href="../calls.txt">', html)
        self.assertIn("Unusually low", html)
        self.assertIn("Unusually high", self.html["78239"])

    def test_a_receipt_with_nothing_to_say_about_most_has_no_empty_paragraph(self):
        page = copy_of(PAGE["78213"])
        page["types"]["said"] = ""
        self.assertNotIn('<p class="body"></p>', build.render_receipt(page))

    def test_a_list_of_only_the_kinds_police_start_keeps_its_label(self):
        # 78264 in February 2025: two kinds police start can be judged, and none that people start.
        page = copy_of(PAGE["78213"])
        page["types"].update(rows=[], show=None, outside=None)
        html = build.render_receipt(page)
        self.assertNotIn('id="drove"', html)
        self.assertLess(html.index('<div class="label">August, by kind of call</div>'), html.index('<div class="label">Started by officers</div>'))

    def test_the_receipt_for_reported_crime_is_as_it_was(self):
        # One template draws both. A receipt for reported crime has no fold, no part for officers and no sentence from the brief.
        html = build.render_receipt(test_site.receipt("78216"))
        self.assertIn("78216 had 411 offenses reported in October.", html)
        self.assertNotIn("Started by officers", html)
        self.assertNotIn("show-all\"", html)
        self.assertNotIn(" fold\"", html)
        self.assertNotIn(" more\"", html)
        self.assertEqual(html.count('<div class="type-row">'), len(test_site.receipt("78216")["types"]["rows"]))


def copy_of(page: dict) -> dict:
    return {**page, "types": dict(page["types"])}


class TheCopyAsText(unittest.TestCase):
    def test_78213_whole(self):
        text = PAGE["78213"]["text"].splitlines()
        self.assertEqual(text[0], "SA Zips receipt · police calls · zip 78213 · August 2026")
        self.assertEqual(text[2], "Finding: Unusually low. 78213 had 1,993 police calls in August. Its usual range is 2,078 to 2,453. "
                                  "July was below its range too, with 2,033 against a usual 2,078 to 2,453.")
        self.assertTrue(text[4].startswith("The 12 months before, in calls a day: Jul 2025 74.0, Aug 2025 70.7, "))
        # The kinds people start, whole, then the sentence that counts them; the kinds police start, with why they are apart.
        self.assertTrue(text[5].startswith("By kind in August: Shots fired or heard 35 (usual 49 to 105); Loud music 62 (usual 51 to 106); "))
        self.assertTrue(text[5].endswith("911 hang-up 245 (usual 179 to 261). Three kinds of call were outside their usual range: 35 shots fired or heard calls, "
                                         "below the usual 49 to 105; 5 shoplifting calls, below the usual 9 to 29; and 50 suspicious person calls, below the usual 55 to 75."))
        self.assertEqual(text[5].count(";"), 15 + 2)
        self.assertEqual(text[6], "Started by officers: Crime plan, high visibility 0 (usual 0 to 159); On-site activity 102 (usual 99 to 190); "
                                  "Traffic related 135 (usual 132 to 228); Patrol-by 46 (usual 32 to 58). Police mostly start these themselves: "
                                  "a traffic stop or a patrol past an address is logged as a call. They are judged the same way and listed apart.")
        self.assertEqual(text[7], "No one kind of call accounts for most of the drop.")
        self.assertEqual(text[-1], "This receipt: https://sazips.com/78213/2026-08/calls")

    def test_the_rule_is_worded_for_kinds_of_call(self):
        rule = next(line for line in PAGE["78213"]["text"].splitlines() if line.startswith("The rule:"))
        self.assertIn("A zip, or a kind of call within it, that averages under 30 a month must also clear a chance check", rule)
        # And it is the receipt's own rule, but for those words.
        self.assertEqual(rule.replace("a kind of call within it", "a type within it"), WORDS.raw("receipt.text.rule"))

    def test_78239_has_no_line_for_officers(self):
        text = PAGE["78239"]["text"]
        self.assertNotIn("Started by officers", text)
        self.assertIn("By kind in May: Welfare check 33 (usual 8 to 21); Family disturbance 24 (usual 3 to 16); Assault in progress 16 (usual 2 to 10). "
                      "Three kinds of call were outside their usual range: 24 family disturbance calls, above the usual 3 to 16; 33 welfare check calls, "
                      "above the usual 8 to 21; and 16 assault in progress calls, above the usual 2 to 10.\nNo one kind of call accounts for most of the rise.\n", text)


class TheBriefLinksIt(unittest.TestCase):
    def test_the_status_line_under_police_calls_opens_the_receipt(self):
        context = build.brief_context(LOW, TABLES, AREAS, PULLED, WORDS)
        self.assertEqual(context["calls"]["status"], {"side": "low", "label": "Unusually low", "how": {"href": "../../78213/2026-08/calls", "label": "How we know"}})
        self.assertIsNone(context["crime"]["status"]["how"])       # reported crime is one month below its range there: no flag, no receipt
        page = build.render_brief(context)
        self.assertIn('<div class="status-line"><div class="status kicker low">Unusually low</div>'
                      '<a class="text-link" href="../../78213/2026-08/calls">How we know</a></div>', page)
        self.assertEqual(page.count(">How we know</a>"), 1)

    def test_the_briefs_copy_as_text_gives_its_address(self):
        text = build.brief_context(HIGH, TABLES, AREAS, PULLED, WORDS)["text"]
        self.assertIn("Police calls in May: 336. Usual range 244 to 314. Unusually high. How we know: https://sazips.com/78239/2026-05/calls\n", text)
        self.assertEqual(text.count("How we know"), 1)

    def test_calls_that_are_not_flagged_have_no_link(self):
        for zip_code, page in test_brief.PAGES.items():
            self.assertIsNone(page["calls"]["status"]["how"])
            self.assertNotIn("How we know", build.render_brief(page))


class WhatIsWritten(unittest.TestCase):
    def test_a_flagged_zip_gets_the_receipt_and_its_copy_as_text(self):
        made = {"78213": LOW, "78239": dataclasses.replace(test_brief.BRIEFS["78239"], month="2026-08")}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(build.brief_module, "build", lambda tables, zip_code, month: made[zip_code]):
            written = build.build_briefs(TABLES, test_brief.AREAS_PATH, "2026-08", PULLED, folder)
            self.assertEqual(sorted(str(path.relative_to(folder)) for path in written),
                             ["78213/2026-08.json", "78213/2026-08.txt", "78213/2026-08/calls.json", "78213/2026-08/calls.txt", "78213/2026-08/calls/index.html", "78213/2026-08/index.html", "78213/map.svg",
                              "78239/2026-08.json", "78239/2026-08.txt", "78239/2026-08/index.html", "78239/map.svg"])
            self.assertEqual((Path(folder) / "78213/2026-08/calls.txt").read_text(encoding="utf-8"), PAGE["78213"]["text"])
            self.assertEqual((Path(folder) / "78213/2026-08/calls/index.html").read_text(encoding="utf-8"), build.render_receipt(PAGE["78213"]))
            # The brief's link, written from where the brief sits, lands on the page the receipt is written at.
            brief = (Path(folder) / "78213/2026-08/index.html").read_text(encoding="utf-8")
            self.assertIn('href="../../78213/2026-08/calls">How we know</a>', brief)

    def test_october_flags_no_calls_in_the_pinned_zips_and_writes_none(self):
        with tempfile.TemporaryDirectory() as folder:
            written = build.build_briefs(TABLES, test_brief.AREAS_PATH, test_brief.MONTH, PULLED, folder)
            self.assertEqual([path for path in written if "calls" in path.name or path.parent.name == "calls"], [])


if __name__ == "__main__":
    unittest.main()
