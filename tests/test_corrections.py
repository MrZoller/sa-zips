"""The corrections log: the site's page of what changed after it was published.

Its fixed words are the mockup's. Its entries come from the revision notes under published/revisions/, one for each
monthly pull that replaced another: `sazips/corrections.py` reads a note and words nothing, `sentences.correction`
words it, and the page builder draws it. What an entry counts is the owner's choice of December 2, 2026: its headline
counts the published figures that moved, a figure being one zip's count for one month, of offenses reported or of
calls, and every other count that differs is counted in a row of its own.

No real pull has replaced another yet, so the notes here are made: by the comparison itself, from two pulls of the
made-up city the comparison's own tests use (tests/test_compare.py), and by hand for the cases that city does not reach.
"""

import html
import json
import re
import tempfile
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
        page = build.render_corrections(log(entries))
        self.assertEqual(page.count("<article"), len(entries))
        self.assertEqual("No entries yet." in page, not entries)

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
            build.build_front(OFFENSES_PATH, AREAS_PATH, QUIET, PULLED, out, revisions=notes)
            self.assertFalse((Path(out) / "corrections").exists())
            written = build.build_front(OFFENSES_PATH, AREAS_PATH, MONTH, PULLED, out, latest=True, revisions=notes)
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
            "published": "Published", "now": "Now",
            "tables": {"offense_types": "types of offense", "reports": "police reports", "offense_groups": "the city's class for a type of offense",
                       "call_kinds": "kinds of call", "areas": "patrol areas", "waits": "waits", "outcomes": "how calls ended", "starts": "who started a call"}})


if __name__ == "__main__":
    unittest.main()
