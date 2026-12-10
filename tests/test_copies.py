"""The copy as plain text beside each page that is not a brief or a receipt (sazips/site/copies.py).

A copy is the page's own words in the page's own order, every list whole, with each link's address after its label.
It adds a title, the page's address and "Its brief" in a row of a list, and nothing else: the tests below hold every
other run of words in a copy to being on its page, and every fixed word a page shows to being in its copy but for the
ones that work a control or head a picture.
"""

import html
import json
import re
import tempfile
import unittest
from pathlib import Path

from sazips import areas, corrections, counts, edition, rules, sentences
from sazips.site import build, copies
from tests.test_corrections import note, verdict
from tests.test_methods import TABLES

FIXTURES = Path(__file__).parent / "fixtures"
OFFENSES_PATH = FIXTURES / "counts-2026-11-25" / "offenses.csv"
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
OFFENSES, AREAS = counts.load(OFFENSES_PATH), areas.load(AREAS_PATH)
WORDS = sentences.Words.load("en")
MONTH, QUIET, PULLED = "2026-10", "2026-08", "2026-11-24"
BRIEFED = ("78213", "78239")        # the two zips with pinned call tables stand for the zips with a brief
SITE = "https://sazips.com"

# The mockup's sample of a city revision, as a note, and a pull that matched: the log with two entries.
SAMPLE = note(pulled="2026-11-12", tables={
    "offenses.csv": (30, ["2026-08", "2026-09"]), "calls.csv": (8, ["2026-09"]), "offense-types.csv": (41, ["2026-08"]), "reports.csv": (29, ["2026-08"]),
    "call-kinds.csv": (12, ["2026-09"]), "waits.csv": (48, ["2026-09"]), "outcomes.csv": (22, ["2026-09"])},
    verdicts=[verdict("2026-09", corrections.CRIME, "78217", "", True, ("low", 221, 234, 303), ("below", 221, 234, 303)),
              verdict("2026-08", corrections.CRIME, "78217", "", False, ("below", 233, 234, 303), ("inside", 234, 234, 303))])
ENTRIES = [corrections.entry(SAMPLE, "2026-11-12.csv"), corrections.entry(note(pulled="2026-12-08"))]
# And the mockup's samples of the two kinds written by hand, a rule change and a correction, beside that city revision.
BY_HAND = [ENTRIES[0], *corrections.written(Path(__file__).parent / "fixtures" / "entries")]


def front(month=MONTH, **given) -> dict:
    return build.front_context(OFFENSES, AREAS, month, PULLED, WORDS, **given)


def every_zip(month=MONTH, **given) -> dict:
    return build.zips_context(OFFENSES, AREAS, month, PULLED, WORDS, **given)


# Each page as its template is given it, how the page is drawn, how its copy is made, and where the page sits.
PAGES = {
    "front": (front(), build.render_front, copies.front, MONTH),
    "front, a quiet month": (front(QUIET), build.render_front, copies.front, QUIET),
    "front, the city flagged": (front("2024-11"), build.render_front, copies.front, "2024-11"),
    "zips": (every_zip(), build.render_zips, copies.zips, f"{MONTH}/zips"),
    "zips, a quiet month": (every_zip(QUIET), build.render_zips, copies.zips, f"{QUIET}/zips"),
    "methods": (build.methods_context(TABLES, MONTH, PULLED, WORDS), build.render_methods, copies.methods, "methods"),
    "questions": (build.questions_context(TABLES, MONTH, PULLED, WORDS, BRIEFED), build.render_questions, copies.questions, "questions"),
    "about": (build.about_context(MONTH, PULLED, WORDS), build.render_about, copies.about, "about"),
    "corrections": (build.corrections_context(OFFENSES, MONTH, PULLED, WORDS), build.render_corrections, copies.corrections, "corrections"),
    "corrections, two entries": (build.corrections_context(OFFENSES, MONTH, PULLED, WORDS, entries=ENTRIES), build.render_corrections, copies.corrections, "corrections"),
    "corrections, all three kinds": (build.corrections_context(OFFENSES, MONTH, PULLED, WORDS, entries=BY_HAND), build.render_corrections, copies.corrections, "corrections"),
}
COPIES = {name: make(context, SITE, at) for name, (context, _, make, at) in PAGES.items()}

ADDRESS = re.compile(r"https?://\S+")
OWN = WORDS.raw("ui.copy")


def tokens(text: str) -> str:
    """The words of a text and nothing between them, so that a run of words can be looked for whatever divides it."""
    return " " + " ".join(re.findall(r"[A-Za-z0-9%$'\-/&]+", text)) + " "


def shown(page: str) -> str:
    """Every word a reader of the page sees, or hears read in place of a picture, in order."""
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", page[page.index("<body"):], flags=re.S)
    body = body.replace("<wbr>", "")       # where a line may break inside a word: it adds no space, and "Drug/Narcotics" is one word
    return tokens(html.unescape(re.sub(r"<[^>]+>", " ", body)))


def runs(copy: str) -> list:
    """The runs of words in a copy that should be the page's: the copy without its own three lines, its addresses and
    its name for a zip's brief, cut wherever the copy's punctuation sets a label before what it labels."""
    lines = copy.rstrip("\n").split("\n")[1:-2]
    brief = OWN["brief"].format(address="").strip()
    found = []
    for line in lines:
        line = ADDRESS.sub(" ", line).replace(brief, " ")
        # A row says its count with its noun, "82 offenses.", where the page shows the count alone under what the page counts.
        line = re.sub(r"(\d) offenses?(?=\.| \()", r"\1", line)
        found += [run for run in re.split(r"[.?!:|]\s+|[.?!:]$", line) if run.strip()]
    return found


class EveryCopy(unittest.TestCase):
    def test_it_opens_with_its_title_and_ends_with_the_pages_address(self):
        titles = {"front": "SA Zips front page · October 2026", "front, a quiet month": "SA Zips front page · August 2026",
                  "front, the city flagged": "SA Zips front page · November 2024", "zips": "SA Zips list of every zip · October 2026",
                  "zips, a quiet month": "SA Zips list of every zip · August 2026", "methods": "SA Zips methods",
                  "questions": "SA Zips questions and answers", "about": "About SA Zips", "corrections": "SA Zips corrections log",
                  "corrections, two entries": "SA Zips corrections log", "corrections, all three kinds": "SA Zips corrections log"}
        for name, copy in COPIES.items():
            lines = copy.split("\n")
            self.assertEqual((lines[0], lines[1]), (titles[name], ""), name)
            self.assertEqual(lines[-2:], [f"This page: {SITE}/{PAGES[name][3]}", ""], name)
            self.assertEqual((lines[-4], lines[-3][:13]), ("", "How to cite: "), name)        # how to cite it, then where it is

    def test_it_says_how_to_cite_the_page(self):
        # The spec asks it of every copy ("Agent access"). A front page's and a list's are their data files' own lines.
        both = "Data: SAPD Offenses and SAPD Calls for Service, Open Data SA, City of San Antonio, CC BY."
        offenses = "Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY."
        cites = {name: copy.split("\n")[-3].removeprefix("How to cite: ") for name, copy in COPIES.items()}
        self.assertEqual(cites["front"], f"SA Zips, October 2026, https://sazips.com/2026-10. {offenses}")
        self.assertEqual(cites["front, a quiet month"], f"SA Zips, August 2026, https://sazips.com/2026-08. {offenses}")
        self.assertEqual(cites["zips"], f"SA Zips, every zip, October 2026, https://sazips.com/2026-10/zips. {offenses}")
        # The site's four pages are written with the newest edition, and are cited by its month.
        self.assertEqual(cites["methods"], f"SA Zips, methods, October 2026, https://sazips.com/methods. {both}")
        self.assertEqual(cites["questions"], f"SA Zips, questions and answers, October 2026, https://sazips.com/questions. {both}")
        self.assertEqual(cites["corrections"], f"SA Zips, corrections log, October 2026, https://sazips.com/corrections. {both}")
        self.assertEqual(cites["about"], "SA Zips, About, October 2026, https://sazips.com/about.")      # it states no figure
        for name, (context, _, _, at) in PAGES.items():
            self.assertEqual(cites[name], context["cite"], name)
            self.assertIn(f", {SITE}/{at}.", cites[name], name)                # the address it cites is the copy's last line
            self.assertNotRegex(cites[name], r"[{}]|None", name)
            if name.split(",")[0] in ("front", "zips"):
                self.assertEqual(cites[name], context["data"]["cite"], name)

    def test_it_is_dated_and_names_its_source_before_its_address(self):
        # Every page is dated, and so is every copy: the last day its records cover, the day they were pulled, then the source.
        ui = WORDS.raw("ui")
        for name, (context, _, _, _) in PAGES.items():
            dated, source, blank = COPIES[name].split("\n")[-6:-3]
            self.assertEqual(dated, " ".join(context["dates"]), name)
            self.assertRegex(dated, r"^Records through \w+ \d+, \d{4}, as pulled from the city's files on November 24, 2026\. If the city later changes", name)
            page = name.split(",")[0]
            self.assertEqual(source, ui["zips"]["source"] if page in ("front", "zips") else ui[page]["foot"]["source"], name)
            self.assertEqual(blank, "", name)
        self.assertEqual(COPIES["zips"].split("\n")[-6], "Records through October 31, 2026, as pulled from the city's files on November 24, 2026. "
                                                          "If the city later changes a number shown here, the corrections log says so.")

    def test_nothing_is_left_unfilled_and_no_markup_comes_through(self):
        for name, copy in COPIES.items():
            # "None of these is flagged" is the front page's own sentence. Any other "None" is a blank a line was filled with.
            self.assertNotRegex(copy, r"[{}<>]|\bNone\b(?! of these is flagged)|Undefined|&[a-z]+;|&#", name)
            self.assertNotIn("\n\n\n", copy, name)
            self.assertFalse(any(line != line.strip() for line in copy.split("\n")), name)

    def test_every_address_is_whole(self):
        # A page writes a link from where it sits, "../methods". A copy is read anywhere, so each address names its site.
        ours = re.compile(r"https://sazips\.com/(\d{4}-\d{2}(/zips|/offenses)?|\d{5}/\d{4}-\d{2}(/offenses)?|methods|about|questions|corrections(/[\d-]+\.csv)?)$")
        theirs = ("https://data.sanantonio.gov/", "https://www.sa.gov/")
        for name, copy in COPIES.items():
            self.assertNotIn("../", copy, name)
            lines = copy.split("\n")
            # The line that says how to cite the page sets a full stop after the page's address, which is the last line's.
            self.assertEqual(ADDRESS.findall(lines[-3]), ADDRESS.findall(lines[-2] + "."), name)
            for address in ADDRESS.findall("\n".join(lines[:-3] + lines[-2:])):
                self.assertTrue(ours.match(address) or address.startswith(theirs) or (address == build.CODE and name in ("methods", "about")), f"{name}: {address}")

    def test_every_word_but_its_own_is_on_the_page(self):
        for name, (context, render, _, _) in PAGES.items():
            page = shown(render(context))
            for run in runs(COPIES[name]):
                self.assertIn(tokens(run), page, f"{name}: the copy says {run!r} and the page does not")

    def test_its_own_words_are_these(self):
        # A title, how to cite the page, the page's address and a zip's brief. Everything else under `ui.copy` is punctuation.
        said = lambda value: re.sub(r"\{[a-z_]+\}", "", value)
        words_in = {key: re.findall(r"[A-Za-z]+", said(value)) for key, value in OWN.items() if isinstance(value, str)}
        self.assertEqual({key: found for key, found in words_in.items() if found},
                         {"address": ["This", "page"], "cite": ["How", "to", "cite"], "brief": ["Its", "brief"]})
        self.assertEqual(OWN["title"], {"front": "SA Zips front page · {month}", "zips": "SA Zips list of every zip · {month}", "methods": "SA Zips methods",
                                        "questions": "SA Zips questions and answers", "about": "About SA Zips", "corrections": "SA Zips corrections log"})

    def test_a_link_that_does_not_start_at_the_top_of_the_site_is_refused(self):
        k = copies.Copy({"ui": WORDS.raw("ui"), "root": "../"}, SITE, "methods")
        self.assertEqual(k.address("../78216/2026-10/offenses"), "https://sazips.com/78216/2026-10/offenses")
        self.assertEqual(k.address("https://data.sanantonio.gov/"), "https://data.sanantonio.gov/")
        self.assertEqual(k.address("mailto:contact@sazips.com"), "mailto:contact@sazips.com")
        with self.assertRaisesRegex(ValueError, "does not start at the top of the site"):
            k.address("methods")


class EveryFixedWordAPageShows(unittest.TestCase):
    """The four pages of fixed words. What a copy leaves out works a control or heads a picture, and is named here."""

    LEFT_OUT = {
        "methods": {"title", "kicker", "on_this_page", "judged.receipt", "judged.brief", "foot.current", "check.code"} | {
            f"contents.{key}" for key in WORDS.raw("ui.methods.contents")},
        "questions": {"title", "kicker", "foot.current"},
        "about": {"title", "kicker", "foot.current", "what.code"},
        "corrections": {"title", "kicker", "foot.current", "empty", "works.receipt"},
        # The front page's words serve the list of every zip too. What a copy of either leaves out: the two controls, the
        # map's legend, the line that sends a reader to the zip box, and the page's last line, which credits the map.
        "front": {"month", "find", "find_example", "go", "kicker", "legend_high", "legend_low", "legend_normal", "legend_few", "legend_inside",
                  "pick", "current", "source"},
    }
    FIXED = {"methods": "methods", "questions": "questions", "about": "about", "corrections": "corrections",
             "front": "front", "front, a quiet month": "front", "zips": "front", "zips, a quiet month": "front"}

    def leaves(self, table: dict, at: str = "") -> dict:
        found = {}
        for key, value in table.items():
            if isinstance(value, dict):
                found.update(self.leaves(value, f"{at}{key}."))
            elif isinstance(value, str):
                found[at + key] = value
        return found

    def test_is_in_its_copy(self):
        for name, table in self.FIXED.items():
            context, render, _, _ = PAGES[name]
            page, copy = shown(render(context)), tokens(COPIES[name])
            for key, value in self.leaves(WORDS.raw(f"ui.{table}")).items():
                if "{" in value or key in self.LEFT_OUT[table] or tokens(value) not in page:
                    continue
                self.assertIn(tokens(value), copy, f"{name}: ui.{table}.{key}")

    def test_what_is_left_out_is_on_the_page_or_not_yet_in_use(self):
        # A name in the list above that the strings file no longer has would hide nothing, and would be a list gone stale.
        for name, keys in self.LEFT_OUT.items():
            self.assertLessEqual(keys, set(self.leaves(WORDS.raw(f"ui.{name}"))), name)

    def test_the_methods_copy_has_every_name_and_the_page_folds_them(self):
        copy = COPIES["methods"]
        self.assertEqual(copy.count(" | "), 3 + 3 + 24 + 142)       # a heading over each of three tables: how calls end, offenses, calls
        self.assertIn("\nTheft | Larceny/Theft Offenses\n", copy)
        self.assertIn("\nWrong-way driver | Wrong Way Driver\n", copy)
        self.assertNotIn("Show all", copy)

    def test_the_other_cities_are_named_after_the_line_that_counts_them(self):
        self.assertIn("\nOther cities: Sixteen other cities touch these zips, and their police records are not in the city's files. "
                      "Alamo Heights, Balcones Heights, Castle Hills, ", COPIES["methods"])
        self.assertIn(" Terrell Hills, Universal City and Windcrest.\nLand outside any city: ", COPIES["methods"])

    def test_a_line_two_labels_share_on_the_page_is_said_under_each(self):
        rule = WORDS.raw("ui.methods.judged.flagged")
        self.assertIn(f"\nUnusually high: {rule}\nUnusually low: {rule}\n", COPIES["methods"])

    def test_a_worked_example_is_headed_by_its_zip_and_reading_and_opens_what_the_page_opens(self):
        self.assertIn("\nTwo examples from October\n78216, Unusually low: The 12 months before September ran from", COPIES["methods"])
        self.assertIn("so the zip is flagged. See its receipt: https://sazips.com/78216/2026-10/offenses\n", COPIES["methods"])
        self.assertIn("so it is not flagged. See its brief: https://sazips.com/78227/2026-10\n", COPIES["methods"])

    def test_each_question_is_numbered_and_its_link_follows_its_answer(self):
        copy = COPIES["questions"]
        asked = PAGES["questions"][0]["asked"]
        self.assertEqual(re.findall(r"^(\d)\. ", copy, flags=re.M), [str(n) for n in range(1, len(asked) + 1)])
        self.assertIn("\n\n7. How can I check a number myself?\nEvery number that is unusually high or low has a \"How we know\" link.", copy)
        self.assertIn("\nSee a receipt: 78216: https://sazips.com/78216/2026-10/offenses\n", copy)
        self.assertIn("\nSee an example: 78239: https://sazips.com/78239/2026-10\n", copy)

    def test_the_about_copy_names_the_maker_and_gives_the_projects_address(self):
        copy = COPIES["about"]
        self.assertIn("\nSA Zips is made by Chris Zoller, a software developer in San Antonio. He built it because", copy)
        self.assertEqual(copy.count("Chris Zoller"), 1)       # his name, and no address of his own after it
        self.assertIn("\nWrite to contact@sazips.com. Ideas for making this more useful are welcome.", copy)
        self.assertEqual(re.findall(r"[\w.]+@[\w.]+\w", copy), ["contact@sazips.com"])     # the project's address and no other

    def test_the_empty_log_says_so_and_an_entry_gives_every_count_and_reading(self):
        self.assertIn("\n\nNo entries yet. Nothing published here has changed.\n\n", COPIES["corrections"])
        copy = COPIES["corrections, two entries"]
        self.assertNotIn("No entries yet", copy)
        # Newest first, each month headed with how many entries it holds.
        self.assertLess(copy.index("\nDecember 2026: 1\n"), copy.index("\nNovember 2026: 1\n"))
        self.assertIn("\nDecember 8, 2026: City revision\nNo published figure changed: The December pull matches every figure published here.\n", copy)
        self.assertIn("\n".join([
            "", "November 12, 2026: City revision",
            "38 published figures changed: The November pull differs from 38 figures published here, for August and September.",
            "Monthly counts of offenses reported: 30", "Monthly counts of calls: 8", "Other counts: 152",
            "Types of offense, police reports, kinds of call, waits and how calls ended.", "Two readings changed",
            "78217: Reported crime, September 2026. Published 221, Unusually low, usual 234 to 303. Now 221, Below its usual range, usual 234 to 303.",
            "78217: Reported crime, August 2026. Published 233, Below its usual range, usual 234 to 303. Now 234, Inside its usual range, usual 234 to 303.",
            "All 190 changes, as a data file: https://sazips.com/corrections/2026-11-12.csv", ""]), copy)


class NoEnglishPage(unittest.TestCase):
    def test_says_it_is_a_translation(self):
        """What a translated page says of itself is in the English strings file, as the original each translation is written from. No English
        page shows it, and no copy as text carries it."""
        own = WORDS.raw("ui.translation")
        words = [tokens(text) for text in (own["line"], own["report"], own["about"]["term"], own["about"]["text"])]
        self.assertEqual(len(PAGES), 11)
        for name, (context, render, _, _) in PAGES.items():
            page, copy = shown(render(context)), tokens(COPIES[name])
            for text in words:
                self.assertNotIn(text, page, name)
                self.assertNotIn(text, copy, name)


class TheFrontPage(unittest.TestCase):
    def test_a_month_with_flags(self):
        self.assertEqual(COPIES["front"].split("\n"), [
            "SA Zips front page · October 2026", "",
            "48 of 51 zip codes had a normal October. Three didn't. Citywide there were 10,593 offenses reported, inside the usual range and down 9% from last October.",
            "Each zip is judged against its own past year, never against other zips.", "",
            "Unusually high: 1",
            "78235, South patrol area: 82 offenses. Usual range 22 to 62. September was above its range too. How we know: https://sazips.com/78235/2026-10/offenses", "",
            "Unusually low: 2",
            "78216, North patrol area: 411 offenses. Usual range 443 to 583. September was below its range too. How we know: https://sazips.com/78216/2026-10/offenses",
            "78240, Northwest patrol area: 247 offenses. Usual range 269 to 334. September was below its range too. How we know: https://sazips.com/78240/2026-10/offenses", "",
            "No longer unusual: 1",
            "78217, North patrol area: 240 offenses. Usual range 233 to 303. Unusually low in September, back inside in October. Its brief: https://sazips.com/78217/2026-10", "",
            "How we know · 78216: September and October were each lower than any of the twelve months before them, and well below their average. "
            "See the full receipt: https://sazips.com/78216/2026-10/offenses", "",
            "Everything else: The other 48 zip codes were not unusual. Nine of them were outside their usual range in October without being flagged. "
            "About eight are in any month, by chance. See all 51 zips: https://sazips.com/2026-10/zips", "",
            "How to read this: A flag means the zip was outside its own usual range two months running, by a wide margin both times. "
            "It is a reason to look closer, not a verdict. Small zips can jump on a handful of reports. "
            "Counts are offenses reported to San Antonio police. Months are compared per day.",
            "Records through October 31, 2026, as pulled from the city's files on November 24, 2026. If the city later changes a number shown here, the corrections log says so.",
            "This is not a ranking. Source: SAPD Offenses, Open Data SA, CC BY. Independent, not affiliated with the City of San Antonio.", "",
            "How to cite: SA Zips, October 2026, https://sazips.com/2026-10. Data: SAPD Offenses, Open Data SA, City of San Antonio, CC BY.",
            "This page: https://sazips.com/2026-10", ""])

    def test_a_quiet_month_lists_the_zips_outside_their_range_and_its_box_opens_the_list(self):
        copy = COPIES["front, a quiet month"]
        self.assertIn("\n".join([
            "", "Outside its range in August: 6",
            "None of these is flagged. About eight zips land outside their usual range in any month by chance. A zip is flagged only when it is well outside two months running.",
            "78219, East patrol area: 146 offenses. Above its usual range of 105 to 145. Its brief: https://sazips.com/78219/2026-08"]), copy)
        self.assertIn("\nHow we know · all 51 zips: Every zip's August count, its usual range and its reading are in one list, each with a link to the city's records. "
                      "See all 51 zips: https://sazips.com/2026-08/zips\n", copy)
        # The box is the month's one link to the list, as on the page: "Everything else" does not give it again.
        self.assertIn("\nEverything else: The other 45 zip codes were inside their usual range.\n", copy)
        self.assertEqual(copy.count("https://sazips.com/2026-08/zips"), 1)

    def test_the_citys_flag_carries_its_receipts_address(self):
        lead = COPIES["front, the city flagged"].split("\n")[2]
        self.assertTrue(lead.endswith("How we know: https://sazips.com/2024-11/offenses"), lead)
        self.assertIn("Citywide there were 11,197 offenses reported, unusually low against a usual 12,126 to 13,703", lead)
        self.assertNotIn("How we know: https://sazips.com/2026-10/offenses", COPIES["front"])       # October's city is inside its range

    def test_a_row_names_a_brief_only_where_the_site_has_one(self):
        copy = copies.front(front(QUIET, briefed=["78219"]), SITE, QUIET)
        self.assertIn("Above its usual range of 105 to 145. Its brief: https://sazips.com/78219/2026-08\n", copy)
        self.assertIn("\n78242, South patrol area: 236 offenses. Above its usual range of 160 to 216.\n", copy)

    def test_it_draws_no_map_so_it_credits_none(self):
        # The page's own last line credits the Census for the map's shapes. The copy ends as the list of every zip does.
        self.assertIn("Map shapes", WORDS.raw("ui.front.source"))
        for name in ("front", "front, a quiet month", "zips"):
            self.assertNotIn("Map", COPIES[name], name)
            self.assertIn("\n" + WORDS.raw("ui.zips.source") + "\n", COPIES[name], name)


class TheListOfEveryZip(unittest.TestCase):
    def test_every_zip_is_there_once_under_its_reading_in_the_order_of_its_number(self):
        ed, copy = edition.build(OFFENSES, MONTH), COPIES["zips"]
        rows = re.findall(r"^(\d{5})(?:, [^:]+)?: ", copy, flags=re.M)
        self.assertEqual(sorted(rows), sorted(ed.zips))
        self.assertEqual(len(rows), len(set(rows)))
        headed = re.findall(r"^([A-Z][^:\n]+): (\d+)$", copy, flags=re.M)
        self.assertEqual(headed, [("Unusually high", "1"), ("Unusually low", "2"), ("Outside its range in October", "9"),
                                  ("Inside its usual range", str(len(ed.zips) - 12 - sum(v.status == rules.FEW for v in ed.zips.values()))),
                                  ("Too few to judge", str(sum(v.status == rules.FEW for v in ed.zips.values())))])
        # Within a reading the zips go by their numbers, never by their counts, which would be a ranking. Above comes before below.
        inside = copy[copy.index("\nInside its usual range: "):copy.index("\nToo few to judge: ")]
        listed = re.findall(r"^(\d{5})", inside, flags=re.M)
        self.assertEqual(listed, sorted(listed))

    def test_a_group_keeps_the_note_the_page_gives_it(self):
        copy = COPIES["zips"]
        self.assertIn("\nOutside its range in October: 9\n" + WORDS.raw("front.outside.note") + "\n78205, ", copy)
        self.assertIn("\nToo few to judge: 16\n" + WORDS.raw("ui.brief.read.few") + "\n78206, ", copy)
        self.assertIn("\nUnusually high: 1\n78235, ", copy)        # a group with no note goes straight to its zips

    def test_a_row_gives_its_brief_its_receipt_when_flagged_and_the_citys_records(self):
        copy = COPIES["zips"]
        row = next(line for line in copy.split("\n") if line.startswith("78235, "))
        self.assertTrue(row.startswith("78235, South patrol area: 82 offenses. Usual range 22 to 62. September was above its range too. "
                                       "Its brief: https://sazips.com/78235/2026-10 How we know: https://sazips.com/78235/2026-10/offenses "
                                       "The city's records: https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql="), row)
        self.assertTrue(row.endswith(build.records_address("78235", MONTH, MONTH)))
        self.assertNotIn(" ", build.records_address("78235", MONTH, MONTH))     # an address in a line of text must hold no space
        plain = next(line for line in copy.split("\n") if line.startswith("78213, "))
        self.assertNotIn("How we know", plain)
        self.assertEqual(copy.count("The city's records: "), sum(v.this.count > 0 for v in edition.build(OFFENSES, MONTH).zips.values()))

    def test_a_zip_too_few_to_judge_has_its_usual_range_in_brackets(self):
        copy = COPIES["zips"]
        self.assertIn("\n78239, North and East patrol areas: 28 offenses (usual 17 to 37). Its brief: https://sazips.com/78239/2026-10 The city's records: ", copy)
        self.assertIn("\n78234, East patrol area: 1 offense (usual 0 to 8). ", copy)
        # A month with none on file has no records to open, and a usual range of none is said as that.
        self.assertIn("\n78279, North patrol area: 0 offenses (usually none). Its brief: https://sazips.com/78279/2026-10\n", copy)

    def test_a_zip_with_no_brief_has_no_brief_named(self):
        copy = copies.zips(every_zip(briefed=BRIEFED), SITE, f"{MONTH}/zips")
        self.assertEqual(re.findall(r"Its brief: https://sazips\.com/(\d{5})/2026-10", copy), ["78213", "78239"])


class TheSite(unittest.TestCase):
    """Each copy is written beside its page, and the page's head links it as a brief's and a receipt's do."""

    LINK = re.compile(r'<link rel="alternate" type="text/plain" href="([^"]+)">')

    def test_each_page_links_its_copy_and_the_link_opens_it(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as none:
            out = Path(folder)
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, QUIET, PULLED, out)
            self.assertFalse((out / "about.txt").exists())          # the site's own pages come with the newest edition only
            # The log is built from an empty folder, not the site's own notes and entries: those are the owner's to fill.
            written += build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True, revisions=none, by_hand=none)
            written += build.build_methods(TABLES, MONTH, PULLED, out)
            written += build.build_questions(TABLES, MONTH, PULLED, out, BRIEFED)
            self.assertIn(out / build.INDEX, written)        # the index for agents is written with the methods page: tests/test_index.py
            texts = sorted(path.relative_to(out).as_posix() for path in written if path.suffix == ".txt" and path.name != build.INDEX)
            self.assertEqual(texts, ["2026-08.txt", "2026-08/zips.txt", "2026-10.txt", "2026-10/zips.txt", "about.txt", "corrections.txt", "methods.txt", "questions.txt"])
            for page in ("2026-08", "2026-08/zips", "2026-10", "2026-10/zips", "about", "corrections", "methods", "questions"):
                link = self.LINK.findall((out / page / "index.html").read_text())
                self.assertEqual(len(link), 1, page)
                self.assertEqual((out / page / link[0]).resolve(), (out / f"{page}.txt").resolve(), page)
                self.assertTrue((out / f"{page}.txt").read_text().endswith(f"\nThis page: {SITE}/{page}\n"), page)
            # The site's first page is the newest month's front page, and links that month's copy.
            self.assertEqual(self.LINK.findall((out / "index.html").read_text()), ["2026-10.txt"])
            self.assertEqual((out / "2026-10.txt").read_text(), copies.front(front(), SITE, MONTH))
            # The log's copy is the empty log's: this test's site is built with no note and no entry.
            self.assertIn("\nNo entries yet. Nothing published here has changed.\n", (out / "corrections.txt").read_text())
            # The page that answers a wrong address has no address of its own, and no copy.
            self.assertEqual(self.LINK.findall((out / build.NOT_FOUND).read_text()), [])
            self.assertFalse((out / "404.txt").exists())

    def test_the_logs_copy_holds_the_entries_the_site_is_built_with(self):
        with tempfile.TemporaryDirectory() as folder:
            out, notes = Path(folder) / "site", Path(folder) / "notes"
            notes.mkdir()
            (notes / "2026-11-12.json").write_text(json.dumps(SAMPLE))
            (notes / "2026-11-12.csv").write_text("table,zip,month,before,after\n")
            build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True, revisions=notes, by_hand=notes)
            copy = (out / "corrections.txt").read_text()
            self.assertIn("\nNovember 12, 2026: City revision\n38 published figures changed: ", copy)
            self.assertIn("\nAll 190 changes, as a data file: https://sazips.com/corrections/2026-11-12.csv\n", copy)
            self.assertTrue((out / "corrections" / "2026-11-12.csv").is_file())       # the address the copy gives opens the file
            self.assertNotIn("No entries yet", copy)


if __name__ == "__main__":
    unittest.main()
