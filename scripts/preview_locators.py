"""Write one page with every brief's map on it, each drawn as its brief draws it, for looking them over.

    python -m sazips.site ...                                  # build the site first: the sheet uses its stylesheet and faces
    python scripts/preview_locators.py [zip ...] [--from <folder>] [--out build/maps/index.html]

Each map is 350px wide, as on a phone 390 wide. The page sizes every name as a share of the picture's width, so a
map looks the same at any width; this is the width the sizes are given for.
Under each is what scripts/make_locator.py listed to look at, when --notes names the file its output was saved to.
Every bordering zip that has a map of its own is drawn as a link, as it would be once every zip has a brief.
--grid rules each map every tenth of its width and height, for reading off where to place a name by hand.
"""
import argparse
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sazips import coverage, sentences  # noqa: E402
from sazips.site import build, maps  # noqa: E402

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Maps to look over</title>
<link rel="stylesheet" href="{css}">
<style>
.sheet {{ display: grid; grid-template-columns: repeat(auto-fill, 350px); gap: 34px 26px; padding: 20px; background: var(--paper); font-family: var(--body); color: var(--ink); }}
.sheet h2 {{ margin: 0 0 8px; font-family: var(--label); font-size: 13px; font-weight: 700; letter-spacing: 0.04em; }}
.sheet .look {{ margin: 6px 0 0; font-family: var(--label); font-size: 11px; color: var(--red-text); }}
.grid .locator .picture::after {{ content: ""; position: absolute; inset: 0; pointer-events: none;
  background-image: repeating-linear-gradient(to right, rgba(200, 50, 26, 0.55) 0 0.5px, transparent 0.5px 10%),
                    repeating-linear-gradient(to bottom, rgba(200, 50, 26, 0.55) 0 0.5px, transparent 0.5px 10%); }}
</style></head><body>
<div class="sheet{grid}">
{maps}
</div></body></html>
"""


def notes(path) -> dict:
    """What the generator said to look at, by zip, from its saved output."""
    found, zip_code = {}, None
    for line in Path(path).read_text().splitlines():
        start = re.match(r"(\d{5}): ", line)
        if start:
            zip_code = start.group(1)
        elif "LOOK: " in line and zip_code:
            found.setdefault(zip_code, []).append(line.split("LOOK: ")[1])
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write one page with every brief's map on it.")
    parser.add_argument("zips", nargs="*", metavar="ZIP", help="the maps to show (default: every one in the folder)")
    parser.add_argument("--from", dest="folder", default=str(coverage.MEASURED), help="the folder of maps")
    parser.add_argument("--out", default="build/maps/index.html")
    parser.add_argument("--css", default="../assets/site.css", help="the site's stylesheet, from the page's folder")
    parser.add_argument("--notes", help="the saved output of scripts/make_locator.py, for what it said to look at")
    parser.add_argument("--grid", action="store_true", help="rule each map every tenth of its width and height")
    args = parser.parse_args(argv)
    folder, words = Path(args.folder).resolve(), sentences.Words.load("en")
    measured = coverage.load(folder)
    look = notes(args.notes) if args.notes else {}
    cells = []
    for zip_code in args.zips or sorted(measured):
        locator = maps.load_locator(zip_code, folder)
        shown = build.locator_context(locator, measured[zip_code], "2026-10", words, "", set(measured), src=locator.picture.as_uri())
        said = "".join(f'<p class="look">{html.escape(line)}</p>' for line in look.get(zip_code, []))
        cells.append(f"<div><h2>{zip_code}</h2>\n{build.render_locator(shown)}{said}</div>")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(PAGE.format(css=args.css, maps="\n".join(cells), grid=" grid" if args.grid else ""), encoding="utf-8")
    print(f"{len(cells)} maps on {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
