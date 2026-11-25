# The two briefs under the two-month, per-day rule
import json, math, re
P = 'design/mockups/'
R = json.load(open('work/flagtest/rules2.json'))
up = lambda x: int(math.ceil(round(x, 6))); dn = lambda x: int(math.floor(round(x, 6)))
def rng(j, which='this'): a, b = j[which]['range']; return up(a), dn(b)
def sub(s, a, b, n=1):
    assert s.count(a) == n, (a[:80], s.count(a)); return s.replace(a, b)
def chart(s, aria_prefix, j, new_aria):
    i = s.index('<div role="img" aria-label="' + aria_prefix); e = s.index('</div>\n<div style="display: flex; justify-content: space-between;', i)
    blk = s[i:e]; m = re.search(r'aria-label="[^"]*"', blk); blk = blk[:m.start()] + 'aria-label="' + new_aria + '"' + blk[m.end():]
    bars = re.search(r'(<div class="m[^"]*" style="height: \d+px"></div>)+', blk); old = [int(x) for x in re.findall(r'height: (\d+)px', bars.group(0))]
    assert len(old) == 25, len(old)
    pd = j['perday25']; k = max(old) / max(pd); lo, hi = j['base_perday'][0], j['base_perday'][1]
    new = ''.join('<div class="m%s" style="height: %dpx"></div>' % (' now' if n >= 23 else '', round(v * k)) for n, v in enumerate(pd))
    blk = blk[:bars.start()] + new + blk[bars.end():]
    b = round(lo * k); h = round(hi * k) - b
    blk, n = re.subn(r'bottom: \d+px; height: \d+px; border-top: 1px dashed', 'bottom: %dpx; height: %dpx; border-top: 1px dashed' % (b, h), blk); assert n == 1
    print('  chart', aria_prefix[:28], 'max px', max(old), 'last two', round(pd[23] * k), round(pd[24] * k), 'band', b, b + h)
    return s[:i] + blk + s[e:]
fmt = lambda n: format(n, ',')
# ---------- 78213
f = P + 'AlmanacBrief.dc.html'; s = open(f, encoding='utf-8').read()
o = R['zips']['78213']; c = R['calls_78213']; g = R['callgroups']
olo, ohi = rng(o); clo, chi = rng(c)
assert o['status'] == 'below' and c['status'] == 'inside'
print('78213 offenses', olo, ohi, 'calls', clo, chi, {k: rng(v) for k, v in g.items()})
s = sub(s, "Reported crime was low: 171 offenses, fewer than any month in two years and just below the usual range of 181 to 257.", f"Reported crime was low: 171 offenses, below the usual range of {olo} to {ohi}. One low month does not count as unusual.")
s = sub(s, "Police calls were normal: 2,041, inside the usual range of 1,859 to 2,453 and down 17% from last October, against 5% citywide.", f"Police calls were normal: 2,041, inside the usual range of {fmt(clo)} to {fmt(chi)} and down 17% from last October, against 5% citywide.")
fa, fb = rng(g['Fights']); ma, mb = rng(g['Major crashes'])
s = sub(s, "Two things stood out: 19 fight calls, above the usual 7 to 13, and 45 major crashes, above the usual 16 to 41.", f"Two kinds of call ran high: 19 fight calls, above the usual {fa} to {fb}, and 45 major crashes, above the usual {ma} to {mb}.")
s = sub(s, "</span>Just below its usual range</div>", "</span>Below its usual range</div>")
s = sub(s, ">usual 181 to 257<", f">usual {olo} to {ohi}<")
s = chart(s, 'Monthly reported offenses', o, f"Reported offenses a day, by month, from October 2024 to October 2026. October 2026 had 171 offenses, the lowest month in the period and below the usual range of {olo} to {ohi}.")
s = sub(s, "The dashed lines mark the usual range, the lowest and highest of the prior 12 months. The black bar is this month.", "Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before September. The two black bars are September and October.")
s = sub(s, "October had fewer reported offenses than any month in two years, just below the usual range. The gap is too small to count as unusually low. Counts for recent months can still change as reports are filed and revised.", "October had fewer reported offenses than any month in two years, and fell below the usual range. September was inside it. One low month is not counted as unusually low; it takes two in a row. Counts for recent months can still change as reports are filed and revised.")
s = chart(s, 'Monthly police calls', c, f"Police calls a day, by month, from October 2024 to October 2026. October 2026 had 2,041 calls, inside the usual range of {fmt(clo)} to {fmt(chi)}.")
s = sub(s, "Calls per month. The dashed lines mark this zip's usual range over the prior 12 months, 1,859 to 2,453.", f"Calls a day, by month. The dashed lines mark the usual range, which for October is {fmt(clo)} to {fmt(chi)} calls. The two black bars are September and October. September dipped below the range, and October is back inside.")
s = sub(s, ">Usual 7 to 13 a month<", f">Usual {fa} to {fb}. September was inside.<")
s = sub(s, ">Usual 16 to 41 a month<", f">Usual {ma} to {mb}. September was inside.<")
tag_old = '''color: #B32A14"><span aria-hidden="true" style="width: 11px; height: 11px; border-radius: 50%; background: #C8321A"></span>Unusual</span>'''
tag_new = '''color: #15130F"><span aria-hidden="true" style="width: 11px; height: 11px; border-radius: 50%; background: #15130F"></span>Above</span>'''
s = sub(s, tag_old, tag_new, 2)
for name, old in (('Gunfire calls', 'usual 42 to 110'), ('Vehicle theft, break-ins', 'usual 30 to 73'), ('Burglary', 'usual 18 to 48'), ('Theft and shoplifting', 'usual 55 to 96'), ('Loud music and noise', 'usual 50 to 138')):
    a, b = rng(g[name]); assert g[name]['this']['side'] == 'inside', name
    s = sub(s, '>' + old + '<', f'>usual {a} to {b}<')
s = sub(s, '"Usual range" is the lowest and highest of the prior 12 months.', '"Usual range" is the lowest and highest of the 12 months before last month. Months are compared per day, and the range is shown for a month this long.')
s = sub(s, '"Unusual" means outside that range and at least two standard deviations from average. A figure outside the range by less is called just below or just above it, and is not flagged.', '"Unusual" means outside that range two months running, by a wide margin both times. One month outside is called above or below its usual range, and is not flagged.')
assert 'ust below' not in s and 'ust above' not in s, [m.start() for m in re.finditer('ust below|ust above', s)]
open(f, 'w', encoding='utf-8').write(s)
# ---------- 78239
f = P + 'AlmanacBriefSmall.dc.html'; s = open(f, encoding='utf-8').read()
o = R['zips']['78239']; c = R['calls_78239']; olo, ohi = rng(o); clo, chi = rng(c)
assert o['status'] == 'few' and c['status'] == 'inside'; print('78239 offenses', olo, ohi, 'avg', o['base_avg_count'], 'calls', clo, chi)
s = sub(s, "That is inside this zip's usual range of 15 to 37, but counts this small swing too much to judge.", f"That is inside this zip's usual range of {olo} to {ohi}, but counts this small swing too much to judge.")
s = sub(s, ">usual 15 to 37<", f">usual {olo} to {ohi}<")
s = sub(s, ">average of the prior 12<", ">12-month average<")
s = chart(s, 'Monthly reported offenses in 78239', o, f"Reported offenses a day in 78239, by month, from October 2024 to October 2026. October 2026 had 28 offenses, inside the usual range of {olo} to {ohi}.")
s = sub(s, "The dashed lines mark the usual range, the lowest and highest of the prior 12 months. The black bar is this month.", "Offenses a day, by month. The dashed lines mark the usual range, the lowest and highest of the 12 months before September. The two black bars are September and October.")
s = sub(s, ">usual 234 to 336<", f">usual {clo} to {chi}<")
s = chart(s, 'Monthly police calls in 78239', c, f"Police calls a day in 78239, by month, from October 2024 to October 2026. October 2026 had 284 calls, inside the usual range of {clo} to {chi}.")
s = sub(s, '"Usual range" is the lowest and highest of the prior 12 months.', '"Usual range" is the lowest and highest of the 12 months before last month. Months are compared per day, and the range is shown for a month this long.')
open(f, 'w', encoding='utf-8').write(s)
print('briefs written')
