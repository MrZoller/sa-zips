"""Turn the mark's SVG files into the PNG and ICO files a site needs.

    CHROME=/path/to/chrome python scripts/export_mark.py <dir with the SVGs>

Needs: pip install playwright pillow
"""
import os
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

SIZES = {  # file -> (source, pixels)
    "favicon-16.png": ("favicon.svg", 16),
    "favicon-32.png": ("favicon.svg", 32),
    "favicon-48.png": ("favicon.svg", 48),
    "apple-touch-icon.png": ("postmark-tile.svg", 180),
    "icon-192.png": ("postmark-tile.svg", 192),
    "icon-512.png": ("postmark-tile.svg", 512),
}


def main(folder):
    folder = Path(folder).resolve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox", "--allow-file-access-from-files"])
        for name, (source, px) in SIZES.items():
            page = browser.new_context(viewport={"width": px, "height": px}, device_scale_factor=1).new_page()
            page.goto(f"file://{folder / source}")  # an SVG with only a viewBox fills the window
            page.screenshot(path=str(folder / name), clip={"x": 0, "y": 0, "width": px, "height": px})
            page.close()
            print(name, px)
        browser.close()
    # Each size in the .ico is its own render, not a shrunken copy of the largest.
    small = [Image.open(folder / f"favicon-{px}.png").convert("RGBA") for px in (16, 32)]
    Image.open(folder / "favicon-48.png").convert("RGBA").save(
        folder / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=small)
    (folder / "favicon-48.png").unlink()
    print("favicon.ico 16, 32, 48")


if __name__ == "__main__":
    main(sys.argv[1])
