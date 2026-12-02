"""The site's two maps. Both are static pictures: there is no map library.

The front page's map is drawn here, one outline per zip. The outlines come from
sazips/site/data/zip_shapes.json, which scripts/make_zip_shapes.py derives from
the Census Bureau's shapes. A flagged zip is filled red or navy and named. In a
month with no flags, each zip that is outside its usual range gets a dot.

A brief's map shows where its zip lies. scripts/make_locator.py draws one for
each zip and writes it to sazips/site/data/locators/ with the place of every
name set over it and the room each takes. This module reads those files and
draws nothing. It works out one thing: how far a tap on a bordering zip's name
may reach before it would land on the name next to it.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from .. import coverage, rules

SHAPES = Path(__file__).parent / "data" / "zip_shapes.json"
PAPER, INK, FILL = "#F3F0E8", "#15130F", "#E7E1D3"
COLORS = {rules.HIGH: "#C8321A", rules.LOW: "#1E3A5F"}
SMALL = 400     # a flagged zip smaller than this, in map units, gets a marker beside its name
PHONE = 350     # px: the picture's width on a phone 390 wide. The page sizes every name on the picture as a share of this
TAP = 44        # px: a link is tapped across this much, where it has the room
NARROWEST = 280     # px: the narrowest picture a tap area is worked out for, on a phone 320 wide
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
    w: float = 0.0  # the room it takes: percent of the picture's width
    h: float = 0.0  # and of its height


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

    def taps(self, linked) -> dict:
        """How far a tap on each linked name reaches, as (across, down) in percent of the picture's width.

        `linked` holds the text of each name that is a link. A link is tapped across 44px where it has the room.
        Where another name is nearer than that, the link's tap area stops short of it: at the other name's own room,
        or halfway across the gap when the other name is a link too. So a tap never lands on a name it was not aimed
        at, and two links never claim the same spot. None for a side means 44px always fits there, on any picture
        from NARROWEST px wide. A link's own room is always its to tap.
        """
        tall = self.height / self.width     # a percent of the height, in percents of the width
        full = TAP / NARROWEST * 100 / 2    # half of the widest a 44px tap area gets, in percent of the picture's width
        out = {}
        for a in self.names:
            if a.text not in linked:
                continue
            across, down = full, full
            for b in self.names:
                if b is a:
                    continue
                both = b.text in linked     # two links split the gap between them; a plain name keeps its room
                dx, dy = abs(a.x - b.x), abs(a.y - b.y) * tall
                if dx >= full + (full if both else b.w / 2) or dy >= full + (full if both else b.h * tall / 2):
                    continue    # too far apart for a tap area to reach
                gap_x, gap_y = dx - (a.w + b.w) / 2, dy - (a.h + b.h) * tall / 2
                if gap_x < 0 and gap_y < 0:     # the two names touch: the link keeps its own room and no more
                    across, down = min(across, a.w / 2), min(down, a.h * tall / 2)
                elif gap_x >= gap_y:
                    across = min(across, a.w / 2 + gap_x / (2 if both else 1))
                else:
                    down = min(down, a.h * tall / 2 + gap_y / (2 if both else 1))
            # Cut, not rounded, to a hundredth: a tap area must not gain a hair over its neighbor's.
            out[a.text] = (math.floor(200 * across) / 100 if across < full else None, math.floor(200 * down) / 100 if down < full else None)
        return out


def load_locator(zip_code: str, folder: Path = coverage.MEASURED) -> Locator:
    record = json.loads((Path(folder) / f"{zip_code}.json").read_text())
    names = tuple(Name(label["kind"], label["text"], label["x"], label["y"], label.get("chip", False), label["w"], label["h"])
                  for label in record["labels"])
    return Locator(zip_code, Path(folder) / f"{zip_code}.svg", record["width"], record["height"], names)


def load_shapes(path: Path = SHAPES) -> dict:
    return json.loads(Path(path).read_text())


def front_map(flags: dict, dots: list = (), shapes: dict | None = None, few=()) -> str:
    """The map as SVG text. `flags` maps a zip to HIGH or LOW; `dots` lists zips to mark with a dot; `few` lists the
    zips too few to judge, which are outlined and left the color of the page.

    The picture is framed by the zips usually judged. A zip drawn beside them can run past its edge, and is cut there."""
    shapes = shapes or load_shapes()
    zips = shapes["zips"]
    few = set(few) - set(flags)
    out = []
    # The outlined zips are drawn first and the flagged zips last, so a flag's outline sits on top of its neighbors'.
    for zip_code in sorted(zips, key=lambda z: (z not in few, z in flags, z)):
        fill = PAPER if zip_code in few else COLORS.get(flags.get(zip_code), FILL)
        out.append(f'<path d="{zips[zip_code]["path"]}" fill="{fill}" stroke="{INK}" stroke-width="0.45" stroke-linejoin="round"/>')
    for zip_code in sorted(z for z in flags if z in zips):
        shape = zips[zip_code]
        if shape["area"] < SMALL:
            # High is a circle and low is a square, so the flag does not rest on its color alone.
            if flags[zip_code] == rules.LOW:
                out.append(f'<rect x="{round(shape["x"] - 6.75, 2)}" y="{round(shape["y"] - 6.75, 2)}" width="13.5" height="13.5" '
                           f'fill="{COLORS[rules.LOW]}" stroke="{PAPER}" stroke-width="1.5"/>')
            else:
                out.append(f'<circle cx="{shape["x"]}" cy="{shape["y"]}" r="7.5" fill="{COLORS[flags[zip_code]]}" stroke="{PAPER}" stroke-width="1.5"/>')
            out.append(f'<text x="{shape["x"]}" y="{round(shape["y"] - 12, 1)}" text-anchor="middle" {LABEL}>{zip_code}</text>')
        else:
            out.append(f'<text x="{shape["x"]}" y="{round(shape["y"] + 4, 1)}" text-anchor="middle" {LABEL}>{zip_code}</text>')
    for zip_code in sorted(z for z in dots if z in zips):
        out.append(f'<circle cx="{zips[zip_code]["x"]}" cy="{zips[zip_code]["y"]}" r="4.5" fill="{INK}" stroke="{PAPER}" stroke-width="1.5"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {shapes["width"]} {shapes["height"]}" '
            f'width="{shapes["width"]}" height="{shapes["height"]}">{"".join(out)}</svg>')
