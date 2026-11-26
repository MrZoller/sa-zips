"""The site's sentences, reproduced from the pinned counts.

The first classes check that the templates in sazips/strings/en.toml give the
sentences on the mockups, word for word, from the engine's own verdicts. If one
fails, either a string changed or the rule did. Say which.
"""

import unittest
from fractions import Fraction
from pathlib import Path

from sazips import catalogue, counts, edition, outcomes, rules, sentences, waits

FIXTURES = Path(__file__).parent / "fixtures" / "counts-2026-11-25"
OFFENSES = counts.load(FIXTURES / "offenses.csv")
CALLS = counts.load(FIXTURES / "calls.csv")
WORDS = sentences.Words.load("en")
DOC = Path(__file__).parent.parent / "docs" / "sentences.md"


def texts(lines):
    return {key: line.text for key, line in lines.items()}


class FrontPageOctober2026(unittest.TestCase):
    """The front page mockup for a month with three flags."""

    @classmethod
    def setUpClass(cls):
        cls.page = sentences.front_page(WORDS, edition.build(OFFENSES, "2026-10"))

    def test_headline_and_city(self):
        self.assertEqual(self.page["headline"].text, "48 of 51 zip codes had a normal October. Three didn't.")
        self.assertEqual(self.page["city"].text,
                         "Citywide there were 10,593 offenses reported, inside the usual range and down 9% from last October.")
        self.assertIsNone(self.page["with_city"])      # the city is inside its range, so nothing more is said

    def test_flagged_rows(self):
        self.assertEqual(texts(self.page["flagged"]), {
            "78216": "Usual range 443 to 583. September was below its range too.",
            "78235": "Usual range 22 to 62. September was above its range too.",
            "78240": "Usual range 269 to 334. September was below its range too.",
        })

    def test_the_line_into_the_78216_receipt(self):
        self.assertEqual(self.page["teaser"]["78216"].text,
                         "September and October were each lower than any of the twelve months before them, and well below their average.")

    def test_everything_else(self):
        # The mockup said "in October alone". Two of the nine were outside in September too, so the sentence now says what is true of all nine.
        self.assertEqual(self.page["rest"].text,
                         "The other 48 zip codes were not unusual. Nine of them were outside their usual range in October "
                         "without being flagged. About eight are in any month, by chance.")
        self.assertEqual(self.page["outside"], {})     # counted, not listed, in a month with flags

    def test_78217_is_no_longer_unusual(self):
        self.assertEqual(texts(self.page["no_longer"]),
                         {"78217": "Usual range 233 to 303. Unusually low in September, back inside in October."})


class FrontPageJuly2026(unittest.TestCase):
    """The front page mockup for a month with nothing unusual."""

    @classmethod
    def setUpClass(cls):
        cls.page = sentences.front_page(WORDS, edition.build(OFFENSES, "2026-07"))

    def test_headline_and_city(self):
        self.assertEqual(self.page["headline"].text, "All 51 zip codes had a normal July.")
        self.assertEqual(self.page["city"].text,
                         "Citywide there were 11,549 offenses reported, inside the usual range and down 4% from last July.")

    def test_no_longer_unusual(self):
        self.assertEqual(texts(self.page["no_longer"]),
                         {"78225": "Usual range 61 to 108. Unusually high in June, back inside in July."})

    def test_zips_outside_their_range(self):
        self.assertEqual(self.page["outside_note"].text,
                         "None of these is flagged. About eight zips land outside their usual range in any month by chance. "
                         "A zip is flagged only when it is well outside two months running.")
        self.assertEqual(texts(self.page["outside"]), {
            "78209": "Below its usual range of 211 to 273.",
            "78231": "Below its usual range of 30 to 55.",
            "78240": "Below its usual range of 293 to 334.",
            "78249": "Above its usual range of 303 to 366. Above it in June too.",
            "78259": "Below its usual range of 87 to 122. Below it in June too.",
        })

    def test_everything_else(self):
        self.assertEqual(self.page["rest"].text, "The other 46 zip codes were inside their usual range.")
        self.assertEqual((self.page["flagged"], self.page["teaser"]), ({}, {}))


class WhenTheCityMoves(unittest.TestCase):
    """The city is said once, and the flagged zips that moved with it are counted."""

    def page(self, month):
        return sentences.front_page(WORDS, edition.build(OFFENSES, month))

    def test_january_2026(self):
        page = self.page("2026-01")
        self.assertEqual(page["headline"].text, "46 of 51 zip codes had a normal January. Five didn't.")
        self.assertEqual(page["city"].text, "Citywide there were 10,409 offenses reported, unusually low against a usual 11,022 to 12,093.")
        self.assertEqual(page["with_city"].text, "All five flagged zips were low along with the city.")

    def test_november_2025_the_city_is_below_its_range_for_one_month(self):
        page = self.page("2025-11")
        self.assertEqual(page["city"].text,
                         "Citywide there were 10,666 offenses reported, below the usual range of 10,798 to 11,968 and down 5% from last November.")
        self.assertEqual(page["with_city"].text, "Both flagged zips were low along with the city.")

    def test_january_2025_one_flagged_zip(self):
        self.assertEqual(self.page("2025-01")["with_city"].text, "The one flagged zip was low along with the city.")


class Brief78213(unittest.TestCase):
    """ "The month in five sentences" on the 78213 mockup, October 2026."""

    @classmethod
    def setUpClass(cls):
        crime, called = edition.build(OFFENSES, "2026-10"), edition.build(CALLS, "2026-10")
        given = catalogue.brief_inputs()
        cls.kinds = given["call_kinds"]
        cls.five = sentences.brief(WORDS, crime.zips["78213"], called.zips["78213"], crime.city, called.city,
                                   given["call_kinds"], given["median_seconds"], given["slowest_seconds"], given["endings"])

    def test_the_five_sentences(self):
        self.assertEqual([line.text for line in self.five], [
            "Reported crime was low: 171 offenses, below the usual range of 197 to 265. One low month does not count as unusual.",
            "Police calls were normal: 2,041, inside the usual range of 1,993 to 2,453 and down 17% from last October, against 5% citywide.",
            "One kind of call stood out: 29 assist the public calls, below the usual 31 to 57.",
            "A typical non-emergency call waited 17 minutes. One in ten waited more than 68 minutes.",
            "Two of every three calls ended with no report written.",
        ])

    def test_which_strings_they_came_from(self):
        self.assertEqual([line.key for line in self.five],
                         ["brief.crime.below", "brief.calls.inside", "brief.kinds.out_one", "brief.wait.typical", "brief.outcome.no_report"])

    def test_the_citys_few_other_outcomes_count_toward_the_total_and_are_never_named(self):
        line = sentences.outcome(WORDS, {"no_report": 40, "report": 10, "cancelled": 0, "other": 50})
        self.assertEqual((line.key, line.text), ("brief.outcome.no_report", "Two in five calls ended with no report written."))

    def test_a_kind_that_stands_out_is_named(self):
        # Not what the site says: luck could explain both, so fights and major crashes are too few to judge. With no
        # minimum, and so no chance check, both would read "above", and the sentence would name them.
        loose = [(WORDS.call(code)["said"], rules.judge(catalogue.type_series("calls", "78213", [code]), "2026-10", "2023-01", minimum=0))
                 for code in ("Fight", "Accident Major")]
        self.assertEqual(sentences.kinds(WORDS, loose).text,
                         "Two kinds of call stood out: 19 fight calls, above the usual 7 to 13, and 45 major crash calls, above the usual 17 to 41.")

    def test_every_kind_is_judged_and_none_are_grouped_by_hand(self):
        self.assertEqual(len(self.kinds), 15)   # the 14 kinds people start that are inside their range, and the one called out
        self.assertEqual([name for name, v in self.kinds if v.status != rules.INSIDE], ["assist the public"])


class Brief78239(unittest.TestCase):
    """The lead of the 78239 mockup, where reported crime is too few to judge."""

    def test_the_lead(self):
        crime, called = edition.build(OFFENSES, "2026-10"), edition.build(CALLS, "2026-10")
        self.assertEqual([line.text for line in sentences.small_brief(WORDS, crime.zips["78239"], called.zips["78239"])], [
            "San Antonio police recorded 28 offenses here in October.",
            "That is inside this zip's usual range of 17 to 37, but counts this small swing too much to judge.",
            "Last October had 19, and nine more reports would read as a 47% jump.",
            "So crime here is called out only when a change is more than luck could explain.",
            "Police calls are frequent enough to judge, and October's 284 were inside their usual range.",
        ])


class Figures(unittest.TestCase):
    def test_percent_rounds_halves_up(self):
        self.assertEqual([sentences.percent(a, b) for a, b in ((91, 100), (105, 200), (201, 200), (100, 100))], [9, 48, 1, 0])
        self.assertEqual(sentences.percent(215, 200), 8)    # 7.5 rounds up

    def test_minutes(self):
        self.assertEqual([sentences.minutes(s) for s in (1042, 4072, 89, 90)], [17, 68, 1, 2])

    def test_a_share_in_plain_words(self):
        said = lambda a, b: WORDS.fraction(Fraction(a, b), "calls")
        self.assertEqual(said(17_095, 25_252), "two of every three calls")       # 67.7%, within 1.5 points of two thirds
        self.assertEqual(said(2_244, 3_511), "about two of every three calls")   # 63.9%
        self.assertEqual(said(1, 2), "half of all calls")
        self.assertEqual(said(12, 100), "one in eight calls")

    def test_counts_up_to_ten_are_words(self):
        self.assertEqual([WORDS.count(n) for n in (0, 1, 9, 10, 11, 48)], ["zero", "one", "nine", "ten", "11", "48"])

    def test_dates(self):
        self.assertEqual(sentences.dates(WORDS, "2026-10-31", "2026-11-24")[0].text,
                         "Records through October 31, 2026, as pulled from the city's files on November 24, 2026.")


def by_hour(timed: dict) -> dict:
    """Readings for 24 hours. `timed` is hour -> the typical wait in minutes; every other hour has too few timed calls."""
    blank = waits.Reading(calls=40, timed=30, by_officer=0, no_arrival=10, needed=50)
    return {hour: waits.Reading(calls=200, timed=150, by_officer=0, no_arrival=50, median=timed[hour] * 60, needed=50) if hour in timed else blank
            for hour in range(24)}


class WaitsByHour(unittest.TestCase):
    """Every hour with 50 timed calls is on the chart. The sentence names the slowest and gives the range of the rest."""

    def say(self, timed):
        return [(line.key, line.text) for line in sentences.hours(WORDS, by_hour(timed))]

    def test_every_hour_has_enough(self):
        timed = {hour: 12 + hour for hour in range(24)} | {13: 55}
        self.assertEqual(self.say(timed), [("brief.hours.all", "Calls placed around 1 pm waited the longest, a typical 55 minutes. Other hours ran 12 to 35.")])

    def test_some_hours_have_too_few_and_the_page_says_so(self):
        self.assertEqual(self.say({10: 20, 13: 61, 17: 15, 20: 40}), [
            ("brief.hours.some", "Of the four hours with enough calls to judge, calls placed around 1 pm waited the longest, a typical 61 minutes. The others ran 15 to 40."),
            ("brief.hours.few.other", "The other 20 hours have under 50 timed calls each, too few to give a typical wait.")])

    def test_one_hour_short(self):
        timed = {hour: 20 for hour in range(23)} | {0: 30}
        self.assertEqual(self.say(timed), [
            ("brief.hours.some_flat", "Of the 23 hours with enough calls to judge, calls placed around 12 am waited the longest, a typical 30 minutes. The others all ran 20."),
            ("brief.hours.few.one", "The other hour has under 50 timed calls, too few to give a typical wait.")])

    def test_two_hours_one_hour_and_none(self):
        self.assertEqual(self.say({9: 20, 21: 44})[0], ("brief.hours.two", "Two hours have enough calls to judge. Calls placed around 9 pm waited a typical 44 minutes, and around 9 am 20."))
        self.assertEqual(self.say({12: 33})[0], ("brief.hours.one", "Only calls placed around 12 pm have enough timed calls to judge. They waited a typical 33 minutes."))
        self.assertEqual(self.say({}), [("brief.hours.none", "No hour of the day has the 50 timed calls it takes to give a typical wait.")])

    def test_when_two_hours_are_level_the_earlier_is_named(self):
        self.assertIn("around 6 am waited the longest", self.say({hour: 20 for hour in range(24)} | {6: 50, 18: 50})[0][1])


class HowKindsOfCallEnd(unittest.TestCase):
    def listing(self, kinds, by_officers=frozenset()):
        table = outcomes.Outcomes()
        for kind, (report, no_report) in kinds.items():
            table.add("78201", "2026-10", kind, "Cleared", report)
            table.add("78201", "2026-10", kind, "NOR", no_report)
        return outcomes.listing(table, ["2026-10"], ["78201"], by_officers)

    def test_the_most_and_least_likely_are_named_by_their_plain_names(self):
        line = sentences.ended(WORDS, self.listing({"Shoplifting": (88, 12), "Burglary Alarm": (3, 97), "Disturbance": (24, 76)}))
        self.assertEqual((line.key, line.text), ("brief.ended.both",
                         "The kind most likely to lead to a written report was shoplifting, at 88%. The least likely was burglar alarm, at 3%. Across all calls, 38% did."))

    def test_a_kind_officers_start_is_never_the_one_named(self):
        kinds = {"Shoplifting": (88, 12), "Disturbance": (24, 76), "Patrol By": (1, 199)}
        self.assertIn("The least likely was disturbance, at 24%.", sentences.ended(WORDS, self.listing(kinds, {"Patrol By"})).text)

    def test_a_kind_with_no_plain_name_keeps_the_citys_own(self):
        line = sentences.ended(WORDS, self.listing({"SAPD Call - Emerg": (60, 40), "DWI": (30, 70)}))
        self.assertIn("was SAPD Call - Emerg, at 60%. The least likely was DWI, at 30%.", line.text)

    def test_with_one_kind_only_the_whole_is_given(self):
        line = sentences.ended(WORDS, self.listing({"Disturbance": (24, 76), "Fight": (5, 5)}))
        self.assertEqual((line.key, line.text), ("brief.ended.all", "Across all calls, 26% led to a written report."))

    def test_a_long_list_folds_after_eight_rows_and_says_how_many_it_holds(self):
        kinds = {f"Kind {n}": (10 + n, 90) for n in range(9)} | {"Rare": (1, 4), "Rarer": (0, 2)}
        notes = sentences.ended_notes(WORDS, self.listing(kinds))
        self.assertEqual(notes["show"].text, "Show all nine kinds")
        self.assertEqual(notes["smaller"].text, "Every kind with 50 calls has a row. From fewer, a share swings too much to mean anything, "
                                               "so the two smaller kinds are added together in the last row.")

    def test_a_short_list_has_no_fold(self):
        notes = sentences.ended_notes(WORDS, self.listing({"Disturbance": (24, 76), "Fight": (30, 30)}))
        self.assertEqual((notes["show"], notes["smaller"].key), (None, "brief.ended.smaller.none"))

    def test_plain_names_for_kinds_of_call(self):
        self.assertEqual(WORDS.call("Burglary Vehicle"), {"label": "Vehicle break-in", "said": "vehicle break-in"})
        self.assertEqual(WORDS.call("911 Hang Up"), {"label": "911 hang-up", "said": "911 hang-up"})
        self.assertEqual(WORDS.call("DWI"), {"label": "DWI", "said": "DWI"})
        self.assertEqual(WORDS.call("CRT Follow Up"), {"label": "CRT Follow Up", "said": "CRT Follow Up"})
        self.assertEqual((WORDS.hour(0), WORDS.hour(12), WORDS.hour(23)), ("12 am", "12 pm", "11 pm"))


class TheStringsFile(unittest.TestCase):
    def test_every_sentence_says_when_it_is_used(self):
        for key in WORDS.keys():
            if not catalogue.is_block(key):
                self.assertIn(key, catalogue.WHEN, key)
        self.assertEqual([key for key in catalogue.WHEN if key not in set(WORDS.keys())], [])

    def test_every_month_on_record_can_be_written(self):
        # Every front page, every brief sentence on both files, and every small brief: no missing string, no unfilled field.
        found = catalogue.examples(WORDS)
        self.assertGreaterEqual(len(found), 60)
        for where, text in found.values():
            self.assertNotIn("{", text, where)

    def test_the_catalogue_is_current(self):
        self.assertEqual(DOC.read_text(), catalogue.render(),
                         "docs/sentences.md is out of date: run python -m sazips.catalogue > docs/sentences.md")


if __name__ == "__main__":
    unittest.main()
