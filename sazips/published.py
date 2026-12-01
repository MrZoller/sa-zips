"""Which pull the site is built from, and whether the city's files hold a month the site does not have.

    python -m sazips.published                      say which pull the site is built from
    python -m sazips.published snapshot             print the day of that pull, and nothing else
    python -m sazips.published due <checks.csv>     print the month the site is due, or nothing

`published/site.toml` names the pull the site is built from: the day it was pulled, which is its folder in the
bucket, and the newest edition it builds. Only a pull request the owner merges changes that file. The monthly job
proposes the change (sazips/monthly.py), and merging it rebuilds the site.

`due` reads the daily watch's own record of its checks (`checks.csv` on the watch-data branch) and asks nothing of
the city. A month is due when the newest reading of each file runs to the last day of a month after the site's
newest edition. That is a standing question, asked again every day, so a day the job fails or is not run is made up
the next: the month stays due until a pull request for it is merged.

The standard library only: the job that asks this each day installs nothing first.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import snapshot as snapshot_module

RECORD = Path("published") / "site.toml"
REVISIONS = Path("published") / "revisions"
FILES = ("offenses", "calls")       # the city's two files, as the watch names them


class RecordError(Exception):
    """The record of what is published, or the watch's record of its checks, cannot be read."""


@dataclass(frozen=True)
class Published:
    """The pull the site is built from: the day it was pulled, and the newest edition it builds."""

    snapshot: str
    edition: str

    @classmethod
    def read(cls, path=RECORD) -> "Published":
        try:
            with open(path, "rb") as handle:
                held = tomllib.load(handle)
            snapshot, newest = held["snapshot"], held["edition"]
            if not (re.fullmatch(r"\d{4}-\d{2}-\d{2}", snapshot) and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", newest)):
                raise ValueError
            datetime.date.fromisoformat(snapshot)       # a day that is on the calendar
        except FileNotFoundError:
            raise RecordError(f"{path} is missing: it names the pull the site is built from") from None
        except (tomllib.TOMLDecodeError, KeyError, TypeError, ValueError):
            raise RecordError(f"{path} cannot be read: it holds the day of a pull as `snapshot` and a month as `edition`") from None
        return cls(snapshot, newest)

    def text(self) -> str:
        return ("# The pull the site is built from. Only a pull request the owner merges changes this file:\n"
                "# the monthly job proposes the change (sazips/monthly.py), and merging it rebuilds the site.\n"
                f'snapshot = "{self.snapshot}"   # the day of the pull, which is its folder in the bucket\n'
                f'edition = "{self.edition}"       # the newest edition that pull builds\n')


def due(published: Published, checks) -> tuple:
    """(the month the site is due or None, why), from the watch's record of its checks.

    The newest reading of each file is the last line for it that holds a newest record: a check that failed holds none.
    """
    newest = {}
    try:
        with open(checks, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row["file"] in FILES and re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["last_record"] or ""):
                    newest[row["file"]] = (row["last_record"], row["checked_at"][:10])
    except (OSError, KeyError, TypeError):
        raise RecordError(f"{checks} cannot be read as the watch's record of its checks") from None
    missing = [name for name in FILES if name not in newest]
    if missing:
        raise RecordError(f"{checks} holds no reading of the {' or the '.join(missing)} file: the daily watch has not read it")
    runs = f"the offenses file runs to {newest['offenses'][0]} and the calls file to {newest['calls'][0]}"
    seen = f"as the daily watch read them on {min(newest[name][1] for name in FILES)}"
    whole = snapshot_module.whole_through(min(newest[name][0] for name in FILES))
    if whole > published.edition:
        return whole, f"{whole} is due: {runs}, {seen}. The site's newest edition is {published.edition}."
    return None, f"No month is due: {runs}, {seen}. The site's newest edition is {published.edition}."


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Say which pull the site is built from, or whether a month is due.")
    parser.add_argument("what", nargs="?", choices=("snapshot", "due"), help="snapshot: print the day of the pull. due: print the month due, if any")
    parser.add_argument("checks", nargs="?", help="with due: the watch's checks.csv")
    parser.add_argument("--record", default=str(RECORD), help=f"the record (default: {RECORD.as_posix()})")
    args = parser.parse_args(argv)
    if (args.what == "due") != bool(args.checks):
        parser.error("due takes the watch's checks.csv, and nothing else does")
    try:
        published = Published.read(args.record)
        if args.what == "snapshot":
            print(published.snapshot)
        elif args.what == "due":
            month, why = due(published, args.checks)
            print(why, file=sys.stderr)     # the reason, for whoever reads the run
            print(month or "")              # the answer, for the job
        else:
            print(f"The site is built from the city's files as pulled on {published.snapshot}. Its newest edition is {published.edition}.")
    except RecordError as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
