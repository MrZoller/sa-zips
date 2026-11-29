"""Draw the methods page's worked examples for every month the rule can judge, and check their labels.

The page's mockup shows one month. A month's examples are picked by rule, so the bars move every month: this draws
each month's at 320, 360 and 390 px wide and reports a label that hangs off its bar, or sits on or within 6 px of the
label beside it. Run it after changing `build.example_bar`, the example's template or its styles.

    python -m sazips.site ...                      (build the site first: this borrows its stylesheet and fonts)
    CHROME=/usr/bin/google-chrome python scripts/check_examples.py build work/examples

It uses the pinned tables the tests use, and writes one page a month under the second folder. Needs playwright.
"""

import dataclasses
import os
import shutil
import sys
from pathlib import Path
from unittest import mock

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from sazips import edition, methods, months  # noqa: E402
from sazips.site import build  # noqa: E402

WIDTHS = (320, 360, 390)
CLEAR = 6       # px between two labels on the same line
LABELS = """figure => [...figure.querySelectorAll('.line-bar span')].map(label => {
    const box = label.getBoundingClientRect(); return [label.textContent.trim(), box.left, box.right, box.top, box.bottom] })"""
BAR = "bar => { const box = bar.getBoundingClientRect(); return [box.left, box.right] }"


def main(built: str, out: str) -> int:
    import test_methods as pinned       # the pinned tables, and October 2026's figures for the rest of the page

    out = Path(out)
    shutil.copytree(Path(built) / "assets", out / "assets", dirs_exist_ok=True)
    pages, month = [], months.shift(pinned.TABLES.offenses.first, 13)
    while month <= pinned.MONTH:
        flagged, one_month = methods.picked(edition.build(pinned.TABLES.offenses, month))
        with mock.patch.object(build.methods_module, "facts", return_value=dataclasses.replace(pinned.FACTS, month=month, flagged=flagged, one_month=one_month)):
            page = build.render_methods(build.methods_context(pinned.TABLES, month, pinned.PULLED, pinned.WORDS))
        (out / month).mkdir(exist_ok=True)
        (out / month / "index.html").write_text(page, encoding="utf-8")
        pages.append((month, sum(1 for example in (flagged, one_month) if example)))
        month = months.shift(month, 1)

    found = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME"), args=["--no-sandbox"])
        for width in WIDTHS:
            page = browser.new_page(viewport={"width": width, "height": 800})
            for month, _ in pages:
                page.goto((out / month / "index.html").resolve().as_uri())
                page.wait_for_timeout(120)
                if page.evaluate("document.documentElement.scrollWidth") > width:
                    found.append(f"{month} at {width} px: the page is wider than the screen")
                figures = page.locator("figure.example")
                for place in range(figures.count()):
                    labels = figures.nth(place).evaluate(LABELS)
                    left, right = figures.nth(place).locator(".line-bar").evaluate(BAR)
                    for index, (text, a, b, top, bottom) in enumerate(labels):
                        if a < left - 0.5 or b > right + 0.5:
                            found.append(f'{month} at {width} px: "{text}" hangs off the bar')
                        for other, c, d, other_top, other_bottom in labels[index + 1:]:
                            if a < d + CLEAR and c < b + CLEAR and top < other_bottom and other_top < bottom:
                                found.append(f'{month} at {width} px: "{text}" and "{other}" touch or nearly touch')
            page.close()
        browser.close()
    counts = [examples for _, examples in pages]
    print(f"{len(pages)} months drawn under {out}: {counts.count(2)} with two examples, {counts.count(1)} with one, {counts.count(0)} with none.")
    print(f"{len(found)} label{'s' if len(found) != 1 else ''} to look at, across {', '.join(str(width) for width in WIDTHS)} px." if found else "Every label is on its bar and clear of the one beside it.")
    for line in found:
        print("  " + line)
    return 1 if found else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
