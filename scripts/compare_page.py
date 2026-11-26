"""Compare a built page with its mockup: the words, then the pixels.

    python scripts/render_boards.py AlmanacFront                    # writes render/AlmanacFront.html
    python scripts/compare_page.py build/2026-10/index.html AlmanacFront

Both are drawn 390px wide in the same browser with the same fonts. The words
are compared line by line. The pictures are set side by side, with a third
column that marks every pixel that differs, in work/compare/<board>.png.
Needs playwright and pillow, and Chrome via CHROME=/path.
"""
import difflib
import os
import sys

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

WIDTH = 390


def shoot(browser, path, picture):
    context = browser.new_context(viewport={"width": WIDTH, "height": 844}, device_scale_factor=2)
    page = context.new_page()
    page.goto("file://" + os.path.abspath(path))
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(400)
    # The words a reader sees. A month picker's other months are left out: the mockup shows only the chosen one.
    text = page.evaluate("""() => { for (const option of document.querySelectorAll('option:not(:checked)')) option.remove(); return document.body.innerText; }""")
    height = page.evaluate("() => document.documentElement.scrollHeight")
    page.screenshot(path=picture, full_page=True)
    context.close()
    return [line.strip() for line in text.split("\n") if line.strip()], height


def main(built, board):
    os.makedirs("work/compare", exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox", "--allow-file-access-from-files"])
        new_text, new_height = shoot(browser, built, f"work/compare/{board}-built.png")
        old_text, old_height = shoot(browser, f"render/{board}.html", f"work/compare/{board}-mock.png")
        browser.close()
    print(f"height: mockup {old_height}px, built {new_height}px")
    changes = [line for line in difflib.unified_diff(old_text, new_text, "mockup", "built", lineterm="", n=0) if not line.startswith(("---", "+++", "@@"))]
    print(f"words: {len(old_text)} lines in the mockup, {len(new_text)} built, {len(changes)} lines differ")
    for line in changes:
        print("  ", line[:200])
    old, new = Image.open(f"work/compare/{board}-mock.png").convert("RGB"), Image.open(f"work/compare/{board}-built.png").convert("RGB")
    tall = max(old.height, new.height)
    a, b = Image.new("RGB", (old.width, tall), "white"), Image.new("RGB", (new.width, tall), "white")
    a.paste(old, (0, 0)); b.paste(new, (0, 0))
    differ = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 24 else 0)
    share = differ.histogram()[255] / (differ.width * differ.height)
    rows = [y for y in range(0, tall, 2) if differ.crop((0, y, differ.width, y + 1)).getbbox()]
    print(f"pixels: {share:.2%} differ; first differing row at {rows[0] // 2 if rows else '-'}px of {tall // 2}px")
    sheet = Image.new("RGB", (old.width * 3 + 80, tall), (120, 120, 120))
    sheet.paste(a, (0, 0)); sheet.paste(b, (old.width + 40, 0))
    marked = Image.new("RGB", a.size, "white"); marked.paste((179, 42, 20), mask=differ)
    sheet.paste(marked, (2 * old.width + 80, 0))
    sheet.save(f"work/compare/{board}.png")
    return rows


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
