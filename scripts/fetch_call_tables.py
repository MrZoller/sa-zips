"""Fetch the three call tables from the city's query service.

    python scripts/fetch_call_tables.py 2025-11 2026-10 data/calls
    python scripts/fetch_call_tables.py 2025-11 2026-10 data/calls --zips 78213 78239

Writes three files in the folder given, for the months from the first to the
last, both included. The first two hold every zip unless some are named. The
third is always for the whole city:

    waits.csv     zip, month, type, hour, seconds, count   (sazips/waits.py)
    outcomes.csv  zip, month, type, outcome, count         (sazips/outcomes.py)
    starts.csv    month, type, by_officer, calls           (sazips/starts.py)

All are counts the city's service adds up itself. No record is fetched, and
the files stay in data/, which git ignores.

The service returns at most 32,000 rows for one query. A month of waits for
the whole city is more than that, so a span of days that reaches the limit is
split in two and asked again. Its firewall refuses substr(); LEFT() and
RIGHT() pass.
"""
import argparse
import csv
import datetime
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sazips import months, outcomes, starts, waits  # noqa: E402

API = "https://data.sanantonio.gov/api/3/action/datastore_search_sql"
CALLS = "9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5"
ROW_LIMIT = 32000
ZIP = re.compile(r"^\d{5}$")
# The stamp reads "2026-10-14 13:05:22.000", so the hour is the first two of its last twelve characters.
HOUR = 'LEFT(RIGHT("Response_Date", 12), 2)'
# The file writes a wait as text, "0.0". Under 4 seconds an officer started the call (sazips/waits.py).
BY_OFFICER = "CASE WHEN \"Seconds\" IN ('0.0', '1.0', '2.0', '3.0') THEN 1 ELSE 0 END"
asked = 0


def sql(query):
    """The rows of one reply, or None when the reply reached the row limit and may be cut short."""
    global asked
    request = urllib.request.Request(API, data=json.dumps({"sql": query}).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "sa-zips-explore/1"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                rows = json.load(response)["result"]["records"]
            asked += 1
            return None if len(rows) >= ROW_LIMIT else rows
        except OSError:
            if attempt == 2:
                raise
            time.sleep(15)


def grouped(select, start, end, where):
    """One grouped query over the days from `start` up to `end`, split in two for as long as a reply is too long."""
    rows = sql(f'SELECT {select}, count(*) AS n FROM "{CALLS}" '
               f"WHERE \"Response_Date\" >= '{start}' AND \"Response_Date\" < '{end}'{where} GROUP BY {group_by(select)}")
    if rows is not None:
        return rows
    days = (end - start).days
    if days < 2:
        raise SystemExit(f"one day, {start}, reaches the row limit; this query needs another way to be split")
    middle = start + datetime.timedelta(days=days // 2)
    return grouped(select, start, middle, where) + grouped(select, middle, end, where)


def group_by(select):
    return ", ".join(str(n) for n in range(1, select.count(" AS ") + 1))


def main():
    parser = argparse.ArgumentParser(description="Fetch the three call tables from the city's query service.")
    parser.add_argument("first", help="the first month, YYYY-MM")
    parser.add_argument("last", help="the last month, YYYY-MM")
    parser.add_argument("out", help="the folder to write waits.csv, outcomes.csv and starts.csv in")
    parser.add_argument("--zips", nargs="+", help="only these zips; without it, every zip and the calls with none")
    args = parser.parse_args()
    if args.zips and not all(ZIP.match(z) for z in args.zips):
        raise SystemExit("a zip is five digits")
    where = " AND \"Postal_Code\" IN (%s)" % ", ".join(f"'{z}'" for z in args.zips) if args.zips else ""

    waited, ended, started, calls = waits.Waits(), outcomes.Outcomes(), starts.Starts(), 0
    for month in months.span(args.first, args.last):
        year, number = months.split(month)
        start, end = datetime.date(year, number, 1), datetime.date(*months.split(months.shift(month, 1)), 1)
        rows = grouped(f'"Postal_Code" AS z, "Type" AS t, {HOUR} AS h, "Seconds" AS s', start, end, where)
        for row in rows:
            waited.add(row["z"] or "", month, row["t"], int(row["h"]), waits.seconds_of(row["s"]), int(row["n"]))
        in_waits = sum(int(row["n"]) for row in rows)
        rows = grouped('"Postal_Code" AS z, "Problem" AS p, "Disposition_Type" AS e', start, end, where)
        for row in rows:
            ended.add(row["z"] or "", month, row["p"] or "", row["e"] or "", int(row["n"]))
        in_outcomes = sum(int(row["n"]) for row in rows)
        if in_waits != in_outcomes:
            raise SystemExit(f"{month}: the two tables count {in_waits} and {in_outcomes} calls; the file changed between queries, so start again")
        for row in grouped(f'"Problem" AS p, {BY_OFFICER} AS o', start, end, ""):
            started.add(month, row["p"] or "", int(row["n"]) if int(row["o"]) else 0, int(row["n"]))
        calls += in_waits
        print(month, in_waits, "calls", flush=True)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    waits.save(waited, out / "waits.csv")
    outcomes.save(ended, out / "outcomes.csv")
    starts.save(started, out / "starts.csv")
    for name in ("waits.csv", "outcomes.csv", "starts.csv"):
        with open(out / name, newline="") as handle:
            print(name, sum(1 for _ in csv.reader(handle)) - 1, "rows")
    print("calls counted:", calls, "in", asked, "queries")


if __name__ == "__main__":
    main()
