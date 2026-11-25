import json, sys, warnings
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
T = pd.Period('2026-10', 'M'); L = T - 1; B0, B1 = T - 13, T - 2
def judge(c, target=T, label=''):
    """c: monthly counts indexed by Period. Returns dict of everything a page shows for `target`."""
    c = c.reindex(pd.period_range('2023-01', '2026-10', freq='M'), fill_value=0).astype(float)
    days = pd.Series([m.days_in_month for m in c.index], index=c.index, dtype=float); r = c / days
    l = target - 1; b = r[target - 13:target - 2]; lo, hi, mu, sd = b.min(), b.max(), b.mean(), b.std()
    def one(m):
        side = 'above' if r[m] > hi else 'below' if r[m] < lo else 'inside'
        strong = (side == 'above' and r[m] >= mu + 2 * sd) or (side == 'below' and r[m] <= mu - 2 * sd)
        d = days[m]; return dict(month=str(m), count=int(c[m]), perday=round(r[m], 2), side=side, strong=bool(strong), range=[lo * d, hi * d], line=[(mu - 2 * sd) * d, (mu + 2 * sd) * d], avg=mu * d)
    t, p = one(target), one(l)
    few = c[target - 13:target - 2].mean() < 30
    if few: st = 'few'
    elif t['side'] == p['side'] == 'above' and t['strong'] and p['strong']: st = 'high'
    elif t['side'] == p['side'] == 'below' and t['strong'] and p['strong']: st = 'low'
    else: st = t['side']
    return dict(label=label, status=st, this=t, last=p, base_perday=[round(lo, 2), round(hi, 2), round(mu, 2), round(sd, 2)], base_counts=[int(v) for v in c[target - 13:target - 2]], base_avg_count=round(c[target - 13:target - 2].mean(), 1),
                series25=[int(v) for v in c[target - 24:target]], perday25=[round(v, 3) for v in r[target - 24:target]], yoy=round((c[target] / c[target - 12] - 1) * 100, 1) if c[target - 12] else None, last_oct=int(c[target - 12]))
def show(j):
    t, p = j['this'], j['last']; f = lambda x: '%.1f' % x
    print(f"{j['label']:28s} {j['status']:7s} | Oct {t['count']} ({t['perday']}/d) {t['side']}{'*' if t['strong'] else ''} range {f(t['range'][0])}-{f(t['range'][1])} lines {f(t['line'][0])}/{f(t['line'][1])} | Sep {p['count']} ({p['perday']}/d) {p['side']}{'*' if p['strong'] else ''} range {f(p['range'][0])}-{f(p['range'][1])} lines {f(p['line'][0])}/{f(p['line'][1])} | base/day {j['base_perday']} avg/mo {j['base_avg_count']} yoy {j['yoy']}")
out = {}
d = json.load(open('data/off/off_all.json'))
df = pd.DataFrame(d, columns=['zip', 'date']); df['m'] = pd.to_datetime(df['date']).dt.to_period('M')
out['city'] = judge(df.groupby('m').size(), label='city offenses'); show(out['city'])
zs = sorted(z for z in df.zip.dropna().unique() if str(z).startswith('78') and len(str(z)) == 5)
allz = {z: judge(df[df.zip == z].groupby('m').size(), label=z) for z in zs}
judged = {z: j for z, j in allz.items() if j['status'] != 'few'}
cnt = pd.Series([j['status'] for j in judged.values()]).value_counts().to_dict(); print('judged', len(judged), cnt, '| few', len(allz) - len(judged))
out['front'] = {'judged': len(judged), 'counts': cnt, 'few': len(allz) - len(judged)}
for z, j in judged.items():
    if j['status'] in ('high', 'low'): show(j)
print('one month outside (above/below):', sorted((z, j['status']) for z, j in judged.items() if j['status'] in ('above', 'below')))
print('two months same side but not strong enough:', sorted((z, j['this']['side']) for z, j in judged.items() if j['status'] in ('above', 'below') and j['last']['side'] == j['this']['side']))
for z in ('78205', '78213', '78239', '78221', '78227', '78230'): show(allz[z])
out['zips'] = {z: allz[z] for z in ('78205', '78213', '78239', '78235', '78216', '78240', '78221', '78227', '78230')}
out['flags'] = {z: {'flag': j['status'] if j['status'] in ('high', 'low') else ''} for z, j in allz.items()}
# September edition, for the corrections sample
sep = {z: judge(df[df.zip == z].groupby('m').size(), target=L, label=z) for z in zs}
print('\nSeptember edition flags:'); 
for z, j in sep.items():
    if j['status'] in ('high', 'low'): show(j)
print('September near misses (both months outside, one not strong):')
for z, j in sep.items():
    if j['status'] in ('above', 'below') and j['last']['side'] == j['this']['side']: show(j)
out['sep'] = {z: j for z, j in sep.items() if j['status'] in ('high', 'low') or (j['status'] in ('above', 'below') and j['last']['side'] == j['this']['side'])}
# calls
groups = {"Fights": ["Fight"], "Major crashes": ["Accident Major"], "Gunfire calls": ["Shot Fired/Heard", "Shots Fired Just Occurred", "Shooting In Progress", "Disturbance (Gun Involved)"],
 "Vehicle theft, break-ins": ["Theft of Vehicle", "Burglary Vehicle", "Theft of Vehicle In Progress", "Burglary Vehicle In Progres", "Burglary Vehicle In Progress"], "Burglary": ["Burglary", "Burglary (In Progress)"],
 "Theft and shoplifting": ["Theft", "Theft In Progress", "Shoplifting", "Shoplifting In Progress"], "Loud music and noise": ["Disturbance Loud Music", "Disturbance Fireworks"]}
print()
for z in ('78213', '78239'):
    cfs = pd.DataFrame(json.load(open('data/sapd/cfs_%s.json' % z) if z == '78213' else open('data/small/cfs_%s.json' % z)))
    cfs['m'] = pd.to_datetime(cfs['Response_Date'], errors='coerce').dt.to_period('M')
    out['calls_' + z] = judge(cfs.groupby('m').size(), label='calls ' + z); show(out['calls_' + z])
    if z == '78213':
        out['callgroups'] = {}
        for g, probs in groups.items():
            out['callgroups'][g] = judge(cfs[cfs.Problem.isin(probs)].groupby('m').size(), label='  ' + g); show(out['callgroups'][g])
        print('  individual call types, both months outside the same side:')
        for prob in cfs.Problem.dropna().unique():
            j = judge(cfs[cfs.Problem == prob].groupby('m').size(), label='    ' + prob[:24])
            if j['base_avg_count'] >= 5 and j['this']['side'] == j['last']['side'] != 'inside': show(j)
json.dump(out, open('work/flagtest/rules2.json', 'w'))
json.dump(out['flags'], open('work/flagtest/flags2.json', 'w'))
