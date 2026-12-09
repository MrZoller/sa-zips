"""Open every page of a built site at a phone's widths and list the words that run past the box they sit in.

A page can be no wider than the screen and still have a word past its column: the page's margin is 20 px at each
side, and a word that runs into it, or into the column beside its own, leaves the page's width as it was. So this
measures each run of words against the block it sits in and against the page's column, with every long list opened,
which is where a page's longest names are. Run it after changing a page's template, its styles or a word it shows,
on a whole edition and in each language (the spec, "Words past their box on a narrow phone").

    python -m sazips.job <folder> --snapshot <dated folder> --month <YYYY-MM> ...     (build an edition first)
    CHROME=/usr/bin/google-chrome python scripts/check_widths.py <built site> [--widths 320,360,390] [--only <pattern>] [--folded]

`--only` keeps the pages whose path matches a pattern, and `--folded` leaves the long lists as a reader first meets
them. A map's names are not measured: they are placed and checked by `make_locator.py`. Needs playwright. It ends
with status 1 when anything is found.
"""

import argparse
import collections
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WIDTHS = (320, 360, 390)
OVER = 0.75         # px past a box before it counts: a browser places a glyph to a fraction of a pixel
MEASURE = """([unfold, over]) => {
  if (unfold) document.querySelectorAll('.fold').forEach(list => list.classList.add('open'));
  const name = e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\\s+/).join('.') : '');
  const page = document.querySelector('.page'), margin = page ? parseFloat(getComputedStyle(page).paddingRight) : 0;
  const column = window.innerWidth - margin, found = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode; if (!node.textContent.trim()) continue;
    const parent = node.parentElement; if (!parent || parent.closest('svg, template, script, style')) continue;
    if (!parent.getClientRects().length) continue;
    let box = parent; while (box && getComputedStyle(box).display.startsWith('inline')) box = box.parentElement;
    const edge = box.getBoundingClientRect(), look = getComputedStyle(box);
    const inner = edge.right - parseFloat(look.paddingRight) - parseFloat(look.borderRightWidth);
    const range = document.createRange(); range.selectNodeContents(node);
    let right = 0; for (const piece of range.getClientRects()) right = Math.max(right, piece.right);
    if (right - inner > over || right - column > over)
      found.push([name(box) + ' > ' + name(parent), node.textContent.trim().replace(/\\s+/g, ' ').slice(0, 48), right - inner, right - column]);
  }
  return {found, wider: document.documentElement.scrollWidth - window.innerWidth};
}"""


def kind_of(address: str) -> str:
    """A page's address with its zip and its kind of call left out, so that the same fault on 40 briefs is one line."""
    return re.sub(r"\d{5}", "<zip>", re.sub(r"calls/[a-z0-9-]+/", "calls/<kind>/", address))


def main(arguments: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("site", help="the folder a site was built in")
    parser.add_argument("--widths", default=",".join(str(width) for width in WIDTHS), help="screen widths in px, with commas")
    parser.add_argument("--only", help="keep the pages whose path matches this pattern")
    parser.add_argument("--folded", action="store_true", help="leave the long lists folded")
    parser.add_argument("--port", type=int, default=8791)
    told = parser.parse_args(arguments)
    site, widths = Path(told.site), [int(width) for width in told.widths.split(",")]
    pages = sorted(str(path.relative_to(site)) for path in site.rglob("*.html"))
    if told.only:
        pages = [page for page in pages if re.search(told.only, page)]
    if not pages:
        print(f"No page under {site}.")
        return 2
    server = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "serve_site.py"), str(site), str(told.port)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    seen = collections.defaultdict(list)        # {(width, kind of page, where, words): [(past its box, past the column, page wider by, address)]}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROME"), args=["--no-sandbox"])
            for width in widths:
                page = browser.new_page(viewport={"width": width, "height": 800})
                for at in pages:
                    address = "/404.html" if at == "404.html" else "/" + at.removesuffix("index.html")
                    page.goto(f"http://127.0.0.1:{told.port}{address}")
                    page.wait_for_load_state("networkidle")
                    page.evaluate("() => document.fonts.ready")
                    measured = page.evaluate(MEASURE, [not told.folded, OVER])
                    for where, words, past_box, past_column in measured["found"]:
                        seen[(width, kind_of(address), where, words)].append((past_box, past_column, measured["wider"], address))
                page.close()
            browser.close()
    finally:
        server.terminate()
    lists = "folded" if told.folded else "opened"
    print(f"{len(pages)} pages under {site}, at {', '.join(str(width) for width in widths)} px, long lists {lists}.")
    if not seen:
        print("No run of words is past its box or the page's column.")
        return 0
    print(f"{len(seen)} to look at:")
    for (width, kind, where, words), found in sorted(seen.items()):
        box, column, wider = (max(max(one[place] for one in found), 0) for place in range(3))
        print(f'  {width} px, {kind}: "{words}" in {where}, on {len(found)} page{"s" if len(found) != 1 else ""}, first {found[0][3]}: '
              f"{box:.0f} px past its box, {column:.0f} px past the column, the page {wider:.0f} px wider than the screen")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
