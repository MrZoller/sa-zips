"""One-off, November 26, 2026: write the section on reported crime on both brief mockups from the page builder's figures.

The section was built for the page, and three things about it were settled on the way (docs/spec.md, The brief):

  * "By type, last 12 months" lists every type of offense, behind the fold a long list has everywhere. The mockup
    had listed the seven with a plain name. A change is a percent from 30 offenses the year before, and otherwise
    that year's count: "Homicide Offenses 5, up 400%" is not something the site should say.
  * The 78239 mockup gave no types and no years, and a section on what it left out. It now has both lists, and
    that section is gone: nothing is left out.
  * Every brief ends the section with the button that opens the month's records at the city. Only 78239 had it.

Each section is rewritten whole, in the mockup's own inline styles, so the built page can be compared with it.
Run from the repository root:  python scripts/one-off/mock_reported_crime.py
It can be run again: a second run changes nothing.
"""
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sazips import areas, brief, catalogue, sentences  # noqa: E402
from sazips.site import build  # noqa: E402

MOCKS = Path("design/mockups")
SANS = "font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 500; color: #4A463D"
SECTION = '<section style="display: flex; flex-direction: column; gap: 14px; border-top: 1px solid #15130F; padding-top: 14px">'
H2 = '<h2 style="margin: 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 26px; line-height: 1.15; letter-spacing: -0.01em">{}</h2>'
H3 = '<h3 style="margin: 8px 0 0; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 20px; line-height: 1.2">{}</h3>'
NOTE = '<p style="margin: 0; font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">{}</p>'
SAID = '<p style="margin: 0; font-size: 18px; line-height: 1.45">{}</p>'
FIGURE = "font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: {}px; line-height: 1"
CELLS = ("display: flex; flex-direction: column; gap: 6px; padding-right: 14px",
         "display: flex; flex-direction: column; gap: 6px; padding-left: 14px; border-left: 1px solid #BDB7A8")
MARKS = {"few": "border-radius: 50%; border: 2px solid #15130F; box-sizing: border-box"}
SOLID = "border-radius: 50%; background: #15130F"
SHOW = ('<div style="display: flex"><button type="button" aria-expanded="false" style="display: flex; align-items: center; min-height: 44px; padding: 0; '
        "border: 0; background: transparent; cursor: pointer; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; "
        'letter-spacing: 0.06em; text-transform: uppercase; text-decoration: underline; color: #15130F">{}</button></div>')
BUTTON = ('<a class="btn" href="{href}" style="display: flex; align-items: center; justify-content: center; min-height: 48px; padding: 0 16px; background: #15130F; '
          "color: #F3F0E8; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; "
          'text-decoration: none; text-align: center">{label}</a>')
said = html.escape


def section(ui: dict, crime: dict) -> str:
    assert crime["status"]["side"] in ("inside", "above", "below", "few")   # neither mockup's crime is flagged, so no red or navy marker
    cells = "\n".join(f'<div style="{style}"><span style="{SANS}">{said(cell["label"])}</span><span style="{FIGURE.format(28)}">{said(cell["value"])}</span>'
                      f'<span style="{SANS}">{said(cell["note"])}</span></div>' for style, cell in zip(CELLS, crime["cells"]))
    chart = crime["chart"]
    bars = "".join(f'<div class="m{" now" if bar["now"] else ""}" style="height: {bar["height"]}px"></div>' for bar in chart["bars"])
    out = [
        SECTION, H2.format(said(ui["heading"])),
        "<div style=\"display: flex; align-items: center; gap: 8px; font-family: 'Libre Franklin', Arial, sans-serif; font-size: 11px; font-weight: 700; "
        f'letter-spacing: 0.14em; text-transform: uppercase"><span aria-hidden="true" style="width: 11px; height: 11px; {MARKS.get(crime["status"]["side"], SOLID)}"></span>'
        f'{said(crime["status"]["label"])}</div>',
        NOTE.format(said(ui["intro"])),
        '<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr))">', cells, "</div>",
        f'<div role="img" aria-label="{said(chart["alt"])}" style="position: relative; height: 120px; display: flex; align-items: flex-end; gap: 3px; border-bottom: 1px solid #15130F">',
        bars,
        f'<div aria-hidden="true" style="position: absolute; left: 0; right: 0; bottom: {chart["band_bottom"]}px; height: {chart["band_height"]}px; '
        'border-top: 1px dashed #15130F; border-bottom: 1px dashed #15130F; box-sizing: border-box"></div>',
        "</div>",
        f'<div style="display: flex; justify-content: space-between; {SANS}">' + "".join(f"<span>{said(month)}</span>" for month in chart["axis"]) + "</div>",
        NOTE.format(said(crime["caption"])),
    ]
    if crime["note"]:
        out.append(SAID.format(said(crime["note"])))
    if crime["types"]:
        rows = "\n".join(
            '<div style="display: flex; flex-direction: column; gap: 6px"><div style="display: flex; justify-content: space-between; align-items: baseline; gap: 12px">'
            f'<span style="font-size: 18px">{said(row["name"])}</span><span style="display: flex; align-items: baseline; gap: 10px">'
            f'<span style="{SANS}; white-space: nowrap">{said(row["change"])}</span><span style="{FIGURE.format(22)}; min-width: 44px; text-align: right">{said(row["count"])}</span></span></div>'
            '<div aria-hidden="true" style="position: relative; height: 5px"><div style="position: absolute; left: 0; right: 0; top: 2px; border-top: 1px solid #857F71"></div>'
            f'<div style="position: absolute; left: 0; top: 0; height: 5px; width: {row["width"]}%; background: #15130F"></div></div></div>'
            for row in crime["types"] if not row["more"])
        out += ["", H3.format(said(ui["types"])), NOTE.format(said(ui["types_intro"])), '<div style="display: flex; flex-direction: column; gap: 12px">', rows, "</div>"]
        if crime["types_show"]:
            out.append(SHOW.format(said(crime["types_show"])))
        if crime["split"]:
            out.append(SAID.format(said(crime["split"])))
        if crime["types_note"]:
            out.append(NOTE.format(said(crime["types_note"])))
    years = "\n".join(
        f'<div style="display: flex; flex-direction: column; gap: 5px; padding: 10px 0{" 10px 10px; border-left: 1px solid #BDB7A8" if place else ""}">'
        f'<span style="{SANS}">{cell["year"]}</span><span style="{FIGURE.format(21)}">{said(cell["count"])}</span></div>' for place, cell in enumerate(crime["years"]))
    out += ["", H3.format(said(crime["years_heading"])),
            '<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-top: 1px solid #BDB7A8; border-bottom: 1px solid #BDB7A8">', years, "</div>"]
    if crime["years_said"]:
        out.append(SAID.format(said(crime["years_said"])))
    out.append(NOTE.format(said(ui["caveat"])))
    if crime["records"]:
        out.append(BUTTON.format(href=said(crime["records"]["href"]), label=said(crime["records"]["label"])))
    out.append("</section>")
    return "\n".join(out)


def whole_section(text: str, heading: str):
    """Where the section with this heading starts and ends in the file."""
    at = text.index(H2.format(heading))
    start = text.rindex("<section", 0, at)
    return start, text.index("</section>", at) + len("</section>")


def main():
    tables, words = catalogue.brief_tables(), sentences.Words.load("en")
    patrol = areas.load("tests/fixtures/areas-2026-11-25/areas.csv")
    ui = words.raw("ui.brief.crime")
    for name, zip_code in (("AlmanacBrief.dc.html", "78213"), ("AlmanacBriefSmall.dc.html", "78239")):
        page = build.brief_context(brief.build(tables, zip_code, "2026-10"), tables, patrol, "2026-11-24", words)
        text = (MOCKS / name).read_text()
        start, end = whole_section(text, "Reported crime")
        text = text[:start] + section(ui, page["crime"]) + text[end:]
        if H2.format("What this brief leaves out") in text:   # 78239: nothing is left out now
            start, end = whole_section(text, "What this brief leaves out")
            text = text[:start] + text[end:].lstrip("\n")
        (MOCKS / name).write_text(text)


if __name__ == "__main__":
    main()
