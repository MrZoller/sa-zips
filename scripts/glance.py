import sys, json, pandas as pd, numpy as np
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
df = pd.DataFrame(json.load(open(sys.argv[1])), columns=["zip","date"])
df["ym"] = pd.to_datetime(df["date"], errors="coerce").dt.to_period("M")
city = df.groupby("ym").size()
print("city monthly last 16:", city.tail(16).to_dict())
t = df.groupby(["zip","ym"]).size().unstack(fill_value=0)
months = sorted(t.columns)
def flags(latest, min_mean=30):
    out=[]
    for z,row in t.iterrows():
        base = row[[m for m in months if latest-12 <= m < latest]]
        if len(base) < 12: continue
        mu, sd = base.mean(), base.std()
        if mu < min_mean or sd == 0: continue
        cur = row[latest]; zs = (cur-mu)/sd
        hi = cur > base.max() and zs >= 2; lo = cur < base.min() and zs <= -2
        out.append((z, int(cur), round(mu,1), int(base.min()), int(base.max()), round(zs,2), "HIGH" if hi else ("LOW" if lo else "")))
    return pd.DataFrame(out, columns=["zip","cur","mean12","min12","max12","z","flag"])
latest = pd.Period("2026-10","M")
f = flags(latest)
print("\nzips evaluated:", len(f), "| HIGH:", (f.flag=="HIGH").sum(), "| LOW:", (f.flag=="LOW").sum())
print(f[f.flag!=""].sort_values("z").to_string())
print("\nbelow own prior-12 min (any z):", (f.cur < f.min12).sum(), " above own max:", (f.cur > f.max12).sum())
# backtest calibration
res=[]
for m in months:
    if m < pd.Period("2024-01","M"): continue
    g = flags(m); res.append((str(m), len(g), int((g.flag=="HIGH").sum()), int((g.flag=="LOW").sum())))
b = pd.DataFrame(res, columns=["month","zips","high","low"]); print("\n", b.to_string())
print("avg flags per month: high", round(b.high.mean(),2), "low", round(b.low.mean(),2), "| share of zip-months flagged %", round((b.high.sum()+b.low.sum())/b.zips.sum()*100,2))
