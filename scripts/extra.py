import sys, json, pandas as pd, numpy as np
df = pd.DataFrame(json.load(open(sys.argv[1])))
df["dt"] = pd.to_datetime(df["Response_Date"], errors="coerce")
df["sec"] = pd.to_numeric(df["Seconds"], errors="coerce")
df["ym"] = df["dt"].dt.to_period("M"); df["hour"]=df["dt"].dt.hour
latest = pd.Period("2026-10","M")
m = df.groupby("ym").size()
for prob in ["Fight","Accident Major"]:
    s = df[df["Problem"]==prob].groupby("ym").size().reindex(m.index, fill_value=0)
    base = s[(s.index >= latest-12) & (s.index < latest)]
    print(prob, "oct26", s[latest], "prior12:", base.tolist(), "mean", round(base.mean(),1), "min", base.min(), "max", base.max(), "all-time max", s.max(), "at", s.idxmax())
last12 = df[(df["ym"] > latest - 12) & (df["ym"] <= latest)]
ne = last12[(last12["sec"]>=4)&(last12["Type"]=="Non-Emergency")]
h = ne.groupby("hour")["sec"].agg(["size","median", lambda x: x.quantile(.9)])
h.columns=["n","p50","p90"]; h["p50m"]=(h["p50"]/60).round(1); h["p90m"]=(h["p90"]/60).round(1)
print(h[["n","p50m","p90m"]].to_string())
print("within 10 min share", round((ne["sec"]<=600).mean()*100,1), "within 30", round((ne["sec"]<=1800).mean()*100,1))
print("monthly last 25:", m.tail(25).tolist())
print("months:", [str(x) for x in m.tail(25).index])
# priority 2/3 urgent
u = last12[(last12["sec"]>=4)&(last12["Priority"].isin(["2","3"]))]
print("urgent p2-3 n", len(u), (u["sec"].quantile([.5,.9])/60).round(1).tolist())
# shots grouped outcomes
g = last12[last12["Problem"].isin(["Shot Fired/Heard"])]
print("timed share", round(len(last12[last12['sec']>=4])/len(last12)*100,1), "null share", round(last12['sec'].isna().mean()*100,1), "<4 share", round((last12['sec']<4).mean()*100,1))
print("service areas last12", last12["Service_Area"].value_counts().to_dict())
