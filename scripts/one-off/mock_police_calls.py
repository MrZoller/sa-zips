"""One-off, November 26, 2026: head the 78213 brief's section on calls "Police calls", as the 78239 mockup does.

The two brief mockups laid this section out differently. The owner chose one layout for every brief: the heading
"Police calls", like "Reported crime" before it, then the month's count, its usual range and the change from last
year, then the chart. The 78213 mockup had headed it "Is this month unusual?" and left the totals to its five sentences.

  * The section's top is rewritten from the page builder's own figures and words.
  * One sentence of the old caption stays under the chart, because it says something the totals do not: where the
    two black bars sit against the range. It is there only when one of them is outside it.
  * The section now says what a call is, so the line that said so at the foot of the page goes.

Run from the repository root:  python scripts/one-off/mock_police_calls.py
It can be run again: a second run changes nothing.
"""
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sazips import areas, brief, sentences  # noqa: E402
from sazips.site import build  # noqa: E402

FIXTURES = Path("tests/fixtures")
MOCK = Path("design/mockups/AlmanacBrief.dc.html")
SANS = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"
H2 = '<h2 style="margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 26px; line-height: 1.15; letter-spacing: -0.01em">{}</h2>'
NOTE = '<p style="margin: 0; font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">{}</p>'
FIGURE = "font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 28px; line-height: 1"
CELLS = ("display: flex; flex-direction: column; gap: 6px; padding-right: 14px",
         "display: flex; flex-direction: column; gap: 6px; padding-left: 14px; border-left: 1px solid #BDB7A8")


def section_top(calls: dict) -> str:
    said = html.escape
    cells = "\n".join(f'<div style="{style}"><span style="{SANS}">{said(cell["label"])}</span><span style="{FIGURE}">{said(cell["value"])}</span>'
                      f'<span style="{SANS}">{said(cell["note"])}</span></div>' for style, cell in zip(CELLS, calls["cells"]))
    bars = "".join(f'<div class="m{" now" if bar["now"] else ""}" style="height: {bar["height"]}px"></div>' for bar in calls["chart"]["bars"])
    chart = calls["chart"]
    out = [
        H2.format(said(calls["heading"])),
        "<div style=\"display: flex; align-items: center; gap: 8px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; "
        'letter-spacing: 0.14em; text-transform: uppercase"><span aria-hidden="true" style="width: 11px; height: 11px; border-radius: 50%; background: #15130F"></span>'
        f'{said(calls["status"]["label"])}</div>',
        NOTE.format(said(calls["intro"])),
        '<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr))">', cells, "</div>",
        f'<div role="img" aria-label="{said(chart["alt"])}" style="position: relative; height: 120px; display: flex; align-items: flex-end; gap: 3px; border-bottom: 1px solid #15130F">',
        bars,
        f'<div aria-hidden="true" style="position: absolute; left: 0; right: 0; bottom: {chart["band_bottom"]}px; height: {chart["band_height"]}px; '
        'border-top: 1px dashed #15130F; border-bottom: 1px dashed #15130F; box-sizing: border-box"></div>',
        "</div>",
        f'<div style="display: flex; justify-content: space-between; {SANS}">' + "".join(f"<span>{said(month)}</span>" for month in chart["axis"]) + "</div>",
    ]
    if calls["caption"]:
        out.append(NOTE.format(said(calls["caption"])))
    return "\n".join(out) + "\n"


def main():
    tables = build.load_tables(FIXTURES / "counts-2026-11-25/offenses.csv", FIXTURES / "counts-2026-11-25/calls.csv", FIXTURES / "types-2026-11-25/worked-examples.csv",
                               FIXTURES / "calls-2026-11-25/waits.csv", FIXTURES / "calls-2026-11-25/outcomes.csv", FIXTURES / "calls-2026-11-25/starts.csv",
                               FIXTURES / "calls-2026-11-25/city-waits.csv")
    page = build.brief_context(brief.build(tables, "78213", "2026-10"), tables, areas.load(FIXTURES / "areas-2026-11-25/areas.csv"),
                               "2026-11-24", sentences.Words.load("en"))
    assert page["calls"]["status"]["side"] == "inside"   # the status marker written above is the solid circle
    text = MOCK.read_text()
    old, new = H2.format("Is this month unusual?"), H2.format("Police calls")
    start = text.index(old if old in text else new)
    end = text.index("\n<!-- kinds of call", start)
    text = text[:start] + section_top(page["calls"]) + text[end:]
    text = text.replace("<div>A call is a request for police, not a confirmed crime.</div>\n", "")
    assert "A call is a request for police, not a confirmed crime. The dashed lines" in text
    MOCK.write_text(text)


if __name__ == "__main__":
    main()
