#!/usr/bin/env python3
"""Daily watch on the city's police files.

Once a day this asks the city's query service how many records each file
holds for every zip and month, compares the answer with the last one it
recorded, and writes down what changed. It publishes nothing and judges
nothing. Its record answers three questions the site depends on:

  * When does a new month appear in the city's files?
  * Do counts for months already posted change afterwards, and by how much?
  * For how long after a month is posted do its counts keep moving?

The city's "last modified" stamp is recorded but never trusted. On
November 25, 2026 the stamp on the offenses file had moved since the day
before while every count in the file was the same.

It also asks one thing that is not a count: whether the city's own table of
the offenses file is still where the site's links to it point. Nothing is
recorded for that. The owner is told when the table is gone.

Usage, from the repository root:

    python watch/watch.py <record folder>            # check and record
    python watch/watch.py <record folder> --dry-run  # check, write nothing

The record folder is a checkout of the `watch-data` branch. See
watch/README.md. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

API = "https://data.sanantonio.gov/api/3/action/"
USER_AGENT = "sa-zips-watch/1 (+https://github.com/MrZoller/sa-zips)"

# The city's service returns at most this many rows for one query. A reply
# this long may have been cut short, so it is refused rather than recorded.
ROW_LIMIT = 32000

# A file that loses more than this share of its rows between two checks is
# more likely half-loaded than revised. The check stops and asks a person.
MAX_SHRINK = 0.10

# The two files the first version of the site uses. `stamp` names a column
# whose value looks like the date the city built the file; only the
# offenses file has one.
FILES = {
    "offenses": {
        "title": "SAPD Offenses",
        "resource": "f36bb931-8fb4-481c-83d9-a3589108bb20",
        "zip": "Zip_Code",
        "date": "Report_Date",
        "stamp": "DateTime",
    },
    "calls": {
        "title": "SAPD Calls for Service",
        "resource": "9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5",
        "zip": "Postal_Code",
        "date": "Response_Date",
        "stamp": None,
    },
}

# The city's own table of the offenses file. The site's buttons for reported
# crime's records open it, set to a zip and to days (sazips/site/build.py,
# OFFENSES_TABLE). The city names the table by this id. If the city rebuilds
# the table the id changes and those buttons open nothing, so the watch asks
# for it by the id once a day. A test holds this id to the site's.
TABLE = {"file": "offenses", "view": "86d6f03f-939a-447b-885b-1899e54ac16b"}

COUNTS_HEADER = ["zip", "month", "count"]
CHANGES_HEADER = ["seen_at", "file", "zip", "month", "before", "after"]
CHECKS_HEADER = [
    "checked_at", "file", "result", "rows", "first_record", "last_record",
    "months", "cells", "cells_changed", "cells_new", "cells_gone",
    "months_new", "city_last_modified", "stamp_in_file", "note",
]

MONTH = re.compile(r"^\d{4}-\d{2}$")

RECORD_README = """\
# SA Zips: record of the city's files

This branch is written by a daily job, not by a person. It holds no code
and no police records, only counts.

Once a day the job asks San Antonio's open data service how many records
its two police files hold for every zip code and month. It compares the
answer with the one before and writes down what changed.

| File | What it holds |
| --- | --- |
| `counts/offenses.csv` | Offenses reported, by zip and month, as of the last check |
| `counts/calls.csv` | Calls, by zip and month, as of the last check |
| `changes.csv` | Every count that changed, appeared or disappeared, and when the job first saw it. A blank `before` means the count is new |
| `checks.csv` | One line per file per check: when, how many rows, the newest record, and what moved. A failed check gets a line too |

Times are UTC. `city_last_modified` is the city's own stamp, recorded but
not relied on. `stamp_in_file` is the date written in every row of the
offenses file.

The job and its documentation are on the `main` branch, in `watch/`.

Data: City of San Antonio, Open Data SA, Creative Commons Attribution.
This project is independent and is not affiliated with the City of San
Antonio or the San Antonio Police Department.
"""


class WatchError(Exception):
    """The check could not be completed. Nothing is recorded for the file.

    `code` is the HTTP status when the city's service refused the request.
    """

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


@dataclass
class Reading:
    """What one file looked like at one moment."""

    counts: dict  # (zip, month) -> count
    rows: int
    first_record: str
    last_record: str
    city_last_modified: str
    stamp_in_file: str

    def same_content(self, other: "Reading") -> bool:
        return self.counts == other.counts and self.rows == other.rows


@dataclass
class Outcome:
    """The result of checking one file."""

    name: str
    result: str  # "ok", "first" or "failed"
    reading: Reading | None = None
    changes: list = field(default_factory=list)  # (zip, month, before, after)
    months_new: list = field(default_factory=list)
    note: str = ""


# --- Talking to the city's service -----------------------------------------


def call(action: str, payload: dict, tries: int = 3, pause: float = 20.0) -> dict:
    """POST one request to the city's service and return its result."""
    request = urllib.request.Request(
        API + action,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                body = json.load(response)
            if not body.get("success"):
                raise WatchError(f"{action}: the city's service reported an error")
            return body["result"]
        except urllib.error.HTTPError as error:
            # 4xx means the request itself was refused. Asking again won't help.
            if error.code < 500:
                hint = ""
                if error.code == 403:
                    hint = (" The city's firewall refuses some query wording"
                            " and may refuse some networks.")
                raise WatchError(f"{action}: HTTP {error.code}.{hint}", code=error.code) from error
            problem = f"HTTP {error.code}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            problem = type(error).__name__
        if attempt == tries:
            raise WatchError(f"{action}: {problem} after {tries} tries")
        time.sleep(pause)
    raise AssertionError("unreachable")


def sql(query: str) -> list:
    records = call("datastore_search_sql", {"sql": query})["records"]
    if len(records) >= ROW_LIMIT:
        raise WatchError("the reply reached the service's row limit and may be cut short")
    return records


def read_file(name: str) -> Reading:
    """Ask the city's service what one file holds right now."""
    spec = FILES[name]
    table, zip_col, date_col = spec["resource"], spec["zip"], spec["date"]

    # The firewall in front of the service refuses substr(); LEFT() passes.
    cells = sql(
        f'SELECT "{zip_col}" AS z, LEFT("{date_col}", 7) AS m, count(*) AS n '
        f'FROM "{table}" GROUP BY 1, 2'
    )
    counts = {(row["z"] or "", row["m"] or ""): int(row["n"]) for row in cells}

    facts = sql(
        f'SELECT count(*) AS n, min("{date_col}") AS a, max("{date_col}") AS b '
        f'FROM "{table}"'
    )[0]
    rows = int(facts["n"])
    if sum(counts.values()) != rows:
        raise WatchError("the counts do not add up to the file's rows; it may be loading")

    stamp = ""
    if spec["stamp"]:
        values = sorted(
            row["s"] or ""
            for row in sql(f'SELECT "{spec["stamp"]}" AS s FROM "{table}" GROUP BY 1')
        )
        stamp = values[0] if len(values) == 1 else f"{values[0]} to {values[-1]}"

    modified = call("resource_show", {"id": table}).get("last_modified") or ""
    return Reading(
        counts=counts,
        rows=rows,
        first_record=(facts["a"] or "")[:10],
        last_record=(facts["b"] or "")[:10],
        city_last_modified=modified,
        stamp_in_file=stamp,
    )


# --- The city's own table ----------------------------------------------------


@dataclass
class Table:
    """Whether the city's table is where the site's links point.

    `result` is "ok", "gone" when the city has no such table of the file, or
    "unknown" when the city's service could not be asked.
    """

    result: str
    note: str = ""


def check_table(caller=call) -> Table:
    """Ask the city's service for its table of the offenses file by the id the site uses.

    Only a plain answer that the table is not there counts as gone: the
    service has no table by that id, or the id now names a table of another
    file. A refusal or a failure of the service is "unknown", and the owner
    is not told the links are broken on the strength of it.
    """
    resource = FILES[TABLE["file"]]["resource"]
    try:
        found = caller("resource_view_show", {"id": TABLE["view"]})
    except WatchError as error:
        if error.code == 404:
            return Table("gone", "the city's service has no table by that id")
        return Table("unknown", str(error))
    if found.get("resource_id") != resource:
        return Table("gone", f"that id now names a table of another file, {found.get('resource_id') or 'unnamed'}")
    return Table("ok")


# --- Comparing -------------------------------------------------------------


def diff(before: dict, after: dict) -> list:
    """Every cell that changed, appeared or disappeared, in a fixed order.

    A missing side is None: (zip, month, None, 12) is a new cell.
    """
    changed = []
    for key in sorted(set(before) | set(after)):
        old, new = before.get(key), after.get(key)
        if old != new:
            changed.append((key[0], key[1], old, new))
    return changed


def months_of(counts: dict) -> set:
    return {month for _, month in counts if MONTH.match(month)}


def new_months(before: dict, after: dict) -> list:
    return sorted(months_of(after) - months_of(before))


def shrank_too_much(before: dict, after_rows: int) -> bool:
    before_rows = sum(before.values())
    return before_rows > 0 and after_rows < before_rows * (1 - MAX_SHRINK)


def check_file(name, stored, reader=read_file, settle=60.0, sleep=time.sleep,
               accept_shrink=False) -> Outcome:
    """Read one file and compare it with the stored counts.

    `stored` is the last recorded counts, or None on the first check. When
    the file differs from the record it is read again after a pause, and
    only two readings in a row that agree are believed. That keeps a file
    caught in the middle of a reload out of the record.
    """
    try:
        reading = reader(name)
        if stored is not None and reading.counts == stored:
            return Outcome(name, "ok", reading)

        for _ in range(2):
            sleep(settle)
            again = reader(name)
            if again.same_content(reading):
                break
            reading = again
        else:
            raise WatchError("the file kept changing between readings")

        if stored is None:
            return Outcome(name, "first", reading)
        if shrank_too_much(stored, reading.rows) and not accept_shrink:
            raise WatchError(
                f"the file fell from {sum(stored.values()):,} rows to {reading.rows:,}."
                " Not recorded. If the city really removed records, run again"
                " with --accept-shrink"
            )
        return Outcome(name, "ok", reading, diff(stored, reading.counts),
                       new_months(stored, reading.counts))
    except WatchError as error:
        return Outcome(name, "failed", note=str(error))


# --- The record ------------------------------------------------------------


def load_counts(path: Path):
    if not path.exists():
        return None
    with path.open(newline="") as handle:
        return {(row["zip"], row["month"]): int(row["count"])
                for row in csv.DictReader(handle)}


def save_counts(path: Path, counts: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COUNTS_HEADER)
        for (zip_code, month), count in sorted(counts.items()):
            writer.writerow([zip_code, month, count])


def append_rows(path: Path, header: list, rows: list) -> None:
    is_new = not path.exists()
    with path.open("a", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        if is_new:
            writer.writerow(header)
        writer.writerows(rows)


def blank(value) -> str:
    return "" if value is None else str(value)


def check_row(now: str, outcome: Outcome) -> list:
    reading = outcome.reading
    if reading is None:
        return [now, outcome.name, outcome.result] + [""] * 11 + [one_line(outcome.note)]
    changed = sum(1 for c in outcome.changes if c[2] is not None and c[3] is not None)
    new = sum(1 for c in outcome.changes if c[2] is None)
    gone = sum(1 for c in outcome.changes if c[3] is None)
    return [
        now, outcome.name, outcome.result, reading.rows, reading.first_record,
        reading.last_record, len(months_of(reading.counts)), len(reading.counts),
        changed, new, gone, " ".join(outcome.months_new),
        reading.city_last_modified, reading.stamp_in_file, one_line(outcome.note),
    ]


def one_line(text: str) -> str:
    return " ".join(text.split())[:300]


def record(folder: Path, now: str, outcomes: list) -> None:
    """Write what the check found. A failed file leaves its counts untouched."""
    folder.mkdir(parents=True, exist_ok=True)
    readme = folder / "README.md"
    if not readme.exists():
        readme.write_text(RECORD_README)
    for outcome in outcomes:
        if outcome.reading is not None and (outcome.changes or outcome.result == "first"):
            save_counts(folder / "counts" / f"{outcome.name}.csv", outcome.reading.counts)
        if outcome.changes:
            append_rows(folder / "changes.csv", CHANGES_HEADER, [
                [now, outcome.name, zip_code, month, blank(old), blank(new)]
                for zip_code, month, old, new in outcome.changes
            ])
    append_rows(folder / "checks.csv", CHECKS_HEADER,
                [check_row(now, outcome) for outcome in outcomes])


# --- Saying what happened --------------------------------------------------


def month_name(month: str) -> str:
    return datetime.strptime(month, "%Y-%m").strftime("%B %Y")


def describe(outcome: Outcome) -> str:
    """One plain sentence about one file."""
    title = FILES[outcome.name]["title"]
    if outcome.result == "failed":
        return f"{title}: the check failed. {outcome.note}"
    reading = outcome.reading
    size = f"{reading.rows:,} rows, newest record {reading.last_record}"
    if outcome.result == "first":
        return f"{title}: first record taken. {size}."
    if not outcome.changes:
        return f"{title}: nothing changed. {size}."
    parts = []
    if outcome.months_new:
        parts.append("new month: " + ", ".join(month_name(m) for m in outcome.months_new))
    earlier = [c for c in outcome.changes if c[1] not in outcome.months_new]
    if earlier:
        months = sorted({c[1] for c in earlier})
        parts.append(f"{len(earlier)} counts changed in months already posted"
                     f" ({months[0]} to {months[-1]})")
    return f"{title}: {'; '.join(parts)}. {size}."


def notice(outcomes: list, now: str):
    """Title and body for a note to the owner when a new month appears."""
    arrivals = [o for o in outcomes if o.months_new]
    if not arrivals:
        return None
    months = sorted({m for o in arrivals for m in o.months_new})
    files = " and ".join(FILES[o.name]["title"] for o in arrivals)
    title = f"New month in the city's files: {', '.join(month_name(m) for m in months)}"
    lines = [f"The daily watch first saw this on {now[:10]} (UTC), in {files}.", ""]
    for outcome in arrivals:
        reading = outcome.reading
        for month in outcome.months_new:
            cells = {k: v for k, v in reading.counts.items() if k[1] == month}
            lines.append(
                f"- **{FILES[outcome.name]['title']}, {month_name(month)}:** "
                f"{sum(cells.values()):,} records across {len(cells)} zip values. "
                f"Newest record in the file: {reading.last_record}."
            )
        if reading.stamp_in_file:
            lines.append(f"  - Date written in the file's rows: {reading.stamp_in_file}")
        lines.append(f"  - The city's last-modified stamp: {reading.city_last_modified}")
    for outcome in outcomes:
        if outcome.result == "failed":
            lines += ["", f"{FILES[outcome.name]['title']} could not be checked this time."]
        elif outcome not in arrivals:
            lines += ["", f"Not there yet: {FILES[outcome.name]['title']}, "
                      f"newest record {outcome.reading.last_record}."]
    lines += ["", "The city can still change this month, like any other. The watch keeps recording"
              " every change in `changes.csv` on the `watch-data` branch."]
    return title, "\n".join(lines) + "\n"


def describe_table(table: Table) -> str:
    """One plain sentence about the city's table."""
    title = f"The city's table of {FILES[TABLE['file']]['title']}"
    if table.result == "ok":
        return f"{title}: where the site's links point."
    if table.result == "gone":
        return f"{title}: not where the site's links point. {table.note[0].upper()}{table.note[1:]}."
    return f"{title}: could not be checked. {table.note}"


# No apostrophe and no colon: the workflow searches open issues for this title.
TABLE_TITLE = "The table of offenses at the city has moved and the links to it are broken"


def table_notice(table: Table, now: str):
    """Title and body for a note to the owner when the city's table is gone."""
    if table.result != "gone":
        return None
    resource = FILES[TABLE["file"]]["resource"]
    lines = [
        "The site's buttons for reported crime's records open the city's own table of its offenses file."
        f" The city names that table by an id, and on {now[:10]} (UTC) {table.note}.",
        "",
        f"- The id the site uses: `{TABLE['view']}`",
        f"- The file: `{resource}`",
        "",
        "Until the id is changed, those buttons open nothing. The link under each button,"
        " \"The same records as raw data\", still works: it does not depend on the table.",
        "",
        "To fix it:",
        "",
        f"1. Ask the city's service which tables the file has now: {API}resource_view_list?id={resource}",
        "2. Put the new table's id in `sazips/site/build.py` (`OFFENSES_TABLE`) and in `watch/watch.py` (`TABLE`)."
        " A test holds the two to the same id.",
        "3. Open one of the new links and see that the table shows the zip and the month, then rebuild the site.",
        "",
        "If the file has no table any more, the buttons should open the city's query again.",
        "",
        "Close this issue once the links open.",
    ]
    return TABLE_TITLE, "\n".join(lines) + "\n"


def write_notices(folder: Path, outcomes: list, now: str, table: Table | None = None) -> None:
    """Leave files for the workflow: a commit message, and an issue if needed."""
    folder.mkdir(parents=True, exist_ok=True)
    summary = [f"Check of {now[:10]}", ""] + [describe(o) for o in outcomes]
    (folder / "commit.txt").write_text("\n".join(summary) + "\n")
    found = notice(outcomes, now)
    if found:
        (folder / "issue-title.txt").write_text(found[0] + "\n")
        (folder / "issue-body.md").write_text(found[1])
    moved = table_notice(table, now) if table else None
    if moved:
        (folder / "table-title.txt").write_text(moved[0] + "\n")
        (folder / "table-body.md").write_text(moved[1])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("record", type=Path, help="folder holding the record")
    parser.add_argument("--dry-run", action="store_true",
                        help="check and report, but write nothing to the record")
    parser.add_argument("--accept-shrink", action="store_true",
                        help="record a file even if it lost more than a tenth of its rows")
    parser.add_argument("--settle", type=float, default=60.0,
                        help="seconds to wait before re-reading a file that changed")
    parser.add_argument("--notices", type=Path,
                        help="folder for the commit message and any issue text")
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    outcomes = []
    for name in FILES:
        stored = load_counts(args.record / "counts" / f"{name}.csv")
        outcome = check_file(name, stored, settle=args.settle,
                             accept_shrink=args.accept_shrink)
        outcomes.append(outcome)
        print(describe(outcome), flush=True)

    # Not a count, and nothing is recorded for it: is the city's table still
    # where the site's links to reported crime's records point?
    table = check_table()
    print(describe_table(table), flush=True)

    if not args.dry_run:
        record(args.record, now, outcomes)
    if args.notices:
        write_notices(args.notices, outcomes, now, table)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a") as handle:
            handle.write(f"### Data watch, {now}\n\n")
            handle.writelines(f"- {describe(o)}\n" for o in outcomes)
            handle.write(f"- {describe_table(table)}\n")
            if args.dry_run:
                handle.write("\nDry run: nothing was recorded.\n")

    return 1 if any(o.result == "failed" for o in outcomes) else 0


if __name__ == "__main__":
    sys.exit(main())
