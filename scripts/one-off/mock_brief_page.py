"""One-off, November 26, 2026: bring the two brief mockups in line with each other where the built page showed they differed.

The page for a brief is built from one template, and the two mockups disagreed in small ways that no rule explains:

  * "How to read this" listed its lines in a different order on each. Both now give them in the order the page uses
    the terms: what a call is or what too few means, usual range, unusual, waits, no report, and last where the
    zip's police coverage stops. The 78239 mockup gains the line on "unusual", which it uses and had not explained.
  * The 78239 mockup's line on "too few to judge" said it covers "most single kinds of call". The page cannot count
    "most" without another rule, so it now says "the kinds of call listed as too few".
  * The 78213 mockup drew its charts of months 119px tall at the tallest month, and the 78239 mockup 118px.
    Both are 119px now, drawn by the page builder's own code.

Run from the repository root:  python scripts/one-off/mock_brief_page.py
It can be run again: a second run changes nothing.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sazips import counts, rules, sentences  # noqa: E402
from sazips.site import build  # noqa: E402

MOCKS = Path("design/mockups")
MONTH = "2026-10"
UI = sentences.Words.load("en").raw("ui.brief.read")
COUNTS = Path("tests/fixtures/counts-2026-11-25")


def footer_lines(text: str):
    """The lines of "How to read this": where they start and end in the file, and each line."""
    start = text.index(">How to read this</div>\n") + len(">How to read this</div>\n")
    end = text.index("<div style=\"margin-top: 6px;", start)
    return start, end, text[start:end].strip("\n").split("\n")


def reorder(text: str, order: list, add: dict) -> str:
    """Put the footer's lines in `order`, each named by how it starts. `add` gives a line the mockup did not have."""
    start, end, lines = footer_lines(text)
    out = []
    for opening in order:
        found = [line for line in lines if line.startswith("<div>" + opening)]
        assert len(found) <= 1, opening
        out.append(found[0] if found else f"<div>{add[opening]}</div>")
    assert len(out) == len(set(out)) and all(line in out for line in lines), "a footer line would be lost"
    return text[:start] + "\n".join(out) + "\n" + text[end:]


def chart(text: str, label: str, series: dict, first: str) -> str:
    """Redraw the chart of months whose spoken label starts with `label`, at the page builder's scale."""
    v = rules.judge(series, MONTH, first)
    drawn = build.long_chart(series, v, first)
    at = text.index(f'aria-label="{label}')
    bars_start = text.index("\n", at) + 1
    bars_end = text.index("\n", bars_start)
    bars = "".join(f'<div class="m{" now" if bar["now"] else ""}" style="height: {bar["height"]}px"></div>' for bar in drawn["bars"])
    assert text[bars_start:bars_end].count('class="m') == len(drawn["bars"])
    text = text[:bars_start] + bars + text[bars_end:]
    band = re.compile(r"bottom: \d+px; height: \d+px")
    where = band.search(text, bars_start)
    return text[:where.start()] + f'bottom: {drawn["band_bottom"]}px; height: {drawn["band_height"]}px' + text[where.end():]


def main():
    path = MOCKS / "AlmanacBrief.dc.html"
    path.write_text(reorder(path.read_text(), ["A call is", '"Usual range"', '"Unusual"', "Waits cover", '"No report"', "These are San Antonio Police"], {}))

    path = MOCKS / "AlmanacBriefSmall.dc.html"
    text = path.read_text()
    old, new = "Here that covers reported crime and most single kinds of call, not calls as a whole.", "Here that covers reported crime and the kinds of call listed as too few, not calls as a whole."
    if old in text:
        text = text.replace(old, new)
    assert text.count(new) == 1
    text = reorder(text, ['"Too few to judge"', '"Usual range"', '"Unusual"', "Waits cover", '"No report"', "These are San Antonio Police"], {'"Unusual"': UI["unusual"]})
    offenses, calls = counts.load(COUNTS / "offenses.csv"), counts.load(COUNTS / "calls.csv")
    text = chart(text, "Reported offenses a day", offenses.by_zip["78239"], offenses.first)
    text = chart(text, "Police calls a day", calls.by_zip["78239"], calls.first)
    path.write_text(text)


if __name__ == "__main__":
    main()
