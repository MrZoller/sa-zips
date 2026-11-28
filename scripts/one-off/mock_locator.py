"""One-off, November 26, 2026: write the map and the line on police coverage on both brief mockups from the page builder.

The map was built for the page, and four things about it were settled on the way (docs/spec.md, The brief: its map):

  * Every zip that borders the brief's zip is named. The 78213 mockup named four and left off 78201 and 78231,
    which border it on the south and north: the rule that places names had found no room for them.
  * The words under the map, the words that stand in for it and the last line of "How to read this" come from the
    strings file, filled from the zip's measured shares. The two mockups had worded each by hand, differently.
  * Every other city in the zip is named in words. The 78213 mockup said "mostly Castle Hills" and left out
    Balcones Heights, which is too small a part to name on the picture.
  * A share is a share of the zip's area, and the words now say so.

Each map is rewritten whole, in the mockup's own inline styles, so the built page can be compared with it. The
pictures are the site's own: design/mockups/assets holds a copy of each, and a test keeps the copies the same.

November 27, 2026: a bordering zip's name is tapped across 44px only where it has the room (docs/spec.md, What all
52 briefs showed). A mockup is one width, a phone 390 wide, so each link's tap area is written here in px, as the
page's stylesheet works it out at that width.
Run from the repository root:  python scripts/one-off/mock_locator.py
It can be run again: a second run changes nothing.
"""
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sazips import areas, brief, catalogue, sentences  # noqa: E402
from sazips.site import build  # noqa: E402

MOCKS = Path("design/mockups")
MONTH, PULLED = "2026-10", "2026-11-24"
AT = "position: absolute; left: {x}%; top: {y}%; transform: translate(-50%, -50%); "
SANS = "font-family: 'Libre Franklin', Arial, sans-serif; "
LOOKS = {
    "here": AT + "font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 18px; line-height: 1; color: #F3F0E8",
    "here chip": AT + "padding: 0 5px; background: #F3F0E8; font-family: Fraunces, Georgia, serif; font-weight: 600; font-size: 18px; line-height: 1.2; color: #15130F",
    "town": AT + "padding: 1px 4px; background: #F3F0E8; " + SANS + "font-size: 10px; font-weight: 700; line-height: 1.3; white-space: nowrap; color: #15130F",
    "highway": AT + "padding: 0 3px; background: #E7E1D3; " + SANS + "font-size: 10px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; "
                    "line-height: 1.3; white-space: nowrap; color: #4A463D",
    "neighbor": AT + "display: flex; align-items: center; justify-content: center; min-width: {across}px; min-height: {down}px; " + SANS
                + "font-size: 12px; font-weight: 700; line-height: calc(11 / 12); text-decoration: underline",
}
PICTURE = 350   # px: the picture's width on the mockup's phone
CHIP = '<span style="padding: 0 3px; background: #F3F0E8">{}</span>'
CAPTION = '<figcaption style="font-style: italic; font-size: 15px; line-height: 1.4; color: #4A463D">{}</figcaption>'
said = html.escape


def figure(old: str, shown: dict) -> str:
    """The mockup's figure, with the picture it already points at and the builder's names and words."""
    src = re.search(r'<img src="([^"]+)"', old).group(1)
    lines = ['<figure style="margin: 0; display: flex; flex-direction: column; gap: 10px">', '<div style="position: relative">',
             f'<img src="{src}" alt="{said(shown["alt"])}" style="width: 100%; height: auto; display: block">']
    for name in shown["names"]:
        if name["look"] == "neighbor":
            assert name["href"], f"{name['text']} is not a link: every neighbor on a mockup is"
            inner = CHIP.format(name["text"]) if name["chip"] else name["text"]
            # How far a tap reaches: 44px, or less where the builder found another name within that (in percent of the picture's width).
            across, down = (f"{min(44, float(side) * PICTURE / 100):g}" if side else "44" for side in name["tap"])
            lines.append(f'<a href="#{name["text"]}" style="{LOOKS["neighbor"].format(**name, across=across, down=down)}">{inner}</a>')
        else:
            look = name["look"] + (" chip" if name["chip"] else "")
            lines.append(f'<span style="{LOOKS[look].format(**name)}">{said(name["text"])}</span>')
    return "\n".join(lines + ["</div>", CAPTION.format(said(shown["caption"])), "</figure>"])


def main() -> int:
    tables, words = catalogue.brief_tables(), sentences.Words.load("en")
    patrol = areas.load(catalogue.AREAS)
    for board, zip_code in (("AlmanacBrief", "78213"), ("AlmanacBriefSmall", "78239")):
        b = brief.build(tables, zip_code, MONTH)
        # On the site every bordering zip of these two has a brief, bar the open question of 78109: the mockups link them all.
        context = build.brief_context(b, tables, patrol, PULLED, words, briefed=[name.text for name in build.maps.load_locator(zip_code).named("zip")])
        path = MOCKS / f"{board}.dc.html"
        text = path.read_text()
        start, end = text.index("<figure"), text.index("</figure>") + len("</figure>")
        new = text[:start] + figure(text[start:end], context["map"]) + text[end:]
        line = re.search(r"<div>These are San Antonio Police [^<]*</div>", new)
        new = new[:line.start()] + f"<div>{said(context['read'][-1])}</div>" + new[line.end():]
        if new != text:
            path.write_text(new)
        print(f"{board}: {'rewritten' if new != text else 'already current'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
