"""Two pulls of the city's files set beside each other: which counts changed, and which verdicts.

No test asks the city anything. A made-up city (tests/test_pull.py) is pulled twice, with a revision in between:
records taken out of a month already pulled, a record moved from one type to another, a new month.
"""

import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sazips import compare, counts, months, pull, rules
from sazips.snapshot import Snapshot
from tests import test_pull

FIXTURES = Path(__file__).parent / "fixtures"
quiet = lambda line: None


def offenses(zip_code, month, n, group="Assault Offenses", against="PERSON", tag="a"):
    """`n` offenses in one zip and month, one report each, on days spread through the month."""
    return [test_pull.offense(f"{month}-{1 + i % 28:02d}", zip_code, group, against, f"{tag}-{zip_code}-{month}-{i}") for i in range(n)]


def calls(zip_code, month, n, problem="Burglary"):
    return [test_pull.call(f"{month}-{1 + i % 28:02d} {8 + i % 12:02d}:00:00.000", zip_code, problem) for i in range(n)]


# A city with 15 months on file, August 2025 to October 2026. Zip 78201 has 40 offenses a month for 13 months and then
# 80 in September and in October 2026: unusually high in October's edition, and above its usual range in September's.
# Zip 78202 has two offenses a month, too few to judge. Each zip has calls every month. One record in each file on
# October 31 makes October a whole month, so the editions are September and October 2026.
STEADY = months.span("2025-08", "2026-08")
BASE_OFFENSES = [record for month in STEADY for record in offenses("78201", month, 40)] \
    + offenses("78201", "2026-09", 80) + offenses("78201", "2026-10", 80) \
    + [record for month in months.span("2025-08", "2026-10") for record in offenses("78202", month, 2, "Larceny/Theft Offenses", "PROPERTY")] \
    + [test_pull.offense("2026-10-31", "78202", "Larceny/Theft Offenses", "PROPERTY", "the-last-day")]
BASE_CALLS = [record for month in months.span("2025-08", "2026-10") for record in calls("78201", month, 35) + calls("78202", month, 3, "Traffic Stop")] \
    + [test_pull.call("2026-10-31 09:00:00.000", "78202", "Traffic Stop")]


def snapshot(folder, offense_records, call_records, pulled):
    city = test_pull.City(offense_records, call_records)
    return Snapshot.load(pull.pull(folder, city.ask, pulled, say=quiet))


def without(records, zip_code, month, n):
    """The records with `n` of one zip's offenses in one month taken out."""
    out, left = [], n
    for record in records:
        if left and record["Zip_Code"] == zip_code and record["Report_Date"].startswith(month):
            left -= 1
        else:
            out.append(record)
    return out


class Pulls(unittest.TestCase):
    """Each test pulls the made-up city twice into its own folders."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.first = snapshot(self.folder.name, BASE_OFFENSES, BASE_CALLS, "2026-11-29")

    def second(self, offense_records, call_records=BASE_CALLS, pulled="2026-12-08"):
        return snapshot(self.folder.name, offense_records, call_records, pulled)


class NothingChanged(Pulls):
    def test_two_pulls_of_the_same_files_differ_in_nothing(self):
        found = compare.compare(self.first, self.second(BASE_OFFENSES), briefed=["78201", "78202"])
        self.assertEqual((found.changed, found.moved, found.new_months), ([], (), []))
        self.assertEqual(found.editions, ("2026-09", "2026-10"))
        said = compare.report(found)
        self.assertIn("The city's files as pulled on 2026-11-29, and as pulled on 2026-12-08", said)
        self.assertIn("offenses: 711 records, 2025-08-01 to 2026-10-31; now 711, 2025-08-01 to 2026-10-31", said)
        self.assertIn("No new month since the first pull.", said)
        self.assertIn("Months the first pull held whole (2025-08 to 2026-10): no count is different.", said)
        self.assertIn("Verdicts in the 2 editions the first pull could build (2026-09 to 2026-10): none is different.", said)

    def test_the_earlier_pull_goes_first(self):
        second = self.second(BASE_OFFENSES)
        with self.assertRaisesRegex(compare.CompareError, "pulled on 2026-12-08 and the second on 2026-11-29: give the earlier pull first"):
            compare.compare(second, self.first)

    def test_a_months_call_tables_that_did_not_change_are_counted_and_not_read(self):
        read = []
        loading = compare.load
        with mock.patch.object(compare, "load", lambda path, values=1: read.append(Path(path).as_posix()) or loading(path, values)):
            found = compare.compare(self.first, self.second(BASE_OFFENSES), briefed=[])
        self.assertFalse([path for path in read if "/calls/" in path])
        waits = next(table for table in found.tables if table.name == "waits.csv")
        self.assertGreater(waits.rows, 0)       # its rows are still counted, for "9 of 2,880 counts"


class ARevision(Pulls):
    """The city takes 39 offenses out of September 2026 in zip 78201: 80 become 41."""

    def setUp(self):
        super().setUp()
        self.found = compare.compare(self.first, self.second(without(BASE_OFFENSES, "78201", "2026-09", 39)), briefed=["78201"])

    def test_every_table_that_counts_those_records_differs(self):
        changed = {table.name: table for table in self.found.tables if table.changed}
        self.assertEqual(sorted(changed), ["areas.csv", "offense-types.csv", "offenses.csv", "reports.csv"])
        cell = changed["offenses.csv"].changed[0]
        self.assertEqual((cell.key, cell.month, cell.before, cell.after, cell.more), (("78201", "2026-09"), "2026-09", ("80",), ("41",), -39))
        self.assertEqual((changed["offenses.csv"].rows, changed["offenses.csv"].months, changed["offenses.csv"].more), (30, ["2026-09"], -39))
        self.assertEqual(changed["offense-types.csv"].changed[0].key, ("78201", "2026-09", "Assault Offenses"))
        self.assertEqual(changed["areas.csv"].changed[0].before, ("115",))        # 80 offenses and 35 calls in the one patrol area

    def test_the_flag_it_took_away_gets_its_own_line(self):
        # September was one month above the range and is back inside it, so October is no longer a second month running.
        moved = {(m.month, m.zip_code, m.measure): m for m in self.found.moved}
        october = moved["2026-10", "78201", compare.CRIME]
        self.assertEqual((october.before.status, october.after.status, october.flag), (rules.HIGH, rules.ABOVE, True))
        september = moved["2026-09", "78201", compare.CRIME]
        self.assertEqual((september.before.status, september.after.status, september.flag), (rules.ABOVE, rules.INSIDE, False))
        self.assertEqual((september.before.this.count, september.after.this.count), (80, 41))
        # The city is nearly all this one zip, and the zip's offenses nearly all one type, so the city's verdicts and that
        # type's moved with the zip's. A flag that came or went is listed first. The type is listed for October alone:
        # a type's verdict is on a receipt, and the zip had one in October, when it was flagged, and none in September.
        self.assertEqual([(m.month, m.zip_code, m.measure, m.name, m.flag) for m in self.found.moved],
                         [("2026-10", "", compare.CRIME, "", True), ("2026-10", "78201", compare.CRIME, "", True),
                          ("2026-10", "78201", compare.TYPE, "Assault Offenses", True),
                          ("2026-09", "", compare.CRIME, "", False), ("2026-09", "78201", compare.CRIME, "", False)])
        said = compare.report(self.found)
        self.assertIn("Months the first pull held whole (2025-08 to 2026-10): 4 counts are not what they were, in 4 of the 10 kinds of table.", said)
        self.assertIn("  offenses by zip and month (offenses.csv): 1 of 30 counts, in 2026-09; 39 fewer offenses", said)
        self.assertIn("Verdicts in the 2 editions the first pull could build (2026-09 to 2026-10): 5 are not what they were, and in 3 a flag came or went.", said)
        self.assertIn('  2026-10, zip 78201, type of offense "Assault Offenses": unusually high, now above its usual range. Count 80 both times. '
                      'Usual range 40 to 44 both times.', said)

    def test_each_verdict_is_checked_where_the_site_shows_it(self):
        # Reported crime is on the front page for every zip. Calls and kinds of call are on a brief. Types of offense are
        # on a receipt, which a flagged zip has whether or not it has a brief: 78201 was flagged in October.
        fewer_calls = [record for record in BASE_CALLS if not (record["Postal_Code"] == "78201" and record["Response_Date"].startswith("2026-09"))]
        revised = self.second(without(BASE_OFFENSES, "78201", "2026-09", 39), fewer_calls, pulled="2026-12-09")
        with_brief = compare.compare(self.first, revised, briefed=["78201"])
        none = compare.compare(self.first, revised, briefed=[])
        on = lambda found: sorted({(m.measure, m.zip_code) for m in found.moved})
        self.assertIn((compare.CALLS, "78201"), on(with_brief))
        self.assertIn((compare.KIND, "78201"), on(with_brief))
        # The city's calls are judged on no page: a brief sets a zip's change in calls beside the city's, and that is a figure.
        self.assertEqual(on(none), [(compare.CRIME, ""), (compare.CRIME, "78201"), (compare.TYPE, "78201")])
        self.assertNotIn((compare.CALLS, ""), on(with_brief))
        self.assertEqual([m.month for m in none.moved if m.measure == compare.TYPE], ["2026-10"])


class OtherChanges(Pulls):
    def test_a_record_that_moves_from_one_type_to_another_changes_no_total(self):
        # The daily watch counts by zip and month, and cannot see this.
        moved_type = [dict(record, NIBRS_Group="Robbery") if record["Report_ID"] == "a-78201-2026-03-0" else record for record in BASE_OFFENSES]
        found = compare.compare(self.first, self.second(moved_type), briefed=["78201"])
        self.assertEqual([table.name for table in found.tables if table.changed], ["offense-types.csv", "offense-groups.csv"])
        types = next(table for table in found.tables if table.name == "offense-types.csv")
        self.assertEqual([(cell.key[2], cell.before, cell.after) for cell in types.changed], [("Assault Offenses", ("40",), ("39",)), ("Robbery", None, ("1",))])
        groups = next(table for table in found.tables if table.name == "offense-groups.csv")
        self.assertEqual([(cell.key, cell.month, cell.before, cell.after) for cell in groups.changed], [(("Robbery",), "", None, ("PERSON",))])
        self.assertEqual(found.moved, ())

    def test_records_with_no_zip_count_toward_the_city_and_toward_no_zip(self):
        # 40 offenses a month come with no zip, all of one type. The city takes September's away. The city's reported
        # crime is judged again, because every offense counts toward it. The type is not: no page judges the types of
        # offenses with no zip.
        nowhere = [record for month in months.span("2025-08", "2026-10") for record in offenses(None, month, 40, "Arson", "PROPERTY", "n")]
        first = snapshot(self.folder.name, BASE_OFFENSES + nowhere, BASE_CALLS, "2026-11-30")
        revised = [record for record in nowhere if not record["Report_Date"].startswith("2026-09")]
        found = compare.compare(first, self.second(BASE_OFFENSES + revised), briefed=["78201", "78202"])
        types = next(table for table in found.tables if table.name == "offense-types.csv")
        self.assertEqual([(cell.key, cell.before, cell.after) for cell in types.changed], [(("", "2026-09", "Arson"), ("40",), None)])
        self.assertEqual([(m.measure, m.zip_code, m.month, m.before.status, m.after.status) for m in found.moved],
                         [(compare.CRIME, "", "2026-10", rules.HIGH, rules.ABOVE), (compare.CRIME, "", "2026-09", rules.ABOVE, rules.INSIDE)])

    def test_a_type_that_first_appears_in_a_new_month_is_new_with_it(self):
        # The city's class for each type has no month. November brings the first robbery on file: its class is new with
        # November, not a change to a month already pulled. A robbery that turns up in March is one.
        november = offenses("78201", "2026-11", 3, "Robbery")
        found = compare.compare(self.first, self.second(BASE_OFFENSES + november, BASE_CALLS + calls("78201", "2026-11", 30)), briefed=["78201"])
        groups = next(table for table in found.tables if table.name == "offense-groups.csv")
        self.assertEqual((found.changed, groups.new, found.new_months), ([], 1, ["2026-11"]))
        self.assertIn("no count is different", compare.report(found))
        both = compare.compare(self.first, self.second(BASE_OFFENSES + november + offenses("78201", "2026-03", 1, "Robbery", tag="r"),
                                                       BASE_CALLS + calls("78201", "2026-11", 30), pulled="2026-12-09"), briefed=["78201"])
        self.assertEqual([cell.key for cell in both.changed if cell.table == "offense-groups.csv"], [("Robbery",)])

    def test_a_type_seen_only_in_a_month_still_filling_in_can_go_without_a_revision(self):
        # The other way round. A pull on November 13 holds three robberies, all in November, which it does not hold
        # whole. The city then takes them away. Nothing in a month already pulled changed, and the class that went
        # with them is not listed as if something had.
        early = snapshot(self.folder.name, BASE_OFFENSES + offenses("78201", "2026-11", 3, "Robbery"), BASE_CALLS + calls("78201", "2026-11", 12), "2026-11-13")
        self.assertEqual(early.newest, "2026-10")
        found = compare.compare(early, self.second(BASE_OFFENSES, BASE_CALLS + calls("78201", "2026-11", 30)), briefed=["78201"])
        groups = next(table for table in found.tables if table.name == "offense-groups.csv")
        self.assertEqual((found.changed, groups.new), ([], 1))

    def test_a_brief_is_one_editions_and_so_is_what_is_checked_on_it(self):
        # Zip 78203 has a map and offenses every month, and calls in August 2025 alone: 400 of them. September 2026's
        # edition reads the 12 months from October 2025, finds no calls there and builds no brief for it. So when the
        # city cuts those 400 calls to one, September's calls verdict was on no page, and is not listed as a correction.
        steady = [record for month in months.span("2025-08", "2026-10") for record in offenses("78203", month, 4)]
        first = snapshot(self.folder.name, BASE_OFFENSES + steady, BASE_CALLS + calls("78203", "2025-08", 400), "2026-11-30")
        found = compare.compare(first, self.second(BASE_OFFENSES + steady, BASE_CALLS + calls("78203", "2025-08", 1)), briefed=["78201", "78203"])
        self.assertEqual([cell.before for cell in found.changed if cell.table == "calls.csv"], [("400",)])
        self.assertEqual([(m.measure, m.zip_code) for m in found.moved], [])
        # A zip with calls in an edition's 12 months has its brief, and is checked: 78201, as in the tests above.
        fewer = [record for record in BASE_CALLS if not (record["Postal_Code"] == "78201" and record["Response_Date"].startswith("2026-09"))]
        found = compare.compare(first, self.second(BASE_OFFENSES + steady, fewer + calls("78203", "2025-08", 400), pulled="2026-12-09"), briefed=["78201", "78203"])
        self.assertIn((compare.CALLS, "78201", "2026-09"), [(m.measure, m.zip_code, m.month) for m in found.moved])

    def test_a_new_month_is_named_and_is_not_a_revision(self):
        newer = self.second(BASE_OFFENSES + offenses("78201", "2026-11", 44), BASE_CALLS + calls("78201", "2026-11", 30))
        found = compare.compare(self.first, newer, briefed=["78201"])
        self.assertEqual((found.new_months, found.changed, found.moved), (["2026-11"], [], ()))
        self.assertEqual(next(table for table in found.tables if table.name == "offenses.csv").new, 1)
        self.assertIn("New since the first pull: 2026-11. A new month is not a change to a published one.", compare.report(found))

    def test_a_month_the_first_pull_held_in_part_is_new_too(self):
        # A pull on November 13 holds twelve days of November: its newest whole month is October. When the rest of
        # November arrives, that is the month filling in, not a change to a published figure.
        early = snapshot(self.folder.name, BASE_OFFENSES + offenses("78201", "2026-11", 12), BASE_CALLS + calls("78201", "2026-11", 12), "2026-11-13")
        self.assertEqual((early.files["offenses"]["last"], early.newest), ("2026-11-12", "2026-10"))
        found = compare.compare(early, self.second(BASE_OFFENSES + offenses("78201", "2026-11", 44), BASE_CALLS + calls("78201", "2026-11", 30)), briefed=["78201"])
        self.assertEqual((found.changed, found.moved, found.new_months), ([], (), ["2026-11"]))
        self.assertGreater(sum(table.new for table in found.tables), 0)


class TheRecord(Pulls):
    def test_the_full_list_and_the_summary_are_written(self):
        found = compare.compare(self.first, self.second(without(BASE_OFFENSES, "78201", "2026-09", 39)), briefed=["78201"])
        with tempfile.TemporaryDirectory() as out:
            written = compare.write(found, out)
            self.assertEqual([path.name for path in written], ["changes.csv", "revision.json"])
            with open(written[0], newline="") as handle:
                rows = list(csv.reader(handle))
            self.assertEqual(rows[0], ["table", "month", "row", "before", "after"])
            self.assertIn(["offenses.csv", "2026-09", "78201 | 2026-09", "80", "41"], rows)
            self.assertEqual(len(rows), 5)
            note = json.loads(written[1].read_text())
        self.assertEqual((note["older"]["pulled"], note["newer"]["pulled"], note["new_months"], note["whole_months"]),
                         ("2026-11-29", "2026-12-08", [], ["2025-08", "2026-10"]))
        self.assertEqual(note["tables"]["offenses.csv"], {"counts": 30, "changed": 1, "months": ["2026-09"], "more": -39, "in_new_months": 0})
        self.assertEqual(note["verdicts"][1], {"month": "2026-10", "measure": "reported crime", "zip": "78201", "name": "", "flag": True,
                                               "before": {"status": "high", "count": 80, "usual_low": 40, "usual_high": 44},
                                               "after": {"status": "above", "count": 80, "usual_low": 40, "usual_high": 44}})

    def test_the_command_prints_the_report_and_writes_where_it_is_told(self):
        newer = self.second(without(BASE_OFFENSES, "78201", "2026-09", 39))
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(compare.main([str(self.first.folder), str(newer.folder), "--out", out]), 0)
            self.assertTrue((Path(out) / "revision.json").exists())
        self.assertIn("a flag came or went", said.getvalue())
        self.assertIn("2026-10, zip 78201, reported crime: unusually high, now above its usual range. Count 80 both times.", said.getvalue())
        with contextlib.redirect_stderr(io.StringIO()) as failed:
            self.assertEqual(compare.main([str(newer.folder), str(self.first.folder)]), 2)
            self.assertEqual(compare.main([self.folder.name, str(newer.folder)]), 2)
        self.assertIn("give the earlier pull first", failed.getvalue())
        self.assertIn("has no manifest.json", failed.getvalue())


class TheRule(unittest.TestCase):
    def test_a_verdict_reads_nothing_after_its_month(self):
        # So one pull's whole table judges every edition, and a changed count reaches only the 14 editions from its month on.
        table = counts.load(FIXTURES / "counts-2026-11-25" / "offenses.csv")
        for zip_code in ("78216", "78213", "78239"):
            series = table.by_zip[zip_code]
            for month in ("2024-02", "2025-06", "2026-03"):
                cut = {m: n for m, n in series.items() if m <= month}
                self.assertEqual(rules.judge(series, month, table.first), rules.judge(cut, month, table.first))
        self.assertEqual(compare.REACH, 13)
        # A count in January 2025 is in the usual range of February 2026's edition and is not read by March 2026's.
        series = dict(table.by_zip["78216"])
        changed = dict(series, **{"2025-01": series["2025-01"] + 500})
        self.assertNotEqual(rules.judge(series, "2026-02", table.first), rules.judge(changed, "2026-02", table.first))
        self.assertEqual(rules.judge(series, "2026-03", table.first).status, rules.judge(changed, "2026-03", table.first).status)
        self.assertEqual(rules.judge(series, "2026-03", table.first).this, rules.judge(changed, "2026-03", table.first).this)


if __name__ == "__main__":
    unittest.main()
