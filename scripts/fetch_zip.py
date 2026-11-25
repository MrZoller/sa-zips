import sys, json, urllib.request, urllib.parse, os, ssl
out_dir, zipc = sys.argv[1], sys.argv[2]
rid = "9cb17985-ac16-49a6-ad69-6fe5ad8f2bf5"
base = "https://data.sanantonio.gov/api/3/action/datastore_search"
rows, offset, limit = [], 0, 32000
while True:
    q = urllib.parse.urlencode({"resource_id": rid, "filters": json.dumps({"Postal_Code": zipc}), "limit": limit, "offset": offset})
    with urllib.request.urlopen(base + "?" + q, timeout=120) as r:
        d = json.load(r)
    recs = d["result"]["records"]
    rows.extend(recs)
    print("got", len(recs), "total", len(rows), "of", d["result"].get("total"), flush=True)
    if len(recs) < limit:
        break
    offset += limit
with open(os.path.join(out_dir, f"cfs_{zipc}.json"), "w") as f:
    json.dump(rows, f)
