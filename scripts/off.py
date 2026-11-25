import sys, json, pandas as pd, numpy as np
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
df = pd.DataFrame(json.load(open(sys.argv[1])))
df["d"] = pd.to_datetime(df["Report_Date"], errors="coerce"); df["ym"] = df["d"].dt.to_period("M")
print(df.shape, df["d"].min(), df["d"].max(), "reports", df["Report_ID"].nunique())
print(df["Service_Area"].value_counts().to_dict())
latest = pd.Period("2026-10","M")
m = df.groupby("ym").size()
print("monthly last 25:", m.tail(25).tolist())
p = m[(m.index >= latest-12) & (m.index < latest)]
print("Oct26", m[latest], "Oct25", m[latest-12], "yoy%", round((m[latest]/m[latest-12]-1)*100,1), "| prior12 mean", round(p.mean(),1), "sd", round(p.std(),1), "p10", np.percentile(p,10), "p90", np.percentile(p,90), "min", p.min(), "max", p.max())
l12 = df[(df["ym"] > latest-12) & (df["ym"] <= latest)]; p12 = df[(df["ym"] > latest-24) & (df["ym"] <= latest-12)]
print("last12", len(l12), "prior12", len(p12), "chg%", round((len(l12)/len(p12)-1)*100,1))
print("\ncrime against last12:", l12["NIBRS_Crime_Against"].value_counts().to_dict(), (l12["NIBRS_Crime_Against"].value_counts(normalize=True)*100).round(1).to_dict())
print("crime against Oct26:", df[df["ym"]==latest]["NIBRS_Crime_Against"].value_counts().to_dict())
rows=[]
for g, n in l12["NIBRS_Group"].value_counts().items():
    s = df[df["NIBRS_Group"]==g].groupby("ym").size().reindex(m.index, fill_value=0)
    base = s[(s.index >= latest-12) & (s.index < latest)]
    mu, sd = base.mean(), base.std()
    prev = len(p12[p12["NIBRS_Group"]==g])
    rows.append((g, n, prev, round((n/prev-1)*100) if prev else None, int(s[latest]), round(mu,1), int(base.min()), int(base.max()), round((s[latest]-mu)/sd,2) if sd>0 else None))
print("\n", pd.DataFrame(rows, columns=["group","last12","prior12","chg%","oct26","mean12","min12","max12","z"]).to_string())
rows=[]
for g, n in l12["NIBRS_Code_Name"].value_counts().head(25).items():
    s = df[df["NIBRS_Code_Name"]==g].groupby("ym").size().reindex(m.index, fill_value=0)
    base = s[(s.index >= latest-12) & (s.index < latest)]
    mu, sd = base.mean(), base.std(); prev = len(p12[p12["NIBRS_Code_Name"]==g])
    rows.append((g, n, prev, round((n/prev-1)*100) if prev else None, int(s[latest]), round(mu,1), int(base.min()), int(base.max()), round((s[latest]-mu)/sd,2) if sd>0 else None))
print("\n", pd.DataFrame(rows, columns=["code","last12","prior12","chg%","oct26","mean12","min12","max12","z"]).to_string())
# yearly totals
print("\nby year (Jan-Oct):", {y: len(df[(df["d"].dt.year==y)&(df["d"].dt.month<=10)]) for y in [2023,2024,2025,2026]})
