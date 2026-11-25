import json, warnings
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
rng = np.random.default_rng(7)
# 1. pure-noise benchmark: 12 earlier months and one new month, nothing going on
def rate(draw, k, n=400000):
    x = draw((n, 13)); prior, cur = x[:, :12], x[:, 12]
    mu, sd = prior.mean(1), prior.std(1, ddof=1)
    hi = (cur > prior.max(1)) & (cur >= mu + k * sd); lo = (cur < prior.min(1)) & (cur <= mu - k * sd)
    return hi.mean(), lo.mean()
print('pure noise, chance that one zip is flagged in one month (high, low) and expected flags among 51 zips:')
for name, draw in (('normal', lambda s: rng.normal(0, 1, s)), ('poisson mean 60', lambda s: rng.poisson(60, s).astype(float)), ('poisson mean 250', lambda s: rng.poisson(250, s).astype(float))):
    for k in (2.0, 2.5, 3.0):
        h, l = rate(draw, k); print(f"  {name:17s} k={k}: high {h:.4f} low {l:.4f}  both {h+l:.4f}  -> {51*(h+l):.2f} of 51 a month")
R = pd.read_pickle('work/flagtest/results.pkl')
# 2. shuffle test on the real per-day rates: same numbers for each zip, months in random order
d = json.load(open('data/off/off_all.json'))
df = pd.DataFrame(d, columns=['zip', 'date']); df['m'] = pd.to_datetime(df['date']).dt.to_period('M')
months = pd.period_range('2023-01', '2026-10', freq='M')
t = df.groupby(['zip', 'm']).size().unstack(fill_value=0).reindex(columns=months, fill_value=0)
t = t[[str(z).startswith('78') and len(str(z)) == 5 for z in t.index]].astype(float)
days = np.array([m.days_in_month for m in months], dtype=float)
big = t[t.mean(axis=1) >= 30]; X = (big.values / days)
def count_flags(X, k, start=24):
    hi = lo = 0
    for j in range(start, X.shape[1]):
        prior = X[:, j-12:j]; cur = X[:, j]; mu, sd = prior.mean(1), prior.std(1, ddof=1)
        hi += ((cur > prior.max(1)) & (cur >= mu + k * sd)).sum(); lo += ((cur < prior.min(1)) & (cur <= mu - k * sd)).sum()
    return hi, lo
print('\nper-day rates, Jan 2025 to Oct 2026, %d zips: real order vs the same months shuffled (average of 300 shuffles)' % len(big))
for k in (2.0, 2.5, 3.0):
    real = count_flags(X, k); sh = np.array([count_flags(rng.permuted(X, axis=1), k) for _ in range(300)])
    print(f"  k={k}: real high {real[0]} low {real[1]} total {sum(real)} | shuffled high {sh[:,0].mean():.1f} low {sh[:,1].mean():.1f} total {sh.sum(1).mean():.1f} (5th to 95th pct {np.percentile(sh.sum(1),5):.0f} to {np.percentile(sh.sum(1),95):.0f})")
# 3. do flags persist? after a high or low flag, where does the next month land against the same 12 months
P = pd.DataFrame(X, index=big.index, columns=[str(m) for m in months])
res = {'high': [], 'low': [], 'none': []}
for j in range(24, X.shape[1] - 1):
    prior = X[:, j-12:j]; cur = X[:, j]; nxt = X[:, j+1]; mu, sd = prior.mean(1), prior.std(1, ddof=1)
    z_next = (nxt - mu) / sd
    hi = (cur > prior.max(1)) & (cur >= mu + 2 * sd); lo = (cur < prior.min(1)) & (cur <= mu - 2 * sd)
    res['high'] += list(z_next[hi]); res['low'] += list(z_next[lo]); res['none'] += list(z_next[~hi & ~lo])
for k2, v in res.items():
    v = np.array(v); print(f"  after '{k2}' (n={len(v)}): next month averages {v.mean():+.2f} SD from the earlier average; still above +1 SD {np.mean(v > 1):.0%}; still below -1 SD {np.mean(v < -1):.0%}")
# 4. October 2026 under each version
q = R[(R.month == '2026-10') & (R.k == 2)]
for v in ('count', 'perday', 'share'):
    s = q[q.variant == v]; print(v, 'Oct 2026 high:', sorted(s[s.status == 'high'].zip), 'low:', sorted(s[s.status == 'low'].zip), '| 78213:', s[s.zip == '78213'].status.iloc[0], '| judged', len(s))
