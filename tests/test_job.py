"""The one command: an edition is built from a snapshot of the city's files, cut at the edition's month.

No test asks the city anything. The snapshots here are the made-up city's (tests/test_pull.py) and one put together
from the pinned tables, which builds the same pages the pinned tables build when the builder is handed them itself.
"""

import contextlib
import csv
import filecmp
import html
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sazips import job, months, pull
from sazips.site import build as site
from tests import test_pull

FIXTURES = Path(__file__).parent / "fixtures"
COUNTS, CALL_TABLES = FIXTURES / "counts-2026-11-25", FIXTURES / "calls-2026-11-25"
TYPES = FIXTURES / "types-2026-11-25" / "worked-examples.csv"
AREAS, REPORTS = FIXTURES / "areas-2026-11-25" / "areas.csv", FIXTURES / "reports-2026-11-25" / "reports.csv"
GROUPS = FIXTURES / "groups-2026-11-26" / "offense-groups.csv"
CITY = ["--city-types", str(FIXTURES / "types-2026-11-25" / "city-offenses.csv"), "--city-waits", str(CALL_TABLES / "city-waits.csv")]
MONTH, PULLED = "2026-10", "2026-11-25"
quiet = lambda line: None


def read(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


def manifest(folder, pulled, last, held, offenses_last=None):
    """Give a folder of tables the manifest a pull would, and read it as a snapshot."""
    folder = Path(folder)
    files = {"offenses": {"rows": 1, "first": "2023-01-01", "last": offenses_last or last}, "calls": {"rows": 1, "first": "2023-01-01", "last": last}}
    tables = {path.relative_to(folder).as_posix(): {"bytes": path.stat().st_size, "sha256": pull.checksum(path)} for path in folder.rglob("*.csv")}
    (folder / pull.MANIFEST).write_text(json.dumps({"pulled": pulled, "files": files, "months": held, "tables": tables}))
    return job.Snapshot.load(folder)


# The made-up city's records are from September and October 2026. One offense and one call in August 2025 give those
# two months the 13 months behind them that an edition needs.
EARLIER = ([test_pull.offense("2025-08-15", "78201", "Arson", "PROPERTY", "R0")], [test_pull.call("2025-08-15 12:00:00.000", "78201", "Burglary")])


def made_up(folder):
    """A snapshot of the made-up city: its files start in August 2025, so its editions are September and October 2026."""
    city = test_pull.City(test_pull.OFFENSES + EARLIER[0], test_pull.CALLS + EARLIER[1])
    return job.Snapshot.load(pull.pull(folder, city.ask, "2026-11-29", say=quiet))


def pinned(folder):
    """A snapshot put together from the pinned tables, laid out the way a pull lays one out."""
    folder = Path(folder)
    for name in ("offenses.csv", "calls.csv"):
        (folder / name).write_bytes((COUNTS / name).read_bytes())
    (folder / "reports.csv").write_bytes(REPORTS.read_bytes())
    (folder / "offense-groups.csv").write_bytes(GROUPS.read_bytes())
    for file, name in (("offenses", "offense-types.csv"), ("calls", "call-kinds.csv")):
        pull.write(folder / name, ["zip", "month", "type", "count"],
                   ([row["zip"], row["month"], row["type"], row["count"]] for row in read(TYPES) if row["file"] == file))
    # The pinned patrol areas are already summed over the 12 months to October: a snapshot gives them month by month.
    pull.write(folder / "areas.csv", ["zip", "month", "area", "count"], ([row["zip"], MONTH, row["area"], row["count"]] for row in read(AREAS)))
    for name in job.CALL_TABLES:
        by_month = {}
        for row in read(CALL_TABLES / name):
            by_month.setdefault(row["month"], []).append(row)
        for month, rows in by_month.items():
            (folder / "calls" / month).mkdir(parents=True, exist_ok=True)
            pull.write(folder / "calls" / month / name, list(rows[0]), (list(row.values()) for row in rows))
    return manifest(folder, PULLED, "2026-10-31", months.span("2023-01", MONTH))


def every_file(folder):
    return sorted(str(path.relative_to(folder)) for path in Path(folder).rglob("*") if path.is_file())


class TheSnapshot(unittest.TestCase):
    def test_a_folder_with_no_manifest_is_not_a_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(job.SnapshotError, "has no manifest.json.*Pull again"):
                job.Snapshot.load(folder)

    def test_a_snapshot_changed_since_its_pull_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = made_up(folder)
            with open(snapshot.folder / "offenses.csv", "a") as table:
                table.write("78201,2026-10,1\n")
            (snapshot.folder / "calls" / "2026-09" / "waits.csv").unlink()
            with self.assertRaisesRegex(job.SnapshotError, "not as it was pulled: 2 of its 52 tables are missing or changed, calls/2026-09/waits.csv, offenses.csv"):
                job.Snapshot.load(snapshot.folder)

    def test_the_newest_edition_is_the_newest_month_both_files_hold_to_its_last_day(self):
        held = months.span("2023-01", "2026-11")
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(manifest(folder, "2026-11-29", "2026-10-31", held).newest, "2026-10")
            self.assertEqual(manifest(folder, "2026-12-03", "2026-11-12", held).newest, "2026-10")     # November has begun, and is not whole
            self.assertEqual(manifest(folder, "2026-12-29", "2026-11-30", held).newest, "2026-11")
            # The calls run to the end of November and the offenses stop short of it: November is not an edition yet.
            behind = manifest(folder, "2026-12-29", "2026-11-30", held, offenses_last="2026-11-28")
            self.assertEqual(behind.newest, "2026-10")

    def test_the_first_edition_is_the_first_month_the_rule_can_judge(self):
        # The city's files start in January 2023. The rule needs 13 months behind a month: the 12 of its usual range and
        # the month before it. So the site's history starts in February 2024, and the 13 months before it have no edition.
        with tempfile.TemporaryDirectory() as folder:
            snapshot = manifest(folder, "2026-11-29", "2026-10-31", months.span("2023-01", "2026-10"))
            self.assertEqual((snapshot.first, snapshot.editions[0], snapshot.editions[-1], len(snapshot.editions)), ("2024-02", "2024-02", "2026-10", 33))
            with self.assertRaisesRegex(job.JobError, "has editions from 2024-02 to 2026-10, not 2024-01: the first is the first month with 13 months"):
                job.build(snapshot, "2024-01", "out")


class TheCut(unittest.TestCase):
    def test_an_edition_sees_nothing_after_its_month(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as work:
            tables = job.cut(made_up(folder), "2026-09", work)
            for name in job.CUT_AT_THE_MONTH:       # every month up to the edition's, and none after it
                self.assertEqual({row["month"] for row in read(tables[name])}, {"2025-08", "2026-09"}, name)
            for name in job.CALL_TABLES:            # the 12 months that end with it: August 2025 is before them
                self.assertEqual({row["month"] for row in read(tables[name])}, {"2026-09"}, name)
            self.assertEqual([tuple(row.values()) for row in read(tables["areas.csv"])], [("78201", "NORTH", "5"), ("78202", "EAST", "1")])
            self.assertEqual(tables["offense-groups.csv"].read_text(), "type,against\nArson,PROPERTY\nAssault Offenses,PERSON\nLarceny/Theft Offenses,PROPERTY\n")

    def test_areas_and_calls_are_read_from_the_twelve_months_that_end_with_the_edition(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as work:
            tables = job.cut(made_up(folder), "2026-10", work)
            self.assertEqual([tuple(row.values()) for row in read(tables["areas.csv"])], [("78201", "NORTH", "7"), ("78202", "EAST", "2")])
            self.assertEqual([row["month"] for row in read(tables["starts.csv"])], ["2026-09", "2026-09", "2026-10", "2026-10"])
            self.assertEqual(sum(int(row["count"]) for row in read(tables["waits.csv"])), 5)

    def test_a_year_with_no_calls_on_file_cannot_be_cut(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as work:
            with self.assertRaisesRegex(job.JobError, "holds no calls for the 12 months to 2024-06"):
                job.cut(made_up(folder), "2024-06", work)

    def test_a_zip_gets_a_brief_when_it_has_a_map_and_calls(self):
        with tempfile.TemporaryDirectory() as folder:
            locators, waits = Path(folder) / "locators", Path(folder) / "waits.csv"
            locators.mkdir()
            for zip_code in ("78201", "78299"):     # two zips with a map
                (locators / f"{zip_code}.json").write_text((job.coverage.MEASURED / "78213.json").read_text().replace("78213", zip_code))
            pull.write(waits, ["zip", "month", "type", "hour", "seconds", "count"], [("78201", "2026-10", "Emergency", 8, 120, 1),
                                                                                    ("78202", "2026-10", "Emergency", 8, 120, 1)])
            self.assertEqual(job.briefed({"waits.csv": waits}, locators), ["78201"])     # 78299 has no calls, and 78202 no map


class AnEdition(unittest.TestCase):
    def test_the_command_builds_the_pages_the_pinned_tables_build(self):
        # The pinned tables hold two zips' calls, so both builds are handed the city's own tables as well.
        direct = [str(COUNTS / "offenses.csv"), str(AREAS), MONTH, "--pulled", PULLED, "--types", str(TYPES), "--reports", str(REPORTS),
                  "--groups", str(GROUPS), "--calls", str(COUNTS / "calls.csv"), "--kinds", str(TYPES), "--waits", str(CALL_TABLES / "waits.csv"),
                  "--outcomes", str(CALL_TABLES / "outcomes.csv"), "--starts", str(CALL_TABLES / "starts.csv"),
                  "--briefs", "78213", "78239", "--has-brief", "78213", "78239", "--latest"]
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as ours, \
                tempfile.TemporaryDirectory() as theirs, contextlib.redirect_stdout(io.StringIO()):
            tables = job.cut(pinned(folder), MONTH, work)
            zips = job.briefed(tables)
            self.assertEqual(zips, ["78213", "78239"])
            self.assertEqual(site.main(job.arguments(tables, MONTH, PULLED, ours, True, zips) + CITY), 0)
            self.assertEqual(site.main(direct + CITY + ["--out", theirs]), 0)
            self.assertEqual(every_file(ours), every_file(theirs))
            self.assertIn("78213/2026-10/index.html", every_file(ours))
            self.assertEqual(filecmp.cmpfiles(ours, theirs, every_file(ours), shallow=False)[1:], ([], []))

    def test_the_site_has_a_not_found_page_whose_links_open_what_the_site_has(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as out:
            snapshot = pinned(folder)
            self.assertEqual(job.build(snapshot, "2026-10", out, latest=True), (0, ""))
            page = (Path(out) / "404.html").read_text()
            found = [address for address in re.findall(r'(?:href|src)="([^"]*)"', page) if address.startswith("/")]
            # The host serves the page at any address, so each link is followed from the top of the site.
            at = lambda address: Path(out) / address.strip("/")
            opens = lambda address: at(address).is_file() or (at(address) / "index.html").is_file()
            missing = [address for address in found if not opens(address)]
            # Not built yet, here as on every page: the Spanish copy (step 4 of the road to Version 1).
            self.assertEqual(missing, ["/es/2026-10/"])
            for address in ("/", "/assets/site.css", "/favicon.ico", "/questions", "/methods", "/corrections", "/about"):
                self.assertIn(address, found)

    def test_the_corrections_log_is_built_from_the_folder_of_notes_the_job_is_told(self):
        from tests.test_corrections import note
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as notes:
            snapshot = pinned(folder)
            # Told nothing, the builder reads the checkout's own notes, and the job names no folder.
            self.assertNotIn("--revisions", job.arguments(job.cut(snapshot, "2026-10", folder + "/cut"), "2026-10", snapshot.pulled, out, True, []))
            (Path(notes) / "2026-12-08.json").write_text(json.dumps(note(tables={"offenses.csv": (3, ["2026-09"])})))
            (Path(notes) / "2026-12-08.csv").write_text("table,month,row,before,after\n")
            self.assertEqual(job.build(snapshot, "2026-10", out, latest=True, revisions=notes), (0, ""))
            page = (Path(out) / "corrections" / "index.html").read_text()
            self.assertIn("3 published figures changed", page)
            self.assertIn("The December pull differs from 3 figures published here, for September.", page)
            self.assertTrue((Path(out) / "corrections" / "2026-12-08.csv").is_file())
            # A note the log cannot read stops the build, and says which note.
            (Path(notes) / "2026-12-09.json").write_text("{}")
            code, said = job.build(snapshot, "2026-10", out, latest=True, revisions=notes)
            self.assertEqual(code, 2)            # the builder knows why it cannot build, and says so
            self.assertIn("2026-12-09.json: the note does not hold what a revision note holds", said)

    def test_the_site_has_the_list_of_every_zip_and_its_links_open_what_the_site_has(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as out:
            self.assertEqual(job.build(pinned(folder), "2026-10", out, latest=True), (0, ""))
            there = Path(out) / "2026-10" / "zips" / "index.html"
            page = there.read_text()
            at = lambda address: (there.parent / address).resolve()
            opens = lambda address: at(address).is_file() or (at(address) / "index.html").is_file()
            ours = [address for address in re.findall(r'(?:href|src)="([^"]*)"', page) if not address.startswith("http")]
            # Not built yet, here as on every page: the Spanish copy (step 4 of the road to Version 1).
            self.assertEqual([address for address in ours if not opens(address)], ["../../es/2026-10/zips"])
            # The pinned tables build two zips' briefs and three zips' receipts: a row opens a brief only for those two.
            self.assertEqual(re.findall(r'<a class="zip-row[^"]*" href="([^"]+)"', page), ["../../78213/2026-10", "../../78239/2026-10"])
            self.assertEqual(re.findall(r'href="([^"]+)">How we know</a>', page),
                             ["../../78235/2026-10/offenses", "../../78216/2026-10/offenses", "../../78240/2026-10/offenses"])
            self.assertEqual(len(re.findall(r'<a class="text-link" href="https://data\.sanantonio\.gov/[^"]+">The city\'s records</a>', html.unescape(page))), 62)

    def test_the_builder_is_told_the_month_the_day_of_the_pull_and_which_zips_have_a_brief(self):
        told = []
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(job, "briefed", return_value=["78201"]), \
                mock.patch.object(site, "main", side_effect=lambda argv: told.append(argv) or 0):
            snapshot = made_up(folder)
            self.assertEqual(job.build(snapshot, "2026-10", "out", latest=True), (0, ""))
            self.assertEqual(job.build(snapshot, "2026-09", "out"), (0, ""))
        newest, older = told
        self.assertEqual(newest[2:7], ["2026-10", "--pulled", "2026-11-29", "--out", "out"])
        self.assertEqual(newest[newest.index("--briefs"):], ["--briefs", "78201", "--has-brief", "78201", "--editions", "2026-09", "2026-10", "--latest"])
        self.assertEqual((older[2], "--latest" in older), ("2026-09", False))
        # The older edition's tables stop at September. It is told October exists, by name, for its month picker.
        self.assertEqual(older[older.index("--editions"):], ["--editions", "2026-09", "2026-10"])

    def test_every_editions_month_picker_lists_every_edition_and_an_older_one_can_leave_for_a_newer(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as out:
            snapshot = pinned(folder)
            for month in ("2026-09", "2026-10"):
                self.assertEqual(job.build(snapshot, month, out, latest=month == snapshot.newest), (0, ""))
            options = lambda path: re.findall(r'<option value="([^"]+)"( selected)?>([^<]+)</option>', (Path(out) / path).read_text())
            every = [words for _, _, words in options("2026-10/index.html")]
            self.assertEqual((len(every), every[0], every[-1]), (33, "October 2026", "February 2024"))
            # September's tables stop at September. Its picker still lists October, first, and opens it.
            september = options("2026-09/index.html")
            self.assertEqual([words for _, _, words in september], every)
            self.assertEqual(september[:2], [("../2026-10/", "", "October 2026"), ("../2026-09/", " selected", "September 2026")])
            self.assertTrue((Path(out) / "2026-09" / "../2026-10/" / "index.html").resolve().is_file())
            self.assertEqual(options("index.html")[:2], [("2026-10/", " selected", "October 2026"), ("2026-09/", "", "September 2026")])
            # Told that October exists, the September page still says nothing from it.
            page = re.sub(r"<option[^>]*>[^<]*</option>", "", (Path(out) / "2026-09/index.html").read_text())
            self.assertIn("normal September", page)
            self.assertNotIn("October 2026", page)
            self.assertNotIn("2026-10", page)

    def test_what_the_builder_says_when_it_cannot_build_is_handed_back(self):
        def refuses(argv):
            print("78201 has 11 months before 2026-10; the rule needs 13", file=site.sys.stderr)
            return 2
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(job, "briefed", return_value=[]), mock.patch.object(site, "main", refuses):
            self.assertEqual(job.build(made_up(folder), "2026-10", "out"), (2, "78201 has 11 months before 2026-10; the rule needs 13"))

    def test_a_fault_in_the_code_is_handed_back_with_the_line_it_came_from(self):
        def faulty(argv):
            return job.header(Path("no such table"))      # any error the builder does not expect
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(job, "briefed", return_value=[]), mock.patch.object(site, "main", faulty):
            code, said = job.build(made_up(folder), "2026-10", "out")
        self.assertEqual(code, 1)
        self.assertRegex(said, r"^FileNotFoundError: .*no such table.* \(job\.py, line \d+\)$")

    def test_a_month_the_snapshot_does_not_hold_whole_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(job.JobError, "has editions from 2026-09 to 2026-10, not 2026-11"):
                job.build(made_up(folder), "2026-11", "out")


class BothSites(unittest.TestCase):
    """With a folder for the Spanish site, an edition is built in English and then in Spanish, from the same cut of the same pull, and
    each site's pages are told where the other will be served."""

    ENGLISH_AT, SPANISH_AT = "https://preview.sazips.pages.dev", "https://preview.sazips-es.pages.dev"

    def told(self, main=None, **options):
        """What the builder is told, build by build, and what the job hands back."""
        told = []
        main = main or (lambda argv: 0)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(job, "briefed", return_value=["78201"]), \
                mock.patch.object(site, "main", side_effect=lambda argv: told.append(list(argv)) or main(argv)):
            back = job.build(made_up(folder), "2026-10", "out", latest=True, **options)
        return told, back

    def test_the_builder_is_told_spanish_for_the_second_site_and_where_the_other_site_is(self):
        (english, spanish), back = self.told(spanish="out-es", english_at=self.ENGLISH_AT, spanish_at=self.SPANISH_AT)
        self.assertEqual(back, (0, ""))
        self.assertEqual(english[english.index("--out"):english.index("--out") + 2], ["--out", "out"])
        self.assertEqual(spanish[spanish.index("--out"):spanish.index("--out") + 2], ["--out", "out-es"])
        self.assertEqual(english[english.index("--latest"):], ["--latest", "--other-site", self.SPANISH_AT])          # English is not named: it is the default
        self.assertEqual(spanish[spanish.index("--latest"):], ["--latest", "--language", "es", "--other-site", self.ENGLISH_AT])
        # The same cut of the same pull: but for its folder, its language and the other site, each is told what the other is.
        rest = lambda argv: [word for word in argv[:argv.index("--latest") + 1] if word not in ("out", "out-es")]
        self.assertEqual(rest(english), rest(spanish))
        self.assertTrue(english[0].endswith("offenses.csv"))

    def test_not_told_where_the_sites_are_neither_build_names_the_other(self):
        (english, spanish), _ = self.told(spanish="out-es")
        self.assertNotIn("--other-site", english + spanish)
        self.assertEqual(spanish[-2:], ["--language", "es"])
        (alone,), _ = self.told()
        tables = lambda argv: [Path(word).name if word.endswith(".csv") else word for word in argv]      # each build cuts in a folder of its own
        self.assertEqual(tables(alone), tables(english))    # the English site is built as it is with no Spanish one

    def test_told_only_where_the_english_site_is_the_english_pages_still_name_no_spanish_site(self):
        (english, spanish), _ = self.told(spanish="out-es", english_at=self.ENGLISH_AT)
        self.assertNotIn("--other-site", english)
        self.assertEqual(spanish[-2:], ["--other-site", self.ENGLISH_AT])

    def test_the_spanish_site_is_not_tried_when_the_english_one_could_not_be_built(self):
        def refuses(argv):
            print("78201 has 11 months before 2026-10; the rule needs 13", file=site.sys.stderr)
            return 2
        told, back = self.told(refuses, spanish="out-es")
        self.assertEqual(len(told), 1)
        self.assertEqual(back, (2, "78201 has 11 months before 2026-10; the rule needs 13"))

    def test_what_stops_the_spanish_site_is_said_as_that(self):
        def refuses_spanish(argv):
            if "es" in argv:
                print("design/logo/es/postmark-2026-10.svg is missing: draw it with scripts/mkmark.py", file=site.sys.stderr)
                return 2
            return 0
        told, back = self.told(refuses_spanish, spanish="out-es")
        self.assertEqual(len(told), 2)
        self.assertEqual(back, (2, "the Spanish site: design/logo/es/postmark-2026-10.svg is missing: draw it with scripts/mkmark.py"))

        def faulty_spanish(argv):
            return job.header(Path("no such table")) if "es" in argv else 0
        _, (code, said) = self.told(faulty_spanish, spanish="out-es")
        self.assertEqual(code, 1)
        self.assertRegex(said, r"^the Spanish site: FileNotFoundError: .*no such table.* \(job\.py, line \d+\)$")

    def test_a_month_is_built_in_both_or_it_is_not_built(self):
        said, asked = [], []

        def build(snapshot, month, out, latest, fonts, **more):
            asked.append((month, out, more))
            return (2, job.IN_SPANISH + "no mark") if month == "2026-09" else (0, "")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(job, "build", build):
            snapshot = made_up(folder)
            failed = job.build_each(snapshot, snapshot.editions, "site", say=said.append, spanish="site-es", english_at=self.ENGLISH_AT, spanish_at=self.SPANISH_AT)
        self.assertEqual(failed, ["2026-09"])
        self.assertEqual(said, ["2026-09: not built: the Spanish site: no mark", "2026-10: built in English and Spanish"])
        self.assertEqual(asked[1], ("2026-10", "site", {"spanish": "site-es", "english_at": self.ENGLISH_AT, "spanish_at": self.SPANISH_AT}))

    def test_an_english_page_names_the_spanish_site_only_in_a_run_that_builds_it(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(job, "build", side_effect=AssertionError("something was built")):
            snapshot = made_up(folder)
            for told in ({"spanish_at": self.SPANISH_AT}, {"english_at": self.ENGLISH_AT}, {"english_at": self.ENGLISH_AT, "spanish_at": self.SPANISH_AT}):
                with self.assertRaisesRegex(job.JobError, "an English page names the Spanish site only in a run that builds it too"):
                    job.build_each(snapshot, snapshot.editions, "site", **told)
            for same in ("site", "./site", "site/"):
                with self.assertRaisesRegex(job.JobError, "the Spanish site cannot be built in site, where the English one is"):
                    job.build_each(snapshot, snapshot.editions, "site", spanish=same)


class TheCommand(unittest.TestCase):
    def run_it(self, argv, build):
        said, failed = io.StringIO(), io.StringIO()
        never = mock.patch.object(pull, "pull", side_effect=AssertionError("the city was asked"))
        with never, mock.patch.object(job, "build", build), contextlib.redirect_stdout(said), contextlib.redirect_stderr(failed):
            code = job.main(argv)
        return code, said.getvalue(), failed.getvalue()

    def test_the_newest_whole_month_is_built_as_the_sites_first_page(self):
        asked = []
        with tempfile.TemporaryDirectory() as folder:
            snapshot = made_up(folder)
            code, said, _ = self.run_it(["snapshots", "--snapshot", str(snapshot.folder), "--out", "site"],
                                        lambda *given, **more: asked.append((given[1:], more)) or (0, ""))
        self.assertEqual((code, asked), (0, [(("2026-10", "site"), {"latest": True, "fonts": None})]))
        self.assertIn("1 of 1 editions built under site, from the city's files as pulled on 2026-11-29", said)

    def test_with_a_folder_for_it_the_spanish_site_is_built_too(self):
        asked = []
        at = ["--english-at", "https://preview.sazips.pages.dev", "--spanish-at", "https://preview.sazips-es.pages.dev"]
        with tempfile.TemporaryDirectory() as folder:
            snapshot = made_up(folder)
            code, said, _ = self.run_it(["snapshots", "--snapshot", str(snapshot.folder), "--out", "site", "--spanish", "site-es", *at],
                                        lambda *given, **more: asked.append((given[1:], more)) or (0, ""))
            self.assertEqual((code, asked), (0, [(("2026-10", "site"), {"latest": True, "fonts": None, "spanish": "site-es",
                                                                       "english_at": "https://preview.sazips.pages.dev",
                                                                       "spanish_at": "https://preview.sazips-es.pages.dev"})]))
            self.assertEqual(said.splitlines(), ["2026-10: built in English and Spanish",
                                                 "1 of 1 editions built under site and, in Spanish, under site-es, from the city's files as pulled on 2026-11-29"])
            # Where a site will be served is https and a host, and is told only in a run that builds the Spanish site.
            never = lambda *given, **more: self.fail("something was built")
            code, _, failed = self.run_it(["snapshots", "--snapshot", str(snapshot.folder), "--out", "site", *at], never)
            self.assertEqual(code, 2)
            self.assertIn("an English page names the Spanish site only in a run that builds it too", failed)
            # And it is refused before the city is asked anything: a pull takes minutes.
            code, _, failed = self.run_it(["snapshots", "--out", "site", *at], never)
            self.assertEqual(code, 2)
            self.assertIn("an English page names the Spanish site only in a run that builds it too", failed)
            code, _, failed = self.run_it(["snapshots", "--out", "site", "--spanish", "./site"], never)
            self.assertEqual(code, 2)
            self.assertIn("the Spanish site cannot be built in site, where the English one is", failed)
            for option in ("--english-at", "--spanish-at"):
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()) as refused:
                    job.main(["snapshots", "--snapshot", str(snapshot.folder), "--spanish", "site-es", option, "http://es.sazips.com"])
                self.assertIn("is not where a site is served", refused.getvalue())

    def test_with_all_a_month_that_cannot_be_built_is_reported_and_the_rest_go_on(self):
        built = lambda snapshot, month, out, latest, fonts: (2, "not enough history") if month == "2026-09" else (0, "")
        with tempfile.TemporaryDirectory() as folder:
            code, said, failed = self.run_it(["snapshots", "--snapshot", str(made_up(folder).folder), "--all"], built)
        self.assertEqual(code, 1)
        self.assertEqual(said.splitlines()[:2], ["2026-09: not built: not enough history", "2026-10: built"])
        self.assertIn("1 of 2 editions built", said)
        self.assertEqual(failed.strip(), "not built: 2026-09")

    def test_a_snapshot_that_is_not_whole_stops_the_command(self):
        with tempfile.TemporaryDirectory() as folder:
            code, said, failed = self.run_it(["snapshots", "--snapshot", folder], lambda *given, **more: (0, ""))
        self.assertEqual((code, said), (2, ""))
        self.assertIn("has no manifest.json", failed)

    def test_with_no_snapshot_named_the_city_is_asked_and_the_pull_is_built_from(self):
        city, asked = test_pull.City(test_pull.OFFENSES + EARLIER[0], test_pull.CALLS + EARLIER[1]), []
        service = mock.Mock(ask=city.ask)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(pull, "Service", return_value=service), \
                mock.patch.object(pull, "today", return_value="2026-11-29"), contextlib.redirect_stdout(io.StringIO()) as said, \
                mock.patch.object(job, "build", lambda snapshot, month, out, latest, fonts: asked.append((snapshot.folder, month, latest)) or (0, "")):
            self.assertEqual(job.main([folder, "--month", "2026-09"]), 0)
            self.assertEqual(asked, [(Path(folder) / "2026-11-29", "2026-09", False)])
            self.assertTrue((Path(folder) / "2026-11-29" / pull.MANIFEST).exists())
        self.assertIn("as pulled on 2026-11-29", said.getvalue())

    def test_a_pull_that_fails_stops_the_command(self):
        with mock.patch.object(pull, "pull", side_effect=pull.PullError("the city's files changed while they were read")), \
                contextlib.redirect_stderr(io.StringIO()) as failed:
            self.assertEqual(job.main(["snapshots"]), 2)
        self.assertIn("changed while they were read", failed.getvalue())


if __name__ == "__main__":
    unittest.main()
