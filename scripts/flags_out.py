import sys, json, pandas as pd
df = pd.DataFrame(json.load(open(sys.argv[1])), columns=["zip","date"])
df["ym"] = pd.to_datetime(df["date"], errors="coerce").dt.to_period("M")
t = df.groupby(["zip","ym"]).size().unstack(fill_value=0); months = sorted(t.columns)
latest = pd.Period("2026-10","M"); out={}
for z,row in t.iterrows():
    base = row[[m for m in months if latest-12 <= m < latest]]
    mu, sd = base.mean(), base.std()
    if mu < 30 or sd == 0: continue
    cur = int(row[latest]); zs = (cur-mu)/sd
    flag = "high" if (cur > base.max() and zs >= 2) else ("low" if (cur < base.min() and zs <= -2) else "")
    out[z] = {"cur": cur, "min": int(base.min()), "max": int(base.max()), "mean": round(float(mu),1), "z": round(float(zs),2), "flag": flag, "last12": int(row[[m for m in months if latest-12 < m <= latest]].sum())}
json.dump(out, open(sys.argv[2], "w")); print(len(out), [z for z in out if not z.isdigit()])
