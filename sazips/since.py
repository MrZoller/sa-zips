"""What the city has changed since the pull the site is built from, and which published readings that would move.

    python -m sazips.since <the watch's record>                       say what changed, and what it would move
    python -m sazips.since <the watch's record> --notices <folder>    and leave an issue's title and words there, when a reading would move

The site's pages keep the counts of their pull until a newer pull is merged. In between the city can change any
month, and the daily watch writes down every count that moves (watch/README.md). This sets two sets of counts
beside each other, the ones the site was built from and the ones the watch last read, and judges every edition
the site has again by the one rule (sazips/rules.py). It reads the watch's record and the published record, and
asks nothing of the city or of the bucket.

- **The counts as they are** are the watch's `counts/offenses.csv` and `counts/calls.csv`.
- **The counts the site was built from** are those, with every change undone that the watch saw after the day of
  the published pull (`changes.csv`). A pull is dated by the day in San Antonio, so each change is too. A change
  the watch saw on the day of the pull is taken to be in the pull: the evening job pulls after the watch's check.
  A pull made by hand before the city reloaded a file that day would not hold it. So where the published pull has
  a revision note, which gives the records the pull counted in each file, the counts worked out here must add up
  to them, and when they do not, nothing is said and the check fails.
- **What is judged** is what the watch can see: the city's reported crime and each zip's, which the front page
  judges, and each zip's calls where it has a brief. A type of offense or a kind of call is not judged: the watch
  counts records by zip and month. The comparison of two pulls judges those when the next pull is proposed
  (sazips/compare.py).

The question is a standing one, asked again each day from the whole record, so a day that is missed is made up
the next. Nothing here words a page, publishes or changes a number. Its report is fixed lines filled with its
figures, and each reading that would move is said in the comparison's own line (`compare.said`).

The standard library only: the daily watch's job installs nothing.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from . import compare, counts, coverage, months, pull, rules
from .published import FILES, RECORD, REVISIONS, Published, RecordError

TABLES = {"offenses": "offenses.csv", "calls": "calls.csv"}     # each of the city's files, as the comparison names its table
MEASURES = {"offenses": compare.CRIME, "calls": compare.CALLS}
TITLE, BODY = "readings-title.txt", "readings-body.md"          # what `--notices` leaves when a reading would move
# How the issue's title opens. The daily job searches issues for these words, so no apostrophe and no colon, and
# a test holds the job's copy to this one.
HEADLINE = "Published readings would change after a city revision"


class SinceError(Exception):
    """The watch's record cannot be read, or does not add up to the pull the site is built from."""


@dataclass(frozen=True)
class Change:
    """One count the watch saw change after the published pull, in a month that pull held whole."""
    file: str           # "offenses" or "calls"
    zip_code: str
    month: str
    before: int | None  # None for a count the pull did not have
    after: int | None   # None for one that is gone
    seen: str           # the day the watch last saw it change, in San Antonio

    @property
    def more(self) -> int:
        return (self.after or 0) - (self.before or 0)


@dataclass(frozen=True)
class Since:
    published: Published
    read: str           # the day the watch last recorded anything: its newest check, or its newest change
    whole: tuple        # the first and last month the published pull held whole
    changes: tuple      # every Change, in the order of the files, then zips, then months
    editions: tuple     # the editions the site has
    moved: tuple        # every compare.Moved, flags first
    seen: str           # the newest day a count behind one of those readings was seen to change, "" when none moved

    @property
    def flags(self) -> list:
        return [m for m in self.moved if m.flag]

    def of(self, file: str) -> list:
        return [change for change in self.changes if change.file == file]

    def behind(self, m) -> list:
        return behind(self.changes, m)


def file_of(m) -> str:
    """The city's file a reading is counted from."""
    return {measure: name for name, measure in MEASURES.items()}[m.measure]


def behind(changes, m) -> list:
    """The changed counts behind one reading: its own zip's, or every zip's for the city, in the months its edition reads."""
    return [c for c in changes if c.file == file_of(m) and (not m.zip_code or c.zip_code == m.zip_code)
            and months.shift(m.month, -compare.REACH) <= c.month <= m.month]


def local_day(stamp: str) -> str:
    """The day in San Antonio of one of the watch's times, which are UTC: a pull is dated by that day (`pull.today`)."""
    try:
        at = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if at.tzinfo is None:
            raise ValueError
    except ValueError:
        raise SinceError(f"{stamp!r} is not one of the watch's times") from None
    try:
        from zoneinfo import ZoneInfo
        return at.astimezone(ZoneInfo(pull.PLACE)).date().isoformat()
    except Exception:   # no time zone data on this machine: six hours behind UTC is San Antonio's winter, and an hour off in summer
        return (at - datetime.timedelta(hours=6)).date().isoformat()


def table(path: Path) -> dict:
    """One of the watch's tables of counts: {(zip, month): count}."""
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            return {(row["zip"], row["month"]): int(row["count"]) for row in csv.DictReader(handle)}
    except (OSError, KeyError, TypeError, ValueError):
        raise SinceError(f"{path} cannot be read as the watch's counts by zip and month") from None


def recorded(path: Path) -> list:
    """Every change the watch has written down, oldest first: (when, file, zip, month, before, after), a blank count as None."""
    count = lambda text: int(text) if text != "" else None
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            return [(row["seen_at"], row["file"], row["zip"], row["month"], count(row["before"]), count(row["after"])) for row in csv.DictReader(handle)]
    except FileNotFoundError:
        return []       # the watch writes the file with its first change
    except (OSError, KeyError, TypeError, ValueError):
        raise SinceError(f"{path} cannot be read as the watch's record of changes") from None


def as_pulled(now: dict, changes: list, day: str) -> tuple:
    """The watch's counts as they stood at the published pull: ({file: {(zip, month): count}}, {(file, zip, month): the day it last changed since}).

    Every change the watch saw after the day of the pull is undone, newest first. Each must undo cleanly: the count it
    left is the count that is there. A record that does not is not one to judge a reading from.
    """
    then, last_seen = {name: dict(held) for name, held in now.items()}, {}
    for seen_at, file, zip_code, month, before, after in reversed(changes):
        seen = local_day(seen_at)
        if seen <= day:
            continue        # in the pull
        if file not in then:
            raise SinceError(f"the watch's record of changes names a file it keeps no counts for: {file!r}")
        if then[file].get((zip_code, month)) != after:
            raise SinceError(f"the watch's record does not add up: on {seen} it saw the {file} file's count for {zip_code} in {month} become "
                             f"{'nothing' if after is None else after}, and the count on record after that is {then[file].get((zip_code, month), 'nothing')}")
        if before is None:
            then[file].pop((zip_code, month), None)
        else:
            then[file][zip_code, month] = before
        last_seen.setdefault((file, zip_code, month), seen)
    return then, last_seen


def held(cells: dict) -> counts.Counts:
    found = counts.Counts()
    for (zip_code, month), count in cells.items():
        found.add(zip_code, month, count)
    return found


def series(offenses: counts.Counts, calls: counts.Counts) -> tuple:
    """What `compare.series_of` gives, for the two measures the watch can see."""
    found = {(compare.CRIME, "", ""): offenses.city, (compare.CALLS, "", ""): calls.city}
    found.update({(compare.CRIME, zip_code, ""): each for zip_code, each in offenses.by_zip.items()})
    found.update({(compare.CALLS, zip_code, ""): each for zip_code, each in calls.by_zip.items()})
    return found, {compare.CRIME: offenses.first, compare.CALLS: calls.first}


def checked_against_note(then: dict, published: Published, revisions: Path) -> None:
    """Where the published pull has a revision note, the counts worked out for it must add up to the records the note says it counted."""
    note = Path(revisions) / f"{published.snapshot}.json"
    if not note.exists():
        return      # the site's first pull has none
    try:
        files = json.loads(note.read_text(encoding="utf-8"))["newer"]["files"]
        rows = {name: int(files[name]["rows"]) for name in FILES}
    except (OSError, KeyError, TypeError, ValueError):
        raise SinceError(f"{note} cannot be read as the revision note of the pull of {published.snapshot}") from None
    for name in FILES:
        worked_out = sum(then[name].values())
        if worked_out != rows[name]:
            raise SinceError(f"the watch's record does not give the counts the site was built from: the pull of {published.snapshot} counted "
                             f"{rows[name]:,} records in the {name} file, and the watch's counts with every later change undone add up to {worked_out:,}. "
                             "A change the watch saw on the day of the pull may not have been in it. Nothing is said about the site's readings.")


def since(record, published: Published, revisions=REVISIONS, briefed=None) -> Since:
    """Set the counts the site was built from beside the counts as the watch last read them. `record` is the watch's record: a checkout of the watch-data branch."""
    record = Path(record)
    now = {name: table(record / "counts" / f"{name}.csv") for name in FILES}
    changes = recorded(record / "changes.csv")
    then, last_seen = as_pulled(now, changes, published.snapshot)
    checked_against_note(then, published, revisions)
    before, after = {name: held(then[name]) for name in FILES}, {name: held(now[name]) for name in FILES}
    for name in FILES:
        if not before[name].city:
            raise SinceError(f"the watch's record holds no count of the {name} file as of the pull of {published.snapshot}")
    first = months.shift(max(before[name].first for name in FILES), rules.BASELINE + 1)
    if first > published.edition:
        raise SinceError(f"the site's newest edition is {published.edition}, and the watch's counts can judge no edition before {first}")
    editions = months.span(first, published.edition)
    whole = (min(before[name].first for name in FILES), published.edition)
    # A record with no usable date is in no month: the watch keeps its count under a blank month. It stays in the
    # counts, which must add up to the pull's records, and it is behind no edition's reading.
    found = tuple(Change(name, zip_code, month, then[name].get((zip_code, month)), now[name].get((zip_code, month)), last_seen[name, zip_code, month])
                  for name in FILES for zip_code, month in sorted(then[name].keys() | now[name].keys())
                  if counts.MONTH.match(month) and month <= published.edition and then[name].get((zip_code, month)) != now[name].get((zip_code, month)))
    cells = [compare.Cell(TABLES[c.file], (c.zip_code, c.month), c.month, None if c.before is None else (str(c.before),), None if c.after is None else (str(c.after),))
             for c in found]
    briefed = set(coverage.load()) if briefed is None else set(briefed)
    try:
        moved = compare.judged_again(editions, cells, series(before["offenses"], before["calls"]), series(after["offenses"], after["calls"]),
                                     briefed, "the watch's counts") if cells else []
    except compare.CompareError as error:
        raise SinceError(str(error)) from None
    read = max([row["checked_at"] for row in checks(record / "checks.csv")] + [change[0] for change in changes], default="")
    seen = max((c.seen for m in moved for c in behind(found, m)), default="")
    return Since(published, local_day(read) if read else "", whole, found, tuple(editions), tuple(moved), seen)


def checks(path: Path) -> list:
    """The watch's record of its checks, for the day it last read the city's files. A record without one says no day."""
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            return [row for row in csv.DictReader(handle) if row.get("checked_at") and row.get("result") != "failed"]
    except OSError:
        return []


# ------------------------------------------------------------------ the report

def counted(n: int, one: str, many: str) -> str:
    return f"{compare.number(n)} {one if n == 1 else many}"


def more(n: int, file: str) -> str:
    """How many more or fewer records a file's changed counts hold: "131 fewer offenses", "1 more call"."""
    return compare.more(n, file[:-1] if abs(n) == 1 else file)


def finding(s: Since) -> str:
    """The answer in one line."""
    if not s.moved:
        return "No published reading would change."
    return (f"{counted(len(s.moved), 'published reading', 'published readings')} would change, and in {compare.number(len(s.flags))} "
            f"a flag would come or go.") if s.flags else f"{counted(len(s.moved), 'published reading', 'published readings')} would change, and no flag would."


def file_line(s: Since, file: str) -> str:
    """What the watch has seen change in one file since the pull, in the months the pull held whole."""
    found = s.of(file)
    if not found:
        return f"{file}: no count is different."
    return (f"{file}: {counted(len(found), 'count is', 'counts are')} not what {'it was' if len(found) == 1 else 'they were'}, in "
            f"{compare.span(sorted({c.month for c in found}))}; {more(sum(c.more for c in found), file)}. Last seen to change on {max(c.seen for c in found)}.")


def behind_line(s: Since, m) -> str:
    """The changed counts behind one reading: each of a zip's, or how many for the city, whose count is every zip's."""
    found = s.behind(m)
    count = lambda n: "none" if n is None else compare.number(n)
    if m.zip_code:
        return "The counts behind it that changed: " + "; ".join(f"{c.month}, {count(c.before)} now {count(c.after)}" for c in found) + "."
    return (f"The counts behind it that changed: {compare.number(len(found))}, in {compare.span(sorted({c.month for c in found}))}; "
            f"{more(sum(c.more for c in found), file_of(m))}.")


def moved_lines(s: Since, found: list, mark: str, under: str) -> list:
    """Each reading that would move, in the comparison's own line, with the changed counts behind it under it."""
    return [line for m in found for line in (f"{mark}{compare.said(m)}", f"{under}{behind_line(s, m)}")]


def judged_line(s: Since) -> str:
    return (f"Readings in the {counted(len(s.editions), 'edition', 'editions')} the site has ({s.editions[0]} to {s.editions[-1]}), "
            f"judged again from the watch's counts:")


def report(s: Since) -> str:
    lines = [finding(s), "",
             f"The site is built from the city's files as pulled on {s.published.snapshot}. Its newest edition is {s.published.edition}.",
             f"The daily watch last read the city's files on {s.read}." if s.read else "The daily watch has no check on record.", "",
             f"Since that pull, in the months it held whole ({s.whole[0]} to {s.whole[1]}):"]
    lines += [f"  {file_line(s, file)}" for file in FILES]
    lines.append("")
    if not s.moved:
        lines.append(f"{judged_line(s)} none is different.")
    else:
        lines.append(f"{judged_line(s)} {compare.number(len(s.moved))} {'is' if len(s.moved) == 1 else 'are'} not what the site shows.")
        lines += moved_lines(s, list(s.moved), "  ", "    ")
    return "\n".join(lines) + "\n"


def notice(s: Since):
    """The title and the words of an issue for the owner, or None when no published reading would move.

    The title is the same for the same finding, so the job opens one issue for it and no second: how many readings,
    how many of them flags, and the newest day a count behind them was seen to change.
    """
    if not s.moved:
        return None
    flags, rest = s.flags, [m for m in s.moved if not m.flag]
    title = (f"{HEADLINE} ({counted(len(s.moved), 'reading', 'readings')}, "
             f"{counted(len(flags), 'flag', 'flags') if flags else 'no flag'}, seen {s.seen})")
    lines = [f"The city has changed counts in months the site has published. Judged again from the counts the daily watch last read, "
             f"{counted(len(s.moved), 'reading is', 'readings are')} not what the site shows, and "
             f"{'in ' + compare.number(len(flags)) + ' a flag would come or go' if flags else 'no flag would come or go'}.", "",
             f"- The site is built from the city's files as pulled on {s.published.snapshot}. Its newest edition is {s.published.edition}.",
             f"- The daily watch last read the city's files on {s.read}.",
             f"- Since that pull, in the months it held whole ({s.whole[0]} to {s.whole[1]}):"]
    lines += [f"  - {file_line(s, file)}" for file in FILES]
    for heading, found in (("A flag would come or go", flags), ("No flag changes", rest)):
        if found:
            lines += ["", f"**{heading}**", ""] + moved_lines(s, found, "- ", "  - ")
    lines += ["",
              f"What was judged: the city's reported crime and each zip's, and each zip's calls where it has a brief, in the "
              f"{counted(len(s.editions), 'edition', 'editions')} the site has ({s.editions[0]} to {s.editions[-1]}). The watch counts records by zip "
              "and month, so no type of offense and no kind of call was judged: the comparison of two pulls does that when the next pull is proposed.",
              "",
              "Nothing was published or changed. The site's pages keep the counts of their pull until a pull request for a newer pull is merged, "
              "and the corrections log lists the change then. Close this issue when you have read it."]
    return title, "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sazips.since",
                                     description="Say what the city has changed since the pull the site is built from, and which published readings that would move.")
    parser.add_argument("watch", help="the watch's record: a checkout of the watch-data branch")
    parser.add_argument("--record", default=str(RECORD), help=f"the record of what is published (default: {RECORD.as_posix()})")
    parser.add_argument("--revisions", default=str(REVISIONS), help=f"the folder of revision notes (default: {REVISIONS.as_posix()})")
    parser.add_argument("--notices", help="leave an issue's title and words in this folder when a published reading would move")
    args = parser.parse_args(argv)
    try:
        found = since(args.watch, Published.read(args.record), args.revisions)
    except (RecordError, SinceError) as error:
        print(error, file=sys.stderr)
        return 2
    print(report(found), end="")
    if args.notices:
        folder = Path(args.notices)
        folder.mkdir(parents=True, exist_ok=True)
        for name in (TITLE, BODY):
            (folder / name).unlink(missing_ok=True)     # a finding from an earlier run is not this one's
        said = notice(found)
        if said:
            (folder / TITLE).write_text(said[0] + "\n", encoding="utf-8")
            (folder / BODY).write_text(said[1], encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
