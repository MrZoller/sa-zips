import json, warnings
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
rng = np.random.default_rng(11)
d = json.load(open('data/off/off_all.json'))
df = pd.DataFrame(d, columns=['zip', 'date']); df['m'] = pd.to_datetime(df['date']).dt.to_period('M')
months = pd.period_range('2023-01', '2026-10', freq='M'); ML = [str(m) for m in months]
cityc = df.groupby('m').size().reindex(months, fill_value=0).values.astype(float)
t = df.groupby(['zip', 'm']).size().unstack(fill_value=0).reindex(columns=months, fill_value=0)
t = t[[str(z).startswith('78') and len(str(z)) == 5 for z in t.index]].astype(float)
zips = np.array(t.index); CNT = t.values; days = np.array([m.days_in_month for m in months], dtype=float)
PD = CNT / days; SH = CNT / cityc; CITY = cityc / days
J0, J1 = ML.index('2025-01'), len(ML) - 1          # 22 target months
def base(S, lo, hi):                                # stats of S[:, lo:hi]
    b = S[:, lo:hi]; return b.min(1), b.max(1), b.mean(1), b.std(1, ddof=1)
def single(S, j, k):
    mn, mx, mu, sd = base(S, j - 12, j); cur = S[:, j]
    return np.where((cur > mx) & (cur >= mu + k * sd), 1, np.where((cur < mn) & (cur <= mu - k * sd), -1, 0)), (j - 12, j)
def two(S, j, k):                                   # this month and last month, both against the 12 months before the pair
    mn, mx, mu, sd = base(S, j - 13, j - 1); a, b = S[:, j - 1], S[:, j]
    hi = (a > mx) & (b > mx) & (a >= mu + k * sd) & (b >= mu + k * sd); lo = (a < mn) & (b < mn) & (a <= mu - k * sd) & (b <= mu - k * sd)
    return np.where(hi, 1, np.where(lo, -1, 0)), (j - 13, j - 1)
def city_flag(j):
    f, _ = single(CITY[None, :], j, 2.0); return int(f[0])
def judged(j): return CNT[:, j - 12:j].mean(1) >= 30
def run(name, pick):
    """pick(j) -> (series matrix, rule function, k)"""
    hi = lo = 0; per = []; pers = {1: [], -1: []}; oct_ = None
    for j in range(J0, J1 + 1):
        S, rule, k = pick(j); f, (b0, b1) = rule(S, j, k); f = np.where(judged(j), f, 0)
        hi += (f == 1).sum(); lo += (f == -1).sum(); per.append(int((f != 0).sum()))
        if j < J1:
            mn, mx, mu, sd = base(S, b0, b1); z = (S[:, j + 1] - mu) / sd
            for dirn in (1, -1): pers[dirn] += list(dirn * z[f == dirn] > 1)
        if j == J1: oct_ = (sorted(zips[f == 1]), sorted(zips[f == -1]))
    per = np.array(per); n = len(per)
    p_hi = np.mean(pers[1]) if pers[1] else float('nan'); p_lo = np.mean(pers[-1]) if pers[-1] else float('nan')
    allp = pers[1] + pers[-1]
    return dict(name=name, high=int(hi), low=int(lo), per_month=round((hi + lo) / n, 2), zero_months=int((per == 0).sum()), months_1_3=int(((per >= 1) & (per <= 3)).sum()), months_4_6=int(((per >= 4) & (per <= 6)).sum()), months_7up=int((per >= 7).sum()), worst=int(per.max()), stays=round(float(np.mean(allp)), 2) if allp else None, stays_n=len(allp), stays_high=round(float(p_hi), 2), stays_low=round(float(p_lo), 2), oct_high=oct_[0], oct_low=oct_[1])
cands = [
 ('A per day, 2 SD (base)',        lambda j: (PD, single, 2.0)),
 ('B per day, 2.5 SD',             lambda j: (PD, single, 2.5)),
 ('C per day, 3 SD',               lambda j: (PD, single, 3.0)),
 ('D per day, two months, 2 SD',   lambda j: (PD, two, 2.0)),
 ('D2 per day, two months, 1.5 SD',lambda j: (PD, two, 1.5)),
 ('E per day, vs city when city moves', lambda j: ((SH if city_flag(j) else PD), single, 2.0)),
 ('F vs city always, 2 SD',        lambda j: (SH, single, 2.0)),
 ('G vs city always, 3 SD',        lambda j: (SH, single, 3.0)),
 ('H vs city, two months, 2 SD',   lambda j: (SH, two, 2.0)),
 ('H2 vs city, two months, 1.5 SD',lambda j: (SH, two, 1.5)),
]
out = [run(n, p) for n, p in cands]
R = pd.DataFrame(out); R.to_json('work/flagtest/fixes.json', orient='records')
pd.set_option('display.width', 250)
print(R[['name', 'high', 'low', 'per_month', 'zero_months', 'months_1_3', 'months_4_6', 'months_7up', 'worst', 'stays', 'stays_n', 'stays_high', 'stays_low']].to_string(index=False))
# chance: nothing going on
def sim(rule, k, n=600000):
    x = rng.normal(0, 1, (n, 14)); 
    if rule == 'single':
        pr, cur = x[:, :12], x[:, 12]; mu, sd = pr.mean(1), pr.std(1, ddof=1)
        return float((((cur > pr.max(1)) & (cur >= mu + k * sd)) | ((cur < pr.min(1)) & (cur <= mu - k * sd))).mean())
    pr, a, b = x[:, :12], x[:, 12], x[:, 13]; mu, sd, mx, mn = pr.mean(1), pr.std(1, ddof=1), pr.max(1), pr.min(1)
    return float((((a > mx) & (b > mx) & (a >= mu + k * sd) & (b >= mu + k * sd)) | ((a < mn) & (b < mn) & (a <= mu - k * sd) & (b <= mu - k * sd))).mean())
print('\nby chance, flags a month among 51 zips:')
for lab, r, k in (('single 2 SD', 'single', 2.0), ('single 2.5 SD', 'single', 2.5), ('single 3 SD', 'single', 3.0), ('two months 2 SD', 'two', 2.0), ('two months 1.5 SD', 'two', 1.5)):
    print(f'  {lab:18s} {51 * sim(r, k):.2f}')
# base rate for "stays": unflagged zip-months, share beyond 1 SD next month in either direction, per day and vs city
for lab, S in (('per day', PD), ('vs city', SH)):
    up = dn = tot = 0
    for j in range(J0, J1):
        f, _ = single(S, j, 2.0); mn, mx, mu, sd = base(S, j - 12, j); z = (S[:, j + 1] - mu) / sd; m = judged(j) & (f == 0)
        up += (z[m] > 1).sum(); dn += (z[m] < -1).sum(); tot += m.sum()
    print(f'  base rate {lab}: above +1 SD {up / tot:.0%}, below -1 SD {dn / tot:.0%}')
print('\ncity flagged months (per day, 2 SD):', [(ML[j], city_flag(j)) for j in range(J0, J1 + 1) if city_flag(j)])
print('\nOctober 2026:')
for o in out: print(f"  {o['name']:36s} high {o['oct_high']} low {o['oct_low']}")

# range-only versions: no standard deviation at all
def two_range(S, j, k):
    mn, mx, mu, sd = base(S, j - 13, j - 1); a, b = S[:, j - 1], S[:, j]
    return np.where((a > mx) & (b > mx), 1, np.where((a < mn) & (b < mn), -1, 0)), (j - 13, j - 1)
def one_range(S, j, k):
    mn, mx, mu, sd = base(S, j - 12, j); cur = S[:, j]
    return np.where(cur > mx, 1, np.where(cur < mn, -1, 0)), (j - 12, j)
extra = [run(n, p) for n, p in [
 ('I per day, two months, range only', lambda j: (PD, two_range, 0)),
 ('J vs city, two months, range only', lambda j: (SH, two_range, 0)),
 ('K per day, one month, range only',  lambda j: (PD, one_range, 0)),
]]
E = pd.DataFrame(extra)
print('\n--- range-only versions')
print(E[['name', 'high', 'low', 'per_month', 'zero_months', 'months_1_3', 'months_4_6', 'months_7up', 'worst', 'stays', 'stays_n', 'stays_high', 'stays_low']].to_string(index=False))
print('by chance: two months range only %.2f a month; one month range only %.2f a month' % (51 * 2 * 2 / (14 * 13), 51 * 2 / 13))
for o in extra: print(f"  {o['name']:36s} Oct high {o['oct_high']} low {o['oct_low']}")
# how the two-month rule reads month by month (per day, 2 SD), with the city's own status
print('\nmonth by month, per day: single 2 SD | two months 2 SD | two months range only | city')
for j in range(J0, J1 + 1):
    a, _ = single(PD, j, 2.0); b, _ = two(PD, j, 2.0); c, _ = two_range(PD, j, 0); m = judged(j)
    f = lambda x: f"{int(((x == 1) & m).sum())}h/{int(((x == -1) & m).sum())}l"
    print(f"  {ML[j]}  {f(a):7s} {f(b):7s} {f(c):7s} city {city_flag(j):+d}")
# 78205 and 78213 in October under the two-month rule
for z in ('78205', '78213', '78235', '78216', '78240'):
    i = list(zips).index(z); j = J1; mn, mx, mu, sd = base(PD, j - 13, j - 1)
    print(f"  {z}: Sep {CNT[i, j-1]:.0f} ({PD[i, j-1]:.2f}/day) Oct {CNT[i, j]:.0f} ({PD[i, j]:.2f}/day) | 12 months before the pair: {mn[i]:.2f} to {mx[i]:.2f}/day, mean {mu[i]:.2f}, sd {sd[i]:.2f}")
