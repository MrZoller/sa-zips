"""The pull: every table an edition is built from, read from the city's service and checked against each other.

No test asks the city anything. A small made-up city stands in for its query service: it holds records with the
city's own field names and answers the same questions the pull asks, with the same row limit.
"""

import collections
import csv
import datetime
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

from sazips import pull

sys.path.insert(0, str(Path(__file__).parent.parent / "watch"))
import watch  # noqa: E402


def offense(day, zip_code, group, against, report, area="NORTH"):
    return {"Report_Date": day, "Zip_Code": zip_code, "NIBRS_Group": group, "NIBRS_Crime_Against": against, "Report_ID": report, "Service_Area": area}


def call(stamp, zip_code, problem, kind="Non-Emergency", seconds="120.0", ended="Cleared", area="NORTH"):
    return {"Response_Date": stamp, "Postal_Code": zip_code, "Problem": problem, "Type": kind, "Seconds": seconds, "Disposition_Type": ended,
            "Service_Area": area}


class City:
    """A stand-in for the city's query service. It answers the pull's questions from the records it holds."""

    FIELDS = {'"Zip_Code"': "Zip_Code", '"Postal_Code"': "Postal_Code", '"NIBRS_Group"': "NIBRS_Group", '"NIBRS_Crime_Against"': "NIBRS_Crime_Against",
              '"Service_Area"': "Service_Area", '"Problem"': "Problem", '"Type"': "Type", '"Seconds"': "Seconds", '"Disposition_Type"': "Disposition_Type"}

    def __init__(self, offenses, calls, limit=pull.ROW_LIMIT):
        self.records = {pull.FILES["offenses"]["resource"]: list(offenses), pull.FILES["calls"]["resource"]: list(calls)}
        self.limit, self.asked, self.after = limit, [], {}

    def value(self, record, column):
        if column in self.FIELDS:
            return record[self.FIELDS[column]]
        if column.startswith("LEFT(RIGHT("):                    # the hour of a call
            return record["Response_Date"][-12:][:2]
        if column.startswith("LEFT("):                          # the month of a record
            return record[re.search(r'LEFT\("(\w+)", 7\)', column)[1]][:7]
        if column.startswith("CASE WHEN"):                      # whether an officer started the call
            return 1 if record["Seconds"] in ("0.0", "1.0", "2.0", "3.0") else 0
        raise AssertionError(f"the made-up city cannot read {column}")

    def ask(self, query):
        self.asked.append(query)
        if len(self.asked) in self.after:                       # the city changes its file in the middle of a pull
            self.after[len(self.asked)](self)
        table = re.search(r'FROM "([0-9a-f-]+)"', query)[1]
        records = self.records[table]
        if "min(" in query:
            date = re.search(r'min\("(\w+)"\)', query)[1]
            return [{"n": len(records), "a": min(r[date] for r in records), "b": max(r[date] for r in records)}]
        date, start, end = re.search(r'WHERE "(\w+)" >= \'([\d-]+)\' AND "\w+" < \'([\d-]+)\'', query).groups()
        records = [r for r in records if start <= r[date][:10] < end]
        select = query[len("SELECT "):query.index(" AS n FROM")]
        columns = re.findall(r"(.+?) AS (\w+)(?:, |$)", select[:select.rindex(", ")])
        found = collections.defaultdict(set if "DISTINCT" in select else int)
        for record in records:
            key = tuple(self.value(record, column) for column, _ in columns)
            if "DISTINCT" in select:
                found[key].add(record["Report_ID"])
            else:
                found[key] += 1
        rows = [dict(zip((name for _, name in columns), key), n=len(n) if isinstance(n, set) else n) for key, n in found.items()]
        return rows[:self.limit]


OFFENSES = [offense("2026-09-03", "78201", "Assault Offenses", "PERSON", "R1"), offense("2026-09-03", "78201", "Larceny/Theft Offenses", "PROPERTY", "R1"),
            offense("2026-09-20", "78201", "Assault Offenses", "PERSON", "R2"), offense("2026-10-05", "78201", "Assault Offenses", "PERSON", "R3"),
            offense("2026-10-09", "78202", "Arson", "PROPERTY", "R4", area="EAST"), offense("2026-10-31", None, "Arson", "PROPERTY", "R5")]
CALLS = [call("2026-09-01 08:15:00.000", "78201", "Burglary"), call("2026-09-14 13:05:22.000", "78201", "Burglary", seconds=None, ended="NOR"),
         call("2026-09-30 23:59:59.000", "78202", "Traffic Stop", seconds="0.0", area="EAST"),
         call("2026-10-02 00:00:01.000", "78201", "Burglary", kind="Emergency", seconds="45.0"),
         call("2026-10-31 19:30:00.000", None, "Traffic Stop", seconds="2.0", ended="Cancelled Call")]


def table(path):
    with open(path, newline="") as handle:
        return [tuple(row) for row in csv.reader(handle)][1:]


class TheQuestions(unittest.TestCase):
    def test_the_two_files_are_the_ones_the_daily_watch_reads(self):
        for file, spec in pull.FILES.items():
            self.assertEqual(spec, {key: watch.FILES[file][key] for key in ("resource", "zip", "date")})

    def test_a_reply_at_the_row_limit_is_split_by_date_and_the_halves_added_up(self):
        city = City(OFFENSES, CALLS, limit=2)       # two rows is this city's limit, so most questions must be split
        ask = lambda query: (lambda rows: None if len(rows) >= 2 else rows)(city.ask(query))
        found = pull.grouped(ask, "offenses", '"Zip_Code" AS z', datetime.date(2026, 9, 1), datetime.date(2026, 11, 1))
        self.assertEqual(found, {("78201",): 4, ("78202",): 1, ("",): 1})
        self.assertGreater(len(city.asked), 1)

    def test_one_day_that_reaches_the_limit_stops_the_pull(self):
        with self.assertRaisesRegex(pull.PullError, "one day, 2026-09-03, reaches the service's row limit"):
            pull.grouped(lambda query: None, "offenses", '"Zip_Code" AS z', datetime.date(2026, 9, 3), datetime.date(2026, 9, 4))

    def test_a_type_of_offense_in_two_classes_stops_the_pull(self):
        city = City(OFFENSES + [offense("2026-10-10", "78201", "Arson", "PERSON", "R6")], CALLS)
        with self.assertRaisesRegex(pull.PullError, "more than one class.*Arson"):
            pull.groups(city.ask, pull.facts(city.ask, "offenses"))


class ASnapshot(unittest.TestCase):
    def test_every_table_is_written_and_the_tables_agree(self):
        city = City(OFFENSES, CALLS)
        with tempfile.TemporaryDirectory() as folder:
            out = pull.pull(folder, city.ask, "2026-11-29", say=lambda line: None)
            self.assertEqual(out, Path(folder) / "2026-11-29")
            self.assertEqual(table(out / "offenses.csv"), [("", "2026-10", "1"), ("78201", "2026-09", "3"), ("78201", "2026-10", "1"), ("78202", "2026-10", "1")])
            self.assertEqual(table(out / "offense-types.csv")[1:3], [("78201", "2026-09", "Assault Offenses", "2"), ("78201", "2026-09", "Larceny/Theft Offenses", "1")])
            # One report can list several offenses: R1 lists two.
            self.assertEqual(table(out / "reports.csv"), [("", "2026-10", "1"), ("78201", "2026-09", "2"), ("78201", "2026-10", "1"), ("78202", "2026-10", "1")])
            self.assertEqual(table(out / "offense-groups.csv"), [("Arson", "PROPERTY"), ("Assault Offenses", "PERSON"), ("Larceny/Theft Offenses", "PROPERTY")])
            # A zip's patrol area is read from both files together, and only from records with a zip.
            self.assertEqual(table(out / "areas.csv"), [("78201", "2026-09", "NORTH", "5"), ("78201", "2026-10", "NORTH", "2"),
                                                        ("78202", "2026-09", "EAST", "1"), ("78202", "2026-10", "EAST", "1")])
            self.assertEqual(table(out / "calls" / "2026-09" / "waits.csv"), [("78201", "2026-09", "Non-Emergency", "8", "120", "1"),
                                                                             ("78201", "2026-09", "Non-Emergency", "13", "", "1"),
                                                                             ("78202", "2026-09", "Non-Emergency", "23", "0", "1")])
            self.assertEqual(table(out / "calls" / "2026-09" / "outcomes.csv"), [("78201", "2026-09", "Burglary", "Cleared", "1"),
                                                                                ("78201", "2026-09", "Burglary", "NOR", "1"),
                                                                                ("78202", "2026-09", "Traffic Stop", "Cleared", "1")])
            self.assertEqual(table(out / "calls" / "2026-10" / "starts.csv"), [("2026-10", "Burglary", "0", "1"), ("2026-10", "Traffic Stop", "1", "1")])
            manifest = json.loads((out / pull.MANIFEST).read_text())
            self.assertEqual((manifest["pulled"], manifest["months"]), ("2026-11-29", ["2026-09", "2026-10"]))
            self.assertEqual(manifest["files"]["calls"], {"resource": pull.FILES["calls"]["resource"], "rows": 5, "first": "2026-09-01", "last": "2026-10-31"})
            self.assertEqual(len(manifest["tables"]), 13)
            self.assertEqual(manifest["tables"]["offenses.csv"]["sha256"], pull.checksum(out / "offenses.csv"))

    def test_a_file_that_changes_during_the_pull_leaves_no_snapshot(self):
        city = City(OFFENSES, CALLS)
        # After the calls are counted by zip and month, the city adds a call to September.
        city.after[8] = lambda held: held.records[pull.FILES["calls"]["resource"]].append(call("2026-09-09 09:00:00.000", "78201", "Burglary"))
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(pull.PullError, "the city's files changed while they were read"):
                pull.pull(folder, city.ask, "2026-11-29", say=lambda line: None)
            self.assertFalse((Path(folder) / "2026-11-29" / pull.MANIFEST).exists())

    def test_a_pull_that_was_cut_off_does_not_ask_for_a_month_twice(self):
        city = City(OFFENSES, CALLS)
        with tempfile.TemporaryDirectory() as folder:
            pull.pull(folder, city.ask, "2026-11-29", say=lambda line: None)
            first = len(city.asked)
            pull.pull(folder, city.ask, "2026-11-29", say=lambda line: None)
            asked_again = city.asked[first:]
            self.assertFalse([query for query in asked_again if '"Disposition_Type"' in query or "RIGHT(" in query])
            self.assertTrue((Path(folder) / "2026-11-29" / pull.MANIFEST).exists())

    def test_months_written_before_the_calls_file_changed_are_asked_for_again(self):
        city = City(OFFENSES, CALLS)
        with tempfile.TemporaryDirectory() as folder:
            out = pull.pull(folder, city.ask, "2026-11-29", say=lambda line: None)
            # The city swaps one September call for another kind: the month's total is the same, and its tables are not.
            city.records[pull.FILES["calls"]["resource"]][0] = call("2026-09-01 08:15:00.000", "78201", "Fight")
            city.records[pull.FILES["calls"]["resource"]].append(call("2026-10-30 10:00:00.000", "78202", "Fight", area="EAST"))
            said = []
            pull.pull(folder, city.ask, "2026-11-29", say=said.append)
            self.assertIn("the calls file has changed since the earlier pull today: every month is asked for again", said)
            self.assertIn(("78201", "2026-09", "Fight", "Cleared", "1"), table(out / "calls" / "2026-09" / "outcomes.csv"))


if __name__ == "__main__":
    unittest.main()
