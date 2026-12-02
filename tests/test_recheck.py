"""Each flag of an edition, worked out again from the city's service (sazips/recheck.py).

No test asks the city anything. A stand-in for its query service holds what a pull's tables hold, answers the
questions the check asks, and can be made to hold something else, as the city's files can after a pull.
"""

import contextlib
import csv
import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sazips import compare, coverage, job, months, pull, recheck, rules
from tests import test_job

MONTH = "2026-10"
RESOURCE = {spec["resource"]: file for file, spec in pull.FILES.items()}
# The one shape of question the check asks: a file's records by month, and by type too for a receipt or a brief,
# over a span of days, for one zip or for none.
QUESTION = re.compile(r'^SELECT LEFT\("(?P<date>\w+)", 7\) AS m(?:, "(?P<type>\w+)" AS t)?, count\(\*\) AS n FROM "(?P<resource>[0-9a-f-]+)" '
                      r'WHERE "(?P=date)" >= \'(?P<start>\d{4}-\d\d-01)\' AND "(?P=date)" < \'(?P<end>\d{4}-\d\d-01)\''
                      r'(?: AND "(?P<zip_column>\w+)" IN \(\'(?P<zip>\d{5})\'\))? GROUP BY (?P<by>1|1, 2)$')


def rows(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


class Tables:
    """A stand-in for the city's query service that holds what a pull's tables hold."""

    def __init__(self, snapshot):
        self.files = {file: dict(held) for file, held in snapshot.files.items()}
        self.by_month = {file: {(row["zip"], row["month"]): int(row["count"]) for row in rows(snapshot.folder / f"{file}.csv")} for file in pull.FILES}
        self.by_type = {file: {(row["zip"], row["month"], row["type"]): int(row["count"]) for row in rows(snapshot.folder / name)}
                        for file, name in (("offenses", "offense-types.csv"), ("calls", "call-kinds.csv"))}
        self.asked, self.down = [], False

    def add(self, file, zip_code, month, more, kind=None):
        """The city changes a count after the pull: `more` records in one zip's month, of one type when `kind` is given."""
        if kind is None:
            self.by_month[file][zip_code, month] = self.by_month[file].get((zip_code, month), 0) + more
        else:
            self.by_type[file][zip_code, month, kind] = self.by_type[file].get((zip_code, month, kind), 0) + more

    def ask(self, query):
        self.asked.append(query)
        if self.down:
            raise pull.PullError("the city's service did not answer after 3 tries: made up")
        if "min(" in query:
            held = self.files[RESOURCE[re.search(r'FROM "([0-9a-f-]+)"', query)[1]]]
            return [{"n": held["rows"], "a": held["first"], "b": held["last"]}]
        asked = QUESTION.match(query)
        assert asked, f"the stand-in does not know this question: {query}"
        file = RESOURCE[asked["resource"]]
        spec = pull.FILES[file]
        assert asked["date"] == spec["date"] and asked["zip_column"] in (None, spec["zip"]) and asked["type"] in (None, pull.TYPE_COLUMN[file])
        assert (asked["by"] == "1, 2") == bool(asked["type"])
        inside = lambda month: asked["start"][:7] <= month < asked["end"][:7]
        found = {}
        if asked["type"]:
            for (zip_code, month, kind), n in self.by_type[file].items():
                if zip_code == asked["zip"] and inside(month):
                    found[month, kind] = found.get((month, kind), 0) + n
            return [{"m": month, "t": kind or None, "n": n} for (month, kind), n in found.items() if n]
        for (zip_code, month), n in self.by_month[file].items():
            if asked["zip"] in (None, zip_code) and inside(month):
                found[month] = found.get(month, 0) + n
        return [{"m": month, "n": n} for month, n in found.items() if n]


def with_a_flagged_kind(folder):
    """The pinned snapshot, with one kind of call in 78213 made unusually low: the pinned tables flag no kind."""
    snapshot = test_job.pinned(folder)
    path = snapshot.folder / "call-kinds.csv"
    table = rows(path)
    for row in table:
        if (row["zip"], row["type"]) == ("78213", "Assist the Public") and row["month"] in ("2026-09", MONTH):
            row["count"] = "10"
    pull.write(path, list(table[0]), (list(row.values()) for row in table))
    return test_job.manifest(folder, test_job.PULLED, "2026-10-31", months.span("2023-01", MONTH))


class ThePlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.snapshot = with_a_flagged_kind(cls.folder.name)
        cls.plan = recheck.to_check(cls.snapshot, MONTH)

    def of(self, measure):
        return [what for what in self.plan.wanted if what.measure == measure]

    def test_every_reading_on_the_front_page_is_worked_out_again_flagged_or_not(self):
        crime = self.of(recheck.CRIME)
        self.assertEqual(crime[0], recheck.Measure(recheck.CRIME, ""))                        # the city's
        self.assertEqual(len(crime), 68)                                                      # and 67 zips'
        ed = recheck.compare.counts.load(self.snapshot.folder / "offenses.csv")
        self.assertEqual([what.zip_code for what in crime[1:]], ed.zips)                      # every zip the front page judges
        self.assertEqual(self.plan.receipts, ("78216", "78235", "78240"))

    def test_every_type_of_offense_on_a_flagged_zips_receipt_is_worked_out_again(self):
        types = self.of(recheck.TYPE)
        self.assertEqual({what.zip_code for what in types}, {"78216", "78235", "78240"})
        self.assertEqual(len([what for what in types if what.zip_code == "78216"]), 23)
        self.assertIn(recheck.Measure(recheck.TYPE, "78216", "Larceny/Theft Offenses"), types)
        self.assertIn(recheck.Measure(recheck.TYPE, "78216", "Arson"), types)                 # too few to judge, and on the receipt

    def test_on_a_brief_each_flag_is_worked_out_again_and_nothing_else(self):
        self.assertEqual(self.of(recheck.CALLS), [recheck.Measure(recheck.CALLS, zip_code) for zip_code in ("78216", "78221", "78240")])
        self.assertEqual(self.of(recheck.KIND), [recheck.Measure(recheck.KIND, "78213", "Assist the Public")])
        first = self.plan.first
        for what in self.of(recheck.CALLS) + self.of(recheck.KIND):
            self.assertTrue(rules.judge(self.plan.wanted[what], MONTH, first[what.measure]).flagged)
        # 78239's fights are above their usual range for one month. That is not a flag, and it is not asked about.
        self.assertNotIn(recheck.Measure(recheck.KIND, "78239", "Fight"), self.plan.wanted)

    def test_a_zip_with_no_brief_in_the_edition_has_no_flag_on_one(self):
        plan = recheck.to_check(self.snapshot, MONTH, briefed=("78213",))                     # only 78213 has a map
        self.assertEqual([what for what in plan.wanted if what.measure == recheck.CALLS], [])
        self.assertEqual(len([what for what in plan.wanted if what.measure == recheck.KIND]), 1)
        # A zip with a map and no calls in the edition's 12 months has no brief either, as the job decides it.
        series, first = compare.series_of(self.snapshot)
        emptied = {key: ({} if key[0] == recheck.CALLS and key[1] == "78213" else held) for key, held in series.items()}
        with mock.patch.object(compare, "series_of", return_value=(emptied, first)):
            plan = recheck.to_check(self.snapshot, MONTH, briefed=("78213",))
        self.assertEqual([what for what in plan.wanted if what.measure in (recheck.CALLS, recheck.KIND)], [])

    def test_the_zips_with_a_brief_are_the_ones_the_job_builds_a_brief_for(self):
        # The job goes by the month's table of waits, and this by the calls on file. The real snapshot agrees on all 61;
        # the pinned one holds waits for two zips only, and both ways give those two a brief.
        with tempfile.TemporaryDirectory() as work:
            built = job.briefed(job.cut(self.snapshot, MONTH, work))
        self.assertEqual(built, ["78213", "78239"])
        calls = recheck.compare.counts.load(self.snapshot.folder / "calls.csv")
        year = months.span("2025-11", MONTH)
        self.assertTrue(all(any(calls.by_zip[zip_code].get(each) for each in year) for zip_code in built))
        self.assertTrue(set(built) <= set(coverage.load()))

    def test_an_edition_the_snapshot_cannot_build_is_refused(self):
        with self.assertRaisesRegex(recheck.RecheckError, "has editions from 2024-02 to 2026-10, not 2026-11"):
            recheck.to_check(self.snapshot, "2026-11")

    def test_the_months_the_rule_reads(self):
        self.assertEqual(recheck.read_by(MONTH), months.span("2025-09", "2026-10"))
        self.assertEqual(len(recheck.read_by(MONTH)), rules.BASELINE + 2)


class TheQuestions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.snapshot = with_a_flagged_kind(cls.folder.name)

    def test_each_question_is_about_one_zip_or_the_city_over_the_months_the_rule_reads(self):
        city = Tables(self.snapshot)
        result = recheck.check(self.snapshot, MONTH, city.ask, today=lambda: "2026-11-26")
        questions = [QUESTION.match(query) for query in city.asked if "min(" not in query]
        self.assertTrue(all(questions))
        self.assertEqual({(asked["start"], asked["end"]) for asked in questions}, {("2025-09-01", "2026-11-01")})
        no_zip = [asked for asked in questions if asked["zip"] is None]
        self.assertEqual(len(no_zip), 1)                                                      # the city's reported crime
        self.assertEqual((RESOURCE[no_zip[0]["resource"]], no_zip[0]["type"]), ("offenses", None))
        # One question a zip for the front page, one for each receipt, one for each zip with a flag on its brief.
        asked = sorted((RESOURCE[q["resource"]], bool(q["type"])) for q in questions if q["zip"])
        self.assertEqual({key: asked.count(key) for key in set(asked)},
                         {("offenses", False): 67, ("offenses", True): 3, ("calls", False): 3, ("calls", True): 1})
        self.assertEqual(len(city.asked), len(set(city.asked)))                               # none is asked twice
        self.assertEqual(result.questions, len(city.asked))
        self.assertEqual(result.questions, 1 + 67 + 3 + 3 + 1 + 2)                            # and each file is asked what it holds

    def test_a_question_only_ever_holds_a_zip_code(self):
        for wrong in ("78216' OR '1'='1", "7821", "782160", "Not Listed", "78216 "):
            with self.assertRaisesRegex(recheck.RecheckError, "is not a zip code"):
                recheck.answer(lambda query: self.fail("the city was asked"), "offenses", MONTH, wrong)

    def test_an_answer_is_read_month_by_month_and_a_type_with_no_name_is_kept(self):
        city = Tables(self.snapshot)
        self.assertEqual(recheck.answer(city.ask, "offenses", MONTH, "78216")["2026-10"], 411)
        self.assertEqual(sorted(recheck.answer(city.ask, "offenses", MONTH, "78216")), months.span("2025-09", "2026-10"))
        city.add("offenses", "78216", MONTH, 2, kind="")
        by_type = recheck.answer(city.ask, "offenses", MONTH, "78216", by_type=True)
        self.assertEqual((by_type[MONTH, ""], by_type[MONTH, "Larceny/Theft Offenses"] > 0), (2, True))


class TheCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.snapshot = with_a_flagged_kind(cls.folder.name)

    def check(self, city):
        return recheck.check(self.snapshot, MONTH, city.ask, today=lambda: "2026-11-26")

    def reading(self, result, measure, zip_code, name=""):
        return next(r for r in result.readings if r.what == recheck.Measure(measure, zip_code, name))

    def test_when_the_city_holds_what_the_pull_holds_every_flag_holds(self):
        result = self.check(Tables(self.snapshot))
        self.assertEqual((result.month, result.pulled, result.asked, result.holds), (MONTH, test_job.PULLED, "2026-11-26", True))
        self.assertEqual((len(result.readings), len(result.flags), result.lost, result.revised), (68 + 65 + 3 + 1, 9, [], []))
        self.assertEqual([(r.what.measure, r.what.zip_code, r.pulled.status) for r in result.flags if not r.what.name],
                         [("reported crime", "78216", "low"), ("reported crime", "78235", "high"), ("reported crime", "78240", "low"),
                          ("calls", "78216", "low"), ("calls", "78221", "low"), ("calls", "78240", "low")])
        self.assertEqual(recheck.report(result), "\n".join([
            "The 2026-10 edition, built from the pull of 2026-11-25, and the city's service as asked on 2026-11-26", "",
            "Worked out again from the city's answers:",
            "  the front page: the city's reported crime and that of 67 zips",
            "  receipts: 65 types of offense in 3 flagged zips",
            "  briefs, each flag: the calls of 3 zips and 1 kind of call",
            "77 questions were asked, each about one zip or about the city.", "",
            "The edition makes 9 flags among these readings. All 9 hold.",
            "Every reading is what the edition says.",
            "Every count is what the pull holds.", ""]))

    def test_the_reading_from_the_pull_is_the_editions_own(self):
        result = self.check(Tables(self.snapshot))
        ed = recheck.compare.counts.load(self.snapshot.folder / "offenses.csv")
        own = rules.judge(ed.by_zip["78216"], MONTH, ed.first)
        there = self.reading(result, recheck.CRIME, "78216")
        self.assertEqual((there.pulled, there.now), (own, own))
        self.assertEqual((own.status, own.this.count, own.this.usual_low, own.this.usual_high), ("low", 411, 443, 583))
        self.assertEqual(self.reading(result, recheck.CRIME, "").pulled, rules.judge(ed.city, MONTH, ed.first))

    def test_a_count_the_city_has_changed_that_leaves_the_reading_the_same_is_said_and_the_flag_holds(self):
        city = Tables(self.snapshot)
        city.add("offenses", "78216", "2026-03", 2)                 # two more offenses in a month of 78216's usual range
        result = self.check(city)
        self.assertTrue(result.holds)
        self.assertEqual([(r.what.said, r.differ) for r in result.revised],
                         [("the city, reported crime", (("2026-03", 11468, 11470),)), ("zip 78216, reported crime", (("2026-03", 523, 525),))])
        text = recheck.report(result)
        self.assertIn("The edition makes 9 flags among these readings. All 9 hold.\nEvery reading is what the edition says.\n", text)
        self.assertIn("2 counts are not what the pull holds. In 2 readings the reading is the same with the city's count:\n"
                      "  the city, reported crime: 2026-03, 11,468 in the pull and 11,470 now. Inside its usual range both ways.\n"
                      "  zip 78216, reported crime: 2026-03, 523 in the pull and 525 now. Unusually low both ways.\n", text)

    def test_a_flag_that_does_not_hold_is_said_first_with_the_counts_both_ways(self):
        city = Tables(self.snapshot)
        city.add("offenses", "78216", MONTH, 100)                   # by the city's answer October is back inside 78216's usual range
        result = self.check(city)
        self.assertFalse(result.holds)
        lost = result.lost
        self.assertEqual([(r.what.said, r.pulled.status, r.now.status, r.differ) for r in lost],
                         [("zip 78216, reported crime", "low", "inside", ((MONTH, 411, 511),))])
        text = recheck.report(result)
        self.assertIn("The edition makes 9 flags among these readings. 8 of them hold.\n1 reading is not what the edition says:\n"
                      "  zip 78216, reported crime: unusually low in the edition, inside its usual range by the city's answer. "
                      "2026-10, 411 in the pull and 511 now.\n", text)
        # The city's own count moved by the same hundred, and its reading did not.
        self.assertIn("2 counts are not what the pull holds. In 1 reading the reading is the same with the city's count:\n"
                      "  the city, reported crime: 2026-10, 10,593 in the pull and 10,693 now. Inside its usual range both ways.\n", text)
        self.assertEqual(recheck.summary(result)["not_holding"],
                         [{"measure": "reported crime", "zip": "78216", "name": "", "edition": "low", "city": "inside", "counts": [[MONTH, 411, 511]]}])

    def test_a_flag_the_edition_should_have_made_is_caught(self):
        # 78201 had a normal October in the pull. By the city's answer its last two months are far under its usual range.
        city = Tables(self.snapshot)
        before = self.reading(self.check(city), recheck.CRIME, "78201").pulled
        self.assertEqual(before.status, "inside")
        city.add("offenses", "78201", "2026-09", -before.last.count)
        city.add("offenses", "78201", MONTH, -before.this.count)
        result = self.check(city)
        self.assertEqual([(r.what.said, r.pulled.status, r.now.status) for r in result.lost if r.what.zip_code],
                         [("zip 78201, reported crime", "inside", "low")])
        self.assertIn("zip 78201, reported crime: inside its usual range in the edition, unusually low by the city's answer.", recheck.report(result))

    def test_a_reading_that_is_not_a_flag_is_held_to_what_the_edition_says_too(self):
        # 78201 was inside its usual range in the pull. By the city's answer October alone is under it: one month outside
        # is not a flag, and the front page still counts and lists such a zip, so the reading is not what the edition says.
        city = Tables(self.snapshot)
        before = self.reading(self.check(city), recheck.CRIME, "78201").pulled
        city.add("offenses", "78201", MONTH, before.this.usual_low - before.this.count - 40)
        result = self.check(city)
        self.assertEqual([(r.what.said, r.pulled.status, r.now.status, r.pulled.flagged, r.now.flagged) for r in result.lost if r.what.zip_code],
                         [("zip 78201, reported crime", "inside", "below", False, False)])
        self.assertFalse(result.holds)
        self.assertIn("The edition makes 9 flags among these readings. All 9 hold.\n", recheck.report(result))
        self.assertIn("is not what the edition says:\n", recheck.report(result))

    def test_a_flag_on_a_brief_that_does_not_hold_is_caught(self):
        city = Tables(self.snapshot)
        # In the pull 78221 had 2,786 calls in October against a usual 2,903 to 3,291, and 78213 had 10 calls to assist
        # the public against a usual 31 to 57: the kind made unusually low for these tests. The city now has more of both.
        city.add("calls", "78221", MONTH, 300)
        city.add("calls", "78213", MONTH, 40, kind="Assist the Public")
        result = self.check(city)
        self.assertEqual([(r.what.said, r.pulled.status, r.now.status, r.differ) for r in result.lost],
                         [("zip 78221, calls", "low", "inside", ((MONTH, 2786, 3086),)),
                          ('zip 78213, kind of call "Assist the Public"', "low", "inside", ((MONTH, 10, 50),))])
        self.assertIn('zip 78213, kind of call "Assist the Public": unusually low in the edition, inside its usual range by the city\'s answer. '
                      "2026-10, 10 in the pull and 50 now.", recheck.report(result))
        self.assertIn("The edition makes 9 flags among these readings. 7 of them hold.\n2 readings are not what the edition says:\n", recheck.report(result))

    def test_a_type_on_a_receipt_is_judged_from_the_citys_answer_for_that_type(self):
        city = Tables(self.snapshot)
        city.add("offenses", "78216", MONTH, 90, kind="Larceny/Theft Offenses")
        result = self.check(city)
        self.assertEqual([(r.what.said, r.pulled.status) for r in result.lost], [('zip 78216, type of offense "Larceny/Theft Offenses"', "low")])
        self.assertNotEqual(result.lost[0].now.status, "low")
        self.assertTrue(self.reading(result, recheck.TYPE, "78216", "Destruction/Damage/Vandalism of Property").holds)

    def test_a_type_the_city_now_has_in_a_flagged_zip_is_on_its_receipt_too(self):
        city = Tables(self.snapshot)
        city.add("offenses", "78235", MONTH, 3, kind="Gambling Offenses")       # no such type in 78235 when it was pulled
        result = self.check(city)
        new = self.reading(result, recheck.TYPE, "78235", "Gambling Offenses")
        self.assertEqual((new.differ, new.pulled.this.count, new.now.this.count), (((MONTH, 0, 3),), 0, 3))
        self.assertEqual(len(result.readings), 68 + 65 + 3 + 1 + 1)

    def test_the_citys_first_month_is_the_one_it_gives_now(self):
        # A file that now starts later than the edition needs cannot be judged again, and the check says so.
        city = Tables(self.snapshot)
        city.files["offenses"]["first"] = "2025-10-01"
        with self.assertRaisesRegex(recheck.RecheckError, "cannot be judged again from the city's offenses file: 2026-10 needs records back to 2025-09"):
            self.check(city)

    def test_a_file_that_no_longer_holds_the_month_whole_stops_the_check(self):
        city = Tables(self.snapshot)
        city.files["calls"]["last"] = "2026-10-30"
        with self.assertRaisesRegex(recheck.RecheckError, "the city's calls file now runs only to 2026-10-30: it no longer holds 2026-10 whole"):
            self.check(city)

    def test_a_service_that_does_not_answer_stops_the_check(self):
        city = Tables(self.snapshot)
        city.down = True
        with self.assertRaisesRegex(pull.PullError, "did not answer"):
            self.check(city)

    def test_it_changes_nothing(self):
        before = {path: path.read_bytes() for path in Path(self.snapshot.folder).rglob("*") if path.is_file()}
        city = Tables(self.snapshot)
        city.add("offenses", "78216", MONTH, 100)
        self.check(city)
        self.assertEqual({path: path.read_bytes() for path in Path(self.snapshot.folder).rglob("*") if path.is_file()}, before)
        job.Snapshot.load(self.snapshot.folder)                     # and the snapshot is still as it was pulled

    def test_the_month_is_the_newest_edition_unless_another_is_named(self):
        city = Tables(self.snapshot)
        self.assertEqual(recheck.check(self.snapshot, None, city.ask).month, MONTH)
        september = recheck.check(self.snapshot, "2026-09", city.ask)
        self.assertEqual(september.month, "2026-09")
        self.assertTrue(all(QUESTION.match(q)["end"] == "2026-10-01" for q in city.asked[-5:] if "min(" not in q))


class TheCommand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.snapshot = with_a_flagged_kind(cls.folder.name)

    def run_it(self, city, *more):
        said, failed = io.StringIO(), io.StringIO()
        with mock.patch.object(pull, "Service", return_value=mock.Mock(ask=city.ask)), mock.patch.object(pull, "today", return_value="2026-11-26"), \
                contextlib.redirect_stdout(said), contextlib.redirect_stderr(failed):
            code = recheck.main([str(self.snapshot.folder), *more])
        return code, said.getvalue(), failed.getvalue()

    def test_it_ends_well_when_every_reading_holds(self):
        code, said, failed = self.run_it(Tables(self.snapshot))
        self.assertEqual((code, failed), (0, ""))
        self.assertIn("Working out 137 readings of the 2026-10 edition again from the city's service.", said)
        self.assertIn("All 9 hold.", said)

    def test_it_ends_with_one_when_a_reading_does_not_hold(self):
        city = Tables(self.snapshot)
        city.add("offenses", "78216", MONTH, 100)
        code, said, _ = self.run_it(city)
        self.assertEqual(code, 1)
        self.assertIn("1 reading is not what the edition says:", said)

    def test_it_ends_with_two_and_says_why_when_it_cannot_be_run(self):
        city = Tables(self.snapshot)
        city.down = True
        code, said, failed = self.run_it(city)
        self.assertEqual((code, "did not answer" in failed), (2, True))
        code, _, failed = self.run_it(Tables(self.snapshot), "--month", "2019-01")
        self.assertEqual((code, "not 2019-01" in failed), (2, True))


if __name__ == "__main__":
    unittest.main()
