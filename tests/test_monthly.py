"""Proposing the month (sazips/monthly.py).

No test reaches the bucket, asks the city anything, or opens a pull request. The bucket is the shelf in memory from
tests/test_store.py, and the pulls are put together from the pinned tables, cut at one month or another. The city's
service is the stand-in from tests/test_recheck.py: it holds what the day's pull holds, unless a test changes it.
"""

import contextlib
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sazips import compare, job, monthly, months, pull, recheck, store
from sazips.snapshot import Snapshot
from tests import test_job
from tests.test_recheck import Tables
from tests.test_store import Shelf, never

REPO = Path(__file__).parent.parent
quiet = lambda line: None


def pinned_through(folder, month, pulled, offenses_last=None, more=None):
    """A pull put together from the pinned tables that stops at `month`, laid out the way a pull lays one out.

    `offenses_last` is the last day the offenses file holds, when it runs past the calls file. `more` adds to one
    count of offenses, {(zip, month): how many}, as a later pull would show a month the city revised.
    """
    folder, more = Path(folder), more or {}
    kept = lambda rows: [row for row in rows if row["month"] <= month]
    for name in ("offenses.csv", "calls.csv"):
        rows = kept(test_job.read(test_job.COUNTS / name))
        if name == "offenses.csv":
            for row in rows:
                row["count"] = str(int(row["count"]) + more.get((row["zip"], row["month"]), 0))
        pull.write(folder / name, list(rows[0]), (list(row.values()) for row in rows))
    pull.write(folder / "reports.csv", ["zip", "month", "reports"],
               ([row["zip"], row["month"], row["reports"]] for row in kept(test_job.read(test_job.REPORTS))))
    (folder / "offense-groups.csv").write_bytes(test_job.GROUPS.read_bytes())
    for file, name in (("offenses", "offense-types.csv"), ("calls", "call-kinds.csv")):
        pull.write(folder / name, ["zip", "month", "type", "count"],
                   ([row["zip"], row["month"], row["type"], row["count"]] for row in kept(test_job.read(test_job.TYPES)) if row["file"] == file))
    # The pinned patrol areas are one sum, not month by month. Every pull here files them under the same month, so
    # they are the same from one pull to the next.
    pull.write(folder / "areas.csv", ["zip", "month", "area", "count"],
               ([row["zip"], "2026-01", row["area"], row["count"]] for row in test_job.read(test_job.AREAS)))
    for name in job.CALL_TABLES:
        by_month = {}
        for row in kept(test_job.read(test_job.CALL_TABLES / name)):
            by_month.setdefault(row["month"], []).append(row)
        for each, rows in by_month.items():
            (folder / "calls" / each).mkdir(parents=True, exist_ok=True)
            pull.write(folder / "calls" / each / name, list(rows[0]), (list(row.values()) for row in rows))
    last = f"{month}-{months.days_in(month):02d}"
    return test_job.manifest(folder, pulled, last, months.span("2023-01", month), offenses_last)


class ThePreviewsName(unittest.TestCase):
    def test_a_proposal_is_never_uploaded_under_the_name_the_sites_own_address_serves(self):
        self.assertEqual((monthly.preview("2026-11"), monthly.branch("2026-11", "2026-12-03")), ("edition-2026-11", "edition/2026-11/2026-12-03"))
        for month in months.span("2024-02", "2030-12"):
            self.assertTrue(monthly.preview(month).startswith("edition-"))


class Proposing(unittest.TestCase):
    """The site is built from a pull of October 28 that runs to September. Later pulls arrive."""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        pulls = Path(cls.folder.name)
        cls.shelf = Shelf()
        cls.september = pinned_through(pulls / "2026-10-28", "2026-09", "2026-10-28")
        cls.october = pinned_through(pulls / "2026-11-25", "2026-10", "2026-11-25")
        cls.half = pinned_through(pulls / "2026-11-03", "2026-09", "2026-11-03", offenses_last="2026-10-31")     # only one file has October
        cls.revised = pinned_through(pulls / "2026-11-26", "2026-10", "2026-11-26", more={("78216", "2026-09"): 63})
        cls.august = pinned_through(pulls / "2026-09-20", "2026-08", "2026-09-20")
        cls.pulls = {snapshot.pulled: snapshot for snapshot in (cls.september, cls.october, cls.half, cls.revised, cls.august)}
        for snapshot in cls.pulls.values():
            store.keep(cls.shelf, snapshot.folder, quiet)

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.repo, self.notes = Path(self.work.name) / "repo", Path(self.work.name) / "notes"
        (self.repo / "published").mkdir(parents=True)
        self.published("2026-10-28", "2026-09")
        self.built, self.staged = [], {}

        def build(snapshot, month, out, latest, fonts, revisions=None):
            """Stands in for the build. It notes the month, and what the folder of revision notes held when it was built."""
            self.built.append(month)
            self.staged[month] = (revisions, sorted(path.name for path in Path(revisions).iterdir()) if revisions else None)
            return 0, ""

        building = mock.patch.object(job, "build", build)
        building.start()
        self.addCleanup(building.stop)

    def published(self, snapshot, newest):
        (self.repo / monthly.RECORD).write_text(monthly.Published(snapshot, newest).text())

    def propose(self, day, **options):
        """Propose the pull of `day`. The city holds what that pull holds, unless a test hands in a city that has changed since."""
        self.city = options.pop("city", None) or Tables(self.pulls[day or "2026-11-25"])
        return monthly.propose(self.repo, Path(self.work.name) / "snapshots", self.shelf, self.city.ask, Path(self.work.name) / "site", self.notes,
                               day=day, say=options.pop("say", quiet), **options)

    def record(self):
        return monthly.Published.read(self.repo / monthly.RECORD)

    def test_a_pull_that_holds_a_new_whole_month_is_proposed(self):
        said = []
        result = self.propose("2026-11-25", say=said.append)
        self.assertEqual({key: result[key] for key in ("propose", "snapshot", "edition", "new_months", "title", "branch", "preview", "files", "editions")}, {
            "propose": True, "snapshot": "2026-11-25", "edition": "2026-10", "new_months": ["2026-10"], "title": "The October 2026 edition",
            "branch": "edition/2026-10/2026-11-25", "preview": "edition-2026-10",
            "files": ["published/site.toml", "published/revisions/2026-11-25.json", "published/revisions/2026-11-25.csv"], "editions": 33})
        self.assertEqual(result["published"], {"snapshot": "2026-10-28", "edition": "2026-09"})
        self.assertEqual(json.loads((self.notes / "proposal.json").read_text()), result)
        self.assertEqual(said[-1], "The October 2026 edition: the pull of 2026-11-25 is proposed in place of the pull of 2026-10-28.")
        # The record now names the new pull, and every edition was built from it before anything was written.
        self.assertEqual(self.record(), monthly.Published("2026-11-25", "2026-10"))
        self.assertEqual(self.built, months.span("2024-02", "2026-10"))
        self.assertEqual((self.notes / "commit.txt").read_text().splitlines()[0], "The October 2026 edition")

    def test_the_pull_request_says_the_month_in_the_front_pages_own_sentences(self):
        self.propose("2026-11-25")
        body = (self.notes / "body.md").read_text()
        self.assertTrue(body.startswith("Records through October 31, 2026, as pulled from the city's files on November 25, 2026.\n"))
        self.assertIn("This proposes building the site from the pull of November 25, 2026 in place of the pull of October 28, 2026. "
                      "The city's files now hold October 2026 whole.", body)
        self.assertIn("## October 2026 on the front page\n\n> 48 of 51 zip codes had a normal October. Three didn't.\n>\n"
                      "> Citywide there were 10,593 offenses reported, inside the usual range and down 9% from last October.\n", body)
        self.assertIn("**Unusually high**\n\n- **78235**: 82. Usual range 22 to 62. September was above its range too.\n", body)
        self.assertIn("**Unusually low**\n\n- **78216**: 411. Usual range 443 to 583. September was below its range too.\n- **78240**: 247. ", body)
        self.assertIn("Until launch the rebuilt site goes to a preview address and not to sazips.com.", body)
        self.assertEqual(body.count(monthly.PREVIEW_MARK), 1)
        self.assertIn("- All 33 editions were built from this pull.", body)
        self.assertIn("- October 2026's flags were worked out again straight from the city's service, as set out above.", body)
        self.assertNotIn("That check is not built", body)

    def test_the_editions_flags_are_worked_out_again_from_the_citys_service_before_anything_is_written(self):
        result = self.propose("2026-11-25")
        checked = recheck.check(self.october, "2026-10", Tables(self.october).ask, today=lambda: "2026-11-25")
        body = (self.notes / "body.md").read_text()
        self.assertIn("## Each flag, worked out again\n\nAfter the edition was built, the city's service was asked again for the counts behind "
                      "what October 2026 says, one zip at a time, and the same rule was run on its answers.\n\n```text\n", body)
        self.assertIn("The edition makes 8 flags among these readings. All 8 hold.\nEvery reading is what the edition says.\n"
                      "Every count is what the pull holds.\n```", body)
        self.assertEqual((self.notes / "recheck.txt").read_text().splitlines()[1:], recheck.report(checked).splitlines()[1:])
        self.assertFalse(body.startswith("**Look before merging.**"))
        said = result["rechecked"]
        self.assertEqual((said["month"], said["pulled"], said["holds"], said["flags"], said["counts_differ"], said["not_holding"]),
                         ("2026-10", "2026-11-25", True, 8, 0, []))
        self.assertEqual(said["questions"], len(self.city.asked))
        self.assertGreater(said["questions"], 70)
        # It says what was not worked out again, every time.
        self.assertIn("- On a brief, only the flags were worked out again. A zip's calls or a kind of call that the edition does not flag was not.", body)

    def test_a_flag_that_does_not_hold_is_the_first_thing_the_pull_request_says(self):
        # Between the pull and the check the city adds a hundred offenses to 78216's October: it is no longer unusually low.
        city = Tables(self.october)
        city.add("offenses", "78216", "2026-10", 100)
        result = self.propose("2026-11-25", city=city)
        self.assertTrue(result["propose"])                         # it is still proposed: the owner decides, and can close it
        body = (self.notes / "body.md").read_text()
        self.assertTrue(body.startswith("**Look before merging.** Worked out again from the city's service, 1 reading is not what this edition says. "
                                        "It is listed under \"Each flag, worked out again\".\n\nRecords through October 31, 2026"))
        self.assertIn("1 reading is not what the edition says:\n  zip 78216, reported crime: unusually low in the edition, inside its usual range "
                      "by the city's answer. 2026-10, 411 in the pull and 511 now.\n", body)
        self.assertEqual((result["rechecked"]["holds"], [(x["zip"], x["edition"], x["city"]) for x in result["rechecked"]["not_holding"]]),
                         (False, [("78216", "low", "inside")]))
        # The pages and the record are the pull's all the same: the check changes no number, sentence or flag.
        self.assertIn("- **78216**: 411. Usual range 443 to 583. September was below its range too.", body)
        self.assertEqual(self.record(), monthly.Published("2026-11-25", "2026-10"))

    def test_nothing_is_proposed_when_the_check_cannot_be_run(self):
        city = Tables(self.october)
        city.down = True
        with self.assertRaisesRegex(monthly.MonthlyError, "the 2026-10 edition could not be worked out again from the city's service: "
                                                          "the city's service did not answer after 3 tries: made up. Nothing is proposed."):
            self.propose("2026-11-25", city=city)
        self.assertEqual(self.record(), monthly.Published("2026-10-28", "2026-09"))
        self.assertFalse((self.repo / monthly.REVISIONS).exists())
        self.assertFalse((self.notes / "proposal.json").exists())
        self.assertFalse((self.notes / "body.md").exists())
        self.assertEqual(self.built, months.span("2024-02", "2026-10"))        # the editions were built first, and the check came after
        # The same when the city's file no longer holds the month whole.
        city = Tables(self.october)
        city.files["offenses"]["last"] = "2026-10-29"
        with self.assertRaisesRegex(monthly.MonthlyError, "it no longer holds 2026-10 whole.*Nothing is proposed"):
            self.propose("2026-11-25", city=city)

    def test_the_city_is_asked_nothing_when_nothing_is_proposed(self):
        for day, forced in (("2026-11-03", False), ("2026-10-28", False), ("2026-10-28", True)):
            self.assertFalse(self.propose(day, forced=forced)["propose"])
            self.assertEqual(self.city.asked, [])

    def test_the_revision_note_is_the_comparison_with_the_pull_the_site_was_built_from(self):
        self.propose("2026-11-25")
        comparison = compare.compare(self.september, self.october)
        note = json.loads((self.repo / "published/revisions/2026-11-25.json").read_text())
        self.assertEqual(note, json.loads(json.dumps(compare.summary(comparison))))
        self.assertEqual((note["older"]["pulled"], note["newer"]["pulled"], note["new_months"]), ("2026-10-28", "2026-11-25", ["2026-10"]))
        body = (self.notes / "body.md").read_text()
        self.assertIn("```text\n" + compare.report(comparison).rstrip("\n") + "\n```", body)
        self.assertIn("no count is different", body)
        self.assertTrue((self.notes / "changes.csv").exists())

    def test_what_the_city_changed_in_a_published_month_is_in_the_pull_request_and_the_note(self):
        # The city adds 63 offenses to 78216's September, a month the site has published.
        result = self.propose("2026-11-26")
        self.assertEqual((result["counts_changed"], result["verdicts_changed"] > 0), (1, True))
        body = (self.notes / "body.md").read_text()
        self.assertIn("1 count is not what it was", body)
        note = json.loads((self.repo / "published/revisions/2026-11-26.json").read_text())
        self.assertEqual(note["tables"]["offenses.csv"]["changed"], 1)
        self.assertTrue(any(v["zip"] == "78216" and v["month"] == "2026-09" for v in note["verdicts"]))
        self.assertIn("78216,2026-09", (self.notes / "changes.csv").read_text().replace(" | ", ","))

    def test_the_full_list_is_kept_beside_the_note_and_the_preview_is_built_with_both(self):
        # The corrections log gets one entry from the note and links to the full list, so both are in the proposal,
        # and the preview the owner looks at before merging is built with them, as the site will be.
        (self.repo / "published/revisions").mkdir()
        earlier = self.repo / "published/revisions/2026-10-28.json"
        earlier.write_text("{}\n")                      # a note the site has already published
        self.propose("2026-11-26")
        full = self.repo / "published/revisions/2026-11-26.csv"
        self.assertEqual(full.read_text(), (self.notes / "changes.csv").read_text())
        self.assertEqual(len(full.read_text().splitlines()), 2)             # the heading and the one count that differs
        self.assertEqual(sorted(path.name for path in (self.repo / "published/revisions").iterdir()),
                         ["2026-10-28.json", "2026-11-26.csv", "2026-11-26.json"])
        # Every edition was built from a folder that is not the repository's and holds what the repository will.
        folders = {folder for folder, _ in self.staged.values()}
        self.assertEqual(len(folders), 1)
        staged = folders.pop()
        self.assertFalse(Path(staged).resolve().is_relative_to(self.repo.resolve()))
        self.assertEqual(self.staged["2026-10"][1], ["2026-10-28.json", "2026-11-26.csv", "2026-11-26.json"])
        self.assertEqual((Path(staged) / "2026-11-26.json").read_text(), (self.repo / "published/revisions/2026-11-26.json").read_text())
        body = (self.notes / "body.md").read_text()
        self.assertIn("The summary is in `published/revisions/2026-11-26.json` and the full list of changed counts beside it, in "
                      "`published/revisions/2026-11-26.csv`. The corrections log gets one entry from them, and the preview shows it.", body)

    def test_a_pull_that_adds_no_whole_month_is_stored_and_nothing_is_proposed(self):
        # On November 3 the offenses file holds October and the calls file does not yet.
        said = []
        result = self.propose("2026-11-03", say=said.append)
        self.assertEqual(result, {"propose": False, "published": {"snapshot": "2026-10-28", "edition": "2026-09"}, "snapshot": "2026-11-03",
                                  "why": "The pull of 2026-11-03 holds no whole month after 2026-09: the offenses file runs to 2026-10-31 and the "
                                         "calls file to 2026-09-30. The snapshot is stored. Nothing is proposed."})
        self.assertEqual(said[-1], result["why"])
        self.assertEqual((self.record(), self.built), (monthly.Published("2026-10-28", "2026-09"), []))
        self.assertFalse((self.repo / monthly.REVISIONS).exists())
        self.assertFalse((self.notes / "body.md").exists())
        self.assertTrue(store.has(self.shelf, "2026-11-03"))

    def test_by_hand_a_pull_that_adds_no_month_can_be_proposed(self):
        result = self.propose("2026-11-03", forced=True)
        self.assertEqual((result["propose"], result["edition"], result["new_months"], result["title"], result["branch"]),
                         (True, "2026-09", [], "September 2026, rebuilt from the pull of November 3, 2026", "edition/2026-09/2026-11-03"))
        self.assertEqual((result["rechecked"]["month"], result["rechecked"]["holds"]), ("2026-09", True))     # the edition proposed is the one checked
        self.assertIn("The pull adds no month. This was asked for by hand.", (self.notes / "body.md").read_text())
        self.assertEqual(self.record(), monthly.Published("2026-11-03", "2026-09"))

    def test_two_months_that_arrive_together_are_one_proposal(self):
        self.published("2026-09-20", "2026-08")
        result = self.propose("2026-11-25")
        self.assertEqual((result["new_months"], result["title"]), (["2026-09", "2026-10"], "The October 2026 edition"))
        self.assertIn("The city's files now hold September 2026 and October 2026 whole.", (self.notes / "body.md").read_text())

    def test_the_pull_the_site_is_built_from_is_not_proposed_again(self):
        for forced in (False, True):
            result = self.propose("2026-10-28", forced=forced)
            self.assertEqual((result["propose"], result["why"]), (False, "The site is already built from the pull of 2026-10-28. Nothing is proposed."))
        self.assertEqual(self.built, [])

    def test_a_pull_older_than_the_one_published_is_refused(self):
        self.published("2026-11-25", "2026-10")
        with self.assertRaisesRegex(monthly.MonthlyError, "the pull of 2026-11-03 is older than the one the site is built from, 2026-11-25"):
            self.propose("2026-11-03", forced=True)
        self.assertEqual(self.record(), monthly.Published("2026-11-25", "2026-10"))

    def test_a_pull_that_no_longer_holds_a_published_month_is_refused(self):
        # The site has October, built from an earlier pull. A later pull holds whole months only to September.
        self.published("2026-10-28", "2026-10")
        with self.assertRaisesRegex(monthly.MonthlyError, "holds whole months only to 2026-09, and the site already has 2026-10"):
            self.propose("2026-11-03")
        self.assertEqual(self.built, [])

    def test_the_proposal_builds_the_spanish_site_too_when_given_a_folder_for_it(self):
        asked = []

        def build(snapshot, month, out, latest, fonts, revisions=None, **more):
            asked.append((month, more))
            return 0, ""
        # A proposal names its own preview for its month, which is known only once the pull is read. It is told which host
        # each project serves its previews under, and tells each site's builds where the other's preview will be.
        with mock.patch.object(job, "build", build):
            result = self.propose("2026-11-25", spanish="site-es", english_previews="sazips.pages.dev", spanish_previews="sazips-es.pages.dev")
        self.assertTrue(result["propose"])
        self.assertEqual(len(asked), 33)
        self.assertEqual(result["preview"], "edition-2026-10")
        at = {"english_at": "https://edition-2026-10.sazips.pages.dev", "spanish_at": "https://edition-2026-10.sazips-es.pages.dev"}
        self.assertEqual({tuple(sorted(more.items())) for _, more in asked}, {tuple(sorted({"spanish": "site-es", **at}.items()))})
        # Told only the folder, it builds both and neither is told where the other is. The working tree is set back to
        # what a job starts from: the record as it was, and no note for this pull.
        asked.clear()
        self.published("2026-10-28", "2026-09")
        shutil.rmtree(self.repo / monthly.REVISIONS)
        with mock.patch.object(job, "build", build):
            self.propose("2026-11-25", spanish="site-es")
        self.assertEqual({tuple(sorted(more.items())) for _, more in asked}, {(("spanish", "site-es"),)})

    def test_nothing_is_proposed_when_an_edition_cannot_be_built_in_spanish(self):
        def build(snapshot, month, out, latest, fonts, revisions=None, **more):
            return (2, job.IN_SPANISH + "no mark") if month == "2025-03" else (0, "")
        said = []
        with mock.patch.object(job, "build", build):
            with self.assertRaisesRegex(monthly.MonthlyError, "1 of 33 editions could not be built from the pull of 2026-11-25: 2025-03. Nothing is proposed."):
                self.propose("2026-11-25", spanish="site-es", say=said.append)
        self.assertIn("2025-03: not built: the Spanish site: no mark", said)
        self.assertEqual(self.record(), monthly.Published("2026-10-28", "2026-09"))
        self.assertFalse((self.repo / monthly.REVISIONS).exists())

    def test_a_note_already_on_file_is_never_written_over(self):
        """A pull's note is an entry of the corrections log, which is not edited or removed. A proposal only adds one."""
        for names in (["2026-11-25.json"], ["2026-11-25.csv"], ["2026-11-25.json", "2026-11-25.csv"]):
            with self.subTest(names=names):
                (self.repo / monthly.REVISIONS).mkdir(parents=True, exist_ok=True)
                for name in names:
                    (self.repo / monthly.REVISIONS / name).write_text("as it was merged\n")
                self.built.clear()
                on_file = " and ".join(f"published/revisions/{name}" for name in names)
                with self.assertRaisesRegex(monthly.MonthlyError, re.escape(f"{on_file} {'is' if len(names) == 1 else 'are'} already on file for the pull of 2026-11-25, "
                                                                           "and an entry of the corrections log is not edited or removed: nothing is proposed.")):
                    self.propose("2026-11-25")
                self.assertEqual(self.built, [])                # refused before an edition is built
                self.assertEqual(self.record(), monthly.Published("2026-10-28", "2026-09"))
                for name in names:
                    self.assertEqual((self.repo / monthly.REVISIONS / name).read_text(), "as it was merged\n")
                shutil.rmtree(self.repo / monthly.REVISIONS)
        # A note for another day is no obstacle: each pull leaves its own.
        (self.repo / monthly.REVISIONS).mkdir(parents=True)
        (self.repo / monthly.REVISIONS / "2026-10-28.json").write_text("{}\n")
        self.assertTrue(self.propose("2026-11-25")["propose"])
        self.assertEqual((self.repo / monthly.REVISIONS / "2026-10-28.json").read_text(), "{}\n")

    def test_nothing_is_proposed_when_an_edition_cannot_be_built(self):
        with mock.patch.object(job, "build", lambda snapshot, month, out, latest, fonts, revisions=None: (1, "a fault") if month == "2025-03" else (0, "")):
            with self.assertRaisesRegex(monthly.MonthlyError, "1 of 33 editions could not be built from the pull of 2026-11-25: 2025-03. Nothing is proposed."):
                self.propose("2026-11-25")
        self.assertEqual(self.record(), monthly.Published("2026-10-28", "2026-09"))
        self.assertFalse((self.repo / monthly.REVISIONS).exists())
        self.assertFalse((self.notes / "proposal.json").exists())

    def test_with_no_day_it_is_todays_pull_through_the_bucket(self):
        with mock.patch.object(pull, "today", return_value="2026-11-25"):
            result = self.propose(None)
        self.assertEqual((result["propose"], result["snapshot"]), (True, "2026-11-25"))

    def test_a_published_pull_missing_from_the_bucket_stops_the_work(self):
        self.published("2026-10-01", "2026-08")
        with self.assertRaisesRegex(store.StoreError, "the bucket holds no snapshot for 2026-10-01"):
            self.propose("2026-11-25")
        self.assertEqual(self.record(), monthly.Published("2026-10-01", "2026-08"))

    def command(self, argv):
        said, failed = io.StringIO(), io.StringIO()
        city = Tables(self.pulls[argv[argv.index("--day") + 1]])
        with mock.patch.object(store.Bucket, "from_environment", side_effect=lambda name=store.BUCKET: self.shelf), \
                mock.patch.object(pull, "Service", return_value=mock.Mock(ask=city.ask)), contextlib.redirect_stdout(said), contextlib.redirect_stderr(failed):
            code = monthly.main([str(Path(self.work.name) / "snapshots"), "--repo", str(self.repo), "--out", str(Path(self.work.name) / "site"),
                                 "--notes", str(self.notes), *argv])
        return code, said.getvalue(), failed.getvalue()

    def test_the_command_is_told_the_spanish_sites_folder_and_where_each_preview_will_be(self):
        asked = []

        def build(snapshot, month, out, latest, fonts, revisions=None, **more):
            asked.append(more)
            return 0, ""
        under = ["--english-previews", "sazips.pages.dev", "--spanish-previews", "sazips-es.pages.dev"]
        with mock.patch.object(job, "build", build):
            # Where the previews are served without a folder for the Spanish site: refused before the bucket is asked, and nothing is written.
            code, _, failed = self.command(["--day", "2026-11-25", *under])
            self.assertEqual(code, 2)
            self.assertIn("an English page names the Spanish site only in a run that builds it too", failed)
            self.assertFalse(self.notes.exists())
            self.assertEqual(asked, [])
            code, said, failed = self.command(["--day", "2026-11-25", "--spanish", "site-es", *under])
            self.assertEqual((code, failed), (0, ""))
            self.assertEqual(asked[0], {"spanish": "site-es", "english_at": "https://edition-2026-10.sazips.pages.dev",
                                        "spanish_at": "https://edition-2026-10.sazips-es.pages.dev"})
            self.assertIn("2026-10: built in English and Spanish", said)
            # A host and nothing else: an address, a path or a capital is refused before anything is asked.
            for option in ("--english-previews", "--spanish-previews"):
                for bad in ("https://sazips.pages.dev", "sazips.pages.dev/", "sazips.pages.dev/x", "Sazips.pages.dev", "sazips pages.dev", ""):
                    with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()) as refused:
                        monthly.main(["snapshots", "--out", "site", "--notes", "notes", "--spanish", "site-es", option, bad])
                    self.assertIn("is not a host previews are served under", refused.getvalue(), bad)

    def test_the_command_proposes_says_so_and_ends_well(self):
        code, said, failed = self.command(["--day", "2026-11-25"])
        self.assertEqual((code, failed), (0, ""))
        self.assertIn("The October 2026 edition: the pull of 2026-11-25 is proposed", said)
        self.assertTrue(json.loads((self.notes / "proposal.json").read_text())["propose"])

    def test_the_command_ends_well_when_there_is_nothing_to_propose_and_by_hand_can_be_told_to_propose(self):
        code, said, _ = self.command(["--day", "2026-11-03"])
        self.assertEqual((code, json.loads((self.notes / "proposal.json").read_text())["propose"]), (0, False))
        self.assertIn("Nothing is proposed.", said)
        code, _, _ = self.command(["--day", "2026-11-03", "--even-without-a-new-month"])
        self.assertEqual((code, json.loads((self.notes / "proposal.json").read_text())["propose"]), (0, True))

    def test_the_command_says_why_it_stopped(self):
        self.published("2026-11-25", "2026-10")
        code, _, failed = self.command(["--day", "2026-11-03"])
        self.assertEqual(code, 2)
        self.assertIn("is older than the one the site is built from", failed)


if __name__ == "__main__":
    unittest.main()
