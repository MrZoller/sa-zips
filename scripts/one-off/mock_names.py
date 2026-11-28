"""Rewrite the "Plain names" section of the methods mockup from the names the site holds.

The mockup showed three names of each kind and said the rest were still to come. Every name was approved on
November 28, 2026, so the built page lists them all, the first eight showing and the rest behind "Show all".
This puts the same eight rows and the same button on the mockup, in the mockup's own inline styles.

    python scripts/one-off/mock_names.py
"""

import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from sazips import sentences  # noqa: E402

MOCKUP = ROOT / "design" / "mockups" / "AlmanacMethods.dc.html"
GRID = "display: grid; grid-template-columns: minmax(0, 0.8fr) minmax(0, 1.4fr); align-items: baseline; column-gap: 12px; "
HEAD = f'<div style="{GRID}padding: 0 0 6px; font-family: \'Libre Franklin\', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"><span>{{says}}</span><span>{{label}}</span></div>'
ROW = (f'<div style="{GRID}padding: 10px 0; border-top: 1px solid #BDB7A8{{last}}"><span style="font-size: 18px; line-height: 1.3">{{says}}</span>'
       '<span style="font-family: \'Libre Franklin\', Arial, sans-serif; font-size: 13px; font-weight: 500; line-height: 1.3; color: #4A463D">{city}</span></div>')
BUTTON = ('<div style="display: flex"><button type="button" aria-expanded="false" style="display: flex; align-items: center; min-height: 44px; padding: 0; border: 0; '
          "background: transparent; cursor: pointer; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.06em; "
          'text-transform: uppercase; text-decoration: underline; color: #15130F">{label}</button></div>')
H3 = '<h3 style="margin: {top} 0 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 20px; line-height: 1.2">{text}</h3>'


def table(words, names: dict, show: str) -> str:
    page = words.raw("ui.methods")
    order = sorted(names, key=lambda city: (names[city]["label"].lower(), city))[:sentences.FOLD]
    rows = [ROW.format(says=html.escape(names[city]["label"]), city=html.escape(city), last="; border-bottom: 1px solid #BDB7A8" if city == order[-1] else "") for city in order]
    return "\n".join(['<div style="display: flex; flex-direction: column">', HEAD.format(says=html.escape(page["says"]), label=html.escape(page["label"], quote=False)), *rows, "</div>",
                      BUTTON.format(label=html.escape(show))])


def main():
    words = sentences.Words.load("en")
    page = words.raw("ui.methods.names")
    offenses, calls = words.raw("names.offenses"), words.raw("names.calls")
    text = MOCKUP.read_text()
    start = text.index("<section", text.rindex("<section", 0, text.index('id="names"')))
    end = text.index("</section>", start) + len("</section>")
    opening = text[start:text.index(">", start) + 1]
    h2 = text[text.index("<h2", start):text.index("</h2>", start) + 5]
    section = "\n".join([
        opening, h2, f'<p style="margin: 0; font-size: 18px; line-height: 1.45">{html.escape(page["intro"], quote=False)}</p>', "",
        H3.format(top="4px", text=html.escape(page["offenses"])), table(words, offenses, words.line("brief.types.show", count=words.count(len(offenses))).text), "",
        H3.format(top="8px", text=html.escape(page["calls"])), table(words, calls, words.line("brief.kinds.fold.show", count=words.count(len(calls))).text),
        "</section>"])
    MOCKUP.write_text(text[:start] + section + text[end:])
    print(f"{MOCKUP.name}: {len(offenses)} types of offense and {len(calls)} kinds of call, the first {sentences.FOLD} of each shown")


if __name__ == "__main__":
    main()
