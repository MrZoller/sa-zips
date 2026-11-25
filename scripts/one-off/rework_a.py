# Front page and receipt under the two-month, per-day rule
import json, math, re
P = 'design/mockups/'
R = json.load(open('work/flagtest/rules2.json')); X = json.load(open('work/flagtest/receipt_78216.json'))
up = lambda x: int(math.ceil(round(x, 6))); dn = lambda x: int(math.floor(round(x, 6)))
def rng(j, which='this'): a, b = j[which]['range']; return up(a), dn(b)
LAB = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"
def sub(s, a, b, n=1):
    assert s.count(a) == n, (a[:70], s.count(a)); return s.replace(a, b)
# ---------- front page
f = P + 'AlmanacFront.dc.html'; s = open(f, encoding='utf-8').read()
s = sub(s, "46 of 51 zip codes had a normal October. Five didn't.", "48 of 51 zip codes had a normal October. Three didn't.")
s = sub(s, '/_blob/122a40609a1fd3a3cc3c9251009ae25a', '/_blob/e8164dec9c12d08118cd33a36ccca4eb')
s = sub(s, "Map of San Antonio zip codes. Unusually high this month: 78205 and 78235. Unusually low: 78230, 78227 and 78221. The other 46 are normal.", "Map of San Antonio zip codes. Unusually high: 78235. Unusually low: 78216 and 78240. The other 48 are normal.")
s = sub(s, "Each zip is judged against its own past twelve months, never against other zips.", "Each zip is judged against its own past year, never against other zips.")
s = sub(s, '.m.now{background:#C8321A}', '.m.now{background:#1E3A5F}')
def row(z, area, kind, href, last):
    j = R['zips'][z]; cur = j['this']['count']; lo, hi = rng(j); top = max(cur, hi); x = lambda v: v / top * 80
    mark = 'border-radius: 50%; background: #C8321A' if kind == 'high' else 'background: #1E3A5F'
    word = 'above' if kind == 'high' else 'below'
    pad = '14px 0' + ('' if last else '; border-bottom: 1px solid #BDB7A8')
    return f'''<a href="{href}" style="display: flex; flex-direction: column; gap: 10px; padding: {pad}; text-decoration: none; color: #15130F">
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><div style="display: flex; align-items: baseline; gap: 10px"><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 34px; line-height: 1; letter-spacing: -0.01em">{z}</span><span style="font-style: italic; font-size: 15px; color: #4A463D">{area}</span></div><div style="text-align: right"><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 28px; line-height: 1">{cur}</span></div></div>
<div aria-hidden="true" style="position: relative; height: 11px"><div style="position: absolute; left: 0; right: 0; top: 5px; border-top: 1px solid #857F71"></div><div style="position: absolute; left: {x(lo):.1f}%; width: {x(hi) - x(lo):.1f}%; top: 3px; height: 5px; background: #15130F"></div><div style="position: absolute; left: calc({x(cur):.1f}% - 6px); top: 0; width: 11px; height: 11px; {mark}; box-shadow: 0 0 0 2px #F3F0E8"></div></div>
<div style="display: flex; flex-direction: column; gap: 6px; {LAB}"><span>Usual range {lo} to {hi}. September was {word} its range too.</span><span style="font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #15130F; text-decoration: underline">How we know</span></div>
</a>
'''
SEC = "display: flex; align-items: center; gap: 10px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase"
rows = f'''<section style="display: flex; flex-direction: column">
<div style="{SEC}"><span>Unusually high</span><span style="flex: 1; border-top: 1px solid #15130F"></span><span>1</span></div>
{row('78235', 'South', 'high', '#receipt', True)}
<div style="{SEC}; padding-top: 8px"><span>Unusually low</span><span style="flex: 1; border-top: 1px solid #15130F"></span><span>2</span></div>
{row('78216', 'North', 'low', 'AlmanacReceipt.dc.html', False)}{row('78240', 'Prue', 'low', '#receipt', True)}<p style="margin: 0; font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">The dark band on each bar is the zip's usual range. The mark is October.</p>
</section>
'''
i = s.index('<section style="display: flex; flex-direction: column">\n<div style="display: flex; align-items: center; gap: 10px;'); j = s.index('<section style="border: 1px solid #15130F; padding: 16px;')
s = s[:i] + rows + '\n' + s[j:]
pd = X['perday']; k = 56 / max(pd)
bars = ''.join('<div class="m%s" style="height: %dpx"></div>' % (' now' if n >= 12 else '', round(v * k)) for n, v in enumerate(pd))
i = s.index('<section style="border: 1px solid #15130F; padding: 16px;'); j = s.index('<section style="display: flex; flex-direction: column; gap: 12px; border-top: 1px solid #15130F; padding-top: 14px">')
box = f'''<section style="border: 1px solid #15130F; padding: 16px; display: flex; flex-direction: column; gap: 12px">
<div style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase">How we know · 78216</div>
<div role="img" aria-label="Offenses a day in 78216 over fourteen months. The last two, September and October, are the lowest." style="height: 56px; display: flex; align-items: flex-end; gap: 4px; border-bottom: 1px solid #15130F">
{bars}
</div>
<p style="margin: 0; font-size: 16px; line-height: 1.45">September and October were each lower than any of the twelve months before them, and well below their average.</p>
<a href="AlmanacReceipt.dc.html" style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; display: flex; align-items: center; min-height: 44px">See the full receipt</a>
</section>

'''
s = s[:i] + box + s[j:]
s = sub(s, "The other 46 zip codes were inside their usual range. Pick one to see its full brief.", "The other 48 zip codes were not unusual. Nine of them were outside their usual range in October alone. About eight are in any month, by chance.</p>\n<p style=\"margin: 0; font-size: 18px; line-height: 1.45\">Pick a zip to see its full brief.")
s = sub(s, "A flag means the month fell outside the zip's own range for the prior 12 months, by a wide margin.", "A flag means the zip was outside its own usual range two months running, by a wide margin both times.")
s = sub(s, "Counts are offenses reported to San Antonio police. Recent months can still change.", "Counts are offenses reported to San Antonio police. Months are compared per day, and recent months can still change.")
open(f, 'w', encoding='utf-8').write(s)
# ---------- receipt, rewritten for 78216
j = R['zips']['78216']; olo, ohi = rng(j); slo, shi = rng(j, 'last'); lo_d, hi_d, mu_d, sd_d = j['base_perday']
k = 110 / max(pd); bars = ''.join('<div class="m%s" style="height: %dpx"></div>' % (' now' if n >= 12 else '', round(v * k)) for n, v in enumerate(pd))
band_b = round(min(pd[:12]) * k); band_h = round(max(pd[:12]) * k) - band_b
names = ['Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug']
cell = lambda m, v: f'''<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 4px; padding: 7px 0; border-bottom: 1px solid #BDB7A8"><span style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 600; color: #4A463D">{m}</span><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 19px; line-height: 1">{v:.1f}</span></div>'''
cells = '\n'.join(cell(m, v) for m, v in zip(names, pd[:12]))
big = lambda month, count, v, last: f'''<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px; padding: 9px 0; border-bottom: 1px solid {'#15130F' if last else '#BDB7A8'}"><span style="display: flex; flex-direction: column; gap: 3px"><span style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase; color: #1E3A5F">{month}</span><span style="{LAB}">{count} offenses</span></span><span style="font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 24px; line-height: 1; color: #1E3A5F">{v:.1f}</span></div>'''
G = {g['group']: g for g in X['groups']}
def drow(label, g, last=False):
    a, b = G[g]['oct_range']
    return f'''<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px; padding: 10px 0{'' if last else '; border-bottom: 1px solid #BDB7A8'}"><span style="font-size: 18px">{label}</span><span style="display: flex; align-items: baseline; gap: 10px"><span style="{LAB}">usual {a} to {b}</span><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 24px; line-height: 1; min-width: 44px; text-align: right">{G[g]['oct']}</span></span></div>'''
drv = '\n'.join([drow('Theft', 'Larceny/Theft Offenses'), drow('Vandalism', 'Destruction/Damage/Vandalism of Property'), drow('Vehicle theft', 'Motor Vehicle Theft'), drow('Assault', 'Assault Offenses', True)])
old = open(P + 'AlmanacReceipt.dc.html', encoding='utf-8').read()
head = old[:old.index('<header')]; head = sub(head, 'Receipt for 78205, Almanac', 'Receipt for 78216, Almanac'); head = sub(head, '.m.now{background:#C8321A}', '.m.now{background:#1E3A5F}')
foot = old[old.index('<a href="#report"'):]
n2 = j['this']['count'] + j['last']['count']
url = "https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql=SELECT%20*%20FROM%20%22f36bb931-8fb4-481c-83d9-a3589108bb20%22%20WHERE%20%22Zip_Code%22%3D%2778216%27%20AND%20%22Report_Date%22%3E%3D%272026-09-01%27%20AND%20%22Report_Date%22%3C%272026-11-01%27"
P18 = 'margin: 0; font-size: 18px; line-height: 1.45'
body = f'''<header style="display: flex; flex-direction: column; gap: 16px">
<div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase; border-bottom: 1px solid #15130F"><span>SA Zips · How we know</span><span style="display: flex; align-items: center; gap: 16px"><a href="#es" lang="es" hreflang="es" style="display: flex; align-items: center; min-height: 44px; font-weight: 700">Español</a><a href="AlmanacFront.dc.html" style="display: flex; align-items: center; min-height: 44px; font-weight: 700">Close</a></span></div>
<div style="display: flex; align-items: center; gap: 8px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase; color: #1E3A5F"><span aria-hidden="true" style="width: 11px; height: 11px; background: #1E3A5F"></span>Unusually low</div>
<h1 style="margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 31px; line-height: 1.1; letter-spacing: -0.015em">78216 had {j['this']['count']} offenses reported in October. Its usual range is {olo} to {ohi}.</h1>
<p style="{P18}">September was below its range too, with {j['last']['count']} against a usual {slo} to {shi}.</p>
<button type="button" style="align-self: flex-start; display: flex; align-items: center; min-height: 44px; margin: -8px 0; padding: 0; border: 0; background: transparent; cursor: pointer; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; text-decoration: underline; color: #15130F">Share this receipt</button>
<div style="border-top: 4px double #15130F"></div>
</header>

<section style="display: flex; flex-direction: column; gap: 12px">
<div style="{SEC}"><span>The numbers</span><span style="flex: 1; border-top: 1px solid #15130F"></span></div>
<div role="img" aria-label="Offenses reported a day in 78216, each month from September 2025 to October 2026. The first twelve months ranged from {lo_d:.1f} to {hi_d:.1f} a day. September 2026 was {pd[12]:.1f} and October 2026 was {pd[13]:.1f}." style="position: relative; height: 120px; display: flex; align-items: flex-end; gap: 4px; border-bottom: 1px solid #15130F">
{bars}
<div aria-hidden="true" style="position: absolute; left: 0; right: 0; bottom: {band_b}px; height: {band_h}px; border-top: 1px dashed #15130F; border-bottom: 1px dashed #15130F; box-sizing: border-box"></div>
</div>
<div style="display: flex; justify-content: space-between; {LAB}"><span>Sep 2025</span><span>Oct 2026</span></div>
<p style="margin: 0; font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">Offenses a day, by month. The dashed lines mark the usual range, {lo_d:.1f} to {hi_d:.1f} a day. The last two bars are September and October.</p>
<div style="{LAB}">The 12 months before, September 2025 to August 2026, in offenses a day</div>
<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0 14px">
{cells}
</div>
<div style="display: flex; flex-direction: column">
{big('September 2026', j['last']['count'], pd[12], False)}
{big('October 2026', j['this']['count'], pd[13], True)}
</div>
</section>

<section style="display: flex; flex-direction: column; gap: 12px">
<div style="{SEC}"><span>Why it was flagged</span><span style="flex: 1; border-top: 1px solid #15130F"></span></div>
<p style="{P18}">September and October were each lower than every one of the 12 months before them, and each was well below those months' average of {mu_d:.1f} a day. A flag needs all of that, two months running.</p>
<p style="{P18}">They are also this zip's two lowest months since the city's records begin, in January 2023.</p>
</section>

<section style="display: flex; flex-direction: column; gap: 12px">
<div style="{SEC}"><span>What drove it</span><span style="flex: 1; border-top: 1px solid #15130F"></span></div>
<div style="{LAB}">October, by type of offense</div>
<div style="display: flex; flex-direction: column">
{drv}
</div>
<p style="{P18}">Most of the drop is theft, and vandalism is down too. Both were below their usual range in September as well. Assaults went the other way in October, a little above their usual range.</p>
</section>

<section style="display: flex; flex-direction: column; gap: 12px">
<div style="{SEC}"><span>What was counted</span><span style="flex: 1; border-top: 1px solid #15130F"></span></div>
<p style="{P18}">Offenses reported to San Antonio police, located in zip 78216, dated September 1 to October 31, 2026. Every offense type the city publishes.</p>
<p style="{P18}">Months are compared per day, because some are longer than others. October's {j['this']['count']} offenses came from 379 reports, since one report can list several.</p>
</section>

<section style="display: flex; flex-direction: column; gap: 12px">
<div style="{SEC}"><span>Source</span><span style="flex: 1; border-top: 1px solid #15130F"></span></div>
<p style="{P18}">SAPD Offenses, Open Data SA, City of San Antonio. License CC BY. City file updated November 24, 2026.</p>
<a class="btn" href="{url}" style="display: flex; align-items: center; justify-content: center; min-height: 48px; padding: 0 16px; background: #15130F; color: #F3F0E8; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; text-decoration: none; text-align: center">Open these {n2} records at the city</a>
<a href="https://data.sanantonio.gov/dataset/sapd-offenses" style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; display: flex; align-items: center; min-height: 44px">About this dataset</a>
</section>

<section style="border: 1px solid #15130F; padding: 16px; display: flex; flex-direction: column; gap: 10px">
<div style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase">Keep in mind</div>
<p style="margin: 0; font-size: 16px; line-height: 1.45">Fewer reports can mean less crime or less reporting. These figures cannot tell which.</p>
<p style="margin: 0; font-size: 16px; line-height: 1.45">78216 holds the airport and a large mall, so its counts reflect visitors as much as residents.</p>
<p style="margin: 0; font-size: 16px; line-height: 1.45">October is provisional. The city's next refresh can still change it.</p>
</section>

'''
open(P + 'AlmanacReceipt.dc.html', 'w', encoding='utf-8').write(head + body + foot)
print('front + receipt written |', '78216', olo, ohi, slo, shi, 'records', n2, '| per day', [round(v, 1) for v in pd], 'band', band_b, band_h)
for z in ('78235', '78216', '78240'): print(z, rng(R['zips'][z]), rng(R['zips'][z], 'last'), R['zips'][z]['this']['count'], R['zips'][z]['last']['count'])
