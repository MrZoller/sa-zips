"""One-off, November 26, 2026: bring the two brief mockups in line with two decisions.

  * "How it ends" lists every kind of call with 50 calls, most calls first. The mockup shows the first eight
    rows a phone shows, the button that opens the rest, the sentence under the list and why the list stops.
  * Waits by hour show every hour with 50 timed calls. The slowest hour is ink, never red.

Every figure is read from the tables pinned under tests/fixtures/calls-2026-11-25, by the engine's own code.
Run from the repository root:  python scripts/one-off/mock_list_and_hours.py

It can be run again: it replaces what it wrote. It was, the same day, when the line for an hour went from 100
timed calls to 50 (docs/hour-minimum-test.md).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sazips import months, outcomes, sentences, starts, waits  # noqa: E402

TABLES = Path("tests/fixtures/calls-2026-11-25")
MOCKS = Path("design/mockups")
YEAR = months.span("2025-11", "2026-10")
WORDS = sentences.Words.load("en")
WAITS, OUTCOMES = waits.load(TABLES / "waits.csv"), outcomes.load(TABLES / "outcomes.csv")
BY_OFFICERS = starts.load(TABLES / "starts.csv").by_officers(YEAR)

SANS = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"
NOTE = '<p style="margin: 0; font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">{}</p>'
SAID = '<p style="margin: 0; font-size: 18px; line-height: 1.45">{}</p>'
BUTTON = ('<div style="display: flex"><button type="button" aria-expanded="false" style="display: flex; align-items: center; min-height: 44px; padding: 0; '
          "border: 0; background: transparent; cursor: pointer; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; "
          'letter-spacing: 0.06em; text-transform: uppercase; text-decoration: underline; color: #15130F">{}</button></div>')
SEGMENTS = (("report", "#15130F"), ("no_report", "#E7E1D3"), ("cancelled", "#857F71"))


def row(kind, segment) -> str:
    ending, label = kind.ending, WORDS.call(kind.name)["label"]
    parts = "".join(segment.format(share=ending.percent(how), colour=colour) for how, colour in SEGMENTS if ending.percent(how))
    return ('<div style="display: flex; flex-direction: column; gap: 6px"><div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px">'
            f'<span style="font-size: 18px">{label} <span style="{SANS}">{ending.calls:,} calls</span></span>'
            f'<span style="font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 22px; line-height: 1">{ending.percent("report")}%</span></div>'
            f'<div aria-hidden="true" style="display: flex; border: 1px solid #15130F">{parts}</div></div>')


def the_list(zip_code: str, segment: str) -> str:
    listing = outcomes.listing(OUTCOMES, YEAR, [zip_code], BY_OFFICERS)
    notes = sentences.ended_notes(WORDS, listing)
    rows = "\n".join(row(kind, segment) for kind in listing.people[:sentences.FOLD])
    out = ['<div style="display: flex; flex-direction: column; gap: 14px">', rows, "</div>"]
    if notes["show"]:
        out.append(BUTTON.format(notes["show"].text))
    out += [SAID.format(sentences.ended(WORDS, listing).text), NOTE.format(notes["smaller"].text)]
    return "\n".join(out)


def the_hours(zip_code: str) -> str:
    by_hour = WAITS.waited(YEAR, [zip_code]).by_hour
    lines = sentences.hours(WORDS, by_hour)
    timed = {hour: reading.median for hour, reading in by_hour.items() if reading.median is not None}
    slowest = min(timed, key=lambda hour: (-timed[hour], hour))
    bars = "".join(f'<div class="m{" now" if hour == slowest else ""}" style="height: {int(timed[hour] / timed[slowest] * 100 + 0.5) if hour in timed else 0}px"></div>'
                   for hour in range(24))
    said = lines[0].text.replace(f"around {WORDS.hour(slowest)}", f"around <strong>{WORDS.hour(slowest)}</strong>")
    out = ['<h3 style="margin: 8px 0 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 20px; line-height: 1.2">Typical wait by hour of the call</h3>',
           f'<div role="img" aria-label="Typical non-emergency wait by hour of the call. {" ".join(line.text for line in lines)}" '
           f'style="height: 100px; display: flex; align-items: flex-end; gap: 3px; border-bottom: 1px solid #15130F">\n{bars}\n</div>',
           f'<div style="display: flex; justify-content: space-between; {SANS}"><span>12 am</span><span>6 am</span><span>12 pm</span><span>6 pm</span><span>11 pm</span></div>']
    if len(timed) < 24:
        out.append(f'<p style="margin: 0; {SANS}">No bar: under {waits.ENOUGH_IN_AN_HOUR} timed calls</p>')
    out.append(SAID.format(said))
    out += [NOTE.format(line.text) for line in lines[1:]]
    return "\n".join(out)


def between(text: str, start: str, end: str, new: str) -> str:
    """Replace what lies from `start` up to `end`, both found once after each other; `start` is replaced and `end` kept."""
    a = text.index(start)
    b = text.index(end, a)
    assert text.count(start) == 1, start
    return text[:a] + new + text[b:]


def main():
    # 78213: the hour chart from its heading to the end of the section, then the list from its rows to the end of the section.
    path = MOCKS / "AlmanacBrief.dc.html"
    text = path.read_text()
    text = between(text, '<h3 style="margin: 8px 0 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 20px; line-height: 1.2">Typical wait by hour of the call</h3>',
                   "</section>", the_hours("78213") + "\n")
    start = text.index('<div style="display: flex; flex-direction: column; gap: 14px">', text.index("What people call about, and how it ends"))
    end = text.index("</section>", start)
    text = text[:start] + the_list("78213", '<div class="seg" style="flex: {share} 0 0; background: {colour}"></div>') + "\n" + text[end:]
    assert 'class="m high"' not in text
    text = text.replace(".m.high{background:#C8321A}\n", "")   # no red bar is left on this screen
    path.write_text(text)

    # 78239: the same list, and a chart of the hours that have their 100, added after the sentence on waits over an hour.
    path = MOCKS / "AlmanacBriefSmall.dc.html"
    text = path.read_text()
    anchor = '<p style="margin: 0; font-size: 18px; line-height: 1.45">About 1 in 6 non-emergency calls waited more than an hour.</p>\n'
    assert text.count(anchor) == 1
    heading = '<h3 style="margin: 8px 0 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 20px; line-height: 1.2">Typical wait by hour of the call</h3>'
    if heading in text:   # run before: replace the chart it wrote
        text = between(text, heading, "</section>", the_hours("78239") + "\n")
    else:
        text = text.replace(anchor, anchor + "\n" + the_hours("78239") + "\n")
    text = text.replace("Last 12 months, for call types with at least 50 calls. Share of calls that led to a written report.",
                        "Last 12 months. Share of calls that led to a written report.")
    start = text.index('<div style="display: flex; flex-direction: column; gap: 14px">', text.index("What people call about, and how it ends"))
    end = text.index("</section>", start)
    text = text[:start] + the_list("78239", '<div style="height: 10px; flex: {share} 0 0; background: {colour}"></div>') + "\n" + text[end:]
    text = text.replace("Reported crime is not broken down by type, and waits are not shown hour by hour. There are too few of each to read fairly.",
                        "Reported crime is not broken down by type. There are too few of each type to read fairly.")
    assert text.count("Reported crime is not broken down by type. There are too few of each type to read fairly.") == 1
    path.write_text(text)


if __name__ == "__main__":
    main()
