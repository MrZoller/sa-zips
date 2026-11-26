"""Build the site's pages from the engine's verdicts. So far: a month's front page, and a receipt for each zip it flags.

    python -m sazips.site <offenses.csv> <areas.csv> <YYYY-MM> --pulled <YYYY-MM-DD> [--out build] [--latest]
                          [--types <types.csv> --reports <reports.csv>]

Nothing here computes a figure or words a sentence. The rule is in
sazips/rules.py, the sentences are picked and filled by sazips/sentences.py,
and this module lays them out with a template. It needs Jinja2.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import urllib.parse
from fractions import Fraction
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup, escape

from .. import areas as areas_module
from .. import counts as counts_module
from .. import edition, months, rules, sentences
from . import maps

HERE = Path(__file__).parent
REPOSITORY = HERE.parent.parent
LOGO = REPOSITORY / "design" / "logo"
FONTS = ("fraunces/files/fraunces-latin-opsz-normal.woff2", "newsreader/files/newsreader-latin-opsz-normal.woff2",
         "newsreader/files/newsreader-latin-opsz-italic.woff2", "libre-franklin/files/libre-franklin-latin-wght-normal.woff2")
ICONS = ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "icon-192.png", "icon-512.png")
MAKER = "https://zoller.ai"
SITE = "https://sazips.com"
SCALE = 80     # on a range bar, the larger of this month's count and the top of the usual range sits at 80%
TALL = 56      # the small chart's tallest month, in px
CHART = 110    # the receipt chart's tallest month, in px

# Where the city keeps what a receipt points to. docs/spec.md, Look further, lists these.
OFFENSES_RESOURCE = "f36bb931-8fb4-481c-83d9-a3589108bb20"
QUERY = "https://data.sanantonio.gov/api/3/action/datastore_search_sql?sql="
DATASET = "https://data.sanantonio.gov/dataset/sapd-offenses"
SUBSTATION = "https://www.sa.gov/Directory/Departments/SAPD/About/Substations/"
# The files' Downtown area has no confirmed page on the city's site, so it has no link here.
SUBSTATIONS = {"CENTRAL": "Central", "EAST": "East", "NORTH": "North", "PRUE": "Northwest-Prue", "SOUTH": "South", "WEST": "West"}
LOOKUP = "https://gis.sanantonio.gov/mycouncilmember/default.html"
DASHBOARD = "https://www.sa.gov/Directory/Departments/SAPD/Transparency-Open-Data/Police-Response-Dashboard"


# ------------------------------------------------------------------ addresses
# A zip's brief is /<zip>/<month>, as the spec says. The others are set here for the first time.

def front_address(month: str) -> str:
    return f"{month}/"


def brief_address(zip_code: str, month: str) -> str:
    return f"{zip_code}/{month}"


def receipt_address(zip_code: str, month: str) -> str:
    return f"{zip_code}/{month}/offenses"


def all_zips_address(month: str) -> str:
    return f"{month}/zips"


# -------------------------------------------------------------- what is drawn

def range_bar(v: rules.Verdict) -> dict:
    """Where the band for the usual range and the mark for this month sit on a row's bar, in percent."""
    top = max(v.this.count, v.this.usual_high, 1)
    at = lambda n: round(n / top * SCALE, 1)
    left, right = at(v.this.usual_low), at(v.this.usual_high)
    return {"band_left": f"{left:.1f}", "band_width": f"{round(right - left, 1):.1f}", "mark_left": f"{at(v.this.count):.1f}",
            "mark": v.status if v.flagged else ""}


def month_bars(series: dict, v: rules.Verdict, tall: int = TALL) -> list:
    """A chart of months: the 12 of the usual range, then last month and this one, as heights in px."""
    span = [m for m, _ in v.baseline] + [v.last.month, v.this.month]
    rates = [Fraction(int(series.get(m, 0)), months.days_in(m)) for m in span]
    top = max(rates) or Fraction(1)
    return [{"height": int(rate / top * tall + Fraction(1, 2)), "now": m in (v.last.month, v.this.month)} for m, rate in zip(span, rates)]


def usual_band(series: dict, v: rules.Verdict, tall: int = CHART) -> dict:
    """Where the usual range sits on that chart: its bottom edge and its height, in px."""
    span = [m for m, _ in v.baseline] + [v.last.month, v.this.month]
    top = max(Fraction(int(series.get(m, 0)), months.days_in(m)) for m in span) or Fraction(1)
    bottom = int(v.low_per_day / top * tall + Fraction(1, 2))
    return {"band_bottom": bottom, "band_height": int(v.high_per_day / top * tall + Fraction(1, 2)) - bottom}


def records_address(zip_code: str, first: str, last: str) -> str:
    """The city's own query for a zip's offense records from the first day of one month to the last day of another."""
    sql = (f"SELECT * FROM \"{OFFENSES_RESOURCE}\" WHERE \"Zip_Code\"='{zip_code}' AND \"Report_Date\">='{first}-01' "
           f"AND \"Report_Date\"<'{months.shift(last, 1)}-01'")
    return QUERY + urllib.parse.quote(sql, safe="*")


def featured(ed: edition.Edition) -> str | None:
    """The flagged zip whose receipt the front page leads into: the one with the most records behind it."""
    return min(ed.flagged, key=lambda z: (-ed.zips[z].this.count, z)) if ed.flagged else None


def postmark(month: str, logo: Path) -> str:
    """The inside of the dated postmark for a month, to set in the masthead."""
    path = Path(logo) / f"postmark-{month}.svg"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: draw it with scripts/mkmark.py")
    inner = re.search(r"<svg[^>]*>(.*)</svg>", path.read_text(), re.S).group(1)
    return re.sub(r"<title>.*?</title>", "", inner, flags=re.S).strip()


def front_context(counts, areas: dict, month: str, pulled: str, words: sentences.Words, logo: Path = LOGO, root: str = "../",
                  map_src: str = "map.svg") -> dict:
    """Everything the front page's template is given. `root` is the way from the page to the top of the site."""
    ed = edition.build(counts, month)
    said = sentences.front_page(words, ed)
    ui = words.raw("ui")
    name, year = words.month(month), months.split(month)[0]
    shapes = maps.load_shapes()

    def row(zip_code: str, line: sentences.Line, receipt: bool) -> dict:
        v = ed.zips[zip_code]
        return {"zip": zip_code, "area": words.area(areas_module.named(areas[zip_code])) if areas.get(zip_code) else "",
                "count": words.number(v.this.count), "note": line.text, "how": receipt,
                "href": root + (receipt_address(zip_code, month) if receipt else brief_address(zip_code, month)), **range_bar(v)}

    groups = []
    for status, label in ((rules.HIGH, ui["front"]["group_high"]), (rules.LOW, ui["front"]["group_low"])):
        rows = [row(z, said["flagged"][z], True) for z in ed.flagged if ed.zips[z].status == status]
        if rows:
            groups.append({"label": label, "rows": rows})
    if said["no_longer"]:
        groups.append({"label": ui["front"]["group_no_longer"], "rows": [row(z, line, False) for z, line in said["no_longer"].items()]})

    outside = None
    if said["outside"]:
        # Above its range first, then below, as the flagged zips are ordered.
        order = sorted(said["outside"], key=lambda z: (ed.zips[z].status != rules.ABOVE, z))
        outside = {"label": ui["front"]["group_outside"].format(month=name), "note": said["outside_note"].text,
                   "rows": [row(z, said["outside"][z], False) for z in order]}

    lead = featured(ed)
    if lead:
        box = {"label": ui["front"]["box_zip"].format(zip=lead), "bars": month_bars(counts.by_zip[lead], ed.zips[lead]),
               "bars_label": said["bars"][lead].text, "side": ed.zips[lead].status, "text": said["teaser"][lead].text,
               "link": ui["front"]["box_zip_link"], "href": root + receipt_address(lead, month)}
        legend = [{"swatch": side, "label": ui["front"][f"legend_{side}"]} for side in (rules.HIGH, rules.LOW)
                  if any(ed.zips[z].status == side for z in ed.flagged)]
        legend.append({"swatch": "normal", "label": ui["front"]["legend_normal"]})
    else:
        judged = words.count(len(ed.judged))
        box = {"label": ui["front"]["box_all"].format(judged=judged), "bars": None, "text": ui["front"]["box_all_text"].format(month=name),
               "link": ui["front"]["box_all_link"].format(judged=judged), "href": root + all_zips_address(month)}
        legend = [{"swatch": "dot", "label": ui["front"]["legend_outside"].format(month=name)}] if ed.outside else []
        legend.append({"swatch": "normal", "label": ui["front"]["legend_inside"]})

    editions = months.span(edition.first_judgeable(counts), counts.last)
    last_day = f"{month}-{months.days_in(month):02d}"
    return {
        **shared(words, root), "month": month,
        "title": ui["front"]["title"].format(month=name, year=year),
        "edition": ui["site"]["edition"].format(month=name, year=year),
        "other_language": {"label": ui["site"]["other_language"], "code": "es", "href": f"{root}es/{front_address(month)}"},
        "postmark": {"label": ui["site"]["postmark"].format(month=name, year=year), "inner": postmark(month, logo)},
        "months": [{"href": root + front_address(m), "selected": m == month,
                    "label": ui["site"]["edition"].format(month=words.month(m), year=months.split(m)[0])} for m in reversed(editions)],
        "headline": said["headline"].text, "city": said["city"].text, "with_city": said["with_city"].text if said["with_city"] else None,
        "map": {"src": map_src, "alt": said["map_alt"].text, "width": shapes["width"], "height": shapes["height"],
                "svg": maps.front_map({z: ed.zips[z].status for z in ed.flagged}, [] if ed.flagged else ed.outside, shapes)},
        "legend": legend, "groups": groups, "bar_caption": ui["front"]["bar_caption"].format(month=name),
        "outside": outside, "box": box, "rest": said["rest"].text,
        "dates": [line.text for line in sentences.dates(words, last_day, pulled)],
    }


def shared(words: sentences.Words, root: str) -> dict:
    """What every page carries: the footer's links and the credit."""
    ui = words.raw("ui")
    return {
        "lang": "en", "root": root, "ui": ui,
        "nav": [{"href": root + page, "label": ui["site"][page]} for page in ("questions", "about", "methods", "corrections")],
        "credit": Markup(escape(ui["site"]["credit"])).format(maker=Markup('<a href="{}">{}</a>').format(MAKER, ui["site"]["maker"])),
    }


def plain_postmark(logo: Path) -> str:
    """The inside of the plain postmark, for the top strip of every page but the front page."""
    inner = re.search(r"<svg[^>]*>(.*)</svg>", (Path(logo) / "postmark-plain.svg").read_text(), re.S).group(1)
    return re.sub(r"<title>.*?</title>", "", inner, flags=re.S).strip()


def receipt_context(counts, areas: dict, types: dict, reports: dict, zip_code: str, month: str, pulled: str, words: sentences.Words,
                    logo: Path = LOGO, root: str = "../../../") -> dict:
    """Everything the receipt's template is given, for a zip flagged on reported offenses in `month`."""
    v = rules.judge(counts.by_zip[zip_code], month, counts.first)
    if not v.flagged:
        raise ValueError(f"{zip_code} is not flagged in {month}: only a flagged zip has a receipt")
    series, ui = counts.by_zip[zip_code], words.raw("ui")
    judged_types = [(name, rules.judge(s, month, counts.first)) for (z, name), s in sorted(types.items()) if z == zip_code]
    said = sentences.receipt(words, zip_code, v, series, counts.first, judged_types, reports.get((zip_code, month)), pulled)
    named = areas_module.named(areas[zip_code]) if areas.get(zip_code) else []
    linked = [area for area in named if area in SUBSTATIONS]
    look = sentences.look_further(words, zip_code, linked, "receipt")
    address = f"{SITE}/{receipt_address(zip_code, month)}"
    span = [m for m, _ in v.baseline]
    year = months.split(month)[0]
    return {
        **shared(words, root), "side": v.status, "address": address,
        "title": ui["receipt"]["title"].format(zip=zip_code, month=words.month(month), year=year),
        "postmark": plain_postmark(logo),
        "other_language": {"label": ui["site"]["other_language"], "code": "es", "href": f"{root}es/{receipt_address(zip_code, month)}"},
        "close": root + front_address(month),
        "headline": said["headline"].text, "last": said["last"].text,
        "chart": {"alt": said["chart_alt"].text, "bars": month_bars(series, v, CHART), **usual_band(series, v),
                  "first": words.month_year(span[0], short=True), "last": words.month_year(month, short=True), "caption": said["chart_caption"].text},
        "table": {"label": said["table"].text,
                  "cells": [{"month": words.raw("months.short.names")[months.split(m)[1] - 1],
                             "rate": sentences.rate(Fraction(n, months.days_in(m)))} for m, n in v.baseline]},
        "months": [{"month": words.month_year(r.month), "rate": sentences.rate(r.per_day),
                    "count": words.raw("receipt.count.one" if r.count == 1 else "receipt.count.other").format(count=words.number(r.count))}
                   for r in (v.last, v.this)],
        "why": [line.text for line in (said["why"], said["extreme"], said["small"]) if line],
        "types": {"label": said["types_label"].text, "rows": said["types"], "said": " ".join(line.text for line in said["drove"]),
                  "listed": said["listed"].text if said["listed"] else None},
        "counted": [said["counted"][0].text, " ".join(line.text for line in said["counted"][1:])],
        "source": {"credit": said["source"].text, "open": said["open"].text, "records": records_address(zip_code, v.last.month, month), "dataset": DATASET},
        "mind": [line.text for line in said["mind"]],
        "look": {"lead": look["lead"].text, "who": look["who"].text, "ai": look["copy"].text, "lookup": LOOKUP, "dashboard": DASHBOARD,
                 "saffe": [{"href": SUBSTATION + SUBSTATIONS[area], "label": label} for area, label in look["saffe"]]},
        "report": root + "about", "computed": said["computed"].text,
        "text": sentences.receipt_text(words, zip_code, v, said, address), "text_href": "../offenses.txt",
    }


def render_receipt(context: dict) -> str:
    return environment().get_template("receipt.html").render(**context)


def environment() -> Environment:
    return Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html"]),
                       undefined=StrictUndefined, keep_trailing_newline=True)


def render_front(context: dict) -> str:
    return environment().get_template("front.html").render(**context)


def build_front(counts_path, areas_path, month: str, pulled: str, out, language: str = "en", logo: Path = LOGO,
                fonts: Path | None = None, latest: bool = False, types_path=None, reports_path=None) -> list:
    """Write a month's front page, its map and the site's shared files under `out`. Returns the files written.

    With a table of counts by type, a receipt is written for each flagged zip as well.
    """
    out = Path(out)
    counts, areas, words = counts_module.load(counts_path), areas_module.load(areas_path), sentences.Words.load(language)
    written = []

    def write(path: Path, text: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        written.append(path)

    context = front_context(counts, areas, month, pulled, words, logo)
    write(out / month / "map.svg", context["map"]["svg"])
    write(out / month / "index.html", render_front(context))
    if types_path:   # a receipt, and its copy as plain text, for each zip the month flags
        types = counts_module.load_types(types_path, "offenses")
        reports = counts_module.load_reports(reports_path) if reports_path else {}
        for zip_code in edition.build(counts, month).flagged:
            receipt = receipt_context(counts, areas, types, reports, zip_code, month, pulled, words, logo)
            write(out / zip_code / month / "offenses" / "index.html", render_receipt(receipt))
            write(out / zip_code / month / "offenses.txt", receipt["text"])
    if latest:   # the newest edition is also the site's first page
        write(out / "index.html", render_front(front_context(counts, areas, month, pulled, words, logo, root="", map_src=f"{month}/map.svg")))
    for name in ("site.css", "site.js"):
        write(out / "assets" / name, (HERE / "static" / name).read_text(encoding="utf-8"))
    for name in ICONS:
        if (Path(logo) / name).exists():
            shutil.copy(Path(logo) / name, out / name)
            written.append(out / name)
    if fonts:    # the faces are open-licensed and served from the site itself, never from a third party
        (out / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
        for name in FONTS:
            shutil.copy(Path(fonts) / name, out / "assets" / "fonts" / Path(name).name)
            written.append(out / "assets" / "fonts" / Path(name).name)
    return written


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build the front page for one month.")
    parser.add_argument("counts", help="CSV of offenses by zip and month")
    parser.add_argument("areas", help="CSV of records by zip and service area for the last 12 months")
    parser.add_argument("month", help="the month to build, YYYY-MM")
    parser.add_argument("--pulled", required=True, help="the day the city's files were pulled, YYYY-MM-DD")
    parser.add_argument("--out", default="build", help="where to write the site (default: build)")
    parser.add_argument("--logo", default=str(LOGO), help="folder with the mark and icon files")
    parser.add_argument("--fonts", help="folder of @fontsource-variable packages to copy the faces from")
    parser.add_argument("--latest", action="store_true", help="also write this month as the site's first page")
    parser.add_argument("--types", help="CSV of offenses by zip, month and type: with it, a receipt is written for each flagged zip")
    parser.add_argument("--reports", help="CSV of police reports by zip and month, for the receipts")
    args = parser.parse_args(argv)
    try:
        written = build_front(args.counts, args.areas, args.month, args.pulled, args.out, logo=Path(args.logo),
                              fonts=Path(args.fonts) if args.fonts else None, latest=args.latest,
                              types_path=args.types, reports_path=args.reports)
    except (rules.NotEnoughHistory, FileNotFoundError) as error:
        print(error, file=sys.stderr)
        return 2
    print(f"{len(written)} files written under {args.out}")
    return 0
