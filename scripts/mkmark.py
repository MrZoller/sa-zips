"""Draw the SA Zips mark, a postmark, as files that need no fonts.

    python scripts/mkmark.py <fonts dir> <out dir> [YYYY-MM ...]

<fonts dir> holds the @fontsource-variable packages (scripts/render/node_modules/
@fontsource-variable after `npm install` in scripts/render). Every letter is
turned into an outline, so the files look the same everywhere.

Three cuts of one mark:
  full   two rings, SAN ANTONIO and TEXAS around them, SA in the middle.
         For 48px and up.
  plain  one ring and SA. For browser tabs and anything under 48px, where the
         ring lettering would be a smudge.
  dated  the full cut with a month and year in the middle in place of SA.
         For the front page's masthead: each month's edition is postmarked.
         One file is written for each YYYY-MM given, in each language the
         site is written in: English in <out dir> and each other language in
         a folder of its own there, as <out dir>/es. The month is the
         language's short name for it, in capitals (the strings file's
         `months.short.names`): OCT in both, AUG in one and AGO in the other.
         The page builder reads them from there (sazips/site/build.py, `drawn`).

Ink on paper only. Red and navy mean unusually high and unusually low and
nothing else, so the mark never uses them.

Needs: pip install fonttools brotli uharfbuzz
"""
import math
import sys
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sazips import sentences  # noqa: E402

PAPER, INK = "#F3F0E8", "#15130F"
U = 16  # the mark is designed on a 32-unit grid and written out on a 512-unit one
CX = CY = 16


def num(value):
    return ("%.1f" % value).rstrip("0").rstrip(".")


class Face:
    """One weight of one typeface, with its outlines and its spacing."""

    def __init__(self, path, **axes):
        font = instantiateVariableFont(TTFont(path), axes)
        data = BytesIO()
        font.flavor = None
        font.save(data)
        self.font = TTFont(BytesIO(data.getvalue()))
        self.glyphs = self.font.getGlyphSet()
        self.upm = self.font["head"].unitsPerEm
        self.cap = self.font["OS/2"].sCapHeight / self.upm  # height of a capital, as a share of the type size
        self.hb = hb.Font(hb.Face(data.getvalue()))

    def shape(self, text, size, spacing):
        """Glyph names with the x of each glyph's left edge and its width, kerning included."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": False})
        k, x, out = size / self.upm, 0.0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((self.font.getGlyphName(info.codepoint), x + pos.x_offset * k, pos.x_advance * k))
            x += pos.x_advance * k + spacing
        return out, x - spacing

    def outline(self, name, size, matrix):
        """One glyph as SVG path data. `matrix` places a glyph drawn at `size`, y up, origin on the baseline."""
        k = size / self.upm
        a, b, c, d, e, f = matrix
        pen = SVGPathPen(self.glyphs, ntos=num)
        self.glyphs[name].draw(TransformPen(pen, (a * k, b * k, c * k, d * k, e, f)))
        return pen.getCommands()

    def line(self, text, x, baseline, size, spacing=0.0):
        """Text centered on x, as path data, in grid units scaled to the output."""
        placed, width = self.shape(text, size, spacing)
        left = x - width / 2
        return "".join(self.outline(name, size * U, (1, 0, 0, -1, (left + gx) * U, baseline * U)) for name, gx, _ in placed)

    def arc(self, text, radius, size, spacing, top):
        """Text set around the circle, centered at the top or at the bottom, reading left to right."""
        placed, width = self.shape(text, size, spacing)
        out = ""
        for name, gx, adv in placed:
            s = gx + adv / 2 - width / 2          # distance along the arc from its middle
            if top:
                phi = -math.pi / 2 + s / radius   # clockwise over the top
                rot = phi + math.pi / 2
            else:
                phi = math.pi / 2 - s / radius    # left to right under the bottom
                rot = phi - math.pi / 2
            px, py = CX + radius * math.cos(phi), CY + radius * math.sin(phi)
            cos, sin = math.cos(rot), math.sin(rot)
            # glyph space (y up, origin at the middle of the glyph's advance) -> rotated -> placed
            ox = px - cos * adv / 2
            oy = py - sin * adv / 2
            out += self.outline(name, size * U, (cos, sin, sin, -cos, ox * U, oy * U))
        return out


def ring(radius, width):
    return f'<circle cx="{CX * U}" cy="{CY * U}" r="{num(radius * U)}" fill="none" stroke="{INK}" stroke-width="{num(width * U)}"/>'


def svg(body, ground, title):
    back = f'<rect width="512" height="512" fill="{PAPER}"/>' if ground else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="{title}">'
            f'<title>{title}</title>{back}{body}</svg>\n')


def frame(sans):
    """The two rings and the lettering between them, shared by the full and dated cuts."""
    outer, outer_w, inner, inner_w, size = 13.6, 1.5, 8.3, 0.8, 3.3
    rings = ring(outer, outer_w) + ring(inner, inner_w)
    # Both lines of lettering sit midway between the two rings. The top line stands on
    # its baseline and the bottom line hangs from it, so their baselines differ by a capital's height.
    middle = ((inner + inner_w / 2) + (outer - outer_w / 2)) / 2
    half = size * sans.cap / 2
    letters = sans.arc("SAN ANTONIO", middle - half, size, 0.5, top=True) + sans.arc("TEXAS", middle + half, size, 0.5, top=False)
    return rings, letters


def full(serif, sans):
    rings, letters = frame(sans)
    letters += serif.line("SA", 16, 19.4, 9.5, -0.3)
    return rings + f'<path fill="{INK}" d="{letters}"/>'


MONTH_BASELINE, MONTH_SIZE, MONTH_SPACING = 15.1, 4.6, 0.3
INSIDE = 8.3 - 0.8 / 2      # the inner ring's inner edge


def room(sans):
    """How wide the month's letters may be: the inner ring's width where the tops of the letters meet it, less a
    letter space at each end."""
    top = CY - (MONTH_BASELINE - MONTH_SIZE * sans.cap)
    return 2 * math.sqrt(INSIDE ** 2 - top ** 2) - 2 * MONTH_SPACING


def dated(sans, month, letters_of_month):
    """The full cut with a month in the middle, such as OCT over 2026 for "2026-10"."""
    year = month.split("-")[0]
    width = sans.shape(letters_of_month, MONTH_SIZE, MONTH_SPACING)[1]
    if width > room(sans):
        raise SystemExit(f"{letters_of_month} is {width:.1f} wide and the ring has room for {room(sans):.1f}: the mark cannot say {month} this way")
    rings, letters = frame(sans)
    letters += sans.line(letters_of_month, 16, MONTH_BASELINE, MONTH_SIZE, MONTH_SPACING) + sans.line(year, 16, 20.4, 4.1, 0.2)
    rule = f'<rect x="{num(11.2 * U)}" y="{num(16.15 * U)}" width="{num(9.6 * U)}" height="{num(0.45 * U)}" fill="{INK}"/>'
    return rings + rule + f'<path fill="{INK}" d="{letters}"/>'


def plain(serif):
    return ring(13.4, 2.0) + f'<path fill="{INK}" d="{serif.line("SA", 16, 21.1, 14.5, -0.5)}"/>'


def main(fonts, out, *months):
    fonts, out = Path(fonts), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    serif = Face(fonts / "fraunces/files/fraunces-latin-opsz-normal.woff2", opsz=9, wght=700)
    sans = Face(fonts / "libre-franklin/files/libre-franklin-latin-wght-normal.woff2", wght=700)
    files = {
        "postmark.svg": svg(full(serif, sans), False, "SA Zips"),             # ink only, for use on paper
        "postmark-tile.svg": svg(full(serif, sans), True, "SA Zips"),         # on a paper square, for app icons
        "postmark-plain.svg": svg(plain(serif), False, "SA Zips"),
        "favicon.svg": svg(plain(serif), True, "SA Zips"),                    # the plain cut on a paper square
    }
    # The dated cut names its month, so it is drawn once for each language, with the month's letters and the words
    # said in its place both from that language's strings.
    for language in sentences.LANGUAGES:
        words = sentences.Words.load(language)
        folder = "" if language == "en" else f"{language}/"
        for month in months:
            files[f"{folder}postmark-{month}.svg"] = svg(dated(sans, month, sentences.postmark_letters(words, month)), False,
                                                         sentences.postmark_label(words, month))
    for name, text in files.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(text, encoding="utf-8")
        print(name, len(text), "bytes")


if __name__ == "__main__":
    main(*sys.argv[1:])
