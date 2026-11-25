import sys, json, pandas as pd, numpy as np
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 300)
df = pd.DataFrame(json.load(open(sys.argv[1])))
df["dt"] = pd.to_datetime(df["Response_Date"], errors="coerce")
df["sec"] = pd.to_numeric(df["Seconds"], errors="coerce")
df["ym"] = df["dt"].dt.to_period("M")
df["hour"] = df["dt"].dt.hour
latest = pd.Period("2026-10", "M")
last12 = df[(df["ym"] > latest - 12) & (df["ym"] <= latest)]
prior12 = df[(df["ym"] >= latest - 12) & (df["ym"] < latest)]
m = df.groupby("ym").size()
print("Oct26", m[latest], "Oct25", m[latest-12], "yoy %", round((m[latest]/m[latest-12]-1)*100,1))
p = m[(m.index >= latest-12) & (m.index < latest)]
print("prior12 mean", round(p.mean()), "sd", round(p.std()), "p10", np.percentile(p,10), "p90", np.percentile(p,90), "min", p.min(), "max", p.max())
print("last12 total", len(last12), "prev12 total", len(df[(df["ym"] > latest-24) & (df["ym"] <= latest-12)]))

# category z-scores
groups = {
 "Shots fired or heard": ["Shot Fired/Heard","Shots Fired Just Occurred","Shooting In Progress","Disturbance (Gun Involved)"],
 "Vehicle theft and break-ins": ["Theft of Vehicle","Burglary Vehicle","Theft of Vehicle In Progress","Burglary Vehicle In Progres","Burglary Vehicle In Progress"],
 "Burglary": ["Burglary","Burglary (In Progress)"],
 "Burglar alarms": ["Burglary Alarm"],
 "Theft and shoplifting": ["Theft","Theft In Progress","Shoplifting","Shoplifting In Progress"],
 "Crashes": ["Accident Minor","Accident Major","Accident Private Property"],
 "Loud music and noise": ["Disturbance Loud Music","Disturbance Fireworks"],
 "Disturbances": ["Disturbance","Disturbance Family","Disturbance Neighbor","Fight"],
 "Assault": ["Assault In Progress","Assault"],
 "Suspicious person or vehicle": ["Suspicious Person","Suspicious Vehicle","Prowler"],
 "911 hang-ups": ["911 Hang Up"],
}
print("\nproblems containing Vehicle/Burglary:", sorted([x for x in df["Problem"].dropna().unique() if "Veh" in x or "Burg" in x]))
rows=[]
for g, probs in groups.items():
    s = df[df["Problem"].isin(probs)].groupby("ym").size().reindex(m.index, fill_value=0)
    base = s[(s.index >= latest-12) & (s.index < latest)]
    cur = s[latest]; mu, sd = base.mean(), base.std()
    rows.append((g, int(cur), round(mu,1), round(sd,1), round((cur-mu)/sd,2) if sd>0 else None, int(s[latest-12]), int(base.min()), int(base.max())))
print(pd.DataFrame(rows, columns=["group","oct26","mean12","sd12","z","oct25","min12","max12"]).to_string())

# individual problems z
rows=[]
for prob, cnt in df["Problem"].value_counts().head(45).items():
    s = df[df["Problem"]==prob].groupby("ym").size().reindex(m.index, fill_value=0)
    base = s[(s.index >= latest-12) & (s.index < latest)]
    cur=s[latest]; mu, sd = base.mean(), base.std()
    rows.append((prob,int(cur),round(mu,1),round(sd,1), round((cur-mu)/sd,2) if sd>0 else None))
print("\n", pd.DataFrame(rows, columns=["problem","oct26","mean12","sd12","z"]).sort_values("z").to_string())

# wait times
def fmt(s): 
    s=int(round(s)); return f"{s//60}:{s%60:02d}"
w = last12[(last12["sec"]>=4)]
print("\nlast12 with times:", len(w), "of", len(last12))
for t, g in w.groupby("Type"):
    q = g["sec"].quantile([.5,.75,.9,.95])
    print(t, len(g), [fmt(x) for x in q], "share>30min", round((g["sec"]>1800).mean()*100,1), "share>60min", round((g["sec"]>3600).mean()*100,1))
print("\nby priority:")
for t, g in w.groupby("Priority"):
    q = g["sec"].quantile([.5,.9]); print(t, len(g), [fmt(x) for x in q])
ne = w[w["Type"]=="Non-Emergency"]
bands = pd.cut(ne["hour"], [-1,5,11,17,23], labels=["12a-6a","6a-12p","12p-6p","6p-12a"])
print("\nnon-emerg by band:")
for b, g in ne.groupby(bands, observed=True):
    q = g["sec"].quantile([.5,.9]); print(b, len(g), [fmt(x) for x in q])
print("\nnon-emerg by hour p50:")
print(ne.groupby("hour")["sec"].median().apply(fmt).to_string())
print("\nnon-emerg by weekday:")
for b, g in ne.groupby("Weekday"):
    q = g["sec"].quantile([.5,.9]); print(b, len(g), [fmt(x) for x in q])
# month trend of non-emergency median
print("\nmonthly non-emerg median (last 24):")
x = df[(df["sec"]>=4)&(df["Type"]=="Non-Emergency")].groupby("ym")["sec"].median()
print(x.tail(24).apply(fmt).to_string())
em = df[(df["sec"]>=4)&(df["Type"]=="Emergency")]
print("\nemergency all-time n", len(em), [fmt(v) for v in em["sec"].quantile([.5,.9])])

# outcomes
print("\nDisposition_Type last12 share:\n", (last12["Disposition_Type"].value_counts(normalize=True)*100).round(1))
print("\nDisposition_Groups last12:\n", last12["Disposition_Groups"].value_counts().head(25))
for prob in ["Burglary Alarm","Shot Fired/Heard","911 Hang Up","Disturbance","Disturbance Loud Music","Theft of Vehicle","Burglary Vehicle","Suspicious Person","Welfare Check","Theft","Burglary","Assault In Progress","Accident Minor","Shoplifting"]:
    g = last12[last12["Problem"]==prob]
    vc = (g["Disposition_Groups"].value_counts(normalize=True)*100).round(1).head(5)
    dt = (g["Disposition_Type"].value_counts(normalize=True)*100).round(1)
    print(f"\n{prob} (n={len(g)}): types {dt.to_dict()} | groups {vc.to_dict()}")
print("\ntop problems last12:\n", last12["Problem"].value_counts().head(20))
