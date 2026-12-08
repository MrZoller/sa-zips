"""Tests for the daily watch. They never touch the network.

    python -m unittest discover -s watch
"""

import csv
import tempfile
import unittest
from pathlib import Path

import watch
from watch import Reading, WatchError


def reading(counts, modified="2026-11-25T11:30:19", stamp="2026-11-01"):
    months = sorted(m for _, m in counts)
    return Reading(
        counts=dict(counts),
        rows=sum(counts.values()),
        first_record=f"{months[0]}-01",
        last_record=f"{months[-1]}-28",
        city_last_modified=modified,
        stamp_in_file=stamp,
    )


def readings(*sequence):
    """A stand-in for the city's service that returns each reading in turn."""
    queue = list(sequence)

    def reader(name):
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    reader.left = queue
    return reader


OCTOBER = {("78213", "2026-09"): 201, ("78213", "2026-10"): 171,
           ("78216", "2026-09"): 387, ("78216", "2026-10"): 411}


class Diff(unittest.TestCase):
    def test_no_change(self):
        self.assertEqual(watch.diff(OCTOBER, dict(OCTOBER)), [])

    def test_changed_new_and_gone(self):
        after = dict(OCTOBER)
        after[("78213", "2026-10")] = 173          # revised
        after[("78213", "2026-11")] = 180          # new
        del after[("78216", "2026-09")]            # gone
        self.assertEqual(watch.diff(OCTOBER, after), [
            ("78213", "2026-10", 171, 173),
            ("78213", "2026-11", None, 180),
            ("78216", "2026-09", 387, None),
        ])

    def test_new_months_ignores_blank_and_odd_months(self):
        after = dict(OCTOBER)
        after[("78213", "2026-11")] = 180
        after[("78213", "")] = 2
        self.assertEqual(watch.new_months(OCTOBER, after), ["2026-11"])


class CheckFile(unittest.TestCase):
    def check(self, stored, reader, **options):
        waits = []
        outcome = watch.check_file("offenses", stored, reader=reader,
                                   sleep=waits.append, **options)
        return outcome, waits

    def test_unchanged_file_is_read_once(self):
        reader = readings(reading(OCTOBER))
        outcome, waits = self.check(OCTOBER, reader)
        self.assertEqual((outcome.result, outcome.changes, waits), ("ok", [], []))

    def test_stamp_alone_is_not_a_change(self):
        reader = readings(reading(OCTOBER, modified="2026-11-26T11:30:02"))
        outcome, _ = self.check(OCTOBER, reader)
        self.assertEqual(outcome.changes, [])

    def test_change_is_believed_only_when_two_readings_agree(self):
        revised = dict(OCTOBER)
        revised[("78213", "2026-10")] = 173
        reader = readings(reading(revised), reading(revised))
        outcome, waits = self.check(OCTOBER, reader)
        self.assertEqual(outcome.changes, [("78213", "2026-10", 171, 173)])
        self.assertEqual(len(waits), 1)

    def test_file_still_loading_settles_on_the_later_reading(self):
        half = dict(OCTOBER)
        half[("78213", "2026-11")] = 40
        full = dict(OCTOBER)
        full[("78213", "2026-11")] = 180
        reader = readings(reading(half), reading(full), reading(full))
        outcome, _ = self.check(OCTOBER, reader)
        self.assertEqual(outcome.changes, [("78213", "2026-11", None, 180)])
        self.assertEqual(outcome.months_new, ["2026-11"])

    def test_file_that_never_settles_fails(self):
        steps = []
        for n in (10, 20, 30):
            step = dict(OCTOBER)
            step[("78213", "2026-11")] = n
            steps.append(reading(step))
        outcome, _ = self.check(OCTOBER, readings(*steps))
        self.assertEqual(outcome.result, "failed")
        self.assertIsNone(outcome.reading)

    def test_first_check_records_without_listing_changes(self):
        reader = readings(reading(OCTOBER), reading(OCTOBER))
        outcome, _ = self.check(None, reader)
        self.assertEqual((outcome.result, outcome.changes), ("first", []))

    def test_emptied_file_is_refused(self):
        nearly_empty = {("78213", "2026-10"): 3}
        reader = readings(reading(nearly_empty), reading(nearly_empty))
        outcome, _ = self.check(OCTOBER, reader)
        self.assertEqual(outcome.result, "failed")
        self.assertIn("--accept-shrink", outcome.note)

    def test_emptied_file_can_be_accepted_by_a_person(self):
        nearly_empty = {("78213", "2026-10"): 3}
        reader = readings(reading(nearly_empty), reading(nearly_empty))
        outcome, _ = self.check(OCTOBER, reader, accept_shrink=True)
        self.assertEqual(outcome.result, "ok")
        self.assertEqual(len(outcome.changes), 4)

    def test_service_error_fails_the_file(self):
        outcome, _ = self.check(OCTOBER, readings(WatchError("HTTP 403.")))
        self.assertEqual((outcome.result, outcome.note), ("failed", "HTTP 403."))


class Record(unittest.TestCase):
    def rows(self, path):
        with path.open(newline="") as handle:
            return list(csv.DictReader(handle))

    def test_first_check_then_a_revision_then_a_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)

            first = watch.check_file("offenses", None, sleep=lambda s: None,
                                     reader=readings(reading(OCTOBER), reading(OCTOBER)))
            watch.record(folder, "2026-11-25T23:17:00Z", [first])
            stored = watch.load_counts(folder / "counts" / "offenses.csv")
            self.assertEqual(stored, OCTOBER)
            self.assertFalse((folder / "changes.csv").exists())
            self.assertTrue((folder / "README.md").exists())

            revised = dict(OCTOBER)
            revised[("78213", "2026-10")] = 173
            revised[("78213", "2026-11")] = 180
            second = watch.check_file("offenses", stored, sleep=lambda s: None,
                                      reader=readings(reading(revised), reading(revised)))
            watch.record(folder, "2026-12-02T23:17:00Z", [second])
            self.assertEqual(watch.load_counts(folder / "counts" / "offenses.csv"), revised)
            self.assertEqual(self.rows(folder / "changes.csv"), [
                {"seen_at": "2026-12-02T23:17:00Z", "file": "offenses", "zip": "78213",
                 "month": "2026-10", "before": "171", "after": "173"},
                {"seen_at": "2026-12-02T23:17:00Z", "file": "offenses", "zip": "78213",
                 "month": "2026-11", "before": "", "after": "180"},
            ])

            failed = watch.check_file("offenses", revised, sleep=lambda s: None,
                                      reader=readings(WatchError("HTTP 403.")))
            watch.record(folder, "2026-12-03T23:17:00Z", [failed])
            self.assertEqual(watch.load_counts(folder / "counts" / "offenses.csv"), revised)

            checks = self.rows(folder / "checks.csv")
            self.assertEqual([c["result"] for c in checks], ["first", "ok", "failed"])
            self.assertEqual(
                (checks[1]["cells_changed"], checks[1]["cells_new"], checks[1]["months_new"]),
                ("1", "1", "2026-11"))
            self.assertEqual(checks[2]["note"], "HTTP 403.")
            for line in checks:
                self.assertEqual(list(line), watch.CHECKS_HEADER)

    def test_notice_only_when_a_month_arrives(self):
        quiet = watch.check_file("offenses", OCTOBER, reader=readings(reading(OCTOBER)))
        self.assertIsNone(watch.notice([quiet], "2026-11-26T23:17:00Z"))

        arrived = dict(OCTOBER)
        arrived[("78213", "2026-11")] = 180
        arrived[("78216", "2026-11")] = 400
        outcome = watch.check_file("offenses", OCTOBER, sleep=lambda s: None,
                                   reader=readings(reading(arrived), reading(arrived)))
        title, body = watch.notice([outcome], "2026-12-02T23:17:00Z")
        self.assertEqual(title, "New month in the city's files: November 2026")
        self.assertIn("580 records across 2 zip values", body)
        self.assertIn("2026-12-02", body)


def service(answer):
    """A stand-in for the city's service that gives one answer, or raises it, and keeps what it was asked."""
    asked = []

    def caller(action, payload):
        asked.append((action, payload))
        if isinstance(answer, Exception):
            raise answer
        return answer

    caller.asked = asked
    return caller


OFFENSES = watch.FILES["offenses"]["resource"]
THERE = {"id": watch.TABLE["view"], "resource_id": OFFENSES, "title": "Data Table", "view_type": "og_datatables_view"}
GONE = watch.Table("gone", "the city's service has no table by that id")


class TheCitysTable(unittest.TestCase):
    """The site's buttons for reported crime's records open the city's own table of the offenses file, by the city's
    id for it. The watch asks for the table by that id once a day and tells the owner when it is gone."""

    def test_it_asks_for_the_table_by_the_id_the_site_uses(self):
        caller = service(THERE)
        self.assertEqual(watch.check_table(caller), watch.Table("ok"))
        self.assertEqual(caller.asked, [("resource_view_show", {"id": "86d6f03f-939a-447b-885b-1899e54ac16b"})])
        self.assertEqual(watch.TABLE["file"], "offenses")           # the calls file has no table the site links

    def test_gone_when_the_city_has_no_table_by_that_id(self):
        found = watch.check_table(service(WatchError("resource_view_show: HTTP 404.", code=404)))
        self.assertEqual(found, GONE)

    def test_gone_when_the_id_names_a_table_of_another_file(self):
        calls = watch.FILES["calls"]["resource"]
        found = watch.check_table(service({**THERE, "resource_id": calls}))
        self.assertEqual((found.result, found.note), ("gone", f"that id now names a table of another file, {calls}"))
        self.assertEqual(watch.check_table(service({"id": watch.TABLE["view"]})).result, "gone")     # and of no file at all

    def test_a_refusal_or_a_failure_of_the_service_is_not_gone(self):
        # The owner is told the links are broken only on a plain answer that the table is not there.
        for error in (WatchError("resource_view_show: HTTP 403. The city's firewall refuses some query wording.", code=403),
                      WatchError("resource_view_show: HTTP 502 after 3 tries"), WatchError("resource_view_show: URLError after 3 tries"),
                      WatchError("resource_view_show: the city's service reported an error")):
            found = watch.check_table(service(error))
            self.assertEqual((found.result, found.note), ("unknown", str(error)))
            self.assertIsNone(watch.table_notice(found, "2026-12-04T23:17:00Z"))

    def test_a_refused_request_carries_its_status(self):
        import io
        import urllib.error
        from unittest import mock
        refuse = lambda code: mock.patch("urllib.request.urlopen", side_effect=urllib.error.HTTPError("u", code, "no", {}, io.BytesIO(b"")))
        with refuse(404):
            with self.assertRaises(WatchError) as raised:
                watch.call("resource_view_show", {"id": "x"})
        self.assertEqual(raised.exception.code, 404)
        with refuse(404):
            self.assertEqual(watch.check_table(), GONE)                 # through the real caller
        with refuse(403):
            self.assertEqual(watch.check_table().result, "unknown")
        with refuse(503):                                               # the service is down: asked again, then given up
            with self.assertRaises(WatchError) as raised:
                watch.call("resource_view_show", {"id": "x"}, tries=2, pause=0)
        self.assertIsNone(raised.exception.code)
        self.assertEqual(str(raised.exception), "resource_view_show: HTTP 503 after 2 tries")

    def test_one_sentence_about_it(self):
        self.assertEqual(watch.describe_table(watch.Table("ok")), "The city's table of SAPD Offenses: where the site's links point.")
        self.assertEqual(watch.describe_table(GONE),
                         "The city's table of SAPD Offenses: not where the site's links point. The city's service has no table by that id.")
        self.assertEqual(watch.describe_table(watch.Table("unknown", "resource_view_show: HTTP 502 after 3 tries")),
                         "The city's table of SAPD Offenses: could not be checked. resource_view_show: HTTP 502 after 3 tries")

    def test_the_owner_is_told_what_broke_and_how_to_mend_it(self):
        self.assertIsNone(watch.table_notice(watch.Table("ok"), "2026-12-04T23:17:00Z"))
        title, body = watch.table_notice(GONE, "2026-12-04T23:17:00Z")
        self.assertEqual(title, "The table of offenses at the city has moved and the links to it are broken")
        self.assertNotRegex(title, r"[':\"]")                          # the workflow searches open issues for it
        self.assertIn("on 2026-12-04 (UTC) the city's service has no table by that id.", body)
        self.assertIn("- The id the site uses: `86d6f03f-939a-447b-885b-1899e54ac16b`", body)
        self.assertIn(f"https://data.sanantonio.gov/api/3/action/resource_view_list?id={OFFENSES}", body)
        self.assertIn("`sazips/site/build.py` (`OFFENSES_TABLE`) and in `watch/watch.py` (`TABLE`)", body)
        self.assertIn('"The same records as raw data", still works', body)

    def test_a_note_is_left_for_the_workflow_only_when_the_table_is_gone(self):
        quiet = watch.check_file("offenses", OCTOBER, reader=readings(reading(OCTOBER)))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for table in (None, watch.Table("ok"), watch.Table("unknown", "HTTP 502 after 3 tries")):
                watch.write_notices(folder, [quiet], "2026-12-04T23:17:00Z", table)
                self.assertEqual(sorted(path.name for path in folder.iterdir()), ["commit.txt"])
            watch.write_notices(folder, [quiet], "2026-12-04T23:17:00Z", GONE)
            self.assertEqual(sorted(path.name for path in folder.iterdir()), ["commit.txt", "table-body.md", "table-title.txt"])
            self.assertEqual((folder / "table-title.txt").read_text(), watch.TABLE_TITLE + "\n")
            self.assertEqual((folder / "table-body.md").read_text(), watch.table_notice(GONE, "2026-12-04T23:17:00Z")[1])
            # The record's commit message is about the files' counts and says nothing of the table.
            self.assertNotIn("table", (folder / "commit.txt").read_text())

    def run_main(self, tmp, files, table):
        from unittest import mock
        import contextlib
        import io
        out = io.StringIO()
        with mock.patch.object(watch, "check_file", side_effect=lambda name, stored, **more: files[name]), \
                mock.patch.object(watch, "check_table", return_value=table), mock.patch.dict("os.environ", {}, clear=False), \
                contextlib.redirect_stdout(out):
            import os
            os.environ.pop("GITHUB_STEP_SUMMARY", None)
            code = watch.main([str(Path(tmp) / "record"), "--notices", str(Path(tmp) / "notices")])
        return code, out.getvalue()

    def test_a_table_that_is_gone_does_not_fail_the_watch_and_nothing_is_recorded_for_it(self):
        ok = lambda name: watch.Outcome(name, "ok", reading(OCTOBER))
        with tempfile.TemporaryDirectory() as tmp:
            code, said = self.run_main(tmp, {"offenses": ok("offenses"), "calls": ok("calls")}, GONE)
            # The files were read and recorded: the watch did its work, so its own failure issue is not opened.
            self.assertEqual(code, 0)
            self.assertEqual(said.splitlines()[-1], watch.describe_table(GONE))
            self.assertTrue((Path(tmp) / "notices" / "table-title.txt").is_file())
            with (Path(tmp) / "record" / "checks.csv").open(newline="") as handle:
                self.assertEqual([row["file"] for row in csv.DictReader(handle)], ["offenses", "calls"])     # no line for the table
            self.assertEqual(sorted(path.name for path in (Path(tmp) / "record").iterdir()), ["README.md", "checks.csv"])
        with tempfile.TemporaryDirectory() as tmp:
            code, said = self.run_main(tmp, {"offenses": ok("offenses"), "calls": ok("calls")}, watch.Table("ok"))
            self.assertEqual((code, (Path(tmp) / "notices" / "table-title.txt").exists()), (0, False))
        with tempfile.TemporaryDirectory() as tmp:                      # a file that fails still fails the watch
            failed = watch.Outcome("calls", "failed", note="HTTP 403.")
            code, said = self.run_main(tmp, {"offenses": ok("offenses"), "calls": failed}, watch.Table("ok"))
            self.assertEqual(code, 1)

    def test_the_workflow_opens_one_issue_and_none_on_a_dry_run(self):
        text = (Path(__file__).parent.parent / ".github" / "workflows" / "data-watch.yml").read_text()
        start = text.index("- name: Tell the owner the city's table has moved")
        step = text[start:text.index("- name: See whether a published reading would change")]
        self.assertIn("if: ${{ !cancelled() && steps.check.conclusion != 'skipped' && env.DRY_RUN != 'true' }}", step)
        self.assertIn('if [ -s "$RUNNER_TEMP/notices/table-title.txt" ]; then', step)
        self.assertIn('--search "in:title \\"$title\\""', step)
        self.assertLess(step.index('if [ "$open" != "0" ]; then'), step.index("gh issue create"))     # asked before one is opened
        self.assertIn('--body-file "$body" --assignee "$OWNER"', step)


if __name__ == "__main__":
    unittest.main()
