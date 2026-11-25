import sys, json, urllib.request, urllib.parse, os
out_path, rid, field, val = sys.argv[1:5]
base = "https://data.sanantonio.gov/api/3/action/datastore_search"
rows, offset, limit = [], 0, 32000
while True:
    q = urllib.parse.urlencode({"resource_id": rid, "filters": json.dumps({field: val}), "limit": limit, "offset": offset})
    with urllib.request.urlopen(base + "?" + q, timeout=120) as r:
        d = json.load(r)
    recs = d["result"]["records"]; rows.extend(recs)
    print("got", len(recs), "total", len(rows), "of", d["result"].get("total"), flush=True)
    if len(recs) < limit: break
    offset += limit
json.dump(rows, open(out_path, "w"))
