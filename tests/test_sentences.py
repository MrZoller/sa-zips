"""The site's sentences, reproduced from the pinned counts.

The first classes check that the templates in sazips/strings/en.toml give the
sentences on the mockups, word for word, from the engine's own verdicts. If one
fails, either a string changed or the rule did. Say which.
"""

import unittest
from fractions import Fraction
from unittest import mock
from pathlib import Path
from types import SimpleNamespace

from sazips import catalogue, counts, edition, months, outcomes, rules, sentences, waits

FIXTURES = Path(__file__).parent / "fixtures" / "counts-2026-11-25"
OFFENSES = counts.load(FIXTURES / "offenses.csv")
CALLS = counts.load(FIXTURES / "calls.csv")
WORDS = sentences.Words.load("en")
# Seven names read a short form in the city's label. They were out of use from launch until the city confirmed each one,
# on December 21, 2026. This takes them out again, to hold what a name does while its reading is not confirmed: the
# list is still there for the next one (`sentences.UNCONFIRMED`).
SEVEN = frozenset({"AOA INSPECTION", "Accident Major Officer", "Accident Minor Officer", "Disturbance Child Protect Serv",
                   "Holdup Alarm Res In Progress", "INSPECTION PRIM GATE", "Officer EMS In Trouble in Pro"})
NOT_CONFIRMED = mock.patch.object(sentences, "UNCONFIRMED", SEVEN)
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

    def test_how_many_flagged_zips_moved_with_the_city_picks_the_sentence(self):
        """One of several has a form of its own. No month on record has needed it, so it is tried with a stand-in for an edition."""
        def said(flagged, moved, side=rules.BELOW, outside=True):
            ed = SimpleNamespace(city_outside=outside, flagged=[f"7820{n}" for n in range(flagged)], flagged_with_city=[f"7820{n}" for n in range(moved)],
                                 city=SimpleNamespace(this=SimpleNamespace(side=side)))
            line = sentences.with_city(WORDS, ed)
            return line and (line.key, line.text)

        self.assertEqual(said(3, 1), ("front.with_city.low.one_of", "One of the three flagged zips was low along with the city."))
        self.assertEqual(said(2, 1), ("front.with_city.low.one_of", "One of the two flagged zips was low along with the city."))
        self.assertEqual(said(3, 2), ("front.with_city.low.some", "Two of the three flagged zips were low along with the city."))
        self.assertEqual(said(12, 11), ("front.with_city.low.some", "11 of the 12 flagged zips were low along with the city."))
        self.assertEqual(said(3, 0), ("front.with_city.low.none", "None of the flagged zips was low along with the city."))
        self.assertEqual(said(1, 1), ("front.with_city.low.one", "The one flagged zip was low along with the city."))
        self.assertEqual(said(1, 0), ("front.with_city.low.none", "None of the flagged zips was low along with the city."))
        self.assertEqual(said(2, 2), ("front.with_city.low.both", "Both flagged zips were low along with the city."))
        self.assertEqual(said(3, 3), ("front.with_city.low.all", "All three flagged zips were low along with the city."))
        self.assertEqual(said(3, 1, rules.ABOVE), ("front.with_city.high.one_of", "One of the three flagged zips was high along with the city."))
        self.assertEqual(said(3, 2, rules.ABOVE), ("front.with_city.high.some", "Two of the three flagged zips were high along with the city."))
        self.assertIsNone(said(3, 1, outside=False))            # the city is inside its range: nothing is said
        self.assertIsNone(said(0, 0))                           # no zip is flagged: nothing is said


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
            "One kind of call was outside its usual range: 29 assist the public calls, below the usual 31 to 57.",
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
        loose = [(code, rules.judge(catalogue.type_series("calls", "78213", [code]), "2026-10", "2023-01", minimum=0))
                 for code in ("Fight", "Accident Major")]
        self.assertEqual(sentences.kinds(WORDS, loose).text,
                         "Two kinds of call were outside their usual range: 19 fight calls, above the usual 7 to 13, and 45 major crash calls, above the usual 17 to 41.")

    def test_every_kind_is_judged_and_none_are_grouped_by_hand(self):
        self.assertEqual(len(self.kinds), 15)   # the 14 kinds people start that are inside their range, and the one called out
        self.assertEqual([name for name, v in self.kinds if v.status != rules.INSIDE], ["Assist the Public"])     # by the city's name for it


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
        # Five kinds have none: nothing found says what they mean (docs/spec.md, "Plain names").
        line = sentences.ended(WORDS, self.listing({"SAFD CALLTAKER ACA": (60, 40), "DWI": (30, 70)}))
        self.assertIn("was SAFD CALLTAKER ACA, at 60%. The least likely was DWI, at 30%.", line.text)

    def test_a_name_the_city_has_not_confirmed_keeps_the_citys_own_too(self):
        # "Res" is read as a home. The city said so on December 21, 2026, and until then the sentence kept the city's name.
        kinds = {"DOA": (98, 2), "Holdup Alarm Res In Progress": (2, 98)}
        self.assertIn("The least likely was home holdup alarm in progress, at 2%.", sentences.ended(WORDS, self.listing(kinds)).text)
        with NOT_CONFIRMED:
            self.assertIn("The least likely was Holdup Alarm Res In Progress, at 2%.", sentences.ended(WORDS, self.listing(kinds)).text)

    def test_a_kind_named_with_care_reads_whole_in_the_sentence(self):
        # 19 of October 2026's 52 briefs said "was DOA, at ...". 78220's said "was Sexual Offense-Child".
        line = sentences.ended(WORDS, self.listing({"DOA": (98, 2), "Sexual Offense-Child": (91, 9), "Missing Person - Endangered": (2, 98)}))
        self.assertIn("was death, at 98%. The least likely was endangered missing person, at 2%.", line.text)
        line = sentences.ended(WORDS, self.listing({"Sexual Offense-Child": (91, 9), "Burglary Alarm": (3, 97)}))
        self.assertIn("was sexual offense against a child, at 91%.", line.text)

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
        self.assertEqual(WORDS.call("911 Hang Up"), {"label": "911 hang-up", "said": "911 hang-up",
                                                     "counted": {"one": "{count} hang-up call to 911", "many": "{count} hang-up calls to 911"}})
        self.assertEqual(WORDS.call("DWI"), {"label": "DWI", "said": "DWI"})
        self.assertEqual(WORDS.call("CRT Follow Up"), {"label": "Crisis Response Team follow-up", "said": "Crisis Response Team follow-up"})
        self.assertEqual(WORDS.call("ALARMS DOTL"), {"label": "ALARMS DOTL", "said": "ALARMS DOTL"})      # no row: the city's own name
        self.assertEqual(WORDS.call("Rape"), {"label": "Rape", "said": "rape", "counted": {"one": "{count} call reporting a rape", "many": "{count} calls reporting a rape"}})
        named = WORDS.raw("names.calls")
        self.assertEqual(len(named), 150)
        # Four kinds keep the city's own name: it is unsure of two, and two are Austin's call types in its file by mistake.
        for left_alone in ("ALARMS DOTL", "Austin-Pot Threat Life/Prop", "Austin-Threat to Life", "SAFD CALLTAKER ACA"):
            self.assertNotIn(left_alone, named)
            self.assertEqual(WORDS.call(left_alone), {"label": left_alone, "said": left_alone})
        self.assertEqual(len({name["label"] for name in named.values()}), len(named))      # no two kinds share a label
        self.assertEqual((WORDS.hour(0), WORDS.hour(12), WORDS.hour(23)), ("12 am", "12 pm", "11 pm"))


def made_up(before: list, last: int, this: int, **how) -> rules.Verdict:
    """A verdict on October 2026 from made-up counts: the 12 months of the usual range, then September, then October."""
    series = dict(zip(months.span("2025-09", "2026-08"), before))
    return rules.judge({**series, "2026-09": last, "2026-10": this}, "2026-10", "2023-01", **how)


class AKindOfCallInASentence(unittest.TestCase):
    """What building all 52 briefs for October 2026 turned up in the sentence that names kinds of call.

    The counts here are made up to give each case. The pinned tables hold two zips, and neither has one.
    """

    VARIED = [5, 9, 12, 23, 8, 7, 11, 14, 6, 10, 9, 13]

    def said(self, *kinds) -> str:
        return sentences.kinds(WORDS, list(kinds)).text

    def test_one_call_is_a_call(self):
        # 78207's opening read "1 protective order violation calls".
        one = made_up(self.VARIED, 6, 1)
        self.assertEqual(self.said(("Violation of Protective Order", one)),
                         "One kind of call was outside its usual range: 1 protective order violation call, below the usual 6 to 23.")
        self.assertEqual((sentences.counted(WORDS, "Fight", 1), sentences.counted(WORDS, "Fight", 2), sentences.counted(WORDS, "Fight", 1204)),
                         ("1 fight call", "2 fight calls", "1,204 fight calls"))

    def test_a_count_is_never_set_against_a_name_that_starts_with_a_number(self):
        # Twelve openings read like "328 911 hang-up calls".
        fewer = made_up([450, 520, 573, 400, 390, 480, 500, 510, 470, 430, 560, 540], 380, 328)
        self.assertEqual(self.said(("911 Hang Up", fewer)), "One kind of call was outside its usual range: 328 hang-up calls to 911, below the usual 390 to 592.")
        self.assertEqual(sentences.counted(WORDS, "911 Hang Up", 1), "1 hang-up call to 911")
        for city_name in WORDS.raw("names.calls"):
            named = WORDS.call(city_name)
            self.assertTrue("counted" in named or not named["said"][0].isdigit(), city_name)

    def test_a_name_has_no_comma_inside_a_sentence(self):
        # Three openings read "15 mental health, routine calls", in the middle of a list.
        self.assertEqual(WORDS.call("Mental Health Routine"), {"label": "Mental health, routine", "said": "routine mental health"})
        self.assertEqual(self.said(("Mental Health Routine", made_up(self.VARIED, 6, 1))),
                         "One kind of call was outside its usual range: 1 routine mental health call, below the usual 6 to 23.")
        for city_name in WORDS.raw("names.calls"):
            self.assertNotIn(",", WORDS.call(city_name)["said"], city_name)
        self.assertEqual([WORDS.call(name)["said"] for name in ("Mental Health In Progress", "Missing Person - Endangered", "Shots Fired Just Occurred")],
                         ["mental health in progress", "endangered missing person", "shots just fired"])

    def test_a_range_from_none_to_none_is_said_as_none(self):
        # 78232's opening read "3 Accident Major Officer calls, above the usual 0 to 0".
        new = made_up([0] * 12, 2, 3)
        self.assertEqual((new.status, new.this.usual_low, new.this.usual_high), (rules.ABOVE, 0, 0))
        # "Officer" in that name is a reading the city confirmed on December 21, 2026. Until then the sentence kept the city's name.
        self.assertEqual(self.said(("Accident Major Officer", new)),
                         "One kind of call was outside its usual range: 3 calls about a major crash involving an officer, where there are usually none.")
        with NOT_CONFIRMED:
            self.assertEqual(self.said(("Accident Major Officer", new)),
                             "One kind of call was outside its usual range: 3 Accident Major Officer calls, where there are usually none.")
        twice = made_up([0] * 12, 61, 81)
        self.assertEqual(twice.status, rules.HIGH)
        self.assertEqual(self.said(("Wrong Way Driver", twice)),
                         "One kind of call was outside its usual range: 81 wrong-way driver calls, unusually high, a second month where there are usually none.")
        self.assertEqual(sentences.usual_said(WORDS, new.this), "usually none")

    def test_a_range_from_a_number_to_itself_is_said_as_the_number(self):
        level = made_up([2] * 12, 2, 12)
        self.assertEqual((level.status, level.this.usual_low, level.this.usual_high), (rules.ABOVE, 2, 2))
        self.assertEqual(self.said(("Wrong Way Driver", level)), "One kind of call was outside its usual range: 12 wrong-way driver calls, above the usual 2.")
        self.assertEqual(sentences.usual_said(WORDS, level.this), "usually 2")
        self.assertEqual(sentences.usual_said(WORDS, made_up(self.VARIED, 6, 1).this), "usual 6 to 23")

    def test_the_three_read_together(self):
        three = (("Violation of Protective Order", made_up(self.VARIED, 6, 1)), ("Accident Major Officer", made_up([0] * 12, 2, 3)),
                 ("911 Hang Up", made_up([450, 520, 573, 400, 390, 480, 500, 510, 470, 430, 560, 540], 380, 328)))
        rest = "328 hang-up calls to 911, below the usual 390 to 592; and 1 protective order violation call, below the usual 6 to 23."
        self.assertEqual(self.said(*three), "Three kinds of call were outside their usual range: 3 calls about a major crash involving an officer, "
                                            "where there are usually none; " + rest)
        with NOT_CONFIRMED:
            self.assertEqual(self.said(*three), "Three kinds of call were outside their usual range: 3 Accident Major Officer calls, where there are usually none; " + rest)


class WhichKindsTheOpeningNames(unittest.TestCase):
    """Sentence 3 names three kinds at most. A kind that is unusually high or low is named before one that is a single month outside.

    Decided November 27, 2026. Until then it named the three furthest from their average, and the openings of 78201
    and 78212 for October 2026 each left out a kind that was unusually low. The counts here are made up after those
    two briefs: the pinned tables hold neither zip.
    """

    def setUp(self):
        self.welfare = made_up([160, 170, 180, 190, 200, 207, 150, 165, 175, 185, 195, 155], 120, 128)    # low on two months, and the least far out of all
        self.hang_ups = made_up([450, 520, 573, 400, 390, 480, 500, 510, 470, 430, 560, 540], 272, 328)   # low on two months
        self.alarms = made_up([40, 44, 50, 42, 38, 48, 46, 40, 44, 42, 50, 36], 70, 76)                   # high on two months
        self.miscellaneous = made_up([70, 75, 80, 85, 91, 67, 72, 78, 82, 88, 74, 79], 85, 145)           # one month, and the furthest out
        self.camps = made_up([40, 45, 50, 55, 60, 42, 47, 52, 57, 44, 49, 54], 45, 90)
        self.information = made_up([35, 38, 40, 42, 44, 46, 48, 36, 39, 41, 43, 45], 41, 62)
        self.thefts = made_up([61, 70, 75, 80, 85, 90, 96, 65, 72, 78, 84, 88], 90, 112)

    def said(self, *kinds) -> sentences.Line:
        return sentences.kinds(WORDS, list(kinds))

    def test_the_made_up_kinds_are_what_they_are_meant_to_be(self):
        self.assertEqual([v.status for v in (self.welfare, self.hang_ups, self.alarms)], [rules.LOW, rules.LOW, rules.HIGH])
        one_month = (self.miscellaneous, self.camps, self.information, self.thefts)
        self.assertEqual({v.status for v in one_month}, {rules.ABOVE})
        self.assertEqual(sorted(one_month, key=lambda v: -v.departure), list(one_month))
        self.assertGreater(self.thefts.departure, self.welfare.departure)      # each of the four moved further than the kind that is unusually low

    def test_one_unusually_low_kind_is_named_first_and_then_the_two_furthest_out_of_the_rest(self):
        line = self.said(("Miscellaneous", self.miscellaneous), ("Homeless Camp", self.camps), ("Information", self.information),
                         ("Theft", self.thefts), ("Welfare Check", self.welfare))
        self.assertEqual(line.key, "brief.kinds.out_flagged_rest")
        self.assertEqual(line.text, "Five kinds of call were outside their usual range. One was unusually low: 128 welfare check calls, a second month below "
                                    "the usual 150 to 229. The two furthest out of the rest: 145 miscellaneous calls, above the usual 72 to 91, "
                                    "and 90 homeless camp calls, above the usual 42 to 60.")

    def test_two_on_one_side_leave_room_for_one_more(self):
        line = self.said(("Miscellaneous", self.miscellaneous), ("Homeless Camp", self.camps), ("Theft", self.thefts),
                         ("Welfare Check", self.welfare), ("911 Hang Up", self.hang_ups))
        self.assertEqual(line.text, "Five kinds of call were outside their usual range. Two were unusually low: 328 hang-up calls to 911, a second month below the usual "
                                    "390 to 592, and 128 welfare check calls, a second month below the usual 150 to 229. "
                                    "The furthest out of the rest: 145 miscellaneous calls, above the usual 72 to 91.")

    def test_one_high_and_one_low_each_say_which(self):
        line = self.said(("Miscellaneous", self.miscellaneous), ("Homeless Camp", self.camps), ("Burglary Alarm", self.alarms), ("Welfare Check", self.welfare))
        self.assertEqual(line.text, "Four kinds of call were outside their usual range. Two were unusually high or low: 76 burglar alarm calls, unusually high, a second month "
                                    "above the usual 36 to 53, and 128 welfare check calls, unusually low, a second month below the usual "
                                    "150 to 229. The furthest out of the rest: 145 miscellaneous calls, above the usual 72 to 91.")

    def test_three_unusual_kinds_take_all_three_places(self):
        line = self.said(("Miscellaneous", self.miscellaneous), ("Burglary Alarm", self.alarms), ("Welfare Check", self.welfare), ("911 Hang Up", self.hang_ups))
        self.assertEqual(line.key, "brief.kinds.out_flagged")
        self.assertEqual(line.text, "Four kinds of call were outside their usual range. Three were unusually high or low: 76 burglar alarm calls, unusually high, a second month "
                                    "above the usual 36 to 53; 328 hang-up calls to 911, unusually low, a second month below the usual 390 to 592; "
                                    "and 128 welfare check calls, unusually low, a second month below the usual 150 to 229.")
        self.assertNotIn("miscellaneous", line.text)        # one month outside, and no place left: the list under the sentence has it

    def test_more_than_three_unusual_kinds_and_the_sentence_says_how_many(self):
        # 4 of the 1,716 briefs from February 2024 to October 2026 had more than three.
        more = made_up([300, 310, 320, 330, 340, 350, 305, 315, 325, 335, 345, 355], 250, 240)
        again = made_up([100, 105, 110, 115, 120, 125, 102, 108, 112, 118, 122, 128], 80, 78)
        self.assertEqual((more.status, again.status), (rules.LOW, rules.LOW))
        line = self.said(("Disturbance", more), ("Fight", again), ("Welfare Check", self.welfare), ("911 Hang Up", self.hang_ups), ("Theft", self.thefts))
        self.assertEqual(line.text, "Five kinds of call were outside their usual range. Four were unusually low. The three furthest out of them: 240 disturbance calls, "
                                    "a second month below the usual 305 to 387; 78 fight calls, a second month below the usual 102 to 138; "
                                    "and 328 hang-up calls to 911, a second month below the usual 390 to 592.")

    def test_when_every_kind_is_named_the_unusual_ones_still_come_first(self):
        line = self.said(("Miscellaneous", self.miscellaneous), ("Homeless Camp", self.camps), ("Welfare Check", self.welfare))
        self.assertEqual(line.key, "brief.kinds.out_some")
        self.assertEqual(line.text, "Three kinds of call were outside their usual range: 128 welfare check calls, unusually low, a second month below the usual 150 to 229; "
                                    "145 miscellaneous calls, above the usual 72 to 91; and 90 homeless camp calls, above the usual 42 to 60.")
        alone = self.said(("Welfare Check", self.welfare))
        self.assertEqual(alone.text, "One kind of call was outside its usual range: 128 welfare check calls, unusually low, a second month below the usual 150 to 229.")

    def test_last_months_count_is_not_set_beside_this_months_range(self):
        # The range is stated for this month's number of days. 78207 in February 2025: 132 assault in progress calls after
        # 145 in January, each below its own range, of 134 to 196 and of 148 to 217. "After 145 in January, against a
        # usual 134 to 196" would read as a month inside the range. 20 of the 604 unusual kinds since February 2024 are so.
        text = self.said(("Welfare Check", self.welfare)).text
        self.assertNotIn(str(self.welfare.last.count), text)
        self.assertNotIn("September", text)
        self.assertIn("a second month below the usual", text)

    def test_with_none_unusual_it_is_the_three_furthest_out_as_before(self):
        line = self.said(("Theft", self.thefts), ("Information", self.information), ("Homeless Camp", self.camps), ("Miscellaneous", self.miscellaneous))
        self.assertEqual(line.key, "brief.kinds.out_many")
        self.assertEqual(line.text, "Four kinds of call were outside their usual range. The three furthest out: 145 miscellaneous calls, above the usual 72 to 91; "
                                    "90 homeless camp calls, above the usual 42 to 60; and 62 information calls, above the usual 37 to 50.")


class OneMonthOutsideIsSaidToBeOutside(unittest.TestCase):
    """A kind of call one month outside its usual range is said to be outside it, and no more.

    Decided November 28, 2026. A brief had said such a kind "stood out", and 1,530 of the 1,716 briefs from February
    2024 to October 2026 said it: a brief judges about 16 kinds, and one kind in five is outside its range in any month.
    """

    STEADY = [40, 44, 50, 42, 38, 48, 46, 40, 44, 42, 50, 36]

    def strings(self, table) -> list:
        return [text for value in table.values() for text in ([value] if isinstance(value, str) else self.strings(value))]

    def test_no_sentence_on_kinds_of_call_says_one_stood_out(self):
        for text in self.strings(WORDS.raw("brief.kinds")):
            self.assertNotIn("stood out", text)
            self.assertNotIn("stand out", text)

    def test_a_kind_outside_is_said_in_the_sites_own_term(self):
        below = made_up([5, 9, 12, 23, 8, 7, 11, 14, 6, 10, 9, 13], 6, 1)
        self.assertEqual(sentences.kinds(WORDS, [("Fight", below)]).text, "One kind of call was outside its usual range: 1 fight call, below the usual 6 to 23.")
        self.assertTrue(sentences.kinds(WORDS, [("Fight", below), ("Theft", below)]).text.startswith("Two kinds of call were outside their usual range: "))

    def test_with_every_kind_inside_the_sentence_says_so_and_nothing_before_it(self):
        inside = made_up(self.STEADY, 45, 46)
        self.assertEqual(inside.status, rules.INSIDE)
        self.assertEqual(sentences.kinds(WORDS, [("Fight", inside)]).text, "The one kind of call with enough calls to judge was inside its usual range.")
        self.assertEqual(sentences.kinds(WORDS, [("Fight", inside), ("Theft", inside)]).text, "Both kinds of call with enough calls to judge were inside their usual range.")
        self.assertEqual(sentences.kinds(WORDS, [(name, inside) for name in ("Fight", "Theft", "Disturbance", "Welfare Check")]).text,
                         "All four kinds of call with enough calls to judge were inside their usual range.")


class TheSameClosingLineIsSaidOnce(unittest.TestCase):
    """Sentences 1 and 2 of a brief each end on a line about what counts as unusual. When both would end on the same line, the second does not say it over."""

    def five(self, zip_code: str, month: str) -> list:
        crime, calls = edition.build(OFFENSES, month), edition.build(CALLS, month)
        first = sentences.measure(WORDS, "crime", crime.zips[zip_code], crime.city)
        return [first, sentences.measure(WORDS, "calls", calls.zips[zip_code], calls.city, after=first)]

    def test_78222_in_october_2026_was_low_on_both(self):
        # Its opening said "One low month does not count as unusual." twice running.
        first, second = self.five("78222", "2026-10")
        self.assertEqual((first.key, second.key), ("brief.crime.below", "brief.calls.below_too"))
        self.assertTrue(first.text.endswith("One low month does not count as unusual."))
        self.assertEqual(second.text, "Police calls were low as well: 1,555, below the usual range of 1,563 to 1,882. That does not count as unusual either.")

    def test_two_months_running_on_both(self):
        first, second = self.five("78252", "2025-01")
        self.assertEqual((first.key, second.key), ("brief.crime.below_again", "brief.calls.below_again_too"))
        self.assertTrue(first.text.endswith("To count as unusual, both months must be well outside the range."))
        self.assertEqual(second.text, "Police calls were low as well: 264, below the usual range of 291 to 427. December was below it too, and the same test applies.")

    def test_a_different_closing_line_is_said_in_full(self):
        # 78213 in October 2026: reported crime below its range, calls inside theirs.
        first, second = self.five("78213", "2026-10")
        self.assertEqual((first.key, second.key), ("brief.crime.below", "brief.calls.inside"))
        low = made_up([200, 210, 220, 230, 240, 250, 260, 270, 280, 290, 300, 310], 250, 150)
        high = made_up([200, 210, 220, 230, 240, 250, 260, 270, 280, 290, 300, 310], 250, 340)
        one_low = sentences.measure(WORDS, "crime", low)
        self.assertEqual(sentences.measure(WORDS, "calls", high, after=one_low).key, "brief.calls.above")    # one low, one high: two lines
        self.assertEqual(sentences.measure(WORDS, "calls", low).key, "brief.calls.below")                    # nothing before it
        self.assertEqual(sentences.measure(WORDS, "calls", low, after=one_low).key, "brief.calls.below_too")

    def test_two_months_on_opposite_sides_share_the_test_and_not_the_words_as_well(self):
        below_twice = made_up([200, 210, 220, 230, 240, 250, 260, 270, 280, 290, 300, 310], 190, 195)
        above_twice = made_up([200, 210, 220, 230, 240, 250, 260, 270, 280, 290, 300, 310], 325, 322)
        first = sentences.measure(WORDS, "crime", below_twice)
        second = sentences.measure(WORDS, "calls", above_twice, after=first)
        self.assertEqual((first.key, second.key), ("brief.crime.below_again", "brief.calls.above_again_same"))
        self.assertEqual(second.text, "Police calls were high: 322, above the usual range of 207 to 310. September was above it too, and the same test applies.")


class APercentNeedsThirtyLastYear(unittest.TestCase):
    """A zip's change from the same month last year is a percent only from 30 that month. From fewer, the month's count is given.

    Decided November 28, 2026. A type of offense already gave the earlier count from under 30 (brief.PERCENT_FROM);
    a zip's own month gave a percent whatever it was taken from.
    """

    STEADY = [40, 30, 45, 50, 38, 42, 47, 36, 44, 41, 39, 43]    # the second is last October

    def first(self, zip_code: str, month: str) -> sentences.Line:
        crime = edition.build(OFFENSES, month)
        return sentences.measure(WORDS, "crime", crime.zips[zip_code], crime.city)

    def with_last_october(self, count: int, this: int) -> rules.Verdict:
        return made_up([self.STEADY[0], count] + self.STEADY[2:], 40, this)

    def test_78252_in_october_2026(self):
        # 30 offenses against 25. Its opening read "up 20% from last October, while the city was down 9%".
        line = self.first("78252", "2026-10")
        self.assertEqual((line.key, line.text), ("brief.crime.inside",
                         "Reported crime was normal: 30 offenses, inside the usual range of 25 to 43 and up from 25 last October."))

    def test_78235_in_august_2026(self):
        # 40 against 15, which read "up 167%".
        self.assertEqual(self.first("78235", "2026-08").text,
                         "Reported crime was normal: 40 offenses, inside the usual range of 15 to 62 and up from 15 last August.")

    def test_down_is_said_the_same_way(self):
        self.assertEqual(self.first("78239", "2024-06").text,
                         "Reported crime was normal: 22 offenses, inside the usual range of 22 to 48 and down from 27 last June.")

    def test_the_line_is_30(self):
        city = edition.build(OFFENSES, "2026-10").city
        said = lambda name, count, this: sentences.measure(WORDS, name, self.with_last_october(count, this), city).text
        self.assertEqual(said("crime", 30, 36), "Reported crime was normal: 36 offenses, inside the usual range of 30 to 50 and up 20% from last October, "
                                                "while the city was down 9%.")
        self.assertEqual(said("crime", 29, 36), "Reported crime was normal: 36 offenses, inside the usual range of 29 to 50 and up from 29 last October.")
        self.assertEqual(said("calls", 29, 36), "Police calls were normal: 36, inside the usual range of 29 to 50 and up from 29 last October.")

    def test_the_city_is_not_set_beside_a_count(self):
        # The same count as last October is level with it, whatever the count. Under 30 the city's change still stays out.
        city = edition.build(OFFENSES, "2026-10").city
        said = lambda count: sentences.measure(WORDS, "crime", self.with_last_october(count, count), city).text
        self.assertTrue(said(30).endswith("and level with last October, while the city was down 9%."))
        self.assertTrue(said(29).endswith("and level with last October."))

    def test_none_last_year_is_still_left_unsaid(self):
        line = sentences.measure(WORDS, "crime", self.with_last_october(0, 36))
        self.assertEqual((line.key, line.text), ("brief.crime.inside_plain", "Reported crime was normal: 36 offenses, inside the usual range of 0 to 50."))

    def test_the_table_beside_the_city(self):
        table = WORDS.raw("ui.brief.city")
        self.assertEqual([sentences.beside_city(table, now, before) for now, before in ((36, 30), (36, 29), (36, 0), (36, None), (30, 30))],
                         ["up 20%", "too few", "too few", "no record", "level"])


class APluralNameTakesAPluralVerb(unittest.TestCase):
    """A receipt names the types of offense that moved. One type "was below its usual range"; a type whose name is a
    plural "were below their usual range". The sentence had been written for one singular name, so "Drug offenses"
    alone would have read "Drug offenses was below its usual range". Fixed with the plain names, November 28, 2026.
    """

    ZIP = [200, 210, 220, 230, 240, 250, 260, 270, 280, 290, 300, 310]
    TYPE = [40, 42, 44, 46, 48, 50, 52, 54, 56, 58, 60, 62]

    def said(self, zip_counts: tuple, *types) -> str:
        return " ".join(line.text for line in sentences.drove(WORDS, made_up(self.ZIP, *zip_counts), [(name, made_up(self.TYPE, *counts)) for name, counts in types]))

    def test_one_plural_name(self):
        self.assertEqual(self.said((150, 140), ("Drug/Narcotics Offenses", (20, 18))),
                         "No one type accounts for most of the drop. Drug offenses were below their usual range in October. "
                         "They were below their usual range in September as well.")

    def test_one_singular_name_reads_as_before(self):
        self.assertEqual(self.said((150, 140), ("Larceny/Theft Offenses", (20, 18))),
                         "No one type accounts for most of the drop. Theft was below its usual range in October. It was below its usual range in September as well.")

    def test_a_plural_name_that_went_the_other_way(self):
        self.assertEqual(self.said((360, 370), ("Sex Offenses, Forcible", (80, 85)), ("Stolen Property Offenses", (20, 18))),
                         "No one type accounts for most of the rise. Forcible sex offenses were above their usual range in October. "
                         "They were above their usual range in September as well. Stolen property offenses went the other way in October, below their usual range.")

    def test_one_plural_name_of_two_was_outside_last_month_too(self):
        self.assertTrue(self.said((150, 140), ("Larceny/Theft Offenses", (50, 30)), ("Drug/Narcotics Offenses", (20, 18)))
                        .endswith("Drug offenses were below their usual range in September as well."))

    def test_a_type_is_named_bare(self):
        """English gives a type no article. The four forms are there for a language that does (`receipt.types.named`)."""
        self.assertEqual(WORDS.raw("receipt.types.named"), {"one": "{said}", "plural": "{said}", "feminine": "{said}", "feminine_plural": "{said}"})
        for name, offense in WORDS.raw("names.offenses").items():
            self.assertEqual(WORDS.named(name), WORDS.offense(name)["said"])

    def test_which_names_are_plural(self):
        offenses = WORDS.raw("names.offenses")
        self.assertEqual(sorted(offense["said"] for offense in offenses.values() if offense.get("plural")),
                         ["drug offenses", "forcible sex offenses", "nonforcible sex offenses", "stolen property offenses", "weapons violations"])
        self.assertEqual(len(offenses), 24)                # every group the city defines


class TheNamesTheCityConfirmed(unittest.TestCase):
    """Seven plain names read a short form in the city's label: "Officer" in two, "Res", "EMS", "Child Protect Serv",
    "AOA" and "Prim". They were out of use from launch, when the city had not been asked. The city's Integrated
    Community Safety Office answered on December 21, 2026 and confirmed each as the site words it, so all seven are in
    use again, in both languages (docs/spec.md, "The city's answer").
    """

    CONFIRMED = {"AOA INSPECTION": ("Air operations area inspection", "Inspección del área de operaciones aéreas"),
                 "Accident Major Officer": ("Major crash involving an officer", "Choque vehicular grave con un oficial involucrado"),
                 "Accident Minor Officer": ("Minor crash involving an officer", "Choque vehicular leve con un oficial involucrado"),
                 "Disturbance Child Protect Serv": ("Disturbance, Child Protective Services", "Disturbio, Servicios de Protección al Menor"),
                 "Holdup Alarm Res In Progress": ("Home holdup alarm in progress", "Alarma de atraco en casa en curso"),
                 "INSPECTION PRIM GATE": ("Primary gate inspection", "Inspección del portón principal"),
                 "Officer EMS In Trouble in Pro": ("Officer or EMS in trouble in progress", "Oficial o EMS en problemas en curso")}
    SPANISH = sentences.Words.load("es")

    def test_no_name_waits_on_the_city(self):
        self.assertEqual(sentences.UNCONFIRMED, frozenset())
        self.assertEqual(frozenset(self.CONFIRMED), SEVEN)

    def test_each_is_in_use_as_the_city_confirmed_it_in_both_languages(self):
        """The city confirmed these words. Another wording is a new name, which is the owner's to approve."""
        for city, (english, spanish) in self.CONFIRMED.items():
            with self.subTest(city=city):
                self.assertEqual(WORDS.call(city)["label"], english)
                self.assertEqual(self.SPANISH.call(city)["label"], spanish)

    def test_a_count_of_one_says_the_plain_name(self):
        self.assertEqual(sentences.counted(WORDS, "Accident Minor Officer", 1), "1 call about a minor crash involving an officer")
        self.assertEqual(sentences.counted(WORDS, "Accident Major Officer", 3), "3 calls about a major crash involving an officer")
        self.assertEqual(sentences.counted(WORDS, "Holdup Alarm Res In Progress", 3), "3 home holdup alarm in progress calls")
        self.assertEqual(sentences.counted(self.SPANISH, "AOA INSPECTION", 3), "3 llamadas sobre inspección del área de operaciones aéreas")

    def test_every_name_on_file_is_in_use(self):
        for words in (WORDS, self.SPANISH):
            on_file, in_use = words.raw("names.calls"), words.calls()
            self.assertEqual((len(on_file), len(in_use)), (150, 150))
            self.assertEqual(set(on_file), set(in_use))
            for city, name in in_use.items():
                self.assertEqual(words.call(city)["label"], name["label"], city)


class TheTwoNamesFromTheCitysAnswer(unittest.TestCase):
    """The city said what two labels mean, in its answer of December 21, 2026: the "C" in "C-Ordinance Viol" is a Class C
    misdemeanor, and "ALARMS FORCED" is an alarm that indicates forced entry. The owner chose a name for each on
    December 22, 2026: one in place of "C-ordinance violation", and one for a kind that had gone by the city's own name
    (docs/spec.md, "The city's answer")."""

    SPANISH = sentences.Words.load("es")

    def test_the_c_is_class_c_in_both_languages(self):
        self.assertEqual(WORDS.call("C-Ordinance Viol"), {"label": "Class C ordinance violation", "said": "Class C ordinance violation"})
        self.assertEqual(sentences.counted(WORDS, "C-Ordinance Viol", 1), "1 Class C ordinance violation call")
        self.assertEqual(sentences.counted(WORDS, "C-Ordinance Viol", 3), "3 Class C ordinance violation calls")
        # The class keeps its capital letter inside a sentence, in each language.
        self.assertEqual(self.SPANISH.call("C-Ordinance Viol"), {"label": "Infracción de ordenanza de clase C", "said": "infracción de ordenanza de clase C"})
        self.assertEqual(sentences.counted(self.SPANISH, "C-Ordinance Viol", 3), "3 llamadas sobre infracción de ordenanza de clase C")

    def test_an_alarm_that_indicates_forced_entry_has_a_plain_name_in_both_languages(self):
        self.assertEqual(WORDS.call("ALARMS FORCED"), {"label": "Forced entry alarm", "said": "forced entry alarm"})
        self.assertEqual(sentences.counted(WORDS, "ALARMS FORCED", 1), "1 forced entry alarm call")
        self.assertEqual(self.SPANISH.call("ALARMS FORCED"), {"label": "Alarma de entrada forzada", "said": "alarma de entrada forzada"})
        self.assertEqual(sentences.counted(self.SPANISH, "ALARMS FORCED", 3), "3 llamadas sobre alarma de entrada forzada")

    def test_the_other_ordinance_violation_and_the_other_alarms_read_as_they_did(self):
        self.assertEqual(WORDS.call("Ordinance Violation")["label"], "Ordinance violation")
        self.assertEqual(self.SPANISH.call("Ordinance Violation")["label"], "Infracción de ordenanza")
        self.assertEqual([WORDS.call(city)["label"] for city in ("ALARMS", "ALARMS CHECKPOINT", "ALARMS FIRE")], ["Alarm", "Checkpoint alarm", "Fire alarm"])

    def test_the_old_name_is_nowhere_on_file(self):
        for words in (WORDS, self.SPANISH):
            for name in words.raw("names.calls").values():
                for form in (name["label"], name.get("said", "")):
                    self.assertNotIn("C-ordinance", form)
                    self.assertNotIn("ordenanza C", form)


class ANameTheCityHasNotConfirmed(unittest.TestCase):
    """A plain name that reads a short form the city has not confirmed is out of use: the site shows the city's own name
    for that kind of call, in both languages, and the name stays on file. The seven were so from launch, by the
    owner's choice of December 8, 2026, until the city confirmed them. The list is empty now and is kept for the next
    such name, so these take the seven out again (`NOT_CONFIRMED`).
    """

    SPANISH = sentences.Words.load("es")

    def test_the_site_shows_the_citys_own_name_in_both_languages(self):
        with NOT_CONFIRMED:
            for words, counted in ((WORDS, "3 {} calls"), (self.SPANISH, "3 llamadas sobre {}")):
                for city in SEVEN:
                    with self.subTest(language=words.language, city=city):
                        self.assertEqual(words.call(city), {"label": city, "said": city})
                        self.assertEqual(sentences.counted(words, city, 3), counted.format(city))
            self.assertEqual(sentences.counted(WORDS, "Accident Minor Officer", 1), "1 Accident Minor Officer call")

    def test_its_name_stays_on_file_in_both_languages(self):
        with NOT_CONFIRMED:
            for city in SEVEN:
                self.assertTrue(WORDS.raw("names.calls")[city]["label"], city)
                self.assertTrue(self.SPANISH.raw("names.calls")[city]["label"], city)
                self.assertNotEqual(self.SPANISH.raw("names.calls")[city]["label"], WORDS.raw("names.calls")[city]["label"])

    def test_it_is_how_a_kind_with_no_name_has_always_read(self):
        self.assertNotIn("ALARMS DOTL", WORDS.raw("names.calls"))
        self.assertEqual(WORDS.call("ALARMS DOTL"), {"label": "ALARMS DOTL", "said": "ALARMS DOTL"})
        self.assertEqual(sentences.counted(WORDS, "ALARMS DOTL", 3), "3 ALARMS DOTL calls")

    def test_the_names_in_use_are_every_other_one(self):
        with NOT_CONFIRMED:
            for words in (WORDS, self.SPANISH):
                on_file, in_use = words.raw("names.calls"), words.calls()
                self.assertEqual((len(on_file), len(in_use)), (150, 143))
                self.assertEqual(set(on_file) - set(in_use), set(SEVEN))
                for city, name in in_use.items():
                    self.assertEqual(words.call(city)["label"], name["label"], city)

    def test_a_name_comes_back_by_leaving_the_list(self):
        """When the city confirms a reading, a pull request of its own takes the name off the list, and nothing else."""
        with mock.patch.object(sentences, "UNCONFIRMED", SEVEN - {"Accident Major Officer"}):
            self.assertEqual(WORDS.call("Accident Major Officer")["label"], "Major crash involving an officer")
            self.assertEqual(sentences.counted(WORDS, "Accident Major Officer", 3), "3 calls about a major crash involving an officer")
            self.assertEqual(self.SPANISH.call("Accident Major Officer")["label"], "Choque vehicular grave con un oficial involucrado")
            self.assertEqual(len(WORDS.calls()), 144)
            self.assertEqual(WORDS.call("Accident Minor Officer")["label"], "Accident Minor Officer")       # the others still wait

    def test_the_catalogue_lists_a_name_out_of_use_and_says_nothing_when_none_is(self):
        self.assertNotIn("On file and out of use", catalogue.render())
        self.assertIn("Plain names for 150 of the city's kinds of call", catalogue.render())
        with NOT_CONFIRMED:
            page = catalogue.render()
        self.assertIn("- On file and out of use, 7 names whose reading SAPD has not confirmed.", page)
        self.assertIn("AOA INSPECTION, not Air operations area inspection", page)
        self.assertIn("Plain names for 143 of the city's kinds of call", page)


class ANameThatHoldsTheJoiningWord(unittest.TestCase):
    """A row of names is joined with commas and, before the last, "and". One name holds the word itself, "Forgery and
    counterfeiting", and beside another name it read as three things: "vehicle theft and forgery and counterfeiting".
    The city's own receipts for November 2024 and December 2025 said so. Since December 9, 2026, by the owner's choice,
    the last name of such a row takes a comma before the "and" as well, and every other row is as it was.
    """

    said = APluralNameTakesAPluralVerb.said
    ZIP, TYPE = APluralNameTakesAPluralVerb.ZIP, APluralNameTakesAPluralVerb.TYPE

    def test_a_row_with_no_such_name_is_as_it_was(self):
        self.assertEqual([WORDS.listed(names) for names in ([], ["78209"], ["78209", "78231"], ["78209", "78231", "78259"])],
                         ["", "78209", "78209 and 78231", "78209, 78231 and 78259"])
        self.assertEqual(WORDS.listed(["theft", "vandalism", "vehicle theft", "embezzlement"]), "theft, vandalism, vehicle theft and embezzlement")

    def test_the_last_name_takes_a_comma_wherever_the_name_stands(self):
        forgery = "forgery and counterfeiting"
        self.assertEqual(WORDS.listed(["theft", forgery]), "theft, and forgery and counterfeiting")
        self.assertEqual(WORDS.listed([forgery, "theft"]), "forgery and counterfeiting, and theft")
        self.assertEqual(WORDS.listed(["theft", "vandalism", "vehicle theft", forgery]), "theft, vandalism, vehicle theft, and forgery and counterfeiting")
        self.assertEqual(WORDS.listed(["theft", forgery, "embezzlement"]), "theft, forgery and counterfeiting, and embezzlement")
        self.assertEqual(WORDS.listed([forgery, "theft", "embezzlement"]), "forgery and counterfeiting, theft, and embezzlement")

    def test_the_word_counts_only_when_it_stands_alone_and_in_any_letters(self):
        self.assertEqual(WORDS.listed(["Sandy Oaks", "Elmendorf", "Grandview"]), "Sandy Oaks, Elmendorf and Grandview")
        self.assertEqual(WORDS.listed(["Forgery And Counterfeiting", "theft"]), "Forgery And Counterfeiting, and theft")

    def test_one_name_alone_takes_no_comma(self):
        self.assertEqual(WORDS.listed(["forgery and counterfeiting"]), "forgery and counterfeiting")

    def test_a_receipt_says_it_so(self):
        self.assertEqual(self.said((150, 140), ("Larceny/Theft Offenses", (20, 18)), ("Counterfeiting/Forgery", (20, 18))),
                         "No one type accounts for most of the drop. Forgery and counterfeiting, and theft were below their usual range in October. "
                         "Both were below their usual range in September as well.")
        self.assertIn("Theft, and forgery and counterfeiting were below their usual range in October.",
                      self.said((150, 140), ("Larceny/Theft Offenses", (20, 10)), ("Counterfeiting/Forgery", (20, 18))))

    def test_it_is_the_one_name_in_english_that_holds_the_word(self):
        """So these are the only sentences the comma changed. A new name that holds "and" brings the comma with it."""
        names = [name["label"] for table in ("offenses", "calls") for name in WORDS.raw(f"names.{table}").values()]
        self.assertEqual([name for name in names if "and" in name.lower().split()], ["Forgery and counterfeiting"])

    def test_each_language_goes_by_its_own_word(self):
        spanish = sentences.Words.load("es")
        self.assertEqual(spanish.listed(["hurtos y robos", "vandalismo", "desfalcos"]), "hurtos y robos, vandalismo, y desfalcos")
        self.assertEqual(spanish.listed(["forgery and counterfeiting", "vandalismo"]), "forgery and counterfeiting y vandalismo")
        self.assertEqual(WORDS.listed(["hurtos y robos", "vandalismo"]), "hurtos y robos and vandalismo")

    def test_no_spanish_name_holds_the_word_today(self):
        """So no Spanish sentence took the comma, and none was read back for it. A Spanish name that holds "y" changes
        the sentences that list it: they are read back then, and are the owner's to approve with the name."""
        spanish = sentences.Words.load("es")
        for table in ("offenses", "calls"):
            for city, name in spanish.raw(f"names.{table}").items():
                for form in (name.get("label", ""), name.get("said", "")):
                    self.assertNotIn("y", form.lower().split(), city)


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
