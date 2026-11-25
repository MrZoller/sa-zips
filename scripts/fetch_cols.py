import sys, json, urllib.request, urllib.parse
out_path, rid, fields = sys.argv[1:4]
base = "https://data.sanantonio.gov/api/3/action/datastore_search"
rows, offset, limit = [], 0, 32000
while True:
    q = urllib.parse.urlencode({"resource_id": rid, "fields": fields, "limit": limit, "offset": offset, "records_format": "lists", "include_total": "false"})
    with urllib.request.urlopen(base + "?" + q, timeout=180) as r:
        d = json.load(r)
    recs = d["result"]["records"]; rows.extend(recs)
    if len(recs) < limit: break
    offset += limit
print("rows", len(rows))
json.dump(rows, open(out_path, "w"))
