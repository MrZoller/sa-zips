"""Draw the one picture every shared link's card shows: the site's masthead on paper, 1200 by 630.

    python scripts/mkshare.py <fonts dir> <out dir> [language ...]

<fonts dir> holds the @fontsource-variable packages (scripts/render/node_modules/@fontsource-variable after
`npm install` in scripts/render). It writes one picture for each language the site is written in, or for each one
named: <out dir>/share.png in English, and each other language's in a folder of its own there, as
<out dir>/es/share.png. The page builder copies its language's picture to the top of the site
(sazips/site/build.py, `SHARE`, `drawn`). Run it again only when the mark, the name or the site's line changes.

The picture is the front page's masthead and nothing else: the full cut of the mark, the name in the display face
and the site's line under it, between the masthead's two rules. Ink on paper. Its words come from the strings file,
so the picture says what the site says. Everything sits inside the middle square, because some apps crop a card's
picture to one. The site's line is no wider than the name: a longer line, as the Spanish one is, takes two lines of
even length, as the masthead's does on a narrow phone. A picture for each page, with its own count and range, is a later version (the brand book,
"Share image").

Needs: pip install playwright pillow, and Chrome via CHROME=/path or `playwright install chromium`.
"""
import os
import sys
import tempfile
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

WIDTH, HEIGHT = 1200, 630
PAPER, INK = "#F3F0E8", "#15130F"
REPOSITORY = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPOSITORY))
from sazips import sentences  # noqa: E402

PAGE = """<!doctype html><meta charset="utf-8"><style>
@font-face {{ font-family: Fraunces; src: url(file://{fonts}/fraunces/files/fraunces-latin-opsz-normal.woff2) format("woff2"); font-weight: 100 900; }}
@font-face {{ font-family: Newsreader; src: url(file://{fonts}/newsreader/files/newsreader-latin-opsz-italic.woff2) format("woff2"); font-weight: 200 800; font-style: italic; }}
html, body {{ margin: 0; }}
body {{ width: {width}px; height: {height}px; background: {paper}; color: {ink}; display: flex; align-items: center; justify-content: center; }}
.masthead {{ width: 600px; display: flex; flex-direction: column; gap: 34px; }}
.rule {{ border-top: 2px solid {ink}; }}
.double {{ border-top: 2px solid {ink}; border-bottom: 2px solid {ink}; height: 5px; }}
.row {{ display: flex; justify-content: center; }}
.mark {{ display: inline-flex; align-items: center; gap: 24px; }}
.mark svg {{ display: block; flex: none; width: 184px; height: 184px; }}
/* The name is cut for the size the masthead shows it at, 60px, so that it is the same letters drawn larger. */
.name {{ font-family: Fraunces, Georgia, serif; font-weight: 700; font-size: 114px; line-height: 0.95; letter-spacing: -0.03em; white-space: nowrap;
         font-optical-sizing: none; font-variation-settings: "opsz" 60; }}
.line {{ font-family: Newsreader, Georgia, serif; font-style: italic; font-size: 33px; line-height: 1.2; margin-top: 8px; text-wrap: balance;
         font-optical-sizing: none; font-variation-settings: "opsz" 17; }}
/* The name sets the width of the words: a line longer than the name breaks, into lines of even length. */
.words {{ width: min-content; }}
</style>
<div class="masthead"><div class="rule"></div>
<div class="row"><div class="mark">{mark}<div class="words"><div class="name">{name}</div><div class="line">{line}</div></div></div></div>
<div class="double"></div></div>"""


def draw(tab, fonts: str, language: str) -> tuple:
    """One language's picture, and where its mark and its words run from and to."""
    site = sentences.Words.load(language).raw("ui.site")
    mark = (REPOSITORY / "design" / "logo" / "postmark.svg").read_text(encoding="utf-8")      # the full cut, every letter an outline
    page = PAGE.format(fonts=os.path.abspath(fonts), width=WIDTH, height=HEIGHT, paper=PAPER, ink=INK, mark=mark, name=site["name"], line=site["tagline"])
    with tempfile.TemporaryDirectory() as folder:      # a page on disk may read the faces from disk
        (Path(folder) / "share.html").write_text(page, encoding="utf-8")
        tab.goto(f"file://{folder}/share.html")
        tab.evaluate("document.fonts.ready")
        tab.wait_for_timeout(300)
        faces = tab.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
        if sorted(faces) != ["Fraunces", "Newsreader"]:
            raise SystemExit(f"the faces did not load from {fonts}: {faces}")
        box = tab.evaluate("(() => { const r = document.querySelector('.mark').getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; })()")
        lines = tab.evaluate("(() => { const l = document.querySelector('.line'); return Math.round(l.getBoundingClientRect().height / parseFloat(getComputedStyle(l).lineHeight)); })()")
        shot = tab.screenshot()
    middle = ((WIDTH - HEIGHT) / 2, (WIDTH + HEIGHT) / 2)
    if box[0] < middle[0] or box[1] > middle[1]:
        raise SystemExit(f"{language}: the mark and the name run from {box[0]:.0f} to {box[1]:.0f}: outside the middle square, {middle[0]:.0f} to {middle[1]:.0f}")
    if lines > 2:
        raise SystemExit(f"{language}: the site's line takes {lines} lines under the name, and the masthead has room for two")
    # Ink on paper needs few colors: a palette keeps the file small and the letters' edges smooth.
    picture = Image.open(BytesIO(shot)).convert("RGB").quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    return picture, box, lines


def main(fonts: str, out: str, *languages: str) -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox", "--allow-file-access-from-files"])
        tab = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        for language in languages or sentences.LANGUAGES:
            picture, box, lines = draw(tab, fonts, language)
            target = Path(out) / "share.png" if language == "en" else Path(out) / language / "share.png"
            target.parent.mkdir(parents=True, exist_ok=True)
            picture.save(target, optimize=True)
            print(f"{target}: {picture.size[0]} by {picture.size[1]}, the mark and the name from {box[0]:.0f} to {box[1]:.0f}, the site's line on {lines} line{'s' if lines != 1 else ''}")
        browser.close()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
