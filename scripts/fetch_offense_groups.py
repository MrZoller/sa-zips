"""Fetch how the city classes each type of offense: against a person, against property, or against society.

    python scripts/fetch_offense_groups.py <out.csv>

Writes a CSV with the columns type and against: the city's NIBRS group and its "crime against". A brief's sentence
on how reported crime splits is read from it. The city gives every record its group and its class; this asks the
city's service to add them up and stops if any group has more than one class, since the split would then need
counts by class and not by type. These are 24 rows of the city's own labels. No record is fetched.
"""
import csv
import json
import sys
import urllib.request

API = "https://data.sanantonio.gov/api/3/action/datastore_search_sql"
OFFENSES = "f36bb931-8fb4-481c-83d9-a3589108bb20"


def main(out):
    query = f'SELECT "NIBRS_Group" AS g, "NIBRS_Crime_Against" AS a, count(*) AS n FROM "{OFFENSES}" GROUP BY 1, 2'
    request = urllib.request.Request(API, data=json.dumps({"sql": query}).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "sa-zips-explore/1"})
    with urllib.request.urlopen(request, timeout=300) as response:
        rows = json.load(response)["result"]["records"]
    classes = {}
    for row in rows:
        classes.setdefault(row["g"] or "", set()).add(row["a"] or "")
    mixed = {group: sorted(found) for group, found in classes.items() if len(found) != 1}
    if mixed:
        raise SystemExit(f"these types have more than one class in the city's file: {mixed}")
    with open(out, "w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["type", "against"])
        writer.writerows(sorted((group, found.pop()) for group, found in classes.items()))
    print(f"{out}: {len(classes)} types, from {sum(int(row['n']) for row in rows):,} records")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
