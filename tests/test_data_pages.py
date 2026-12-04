"""The data files beside a receipt, a month's front page and its list of every zip (sazips/site/data.py).

They follow the shape the owner chose for a brief's on December 3, 2026: numbers and the page's sentences, a reading
as one of six codes, everything the page shows, and a line that says how to cite the page. tests/test_data.py holds
the brief's own.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from sazips import edition, months, rules, sentences
from sazips.site import build, data
from tests import test_calls_receipt, test_city_receipt, test_copies, test_kind_receipt, test_site
from tests.test_data import leaves

WORDS, MONTH, QUIET, SITE = test_copies.WORDS, test_copies.MONTH, test_copies.QUIET, test_copies.SITE
OFFENSES = test_copies.OFFENSES

# One receipt of each kind, as its page is given it: a zip's reported crime, a zip's calls, a kind of call people
# start, one police start, one the zip first had inside the months shown, and the whole city's reported crime.
RECEIPTS = {
    "crime": test_site.receipt("78216"),
    "calls": test_calls_receipt.PAGE["78213"],
    "kind": test_kind_receipt.SHOTS,
    "kind, by officers": test_kind_receipt.PLAN,
    "kind, new": test_kind_receipt.CRASH,
    "city": test_city_receipt.PAGE["2024-11"],
}
FRONT, QUIET_FRONT, CITY_FRONT = (test_copies.front(month) for month in (MONTH, QUIET, "2024-11"))
LIST = test_copies.every_zip()


def said_in(held) -> list:
    """Every sentence a file carries, wherever it sits."""
    lines = [*held["summary"], *held["keep_in_mind"], held["cite"]]
    lines += [held["rule"]] if "rule" in held else []
    lines += held.get("what_was_counted", [])
    lines += (held.get("what_drove_it") or {}).get("said", [])
    lines += list(held.get("notes", {}).values())
    return lines


class EveryFile(unittest.TestCase):
    FILES = {**{f"receipt, {name}": page["data"] for name, page in RECEIPTS.items()},
             "front": FRONT["data"], "front, quiet": QUIET_FRONT["data"], "front, city flagged": CITY_FRONT["data"], "list": LIST["data"]}
    TEXTS = {**{f"receipt, {name}": page["text"] for name, page in RECEIPTS.items()},
             "front": test_copies.COPIES["front"], "front, quiet": test_copies.COPIES["front, a quiet month"],
             "front, city flagged": test_copies.COPIES["front, the city flagged"], "list": test_copies.COPIES["zips"]}

    def test_it_opens_as_a_briefs_does_and_names_its_page_and_its_copy_as_text(self):
        for name, held in self.FILES.items():
            self.assertEqual(list(held)[:3], ["file", "version", "language"], name)
            self.assertEqual((held["version"], held["language"]), (1, "en"), name)
            self.assertEqual(held["as_text"], held["page"] + ".txt", name)
            self.assertTrue(self.TEXTS[name].endswith(f": {held['page']}\n"), name)        # the copy as text ends on the same address
            written = data.dumps(held)
            self.assertEqual(json.loads(written), json.loads(json.dumps(held)), name)
            self.assertEqual(written.count("\n"), 1, name)
        self.assertEqual({held["file"] for held in self.FILES.values()}, {"receipt", "front_page", "every_zip"})

    def test_every_sentence_in_it_is_in_the_pages_copy_as_text(self):
        for name, held in self.FILES.items():
            for line in said_in(held):
                self.assertIn(line, self.TEXTS[name], f"{name}: {line[:70]}")
            # The line that says how to cite the page is the copy's too, set before its last line, the page's address.
            self.assertEqual(self.TEXTS[name].rstrip("\n").split("\n")[-2], f"How to cite: {held['cite']}", name)

    def test_its_source_is_the_pages_line_then_the_same_as_values(self):
        for name, held in self.FILES.items():
            source = held["source"]
            self.assertEqual(list(source), ["said", "records_through", "pulled", "license", "offenses_file", "calls_file", "corrections"], name)
            for sentence in re.split(r"(?<=\.) (?=[A-Z])", source["said"]):
                self.assertIn(sentence, self.TEXTS[name], name)
            self.assertEqual((source["pulled"], source["license"], source["corrections"]), ("2026-11-24", "CC BY", "https://sazips.com/corrections"), name)
            self.assertEqual(source["records_through"], f"{held['month']}-{months.days_in(held['month']):02d}", name)
            self.assertIn(WORDS.month_year(held["month"]).split()[0] + " " + str(months.days_in(held["month"])), source["said"], name)
            # A file read from one of the city's two files gives nothing for the other.
            calls = held.get("of") in ("police_calls", "kind_of_call")
            self.assertEqual((source["offenses_file"], source["calls_file"]),
                             (None, build.CALLS_DATASET) if calls else (build.DATASET, None), name)

    def test_a_reading_is_one_of_the_six_and_the_file_gives_the_words(self):
        for name, held in self.FILES.items():
            self.assertEqual(list(held["readings"]), list(data.READINGS), name)
            found = {value for at, value in leaves(held) if at.endswith("reading") or at.endswith("reading_last_month")}
            self.assertLessEqual(found, set(data.READINGS), name)
            self.assertTrue(found, name)

    def test_no_change_is_given_as_a_percent(self):
        for name, held in self.FILES.items():
            self.assertFalse([at for at, _ in leaves(held) if "percent" in at or "change" in at], name)

    def test_how_to_cite_each(self):
        cites = {name: held["cite"] for name, held in self.FILES.items()}
        offenses, calls = "Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY.", "Data: SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY."
        self.assertEqual(cites["receipt, crime"], f"SA Zips, zip 78216, reported crime, October 2026, https://sazips.com/78216/2026-10/offenses. {offenses}")
        self.assertEqual(cites["receipt, calls"], f"SA Zips, zip 78213, police calls, August 2026, https://sazips.com/78213/2026-08/calls. {calls}")
        self.assertEqual(cites["receipt, kind"], f"SA Zips, zip 78213, police calls, Shots fired or heard, September 2026, "
                                                 f"https://sazips.com/78213/2026-09/calls/shot-fired-heard. {calls}")
        self.assertEqual(cites["receipt, city"], f"SA Zips, the whole city, reported crime, November 2024, https://sazips.com/2024-11/offenses. {offenses}")
        self.assertEqual(cites["front"], f"SA Zips, October 2026, https://sazips.com/2026-10. {offenses}")
        self.assertEqual(cites["list"], f"SA Zips, every zip, October 2026, https://sazips.com/2026-10/zips. {offenses}")
        for name, held in self.FILES.items():       # each names its own page, and no blank is left in it
            self.assertIn(f", {held['page']}. Data: ", held["cite"], name)
            self.assertNotRegex(held["cite"], r"[{}]|None", name)


class AReceipt(unittest.TestCase):
    def test_the_four_kinds_have_the_same_names(self):
        names = [list(page["data"]) for page in RECEIPTS.values()]
        self.assertEqual(names[0], ["file", "version", "language", "zip", "month", "of", "kind_of_call", "page", "as_text", "summary", "cite", "source",
                                    "what_was_counted", "keep_in_mind", "rule", "readings", "count", "usual_low", "usual_high", "reading", "last_month",
                                    "by_month", "per_day", "what_drove_it", "police_reports", "records_at_the_city"])
        self.assertTrue(all(found == names[0] for found in names))

    def test_what_it_is_of(self):
        told = {name: (page["data"]["zip"], page["data"]["month"], page["data"]["of"], page["data"]["kind_of_call"]) for name, page in RECEIPTS.items()}
        self.assertEqual(told, {
            "crime": ("78216", "2026-10", "reported_crime", None),
            "calls": ("78213", "2026-08", "police_calls", None),
            "kind": ("78213", "2026-09", "kind_of_call", {"kind": "Shots fired or heard", "city_name": "Shot Fired/Heard", "started_by_officers": False}),
            "kind, by officers": ("78213", "2025-10", "kind_of_call",
                                  {"kind": "Crime plan, high visibility", "city_name": "Crime Plan - High Visibility", "started_by_officers": True}),
            "kind, new": ("78213", "2026-05", "kind_of_call", {"kind": "Automatic crash alert", "city_name": "Automatic Crash Alert", "started_by_officers": False}),
            "city": (None, "2024-11", "reported_crime", None),       # the whole city's has no zip
        })

    def test_its_summary_is_the_claim_and_why_it_is_a_flag(self):
        for name, page in RECEIPTS.items():
            self.assertEqual(page["data"]["summary"], [page["headline"], page["last"], *page["why"]], name)
        # A kind the zip first had inside the months shown says so, as the page does.
        self.assertIn("No call of this kind is on record here before January 2026.", RECEIPTS["kind, new"]["data"]["summary"])

    def test_the_count_its_range_and_the_month_before(self):
        held = RECEIPTS["crime"]["data"]
        self.assertEqual({key: held[key] for key in ("count", "usual_low", "usual_high", "reading")},
                         {"count": 411, "usual_low": 443, "usual_high": 583, "reading": "low"})
        self.assertEqual(held["last_month"], {"month": "2026-09", "count": 387, "usual_low": 429, "usual_high": 565, "side": "below"})
        city = RECEIPTS["city"]["data"]
        self.assertEqual((city["count"], city["usual_low"], city["usual_high"], city["reading"]), (11197, 12126, 13703, "low"))
        self.assertEqual(city["last_month"], {"month": "2024-10", "count": 12367, "usual_low": 12530, "usual_high": 14159, "side": "below"})
        for name, page in RECEIPTS.items():         # only a flag has a receipt
            self.assertIn(page["data"]["reading"], ("high", "low"), name)

    def test_the_fourteen_months_it_draws_each_with_its_days(self):
        held = RECEIPTS["crime"]["data"]
        self.assertEqual([row["month"] for row in held["by_month"]], months.span("2025-09", "2026-10"))
        self.assertEqual(held["by_month"][:2] + held["by_month"][-2:], [
            {"month": "2025-09", "count": 565, "days": 30}, {"month": "2025-10", "count": 496, "days": 31},
            {"month": "2026-09", "count": 387, "days": 30}, {"month": "2026-10", "count": 411, "days": 31}])
        for name, page in RECEIPTS.items():
            held, text = page["data"], page["text"]
            self.assertEqual(len(held["by_month"]), 14, name)
            self.assertEqual((held["by_month"][-1]["count"], held["by_month"][-2]["count"]), (held["count"], held["last_month"]["count"]), name)
            # The copy as text gives the 12 months of the usual range per day: the same months, counted and divided. A kind
            # with a handful of calls a month says its figures to more decimals (sentences.places_for), so it is left to its own tests.
            if name != "kind, new":
                for row in held["by_month"][:12]:
                    said = f"{WORDS.month_year(row['month'], short=True)} {row['count'] / row['days']:.1f}"
                    self.assertIn(said, text, f"{name}: {said}")

    def test_the_usual_range_and_the_average_per_day(self):
        self.assertEqual(RECEIPTS["crime"]["data"]["per_day"], {"usual_low": 14.29, "usual_high": 18.833, "average": 16.488})
        self.assertEqual(RECEIPTS["city"]["data"]["per_day"], {"usual_low": 404.194, "usual_high": 456.767, "average": 433.604})
        for name, page in RECEIPTS.items():
            held = page["data"]
            rates = [row["count"] / row["days"] for row in held["by_month"][:12]]
            self.assertAlmostEqual(held["per_day"]["usual_low"], min(rates), places=3, msg=name)
            self.assertAlmostEqual(held["per_day"]["usual_high"], max(rates), places=3, msg=name)
        # The receipt says "those months' average of 16.5 a day".
        self.assertIn("average of 16.5 a day", RECEIPTS["crime"]["data"]["summary"][2])

    def test_what_drove_a_zips_reported_crime_is_its_types(self):
        drove = RECEIPTS["crime"]["data"]["what_drove_it"]
        self.assertEqual(list(drove), ["said", "types"])
        self.assertEqual(drove["said"], ["Most of the drop is theft.", "Theft and vandalism were below their usual range in October.",
                                         "Both were below their usual range in September as well.", "Assault went the other way in October, above its usual range."])
        self.assertEqual(drove["types"][0], {"type": "Theft", "city_name": "Larceny/Theft Offenses", "count": 147, "usual_low": 179, "usual_high": 240, "reading": "low"})
        self.assertEqual([(row["type"], row["reading"]) for row in drove["types"]],
                         [("Theft", "low"), ("Vandalism", "low"), ("Drugs", "inside"), ("Vehicle theft", "inside"), ("Assault", "above")])
        # The page's rows, in the page's order, and the copy as text says the same of each.
        page = RECEIPTS["crime"]
        self.assertEqual([(row["type"], WORDS.number(row["count"])) for row in drove["types"]], [(row["name"], row["count"]) for row in page["types"]["rows"]])
        for row in drove["types"]:
            self.assertIn(f"{row['type']} {WORDS.number(row['count'])} (usual {WORDS.number(row['usual_low'])} to {WORDS.number(row['usual_high'])})", page["text"])
        self.assertEqual(len(RECEIPTS["city"]["data"]["what_drove_it"]["types"]), 13)

    def test_what_drove_a_zips_calls_is_its_kinds_with_the_ones_police_start_apart(self):
        page = RECEIPTS["calls"]
        drove = page["data"]["what_drove_it"]
        self.assertEqual(list(drove), ["said", "kinds", "started_by_officers"])
        self.assertEqual([(row["kind"], WORDS.number(row["count"])) for row in drove["kinds"]], [(row["name"], row["count"]) for row in page["types"]["rows"]])
        self.assertEqual([(row["kind"], row["count"]) for row in drove["started_by_officers"]],
                         [("Crime plan, high visibility", 0), ("On-site activity", 102), ("Traffic related", 135), ("Patrol-by", 46)])
        self.assertEqual(len(drove["kinds"]), 16)
        self.assertEqual(drove["kinds"][0], {"kind": "Shots fired or heard", "city_name": "Shot Fired/Heard", "count": 35, "usual_low": 49, "usual_high": 105, "reading": "below"})
        # The brief's sentence on the kinds outside their range, then what holds most of the change.
        self.assertEqual(drove["said"], [page["types"]["outside"], "No one kind of call accounts for most of the drop."])

    def test_a_kind_of_call_has_no_parts(self):
        for name in ("kind", "kind, by officers", "kind, new"):
            self.assertIsNone(RECEIPTS[name]["data"]["what_drove_it"], name)

    def test_only_a_zips_reported_crime_says_how_many_police_reports(self):
        self.assertEqual({name: page["data"]["police_reports"] for name, page in RECEIPTS.items()},
                         {"crime": 379, "calls": None, "kind": None, "kind, by officers": None, "kind, new": None, "city": None})
        self.assertIn("October's 411 offenses came from 379 reports, since one report can list several.", RECEIPTS["crime"]["data"]["what_was_counted"])

    def test_what_to_keep_in_mind_ends_on_the_ranking_line_worded_for_the_place(self):
        self.assertEqual(RECEIPTS["crime"]["data"]["keep_in_mind"], [
            "Fewer reports can mean less crime or less reporting. These figures cannot tell which.",
            "78216 holds the airport and a large mall, so its counts reflect visitors as much as residents.",
            "If the city later changes these records, this receipt changes with them, and the corrections log says so.",
            "This is not a ranking. Each zip is compared only with its own past."])
        self.assertEqual(RECEIPTS["city"]["data"]["keep_in_mind"][-1], "This is not a ranking. The city is compared only with its own past.")
        self.assertEqual(RECEIPTS["kind"]["data"]["keep_in_mind"][0], "A call is a request for police, not a confirmed crime.")
        for name, page in RECEIPTS.items():
            self.assertEqual(page["data"]["keep_in_mind"][:-1], page["mind"], name)

    def test_the_rule_is_worded_for_what_was_counted(self):
        self.assertTrue(RECEIPTS["crime"]["data"]["rule"].startswith("The rule: a zip is unusually high or unusually low when"))
        self.assertTrue(RECEIPTS["kind"]["data"]["rule"].startswith("The rule: a kind of call in a zip is unusually high or unusually low when"))
        self.assertTrue(RECEIPTS["city"]["data"]["rule"].startswith("The rule: the city's total is unusually high or unusually low when"))

    def test_it_opens_the_two_months_records_at_the_city(self):
        for name, page in RECEIPTS.items():
            self.assertEqual(page["data"]["records_at_the_city"], page["source"]["records"], name)
            self.assertTrue(page["data"]["records_at_the_city"].startswith("https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql="), name)


class AFrontPage(unittest.TestCase):
    def test_its_parts(self):
        held = FRONT["data"]
        self.assertEqual(list(held), ["file", "version", "language", "month", "page", "as_text", "summary", "cite", "source", "keep_in_mind", "readings",
                                      "methods", "zips_judged", "zips_flagged", "zips_outside_not_flagged", "city", "featured", "zips", "notes", "every_zip"])
        self.assertEqual((held["file"], held["month"], held["page"], held["methods"]), ("front_page", "2026-10", "https://sazips.com/2026-10", "https://sazips.com/methods"))
        for other in (QUIET_FRONT["data"], CITY_FRONT["data"]):
            self.assertEqual(list(other), list(held))

    def test_what_the_page_says_and_counts(self):
        held = FRONT["data"]
        self.assertEqual(held["summary"], ["48 of 51 zip codes had a normal October. Three didn't.",
                                           "Citywide there were 10,593 offenses reported, inside the usual range and down 9% from last October.",
                                           "The other 48 zip codes were not unusual. Nine of them were outside their usual range in October without being flagged. "
                                           "About eight are in any month, by chance."])
        self.assertEqual((held["zips_judged"], held["zips_flagged"], held["zips_outside_not_flagged"]), (51, 3, 9))
        ed = edition.build(OFFENSES, MONTH)
        self.assertEqual((held["zips_judged"], held["zips_flagged"], held["zips_outside_not_flagged"]), (len(ed.judged), len(ed.flagged), len(ed.outside)))
        self.assertEqual(held["keep_in_mind"], ["Each zip is judged against its own past year, never against other zips.", *WORDS.raw("ui.front.read_lines")])

    def test_the_citys_own_reading_which_this_page_says_once(self):
        self.assertEqual(FRONT["data"]["city"], {"count": 10593, "usual_low": 10409, "usual_high": 11969, "reading": "inside",
                                                 "same_month_last_year": 11587, "receipt": None})
        flagged = CITY_FRONT["data"]
        self.assertEqual(flagged["city"], {"count": 11197, "usual_low": 12126, "usual_high": 13703, "reading": "low",
                                           "same_month_last_year": 12604, "receipt": "https://sazips.com/2024-11/offenses"})
        self.assertIn("All three flagged zips were low along with the city.", flagged["summary"])

    def test_the_zips_it_lists_in_its_groups(self):
        zips = FRONT["data"]["zips"]
        self.assertEqual({name: [row["zip"] for row in rows] for name, rows in zips.items()},
                         {"unusually_high": ["78235"], "unusually_low": ["78216", "78240"], "no_longer_unusual": ["78217"], "outside_usual_range": []})
        self.assertEqual(zips["unusually_high"][0], {
            "zip": "78235", "patrol_area": "South patrol area", "count": 82, "usual_low": 22, "usual_high": 62, "reading": "high",
            "last_month": {"month": "2026-09", "count": 62, "usual_low": 22, "usual_high": 60, "side": "above"},
            "brief": "https://sazips.com/78235/2026-10", "receipt": "https://sazips.com/78235/2026-10/offenses"})
        # A zip that is no longer unusual says what it was last month.
        gone = zips["no_longer_unusual"][0]
        self.assertEqual((gone["reading"], gone["reading_last_month"], gone["receipt"]), ("inside", "low", None))
        # The copy as text has the same rows with the same counts.
        for row in (row for rows in zips.values() for row in rows):
            self.assertIn(f"{row['zip']}, {row['patrol_area']}: {WORDS.number(row['count'])} offenses.", test_copies.COPIES["front"])

    def test_a_month_with_flags_leads_into_one_receipt(self):
        self.assertEqual(FRONT["data"]["featured"], {"zip": "78216", "receipt": "https://sazips.com/78216/2026-10/offenses",
                                                     "said": "September and October were each lower than any of the twelve months before them, and well below their average."})
        self.assertIn(FRONT["data"]["featured"]["said"], test_copies.COPIES["front"])
        self.assertIsNone(QUIET_FRONT["data"]["featured"])

    def test_a_quiet_month_lists_the_zips_outside_their_range_under_the_pages_line(self):
        held = QUIET_FRONT["data"]
        self.assertEqual((held["zips_flagged"], held["zips_outside_not_flagged"]), (0, 6))
        self.assertEqual([row["zip"] for row in held["zips"]["outside_usual_range"]], ["78219", "78242", "78217", "78240", "78253", "78259"])     # above, then below
        self.assertEqual([row["reading"] for row in held["zips"]["outside_usual_range"]], ["above", "above", "below", "below", "below", "below"])
        self.assertEqual(held["notes"], {"outside_usual_range": WORDS.raw("front.outside.note")})
        # In a month with a flag the page counts them and does not list them, and the file does the same.
        self.assertEqual((FRONT["data"]["zips"]["outside_usual_range"], FRONT["data"]["notes"]), ([], {}))

    def test_it_points_to_the_list_of_every_zip_and_its_copies(self):
        self.assertEqual(FRONT["data"]["every_zip"], {"page": "https://sazips.com/2026-10/zips", "as_text": "https://sazips.com/2026-10/zips.txt",
                                                      "data": "https://sazips.com/2026-10/zips.json"})

    def test_a_zip_with_no_brief_has_none_named(self):
        held = test_copies.front(QUIET, briefed=["78219"])["data"]
        self.assertEqual([row["brief"] for row in held["zips"]["outside_usual_range"]], ["https://sazips.com/78219/2026-08", None, None, None, None, None])


class TheListOfEveryZip(unittest.TestCase):
    def test_its_parts(self):
        held = LIST["data"]
        self.assertEqual(list(held), ["file", "version", "language", "month", "page", "as_text", "summary", "cite", "source", "keep_in_mind", "readings",
                                      "methods", "zips", "notes"])
        self.assertEqual((held["file"], held["page"]), ("every_zip", "https://sazips.com/2026-10/zips"))
        self.assertEqual(held["summary"], ["48 of 51 zip codes had a normal October. Three didn't.",
                                           "Every zip's October count, its usual range and its reading are in one list, each with a link to the city's records."])
        self.assertEqual(held["keep_in_mind"], WORDS.raw("ui.front.read_lines"))

    def test_every_zip_once_under_its_reading_in_the_order_of_its_number(self):
        ed, zips = edition.build(OFFENSES, MONTH), LIST["data"]["zips"]
        self.assertEqual(list(zips), ["unusually_high", "unusually_low", "outside_usual_range", "inside_usual_range", "too_few_to_judge"])
        self.assertEqual({name: len(rows) for name, rows in zips.items()},
                         {"unusually_high": 1, "unusually_low": 2, "outside_usual_range": 9, "inside_usual_range": 39, "too_few_to_judge": 16})
        listed = [row["zip"] for rows in zips.values() for row in rows]
        self.assertEqual(sorted(listed), sorted(ed.zips))
        self.assertEqual(len(listed), len(set(listed)))
        for name, rows in zips.items():
            for row in rows:
                self.assertEqual(row["reading"], ed.zips[row["zip"]].status, row["zip"])
                self.assertEqual((row["count"], row["usual_low"], row["usual_high"]),
                                 (ed.zips[row["zip"]].this.count, ed.zips[row["zip"]].this.usual_low, ed.zips[row["zip"]].this.usual_high), row["zip"])
        # Never by count, which would be a ranking. Outside its range: above first, then below, each by number.
        for name in ("inside_usual_range", "too_few_to_judge"):
            self.assertEqual([row["zip"] for row in zips[name]], sorted(row["zip"] for row in zips[name]), name)
        self.assertEqual([row["zip"] for row in zips["outside_usual_range"]], ["78205", "78213", "78221", "78222", "78223", "78226", "78227", "78230", "78249"])
        self.assertEqual([row["reading"] for row in zips["outside_usual_range"]], ["above"] + ["below"] * 8)

    def test_a_row_gives_every_address_its_row_on_the_page_opens(self):
        zips = LIST["data"]["zips"]
        flagged = zips["unusually_high"][0]
        self.assertEqual((flagged["brief"], flagged["receipt"], flagged["records_at_the_city"]),
                         ("https://sazips.com/78235/2026-10", "https://sazips.com/78235/2026-10/offenses", build.records_address("78235", MONTH, MONTH)))
        rows = [row for rows in zips.values() for row in rows]
        for row in rows:
            self.assertEqual(row["receipt"] is not None, row["reading"] in ("high", "low"), row["zip"])
            self.assertEqual(row["records_at_the_city"] is None, row["count"] == 0, row["zip"])       # a month with none on file has nothing to open
        self.assertEqual(zips["too_few_to_judge"][0]["zip"], "78206")
        self.assertEqual((zips["too_few_to_judge"][0]["count"], zips["too_few_to_judge"][0]["records_at_the_city"]), (0, None))
        # The same addresses the copy as text gives, zip by zip.
        copy = test_copies.COPIES["zips"]
        self.assertEqual(sorted(re.findall(r"Its brief: (\S+)", copy)), sorted(row["brief"] for row in rows))
        self.assertEqual(sorted(re.findall(r"The city's records: (\S+)", copy)), sorted(row["records_at_the_city"] for row in rows if row["records_at_the_city"]))

    def test_the_line_over_a_group_stays_with_its_group(self):
        self.assertEqual(LIST["data"]["notes"], {"outside_usual_range": WORDS.raw("front.outside.note"), "too_few_to_judge": WORDS.raw("ui.brief.read.few")})
        quiet = test_copies.every_zip(QUIET)["data"]
        self.assertEqual((quiet["zips"]["unusually_high"], quiet["zips"]["unusually_low"]), ([], []))
        self.assertEqual(list(quiet["zips"]), list(LIST["data"]["zips"]))        # a group with no zip is still there, empty

    def test_a_group_with_no_zip_keeps_no_line(self):
        # No month on file has an empty group with a line over it, and one day a month will. The page draws no such
        # group, so its line would be words the page does not show.
        ed, at = edition.build(OFFENSES, MONTH), {**build.site_addresses(f"{MONTH}/zips"), "offenses_file": build.DATASET}
        rows = {**LIST["data"]["zips"], "outside_usual_range": []}
        held = data.every_zip(WORDS, sentences.front_page(WORDS, ed), rows, {"outside_usual_range": "a line", "too_few_to_judge": "another"},
                              at, MONTH, "2026-10-31", test_copies.PULLED)
        self.assertEqual(held["notes"], {"too_few_to_judge": "another"})
        self.assertEqual(held["zips"]["outside_usual_range"], [])

    def test_a_zip_with_no_brief_has_none_named(self):
        held = test_copies.every_zip(briefed=test_copies.BRIEFED)["data"]
        self.assertEqual(sorted(row["zip"] for rows in held["zips"].values() for row in rows if row["brief"]), ["78213", "78239"])


class TheSite(unittest.TestCase):
    LINK = re.compile(r'<link rel="alternate" type="application/json" href="([^"]+)">')

    def test_each_is_written_beside_its_page_and_the_page_links_it(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            written = build.build_front(test_site.OFFENSES_PATH, test_site.AREAS_PATH, MONTH, test_copies.PULLED, out, latest=True,
                                        types_path=test_site.TYPES_PATH, reports_path=test_site.REPORTS_PATH)
            files = sorted(path.relative_to(out).as_posix() for path in written if path.suffix == ".json")
            flagged = sorted(f"{zip_code}/2026-10/offenses.json" for zip_code in ("78216", "78235", "78240"))
            self.assertEqual(files, sorted(["2026-10.json", "2026-10/zips.json", *flagged]))
            for file in files:
                page = file.removesuffix(".json")
                link = self.LINK.findall((out / page / "index.html").read_text())
                self.assertEqual(len(link), 1, page)
                self.assertEqual((out / page / link[0]).resolve(), (out / file).resolve(), page)
                held = json.loads((out / file).read_text(encoding="utf-8"))
                self.assertEqual((held["page"], held["as_text"]), (f"{SITE}/{page}", f"{SITE}/{page}.txt"), page)
                self.assertTrue((out / f"{page}.txt").is_file(), page)
            # The site's first page is the newest month's front page, and links that month's file.
            self.assertEqual(self.LINK.findall((out / "index.html").read_text()), ["2026-10.json"])
            self.assertEqual((out / "2026-10.json").read_text(encoding="utf-8"), data.dumps(FRONT["data"]))
            # Every address the front page's file gives on this site opens a page or a file of it, where the build wrote
            # the zip's brief. These tests' site has no brief, so only the receipts, the list and the site's pages.
            held = json.loads((out / "2026-10.json").read_text(encoding="utf-8"))
            for address in [held["every_zip"]["page"], held["every_zip"]["as_text"], held["every_zip"]["data"], held["featured"]["receipt"],
                            *[row["receipt"] for rows in held["zips"].values() for row in rows if row["receipt"]]]:
                at = out / address.removeprefix(SITE + "/")
                self.assertTrue(at.is_file() or (at / "index.html").is_file(), address)

    def test_the_sites_four_pages_link_a_copy_as_text_and_no_data_file(self):
        # The owner's choice of December 4, 2026. A data file holds a page's readings as numbers, and the methods page,
        # the questions page, the About page and the corrections log state none.
        for name in ("methods", "questions", "about", "corrections"):
            context, render, _, at = test_copies.PAGES[name]
            page = render(context)
            self.assertEqual(re.findall(r'<link rel="alternate" type="([^"]+)" href="([^"]+)">', page), [("text/plain", f"../{at}.txt")], name)
            self.assertNotIn("data_href", context, name)
            self.assertNotIn(".json", page, name)

    def test_a_month_with_the_city_flagged_writes_the_citys_file_too(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            written = build.build_front(test_site.OFFENSES_PATH, test_site.AREAS_PATH, "2024-11", test_copies.PULLED, out, types_path=test_site.TYPES_PATH,
                                        reports_path=test_site.REPORTS_PATH, city_types_path=test_city_receipt.CITY_TYPES_PATH)
            self.assertIn(out / "2024-11/offenses.json", written)
            self.assertEqual((out / "2024-11/offenses.json").read_text(encoding="utf-8"), data.dumps(RECEIPTS["city"]["data"]))
            link = self.LINK.findall((out / "2024-11/offenses/index.html").read_text())
            self.assertEqual([(out / "2024-11/offenses" / href).resolve() for href in link], [(out / "2024-11/offenses.json").resolve()])
            # The front page's own file names the receipt, and the address opens.
            held = json.loads((out / "2024-11.json").read_text(encoding="utf-8"))
            self.assertEqual(held["city"]["receipt"], f"{SITE}/2024-11/offenses")
            self.assertTrue((out / "2024-11/offenses/index.html").is_file())

    def test_the_receipts_written_with_a_brief_have_theirs(self):
        self.assertEqual(self.LINK.findall(build.render_receipt(RECEIPTS["calls"])), ["../calls.json"])
        self.assertEqual(self.LINK.findall(build.render_receipt(RECEIPTS["kind"])), ["../shot-fired-heard.json"])
        self.assertEqual(self.LINK.findall(build.render_receipt(RECEIPTS["city"])), ["../offenses.json"])
        self.assertEqual(self.LINK.findall(build.render_receipt(RECEIPTS["crime"])), ["../offenses.json"])


if __name__ == "__main__":
    unittest.main()
