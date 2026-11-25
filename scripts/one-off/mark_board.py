"""Write the board that presents the chosen mark on the design canvas.

    python scripts/one-off/mark_board.py <dir with the mark's SVGs> <out.dc.html> [height]
"""
import re
import sys
from pathlib import Path

PAPER, INK, SOFT, HAIR, FILL, RED_TEXT = "#F3F0E8", "#15130F", "#4A463D", "#BDB7A8", "#E7E1D3", "#B32A14"
KICK = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase"
LABEL = f"font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: {SOFT}"
SYS = "font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"

src = Path(sys.argv[1])


def inner(name):
    """The drawing inside one of the mark's SVG files, without its outer tag or title."""
    text = (src / name).read_text(encoding="utf-8")
    return re.sub(r"<title>.*?</title>", "", re.search(r"<svg[^>]*>(.*)</svg>", text, re.S).group(1))


FULL, TILE, PLAIN, TAB = inner("postmark.svg"), inner("postmark-tile.svg"), inner("postmark-plain.svg"), inner("favicon.svg")


def mark(body, size, style="", label="SA Zips mark"):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 512 512" role="img" aria-label="{label}" '
            f'style="display: block; flex: none; {style}">{body}</svg>')


def dated(size):
    """An idea, drawn with live text: the month of the edition in the middle of the ring."""
    face = f'fill="{INK}" font-family="\'Libre Franklin\', Arial, sans-serif" font-weight="700"'
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 32 32" role="img" aria-label="Postmark dated October 2026" style="display: block; flex: none">'
            f'<circle cx="16" cy="16" r="13.6" fill="none" stroke="{INK}" stroke-width="1.5"/><circle cx="16" cy="16" r="8.3" fill="none" stroke="{INK}" stroke-width="0.8"/>'
            f'<path id="dt" d="M 6.45 16 A 9.55 9.55 0 0 1 25.55 16" fill="none"/><path id="db" d="M 4 16 A 12 12 0 0 0 28 16" fill="none"/>'
            f'<text {face} font-size="3.3" letter-spacing="0.5"><textPath href="#dt" startOffset="50%" text-anchor="middle">SAN ANTONIO</textPath></text>'
            f'<text {face} font-size="3.3" letter-spacing="0.5"><textPath href="#db" startOffset="50%" text-anchor="middle">TEXAS</textPath></text>'
            f'<text x="16" y="15.1" text-anchor="middle" {face} font-size="4.6" letter-spacing="0.3">OCT</text>'
            f'<rect x="11.2" y="16.15" width="9.6" height="0.45" fill="{INK}"/>'
            f'<text x="16" y="20.4" text-anchor="middle" {face} font-size="4.1" letter-spacing="0.2">2026</text></svg>')


def tab(dark):
    strip, face, text = ("#202124", "#35363A", "#E8EAED") if dark else ("#DEE1E6", "#FFFFFF", "#202124")
    return (f'<div style="flex: 1; display: flex; flex-direction: column; gap: 5px">'
            f'<div style="background: {strip}; padding: 7px 8px 0">'
            f'<div style="display: flex; align-items: center; gap: 8px; padding: 8px 10px; background: {face}; border-radius: 8px 8px 0 0; {SYS}; font-size: 12px; color: {text}">'
            f'{mark(TAB, 16)}<span style="white-space: nowrap">SA Zips</span></div></div>'
            f'<div style="{LABEL}">{"Dark tab" if dark else "Browser tab"}</div></div>')


def label(text, count=""):
    tail = f"<span>{count}</span>" if count else ""
    return f'<div style="display: flex; align-items: center; gap: 10px; {KICK}"><span>{text}</span><span style="flex: 1; border-top: 1px solid {INK}"></span>{tail}</div>'


def row(term, meaning, last=False):
    edge = "" if last else f"border-bottom: 1px solid {HAIR}; "
    return (f'<div style="display: flex; flex-direction: column; gap: 4px; padding: 12px 0; {edge}">'
            f'<span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 22px; line-height: 1.2">{term}</span>'
            f'<span style="font-size: 18px; line-height: 1.45">{meaning}</span></div>')


BODY = f'''<div style="width: 390px; box-sizing: border-box; padding: 20px 20px 28px; background: {PAPER}; color: {INK}; font-family: Newsreader, Georgia, serif; display: flex; flex-direction: column; gap: 28px">
<header style="display: flex; flex-direction: column; gap: 10px">
<div style="{KICK}; color: {RED_TEXT}">The mark</div>
<h1 style="margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 40px; line-height: 1; letter-spacing: -0.02em">A postmark.</h1>
<p style="margin: 0; font-size: 18px; line-height: 1.4; font-style: italic">Zip codes come from the mail. A postmark gives a place and a date, which is what every page here is.</p>
<div style="border-top: 1px solid {INK}; border-bottom: 1px solid {INK}; height: 3px"></div>
</header>

<section style="display: flex; flex-direction: column; gap: 14px">
{label("Full cut")}
<div style="display: flex; justify-content: center; padding: 6px 0">{mark(FULL, 216)}</div>
<p style="margin: 0; font-size: 18px; line-height: 1.45">Two rings, the city and the state around them, and SA in the middle. For 48px and up: a phone's home screen, share images, print.</p>
</section>

<section style="display: flex; flex-direction: column; gap: 14px">
{label("Plain cut")}
<div style="display: flex; align-items: center; gap: 18px">{mark(PLAIN, 72)}{mark(PLAIN, 32)}{mark(PLAIN, 16)}</div>
<p style="margin: 0; font-size: 18px; line-height: 1.45">One ring and SA. For browser tabs and anything under 48px, where the lettering around the ring would smudge.</p>
</section>

<section style="display: flex; flex-direction: column; gap: 14px">
{label("At real size")}
<div style="display: flex; gap: 12px; align-items: flex-start">
<div style="flex: none; display: flex; flex-direction: column; gap: 5px"><div style="width: 84px; height: 92px; background: #8E9AA8; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 5px">{mark(TILE, 60, "border-radius: 13.5px")}<span style="{SYS}; font-size: 11px; color: #FFFFFF">SA Zips</span></div><div style="{LABEL}">Home screen</div></div>
<div style="flex: 1; display: flex; flex-direction: column; gap: 10px">{tab(False)}{tab(True)}</div>
</div>
</section>

<section style="display: flex; flex-direction: column; gap: 14px">
{label("With the name")}
<div style="display: flex; align-items: center; gap: 14px">{mark(FULL, 68)}<div style="display: flex; flex-direction: column; gap: 2px"><div style="font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 38px; line-height: 1; letter-spacing: -0.02em">SA Zips</div><div style="font-size: 15px; line-height: 1.2; font-style: italic">Police data, zip by zip</div></div></div>
</section>

<section style="display: flex; flex-direction: column; gap: 2px">
{label("Rules")}
<div style="display: flex; flex-direction: column">
{row("Ink on paper", "Black on the paper color, or the reverse. Never red or navy, which mean unusually high and unusually low and nothing else.")}
{row("A place, nothing more", 'Nothing is added to it: no star, no seal, no "official", no "City of". The site is independent, and the mark must not suggest otherwise.')}
{row("Room around it", "Keep clear space on every side at least as wide as the gap between its two rings.")}
{row("Not a status", "It never stands in for the circle and square that mark a zip as normal, high or low.")}
{row("No fonts needed", "Every letter in the files is an outline, so the mark looks the same everywhere.", last=True)}
</div>
</section>

<section style="display: flex; flex-direction: column; gap: 14px">
{label("An idea, not applied")}
<div style="display: flex; flex-direction: column; gap: 10px; padding: 14px; background: {FILL}">
<div style="display: flex; justify-content: space-between; gap: 10px; padding-bottom: 8px; border-bottom: 1px solid {INK}; {KICK}"><span>San Antonio, Texas</span><span>Español</span></div>
<div style="display: flex; align-items: center; gap: 14px; padding: 4px 0">{dated(84)}<div style="display: flex; flex-direction: column; gap: 2px"><div style="font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 44px; line-height: 0.95; letter-spacing: -0.02em">SA Zips</div><div style="font-size: 16px; line-height: 1.2; font-style: italic">Police data, zip by zip</div></div></div>
<div style="border-top: 1px solid {INK}; border-bottom: 1px solid {INK}; height: 3px"></div>
</div>
<p style="margin: 0; font-size: 18px; line-height: 1.45">In the masthead, the middle of the ring could carry the month of the edition, so each month is postmarked. No screen uses this yet.</p>
</section>

<footer style="border-top: 1px solid {INK}; padding-top: 12px; font-size: 16px; line-height: 1.45; color: {SOFT}">The files are in the repository under design/logo: favicon.svg, favicon.ico, apple-touch-icon.png, icon-192.png, icon-512.png and postmark.svg.</footer>
</div>'''

PAGE = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The mark, Almanac</title>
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

height = sys.argv[3] if len(sys.argv) > 3 else "2600"
Path(sys.argv[2]).write_text(PAGE.replace("HEIGHT", height), encoding="utf-8")
