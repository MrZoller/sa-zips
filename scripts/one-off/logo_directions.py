"""Write the logo directions board for the design canvas.

    python scripts/one-off/logo_directions.py <out.dc.html> [height] [numbers]

Six directions for a mark. Each is drawn twice: a plain cut for tab size and a
fuller cut where there is room. Everything is ink on paper. Red and navy are
never used: they mean unusually high and unusually low and nothing else.
"""
import sys

PAPER, INK, SOFT, BAR, HAIR, FILL, RED_TEXT = "#F3F0E8", "#15130F", "#4A463D", "#857F71", "#BDB7A8", "#E7E1D3", "#B32A14"
KICK = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase"
LABEL = f"font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: {SOFT}"
SYS = "font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
CUT = "style=\"font-variation-settings: 'opsz' 9\""
_n = [0]


def letters(text, x, y, size, fill, spacing=-0.5, family="Fraunces, Georgia, serif", weight=700):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" fill="{fill}" font-family="{family}" '
            f'font-weight="{weight}" font-size="{size}" letter-spacing="{spacing}" {CUT}>{text}</text>')


def mark(kind, big):
    """The inside of one icon on a 32 by 32 grid. `big` adds detail that tab size can't hold."""
    _n[0] += 1
    uid = f"a{_n[0]}"
    if kind == "postmark":
        out = f'<rect width="32" height="32" fill="{PAPER}"/>'
        if not big:
            return out + f'<circle cx="16" cy="16" r="12.4" fill="none" stroke="{INK}" stroke-width="2.4"/>' + letters("SA", 16, 20.5, 12.5, INK)
        out += f'<circle cx="16" cy="16" r="13.6" fill="none" stroke="{INK}" stroke-width="1.5"/>'
        out += f'<circle cx="16" cy="16" r="8.3" fill="none" stroke="{INK}" stroke-width="0.8"/>'
        out += f'<path id="{uid}t" d="M 5.4 16 A 10.6 10.6 0 0 1 26.6 16" fill="none"/><path id="{uid}b" d="M 4.2 16 A 11.8 11.8 0 0 0 27.8 16" fill="none"/>'
        face = f'fill="{INK}" font-family="\'Libre Franklin\', Arial, sans-serif" font-weight="700" font-size="3.3" letter-spacing="0.5"'
        out += f'<text {face}><textPath href="#{uid}t" startOffset="50%" text-anchor="middle">SAN ANTONIO</textPath></text>'
        out += f'<text {face}><textPath href="#{uid}b" startOffset="50%" text-anchor="middle">TEXAS</textPath></text>'
        return out + letters("SA", 16, 19.4, 9.5, INK, -0.3)
    if kind == "782":
        out = f'<rect width="32" height="32" fill="{INK}"/>'
        if not big:
            return out + letters("782", 16, 21.4, 15, PAPER, -0.9)
        out += letters("782", 16, 16.6, 15, PAPER, -0.9)
        for x in (9.2, 17.2):  # the two digits a reader fills in
            out += f'<rect x="{x}" y="20.6" width="5.6" height="6.4" fill="none" stroke="{PAPER}" stroke-width="1"/>'
        return out
    if kind == "receipt":
        teeth = " ".join(f"{x},{y}" for x, y in [(26, 26.5), (23.5, 29.5), (21, 26.5), (18.5, 29.5), (16, 26.5), (13.5, 29.5), (11, 26.5), (8.5, 29.5), (6, 26.5)])
        out = f'<rect width="32" height="32" fill="{INK}"/><polygon points="6,3 26,3 {teeth}" fill="{PAPER}"/>'
        out += letters("SA", 16, 14.4, 11.5, INK, -0.3)
        out += f'<rect x="9.5" y="17.6" width="13" height="1.6" fill="{INK}"/><rect x="9.5" y="21.4" width="8" height="1.6" fill="{INK}"/>'
        return out
    if kind == "tiles":
        # Six lots on a skewed grid, like parcels on a map, with one inked in.
        rows = [[(3, 5), (12, 3), (22, 4), (29, 6)], [(2, 14), (11, 13), (21, 15), (30, 13)], [(4, 27), (13, 28), (20, 26), (28, 28)]]
        w = 1.2 if big else 1.6
        out = f'<rect width="32" height="32" fill="{PAPER}"/>'
        for r in range(2):
            for c in range(3):
                pts = " ".join(f"{x},{y}" for x, y in (rows[r][c], rows[r][c + 1], rows[r + 1][c + 1], rows[r + 1][c]))
                fill = INK if (r, c) == (1, 1) else FILL
                out += f'<polygon points="{pts}" fill="{fill}" stroke="{INK}" stroke-width="{w}" stroke-linejoin="round"/>'
        return out
    if kind == "bars":
        out = f'<rect width="32" height="32" fill="{PAPER}"/>'
        dash = ' stroke-dasharray="2 1.4"' if big else ""
        for y in (9, 17):
            out += f'<line x1="2.5" y1="{y}" x2="29.5" y2="{y}" stroke="{INK}" stroke-width="{0.9 if big else 1.2}"{dash}/>'
        for i, top in enumerate((13, 10.5, 15, 12, 20.5)):
            out += f'<rect x="{4 + i * 5.2}" y="{top}" width="3.6" height="{28 - top}" fill="{INK if i == 4 else BAR}"/>'
        return out + f'<rect x="2.5" y="27.6" width="27" height="1.2" fill="{INK}"/>'
    if kind == "ruled":
        out = f'<rect width="32" height="32" fill="{PAPER}"/>' + letters("SA", 16, 19, 18, INK, -0.7)
        return out + f'<rect x="5" y="22.6" width="22" height="1.7" fill="{INK}"/><rect x="5" y="25.8" width="22" height="0.9" fill="{INK}"/>'
    raise ValueError(kind)


def icon(kind, size, big, style=""):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 32 32" role="img" aria-label="Logo option" '
            f'style="display: block; flex: none; {style}">{mark(kind, big)}</svg>')


def tab(kind, dark):
    strip, face, text = ("#202124", "#35363A", "#E8EAED") if dark else ("#DEE1E6", "#FFFFFF", "#202124")
    return (f'<div style="flex: 1; display: flex; flex-direction: column; gap: 5px">'
            f'<div style="background: {strip}; padding: 7px 8px 0">'
            f'<div style="display: flex; align-items: center; gap: 8px; padding: 8px 10px; background: {face}; border-radius: 8px 8px 0 0; {SYS}; font-size: 12px; color: {text}">'
            f'{icon(kind, 16, False)}<span style="white-space: nowrap">SA Zips</span></div></div>'
            f'<div style="{LABEL}">{"Dark tab" if dark else "Browser tab"}</div></div>')


def option(letter, name, kind, says, risk):
    return f'''<section style="display: flex; flex-direction: column; gap: 12px">
<div style="display: flex; align-items: center; gap: 10px; {KICK}"><span>{letter} · {name}</span><span style="flex: 1; border-top: 1px solid {INK}"></span></div>
<div style="display: flex; align-items: center; gap: 14px; padding: 4px 0 2px">{icon(kind, 64, True)}<div style="display: flex; flex-direction: column; gap: 2px"><div style="font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 38px; line-height: 1; letter-spacing: -0.02em">SA Zips</div><div style="font-size: 15px; line-height: 1.2; font-style: italic">Police data, zip by zip</div></div></div>
<div style="display: flex; gap: 12px; align-items: flex-start">
<div style="flex: none; display: flex; flex-direction: column; gap: 5px"><div style="width: 84px; height: 92px; background: #8E9AA8; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 5px">{icon(kind, 60, True, "border-radius: 13.5px")}<span style="{SYS}; font-size: 11px; color: #FFFFFF">SA Zips</span></div><div style="{LABEL}">Home screen</div></div>
<div style="flex: 1; display: flex; flex-direction: column; gap: 10px">{tab(kind, False)}{tab(kind, True)}</div>
</div>
<p style="margin: 0; font-size: 18px; line-height: 1.45">{says}</p>
<p style="margin: 0; font-size: 16px; line-height: 1.45; color: {SOFT}">{risk}</p>
</section>'''


OPTIONS = [
    ("1", "Postmark", "postmark",
     "Zip codes come from the mail. A postmark gives a place and a date, which is what every page here is.",
     "The risk: a round stamp can look official, and this site is not."),
    ("2", "782", "782",
     "Every San Antonio zip code starts with 782. The two empty boxes are the reader's own.",
     "The risk: locals get it at once and nobody else does. Three digits are tight at tab size."),
    ("3", "Receipt", "receipt",
     "Every claim has a receipt, and that is what sets the site apart. The torn edge keeps its shape when small.",
     "The risk: it could pass for a shopping or expenses app."),
    ("4", "Zip tiles", "tiles",
     "The map in miniature: a handful of neighbors, with one picked out.",
     "The risk: picking one out can look like singling a place out, which the site never does."),
    ("5", "Monthly bars", "bars",
     "The chart behind every receipt: months side by side, the usual range marked, this month in black.",
     "The risk: bars say \"statistics\" in general. Plenty of data sites use them."),
    ("6", "SA, ruled", "ruled",
     "The masthead in miniature: the letters over its double rule.",
     "The risk: none to speak of. It is the safest and the least new."),
]
ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else None
if ONLY:
    OPTIONS = [o for o in OPTIONS if o[0] in ONLY]

BODY = f'''<div style="width: 390px; box-sizing: border-box; padding: 20px 20px 28px; background: {PAPER}; color: {INK}; font-family: Newsreader, Georgia, serif; display: flex; flex-direction: column; gap: 30px">
<header style="display: flex; flex-direction: column; gap: 10px">
<div style="{KICK}; color: {RED_TEXT}">Logo</div>
<h1 style="margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 34px; line-height: 1.02; letter-spacing: -0.02em">Six directions for a mark.</h1>
<p style="margin: 0; font-size: 18px; line-height: 1.4; font-style: italic">Each is shown beside the name, on a phone's home screen and in a browser tab. The tab gets a plainer cut of the same mark.</p>
<div style="border-top: 1px solid {INK}; border-bottom: 1px solid {INK}; height: 3px"></div>
</header>
{chr(10).join(option(*o) for o in OPTIONS)}
<footer style="border-top: 1px solid {INK}; padding-top: 12px; font-size: 16px; line-height: 1.45; color: {SOFT}">Left out on purpose: badges, shields, stars, sirens, map pins and the Alamo. Each would suggest the police, the city, or a verdict on a place.</footer>
</div>'''

PAGE = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Logo directions, Almanac</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&amp;family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&amp;family=Libre+Franklin:wght@500;600;700&amp;display=swap">
<style>
body{{margin:0;background:{PAPER}}}
</style>
</helmet>
{BODY}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":390,"height":HEIGHT}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''

height = sys.argv[2] if len(sys.argv) > 2 else "3000"
open(sys.argv[1], "w", encoding="utf-8").write(PAGE.replace("HEIGHT", height))
