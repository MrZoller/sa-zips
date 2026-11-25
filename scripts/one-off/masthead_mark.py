"""Put the postmark into the mockups.

    python scripts/one-off/masthead_mark.py <mockups dir> <logo dir>

- Front pages: the dated cut beside the name in the masthead. The strip above
  it keeps the month and drops "San Antonio, Texas", which the ring now says.
- Every other page: the plain cut beside "SA Zips" in the top strip.
- Share cards: the plain cut beside the name in the card's strip.

Every replacement must match exactly once, so a second run fails loudly.
"""
import re
import sys
from pathlib import Path

root, logo = Path(sys.argv[1]), Path(sys.argv[2])


def inner(name):
    text = (logo / name).read_text(encoding="utf-8")
    return re.sub(r"<title>.*?</title>", "", re.search(r"<svg[^>]*>(.*)</svg>", text, re.S).group(1))


def mark(name, size, label):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 512 512" role="img" aria-label="{label}" '
            f'style="display: block; flex: none">{inner(name)}</svg>')


PLAIN = "postmark-plain.svg"
NAME = "font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 68px; line-height: 0.95; letter-spacing: -0.03em"


def front(month_file, month_name):
    return [
        (f"<span>San Antonio, Texas</span><span>{month_name}</span>", f"<span>{month_name}</span>"),
        (f'<div style="{NAME}; text-align: center; padding-top: 4px">SA Zips</div>\n'
         '<div style="font-style: italic; font-size: 17px; text-align: center">Police data, zip by zip</div>',
         '<div style="display: flex; align-items: center; justify-content: center; gap: 12px; padding-top: 6px">'
         f'{mark(month_file, 92, f"Postmark: San Antonio, Texas, {month_name}")}'
         '<div style="display: flex; flex-direction: column; gap: 12px">'
         f'<div style="{NAME.replace("68px", "60px")}">SA Zips</div>'
         '<div style="font-style: italic; font-size: 17px">Police data, zip by zip</div></div></div>'),
    ]


HOME = '<a href="AlmanacFront.dc.html" style="display: flex; align-items: center; min-height: 44px; padding-right: 12px; font-weight: 700">SA Zips</a>'
HOME_NEW = ('<a href="AlmanacFront.dc.html" style="display: flex; align-items: center; gap: 7px; min-height: 44px; padding-right: 12px; font-weight: 700">'
            f'{mark(PLAIN, 20, "")}SA Zips</a>').replace(' role="img" aria-label=""', ' aria-hidden="true"')
CARD = "<span>SA Zips</span><span>October 2026</span>"
CARD_NEW = (f'<span style="display: flex; align-items: center; gap: 5px">{mark(PLAIN, 13, "")}SA Zips</span><span>October 2026</span>'
            ).replace(' role="img" aria-label=""', ' aria-hidden="true"')

EDITS = {
    "AlmanacFront.dc.html": front("postmark-2026-10.svg", "October 2026"),
    "AlmanacFrontQuiet.dc.html": front("postmark-2026-07.svg", "July 2026"),
    "AlmanacReceipt.dc.html": [
        ("<span>SA Zips · How we know</span>",
         (f'<span style="display: flex; align-items: center; gap: 7px">{mark(PLAIN, 20, "")}SA Zips · How we know</span>'
          ).replace(' role="img" aria-label=""', ' aria-hidden="true"')),
    ],
    "AlmanacShareBrief.dc.html": [(CARD, CARD_NEW)],
    "AlmanacShareReceipt.dc.html": [(CARD, CARD_NEW)],
}
for name in ("AlmanacBrief", "AlmanacBriefSmall", "AlmanacMethods", "AlmanacFaq", "AlmanacAbout", "AlmanacCorrections"):
    EDITS[f"{name}.dc.html"] = [(HOME, HOME_NEW)]

for name, edits in EDITS.items():
    path = root / name
    text = path.read_text(encoding="utf-8")
    for old, new in edits:
        if text.count(old) != 1:
            sys.exit(f"{name}: expected one match, found {text.count(old)}: {old[:70]!r}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print("edited", name)
