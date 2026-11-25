import json, math, sys, warnings
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
d = json.load(open('data/off/off_all.json'))
df = pd.DataFrame(d, columns=['zip', 'date']); df['m'] = pd.to_datetime(df['date']).dt.to_period('M')
months = pd.period_range('2023-01', '2026-10', freq='M'); days = pd.Series([m.days_in_month for m in months], index=months, dtype=float)
zs = sorted(z for z in df.zip.dropna().unique() if str(z).startswith('78') and len(str(z)) == 5)
C = {z: df[df.zip == z].groupby('m').size().reindex(months, fill_value=0).astype(float) for z in zs}
C['city'] = df.groupby('m').size().reindex(months, fill_value=0).astype(float)
up = lambda x: int(math.ceil(round(x, 6))); dn = lambda x: int(math.floor(round(x, 6)))
def judge(c, t):
    r = c / days; b = r[t - 13:t - 2]; lo, hi, mu, sd = b.min(), b.max(), b.mean(), b.std()
    def one(m):
        side = 'above' if r[m] > hi else 'below' if r[m] < lo else 'inside'
        return side, bool((side == 'above' and r[m] >= mu + 2 * sd) or (side == 'below' and r[m] <= mu - 2 * sd))
    (ts, tst), (ps, pst) = one(t), one(t - 1)
    few = c[t - 13:t - 2].mean() < 30
    st = 'few' if few else 'high' if ts == ps == 'above' and tst and pst else 'low' if ts == ps == 'below' and tst and pst else ts
    return dict(status=st, count=int(c[t]), range=[up(lo * days[t]), dn(hi * days[t])], last_side=ps, strong=tst, yoy=round((c[t] / c[t - 12] - 1) * 100, 1), last_year=int(c[t - 12]))
rows = []
for t in pd.period_range('2025-01', '2026-10', freq='M'):
    J = {z: judge(C[z], t) for z in zs}; cj = judge(C['city'], t)
    st = pd.Series([j['status'] for j in J.values()]).value_counts()
    rows.append((str(t), int(st.get('high', 0)), int(st.get('low', 0)), int(st.get('above', 0)), int(st.get('below', 0)), int(st.get('inside', 0)), int(st.get('few', 0)), cj['status'], cj['count'], cj['yoy']))
R = pd.DataFrame(rows, columns=['month', 'high', 'low', 'above', 'below', 'inside', 'few', 'city', 'city_count', 'city_yoy']); print(R.to_string(index=False))
if len(sys.argv) > 1:
    t = pd.Period(sys.argv[1], 'M'); J = {z: judge(C[z], t) for z in zs}; P = {z: judge(C[z], t - 1) for z in zs}; cj = judge(C['city'], t)
    print('\n==', t, 'city', cj)
    out = dict(month=str(t), city=cj, judged=sum(1 for j in J.values() if j['status'] != 'few'), outside=[], back=[], flags={z: {'flag': ''} for z in zs}, dots=[])
    for z, j in J.items():
        if j['status'] in ('above', 'below'): out['outside'].append(dict(zip=z, **j)); out['dots'].append(z); print('  outside', z, j)
        if P[z]['status'] in ('high', 'low'): out['back'].append(dict(zip=z, was=P[z]['status'], now=j['status'], count=j['count'], range=j['range'])); print('  flagged last month', z, P[z]['status'], '->', j['status'], j['count'], j['range'])
    json.dump(out, open('work/flagtest/quiet.json', 'w'))
