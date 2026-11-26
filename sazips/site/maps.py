"""Draw the front page's map: a static picture, one outline per zip.

The outlines come from sazips/site/data/zip_shapes.json, which
scripts/make_zip_shapes.py derives from the Census Bureau's shapes. A flagged
zip is filled red or navy and named. In a month with no flags, each zip that
is outside its usual range gets a dot.
"""

from __future__ import annotations

import json
from pathlib import Path

from .. import rules

SHAPES = Path(__file__).parent / "data" / "zip_shapes.json"
PAPER, INK, FILL = "#F3F0E8", "#15130F", "#E7E1D3"
COLORS = {rules.HIGH: "#C8321A", rules.LOW: "#1E3A5F"}
SMALL = 400     # a flagged zip smaller than this, in map units, gets a marker beside its name
LABEL = ('font-family="Georgia, \'Times New Roman\', serif" font-size="11.5" font-weight="700" '
         f'fill="{INK}" stroke="{PAPER}" stroke-width="3" paint-order="stroke" stroke-linejoin="round"')


def load_shapes(path: Path = SHAPES) -> dict:
    return json.loads(Path(path).read_text())


def front_map(flags: dict, dots: list = (), shapes: dict | None = None) -> str:
    """The map as SVG text. `flags` maps a zip to HIGH or LOW; `dots` lists zips to mark with a dot."""
    shapes = shapes or load_shapes()
    zips = shapes["zips"]
    out = []
    # Flagged zips are drawn last, so their outlines sit on top of their neighbors'.
    for zip_code in sorted(zips, key=lambda z: (z in flags, z)):
        fill = COLORS.get(flags.get(zip_code), FILL)
        out.append(f'<path d="{zips[zip_code]["path"]}" fill="{fill}" stroke="{INK}" stroke-width="0.45" stroke-linejoin="round"/>')
    for zip_code in sorted(z for z in flags if z in zips):
        shape = zips[zip_code]
        if shape["area"] < SMALL:
            out.append(f'<circle cx="{shape["x"]}" cy="{shape["y"]}" r="7.5" fill="{COLORS[flags[zip_code]]}" stroke="{PAPER}" stroke-width="1.5"/>')
            out.append(f'<text x="{shape["x"]}" y="{round(shape["y"] - 12, 1)}" text-anchor="middle" {LABEL}>{zip_code}</text>')
        else:
            out.append(f'<text x="{shape["x"]}" y="{round(shape["y"] + 4, 1)}" text-anchor="middle" {LABEL}>{zip_code}</text>')
    for zip_code in sorted(z for z in dots if z in zips):
        out.append(f'<circle cx="{zips[zip_code]["x"]}" cy="{zips[zip_code]["y"]}" r="4.5" fill="{INK}" stroke="{PAPER}" stroke-width="1.5"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {shapes["width"]} {shapes["height"]}" '
            f'width="{shapes["width"]}" height="{shapes["height"]}">{"".join(out)}</svg>')
