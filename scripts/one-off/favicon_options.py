"""Write the favicon options board for the design canvas.

    python scripts/one-off/favicon_options.py <out.dc.html> [height] [letters]

Four options: two marks (the range bar, the letters SA) on two grounds
(paper, ink). Red and navy are never used: they mean unusually high and
unusually low and nothing else.
"""
import sys

PAPER, INK, SOFT, BAR, HAIR, RED_TEXT = "#F3F0E8", "#15130F", "#4A463D", "#857F71", "#BDB7A8", "#B32A14"
KICK = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase"
LABEL = f"font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: {SOFT}"
SYS = "font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"


def mark(kind, ground):
    """The inside of one icon, on a 32 by 32 grid."""
    bg, fg = (PAPER, INK) if ground == "paper" else (INK, PAPER)
    out = f'<rect width="32" height="32" fill="{bg}"/>'
    if kind == "bar":
        # The range bar: the usual range as a band, this month as a bead on it.
        out += f'<rect x="3" y="13" width="26" height="6" fill="{fg}"/>'
        out += f'<circle cx="17.5" cy="16" r="8" fill="{bg}"/><circle cx="17.5" cy="16" r="6" fill="{fg}"/>'
    else:
        face = 'text-anchor="middle" fill="%s" font-family="Fraunces, Georgia, serif" font-weight="700"' % fg
        cut = "style=\"font-variation-settings: 'opsz' 9\""
        if kind == "sa":
            out += f'<text x="16" y="22.6" {face} font-size="19" letter-spacing="-0.7" {cut}>SA</text>'
        else:  # "stack": SA over Zips
            out += f'<text x="16" y="14.4" {face} font-size="15" letter-spacing="-0.5" {cut}>SA</text>'
            out += f'<text x="16" y="26.8" {face} font-size="12.5" letter-spacing="-0.3" {cut}>Zips</text>'
    return out


def icon(kind, ground, size, style=""):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 32 32" role="img" aria-label="Icon option" '
            f'style="display: block; flex: none; {style}">{mark(kind, ground)}</svg>')


def tab(kind, ground, dark):
    strip, face, text = ("#202124", "#35363A", "#E8EAED") if dark else ("#DEE1E6", "#FFFFFF", "#202124")
    return (f'<div style="flex: 1; display: flex; flex-direction: column; gap: 5px">'
            f'<div style="background: {strip}; padding: 7px 8px 0">'
            f'<div style="display: flex; align-items: center; gap: 8px; padding: 8px 10px; background: {face}; border-radius: 8px 8px 0 0; {SYS}; font-size: 12px; color: {text}">'
            f'{icon(kind, ground, 16)}<span style="white-space: nowrap">SA Zips</span></div></div>'
            f'<div style="{LABEL}">{"Dark tab" if dark else "Browser tab"}</div></div>')


def option(letter, name, kind, ground, note, large=None):
    large = large or kind
    edge = f"box-shadow: 0 0 0 1px {HAIR}" if ground == "paper" else ""
    return f'''<section style="display: flex; flex-direction: column; gap: 12px">
<div style="display: flex; align-items: center; gap: 10px; {KICK}"><span>{letter} · {name}</span><span style="flex: 1; border-top: 1px solid {INK}"></span></div>
<div style="display: flex; gap: 12px">{tab(kind, ground, False)}{tab(kind, ground, True)}</div>
<div style="display: flex; gap: 14px; align-items: flex-start">
<div style="flex: none; display: flex; flex-direction: column; gap: 5px"><div style="width: 84px; height: 92px; background: #8E9AA8; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 5px">{icon(large, ground, 60, "border-radius: 13.5px")}<span style="{SYS}; font-size: 11px; color: #FFFFFF">SA Zips</span></div><div style="{LABEL}">Home screen</div></div>
<div style="flex: none; display: flex; flex-direction: column; gap: 5px"><div style="height: 92px; display: flex; align-items: center">{icon(kind, ground, 32, edge)}</div><div style="{LABEL}">Bookmark</div></div>
<p style="flex: 1; margin: 0; font-size: 16px; line-height: 1.45; color: {SOFT}">{note}</p>
</div>
</section>'''


OPTIONS = [
    ("A", "Range bar on paper", "bar", "paper",
     "The site's own mark: a band for the usual range and a dot for this month, inside it. It says \"normal\", which most months are."),
    ("B", "Range bar on ink", "bar", "ink",
     "The same mark reversed. It stands out more in a row of tabs and fills a home-screen tile like an app icon."),
    ("C", "SA on paper", "sa", "paper",
     "The masthead's letters. Anyone can read it, but two letters are small at tab size."),
    ("D", "SA on ink", "sa", "ink",
     "The letters reversed. The strongest at tab size, and the least particular to this site."),
    ("E", "SA over Zips, every size", "stack", "ink",
     "The whole name. It reads well on a home screen. In a tab, \"Zips\" is under three pixels a letter: you can see it is there, but you can't read it."),
    ("F", "SA in the tab, the name on the phone", "sa", "ink",
     "Two sizes of one mark: SA where space is tight, SA over Zips where there is room.", "stack"),
    ("G", "The same on paper", "sa", "paper",
     "Option F on the paper color. Quieter in a row of tabs, and closest to the masthead.", "stack"),
]
ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else None
if ONLY:
    OPTIONS = [o for o in OPTIONS if o[0] in ONLY]

BODY = f'''<div style="width: 390px; box-sizing: border-box; padding: 20px 20px 28px; background: {PAPER}; color: {INK}; font-family: Newsreader, Georgia, serif; display: flex; flex-direction: column; gap: 26px">
<header style="display: flex; flex-direction: column; gap: 10px">
<div style="{KICK}; color: {RED_TEXT}">Favicon</div>
<h1 style="margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 34px; line-height: 1.02; letter-spacing: -0.02em">Options for the tab icon.</h1>
<p style="margin: 0; font-size: 18px; line-height: 1.4; font-style: italic">Each is shown at the size it would really appear: in a browser tab, in a dark tab, on a phone's home screen and as a bookmark.</p>
<div style="border-top: 1px solid {INK}; border-bottom: 1px solid {INK}; height: 3px"></div>
</header>
{chr(10).join(option(*o) for o in OPTIONS)}
<footer style="border-top: 1px solid {INK}; padding-top: 12px; font-size: 16px; line-height: 1.45; color: {SOFT}">All of them are black on the paper color. Red and navy are kept for unusually high and unusually low, so no icon uses them.</footer>
</div>'''

PAGE = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Favicon options, Almanac</title>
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

height = sys.argv[2] if len(sys.argv) > 2 else "1600"
open(sys.argv[1], "w", encoding="utf-8").write(PAGE.replace("HEIGHT", height))
