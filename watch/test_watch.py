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


if __name__ == "__main__":
    unittest.main()
