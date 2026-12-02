"""Each flag of an edition, worked out again straight from the city's service.

    python -m sazips.recheck snapshots/2026-12-03                    the newest edition of that pull
    python -m sazips.recheck snapshots/2026-12-03 --month 2026-10    another

An edition is built from a snapshot: one pull of counts for every zip at once, saved, stored, fetched, cut at the
month and read back. A fault anywhere on that way would put a wrong flag in a pull request with nothing to notice
it. So before a month is proposed this asks the city again, another way, for the counts behind what the edition
says, runs the same rule on the answers (sazips/rules.py) and sets the two readings beside each other. It is the
code check of docs/spec.md, "Checks and review": each flag is recomputed directly from the city's query service,
apart from the snapshot it was first computed from.

What is worked out again, as the owner chose on December 1, 2026:

- **On the front page, every reading:** the city's reported crime and every zip's, flagged or not. The page counts
  the zips that had a normal month, so a flag that should have been made is caught as well as one that should not.
- **On a receipt, every reading:** each type of offense in a zip the edition flags.
- **On a brief, each flag:** a zip's calls, and each kind of call, where the rule says unusually high or low.

Each question is about one zip, or about the whole city: its records month by month over the 14 months the rule
reads. The pull asks about every zip at once, over every month the file holds. The answers are judged with the
file's first month as the city gives it now, not as the snapshot recorded it.

A reading comes out one of three ways: every count is what the pull holds; a count differs and the reading is the
same; or the reading itself differs. The city can change any month at any time, so a count that differs may be the
city's doing since the pull. A reading that differs is to be looked at before the month is merged, whoever's doing
it is.

It changes nothing: not a number, a sentence or a flag. It publishes nothing. The standard library only.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass

from . import compare, counts, coverage, months, pull, rules
from .compare import CALLS, CRIME, KIND, TYPE
from .snapshot import Snapshot, SnapshotError

FILE = {CRIME: "offenses", TYPE: "offenses", CALLS: "calls", KIND: "calls"}     # the city's file each measure is counted from
ORDER = (CRIME, TYPE, CALLS, KIND)


class RecheckError(Exception):
    """The edition's readings could not be worked out again, and why."""


@dataclass(frozen=True)
class Measure:
    """One thing the rule judges: the city's or a zip's count, or one type of offense or kind of call in a zip."""
    measure: str        # CRIME, CALLS, TYPE or KIND
    zip_code: str       # "" for the city
    name: str = ""      # the type of offense or kind of call

    @property
    def said(self) -> str:
        where = f"zip {self.zip_code}" if self.zip_code else "the city"
        return f'{where}, {self.measure} "{self.name}"' if self.measure in (TYPE, KIND) else f"{where}, {self.measure}"


@dataclass(frozen=True)
class Plan:
    """What to work out again for one edition."""
    month: str
    wanted: dict        # Measure -> its series in the snapshot, {month: count}
    first: dict         # each measure's first month on file, as the snapshot has it
    receipts: tuple     # the zips the edition flags: each has a receipt, which judges every type of offense in the zip


@dataclass(frozen=True)
class Reading:
    """One measure judged twice: from the snapshot, as the edition has it, and from the city's answer."""
    what: Measure
    pulled: rules.Verdict
    now: rules.Verdict
    differ: tuple       # (month, count in the pull, count now) for each month the rule reads where the two are not the same

    @property
    def holds(self) -> bool:
        return self.pulled.status == self.now.status


@dataclass(frozen=True)
class Result:
    month: str
    pulled: str         # the day of the pull the edition is built from
    asked: str          # the day the city was asked again, in San Antonio
    files: dict         # what each of the city's files held when asked
    readings: tuple     # every Reading, in the order of the report
    questions: int      # how many questions the city was asked

    def of(self, measure: str) -> list:
        return [reading for reading in self.readings if reading.what.measure == measure]

    @property
    def flags(self) -> list:
        """The readings the edition flags: unusually high or unusually low."""
        return [reading for reading in self.readings if reading.pulled.flagged]

    @property
    def lost(self) -> list:
        """The readings that are not what the edition says, a flag or not."""
        return [reading for reading in self.readings if not reading.holds]

    @property
    def revised(self) -> list:
        """The readings that are the same with a count that is not what the pull holds."""
        return [reading for reading in self.readings if reading.differ and reading.holds]

    @property
    def holds(self) -> bool:
        return not self.lost


def read_by(month: str) -> list:
    """The months the rule reads to judge `month`: the 12 of the usual range, the month before, and the month."""
    return months.span(months.shift(month, -(rules.BASELINE + 1)), month)


def to_check(snapshot: Snapshot, month: str, briefed=None) -> Plan:
    """Every reading of the edition for `month` that is worked out again, with its series in the snapshot.

    `briefed` names the zips that can have a brief: by default, those with a map. Such a zip has one in an edition
    where the snapshot holds calls for it in the edition's 12 months, as the job asks before it builds a brief."""
    if month not in snapshot.editions:
        raise RecheckError(f"the snapshot of {snapshot.pulled} has editions from {snapshot.first} to {snapshot.newest}, not {month}")
    series, first = compare.series_of(snapshot)
    briefed = set(coverage.load()) if briefed is None else set(briefed)
    by_zip = {}
    for (measure, zip_code, name), held in series.items():
        by_zip.setdefault((measure, zip_code), {})[name] = held
    on_file = lambda held: any(count and each <= month for each, count in held.items())     # the edition's tables stop at its month
    flagged = lambda measure, held: rules.judge(held, month, first[measure]).flagged
    wanted = {Measure(CRIME, ""): series[CRIME, "", ""]}
    receipts = []
    for zip_code in sorted(z for (measure, z) in by_zip if measure == CRIME and z):
        held = by_zip[CRIME, zip_code][""]
        if not on_file(held):
            continue
        wanted[Measure(CRIME, zip_code)] = held                 # the front page judges every zip with an offense on file
        if flagged(CRIME, held):
            receipts.append(zip_code)
            for name, of_type in sorted(by_zip.get((TYPE, zip_code), {}).items()):
                if on_file(of_type):
                    wanted[Measure(TYPE, zip_code, name)] = of_type
    year = months.span(months.shift(month, -(rules.BASELINE - 1)), month)
    for zip_code in sorted(briefed):
        calls = by_zip.get((CALLS, zip_code), {}).get("", {})
        if not any(calls.get(each) for each in year):
            continue                                            # no brief in this edition
        if flagged(CALLS, calls):
            wanted[Measure(CALLS, zip_code)] = calls
        for name, of_kind in sorted(by_zip.get((KIND, zip_code), {}).items()):
            if flagged(KIND, of_kind):
                wanted[Measure(KIND, zip_code, name)] = of_kind
    return Plan(month, wanted, first, tuple(receipts))


def answer(ask, file: str, month: str, zip_code: str = "", by_type: bool = False) -> dict:
    """One question to the city: one zip's records in a file, or with no zip the whole city's, month by month over
    the months the rule reads to judge `month`. Returns {month: records}, or with `by_type` {(month, type): records}."""
    spec = pull.FILES[file]
    if zip_code and not counts.ZIP.match(zip_code):
        raise RecheckError(f"{zip_code!r} is not a zip code, so it is not put in a question to the city")
    start, end = pull.day(f"{read_by(month)[0]}-01"), pull.day(f"{months.shift(month, 1)}-01")
    select = f'LEFT("{spec["date"]}", 7) AS m' + (f', "{pull.TYPE_COLUMN[file]}" AS t' if by_type else "")
    # Worded as the city's firewall is known to pass it: it refuses some wording outright (sazips/pull.py), and a zip
    # named this way went through when the pinned call tables were fetched (scripts/fetch_call_tables.py).
    where = f" AND \"{spec['zip']}\" IN ('{zip_code}')" if zip_code else ""
    found = pull.grouped(ask, file, select, start, end, where)
    return found if by_type else {key[0]: n for key, n in found.items()}


def check(snapshot: Snapshot, month: str | None, ask, briefed=None, say=None, today=pull.today) -> Result:
    """Work the edition's readings out again from the city's service. `ask` is the service: pull.Service().ask."""
    month = month or snapshot.newest
    plan = to_check(snapshot, month, briefed)
    say = say or (lambda line: None)
    files = sorted({FILE[what.measure] for what in plan.wanted})
    asked = {}

    def answered(file: str, zip_code: str, by_type: bool) -> dict:
        if (file, zip_code, by_type) not in asked:
            asked[file, zip_code, by_type] = answer(ask, file, month, zip_code, by_type)
        return asked[file, zip_code, by_type]

    # A type of offense the city now has in a flagged zip, and the pull does not, is on the zip's receipt all the same.
    wanted = dict(plan.wanted)
    for zip_code in plan.receipts:
        for name in sorted({name for _, name in answered("offenses", zip_code, True)}):
            wanted.setdefault(Measure(TYPE, zip_code, name), {})
    say(f"Working out {len(wanted)} readings of the {month} edition again from the city's service.")
    held = {file: pull.facts(ask, file) for file in files}
    last_day = f"{month}-{months.days_in(month):02d}"
    for file in files:
        if held[file]["last"] < last_day:
            raise RecheckError(f"the city's {file} file now runs only to {held[file]['last']}: it no longer holds {month} whole, "
                               "so the edition cannot be worked out again from it")
    window, readings = read_by(month), []
    for what, series in wanted.items():
        file, by_type = FILE[what.measure], what.measure in (TYPE, KIND)
        got = answered(file, what.zip_code, by_type)
        now = {each: n for (each, name), n in got.items() if name == what.name} if by_type else got
        try:
            pulled, again = rules.judge(series, month, plan.first[what.measure]), rules.judge(now, month, held[file]["first"][:7])
        except rules.NotEnoughHistory as error:     # the city's file now starts later than it did
            raise RecheckError(f"the {month} edition cannot be judged again from the city's {file} file: {error}") from None
        differ = tuple((each, int(series.get(each, 0)), int(now.get(each, 0))) for each in window
                       if int(series.get(each, 0)) != int(now.get(each, 0)))
        readings.append(Reading(what, pulled, again, differ))
    readings.sort(key=lambda reading: (ORDER.index(reading.what.measure), reading.what.zip_code, reading.what.name))
    return Result(month, snapshot.pulled, today(), held, tuple(readings), len(asked) + len(files))


# ------------------------------------------------------------------ the report

number = compare.number


def many(n: int, one: str, more: str | None = None) -> str:
    return f"{number(n)} {one if n == 1 else more or one + 's'}"


def said(reading: Reading) -> str:
    """One reading that a count differs in, or that is not what the edition says, with the counts both ways."""
    counted = "; ".join(f"{month}, {number(before)} in the pull and {number(after)} now" for month, before, after in reading.differ)
    if reading.holds:
        return f"{reading.what.said}: {counted}. {reading.pulled.words.capitalize()} both ways."
    return (f"{reading.what.said}: {reading.pulled.words} in the edition, {reading.now.words} by the city's answer. "
            f"{counted.capitalize() if counted else 'No count the rule reads differs: the first month the file holds does'}.")


def report(r: Result) -> str:
    """What the check found, as text: fixed lines filled with its figures."""
    zips = [reading for reading in r.of(CRIME) if reading.what.zip_code]
    types, calls, kinds = r.of(TYPE), r.of(CALLS), r.of(KIND)
    lines = [f"The {r.month} edition, built from the pull of {r.pulled}, and the city's service as asked on {r.asked}", "",
             "Worked out again from the city's answers:",
             f"  the front page: the city's reported crime and that of {many(len(zips), 'zip')}"]
    if types:
        lines.append(f"  receipts: {many(len(types), 'type')} of offense in {many(len({x.what.zip_code for x in types}), 'flagged zip')}")
    if calls or kinds:
        lines.append(f"  briefs, each flag: the calls of {many(len(calls), 'zip')} and {many(len(kinds), 'kind')} of call")
    lines += [f"{many(r.questions, 'question was', 'questions were')} asked, each about one zip or about the city.", ""]

    flags = r.flags
    kept = [reading for reading in flags if reading.holds]
    if not flags:
        lines.append("The edition makes no flag among these readings.")
    elif len(kept) == len(flags):
        lines.append(f"The edition makes {many(len(flags), 'flag')} among these readings. {'It holds' if len(flags) == 1 else f'All {number(len(flags))} hold'}.")
    else:
        lines.append(f"The edition makes {many(len(flags), 'flag')} among these readings. {number(len(kept))} of them hold.")
    if r.lost:
        lines.append(f"{many(len(r.lost), 'reading is', 'readings are')} not what the edition says:")
        lines += [f"  {said(reading)}" for reading in r.lost]
    else:
        lines.append("Every reading is what the edition says.")
    differ = sum(len(reading.differ) for reading in r.readings)
    if not differ:
        lines.append("Every count is what the pull holds.")
    elif r.revised:
        lines.append(f"{many(differ, 'count is', 'counts are')} not what the pull holds. "
                     f"In {many(len(r.revised), 'reading')} the reading is the same with the city's count:")
        lines += [f"  {said(reading)}" for reading in r.revised]
    else:
        lines.append(f"{many(differ, 'count is', 'counts are')} not what the pull holds, all in the readings above.")
    return "\n".join(lines) + "\n"


def summary(r: Result) -> dict:
    """The check as data."""
    return {"month": r.month, "pulled": r.pulled, "asked": r.asked, "files": r.files, "questions": r.questions,
            "readings": len(r.readings), "flags": len(r.flags), "counts_differ": sum(len(reading.differ) for reading in r.readings),
            "holds": r.holds,
            "not_holding": [{"measure": x.what.measure, "zip": x.what.zip_code, "name": x.what.name, "edition": x.pulled.status,
                             "city": x.now.status, "counts": [list(each) for each in x.differ]} for x in r.lost]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sazips.recheck",
                                     description="Work an edition's flags out again straight from the city's service, and say what holds.")
    parser.add_argument("snapshot", help="the snapshot the edition is built from: a dated folder with a manifest")
    parser.add_argument("--month", help="the edition, YYYY-MM (default: the snapshot's newest)")
    args = parser.parse_args(argv)
    try:
        found = check(Snapshot.load(args.snapshot), args.month, pull.Service().ask, say=lambda line: print(line, flush=True))
    except (SnapshotError, RecheckError, pull.PullError) as error:
        print(error, file=sys.stderr)
        return 2
    print(report(found), end="")
    return 0 if found.holds else 1


if __name__ == "__main__":
    sys.exit(main())
