"""What changed between two pulls of the city's files.

    python -m sazips.compare snapshots/2026-11-29 snapshots/2026-12-08
    python -m sazips.compare snapshots/2026-11-29 snapshots/2026-12-08 --out revisions/2026-12-08

The city can change any month at any time, so each pull is set beside the one before it, for old months as well as
new (docs/spec.md, "How it runs", step 4). This says two things:

- **Which counts are not what they were**, table by table, in the months the earlier pull held whole. Those are the
  months the site has already published or leaned on. A month the earlier pull did not hold whole is new, and is
  only named.
- **Which verdicts are not what they were**, in every edition the earlier pull could build. A verdict is what the
  rule says of one measure in one month: the city's reported crime, each zip's reported crime and calls, and within
  a zip each kind of call and each type of offense. Each is checked where the site shows it. The city's reported
  crime and every zip's are on the front page, so they are checked for the city and for every zip. Its calls and its kinds of call are on its brief, so they are checked in
  the editions where it had one: it has a map, and the earlier pull holds calls for it in the 12 months that end
  with the edition, as the job asks before it builds a brief. Its types of offense are judged on its receipt, which
  a zip has in an edition that flags it, brief or no brief: they are checked wherever the earlier pull flagged it.

A verdict is worked out again only where a count behind it changed: a count for one month reaches the edition of
that month and the 13 after it, because an edition reads its own month, the month before and the 12 before that.

With `--out`, the full list goes to `changes.csv` and the summary to `revision.json`: what the corrections log is
written from. Nothing here words a page, and nothing here publishes.

Only the tables whose checksum differs are read. The standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from . import counts, coverage, months, rules
from .snapshot import Snapshot, SnapshotError

REACH = rules.BASELINE + 1      # a month's count is read by its own edition and the 13 after it

# What each table counts, in the order the report gives them. A month's call tables are named without their month.
TABLES = {
    "offenses.csv": "offenses by zip and month",
    "offense-types.csv": "offenses by zip, month and type",
    "reports.csv": "police reports by zip and month",
    "offense-groups.csv": "the city's class for each type of offense",
    "calls.csv": "calls by zip and month",
    "call-kinds.csv": "calls by zip, month and kind",
    "areas.csv": "records by zip, month and patrol area",
    "waits.csv": "calls by the seconds they waited",
    "outcomes.csv": "calls by how they ended",
    "starts.csv": "calls by whether an officer started them",
}
VALUES = {"starts.csv": 2}      # the columns at the end of a row that are its counts: one, but for calls by who started them
RECORDS = {"offenses.csv": "offenses", "calls.csv": "calls"}     # the tables whose counts add up to a file's records

# The measures the rule judges, and what a line of the report calls each.
CRIME, CALLS, TYPE, KIND = "reported crime", "calls", "type of offense", "kind of call"


class CompareError(Exception):
    """The two snapshots cannot be set beside each other."""


@dataclass(frozen=True)
class Cell:
    """One count that is not what it was. `before` is None for a row the earlier pull did not have, `after` for one that is gone."""
    table: str          # the table as the report names it: "offenses.csv", "waits.csv"
    key: tuple          # the row's columns before its counts
    month: str          # "" for a table with no month
    before: tuple | None
    after: tuple | None

    @property
    def more(self) -> int:
        """How many more records the row counts now: its last count, after less before. Nothing for a row that holds a word."""
        count = lambda values: int(values[-1]) if values and values[-1].lstrip("-").isdigit() else 0
        return count(self.after) - count(self.before)


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple
    rows: int           # rows the earlier pull had, in the months it held whole
    changed: tuple      # the cells that changed in those months
    new: int            # cells that changed in a month the earlier pull did not hold whole: new, not a revision

    @property
    def months(self) -> list:
        return sorted({cell.month for cell in self.changed if cell.month})

    @property
    def more(self) -> int:
        return sum(cell.more for cell in self.changed)


@dataclass(frozen=True)
class Moved:
    """One verdict that is not what it was."""
    measure: str        # CRIME, CALLS, TYPE or KIND
    zip_code: str       # "" for the city
    name: str           # the type of offense or kind of call, "" for a zip's or the city's own count
    month: str          # the edition
    before: rules.Verdict
    after: rules.Verdict

    @property
    def flag(self) -> bool:
        """Whether a flag came or went: the change the front page and a receipt would show."""
        return self.before.flagged != self.after.flagged or (self.before.flagged and self.before.status != self.after.status)


@dataclass(frozen=True)
class Comparison:
    older: Snapshot
    newer: Snapshot
    tables: tuple       # a Table for each kind of table, changed or not
    moved: tuple        # every Moved, flags first
    editions: tuple     # the editions whose verdicts were checked: those the earlier pull could build

    @property
    def new_months(self) -> list:
        return [month for month in self.newer.months if month > self.older.newest]

    @property
    def changed(self) -> list:
        return [cell for table in self.tables for cell in table.changed]


def kind_of(path: str) -> str:
    """A table's name as the report gives it: a month's call table without its month."""
    return path.rsplit("/", 1)[-1]


def load(path: Path, values: int = 1) -> tuple:
    """A table as (its columns, {a row's columns before its counts: its counts})."""
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        columns = tuple(next(reader))
        return columns, {tuple(row[:-values]): tuple(row[-values:]) for row in reader}


def cells(older: Snapshot, newer: Snapshot, path: str) -> tuple:
    """One table in both pulls: (its columns, rows the earlier pull had, every Cell that differs)."""
    name = kind_of(path)
    values = VALUES.get(name, 1)
    columns, before = load(older.folder / path, values) if path in older.tables else ((), {})
    after_columns, after = load(newer.folder / path, values) if path in newer.tables else ((), {})
    columns = columns or after_columns
    if after_columns and after_columns != columns:
        raise CompareError(f"{path} has the columns {', '.join(columns)} in the pull of {older.pulled} and {', '.join(after_columns)} in the pull of "
                           f"{newer.pulled}: the two were not written by the same pull")
    at = columns.index("month") if "month" in columns else None
    found = [Cell(name, key, key[at] if at is not None else "", before.get(key), after.get(key))
             for key in sorted(before.keys() | after.keys()) if before.get(key) != after.get(key)]
    return columns, before, found


def lines(path: Path) -> int:
    with open(path, "rb") as handle:
        return sum(1 for _ in handle)


def tables(older: Snapshot, newer: Snapshot) -> list:
    """Every kind of table, with the counts that differ in the months the earlier pull held whole."""
    whole = older.newest
    found = {name: {"columns": (), "rows": 0, "changed": [], "new": 0} for name in TABLES}
    for path in sorted(older.tables.keys() | newer.tables.keys()):
        name = kind_of(path)
        if name not in found:
            raise CompareError(f"{path} is not a table a pull writes")
        entry = found[name]
        of_month = path.split("/")[1] if path.startswith("calls/") else None       # a month's call table: calls/<month>/<name>
        same = path in older.tables and path in newer.tables and older.tables[path]["sha256"] == newer.tables[path]["sha256"]
        if same and of_month:       # most of a snapshot's weight is here: a month's table that did not change is counted, not read
            entry["rows"] += lines(older.folder / path) - 1 if of_month <= whole else 0
            continue
        columns, before, differ = cells(older, newer, path)
        entry["columns"] = columns
        at = columns.index("month") if "month" in columns else None
        entry["rows"] += sum(1 for key in before if at is None or key[at] <= whole)
        for cell in differ:
            if cell.month and cell.month > whole:
                entry["new"] += 1
            else:
                entry["changed"].append(cell)
    # The city's class for a type has no month of its own, so it goes by the months the type has records in. A class
    # that came, went or changed is a revision only if the type has a record in a month the earlier pull held whole,
    # in either pull. A type seen only in a newer month is new with that month, or was still filling in.
    groups = found["offense-groups.csv"]
    if groups["changed"]:
        already = {key[2] for pull_ in (older, newer) for key in load(pull_.folder / "offense-types.csv")[1] if key[1] <= whole}
        fresh = [cell for cell in groups["changed"] if cell.key[0] not in already]
        groups["changed"] = [cell for cell in groups["changed"] if cell not in fresh]
        groups["new"] += len(fresh)
    return [Table(name, tuple(entry["columns"]), entry["rows"], tuple(entry["changed"]), entry["new"]) for name, entry in found.items()]


def series_of(snapshot: Snapshot) -> dict:
    """Every series the rule judges, from one pull: {(measure, zip, name): {month: count}}, and each file's first month."""
    offenses, calls = counts.load(snapshot.folder / "offenses.csv"), counts.load(snapshot.folder / "calls.csv")
    found = {(CRIME, "", ""): offenses.city, (CALLS, "", ""): calls.city}
    found.update({(CRIME, zip_code, ""): series for zip_code, series in offenses.by_zip.items()})
    found.update({(CALLS, zip_code, ""): series for zip_code, series in calls.by_zip.items()})
    found.update({(TYPE, zip_code, name): series for (zip_code, name), series in counts.load_types(snapshot.folder / "offense-types.csv").items()})
    found.update({(KIND, zip_code, name): series for (zip_code, name), series in counts.load_types(snapshot.folder / "call-kinds.csv").items()})
    return found, {CRIME: offenses.first, TYPE: offenses.first, CALLS: calls.first, KIND: calls.first}


# Which measures a changed count in each table can move. A zip's count also moves the city's.
MEASURES = {"offenses.csv": CRIME, "calls.csv": CALLS, "offense-types.csv": TYPE, "call-kinds.csv": KIND}


def moved(older: Snapshot, newer: Snapshot, changed: list, briefed) -> list:
    """Every verdict, in an edition the earlier pull could build, that the later pull judges differently."""
    editions = older.editions
    if not editions or not any(cell.table in MEASURES for cell in changed):
        return []
    return judged_again(editions, changed, series_of(older), series_of(newer), briefed, f"the pull of {newer.pulled}")


def judged_again(editions, changed: list, earlier: tuple, later: tuple, briefed, later_named: str) -> list:
    """Every verdict, in the editions given, that the later counts judge differently: each a Moved, flags first.

    `earlier` and `later` are each what `series_of` gives: every series the rule judges, and each file's first month.
    `changed` is every Cell that differs between the two, and `later_named` says where the later counts are from.
    The daily watch's counts are judged through here too (sazips/since.py), so what is on a page is decided in one place.
    """
    # The series to judge again, each with the editions a changed count reaches. A record the city gives no zip, or
    # a word in place of one ("Not Listed"), counts toward the city's totals and toward no zip: no page judges the
    # kinds or types of those records on their own.
    reached = {}
    for cell in changed:
        measure = MEASURES.get(cell.table)
        if measure is None:
            continue
        zip_code, name = cell.key[0], cell.key[2] if measure in (TYPE, KIND) else ""
        keys = [(measure, zip_code, name)] if counts.ZIP.match(zip_code) else []
        if measure == CRIME:
            keys.append((CRIME, "", ""))        # the city's reported crime: every offense on file, with a zip or without
        last = months.shift(cell.month, REACH)
        for key in keys:
            reached.setdefault(key, set()).update(month for month in editions if cell.month <= month <= last)
    (before, first_before), (after, first_after) = earlier, later
    receipts, briefs = {}, {}

    def had_receipt(zip_code: str, month: str) -> bool:
        """Whether the earlier pull flagged the zip's reported crime in that edition: only then is there a receipt, which judges its types."""
        if (zip_code, month) not in receipts:
            receipts[zip_code, month] = rules.judge(before.get((CRIME, zip_code, ""), {}), month, first_before[CRIME]).flagged
        return receipts[zip_code, month]

    def had_brief(zip_code: str, month: str) -> bool:
        """Whether the edition had a brief for the zip, as the job decides it: a map, and calls in the 12 months that end with the edition."""
        if zip_code not in briefed:
            return False
        if (zip_code, month) not in briefs:
            held = before.get((CALLS, zip_code, ""), {})
            briefs[zip_code, month] = any(held.get(each) for each in months.span(months.shift(month, -(rules.BASELINE - 1)), month))
        return briefs[zip_code, month]

    def on_a_page(measure: str, zip_code: str, month: str) -> bool:
        if measure == CRIME:
            return True                                 # the front page judges the city's reported crime and every zip's
        if measure == TYPE:
            return had_receipt(zip_code, month)         # a receipt judges the types, and a flagged zip has one with or without a brief
        return had_brief(zip_code, month)               # calls and kinds of call are on a brief

    found = []
    for (measure, zip_code, name), which in sorted(reached.items()):
        was, now = before.get((measure, zip_code, name), {}), after.get((measure, zip_code, name), {})
        for month in sorted(which):
            if not on_a_page(measure, zip_code, month):
                continue
            try:
                then, again = rules.judge(was, month, first_before[measure]), rules.judge(now, month, first_after[measure])
            except rules.NotEnoughHistory as error:     # the later pull's file starts later than the earlier one's did
                raise CompareError(f"the edition for {month} cannot be judged again from {later_named}: {error}") from None
            if then.status != again.status:
                found.append(Moved(measure, zip_code, name, month, then, again))
    order = (CRIME, CALLS, TYPE, KIND)
    return sorted(found, key=lambda m: (not m.flag, order.index(m.measure), m.zip_code != "", m.month, m.zip_code, m.name))


def compare(older: Snapshot, newer: Snapshot, briefed=None) -> Comparison:
    """Set two pulls beside each other. `briefed` names the zips that can have a brief: by default, those with a map.
    Such a zip has one in each edition where the earlier pull holds calls for it in the 12 months that end with it."""
    if older.pulled >= newer.pulled:
        raise CompareError(f"the first snapshot was pulled on {older.pulled} and the second on {newer.pulled}: give the earlier pull first")
    found = tables(older, newer)
    changed = [cell for table in found for cell in table.changed]
    briefed = set(coverage.load()) if briefed is None else set(briefed)
    return Comparison(older, newer, tuple(found), tuple(moved(older, newer, changed, briefed)), tuple(older.editions))


# ------------------------------------------------------------------ the report

def number(n: int) -> str:
    return f"{n:,}"


def span(found: list) -> str:
    """The months some counts changed in: "2026-10", or "3 months, 2026-08 to 2026-10"."""
    return found[0] if len(found) == 1 else f"{len(found)} months, {found[0]} to {found[-1]}"


def more(n: int, what: str = "records") -> str:
    return f"{number(abs(n))} {'more' if n > 0 else 'fewer'} {what}" if n else f"the same {what} in all"


def said(m: Moved) -> str:
    """One verdict that moved, with the number before and after."""
    where = f"zip {m.zip_code}" if m.zip_code else "the city"
    what = f'{m.measure} "{m.name}"' if m.name else m.measure
    usual = lambda v: f"{number(v.this.usual_low)} to {number(v.this.usual_high)}"
    count = f"{number(m.before.this.count)}, now {number(m.after.this.count)}" if m.before.this.count != m.after.this.count \
        else f"{number(m.after.this.count)} both times"
    ranges = f"{usual(m.before)}, now {usual(m.after)}" if usual(m.before) != usual(m.after) else f"{usual(m.after)} both times"
    return f"{m.month}, {where}, {what}: {m.before.words}, now {m.after.words}. Count {count}. Usual range {ranges}."


def report(c: Comparison) -> str:
    lines = [f"The city's files as pulled on {c.older.pulled}, and as pulled on {c.newer.pulled}", ""]
    for file in ("offenses", "calls"):
        was, now = c.older.files[file], c.newer.files[file]
        lines.append(f"{file}: {number(was['rows'])} records, {was['first']} to {was['last']}; now {number(now['rows'])}, {now['first']} to {now['last']}")
    lines.append("")
    if c.new_months:
        lines.append(f"New since the first pull: {', '.join(c.new_months)}. A new month is not a change to a published one.")
    else:
        lines.append("No new month since the first pull.")
    lines.append("")

    whole = f"{c.older.months[0]} to {c.older.newest}"
    touched = [table for table in c.tables if table.changed]
    if not touched:
        lines.append(f"Months the first pull held whole ({whole}): no count is different.")
    else:
        total = sum(len(table.changed) for table in touched)
        lines.append(f"Months the first pull held whole ({whole}): {number(total)} {'count is' if total == 1 else 'counts are'} not what "
                     f"{'it was' if total == 1 else 'they were'}, in {len(touched)} of the {len(c.tables)} kinds of table.")
        for table in touched:
            when = f", in {span(table.months)}" if table.months else ""
            net = f"; {more(table.more, RECORDS[table.name])}" if table.name in RECORDS else ""
            lines.append(f"  {TABLES[table.name]} ({table.name}): {number(len(table.changed))} of {number(table.rows)} counts{when}{net}")
    lines.append("")

    if not c.editions:
        lines.append("The first pull could build no edition, so there is no verdict to check.")
    elif not c.moved:
        lines.append(f"Verdicts in the {len(c.editions)} editions the first pull could build ({c.editions[0]} to {c.editions[-1]}): none is different.")
    else:
        flags = [m for m in c.moved if m.flag]
        lines.append(f"Verdicts in the {len(c.editions)} editions the first pull could build ({c.editions[0]} to {c.editions[-1]}): "
                     f"{number(len(c.moved))} {'is' if len(c.moved) == 1 else 'are'} not what {'it was' if len(c.moved) == 1 else 'they were'}, "
                     f"and in {number(len(flags))} a flag came or went.")
        lines += [f"  {said(m)}" for m in c.moved]
    return "\n".join(lines) + "\n"


def summary(c: Comparison) -> dict:
    """The comparison as data: what a revision note is written from."""
    verdict = lambda v: {"status": v.status, "count": v.this.count, "usual_low": v.this.usual_low, "usual_high": v.this.usual_high}
    return {
        "older": {"pulled": c.older.pulled, "files": c.older.files},
        "newer": {"pulled": c.newer.pulled, "files": c.newer.files},
        "new_months": c.new_months,
        "whole_months": [c.older.months[0], c.older.newest],
        "tables": {table.name: {"counts": table.rows, "changed": len(table.changed), "months": table.months, "more": table.more,
                                "in_new_months": table.new} for table in c.tables},
        "editions": list(c.editions),
        "verdicts": [{"month": m.month, "measure": m.measure, "zip": m.zip_code, "name": m.name, "flag": m.flag,
                      "before": verdict(m.before), "after": verdict(m.after)} for m in c.moved],
    }


def write(c: Comparison, out) -> list:
    """Write the full list of changed counts and the summary under `out`. Returns the files written."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "changes.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["table", "month", "row", "before", "after"])
        for cell in c.changed:
            writer.writerow([cell.table, cell.month, " | ".join(cell.key), " | ".join(cell.before or ()), " | ".join(cell.after or ())])
    (out / "revision.json").write_text(json.dumps(summary(c), indent=2) + "\n", encoding="utf-8")
    return [out / "changes.csv", out / "revision.json"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sazips.compare", description="Say what changed between two pulls of the city's files.")
    parser.add_argument("older", help="the earlier snapshot: a dated folder with a manifest")
    parser.add_argument("newer", help="the later snapshot")
    parser.add_argument("--out", help="write the full list of changed counts (changes.csv) and the summary (revision.json) here")
    args = parser.parse_args(argv)
    try:
        found = compare(Snapshot.load(args.older), Snapshot.load(args.newer))
    except (SnapshotError, CompareError) as error:
        print(error, file=sys.stderr)
        return 2
    print(report(found), end="")
    if args.out:
        for path in write(found, args.out):
            print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
