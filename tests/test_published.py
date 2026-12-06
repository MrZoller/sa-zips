"""The record of what is published, and whether a month is due (sazips/published.py)."""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sazips import months, published, sentences, store
from sazips.published import Published

REPO = Path(__file__).parent.parent
HEADER = "checked_at,file,result,rows,first_record,last_record,months,cells,cells_changed,cells_new,cells_gone,months_new,city_last_modified,stamp_in_file,note"


def check(day, file, last, result="ok"):
    """One line of the watch's checks.csv: a file as the watch read it that day. A failed check holds no newest record."""
    return f"{day}T23:20:04Z,{file},{result},1,2023-01-01,{last},46,2880,0,0,0,,2026-11-30T11:30:17,,"


class TheRecord(unittest.TestCase):
    def test_it_is_written_and_read_back(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "site.toml"
            path.write_text(Published("2026-12-03", "2026-11").text())
            self.assertEqual(Published.read(path), Published("2026-12-03", "2026-11"))
            self.assertIn("Only a pull request the owner merges changes this file", path.read_text())

    def test_the_repositorys_own_record_names_a_pull_and_the_edition_it_builds(self):
        record = Published.read(REPO / published.RECORD)
        self.assertEqual(store.a_day(record.snapshot), record.snapshot)
        self.assertLess(record.edition, record.snapshot[:7])        # a month is whole only once it is over

    def test_a_record_that_is_missing_or_cannot_be_read_stops_the_work(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "site.toml"
            with self.assertRaisesRegex(published.RecordError, "is missing: it names the pull the site is built from"):
                Published.read(path)
            for text in ('snapshot = "2026-12-03"\n', 'snapshot = "yesterday"\nedition = "2026-11"\n', 'snapshot = "2026-12-03"\nedition = "2026-13"\n',
                         'snapshot = "2026-12-03"\nedition = 11\n', "snapshot = \n", 'snapshot = "2026-02-31"\nedition = "2026-01"\n',
                         'snapshot = 20261203\nedition = "2026-11"\n'):
                with self.subTest(text=text):
                    path.write_text(text)
                    with self.assertRaisesRegex(published.RecordError, "cannot be read"):
                        Published.read(path)

    def test_the_mark_is_drawn_for_the_months_the_site_will_need_next(self):
        # An edition cannot be built without its month's postmark (scripts/mkmark.py). The job runs the tests before it
        # asks the city anything, so a mark that is missing stops it there and not after a pull.
        # The mark names its month, so each language has its own, in a folder under its code: one run of the script draws both.
        record = Published.read(REPO / published.RECORD)
        for language in sentences.LANGUAGES:
            folder = REPO / "design" / "logo" / ("" if language == "en" else language)
            for month in months.span(months.shift(record.edition, 1), months.shift(record.edition, 6)):
                self.assertTrue((folder / f"postmark-{month}.svg").is_file(), f"draw the mark for {month} ({language}): scripts/mkmark.py")

    def test_asking_needs_nothing_installed(self):
        # The job asks whether a month is due before it installs anything.
        done = subprocess.run([sys.executable, "-c", "import sys, sazips.published; print('jinja2' in sys.modules)"], cwd=REPO, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "False"), done.stderr)


class IsAMonthDue(unittest.TestCase):
    """The site's newest edition is October 2026. The watch's record of its checks says how far each file runs."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.checks = Path(self.folder.name) / "checks.csv"
        self.site = Published("2026-11-30", "2026-10")

    def record(self, *lines):
        self.checks.write_text("\n".join([HEADER, *lines]) + "\n")
        return published.due(self.site, self.checks)

    def test_no_month_is_due_while_both_files_end_where_the_site_does(self):
        month, why = self.record(check("2026-11-30", "offenses", "2026-10-31"), check("2026-11-30", "calls", "2026-10-31"))
        self.assertEqual((month, why), (None, "No month is due: the offenses file runs to 2026-10-31 and the calls file to 2026-10-31, "
                                              "as the daily watch read them on 2026-11-30. The site's newest edition is 2026-10."))

    def test_a_month_is_due_once_both_files_run_to_its_last_day(self):
        month, why = self.record(check("2026-12-01", "offenses", "2026-10-31"), check("2026-12-01", "calls", "2026-10-31"),
                                 check("2026-12-04", "offenses", "2026-11-30"), check("2026-12-04", "calls", "2026-11-30"))
        self.assertEqual((month, why), ("2026-11", "2026-11 is due: the offenses file runs to 2026-11-30 and the calls file to 2026-11-30, "
                                                   "as the daily watch read them on 2026-12-04. The site's newest edition is 2026-10."))

    def test_one_file_with_the_month_is_not_enough(self):
        self.assertIsNone(self.record(check("2026-12-02", "offenses", "2026-11-30"), check("2026-12-02", "calls", "2026-10-31"))[0])
        self.assertIsNone(self.record(check("2026-12-02", "offenses", "2026-10-31"), check("2026-12-02", "calls", "2026-11-30"))[0])

    def test_a_month_that_has_arrived_in_part_is_not_due_until_it_is_whole(self):
        self.assertIsNone(self.record(check("2026-12-02", "offenses", "2026-11-30"), check("2026-12-02", "calls", "2026-11-18"))[0])
        self.assertEqual(self.record(check("2026-12-02", "offenses", "2026-11-30"), check("2026-12-02", "calls", "2026-11-18"),
                                     check("2026-12-05", "offenses", "2026-11-30"), check("2026-12-05", "calls", "2026-11-30"))[0], "2026-11")

    def test_it_stays_due_every_day_until_the_site_has_it(self):
        lines = [check("2026-12-04", "offenses", "2026-11-30"), check("2026-12-04", "calls", "2026-11-30"),
                 check("2026-12-05", "offenses", "2026-11-30"), check("2026-12-05", "calls", "2026-11-30")]
        self.assertEqual(self.record(*lines)[0], "2026-11")
        self.site = Published("2026-12-05", "2026-11")      # the owner merged November
        self.assertIsNone(self.record(*lines)[0])

    def test_a_check_that_failed_is_passed_over_for_the_reading_before_it(self):
        month, why = self.record(check("2026-12-04", "offenses", "2026-11-30"), check("2026-12-04", "calls", "2026-11-30"),
                                 check("2026-12-05", "offenses", "", "failed"), check("2026-12-05", "calls", "", "failed"))
        self.assertEqual(month, "2026-11")
        self.assertIn("as the daily watch read them on 2026-12-04", why)

    def test_two_months_that_arrived_together_are_due_as_the_newest(self):
        self.assertEqual(self.record(check("2027-01-05", "offenses", "2026-12-31"), check("2027-01-05", "calls", "2026-12-31"))[0], "2026-12")

    def test_a_record_with_no_reading_of_a_file_stops_the_work(self):
        with self.assertRaisesRegex(published.RecordError, "holds no reading of the calls file"):
            self.record(check("2026-12-04", "offenses", "2026-11-30"))
        with self.assertRaisesRegex(published.RecordError, "cannot be read as the watch's record"):
            published.due(self.site, Path(self.folder.name) / "nothing.csv")

    def command(self, *argv):
        said, reasons = io.StringIO(), io.StringIO()
        record = Path(self.folder.name) / "site.toml"
        record.write_text(self.site.text())
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(reasons):
            code = published.main([*argv, "--record", str(record)])
        return code, said.getvalue(), reasons.getvalue()

    def test_the_command_prints_the_month_alone_and_gives_its_reason_apart(self):
        self.record(check("2026-12-04", "offenses", "2026-11-30"), check("2026-12-04", "calls", "2026-11-30"))
        code, said, reasons = self.command("due", str(self.checks))
        self.assertEqual((code, said), (0, "2026-11\n"))
        self.assertIn("2026-11 is due:", reasons)
        self.record(check("2026-12-04", "offenses", "2026-10-31"), check("2026-12-04", "calls", "2026-10-31"))
        code, said, reasons = self.command("due", str(self.checks))
        self.assertEqual((code, said), (0, "\n"))
        self.assertIn("No month is due:", reasons)

    def test_the_command_says_which_pull_the_site_is_built_from(self):
        self.assertEqual(self.command("snapshot")[:2], (0, "2026-11-30\n"))
        self.assertEqual(self.command()[:2], (0, "The site is built from the city's files as pulled on 2026-11-30. Its newest edition is 2026-10.\n"))

    def test_the_command_stops_on_a_record_it_cannot_read(self):
        code, said, reasons = self.command("due", str(Path(self.folder.name) / "nothing.csv"))
        self.assertEqual((code, said), (2, ""))
        self.assertIn("cannot be read", reasons)


if __name__ == "__main__":
    unittest.main()
