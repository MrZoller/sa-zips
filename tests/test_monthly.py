"""Proposing the month (sazips/monthly.py).

No test reaches the bucket, asks the city anything, or opens a pull request. The bucket is the shelf in memory from
tests/test_store.py, and the pulls are put together from the pinned tables, cut at one month or another.
"""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sazips import compare, job, monthly, months, pull, store
from sazips.snapshot import Snapshot
from tests import test_job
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
        for snapshot in (cls.september, cls.october, cls.half, cls.revised, cls.august):
            store.keep(cls.shelf, snapshot.folder, quiet)

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.repo, self.notes = Path(self.work.name) / "repo", Path(self.work.name) / "notes"
        (self.repo / "published").mkdir(parents=True)
        self.published("2026-10-28", "2026-09")
        self.built = []
        building = mock.patch.object(job, "build", lambda snapshot, month, out, latest, fonts: self.built.append(month) or (0, ""))
        building.start()
        self.addCleanup(building.stop)

    def published(self, snapshot, newest):
        (self.repo / monthly.RECORD).write_text(monthly.Published(snapshot, newest).text())

    def propose(self, day, **options):
        return monthly.propose(self.repo, Path(self.work.name) / "snapshots", self.shelf, never, Path(self.work.name) / "site", self.notes,
                               day=day, say=options.pop("say", quiet), **options)

    def record(self):
        return monthly.Published.read(self.repo / monthly.RECORD)

    def test_a_pull_that_holds_a_new_whole_month_is_proposed(self):
        said = []
        result = self.propose("2026-11-25", say=said.append)
        self.assertEqual({key: result[key] for key in ("propose", "snapshot", "edition", "new_months", "title", "branch", "preview", "files", "editions")}, {
            "propose": True, "snapshot": "2026-11-25", "edition": "2026-10", "new_months": ["2026-10"], "title": "The October 2026 edition",
            "branch": "edition/2026-10/2026-11-25", "preview": "edition-2026-10",
            "files": ["published/site.toml", "published/revisions/2026-11-25.json"], "editions": 33})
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
        self.assertIn("- No flag was recomputed straight from the city's service. That check is not built.", body)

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

    def test_nothing_is_proposed_when_an_edition_cannot_be_built(self):
        with mock.patch.object(job, "build", lambda snapshot, month, out, latest, fonts: (1, "a fault") if month == "2025-03" else (0, "")):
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
        with mock.patch.object(store.Bucket, "from_environment", side_effect=lambda name=store.BUCKET: self.shelf), \
                mock.patch.object(pull, "Service", return_value=mock.Mock(ask=never)), contextlib.redirect_stdout(said), contextlib.redirect_stderr(failed):
            code = monthly.main([str(Path(self.work.name) / "snapshots"), "--repo", str(self.repo), "--out", str(Path(self.work.name) / "site"),
                                 "--notes", str(self.notes), *argv])
        return code, said.getvalue(), failed.getvalue()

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
