import json, sys, warnings
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
d = json.load(open('data/off/off_all.json'))
df = pd.DataFrame(d, columns=['zip', 'date']); df['m'] = pd.to_datetime(df['date']).dt.to_period('M')
months = pd.period_range('2023-01', '2026-10', freq='M')
city = df.groupby('m').size().reindex(months, fill_value=0).astype(float)
t = df.groupby(['zip', 'm']).size().unstack(fill_value=0).reindex(columns=months, fill_value=0)
t = t[[str(z).startswith('78') and len(str(z)) == 5 for z in t.index]].astype(float)
days = pd.Series([m.days_in_month for m in months], index=months, dtype=float)
series = {'count': t, 'perday': t.div(days, axis=1), 'share': t.div(city, axis=1)}
cityser = {'count': city, 'perday': city / days}
targets = pd.period_range('2024-01', '2026-10', freq='M')
def judge(prior, cur, k):
    lo, hi, mu, sd = prior.min(), prior.max(), prior.mean(), prior.std()
    if cur > hi: return 'high' if cur >= mu + k * sd else 'just above'
    if cur < lo: return 'low' if cur <= mu - k * sd else 'just below'
    return 'inside'
rows = []
for target in targets:
    pc = t.loc[:, target - 12:target - 1]
    judged = pc.index[pc.mean(axis=1) >= 30]
    for v, S in series.items():
        for z in judged:
            prior = S.loc[z, target - 12:target - 1]; cur = S.loc[z, target]
            for k in (2.0, 2.5, 3.0):
                rows.append((str(target), v, k, z, judge(prior, cur, k)))
R = pd.DataFrame(rows, columns=['month', 'variant', 'k', 'zip', 'status'])
R.to_pickle('work/flagtest/results.pkl')
crow = []
for target in targets:
    for v, S in cityser.items():
        crow.append((str(target), v, judge(S[target - 12:target - 1], S[target], 2.0)))
C = pd.DataFrame(crow, columns=['month', 'variant', 'status']); C.to_pickle('work/flagtest/city.pkl')
print('judged zips per month: min', R[(R.variant == 'count') & (R.k == 2)].groupby('month').size().min(), 'max', R[(R.variant == 'count') & (R.k == 2)].groupby('month').size().max())
for window, sel in (('22 months, Jan 2025 to Oct 2026', R.month >= '2025-01'), ('34 months, Jan 2024 to Oct 2026', R.month >= '2024-01')):
    print('\n=====', window)
    for v in ('count', 'perday', 'share'):
        for k in (2.0, 2.5, 3.0):
            q = R[sel & (R.variant == v) & (R.k == k)]
            n = q.month.nunique(); hi = (q.status == 'high').sum(); lo = (q.status == 'low').sum()
            per = q[q.status.isin(['high', 'low'])].groupby('month').size().reindex(sorted(q.month.unique()), fill_value=0)
            print(f"{v:7s} k={k}: high {hi:3d}  low {lo:3d}  total {hi+lo:3d}  per month {(hi+lo)/n:4.1f}  worst month {per.idxmax()} ({per.max()})  months with 8+ flags {(per >= 8).sum()}  months with 0 flags {(per == 0).sum()}")
q = R[(R.k == 2) & (R.month >= '2025-01')]
tab = q[q.status.isin(['high', 'low'])].groupby(['month', 'variant', 'status']).size().unstack(['variant', 'status'], fill_value=0).reindex(sorted(q.month.unique()), fill_value=0)
print('\nflags by month, k=2'); print(tab.to_string())
print('\ncity total by month:'); print(C.pivot(index='month', columns='variant', values='status').loc['2025-01':].to_string())
