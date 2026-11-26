"""Fetch counts by zip, month and type from the city's query service.

    python scripts/fetch_type_counts.py offenses data/types/offenses.csv
    python scripts/fetch_type_counts.py calls data/types/calls.csv

Writes a CSV with the columns zip, month, type and count. For offenses the type
is the city's NIBRS group; for calls it is the city's "Problem". These are
counts, not records, and they stay in data/, which git ignores.

The service returns at most 32,000 rows for one query, so the fetch goes one
month at a time. Its firewall refuses substr(); LEFT() passes.
"""
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sazips import months  # noqa: E402

API = "https://data.sanantonio.gov/api/3/action/datastore_search_sql"
FILES = {
    "offenses": ("f36bb931-8fb4-481c-83d9-a3589108bb20", "Zip_Code", "Report_Date", "NIBRS_Group"),
    "calls": ("9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5", "Postal_Code", "Response_Date", "Problem"),
}
ROW_LIMIT = 32000


def sql(query):
    request = urllib.request.Request(API, data=json.dumps({"sql": query}).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "sa-zips-explore/1"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                rows = json.load(response)["result"]["records"]
            if len(rows) >= ROW_LIMIT:
                raise SystemExit("a reply reached the row limit; split the query further")
            return rows
        except OSError:
            if attempt == 2:
                raise
            time.sleep(15)


def main(name, out):
    table, zip_col, date_col, type_col = FILES[name]
    span = sql(f'SELECT min("{date_col}") AS a, max("{date_col}") AS b FROM "{table}"')[0]
    first, last = span["a"][:7], span["b"][:7]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with open(out, "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["zip", "month", "type", "count"])
        for month in months.span(first, last):
            start, end = f"{month}-01", f"{months.shift(month, 1)}-01"
            rows = sql(f'SELECT "{zip_col}" AS z, "{type_col}" AS g, count(*) AS n FROM "{table}" '
                       f"WHERE \"{date_col}\" >= '{start}' AND \"{date_col}\" < '{end}' GROUP BY 1, 2")
            for row in sorted(rows, key=lambda r: (r["z"] or "", r["g"] or "")):
                writer.writerow([row["z"] or "", month, row["g"] or "", int(row["n"])])
                total += int(row["n"])
            print(month, len(rows), "rows", flush=True)
    print("records counted:", total)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
