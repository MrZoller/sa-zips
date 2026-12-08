"""What the city has changed since the pull the site is built from, and which published readings that would move.

The counts are real: the watch's counts of November 25, 2026, pinned for the worked-example tests, and its record of
the city's first refresh, on December 3, 2026 (docs/spec.md, "The first refresh"). A watch's record is made of them
in a folder of its own, so no test reads the watch-data branch, the bucket or the repository's own `published/`.
The daily job's two steps are run for real against a stand-in for GitHub's tool.
"""

import contextlib
import csv
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from sazips import compare, coverage, since
from sazips.published import Published

REPO = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
COUNTS = FIXTURES / "counts-2026-11-25"                         # the watch's counts before the refresh: what the pull of November 30 held
REFRESH = FIXTURES / "watch-2026-12-03" / "changes.csv"         # the watch's record of the refresh, as it wrote it
PUBLISHED = Published("2026-11-30", "2026-10")
WORKFLOW = (REPO / ".github" / "workflows" / "data-watch.yml").read_text(encoding="utf-8")
CHECKS = "checked_at,file,result,rows,first_record,last_record,months,cells,cells_changed,cells_new,cells_gone,months_new,city_last_modified,stamp_in_file,note"


def the_refresh() -> list:
    with open(REFRESH, newline="", encoding="utf-8") as handle:
        return [(row["seen_at"], row["file"], row["zip"], row["month"], row["before"], row["after"]) for row in csv.DictReader(handle)]


def a_record(folder, changes=(), read="2026-12-06T23:19:41Z") -> Path:
    """A watch's record under `folder`: the pinned counts with each change made to them, and the changes as the watch writes them."""
    folder = Path(folder)
    (folder / "counts").mkdir(parents=True, exist_ok=True)
    held = {name: since.table(COUNTS / f"{name}.csv") for name in ("offenses", "calls")}
    for seen_at, file, zip_code, month, before, after in changes:
        assert str(held[file].get((zip_code, month), "")) == str(before), (file, zip_code, month, before, held[file].get((zip_code, month)))
        if str(after) == "":
            del held[file][zip_code, month]
        else:
            held[file][zip_code, month] = int(after)
    for name, cells in held.items():
        with open(folder / "counts" / f"{name}.csv", "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["zip", "month", "count"])
            writer.writerows([zip_code, month, count] for (zip_code, month), count in sorted(cells.items()))
    with open(folder / "changes.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["seen_at", "file", "zip", "month", "before", "after"])
        writer.writerows(changes)
    (folder / "checks.csv").write_text("\n".join([CHECKS, *(f"{read},{name},ok,1,2023-01-01,2026-10-31,46,2880,0,0,0,,,," for name in ("offenses", "calls"))]) + "\n")
    return folder


def count_of(file: str, zip_code: str, month: str) -> int:
    return since.table(COUNTS / f"{file}.csv")[zip_code, month]


class Records(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)

    def since(self, changes=(), published=PUBLISHED, **options):
        return since.since(a_record(self.root / "record", changes), published, revisions=self.root / "revisions", **options)

    def main(self, *arguments, published=PUBLISHED):
        (self.root / "site.toml").write_text(published.text())
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = since.main([str(self.root / "record"), "--record", str(self.root / "site.toml"), "--revisions", str(self.root / "revisions"), *arguments])
        return code, out.getvalue(), err.getvalue()


class TheFirstRefresh(Records):
    """The spec's worked example: what the city changed on December 3, 2026, and the two readings it moves ("The first refresh")."""

    def setUp(self):
        super().setUp()
        self.found = self.since(the_refresh())

    def test_what_the_watch_saw_change_in_the_months_the_pull_held_whole(self):
        changes = self.found.changes
        self.assertEqual({c.file for c in changes}, {"offenses"})
        self.assertEqual((len(changes), len({c.zip_code for c in changes})), (82, 48))                  # 82 counts in 48 zips
        self.assertEqual((sum(c.more < 0 for c in changes), sum(c.more > 0 for c in changes)), (73, 9))  # 73 of them down and 9 up
        self.assertEqual(sum(c.more for c in changes), -131)                                            # 131 fewer offenses in all
        october = [c for c in changes if c.month == "2026-10"]
        self.assertEqual((len(october), len({c.zip_code for c in october}), sum(c.more for c in october)), (41, 41, -97))
        self.assertEqual(min(c.month for c in changes), "2023-04")                                      # the rest reach back to April 2023
        largest = max(changes, key=lambda c: abs(c.more))
        self.assertEqual((largest.zip_code, largest.month, largest.before, largest.after), ("78201", "2026-10", 336, 326))
        self.assertEqual({c.seen for c in changes}, {"2026-12-03"})

    def test_a_new_month_is_not_a_change_to_a_published_one(self):
        """The refresh brought November's offenses: 61 counts the pull did not have. None is counted, and none is judged."""
        self.assertEqual(sum(1 for row in the_refresh() if row[3] == "2026-11"), 61)
        self.assertEqual([c for c in self.found.changes if c.month > "2026-10"], [])
        self.assertEqual(self.found.editions[-1], "2026-10")

    def test_two_readings_move_and_one_is_a_flag(self):
        self.assertEqual(len(self.found.editions), 33)
        self.assertEqual((self.found.editions[0], self.found.editions[-1]), ("2024-02", "2026-10"))
        said = [(m.month, m.zip_code, m.measure, m.before.words, m.after.words, m.flag, m.before.this.count, m.after.this.count) for m in self.found.moved]
        self.assertEqual(said, [("2026-01", "78250", "reported crime", "below its usual range", "unusually low", True, 134, 134),
                                ("2026-10", "78229", "reported crime", "inside its usual range", "below its usual range", False, 311, 304)])
        low = self.found.moved[1].after.this
        self.assertEqual((low.usual_low, low.usual_high), (308, 343))
        # January's own count did not change: December's went from 165 to 164, past the line that makes two months running
        self.assertEqual([(c.month, c.before, c.after) for c in self.found.behind(self.found.moved[0])], [("2025-12", 165, 164)])

    def test_octobers_three_flags_hold_and_the_citys_total_stays_inside(self):
        """No flag the site has shown stops being one, so none of them is among the readings that move."""
        self.assertEqual([m for m in self.found.moved if m.month == "2026-10" and m.zip_code in ("78216", "78235", "78240")], [])
        self.assertEqual([m for m in self.found.moved if not m.zip_code], [])
        self.assertEqual({(c.before, c.after) for c in self.found.changes if c.zip_code == "78229" and c.month == "2026-10"}, {(311, 304)})

    def test_the_report(self):
        self.assertEqual(since.report(self.found), """\
2 published readings would change, and in 1 a flag would come or go.

The site is built from the city's files as pulled on 2026-11-30. Its newest edition is 2026-10.
The daily watch last read the city's files on 2026-12-06.

Since that pull, in the months it held whole (2023-01 to 2026-10):
  offenses: 82 counts are not what they were, in 24 months, 2023-04 to 2026-10; 131 fewer offenses. Last seen to change on 2026-12-03.
  calls: no count is different.

Readings in the 33 editions the site has (2024-02 to 2026-10), judged again from the watch's counts: 2 are not what the site shows.
  2026-01, zip 78250, reported crime: below its usual range, now unusually low. Count 134 both times. Usual range 178 to 226 both times.
    The counts behind it that changed: 2025-12, 165 now 164.
  2026-10, zip 78229, reported crime: inside its usual range, now below its usual range. Count 311, now 304. Usual range 308 to 343 both times.
    The counts behind it that changed: 2026-10, 311 now 304.
""")

    def test_the_issue(self):
        title, body = since.notice(self.found)
        self.assertEqual(title, "Published readings would change after a city revision (2 readings, 1 flag, seen 2026-12-03)")
        self.assertEqual(body, """\
The city has changed counts in months the site has published. Judged again from the counts the daily watch last read, 2 readings are not what the site shows, and in 1 a flag would come or go.

- The site is built from the city's files as pulled on 2026-11-30. Its newest edition is 2026-10.
- The daily watch last read the city's files on 2026-12-06.
- Since that pull, in the months it held whole (2023-01 to 2026-10):
  - offenses: 82 counts are not what they were, in 24 months, 2023-04 to 2026-10; 131 fewer offenses. Last seen to change on 2026-12-03.
  - calls: no count is different.

**A flag would come or go**

- 2026-01, zip 78250, reported crime: below its usual range, now unusually low. Count 134 both times. Usual range 178 to 226 both times.
  - The counts behind it that changed: 2025-12, 165 now 164.

**No flag changes**

- 2026-10, zip 78229, reported crime: inside its usual range, now below its usual range. Count 311, now 304. Usual range 308 to 343 both times.
  - The counts behind it that changed: 2026-10, 311 now 304.

What was judged: the city's reported crime and each zip's, and each zip's calls where it has a brief, in the 33 editions the site has (2024-02 to 2026-10). The watch counts records by zip and month, so no type of offense and no kind of call was judged: the comparison of two pulls does that when the next pull is proposed.

Nothing was published or changed. The site's pages keep the counts of their pull until a pull request for a newer pull is merged, and the corrections log lists the change then. Close this issue when you have read it.
""")

    def test_each_reading_is_said_in_the_comparisons_own_line(self):
        """The line a pull request for the next pull will say of the same reading: nothing here words one."""
        report = since.report(self.found)
        for m in self.found.moved:
            self.assertIn(f"  {compare.said(m)}\n", report)

    def test_asked_from_the_command_it_says_the_report_and_leaves_the_issue(self):
        code, out, err = self.main("--notices", str(self.root / "notices"))
        self.assertEqual((code, err, out), (0, "", since.report(self.found)))
        title, body = since.notice(self.found)
        self.assertEqual(((self.root / "notices" / "readings-title.txt").read_text(), (self.root / "notices" / "readings-body.md").read_text()), (title + "\n", body))
        code, out, _ = self.main()                                              # not asked to, it leaves nothing
        self.assertEqual((code, out, sorted(path.name for path in self.root.iterdir())), (0, since.report(self.found), ["notices", "record", "site.toml"]))


class WhatCountsAsSinceThePull(Records):
    """The counts the site was built from are the watch's, with every change undone that it saw after the day of the pull."""

    OCTOBER = ("offenses", "78229", "2026-10", 311, 304)

    def test_with_no_change_since_the_pull_no_reading_moves_and_no_issue_is_left(self):
        found = self.since()
        self.assertEqual((found.changes, found.moved, found.seen, since.notice(found)), ((), (), "", None))
        self.assertEqual(since.report(found), """\
No published reading would change.

The site is built from the city's files as pulled on 2026-11-30. Its newest edition is 2026-10.
The daily watch last read the city's files on 2026-12-06.

Since that pull, in the months it held whole (2023-01 to 2026-10):
  offenses: no count is different.
  calls: no count is different.

Readings in the 33 editions the site has (2024-02 to 2026-10), judged again from the watch's counts: none is different.
""")

    def test_an_issue_left_by_an_earlier_run_is_taken_away_when_nothing_would_move(self):
        a_record(self.root / "record")
        notices = self.root / "notices"
        notices.mkdir()
        for name in ("readings-title.txt", "readings-body.md", "commit.txt"):
            (notices / name).write_text("from a run before\n")
        code, out, _ = self.main("--notices", str(notices))
        self.assertEqual((code, out.splitlines()[0]), (0, "No published reading would change."))
        self.assertEqual([path.name for path in notices.iterdir()], ["commit.txt"])       # and the watch's own notices are left alone

    def test_a_change_the_watch_saw_on_the_day_of_the_pull_was_in_the_pull(self):
        """A pull is dated by the day in San Antonio, and the evening job pulls after the watch's check. The watch's times are UTC."""
        for seen_at, since_the_pull in (("2026-11-29T23:20:00Z", False),       # the day before
                                        ("2026-11-30T23:20:00Z", False),       # the evening of the pull, at the watch's hour
                                        ("2026-12-01T05:59:00Z", False),       # one minute to midnight in San Antonio, still the day of the pull
                                        ("2026-12-01T06:00:00Z", True),        # midnight: the day after
                                        ("2026-12-01T23:20:00Z", True)):
            found = self.since([(seen_at, *self.OCTOBER)])
            self.assertEqual(len(found.changes), 1 if since_the_pull else 0, seen_at)
            self.assertEqual(len(found.moved), 1 if since_the_pull else 0, seen_at)

    def test_in_summer_san_antonio_is_five_hours_behind(self):
        published = Published("2026-07-10", "2026-05")
        change = ("calls", "78229", "2026-05", count_of("calls", "78229", "2026-05"), 1)
        self.assertEqual(len(self.since([("2026-07-11T04:59:00Z", *change)], published).changes), 0)     # 11:59 pm on July 10
        self.assertEqual(len(self.since([("2026-07-11T05:00:00Z", *change)], published).changes), 1)     # midnight

    def test_a_count_that_changed_and_changed_back_is_not_a_change(self):
        found = self.since([("2026-12-03T23:24:16Z", "offenses", "78229", "2026-10", 311, 304), ("2026-12-05T23:19:45Z", "offenses", "78229", "2026-10", 304, 311)])
        self.assertEqual((found.changes, found.moved), ((), ()))

    def test_a_count_that_changed_twice_is_one_change_from_the_pulls_count_seen_on_the_later_day(self):
        found = self.since([("2026-12-03T23:24:16Z", "offenses", "78229", "2026-10", 311, 309), ("2026-12-05T23:19:45Z", "offenses", "78229", "2026-10", 309, 304)])
        self.assertEqual([(c.before, c.after, c.seen) for c in found.changes], [(311, 304, "2026-12-05")])
        self.assertEqual(found.seen, "2026-12-05")

    def test_a_count_the_pull_did_not_have_and_one_that_is_gone(self):
        gone = count_of("offenses", "78229", "2026-09")
        found = self.since([("2026-12-03T23:24:16Z", "offenses", "78299", "2026-10", "", 3), ("2026-12-03T23:24:16Z", "offenses", "78229", "2026-09", gone, "")])
        self.assertEqual([(c.zip_code, c.month, c.before, c.after, c.more) for c in found.changes], [("78229", "2026-09", gone, None, -gone), ("78299", "2026-10", None, 3, 3)])
        self.assertIn(f"The counts behind it that changed: 2026-09, {gone} now none.", since.report(found))

    def test_a_record_with_no_usable_date_is_in_no_month_and_behind_no_reading(self):
        """The watch keeps such records under a blank month. A count of them that comes, goes or changes is no change to a published month."""
        undated = [("2026-12-03T23:24:16Z", "offenses", "78229", "", "", 4), ("2026-12-05T23:19:45Z", "offenses", "78229", "", 4, 9),
                   ("2026-12-05T23:19:45Z", "calls", "", "", "", 2), ("2026-12-05T23:19:45Z", "calls", "78229", "2026", "", 1)]
        found = self.since(undated)
        self.assertEqual((found.changes, found.moved), ((), ()))
        self.assertEqual(since.report(found).splitlines()[0], "No published reading would change.")
        found = self.since(undated + [("2026-12-05T23:19:45Z", *self.OCTOBER)])             # and it does not hide a change that is one
        self.assertEqual([(c.zip_code, c.month) for c in found.changes], [("78229", "2026-10")])
        self.assertEqual(len(found.moved), 1)

    def test_only_the_editions_the_site_has_are_judged(self):
        """The site's newest edition is the record's. With September as its newest, October's count is no revision and October has no reading."""
        found = self.since([("2026-12-03T23:24:16Z", *self.OCTOBER)], Published("2026-11-30", "2026-09"))
        self.assertEqual((found.changes, found.moved, found.editions[-1], len(found.editions)), ((), (), "2026-09", 32))

    def test_the_day_the_watch_last_read_is_its_newest_check_that_did_not_fail(self):
        record = a_record(self.root / "record", [("2026-12-03T23:24:16Z", *self.OCTOBER)])
        with open(record / "checks.csv", "a") as handle:
            handle.write("2026-12-08T23:23:32Z,offenses,failed,,,,,,,,,,,,the city did not answer\n")
        self.assertEqual(since.since(record, PUBLISHED, revisions=self.root / "revisions").read, "2026-12-06")
        (record / "checks.csv").unlink()                                        # with no check on record, the newest change it wrote down
        self.assertEqual(since.since(record, PUBLISHED, revisions=self.root / "revisions").read, "2026-12-03")


class WhatIsJudged(Records):
    """What the watch can see: the city's reported crime and each zip's, and each zip's calls where it has a brief."""

    def test_a_zips_calls_are_judged_where_it_has_a_brief_and_nowhere_else(self):
        self.assertIn("78229", coverage.load())                                 # a zip with a map, so a brief
        calls = count_of("calls", "78229", "2026-10")
        change = [("2026-12-05T23:19:45Z", "calls", "78229", "2026-10", calls, calls * 3)]
        found = self.since(change)
        self.assertEqual([(m.measure, m.zip_code, m.month, m.after.words) for m in found.moved], [("calls", "78229", "2026-10", "above its usual range")])
        self.assertEqual([(c.file, c.more) for c in found.behind(found.moved[0])], [("calls", calls * 2)])
        self.assertIn(f"  calls: 1 count is not what it was, in 2026-10; {calls * 2:,} more calls. Last seen to change on 2026-12-05.", since.report(found))
        self.assertEqual(self.since(change, briefed=()).moved, ())               # no map, no brief, no reading of its calls on any page
        self.assertEqual(len(self.since(change, briefed=()).changes), 1)         # the count still changed

    def test_the_citys_calls_are_on_no_page_so_they_are_never_judged(self):
        calls = count_of("calls", "Not Listed", "2026-10")
        found = self.since([("2026-12-05T23:19:45Z", "calls", "Not Listed", "2026-10", calls, calls + 400000)])
        self.assertEqual((len(found.changes), found.moved), (1, ()))

    def test_a_record_with_no_zip_moves_the_citys_reported_crime_and_no_zips(self):
        held = count_of("offenses", "Out of Jurisdiction", "2026-10")
        found = self.since([("2026-12-05T23:19:45Z", "offenses", "Out of Jurisdiction", "2026-10", held, held + 3000)])
        self.assertEqual([(m.measure, m.zip_code, m.month, m.before.words, m.after.words) for m in found.moved],
                         [("reported crime", "", "2026-10", "inside its usual range", "above its usual range")])
        self.assertIn("  2026-10, the city, reported crime: inside its usual range, now above its usual range. Count 10,593, now 13,593.", since.report(found))
        self.assertIn("    The counts behind it that changed: 1, in 2026-10; 3,000 more offenses.", since.report(found))

    def test_the_citys_reading_has_every_zips_changed_counts_behind_it(self):
        found = self.since(the_refresh() + [("2026-12-05T23:19:45Z", "offenses", "Out of Jurisdiction", "2026-10", 120, 3120)])
        city = [m for m in found.moved if not m.zip_code]
        self.assertEqual([(m.month, m.after.words) for m in city], [("2026-10", "above its usual range")])
        behind = found.behind(city[0])
        self.assertEqual(behind, [c for c in found.changes if "2025-09" <= c.month <= "2026-10"])     # the 14 months October's edition reads, in every zip
        self.assertEqual((len(behind), len(found.changes), len({c.zip_code for c in behind})), (63, 82, 46))
        self.assertEqual((min(c.month for c in behind), len({c.month for c in behind})), ("2025-12", 11))
        self.assertIn(f"    The counts behind it that changed: 63, in 11 months, 2025-12 to 2026-10; {compare.more(sum(c.more for c in behind), 'offenses')}.", since.report(found))

    def test_the_counts_behind_a_reading_are_its_own_files(self):
        """A zip's calls are not behind its reported crime. One more call, seen later, moves no reading and is not the day in the title."""
        calls = count_of("calls", "78229", "2026-10")
        found = self.since([("2026-12-03T23:24:16Z", "offenses", "78229", "2026-10", 311, 304), ("2026-12-20T23:19:41Z", "calls", "78229", "2026-10", calls, calls + 1),
                            ("2026-12-20T23:19:41Z", "offenses", "78201", "2026-09", count_of("offenses", "78201", "2026-09"), count_of("offenses", "78201", "2026-09") - 1)])
        self.assertEqual([(m.measure, m.zip_code) for m in found.moved], [("reported crime", "78229")])
        self.assertEqual([(c.file, c.before, c.after) for c in found.behind(found.moved[0])], [("offenses", 311, 304)])
        self.assertEqual(found.seen, "2026-12-03")
        report = since.report(found)
        self.assertIn("  offenses: 2 counts are not what they were, in 2 months, 2026-09 to 2026-10; 8 fewer offenses. Last seen to change on 2026-12-20.\n", report)
        self.assertIn("  calls: 1 count is not what it was, in 2026-10; 1 more call. Last seen to change on 2026-12-20.\n", report)
        self.assertIn("    The counts behind it that changed: 2026-10, 311 now 304.\n", report)

    def test_a_count_reaches_its_own_months_edition_and_the_13_after_it(self):
        """A count 14 months before an edition is read by it, and one 15 months before is not: the rule reads no further back."""
        self.assertEqual(compare.REACH, 13)
        found = self.since(the_refresh())
        january = found.moved[0]
        self.assertEqual(january.month, "2026-01")
        months_behind = {c.month for c in found.changes if c.zip_code == "78250"}
        self.assertEqual({c.month for c in found.behind(january)}, {month for month in months_behind if "2024-12" <= month <= "2026-01"})


class ARecordThatDoesNotAddUp(Records):
    """A reading is judged only from a record that gives the counts the site was built from. Otherwise nothing is said, and the check fails."""

    def refused(self, saying):
        code, out, err = self.main("--notices", str(self.root / "notices"))
        self.assertEqual((code, out), (2, ""))
        self.assertIn(saying, err)
        self.assertFalse((self.root / "notices").exists())

    def test_a_change_that_does_not_lead_to_the_count_on_record(self):
        record = a_record(self.root / "record", [("2026-12-03T23:24:16Z", "offenses", "78229", "2026-10", 311, 304)])
        (record / "changes.csv").write_text((record / "changes.csv").read_text().replace(",311,304", ",311,305"))
        with self.assertRaises(since.SinceError):
            since.since(record, PUBLISHED, revisions=self.root / "revisions")
        self.refused("the watch's record does not add up: on 2026-12-03 it saw the offenses file's count for 78229 in 2026-10 become 305, and the count on record after that is 304")

    def note(self, offenses: int, calls: int):
        (self.root / "revisions").mkdir(exist_ok=True)
        (self.root / "revisions" / "2026-11-30.json").write_text(json.dumps({"newer": {"pulled": "2026-11-30", "files": {
            "offenses": {"rows": offenses, "first": "2023-01-01", "last": "2026-10-31"}, "calls": {"rows": calls, "first": "2023-01-01", "last": "2026-10-31"}}}}))

    def test_the_counts_worked_out_for_the_pull_must_add_up_to_the_records_its_note_says_it_counted(self):
        """The pull of November 30 counted 559,843 offenses and 6,577,152 calls. With the refresh undone the watch's counts add up to those."""
        a_record(self.root / "record", the_refresh())
        self.note(559843, 6577152)
        code, out, _ = self.main()
        self.assertEqual((code, out.splitlines()[0]), (0, "2 published readings would change, and in 1 a flag would come or go."))

    def test_a_pull_made_before_a_change_the_watch_dated_the_same_day_is_caught_by_its_note(self):
        """Made by hand before the city reloaded a file, a pull does not hold what the watch saw that evening. Its note says what it counted."""
        a_record(self.root / "record", [("2026-11-30T23:20:04Z", "offenses", "78229", "2026-10", 311, 304)])
        self.note(559843, 6577152)                                              # the pull counted the 311
        self.refused("the watch's record does not give the counts the site was built from: the pull of 2026-11-30 counted 559,843 records in the offenses file, "
                     "and the watch's counts with every later change undone add up to 559,836. A change the watch saw on the day of the pull may not have been in it. "
                     "Nothing is said about the site's readings.")

    def test_records_with_no_usable_date_still_count_toward_the_pulls_records(self):
        """The pull counted every record, dated or not. Undated ones the watch saw later are undone with the rest, so the counts still add up."""
        a_record(self.root / "record", [("2026-12-05T23:19:45Z", "offenses", "78229", "", "", 9)])
        self.note(559843, 6577152)
        self.assertEqual(self.main()[0], 0)
        a_record(self.root / "record", [("2026-11-30T23:20:04Z", "offenses", "78229", "", "", 9)])       # dated the day of the pull, and not in what it counted
        self.refused("the watch's counts with every later change undone add up to 559,852")

    def test_a_note_that_cannot_be_read_is_not_passed_over(self):
        a_record(self.root / "record")
        (self.root / "revisions").mkdir()
        (self.root / "revisions" / "2026-11-30.json").write_text('{"newer": {"files": {"offenses": {}}}}')
        self.refused("2026-11-30.json cannot be read as the revision note of the pull of 2026-11-30")

    def test_a_note_of_another_pull_is_not_this_pulls(self):
        a_record(self.root / "record", [("2026-11-30T23:20:04Z", "offenses", "78229", "2026-10", 311, 304)])
        (self.root / "revisions").mkdir()
        (self.root / "revisions" / "2026-10-30.json").write_text(json.dumps({"newer": {"files": {"offenses": {"rows": 1}, "calls": {"rows": 1}}}}))
        self.assertEqual(self.main()[0], 0)

    def test_a_record_with_no_counts_or_no_published_record(self):
        a_record(self.root / "record")
        (self.root / "record" / "counts" / "calls.csv").unlink()
        self.refused("calls.csv cannot be read as the watch's counts by zip and month")
        a_record(self.root / "record")
        (self.root / "site.toml").write_text("snapshot = 'yesterday'\n")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = since.main([str(self.root / "record"), "--record", str(self.root / "site.toml")])
        self.assertEqual((code, out.getvalue()), (2, ""))
        self.assertIn("site.toml cannot be read", err.getvalue())

    def test_a_record_of_changes_that_cannot_be_read_and_one_not_yet_written(self):
        record = a_record(self.root / "record")
        (record / "changes.csv").write_text("seen_at,file,zip,month,before,after\n2026-12-03T23:24:16Z,offenses,78229,2026-10,many,304\n")
        self.refused("changes.csv cannot be read as the watch's record of changes")
        (record / "changes.csv").write_text("seen_at,file,zip,month,before,after\nlast Tuesday,offenses,78229,2026-10,311,304\n")
        self.refused("'last Tuesday' is not one of the watch's times")
        (record / "changes.csv").write_text("seen_at,file,zip,month,before,after\n2026-12-03T23:24:16Z,arrests,78229,2026-10,311,304\n")
        self.refused("the watch's record of changes names a file it keeps no counts for: 'arrests'")
        (record / "changes.csv").unlink()                                       # the watch writes it with its first change
        self.assertEqual(self.main()[0], 0)

    def test_a_file_that_now_starts_later_cannot_judge_the_first_editions_and_says_so(self):
        """If the city dropped its first months, the first editions could not be judged again: that is said, not passed over."""
        early = [(("2026-12-05T23:19:45Z", "offenses", zip_code, month, count, "")) for (zip_code, month), count in sorted(since.table(COUNTS / "offenses.csv").items())
                 if month == "2023-01"]
        a_record(self.root / "record", early)
        self.refused("cannot be judged again from the watch's counts")


class TheIssuesTitle(Records):
    """One issue for one finding: the title is the same for the same finding and another for another, and the job searches for its opening words."""

    def title(self, changes):
        return since.notice(self.since(changes))[0]

    def test_it_says_how_many_readings_how_many_flags_and_the_day_the_change_was_seen(self):
        october = ("offenses", "78229", "2026-10", 311, 304)
        self.assertEqual(self.title([("2026-12-03T23:24:16Z", *october)]), "Published readings would change after a city revision (1 reading, no flag, seen 2026-12-03)")
        self.assertEqual(self.title(the_refresh()), "Published readings would change after a city revision (2 readings, 1 flag, seen 2026-12-03)")
        body = since.notice(self.since([("2026-12-03T23:24:16Z", *october)]))[1]
        self.assertIn("1 reading is not what the site shows, and no flag would come or go.", body)
        self.assertNotIn("**A flag would come or go**", body)
        self.assertIn("**No flag changes**", body)

    def test_the_same_finding_on_a_later_day_has_the_same_title(self):
        """Asked again each day from the whole record. A later check, or a later change that is behind no reading that moves, opens no second issue."""
        first = self.title(the_refresh())
        self.assertEqual(since.notice(since.since(a_record(self.root / "later", the_refresh(), read="2026-12-20T23:19:41Z"), PUBLISHED, revisions=self.root / "none"))[0], first)
        elsewhere = ("2026-12-20T23:19:41Z", "offenses", "78201", "2026-10", 326, 325)       # another zip's count, behind neither reading
        self.assertEqual(self.title(the_refresh() + [elsewhere]), first)

    def test_another_finding_has_another_title(self):
        first = self.title(the_refresh())
        later = ("2026-12-20T23:19:41Z", "offenses", "78229", "2026-10", 304, 303)           # behind October's reading for 78229, which still moves
        self.assertEqual(self.title(the_refresh() + [later]), "Published readings would change after a city revision (2 readings, 1 flag, seen 2026-12-20)")
        back = ("2026-12-20T23:19:41Z", "offenses", "78229", "2026-10", 304, 311)            # that reading is the site's again
        self.assertEqual(self.title(the_refresh() + [back]), "Published readings would change after a city revision (1 reading, 1 flag, seen 2026-12-03)")
        self.assertNotEqual(self.title(the_refresh() + [back]), first)

    def test_it_opens_with_the_words_the_job_searches_for_and_holds_nothing_a_search_would_trip_on(self):
        title = self.title(the_refresh())
        self.assertTrue(title.startswith(since.HEADLINE + " ("))
        self.assertNotRegex(title, r"['\":]")
        self.assertIn(f"HEADLINE: {since.HEADLINE}\n", WORKFLOW)
        self.assertEqual(WORKFLOW.count(since.HEADLINE), 1)


GH = r'''#!/bin/bash
echo "gh $*" >> "$LOG"
case "$1 $2" in
  "issue list") if [ -n "$FAKE_DOWN" ]; then echo "could not reach GitHub" >&2; exit 1; fi; printf '%s' "$FAKE_TITLES" ;;
  "issue create") if [ -n "$FAKE_NO_ASSIGNEE" ] && [[ " $* " == *" --assignee "* ]]; then exit 1; fi ;;
esac
'''


def step(name: str) -> str:
    """One step of the daily job, as the workflow writes it."""
    start = WORKFLOW.index(f"      - name: {name}\n")
    end = WORKFLOW.find("\n      - name: ", start + 1)
    return WORKFLOW[start:end if end != -1 else len(WORKFLOW)]


def script(name: str) -> str:
    """A step's commands, as GitHub hands them to bash."""
    block = []
    for line in step(name).split("        run: |\n", 1)[1].splitlines():
        if line.strip() and not line.startswith(" " * 10):
            break       # the comment over the next step
        block.append(line[10:])
    return "\n".join(block) + "\n"


class TheDailyJob(Records):
    """The two steps of .github/workflows/data-watch.yml, run as GitHub runs them: bash that stops at the first failure."""

    SEE, TELL = "See whether a published reading would change", "Tell the owner a published reading would change"

    def setUp(self):
        super().setUp()
        (self.root / "bin").mkdir()
        (self.root / "bin" / "gh").write_text(GH)
        (self.root / "bin" / "gh").chmod(0o755)
        (self.root / "temp").mkdir()
        (self.root / "published").mkdir()
        (self.root / "published" / "site.toml").write_text(PUBLISHED.text())

    def run_step(self, name, **environment):
        env = {"PATH": f"{self.root / 'bin'}:{os.environ['PATH']}", "PYTHONPATH": str(REPO), "LOG": str(self.root / "log"), "RUNNER_TEMP": str(self.root / "temp"),
               "GITHUB_STEP_SUMMARY": str(self.root / "summary"), "GITHUB_REPOSITORY": "MrZoller/sa-zips", "OWNER": "MrZoller", "GH_TOKEN": "a-token",
               "HEADLINE": since.HEADLINE, "FAKE_TITLES": "", **environment}
        done = subprocess.run(["bash", "--noprofile", "--norc", "-e", "-c", script(name)], cwd=self.root, env=env, capture_output=True, text=True)
        log = (self.root / "log").read_text().splitlines() if (self.root / "log").exists() else []
        (self.root / "log").unlink(missing_ok=True)
        return done, log

    def see(self, changes=()):
        a_record(self.root / "record", changes)
        return self.run_step(self.SEE)

    def test_the_steps_come_after_the_record_is_saved_and_before_the_failing_watch_is_told(self):
        names = re.findall(r"^      - name: (.*)$", WORKFLOW, re.M)
        self.assertEqual(names[names.index("Save the record") + 1:], ["Tell the owner about a new month", "Tell the owner the city's table has moved", self.SEE, self.TELL,
                                                                     "Tell the owner the watch is failing"])

    def test_it_asks_the_question_every_day_and_on_a_pull_request_and_tells_the_owner_only_when_it_records(self):
        self.assertIn("        id: readings\n        if: ${{ !cancelled() && steps.check.conclusion != 'skipped' }}\n", step(self.SEE))       # also on a day the check failed
        self.assertIn("        if: ${{ !cancelled() && steps.readings.conclusion == 'success' && env.DRY_RUN != 'true' }}\n", step(self.TELL))
        self.assertNotIn("gh ", script(self.SEE))                                # the question asks GitHub nothing
        self.assertNotIn("secrets.", step(self.SEE) + step(self.TELL))           # and takes no key: the record and the code are all it reads
        self.assertIn('      - "sazips/since.py"\n', WORKFLOW.split("jobs:")[0])   # a pull request that changes the question runs it, recording nothing

    def test_run_for_real_it_says_its_finding_on_the_run_and_leaves_the_issue(self):
        done, log = self.see(the_refresh())
        self.assertEqual((done.returncode, done.stderr, log), (0, "", []))
        found = since.since(self.root / "record", PUBLISHED, revisions=self.root / "none")
        self.assertEqual(done.stdout, since.report(found) + "::notice title=Published readings::2 published readings would change, and in 1 a flag would come or go.\n")
        self.assertEqual((self.root / "summary").read_text(), "### Published readings\n\n```\n" + since.report(found) + "```\n")
        self.assertEqual((self.root / "temp" / "notices" / "readings-title.txt").read_text(), since.notice(found)[0] + "\n")

    def test_with_nothing_to_say_it_leaves_no_issue(self):
        done, _ = self.see()
        self.assertEqual(done.returncode, 0)
        self.assertIn("::notice title=Published readings::No published reading would change.\n", done.stdout)
        self.assertFalse((self.root / "temp" / "notices" / "readings-title.txt").exists())

    def test_a_record_that_does_not_add_up_fails_the_step_and_says_why_on_the_run(self):
        a_record(self.root / "record", the_refresh())
        (self.root / "record" / "counts" / "offenses.csv").write_text("zip,month,count\n78229,2026-10,1\n")
        done, _ = self.run_step(self.SEE)
        self.assertEqual(done.returncode, 1)
        self.assertIn("the watch's record does not add up", done.stderr)
        self.assertRegex(done.stdout, r"^::error title=Published readings::the watch's record does not add up: .*\n$")
        self.assertFalse((self.root / "summary").exists())
        self.assertFalse((self.root / "temp" / "notices" / "readings-title.txt").exists())
        self.assertIn("the watch's record does not add up", (self.root / "temp" / "readings-error.txt").read_text())      # what the failing watch's issue quotes

    def tell(self, **environment):
        self.see(the_refresh())
        return self.run_step(self.TELL, **environment)

    TITLE = "Published readings would change after a city revision (2 readings, 1 flag, seen 2026-12-03)"

    def test_the_owner_is_told_in_an_issue_assigned_to_him(self):
        done, log = self.tell()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(log), 2)
        self.assertEqual(log[0], f'gh issue list --repo MrZoller/sa-zips --state all --limit 1000 --search in:title "{since.HEADLINE}" --json title --jq .[].title')
        self.assertEqual(log[1], f"gh issue create --repo MrZoller/sa-zips --title {self.TITLE} --body-file {self.root / 'temp' / 'notices' / 'readings-body.md'} --assignee MrZoller")

    def test_an_issue_that_already_says_it_open_or_closed_is_not_opened_again(self):
        """The search is for every issue, closed ones too: an issue the owner has read and closed is not opened again the next day."""
        done, log = self.tell(FAKE_TITLES=f"The daily data watch is failing\n{self.TITLE}\n")
        self.assertEqual((done.returncode, len(log)), (0, 1))
        self.assertIn("An issue already says this.", done.stdout)
        self.assertIn("--state all", log[0])

    def test_an_issue_for_another_finding_does_not_stand_in_for_this_one(self):
        other = self.TITLE.replace("2 readings", "12 readings")                 # the whole title is compared, not a part of it
        done, log = self.tell(FAKE_TITLES=f"{other}\n{self.TITLE} and more\n")
        self.assertEqual((done.returncode, len(log)), (0, 2))
        self.assertIn(f"--title {self.TITLE} --body-file", log[1])

    def test_when_github_cannot_be_asked_no_issue_is_opened_and_the_step_fails(self):
        """Opening one without knowing would open one every day GitHub's search is down."""
        done, log = self.tell(FAKE_DOWN="1")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(len(log), 1)

    def test_when_the_owner_cannot_be_assigned_the_issue_is_opened_all_the_same(self):
        done, log = self.tell(FAKE_NO_ASSIGNEE="1")
        self.assertEqual((done.returncode, len(log)), (0, 3))
        self.assertTrue(log[2].endswith("readings-body.md"))

    def test_with_no_finding_github_is_asked_nothing(self):
        self.see()
        done, log = self.run_step(self.TELL)
        self.assertEqual((done.returncode, log), (0, []))

    def test_a_failure_of_the_question_is_said_in_the_failing_watchs_issue(self):
        failing = step("Tell the owner the watch is failing")
        self.assertIn("          READINGS: ${{ steps.readings.conclusion }}\n", failing)
        self.assertIn('if [ "$READINGS" = "failure" ]; then', failing)
        self.assertIn('''sed -e 's/^/> /' "$RUNNER_TEMP/readings-error.txt"''', failing)

    def test_the_job_may_write_the_record_and_issues_and_nothing_else(self):
        self.assertEqual(re.findall(r"^      (\w[\w-]*): (read|write)\b", WORKFLOW, re.M), [("contents", "write"), ("issues", "write")])


if __name__ == "__main__":
    unittest.main()
