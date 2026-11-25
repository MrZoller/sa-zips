import sys, json, urllib.request, urllib.parse
base="https://data.sanantonio.gov/api/3/action/"
def get(u):
    with urllib.request.urlopen(u, timeout=90) as r: return json.load(r)
ps = get(base+"package_search?rows=300")["result"]["results"]
want = ["SAPD Offenses","SAPD Arrests","Fire Department Calls for Service","311 Service Calls","Good Neighbor Engagement Events","Fire Department Arson Investigations"]
for p in ps:
    if p["title"] in want:
        for r in p["resources"]:
            if r.get("datastore_active"):
                d = get(base+"datastore_search?"+urllib.parse.urlencode({"resource_id": r["id"], "limit": 1}))["result"]
                print("\n==", p["title"], "|", r["name"], "| rows", d.get("total"), "| id", r["id"])
                rec = d["records"][0] if d["records"] else {}
                for f in d["fields"]:
                    if f["id"]=="_id": continue
                    v = str(rec.get(f["id"]))[:40]
                    print("  ", f["id"], "=", v)
