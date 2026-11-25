import json, math, warnings
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
T = pd.Period('2026-10', 'M'); L = T - 1
months = pd.period_range('2023-01', '2026-10', freq='M'); days = pd.Series([m.days_in_month for m in months], index=months, dtype=float)
def up(x): return int(math.ceil(round(x, 6)))
def dn(x): return int(math.floor(round(x, 6)))
res = {}
for z in ('78216', '78240', '78235'):
    df = pd.DataFrame(json.load(open('data/off/off_%s.json' % z)))
    df['m'] = pd.to_datetime(df['Report_Date'], errors='coerce').dt.to_period('M')
    print(z, 'service areas (last 14 months):', df[df.m >= T - 13]['Service_Area'].value_counts().to_dict())
    if z != '78216': continue
    c = df.groupby('m').size().reindex(months, fill_value=0).astype(float); r = c / days
    b = r[T - 13:T - 2]
    print('per day by month, baseline:', [(str(m)[2:], round(v, 1), int(c[m])) for m, v in b.items()])
    print('Sep', int(c[L]), round(r[L], 2), 'Oct', int(c[T]), round(r[T], 2), '| base lo/hi/mean/sd', round(b.min(), 2), round(b.max(), 2), round(b.mean(), 2), round(b.std(), 2))
    allr = r[:T - 2]; print('lowest per-day month before the pair, since Jan 2023:', str(allr.idxmin()), round(allr.min(), 2), int(c[allr.idxmin()]), '| months since 2023 below Oct rate:', int((r[:T - 2] < r[T]).sum()))
    print('reports: Oct', df[df.m == T]['Report_ID'].nunique(), 'Sep', df[df.m == L]['Report_ID'].nunique(), '| last Oct', int(c[T - 12]), 'yoy %.1f' % ((c[T] / c[T - 12] - 1) * 100), '| 2-month vs same 2 months last year %.1f' % (((c[T] + c[L]) / (c[T - 12] + c[L - 12]) - 1) * 100))
    rows = []
    for g, sub in df.groupby('NIBRS_Group'):
        cg = sub.groupby('m').size().reindex(months, fill_value=0).astype(float); rg = cg / days; bg = rg[T - 13:T - 2]
        if cg[T - 13:T - 2].mean() < 5: continue
        lo, hi, mu, sd = bg.min(), bg.max(), bg.mean(), bg.std()
        side = lambda m: 'above' if rg[m] > hi else 'below' if rg[m] < lo else 'inside'
        rows.append(dict(group=g, oct=int(cg[T]), sep=int(cg[L]), oct_range=[up(lo * 31), dn(hi * 31)], sep_range=[up(lo * 30), dn(hi * 30)], oct_side=side(T), sep_side=side(L), drop_per_month=round((mu - (rg[T] + rg[L]) / 2) * 30.5, 1), base_avg=round(cg[T - 13:T - 2].mean(), 1)))
    G = pd.DataFrame(rows).sort_values('drop_per_month', ascending=False); print(G.to_string(index=False))
    res = dict(perday=[round(v, 3) for v in r[T - 13:T]], counts=[int(v) for v in c[T - 13:T]], labels=[str(m) for m in months[-14:]], groups=rows)
json.dump(res, open('work/flagtest/receipt_78216.json', 'w'))
