import sys, json, pandas as pd, numpy as np
latest = pd.Period("2026-10", "M")
def stats(s, label):
    s = s.reindex(pd.period_range(latest-24, latest, freq="M"), fill_value=0)
    base = s[(s.index >= latest-12) & (s.index < latest)]
    cur = int(s[latest]); mu, sd = base.mean(), base.std()
    z = (cur-mu)/sd if sd > 0 else float('nan')
    lo, hi = int(base.min()), int(base.max())
    outside = cur < lo or cur > hi
    flag = outside and abs(z) >= 2
    state = ("unusually " + ("high" if cur > hi else "low")) if flag else (("just " + ("above" if cur > hi else "below")) if outside else "inside")
    print(f"{label:34s} cur={cur:5d} range={lo}-{hi} mean={mu:.1f} sd={sd:.1f} z={z:+.2f} -> {state}")
    return s, lo, hi
# offenses
off = pd.DataFrame(json.load(open(sys.argv[1])))
off["ym"] = pd.to_datetime(off["Report_Date"], errors="coerce").dt.to_period("M")
so, olo, ohi = stats(off.groupby("ym").size(), "offenses")
print("offense series last 25:", list(so.values))
print("min of prior 24 months:", int(so[:-1].min()), "month", so[:-1].idxmin(), "| Oct25:", int(so[latest-12]), "yoy", round((so[latest]/so[latest-12]-1)*100,1))
# calls
cfs = pd.DataFrame(json.load(open(sys.argv[2])))
cfs["ym"] = pd.to_datetime(cfs["Response_Date"], errors="coerce").dt.to_period("M")
sc, clo, chi = stats(cfs.groupby("ym").size(), "calls")
print("call series last 25:", list(sc.values))
print("p10/p90 prior12:", np.percentile(sc[(sc.index>=latest-12)&(sc.index<latest)],[10,90]))
groups = {
 "Fights": ["Fight"],
 "Major crashes": ["Accident Major"],
 "Gunfire calls": ["Shot Fired/Heard","Shots Fired Just Occurred","Shooting In Progress","Disturbance (Gun Involved)"],
 "Vehicle theft, break-ins": ["Theft of Vehicle","Burglary Vehicle","Theft of Vehicle In Progress","Burglary Vehicle In Progres","Burglary Vehicle In Progress"],
 "Burglary": ["Burglary","Burglary (In Progress)"],
 "Theft and shoplifting": ["Theft","Theft In Progress","Shoplifting","Shoplifting In Progress"],
 "Loud music and noise": ["Disturbance Loud Music","Disturbance Fireworks"],
}
print()
for g, probs in groups.items():
    stats(cfs[cfs["Problem"].isin(probs)].groupby("ym").size(), g)
print("\nall individual problems with mean>=5 that are outside range:")
for prob in cfs["Problem"].dropna().unique():
    s = cfs[cfs["Problem"]==prob].groupby("ym").size().reindex(pd.period_range(latest-24, latest, freq="M"), fill_value=0)
    base = s[(s.index >= latest-12) & (s.index < latest)]
    cur = s[latest]
    if base.mean() >= 5 and (cur < base.min() or cur > base.max()):
        sd = base.std(); z = (cur-base.mean())/sd if sd>0 else float('nan')
        print(f"  {prob:32s} cur={cur} range={base.min()}-{base.max()} mean={base.mean():.1f} z={z:+.2f} {'FLAG' if abs(z)>=2 else 'near'}")
# chart scales from existing bar heights
oh=[114,119,114,97,88,114,108,97,118,114,106,94,113,119,96,91,84,98,118,104,104,94,95,93,79]
ch=[115,117,119,98,90,110,102,103,98,98,94,98,105,97,96,93,90,89,88,96,93,87,85,80,87]
ko=np.dot(oh,so.values)/np.dot(so.values,so.values); kc=np.dot(ch,sc.values)/np.dot(sc.values,sc.values)
print("\noffense k",ko,"recomputed heights match:",[round(v*ko) for v in so.values]==oh)
print("  band bottom",round(olo*ko),"top",round(ohi*ko),"height",round(ohi*ko)-round(olo*ko))
print("calls k",kc,"recomputed heights match:",[round(v*kc) for v in sc.values]==ch)
print("  band bottom",round(clo*kc),"top",round(chi*kc),"height",round(chi*kc)-round(clo*kc))
