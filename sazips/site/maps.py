"""The site's two maps. Both are static pictures: there is no map library.

The front page's map is drawn here, one outline per zip. The outlines come from
sazips/site/data/zip_shapes.json, which scripts/make_zip_shapes.py derives from
the Census Bureau's shapes. A flagged zip is filled red or navy and named. In a
month with no flags, each zip that is outside its usual range gets a dot.

A brief's map shows where its zip lies. scripts/make_locator.py draws one for
each zip and writes it to sazips/site/data/locators/ with the place of every
name set over it. This module reads those files and draws nothing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .. import coverage, rules

SHAPES = Path(__file__).parent / "data" / "zip_shapes.json"
PAPER, INK, FILL = "#F3F0E8", "#15130F", "#E7E1D3"
COLORS = {rules.HIGH: "#C8321A", rules.LOW: "#1E3A5F"}
SMALL = 400     # a flagged zip smaller than this, in map units, gets a marker beside its name
LABEL = ('font-family="Georgia, \'Times New Roman\', serif" font-size="11.5" font-weight="700" '
         f'fill="{INK}" stroke="{PAPER}" stroke-width="3" paint-order="stroke" stroke-linejoin="round"')


@dataclass(frozen=True)
class Name:
    """A name set over a brief's map, as text."""

    kind: str       # "focus" for the zip itself, "zip" for one that borders it, "city" for another city inside it, "road" for a highway
    text: str
    x: float        # percent across the picture
    y: float        # percent down it
    chip: bool = False   # on a paper chip: the zip's own name where no black part holds it, a neighbor's where it sits across hatching


@dataclass(frozen=True)
class Locator:
    """A brief's map: the picture, and the names set over it."""

    zip_code: str
    picture: Path
    width: int
    height: int
    names: tuple

    def named(self, kind: str) -> list:
        return [name for name in self.names if name.kind == kind]


def load_locator(zip_code: str, folder: Path = coverage.MEASURED) -> Locator:
    record = json.loads((Path(folder) / f"{zip_code}.json").read_text())
    names = tuple(Name(label["kind"], label["text"], label["x"], label["y"], label.get("chip", False)) for label in record["labels"])
    return Locator(zip_code, Path(folder) / f"{zip_code}.svg", record["width"], record["height"], names)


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
