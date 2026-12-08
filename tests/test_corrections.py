"""The corrections log: the site's page of what changed after it was published.

Its fixed words are the mockup's. Its entries come from the revision notes under published/revisions/, one for each
monthly pull that replaced another: `sazips/corrections.py` reads a note and words nothing, `sentences.correction`
words it, and the page builder draws it. What an entry counts is the owner's choice of December 2, 2026: its headline
counts the published figures that moved, a figure being one zip's count for one month, of offenses reported or of
calls, and every other count that differs is counted in a row of its own.

No real pull has replaced another yet, so the notes here are made: by the comparison itself, from two pulls of the
made-up city the comparison's own tests use (tests/test_compare.py), and by hand for the cases that city does not reach.

The log's two other kinds of entry are written by hand, a correction and a rule change: one file each under
published/entries/, with words of its own. The mockup's sample of each is pinned under tests/fixtures/entries/.
"""

import contextlib
import csv
import html
import io
import json
import re
import tempfile
import tomllib
import unittest
from pathlib import Path

from sazips import compare, corrections, counts, rules, sentences
from sazips.site import build
from tests import test_compare

FIXTURES = Path(__file__).parent / "fixtures"
OFFENSES_PATH = FIXTURES / "counts-2026-11-25" / "offenses.csv"
AREAS_PATH = FIXTURES / "areas-2026-11-25" / "areas.csv"
OFFENSES = counts.load(OFFENSES_PATH)
WORDS = sentences.Words.load("en")
MONTH, QUIET, PULLED = "2026-10", "2026-07", "2026-11-24"
MOCKUP = Path(__file__).parent.parent / "design" / "mockups" / "AlmanacCorrections.dc.html"
SAMPLES = FIXTURES / "entries"        # the mockup's sample of a rule change and of a correction, as entries written by hand


def read(page: str) -> list:
    """Every run of words a reader sees on a page, in order."""
    body = re.sub(r"<svg.*?</svg>", "", page[page.index("<header"):page.index("</footer>")], flags=re.S)
    return [html.unescape(words).strip() for words in re.findall(r">([^<]+)<", body) if words.strip()]


def log(entries=(), month=MONTH) -> dict:
    return build.corrections_context(OFFENSES, month, PULLED, WORDS, entries=entries)


def note(**given) -> dict:
    """A revision note made by hand: the pull of December 8, 2026 beside the pull of November 29, with nothing changed
    but what a test hands in. `tables` gives a table's changed counts and their months."""
    tables = {name: {"counts": 100, "changed": 0, "months": [], "more": 0, "in_new_months": 0} for name in (corrections.OFFENSES, corrections.CALLS, *corrections.OTHERS)}
    for name, (changed, months_touched) in given.get("tables", {}).items():
        tables[name].update(changed=changed, months=months_touched)
    return {"older": {"pulled": "2026-11-29", "files": {}}, "newer": {"pulled": given.get("pulled", "2026-12-08"), "files": {}},
            "new_months": ["2026-11"], "whole_months": ["2023-01", "2026-10"], "tables": tables, "editions": ["2026-10"],
            "verdicts": given.get("verdicts", [])}


def verdict(month, measure, zip_code, name, flag, before, after) -> dict:
    side = lambda status, count, low, high: {"status": status, "count": count, "usual_low": low, "usual_high": high}
    return {"month": month, "measure": measure, "zip": zip_code, "name": name, "flag": flag, "before": side(*before), "after": side(*after)}


class TheEmptyLog(unittest.TestCase):
    """The log as it stands: no pull has replaced another."""

    @classmethod
    def setUpClass(cls):
        cls.context = log()
        cls.page = build.render_corrections(cls.context)

    def test_it_says_so_in_one_line_where_the_entries_will_be(self):
        said = read(self.page)
        self.assertEqual(said[:6], ["SA Zips", "Español", "Corrections", "What changed after it was published.",
                                    "Newest first. No published number changes without a line here.", "Every month is rechecked"])
        self.assertIn("No entries yet. Nothing published here has changed.", said)
        self.assertEqual(self.page.count('class="body log-empty"'), 1)
        self.assertNotIn("log-entry", self.page)
        self.assertLess(self.page.index("Rule change"), self.page.index("No entries yet."))
        self.assertLess(self.page.index("No entries yet."), self.page.index("How this log works"))

    def test_no_folder_of_notes_or_an_empty_one_is_an_empty_log(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(corrections.read(folder), [])
            self.assertEqual(corrections.read(Path(folder) / "no-such-folder"), [])

    def test_every_note_the_site_has_published_can_be_read_and_drawn(self):
        # Whatever the site has published: none today, and one more with each monthly proposal the owner merges. This
        # must hold after each, because the tests run before the site is rebuilt. No test may count on the log being empty.
        entries = corrections.read(build.REVISIONS)
        self.assertEqual([e.day for e in entries], sorted((e.day for e in entries), reverse=True))
        for e in entries:
            self.assertTrue((build.REVISIONS / f"{e.day}.csv").is_file(), f"the note of {e.day} has no list beside it")
        # And every entry written by hand: none today, and one with each correction or rule change the owner merges.
        by_hand = corrections.written(build.ENTRIES)
        self.assertEqual(build.ENTRIES, build.REVISIONS.parent / "entries")
        page = build.render_corrections(log([*entries, *by_hand]))
        self.assertEqual(page.count("<article"), len(entries) + len(by_hand))
        self.assertEqual("No entries yet." in page, not entries and not by_hand)

    def test_every_fixed_word_is_the_mockups(self):
        mockup = MOCKUP.read_text()
        start, end = mockup.index("<header"), mockup.index("</footer>")
        theirs = [html.unescape(words).strip() for words in re.findall(r">([^<]+)<", re.sub(r"<svg.*?</svg>", "", mockup[start:end], flags=re.S)) if words.strip()]
        ours = read(self.page)
        # The mockup shows sample entries, and says that at launch the log is empty and says so. The page has the line for
        # that in their place. The owner approved it with the page.
        first, last = theirs.index("[Sample entries, to show the format. At launch the log is empty and says so.]"), theirs.index("How this log works")
        self.assertEqual(ours, theirs[:first] + ["No entries yet. Nothing published here has changed."] + theirs[last:])

    def test_it_is_dated_and_its_links_open_the_sites_pages(self):
        self.assertEqual(self.context["dates"], ["Records through October 31, 2026, as pulled from the city's files on November 24, 2026.",
                                                 "If the city later changes a number shown here, the corrections log says so."])
        self.assertIn("<title>Corrections | SA Zips</title>", self.page)
        # "See a receipt" opens the one the front page leads into, and in a month with no flagged zip the list of every zip.
        self.assertEqual(self.context["links"], [{"href": "../78216/2026-10/offenses", "label": "See a receipt"}, {"href": "../methods", "label": "Methods"}])
        self.assertEqual(log(month=QUIET)["links"][0], {"href": "../2026-07/zips", "label": "See all 51 zips"})
        self.assertIn('href="../es/corrections"', self.page)

    def test_the_newest_edition_writes_it_and_an_older_one_does_not(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as notes:
            build.build_front(OFFENSES_PATH, AREAS_PATH, QUIET, PULLED, out, revisions=notes, by_hand=notes)
            self.assertFalse((Path(out) / "corrections").exists())
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True, revisions=notes, by_hand=notes)
            self.assertIn(Path(out) / "corrections" / "index.html", written)
            self.assertIn("No entries yet.", (Path(out) / "corrections" / "index.html").read_text())


class ANoteFromTheComparison(test_compare.Pulls):
    """The city takes 39 offenses out of September 2026 in zip 78201 of the made-up city, and two of its calls out of August."""

    def setUp(self):
        super().setUp()
        fewer_calls, left = [], 2
        for record in test_compare.BASE_CALLS:
            if left and record["Postal_Code"] == "78201" and record["Response_Date"].startswith("2026-08"):
                left -= 1
            else:
                fewer_calls.append(record)
        self.found = compare.compare(self.first, self.second(test_compare.without(test_compare.BASE_OFFENSES, "78201", "2026-09", 39), fewer_calls),
                                     briefed=["78201"])
        self.notes = Path(self.folder.name) / "notes"
        written = compare.write(self.found, self.notes / "made")
        (self.notes / "2026-12-08.json").write_text((self.notes / "made" / "revision.json").read_text())
        (self.notes / "2026-12-08.csv").write_text((self.notes / "made" / "changes.csv").read_text())
        self.assertEqual([path.name for path in written], ["changes.csv", "revision.json"])
        self.entries = corrections.read(self.notes)
        self.entry = self.entries[0]

    def test_the_headline_counts_a_zips_monthly_counts_and_the_rest_is_counted_beside_them(self):
        e = self.entry
        self.assertEqual((e.day, e.replaced, e.offenses, e.calls, e.figures, e.months), ("2026-12-08", "2026-11-29", 1, 1, 2, ("2026-08", "2026-09")))
        # Every count the comparison found is counted once: a figure, or one of the other counts.
        by_table = {table.name: len(table.changed) for table in self.found.tables if table.changed}
        self.assertEqual(e.total, sum(by_table.values()))
        self.assertEqual(dict(e.others), {name: n for name, n in by_table.items() if name not in (corrections.OFFENSES, corrections.CALLS)})
        self.assertEqual([name for name, _ in e.others], [name for name in corrections.OTHERS if name in by_table])
        self.assertEqual(e.data, "2026-12-08.csv")
        # And the file beside the note lists them all, one a line under its heading.
        self.assertEqual(len((self.notes / e.data).read_text().splitlines()), e.total + 1)

    def test_what_the_entry_says(self):
        said = {key: line.text for key, line in sentences.correction(WORDS, self.entry).items()}
        self.assertEqual(said["headline"], "2 published figures changed")
        self.assertEqual(said["text"], "The December pull differs from 2 figures published here, for August and September.")
        self.assertEqual(said["verdicts"], f"{sentences.capital(WORDS.count(len(self.entry.verdicts)))} verdicts changed")
        self.assertEqual(said["data"], f"All {self.entry.total} changes, as a data file")
        names = WORDS.raw("ui.corrections.entry.tables")
        listed = WORDS.listed([names[name.removesuffix(".csv").replace("-", "_")] for name, _ in self.entry.others])
        self.assertEqual(said["others"], sentences.capital(listed) + ".")
        self.assertTrue(said["others"].startswith("Types of offense, police reports, kinds of call, "))

    def test_each_verdict_that_changed_has_its_line_with_the_number_before_and_after(self):
        drawn = log(self.entries)["log"][0]["entries"][0]
        self.assertEqual(len(drawn["verdicts"]), len(self.found.moved))
        # Flags first, as the comparison orders them: October's flag on the city's reported crime went with the zip's.
        first = drawn["verdicts"][0]
        self.assertEqual((first["who"], first["what"]), ("The city", "Reported crime, October 2026"))
        moved = self.found.moved[0]
        self.assertEqual((moved.zip_code, moved.measure, moved.flag, moved.before.status, moved.after.status), ("", compare.CRIME, True, rules.HIGH, rules.ABOVE))
        published, now = first["sides"]
        self.assertEqual((published["label"], published["count"], published["mark"], published["status"]),
                         ("Published", WORDS.number(moved.before.this.count), "high", "Unusually high"))
        self.assertEqual((now["label"], now["count"], now["mark"], now["status"]), ("Now", WORDS.number(moved.after.this.count), "ink", "Above its usual range"))
        self.assertEqual(published["usual"], sentences.usual_said(WORDS, moved.before.this))
        # A zip's line names the zip, and a type of offense goes by the site's plain name for it.
        zips = [(v["who"], v["what"]) for v in drawn["verdicts"]]
        self.assertIn(("78201", "Reported crime, October 2026"), zips)
        self.assertIn(("78201", "Reported crime, September 2026"), zips)
        self.assertIn(("78201", f"{WORDS.offense('Assault Offenses')['label']}, October 2026"), zips)

    def test_the_page_draws_the_entry_under_its_month_and_links_the_full_list(self):
        page = build.render_corrections(log(self.entries))
        said = read(page)
        at = said.index("December 2026")
        self.assertEqual(said[at:at + 13], ["December 2026", "1", "December 8, 2026", "City revision", "2 published figures changed",
                                            "The December pull differs from 2 figures published here, for August and September.",
                                            "Monthly counts of offenses reported", "1", "Monthly counts of calls", "1", "Other counts", str(self.entry.detail),
                                            sentences.correction(WORDS, self.entry)["others"].text])
        self.assertNotIn("No entries yet.", page)
        self.assertIn(f'<a class="text-link start" href="../corrections/2026-12-08.csv">All {self.entry.total} changes, as a data file</a>', page)
        self.assertEqual(page.count('<div class="verdict">'), len(self.found.moved))
        self.assertEqual(page.count("<article"), 1)

    def test_the_site_serves_the_full_list_beside_the_page(self):
        with tempfile.TemporaryDirectory() as out:
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True, revisions=self.notes)
            served = Path(out) / "corrections" / "2026-12-08.csv"
            self.assertIn(served, written)
            self.assertEqual(served.read_text(), (self.notes / "2026-12-08.csv").read_text())
            page = (Path(out) / "corrections" / "index.html").read_text()
            link = re.search(r'href="([^"]+\.csv)"', page).group(1)
            self.assertEqual((Path(out) / "corrections" / link).resolve(), served.resolve())

    def test_the_measures_are_named_as_the_comparison_names_them(self):
        self.assertEqual((corrections.CRIME, corrections.CALLED, corrections.TYPE, corrections.KIND), (compare.CRIME, compare.CALLS, compare.TYPE, compare.KIND))
        self.assertEqual({corrections.OFFENSES, corrections.CALLS, *corrections.OTHERS}, set(compare.TABLES))
        self.assertEqual(json.loads((self.notes / "2026-12-08.json").read_text()), json.loads(json.dumps(compare.summary(self.found))))


class TheFirstRealEntry(unittest.TestCase):
    """The first note a real pull made, pinned as the job wrote it: the pull of December 7, 2026 set beside the pull of November 30
    (docs/spec.md, "The first real month"). It is the tests' own copy, so none of this counts on what the site has published."""

    NOTES = FIXTURES / "revisions"

    @classmethod
    def setUpClass(cls):
        (cls.entry,) = corrections.read(cls.NOTES)

    def test_what_the_pull_changed_in_the_months_already_published(self):
        e = self.entry
        self.assertEqual((e.day, e.replaced, e.offenses, e.calls), ("2026-12-07", "2026-11-30", 82, 0))
        self.assertEqual((len(e.months), e.months[0], e.months[-1]), (24, "2023-04", "2026-10"))
        self.assertEqual(e.others, (("offense-types.csv", 196), ("reports.csv", 63), ("areas.csv", 95)))
        self.assertEqual((e.detail, e.total, e.data), (354, 436, "2026-12-07.csv"))

    def test_the_two_readings_it_moved(self):
        """January 2026 for 78250 gains a flag with its count unchanged, and October 2026 for 78229 leaves its usual range: the two the
        daily watch's counts gave after the city's first refresh (tests/test_since.py)."""
        said = [(m.month, m.zip_code, m.measure, m.flag, (m.before.status, m.before.count), (m.after.status, m.after.count), (m.after.usual_low, m.after.usual_high))
                for m in self.entry.verdicts]
        self.assertEqual(said, [("2026-01", "78250", corrections.CRIME, True, (rules.BELOW, 134), (rules.LOW, 134), (178, 226)),
                                ("2026-10", "78229", corrections.CRIME, False, (rules.INSIDE, 311), (rules.BELOW, 304), (308, 343))])

    def test_what_the_log_says_of_it_in_each_language(self):
        for language, lines in (("en", ["82 published figures changed",
                                        "The December pull differs from 82 figures published here, in 24 months from April 2023 to October 2026.",
                                        "Types of offense, police reports and patrol areas.", "Two verdicts changed", "All 436 changes, as a data file"]),
                                ("es", ["82 cifras publicadas cambiaron",
                                        "La descarga de diciembre difiere de 82 cifras publicadas aquí, en 24 meses de abril de 2023 a octubre de 2026.",
                                        "Tipos de delito, reportes policiales y zonas de patrullaje.", "Dos lecturas cambiaron", "Los 436 cambios, como archivo de datos"])):
            words = sentences.Words.load(language)
            self.assertEqual([line.text for line in sentences.correction(words, self.entry).values()], lines, language)
        self.assertEqual([sentences.moved_verdict(WORDS, m).text for m in self.entry.verdicts], ["Reported crime, January 2026", "Reported crime, October 2026"])

    def test_the_page_draws_it(self):
        page = build.render_corrections(log([self.entry], month="2026-11"))
        said = read(page)
        at = said.index("December 2026")
        self.assertEqual(said[at:at + 13], ["December 2026", "1", "December 7, 2026", "City revision", "82 published figures changed",
                                            "The December pull differs from 82 figures published here, in 24 months from April 2023 to October 2026.",
                                            "Monthly counts of offenses reported", "82", "Monthly counts of calls", "0", "Other counts", "354",
                                            "Types of offense, police reports and patrol areas."])
        self.assertEqual((page.count("<article"), page.count('<div class="verdict">')), (1, 2))
        for run in (["78250", "Reported crime, January 2026", "Published", "134", "Below its usual range", "usual 178 to 226", "Now", "134", "Unusually low", "usual 178 to 226"],
                    ["78229", "Reported crime, October 2026", "Published", "311", "Inside its usual range", "usual 308 to 343", "Now", "304", "Below its usual range", "usual 308 to 343"]):
            start = said.index(run[0])
            self.assertEqual(said[start:start + len(run)], run)
        self.assertIn('href="../corrections/2026-12-07.csv">All 436 changes, as a data file</a>', page)

    def test_the_full_list_beside_it_holds_every_change_the_note_counts(self):
        with open(self.NOTES / "2026-12-07.csv", newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        counted = {table: sum(1 for row in rows if row["table"] == table) for table in sorted({row["table"] for row in rows})}
        self.assertEqual(counted, {"areas.csv": 95, "offense-types.csv": 196, "offenses.csv": 82, "reports.csv": 63})
        self.assertEqual(len(rows), self.entry.total)
        behind = {(row["row"], row["before"], row["after"]) for row in rows if row["table"] == "offenses.csv"}
        self.assertIn(("78250 | 2025-12", "165", "164"), behind)             # the one record, a year old, that adds a flag to January's edition
        self.assertIn(("78229 | 2026-10", "311", "304"), behind)
        self.assertIn(("78201 | 2026-10", "336", "326"), behind)             # the largest change


class WhatAnEntrySays(unittest.TestCase):
    """Notes made by hand, for what the made-up city does not reach."""

    def said(self, **given) -> dict:
        e = corrections.entry(note(**given), given.get("data"))
        return {key: line.text for key, line in sentences.correction(WORDS, e).items()}, e

    def test_a_pull_that_matches_gets_an_entry_that_says_so(self):
        said, e = self.said()
        self.assertEqual((e.figures, e.detail, e.verdicts), (0, 0, ()))
        self.assertEqual(said, {"headline": "No published figure changed", "text": "The December pull matches every figure published here."})
        drawn = log([e])["log"][0]["entries"][0]
        self.assertEqual((drawn["rows"], drawn["others"], drawn["verdicts"], drawn["data"]), ([], None, [], None))

    def test_one_figure_is_said_as_one(self):
        said, e = self.said(tables={"offenses.csv": (1, ["2026-09"])}, data="2026-12-08.csv")
        self.assertEqual(said, {"headline": "1 published figure changed", "text": "The December pull differs from 1 figure published here, for September.",
                                "data": "The 1 change, as a data file"})
        rows = log([e])["log"][0]["entries"][0]["rows"]
        self.assertEqual(rows, [{"label": "Monthly counts of offenses reported", "count": "1"}, {"label": "Monthly counts of calls", "count": "0"}])

    def test_a_change_that_moves_no_monthly_count_is_still_counted(self):
        # The city moves a record from one type of offense to another: no zip's total changes, and a receipt does.
        said, e = self.said(tables={"offense-types.csv": (2, ["2026-09"])}, data="2026-12-08.csv")
        self.assertEqual((e.figures, e.detail, e.total), (0, 2, 2))
        self.assertEqual(said, {"headline": "No published figure changed", "text": "The December pull matches every figure published here.",
                                "others": "Types of offense.", "data": "All 2 changes, as a data file"})
        drawn = log([e])["log"][0]["entries"][0]
        self.assertEqual(drawn["rows"], [{"label": "Other counts", "count": "2"}])

    def test_months_of_another_year_are_named_with_their_year_and_many_months_by_the_first_and_last(self):
        said, _ = self.said(tables={"calls.csv": (38, ["2025-12", "2026-01"])})
        self.assertEqual(said["text"], "The December pull differs from 38 figures published here, for December 2025 and January 2026.")
        said, _ = self.said(tables={"offenses.csv": (1204, ["2026-06", "2026-07", "2026-08", "2026-09"]), "calls.csv": (30, ["2026-09", "2026-10"])})
        self.assertEqual(said["headline"], "1,234 published figures changed")
        self.assertEqual(said["text"], "The December pull differs from 1,234 figures published here, in five months from June 2026 to October 2026.")

    def test_every_table_has_a_name_and_they_are_listed_in_one_order(self):
        every = {name: (1, ["2026-09"]) for name in corrections.OTHERS}
        said, e = self.said(tables=every)
        self.assertEqual(said["others"], "Types of offense, police reports, the city's class for a type of offense, kinds of call, patrol areas, waits, "
                                         "how calls ended and who started a call.")
        self.assertEqual(e.detail, 8)

    def test_one_verdict_is_said_as_one_and_each_reading_carries_its_mark(self):
        moved = [verdict("2026-09", corrections.CALLED, "78217", "", True, ("low", 2301, 2400, 2900), ("below", 2352, 2400, 2900))]
        said, e = self.said(tables={"calls.csv": (1, ["2026-09"])}, verdicts=moved)
        self.assertEqual(said["verdicts"], "One verdict changed")
        drawn = log([e])["log"][0]["entries"][0]["verdicts"][0]
        self.assertEqual((drawn["who"], drawn["what"]), ("78217", "Police calls, September 2026"))
        self.assertEqual(drawn["sides"], [
            {"label": "Published", "count": "2,301", "mark": "low", "status": "Unusually low", "usual": "usual 2,400 to 2,900"},
            {"label": "Now", "count": "2,352", "mark": "ink", "status": "Below its usual range", "usual": "usual 2,400 to 2,900"}])
        kind = [verdict("2026-10", corrections.KIND, "78213", "Disturbance", False, ("few", 3, 0, 0), ("inside", 3, 0, 4))]
        _, e = self.said(verdicts=kind)
        drawn = log([e])["log"][0]["entries"][0]["verdicts"][0]
        self.assertEqual(drawn["what"], f"{WORDS.call('Disturbance')['label']}, October 2026")
        self.assertEqual([(side["mark"], side["status"], side["usual"]) for side in drawn["sides"]],
                         [("ring", "Too few to judge", "usually none"), ("ink", "Inside its usual range", "usual 0 to 4")])

    def test_entries_are_newest_first_under_the_month_of_each(self):
        entries = [corrections.entry(note(pulled=day)) for day in ("2026-12-08", "2027-01-06", "2026-12-20")]
        months_shown = log(entries)["log"]
        self.assertEqual([(group["month"], [e["day"] for e in group["entries"]]) for group in months_shown],
                         [("January 2027", ["January 6, 2027"]), ("December 2026", ["December 20, 2026", "December 8, 2026"])])
        page = build.render_corrections(log(entries))
        self.assertEqual(re.findall(r'<h2 class="group kicker"><span>([^<]+)</span><span class="rule"></span><span>(\d+)</span>', page),
                         [("January 2027", "1"), ("December 2026", "2")])

    def test_the_mockups_sample_of_a_city_revision_is_what_the_page_draws(self):
        # The mockup's sample entry, as a note: 38 figures in August and September, 152 other counts, and two verdicts.
        sample = note(pulled="2026-11-12", tables={
            "offenses.csv": (30, ["2026-08", "2026-09"]), "calls.csv": (8, ["2026-09"]), "offense-types.csv": (41, ["2026-08"]), "reports.csv": (29, ["2026-08"]),
            "call-kinds.csv": (12, ["2026-09"]), "waits.csv": (48, ["2026-09"]), "outcomes.csv": (22, ["2026-09"])},
            verdicts=[verdict("2026-09", corrections.CRIME, "78217", "", True, ("low", 221, 234, 303), ("below", 221, 234, 303)),
                      verdict("2026-08", corrections.CRIME, "78217", "", False, ("below", 233, 234, 303), ("inside", 234, 234, 303))])
        page = build.render_corrections(log([corrections.entry(sample, "2026-11-12.csv")]))
        words_in = lambda text: [html.unescape(w).strip() for w in re.findall(r">([^<]+)<", text) if w.strip()]
        ours = words_in(page[page.index("<article"):page.index("</article>")])
        mockup = MOCKUP.read_text()
        start = mockup.rindex("<article", 0, mockup.index("38 published figures changed"))
        self.assertEqual(ours, words_in(mockup[start:mockup.index("</article>", start)]))
        self.assertEqual(ours[:4], ["November 12, 2026", "City revision", "38 published figures changed",
                                    "The November pull differs from 38 figures published here, for August and September."])
        self.assertEqual(ours[-1], "All 190 changes, as a data file")

    def test_a_note_the_log_cannot_read_whole_is_refused(self):
        strange = note(tables={"offenses.csv": (1, ["2026-09"])})
        strange["tables"]["a-new-table.csv"] = {"counts": 5, "changed": 5, "months": ["2026-09"], "more": 0, "in_new_months": 0}
        with self.assertRaisesRegex(corrections.LogError, "a table the log has no name for: a-new-table.csv"):
            corrections.entry(strange)
        with self.assertRaisesRegex(corrections.LogError, "a measure the log has no name for: a wait"):
            corrections.entry(note(verdicts=[verdict("2026-09", "a wait", "78217", "", False, ("inside", 1, 0, 2), ("above", 3, 0, 2))]))
        with self.assertRaisesRegex(corrections.LogError, "does not hold what a revision note holds"):
            corrections.entry({"newer": {"pulled": "2026-12-08"}})
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "2026-12-09.json").write_text(json.dumps(note()))
            with self.assertRaisesRegex(corrections.LogError, "is named for 2026-12-09 and records the pull of 2026-12-08"):
                corrections.read(folder)
            # A note for a day the calendar does not have is refused too, though its name matches.
            (Path(folder) / "2026-12-09.json").unlink()
            (Path(folder) / "2026-02-31.json").write_text(json.dumps(note(pulled="2026-02-31")))
            with self.assertRaisesRegex(corrections.LogError, "is named for 2026-02-31 and records the pull of 2026-02-31"):
                corrections.read(folder)
            (Path(folder) / "2026-02-31.json").unlink()
            (Path(folder) / "2026-12-09.json").write_text("not a note")
            with self.assertRaisesRegex(corrections.LogError, "cannot be read as a revision note"):
                corrections.read(folder)

    def test_the_words_of_an_entry_are_these(self):
        self.assertEqual(WORDS.raw("corrections.city"), {
            "headline": "{count} published figures changed", "headline_one": "1 published figure changed", "headline_none": "No published figure changed",
            "text": "The {pull} pull differs from {count} figures published here, for {months}.",
            "text_one": "The {pull} pull differs from 1 figure published here, for {months}.",
            "text_span": "The {pull} pull differs from {count} figures published here, in {n} months from {first} to {last}.",
            "text_none": "The {pull} pull matches every figure published here.", "others": "{tables}.",
            "verdicts": "{count} verdicts changed", "verdicts_one": "One verdict changed", "verdict": "{measure}, {month}",
            "data": "All {count} changes, as a data file", "data_one": "The 1 change, as a data file"})
        self.assertEqual(WORDS.raw("ui.corrections.entry"), {
            "offenses": "Monthly counts of offenses reported", "calls": "Monthly counts of calls", "others": "Other counts", "city": "The city",
            "published": "Published", "now": "Now", "before": "Before",
            "tables": {"offense_types": "types of offense", "reports": "police reports", "offense_groups": "the city's class for a type of offense",
                       "call_kinds": "kinds of call", "areas": "patrol areas", "waits": "waits", "outcomes": "how calls ended", "starts": "who started a call"}})


def article(page: str, headline: str) -> list:
    """The runs of words in the entry that carries `headline`, on a page or in the mockup."""
    start = page.rindex("<article", 0, page.index(headline))
    return [html.unescape(w).strip() for w in re.findall(r">([^<]+)<", page[start:page.index("</article>", start)]) if w.strip()]


def by_hand(text: str, name: str = "2026-12-05-a-sample.toml", language: str = "en") -> list:
    """What the log reads from one file written by hand."""
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / name).write_text(text, encoding="utf-8")
        return corrections.written(folder, language)


CORRECTED = """kind = "correction"
day = "2026-12-05"

[en]
headline = "A brief gave the wrong patrol area"
text = "78266 was listed under the North patrol area. It is in the East patrol area."
"""


class AnEntryWrittenByHand(unittest.TestCase):
    """A correction or a rule change: one file, with words of its own, that only a merge by the owner puts on the site."""

    @classmethod
    def setUpClass(cls):
        cls.entries = corrections.written(SAMPLES)
        cls.rule, cls.correction = cls.entries
        cls.context = log(cls.entries)
        cls.page = build.render_corrections(cls.context)

    def test_the_two_samples_are_read_whole(self):
        self.assertEqual([(e.day, e.kind) for e in self.entries], [("2026-11-24", corrections.RULE), ("2026-10-20", corrections.CORRECTION)])
        self.assertEqual(self.correction, corrections.Written(
            day="2026-10-20", kind="correction", headline="The front page counted one zip too many",
            sides=(corrections.Side("52", "zip codes", ""), corrections.Side("51", "zip codes", "")),
            text='One of the 52 was the city\'s "Out of Jurisdiction" bucket, which is not a zip code.', credit="Reported by a reader.", links=()))
        self.assertEqual(self.rule.sides, (corrections.Side("", "", "A zip was called unusual when one month fell outside its usual range by a wide margin."),
                                           corrections.Side("", "", "That month and the month before must both do so. Months are also compared per day.")))
        self.assertEqual(self.rule.links, (corrections.Link("The rule", "methods"), corrections.Link("A receipt under it, 78216", "78216/2026-10/offenses")))
        self.assertEqual(self.rule.credit, "")

    def test_the_mockups_sample_of_each_is_what_the_page_draws(self):
        mockup = MOCKUP.read_text()
        for headline in ("Unusual now takes two months running", "The front page counted one zip too many"):
            self.assertEqual(article(self.page, headline), article(mockup, headline), headline)
        self.assertEqual(article(self.page, "The front page counted one zip too many"), [
            "October 20, 2026", "Correction", "The front page counted one zip too many", "Published", "52", "zip codes", "Now", "51", "zip codes",
            'One of the 52 was the city\'s "Out of Jurisdiction" bucket, which is not a zip code.', "Reported by a reader."])
        self.assertEqual(article(self.page, "Unusual now takes two months running")[:4],
                         ["November 24, 2026", "Rule change", "Unusual now takes two months running", "Before"])

    def test_the_log_with_all_three_kinds_reads_as_the_mockups(self):
        # The mockup's three samples: a rule change and a city revision in November, and a correction in October.
        from tests.test_copies import SAMPLE
        page = build.render_corrections(log([corrections.entry(SAMPLE, "2026-11-12.csv"), *self.entries]))
        mockup = MOCKUP.read_text()
        cut = lambda text: text[text.index("<article"):text.rindex("</article>")]
        words_in = lambda text: [html.unescape(w).strip() for w in re.findall(r">([^<]+)<", text) if w.strip()]
        self.assertEqual(words_in(cut(page)), words_in(cut(mockup)))
        self.assertEqual(re.findall(r'<h2 class="group kicker"><span>([^<]+)</span><span class="rule"></span><span>(\d+)</span>', page),
                         [("November 2026", "2"), ("October 2026", "1")])
        self.assertEqual(re.findall(r'<span class="kicker">([^<]+)</span></div>\n<h3>', page), ["Rule change", "City revision", "Correction"])
        # The log's last entry takes no space under it, as in the mockup: the section after it sets the gap.
        self.assertEqual(re.findall(r'<section class="log-month( last)?">', page), ["", " last"])

    def test_the_page_names_the_kind_and_labels_the_two_sides_by_it(self):
        rule, correction = (entry for group in self.context["log"] for entry in group["entries"])
        kinds = WORDS.raw("ui.corrections.kinds")
        self.assertEqual((rule["kind"], correction["kind"]), (kinds["rule"]["term"], kinds["correction"]["term"]))
        # A correction sets what was published beside what stands now. A rule change sets the rule before beside the rule now.
        self.assertEqual([side["label"] for side in correction["sides"]], ["Published", "Now"])
        self.assertEqual([side["label"] for side in rule["sides"]], ["Before", "Now"])
        self.assertTrue(rule["by_hand"] and correction["by_hand"])
        self.assertEqual((rule["day"], correction["day"]), ("November 24, 2026", "October 20, 2026"))

    def test_figures_sit_side_by_side_and_sentences_one_over_the_other(self):
        self.assertIn('<div class="before-after">\n<div><span class="label">Published</span><span class="figure">52</span><span class="label unit">zip codes</span></div>\n'
                      '<div><span class="label">Now</span><span class="figure">51</span><span class="label unit">zip codes</span></div>\n</div>', self.page)
        self.assertIn('<div class="said-sides">\n<div><span class="label">Before</span><span class="body">A zip was called unusual when', self.page)
        self.assertEqual((self.page.count('class="before-after"'), self.page.count('class="said-sides"')), (1, 1))
        # In the page's order: the two sides, the entry's words, who found it, where it points.
        entry = self.page[self.page.index("The front page counted one zip too many"):]
        self.assertLess(entry.index("before-after"), entry.index("One of the 52"))
        self.assertLess(entry.index("One of the 52"), entry.index('<p class="label found-by">Reported by a reader.</p>'))
        rule = self.page[self.page.index("Unusual now takes two months running"):self.page.index("The front page counted one zip too many")]
        self.assertLess(rule.index("said-sides"), rule.index("A test over 22 months"))
        self.assertLess(rule.index("A test over 22 months"), rule.index('<div class="link-row">'))

    def test_a_link_opens_a_page_of_the_site_from_where_the_log_sits(self):
        self.assertIn('<div class="link-row"><a href="../methods">The rule</a><a href="../78216/2026-10/offenses">A receipt under it, 78216</a></div>', self.page)
        self.assertNotIn("link-row", article_html(self.page, "The front page counted one zip too many"))       # an entry with no link has no row of them

    def test_an_entry_needs_only_its_headline_and_its_words(self):
        made, = by_hand(CORRECTED)
        self.assertEqual((made.sides, made.credit, made.links), ((), "", ()))
        page = build.render_corrections(log([made]))
        self.assertEqual(article(page, made.headline), ["December 5, 2026", "Correction", made.headline, made.text])
        self.assertNotIn("before-after", article_html(page, made.headline))

    def test_its_copy_as_text_gives_it_in_the_pages_order(self):
        from sazips.site import copies
        copy = copies.corrections(self.context, "https://sazips.com", "corrections")
        self.assertIn("\nNovember 2026: 1\n\nNovember 24, 2026: Rule change\nUnusual now takes two months running\n"
                      "Before: A zip was called unusual when one month fell outside its usual range by a wide margin.\n"
                      "Now: That month and the month before must both do so. Months are also compared per day.\n"
                      "A test over 22 months showed the old rule flagged about as many zips as chance alone would. October's front page went from five unusual zips to three.\n"
                      "The rule: https://sazips.com/methods\nA receipt under it, 78216: https://sazips.com/78216/2026-10/offenses\n\n", copy)
        self.assertIn("\nOctober 20, 2026: Correction\nThe front page counted one zip too many\nPublished: 52 zip codes\nNow: 51 zip codes\n"
                      'One of the 52 was the city\'s "Out of Jurisdiction" bucket, which is not a zip code.\nReported by a reader.\n\n', copy)

    def test_entries_of_every_kind_are_newest_first_and_a_pulls_comes_first_on_its_day(self):
        pull = corrections.entry(note(pulled="2026-11-24"))
        older = corrections.entry(note(pulled="2026-10-02"))
        expected = [("November 2026", [("November 24, 2026", "City revision"), ("November 24, 2026", "Rule change")]),
                    ("October 2026", [("October 20, 2026", "Correction"), ("October 2, 2026", "City revision")])]
        for handed in ([older, pull, *self.entries], [*self.entries, pull, older], [self.correction, pull, self.rule, older]):
            shown = log(handed)["log"]
            self.assertEqual([(group["month"], [(e["day"], e["kind"]) for e in group["entries"]]) for group in shown], expected)
        # Two written by hand on one day keep the order of their files' names.
        first, second = by_hand(CORRECTED, "2026-12-05-a.toml")[0], by_hand(CORRECTED.replace("A brief gave", "Another brief gave"), "2026-12-05-b.toml")[0]
        self.assertEqual([e["headline"] for e in log([first, second])["log"][0]["entries"]], [first.headline, second.headline])

    def test_no_folder_or_an_empty_one_has_no_entry(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(corrections.written(folder), [])
            self.assertEqual(corrections.written(Path(folder) / "no-such-folder"), [])
            (Path(folder) / "notes.txt").write_text("not an entry")            # only a .toml file is one
            self.assertEqual(corrections.written(folder), [])

    def test_a_file_is_named_for_its_day_and_a_few_words(self):
        self.assertEqual(len(by_hand(CORRECTED, "2026-12-05-patrol-area.toml")), 1)
        for name in ("2026-12-06-patrol-area.toml", "patrol-area.toml", "2026-12-05.toml", "2026-12-05-Patrol Area.toml"):
            with self.assertRaisesRegex(corrections.LogError, "an entry's file is named for its day and a few words", msg=name):
                by_hand(CORRECTED, name)

    def test_a_file_that_is_not_what_an_entry_is_is_refused_and_says_why(self):
        sides = 'before = { figure = "52", unit = "zip codes" }\nnow = { figure = "51", unit = "zip codes" }\n'
        cases = {
            "not toml": ("kind = ", "cannot be read as an entry"),
            "another kind": (CORRECTED.replace('"correction"', '"city"'), '`kind` must be "correction" or "rule"'),
            "no kind": (CORRECTED.replace('kind = "correction"\n', ""), "`kind` must be"),
            "a day that is not written as one": (CORRECTED.replace("2026-12-05", "December 5"), "`day` must be a day of the calendar, written YYYY-MM-DD"),
            "a day the calendar does not have": (CORRECTED.replace("2026-12-05", "2026-02-31"), "`day` must be a day of the calendar"),
            "a thirteenth month": (CORRECTED.replace("2026-12-05", "2026-13-05"), "`day` must be a day of the calendar"),
            "a month of none": (CORRECTED.replace("2026-12-05", "2026-00-05"), "`day` must be a day of the calendar"),
            "a day that is a date and not words": (CORRECTED.replace('"2026-12-05"', "2026-12-05"), "`day` must be a day of the calendar"),
            "a key at the top it should not have": (CORRECTED.replace("day =", 'note = "x"\nday ='), "the file has a key the log does not know: note"),
            "a word mistyped": (CORRECTED.replace("headline =", "headlin ="), r"\[en\] has a key the log does not know: headlin"),
            "no headline": (CORRECTED.replace('headline = "A brief gave the wrong patrol area"\n', ""), r"\[en\] has no `headline`"),
            "no words": (CORRECTED.replace('text = "78266 was listed under the North patrol area. It is in the East patrol area."\n', ""), r"\[en\] has no `text`"),
            "blank words": (CORRECTED.replace('"A brief gave the wrong patrol area"', '" "'), r"\[en\].headline must be words on one line"),
            "no words at all": (CORRECTED.replace('"A brief gave the wrong patrol area"', '""'), r"\[en\].headline must be words on one line"),
            "a space after the words": (CORRECTED.replace('wrong patrol area"', 'wrong patrol area "'), r"\[en\].headline must be words on one line"),
            "words over two lines": (CORRECTED.replace("North patrol area. It", "North patrol area.\\nIt"), r"\[en\].text must be words on one line"),
            "words that are a number": (CORRECTED.replace('"A brief gave the wrong patrol area"', "52"), r"\[en\].headline must be words on one line"),
            "one side alone": (CORRECTED + 'before = { figure = "52", unit = "zip codes" }\n', "`before` and `now` go together"),
            "a figure beside a sentence": (CORRECTED + 'before = { figure = "52", unit = "zip codes" }\nnow = { said = "Fifty-one." }\n', "`before` and `now` take one form"),
            "a figure with no unit": (CORRECTED + 'before = { figure = "52" }\nnow = { figure = "51", unit = "zip codes" }\n', r"\[en\].before must be a figure with its unit, or a sentence under `said`"),
            "a figure and a sentence in one side": (CORRECTED + 'before = { figure = "52", unit = "zips", said = "x" }\nnow = { said = "y" }\n', r"\[en\].before must be a figure with its unit"),
            "a figure that is a number": (CORRECTED + sides.replace('"52"', "52"), r"\[en\].before.figure must be words on one line"),
            "a link to another site": (CORRECTED + 'links = [{ label = "The city", page = "https://data.sanantonio.gov" }]\n', "`page` must be a page's address from the top of the site"),
            "a link that starts with a stroke": (CORRECTED + 'links = [{ label = "The rule", page = "/methods" }]\n', "`page` must be a page's address from the top of the site"),
            "a link with no label": (CORRECTED + 'links = [{ page = "methods" }]\n', "link 1 needs a `label` and a `page`"),
            "a link with a key too many": (CORRECTED + 'links = [{ label = "The rule", page = "methods", href = "x" }]\n', "link 1 has a key the log does not know: href"),
            "links that are not a list": (CORRECTED + 'links = "methods"\n', r"\[en\].links must be a list"),
        }
        for name, (text, why) in cases.items():
            with self.assertRaisesRegex(corrections.LogError, why, msg=name):
                by_hand(text)
        # What refuses says which file.
        with self.assertRaisesRegex(corrections.LogError, r"2026-12-05-a-sample\.toml: \[en\] has no `headline`"):
            by_hand(CORRECTED.replace('headline = "A brief gave the wrong patrol area"\n', ""))

    def test_an_entry_is_read_in_the_language_the_site_is_built_in(self):
        both = CORRECTED + '\n[es]\nheadline = "Un informe dio el área de patrulla equivocada"\ntext = "78266 figuraba en el área de patrulla Norte. Está en el área de patrulla Este."\n'
        english, = by_hand(both)
        spanish, = by_hand(both, language="es")
        self.assertEqual((english.headline, spanish.headline), ("A brief gave the wrong patrol area", "Un informe dio el área de patrulla equivocada"))
        self.assertEqual((english.day, english.kind), (spanish.day, spanish.kind))
        # An entry with no words in a language stops that language's site: the log must not be one entry short in Spanish.
        with self.assertRaisesRegex(corrections.LogError, r"the entry has no words in this language: \[es\]"):
            by_hand(CORRECTED, language="es")
        # A mistake in the other language's words is that site's to refuse.
        self.assertEqual(len(by_hand(CORRECTED + '\n[es]\nheadlin = "x"\n')), 1)

    def test_the_site_is_built_with_the_entries_under_the_folder_it_is_told(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as notes:
            build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True, revisions=notes, by_hand=SAMPLES)
            page = (Path(out) / "corrections" / "index.html").read_text()
            self.assertEqual(page, build.render_corrections(self.context))
            copy = (Path(out) / "corrections.txt").read_text()
            self.assertIn("\nOctober 20, 2026: Correction\nThe front page counted one zip too many\n", copy)
            self.assertNotIn("No entries yet", page + copy)
            # A file the log cannot read stops the build, and says which file.
            (Path(notes) / "2026-12-05-broken.toml").write_text('kind = "rule"\nday = "2026-12-05"\n')
            with self.assertRaisesRegex(corrections.LogError, r"2026-12-05-broken\.toml: the entry has no words in this language: \[en\]"):
                build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True, revisions=notes, by_hand=notes)

    def test_the_builder_is_told_the_folder_by_name(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as notes:
            told = [str(OFFENSES_PATH), str(AREAS_PATH), MONTH, "--pulled", PULLED, "--out", out, "--latest", "--revisions", notes]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(build.main([*told, "--entries", str(SAMPLES)]), 0)
            page = (Path(out) / "corrections" / "index.html").read_text()
            self.assertEqual(re.findall(r'<span class="kicker">([^<]+)</span></div>\n<h3>', page), ["Rule change", "Correction"])

    def test_the_samples_are_the_tests_own_and_not_the_sites(self):
        # The site's entries are the owner's to merge, under published/entries. The mockup's samples are pinned with the tests.
        self.assertEqual(sorted(path.name for path in SAMPLES.glob("*.toml")), ["2026-10-20-one-zip-too-many.toml", "2026-11-24-two-months-running.toml"])
        self.assertNotEqual(SAMPLES.resolve(), build.ENTRIES.resolve())
        for path in SAMPLES.glob("*.toml"):
            self.assertEqual(set(tomllib.loads(path.read_text(encoding="utf-8"))), {"kind", "day", "en"}, path.name)


def article_html(page: str, headline: str) -> str:
    start = page.rindex("<article", 0, page.index(headline))
    return page[start:page.index("</article>", start)]


if __name__ == "__main__":
    unittest.main()
