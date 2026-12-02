"""Pull every table an edition is built from, from the city's query service, into one dated folder.

    python -m sazips.pull snapshots

Writes `snapshots/<today>/`, a snapshot: every month the city's two files hold, as counts the city's service adds up
itself. No record is fetched, and nothing here is committed. The folder holds:

    offenses.csv, calls.csv            zip, month, count          how many, by zip and month
    offense-types.csv, call-kinds.csv  zip, month, type, count    the same by the city's type of offense or kind of call
    reports.csv                        zip, month, reports        police reports behind a month's offenses
    offense-groups.csv                 type, against              the city's class for each type of offense
    areas.csv                          zip, month, area, count    records by the city's service area, both files together
    calls/<month>/waits.csv            zip, month, type, hour, seconds, count   (sazips/waits.py)
    calls/<month>/outcomes.csv         zip, month, type, outcome, count         (sazips/outcomes.py)
    calls/<month>/starts.csv           month, type, by_officer, calls           (sazips/starts.py)
    manifest.json                      the day pulled, what each file held, and each table's size and checksum

A pull is whole or it is nothing. The city can change its files at any moment, so the tables are checked against each
other at the end: every way of counting a file must give the same total, month by month for calls. If they disagree the
file changed while it was being read, no manifest is written, and the pull is run again. A month of call tables already
written that day is not asked for twice, so a pull that was cut off picks up where it stopped, as long as the calls
file still holds what it held then: if it does not, every month is asked for again.

The service answers at most 32,000 rows. A reply that long may be cut short, so a question that reaches the limit is
split in two by date and asked again. Its firewall refuses substr(); LEFT() and RIGHT() pass.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import months, outcomes, starts, waits

API = "https://data.sanantonio.gov/api/3/action/datastore_search_sql"
USER_AGENT = "sa-zips-pull/1 (+https://sazips.com)"
ROW_LIMIT = 32000
# The city's two files, as the daily watch names them (watch/watch.py). A test holds the two lists together.
FILES = {
    "offenses": {"resource": "f36bb931-8fb4-481c-83d9-a3589108bb20", "zip": "Zip_Code", "date": "Report_Date"},
    "calls": {"resource": "9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5", "zip": "Postal_Code", "date": "Response_Date"},
}
# What a type is in each file: the city's NIBRS group for an offense, and its "Problem" for a call.
TYPE_COLUMN = {"offenses": "NIBRS_Group", "calls": "Problem"}
# The stamp reads "2026-10-14 13:05:22.000", so the hour is the first two of its last twelve characters.
HOUR = 'LEFT(RIGHT("Response_Date", 12), 2)'
# The file writes a wait as text, "0.0". Under 4 seconds an officer started the call (sazips/waits.py).
BY_OFFICER = "CASE WHEN \"Seconds\" IN ('0.0', '1.0', '2.0', '3.0') THEN 1 ELSE 0 END"
MANIFEST = "manifest.json"
HELD = "held.json"          # beside the months of call tables: what the calls file held when they were written
PLACE = "America/Chicago"   # the day a pull is dated by is San Antonio's


class PullError(Exception):
    """The pull cannot be trusted: the service failed, or the tables do not agree."""


class Service:
    """The city's query service. `ask` gives a reply's rows, or None when the reply reached the row limit."""

    def __init__(self, tries: int = 3, pause: float = 15.0, timeout: float = 300.0, sleep=time.sleep):
        self.tries, self.pause, self.timeout, self.sleep, self.asked = tries, pause, timeout, sleep, 0

    def ask(self, query: str):
        request = urllib.request.Request(API, data=json.dumps({"sql": query}).encode(),
                                         headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
        for attempt in range(self.tries):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    rows = json.load(response)["result"]["records"]
                self.asked += 1
                return None if len(rows) >= ROW_LIMIT else rows
            except urllib.error.HTTPError as error:
                if error.code == 403:   # the firewall refuses some wording outright; asking again changes nothing
                    raise PullError(f"the city's firewall refused a query (HTTP 403). It refuses some wording, such as substr(): {query[:120]}") from None
                failure = error
            except (OSError, ValueError, KeyError) as error:
                failure = error
            if attempt < self.tries - 1:
                self.sleep(self.pause)
        raise PullError(f"the city's service did not answer after {self.tries} tries: {failure}")


def day(text: str) -> datetime.date:
    return datetime.date.fromisoformat(text[:10])


def grouped(ask, file: str, select: str, start: datetime.date, end: datetime.date, where: str = "", count: str = "count(*)") -> dict:
    """One grouped count over the days from `start` up to `end`: {the selected columns: count}.

    `select` names its columns with AS. A reply that reaches the row limit is split in two by date and asked again, and
    a group that falls in both halves is added up.
    """
    spec = FILES[file]
    columns = len(re.findall(r" AS (\w+)", select))
    rows = ask(f'SELECT {select}, {count} AS n FROM "{spec["resource"]}" '
               f"WHERE \"{spec['date']}\" >= '{start}' AND \"{spec['date']}\" < '{end}'{where} "
               f"GROUP BY {', '.join(str(place) for place in range(1, columns + 1))}")
    if rows is None:
        days = (end - start).days
        if days < 2:
            raise PullError(f"one day, {start}, reaches the service's row limit: this question needs another way to be split")
        middle = start + datetime.timedelta(days=days // 2)
        found = grouped(ask, file, select, start, middle, where, count)
        for key, n in grouped(ask, file, select, middle, end, where, count).items():
            found[key] = found.get(key, 0) + n
        return found
    names = re.findall(r" AS (\w+)", select)
    found = {}
    for row in rows:
        key = tuple(row[name] if row[name] is not None else "" for name in names)
        found[key] = found.get(key, 0) + int(row["n"])
    return found


def facts(ask, file: str) -> dict:
    """How many records a file holds right now, and its first and last day."""
    spec = FILES[file]
    row = ask(f'SELECT count(*) AS n, min("{spec["date"]}") AS a, max("{spec["date"]}") AS b FROM "{spec["resource"]}"')[0]
    return {"rows": int(row["n"]), "first": row["a"][:10], "last": row["b"][:10]}


def span_of(held: dict) -> tuple:
    """The days a file's records run over, as the grouped questions take them: from its first day up to the day after its last."""
    return day(held["first"]), day(held["last"]) + datetime.timedelta(days=1)


def by_month(ask, file: str, held: dict) -> dict:
    """{(zip, month): records}."""
    spec = FILES[file]
    return grouped(ask, file, f'"{spec["zip"]}" AS z, LEFT("{spec["date"]}", 7) AS m', *span_of(held))


def by_type(ask, file: str, held: dict) -> dict:
    """{(zip, month, type): records}. A type is the city's NIBRS group for an offense and its "Problem" for a call."""
    spec = FILES[file]
    return grouped(ask, file, f'"{spec["zip"]}" AS z, LEFT("{spec["date"]}", 7) AS m, "{TYPE_COLUMN[file]}" AS t', *span_of(held))


def reports(ask, held: dict) -> dict:
    """{(zip, month): police reports}. One report can list several offenses, and has one date."""
    return grouped(ask, "offenses", '"Zip_Code" AS z, LEFT("Report_Date", 7) AS m', *span_of(held), count='count(DISTINCT "Report_ID")')


def groups(ask, held: dict) -> dict:
    """{type of offense: the city's class for it}. A type the city puts in two classes stops the pull."""
    classes = {}
    for (group, against), _ in grouped(ask, "offenses", '"NIBRS_Group" AS g, "NIBRS_Crime_Against" AS a', *span_of(held)).items():
        classes.setdefault(group, set()).add(against)
    mixed = {group: sorted(found) for group, found in classes.items() if len(found) != 1}
    if mixed:
        raise PullError(f"these types of offense have more than one class in the city's file: {mixed}")
    return {group: found.pop() for group, found in classes.items()}


def areas(ask, held: dict) -> dict:
    """{(zip, month, service area): records}, the two files together. Only a five-digit zip with an area named is kept:
    that is what a zip's patrol area is read from (sazips/areas.py)."""
    found = {}
    for file in FILES:
        spec = FILES[file]
        select = f'"{spec["zip"]}" AS z, LEFT("{spec["date"]}", 7) AS m, "Service_Area" AS a'
        for (zip_code, month, area), n in grouped(ask, file, select, *span_of(held[file])).items():
            if len(zip_code) == 5 and zip_code.isdigit() and area:
                found[zip_code, month, area] = found.get((zip_code, month, area), 0) + n
    return found


def call_tables(ask, month: str) -> tuple:
    """One month's waits, outcomes and starts, with how many calls each counted."""
    year, number = months.split(month)
    start, end = datetime.date(year, number, 1), datetime.date(*months.split(months.shift(month, 1)), 1)
    waited, ended, started = waits.Waits(), outcomes.Outcomes(), starts.Starts()
    for (zip_code, kind, hour, seconds), n in grouped(ask, "calls", f'"Postal_Code" AS z, "Type" AS t, {HOUR} AS h, "Seconds" AS s', start, end).items():
        waited.add(zip_code, month, kind, int(hour), waits.seconds_of(seconds), n)
    for (zip_code, problem, how), n in grouped(ask, "calls", '"Postal_Code" AS z, "Problem" AS p, "Disposition_Type" AS e', start, end).items():
        ended.add(zip_code, month, problem, how, n)
    for (problem, by_officer), n in grouped(ask, "calls", f'"Problem" AS p, {BY_OFFICER} AS o', start, end).items():
        started.add(month, problem, n if int(by_officer) else 0, n)
    return waited, ended, started


def write(path: Path, header: list, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def total(path: Path, column: str = "count") -> int:
    with open(path, newline="") as handle:
        return sum(int(row[column]) for row in csv.DictReader(handle))


def month_totals(path: Path, column: str = "count") -> dict:
    found = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            found[row["month"]] = found.get(row["month"], 0) + int(row[column])
    return found


def checksum(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def today() -> str:
    """Today's date in San Antonio, which is the day a pull is dated by."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo(PLACE)).date().isoformat()
    except Exception:   # no time zone data on this machine: the date in UTC is at most a day ahead
        return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def pull(folder, ask, pulled: str | None = None, say=print) -> Path:
    """Pull a snapshot into `<folder>/<pulled>` and return that folder. `ask` is a Service's `ask`, or a stand-in for it.

    Raises PullError, and writes no manifest, if the tables do not agree with each other.
    """
    pulled = pulled or today()
    out = Path(folder) / pulled
    out.mkdir(parents=True, exist_ok=True)
    (out / MANIFEST).unlink(missing_ok=True)    # a snapshot has a manifest only once it is whole
    began = datetime.datetime.now(datetime.timezone.utc)

    held = {file: facts(ask, file) for file in FILES}
    for file in FILES:
        write(out / f"{file}.csv", ["zip", "month", "count"], sorted((z, m, n) for (z, m), n in by_month(ask, file, held[file]).items()))
        say(f"{file}: {held[file]['rows']:,} records, {held[file]['first']} to {held[file]['last']}")
    for file, name in (("offenses", "offense-types.csv"), ("calls", "call-kinds.csv")):
        write(out / name, ["zip", "month", "type", "count"], sorted((z, m, t, n) for (z, m, t), n in by_type(ask, file, held[file]).items()))
    write(out / "reports.csv", ["zip", "month", "reports"], sorted((z, m, n) for (z, m), n in reports(ask, held["offenses"]).items()))
    write(out / "offense-groups.csv", ["type", "against"], sorted(groups(ask, held["offenses"]).items()))
    write(out / "areas.csv", ["zip", "month", "area", "count"], sorted((z, m, a, n) for (z, m, a), n in areas(ask, held).items()))

    every = months.span(held["calls"]["first"][:7], held["calls"]["last"][:7])
    note = out / "calls" / HELD
    if note.exists() and json.loads(note.read_text(encoding="utf-8")) != held["calls"]:
        shutil.rmtree(out / "calls")    # the months written earlier today were read from a file that has changed since
        say("the calls file has changed since the earlier pull today: every month is asked for again")
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(json.dumps(held["calls"]) + "\n", encoding="utf-8")
    for month in every:
        part = out / "calls" / month
        if all((part / name).exists() for name in ("waits.csv", "outcomes.csv", "starts.csv")):
            continue    # written earlier today: a pull that was cut off picks up here
        waited, ended, started = call_tables(ask, month)
        fresh = out / "calls" / f".{month}"
        shutil.rmtree(fresh, ignore_errors=True)
        fresh.mkdir(parents=True)
        waits.save(waited, fresh / "waits.csv")
        outcomes.save(ended, fresh / "outcomes.csv")
        starts.save(started, fresh / "starts.csv")
        shutil.rmtree(part, ignore_errors=True)
        fresh.rename(part)
        say(f"{month}: {total(part / 'waits.csv'):,} calls")

    # Every way of counting a file must agree, and the file must hold what it held when the pull began.
    wrong = []
    for file in FILES:
        now = facts(ask, file)
        if now != held[file]:
            wrong.append(f"the {file} file held {held[file]} when the pull began and {now} when it ended")
    counted = {"offenses.csv": total(out / "offenses.csv"), "offense-types.csv": total(out / "offense-types.csv"),
               "calls.csv": total(out / "calls.csv"), "call-kinds.csv": total(out / "call-kinds.csv")}
    for name, file in (("offenses.csv", "offenses"), ("offense-types.csv", "offenses"), ("calls.csv", "calls"), ("call-kinds.csv", "calls")):
        if counted[name] != held[file]["rows"]:
            wrong.append(f"{name} counts {counted[name]:,} records and the {file} file holds {held[file]['rows']:,}")
    by_zip = month_totals(out / "calls.csv")
    for month in every:
        part = out / "calls" / month
        seen = {"waits.csv": total(part / "waits.csv"), "outcomes.csv": total(part / "outcomes.csv"), "starts.csv": total(part / "starts.csv", "calls")}
        if set(seen.values()) != {by_zip.get(month, 0)}:
            wrong.append(f"{month}: calls.csv counts {by_zip.get(month, 0):,} calls and its call tables count {seen}")
            shutil.rmtree(part)     # so the next pull asks for this month again
    if wrong:
        raise PullError("the tables do not agree, so the city's files changed while they were read. Pull again.\n  " + "\n  ".join(wrong))

    tables = sorted(path for path in out.rglob("*.csv"))
    manifest = {
        "pulled": pulled,
        "began": began.isoformat(timespec="seconds"), "ended": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "source": API,
        "files": {file: {"resource": FILES[file]["resource"], **held[file]} for file in FILES},
        "months": every,
        "tables": {path.relative_to(out).as_posix(): {"bytes": path.stat().st_size, "sha256": checksum(path)} for path in tables},
    }
    (out / MANIFEST).write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    say(f"{out}: {len(tables)} tables, {len(every)} months of calls")
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Pull every table an edition is built from into one dated folder.")
    parser.add_argument("folder", help="where snapshots are kept; the pull goes in a folder named for today")
    parser.add_argument("--date", help="the day to date the pull by, YYYY-MM-DD (default: today in San Antonio)")
    args = parser.parse_args(argv)
    service = Service()
    try:
        pull(args.folder, service.ask, args.date)
    except PullError as error:
        print(error, file=sys.stderr)
        return 2
    print(f"{service.asked} questions asked of the city's service")
    return 0


if __name__ == "__main__":
    sys.exit(main())
