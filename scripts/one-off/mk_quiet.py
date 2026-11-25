import json, re
P = 'design/mockups/'
Q = json.load(open('work/flagtest/quiet.json'))
s = open(P + 'AlmanacFront.dc.html', encoding='utf-8').read()
def sub(a, b, n=1):
    global s; assert s.count(a) == n, (a[:70], s.count(a)); s = s.replace(a, b)
LAB = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"
SEC = "display: flex; align-items: center; gap: 10px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase"
P18 = 'margin: 0; font-size: 18px; line-height: 1.45'
AREA = {'78225': 'South', '78209': 'North', '78231': 'Prue', '78240': 'Prue', '78249': 'Prue', '78259': 'North'}
sub('<title>SA Zips front page, Almanac', '<title>SA Zips front page, a month with nothing unusual, Almanac')
sub('<span>October 2026</span>', '<span>July 2026</span>')
sub('gap: 8px">October 2026<svg', 'gap: 8px">July 2026<svg')
sub("48 of 51 zip codes had a normal October. Three didn't.", "All 51 zip codes had a normal July.")
c = Q['city']; assert c['status'] == 'inside' and c['count'] == 11549
sub("Citywide there were 10,593 offenses reported, inside the usual range and down 9% from last October.", "Citywide there were 11,549 offenses reported, inside the usual range and down 4% from last July.")
out = sorted(Q['outside'], key=lambda r: (r['status'] != 'above', r['zip'])); assert len(out) == 5 and Q['judged'] == 51
zl = [r['zip'] for r in sorted(out, key=lambda r: r['zip'])]
sub('/_blob/e8164dec9c12d08118cd33a36ccca4eb', '/_blob/08b0445aad3953e70d0debdc1b3db843')
sub("Map of San Antonio zip codes. Unusually high: 78235. Unusually low: 78216 and 78240. The other 48 are normal.", "Map of San Antonio zip codes. None is unusual this month. Five were outside their usual range in July alone: %s and %s." % (', '.join(zl[:-1]), zl[-1]))
i = s.index('<span style="display: flex; align-items: center; gap: 6px"><span style="width: 11px; height: 11px; border-radius: 50%; background: #C8321A">'); j = s.index('</div>\n<figcaption')
s = s[:i] + '''<span style="display: flex; align-items: center; gap: 6px"><span style="width: 9px; height: 9px; border-radius: 50%; background: #15130F"></span>Outside its usual range in July alone</span>
<span style="display: flex; align-items: center; gap: 6px"><span style="width: 11px; height: 11px; background: #E7E1D3; border: 1px solid #15130F; box-sizing: border-box"></span>Inside</span>
''' + s[j:]
b = Q['back']; assert len(b) == 1 and b[0]['zip'] == '78225' and b[0]['now'] == 'inside' and b[0]['was'] == 'high'
lo, hi = b[0]['range']; cur = b[0]['count']; x = lambda v: v / hi * 80
back = f'''<section style="display: flex; flex-direction: column">
<div style="{SEC}"><span>No longer unusual</span><span style="flex: 1; border-top: 1px solid #15130F"></span><span>1</span></div>
<a href="#brief" style="display: flex; flex-direction: column; gap: 10px; padding: 14px 0 0; text-decoration: none; color: #15130F">
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><div style="display: flex; align-items: baseline; gap: 10px"><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 34px; line-height: 1; letter-spacing: -0.01em">78225</span><span style="font-style: italic; font-size: 15px; color: #4A463D">South</span></div><div style="text-align: right"><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 28px; line-height: 1">{cur}</span></div></div>
<div aria-hidden="true" style="position: relative; height: 11px"><div style="position: absolute; left: 0; right: 0; top: 5px; border-top: 1px solid #857F71"></div><div style="position: absolute; left: {x(lo):.1f}%; width: {x(hi) - x(lo):.1f}%; top: 3px; height: 5px; background: #15130F"></div><div style="position: absolute; left: calc({x(cur):.1f}% - 6px); top: 0; width: 11px; height: 11px; border-radius: 50%; background: #15130F; box-shadow: 0 0 0 2px #F3F0E8"></div></div>
<div style="{LAB}">Usual range {lo} to {hi}. Unusually high in June, back inside in July.</div>
</a>
</section>
'''
def line(r, last):
    lo, hi = r['range']; side = 'Above' if r['status'] == 'above' else 'Below'
    tail = f" {side} it in June too." if r['last_side'] == r['status'] else ''
    pad = '12px 0' + ('' if last else '; border-bottom: 1px solid #BDB7A8')
    return f'''<a href="#brief" style="display: flex; flex-direction: column; gap: 6px; padding: {pad}; text-decoration: none; color: #15130F">
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><div style="display: flex; align-items: baseline; gap: 10px"><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 24px; line-height: 1; letter-spacing: -0.01em">{r['zip']}</span><span style="font-style: italic; font-size: 15px; color: #4A463D">{AREA[r['zip']]}</span></div><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 22px; line-height: 1">{r['count']}</span></div>
<div style="display: flex; align-items: baseline; gap: 6px; {LAB}"><span aria-hidden="true" style="flex: none; width: 9px; height: 9px; border-radius: 50%; background: #15130F"></span><span>{side} its usual range of {lo} to {hi}.{tail}</span></div>
</a>
'''
outside = f'''<section style="display: flex; flex-direction: column">
<div style="{SEC}"><span>Outside its range in July</span><span style="flex: 1; border-top: 1px solid #15130F"></span><span>5</span></div>
<p style="{P18}; padding: 12px 0 2px">None of these is flagged. About eight zips land outside their usual range in any month by chance. A zip is flagged only when it is well outside two months running.</p>
{''.join(line(r, n == len(out) - 1) for n, r in enumerate(out))}</section>
'''
box = f'''<section style="border: 1px solid #15130F; padding: 16px; display: flex; flex-direction: column; gap: 12px">
<div style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase">How we know · all 51 zips</div>
<p style="margin: 0; font-size: 16px; line-height: 1.45">Every zip's July count, its usual range and its reading are in one list, each with a link to the city's records.</p>
<a href="#all" style="font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; display: flex; align-items: center; min-height: 44px">See all 51 zips</a>
</section>

'''
i = s.index('<section style="display: flex; flex-direction: column">\n<div style="display: flex; align-items: center; gap: 10px;'); j = s.index('<section style="display: flex; flex-direction: column; gap: 12px; border-top: 1px solid #15130F; padding-top: 14px">')
s = s[:i] + back + '\n' + outside + '\n' + box + s[j:]
sub("The other 48 zip codes were not unusual. Nine of them were outside their usual range in October alone. About eight are in any month, by chance.", "The other 46 zip codes were inside their usual range.")
assert 'October' not in s, [s[m.start()-60:m.start()+40] for m in re.finditer('October', s)]
open(P + 'AlmanacFrontQuiet.dc.html', 'w', encoding='utf-8').write(s)
print('written', [(r['zip'], r['status'], r['count'], r['range'], r['last_side']) for r in out])
