"""The monthly job's one command: pull a snapshot of the city's files, then build an edition from it.

    python -m sazips.job snapshots                    pull today's snapshot and build the newest whole month
    python -m sazips.job snapshots --month 2026-09    pull, and build that month
    python -m sazips.job snapshots --all              pull, and build every edition: each month the rule can judge
    python -m sazips.job snapshots --snapshot snapshots/2026-11-29 --all     build from a snapshot already pulled
    python -m sazips.job snapshots --bucket --all     keep the snapshot in the project's bucket (sazips/store.py)
    python -m sazips.job snapshots --bucket --day 2026-11-29 --all           build from the snapshot stored for that day
    python -m sazips.job snapshots --all --out site --spanish site-es        build the Spanish site too, from the same pull

The site is written under `build/` (`--out`). The newest whole month is also written as the site's first page, with
the pages that are the site's and not a month's. Once every edition wanted is tried, the site gets `sitemap.xml`, the
list of every page its folder holds, and the `robots.txt` that points to it (sazips/site/sitemap.py).

Each language is a site of its own. With `--spanish`, each edition is built in English under `--out` and in Spanish
under the folder named, from the same cut of the same pull: a month is built in both or reported as not built. Each
site's pages link the other's. `--english-at` and `--spanish-at` say where each will be served, so that a preview of
one opens the preview of the other. Not told, a Spanish page names sazips.com and an English page's link stays as it
is, under es/ on its own site: an English page names the Spanish site only when this run builds it and is told where
it will be.

An edition is built from the records through its last day, as they stood on the day of the pull: every table is cut
at the edition's month before the builder sees it, so a page for March 2025 cannot lean on a month after it. The
one thing it is told about those months is that they exist: the month picker on every edition lists every edition. Its
patrol areas, waits and outcomes are read from the 12 months that end with it. A zip gets a brief when it has a map
(`sazips/site/data/locators`) and calls on file.

The first edition is the first month the rule can judge: the one with 13 months of records behind it, which is
February 2024 for files that start in January 2023 (docs/spec.md, "Every limit, and its reason"). The months before
it have no edition. They are counted in the usual ranges and the charts of the editions after them.

With `--bucket`, the day's snapshot is fetched from the project's bucket if it is there, and the city is asked
nothing. If it is not, today's is pulled and stored there before anything is built from it. A stored snapshot is never
changed, so everything built from a day is built from the same pull.

With `--all`, a month that cannot be built is reported and the rest go on. The command ends with what failed.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import sys
import tempfile
import traceback
from pathlib import Path

from . import coverage, months, pull, rules, store
from .site import build as site
from .site import sitemap
from .snapshot import Snapshot, SnapshotError

A_YEAR = 12
CUT_AT_THE_MONTH = ("offenses.csv", "calls.csv", "offense-types.csv", "call-kinds.csv", "reports.csv")
CALL_TABLES = ("waits.csv", "outcomes.csv", "starts.csv")


class JobError(Exception):
    """The job cannot go on: the snapshot does not hold the month asked for, or holds no calls for its year."""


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


def arguments(tables: dict, month: str, pulled: str, out, latest: bool, zips: list, fonts=None, editions=(), revisions=None,
              language: str = "en", other_site: str | None = None) -> list:
    """What the page builder is told (sazips/site/build.py).

    `editions` is every edition the snapshot can build. The tables are cut at the month, so the builder cannot see
    the months after it: it is told them by name, for the month picker and nothing else. `revisions` is the folder of
    revision notes the corrections log is written from, when it is not the checkout's own `published/revisions`.
    `language` is named when it is not English, and `other_site` when the run says where the other language's site
    will be served.
    """
    told = [str(tables["offenses.csv"]), str(tables["areas.csv"]), month, "--pulled", pulled, "--out", str(out),
            "--types", str(tables["offense-types.csv"]), "--reports", str(tables["reports.csv"]), "--groups", str(tables["offense-groups.csv"]),
            "--calls", str(tables["calls.csv"]), "--kinds", str(tables["call-kinds.csv"]), "--waits", str(tables["waits.csv"]),
            "--outcomes", str(tables["outcomes.csv"]), "--starts", str(tables["starts.csv"]),
            "--briefs", *zips, "--has-brief", *zips, "--editions", *editions]
    return (told + (["--latest"] if latest else []) + (["--fonts", str(fonts)] if fonts else []) + (["--revisions", str(revisions)] if revisions else [])
            + (["--language", language] if language != "en" else []) + (["--other-site", other_site] if other_site else []))


def where(error: Exception) -> str:
    """An error the builder did not expect, in one line: its kind, what it says and the line of this project it came from."""
    ours = [frame for frame in traceback.extract_tb(error.__traceback__) if Path(frame.filename).is_relative_to(Path(__file__).parent)]
    place = f" ({Path(ours[-1].filename).name}, line {ours[-1].lineno})" if ours else ""
    return f"{type(error).__name__}: {error}{place}"


IN_SPANISH = "the Spanish site: "      # before what the builder said, when it is the Spanish site that could not be built


def build(snapshot: Snapshot, month: str, out, latest: bool = False, fonts=None, revisions=None, spanish=None,
          english_at: str | None = None, spanish_at: str | None = None) -> tuple:
    """Build one edition from a snapshot. Returns (the builder's exit code, what it said when it failed).

    The builder says why when it knows it cannot build a month. An error it did not expect is a fault in the code, not in
    the month: it is handed back the same way, as code 1 with the line it came from, so one month's fault does not stop
    the months after it from being tried.

    With `spanish`, the edition is built in English under `out` and then in Spanish under that folder, from the same
    cut. The Spanish one is not tried when the English one could not be built, and what stopped the Spanish one is
    handed back with `IN_SPANISH` before it. `english_at` and `spanish_at` are where each site will be served: each
    site's pages are told the other's.
    """
    if month not in snapshot.editions:
        raise JobError(f"the snapshot of {snapshot.pulled} has editions from {snapshot.first} to {snapshot.newest}, not {month}: "
                       f"the first is the first month with {rules.BASELINE + 1} months of records behind it, and the last is the newest whole month")
    sites = [("en", out, spanish_at)] + ([("es", spanish, english_at)] if spanish else [])
    with tempfile.TemporaryDirectory(prefix="sazips-edition-") as work:
        tables = cut(snapshot, month, work)
        zips = briefed(tables)
        for language, folder, other_site in sites:
            said, before = io.StringIO(), "" if language == "en" else IN_SPANISH
            with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
                try:
                    code = site.main(arguments(tables, month, snapshot.pulled, folder, latest, zips, fonts, snapshot.editions, revisions,
                                               language, other_site))
                except Exception as error:      # noqa: BLE001: every fault is reported, whatever its kind
                    return 1, before + where(error)
            if code:
                return code, before + said.getvalue().strip()
    return 0, ""


def both_or_one(out, spanish=None, english_at: str | None = None, spanish_at: str | None = None) -> None:
    """Refuse a run that says where the sites will be served and builds only the English one, or that would build both in
    one folder. A command asks this before it asks the city anything, and it is asked again where the editions are built."""
    if (english_at or spanish_at) and not spanish:
        raise JobError("where the two sites will be served is told so that each links the other, and this run builds only the English one: "
                       "an English page names the Spanish site only in a run that builds it too. Name the Spanish site's folder as well")
    if spanish and Path(spanish).resolve() == Path(out).resolve():
        raise JobError(f"the Spanish site cannot be built in {out}, where the English one is: each language is a site of its own, in a folder of its own")


def build_each(snapshot: Snapshot, wanted: list, out, fonts=None, say=None, revisions=None, spanish=None,
               english_at: str | None = None, spanish_at: str | None = None) -> list:
    """Build each edition wanted, one after another, saying how each went. Returns the months that could not be built.
    `revisions` is the folder of revision notes the corrections log is written from, when it is not the checkout's own.
    `spanish` is the folder the Spanish site is built in as well, and the two addresses are where each site will be
    served (`build`). A month is built in both languages or it is not built. Each site then gets the list of the pages
    its folder holds, and the robots.txt that points to it."""
    say = say or (lambda line: print(line, flush=True))
    both_or_one(out, spanish, english_at, spanish_at)
    failed = []
    for month in wanted:
        told = {"revisions": revisions} if revisions else {}      # each is named only when the run gives it
        told |= {name: value for name, value in (("spanish", spanish), ("english_at", english_at), ("spanish_at", spanish_at)) if value}
        code, said = build(snapshot, month, out, latest=month == snapshot.newest, fonts=fonts, **told)
        say(f"{month}: {('built in English and Spanish' if spanish else 'built') if code == 0 else 'not built: ' + said}")
        if code:
            failed.append(month)
    try:        # once every edition is tried: each site's list of the pages it holds, for a search engine (sazips/site/sitemap.py)
        sitemap.write({"en": out} | ({"es": spanish} if spanish else {}), snapshot.pulled)
    except sitemap.SitemapError as error:
        raise JobError(str(error)) from None
    return failed


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Pull a snapshot of the city's files and build an edition from it.")
    parser.add_argument("snapshots", help="where snapshots are kept; a pull goes in a folder named for today")
    parser.add_argument("--snapshot", help="build from this snapshot, already pulled, and ask the city nothing")
    parser.add_argument("--bucket", nargs="?", const=store.BUCKET, metavar="NAME",
                        help=f"keep snapshots in the project's bucket (default name: {store.BUCKET}): the day's is fetched if it is "
                             "there, and today's is stored once pulled")
    parser.add_argument("--day", help="with --bucket: build from the snapshot stored for this day, YYYY-MM-DD, and ask the city nothing")
    parser.add_argument("--month", help="the edition to build, YYYY-MM (default: the newest whole month)")
    parser.add_argument("--all", action="store_true", help="build every edition: each month the rule can judge")
    parser.add_argument("--out", default="build", help="where to write the site (default: build)")
    parser.add_argument("--spanish", metavar="FOLDER", help="build the Spanish site too, in this folder, from the same pull")
    parser.add_argument("--english-at", type=site.site_address, metavar="ADDRESS",
                        help="with --spanish: where the English site will be served, which the Spanish pages' link to English opens "
                             f"(default: {site.SITES['en']})")
    parser.add_argument("--spanish-at", type=site.site_address, metavar="ADDRESS",
                        help="with --spanish: where the Spanish site will be served, which the English pages' link to Spanish opens. "
                             "Without it that link stays under es/ on the English site, which opens the not-found page")
    parser.add_argument("--fonts", help="folder of @fontsource-variable packages to copy the faces from")
    args = parser.parse_args(argv)
    if args.all and args.month:
        parser.error("--all builds every edition; leave --month out")
    if args.snapshot and (args.bucket or args.day):
        parser.error("--snapshot builds from a folder on this machine; leave --bucket and --day out")
    if args.day and not args.bucket:
        parser.error("--day names a snapshot in the bucket; give --bucket with it")
    try:
        both_or_one(args.out, args.spanish, args.english_at, args.spanish_at)       # before the city is asked anything
        if args.snapshot:
            folder = args.snapshot
        elif args.bucket:
            folder = store.snapshot(store.Bucket.from_environment(args.bucket), args.snapshots, pull.Service().ask, args.day)
        else:
            folder = pull.pull(args.snapshots, pull.Service().ask)
        snapshot = Snapshot.load(folder)
        wanted = snapshot.editions if args.all else [args.month or snapshot.newest]
        failed = build_each(snapshot, wanted, args.out, args.fonts, spanish=args.spanish, english_at=args.english_at, spanish_at=args.spanish_at)
    except (pull.PullError, SnapshotError, JobError, store.StoreError) as error:
        print(error, file=sys.stderr)
        return 2
    where_built = f"{args.out} and, in Spanish, under {args.spanish}" if args.spanish else args.out
    print(f"{len(wanted) - len(failed)} of {len(wanted)} editions built under {where_built}, from the city's files as pulled on {snapshot.pulled}")
    if failed:
        print(f"not built: {', '.join(failed)}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
