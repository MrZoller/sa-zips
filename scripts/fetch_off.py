import sys, json, urllib.request, urllib.parse, os
out_dir = sys.argv[1]
rid = "f36bb931-8fb4-481c-83d9-a3589108bb20"; base = "https://data.sanantonio.gov/api/3/action/datastore_search"
for zipc in sys.argv[2:]:
    rows, offset, limit = [], 0, 32000
    while True:
        q = urllib.parse.urlencode({"resource_id": rid, "filters": json.dumps({"Zip_Code": zipc}), "limit": limit, "offset": offset})
        with urllib.request.urlopen(base + "?" + q, timeout=180) as r: d = json.load(r)
        recs = d["result"]["records"]; rows.extend(recs)
        if len(recs) < limit: break
        offset += limit
    json.dump(rows, open(os.path.join(out_dir, "off_%s.json" % zipc), "w")); print(zipc, len(rows), "of", d["result"].get("total"), flush=True)
