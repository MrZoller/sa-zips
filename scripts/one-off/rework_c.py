# Methods, FAQ, corrections log and share cards under the two-month, per-day rule
import json, math, re
P = 'design/mockups/'
R = json.load(open('work/flagtest/rules2.json'))
def sub(s, a, b, n=1):
    assert s.count(a) == n, (a[:80], s.count(a)); return s.replace(a, b)
H2 = 'margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 26px; line-height: 1.15; letter-spacing: -0.01em'
H3 = 'font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 20px; line-height: 1.2'
P18 = 'margin: 0; font-size: 18px; line-height: 1.45'; B18 = 'font-size: 18px; line-height: 1.45'
T22 = 'font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 22px; line-height: 1.2'
LAB = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"
LINK = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase"
KICK = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase"
def pad(i, n): return '0 0 12px; border-bottom: 1px solid #BDB7A8' if i == 0 else ('12px 0 0' if i == n - 1 else '12px 0; border-bottom: 1px solid #BDB7A8')
DOT = lambda c: '<span aria-hidden="true" style="flex: none; width: 11px; height: 11px; border-radius: 50%; background: ' + c + '"></span>'
SQ = '<span aria-hidden="true" style="flex: none; width: 11px; height: 11px; background: #1E3A5F"></span>'
RING = '<span aria-hidden="true" style="flex: none; width: 11px; height: 11px; border-radius: 50%; border: 2px solid #15130F; box-sizing: border-box"></span>'
def term(mark, t): return f'<span style="display: flex; align-items: center; gap: 9px; {T22}">{mark}{t}</span>' if mark else f'<span style="{T22}">{t}</span>'
def rows(items):
    out = []
    for i, (heads, bodies) in enumerate(items):
        out.append(f'<div style="display: flex; flex-direction: column; gap: 4px; padding: {pad(i, len(items))}">' + ''.join(heads) + ''.join(f'<span style="{B18}">{b}</span>' for b in bodies) + '</div>')
    return '<div style="display: flex; flex-direction: column">\n' + '\n'.join(out) + '\n</div>'
def fine(items):
    out = [f'<div style="display: flex; flex-direction: column; gap: 4px; padding: {pad(i, len(items))}"><span style="{LAB}">{a}</span><span style="{B18}">{b}</span></div>' for i, (a, b) in enumerate(items)]
    return '<div style="display: flex; flex-direction: column">\n' + '\n'.join(out) + '\n</div>'
judged = rows([
 ([term('', 'Usual range')], ['The lowest and the highest of the 12 months before last month. This month and last month are both measured against it.']),
 ([term(DOT('#15130F'), 'Inside its usual range')], ['Between those two numbers. Most months are.']),
 ([term(DOT('#15130F'), 'Above or below its usual range')], ['Outside the range this month, but not for two months running. It is not flagged. About 8 of 51 zips land here every month by chance.']),
 ([term(DOT('#C8321A'), 'Unusually high'), term(SQ, 'Unusually low')], ['Outside the range this month and last month, on the same side, and at least two standard deviations from the 12-month average both times.']),
 ([term(RING, 'Too few to judge')], ['The zip averages fewer than 30 a month of that measure, so one or two records can swing it. The brief shows the total and the usual range, with no flag and no breakdown by type.', 'Reported crime and calls are each judged on their own.']),
])
NL = "position: relative; height: 64px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; line-height: 1.2; font-weight: 500; color: #4A463D"
def x(v, a, b): return (v - a) / (b - a) * 100
a, b = 12.5, 19.5
ex1 = f'''<figure style="margin: 0; display: flex; flex-direction: column; gap: 10px; border-top: 1px solid #BDB7A8; padding-top: 12px">
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><span style="{T22}">78216</span><span style="{KICK}; color: #1E3A5F">Unusually low</span></div>
<div role="img" aria-label="Number line for 78216, in offenses a day. The usual range runs from 14.3 to 18.8. The flag line is at 14.0. September, at 12.9, and October, at 13.3, are both below the flag line." style="{NL}">
<span style="position: absolute; left: 0; top: 0; white-space: nowrap">Flag line, 14.0</span>
<span style="position: absolute; left: {x(16.56, a, b):.1f}%; top: 0; transform: translateX(-50%); white-space: nowrap">Usual range, 14.3 to 18.8</span>
<div style="position: absolute; left: 0; right: 0; top: 30px; border-top: 1px solid #857F71"></div>
<div style="position: absolute; left: {x(14.29, a, b):.1f}%; width: {x(18.83, a, b) - x(14.29, a, b):.1f}%; top: 28px; height: 5px; background: #15130F"></div>
<div style="position: absolute; left: {x(14.01, a, b):.1f}%; top: 17px; height: 27px; border-left: 1px solid #15130F"></div>
<div style="position: absolute; left: calc({x(12.90, a, b):.1f}% - 6px); top: 25px; width: 11px; height: 11px; background: #1E3A5F; box-shadow: 0 0 0 2px #F3F0E8"></div>
<div style="position: absolute; left: calc({x(13.26, a, b):.1f}% - 6px); top: 25px; width: 11px; height: 11px; background: #1E3A5F; box-shadow: 0 0 0 2px #F3F0E8"></div>
<span style="position: absolute; left: 0; top: 49px; white-space: nowrap; font-weight: 700; color: #1E3A5F">Sep 12.9, Oct 13.3</span>
</div>
<p style="{P18}">The 12 months before September ran from 14.3 to 18.8 offenses a day and averaged 16.5. Two standard deviations below that average is 14.0. September came in at 12.9 a day and October at 13.3. Both are past the line, so the zip is flagged.</p>
<a href="AlmanacReceipt.dc.html" style="align-self: flex-start; display: flex; align-items: center; min-height: 44px; {LINK}">See its receipt</a>
</figure>'''
a, b = 5.0, 9.0
ex2 = f'''<figure style="margin: 0; display: flex; flex-direction: column; gap: 10px; border-top: 1px solid #BDB7A8; padding-top: 12px">
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><span style="{T22}">78213</span><span style="{KICK}">Below its usual range</span></div>
<div role="img" aria-label="Number line for 78213, in offenses a day. The usual range runs from 6.4 to 8.6. The flag line is at 5.6. October, at 5.5, is below the flag line, but September, at 6.7, is inside the usual range." style="{NL}">
<span style="position: absolute; left: 0; top: 0; white-space: nowrap">Flag line, 5.6</span>
<span style="position: absolute; left: {x(7.46, a, b):.1f}%; top: 0; transform: translateX(-50%); white-space: nowrap">Usual range, 6.4 to 8.6</span>
<div style="position: absolute; left: 0; right: 0; top: 30px; border-top: 1px solid #857F71"></div>
<div style="position: absolute; left: {x(6.355, a, b):.1f}%; width: {x(8.567, a, b) - x(6.355, a, b):.1f}%; top: 28px; height: 5px; background: #15130F"></div>
<div style="position: absolute; left: {x(5.61, a, b):.1f}%; top: 17px; height: 27px; border-left: 1px solid #15130F"></div>
<div style="position: absolute; left: calc({x(5.52, a, b):.1f}% - 6px); top: 25px; width: 11px; height: 11px; border-radius: 50%; background: #15130F"></div>
<div style="position: absolute; left: calc({x(6.70, a, b):.1f}% - 6px); top: 25px; width: 11px; height: 11px; border-radius: 50%; background: #15130F; box-shadow: 0 0 0 2px #F3F0E8"></div>
<span style="position: absolute; left: {x(5.52, a, b):.1f}%; top: 49px; transform: translateX(-50%); white-space: nowrap; font-weight: 700; color: #15130F">Oct 5.5</span>
<span style="position: absolute; left: {x(6.70, a, b):.1f}%; top: 49px; transform: translateX(-50%); white-space: nowrap; font-weight: 700; color: #15130F">Sep 6.7</span>
</div>
<p style="{P18}">October's 5.5 offenses a day is below the usual range of 6.4 to 8.6, and past the flag line of 5.6. September, at 6.7, was inside the range. That makes one month, not two, so it is not flagged.</p>
<a href="AlmanacBrief.dc.html" style="align-self: flex-start; display: flex; align-items: center; min-height: 44px; {LINK}">See its brief</a>
</figure>'''
fp = fine([
 ('Per day', 'Months are compared by their count per day, so a 28-day February is not marked low for being short. Briefs show the usual range for a month of the same length.'),
 ('Why two months', 'One month outside the range happens often by chance. Two in a row rarely does: about one zip every three months.'),
 ('Standard deviation', 'A measure of how much the 12 months vary. SA Zips uses the sample form, which divides by 11.'),
 ('The city goes first', 'The city total is tested by the same rule before any zip. If the whole city moved, the front page says so once.'),
 ('Against the city', 'Briefs compare how much a zip and the city each changed, such as down 17% here and down 5% citywide, and their typical waits. Raw counts are not compared.'),
 ('The front page and callouts', 'Counts only the zips judged on reported crime, 51 today. The 15 smaller zips still have briefs. Any page calls out at most three things, the largest departures first.'),
 ('First and latest months', "The latest month is marked provisional until the city's next refresh confirms it. The city's files start in January 2023, so February 2024 is the first month that can be judged."),
])
sec = f'''<section id="judged" style="display: flex; flex-direction: column; gap: 14px; border-top: 1px solid #15130F; padding-top: 14px">
<h2 style="{H2}">How a month is judged</h2>
<p style="{P18}">Each zip is measured against its own past year. Zips are never ranked against each other.</p>
{judged}

<h3 style="margin: 8px 0 0; {H3}">Two examples from October</h3>

{ex1}

{ex2}

<h3 style="margin: 8px 0 0; {H3}">The fine print</h3>
{fp}
</section>

'''
f = P + 'AlmanacMethods.dc.html'; s = open(f, encoding='utf-8').read()
i = s.index('<section id="judged"'); j = s.index('<section id="waits"'); s = s[:i] + sec + s[j:]
open(f, 'w', encoding='utf-8').write(s)
# ---------- FAQ
f = P + 'AlmanacFaq.dc.html'; s = open(f, encoding='utf-8').read()
s = sub(s, "A zip's usual range is the lowest and highest count from its own prior 12 months. A month is unusually high or unusually low when it falls outside that range by a wide margin. A month only a little outside is called just above or just below its usual range and is not flagged. The methods page has the exact rule.",
        "A zip's usual range is the lowest and highest count from its own past year. A zip is unusually high or unusually low when it is outside that range two months running, by a wide margin both times. One month outside is called above or below its usual range and is not flagged, because about eight zips land there every month by chance. The methods page has the exact rule.")
s = sub(s, "See a receipt: 78205", "See a receipt: 78216")
open(f, 'w', encoding='utf-8').write(s)
# ---------- corrections log: November entries
f = P + 'AlmanacCorrections.dc.html'; s = open(f, encoding='utf-8').read()
i = s.index('<article'); j = s.index('</section>', s.index('"Too few to judge" is now decided measure by measure'))
head = lambda date, kind: f'<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><span style="{LAB}">{date}</span><span style="{KICK}">{kind}</span></div>'
H24 = 'margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 24px; line-height: 1.15; letter-spacing: -0.01em'
cellmark = lambda m: f'<span aria-hidden="true" style="flex: none; width: 9px; height: 9px; {m}"></span>'
nov = f'''<article style="display: flex; flex-direction: column; gap: 10px; padding: 14px 0 6px; border-bottom: 1px solid #BDB7A8">
{head('November 24, 2026', 'Rule change')}
<h2 style="{H24}">Unusual now takes two months running</h2>
<div style="display: flex; flex-direction: column; border-top: 1px solid #BDB7A8; border-bottom: 1px solid #BDB7A8">
<div style="display: flex; flex-direction: column; gap: 4px; padding: 10px 0; border-bottom: 1px solid #BDB7A8"><span style="{LAB}">Before</span><span style="{B18}">A zip was called unusual when one month fell outside its usual range by a wide margin.</span></div>
<div style="display: flex; flex-direction: column; gap: 4px; padding: 10px 0"><span style="{LAB}">Now</span><span style="{B18}">That month and the month before must both do so. Months are also compared per day.</span></div>
</div>
<p style="{P18}">A test over 22 months showed the old rule flagged about as many zips as chance alone would. October's front page went from five unusual zips to three.</p>
<div style="display: flex; flex-wrap: wrap; gap: 0 18px; {LINK}"><a href="AlmanacMethods.dc.html" style="display: flex; align-items: center; min-height: 44px">The rule</a><a href="AlmanacReceipt.dc.html" style="display: flex; align-items: center; min-height: 44px">A receipt under it, 78216</a></div>
</article>

<article style="display: flex; flex-direction: column; gap: 10px; padding: 14px 0 6px">
{head('November 12, 2026', 'City revision')}
<h2 style="{H24}">September is confirmed</h2>
<p style="{P18}">The city's November refresh changed 38 of the 132 September figures published here. Most moved by one or two.</p>
<div style="display: flex; flex-direction: column; gap: 8px; border-top: 1px solid #BDB7A8; padding-top: 10px">
<div style="{LAB}">One verdict changed</div>
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px"><span style="{T22}">78217</span><span style="font-style: italic; font-size: 15px; color: #4A463D">Reported crime, August count</span></div>
<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); border-top: 1px solid #BDB7A8; border-bottom: 1px solid #BDB7A8">
<div style="display: flex; flex-direction: column; gap: 6px; padding: 10px 12px 10px 0"><span style="{LAB}">Published</span><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 28px; line-height: 1">233</span><span style="display: flex; align-items: baseline; gap: 6px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; line-height: 1.3">{cellmark('background: #1E3A5F')}Unusually low</span></div>
<div style="display: flex; flex-direction: column; gap: 6px; padding: 10px 0 10px 12px; border-left: 1px solid #BDB7A8"><span style="{LAB}">Now</span><span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 28px; line-height: 1">234</span><span style="display: flex; align-items: baseline; gap: 6px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; line-height: 1.3">{cellmark('border-radius: 50%; background: #15130F')}Below its usual range</span></div>
</div>
<p style="{P18}">The city added one August report, which puts August back inside its usual range of 234 to 303. September is now one low month, not two, so the zip is no longer unusual.</p>
</div>
<a href="#changes" style="align-self: flex-start; display: flex; align-items: center; min-height: 44px; {LINK}">All 38 changes, as a data file</a>
</article>
'''
s = s[:i] + nov + s[j:]
open(f, 'w', encoding='utf-8').write(s)
# ---------- share cards
up = lambda v: int(math.ceil(round(v, 6))); dn = lambda v: int(math.floor(round(v, 6)))
f = P + 'AlmanacShareBrief.dc.html'; s = open(f, encoding='utf-8').read()
s = sub(s, 'Just below its usual range', 'Below its usual range'); s = sub(s, 'Usual range 181 to 257', 'Usual range 197 to 265')
s = sub(s, '78213 in October: 171 offenses reported, just below its usual 181 to 257', '78213 in October: 171 offenses reported, below its usual 197 to 265')
s = sub(s, 'left: 56.3%; width: 23.7%;', 'left: %.1f%%; width: %.1f%%;' % (197 / 265 * 80, (265 - 197) / 265 * 80)); s = sub(s, 'calc(53.2% - 6px)', 'calc(%.1f%% - 6px)' % (171 / 265 * 80))
open(f, 'w', encoding='utf-8').write(s)
f = P + 'AlmanacShareReceipt.dc.html'; s = open(f, encoding='utf-8').read()
s = sub(s, 'color: #B32A14"><span style="width: 9px; height: 9px; border-radius: 50%; background: #C8321A"></span>Unusually high', 'color: #1E3A5F"><span style="width: 9px; height: 9px; background: #1E3A5F"></span>Unusually low')
s = sub(s, '>78205</div>', '>78216</div>'); s = sub(s, '>354</div>', '>411</div>'); s = sub(s, 'Usual range 214 to 311', 'Usual range 443 to 583')
s = sub(s, 'left: 48.4%; width: 21.9%;', 'left: %.1f%%; width: %.1f%%;' % (443 / 583 * 80, (583 - 443) / 583 * 80))
s = sub(s, 'left: calc(80% - 6px); top: 0; width: 11px; height: 11px; border-radius: 50%; background: #C8321A;', 'left: calc(%.1f%% - 6px); top: 0; width: 11px; height: 11px; background: #1E3A5F;' % (411 / 583 * 80))
s = sub(s, '78205: 354 offenses reported in October, above its usual 214 to 311', '78216: 411 offenses reported in October, below its usual 443 to 583 for a second month')
s = sub(s, 'Most of the increase is drug offenses.', 'Most of the drop is theft.')
open(f, 'w', encoding='utf-8').write(s)
print('methods, faq, corrections, share cards written')
