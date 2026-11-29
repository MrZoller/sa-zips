"""The monthly job's one command: pull a snapshot of the city's files, then build an edition from it.

    python -m sazips.job snapshots                    pull today's snapshot and build the newest whole month
    python -m sazips.job snapshots --month 2026-09    pull, and build that month
    python -m sazips.job snapshots --all              pull, and build every edition: each month the rule can judge
    python -m sazips.job snapshots --snapshot snapshots/2026-11-29 --all     build from a snapshot already pulled

The site is written under `build/` (`--out`). The newest whole month is also written as the site's first page, with
the pages that are the site's and not a month's.

An edition is built from the records through its last day, as they stood on the day of the pull: every table is cut
at the edition's month before the builder sees it, so a page for March 2025 cannot lean on a month after it. Its
patrol areas, waits and outcomes are read from the 12 months that end with it. A zip gets a brief when it has a map
(`sazips/site/data/locators`) and calls on file.

The first edition is the first month the rule can judge: the one with 13 months of records behind it, which is
February 2024 for files that start in January 2023 (docs/spec.md, "Every limit, and its reason"). The months before
it have no edition. They are counted in the usual ranges and the charts of the editions after them.

With `--all`, a month that cannot be built is reported and the rest go on. The command ends with what failed.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import sys
import tempfile
import traceback
from dataclasses import dataclass
from pathlib import Path

from . import coverage, months, pull, rules
from .site import build as site

A_YEAR = 12
CUT_AT_THE_MONTH = ("offenses.csv", "calls.csv", "offense-types.csv", "call-kinds.csv", "reports.csv")
CALL_TABLES = ("waits.csv", "outcomes.csv", "starts.csv")


class JobError(Exception):
    """The job cannot go on: the snapshot is not whole, or does not hold the month asked for."""


@dataclass(frozen=True)
class Snapshot:
    """One pull of the city's files: a dated folder of tables with its manifest (sazips/pull.py)."""
    folder: Path
    pulled: str
    files: dict       # for each of the city's two files: its records, first day and last day when pulled
    months: tuple     # every month the calls file held

    @classmethod
    def load(cls, folder) -> "Snapshot":
        """Read a snapshot's manifest, and check every table against it: a snapshot is built from only as it was pulled."""
        folder = Path(folder)
        path = folder / pull.MANIFEST
        if not path.exists():
            raise JobError(f"{folder} has no {pull.MANIFEST}: a snapshot gets one only when its pull is whole. Pull again.")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        changed = [name for name, was in manifest["tables"].items()
                   if not (folder / name).is_file() or pull.checksum(folder / name) != was["sha256"]]
        if changed:
            raise JobError(f"{folder} is not as it was pulled: {len(changed)} of its {len(manifest['tables'])} tables are missing or changed, "
                           f"{', '.join(changed[:3])}{' and others' if len(changed) > 3 else ''}. Pull again.")
        return cls(folder, manifest["pulled"], manifest["files"], tuple(manifest["months"]))

    @property
    def newest(self) -> str:
        """The newest month both of the city's files hold whole: each runs to its last day."""
        last = min(held["last"] for held in self.files.values())
        month = last[:7]
        return month if int(last[8:10]) == months.days_in(month) else months.shift(month, -1)

    @property
    def first(self) -> str:
        """The first edition: the first month with the 13 months the rule needs behind it, in both of the city's files."""
        return months.shift(max(held["first"] for held in self.files.values())[:7], rules.BASELINE + 1)

    @property
    def editions(self) -> list:
        """Every month an edition can be asked for: from the first the rule can judge to the newest whole one."""
        return [month for month in self.months if self.first <= month <= self.newest]


def rows(path: Path):
    with open(path, newline="") as handle:
        yield from csv.DictReader(handle)


def header(path: Path) -> list:
    with open(path, newline="") as handle:
        return next(csv.reader(handle))


def cut(snapshot: Snapshot, month: str, work) -> dict:
    """Write the tables for one edition under `work`, each cut at `month`, and say where each is: {name: path}."""
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    year = months.span(months.shift(month, -(A_YEAR - 1)), month)
    found = {"offense-groups.csv": snapshot.folder / "offense-groups.csv"}

    for name in CUT_AT_THE_MONTH:       # nothing after the edition's month
        columns = header(snapshot.folder / name)
        pull.write(work / name, columns, ([row[column] for column in columns] for row in rows(snapshot.folder / name) if row["month"] <= month))
        found[name] = work / name

    areas = {}                          # records by zip and patrol area over the 12 months that end with the edition
    for row in rows(snapshot.folder / "areas.csv"):
        if row["month"] in year:
            areas[row["zip"], row["area"]] = areas.get((row["zip"], row["area"]), 0) + int(row["count"])
    pull.write(work / "areas.csv", ["zip", "area", "count"], sorted((zip_code, area, n) for (zip_code, area), n in areas.items()))
    found["areas.csv"] = work / "areas.csv"

    for name in CALL_TABLES:            # the same 12 months of calls, one month's table after another
        parts = [snapshot.folder / "calls" / each / name for each in year if (snapshot.folder / "calls" / each / name).exists()]
        if not parts:
            raise JobError(f"the snapshot of {snapshot.pulled} holds no calls for the 12 months to {month}")
        columns = header(parts[0])
        pull.write(work / name, columns, ([row[column] for column in columns] for part in parts for row in rows(part)))
        found[name] = work / name
    return found


def briefed(tables: dict, locators=coverage.MEASURED) -> list:
    """The zips an edition has a brief for: each has a map, and calls in the edition's 12 months."""
    with_calls = {row["zip"] for row in rows(tables["waits.csv"])}
    return sorted(zip_code for zip_code in coverage.load(locators) if zip_code in with_calls)


def arguments(tables: dict, month: str, pulled: str, out, latest: bool, zips: list, fonts=None) -> list:
    """What the page builder is told (sazips/site/build.py)."""
    told = [str(tables["offenses.csv"]), str(tables["areas.csv"]), month, "--pulled", pulled, "--out", str(out),
            "--types", str(tables["offense-types.csv"]), "--reports", str(tables["reports.csv"]), "--groups", str(tables["offense-groups.csv"]),
            "--calls", str(tables["calls.csv"]), "--kinds", str(tables["call-kinds.csv"]), "--waits", str(tables["waits.csv"]),
            "--outcomes", str(tables["outcomes.csv"]), "--starts", str(tables["starts.csv"]),
            "--briefs", *zips, "--has-brief", *zips]
    return told + (["--latest"] if latest else []) + (["--fonts", str(fonts)] if fonts else [])


def where(error: Exception) -> str:
    """An error the builder did not expect, in one line: its kind, what it says and the line of this project it came from."""
    ours = [frame for frame in traceback.extract_tb(error.__traceback__) if Path(frame.filename).is_relative_to(Path(__file__).parent)]
    place = f" ({Path(ours[-1].filename).name}, line {ours[-1].lineno})" if ours else ""
    return f"{type(error).__name__}: {error}{place}"


def build(snapshot: Snapshot, month: str, out, latest: bool = False, fonts=None) -> tuple:
    """Build one edition from a snapshot. Returns (the builder's exit code, what it said when it failed).

    The builder says why when it knows it cannot build a month. An error it did not expect is a fault in the code, not in
    the month: it is handed back the same way, as code 1 with the line it came from, so one month's fault does not stop
    the months after it from being tried.
    """
    if month not in snapshot.editions:
        raise JobError(f"the snapshot of {snapshot.pulled} has editions from {snapshot.first} to {snapshot.newest}, not {month}: "
                       f"the first is the first month with {rules.BASELINE + 1} months of records behind it, and the last is the newest whole month")
    with tempfile.TemporaryDirectory(prefix="sazips-edition-") as work:
        tables = cut(snapshot, month, work)
        said = io.StringIO()
        with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
            try:
                code = site.main(arguments(tables, month, snapshot.pulled, out, latest, briefed(tables), fonts))
            except Exception as error:      # noqa: BLE001: every fault is reported, whatever its kind
                return 1, where(error)
    return code, said.getvalue().strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Pull a snapshot of the city's files and build an edition from it.")
    parser.add_argument("snapshots", help="where snapshots are kept; a pull goes in a folder named for today")
    parser.add_argument("--snapshot", help="build from this snapshot, already pulled, and ask the city nothing")
    parser.add_argument("--month", help="the edition to build, YYYY-MM (default: the newest whole month)")
    parser.add_argument("--all", action="store_true", help="build every edition: each month the rule can judge")
    parser.add_argument("--out", default="build", help="where to write the site (default: build)")
    parser.add_argument("--fonts", help="folder of @fontsource-variable packages to copy the faces from")
    args = parser.parse_args(argv)
    if args.all and args.month:
        parser.error("--all builds every edition; leave --month out")
    try:
        folder = args.snapshot or pull.pull(args.snapshots, pull.Service().ask)
        snapshot = Snapshot.load(folder)
        wanted = snapshot.editions if args.all else [args.month or snapshot.newest]
        failed = []
        for month in wanted:
            code, said = build(snapshot, month, args.out, latest=month == snapshot.newest, fonts=args.fonts)
            print(f"{month}: {'built' if code == 0 else 'not built: ' + said}", flush=True)
            if code:
                failed.append(month)
    except (pull.PullError, JobError) as error:
        print(error, file=sys.stderr)
        return 2
    print(f"{len(wanted) - len(failed)} of {len(wanted)} editions built under {args.out}, from the city's files as pulled on {snapshot.pulled}")
    if failed:
        print(f"not built: {', '.join(failed)}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
